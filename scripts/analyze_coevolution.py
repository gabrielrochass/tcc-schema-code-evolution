"""Link each Django migration to the commit that introduced it.

For every migration file present in the checked-out tree of each repository:

1. parse its operations (AST, see extract_migrations.py);
2. find the commit that started the file's current life, reading the history of
   the migration folders once per repository;
3. record every path changed by that commit.

`git log --follow` is deliberately NOT used. It falls back to content
similarity, and Django migrations look so alike that it jumps to unrelated
files. Only byte-identical renames (-M100%) are followed here, which also means
no blobs have to be downloaded for partial clones.

Situations in which "the introducing commit" is doubtful are flagged, never
silently dropped; compute_metrics.py decides what to exclude:

  root_commit   introduced by a commit without parents (initial import)
  moved_edited  the commit also deletes a migration with the same file name,
                so it is probably a move with edits and not a creation
  renumbered    the commit also deletes, in the same folder, a migration whose
                name differs only in the number (conflict fixed by renaming)
  test_project  the migration belongs to a test, example or demo project
  readded       the path was removed and added again (the last life is used)
  multi_add     several commits add the path in the same life (parallel branches)
  merge_only    the file only appears in a merge commit
  squash        the migration declares `replaces`

Usage:
    python scripts/analyze_coevolution.py data/repos --batch \
        --output data/processed/coevolution.json
    python scripts/analyze_coevolution.py path/to/repo
"""

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_migrations import extract_operations, find_migration_files

PATHSPECS = ["*/migrations/*.py", "migrations/*.py"]
TEST_PROJECT = re.compile(
    r"(^|/)([^/]*[_-])?(tests?|testing|testapp|testproject|examples?|demo|sandbox|samples?)([_-][^/]*)?/",
    re.IGNORECASE)


class GitError(RuntimeError):
    """A git command failed. Never treated as an empty result."""


def git(repo, *args, stdin=None, timeout=600):
    # Lazy fetching is disabled: this step must not depend on the network.
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1")
    cmd = ["git", "-c", "core.quotepath=off", *args]
    try:
        r = subprocess.run(cmd, cwd=repo, input=stdin, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout, env=env)
    except subprocess.TimeoutExpired as e:
        raise GitError(f"timeout: git {' '.join(args[:3])}") from e
    if r.returncode != 0:
        raise GitError(f"git {' '.join(args[:3])}: {r.stderr.strip()[:300]}")
    return r.stdout


def read_history(repo, merges=False):
    """Read add/delete/rename events of migration files, newest commit first.

    Returns (events by path, deleted paths by commit). An event is
    (position, sha, kind, other_path), kind in {"add", "delete", "arrive", "leave"}.
    """
    args = ["log", "--topo-order", "--full-history", "-M100%", "--diff-filter=ADR",
            "--name-status", "--format=@%H"]
    if merges:
        args += ["--merges", "-m"]
    events = defaultdict(list)
    deleted = defaultdict(set)
    pos, sha = -1, None
    for line in git(repo, *args, "--", *PATHSPECS).splitlines():
        if line.startswith("@"):
            pos, sha = pos + 1, line[1:]
        elif line:
            kind, *paths = line.split("\t")
            if kind == "A":
                events[paths[0]].append((pos, sha, "add", None))
            elif kind == "D":
                events[paths[0]].append((pos, sha, "delete", None))
                deleted[sha].add(paths[0])
            elif kind.startswith("R"):
                old, new = paths
                events[new].append((pos, sha, "arrive", old))
                events[old].append((pos, sha, "leave", new))
    return events, deleted


def find_origin(events, path):
    """Find the commit that started the current life of `path`.

    Walks the events from newest to oldest. The current life ends (going back)
    at the first deletion found after at least one addition. Exact renames are
    followed to the previous path. Returns (sha or None, flags, original path).
    """
    flags, seen, start = set(), set(), -1
    origin = None
    while path not in seen:
        seen.add(path)
        adds, arrival = [], None
        for pos, sha, kind, other in events.get(path, []):
            if pos <= start:
                continue
            if kind in ("delete", "leave"):
                if adds:
                    flags.add("readded")
                    break
                continue
            adds.append((pos, sha, kind, other))
        if not adds:
            break
        if len(adds) > 1:
            flags.add("multi_add")
        pos, sha, kind, other = adds[-1]
        origin = sha
        if kind != "arrive":
            break
        flags.add("renamed")
        path, start = other, pos
    return origin, flags, path


def move_flags(path, deleted):
    """Flags for a file created by a commit that deletes a look-alike."""
    folder, name = os.path.split(path)
    flags = set()
    if any(os.path.basename(d) == name for d in deleted):
        flags.add("moved_edited")
    stem = re.sub(r"^\d+_", "", name)
    if any(os.path.split(d)[0] == folder and d != path
           and re.sub(r"^\d+_", "", os.path.basename(d)) == stem for d in deleted):
        flags.add("renumbered")
    return flags


def declares_replaces(filepath):
    try:
        tree = ast.parse(Path(filepath).read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return False
    return any(isinstance(n, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == "replaces" for t in n.targets)
               for n in ast.walk(tree))


def read_commits(repo, shas):
    """Return {sha: {date, message, parents, files}} using trees only."""
    if not shas:
        return {}
    stdin = "\n".join(sorted(shas)) + "\n"
    out = {}
    fmt = "%H%x1f%P%x1f%aI%x1f%s"
    for line in git(repo, "log", "--no-walk=unsorted", "--stdin", f"--format={fmt}",
                    stdin=stdin).splitlines():
        sha, parents, date, message = line.split("\x1f", 3)
        out[sha] = {"date": date, "message": message[:200],
                    "parents": len(parents.split()), "files": []}
    current = None
    for line in git(repo, "diff-tree", "--stdin", "-r", "--root", "-M100%",
                    "--name-only", stdin=stdin).splitlines():
        if line in out:
            current = line
        elif line:
            out[current]["files"].append(line)
    return out


def analyze_repo(repo_path):
    """Analyze one repository. Raises GitError if its history cannot be read."""
    repo_path = Path(repo_path)
    name = repo_path.name
    head = git(repo_path, "rev-parse", "HEAD").strip()
    events, deleted = read_history(repo_path)
    merge_events = None
    migrations, skipped = [], Counter()
    for mf in find_migration_files(repo_path):
        ops = extract_operations(mf["abs_path"])
        if not ops:
            skipped["no_operations"] += 1
            continue
        sha, flags, origin_path = find_origin(events, mf["rel_path"])
        if sha is None:
            if merge_events is None:
                merge_events, _ = read_history(repo_path, merges=True)
            sha, _, origin_path = find_origin(merge_events, mf["rel_path"])
            flags = {"merge_only"}
        if sha is None:
            skipped["no_commit"] += 1
            continue
        flags |= move_flags(origin_path, deleted[sha])
        if TEST_PROJECT.search(mf["rel_path"]):
            flags.add("test_project")
        if declares_replaces(mf["abs_path"]):
            flags.add("squash")
        migrations.append({
            "repository": name, "app": mf["app"], "migration": mf["filename"],
            "rel_path": mf["rel_path"], "commit_sha": sha, "flags": flags,
            "operation_types": [o["type"] for o in ops],
            "targets": sorted({str(o[k]) for o in ops for k in ("model", "field", "new_name")
                               if o.get(k)}),
        })
    commits = read_commits(repo_path, {m["commit_sha"] for m in migrations})
    for m in migrations:
        if commits[m["commit_sha"]]["parents"] == 0:
            m["flags"].add("root_commit")
        m["flags"] = sorted(m["flags"])
    return {"head": head, "migrations": migrations, "skipped": dict(skipped),
            "commits": [{"repository": name, "sha": s, **c} for s, c in sorted(commits.items())]}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="Path to repo or directory of repos")
    parser.add_argument("--batch", action="store_true", help="Path contains several repos")
    parser.add_argument("--output", help="Output JSON file path")
    parser.add_argument("--jobs", type=int, default=8, help="Repositories read in parallel")
    args = parser.parse_args()

    root = Path(args.path)
    repos = sorted(d for d in root.iterdir() if (d / ".git").exists()) if args.batch else [root]

    def safe(repo):
        try:
            return analyze_repo(repo), None
        except GitError as e:
            return None, str(e)

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(safe, repos))

    data = {"repositories": {}, "errors": {}, "migrations": [], "commits": []}
    for repo, (result, error) in zip(repos, results):
        if error:
            data["errors"][repo.name] = error
            continue
        data["repositories"][repo.name] = {"head": result["head"], "skipped": result["skipped"]}
        data["migrations"] += result["migrations"]
        data["commits"] += result["commits"]

    skipped = Counter()
    for r in data["repositories"].values():
        skipped.update(r["skipped"])
    flags = Counter(f for m in data["migrations"] for f in m["flags"])
    print(f"Repositories: {len(data['repositories'])} read, {len(data['errors'])} failed")
    print(f"Migrations linked: {len(data['migrations'])}; not linked: {dict(skipped)}")
    print(f"Distinct commits: {len(data['commits'])}")
    print(f"Flags: {dict(flags.most_common())}")
    for name, error in data["errors"].items():
        print(f"ERROR {name}: {error}", file=sys.stderr)

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=0)
        print(f"Saved to {out}")
    return 1 if data["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())

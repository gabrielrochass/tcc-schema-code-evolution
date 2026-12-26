"""Sample commits WITHOUT migrations, as a comparison group for RQ1.

For each repository, draws up to N random non-merge commits (fixed seed), dated
after its first commit with a migration, and keeps those that touch at least one Python file and no migration. Only trees are
read, so nothing is downloaded.

Usage:
    python scripts/sample_baseline.py --output data/processed/baseline_commits.json
"""

import argparse
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from analyze_coevolution import git
from classify_files import classify_file


def sample_repo(repo, head, since, n, seed):
    if not since:
        return []
    shas = git(repo, "rev-list", "--no-merges", "--min-parents=1", f"--since={since}", head).split()
    chosen = random.Random(f"{seed}:{repo.name}").sample(sorted(shas), min(n, len(shas)))
    files, current = {s: [] for s in chosen}, None
    if not chosen:
        return []
    for line in git(repo, "diff-tree", "--stdin", "-r", "-M100%", "--name-only",
                    stdin="\n".join(chosen) + "\n").splitlines():
        if line in files:
            current = line
        elif line:
            files[current].append(line)
    return [{"repository": repo.name, "sha": s, "files": fs} for s, fs in sorted(files.items())
            if any(f.endswith(".py") for f in fs)
            and not any(classify_file(f) == "migration" for f in fs)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repos", type=Path, default=ROOT / "data" / "repos")
    p.add_argument("--links", type=Path, default=ROOT / "data" / "processed" / "coevolution.json")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--per-repo", type=int, default=600)
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--jobs", type=int, default=8)
    a = p.parse_args()
    links = json.loads(a.links.read_text(encoding="utf-8"))
    heads = {k: v["head"] for k, v in links["repositories"].items()}
    since = {}
    for c in links["commits"]:
        t = datetime.fromisoformat(c["date"])
        since[c["repository"]] = min(t, since.get(c["repository"], t))
    with ThreadPoolExecutor(a.jobs) as pool:
        parts = list(pool.map(lambda r: sample_repo(
            a.repos / r, heads[r], since[r].isoformat() if r in since else None, a.per_repo, a.seed),
                              sorted(heads)))
    rows = [c for part in parts for c in part]
    with open(a.output, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, ensure_ascii=False, indent=0)
    print(f"{len(rows)} baseline commits from {sum(bool(x) for x in parts)} repositories")


if __name__ == "__main__":
    main()

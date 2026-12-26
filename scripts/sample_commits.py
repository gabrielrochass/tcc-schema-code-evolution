"""Draw the commits and files to be labelled (fixed seed).

Commits come from the main analysis set, touch a view, a test or a template and
have at most 30 files. At most one commit per repository. Repositories are
drawn with equal probability, in turns per layer so that no layer is scarce.
In each commit, one random file per layer present is labelled; __init__.py files
are not eligible.

Usage: python scripts/sample_commits.py    # writes data/labels/sample.json
"""

import json
import random
from collections import defaultdict
from pathlib import Path

from classify_files import classify_file
from compute_metrics import EXCLUDED, load

ROOT = Path(__file__).resolve().parent.parent
LAYERS = ("view", "test", "template")
SIZE, SEED, MAX_FILES = 100, 2026, 30
ILLUSTRATION = "05bb8013"  # Healthchecks example in the codebook


def main():
    data = load("coevolution.json")
    flags, migrations = defaultdict(set), defaultdict(list)
    for m in data["migrations"]:
        key = m["repository"], m["commit_sha"]
        flags[key].update(m["flags"])
        migrations[key].append(m)
    eligible = {k: defaultdict(list) for k in LAYERS}
    files = {}
    for c in data["commits"]:
        key = c["repository"], c["sha"]
        if (flags[key].intersection(EXCLUDED) or len(c["files"]) > MAX_FILES
                or c["sha"].startswith(ILLUSTRATION)):
            continue
        by = defaultdict(list)
        for f in c["files"]:
            if not f.endswith("__init__.py"):  # usually empty, nothing to judge
                by[classify_file(f)].append(f)
        files[key] = (c, by)
        for layer in LAYERS:
            if by[layer]:
                eligible[layer][c["repository"]].append(c["sha"])

    rng, used, sample = random.Random(SEED), set(), []
    while len(sample) < SIZE:
        layer = LAYERS[len(sample) % len(LAYERS)]
        repo = rng.choice(sorted(set(eligible[layer]) - used))
        used.add(repo)
        sha = rng.choice(sorted(eligible[layer][repo]))
        c, by = files[repo, sha]
        sample.append({
            "id": f"C{len(sample) + 1:03d}", "repository": repo, "sha": sha,
            "url": f"https://github.com/{repo.replace('__', '/', 1)}/commit/{sha}",
            "drawn_for": layer, "message": c["message"],
            # Path at commit time: the file may have been moved since then.
            "migrations": sorted(f for f in by["migration"] if f.rsplit("/", 1)[-1]
                                 in {m["migration"] for m in migrations[repo, sha]}),
            "targets_schema": sorted({t for m in migrations[repo, sha] for t in m["targets"]}),
            "model_files": sorted(by["model"]), "all_files": c["files"],
            "label_files": [{"layer": k, "path": rng.choice(sorted(by[k]))}
                            for k in LAYERS if by[k]],
        })
    out = ROOT / "data" / "labels" / "sample.json"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(sample, f, ensure_ascii=False, indent=1)
    n = sum(len(s["label_files"]) for s in sample)
    per = {k: sum(x["layer"] == k for s in sample for x in s["label_files"]) for k in LAYERS}
    print(f"{len(sample)} commits, {n} files {per}")
    print("eligible repositories per layer:", {k: len(v) for k, v in eligible.items()})


if __name__ == "__main__":
    main()

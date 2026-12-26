"""Combine the raters' labels, measure agreement and prepare the human sheet.

Usage:
    python scripts/aggregate_labels.py
        Reads data/labels/raw, writes results/labels.json and, only if it does
        not exist yet, the blind sheet data/labels/planilha_humana.csv.
        If the sheet has been filled in, human agreement is added.

data/labels/selection.json says why each commit was chosen for the human. The
person labelling must not open it, results/labels.json or data/labels/raw first.
"""

import csv
import hashlib
import json
import random
import re
import statistics as st
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from label_with_llms import TAGS, diff, valid

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "data" / "labels"
SHEET = LABELS / "planilha_humana.csv"
SEED, HUMAN_PER_GROUP = 2026, 10
SCHEMA_RELATED = {"schema", "mista"}  # at least part of the change depends on it


def binary(label):
    if label in ("incerta", "sem_consenso", None):
        return None
    return label in SCHEMA_RELATED


def vote(labels):
    """Label given by more than half of the raters, else no consensus."""
    label, n = Counter(labels).most_common(1)[0]
    return label if n > len(labels) / 2 else "sem_consenso"


def kappa(pairs):
    n = len(pairs)
    a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    po = sum(x == y for x, y in pairs) / n
    pe = sum(a[k] * b[k] for k in a) / n ** 2
    return (po - pe) / (1 - pe) if pe < 1 else None


def ac1(pairs, categories):
    """Gwet's AC1: less sensitive than kappa to very uneven categories."""
    n = len(pairs)
    po = sum(x == y for x, y in pairs) / n
    share = Counter(x for p in pairs for x in p)
    pe = sum((v / (2 * n)) * (1 - v / (2 * n)) for v in share.values()) / (categories - 1)
    return (po - pe) / (1 - pe)


def alpha(units):
    """Krippendorff's alpha for nominal data. units: lists of labels."""
    units = [u for u in units if len(u) > 1]
    total, n = Counter(), sum(map(len, units))
    observed = 0.0
    for u in units:
        c = Counter(u)
        total.update(c)
        observed += (len(u) ** 2 - sum(v * v for v in c.values())) / (len(u) - 1)
    expected = (n * n - sum(v * v for v in total.values())) / (n - 1)
    return 1 - observed / expected if expected else None


def agreement(pairs):
    if not pairs:
        return None
    two = [(binary(a), binary(b)) for a, b in pairs]
    two = [p for p in two if None not in p]
    r = {"n": len(pairs), "raw": sum(a == b for a, b in pairs) / len(pairs), "kappa": kappa(pairs),
         "ac1": ac1(pairs, len(TAGS)), "binary_n": len(two)}
    if two:
        r.update(binary_raw=sum(a == b for a, b in two) / len(two), binary_kappa=kappa(two),
                 binary_ac1=ac1(two, 2))
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()}


def bootstrap(items, reps=2000):
    """95% interval of the schema-related share, resampling commits."""
    by = defaultdict(list)
    for x in items:
        if x["binary"] is not None:
            by[x["commit"]].append(x["binary"])
    keys = sorted(by)
    hit, size = np.array([sum(by[k]) for k in keys]), np.array([len(by[k]) for k in keys])
    idx = np.random.default_rng(SEED).integers(0, len(keys), (reps, len(keys)))
    return [round(float(v), 1) for v in
            np.percentile(100 * hit[idx].sum(1) / size[idx].sum(1), [2.5, 97.5])]


def summarize(items):
    known = [x["binary"] for x in items if x["binary"] is not None]
    return {"n": len(items), "labels": dict(Counter(x["vote"] for x in items).most_common()),
            "decided": len(known), "schema_related_pct": round(100 * sum(known) / len(known), 1),
            "ci95": bootstrap(items)}


def read_raters(sample):
    raters = {}
    for folder in sorted((LABELS / "raw").iterdir()):
        answers = {}
        for c in sample:
            f = folder / f"{c['id']}.json"
            if not f.exists():
                raise SystemExit(f"missing answer: {f}")
            answer = json.loads(f.read_text(encoding="utf-8"))["answer"]
            if not valid(answer, c):
                raise SystemExit(f"invalid answer: {f}")
            answers.update({(c["id"], x["path"]): x["label"] for x in answer["files"]})
        raters[folder.name] = answers
    return raters


def mentions_schema(commit, path):
    """Does a changed line of the file name a model or field of the migration?"""
    changed = " ".join(line[1:] for line in diff(commit, [path], 10 ** 9).splitlines()
                       if line[:1] in "+-" and line[:3] not in ("+++", "---"))
    words = set(re.findall(r"\w+", changed.lower()))
    return any(t.lower() in words for t in commit["targets_schema"])


def choose_for_human(sample, raters):
    rng = random.Random(SEED)
    spread = {}
    for c in sample:
        scores = []
        for f in c["label_files"]:
            labels = [r[c["id"], f["path"]] for r in raters.values()]
            scores.append(st.mean(a != b for a, b in combinations(labels, 2)))
        spread[c["id"]] = st.mean(scores)
    ids = sorted(spread)
    chance = rng.sample(ids, HUMAN_PER_GROUP)
    rest = [i for i in ids if i not in chance]
    rng.shuffle(rest)
    rest.sort(key=lambda i: -spread[i])
    return {**dict.fromkeys(chance, "aleatorio"),
            **dict.fromkeys(rest[:HUMAN_PER_GROUP], "divergente")}


def write_sheet(sample, selection):
    rows = [c for c in sample if c["id"] in selection]
    random.Random(SEED).shuffle(rows)
    with open(SHEET, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["commit", "repositorio", "mensagem", "migrations", "camada", "arquivo",
                    "link_do_diff", "rotulo", "justificativa"])
        for c in rows:
            for x in c["label_files"]:
                anchor = hashlib.sha256(x["path"].encode()).hexdigest()
                w.writerow([c["id"], c["repository"].replace("__", "/", 1), c["message"],
                            " ".join(c["migrations"]), x["layer"], x["path"],
                            f"{c['url']}#diff-{anchor}", "", ""])


def read_sheet():
    with open(SHEET, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    human = {(r["commit"], r["arquivo"]): r["rotulo"].strip().lower() for r in rows if r["rotulo"].strip()}
    wrong = {v for v in human.values()} - set(TAGS)
    if wrong:
        raise SystemExit(f"unknown labels in the sheet: {wrong}")
    return human, len(rows)


def main():
    sample = json.loads((LABELS / "sample.json").read_text(encoding="utf-8"))
    raters = read_raters(sample)
    names = sorted(raters)
    items = []
    for c in sample:
        for f in c["label_files"]:
            key = c["id"], f["path"]
            labels = {r: raters[r][key] for r in names}
            v = vote(list(labels.values()))
            # Majority on the two-way question can exist without a five-way one.
            sides = [b for b in map(binary, labels.values()) if b is not None]
            b = None if not sides or sides.count(True) == sides.count(False) else \
                sides.count(True) > sides.count(False)
            items.append({"commit": c["id"], "path": f["path"], "layer": f["layer"], "labels": labels,
                          "vote": v, "binary": b, "mentions_schema": mentions_schema(c, f["path"])})

    without = {}
    for r in names:
        others = [n for n in names if n != r]
        part = [{**x, "binary": (lambda s: None if s.count(True) == s.count(False) else
                                 s.count(True) > s.count(False))(
                                     [binary(x["labels"][n]) for n in others])} for x in items]
        without[r] = summarize([{**x, "vote": vote([x["labels"][n] for n in others])} for x in part])

    known = [x for x in items if x["binary"] is not None]
    result = {
        "status": "LLM labels only, not validated by a human",
        "raters": names, "commits": len(sample), "files": len(items),
        "overall": summarize(items),
        "by_layer": {k: summarize([x for x in items if x["layer"] == k])
                     for k in ("view", "test", "template")},
        "by_rater": {r: dict(Counter(raters[r].values()).most_common()) for r in names},
        "without_rater": without,
        "alpha": round(alpha([list(x["labels"].values()) for x in items]), 3),
        "alpha_binary": round(alpha([[b for b in map(binary, x["labels"].values()) if b is not None]
                                     for x in items]), 3),
        "unanimous_pct": round(100 * st.mean(len(set(x["labels"].values())) == 1 for x in items), 1),
        "pairwise": {f"{a} x {b}": agreement([(x["labels"][a], x["labels"][b]) for x in items])
                     for a, b in combinations(names, 2)},
        "mentions_schema": {str(s): {"n": sum(x["binary"] == s for x in known),
                                     "mentions_pct": round(100 * st.mean(
                                         x["mentions_schema"] for x in known if x["binary"] == s), 1)}
                            for s in (True, False) if any(x["binary"] == s for x in known)},
        "items": items,
    }

    selection_file = LABELS / "selection.json"
    if not SHEET.exists():
        selection = choose_for_human(sample, raters)
        selection_file.write_text(json.dumps(selection, indent=1), encoding="utf-8", newline="\n")
        write_sheet(sample, selection)
        print(f"wrote {SHEET}")
    human, rows = read_sheet()
    if human:
        selection = json.loads(selection_file.read_text(encoding="utf-8"))
        result["status"] = f"human labelled {len(human)} of {rows} files"
        votes = {(x["commit"], x["path"]): x for x in items}
        result["human"] = {
            group: {name: agreement([(h, get(votes[k])) for k, h in human.items()
                                     if group == "todos" or selection[k[0]] == group])
                    for name, get in [("vote", lambda x: x["vote"])]
                    + [(r, lambda x, r=r: x["labels"][r]) for r in names]}
            for group in ("aleatorio", "divergente", "todos")}
    with open(ROOT / "results" / "labels.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in result.items() if k != "items"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

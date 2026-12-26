"""Compute every number reported in the thesis from the linked data.

The unit of analysis is the distinct commit that introduces at least one
migration. Reads JSON only (no clones needed).

Usage:
    python scripts/compute_metrics.py     # writes results/metrics.json and .md
"""

import json
import random
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

from classify_files import DJANGO_LAYERS, classify_file, classify_file_v1

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "results"
SEED = 2026
# A commit is left out of the main analysis if any migration it introduces is
# flagged with one of these: the commit is probably not the original change.
EXCLUDED = ("root_commit", "moved_edited", "renumbered", "merge_only", "squash")
LAYERS = DJANGO_LAYERS + ("frontend", "locale", "other_python", "other")
DOWNSTREAM = ("view", "template", "test", "admin", "serializer", "form", "url")
MIN_COMMITS = 5  # repositories with fewer commits have unstable proportions


def load(name):
    return json.loads((PROCESSED / name).read_text(encoding="utf-8"))


def pct(part, whole):
    return round(100 * part / whole, 1) if whole else None


def describe(rows):
    """rows: list of (repository, Counter of files per layer)."""
    n = len(rows)
    code = [sum(v for k, v in c.items() if k != "migration") for _, c in rows]
    spread = [x for x in code if x]
    return {
        "n": n,
        "with_code_pct": pct(len(spread), n),
        "beyond_model_pct": pct(sum(any(v and k not in ("migration", "model")
                                        for k, v in c.items()) for _, c in rows), n),
        "downstream_pct": pct(sum(any(c[k] for k in DOWNSTREAM) for _, c in rows), n),
        "spread_median": st.median(spread), "spread_mean": round(st.mean(spread), 1),
        "presence_pct": {k: pct(sum(c[k] > 0 for _, c in rows), n) for k in LAYERS},
        "files": {k: sum(c[k] for _, c in rows) for k in LAYERS},
    }


def per_repo(rows, minimum=MIN_COMMITS):
    groups = defaultdict(list)
    for repo, c in rows:
        groups[repo].append(c)
    out = {}
    for repo, cs in groups.items():
        if len(cs) < minimum:
            continue
        r = {"n": len(cs),
             "code": np.mean([any(v and k != "migration" for k, v in c.items()) for c in cs]),
             "downstream": np.mean([any(c[k] for k in DOWNSTREAM) for c in cs])}
        r.update({k: np.mean([c[k] > 0 for c in cs]) for k in LAYERS})
        out[repo] = {k: float(v) for k, v in r.items()}
    return out


def bootstrap_by_repo(rows, test, reps=2000):
    """95% interval for a pooled percentage, resampling whole repositories."""
    hits, sizes = defaultdict(int), defaultdict(int)
    for repo, c in rows:
        sizes[repo] += 1
        hits[repo] += bool(test(c))
    h = np.array([hits[r] for r in sorted(sizes)])
    s = np.array([sizes[r] for r in sorted(sizes)])
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(s), (reps, len(s)))
    values = 100 * h[idx].sum(1) / s[idx].sum(1)
    return [round(float(x), 1) for x in np.percentile(values, [2.5, 97.5])]


def holm(tests):
    """Add Holm-adjusted p-values (key p_holm) to {name: {"p": ...}}."""
    running = 0.0
    for i, k in enumerate(sorted(tests, key=lambda k: tests[k]["p"])):
        running = max(running, min(1.0, tests[k]["p"] * (len(tests) - i)))
        tests[k]["p_holm"] = running


def matched_baseline(rows, baseline, match_model=False):
    """Pair migration commits with non-migration commits of the same repository
    and the same number of files other than models and migrations.

    Rows are (repository, Counter, has_python); has_python means that some
    Python file is neither model nor migration, required on both sides.
    Commits of one repository are alike, so uncertainty is measured between
    repositories: bootstrap interval and Wilcoxon test on repository means.
    With match_model, pairs also agree on whether a model file changes.
    """
    def key(repo, c):
        size = sum(v for k, v in c.items() if k not in ("migration", "model"))
        return repo, size, bool(c["model"]) if match_model else None

    pool = defaultdict(list)
    for repo, c, has_python in baseline:
        if has_python:
            pool[key(repo, c)].append(c)
    rng = random.Random(SEED)
    for k in sorted(pool):
        rng.shuffle(pool[k])
    order = [r for r in rows if r[2]]
    rng.shuffle(order)
    pairs = defaultdict(list)
    for repo, c, _ in order:
        if pool.get(key(repo, c)):
            pairs[repo].append((c, pool[key(repo, c)].pop()))
    names = sorted(pairs)
    sizes = np.array([len(pairs[r]) for r in names])
    large = sizes >= MIN_COMMITS
    idx = np.random.default_rng(SEED).integers(0, len(names), (2000, len(names)))
    result = {"eligible": len(order), "pairs": int(sizes.sum()), "repositories": len(names),
              "repositories_tested": int(large.sum()), "layers": {}}
    for k in DOWNSTREAM:
        mig = np.array([sum(a[k] > 0 for a, _ in pairs[r]) for r in names])
        base = np.array([sum(b[k] > 0 for _, b in pairs[r]) for r in names])
        diffs = 100 * (mig - base)[idx].sum(1) / sizes[idx].sum(1)
        result["layers"][k] = {
            "migration_pct": pct(mig.sum(), sizes.sum()), "baseline_pct": pct(base.sum(), sizes.sum()),
            "diff": round(100 * float((mig - base).sum() / sizes.sum()), 1),
            "ci95": [round(float(x), 1) for x in np.percentile(diffs, [2.5, 97.5])],
            "p": float(stats.wilcoxon(((mig - base) / sizes)[large]).pvalue)}
    holm(result["layers"])
    return result


def operations(rows_ops):
    """Layer presence by operation type. A commit with several operation types
    counts once for each; `single` uses only commits with exactly one type."""
    out = {}
    for name, keep in (("all", lambda o: True), ("single", lambda o: len(o) == 1)):
        by = defaultdict(list)
        for repo, c, ops in rows_ops:
            if keep(ops):
                for op in ops:
                    by[op].append((repo, c))
        out[name] = {}
        for op, rows in sorted(by.items(), key=lambda x: -len(x[1])):
            if len(rows) >= 50:
                d = describe(rows)
                out[name][op] = {k: d[k] for k in ("n", "with_code_pct", "downstream_pct",
                                                   "spread_median", "spread_mean", "presence_pct")}
    return out


def apps_vs_libs(repos, nature):
    """Two-sided Mann-Whitney per metric, Holm-corrected, plus a rank-based
    partial correlation that controls for the number of commits."""
    names = sorted(repos)
    group = np.array([nature[r] == "lib" for r in names], float)
    sizes = np.array([repos[r]["n"] for r in names])

    def residual(x, z):
        x, z = stats.rankdata(x), stats.rankdata(z)
        return x - np.polyval(np.polyfit(z, x, 1), z)

    out = {}
    for m in ("code", "downstream") + DJANGO_LAYERS:
        v = np.array([repos[r][m] for r in names])
        lib, app = v[group == 1], v[group == 0]
        u, p = stats.mannwhitneyu(lib, app, alternative="two-sided")
        r = float(np.corrcoef(residual(v, sizes), residual(group, sizes))[0, 1])
        df = len(names) - 3
        pp = 2 * stats.t.sf(abs(r) * np.sqrt(df / (1 - r * r)), df)
        out[m] = {"app_median": round(100 * float(np.median(app)), 1),
                  "lib_median": round(100 * float(np.median(lib)), 1),
                  "U": float(u), "p": float(p),
                  "rank_biserial": round(float(2 * u / (len(lib) * len(app)) - 1), 3),
                  "partial_r": round(r, 3), "partial_p": float(pp)}
    holm(out)
    rho, p = stats.spearmanr(sizes, [repos[r]["code"] for r in names])
    return {"apps": int((group == 0).sum()), "libs": int(group.sum()), "metrics": out,
            "size_spearman": {"rho": round(float(rho), 3), "p": float(p)}}


def markdown(m):
    lines = ["# Métricas", "", "Gerado por `scripts/compute_metrics.py`. Não editar à mão.", "",
             "## Antes e depois, uma mudança por vez", "",
             "| Etapa | n | com código | além de models | alguma camada dependente | model | test | view | template | spread mediano |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for name, d in m["steps"].items():
        q = d["presence_pct"]
        lines.append(f"| {name} | {d['n']} | {d['with_code_pct']}% | {d['beyond_model_pct']}% | "
                     f"{d['downstream_pct']}% | {q['model']}% | {q['test']}% | {q['view']}% | "
                     f"{q['template']}% | {d['spread_median']} |")
    d = m["main"]
    lines += ["", "## Camadas na análise principal", "",
              "| Camada | % dos commits | IC 95% | média por repo | % com ≤50 arquivos | arquivos somados |",
              "|---|---|---|---|---|---|"]
    for k in sorted(LAYERS, key=lambda k: -d["presence_pct"][k]):
        lines.append(f"| {k} | {d['presence_pct'][k]}% | {m['ci95'][k][0]}–{m['ci95'][k][1]} | "
                     f"{m['repo_mean_pct'][k]}% | {m['up_to_50_files']['presence_pct'][k]}% | {d['files'][k]} |")
    for name, b in (("mesmo tamanho", m["baseline"]),
                    ("mesmo tamanho e mesma presença de models", m["baseline_model_matched"])):
        lines += ["", f"## Comparação com commits sem migration: {name}", "",
                  f"{b['pairs']} pares de {b['eligible']} commits elegíveis, {b['repositories']} repositórios "
                  f"({b['repositories_tested']} no teste).", "",
                  "| Camada | com migration | sem migration | diferença (p.p.) | IC 95% | p | p Holm |",
                  "|---|---|---|---|---|---|---|"]
        for k, x in b["layers"].items():
            lines.append(f"| {k} | {x['migration_pct']}% | {x['baseline_pct']}% | {x['diff']:+} | "
                         f"{x['ci95'][0]} a {x['ci95'][1]} | {x['p']:.2g} | {x['p_holm']:.2g} |")
    lines += ["", "## Operações (commits com a operação)", "",
              "| Operação | n | com código | dependentes | model | view | test | template |", "|---|---|---|---|---|---|---|---|"]
    for op, x in m["operations"]["all"].items():
        q = x["presence_pct"]
        lines.append(f"| {op} | {x['n']} | {x['with_code_pct']}% | {x['downstream_pct']}% | {q['model']}% | "
                     f"{q['view']}% | {q['test']}% | {q['template']}% |")
    for name, a in (("todas as migrations", m["apps_vs_libs"]),
                    ("sem projetos de teste ou exemplo", m["apps_vs_libs_without_test_projects"])):
        lines += ["", f"## Apps ({a['apps']}) e libs ({a['libs']}), medianas por repositório: {name}", "",
                  "| Métrica | apps | libs | p bilateral | p Holm | r | r parcial (tamanho) | p parcial |",
                  "|---|---|---|---|---|---|---|---|"]
        for k, x in a["metrics"].items():
            lines.append(f"| {k} | {x['app_median']}% | {x['lib_median']}% | {x['p']:.3g} | {x['p_holm']:.3g} | "
                         f"{x['rank_biserial']} | {x['partial_r']} | {x['partial_p']:.3g} |")
    return "\n".join(lines) + "\n"


def main():
    data = load("coevolution.json")
    legacy = load("legacy/coevolution_v1.json")
    nature = {r["full_name"].replace("/", "__"): r["nature"]
              for r in load("corpus_classification.json")}
    files = {(c["repository"], c["sha"]): c["files"] for c in data["commits"]}
    v1 = {k: Counter(map(classify_file_v1, f)) for k, f in files.items()}
    v2 = {k: Counter(map(classify_file, f)) for k, f in files.items()}
    flags, ops = defaultdict(set), defaultdict(set)
    for m in data["migrations"]:
        key = m["repository"], m["commit_sha"]
        flags[key].update(m["flags"])
        ops[key].update(m["operation_types"])
    order = sorted(files)
    kept = [k for k in order if not flags[k].intersection(EXCLUDED)]
    main_rows = [(k[0], v2[k]) for k in kept]
    repos = per_repo(main_rows)
    per_repo_migrations = Counter(m["repository"] for m in load("migrations.json"))

    def has_python(paths):
        return any(f.endswith(".py") and classify_file(f) not in ("model", "migration") for f in paths)

    base_rows = [(b["repository"], Counter(map(classify_file, b["files"])), has_python(b["files"]))
                 for b in load("baseline_commits.json")]
    match_rows = [(k[0], v2[k], has_python(files[k])) for k in kept]
    product = {(m["repository"], m["commit_sha"]) for m in data["migrations"]
               if "test_project" not in m["flags"]}

    old = {(r["repository"], r["app"], r["migration"]): r["commit_sha"] for r in legacy}
    new = Counter((m["repository"], m["app"], m["migration"]) for m in data["migrations"])
    comparable = [m for m in data["migrations"]
                  if new[m["repository"], m["app"], m["migration"]] == 1
                  and (m["repository"], m["app"], m["migration"]) in old]
    changed = [m for m in comparable if not m["commit_sha"].startswith(
        old[m["repository"], m["app"], m["migration"]])]

    result = {
        "counts": {
            "repositories": len(data["repositories"]),
            "repositories_with_links": len({m["repository"] for m in data["migrations"]}),
            "migrations_linked": len(data["migrations"]), "commits": len(order),
            "commits_main": len(kept), "repositories_main": len({k[0] for k in kept}),
            "links_comparable": len(comparable), "links_changed": len(changed),
            "flags_migrations": dict(Counter(f for m in data["migrations"] for f in m["flags"])),
            "flags_commits": dict(Counter(f for k in order for f in flags[k])),
            "commits_over_50_files_main": sum(len(files[k]) > 50 for k in kept),
        },
        "steps": {
            "0. original": describe([(r["repository"], Counter(r["file_categories"])) for r in legacy]),
            "1. ligação corrigida": describe([(m["repository"], v1[m["repository"], m["commit_sha"]])
                                              for m in data["migrations"]]),
            "2. uma linha por commit": describe([(k[0], v1[k]) for k in order]),
            "3. exclusões": describe([(k[0], v1[k]) for k in kept]),
            "4. classificador novo": describe(main_rows),
        },
        "main": describe(main_rows),
        "main_without_exclusions": describe([(k[0], v2[k]) for k in order]),
        "main_also_without_readded_multi_add": describe(
            [(k[0], v2[k]) for k in kept if not flags[k] & {"readded", "multi_add"}]),
        "up_to_50_files": describe([(k[0], v2[k]) for k in kept if len(files[k]) <= 50]),
        # Would another minimum number of migrations change the picture?
        "min_migrations": {str(t): describe([(k[0], v2[k]) for k in kept if per_repo_migrations[k[0]] >= t])
                           for t in (15, 20, 30, 50)},
        "ci95": {k: bootstrap_by_repo(main_rows, lambda c, k=k: c[k]) for k in LAYERS},
        "ci95_with_code": bootstrap_by_repo(
            main_rows, lambda c: any(v and k != "migration" for k, v in c.items())),
        "ci95_downstream": bootstrap_by_repo(main_rows, lambda c: any(c[k] for k in DOWNSTREAM)),
        "repo_mean_pct": {k: round(100 * st.mean(r[k] for r in repos.values()), 1) for k in LAYERS},
        "repo_code_ratio": {q: round(100 * float(np.percentile([r["code"] for r in repos.values()], v)), 1)
                            for q, v in (("min", 0), ("q1", 25), ("median", 50), ("q3", 75), ("max", 100))},
        "baseline": matched_baseline(match_rows, base_rows),
        "baseline_model_matched": matched_baseline(match_rows, base_rows, match_model=True),
        "operations": operations([(k[0], v2[k], ops[k]) for k in kept]),
        "apps_vs_libs": apps_vs_libs(repos, nature),
        "apps_vs_libs_without_test_projects": apps_vs_libs(
            per_repo([(k[0], v2[k]) for k in kept if k in product]), nature),
        "per_repository": {r: {k: round(v, 4) for k, v in x.items()} for r, x in sorted(repos.items())},
    }
    OUT.mkdir(exist_ok=True)
    with open(OUT / "metrics.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    with open(OUT / "metrics.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(markdown(result))
    print(f"Wrote {OUT / 'metrics.json'} and metrics.md")


if __name__ == "__main__":
    main()

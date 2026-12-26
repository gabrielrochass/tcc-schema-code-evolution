"""Generate every figure of the thesis.

All values come from results/metrics.json, results/labels.json and the processed
data; nothing is typed in by hand except the selection funnel (fig. 2), whose
numbers are documented in data/raw/SUMMARY.md.

Usage: python scripts/generate_figures.py
"""

import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "results" / "figures"
BLUE, GREEN, RED, ORANGE, GRAY = "#2980b9", "#27ae60", "#c0392b", "#f39c12", "#95a5a6"
NAMES = {"other_python": "outros .py", "other": "outros", "locale": "tradução"}

plt.rcParams.update({
    "font.family": "serif", "font.size": 11, "axes.titlesize": 13, "axes.labelsize": 12,
    "figure.dpi": 200, "savefig.bbox": "tight", "savefig.pad_inches": 0.15,
    "axes.spines.top": False, "axes.spines.right": False,
})


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def br(x, digits=1):
    return f"{x:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def save(fig, name):
    # No timestamps, so that a rerun produces the same file.
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def hbar(ax, names, values, labels, color=BLUE):
    bars = ax.barh(names[::-1], values[::-1], color=color)
    for bar, text in zip(bars, labels[::-1]):
        ax.text(bar.get_width() + max(values) * 0.01, bar.get_y() + bar.get_height() / 2,
                text, va="center", fontsize=9)
    ax.set_xlim(0, max(values) * 1.2)


def fig1_pipeline():
    steps = ["1. Coleta\nGitHub API", "2. Filtragem\n131→124 repos", "3. Extração\nAST",
             "4. Ligação\ncommit de origem", "5. Camadas\nDjango", "6. Métricas e\nrotulagem"]
    fig, ax = plt.subplots(figsize=(10, 2.2))
    for i, label in enumerate(steps):
        ax.add_patch(plt.Rectangle((i * 1.7, 0), 1.45, 1, facecolor=BLUE))
        ax.text(i * 1.7 + 0.725, 0.5, label, ha="center", va="center", fontsize=9, color="white")
        if i:
            ax.annotate("", xy=(i * 1.7, 0.5), xytext=(i * 1.7 - 0.25, 0.5),
                        arrowprops={"arrowstyle": "->", "color": "gray"})
    ax.set(xlim=(-0.1, len(steps) * 1.7), ylim=(-0.1, 1.1), title="Pipeline de análise")
    ax.axis("off")
    save(fig, "fig1_pipeline")


def fig2_funnel():
    stages = ["Resultados\nda busca", "Avaliados", "Django\nconfirmado", "≥15\nmigrations", "Corpus\nfinal"]
    values = [3850, 1000, 416, 131, 124]
    fig, ax = plt.subplots(figsize=(8, 4))
    for bar, v in zip(ax.bar(stages, values, color=BLUE), values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 50, br(v, 0), ha="center")
    ax.set(ylabel="Repositórios", title="Seleção do corpus")
    save(fig, "fig2_funnel")


def fig3_corpus_pie(nature):
    n = Counter(nature.values())
    fig, ax = plt.subplots(figsize=(6, 1.8))
    ax.barh([0], [n["app"]], color=BLUE)
    ax.barh([0], [n["lib"]], left=n["app"], color=GREEN)
    ax.text(n["app"] / 2, 0, f"Aplicações: {n['app']}", ha="center", va="center", color="white")
    ax.text(n["app"] + n["lib"] / 2, 0, f"Bibliotecas: {n['lib']}", ha="center", va="center", color="white")
    ax.set(yticks=[], xlabel="Repositórios", title="Composição do corpus")
    save(fig, "fig3_corpus_pie")


def fig4_ratio_hist(m):
    values = [100 * r["code"] for r in m["per_repository"].values()]
    median = m["repo_code_ratio"]["median"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(values, bins=range(0, 101, 5), color=BLUE, edgecolor="white")
    ax.axvline(median, color=RED, linestyle="--", label=f"Mediana ({br(median)}%)")
    ax.set(xlabel="Commits com migration que também alteram outros arquivos (%)",
           ylabel="Repositórios", title="Co-evolution ratio por repositório")
    ax.legend()
    save(fig, "fig4_coevo_ratio_hist")


def fig5_layers(m):
    """The advisor's question: does the ranking depend on how we count?"""
    d = m["main"]
    layers = sorted(d["presence_pct"], key=lambda k: -d["presence_pct"][k])
    total = sum(d["files"].values())
    names = [NAMES.get(k, k) for k in layers]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
    v = [d["presence_pct"][k] for k in layers]
    hbar(axes[0], names, v, [br(x) + "%" for x in v])
    v = [100 * d["files"][k] / total for k in layers]
    hbar(axes[1], names, v, [br(x) + "%" for x in v], GRAY)
    axes[0].set(title="Commits em que a camada aparece", xlabel="% dos commits")
    axes[1].set(title="Soma de arquivos alterados", xlabel="% dos arquivos")
    fig.tight_layout()
    save(fig, "fig5_layer_distribution")


def fig6_operations(m):
    ops = m["operations"]["all"]
    names = sorted(ops, key=lambda k: -ops[k]["downstream_pct"])
    fig, ax = plt.subplots(figsize=(9, 5.5))
    hbar(ax, names, [ops[k]["downstream_pct"] for k in names],
         [f"{br(ops[k]['downstream_pct'])}% (n={br(ops[k]['n'], 0)})" for k in names])
    ax.set(xlabel="Commits que alteram alguma camada dependente (%)",
           title="Alcance além de models, por operação")
    save(fig, "fig6_operation_ratio")


def fig7_heatmap(m):
    ops = m["operations"]["all"]
    rows = list(ops)[:10]
    cols = ["model", "view", "template", "test", "admin", "serializer", "form", "url"]
    matrix = [[ops[o]["presence_pct"][c] for c in cols] for o in rows]
    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(matrix, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(cols)), cols)
    ax.set_yticks(range(len(rows)), [f"{o} (n={br(ops[o]['n'], 0)})" for o in rows])
    for i, row in enumerate(matrix):
        for j, v in enumerate(row):
            ax.text(j, i, br(v), ha="center", va="center", fontsize=9,
                    color="white" if v > 55 else "black")
    ax.set_title("Commits em que cada camada aparece, por operação (%)")
    fig.colorbar(im, ax=ax, shrink=0.8)
    save(fig, "fig7_op_layer_heatmap")


def fig8_apps_libs(m):
    a = m["apps_vs_libs"]
    keys = ["code", "model", "test", "view", "template", "admin", "url"]
    names = ["algum código"] + keys[1:]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for shift, side, color, label in ((-0.2, "app_median", BLUE, f"Aplicações ({a['apps']})"),
                                      (0.2, "lib_median", GREEN, f"Bibliotecas ({a['libs']})")):
        v = [a["metrics"][k][side] for k in keys]
        for bar, x in zip(ax.bar([i + shift for i in range(len(keys))], v, 0.4, color=color, label=label), v):
            ax.text(bar.get_x() + 0.2, x + 1, br(x), ha="center", fontsize=8)
    ax.set_xticks(range(len(keys)), names)
    ax.set(ylabel="Mediana por repositório (% dos commits)", title="Aplicações e bibliotecas")
    ax.legend()
    save(fig, "fig8_apps_vs_libs")


def fig9_frequency(migrations):
    n = Counter(o["type"] for x in migrations for o in x["operations"])
    top, total = n.most_common(10), sum(n.values())
    fig, ax = plt.subplots(figsize=(9, 5))
    hbar(ax, [k for k, _ in top], [v for _, v in top],
         [f"{br(v, 0)} ({br(100 * v / total)}%)" for _, v in top])
    ax.set(xlabel="Ocorrências", title="Dez operações mais frequentes")
    save(fig, "fig9_operation_frequency")


def fig10_box(m, nature):
    groups = [[100 * r["code"] for k, r in m["per_repository"].items() if nature[k] == g]
              for g in ("app", "lib")]
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.boxplot(groups, tick_labels=[f"Aplicações ({len(groups[0])})", f"Bibliotecas ({len(groups[1])})"],
               medianprops={"color": RED})
    ax.set(ylabel="Co-evolution ratio (%)", title="Distribuição por tipo de projeto")
    save(fig, "fig10_boxplot_apps_libs")


def fig11_size(m, nature):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for g, color, label in (("app", BLUE, "Aplicações"), ("lib", GREEN, "Bibliotecas")):
        pts = [(r["n"], 100 * r["code"]) for k, r in m["per_repository"].items() if nature[k] == g]
        ax.scatter(*zip(*pts), color=color, alpha=0.7, label=label)
    s = m["apps_vs_libs"]["size_spearman"]
    ax.set(xscale="log", xlabel="Commits com migration (escala log)", ylabel="Co-evolution ratio (%)",
           title=f"Tamanho e co-evolution ratio (Spearman ρ = {br(s['rho'], 2)})")
    ax.legend()
    save(fig, "fig11_ratio_vs_size")


def fig12_baseline(m):
    b = m["baseline"]
    layers = sorted(b["layers"], key=lambda k: b["layers"][k]["baseline_pct"] - b["layers"][k]["migration_pct"])
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    for i, k in enumerate(layers[::-1]):
        x = b["layers"][k]
        ax.plot([x["baseline_pct"], x["migration_pct"]], [i, i], color=GRAY, zorder=1)
        ax.scatter(x["baseline_pct"], i, color=ORANGE, zorder=2, label="Sem migration" if not i else None)
        ax.scatter(x["migration_pct"], i, color=BLUE, zorder=2, label="Com migration" if not i else None)
    ax.set_yticks(range(len(layers)), layers[::-1])
    ax.set(xlabel="Commits em que a camada aparece (%)", xlim=(0, None),
           title=f"Commits de tamanho igual, no mesmo repositório ({br(b['pairs'], 0)} pares)")
    ax.legend()
    save(fig, "fig12_baseline")


def fig13_labels(labels):
    order = ["schema", "mista", "feature", "nao_relacionada", "incerta", "sem_consenso"]
    colors = [BLUE, "#85c1e9", ORANGE, GRAY, "#d7dbdd", "#424949"]
    names = ["schema", "mista", "mesma feature", "não relacionada", "incerta", "sem consenso"]
    layers = ["view", "test", "template"]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for i, k in enumerate(layers[::-1]):
        d, left = labels["by_layer"][k], 0
        for o, c, name in zip(order, colors, names):
            v = 100 * d["labels"].get(o, 0) / d["n"]
            ax.barh(i, v, left=left, color=c, label=name if not i else None)
            if v >= 6:
                ax.text(left + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=9,
                        color="white" if o in ("schema", "sem_consenso") else "black")
            left += v
    ax.set_yticks(range(3), [f"{k} (n={labels['by_layer'][k]['n']})" for k in layers[::-1]])
    ax.set(xlabel="% dos arquivos rotulados",
           title="Por que o arquivo mudou? Voto das LLMs, sem validação humana")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False)
    save(fig, "fig13_labels")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m = load(ROOT / "results" / "metrics.json")
    nature = {r["full_name"].replace("/", "__"): r["nature"]
              for r in load(PROCESSED / "corpus_classification.json") if r["nature"] != "exclude"}
    fig1_pipeline()
    fig2_funnel()
    fig3_corpus_pie(nature)
    fig4_ratio_hist(m)
    fig5_layers(m)
    fig6_operations(m)
    fig7_heatmap(m)
    fig8_apps_libs(m)
    fig9_frequency(load(PROCESSED / "migrations.json"))
    fig10_box(m, nature)
    fig11_size(m, nature)
    fig12_baseline(m)
    labels = ROOT / "results" / "labels.json"
    if labels.exists():
        fig13_labels(load(labels))
    print(f"{len(list(OUT.glob('*.pdf')))} figures in {OUT}")


if __name__ == "__main__":
    main()

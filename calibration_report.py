"""Run next to review_budget.py with uv run --with matplotlib python calibration_report.py."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from review_budget import calibrate, sample

rates = calibrate(sample(84))
out = Path("report")
out.mkdir(exist_ok=True)
fig, axes = plt.subplots(1, 2, figsize=(11, 5.4))
ink, teal, orange = "#182945", "#007a76", "#bc5019"
fig.text(
    0.06,
    0.91,
    "When confident decisions become less reliable",
    fontsize=19,
    weight="bold",
    color=ink,
)
fig.text(
    0.06,
    0.845,
    "Error rate by confidence group   /   1,000 simulated tickets per scenario",
    fontsize=12,
    color=ink,
)
notes = [
    "# Review budget experiment",
    "",
    "The calibration set uses seed 84. Both evaluations use seed 85 so the same tickets can be compared.",
    "Baseline error probability equals one minus confidence. The stress test adds 30 percentage points to error probability for the 90% and 98% groups.",
    "Estimated error uses (mistakes + 1) / (group size + 2) on the separate calibration set.",
    "Expected calibration error (ECE) is the average absolute gap between predicted and observed error rates, weighted by group size.",
    "",
    "![Error rates](calibration.png)",
    "",
]


def ece(predictions, observed, sizes):
    pairs = zip(sizes, predictions, observed, strict=True)
    return sum(n * abs(p - y) for n, p, y in pairs) / sum(sizes)


for ax, shifted in zip(axes, [False, True]):
    tickets = sample(85, shifted)
    title = "Confidence drift" if shifted else "Baseline"
    observed, fitted, raw, sizes = [], [], [], []
    notes += [
        "## " + title,
        "",
        "| Confidence | Tickets | Errors | Observed error | Estimated error |",
        "|---:|---:|---:|---:|---:|",
    ]
    for c, estimate in rates.items():
        group = [t for t in tickets if t.confidence == c]
        n = len(group)
        errors = sum(t.wrong for t in group)
        observed.append(100 * errors / n)
        fitted.append(100 * estimate)
        raw.append(100 * (1 - c))
        sizes.append(n)
        notes.append(
            f"| {c:.0%} | {n} | {errors} | {errors / n:.2%} | {estimate:.2%} |"
        )
    assert sum(sizes) == len(tickets)
    summary = f"{title} • Raw ECE {ece(raw, observed, sizes):.2f}% • Fitted ECE {ece(fitted, observed, sizes):.2f}%"
    print(summary)
    notes += [
        "",
        summary,
        "",
        f"Accuracy {1 - sum(t.wrong for t in tickets) / len(tickets):.1%}",
        "",
    ]
    ax.set_title(title, loc="left", weight="bold", color=ink, pad=14)
    for offset, data, color, label in [
        (-0.19, fitted, teal, "Estimated error"),
        (0.19, observed, orange, "Observed error"),
    ]:
        bars = ax.bar(
            [i + offset for i in range(4)], data, 0.36, color=color, label=label
        )
        ax.bar_label(bars, fmt="%.1f", padding=4, fontsize=9, color=ink)
    ax.set_xticks(range(4), [f"{c:.0%}" for c in rates])
    ax.set_yticks(range(0, 51, 10), [f"{i}%" for i in range(0, 51, 10)])
    ax.set_ylim(0, 50)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e3e9ef")
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors=ink)
    ax.set_xlabel("Reported confidence", labelpad=9, color=ink)
fig.subplots_adjust(top=0.70, bottom=0.23, left=0.07, right=0.98, wspace=0.18)
fig.legend(
    *axes[0].get_legend_handles_labels(),
    loc="lower center",
    ncol=2,
    frameon=False,
    bbox_to_anchor=(0.5, 0.025),
)
fig.savefig(out / "calibration.png", dpi=160)
notes += [
    "## Interpretation",
    "",
    "The 75% group has the largest baseline gap between reported confidence and accuracy. Under the simulated shift, the high-confidence groups make more errors while their fitted estimates remain unchanged.",
    "This single paired simulation illustrates a failure mode. It does not establish a real model's performance or prove calibration helps. Compare policies at equal review capacity across multiple seeds before making a recommendation.",
]
(out / "calibration.md").write_text("\n".join(notes) + "\n", encoding="utf-8")

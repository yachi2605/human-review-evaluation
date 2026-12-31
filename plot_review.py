"""Run after validate_review.py. Writes PNG and vector PDF figures."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

data = Path("report/validation")
out = Path("report/figures")
out.mkdir(exist_ok=True, parents=True)


def read(name):
    with (data / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def key(r):
    return r["scenario"], r["reviewer"], int(r["reviews"])


pairs = {key(r): r for r in read("paired_cost.csv")}
stats = {(*key(r), r["strategy"]): r for r in read("summary.csv")}
assert len(pairs) == 12 and len(stats) == 48
for k, r in pairs.items():
    delta = float(stats[k + ("combined",)]["mean_total_cost"]) - float(
        stats[k + ("impact",)]["mean_total_cost"]
    )
    assert abs(delta - float(r["mean_difference"])) < 0.002
    assert float(r["low95"]) <= delta <= float(r["high95"])

ink, muted, teal, rust = "#162940", "#475d73", "#00756e", "#ae411d"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "text.color": ink,
        "font.size": 11,
        "xtick.color": muted,
        "ytick.color": ink,
        "pdf.fonttype": 42,
    }
)


def frame(num, title, subtitle):
    fig = plt.figure(figsize=(12, 7), facecolor="white")
    fig.text(
        0.055,
        0.932,
        "HUMAN REVIEW    /    SIMULATION     •     " + num,
        color=teal,
        weight="bold",
        size=10,
    )
    fig.text(0.055, 0.855, title, weight="bold", size=22)
    fig.text(0.055, 0.797, subtitle, color=muted, size=12)
    return fig


def save(fig, name):
    fig.text(
        0.055,
        0.045,
        "Synthetic support tickets   •   1,000 per run   •   100 paired seeds (100–199)   •   Costs in fictional units",
        size=10,
        color=muted,
    )
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}", dpi=200)
    plt.close(fig)


fig = frame(
    "01",
    "Which review strategy costs less?",
    "Mean cost difference = combined minus impact-only. Negative values favor combined. Bars show approximate 95% CIs.",
)
for j, (reviewer, title) in enumerate(
    [("imperfect", "Imperfect review"), ("perfect", "Perfect review")]
):
    ax = fig.add_axes([0.146 + j * 0.473, 0.222, 0.37, 0.449])
    ax.set_title(title, loc="left", weight="bold", pad=16)
    ax.set(xlim=(-315, 365), ylim=(-0.55, 5.55), xticks=[-200, -100, 0, 100, 200, 300])
    ax.axhspan(-0.55, 2.5, color="#f1f5f8")
    ax.axvline(0, color=muted, lw=1.2)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=7)
    ax.set_yticks(
        range(5, -1, -1),
        [f"{s}   {b}%" for s in ("Baseline", "Shift") for b in (5, 10, 20)],
    )
    for i, scenario in enumerate(("baseline", "shift")):
        for m, b in enumerate((50, 100, 200)):
            r = pairs[scenario, reviewer, b]
            v, lo, hi = [float(r[f]) for f in ("mean_difference", "low95", "high95")]
            y = 5 - i * 3 - m
            c = teal if v < 0 else rust
            ax.errorbar(
                v, y, xerr=[[v - lo], [hi - v]], fmt="o", color=c, lw=2, capsize=5, ms=7
            )
            ax.text(
                hi + 8 if v > 0 else lo - 8,
                y,
                f"{v:+.2f}",
                ha="left" if v > 0 else "right",
                va="center",
                color=c,
                weight="bold",
                size=10,
            )
fig.text(
    0.055,
    0.106,
    "Percentages are review capacity. The shift raises error probability by 30 points for the 90% and 98% confidence groups.",
    size=10,
)
save(fig, "cost_difference")

fig = frame(
    "02",
    "Preventing more errors can still cost more",
    "100 reviews per 1,000 tickets with imperfect reviewers. Each bar shows the average across 100 runs.",
)
names = ["random", "uncertainty", "impact", "combined"]
labels = ["Random", "Uncertainty", "Impact only", "Combined"]
for j, (metric, title, goal) in enumerate(
    [
        ("mean_net_prevented", "Net errors prevented  ↑", max),
        ("mean_total_cost", "Total cost  ↓", min),
    ]
):
    ax = fig.add_axes([0.196 + j * 0.408, 0.18, 0.353, 0.505])
    ax.set_title(title, loc="left", weight="bold", pad=12)
    ax.set_ylim(-0.6, 8.7)
    ax.set_xlim(0, 37 if j == 0 else 2300)
    ax.axis("off")
    for i, s in enumerate(["baseline", "shift"]):
        vals = [float(stats[s, "imperfect", 100, n][metric]) for n in names]
        if j == 0:
            ax.text(-14, 8.15 - i * 5, s.upper(), color=muted, weight="bold", size=10)
        for k, val in enumerate(vals):
            y = 7.35 - i * 5 - k
            best = val == goal(vals)
            ax.barh(y, val, height=0.54, color=teal if best else "#b6cbd9")
            ax.text(
                val + (0.55 if j == 0 else 32),
                y,
                f"{val:,.2f}",
                va="center",
                color=teal if best else ink,
                weight="bold" if best else "normal",
            )
            if j == 0:
                ax.text(-1, y, labels[k], ha="right", va="center")
fig.text(
    0.055,
    0.106,
    "Teal marks the best mean in each group. Net errors prevented = fixes minus new errors. Cost includes review and remaining errors.",
    size=10,
)
save(fig, "review_tradeoffs")
print("Saved two charts as PNG and PDF in", out)

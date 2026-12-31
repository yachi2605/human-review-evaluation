"""Run beside review_budget.py. Uses only Python's standard library.
Seeds 100–199 exclude exploratory seed 42. Each seed is one paired experiment.
The intervals measure simulation uncertainty in means under fixed assumptions.
"""

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

from review_budget import calibrate, evaluate, sample

OUT = Path("report") / "validation"
SEEDS = range(100, 200)


def save(name, records):
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def run():
    rows = []
    groups = defaultdict(list)
    pairs = defaultdict(dict)
    for seed in SEEDS:
        rates = calibrate(sample(seed * 2))
        for shift in (False, True):
            tickets = sample(seed * 2 + 1, shift)
            before = sum(t.impact for t in tickets if t.wrong)
            for perfect in (False, True):
                for r in evaluate(tickets, rates, perfect):
                    assert r["errors_left"] == r["errors_before"] - r["net_prevented"]
                    assert r["net_prevented"] == r["fixed"] - r["introduced"]
                    if perfect:
                        assert r["introduced"] == 0 and r["fixed"] == r["errors_found"]
                    case = (
                        "shift" if shift else "baseline",
                        "perfect" if perfect else "imperfect",
                        r["reviews"],
                    )
                    name = r["strategy"]
                    record = dict(
                        seed=seed,
                        scenario=case[0],
                        reviewer=case[1],
                        no_review_cost=before,
                        **r,
                    )
                    rows.append(record)
                    groups[case + (name,)].append(record)
                    pairs[case, seed][name] = r["total_cost"]

    assert len(rows) == 4800 and len(groups) == 48 and len(pairs) == 1200
    summary = []
    for (scenario, reviewer, reviews, strategy), group in sorted(groups.items()):
        assert len({x["seed"] for x in group}) == 100
        stats = {
            "scenario": scenario,
            "reviewer": reviewer,
            "reviews": reviews,
            "strategy": strategy,
        }
        for metric in (
            "total_cost",
            "net_prevented",
            "errors_left",
            "fixed",
            "introduced",
            "errors_found",
            "no_review_cost",
        ):
            stats["mean_" + metric] = round(mean(x[metric] for x in group), 3)
        summary.append(stats)

    contrasts = []
    print("Combined minus impact-only cost. Negative favors combined.")
    print("Scenario  Reviewer   Slots    Mean    Approx. 95% CI    Combined wins")
    for case in sorted({case for case, seed in pairs}):
        costs = [pairs[case, seed] for seed in SEEDS]
        differences = [x["combined"] - x["impact"] for x in costs]
        avg = mean(differences)
        # Two-sided Student t critical value for 99 degrees of freedom.
        margin = 1.984217 * stdev(differences) / len(differences) ** 0.5
        wins = sum(d < 0 for d in differences)
        ties = differences.count(0)
        contrasts.append(
            {
                "scenario": case[0],
                "reviewer": case[1],
                "reviews": case[2],
                "mean_difference": round(avg, 3),
                "low95": round(avg - margin, 3),
                "high95": round(avg + margin, 3),
                "combined_wins": wins,
                "ties": ties,
                "impact_wins": 100 - wins - ties,
            }
        )
        print(
            f"{case[0]:9} {case[1]:10} {case[2]:5} {avg:8.2f} "
            f"[{avg - margin:7.2f}, {avg + margin:7.2f}]   {wins}/100"
        )
    OUT.mkdir(parents=True, exist_ok=True)
    save("runs.csv", rows)
    save("summary.csv", summary)
    save("paired_cost.csv", contrasts)
    print("Saved", len(rows), "rows and two summaries in", OUT)


if __name__ == "__main__":
    run()

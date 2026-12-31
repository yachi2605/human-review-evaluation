"""Check paired costs and vary the high-confidence error increase.
Run after validate_review.py. Standard library only.
"""

import csv
import random
from pathlib import Path
from statistics import mean, stdev

from review_budget import Ticket, calibrate, evaluate, sample


def shifted_sample(seed, increase):
    # Match sample() draw order to hold ticket characteristics and draws fixed.
    rng = random.Random(seed)
    rows = []
    for _ in range(1000):
        confidence = rng.choice([0.60, 0.75, 0.90, 0.98])
        impact = rng.choice([1, 1, 1, 5, 5, 20])
        error = 1 - confidence + (increase if confidence >= 0.90 else 0)
        rows.append(
            Ticket(confidence, impact, rng.random() < error, rng.random(), rng.random())
        )
    return rows


def main():
    folder = Path("report/validation")
    with (folder / "runs.csv").open(newline="") as f:
        saved = {
            (int(r["seed"]), r["scenario"], r["strategy"], int(r["reviews"])): r
            for r in csv.DictReader(f)
            if r["reviewer"] == "imperfect"
        }
    assert len(saved) == 2400
    checks = 0
    summary = []
    print("Shift (pp)    50 slots   100 slots   200 slots")
    for points in (0, 5, 10, 15, 20, 25, 30):
        gaps = {b: [] for b in (50, 100, 200)}
        for seed in range(100, 200):
            rates = calibrate(sample(2 * seed))
            rows = shifted_sample(2 * seed + 1, points / 100)
            if points in (0, 30):
                assert rows == sample(2 * seed + 1, shifted=bool(points))
            costs = {}
            for result in evaluate(rows, rates, perfect=False):
                name, budget = result["strategy"], result["reviews"]
                costs[name, budget] = result["total_cost"]
                if points in (0, 30):
                    old = saved[seed, "shift" if points else "baseline", name, budget]
                    for field, value in result.items():
                        if field != "strategy":
                            assert float(old[field]) == value, (
                                seed,
                                name,
                                budget,
                                field,
                            )
                    checks += 1
            for b, differences in gaps.items():
                differences.append(costs["combined", b] - costs["impact", b])
        print(
            f"{points:>5}     " + "".join(f"{mean(ds):12.2f}" for ds in gaps.values())
        )
        for b, ds in gaps.items():
            margin = 1.984217 * stdev(ds) / len(ds) ** 0.5
            summary.append(
                [
                    points,
                    b,
                    round(mean(ds), 3),
                    round(mean(ds) - margin, 3),
                    round(mean(ds) + margin, 3),
                ]
            )
    assert checks == 2400
    with (folder / "sensitivity.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["increase_pp", "reviews", "combined_minus_impact", "low95", "high95"]
        )
        writer.writerows(summary)
    print(f"{checks} saved rows matched. Negative values favor combined.")


if __name__ == "__main__":
    main()

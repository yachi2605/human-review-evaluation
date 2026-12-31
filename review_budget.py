"""Local simulation for OpenAI Cookbook issue 3954. No model or API calls.
Run python3 review_budget.py --help for options. All costs are fictional.
"""

import argparse
import csv
import random
from typing import NamedTuple


class Ticket(NamedTuple):
    confidence: float
    impact: int
    wrong: bool
    review_draw: float
    tie_break: float


def sample(seed, shifted=False):
    """In the stress test, high-confidence predictions become less reliable."""
    rng = random.Random(seed)
    rows = []
    for _ in range(1000):
        confidence = rng.choice([0.60, 0.75, 0.90, 0.98])
        impact = rng.choice([1, 1, 1, 5, 5, 20])
        p_error = 1 - confidence
        if shifted and confidence >= 0.90:
            p_error += 0.30
        rows.append(
            Ticket(
                confidence, impact, rng.random() < p_error, rng.random(), rng.random()
            )
        )
    return rows


def calibrate(rows):
    # Smoothed empirical error frequency per confidence level.
    rates = {}
    for level in sorted({r.confidence for r in rows}):
        group = [r for r in rows if r.confidence == level]
        rates[level] = (sum(r.wrong for r in group) + 1) / (len(group) + 2)
    return rates


def evaluate(rows, rates, perfect):
    # The ranking sees only pre-review signals. Use shared random tie breaks.
    rules = {
        "random": lambda r: r.tie_break,
        "uncertainty": lambda r: 1 - r.confidence,
        "impact": lambda r: r.impact,
        "combined": lambda r: rates[r.confidence] * r.impact,
    }
    for name, score in rules.items():
        ranked = sorted(rows, key=lambda r: (score(r), r.tie_break), reverse=True)
        for budget in (50, 100, 200):
            chosen = ranked[:budget]
            # The same ticket has the same reviewer outcome for every policy.
            # Review fixes 80% of errors and spoils 5% of correct decisions in expectation.
            fixed = [r for r in chosen if r.wrong and (perfect or r.review_draw < 0.8)]
            added = [
                r
                for r in chosen
                if not r.wrong and not perfect and r.review_draw < 0.05
            ]
            before = sum(r.wrong for r in rows)
            net = len(fixed) - len(added)
            cost = (
                sum(r.impact for r in rows if r.wrong)
                - sum(r.impact for r in fixed)
                + sum(r.impact for r in added)
                + 0.25 * budget
            )
            yield {
                "strategy": name,
                "reviews": budget,
                "errors_before": before,
                "errors_found": sum(r.wrong for r in chosen),
                "fixed": len(fixed),
                "introduced": len(added),
                "net_prevented": net,
                "errors_left": before - net,
                "total_cost": cost,
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--perfect", action="store_true", help="Correct every reviewed ticket"
    )
    parser.add_argument(
        "--shift", action="store_true", help="Stress-test confidence drift"
    )
    args = parser.parse_args()
    rates = calibrate(sample(2 * args.seed))
    # Independent calibration and evaluation samples for the default positive seeds.
    rows = sample(2 * args.seed + 1, args.shift)
    results = list(evaluate(rows, rates, args.perfect))
    path = f"results_{args.seed}_{'shift' if args.shift else 'base'}_{'perfect' if args.perfect else 'human'}.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(
        "Simulated tickets: 1000 | Errors before review:", results[0]["errors_before"]
    )
    print("Strategy      Reviews  Found  Fixed  Added   Net  Left     Cost")
    for r in sorted(results, key=lambda x: x["reviews"]):
        print(
            "{strategy:13} {reviews:7} {errors_found:6} {fixed:6} {introduced:6}"
            " {net_prevented:5} {errors_left:5} {total_cost:8.2f}".format(**r)
        )
    print("Saved", path)


if __name__ == "__main__":
    main()

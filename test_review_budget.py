"""Offline regression tests. Run with python -m unittest -v or pytest."""

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import review_budget
from check_assumptions import shifted_sample
from review_budget import Ticket, calibrate, evaluate, sample


def scores(rows, rates, perfect=False):
    return {(r["strategy"], r["reviews"]): r for r in evaluate(rows, rates, perfect)}


class TestReviewBudget(unittest.TestCase):
    def test_seed_reproducibility(self):
        self.assertEqual(sample(85), sample(85))
        self.assertNotEqual(sample(84), sample(85))

    def test_shift_preserves_ticket_pairing(self):
        baseline, shifted = sample(85), sample(85, True)
        self.assertNotEqual(baseline, shifted)
        for a, b in zip(baseline, shifted, strict=True):
            self.assertEqual(a._replace(wrong=b.wrong), b)
            if a.confidence < 0.90:
                self.assertEqual(a.wrong, b.wrong)
            self.assertFalse(a.wrong and not b.wrong)

    def test_sensitivity_endpoints(self):
        for seed in (85, 201, 399):
            self.assertEqual(shifted_sample(seed, 0), sample(seed))
            self.assertEqual(shifted_sample(seed, 0.30), sample(seed, True))

    def test_calibration_smoothing_by_group(self):
        rows = [Ticket(0.6, 1, True, 0.1, 0.2)] * 2 + [Ticket(0.9, 5, False, 0.2, 0.1)]
        self.assertEqual(calibrate(rows), {0.6: 3 / 4, 0.9: 1 / 3})

    def test_each_policy_uses_each_budget_once(self):
        rows = list(evaluate(sample(85), calibrate(sample(84)), False))
        expected = {
            (p, b)
            for p in ("random", "impact", "combined", "uncertainty")
            for b in (50, 100, 200)
        }
        self.assertCountEqual([(r["strategy"], r["reviews"]) for r in rows], expected)

    def test_rankings_choose_distinct_groups(self):
        # Four cohorts of 50. Every decision is wrong, so its impact is observable
        # through the savings from perfect review. Combined prioritizes 5 * 0.25.
        rows = []
        for confidence, impact, tie in [
            (0.60, 1, 0.1),
            (0.75, 5, 0.2),
            (0.98, 20, 0.3),
            (0.90, 2, 0.9),
        ]:
            rows.extend([Ticket(confidence, impact, True, 0.5, tie)] * 50)
        rates = {0.60: 0.40, 0.75: 0.25, 0.90: 0.10, 0.98: 0.02}
        results = scores(rows, rates, perfect=True)
        for policy, impact in {
            "random": 2,
            "uncertainty": 1,
            "impact": 20,
            "combined": 5,
        }.items():
            self.assertEqual(
                results[policy, 50]["total_cost"], 1400 - 50 * impact + 12.5
            )

    def test_cost_includes_missed_and_introduced_errors(self):
        # At the threshold, a draw of 0.80 misses a fix and 0.05 avoids a new error.
        rows = [
            Ticket(0.75, 20, True, 0.79, 0.1),
            Ticket(0.75, 5, True, 0.80, 0.2),
            Ticket(0.75, 1, False, 0.04, 0.3),
            Ticket(0.75, 20, False, 0.05, 0.4),
        ]
        rows += [Ticket(0.75, 1, False, 0.9, 0.5)] * 196
        r = scores(rows, {0.75: 0.25})["combined", 200]
        self.assertEqual((r["fixed"], r["introduced"], r["net_prevented"]), (1, 1, 0))
        self.assertEqual(r["errors_left"], 2)
        self.assertEqual(r["total_cost"], 5 + 1 + 200 * 0.25)

    def test_review_can_make_results_worse(self):
        rows = [Ticket(0.9, 5, False, 0.01, 0.5)] * 200
        r = scores(rows, {0.9: 0.1})["impact", 50]
        self.assertEqual(r["net_prevented"], -50)
        self.assertEqual(r["total_cost"], 262.5)

    def test_perfect_review_keeps_selection_and_fixes_found_errors(self):
        rows, rates = sample(85), calibrate(sample(84))
        human = scores(rows, rates)
        for key, r in scores(rows, rates, True).items():
            self.assertEqual(r["errors_found"], human[key]["errors_found"])
            self.assertEqual(r["fixed"], r["errors_found"])
            self.assertEqual(r["introduced"], 0)
            self.assertLessEqual(r["total_cost"], human[key]["total_cost"])

    def test_seed_42_reference_results(self):
        rates = calibrate(sample(84))
        for shift, before, combined, impact in [
            (False, 199, 593, 793),
            (True, 330, 1328, 1228),
        ]:
            rows = sample(85, shift)
            self.assertEqual(sum(t.wrong for t in rows), before)
            results = scores(rows, rates)
            self.assertEqual(results["combined", 100]["total_cost"], combined)
            self.assertEqual(results["impact", 100]["total_cost"], impact)

    def test_cli_writes_csv_in_isolated_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(review_budget.__file__).resolve()
            subprocess.run(
                [sys.executable, str(script), "--shift", "--perfect"],
                cwd=folder,
                check=True,
                capture_output=True,
            )
            with (Path(folder) / "results_42_shift_perfect.csv").open(
                newline=""
            ) as stream:
                records = list(csv.DictReader(stream))
            self.assertEqual(len(records), 12)
            self.assertTrue(
                all(
                    r["errors_before"] == "330" and r["introduced"] == "0"
                    for r in records
                )
            )


if __name__ == "__main__":
    unittest.main()

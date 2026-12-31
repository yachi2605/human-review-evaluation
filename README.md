# Which 100 of 1,000 support tickets should a person review?

A support team can review only 10% of its automated decisions. Should it check the least confident predictions, the most expensive potential mistakes, or a combination of both?

In this simulation, **reviewing the least confident predictions prevented the most errors**. The lowest-cost strategy depended on how reliable the confidence scores were. Combining estimated error probability with impact worked best at baseline. When high-confidence decisions became less reliable, prioritizing impact alone cost less.

[Explore the notebook](human_review_evaluation.ipynb) · [Reproduce the results](#reproduce-the-results) · [Read the proposal](https://github.com/openai/openai-cookbook/issues/3954)

## Results at 10% review capacity

Each row averages 100 simulated batches of 1,000 tickets with 100 reviews per batch. Reviewers sometimes miss mistakes or introduce new ones. Costs are fictional units. Higher net errors prevented and lower cost are better.

| Review first | Baseline net errors prevented | Baseline cost | Shifted net errors prevented | Shifted cost |
|---|---:|---:|---:|---:|
| Random tickets | 11.77 | 1,017.83 | 23.73 | 1,793.66 |
| Lowest confidence | **28.71** | 927.77 | **28.71** | 1,772.25 |
| Highest impact | 12.01 | 844.99 | 25.13 | **1,427.07** |
| Estimated error probability × impact | 22.16 | **680.39** | 24.05 | 1,487.07 |

![Mean mistakes prevented and total cost for all four policies under baseline and shifted conditions](report/figures/review_tradeoffs.png)

Why does the uncertainty strategy prevent exactly 28.71 errors in both columns? It selects the same low-confidence tickets in these paired runs. The stress test changes outcomes only in the two highest confidence groups.

## How much does capacity matter?

The comparison below subtracts impact-only cost from combined cost within each batch. Negative differences favor the combined strategy. Brackets show approximate 95% confidence intervals for the mean difference with imperfect reviewers.

| Reviews per 1,000 | Baseline difference | Shifted difference |
|---:|---:|---:|
| 50 | −151.00 [−162.74, −139.26] | −26.00 [−40.91, −11.09] |
| 100 | −164.60 [−179.09, −150.11] | +60.00 [+40.33, +79.67] |
| 200 | −113.90 [−123.47, −104.33] | +167.20 [+147.63, +186.77] |

![Paired differences in cost at three review budgets for imperfect and perfect reviewers](report/figures/cost_difference.png)

With 50 slots under the shift, combined ranking saved 26 units on average but beat impact-only in just 59 of 100 runs. The size of a saving and how often it occurs answer different questions.

A separate sensitivity analysis increases error probability in five-point steps. With 100 slots, the mean changes sign between 20 and 25 percentage points of drift. The interval at 20 points includes zero. These values describe the simulation and should not be used as operational thresholds.

## Reproduce the results

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). Run the commands from the repository root. The simulation needs no API key, GPU or customer data.

### Interactive notebook

```bash
uv sync --frozen
uv run --frozen jupyter lab human_review_evaluation.ipynb
```

Choose **Restart Kernel and Run All Cells**. The notebook contains its own simulation and plotting code and leaves the CSV files unchanged.

### Command-line workflow

```bash
uv run --frozen python review_budget.py
uv run --frozen python review_budget.py --shift
uv run --frozen python calibration_report.py
uv run --frozen python validate_review.py
uv run --frozen python check_assumptions.py
uv run --frozen python plot_review.py
```

Add `--perfect` to either single-run command to model a reviewer who always corrects errors. The default seed of 42 illustrates a single batch. The summary tables use fresh seeds 100–199.

| Output | What to inspect |
|---|---|
| [Calibration report](report/calibration.md) | Estimated and observed error rates by confidence group |
| `report/validation/runs.csv` | 4,800 policy evaluations across 100 seeds, two conditions, two reviewer settings, three budgets and four strategies |
| `report/validation/summary.csv` | Mean outcomes for 48 combinations, including the cost of skipping review |
| `report/validation/paired_cost.csv` | 12 paired comparisons with intervals, wins and ties |
| `report/validation/sensitivity.csv` | 21 comparisons across seven levels of drift and three budgets |
| `report/figures/` | PNG and PDF versions of both figures |

The validation CSVs are generated locally. Run validation before the sensitivity and plotting scripts.

## Experiment design

- **Tickets.** Each synthetic record represents an automated decision. Confidence takes one of four values, 60%, 75%, 90% or 98%. Error impact is independently drawn from 1, 5 or 20 units. Baseline error probability equals one minus confidence.
- **Calibration.** Each seed uses 1,000 separate calibration tickets. Within each confidence group, the estimated error rate is `(errors + 1) / (tickets + 2)`. Selection uses only information available before review.
- **Stress test.** A 30-percentage-point increase raises error probability from 10% to 40% in the 90% group and from 2% to 32% in the 98% group. Estimates stay frozen. This deliberately tests stale confidence scores.
- **Reviewers.** An imperfect reviewer corrects an error with probability 80% and spoils a correct decision with probability 5%. A perfect reviewer fixes every selected mistake. Policies share the same ticket-level random draws.
- **Scoring.** Net errors prevented equals errors fixed minus errors introduced. Total cost equals the impact of all remaining errors plus 0.25 units per review. All policies fill every slot, so the fee cancels when comparing equal budgets.
- **Uncertainty.** The independent unit is the seed. Each interval uses the mean paired cost difference plus or minus 1.984 times its standard error across 100 seeds. Intervals are pointwise and cover simulation variability under the stated assumptions.

## Limits and next experiment

No language model or human reviewer was evaluated. Real queues may have unequal review times, mandatory escalations and reviewer performance that varies by case type. Before adopting a policy, estimate these effects from separately labeled decisions and validate on later cases.

The combined strategy ranks expected automated loss. It ignores the possibility that review itself causes harm. A useful next experiment would rank by expected savings from review, using the probability of correcting an error and the probability of introducing one. That policy has not been tested here.

## Project context

Yachi Darji developed this independent prototype for [OpenAI Cookbook proposal #3954](https://github.com/openai/openai-cookbook/issues/3954). Feedback from [decollibus10](https://github.com/openai/openai-cookbook/issues/3954#issuecomment-8214870434) motivated the drift experiment, and [svsd-0001](https://github.com/openai/openai-cookbook/issues/3954#issuecomment-8219417439) highlighted reviewer-introduced mistakes. AI assistance was used for code, analysis and documentation.

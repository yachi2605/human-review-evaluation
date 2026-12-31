# Review budget experiment

The calibration set uses seed 84. Both evaluations use seed 85 so the same tickets can be compared.
Baseline error probability equals one minus confidence. The stress test adds 30 percentage points to error probability for the 90% and 98% groups.
Estimated error uses (mistakes + 1) / (group size + 2) on the separate calibration set.
Expected calibration error (ECE) is the average absolute gap between predicted and observed error rates, weighted by group size.

![Error rates](calibration.png)

## Baseline

| Confidence | Tickets | Errors | Observed error | Estimated error |
|---:|---:|---:|---:|---:|
| 60% | 227 | 87 | 38.33% | 40.68% |
| 75% | 275 | 80 | 29.09% | 26.75% |
| 90% | 264 | 24 | 9.09% | 8.92% |
| 98% | 234 | 8 | 3.42% | 0.77% |

Baseline • Raw ECE 2.08% • Fitted ECE 1.84%

Accuracy 80.1%

## Confidence drift

| Confidence | Tickets | Errors | Observed error | Estimated error |
|---:|---:|---:|---:|---:|
| 60% | 227 | 87 | 38.33% | 40.68% |
| 75% | 275 | 80 | 29.09% | 26.75% |
| 90% | 264 | 95 | 35.98% | 8.92% |
| 98% | 234 | 68 | 29.06% | 0.77% |

Confidence drift • Raw ECE 14.70% • Fitted ECE 14.94%

Accuracy 67.0%

## Interpretation

The 75% group has the largest baseline gap between reported confidence and accuracy. Under the simulated shift, the high-confidence groups make more errors while their fitted estimates remain unchanged.
This single paired simulation illustrates a failure mode. It does not establish a real model's performance or prove calibration helps. Compare policies at equal review capacity across multiple seeds before making a recommendation.

| Scenario | Group size | Random rules | Draw p50 (ms) | Draw p99 (ms) | Repair p50 (ms) | Repair p99 (ms) | Method |
|---|---|---|---|---|---|---|---|
| Couples + 2% random | 10 | 2% | 0.03 | 0.15 | 0.02 | 0.04 | rejection |
| Couples + 2% random | 100 | 2% | 0.84 | 5.68 | 0.21 | 0.35 | rejection |
| Couples + 2% random | 1,000 | 2% | 27.07 | 46.05 | 9.36 | 14.72 | swap_mcmc |
| Couples + 2% random | 5,000 | 2% | 360.14 | 390.74 | 338.54 | 502.58 | swap_mcmc |
| Dense (adversarial) | 1,000 | 60% | 682.21 | 694.52 | 367.70 | 372.50 | matching_mcmc |

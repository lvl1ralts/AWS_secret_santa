# AWS Secret Santa

A Christmas gift exchange for friends in different cities: set a budget, share wishlists privately,
and tell each person who they drew. Built on AWS for WeMakeDevs Winter Hacks 2026.

**Try it live:** https://main.d84usjxlqtbkr.amplifyapp.com (Engine Lab: https://main.d84usjxlqtbkr.amplifyapp.com/lab)

**Status:** engine, AWS backend and website all live; 14/14 live AWS checks pass. API: https://uk1o6kjwbe.execute-api.ap-south-1.amazonaws.com/health See the [project log](docs/LOG.md) for every decision and update.

## Results so far

**Stress test: 100,000 random and adversarial groups, 0 failures** (run on GitHub Actions, [raw results](docs/results/stress.json)):
- 72,866 valid draws, every one independently verified
- 27,134 impossible groups, every explanation verified
- 121,111 dropout repairs, all valid; 80% changed exactly one assignment; small-group repairs proven minimal by brute force

**Speed** (couples + 2% random rules, [full table](docs/results/benchmark.md)):

| Group size | Draw p99 | Repair p99 |
|---|---|---|
| 100 | 5.7 ms | 0.4 ms |
| 1,000 | 46 ms | 14.7 ms |
| 5,000 | 391 ms | 503 ms |

## Docs
- [Requirements](docs/01-requirements.md)
- [Design](docs/02-design.md)
- [Implementation plan](docs/03-implementation-plan.md)
- [Test plan](docs/04-test-plan.md)
- [Deployment](docs/05-deployment.md)
- [Demo video + submission guide](docs/06-demo-and-submission-guide.md)

## The hard parts we're solving
1. **A valid draw when some pairs are off-limits**: always find one if it exists, explain why if it doesn't, and keep it fair.
2. **A late dropout without revealing assignments**: repair the draw with the fewest changes, and nobody (not even the organiser) learns who drew whom.

# AWS Secret Santa

A Christmas gift exchange for friends in different cities: set a budget, share wishlists privately,
and tell each person who they drew. Built on AWS for WeMakeDevs Winter Hacks 2026.

**Status:** draw engine done and tested (M1). Building the AWS backend next. See the [project log](docs/LOG.md) for every decision and update.

## Docs
- [Requirements](docs/01-requirements.md)
- [Design](docs/02-design.md)
- [Implementation plan](docs/03-implementation-plan.md)
- [Test plan](docs/04-test-plan.md)
- [Deployment](docs/05-deployment.md)

## The hard parts we're solving
1. **A valid draw when some pairs are off-limits**: always find one if it exists, explain why if it doesn't, and keep it fair.
2. **A late dropout without revealing assignments**: repair the draw with the fewest changes, and nobody (not even the organiser) learns who drew whom.

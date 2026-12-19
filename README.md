# AWS Secret Santa

A Christmas gift exchange for friends in different cities: set a budget, share wishlists privately,
and tell each person who they drew. Built on AWS for WeMakeDevs Winter Hacks 2026.

**Status:** planning. See the [project log](docs/LOG.md) for every decision and update.

## The hard parts we're solving
1. **A valid draw when some pairs are off-limits**: always find one if it exists, explain why if it doesn't, and keep it fair.
2. **A late dropout without revealing assignments**: repair the draw with the fewest changes, and nobody (not even the organiser) learns who drew whom.

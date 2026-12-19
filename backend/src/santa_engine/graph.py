"""Index-based view of a Problem: who may draw whom.

The allowed graph is never built in full unless a solver needs it. For typical groups
(few rules) everything works from the small blocked sets instead.
"""

from __future__ import annotations

from .model import Problem


class Graph:
    __slots__ = ("ids", "n", "index", "blocked")

    def __init__(self, problem: Problem):
        self.ids: tuple[str, ...] = problem.members
        self.n: int = len(self.ids)
        self.index: dict[str, int] = {m: i for i, m in enumerate(self.ids)}
        self.blocked: list[set[int]] = [set() for _ in range(self.n)]
        for pair in problem.blocked:
            a, b = (self.index[x] for x in pair)
            self.blocked[a].add(b)
            self.blocked[b].add(a)

    def allowed(self, giver: int, receiver: int) -> bool:
        return giver != receiver and receiver not in self.blocked[giver]

    def degree(self, u: int) -> int:
        """How many people u may draw (the graph is symmetric, so also how many may draw u)."""
        return self.n - 1 - len(self.blocked[u])

    def min_degree(self) -> int:
        return min(self.degree(u) for u in range(self.n))

    def avg_blocks(self) -> float:
        return sum(len(b) for b in self.blocked) / self.n

    def neighbors(self, u: int) -> list[int]:
        bl = self.blocked[u]
        return [v for v in range(self.n) if v != u and v not in bl]

    def adjacency(self) -> list[list[int]]:
        return [self.neighbors(u) for u in range(self.n)]

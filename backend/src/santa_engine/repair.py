"""Repairing a draw when someone leaves (or joins) after it, with the fewest changes.

Both cases reduce to one question: there is a giver with nobody to buy for and a receiver
with no Santa. Find the shortest chain of reassignments that connects them:

    free giver -> takes r1 (its old giver g1 is now free) -> g1 takes r2 -> ... -> gk takes the free receiver

A breadth-first search over givers finds the shortest chain, which is provably the minimum
number of changed assignments (any other valid repair contains such a chain plus extra
cycles that can be undone).
"""

from __future__ import annotations

import random
import time
from collections import deque

from .feasibility import check
from .graph import Graph
from .model import InfeasibleError, Problem, RepairResult
from .sampling import default_rng
from .verify import verify_draw


def remove_member(
    problem: Problem, assignment: dict[str, str], leaver: str, rng: random.Random | None = None
) -> RepairResult:
    rng = rng or default_rng()
    t0 = time.perf_counter()
    _require_valid(problem, assignment)
    remaining = problem.without(leaver)  # raises if the group would drop below 2 people

    santa = next(g for g, r in assignment.items() if r == leaver)
    orphan = assignment[leaver]  # the person who just lost their Santa

    g = Graph(remaining)
    perm = [-1] * g.n
    for giver, receiver in assignment.items():
        if giver != leaver and receiver != leaver:
            perm[g.index[giver]] = g.index[receiver]

    path = _close_gap(g, perm, g.index[santa], g.index[orphan], rng)
    if path is None:
        cert = check(remaining)
        if cert is None:
            raise RuntimeError("internal error: no repair path but the group is feasible")
        raise InfeasibleError(cert)

    new_assignment = {g.ids[i]: g.ids[perm[i]] for i in range(g.n)}
    _require_valid(remaining, new_assignment, internal=True)
    changed = tuple(g.ids[i] for i in path)
    return RepairResult(new_assignment, changed, (time.perf_counter() - t0) * 1000)


def add_member(
    problem: Problem, assignment: dict[str, str], newcomer: str, rng: random.Random | None = None
) -> RepairResult:
    """`problem` already includes the newcomer; `assignment` covers everyone else."""
    rng = rng or default_rng()
    t0 = time.perf_counter()
    if newcomer not in problem.members:
        raise ValueError(f"unknown member: {newcomer}")
    _require_valid(problem.without(newcomer), assignment)

    g = Graph(problem)
    perm = [-1] * g.n
    for giver, receiver in assignment.items():
        perm[g.index[giver]] = g.index[receiver]

    y = g.index[newcomer]
    path = _close_gap(g, perm, y, y, rng)  # newcomer needs both a receiver and a Santa
    if path is None:
        cert = check(problem)
        if cert is None:
            raise RuntimeError("internal error: no insertion path but the group is feasible")
        raise InfeasibleError(cert)

    new_assignment = {g.ids[i]: g.ids[perm[i]] for i in range(g.n)}
    _require_valid(problem, new_assignment, internal=True)
    changed = tuple(g.ids[i] for i in path if i != y)
    return RepairResult(new_assignment, changed, (time.perf_counter() - t0) * 1000)


def _close_gap(g: Graph, perm: list[int], free_giver: int, free_receiver: int, rng: random.Random):
    """Shortest alternating chain from free_giver to free_receiver. Mutates perm on success.

    Returns the list of givers whose receiver changed, or None if no chain exists.
    """
    n = g.n
    blocked = g.blocked
    santa_of = [-1] * n
    for giver in range(n):
        if perm[giver] != -1:
            santa_of[perm[giver]] = giver

    def can_take(giver: int, receiver: int) -> bool:
        return giver != receiver and receiver not in blocked[giver]

    parent: dict[int, tuple[int, int]] = {}
    seen = {free_giver}
    q = deque([free_giver])
    goal = -1
    while q:
        u = q.popleft()
        if can_take(u, free_receiver):
            goal = u
            break
        order = list(range(n))
        rng.shuffle(order)
        for r in order:
            if r == free_receiver or not can_take(u, r):
                continue
            nxt = santa_of[r]
            if nxt == -1 or nxt in seen:
                continue
            seen.add(nxt)
            parent[nxt] = (u, r)
            q.append(nxt)
    if goal == -1:
        return None

    changed = [goal]
    perm[goal] = free_receiver
    cur = goal
    while cur != free_giver:
        prev, r = parent[cur]
        perm[prev] = r
        changed.append(prev)
        cur = prev
    changed.reverse()
    return changed


def _require_valid(problem: Problem, assignment: dict[str, str], internal: bool = False) -> None:
    errors = verify_draw(problem, assignment)
    if errors:
        if internal:
            raise RuntimeError(f"internal error, repair failed verification: {errors[:3]}")
        raise ValueError(f"the existing draw isn't valid for this group: {errors[:3]}")

"""Does a valid draw exist? If not, explain why and suggest which rule to drop."""

from __future__ import annotations

import random

from .graph import Graph
from .matching import hall_violator, hopcroft_karp
from .model import Certificate, Problem

MAX_SUGGESTION_CANDIDATES = 40
MAX_SUGGESTIONS = 5


def fast_path_feasible(g: Graph) -> bool:
    """If everyone may draw at least n/2 people, a valid draw is guaranteed (Hall's theorem)."""
    return 2 * g.min_degree() >= g.n


def max_matching(g: Graph, rng: random.Random | None = None):
    adj = g.adjacency()
    if rng is not None:
        for row in adj:
            rng.shuffle(row)
    match_l, match_r = hopcroft_karp(g.n, adj, rng)
    return adj, match_l, match_r


def is_feasible(problem: Problem) -> bool:
    g = Graph(problem)
    if fast_path_feasible(g):
        return True
    _, match_l, _ = max_matching(g)
    return all(v != -1 for v in match_l)


def check(problem: Problem) -> Certificate | None:
    """None if a valid draw exists, otherwise a Certificate explaining why not."""
    g = Graph(problem)
    if fast_path_feasible(g):
        return None
    adj, match_l, match_r = max_matching(g)
    if all(v != -1 for v in match_l):
        return None
    s_idx, n_idx = hall_violator(g.n, adj, match_l, match_r)
    people = tuple(g.ids[i] for i in s_idx)
    options = tuple(g.ids[i] for i in n_idx)
    return Certificate(people, options, _suggest(problem, g, s_idx, n_idx))


def _suggest(problem: Problem, g: Graph, s_idx: list[int], n_idx: list[int]) -> tuple[tuple[str, str], ...]:
    """Blocked pairs between S and people outside N(S) whose removal alone fixes the draw."""
    outside = set(range(g.n)) - set(n_idx)
    candidates: list[frozenset[str]] = []
    for s in s_idx:
        for t in sorted(g.blocked[s] & outside):
            pair = frozenset((g.ids[s], g.ids[t]))
            if pair not in candidates:
                candidates.append(pair)
            if len(candidates) >= MAX_SUGGESTION_CANDIDATES:
                break
        if len(candidates) >= MAX_SUGGESTION_CANDIDATES:
            break

    fixes: list[tuple[str, str]] = []
    for pair in candidates:
        trial = Problem(problem.members, problem.blocked - {pair})
        if is_feasible(trial):
            a, b = sorted(pair)
            fixes.append((a, b))
            if len(fixes) >= MAX_SUGGESTIONS:
                break
    return tuple(fixes)

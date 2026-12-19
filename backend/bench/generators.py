"""Random and adversarial groups for stress testing and benchmarks."""

from __future__ import annotations

import itertools
import random

from santa_engine import Problem

FAMILIES = ("sparse", "couples_families", "dense", "near_infeasible", "tiny")


def _ids(n: int) -> list[str]:
    return [f"p{i}" for i in range(n)]


def random_pairs(n: int, p: float, rnd: random.Random) -> set[tuple[int, int]]:
    """About p * n(n-1)/2 distinct random pairs, without looping over every pair."""
    total = n * (n - 1) // 2
    k = min(total, round(p * total))
    if k == 0:
        return set()
    if k > total // 2:  # dense: list everything and sample
        return set(rnd.sample(list(itertools.combinations(range(n), 2)), k))
    out: set[tuple[int, int]] = set()
    while len(out) < k:
        a, b = rnd.randrange(n), rnd.randrange(n)
        if a != b:
            out.add((min(a, b), max(a, b)))
    return out


def _size(rnd: random.Random, lo: int, hi: int) -> int:
    """Skewed towards small groups (like real life) while still covering big ones."""
    if hi <= lo:
        return lo
    return int(round(lo * (hi / lo) ** rnd.random())) if lo > 0 else rnd.randint(lo, hi)


def _build(n: int, pairs: set[tuple[int, int]]) -> Problem:
    ids = _ids(n)
    return Problem.build(ids, [(ids[a], ids[b]) for a, b in pairs])


def sparse(rnd: random.Random, max_n: int) -> Problem:
    n = _size(rnd, 2, max_n)
    return _build(n, random_pairs(n, rnd.choice([0.0, 0.01, 0.05]), rnd))


def couples_families(rnd: random.Random, max_n: int) -> Problem:
    n = _size(rnd, 4, max(4, max_n))
    order = list(range(n))
    rnd.shuffle(order)
    pairs: set[tuple[int, int]] = set()
    i = 0
    while i < n:
        size = rnd.choice([1, 2, 2, 2, 3, 4, 5])  # singles, couples, families
        group = order[i:i + size]
        for a, b in itertools.combinations(group, 2):
            pairs.add((min(a, b), max(a, b)))
        i += size
    return _build(n, pairs)


def dense(rnd: random.Random, max_n: int) -> Problem:
    n = _size(rnd, 2, min(max_n, 400))
    return _build(n, random_pairs(n, rnd.choice([0.3, 0.6, 0.9]), rnd))


def near_infeasible(rnd: random.Random, max_n: int) -> Problem:
    n = _size(rnd, 3, min(max_n, 400))
    pairs: set[tuple[int, int]] = set()
    if rnd.random() < 0.5:
        # one person may draw exactly one other person
        who = rnd.randrange(n)
        keep = rnd.choice([x for x in range(n) if x != who])
        for x in range(n):
            if x not in (who, keep):
                pairs.add((min(who, x), max(who, x)))
    else:
        # a big clique blocked internally; infeasible once it's bigger than n/2
        size = min(n, n // 2 + rnd.choice([0, 1, 1, 2]))
        clique = rnd.sample(range(n), size)
        for a, b in itertools.combinations(clique, 2):
            pairs.add((min(a, b), max(a, b)))
    return _build(n, pairs)


def tiny(rnd: random.Random, max_n: int) -> Problem:
    n = rnd.choice([2, 3, 4])
    all_pairs = list(itertools.combinations(range(n), 2))
    return _build(n, {p for p in all_pairs if rnd.random() < 0.5})


GENERATORS = {
    "sparse": sparse,
    "couples_families": couples_families,
    "dense": dense,
    "near_infeasible": near_infeasible,
    "tiny": tiny,
}


def generate(family: str, rnd: random.Random, max_n: int = 1000) -> Problem:
    return GENERATORS[family](rnd, max_n)

"""Every valid draw should be equally likely on the normal (rejection sampling) path."""

import math
import random
from collections import Counter

from santa_engine import Problem, draw

from .conftest import all_valid_draws


def chi_square_p_value(observed: list[int], expected: float) -> float:
    """Upper-tail p-value via the Wilson-Hilferty approximation (no scipy needed)."""
    k = len(observed) - 1
    stat = sum((o - expected) ** 2 / expected for o in observed)
    z = ((stat / k) ** (1 / 3) - (1 - 2 / (9 * k))) / math.sqrt(2 / (9 * k))
    return 0.5 * math.erfc(z / math.sqrt(2))


def test_draws_are_uniform():
    p = Problem.build(["a", "b", "c", "d", "e"], [("a", "b"), ("c", "d")])
    valid = all_valid_draws(p)
    keys = [tuple(sorted(d.items())) for d in valid]
    rnd = random.Random(2026)
    runs = 20000
    counts: Counter = Counter()
    for _ in range(runs):
        result = draw(p, rnd)
        assert result.method == "rejection"
        counts[tuple(sorted(result.assignment.items()))] += 1
    assert set(counts) <= set(keys)
    observed = [counts[k] for k in keys]
    p_value = chi_square_p_value(observed, runs / len(keys))
    assert p_value > 0.001, f"draws look biased (p={p_value:.5f})"

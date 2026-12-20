"""Every valid draw should be equally likely on the normal (rejection sampling) path."""

import math
import random
from collections import Counter

from santa_engine import Problem, draw

from .conftest import all_valid_draws


def chi_square_stats(observed: list[int], expected: float) -> tuple[float, int, float]:
    """Return (chi2_stat, degrees_of_freedom, upper-tail p-value) via Wilson-Hilferty."""
    k = len(observed) - 1
    stat = sum((o - expected) ** 2 / expected for o in observed)
    z = ((stat / k) ** (1 / 3) - (1 - 2 / (9 * k))) / math.sqrt(2 / (9 * k))
    return stat, k, 0.5 * math.erfc(z / math.sqrt(2))


def chi_square_p_value(observed: list[int], expected: float) -> float:
    """Upper-tail p-value via the Wilson-Hilferty approximation (no scipy needed)."""
    return chi_square_stats(observed, expected)[2]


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
    expected = runs / len(keys)
    stat, dof, p_value = chi_square_stats(observed, expected)
    print(
        f"\nFairness chi-square test (rejection sampling, seed=2026):\n"
        f"  group: 5 people, 2 blocked pairs -> {len(keys)} valid draws\n"
        f"  samples: {runs:,}  expected/draw: {expected:.2f}\n"
        f"  observed range: {min(observed)}..{max(observed)}\n"
        f"  chi-square: {stat:.3f}  dof: {dof}  p-value: {p_value:.4f} (threshold > 0.001)\n"
        f"  result: {'PASS' if p_value > 0.001 else 'FAIL'}"
    )
    assert p_value > 0.001, f"draws look biased (p={p_value:.5f})"

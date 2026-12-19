import itertools
import os
import random

from hypothesis import HealthCheck, settings
from hypothesis import strategies as st

from santa_engine import Problem

settings.register_profile(
    "quick", max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow]
)
settings.register_profile(
    "ci", max_examples=1500, deadline=None, suppress_health_check=[HealthCheck.too_slow]
)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "quick"))


def make_problem(n: int, density: float, seed: int) -> Problem:
    rnd = random.Random(seed)
    members = [f"m{i}" for i in range(n)]
    blocked = [p for p in itertools.combinations(members, 2) if rnd.random() < density]
    return Problem.build(members, blocked)


@st.composite
def small_problems(draw, max_n: int = 7):
    """Small groups: brute force can enumerate every possible draw."""
    n = draw(st.integers(2, max_n))
    density = draw(st.sampled_from([0.0, 0.1, 0.25, 0.4, 0.6, 0.8]))
    seed = draw(st.integers(0, 2**32 - 1))
    return make_problem(n, density, seed)


@st.composite
def medium_problems(draw, max_n: int = 80):
    n = draw(st.integers(2, max_n))
    density = draw(st.sampled_from([0.0, 0.01, 0.05, 0.2, 0.5, 0.8, 0.95]))
    seed = draw(st.integers(0, 2**32 - 1))
    return make_problem(n, density, seed)


def all_valid_draws(problem: Problem) -> list[dict[str, str]]:
    members = problem.members
    out = []
    for perm in itertools.permutations(members):
        if all(
            g != r and frozenset((g, r)) not in problem.blocked for g, r in zip(members, perm, strict=True)
        ):
            out.append(dict(zip(members, perm, strict=True)))
    return out

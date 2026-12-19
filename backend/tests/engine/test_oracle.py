"""Compare the engine with brute force on small groups, where every draw can be listed."""

import random

from hypothesis import given
from hypothesis import strategies as st

from santa_engine import InfeasibleError, Problem, add_member, check, draw, remove_member

from .conftest import all_valid_draws, small_problems


@given(small_problems())
def test_feasibility_matches_brute_force(problem):
    assert (check(problem) is None) == bool(all_valid_draws(problem))


@given(small_problems(), st.integers(0, 2**32 - 1), st.data())
def test_repair_is_minimal(problem, seed, data):
    if len(problem.members) < 3 or check(problem) is not None:
        return
    rnd = random.Random(seed)
    old = draw(problem, rnd).assignment
    leaver = data.draw(st.sampled_from(problem.members))
    remaining = problem.without(leaver)
    options = all_valid_draws(remaining)
    try:
        res = remove_member(problem, old, leaver, rnd)
    except InfeasibleError:
        assert options == []  # honest failure: brute force agrees nothing works
        return
    best = min(sum(1 for g, r in new.items() if old[g] != r) for new in options)
    assert len(res.changed) == best


@given(small_problems(max_n=6), st.integers(0, 2**32 - 1))
def test_late_joiner_is_minimal(problem, seed):
    newcomer = "new"
    bigger = Problem(problem.members + (newcomer,), problem.blocked)
    if check(problem) is not None:
        return
    rnd = random.Random(seed)
    old = draw(problem, rnd).assignment
    options = all_valid_draws(bigger)
    try:
        res = add_member(bigger, old, newcomer, rnd)
    except InfeasibleError:
        assert options == []
        return
    best = min(sum(1 for g, r in new.items() if g != newcomer and old[g] != r) for new in options)
    assert len(res.changed) == best

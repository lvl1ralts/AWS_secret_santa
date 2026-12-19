"""Invariants that must hold for every group (property-based, thousands of random groups)."""

import copy
import random

from hypothesis import given
from hypothesis import strategies as st

from santa_engine import InfeasibleError, check, draw, remove_member, verify_certificate, verify_draw

from .conftest import medium_problems


@given(medium_problems(), st.integers(0, 2**32 - 1))
def test_draw_is_valid_or_certificate_is_sound(problem, seed):
    cert = check(problem)
    if cert is None:
        result = draw(problem, random.Random(seed))
        assert verify_draw(problem, result.assignment) == []
    else:
        assert verify_certificate(problem, cert)
        try:
            draw(problem, random.Random(seed))
            raise AssertionError("draw succeeded on an impossible group")
        except InfeasibleError as exc:
            assert verify_certificate(problem, exc.certificate)


@given(medium_problems(), st.integers(0, 2**32 - 1))
def test_suggestions_are_sound(problem, seed):
    cert = check(problem)
    if cert is None:
        return
    for a, b in cert.suggestions:
        fixed = type(problem)(problem.members, problem.blocked - {frozenset((a, b))})
        assert check(fixed) is None


@given(medium_problems(), st.integers(0, 2**32 - 1), st.data())
def test_repair_is_valid_and_local(problem, seed, data):
    if len(problem.members) < 3 or check(problem) is not None:
        return
    rnd = random.Random(seed)
    old = draw(problem, rnd).assignment
    snapshot = copy.deepcopy(old)
    leaver = data.draw(st.sampled_from(problem.members))
    remaining = problem.without(leaver)
    try:
        res = remove_member(problem, old, leaver, rnd)
    except InfeasibleError as exc:
        assert verify_certificate(remaining, exc.certificate)
        return
    assert old == snapshot  # input not mutated
    assert verify_draw(remaining, res.assignment) == []
    for giver, receiver in res.assignment.items():
        if giver not in res.changed:
            assert receiver == old[giver]


@given(medium_problems(max_n=40), st.integers(0, 2**32 - 1))
def test_same_seed_same_result(problem, seed):
    if check(problem) is not None:
        return
    a = draw(problem, random.Random(seed)).assignment
    b = draw(problem, random.Random(seed)).assignment
    assert a == b

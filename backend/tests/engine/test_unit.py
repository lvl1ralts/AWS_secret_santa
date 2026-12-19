import pathlib
import random

import pytest

from santa_engine import (
    InfeasibleError,
    Problem,
    add_member,
    check,
    draw,
    remove_member,
    verify_certificate,
    verify_draw,
)


def rng(seed=7):
    return random.Random(seed)


# ---------- input validation ----------

@pytest.mark.parametrize(
    "members, blocked",
    [
        (["a"], []),
        (["a", "a", "b"], []),
        (["a", "b"], [("a", "z")]),
        (["a", "b"], [("a", "a")]),
        (["a", ""], []),
    ],
)
def test_bad_input_is_rejected(members, blocked):
    with pytest.raises(ValueError):
        Problem.build(members, blocked)


# ---------- feasibility + certificates ----------

def test_two_people_no_rules():
    p = Problem.build(["a", "b"])
    assert check(p) is None
    assert draw(p, rng()).assignment == {"a": "b", "b": "a"}


def test_two_people_blocked_is_impossible():
    p = Problem.build(["a", "b"], [("a", "b")])
    cert = check(p)
    assert cert is not None and verify_certificate(p, cert)
    assert cert.suggestions == (("a", "b"),)
    with pytest.raises(InfeasibleError):
        draw(p, rng())


def test_person_blocked_with_everyone():
    p = Problem.build(["a", "b", "c"], [("a", "b"), ("a", "c")])
    cert = check(p)
    assert cert is not None and verify_certificate(p, cert)
    assert cert.people == ("a",) and cert.can_only_buy_for == ()
    assert "can't buy for anyone" in cert.message()


def test_two_couples_never_draw_partner():
    p = Problem.build(["a", "b", "c", "d"], [("a", "b"), ("c", "d")])
    for seed in range(50):
        result = draw(p, rng(seed))
        assert verify_draw(p, result.assignment) == []


def test_family_of_four_in_group_of_six_is_impossible():
    fam = ["f1", "f2", "f3", "f4"]
    blocked = [(x, y) for i, x in enumerate(fam) for y in fam[i + 1:]]
    p = Problem.build(fam + ["x", "y"], blocked)
    cert = check(p)
    assert cert is not None and verify_certificate(p, cert)
    assert len(cert.people) > len(cert.can_only_buy_for)


def test_only_one_option_is_always_used():
    members = ["a", "b", "c", "d", "e"]
    p = Problem.build(members, [("a", m) for m in members[1:] if m != "c"])
    for seed in range(30):
        assert draw(p, rng(seed)).assignment["a"] == "c"


def test_suggestions_really_fix_the_draw():
    fam = ["f1", "f2", "f3"]
    blocked = [("f1", "f2"), ("f1", "f3"), ("f2", "f3"), ("f1", "x")]
    p = Problem.build(fam + ["x"], blocked)
    cert = check(p)
    assert cert is not None and cert.suggestions
    for a, b in cert.suggestions:
        fixed = Problem(p.members, p.blocked - {frozenset((a, b))})
        assert check(fixed) is None


# ---------- dropout repair ----------

def test_direct_fix_changes_one_assignment():
    p = Problem.build(["a", "b", "c", "d"])
    old = {"a": "b", "b": "c", "c": "d", "d": "a"}
    res = remove_member(p, old, "b", rng())
    assert res.changed == ("a",)
    assert res.assignment == {"a": "c", "c": "d", "d": "a"}


def test_two_cycle_dropout_splices_in():
    p = Problem.build(["a", "x", "c", "d"])
    old = {"a": "x", "x": "a", "c": "d", "d": "c"}
    res = remove_member(p, old, "x", rng())
    assert len(res.changed) == 2
    assert verify_draw(p.without("x"), res.assignment) == []


def test_blocked_direct_fix_takes_two_changes():
    p = Problem.build(["a", "b", "c", "d", "e"], [("a", "c")])
    old = {"a": "b", "b": "c", "c": "d", "d": "e", "e": "a"}
    res = remove_member(p, old, "b", rng())
    assert len(res.changed) == 2
    assert verify_draw(p.without("b"), res.assignment) == []


def test_dropout_that_makes_group_impossible():
    # a may only swap with b; once b leaves, a is blocked with everyone left
    p = Problem.build(["a", "b", "c", "d"], [("a", "c"), ("a", "d")])
    old = {"a": "b", "b": "a", "c": "d", "d": "c"}
    with pytest.raises(InfeasibleError) as exc:
        remove_member(p, old, "b", rng())
    assert verify_certificate(p.without("b"), exc.value.certificate)


def test_unchanged_people_keep_their_person():
    p = Problem.build([f"m{i}" for i in range(30)])
    old = draw(p, rng(1)).assignment
    res = remove_member(p, old, "m5", rng(2))
    for giver, receiver in res.assignment.items():
        if giver not in res.changed:
            assert receiver == old[giver]


def test_invalid_existing_draw_is_rejected():
    p = Problem.build(["a", "b", "c"])
    with pytest.raises(ValueError):
        remove_member(p, {"a": "a", "b": "c", "c": "b"}, "b", rng())


def test_group_cannot_shrink_below_two():
    p = Problem.build(["a", "b"])
    with pytest.raises(ValueError):
        remove_member(p, {"a": "b", "b": "a"}, "a", rng())


def test_late_joiner_changes_one_assignment():
    base = Problem.build(["a", "b", "c", "d"])
    old = {"a": "b", "b": "c", "c": "d", "d": "a"}
    bigger = Problem.build(list(base.members) + ["y"])
    res = add_member(bigger, old, "y", rng())
    assert len(res.changed) == 1
    assert verify_draw(bigger, res.assignment) == []


# ---------- engine purity ----------

def test_engine_has_no_aws_imports():
    src = pathlib.Path(__file__).resolve().parents[2] / "src" / "santa_engine"
    for path in src.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "boto" not in text, f"{path.name} imports AWS code"

"""Independent checkers. These deliberately share no code with the solvers, so a solver bug
can't hide behind the same bug in its own check."""

from __future__ import annotations

from .model import Certificate, Problem


def verify_draw(problem: Problem, assignment: dict[str, str]) -> list[str]:
    """Every problem with the draw, as readable messages. An empty list means valid."""
    errors: list[str] = []
    members = list(problem.members)
    if sorted(assignment.keys()) != sorted(members):
        errors.append("the givers don't match the group's members")
    if sorted(assignment.values()) != sorted(members):
        errors.append("the receivers aren't each member exactly once")
    for giver, receiver in assignment.items():
        if giver == receiver:
            errors.append(f"{giver} drew themselves")
        elif frozenset((giver, receiver)) in problem.blocked:
            errors.append(f"{giver} drew {receiver}, but that pair is blocked")
    return errors


def verify_certificate(problem: Problem, cert: Certificate) -> bool:
    """True if the certificate really proves that no valid draw exists."""
    people = set(cert.people)
    if not people or not people <= set(problem.members) or len(people) != len(cert.people):
        return False
    options = {
        r
        for s in people
        for r in problem.members
        if r != s and frozenset((s, r)) not in problem.blocked
    }
    return options == set(cert.can_only_buy_for) and len(options) < len(people)

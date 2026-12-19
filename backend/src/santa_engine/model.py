"""Data types shared by the whole engine."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Problem:
    """A group to draw: member ids plus unordered pairs that may not draw each other."""

    members: tuple[str, ...]
    blocked: frozenset[frozenset[str]] = frozenset()

    def __post_init__(self) -> None:
        if not isinstance(self.members, tuple):
            object.__setattr__(self, "members", tuple(self.members))
        if not isinstance(self.blocked, frozenset):
            object.__setattr__(self, "blocked", frozenset(frozenset(p) for p in self.blocked))
        if len(self.members) < 2:
            raise ValueError("a Secret Santa needs at least 2 people")
        if any(not isinstance(m, str) or not m for m in self.members):
            raise ValueError("member ids must be non-empty strings")
        if len(set(self.members)) != len(self.members):
            raise ValueError("member ids must be unique")
        ids = set(self.members)
        for pair in self.blocked:
            if len(pair) != 2:
                raise ValueError("a blocked pair needs two different people")
            unknown = pair - ids
            if unknown:
                raise ValueError(f"blocked pair mentions unknown member(s): {sorted(unknown)}")

    @classmethod
    def build(cls, members: Iterable[str], blocked: Iterable[Iterable[str]] = ()) -> Problem:
        return cls(tuple(members), frozenset(frozenset(p) for p in blocked))

    def without(self, member: str) -> Problem:
        """The same group with one member removed (and their rules dropped)."""
        if member not in self.members:
            raise ValueError(f"unknown member: {member}")
        return Problem(
            tuple(m for m in self.members if m != member),
            frozenset(p for p in self.blocked if member not in p),
        )


@dataclass(frozen=True)
class Certificate:
    """Proof that no valid draw exists: |can_only_buy_for| < |people| (Hall's condition fails)."""

    people: tuple[str, ...]
    can_only_buy_for: tuple[str, ...]
    suggestions: tuple[tuple[str, str], ...] = ()

    @property
    def short_by(self) -> int:
        return len(self.people) - len(self.can_only_buy_for)

    def message(self) -> str:
        who = ", ".join(self.people)
        if not self.can_only_buy_for:
            return f"{who} can't buy for anyone under the current rules."
        options = ", ".join(self.can_only_buy_for)
        return (
            f"{who} ({len(self.people)} people) can only buy for {options} "
            f"({len(self.can_only_buy_for)} people), so there aren't enough options."
        )


@dataclass(frozen=True)
class DrawResult:
    assignment: dict[str, str]  # giver -> receiver
    method: str  # "rejection" (exactly uniform) | "swap_mcmc" | "matching_mcmc" (approximately uniform)
    attempts: int
    elapsed_ms: float


@dataclass(frozen=True)
class RepairResult:
    assignment: dict[str, str]
    changed: tuple[str, ...]  # existing givers whose receiver changed
    elapsed_ms: float


class InfeasibleError(Exception):
    """Raised when no valid draw exists. Carries a Certificate explaining why."""

    def __init__(self, certificate: Certificate):
        super().__init__(certificate.message())
        self.certificate = certificate

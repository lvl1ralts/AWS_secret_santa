"""Drawing a fair, valid assignment.

1. Rejection sampling: shuffle, keep it if valid. Every valid draw is exactly equally likely.
   Used when the expected number of tries is small (few rules per person).
2. Swap repair + mixing: shuffle, fix violations with valid swaps, then run a Markov chain of
   random swaps/3-rotations that never leaves the set of valid draws. Approximately uniform.
   Used for big groups with many rules per person.
3. Matching + mixing: Hopcroft-Karp on a randomised graph, then the same mixing. Used when the
   rules are dense enough that swap repair can't find a valid draw.

Every result passes the independent verifier before it's returned.
"""

from __future__ import annotations

import math
import random
import secrets
import time

from .feasibility import check, fast_path_feasible, max_matching
from .graph import Graph
from .model import DrawResult, InfeasibleError, Problem
from .verify import verify_draw

REJECTION_MAX_EXPECTED_TRIES = 300
REJECTION_MAX_ATTEMPTS = 5000


def default_rng() -> random.Random:
    return secrets.SystemRandom()


def _fast_rng(rng: random.Random) -> random.Random:
    """A fast generator for the inner mixing loop, seeded with 128 bits from `rng`.

    With the default secure `rng` the seed is unpredictable, and the raw stream is never
    exposed (people only ever see their own receiver). Seeded test RNGs stay deterministic.
    """
    return random.Random(rng.getrandbits(128))


def draw(problem: Problem, rng: random.Random | None = None) -> DrawResult:
    rng = rng or default_rng()
    t0 = time.perf_counter()
    g = Graph(problem)
    n = g.n

    feasible_for_sure = fast_path_feasible(g)
    start_matching: list[int] | None = None
    if not feasible_for_sure:
        cert = check(problem)
        if cert is not None:
            raise InfeasibleError(cert)

    expected_tries = math.exp(1 + g.avg_blocks())
    attempts = 0
    perm: list[int] | None = None
    method = ""

    # 1) Exactly uniform rejection sampling when it's cheap enough.
    if expected_tries <= REJECTION_MAX_EXPECTED_TRIES:
        cap = min(REJECTION_MAX_ATTEMPTS, int(10 * expected_tries) + 20)
        candidate = list(range(n))
        blocked = g.blocked
        while attempts < cap:
            attempts += 1
            rng.shuffle(candidate)
            ok = True
            for i in range(n):
                r = candidate[i]
                if r == i or r in blocked[i]:
                    ok = False
                    break
            if ok:
                perm, method = candidate, "rejection"
                break

    # 2) Swap repair + mixing for big groups with sparse rules.
    if perm is None and feasible_for_sure:
        fast = _fast_rng(rng)
        candidate = list(range(n))
        fast.shuffle(candidate)
        if _swap_repair(g, candidate, fast):
            _mix(g, candidate, fast, _mix_steps(n))
            perm, method = candidate, "swap_mcmc"

    # 3) Matching + mixing for dense rules.
    if perm is None:
        fast = _fast_rng(rng)
        _, match_l, _ = max_matching(g, fast)
        if any(v == -1 for v in match_l):  # cannot happen when check() passed; be defensive
            cert = check(problem)
            if cert is not None:
                raise InfeasibleError(cert)
            raise RuntimeError("matching failed on a feasible problem")
        start_matching = match_l
        candidate = list(start_matching)
        _mix(g, candidate, fast, _mix_steps(n))
        perm, method = candidate, "matching_mcmc"

    assignment = {g.ids[i]: g.ids[perm[i]] for i in range(n)}
    errors = verify_draw(problem, assignment)
    if errors:  # never hand out an invalid draw
        raise RuntimeError(f"internal error, draw failed verification: {errors[:3]}")
    return DrawResult(assignment, method, attempts, (time.perf_counter() - t0) * 1000)


def _mix_steps(n: int) -> int:
    return int(3 * n * math.log(n + 1)) + 200


def _swap_repair(g: Graph, perm: list[int], rng: random.Random) -> bool:
    """Fix every invalid position with a swap that keeps both positions valid."""
    n = g.n
    blocked = g.blocked
    budget = 30 * n + 2000
    while budget > 0:
        bad = [i for i in range(n) if perm[i] == i or perm[i] in blocked[i]]
        if not bad:
            return True
        progress = False
        for i in bad:
            pi = perm[i]
            if pi != i and pi not in blocked[i]:
                continue  # fixed by an earlier swap
            for _ in range(64):
                budget -= 1
                j = rng.randrange(n)
                pj = perm[j]
                if j != i and pj != i and pj not in blocked[i] and pi != j and pi not in blocked[j]:
                    perm[i], perm[j] = pj, pi
                    progress = True
                    break
        if not progress:
            return False
    return False


def _mix(g: Graph, perm: list[int], rng: random.Random, steps: int) -> None:
    """Random valid swaps and 3-rotations. Symmetric proposals, so uniform at stationarity
    over the draws the chain can reach."""
    n = g.n
    if n < 3:
        return
    blocked = g.blocked
    rr = rng.randrange
    for _ in range(steps):
        i = rr(n)
        j = rr(n)
        if i == j:
            continue
        pi, pj = perm[i], perm[j]
        if rr(2) == 0:
            if pj != i and pj not in blocked[i] and pi != j and pi not in blocked[j]:
                perm[i], perm[j] = pj, pi
        else:
            k = rr(n)
            if k == i or k == j:
                continue
            pk = perm[k]
            # i <- pj, j <- pk, k <- pi
            if (
                pj != i and pj not in blocked[i]
                and pk != j and pk not in blocked[j]
                and pi != k and pi not in blocked[k]
            ):
                perm[i], perm[j], perm[k] = pj, pk, pi

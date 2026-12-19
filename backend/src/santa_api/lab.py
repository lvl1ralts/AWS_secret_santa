"""Engine Lab: run the real engine on generated groups, store nothing, report numbers."""

from __future__ import annotations

import random
import secrets
import time
from collections import Counter

import santa_engine as eng


def _random_pairs(n: int, p: float, rnd: random.Random) -> set[tuple[int, int]]:
    total = n * (n - 1) // 2
    k = min(total, round(p * total))
    if k == 0:
        return set()
    if k > total // 2:
        everything = [(a, b) for a in range(n) for b in range(a + 1, n)]
        return set(rnd.sample(everything, k))
    out: set[tuple[int, int]] = set()
    while len(out) < k:
        a, b = rnd.randrange(n), rnd.randrange(n)
        if a != b:
            out.add((min(a, b), max(a, b)))
    return out


def generate(n: int, density: float, couples: bool, rnd: random.Random) -> eng.Problem:
    ids = [f"p{i}" for i in range(n)]
    pairs = _random_pairs(n, density, rnd)
    if couples:
        pairs |= {(i, i + 1) for i in range(0, n - 1, 2)}
    return eng.Problem.build(ids, [(ids[a], ids[b]) for a, b in pairs])


def _pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    return values[min(len(values) - 1, round(q / 100 * (len(values) - 1)))]


def run(n: int, density: float, couples: bool, dropouts: int, runs: int) -> dict:
    rnd = random.Random(secrets.randbits(64))
    t0 = time.perf_counter()
    draw_ms: list[float] = []
    repair_ms: list[float] = []
    sizes: Counter = Counter()
    methods: Counter = Counter()
    impossible = 0
    valid = True
    example: dict | None = None

    for _ in range(runs):
        problem = generate(n, density, couples, rnd)
        cert = eng.check(problem)
        if cert is not None:
            impossible += 1
            valid = valid and eng.verify_certificate(problem, cert)
            if example is None:
                example = {
                    "message": cert.message(),
                    "people": len(cert.people),
                    "options": len(cert.can_only_buy_for),
                    "suggestions": [list(s) for s in cert.suggestions[:3]],
                }
            continue
        result = eng.draw(problem, rnd)
        draw_ms.append(result.elapsed_ms)
        methods[result.method] += 1
        valid = valid and not eng.verify_draw(problem, result.assignment)
        current, assignment = problem, result.assignment
        for _ in range(dropouts):
            if len(current.members) < 3:
                break
            leaver = rnd.choice(current.members)
            try:
                rep = eng.remove_member(current, assignment, leaver, rnd)
            except eng.InfeasibleError:
                break
            current = current.without(leaver)
            assignment = rep.assignment
            valid = valid and not eng.verify_draw(current, assignment)
            repair_ms.append(rep.elapsed_ms)
            sizes[len(rep.changed)] += 1

    return {
        "runs": runs,
        "groupSize": n,
        "ruleDensity": density,
        "couples": couples,
        "possible": runs - impossible,
        "impossible": impossible,
        "allValid": valid,
        "methods": dict(methods),
        "drawMs": {
            "p50": round(_pct(draw_ms, 50), 3),
            "p95": round(_pct(draw_ms, 95), 3),
            "max": round(max(draw_ms), 3) if draw_ms else 0.0,
        },
        "repairs": sum(sizes.values()),
        "repairSizes": {str(k): v for k, v in sorted(sizes.items())},
        "repairMs": {
            "p50": round(_pct(repair_ms, 50), 3),
            "max": round(max(repair_ms), 3) if repair_ms else 0.0,
        },
        "impossibleExample": example,
        "totalMs": round((time.perf_counter() - t0) * 1000, 1),
    }

"""Stress test: hammer the engine with random and adversarial groups and verify every result.

Usage:
    python -m bench.stress --instances 100000 --workers 4 --out ../docs/results/stress.json
    python -m bench.stress --instances 500 --max-n 200          # quick local run

Pass criteria: 0 invalid draws, 0 invalid certificates, 0 non-minimal repairs (brute-force
checked for small groups), 0 crashes.
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import random
import statistics
import sys
import time
import traceback
from collections import Counter, defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from bench.generators import FAMILIES, generate  # noqa: E402
from santa_engine import (  # noqa: E402
    InfeasibleError,
    Problem,
    check,
    draw,
    remove_member,
    verify_certificate,
    verify_draw,
)

BRUTE_FORCE_MAX_N = 7
BUCKETS = ((10, "<=10"), (100, "<=100"), (500, "<=500"), (10**9, ">500"))


def bucket(n: int) -> str:
    for limit, label in BUCKETS:
        if n <= limit:
            return label
    return ">500"


def min_changes_brute_force(remaining: Problem, old: dict[str, str]) -> int | None:
    best = None
    members = remaining.members
    blocked = remaining.blocked
    for perm in itertools.permutations(members):
        pairs = list(zip(members, perm, strict=True))
        if all(g != r and frozenset((g, r)) not in blocked for g, r in pairs):
            changes = sum(1 for g, r in pairs if old[g] != r)
            best = changes if best is None else min(best, changes)
    return best


def run_one(args: tuple[int, int, int]) -> dict:
    index, seed, max_n = args
    rnd = random.Random(seed)
    family = FAMILIES[index % len(FAMILIES)]
    out: dict = {"family": family, "errors": []}
    try:
        problem = generate(family, rnd, max_n)
        n = len(problem.members)
        out["n"] = n

        t = time.perf_counter()
        cert = check(problem)
        out["check_ms"] = (time.perf_counter() - t) * 1000

        if cert is not None:
            out["feasible"] = False
            if not verify_certificate(problem, cert):
                out["errors"].append("invalid certificate")
            try:
                draw(problem, rnd)
                out["errors"].append("draw succeeded on an impossible group")
            except InfeasibleError:
                pass
            return out

        out["feasible"] = True
        result = draw(problem, rnd)
        out["draw_ms"] = result.elapsed_ms
        out["method"] = result.method
        if verify_draw(problem, result.assignment):
            out["errors"].append("invalid draw")
            return out

        current, assignment = problem, result.assignment
        repairs = []
        for _ in range(rnd.choice([1, 2, 3])):
            if len(current.members) < 3:
                break
            leaver = rnd.choice(current.members)
            remaining = current.without(leaver)
            try:
                rep = remove_member(current, assignment, leaver, rnd)
            except InfeasibleError as exc:
                if not verify_certificate(remaining, exc.certificate):
                    out["errors"].append("invalid certificate after dropout")
                break
            if verify_draw(remaining, rep.assignment):
                out["errors"].append("invalid repair")
                break
            if any(rep.assignment[g] != assignment[g] for g in rep.assignment if g not in rep.changed):
                out["errors"].append("repair touched an unchanged person")
            if len(remaining.members) <= BRUTE_FORCE_MAX_N:
                best = min_changes_brute_force(remaining, assignment)
                if best is not None and len(rep.changed) != best:
                    out["errors"].append(f"repair not minimal ({len(rep.changed)} vs {best})")
            repairs.append({"ms": rep.elapsed_ms, "changed": len(rep.changed), "n": len(remaining.members)})
            current, assignment = remaining, rep.assignment
        out["repairs"] = repairs
    except Exception:  # a crash is a failure, record it
        out["errors"].append("crash: " + traceback.format_exc(limit=3))
    return out


def pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    k = min(len(values) - 1, max(0, round(q / 100 * (len(values) - 1))))
    return values[k]


def summarise(results: list[dict], seconds: float, seed: int) -> dict:
    draw_ms: dict[str, list[float]] = defaultdict(list)
    repair_ms: dict[str, list[float]] = defaultdict(list)
    sizes: Counter = Counter()
    methods: Counter = Counter()
    families: Counter = Counter()
    feasible = infeasible = repairs = 0
    errors = []
    for r in results:
        families[r["family"]] += 1
        if r.get("feasible") is True:
            feasible += 1
            draw_ms[bucket(r["n"])].append(r["draw_ms"])
            methods[r["method"]] += 1
            for rep in r.get("repairs", []):
                repairs += 1
                repair_ms[bucket(rep["n"] + 1)].append(rep["ms"])
                sizes[rep["changed"]] += 1
        elif r.get("feasible") is False:
            infeasible += 1
        if r["errors"]:
            errors.append({k: r.get(k) for k in ("family", "n")} | {"errors": r["errors"]})

    def table(data: dict[str, list[float]]) -> dict:
        return {
            label: {
                "count": len(data[label]),
                "p50_ms": round(pct(data[label], 50), 3),
                "p95_ms": round(pct(data[label], 95), 3),
                "p99_ms": round(pct(data[label], 99), 3),
                "max_ms": round(max(data[label]), 3),
                "mean_ms": round(statistics.fmean(data[label]), 3),
            }
            for _, label in BUCKETS
            if data[label]
        }

    return {
        "instances": len(results),
        "seed": seed,
        "seconds": round(seconds, 1),
        "feasible": feasible,
        "infeasible": infeasible,
        "repairs": repairs,
        "families": dict(families),
        "methods": dict(methods),
        "repair_size_histogram": {str(k): v for k, v in sorted(sizes.items())},
        "draw_latency": table(draw_ms),
        "repair_latency": table(repair_ms),
        "failures": len(errors),
        "failure_examples": errors[:20],
        "passed": not errors,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--seed", type=int, default=20261219)
    ap.add_argument("--max-n", type=int, default=1000)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    master = random.Random(args.seed)
    jobs = [(i, master.getrandbits(64), args.max_n) for i in range(args.instances)]
    t0 = time.perf_counter()
    if args.workers > 1:
        with Pool(args.workers) as pool:
            results = pool.map(run_one, jobs, chunksize=50)
    else:
        results = [run_one(j) for j in jobs]
    summary = summarise(results, time.perf_counter() - t0, args.seed)

    text = json.dumps(summary, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Timing table for the README (NFR-P1 to P4).

Usage:
    python -m bench.benchmark                         # full table (run in CI)
    python -m bench.benchmark --sizes 10,100 --reps 5 # quick local smoke
"""

from __future__ import annotations

import argparse
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from bench.generators import random_pairs  # noqa: E402
from santa_engine import Problem, draw, remove_member  # noqa: E402


def couples_plus_random(n: int, p: float, rnd: random.Random) -> Problem:
    ids = [f"p{i}" for i in range(n)]
    pairs = {(i, i + 1) for i in range(0, n - 1, 2)}  # couples
    pairs |= random_pairs(n, p, rnd)
    return Problem.build(ids, [(ids[a], ids[b]) for a, b in pairs])


def pct(values: list[float], q: float) -> float:
    values = sorted(values)
    return values[min(len(values) - 1, round(q / 100 * (len(values) - 1)))]


def run(label: str, n: int, p: float, reps: int, seed: int) -> str:
    rnd = random.Random(seed)
    draws, repairs, methods = [], [], set()
    problem = couples_plus_random(n, p, rnd)
    for _ in range(reps):
        t = time.perf_counter()
        result = draw(problem, rnd)
        draws.append((time.perf_counter() - t) * 1000)
        methods.add(result.method)
        leaver = rnd.choice(problem.members)
        t = time.perf_counter()
        remove_member(problem, result.assignment, leaver, rnd)
        repairs.append((time.perf_counter() - t) * 1000)
    return (
        f"| {label} | {n:,} | {p:.0%} | {pct(draws, 50):.2f} | {pct(draws, 99):.2f} | "
        f"{pct(repairs, 50):.2f} | {pct(repairs, 99):.2f} | {', '.join(sorted(methods))} |"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="10,100,1000,5000")
    ap.add_argument("--reps", type=int, default=30)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    sizes = [int(s) for s in args.sizes.split(",")]
    lines = [
        "| Scenario | Group size | Random rules | Draw p50 (ms) | Draw p99 (ms) "
        "| Repair p50 (ms) | Repair p99 (ms) | Method |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for n in sizes:
        lines.append(run("Couples + 2% random", n, 0.02, args.reps, args.seed))
    if 1000 in sizes:
        lines.append(run("Dense (adversarial)", 1000, 0.60, max(3, args.reps // 5), args.seed))
    text = "\n".join(lines)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()

"""Maximum bipartite matching (Hopcroft-Karp) and Hall-violator extraction.

Givers are left vertices, receivers are right vertices, both indexed 0..n-1.
Everything is iterative, so large groups never hit Python's recursion limit.
"""

from __future__ import annotations

import random
from collections import deque

_FREE = -1


def hopcroft_karp(
    n: int, adj: list[list[int]], rng: random.Random | None = None
) -> tuple[list[int], list[int]]:
    """Return (match_left, match_right). match_left[u] = receiver of giver u, or -1."""
    match_l = [_FREE] * n
    match_r = [_FREE] * n

    # Greedy start: usually leaves very few free givers, so HK needs few phases.
    order = list(range(n))
    if rng is not None:
        rng.shuffle(order)
    for u in order:
        for v in adj[u]:
            if match_r[v] == _FREE:
                match_l[u] = v
                match_r[v] = u
                break

    inf = n + 10
    dist = [0] * n

    def bfs() -> bool:
        q: deque[int] = deque()
        for u in range(n):
            if match_l[u] == _FREE:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = inf
        limit = inf
        while q:
            u = q.popleft()
            if dist[u] >= limit:
                continue
            du = dist[u] + 1
            for v in adj[u]:
                w = match_r[v]
                if w == _FREE:
                    if limit == inf:
                        limit = du
                elif dist[w] == inf:
                    dist[w] = du
                    q.append(w)
        return limit != inf

    def augment(root: int, it: list[int]) -> bool:
        stack = [root]
        via: list[int] = []  # via[i] = receiver used to go from stack[i] to stack[i+1]
        while stack:
            u = stack[-1]
            adj_u = adj[u]
            pushed = False
            while it[u] < len(adj_u):
                v = adj_u[it[u]]
                it[u] += 1
                w = match_r[v]
                if w == _FREE:
                    via.append(v)
                    for i, uu in enumerate(stack):
                        vv = via[i]
                        match_l[uu] = vv
                        match_r[vv] = uu
                    return True
                if dist[w] == dist[u] + 1:
                    via.append(v)
                    stack.append(w)
                    pushed = True
                    break
            if not pushed:
                dist[u] = inf  # dead end for this phase
                stack.pop()
                if via:
                    via.pop()
        return False

    while bfs():
        it = [0] * n
        for u in range(n):
            if match_l[u] == _FREE:
                augment(u, it)
    return match_l, match_r


def hall_violator(
    n: int, adj: list[list[int]], match_l: list[int], match_r: list[int]
) -> tuple[list[int], list[int]]:
    """For a maximum matching that isn't perfect, return (S, N(S)) with |N(S)| < |S|.

    Runs an alternating search from each free giver and keeps the smallest set found,
    so the explanation shown to people is as short as possible.
    """
    best: tuple[list[int], list[int]] | None = None
    free = [u for u in range(n) if match_l[u] == _FREE]
    for root in free:
        seen_l = {root}
        seen_r: set[int] = set()
        q = deque([root])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v in seen_r:
                    continue
                seen_r.add(v)
                w = match_r[v]
                # Every reachable receiver is matched (the matching is maximum).
                if w != _FREE and w not in seen_l:
                    seen_l.add(w)
                    q.append(w)
        if best is None or len(seen_l) < len(best[0]):
            best = (sorted(seen_l), sorted(seen_r))
    if best is None:
        raise ValueError("matching is perfect; there is no Hall violator")
    return best

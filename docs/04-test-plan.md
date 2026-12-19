# 04 · Test Plan

How we prove each focus feature works: fast and unbreakable (F1), minimal dropout repair (F2), and privacy (F3). Every result here ends up in the README and the demo video.

## 1. Test levels

| Level | What | Tool | Where it runs |
|---|---|---|---|
| Unit | Each engine function on hand-written cases | pytest | Laptop + CI on every push |
| Property | Invariants on thousands of random groups | Hypothesis | Laptop (quick profile) + CI |
| Oracle | Compare against brute force for small groups (n ≤ 8) | pytest | CI |
| Fairness | Chi-square test of draw uniformity | `bench/fairness.py` | CI (on demand) |
| Stress | 100k+ random and adversarial instances, validity + latency | `bench/stress.py` | GitHub Actions (on demand) |
| Benchmark | Timing table for n = 10 … 5,000 | `bench/benchmark.py` | GitHub Actions + Lambda |
| API | End-to-end flows with mocked DynamoDB + KMS | pytest + moto | CI |
| Concurrency | Double draw, simultaneous dropouts | pytest (threads) + live script | CI + deployed stack |
| Privacy audit | DB, logs and API responses contain no plaintext assignment; admin decrypt denied | `scripts/privacy_audit.py` | Deployed stack |
| Manual QA | Phone walkthrough of every screen | checklist below | Live URL |

## 2. Engine invariants (property tests)

For any generated `Problem`:

1. **Draw validity:** if `draw()` returns, `verify_draw()` finds no violations: it's a permutation, has no self-draws and has no blocked pairs.
2. **Feasibility agreement:** `check()` returns `None` exactly when `draw()` succeeds.
3. **Certificate soundness:** if `check()` returns a certificate, `verify_certificate()` confirms `|N(S)| < |S|` using only the raw rules (independent code path).
4. **Suggestion soundness:** removing any suggested pair makes `check()` return `None`.
5. **Repair validity:** after `remove_member()`, the result is a valid draw of the remaining members.
6. **Repair locality:** every giver not listed in `changed` keeps their old receiver.
7. **Repair minimality (oracle, n ≤ 8):** `len(changed)` equals the true minimum, found by enumerating every valid draw of the remaining group.
8. **Repair failure is honest:** if `remove_member()` raises `InfeasibleError`, brute force confirms the remaining group has no valid draw.
9. **Determinism with a seed:** the same seed and input always give the same output (reproducible bug reports).
10. **No mutation:** inputs are never modified.

## 3. Unit test cases (hand-written)

| Case | Expected |
|---|---|
| n = 2, no rules | A→B, B→A |
| n = 2, A–B blocked | Infeasible; certificate names both |
| n = 3, A blocked with B and C | Infeasible: "A can buy for nobody" |
| 4 people as 2 blocked couples | Feasible; no one draws their partner |
| A family of 4 all blocked with each other, in a group of 6 | Infeasible (4 people, only 2 options) |
| One person blocked with everyone but one | Feasible; that person always draws the one allowed |
| Dropout where Santa → leaver → recipient is allowed directly | Exactly 1 change |
| Dropout in a 2-cycle (A↔X, X leaves) | A is spliced in; 2 changes |
| Dropout where the direct fix is blocked | Path of length 2; 2 changes |
| Dropout that leaves an impossible group | `InfeasibleError` with a valid certificate |
| Unknown member id, duplicate ids, self-block, n < 2 | `ValueError` with a clear message |

## 4. Stress test (F1, "it won't break")

**Instance generators** (`bench/generators.py`), mixed in equal shares:

| Family | Description |
|---|---|
| Sparse random | n ∈ [2, 1,000]; each pair blocked with p ∈ {0, 0.01, 0.05} |
| Couples & families | Random couples (pairs) and families (cliques of 3 to 5) blocked internally |
| Dense random | p ∈ {0.3, 0.6, 0.9} (forces the fallback path) |
| Near-infeasible | Someone allowed exactly one option; a clique of size n/2 + 1 (infeasible by construction) |
| Edge sizes | n ∈ {2, 3, 4}, every possible rule set |

**For every instance:** run `check`, `draw`, then 1 to 3 random dropouts. Verify each result with the independent verifiers. Record timings.

**Pass criteria:**
- ≥ 100,000 instances
- **0** invalid draws, **0** invalid certificates, **0** non-minimal repairs (minimality checked by brute force on instances with n ≤ 8), **0** unhandled exceptions

**Report** (`docs/results/stress.json` + a summary table in the README):
- counts per family, feasible vs infeasible, method used (rejection vs fallback)
- latency p50 / p95 / p99 / max for draw and repair, bucketed by n (≤ 10, ≤ 100, ≤ 500, ≤ 1,000)
- repair size distribution (expected: almost always 1)

Runs in GitHub Actions (`stress.yml`, manual trigger) to keep load off the laptop. A small profile (2,000 instances) runs locally and in normal CI.

## 5. Benchmark (NFR-P1 to P4)

| n | Rules | Measure | Target |
|---|---|---|---|
| 100 | Couples + 2% random | draw p99 | < 20 ms |
| 1,000 | Couples + 2% random | draw p99 | < 200 ms |
| 1,000 | 60% random (dense) | draw max | < 2 s |
| 1,000 | Couples + 2% random | repair p99 | < 20 ms |
| 5,000 | Couples | draw p99 | reported (no target) |

Also measured on the deployed Lambda via `/lab/run`, so the video shows real AWS numbers, not just laptop numbers.

## 6. Fairness test (NFR-F1)

- Group of 6 with 2 blocked pairs. Enumerate every valid draw by brute force (k draws in total).
- Run 300,000 draws through `draw()` and count how often each valid draw appears.
- Chi-square goodness-of-fit against uniform (k − 1 degrees of freedom). **Pass: p > 0.01.**
- For the fallback path, report the total variation distance from uniform on a dense small case. It's reported, not required to pass, because we state that this path is approximate.

## 7. API and concurrency tests (moto)

- **Happy path:** create → join ×5 → block a pair → check → draw → each member's `/me` shows exactly one recipient, and together they form a valid draw.
- **Organiser can't see:** every organiser response after the draw contains no recipient names or ids in assignment positions.
- **Member isolation:** member X's token can't read member Y's assignment or wishlist (403/404).
- **Double draw:** two `draw` calls in parallel threads → exactly one 200 and one 409.
- **Simultaneous dropouts:** two removals in parallel → both applied, the final draw is valid, `drawVersion` advanced twice.
- **Rules locked:** adding a rule after the draw → 409.
- **Bad input:** missing fields, huge names, unknown ids → 400 with a clear message.

## 8. Privacy audit (F3), on the deployed stack

`scripts/privacy_audit.py`:
1. Creates a group with distinctive names (e.g. `Zyx-1` … `Zyx-8`), joins members, draws, removes one.
2. **Database scan:** reads every item of the group and confirms the `DRAW` item has only `cipher`, `nonce`, `encDataKey` and metadata, and that no item pairs one member with another in readable text.
3. **Log scan:** searches the Lambda's recent CloudWatch logs for any of the distinctive names next to assignment keywords. Expect none.
4. **Admin decrypt denied:** with the developer's own IAM credentials, calls `kms:Decrypt` on the stored data key. **Expect `AccessDeniedException`.**
5. **Organiser API:** calls every organiser endpoint and confirms no assignment appears.
6. **CloudTrail:** lists the latest `Decrypt` events for the key and shows they came only from the Lambda role, with the group's encryption context.

Pass = all six checks pass. The output is saved to `docs/results/privacy_audit.txt`, and step 4 is shown in the video.

## 9. Manual QA checklist (phone, incognito, live URL)

- [ ] Create a group; copy the invite link; open it in another browser; join
- [ ] Add a wishlist; reload; it's still there
- [ ] Block a pair; run check; see "possible"
- [ ] Block enough pairs to make it impossible; see the explanation and suggestions
- [ ] Draw; each member sees only their person and that person's wishlist
- [ ] Organiser page shows no assignment
- [ ] Remove a member; organiser sees "1 assignment changed"; the affected member sees the banner
- [ ] Engine Lab: Run 1 and Run 1,000; numbers appear; validity ✓
- [ ] Slow network (Chrome DevTools "Slow 4G"): loading states, no broken screens

## 10. CI workflows

- **`ci.yml`** (every push): ruff lint, engine unit + property (quick profile) + oracle tests, API tests with moto, frontend type-check and build.
- **`stress.yml`** (manual trigger): full stress run, benchmark and fairness test. Uploads `stress.json`, `benchmark.md` and `fairness.txt` as artifacts, and we commit them to `docs/results/`.

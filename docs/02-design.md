# 02 · Design

How the system is built, and why. Requirements IDs (FR-x, NFR-x) refer to [01-requirements.md](01-requirements.md).

## 1. Architecture

```mermaid
flowchart LR
  subgraph Browser["React app (Amplify Hosting)"]
    A[Organiser page]
    M[Member page]
    L[Engine Lab]
  end

  A & M & L -->|HTTPS, Bearer token| GW[API Gateway HTTP API<br/>throttled]
  GW --> FN[Lambda: api<br/>Python 3.12]
  FN --> ENG[[santa_engine<br/>pure Python, no AWS imports]]
  FN <--> DB[(DynamoDB<br/>single table)]
  FN -->|GenerateDataKey / Decrypt<br/>with encryption context| KMS[KMS key<br/>decrypt: Lambda role only]
  KMS -.->|every call logged| CT[CloudTrail]
  FN -.-> CW[CloudWatch logs + metrics]
```

**Key idea:** the engine (`santa_engine`) is a pure library with no AWS code. The API Lambda loads data from DynamoDB, decrypts the draw with KMS, calls the engine, re-encrypts, and writes back. This keeps the engine easy to test, stress and benchmark on any machine or in CI, and it's the exact same code that runs in production.

## 2. The draw engine (F1)

### 2.1 Model
- Members: `n` people, each with a short id.
- Blocked pairs: unordered pairs `{u, v}` meaning neither may draw the other.
- A **valid draw** is a function `f` (giver → receiver) that is a permutation of the members with `f(u) ≠ u` and `{u, f(u)}` not blocked.

This is exactly a **perfect matching** in a bipartite graph: givers on the left, receivers on the right, an edge `u → v` when `u ≠ v` and `{u, v}` isn't blocked. That framing gives us proven algorithms and proofs instead of guesswork.

### 2.2 Feasibility check (FR-5)
1. **Fast path (no graph needed).** Let `δ` be the smallest number of people anyone is allowed to draw (`n − 1 − (number of people they're blocked with)`). If `δ ≥ n/2`, a valid draw is **guaranteed** to exist.
   *Why:* take any set S of givers. If `|S| ≤ δ`, each of them alone already has `δ ≥ |S|` options. If `|S| > δ`, then since `δ ≥ n/2` we have `|S| > n − δ`, and every receiver is allowed by at least `δ` givers, so at most `n − δ < |S|` givers can be blocked from them, meaning every receiver is reachable from S. Either way Hall's condition `|N(S)| ≥ |S|` holds, so a perfect matching exists.
   In real groups (a few couples, a few siblings) this path almost always applies, so feasibility costs O(n).
2. **Otherwise: Hopcroft–Karp** maximum matching, O(E·√V). If the matching covers everyone, it's feasible.
3. **If not feasible: an explanation (certificate).** Run an alternating search from the unmatched givers (giver → any allowed receiver, receiver → its matched giver). Let S be the givers reached and N(S) the receivers reached. By König's theorem, `|N(S)| < |S|`. The message becomes:
   > "Riya, Aman and Kabir can only buy for Neha and Om. Three people, two options."
4. **Suggestions.** For each blocked pair between someone in S and someone outside N(S), re-run the check as if that pair were unblocked. Show the pairs whose removal makes the draw possible ("Removing the rule Riya–Kabir would fix it").

An independent verifier re-checks every certificate (`|N(S)| < |S|` using only the raw rules), so a bug in the explanation code can't produce a wrong message unnoticed (NFR-R2).

### 2.3 Sampling a fair draw (FR-6, NFR-F1, NFR-F2)
1. **Rejection sampling (normal path, exactly uniform).** Shuffle the receivers with a cryptographically secure RNG (`secrets.SystemRandom`, Fisher–Yates). Accept if valid, else retry, up to a cap (default 5,000 tries). Every valid draw is equally likely because each permutation is equally likely and we keep only valid ones.
   Expected tries ≈ e^(1 + b), where b is the average number of blocks per person. For b ≤ 3 that's under ~55 tries, each O(n).
2. **Fallback (dense rules, approximately uniform).** If the cap is hit: build a valid matching with Hopcroft–Karp over randomly ordered edges, then randomise it with a Markov chain of random swaps (two givers exchange receivers) and 3-rotations, accepting a move only if the result stays valid, for about 10·n·ln(n) steps. The result is marked `method = "matching_mcmc"`.
3. **Why not exactly uniform in every case?** Counting perfect matchings is #P-hard (it's computing a matrix permanent), so exact uniform sampling for arbitrary rule sets isn't practical. We say this openly and measure uniformity where we can (see the test plan).

**Why a secure RNG:** Python's default `random` (Mersenne Twister) can be reconstructed from its outputs. Anyone who could observe enough draws could then predict assignments. `secrets.SystemRandom` uses the OS's secure generator.

**Implementation note (as built):** the shuffles use `secrets.SystemRandom` directly. The fallback's inner mixing loop runs tens of thousands of steps, so it uses a fast generator seeded with 128 fresh bits from the secure one, once per draw. The seed is unpredictable and the raw random stream is never exposed (each person only sees their own receiver).

**Fallback, as built:** there are two fallbacks. `swap_mcmc` (shuffle, fix violations with valid swaps, then mix) handles big groups with sparse rules without building the n² graph. `matching_mcmc` (Hopcroft–Karp, then mix) handles dense rules.

### 2.4 Dropout repair (FR-9, FR-10)
Suppose `x` leaves. Let `a` be x's Santa (`f(a) = x`) and `c` the person x was buying for (`f(x) = c`). After removing x, giver `a` has nobody and receiver `c` has no Santa. Everyone else is still fine.

**Repair = shortest alternating path from a to c:**
- Start at giver `a`. If `a → c` is allowed (and `a ≠ c`), set `f(a) = c`. **One assignment changes. Done.**
- Otherwise, `a` takes some allowed receiver `r1`. Its old giver `g1` is now free and looks for an allowed receiver, and so on, until some giver can take `c`.
- A breadth-first search over givers finds the **shortest** such chain. Neighbour order is shuffled so the repair isn't predictable.

**Why it's minimal (NFR-R3):** compare any valid repaired draw with the old one. The changed edges split into one alternating path from `a` to `c` plus zero or more alternating cycles. Undoing a cycle keeps the draw valid and reduces the number of changes, so a minimal repair is a single path. BFS finds the shortest path, so the repair is minimal.

**If no path exists,** then (by Berge's theorem) the remaining group has no valid draw at all. The API returns the same kind of certificate as the check, and the organiser decides (for example, removing a rule).

**Special case:** if `a` and `x` were buying for each other (`a = c`), `a` must be spliced into another pair. The same search handles it, because `a → a` is never allowed.

**Late joiner (FR-13, stretch):** newcomer `y` is spliced into an existing edge `g → r` with `g → y` and `y → r` allowed: one existing assignment changes. If no single edge works, use the same BFS idea.

### 2.5 Complexity summary
| Operation | Typical (sparse rules) | Worst case |
|---|---|---|
| Feasibility | O(n) via fast path | O(E·√V) Hopcroft–Karp |
| Draw | O(n) × e^(1+b) tries | O(E·√V) + O(n log n) MCMC steps |
| Repair | O(n) (path length 0 or 1) | O(V + E) BFS |
| Certificate | n/a | O(V + E) after matching |

Dense blocks make the allowed graph sparse (cheap for Hopcroft–Karp). Sparse blocks keep the fast path and rejection sampling cheap. So we never need to build an n² graph for the common case.

## 3. Privacy design (F3)

### 3.1 Threat model
| Who | What they must NOT learn | How we stop it |
|---|---|---|
| Organiser (also a player) | Anyone's assignment | No API returns assignments to the organiser. Admin token and member token are different capabilities |
| Another member | Anyone's assignment except their own | `GET /me` resolves identity from the caller's token and returns only that member's recipient |
| Someone reading the database (developer, leaked backup) | Any assignment, or which assignments changed in a repair | The whole draw is one AES-256-GCM ciphertext. Wishlists are encrypted too. Rewriting the whole blob on every repair hides which entries changed |
| AWS admin IAM user | Decrypting the draw | KMS key policy grants `kms:Decrypt` / `GenerateDataKey` only to the Lambda role. IAM admins can't decrypt unless someone changes the key policy, which CloudTrail records |
| Someone guessing links | Access to a member or admin page | 128-bit random tokens. Only SHA-256 hashes are stored. API throttling |
| Someone predicting draws | Future or past assignments | Cryptographically secure RNG |
| Logs | Assignments | We never log the assignment map or wishlists. The audit script scans logs and table items |

### 3.2 Envelope encryption
- On draw: `kms:GenerateDataKey` (AES-256) with encryption context `{"app": "secret-santa", "groupId": "<gid>"}`. Encrypt the JSON blob `{assignments, changed}` with AES-GCM (random 96-bit nonce). Store the ciphertext, nonce and encrypted data key in the `DRAW` item. Discard the plaintext key.
- On read or repair: `kms:Decrypt` the data key with the same context, decrypt the blob in memory, use it, and re-encrypt (fresh nonce) if it changed.
- The encryption context binds a ciphertext to its group: copying a blob into another group fails to decrypt. CloudTrail logs the context, so the audit trail shows which group was decrypted and when, but not the contents.
- Fallback if the `cryptography` wheel causes build trouble: call `kms:Encrypt` directly on the blob (4 KB limit, enough for about 150 members with short ids).

### 3.3 KMS key policy (the "even the admin can't peek" control)
- Account root principal: key **administration** actions only (describe, enable/disable, put policy, schedule deletion, tags). No `Decrypt`, `Encrypt` or `GenerateDataKey`.
- Lambda execution role: `kms:GenerateDataKey` and `kms:Decrypt`, only with `kms:EncryptionContext:app = secret-santa`.
- Because KMS key policies are authoritative, IAM policies such as AdministratorAccess don't grant decrypt on this key. An admin can still change the key policy, which is a logged, visible act. We state this limitation honestly.

### 3.4 Known, accepted leaks (documented, not hidden)
- A member whose assignment changes learns their new recipient. In a one-step repair, they could infer the leaver's old recipient. The leaver is gone, so this is minor.
- Member display names and the member count are visible to group members (needed to set rules).
- The operator of the AWS account could change the key policy. That is logged and auditable, not invisible.

## 4. Data model (DynamoDB, single table `santa`)

| PK | SK | Attributes |
|---|---|---|
| `GROUP#{gid}` | `META` | name, budgetInr, giftBy, status (`OPEN`/`DRAWN`), organizerId, inviteCode, memberCount, version, createdAt |
| `GROUP#{gid}` | `MEMBER#{mid}` | displayName, status (`ACTIVE`/`LEFT`), joinedAt, wishlistCipher, wishlistNonce |
| `GROUP#{gid}` | `RULE#{midA}#{midB}` | blocked pair, ids sorted so each pair has one item |
| `GROUP#{gid}` | `DRAW` | cipher, nonce, encDataKey, drawVersion, drawnAt, method, stats `{n, elapsedMs, attempts}` |
| `TOKEN#{sha256}` | `TOKEN` | gid, mid, role (`MEMBER`/`ADMIN`) |
| `INVITE#{code}` | `INVITE` | gid |

- The wishlist uses the same group data-key scheme (encryption context adds `memberId`).
- No GSI needed: every page loads with one `Query(PK = GROUP#gid)` plus one token lookup.

## 5. Concurrency and idempotency (NFR-R5)
- **Draw once:** one transaction updates `META` with condition `status = OPEN AND version = :v` and puts `DRAW` with `attribute_not_exists(PK)`. A double click or retry gets 409 `ALREADY_DRAWN`.
- **Repair:** one transaction updates `DRAW` with condition `drawVersion = :v`, sets the member's status to `LEFT`, and decrements `memberCount`. On conflict, re-read and recompute (max 3 tries). Two simultaneous dropouts end up applied one after the other, never lost.
- **Rules are locked after the draw** (the condition `status = OPEN` applies to rule writes).

## 6. API (HTTP API → one Lambda, Powertools resolver)

Auth header: `Authorization: Bearer <token>` (member or admin token).

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/groups` | none | Create group → `{groupId, adminToken, memberToken, inviteCode}` |
| POST | `/join` | none | `{inviteCode, name}` → `{groupId, memberToken}` |
| GET | `/groups/{gid}` | admin or member | Group info, member names, rule list (admin), draw status |
| POST | `/groups/{gid}/rules` | admin | Block a pair `{a, b}` |
| DELETE | `/groups/{gid}/rules/{a}/{b}` | admin | Unblock |
| POST | `/groups/{gid}/check` | admin | Feasibility, certificate and suggestions (no draw) |
| POST | `/groups/{gid}/draw` | admin | Run the draw once → `{status, stats}` (no assignments) |
| POST | `/groups/{gid}/members/{mid}/remove` | admin | Dropout + repair → `{changedCount}` (who changed is not returned) |
| GET | `/me` | member | My profile, my wishlist, and after the draw: my recipient's name and wishlist, plus a changed flag |
| PUT | `/me/wishlist` | member | Save wishlist |
| POST | `/me/leave` | member | Leave the group (dropout + repair) |
| POST | `/lab/run` | none (throttled, n ≤ 2,000) | Engine Lab: generate a group, draw, optional dropouts; returns timing, method, validity and repair sizes, no stored data |

**Errors:** `400 VALIDATION`, `401 NO_TOKEN`, `403 WRONG_ROLE`, `404 NOT_FOUND`, `409 ALREADY_DRAWN / STALE / LOCKED`, `422 INFEASIBLE` (with certificate).

## 7. Frontend screens
1. **Home:** "Start a Secret Santa" form plus "Join with a code".
2. **Organiser:** invite link (copy), member list, rule editor (pick two names → block), **Check** and **Draw** buttons, the impossible-rules explanation card, remove member (shows "1 assignment changed" only), a privacy note ("even you can't see the list").
3. **Member:** wishlist editor. After the draw: "You're buying for **Priya**" plus her wishlist, and a banner if it changed.
4. **Engine Lab:** sliders (group size, rule density, dropouts), "Run 1" and "Run 1,000", a live results table (time, method, valid ✓, repair size), and an impossible-case example with its explanation.

Mobile-first, a calm festive look, and plain-language messages.

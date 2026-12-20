# 🎁 Secret Santa, sorted

**A Christmas gift exchange for friends in different cities: fair draws that respect your rules, dropouts fixed with the fewest possible changes, and pairings nobody can see, not even the organiser or the AWS admin.**

Built on AWS for **WeMakeDevs × AWS Winter Hacks 2026** ("Secret Santa, Sorted" brief).

| | |
|---|---|
| **Live app** | https://main.d84usjxlqtbkr.amplifyapp.com |
| **Engine Lab** (run the real engine on Lambda) | https://main.d84usjxlqtbkr.amplifyapp.com/lab |
| **API health** | https://uk1o6kjwbe.execute-api.ap-south-1.amazonaws.com/health |
| **Demo video** | https://youtu.be/AzfB-jG6MBI |

---

## The problem

Running Secret Santa online for friends spread across Delhi, Bengaluru, Mumbai and Pune breaks in three ways:

1. **Draws fail when some pairs are off-limits.** Couples and siblings shouldn't draw each other. A random shuffle can get stuck or hand someone their own name, and with enough rules a valid draw may not exist at all, with nobody able to say why.
2. **People drop out after the draw.** Redoing everything annoys everyone (some already bought gifts) and exposes the assignments to whoever reruns it.
3. **The organiser can see everything.** They usually play too, but most tools store the full list in plain text.

## What it does

- **Create a group, share one link.** Friends join with no signup and write a private wishlist that only their Santa sees.
- **Rules:** "these two can't draw each other".
- **Check:** if the rules make a draw impossible, the app explains exactly why ("Aman can't buy for anyone under the current rules") and offers one-click fixes.
- **Draw once:** each person sees only their own match. Double clicks can't create a second draw.
- **Dropout:** remove someone after the draw and the engine repairs it with the provably minimal number of changes (usually one). Only affected people get a "your match changed" notice. If removing them would make the draw impossible, the app refuses and explains why.
- **Private by design:** pairings are encrypted with AWS KMS, and the key policy lets only the app's Lambda decrypt them. Even the account's admin user gets `AccessDenied`.

## How it works

```mermaid
flowchart LR
  U[Browser<br/>React app on Amplify Hosting] -->|HTTPS + secret link token| G[API Gateway<br/>HTTP API, throttled]
  G --> L[Lambda · Python 3.12<br/>santa_api + santa_engine]
  L <-->|transactions,<br/>conditional writes| D[(DynamoDB<br/>single table)]
  L -->|GenerateDataKey / Decrypt<br/>encryption context = group| K[KMS key<br/>decrypt: Lambda role ONLY]
  K -.->|every call logged| T[CloudTrail]
  L -.-> W[CloudWatch Logs]
```

### The draw engine (`backend/src/santa_engine`, pure Python, no AWS code)
- **Model:** a valid draw is a **perfect matching** in a bipartite graph (givers → receivers, an edge unless it's the same person or a blocked pair).
- **Feasibility:** if everyone may draw at least n/2 people, a draw is **guaranteed** (Hall's theorem): O(n), no graph needed. Otherwise **Hopcroft–Karp**, O(E·√V).
- **Impossible rules get an explanation:** a **Hall-violator certificate** ("these k people can only buy for fewer than k people"), plus the rule removals that fix it. Every certificate is re-checked by an independent verifier.
- **Fair draws:** **rejection sampling** with a cryptographically secure RNG makes every valid draw *exactly* equally likely (chi-square tested). For very dense rules it falls back to swap/matching + Markov-chain mixing (approximately uniform, labelled). Exact uniform sampling in general is #P-hard, so we say so.
- **Minimal dropout repair:** the leaver's Santa has nobody and the leaver's recipient has no Santa. A BFS finds the **shortest alternating path** between them, which is provably the fewest changed assignments. If none exists, the remaining group is impossible (Berge), and the API returns the certificate instead.

### Privacy
- The whole draw is one **AES-256-GCM** blob under a fresh **KMS data key** (envelope encryption). Rewriting the whole blob on every repair hides which entries changed.
- The **KMS key policy** gives the account management rights only: no `Decrypt`, no `CreateGrant`. **Only the Lambda role** may `GenerateDataKey`/`Decrypt`, and only with the encryption context `app=secret-santa`. The group id is bound into the context and the AES associated data, so a ciphertext can't be replayed into another group.
- **No accounts, no passwords:** 128-bit secret links. Only SHA-256 hashes are stored. Tokens travel in the URL **hash** (`#t=…`), which browsers never send to servers.
- The organiser's API never returns an assignment. A member only ever gets their own match and that person's wishlist. Logs never contain pairings.

### Correctness under concurrency
- **Exactly one draw:** a DynamoDB transaction conditional on `status = OPEN AND version = :v`.
- **Simultaneous dropouts:** optimistic locking on `drawVersion`, with retry and recompute.
- **Rules lock after the draw.**

## Results

**Stress test: 100,000 random and adversarial groups, 0 failures** (GitHub Actions, [raw results](docs/results/stress.json))
- 72,866 valid draws, every one independently verified
- 27,134 impossible groups, every explanation verified
- 121,111 dropout repairs, all valid; **80% changed exactly one assignment**; small-group repairs proven minimal by brute force

**Speed:** engine benchmark, couples + 2% random rules ([table](docs/results/benchmark.md))

| Group size | Draw p99 | Repair p99 |
|---|---|---|
| 100 | 5.7 ms | 0.4 ms |
| 1,000 | 46 ms | 14.7 ms |
| 5,000 | 391 ms | 503 ms |

On AWS Lambda (1769 MB): a 1,000-person draw takes about **47 ms** median.

**Live AWS check: 14/14** ([output](docs/results/live_smoke.txt)): full flow through the public API, a second draw refused, dropout repaired with 1 of 7 changed, the leaver's link revoked, the database holding only ciphertext, and **the developer's own admin IAM user denied KMS decrypt**.

**Privacy audit: 6/6** ([output](docs/results/privacy_audit.txt)): DynamoDB scan (draw is ciphertext only, wishlist marker absent in plaintext), organiser API response leak check, member/leaver access isolation, admin IAM user denied `kms:Decrypt`, CloudWatch logs scan (70 events, 0 leaks), and CloudTrail `Decrypt` check.

**Fairness:** chi-square uniformity test on rejection sampling ([output](docs/results/fairness.txt)): 20,000 draws across 16 valid matchings, χ² = 22.707, df = 15, **p = 0.0902 (PASS)**.

**Tests:** 39 automated tests (unit, Hypothesis property tests, brute-force oracle, fairness, and API flows with mocked AWS) run in CI on every push.

## AWS services and why

| Service | Role | Why |
|---|---|---|
| **Lambda** (Python 3.12) | Runs the API and the engine | Pay per use; the same engine code runs in tests, CI and production |
| **API Gateway** (HTTP API) | Public HTTPS API, CORS, throttling (20 rps / burst 50) | Cheap, simple, protects the public Engine Lab |
| **DynamoDB** | Groups, members, rules, sealed draw | Transactions + conditional writes for exactly-once draws and safe concurrent repairs |
| **KMS** | Envelope encryption of draws and wishlists | Key policy makes the pairings unreadable to humans, including admins |
| **CloudTrail** | Audit of every KMS call | Shows who decrypted what, and when (by group id) |
| **CloudWatch Logs** | Structured logs (Powertools) | Debugging without ever logging pairings |
| **Amplify Hosting** | The React website | HTTPS hosting in minutes, single-page-app routing |
| **AWS SAM / CloudFormation** | Infrastructure as code | One template, `sam build && sam deploy` |
| **IAM** | Least-privilege role for the Lambda | Table access only; KMS access granted by the key policy |

## Repository layout

```
backend/
  src/santa_engine/   draw engine (matching, feasibility + certificates, sampling, repair, verifiers)
  src/santa_api/      AWS glue: DynamoDB store, KMS crypto, tokens, use cases, Engine Lab
  src/handlers/api.py HTTP routes (Powertools)
  tests/              engine + API tests (pytest, Hypothesis, moto)
  bench/              stress test, benchmark, generators
  template.yaml       SAM: DynamoDB, KMS key + policy, IAM role, API Gateway, Lambda
frontend/             Vite + React + TypeScript + Tailwind website
scripts/              deploy_frontend.py (Amplify), smoke_live.py (end-to-end check), privacy_audit.py (6-point audit)
docs/                 requirements, design, plans, test plan, deployment, LOG.md, results/
```

## Run it yourself

```bash
# engine + API tests
cd backend
python -m venv .venv && .venv/Scripts/activate      # Windows; use .venv/bin/activate on macOS/Linux
pip install -r requirements-dev.txt
pytest
python -m bench.stress --instances 500 --max-n 200   # quick stress run

# deploy the backend (AWS credentials configured, region ap-south-1)
sam build && sam deploy

# deploy the website to Amplify (from the repo root)
python scripts/deploy_frontend.py

# live end-to-end check and 6-point privacy audit against your stack
python scripts/smoke_live.py
python scripts/privacy_audit.py
```

## Limitations (honest)

- The dense-rules fallback is **approximately** uniform. Exact uniform sampling is #P-hard in general. The normal path is exactly uniform.
- Secret links are the login: anyone holding someone's link can act as them. There are no accounts by design (zero-signup joining).
- A member whose match changes after a dropout learns their new person, and could infer who the leaver had. The leaver is gone, so we accept this.
- An AWS account admin *could* rewrite the KMS key policy to grant themselves decrypt. That is an explicit, CloudTrail-logged act, not a silent peek.
- No email/SMS notifications (SMS to India needs DLT registration). Members see updates when they open their link.

## Docs

[Requirements](docs/01-requirements.md) · [Design](docs/02-design.md) · [Implementation plan](docs/03-implementation-plan.md) · [Test plan](docs/04-test-plan.md) · [Deployment](docs/05-deployment.md) · [Project log](docs/LOG.md)

## AI tools used

**Claude Code** (Anthropic) was used for coding assistance, documentation and review, as the hackathon rules require us to disclose.

## License

MIT

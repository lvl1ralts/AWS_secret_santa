# 03 · Implementation Plan

What we build, in what order, and with what tools. Design details are in [02-design.md](02-design.md).

## 1. Tech stack decisions

### Decision record: what language for the engine? (C++ vs others)

**Question.** C++ is the fastest language. Should the draw engine (and the stress test) be in C++?

**Decision: Python 3.12 for the engine and the API, with performance-aware algorithms, measured with benchmarks.**

| Option | Speed | Risk in our ~28 hours | Verdict |
|---|---|---|---|
| **C++** | Fastest raw speed | Needs a custom Lambda runtime or Python bindings, cross-compiling on Windows, and a second codebase. A C++ stress test would test a different program from the one in production | Rejected |
| Rust | Very fast, safe | Same packaging problem; neither of us uses it daily | Rejected |
| TypeScript | Fast enough | Splits backend logic across two languages; Python is our stronger backend language | Rejected |
| **Python** | Slower per operation, but our algorithms do very little work | Native on Lambda, fastest for us to write and test, Hypothesis gives strong property testing | **Chosen** |

**Why speed isn't the language here.** Real Secret Santa groups have 5 to 500 people. The algorithm choice matters thousands of times more than the language:
- The fast path proves feasibility in O(n) without building any graph.
- Rejection sampling costs O(n) per try and needs only a handful of tries in real groups.
- Repair is usually a single check.

We set hard performance targets (NFR-P1 to P4) and publish measured numbers. If a target is missed, we optimise the algorithm first. A compiled extension is a last resort, not a starting point. The stress run (100k+ instances) runs in **GitHub Actions**, not on the laptop, so raw harness speed doesn't matter.

**What an interviewer hears:** we chose the boring, deployable option and proved it's fast enough with numbers, instead of paying a complexity cost for speed we don't need.

### Full stack
| Layer | Choice | Why |
|---|---|---|
| Engine | Python 3.12, standard library only | Same code in tests, CI and Lambda; no dependencies to break |
| API | AWS Lambda (Python) + API Gateway HTTP API + Powertools for AWS Lambda | Serverless, cheap, simple routing, structured logs |
| Database | DynamoDB single table, on-demand | Conditional writes and transactions give us exactly-once draws and safe repairs |
| Encryption | AWS KMS (envelope encryption) + `cryptography` (AES-GCM) | Assignments encrypted at rest; key policy blocks humans from decrypting |
| Audit | CloudTrail (default event history) | Every KMS decrypt is recorded |
| Infra as code | AWS SAM (`template.yaml`) | One command deploys everything |
| Frontend | React + Vite + TypeScript + Tailwind | Fast to build, works on phones |
| Hosting | AWS Amplify Hosting (manual zip deploy from the CLI) | HTTPS URL; worked on new accounts for past winners |
| Tests | pytest + Hypothesis (property tests) + moto (mock AWS) | Strong correctness evidence |
| CI | GitHub Actions: tests on every push, stress run on demand | Heavy work off the laptop |

## 2. Repository layout

```
AWS_secret_santa/
├─ backend/
│  ├─ src/
│  │  ├─ santa_engine/        # PURE library: no AWS imports (a test enforces this)
│  │  │  ├─ __init__.py       # public API: check, draw, remove_member, add_member, verify_*
│  │  │  ├─ model.py          # Problem, DrawResult, Certificate, RepairResult, errors
│  │  │  ├─ graph.py          # allowed(u, v), degrees, adjacency builder
│  │  │  ├─ matching.py       # Hopcroft–Karp + alternating search
│  │  │  ├─ feasibility.py    # fast path, certificate, suggestions
│  │  │  ├─ sampling.py       # rejection sampling + matching/MCMC fallback
│  │  │  ├─ repair.py         # dropout repair, late joiner
│  │  │  └─ verify.py         # independent checkers (never shares logic with the solvers)
│  │  ├─ app/                 # AWS glue
│  │  │  ├─ store.py          # DynamoDB reads/writes, transactions
│  │  │  ├─ crypto.py         # KMS data keys + AES-GCM
│  │  │  ├─ tokens.py         # random tokens, SHA-256 hashing, lookup
│  │  │  └─ service.py        # use cases: create, join, rules, check, draw, me, leave/remove, lab
│  │  ├─ handlers/api.py      # Powertools HTTP routes → service
│  │  └─ requirements.txt
│  ├─ tests/
│  │  ├─ engine/              # unit, property, brute-force oracle, fairness
│  │  └─ api/                 # moto-backed end-to-end flows, privacy, concurrency
│  ├─ bench/
│  │  ├─ generators.py        # random + adversarial group generators
│  │  ├─ stress.py            # 100k+ instances, validity + latency report (JSON)
│  │  ├─ benchmark.py         # timing table for n = 10 … 5,000
│  │  └─ fairness.py          # chi-square uniformity test
│  ├─ template.yaml           # SAM: table, KMS key + policy, role, API, function
│  ├─ requirements-dev.txt
│  └─ pyproject.toml          # pytest + ruff config
├─ frontend/                  # Vite + React + TS + Tailwind
│  └─ src/pages/              # Home, Organiser, Member, EngineLab
├─ scripts/
│  ├─ privacy_audit.py        # checks DB + logs for plaintext; checks admin decrypt is denied
│  └─ deploy_frontend.ps1     # build + Amplify manual deploy
├─ .github/workflows/
│  ├─ ci.yml                  # lint + tests on push
│  └─ stress.yml              # manual: full stress + benchmark, uploads results
└─ docs/                      # this documentation + LOG.md + results/
```

## 3. Engine API (the contract everything else builds on)

```python
# santa_engine/model.py
@dataclass(frozen=True)
class Problem:
    members: tuple[str, ...]                 # member ids, unique, len >= 2
    blocked: frozenset[frozenset[str]]       # unordered pairs that can't draw each other

@dataclass(frozen=True)
class Certificate:                           # proof that no valid draw exists
    people: tuple[str, ...]                  # S
    can_only_buy_for: tuple[str, ...]        # N(S), always shorter than S
    suggestions: tuple[tuple[str, str], ...] # blocked pairs whose removal makes it feasible

@dataclass(frozen=True)
class DrawResult:
    assignment: dict[str, str]               # giver -> receiver
    method: str                              # "rejection" | "matching_mcmc"
    attempts: int
    elapsed_ms: float

@dataclass(frozen=True)
class RepairResult:
    assignment: dict[str, str]
    changed: tuple[str, ...]                 # givers whose receiver changed
    elapsed_ms: float

class InfeasibleError(Exception):            # carries .certificate
    ...

# santa_engine/__init__.py
def check(problem: Problem) -> Certificate | None
def draw(problem: Problem, rng: random.Random | None = None) -> DrawResult        # raises InfeasibleError
def remove_member(problem: Problem, assignment: dict[str, str], leaver: str,
                  rng: random.Random | None = None) -> RepairResult              # raises InfeasibleError
def add_member(problem: Problem, assignment: dict[str, str], newcomer: str,
               rng: random.Random | None = None) -> RepairResult                 # stretch
def verify_draw(problem: Problem, assignment: dict[str, str]) -> list[str]       # list of violations
def verify_certificate(problem: Problem, cert: Certificate) -> bool
```

- `rng` defaults to `secrets.SystemRandom()`. Tests pass a seeded `random.Random` for reproducibility.
- Inputs are validated (unknown ids, duplicates, self-blocks, n < 2) and raise `ValueError` with a clear message.

## 4. Build order and timeline

All times IST. Solo build. Each milestone ends with a commit, a push and a LOG.md entry, and each piece is deployed as soon as it works.

| When | Work | Milestone |
|---|---|---|
| **Sat (done by 17:45)** | Engine: model, matching, feasibility + certificate, sampling, repair, verify; unit, property, oracle and fairness tests; stress + benchmark tooling; CI | **M1: done** (100k stress run passed) |
| **Sat 18:00–22:00** | Backend: service (use cases), Lambda handler, SAM template (table, KMS key + policy, role, API); API tests with mocked AWS; deploy as soon as AWS credentials work | **M2: deployed API, draw + repair + privacy work via curl** |
| **Sat 22:00–02:00** | Frontend: Home, Organiser and Member screens against the live API; first Amplify deploy | **M3a: live website** |
| **Sun 09:00–12:00** | Engine Lab page; privacy audit script against the live stack; README results section | **M3: full flow live, numbers published** |
| **Sun 12:00–15:00** | UI polish, error states, architecture diagram, screen recordings | **M4: feature freeze at 15:00** |
| **Sun 15:00–19:30** | Video (script, record, edit to ≤ 2:55, upload unlisted) and writeup | **M5: video + writeup ready** |
| **Sun 19:30–22:00** | Make the repo **public**, check the video plays signed out, final checks, submit | **Submitted by 22:00** (2 h buffer) |

**Prerequisite for M2:** AWS credentials configured on the laptop (`aws configure`, region `ap-south-1`) and a budget alert set. AWS CLI 2.44.2 and SAM CLI 1.175.0 are already installed.

## 5. Cut list (cut from the bottom, never the top)

| Never cut | Cut first if behind |
|---|---|
| Engine correctness + verifier | Late joiner |
| Dropout repair (minimal) | Engine Lab "Run 1,000" (keep "Run 1") |
| Draw encryption + KMS key policy | Rule-removal suggestions in the certificate |
| Stress + benchmark results | Wishlist encryption (keep draw encryption) |
| Deployed live URL + video | Amplify (fall back to S3 static website) |

## 6. Conventions
- **Commits:** small and frequent, short informal messages ("draw algo works", "fix repair bug"). Push after every milestone at least.
- **Log:** every decision, problem and fix goes into `docs/LOG.md` with an IST timestamp.
- **Python:** 3.12, type hints, `ruff` for lint, `pytest` for tests. The engine has zero third-party imports.
- **TypeScript:** strict mode; one API client module; no secrets in the frontend.
- **Secrets:** never committed. AWS credentials live only in `~/.aws`. `.gitignore` covers `.env` and keys.
- **AI tools:** Claude Code is used for coding help and is listed in the submission writeup (a hackathon rule).

## 7. Environment setup

**Backend (once):**
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

**Frontend (once):**
```powershell
cd frontend
npm install
npm run dev
```

**AWS (once, in your own terminal):** create a $10 budget alert, create an IAM user for the CLI, then run `aws configure` with region `ap-south-1`. Never paste keys into chat or commit them.

**Deploy:**
```powershell
cd backend
sam build
sam deploy --guided   # first time: stack name secret-santa, region ap-south-1
```
Frontend: `scripts/deploy_frontend.ps1` builds `frontend/dist`, zips it, and uploads it as an Amplify manual deployment.

## 8. Definition of done (for the whole project)
- [ ] All engine tests pass in CI, including property and oracle tests
- [ ] Stress run: ≥ 100k instances, 0 invalid draws, 0 invalid certificates, 0 crashes (results in `docs/results/`)
- [ ] Benchmarks meet NFR-P1 to P4 (table in README)
- [ ] Fairness chi-square passes for the normal path
- [ ] Privacy audit passes, and admin KMS decrypt is shown to be denied
- [ ] Live URL works on a phone in incognito
- [ ] README: what it is, how it works, architecture, results, how to run, limitations, AI tools used
- [ ] Video ≤ 2:55, public or unlisted, plays signed out
- [ ] Repo public; submitted before 22:00 IST Sunday

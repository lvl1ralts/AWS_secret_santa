# Project Log

A running record of what we planned, decided, built and fixed, newest entries at the bottom.
All times are IST. Each entry says **what** happened and **why**.

---

## Sat 19 Dec 2026

### 16:35 · Project kickoff

**What we're building.** The "Secret Santa, Sorted" brief for WeMakeDevs × AWS Winter Hacks 2026:
run a Christmas gift exchange for friends in different cities. Set a budget, let people share a
wishlist privately, and tell each person who they drew.

**The two hard parts named in the brief** (these are what we must solve properly and prove in the video):
1. **A valid draw when some pairs are off-limits.** Nobody draws themselves; couples, siblings or
   roommates can be blocked from drawing each other. Random "names from a hat" can get stuck or
   produce an invalid draw, so we need an algorithm that always finds a valid draw if one exists,
   explains which rules make it impossible if none exists, and stays fair (every valid draw equally likely).
2. **A late dropout without revealing assignments.** If someone leaves after the draw, repair it by
   changing as few assignments as possible, without the organiser (or anyone reading the database)
   learning who drew whom.

**Deadline.** Submissions close **Sun 20 Dec 2026, midnight IST**. Target: submit by 22:00 IST.

**Submission needs.** A public GitHub repo, a demo video under 3 minutes on YouTube (public or unlisted),
and a short writeup (problem, build, where AWS fits, AI tools used).

**Team.** Solo build.

### 16:35 · Decisions

| Decision | Detail | Why |
|---|---|---|
| Repo | `lvl1ralts/AWS_secret_santa`, created today, **private for now** | Must be switched to **public** before submitting |
| Commits | Small, frequent commits from the terminal (git + GitHub CLI) | The rules check that git history matches the event dates |
| Logging | This file records every plan, decision and fix from kickoff onward | So anyone (including judges) can follow the build |
| App name | **Not decided yet.** Shortlist: GiftLoop, SealedSanta | Needed for the video and writeup |

### 16:35 · Planned feature set (first draft)

**Core (must build)**
- Create a group: name, budget, gift-arrival date
- Invite friends by link; simple login
- Private wishlist per person (likes, sizes, don't-wants) and delivery address, visible only to that person's Secret Santa
- Off-limits rules set by the organiser (couples, siblings, roommates, last year's pairs)
- One-click draw: each person sees only who they're buying for, plus that person's wishlist
- No peeking: the organiser can't see the full list either
- Late dropout repair that changes as few assignments as possible

**Extras (only if time allows)**
- Anonymous chat between a Santa and their giftee ("what's your size?")
- Gift status: bought → shipped → received
- AI gift ideas that fit the wishlist and budget
- Reveal-day animation of the full chain (A → B → C → … → A)
- Reminders before the shipping deadline

**How we'll prove the hard parts in the video**
- A stress test: thousands of draws with random rules, all valid or correctly reported impossible
- A dropout demo: remove one person, show that only one other assignment changed
- A privacy check: neither the organiser's screen nor the database reveals who drew whom

### 16:35 · Planned AWS services (first draft)

| Need | Service |
|---|---|
| Website hosting | AWS Amplify |
| Login | Amazon Cognito |
| Draw and dropout logic | AWS Lambda |
| Groups, wishlists, assignments | Amazon DynamoDB |
| Encrypting assignments so nobody can peek | AWS KMS |
| Reminders and reveal day | Amazon EventBridge Scheduler |
| AI gift ideas (optional) | Amazon Bedrock |

### 16:35 · Next steps
1. Choose the app name.
2. Write the feature spec and architecture in `docs/`.
3. AWS account setup: budget alert, IAM user, `aws configure` (the AWS CLI and SAM CLI are already installed on the dev laptop).
4. Start building the draw algorithm and its tests first, since it's the core hard part.

### 16:49 · Scope locked: three focus features

Following "one feature that works beats five that almost do", the build centres on:
- **F1 · Draw engine:** fast, never produces an invalid draw, explains impossible rules
- **F2 · Dropout repair:** fixes the draw with the fewest possible changes, proven minimal
- **F3 · Privacy:** nobody (organiser, database reader, AWS admin) can see who drew whom

Everything else (groups, invite links, wishlists, rules UI) exists only to support these. Stretch items (late joiner, addresses, reveal day, anonymous questions, AI gift ideas) wait until the three are done, tested and deployed.

### 16:49 · SDLC docs written

- [01-requirements.md](01-requirements.md): problem, users, scope, functional requirements (FR-1 to FR-15), performance, reliability, fairness, privacy targets, acceptance criteria
- [02-design.md](02-design.md): architecture, engine algorithms with proofs, privacy threat model, data model, API, concurrency
- [03-implementation-plan.md](03-implementation-plan.md): stack decisions, repo layout, engine API contract, timeline, cut list, setup
- [04-test-plan.md](04-test-plan.md): property invariants, brute-force oracle, stress, benchmark, fairness, privacy audit, QA checklist

### 16:49 · Key technical decisions

| Decision | Choice | Why |
|---|---|---|
| Engine language | **Python 3.12**, not C++ | Group sizes are small (5 to 500), so the algorithm matters far more than the language. C++ would need a custom Lambda runtime and a second codebase, and a C++ stress test wouldn't test the code that actually runs. We prove speed with benchmarks instead |
| Draw model | Bipartite perfect matching | Gives proven algorithms (Hopcroft–Karp), proofs and exact explanations (Hall's theorem) |
| Feasibility | Fast path if everyone has at least n/2 options (guaranteed feasible), else Hopcroft–Karp | O(n) for real groups, O(E·√V) worst case |
| Impossible rules | Hall certificate: "these k people can only buy for fewer than k people", plus rule removals that fix it | Explains the problem instead of just failing |
| Fair draw | Rejection sampling with a cryptographically secure RNG (exactly uniform); matching + random swaps as a fallback for dense rules (approximately uniform, labelled) | Exact uniform sampling in general is #P-hard, so we're honest about the fallback |
| Dropout repair | Shortest alternating path (BFS) from the leaver's Santa to the leaver's recipient | Provably the fewest changed assignments; usually exactly 1 |
| Privacy | Whole draw stored as one AES-256-GCM blob with a KMS data key; key policy lets only the Lambda role decrypt; CloudTrail logs every decrypt; tokens stored as SHA-256 hashes | Even the AWS admin user gets AccessDenied on decrypt; nobody can tell which entries changed in a repair |
| Login | Personal secret links (128-bit tokens), no accounts | Friends join in under a minute with no signup. Cognito is deferred unless time allows |
| Stress runs | GitHub Actions, not the laptop | Keeps load off the laptop; results committed to `docs/results/` |

### 16:49 · Timeline (IST)

| Milestone | Target |
|---|---|
| M1 · Engine passes all tests | Sat 21:30 |
| M2 · API deployed; draw, repair and privacy work | Sun 01:30 |
| M3 · Live URL, full flow, numbers published | Sun 13:00 |
| M4 · Feature freeze | Sun 16:00 |
| M5 · Video and writeup ready | Sun 20:00 |
| Submitted (repo made public first) | Sun 22:00 |

**Needed before M2:** AWS credentials configured on the laptop (`aws configure`, region `ap-south-1`) and a budget alert set. App name is still open (GiftLoop, SealedSanta or other).

### 16:55 · Deployment plan

How the app gets onto AWS, written up in [05-deployment.md](05-deployment.md):
- **Backend:** one SAM template (`backend/template.yaml`) → `sam build` + `sam deploy` → CloudFormation stack `secret-santa` in ap-south-1 with API Gateway, Lambda, DynamoDB, the KMS key and its policy, and the IAM role. Updates are the same two commands, with automatic rollback on failure.
- **Frontend:** `npm run build` → zip uploaded to **Amplify Hosting** with the AWS CLI (manual deployment) → HTTPS URL. S3 static website is the backup.
- **GitHub:** holds the code and runs tests and the stress run in Actions. It doesn't deploy (an OIDC deploy role isn't worth the time).
- **One-time setup:** root MFA, a $10 budget alert, IAM user `santa-dev`, then `aws configure` (region ap-south-1) in their own terminal.
- **Expected cost:** well under $1 for the event (the KMS key is the only paid item, about $1/month prorated).

### 17:01 · Deploy as we go

Decision: deploy each piece to AWS as soon as it works (backend first, then the frontend), instead of one big deploy at the end. That way problems with the new AWS account show up early, and there's always a working live version.

### 17:01 · Started M1: draw engine

### 17:08 · M1 done: draw engine works and is tested

**Built** (`backend/src/santa_engine/`, pure Python, no AWS code):
- `feasibility.py`: fast path (everyone has ≥ n/2 options → guaranteed), else Hopcroft–Karp; impossible groups get a Hall certificate plus rule removals that would fix them
- `sampling.py`: rejection sampling (exactly uniform); `swap_mcmc` fallback for big groups with many rules; `matching_mcmc` fallback for dense rules; every draw passes an independent verifier before it's returned
- `repair.py`: dropout repair and late joiner via the shortest alternating path (fewest changes)
- `verify.py`: independent checkers that share no code with the solvers

**Tests:** 29 passing in about 4 s (unit cases, Hypothesis property tests on random groups, brute-force checks that repairs are truly minimal, a chi-square fairness test). Lint clean.

**Local stress run** (500 random + adversarial groups, up to 200 people): **0 failures**, 548 dropout repairs, 78% of repairs changed exactly 1 assignment.

**Benchmark (laptop):**

| Target | Measured |
|---|---|
| 100 people, draw p99 < 20 ms | 1.9 ms |
| 1,000 people, draw p99 < 200 ms | 32.7 ms |
| 1,000 people, dense adversarial rules, < 2 s | 0.76 s |
| 1,000 people, repair p99 < 20 ms | 10.8 ms |

**Added:** `bench/` (generators, stress runner, benchmark) and GitHub Actions: `ci.yml` runs lint + tests + a 2,000-group stress run on every push; `stress.yml` (manual) runs the full 100k stress, the benchmark and the fairness test on GitHub's machines.

**Design note:** the fallback's mixing loop uses a fast generator seeded with 128 bits from the secure RNG (see design doc §2.3).

**Next (M2):** AWS backend: SAM template, DynamoDB, KMS envelope encryption, API. Needs AWS credentials on the laptop.

### 17:14 · M2 started: backend building blocks

Written so far in `backend/src/santa_api/`: `config.py` (limits like 500 members max), `errors.py` (plain-language API errors), `tokens.py` (128-bit secret links, stored only as SHA-256 hashes), `crypto.py` (KMS envelope encryption with AES-256-GCM, encryption context bound to group and purpose), `store.py` (DynamoDB single-table access and transactions).

Still to do: `service.py` (use cases), the Lambda handler, the SAM template, and API tests with mocked AWS. Paused here to set up AWS credentials (`docs/05-deployment.md` §2); deploying waits for that.

CI on GitHub passed for the engine commit. The full 100k stress run is running in GitHub Actions.

### 17:46 · Full 100k stress run passed (GitHub Actions)

Ran on GitHub's machines (`stress.yml`, 23 minutes, 4 workers). Results committed in [results/](results/).

| | Result |
|---|---|
| Random + adversarial groups | **100,000** (sizes 2 to 1,000) |
| Valid draws | 72,866, **all verified valid** |
| Impossible groups | 27,134, **every explanation verified** |
| Dropout repairs | 121,111, all valid; 80% changed exactly 1 assignment, 98% changed at most 2 |
| Repairs checked minimal by brute force | all small-group repairs (n ≤ 7) matched the true minimum |
| Failures / crashes | **0 / 0** |
| Method used | rejection 48,443 · swap_mcmc 8,233 · matching_mcmc 16,190 |

**Benchmark on GitHub's runner** (couples + 2% random rules): 100 people: draw p99 5.7 ms · 1,000 people: draw p99 46 ms, repair p99 14.7 ms · 5,000 people: draw p99 391 ms · 1,000 people, 60% dense adversarial rules: draw 0.69 s. All targets met (NFR-P1 to P4). Fairness chi-square test passed.

Note: the stress run's latency buckets mix in the deliberately adversarial families (dense rules, near-impossible groups), so its p99s are higher than the typical-rules benchmark. Typical-rules targets are judged by the benchmark table.

### 17:46 · Plan updated: solo build

Timeline in [03-implementation-plan.md](03-implementation-plan.md) §4 rewritten for one person: backend deploy by 22:00 tonight, website by 02:00, Engine Lab + privacy audit Sunday morning, feature freeze 15:00, video + writeup by 19:30, submit by 22:00.

### 23:10 · M2 done: backend live on AWS

**Built:** `santa_api/service.py` (all use cases), `lab.py` (Engine Lab), `handlers/api.py` (13 HTTP routes with Powertools), `template.yaml` (DynamoDB, IAM role, KMS key + strict key policy + alias, HTTP API with CORS and throttling, Lambda, log group). 39 tests passing (29 engine + 10 API flows with mocked AWS).

**Deployed** with `sam build` + `sam deploy` (first try) → stack `secret-santa` in ap-south-1.
- API: https://uk1o6kjwbe.execute-api.ap-south-1.amazonaws.com
- The Windows build packaged the Linux `cryptography` wheel correctly (no Docker needed). Deploy settings saved in `backend/samconfig.toml`.

**Live test** (`scripts/smoke_live.py`, output in [results/live_smoke.txt](results/live_smoke.txt)): **14/14 passed.** Highlights:
- 8-person group with a blocked pair: draw in 0.21 ms inside Lambda, every person sees exactly one valid recipient, the second draw is refused
- dropout: **1 of 7** assignments changed; the leaver's link stops working
- Engine Lab on Lambda: 1,000 people × 5 runs, draw p50 94 ms, all valid
- the DynamoDB draw item is ciphertext only
- **the developer's own admin IAM user is DENIED KMS decrypt (AccessDeniedException)**: privacy holds even against the AWS admin

**Decision:** rules for safe deploys: build, deploy, then run `smoke_live.py` after every backend change.

**Next (M3):** the website (Vite + React): Home, Organiser, Member and Engine Lab pages, deployed to Amplify.

### 23:26 · M3 done: website live on Amplify

**Built** `frontend/` (Vite 8, React 19, TypeScript, Tailwind 4): Home (create group, join by code), Join (`/join/:code`), Organiser (invite link + code, people list with Remove, rules editor, Check with one-click fixes, Draw, "Draw done" card with the privacy note), Member ("You're buying for X" + their wishlist, changed banner, wishlist editor, leave), Engine Lab (runs the real engine on Lambda + the 100k stress results). Personal links keep the token in the URL hash (`#t=…`), which browsers never send to servers.

**Deployed** with `scripts/deploy_frontend.py` (build → zip → Amplify manual deployment, no GitHub connection needed): **https://main.d84usjxlqtbkr.amplifyapp.com**

**Tested in a real browser against AWS:** create group → 4 friends join (live list updates) → block a couple → Check: possible → block Aman with everyone → Check: "Aman can't buy for anyone" + 4 fix buttons → one click fixes it → Draw (0.2 ms) → organiser sees no assignments → member page shows "You're buying for Rohan" → Engine Lab 10 × 1,000 people, about 88 ms per draw, all verified.

**Bug found and fixed:** after the draw, removing someone the rules depend on returned "impossible" (correct), but the page didn't show the message. It now shows "Removing this person would make the draw impossible: …". Removing someone else changed exactly 1 match. Also fixed a header spacing glitch.

**Guide:** wrote a local recording and submission guide (kept outside the public repo).

### 23:28 · Faster Lambda + README for judges

- Lambda memory raised 1024 → 1769 MB (one full vCPU). A 1,000-person draw on Lambda went from about 94 ms to about **47 ms** median. Redeployed with SAM; the live check is still **14/14** (`docs/results/live_smoke.txt` refreshed).
- README rewritten for judges: problem, features, architecture diagram (Mermaid), engine algorithms, privacy design, concurrency, results, AWS services and why, layout, how to run, honest limitations, AI tools used.

### 23:54 · Festive UI redesign complete and live

- Switched the whole website from the dark theme to a warm, playful Indian festive look (cream dot-grid background, bunting banner, chunky dark outlines and offset shadows, Bricolage Grotesque + DM Sans, inline SVG chit bowl, folded chit and gift box).
- Finished the pages that were still on the old styling (`Lab.tsx`, the 404 screen in `App.tsx`, and `public/favicon.svg`) and removed all leftover dark-theme classes.
- Small UX polish inspired by Blinkit's Secret Santa flow: quick budget preset pills (`₹250`, `₹500`, `₹1,000`, `₹2,000`) on Home, festive icons on the feature cards, WhatsApp share + tilted invite code stamp on Organiser, one-shot confetti burst when opening a folded chit (respecting reduced-motion settings), an `"Updated!"` badge if a chit changes after a dropout, non-wrapping `"Keep apart"` button, accessible rule-remove label, and tighter mobile header spacing.
- Redeployed to Amplify (`https://main.d84usjxlqtbkr.amplifyapp.com`) and checked every page in a real browser on both desktop (`1280×800`) and mobile (`390×844`): create group → join friends → impossible rules explained with one-click fix → valid check → draw → folded chit reveal → Engine Lab live run on Lambda (`1,000 × 10`, ~48 ms median). Zero console errors and zero horizontal overflow.
- Caught one mobile polish issue in the browser check (Engine Lab's 3 timing tiles wrapped `ms` onto a second line at 390 px), switched them to a single column on narrow phones (`grid-cols-1 sm:grid-cols-3`), redeployed, and re-verified on mobile.

---

## Sun 20 Dec 2026

### 17:46 · Privacy audit, fairness stats, and repo cleanup

- Added `scripts/privacy_audit.py` and ran it against the live stack (`docs/results/privacy_audit.txt`): **6/6 passed** — DynamoDB scan (draw is ciphertext only, wishlist marker absent in plaintext), organiser API leak check, member/leaver access isolation (403/401), admin IAM user denied `kms:Decrypt`, CloudWatch Logs scan (70 events, 0 leaks of test names or wishlist text), and CloudTrail `Decrypt` lookup (0 unexpected; brand-new events can take 5–15 min to show up).
- Updated `tests/engine/test_fairness.py` and `.github/workflows/stress.yml` (`-s`) so the chi-square stats print cleanly, and refreshed `docs/results/fairness.txt`: 20,000 samples across 16 valid draws, χ² = 22.707, df = 15, p = 0.0902 (PASS).
- Moved the personal demo recording and submission guide out of the repository (kept locally only) and removed links to it from `README.md`.

### 18:43 · Small UI copy cleanup

- Removed the duplicate hero buttons (`Start a Secret Santa`, `See the engine work`) since the form sits right below and Engine Lab is already in the top nav.
- Cleared the grey placeholder examples from the group name and your name inputs on Home.
- Clarified the Engine Lab subtitle so it says right away that it stress-tests the draw engine live on AWS Lambda.

### 18:51 · Celebratory drawn card and cleaner Join input

- Made the Organiser `"The chits are out! 🎉"` card celebratory (big red heading, wiggling gift icon, warm message, blush background), removed the `ms` draw timing from both the card and toast, and removed the KMS notice box from that card.
- Removed the `"Priya"` placeholder from the Join page name input.
- Fixed `Card` so custom festive background colours (`bg-[#e3f4ea]`, `bg-[#ffe0dc]`, `bg-mustard/40`, `bg-paper`) aren't overridden by `bg-white`.

### 18:53 · Simplified header (Engine Lab linked from README)

- Removed the `Home` / `Engine Lab` nav pills from the top bar so the app feels cleaner for friends joining a group; clicking the logo still goes home. `/lab` stays live and is already linked in `README.md` for stress-testing.

### 20:28 · Demo video uploaded

- Uploaded the 2:59 Unlisted demo video (`https://youtu.be/AzfB-jG6MBI`), verified it plays signed out with synced captions, and added the link to `README.md`.

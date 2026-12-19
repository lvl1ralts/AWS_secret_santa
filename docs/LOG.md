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

**Team.** 2 people.

### 16:35 · Decisions

| Decision | Detail | Why |
|---|---|---|
| Repo | `lvl1ralts/AWS_secret_santa`, created today, **private for now** | Must be switched to **public** before submitting |
| Commits | Small, frequent commits from the terminal (git + GitHub CLI) | The rules check that git history matches the event dates |
| Logging | This file records every plan, decision and fix from kickoff onward | So both teammates (and judges) can follow the build |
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

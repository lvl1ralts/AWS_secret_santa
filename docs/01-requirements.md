# 01 · Requirements

Software Requirements Specification for **AWS Secret Santa** (working name; final app name not chosen yet).

## 1. Problem

Friends in different cities want to run a Christmas gift exchange online. Somebody has to organise it, but:

- Drawing names by hand or with a naive random shuffle can fail. The last person may only be left with themselves, or with someone they're not allowed to draw (their partner, their sibling). With enough rules, a valid draw may not exist at all, and nobody can tell why.
- People drop out after the draw. Redoing the whole draw annoys everyone (some already bought gifts) and exposes the assignments to whoever runs it.
- The organiser is usually also playing, so they shouldn't be able to see who drew whom. Most simple tools store the full list in plain text.

## 2. Users

| User | What they want |
|---|---|
| **Organiser** | Create a group, invite friends, set "can't draw each other" rules, run the draw once, handle a dropout, without seeing any assignment |
| **Member** | Join from a link with no signup, write a wishlist, see only who they're buying for and that person's wishlist |
| **Judge / reviewer** | See that the engine is fast, never produces an invalid draw, repairs dropouts minimally, and keeps assignments secret |

## 3. Scope

We follow the brief's advice that one feature that works beats five that almost do. The build centres on **three focus features**. Everything else exists only to support them.

### Focus features
- **F1 · Draw engine (fast, never breaks).** Always finds a valid draw when one exists. When none exists, it explains exactly which people and rules cause it. Every valid draw is equally likely in the normal case, and it stays fast for large groups.
- **F2 · Dropout repair.** When someone leaves after the draw, it repairs the draw by changing the **fewest possible** assignments, proven minimal.
- **F3 · Privacy.** Nobody can see the full list: not the organiser, not someone browsing the database, and not even the AWS admin user without an audited policy change.

### Supporting features (needed for the focus features to be usable)
- Create a group, join by invite link, personal secret link per member, wishlist, blocked pairs, "my assignment" page.

### Stretch (only after the focus features are done, tested and deployed)
- Late joiner added after the draw (same machinery as F2).
- Delivery address visible only to your Santa.
- Reveal-day chain animation.
- Anonymous question to your giftee ("what's your size?").
- AI gift ideas (Bedrock).

### Out of scope
- Payments, shipping, buying gifts.
- Email/SMS notifications (SMS to India needs DLT registration; SES starts in a sandbox).
- Native mobile apps.

## 4. Functional requirements

Priority: **P0** must ship · **P1** should ship · **P2** stretch.

| ID | Requirement | Priority |
|---|---|---|
| FR-1 | An organiser can create a group with a name, budget (INR) and gift-by date, and gets a private admin link | P0 |
| FR-2 | A group has an invite link/code. Anyone with it can join by entering a display name, and receives a personal secret link (no password) | P0 |
| FR-3 | The organiser is also a member of their own group | P0 |
| FR-4 | The organiser can add/remove blocked pairs ("A and B can't draw each other") while the group is open | P0 |
| FR-5 | The organiser can run a **check** that says whether a valid draw exists and, if not, names the people and rules causing it, with suggested rules to remove | P0 |
| FR-6 | The organiser can run the **draw** exactly once. Double clicks or retries never create two draws | P0 |
| FR-7 | Every member can write a wishlist (items, sizes, don't-wants) | P0 |
| FR-8 | After the draw, each member sees only their own recipient and that recipient's wishlist | P0 |
| FR-9 | A member can leave, or the organiser can remove a member, after the draw. The draw is repaired automatically with the fewest changed assignments | P0 |
| FR-10 | Members whose assignment changed see a "your person has changed" notice. Nobody else is told anything | P0 |
| FR-11 | The organiser never sees any assignment, only aggregate status ("draw done", "1 assignment changed") | P0 |
| FR-12 | An **Engine Lab** page runs the real engine on generated groups (size, rule density, dropouts) and shows timing, method, validity and repair size | P1 |
| FR-13 | A newcomer can be added after the draw with the fewest changes | P2 |
| FR-14 | Delivery address, visible only to that member's Santa | P2 |
| FR-15 | Reveal-day view of the whole chain, unlocked on the gift-by date | P2 |

## 5. Non-functional requirements

### Performance (engine, measured on Lambda-class CPU)
| ID | Target |
|---|---|
| NFR-P1 | Draw, 100 members, typical rules: p99 < 20 ms |
| NFR-P2 | Draw, 1,000 members, typical rules: p99 < 200 ms |
| NFR-P3 | Draw, 1,000 members, adversarial dense rules: < 2 s |
| NFR-P4 | Dropout repair, 1,000 members: p99 < 20 ms |
| NFR-P5 | API calls (warm Lambda): p95 < 500 ms end to end |

### Reliability ("it won't break")
| ID | Target |
|---|---|
| NFR-R1 | **0 invalid draws** across ≥ 100,000 random stress instances (sizes 2 to 1,000, many rule patterns) |
| NFR-R2 | When a draw is impossible, the explanation is mathematically valid in **100%** of cases (checked by an independent verifier) |
| NFR-R3 | Dropout repair is **minimal** in 100% of cases, verified against brute force for small groups |
| NFR-R4 | No unhandled exception in the stress run. Bad input returns a clear 4xx error |
| NFR-R5 | Concurrent draw clicks produce exactly one draw. Concurrent dropouts never corrupt the draw (optimistic locking) |

### Fairness
| ID | Target |
|---|---|
| NFR-F1 | In the normal path (rejection sampling), every valid draw is equally likely. A chi-square test over all valid draws of a small group passes (p > 0.01) |
| NFR-F2 | Randomness comes from a cryptographically secure generator, so nobody can predict or reconstruct a draw from earlier ones |

### Privacy and security
| ID | Target |
|---|---|
| NFR-S1 | Assignments are stored only encrypted (AES-256-GCM with a KMS data key), as one blob per group |
| NFR-S2 | Only the engine's Lambda role can decrypt. The KMS key policy gives no human user decrypt permission |
| NFR-S3 | Every decrypt is recorded in CloudTrail with the group id as encryption context |
| NFR-S4 | Personal links are 128-bit random tokens. Only their SHA-256 hashes are stored |
| NFR-S5 | No assignment ever appears in logs, API responses to the organiser, or the database in plain text. An automated audit script checks this |
| NFR-S6 | A member can only read their own assignment and only their own recipient's wishlist |

### Usability, cost, operations
| ID | Target |
|---|---|
| NFR-U1 | A friend who receives the invite link can join and write a wishlist in under 1 minute, with no signup |
| NFR-U2 | Works on a phone browser |
| NFR-C1 | Runs within the AWS Free Tier / new-account credits; API throttling protects against abuse |
| NFR-O1 | Structured logs and basic metrics (draw time, repair size) in CloudWatch |

## 6. Acceptance criteria for the focus features

**F1 · Draw engine**
- Given a group with valid rules, the draw returns a permutation with no self-draws and no blocked pairs.
- Given impossible rules, the check returns the smallest blocking explanation the algorithm finds ("these 3 people can only buy for these 2") plus rule removals that would fix it.
- The stress run (≥ 100k instances) reports 0 invalid draws and 0 invalid explanations. The benchmark table meets NFR-P1 to P3.

**F2 · Dropout repair**
- Removing a member after the draw keeps the draw valid and changes the minimum possible number of other assignments (usually exactly 1).
- Only members whose assignment changed are notified.
- Brute-force comparison for groups of up to 8 people confirms minimality in 100% of cases.

**F3 · Privacy**
- The organiser's API responses and screens contain no assignment.
- The database item holding the draw contains only ciphertext.
- Calling KMS Decrypt with the admin IAM user's credentials fails with AccessDeniedException, while the app keeps working.
- The privacy audit script passes.

## 7. How this maps to the judging criteria

| Criterion | Where we score |
|---|---|
| Idea and impact | A real, seasonal problem anyone with friends in other cities has right now (Christmas is days away) |
| Built on AWS | Lambda, API Gateway, DynamoDB (transactions, conditional writes), KMS (envelope encryption, key policy), CloudTrail, Amplify, CloudWatch, SAM |
| Design and usability | Join with a link, no signup, one clear screen per role |
| Execution | Three features, each proven with numbers (stress, fairness, minimality, privacy audit) |
| Demo video | Engine Lab live numbers, impossible-rules explanation, dropout repair "1 of 500 changed", admin gets AccessDenied on decrypt |

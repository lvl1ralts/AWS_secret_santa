# 06 · Demo Video and Submission Guide

A step-by-step guide to recording the demo video, showing AWS on screen, and submitting before the deadline. No AWS experience needed: every click is written out.

**Deadline:** Sunday 20 Dec 2026, **midnight IST**. **Aim to submit by 22:00.**

---

## 0. What you have to hand in

| Item | Where | Notes |
|---|---|---|
| 1. Public GitHub repo | https://github.com/lvl1ralts/AWS_secret_santa | Make it **public** before submitting (step 7) |
| 2. Demo video, **under 3 minutes** | YouTube (Public or **Unlisted**) | Must show the app working **and** AWS on screen |
| 3. Short writeup | Pasted into the submission form | Problem, what you built, where AWS fits, AI tools used (a draft is in step 8) |

Judges never see a live demo, so **the video is what they judge.** If something isn't in the video, it doesn't count.

---

## 1. Before recording: set up the screen (10 minutes)

1. **Turn on Focus mode** (Windows: Settings → System → Focus → Start focus session) so notifications don't pop up mid-recording.
2. Close everything except the browser. Hide the bookmarks bar (Ctrl+Shift+B in Chrome).
3. Browser zoom **125%** (Ctrl and +) so text is readable in the video.
4. Open these tabs in order:
   - **Tab 1:** the website: **https://main.d84usjxlqtbkr.amplifyapp.com**
   - **Tab 2:** a second browser window (or an Incognito window: Ctrl+Shift+N) to act as "another friend"
   - **Tab 3:** AWS console (step 3)
   - **Tab 4:** GitHub Actions page: https://github.com/lvl1ralts/AWS_secret_santa/actions (shows the 100,000-group stress run passing)
5. **Prepare a demo group in advance** (so the recording is quick), with realistic friends in different cities: Aman (Delhi), Priya (Bengaluru), Rohan (Mumbai), Neha (Pune), Kabir (Kolkata), Sara (Hyderabad). You'll create one more live during the recording.

---

**Two people on one laptop:** the site remembers who you are per browser. Use your normal window for the organiser and an **Incognito window (Ctrl+Shift+N)** for the friend, or the two will overwrite each other.

**A nice extra shot:** after the draw, try removing someone the rules depend on. The app refuses with an explanation ("Removing this person would make the draw impossible: …") instead of breaking.

## 2. Recording tools (free, already on Windows)

**Recording: Xbox Game Bar (built in)**
- Press **Win + G** → the Capture widget → the record button, or press **Win + Alt + R** to start/stop.
- It records the active app window. Videos save to `C:\Users\<you>\Videos\Captures`.
- Turn the microphone on in the Capture widget if you want to talk while recording. (It's easier to record the voice separately; see below.)

**Alternative: OBS Studio** (https://obsproject.com) if you want to record the whole screen. Settings → Video → 1920×1080, 30 fps.

**Editing: Clipchamp (built into Windows 11)**
- Start menu → Clipchamp → Create a new video.
- Drag your clips in → trim with the scissors → add text titles → **Captions** (auto captions; judges may watch muted).
- Export → **1080p**.

**Voice-over:** record your narration in Clipchamp (Record & create → Audio), or with the Windows Sound Recorder app, reading the script in step 4. Speak calmly. It's fine to redo lines.

**Tip:** record each scene as a separate short clip, then join them in Clipchamp. Much easier than one perfect take.

---

## 3. Showing AWS on screen (the console tour)

The rules say AWS must be **visible in the video**. Here's exactly what to open. Sign in at https://console.aws.amazon.com as the **root user** (your account email), then pick **Asia Pacific (Mumbai)** in the top-right region menu.

Record about **4 to 5 seconds of each**:

1. **CloudFormation (everything in one place)**
   Search bar → "CloudFormation" → Stacks → **secret-santa** → **Resources** tab.
   *Shows:* the whole app is defined as code (DynamoDB table, Lambda function, API Gateway, KMS key, IAM role).

2. **Lambda (the engine runs here)**
   Search "Lambda" → Functions → **secret-santa-ApiFunction-…** → **Monitor** tab (invocation graph).

3. **API Gateway (the public API)**
   Search "API Gateway" → the API whose ID matches the live API link (`uk1o6kjwbe`) → **Routes** or **Throttling** (20 requests/second limit).

4. **DynamoDB (the draw is stored encrypted)**
   Search "DynamoDB" → Tables → **secret-santa-Table-…** → **Explore table items** → find an item with SK = **DRAW** → open it.
   *Point out:* `cipher`, `nonce`, `encKey` are unreadable. **No names, no assignments.**

5. **KMS (who is allowed to decrypt)**
   Search "KMS" → **Customer managed keys** → alias **secret-santa-draws** → **Key policy** tab.
   *Point out:* the account gets management rights only, and **only the API's Lambda role** has `kms:Decrypt`.

6. **The privacy proof (the strongest shot)**
   In a PowerShell window, run:
   ```powershell
   cd "D:\Lelouch\Building smth\AWS Hackathon\AWS_secret_santa"
   backend\.venv\Scripts\python scripts\smoke_live.py
   ```
   It runs the whole app flow against AWS, then tries to decrypt the draw **with your own admin user** and prints
   `PASS  admin user secret-santa is DENIED decrypt (AccessDeniedException)`.
   *Say:* "Even I, the AWS admin, can't read who drew whom."

7. **CloudTrail (every decrypt is recorded)**, optional
   Search "CloudTrail" → **Event history** → filter **Event name = Decrypt**. The decrypt calls come from the app's Lambda role, and your denied attempt shows up too.

8. **GitHub Actions (the stress test)**
   Tab 4 → the **stress** run with a green tick → open it → it shows the 100,000-group run finishing.

---

## 4. Video script (about 2:50)

Record the screen clips, then add your voice and captions over them.

| Time | On screen | Say (roughly) |
|---|---|---|
| 0:00–0:12 | Title card: "AWS Secret Santa" over a festive background | "Christmas is in five days. My friends are spread across Delhi, Bengaluru, Mumbai and Pune. We wanted a Secret Santa, but doing it online has three problems." |
| 0:12–0:25 | Text on screen: 1) draws break with rules, 2) dropouts, 3) the organiser can see everything | "Random shuffles break when couples can't draw each other. People drop out after the draw. And whoever runs it can see every pair." |
| 0:25–0:45 | Home page → create a group (name, budget ₹500, date) → copy the invite link → in the second window, join as a friend → write a wishlist | "So I built this on AWS. Create a group, share one link, friends join with no signup and write a wishlist only their Santa will see." |
| 0:45–1:10 | Organiser page: block a couple → block one person with everyone else (impossible on purpose) → press **Check the rules** → red card "X can't buy for anyone" + suggestion buttons → click one → it turns green | "Add rules like 'these two can't draw each other'. If the rules make a draw impossible, the app doesn't just fail. It explains exactly why, using Hall's theorem from matching theory, and suggests which rule to drop." |
| 1:10–1:25 | Press **Draw** → "Draw done" card. Member window: "You're buying for Priya" + her wishlist | "One click, and every person sees only their own match. The draw runs once. Double clicks can't create two." |
| 1:25–1:45 | Organiser removes Rohan → toast "1 assignment changed" → the affected member sees the "your person changed" banner | "Rohan drops out. Instead of redoing everything, the engine finds the provably smallest fix: here, one person's match changed. Nobody else is touched, and nobody learns who had whom." |
| 1:45–2:05 | Engine Lab: 1,000 people, run → numbers. Then GitHub Actions: 100,000-group stress run, 0 failures | "It's fast and it doesn't break. A thousand people draw in milliseconds on Lambda, and I hammered it with a hundred thousand random and adversarial groups: zero invalid draws." |
| 2:05–2:35 | AWS tour: CloudFormation resources → DynamoDB DRAW item (ciphertext) → KMS key policy → terminal: admin **DENIED decrypt** | "Privacy is enforced by AWS itself. The draw is stored encrypted with KMS, and the key policy lets only the app's Lambda decrypt it. Even my own admin account gets Access Denied." |
| 2:35–2:50 | Architecture diagram (README) + live link | "Lambda, API Gateway, DynamoDB, KMS, CloudTrail and Amplify, all deployed with SAM. Fair draws, minimal repairs, private by design. Merry Christmas!" |

**Keep it under 3:00.** Aim for 2:45–2:55. Cut pauses and loading spinners.

---

## 5. Upload to YouTube

1. Go to https://studio.youtube.com (sign in with Google; create a channel if asked, which takes one click).
2. **Create** (top-right) → **Upload videos** → choose your exported video.
3. **Title:** `AWS Secret Santa: fair draws, minimal dropout repair, private by design | Winter Hacks 2026`
4. **Description:** a one-paragraph summary + the live app link + the GitHub link.
5. **Audience:** "No, it's not made for kids".
6. **Visibility:** **Unlisted** (or Public) → **Save**.
7. Copy the video link. **Open it in an Incognito window** to confirm it plays while signed out. The rules require this.

---

## 6. Final repo checks (before making it public)

- [ ] README has: what it is, the live link, the video link, the architecture, results, how to run, limitations, **AI tools used**
- [ ] No secrets in the repo. We never committed keys, and `.gitignore` blocks `.env` and `.pem`. Your AWS keys live only in `C:\Users\prais\.aws\`, outside the repo.
- [ ] The commit history shows work from 19–20 Dec (it does)

## 7. Make the repo public

GitHub → the repo → **Settings** → scroll to the bottom → **Danger Zone** → **Change repository visibility** → **Make public** → confirm.

## 8. Writeup (copy, then edit the numbers if they changed)

> **AWS Secret Santa: fair draws, minimal dropout repair, private by design**
>
> **Problem.** Friends in different cities want a Christmas Secret Santa online. Simple tools break in three ways: a random shuffle fails or gets stuck when some pairs are off-limits (couples, siblings), a dropout after the draw forces a full redo, and whoever runs the draw can see every assignment.
>
> **What I built.** A web app where an organiser creates a group, friends join from one invite link (no signup), write private wishlists, and get matched. The draw engine models the problem as a bipartite perfect matching. It always finds a valid draw if one exists. If none exists, it explains exactly why (a Hall's-theorem certificate: "these 3 people can only buy for 2") and suggests which rule to drop. Draws are fair (rejection sampling with a cryptographically secure RNG; approximately uniform fallbacks for very dense rules). When someone drops out, the engine repairs the draw with the provably minimal number of changes (shortest alternating path); usually exactly one person's match changes, and only they are notified.
>
> **Proof.** 100,000 random and adversarial groups in a stress run on GitHub Actions: 0 invalid draws, 0 invalid explanations, 121,111 repairs all valid (small cases verified minimal by brute force). 1,000-person draws take tens of milliseconds. 39 automated tests, plus a live end-to-end test against AWS (14/14 checks).
>
> **Where AWS fits.** AWS Lambda (Python) runs the engine behind Amazon API Gateway (with throttling). Amazon DynamoDB stores groups, with transactions and conditional writes so the draw happens exactly once and concurrent dropouts are applied safely. AWS KMS envelope encryption (AES-256-GCM) seals the assignments and wishlists. The key policy allows only the Lambda role to decrypt, so the organiser, a database reader, and even the AWS admin user are denied (shown in the video). AWS CloudTrail records every decrypt. The frontend is hosted on AWS Amplify. Everything is deployed as code with AWS SAM.
>
> **AI tools used.** Claude Code (Anthropic) for coding assistance, documentation and review.
>
> **Links.** Live app: https://main.d84usjxlqtbkr.amplifyapp.com · Video: (your YouTube link) · Repo: https://github.com/lvl1ralts/AWS_secret_santa

## 9. Submit

1. Open https://www.wemakedevs.org/aws/winter and **Sign in**.
2. Make sure you've **checked in** to Winter Hacks and that your student status is **verified** on AWS Builder Center (the fast-track needs it).
3. Find the **Submit project** form on the event page (it opens during the event).
4. Fill in: the **GitHub repo link** (public), the **YouTube link**, and the **writeup** from step 8.
5. Submit, and **take a screenshot** of the confirmation.
6. Do this by **22:00 IST**. The form closes at **midnight** sharp.

## 10. Final checklist

- [ ] Live website works on a phone (open the link on mobile data)
- [ ] Video under 3:00, Unlisted or Public, plays in Incognito
- [ ] Video shows the app **and** AWS (CloudFormation, DynamoDB ciphertext, KMS policy, AccessDenied proof)
- [ ] Repo is **public**, and the README has the live and video links
- [ ] Writeup lists **Claude Code** under AI tools
- [ ] Submitted, with a screenshot saved

## 11. After judging (stop all AWS costs)

Keep everything running until results are announced (judges may open the live link). Then:
```powershell
cd "D:\Lelouch\Building smth\AWS Hackathon\AWS_secret_santa\backend"
sam delete --stack-name secret-santa
```
Then delete the Amplify app (Amplify console → the app → Actions → Delete app), and delete the IAM user's access key (IAM → Users → secret-santa → Security credentials).

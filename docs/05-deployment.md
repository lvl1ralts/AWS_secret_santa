# 05 · Deployment

How the code gets from the laptop onto AWS, what you need to do once, and how updates work.

## 1. The big picture

```
 Laptop (code in this repo)
   │
   ├── backend/  ──  sam build + sam deploy  ──►  CloudFormation stack "secret-santa" (ap-south-1, Mumbai)
   │                                              ├─ API Gateway (HTTP API, throttled)   → public API URL
   │                                              ├─ Lambda function (Python 3.12)       → runs the engine
   │                                              ├─ DynamoDB table                      → groups, members, encrypted draws
   │                                              ├─ KMS key + key policy                → only the Lambda can decrypt
   │                                              └─ IAM role, CloudWatch log group
   │
   ├── frontend/ ──  npm run build + deploy script  ──►  Amplify Hosting  → public website URL (HTTPS)
   │
   └── git push  ──►  GitHub  (source code for judges; GitHub Actions runs tests and the stress run)
```

There are two separate deploys:
1. **Backend** (API, database, encryption): described in one file, `backend/template.yaml`, and deployed with **AWS SAM**.
2. **Frontend** (the website): built into static files and uploaded to **Amplify Hosting**.

GitHub doesn't deploy anything. It holds the code, and GitHub Actions runs tests. We deploy from the laptop because it's the simplest and most reliable path in the time we have.

## 2. One-time setup (a teammate does this, about 15 minutes)

In the AWS console (browser, signed in with the account's root email):
1. **Turn on MFA** for the root user (Account menu → Security credentials). Recommended.
2. **Budget alert:** Billing and Cost Management → Budgets → Create budget → monthly cost budget of **$10** with an email alert.
3. **CLI user:** IAM → Users → Create user `santa-dev` → Attach policies directly → `AdministratorAccess` → Create. Open the user → Security credentials → Create access key → "Command Line Interface (CLI)" → copy both keys.

On the laptop, in **your own terminal** (never paste keys into chat or a file in the repo):
```powershell
aws configure
```
Enter the two keys, region `ap-south-1`, output `json`. Then check:
```powershell
aws sts get-caller-identity
```
It should print the account id and the `santa-dev` user. The AWS CLI (2.44.2) and SAM CLI (1.175.0) are already installed.

## 3. Deploying the backend (SAM)

`backend/template.yaml` lists every AWS resource. SAM turns it into a CloudFormation stack.

**First time:**
```powershell
cd backend
sam build
sam deploy --guided
```
Answers for the guided prompts: stack name `secret-santa`, region `ap-south-1`, confirm changes `Y`, allow SAM to create IAM roles `Y`, save arguments to `samconfig.toml` `Y`.

What happens:
1. `sam build` packages the Python code and its libraries into `.aws-sam/` (for Lambda's Linux runtime).
2. `sam deploy` uploads that package to an S3 bucket that SAM manages, then creates the stack: table, KMS key, role, Lambda and API. It takes about 3 to 5 minutes.
3. At the end it prints **Outputs**, including the API URL (`https://<id>.execute-api.ap-south-1.amazonaws.com`).

**Every update after that** (about 1 to 2 minutes):
```powershell
sam build
sam deploy
```
CloudFormation works out what changed and updates only that. If anything fails, it **rolls back automatically** to the last working version.

**Check it's alive:**
```powershell
curl https://<api-url>/health
```

**Watch logs live:**
```powershell
sam logs --stack-name secret-santa --tail
```

### Things to know about the KMS key
- The key policy gives the account (and so IAM admins) **management** rights only: update policy, disable, schedule deletion. It does **not** give decrypt. Only the Lambda role can decrypt. This is what makes "even the admin can't peek" true.
- CloudFormation's lockout safety check passes because admins can still change the policy (which CloudTrail records).
- Deleting the stack schedules the key for deletion after a 7-day waiting period (an AWS rule). It doesn't vanish instantly.

### If `sam build` struggles with the `cryptography` library on Windows
SAM downloads the Linux version of libraries automatically, which normally works. If it doesn't, we switch the code to call `kms:Encrypt` directly (no extra library; enough for groups of up to about 150 people). Docker isn't needed either way.

## 4. Deploying the frontend (Amplify Hosting)

1. Build the site, pointing it at the API URL from the backend outputs:
   ```powershell
   cd frontend
   $env:VITE_API_URL = "https://<api-url>"
   npm run build
   ```
   This creates static files in `frontend/dist/`.
2. Upload with `scripts/deploy_frontend.ps1`, which uses the AWS CLI:
   - first run only: `aws amplify create-app` and `aws amplify create-branch --branch-name main`
   - every run: zip `dist/`, `aws amplify create-deployment` (gives an upload URL), upload the zip, `aws amplify start-deployment`
3. The site goes live at `https://main.<app-id>.amplifyapp.com`, with HTTPS included.

**Why Amplify and not CloudFront directly:** new AWS accounts have reported waiting 6+ days for CloudFront to be unlocked, while Amplify Hosting worked straight away for past hackathon winners.

**Backup plan:** if Amplify misbehaves, host the same `dist/` files on an S3 static website bucket (HTTP only, but works for the demo).

## 5. Where GitHub fits
- `git push` after every working step. Judges read the repo, and the commit history must show work during the event.
- **GitHub Actions:** `ci.yml` runs lint and tests on every push. `stress.yml` (manual trigger) runs the 100k+ stress test, benchmark and fairness test on GitHub's machines, so the laptop stays cool.
- **Not doing:** auto-deploy from GitHub to AWS. It needs extra IAM setup (OIDC role) we don't have time to do safely. Deploying from the laptop is fine for a hackathon.

## 6. Cost

| Service | Expected cost for this event |
|---|---|
| Lambda, API Gateway, DynamoDB | Free tier |
| KMS customer-managed key | About $1 per month, charged by the hour (a few cents for the event), plus fractions of a cent for requests |
| Amplify Hosting | Free tier (manual uploads don't use build minutes) |
| CloudTrail event history | Free |
| **Total** | **Well under $1 for the event**, inside the new-account credits |

The **$10 budget alert** emails us if anything unexpected happens. API Gateway throttling limits abuse of the public Engine Lab.

## 7. Deployment schedule (IST)

| When | What |
|---|---|
| Sat ~21:30 (start of M2) | One-time AWS setup done by a teammate; `aws sts get-caller-identity` works |
| Sat ~23:00 | First `sam deploy --guided`; `/health` and a test draw work via curl |
| Sun ~10:00 | First frontend deploy to Amplify; live URL works on a phone |
| Sun until 16:00 | Redeploy after each change (`sam deploy`, `deploy_frontend.ps1`) |
| Sun ~16:00 | Final deploy; feature freeze; run the privacy audit against the live stack |

## 8. After the hackathon (to stop all costs)
```powershell
cd backend
sam delete --stack-name secret-santa
aws amplify delete-app --app-id <app-id>
```
Then delete the `santa-dev` access key in IAM. Keep the stack running until judging is over, because judges may open the live link.

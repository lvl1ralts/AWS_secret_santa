"""Build the website and deploy it to AWS Amplify Hosting (manual deployment, no GitHub link needed).

Usage (from the repo root, with AWS credentials configured):
    backend\\.venv\\Scripts\\python scripts\\deploy_frontend.py            # build + deploy
    backend\\.venv\\Scripts\\python scripts\\deploy_frontend.py --skip-build

First run creates the Amplify app "secret-santa" (branch "main") in ap-south-1. Later runs just
upload a new version. Prints the live URL at the end.
"""

from __future__ import annotations

import io
import pathlib
import subprocess
import sys
import time
import urllib.request
import zipfile

import boto3

APP_NAME = "secret-santa"
BRANCH = "main"
REGION = "ap-south-1"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
DIST = FRONTEND / "dist"

# Single-page app: send every non-file path (like /g/abc/admin) to index.html.
SPA_RULE = {
    "source": "</^[^.]+$|\\.(?!(css|gif|ico|jpg|jpeg|js|png|txt|svg|woff|woff2|ttf|map|json|webp)$)([^.]+$)/>",
    "target": "/index.html",
    "status": "200",
}


def main() -> int:
    if "--skip-build" not in sys.argv:
        subprocess.run("npm run build", cwd=FRONTEND, shell=True, check=True)
    if not (DIST / "index.html").exists():
        print("frontend/dist/index.html not found: build first")
        return 1

    amp = boto3.client("amplify", region_name=REGION)
    app = next((a for a in amp.list_apps(maxResults=50)["apps"] if a["name"] == APP_NAME), None)
    if app is None:
        app = amp.create_app(name=APP_NAME, platform="WEB", customRules=[SPA_RULE],
                             description="Secret Santa, sorted: fair draws, minimal repair, private by design")["app"]
        print("created Amplify app", app["appId"])
    else:
        amp.update_app(appId=app["appId"], customRules=[SPA_RULE])
    app_id = app["appId"]

    branches = {b["branchName"] for b in amp.list_branches(appId=app_id)["branches"]}
    if BRANCH not in branches:
        amp.create_branch(appId=app_id, branchName=BRANCH, stage="PRODUCTION")
        print("created branch", BRANCH)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in DIST.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(DIST).as_posix())
    print(f"uploading {len(buf.getvalue()) / 1024:.0f} KB")

    dep = amp.create_deployment(appId=app_id, branchName=BRANCH)
    req = urllib.request.Request(dep["zipUploadUrl"], data=buf.getvalue(), method="PUT",
                                 headers={"Content-Type": "application/zip"})
    urllib.request.urlopen(req, timeout=180).read()
    amp.start_deployment(appId=app_id, branchName=BRANCH, jobId=dep["jobId"])

    status = "PENDING"
    for _ in range(120):
        status = amp.get_job(appId=app_id, branchName=BRANCH, jobId=dep["jobId"])["job"]["summary"]["status"]
        if status in ("SUCCEED", "FAILED", "CANCELLED"):
            break
        time.sleep(5)
    print("deployment:", status)
    print("Live at:", f"https://{BRANCH}.{app['defaultDomain']}")
    return 0 if status == "SUCCEED" else 1


if __name__ == "__main__":
    sys.exit(main())

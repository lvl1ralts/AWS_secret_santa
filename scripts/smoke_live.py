"""Live smoke test + privacy check against the deployed AWS stack.

Usage (with the developer's own AWS credentials configured):
    backend\\.venv\\Scripts\\python scripts\\smoke_live.py

It creates a small test group, runs the whole flow through the public API, then checks
privacy from the developer's side: the DynamoDB item holds only ciphertext, and the
developer's own IAM user is DENIED when it tries to decrypt the draw with KMS.
"""

from __future__ import annotations

import base64
import json
import sys
import time
import urllib.error
import urllib.request

import boto3
from botocore.exceptions import ClientError

STACK = "secret-santa"
REGION = "ap-south-1"
results: list[bool] = []


def report(ok: bool, label: str) -> None:
    results.append(ok)
    print(("PASS  " if ok else "FAIL  ") + label)


def stack_outputs() -> dict[str, str]:
    stack = boto3.client("cloudformation", region_name=REGION).describe_stacks(StackName=STACK)["Stacks"][0]
    return {o["OutputKey"]: o["OutputValue"] for o in stack["Outputs"]}


def call(base: str, method: str, path: str, body=None, token: str | None = None):
    headers = {"content-type": "application/json"}
    if token:
        headers["authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read() or b"null")


def main() -> int:
    out = stack_outputs()
    base = out["ApiUrl"]
    print(f"API: {base}\n")

    status, health = call(base, "GET", "/health")
    report(status == 200 and health.get("ok"), "health check")

    names = ["Zyx-Organiser"] + [f"Zyx-{i}" for i in range(1, 8)]
    status, created = call(base, "POST", "/groups",
                           {"name": "Smoke test Xmas", "organizerName": names[0], "budgetInr": 500})
    report(status == 200, "create group")
    gid, admin = created["groupId"], created["adminToken"]
    members = {names[0]: {"id": created["memberId"], "token": created["memberToken"]}}
    for name in names[1:]:
        status, joined = call(base, "POST", "/join", {"inviteCode": created["inviteCode"], "name": name})
        members[name] = {"id": joined["memberId"], "token": joined["memberToken"]}
    report(len(members) == 8, "7 people joined by invite code")

    status, _ = call(base, "POST", f"/groups/{gid}/rules",
                     {"a": members["Zyx-1"]["id"], "b": members["Zyx-2"]["id"]}, token=admin)
    report(status == 200, "block a pair (Zyx-1 / Zyx-2)")

    status, check = call(base, "POST", f"/groups/{gid}/check", token=admin)
    report(status == 200 and check["possible"], f"check: {check.get('message')}")

    status, drawn = call(base, "POST", f"/groups/{gid}/draw", token=admin)
    report(status == 200, f"draw ({drawn.get('method')}, {drawn.get('elapsedMs')} ms in Lambda)")
    status, _ = call(base, "POST", f"/groups/{gid}/draw", token=admin)
    report(status == 409, "second draw is refused (exactly one draw)")

    def collect(group: dict) -> dict[str, str]:
        draw = {}
        for name, m in group.items():
            _, me = call(base, "GET", "/me", token=m["token"])
            draw[name] = me["assignment"]["name"]
        return draw

    def valid(draw: dict[str, str], people: list[str]) -> bool:
        return (sorted(draw) == sorted(people) and sorted(draw.values()) == sorted(people)
                and all(g != r for g, r in draw.items())
                and draw.get("Zyx-1") != "Zyx-2" and draw.get("Zyx-2") != "Zyx-1")

    before = collect(members)
    report(valid(before, names), "each person sees exactly one valid recipient; blocked pair respected")

    _, admin_view = call(base, "GET", f"/groups/{gid}", token=admin)
    report("assignment" not in json.dumps(admin_view).lower(), "organiser's view contains no assignments")

    leaver = "Zyx-3"
    status, removed = call(base, "POST", f"/groups/{gid}/members/{members[leaver]['id']}/remove", token=admin)
    remaining = {k: v for k, v in members.items() if k != leaver}
    after = collect(remaining)
    changed = [g for g in after if after[g] != before[g]]
    report(status == 200 and valid(after, list(remaining)) and len(changed) == removed["changedCount"],
           f"dropout repaired: {removed.get('changedCount')} of {len(remaining)} assignments changed")
    report(call(base, "GET", "/me", token=members[leaver]["token"])[0] == 401, "leaver's link no longer works")

    status, lab = call(base, "POST", "/lab/run", {"n": 1000, "density": 0.02, "dropouts": 2, "runs": 5})
    report(status == 200 and lab["allValid"],
           f"Engine Lab on Lambda: 1,000 people x 5 runs, draw p50 {lab['drawMs']['p50']} ms, "
           f"max {lab['drawMs']['max']} ms, all valid")

    # ---- privacy, from the developer's own AWS credentials ----
    table = boto3.resource("dynamodb", region_name=REGION).Table(out["TableName"])
    item = table.get_item(Key={"PK": f"GROUP#{gid}", "SK": "DRAW"})["Item"]
    allowed = {"PK", "SK", "type", "cipher", "nonce", "encKey", "drawVersion", "drawnAt", "method", "n",
               "elapsedMs", "repairs", "lastRepairChanged", "lastRepairAt", "lastRepairMs"}
    leaked = any(m["id"] in item["cipher"] for m in members.values())
    report(set(item) <= allowed and not leaked, "database holds the draw only as ciphertext")

    me = boto3.client("sts", region_name=REGION).get_caller_identity()["Arn"]
    try:
        boto3.client("kms", region_name=REGION).decrypt(
            CiphertextBlob=base64.b64decode(item["encKey"]),
            EncryptionContext={"app": "secret-santa", "groupId": gid, "purpose": "draw"},
        )
        report(False, f"admin decrypt should be denied, but it worked for {me}")
    except ClientError as err:
        code = err.response["Error"]["Code"]
        report(code == "AccessDeniedException", f"admin user {me.split('/')[-1]} is DENIED decrypt ({code})")

    print(f"\n{sum(results)}/{len(results)} checks passed | test group {gid} | {time.strftime('%Y-%m-%d %H:%M:%S')}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())

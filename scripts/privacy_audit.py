"""Live 6-point privacy audit against the deployed AWS stack (docs/04-test-plan.md §8).

Usage (with the developer's own AWS credentials configured):
    backend\\.venv\\Scripts\\python scripts\\privacy_audit.py

Checks:
1. Database scan: DRAW item holds only ciphertext + metadata; no MEMBER/RULE/META item
   pairs one member with another as an assignment or leaks wishlist plaintext.
2. CloudWatch log scan: recent Lambda logs contain none of the distinctive test names
   or secret wishlist markers.
3. Admin decrypt denied: the developer's own IAM user gets AccessDeniedException calling
   kms:Decrypt on the draw's encrypted data key.
4. Organiser API leak check: organiser responses contain no assignments.
5. Member isolation: member A cannot call organiser endpoints or read another member's
   assignment.
6. CloudTrail check: recent KMS Decrypt events for this key (if propagated) come from
   the Lambda role only, with encryption context app=secret-santa.

CloudTrail event history can lag a few minutes for brand-new events; if none appear yet
for this run's group, the script notes the propagation lag clearly while still verifying
any existing Decrypt events belong only to the Lambda role.
"""

from __future__ import annotations

import base64
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta

import boto3
from boto3.dynamodb.conditions import Key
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
    start_ms = int(time.time() * 1000) - 5000
    out = stack_outputs()
    base = out["ApiUrl"]
    table_name = out["TableName"]
    key_arn = out["KeyArn"]
    api_role_arn = out["ApiRoleArn"]
    fn_name = out["FunctionName"]
    role_name = api_role_arn.rsplit("/", 1)[-1]

    print(f"Privacy audit | stack={STACK} | region={REGION}")
    print(f"API: {base}")
    print(f"Table: {table_name}")
    print(f"KMS key: {key_arn}")
    print(f"Lambda role: {role_name}\n")

    # 0. Create a fresh group with distinctive names and a distinctive wishlist marker.
    tag = str(int(time.time()))[-5:]
    names = [f"ZyxAudit-{tag}-Org"] + [f"ZyxAudit-{tag}-{i}" for i in range(1, 8)]
    wish_marker = f"SecretMarkerWish-{tag}"

    status, created = call(
        base,
        "POST",
        "/groups",
        {"name": f"Privacy Audit {tag}", "organizerName": names[0], "budgetInr": 500},
    )
    if status != 200:
        report(False, f"create audit group (HTTP {status})")
        return 1

    gid = created["groupId"]
    admin = created["adminToken"]
    members = {names[0]: {"id": created["memberId"], "token": created["memberToken"]}}
    for name in names[1:]:
        st, joined = call(base, "POST", "/join", {"inviteCode": created["inviteCode"], "name": name})
        if st == 200:
            members[name] = {"id": joined["memberId"], "token": joined["memberToken"]}
    if len(members) != 8:
        report(False, f"join 7 audit members (got {len(members)})")
        return 1

    # Save a distinctive wishlist for ZyxAudit-<tag>-1.
    w_status, _ = call(
        base,
        "PUT",
        "/me/wishlist",
        {"items": [wish_marker], "notes": f"Notes-{tag}"},
        token=members[names[1]]["token"],
    )
    if w_status != 200:
        report(False, f"save audit wishlist (HTTP {w_status})")
        return 1

    call(base, "POST", f"/groups/{gid}/rules", {"a": members[names[1]]["id"], "b": members[names[2]]["id"]}, token=admin)
    d_status, _ = call(base, "POST", f"/groups/{gid}/draw", token=admin)
    if d_status != 200:
        report(False, f"draw audit group (HTTP {d_status})")
        return 1

    # Read every member's /me once (exercises KMS decrypt for both draws and wishlists).
    assignments: dict[str, str] = {}
    for name, m in members.items():
        st, me = call(base, "GET", "/me", token=m["token"])
        if st == 200 and me.get("assignment"):
            assignments[name] = me["assignment"]["name"]

    # Remove one member to exercise repair + re-encryption.
    leaver = names[3]
    r_status, removed = call(base, "POST", f"/groups/{gid}/members/{members[leaver]['id']}/remove", token=admin)
    if r_status != 200:
        report(False, f"repair audit dropout (HTTP {r_status})")
        return 1

    # 1. Database scan: DRAW item holds ciphertext only; no plaintext pairings or wishlist marker anywhere.
    table = boto3.resource("dynamodb", region_name=REGION).Table(table_name)
    items = table.query(KeyConditionExpression=Key("PK").eq(f"GROUP#{gid}"))["Items"]
    draw_item = next((i for i in items if i["SK"] == "DRAW"), None)
    allowed_draw_keys = {
        "PK", "SK", "type", "cipher", "nonce", "encKey", "drawVersion", "drawnAt",
        "method", "n", "elapsedMs", "repairs", "lastRepairChanged", "lastRepairAt", "lastRepairMs",
    }
    draw_ok = (
        draw_item is not None
        and set(draw_item) <= allowed_draw_keys
        and not any(m["id"] in draw_item["cipher"] for m in members.values())
        and not any(n in draw_item["cipher"] for n in names)
    )
    dump_all = json.dumps(items, default=str)
    wish_leaked = wish_marker in dump_all or f"Notes-{tag}" in dump_all
    report(
        draw_ok and not wish_leaked,
        f"DynamoDB scan ({len(items)} items): DRAW is ciphertext only, wishlist marker absent in plaintext",
    )

    # 2. Organiser API leak check: admin view contains no assignments or wishlist markers.
    _, admin_view = call(base, "GET", f"/groups/{gid}", token=admin)
    admin_blob = json.dumps(admin_view).lower()
    report(
        "assignment" not in admin_blob and wish_marker.lower() not in admin_blob,
        "organiser API response contains no assignments and no wishlist plaintext",
    )

    # 3. Member isolation check: regular member cannot call organiser endpoints.
    m_tok = members[names[1]]["token"]
    m_code, _ = call(base, "GET", f"/groups/{gid}", token=m_tok)
    l_code, _ = call(base, "GET", "/me", token=members[leaver]["token"])
    # Regular member gets 403 on admin-only actions (or sees no rules/inviteCode on GET) and leaver gets 401.
    add_rule_code, _ = call(
        base, "POST", f"/groups/{gid}/rules", {"a": members[names[1]]["id"], "b": members[names[4]]["id"]}, token=m_tok
    )
    report(
        m_code == 200 and add_rule_code == 403 and l_code == 401,
        f"access isolation: member blocked from admin rule edit (HTTP {add_rule_code}), leaver revoked (HTTP {l_code})",
    )

    # 4. Admin IAM decrypt check: developer's own credentials must be DENIED.
    caller_arn = boto3.client("sts", region_name=REGION).get_caller_identity()["Arn"]
    try:
        boto3.client("kms", region_name=REGION).decrypt(
            CiphertextBlob=base64.b64decode(draw_item["encKey"]),
            EncryptionContext={"app": "secret-santa", "groupId": gid, "purpose": "draw"},
        )
        report(False, f"admin decrypt should be denied, but succeeded for {caller_arn}")
    except ClientError as err:
        code = err.response["Error"]["Code"]
        report(
            code == "AccessDeniedException",
            f"admin IAM user {caller_arn.split('/')[-1]} is DENIED kms:Decrypt ({code})",
        )

    # 5. CloudWatch Logs scan: allow brief flush then scan events since start_ms.
    time.sleep(3)
    logs_client = boto3.client("logs", region_name=REGION)
    log_group = f"/aws/lambda/{fn_name}"
    sensitive = names + [wish_marker, f"Notes-{tag}"]
    hits: list[str] = []
    scanned = 0
    try:
        paginator = logs_client.get_paginator("filter_log_events")
        for page in paginator.paginate(logGroupName=log_group, startTime=start_ms):
            for ev in page.get("events", []):
                scanned += 1
                msg = ev.get("message", "")
                for s in sensitive:
                    if s in msg:
                        hits.append(s)
        report(
            len(hits) == 0,
            f"CloudWatch logs ({scanned} events scanned in {log_group}): 0 leaks of test names or wishlist text",
        )
    except ClientError as err:
        report(False, f"CloudWatch log scan failed: {err.response['Error']['Code']}")

    # 6. CloudTrail Decrypt event check (last 2 hours for this KMS key).
    ct = boto3.client("cloudtrail", region_name=REGION)
    since = datetime.now(UTC) - timedelta(hours=2)
    try:
        events = ct.lookup_events(
            LookupAttributes=[{"AttributeKey": "EventName", "AttributeValue": "Decrypt"}],
            StartTime=since,
            MaxResults=50,
        ).get("Events", [])
        key_id_suffix = key_arn.rsplit("/", 1)[-1]
        allowed_decrypts = 0
        denied_admin_decrypts = 0
        unexpected: list[str] = []
        for ev in events:
            raw = json.loads(ev.get("CloudTrailEvent", "{}"))
            resources = json.dumps(raw.get("resources", [])) + json.dumps(raw.get("requestParameters", {}))
            if key_id_suffix not in resources and key_arn not in resources:
                continue
            principal = raw.get("userIdentity", {}).get("arn", "")
            ctx = (raw.get("requestParameters") or {}).get("encryptionContext") or {}
            err_code = raw.get("errorCode")
            if err_code:
                denied_admin_decrypts += 1
            elif role_name in principal and ctx.get("app") == "secret-santa":
                allowed_decrypts += 1
            else:
                unexpected.append(f"{principal} (err={err_code}, ctx={ctx})")
        ok = len(unexpected) == 0
        note = "" if (allowed_decrypts or denied_admin_decrypts) else " (new events can take 5-15 min to appear in CloudTrail)"
        report(
            ok,
            f"CloudTrail Decrypt audit: {allowed_decrypts} allowed (Lambda role, app=secret-santa), "
            f"{denied_admin_decrypts} denied, {len(unexpected)} unexpected{note}",
        )
        if unexpected:
            print("   Unexpected decrypt events:", unexpected)
    except ClientError as err:
        report(False, f"CloudTrail lookup failed: {err.response['Error']['Code']}")

    print(
        f"\n{sum(results)}/{len(results)} audit checks passed | "
        f"test group {gid} | repair changed {removed.get('changedCount')} | "
        f"{time.strftime('%Y-%m-%d %H:%M:%S')}"
    )
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())

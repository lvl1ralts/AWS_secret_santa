"""End-to-end API flows against mocked DynamoDB + KMS."""

import json

from boto3.dynamodb.conditions import Key

from santa_engine import Problem, verify_draw


def make_group(call, names=("Aman", "Priya", "Rohan", "Neha", "Kabir")):
    status, created = call("POST", "/groups", {"name": "College gang Xmas", "organizerName": names[0],
                                               "budgetInr": 500, "giftBy": "2026-12-25"})
    assert status == 200, created
    members = {names[0]: {"id": created["memberId"], "token": created["memberToken"]}}
    for name in names[1:]:
        status, joined = call("POST", "/join", {"inviteCode": created["inviteCode"], "name": name})
        assert status == 200, joined
        members[name] = {"id": joined["memberId"], "token": joined["memberToken"]}
    return created, members


def collect_draw(call, members):
    draw = {}
    for name, m in members.items():
        status, me = call("GET", "/me", token=m["token"])
        assert status == 200, me
        draw[name] = me["assignment"]["name"]
    return draw


def test_health(call):
    assert call("GET", "/health")[0] == 200


def test_full_flow_draw_is_valid_and_private(call, table):
    created, members = make_group(call)
    gid, admin = created["groupId"], created["adminToken"]

    status, group = call("POST", f"/groups/{gid}/rules",
                         {"a": members["Aman"]["id"], "b": members["Priya"]["id"]}, token=admin)
    assert status == 200 and len(group["rules"]) == 1

    status, check = call("POST", f"/groups/{gid}/check", token=admin)
    assert status == 200 and check["possible"] is True

    status, drawn = call("POST", f"/groups/{gid}/draw", token=admin)
    assert status == 200 and drawn["status"] == "DRAWN" and drawn["n"] == 5
    assert "assignment" not in json.dumps(drawn).lower()

    # double click / retry: exactly one draw
    status, again = call("POST", f"/groups/{gid}/draw", token=admin)
    assert status == 409 and again["error"] == "ALREADY_DRAWN"

    draw = collect_draw(call, members)
    problem = Problem.build(list(members), [("Aman", "Priya")])
    assert verify_draw(problem, draw) == []

    # organiser's view has no assignment anywhere
    status, admin_view = call("GET", f"/groups/{gid}", token=admin)
    assert status == 200
    assert "assignment" not in json.dumps(admin_view).lower()

    # the database only holds ciphertext for the draw
    items = table.query(KeyConditionExpression=Key("PK").eq(f"GROUP#{gid}"))["Items"]
    draw_item = next(i for i in items if i["SK"] == "DRAW")
    assert set(draw_item) <= {"PK", "SK", "type", "cipher", "nonce", "encKey", "drawVersion",
                              "drawnAt", "method", "n", "elapsedMs", "repairs"}
    member_ids = {m["id"] for m in members.values()}
    assert not any(mid in draw_item["cipher"] for mid in member_ids)


def test_wishlist_is_seen_only_by_your_santa(call):
    created, members = make_group(call, ("A1", "B2", "C3"))
    status, _ = call("PUT", "/me/wishlist", {"items": ["woollen socks", "a good book"], "notes": "size M"},
                     token=members["B2"]["token"])
    assert status == 200
    call("POST", f"/groups/{created['groupId']}/draw", token=created["adminToken"])
    for name, m in members.items():
        _, me = call("GET", "/me", token=m["token"])
        if me["assignment"]["name"] == "B2":
            assert me["assignment"]["wishlist"]["items"] == ["woollen socks", "a good book"]
        elif name != "B2":  # B2 sees their own wishlist on their own page, which is fine
            assert "woollen socks" not in json.dumps(me)


def test_impossible_rules_are_explained(call):
    created, members = make_group(call, ("A1", "B2", "C3", "D4"))
    gid, admin = created["groupId"], created["adminToken"]
    for other in ("B2", "C3", "D4"):  # A1 blocked with everyone
        call("POST", f"/groups/{gid}/rules", {"a": members["A1"]["id"], "b": members[other]["id"]}, token=admin)
    status, check = call("POST", f"/groups/{gid}/check", token=admin)
    assert status == 200 and check["possible"] is False
    assert "A1" in check["message"] and check["suggestions"]
    status, err = call("POST", f"/groups/{gid}/draw", token=admin)
    assert status == 422 and err["error"] == "INFEASIBLE"


def test_dropout_repairs_with_few_changes(call):
    created, members = make_group(call, ("A1", "B2", "C3", "D4", "E5", "F6"))
    gid, admin = created["groupId"], created["adminToken"]
    call("POST", f"/groups/{gid}/draw", token=admin)
    before = collect_draw(call, members)

    leaver = "D4"
    status, res = call("POST", f"/groups/{gid}/members/{members[leaver]['id']}/remove", token=admin)
    assert status == 200 and res["changedCount"] >= 1
    assert "assignment" not in json.dumps(res).lower()

    remaining = {k: v for k, v in members.items() if k != leaver}
    after = collect_draw(call, remaining)
    assert verify_draw(Problem.build(list(remaining)), after) == []
    changed = [g for g in after if after[g] != before[g]]
    assert len(changed) == res["changedCount"]

    # the leaver's link stops working; changed members see a notice
    assert call("GET", "/me", token=members[leaver]["token"])[0] == 401
    for name in changed:
        _, me = call("GET", "/me", token=remaining[name]["token"])
        assert me["assignment"]["changedAt"]


def test_member_cannot_do_organiser_things(call):
    created, members = make_group(call, ("A1", "B2", "C3"))
    gid, member = created["groupId"], members["B2"]["token"]
    assert call("POST", f"/groups/{gid}/draw", token=member)[0] == 403
    assert call("POST", f"/groups/{gid}/check", token=member)[0] == 403
    status, view = call("GET", f"/groups/{gid}", token=member)
    assert status == 200 and "rules" not in view and "inviteCode" not in view
    other, _ = make_group(call, ("X1", "Y2"))
    assert call("GET", f"/groups/{other['groupId']}", token=member)[0] == 403


def test_locked_after_draw(call):
    created, members = make_group(call, ("A1", "B2", "C3"))
    gid, admin = created["groupId"], created["adminToken"]
    call("POST", f"/groups/{gid}/draw", token=admin)
    status, err = call("POST", f"/groups/{gid}/rules", {"a": members["A1"]["id"], "b": members["B2"]["id"]},
                       token=admin)
    assert status == 409 and err["error"] == "LOCKED"
    status, err = call("POST", "/join", {"inviteCode": created["inviteCode"], "name": "Late"})
    assert status == 409 and err["error"] == "LOCKED"


def test_organiser_cannot_leave_and_bad_input(call):
    created, members = make_group(call, ("A1", "B2", "C3"))
    status, err = call("POST", "/me/leave", token=members["A1"]["token"])
    assert status == 409 and err["error"] == "ORGANIZER"
    assert call("POST", "/groups", {"organizerName": "x"})[0] == 400
    assert call("POST", "/groups", raw_body="{not json")[0] == 400
    assert call("POST", "/join", {"inviteCode": "NOPE1234", "name": "Z"})[0] == 404
    assert call("GET", "/me")[0] == 401
    assert call("GET", "/me", token="made-up-token")[0] == 401
    status, err = call("POST", "/join", {"inviteCode": created["inviteCode"], "name": "b2"})
    assert status == 409 and err["error"] == "NAME_TAKEN"


def test_leave_before_draw(call):
    created, members = make_group(call, ("A1", "B2", "C3"))
    status, res = call("POST", "/me/leave", token=members["C3"]["token"])
    assert status == 200 and res["changedCount"] == 0
    _, view = call("GET", f"/groups/{created['groupId']}", token=created["adminToken"])
    assert view["memberCount"] == 2


def test_engine_lab(call):
    status, res = call("POST", "/lab/run", {"n": 60, "density": 0.02, "dropouts": 2, "runs": 5})
    assert status == 200 and res["allValid"] is True and res["runs"] == 5
    assert call("POST", "/lab/run", {"n": 2000, "runs": 100})[0] == 400

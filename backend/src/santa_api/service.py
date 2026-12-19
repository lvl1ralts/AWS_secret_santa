"""Use cases behind the API. Every function returns plain JSON-ready dicts.

Privacy rules enforced here:
- the organiser never receives an assignment, only aggregate status;
- a member only ever receives their own recipient and that recipient's wishlist;
- assignments and wishlists live in DynamoDB only as sealed (encrypted) blobs;
- nothing about who drew whom is ever logged.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass

from aws_lambda_powertools import Logger
from botocore.exceptions import ClientError

import santa_engine as eng

from . import config, crypto, lab, store, tokens
from .errors import ApiError, bad_request, conflict, forbidden, not_found, unauthorized

logger = Logger(service="secret-santa", child=True)

RETRIES = 3
SEALED_KEYS = ("cipher", "nonce", "encKey")


# ---------------------------------------------------------------- validation

def _now() -> int:
    return int(time.time())


def _text(body: dict, key: str, max_len: int, required: bool = True, default: str | None = None) -> str | None:
    value = body.get(key, default)
    if value is None or (not required and value == ""):
        if required:
            raise bad_request(f"Please fill in '{key}'.")
        return default
    if not isinstance(value, str):
        raise bad_request(f"'{key}' must be text.")
    value = " ".join(value.split())
    if required and not value:
        raise bad_request(f"Please fill in '{key}'.")
    if len(value) > max_len:
        raise bad_request(f"'{key}' is too long (max {max_len} characters).")
    return value


def _number(body: dict, key: str, lo: float, hi: float, default: float, integer: bool = True) -> float:
    value = body.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise bad_request(f"'{key}' must be a number.")
    if integer and value != int(value):
        raise bad_request(f"'{key}' must be a whole number.")
    if not lo <= value <= hi:
        raise bad_request(f"'{key}' must be between {lo:g} and {hi:g}.")
    return int(value) if integer else float(value)


# ---------------------------------------------------------------- loading

@dataclass(frozen=True)
class Caller:
    gid: str
    mid: str
    role: str  # "ADMIN" or "MEMBER"


@dataclass
class GroupState:
    meta: dict
    members: dict[str, dict]
    rules: list[tuple[str, str]]
    draw: dict | None

    @property
    def gid(self) -> str:
        return self.meta["groupId"]

    @property
    def active(self) -> dict[str, dict]:
        return {mid: m for mid, m in self.members.items() if m.get("status") == "ACTIVE"}

    def name(self, mid: str) -> str:
        return self.members[mid]["name"]


def _load(gid: str) -> GroupState:
    if not re.fullmatch(r"[A-Za-z0-9_-]{4,24}", gid or ""):
        raise not_found("That group doesn't exist.")
    meta, members, rules, draw = None, {}, [], None
    for item in store.query(store.gpk(gid)):
        sk = item["SK"]
        if sk == "META":
            meta = item
        elif sk.startswith("MEMBER#"):
            members[item["memberId"]] = item
        elif sk.startswith("RULE#"):
            rules.append((item["a"], item["b"]))
        elif sk == "DRAW":
            draw = item
    if meta is None:
        raise not_found("That group doesn't exist.")
    return GroupState(meta, members, rules, draw)


def resolve(auth_header: str | None) -> Caller:
    if not auth_header or not auth_header.lower().startswith("bearer "):
        raise unauthorized()
    token = auth_header[7:].strip()
    if not token or len(token) > 100:
        raise unauthorized()
    item = store.get(f"TOKEN#{tokens.token_hash(token)}", "TOKEN")
    if not item:
        raise unauthorized()
    return Caller(item["gid"], item["mid"], item["role"])


def _require_admin(caller: Caller, gid: str) -> None:
    if caller.gid != gid or caller.role != "ADMIN":
        raise forbidden("Only the organiser can do that.")


def _require_member_of(caller: Caller, gid: str) -> None:
    if caller.gid != gid:
        raise forbidden()


def _problem(st: GroupState) -> eng.Problem:
    active = st.active
    if len(active) < 2:
        raise bad_request("Add at least 2 people first (3 or more is more fun).")
    blocked = [(a, b) for a, b in st.rules if a in active and b in active]
    return eng.Problem.build(sorted(active, key=lambda m: active[m]["joinedAt"]), blocked)


def _join_names(names: list[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def _explain(cert: eng.Certificate, st: GroupState) -> dict:
    people = [st.name(m) for m in cert.people]
    options = [st.name(m) for m in cert.can_only_buy_for]
    if options:
        message = (
            f"{_join_names(people)} can only buy for {_join_names(options)}: "
            f"{len(people)} people but only {len(options)} {'option' if len(options) == 1 else 'options'}."
        )
    else:
        message = f"{_join_names(people)} can't buy for anyone under the current rules."
    return {
        "possible": False,
        "message": message,
        "people": [{"id": m, "name": st.name(m)} for m in cert.people],
        "canOnlyBuyFor": [{"id": m, "name": st.name(m)} for m in cert.can_only_buy_for],
        "suggestions": [
            {"a": a, "b": b, "text": f"Allow {st.name(a)} and {st.name(b)} to draw each other"}
            for a, b in cert.suggestions
        ],
    }


def _sealed(item: dict) -> dict:
    return {k: item[k] for k in SEALED_KEYS}


def _open_draw(st: GroupState) -> dict:
    return crypto.open_sealed(_sealed(st.draw), crypto.context_for(st.gid, "draw"))


def _wishlist(st: GroupState, mid: str) -> dict:
    sealed = st.members[mid].get("wishlist")
    if not sealed:
        return {"items": [], "notes": ""}
    return crypto.open_sealed(sealed, crypto.context_for(st.gid, "wishlist", mid))


def _member_item(gid: str, mid: str, name: str, token: str, now: int) -> dict:
    return {
        "PK": store.gpk(gid),
        "SK": f"MEMBER#{mid}",
        "type": "MEMBER",
        "memberId": mid,
        "name": name,
        "nameKey": name.lower(),
        "status": "ACTIVE",
        "joinedAt": now,
        "tokenHash": tokens.token_hash(token),
    }


def _token_item(token: str, gid: str, mid: str, role: str) -> dict:
    return {"PK": f"TOKEN#{tokens.token_hash(token)}", "SK": "TOKEN", "gid": gid, "mid": mid, "role": role}


def _bump_open_meta(st: GroupState, extra_set: str = "", extra_values: dict | None = None) -> dict:
    """Update META only if the group is still OPEN and unchanged since we read it."""
    values = {":one": 1, ":open": "OPEN", ":v": st.meta["version"], **(extra_values or {})}
    return store.t_update(
        store.gpk(st.gid), "META",
        "SET version = version + :one" + extra_set,
        values, names={"#s": "status"}, condition="#s = :open AND version = :v",
    )


# ---------------------------------------------------------------- use cases

def health() -> dict:
    return {"ok": True, "service": "secret-santa", "time": _now()}


def create_group(body: dict) -> dict:
    name = _text(body, "name", 60)
    organizer = _text(body, "organizerName", config.MAX_NAME)
    budget = _number(body, "budgetInr", 0, 1_000_000, 500)
    gift_by = _text(body, "giftBy", 10, required=False, default="")
    if gift_by and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", gift_by):
        raise bad_request("'giftBy' must look like 2026-12-25.")

    for _ in range(RETRIES):  # retry only on the (very unlikely) invite-code collision
        gid, mid, invite = tokens.new_group_id(), tokens.new_member_id(), tokens.new_invite_code()
        admin_token, member_token = tokens.new_token(), tokens.new_token()
        now = _now()
        meta = {
            "PK": store.gpk(gid), "SK": "META", "type": "META", "groupId": gid, "name": name,
            "budgetInr": budget, "giftBy": gift_by, "status": "OPEN", "organizerId": mid,
            "inviteCode": invite, "memberCount": 1, "version": 1, "createdAt": now,
        }
        ops = [
            store.t_put(meta, condition="attribute_not_exists(PK)"),
            store.t_put(_member_item(gid, mid, organizer, member_token, now)),
            store.t_put(_token_item(admin_token, gid, mid, "ADMIN")),
            store.t_put(_token_item(member_token, gid, mid, "MEMBER")),
            store.t_put({"PK": f"INVITE#{invite}", "SK": "INVITE", "gid": gid},
                        condition="attribute_not_exists(PK)"),
        ]
        try:
            store.transact(ops)
        except ClientError as err:
            if store.is_conflict(err):
                continue
            raise
        logger.info("group created", extra={"groupId": gid})
        return {"groupId": gid, "memberId": mid, "inviteCode": invite,
                "adminToken": admin_token, "memberToken": member_token}
    raise conflict("RETRY", "Please try again.")


def join(body: dict) -> dict:
    code = (_text(body, "inviteCode", 16) or "").upper().replace(" ", "").replace("-", "")
    name = _text(body, "name", config.MAX_NAME)
    invite = store.get(f"INVITE#{code}", "INVITE")
    if not invite:
        raise not_found("That invite code doesn't exist. Check it with the organiser.")
    gid = invite["gid"]
    for _ in range(RETRIES):
        st = _load(gid)
        if st.meta["status"] != "OPEN":
            raise conflict("LOCKED", "The draw has already happened, so this group is closed to new people.")
        if len(st.active) >= config.MAX_MEMBERS:
            raise conflict("FULL", f"This group is full ({config.MAX_MEMBERS} people).")
        if name.lower() in {m["nameKey"] for m in st.active.values()}:
            raise conflict("NAME_TAKEN", "Someone in this group already uses that name. Try adding an initial.")
        mid, token, now = tokens.new_member_id(), tokens.new_token(), _now()
        ops = [
            _bump_open_meta(st, ", memberCount = memberCount + :one"),
            store.t_put(_member_item(gid, mid, name, token, now), condition="attribute_not_exists(PK)"),
            store.t_put(_token_item(token, gid, mid, "MEMBER")),
        ]
        try:
            store.transact(ops)
        except ClientError as err:
            if store.is_conflict(err):
                continue
            raise
        return {"groupId": gid, "memberId": mid, "memberToken": token, "groupName": st.meta["name"]}
    raise conflict("STALE", "The group changed at the same moment. Please try again.")


def get_group(caller: Caller, gid: str) -> dict:
    _require_member_of(caller, gid)
    st = _load(gid)
    active = sorted(st.active.items(), key=lambda kv: kv[1]["joinedAt"])
    out = {
        "groupId": gid,
        "name": st.meta["name"],
        "budgetInr": st.meta["budgetInr"],
        "giftBy": st.meta.get("giftBy", ""),
        "status": st.meta["status"],
        "role": caller.role,
        "me": caller.mid,
        "memberCount": len(active),
        "members": [
            {"id": mid, "name": m["name"], "isOrganizer": mid == st.meta["organizerId"]}
            for mid, m in active
        ],
    }
    if st.draw:
        out["draw"] = {"drawnAt": st.draw["drawnAt"]}
    if caller.role == "ADMIN":
        out["inviteCode"] = st.meta["inviteCode"]
        out["rules"] = [
            {"a": a, "b": b, "aName": st.name(a), "bName": st.name(b)}
            for a, b in st.rules if a in st.active and b in st.active
        ]
        if st.draw:
            out["draw"] |= {
                "method": st.draw["method"],
                "n": st.draw["n"],
                "elapsedMs": st.draw["elapsedMs"],
                "repairs": st.draw.get("repairs", 0),
                "lastRepairChanged": st.draw.get("lastRepairChanged"),
            }
    return out


def add_rule(caller: Caller, gid: str, body: dict) -> dict:
    _require_admin(caller, gid)
    a, b = _text(body, "a", 24), _text(body, "b", 24)
    if a == b:
        raise bad_request("Pick two different people.")
    x, y = sorted((a, b))
    for _ in range(RETRIES):
        st = _load(gid)
        if st.meta["status"] != "OPEN":
            raise conflict("LOCKED", "Rules can't change after the draw.")
        if x not in st.active or y not in st.active:
            raise not_found("Both people need to be in the group.")
        ops = [
            _bump_open_meta(st),
            store.t_put({"PK": store.gpk(gid), "SK": f"RULE#{x}#{y}", "type": "RULE", "a": x, "b": y,
                         "createdAt": _now()}),
        ]
        try:
            store.transact(ops)
        except ClientError as err:
            if store.is_conflict(err):
                continue
            raise
        return get_group(caller, gid)
    raise conflict("STALE", "The group changed at the same moment. Please try again.")


def delete_rule(caller: Caller, gid: str, a: str, b: str) -> dict:
    _require_admin(caller, gid)
    x, y = sorted((a, b))
    for _ in range(RETRIES):
        st = _load(gid)
        if st.meta["status"] != "OPEN":
            raise conflict("LOCKED", "Rules can't change after the draw.")
        ops = [_bump_open_meta(st), store.t_delete(store.gpk(gid), f"RULE#{x}#{y}")]
        try:
            store.transact(ops)
        except ClientError as err:
            if store.is_conflict(err):
                continue
            raise
        return get_group(caller, gid)
    raise conflict("STALE", "The group changed at the same moment. Please try again.")


def check_group(caller: Caller, gid: str) -> dict:
    _require_admin(caller, gid)
    st = _load(gid)
    if len(st.active) < 2:
        return {"possible": False, "message": "Add at least 2 people first (3 or more is more fun).",
                "people": [], "canOnlyBuyFor": [], "suggestions": []}
    t0 = time.perf_counter()
    cert = eng.check(_problem(st))
    ms = round((time.perf_counter() - t0) * 1000, 2)
    if cert is None:
        return {"possible": True, "elapsedMs": ms,
                "message": f"A fair draw is possible for all {len(st.active)} people."}
    return _explain(cert, st) | {"elapsedMs": ms}


def draw_group(caller: Caller, gid: str) -> dict:
    _require_admin(caller, gid)
    for _ in range(RETRIES):
        st = _load(gid)
        if st.meta["status"] != "OPEN" or st.draw:
            raise conflict("ALREADY_DRAWN", "The draw has already been done.")
        problem = _problem(st)
        try:
            result = eng.draw(problem)
        except eng.InfeasibleError as exc:
            explanation = _explain(exc.certificate, st)
            raise ApiError(422, "INFEASIBLE", explanation["message"], explanation=explanation) from None
        blob = {"v": 1, "assignments": result.assignment, "changed": {}}
        sealed = crypto.seal(blob, crypto.context_for(gid, "draw"))
        now = _now()
        draw_item = {
            "PK": store.gpk(gid), "SK": "DRAW", "type": "DRAW", **sealed,
            "drawVersion": 1, "drawnAt": now, "method": result.method,
            "n": len(problem.members), "elapsedMs": round(result.elapsed_ms, 2), "repairs": 0,
        }
        ops = [
            _bump_open_meta(st, ", #s = :drawn, drawnAt = :now", {":drawn": "DRAWN", ":now": now}),
            store.t_put(draw_item, condition="attribute_not_exists(PK)"),
        ]
        try:
            store.transact(ops)
        except ClientError as err:
            if store.is_conflict(err):
                continue
            raise
        logger.info("draw done", extra={"groupId": gid, "n": len(problem.members),
                                         "method": result.method, "ms": round(result.elapsed_ms, 2)})
        return {"status": "DRAWN", "n": len(problem.members), "method": result.method,
                "elapsedMs": round(result.elapsed_ms, 2)}
    raise conflict("STALE", "The group changed while drawing. Please try again.")


def me(caller: Caller) -> dict:
    st = _load(caller.gid)
    mine = st.members.get(caller.mid)
    if not mine or mine.get("status") != "ACTIVE":
        raise unauthorized()
    out = {
        "group": {
            "groupId": st.gid,
            "name": st.meta["name"],
            "budgetInr": st.meta["budgetInr"],
            "giftBy": st.meta.get("giftBy", ""),
            "status": st.meta["status"],
            "memberCount": len(st.active),
            "organizerName": st.name(st.meta["organizerId"]),
        },
        "me": {
            "id": caller.mid,
            "name": mine["name"],
            "isOrganizer": caller.mid == st.meta["organizerId"],
            "wishlist": _wishlist(st, caller.mid),
        },
        "assignment": None,
    }
    if st.draw:
        blob = _open_draw(st)
        rid = blob["assignments"].get(caller.mid)
        if rid:
            out["assignment"] = {
                "name": st.name(rid),
                "wishlist": _wishlist(st, rid),
                "changedAt": blob.get("changed", {}).get(caller.mid),
            }
    return out


def save_wishlist(caller: Caller, body: dict) -> dict:
    raw_items = body.get("items", [])
    if not isinstance(raw_items, list):
        raise bad_request("'items' must be a list.")
    items = []
    for raw in raw_items:
        if not isinstance(raw, str):
            raise bad_request("Each wishlist item must be text.")
        text = " ".join(raw.split())
        if len(text) > config.MAX_WISH_ITEM:
            raise bad_request(f"Each wishlist item can be at most {config.MAX_WISH_ITEM} characters.")
        if text:
            items.append(text)
    if len(items) > config.MAX_WISH_ITEMS:
        raise bad_request(f"Up to {config.MAX_WISH_ITEMS} wishlist items, please.")
    notes = _text(body, "notes", config.MAX_NOTES, required=False, default="") or ""
    wishlist = {"items": items, "notes": notes}
    sealed = crypto.seal(wishlist, crypto.context_for(caller.gid, "wishlist", caller.mid))
    try:
        store.update(
            store.gpk(caller.gid), f"MEMBER#{caller.mid}",
            "SET wishlist = :w, wishlistUpdatedAt = :now",
            {":w": sealed, ":now": _now(), ":active": "ACTIVE"},
            names={"#s": "status"}, condition="#s = :active",
        )
    except ClientError as err:
        if store.is_conflict(err):
            raise unauthorized() from None
        raise
    return {"ok": True, "wishlist": wishlist}


def remove_member(caller: Caller, gid: str, mid: str) -> dict:
    _require_admin(caller, gid)
    return _remove(gid, mid)


def leave(caller: Caller) -> dict:
    return _remove(caller.gid, caller.mid)


def _remove(gid: str, mid: str) -> dict:
    for _ in range(RETRIES):
        st = _load(gid)
        member = st.active.get(mid)
        if not member:
            raise not_found("That person isn't in the group.")
        if mid == st.meta["organizerId"]:
            raise conflict("ORGANIZER", "The organiser can't leave their own group.")
        now = _now()
        gpk = store.gpk(gid)
        common = [
            store.t_update(gpk, f"MEMBER#{mid}", "SET #s = :left, leftAt = :now",
                           {":left": "LEFT", ":now": now, ":active": "ACTIVE"},
                           names={"#s": "status"}, condition="#s = :active"),
            store.t_delete(f"TOKEN#{member['tokenHash']}", "TOKEN"),
            *[store.t_delete(gpk, f"RULE#{a}#{b}") for a, b in st.rules if mid in (a, b)],
        ]
        changed = 0
        if st.meta["status"] == "OPEN":
            ops = [_bump_open_meta(st, ", memberCount = memberCount - :one"), *common]
        else:
            problem = _problem(st)
            if len(problem.members) <= 2:
                raise conflict("TOO_SMALL", "A Secret Santa needs at least 2 people, so nobody else can leave.")
            blob = _open_draw(st)
            try:
                rep = eng.remove_member(problem, blob["assignments"], mid)
            except eng.InfeasibleError as exc:
                explanation = _explain(exc.certificate, st)
                raise ApiError(422, "INFEASIBLE",
                               "Removing this person would make the draw impossible: " + explanation["message"],
                               explanation=explanation) from None
            changed_map = {g: t for g, t in blob.get("changed", {}).items() if g != mid}
            for giver in rep.changed:
                changed_map[giver] = now
            new_blob = {"v": 1, "assignments": rep.assignment, "changed": changed_map}
            sealed = crypto.seal(new_blob, crypto.context_for(gid, "draw"))
            ops = [
                store.t_update(
                    gpk, "DRAW",
                    "SET cipher = :c, nonce = :n, encKey = :k, drawVersion = drawVersion + :one, "
                    "repairs = repairs + :one, lastRepairChanged = :ch, lastRepairAt = :now, "
                    "lastRepairMs = :ms",
                    {":c": sealed["cipher"], ":n": sealed["nonce"], ":k": sealed["encKey"], ":one": 1,
                     ":ch": len(rep.changed), ":now": now, ":ms": round(rep.elapsed_ms, 2),
                     ":dv": st.draw["drawVersion"]},
                    condition="drawVersion = :dv",
                ),
                store.t_update(gpk, "META", "SET memberCount = memberCount - :one, version = version + :one",
                               {":one": 1}),
                *common,
            ]
            changed = len(rep.changed)
        try:
            store.transact(ops)
        except ClientError as err:
            if store.is_conflict(err):
                continue
            raise
        logger.info("member removed", extra={"groupId": gid, "changed": changed})
        return {"ok": True, "status": st.meta["status"], "changedCount": changed}
    raise conflict("STALE", "The group changed at the same moment. Please try again.")


def lab_run(body: dict) -> dict:
    n = _number(body, "n", 2, config.LAB_MAX_N, 50)
    density = _number(body, "density", 0, 0.95, 0.02, integer=False)
    dropouts = _number(body, "dropouts", 0, 5, 1)
    runs = _number(body, "runs", 1, 1000, 1)
    couples = bool(body.get("couples", True))
    if density > 0.3 and n > config.LAB_MAX_DENSE_N:
        raise bad_request(
            f"With dense rules (over 30%), keep the group at {config.LAB_MAX_DENSE_N} people or fewer."
        )
    if n * runs > config.LAB_MAX_WORK:
        raise bad_request(
            f"That's a lot for one request: keep group size × runs at {config.LAB_MAX_WORK:,} or less."
        )
    return lab.run(n, density, couples, dropouts, runs)

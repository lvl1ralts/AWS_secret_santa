"""DynamoDB access for the single table.

  GROUP#{gid} / META                 group settings, status, version
  GROUP#{gid} / MEMBER#{mid}         display name, status, sealed wishlist, token hash
  GROUP#{gid} / RULE#{a}#{b}         blocked pair (ids sorted)
  GROUP#{gid} / DRAW                 sealed assignment blob + draw version + stats
  TOKEN#{sha256} / TOKEN             -> gid, mid, role
  INVITE#{code} / INVITE             -> gid
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from . import config

_resource = None
_client = None
_ser = TypeSerializer()


def reset_clients() -> None:
    global _resource, _client
    _resource = None
    _client = None


def table():
    global _resource
    if _resource is None:
        _resource = boto3.resource("dynamodb", region_name=config.region())
    return _resource.Table(config.table_name())


def client():
    global _client
    if _client is None:
        _client = boto3.client("dynamodb", region_name=config.region())
    return _client


def plain(value: Any) -> Any:
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def to_ddb(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: to_ddb(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [to_ddb(v) for v in value]
    return value


def gpk(gid: str) -> str:
    return f"GROUP#{gid}"


def get(pk: str, sk: str) -> dict | None:
    item = table().get_item(Key={"PK": pk, "SK": sk}, ConsistentRead=True).get("Item")
    return plain(item) if item else None


def query(pk: str) -> list[dict]:
    items: list[dict] = []
    kwargs: dict[str, Any] = {"KeyConditionExpression": Key("PK").eq(pk), "ConsistentRead": True}
    while True:
        resp = table().query(**kwargs)
        items.extend(plain(i) for i in resp.get("Items", []))
        if "LastEvaluatedKey" not in resp:
            return items
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]


def update(pk: str, sk: str, expr: str, values: dict, names: dict | None = None,
           condition: str | None = None) -> None:
    kwargs: dict[str, Any] = {
        "Key": {"PK": pk, "SK": sk},
        "UpdateExpression": expr,
        "ExpressionAttributeValues": to_ddb(values),
    }
    if names:
        kwargs["ExpressionAttributeNames"] = names
    if condition:
        kwargs["ConditionExpression"] = condition
    table().update_item(**kwargs)


# ---- transactions ----

def _s(values: dict) -> dict:
    return {k: _ser.serialize(to_ddb(v)) for k, v in values.items()}


def t_put(item: dict, condition: str | None = None) -> dict:
    op: dict[str, Any] = {"TableName": config.table_name(), "Item": _s(item)}
    if condition:
        op["ConditionExpression"] = condition
    return {"Put": op}


def t_update(pk: str, sk: str, expr: str, values: dict | None = None, names: dict | None = None,
             condition: str | None = None) -> dict:
    op: dict[str, Any] = {"TableName": config.table_name(), "Key": _s({"PK": pk, "SK": sk}),
                          "UpdateExpression": expr}
    if values:
        op["ExpressionAttributeValues"] = _s(values)
    if names:
        op["ExpressionAttributeNames"] = names
    if condition:
        op["ConditionExpression"] = condition
    return {"Update": op}


def t_delete(pk: str, sk: str, condition: str | None = None) -> dict:
    op: dict[str, Any] = {"TableName": config.table_name(), "Key": _s({"PK": pk, "SK": sk})}
    if condition:
        op["ConditionExpression"] = condition
    return {"Delete": op}


def transact(ops: list[dict]) -> None:
    client().transact_write_items(TransactItems=ops)


def is_conflict(err: ClientError) -> bool:
    return err.response.get("Error", {}).get("Code") in (
        "TransactionCanceledException",
        "ConditionalCheckFailedException",
    )

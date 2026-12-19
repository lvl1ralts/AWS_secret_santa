"""Settings read from the Lambda environment (set by template.yaml)."""

import os

MAX_MEMBERS = 500
MAX_NAME = 40
MAX_WISH_ITEMS = 10
MAX_WISH_ITEM = 120
MAX_NOTES = 400
LAB_MAX_N = 2000
LAB_MAX_DENSE_N = 400
LAB_MAX_WORK = 40_000  # n * runs


def table_name() -> str:
    return os.environ["TABLE_NAME"]


def key_id() -> str:
    return os.environ["KEY_ID"]


def region() -> str:
    return os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "ap-south-1"

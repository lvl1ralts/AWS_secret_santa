import json
import uuid

import boto3
import pytest
from moto import mock_aws

REGION = "ap-south-1"
TABLE = "santa-test"


class FakeContext:
    function_name = "secret-santa-test"
    memory_limit_in_mb = 1024
    invoked_function_arn = "arn:aws:lambda:ap-south-1:123456789012:function:secret-santa-test"
    aws_request_id = "test-request"


@pytest.fixture
def aws(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", REGION)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", "does-not-exist")
    monkeypatch.setenv("TABLE_NAME", TABLE)
    monkeypatch.setenv("POWERTOOLS_LOG_LEVEL", "WARNING")
    from santa_api import crypto, store

    with mock_aws():
        boto3.client("dynamodb", region_name=REGION).create_table(
            TableName=TABLE,
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        key = boto3.client("kms", region_name=REGION).create_key()["KeyMetadata"]["Arn"]
        monkeypatch.setenv("KEY_ID", key)
        store.reset_clients()
        crypto.reset_clients()
        yield
        store.reset_clients()
        crypto.reset_clients()


@pytest.fixture
def call(aws):
    from handlers import api

    def _call(method: str, path: str, body=None, token: str | None = None, raw_body: str | None = None):
        headers = {"content-type": "application/json"}
        if token:
            headers["authorization"] = f"Bearer {token}"
        event = {
            "version": "2.0",
            "routeKey": "$default",
            "rawPath": path,
            "rawQueryString": "",
            "headers": headers,
            "requestContext": {
                "accountId": "123456789012",
                "apiId": "test",
                "domainName": "test.example.com",
                "domainPrefix": "test",
                "http": {"method": method, "path": path, "protocol": "HTTP/1.1",
                         "sourceIp": "127.0.0.1", "userAgent": "pytest"},
                "requestId": str(uuid.uuid4()),
                "routeKey": "$default",
                "stage": "$default",
                "time": "19/Dec/2026:00:00:00 +0000",
                "timeEpoch": 0,
            },
            "body": raw_body if raw_body is not None else (json.dumps(body) if body is not None else None),
            "isBase64Encoded": False,
        }
        resp = api.handler(event, FakeContext())
        data = json.loads(resp["body"]) if resp.get("body") else None
        return resp["statusCode"], data

    return _call


@pytest.fixture
def table(aws):
    return boto3.resource("dynamodb", region_name=REGION).Table(TABLE)

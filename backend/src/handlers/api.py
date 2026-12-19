"""HTTP API (API Gateway HTTP API -> this Lambda). Thin routing layer over santa_api.service."""

from __future__ import annotations

import json

from aws_lambda_powertools import Logger
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, CORSConfig, Response, content_types

from santa_api import service
from santa_api.errors import ApiError

logger = Logger(service="secret-santa")
app = APIGatewayHttpResolver(
    cors=CORSConfig(allow_origin="*", allow_headers=["Authorization", "Content-Type"], max_age=300)
)


def _body() -> dict:
    if not app.current_event.body:
        return {}
    try:
        data = app.current_event.json_body
    except (ValueError, TypeError):
        raise ApiError(400, "VALIDATION", "The request body must be valid JSON.") from None
    if not isinstance(data, dict):
        raise ApiError(400, "VALIDATION", "The request body must be a JSON object.")
    return data


def _caller() -> service.Caller:
    return service.resolve(app.current_event.headers.get("authorization"))


@app.get("/health")
def health():
    return service.health()


@app.post("/groups")
def create_group():
    return service.create_group(_body())


@app.post("/join")
def join():
    return service.join(_body())


@app.get("/groups/<gid>")
def get_group(gid: str):
    return service.get_group(_caller(), gid)


@app.post("/groups/<gid>/rules")
def add_rule(gid: str):
    return service.add_rule(_caller(), gid, _body())


@app.delete("/groups/<gid>/rules/<a>/<b>")
def delete_rule(gid: str, a: str, b: str):
    return service.delete_rule(_caller(), gid, a, b)


@app.post("/groups/<gid>/check")
def check_group(gid: str):
    return service.check_group(_caller(), gid)


@app.post("/groups/<gid>/draw")
def draw_group(gid: str):
    return service.draw_group(_caller(), gid)


@app.post("/groups/<gid>/members/<mid>/remove")
def remove_member(gid: str, mid: str):
    return service.remove_member(_caller(), gid, mid)


@app.get("/me")
def me():
    return service.me(_caller())


@app.put("/me/wishlist")
def save_wishlist():
    return service.save_wishlist(_caller(), _body())


@app.post("/me/leave")
def leave():
    return service.leave(_caller())


@app.post("/lab/run")
def lab_run():
    return service.lab_run(_body())


@app.exception_handler(ApiError)
def handle_api_error(err: ApiError):
    return Response(status_code=err.status, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps(err.body()))


@app.exception_handler(Exception)
def handle_unexpected(err: Exception):
    # Log only the error type: messages could contain ids we never want in logs.
    logger.error("unhandled error", extra={"errorType": type(err).__name__})
    return Response(status_code=500, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps({"error": "INTERNAL", "message": "Something went wrong. Please try again."}))


@logger.inject_lambda_context(log_event=False)
def handler(event, context):
    return app.resolve(event, context)

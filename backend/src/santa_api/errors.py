"""API errors with an HTTP status, a stable code and a plain-language message."""

from __future__ import annotations


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, **extra):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.extra = extra

    def body(self) -> dict:
        return {"error": self.code, "message": self.message, **self.extra}


def bad_request(message: str) -> ApiError:
    return ApiError(400, "VALIDATION", message)


def unauthorized() -> ApiError:
    return ApiError(401, "NO_TOKEN", "This link is missing or no longer valid.")


def forbidden(message: str = "You don't have access to that.") -> ApiError:
    return ApiError(403, "WRONG_ROLE", message)


def not_found(message: str = "Not found.") -> ApiError:
    return ApiError(404, "NOT_FOUND", message)


def conflict(code: str, message: str) -> ApiError:
    return ApiError(409, code, message)

"""Secret links and ids. Tokens are 128-bit random; only their SHA-256 hashes are stored."""

import hashlib
import secrets

_INVITE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L


def new_token() -> str:
    return secrets.token_urlsafe(16)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_group_id() -> str:
    return secrets.token_urlsafe(6)


def new_member_id() -> str:
    return secrets.token_hex(4)


def new_invite_code() -> str:
    return "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(8))

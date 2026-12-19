"""Envelope encryption: a fresh KMS data key per sealed value, AES-256-GCM in memory.

The KMS key policy lets only this Lambda's role call GenerateDataKey/Decrypt, and only with
the encryption context {"app": "secret-santa", ...}. The same context is used as AES-GCM
associated data, so a ciphertext copied to another group or member fails to open.
"""

from __future__ import annotations

import base64
import json
import os

import boto3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import config

APP = "secret-santa"
_kms = None


def reset_clients() -> None:
    global _kms
    _kms = None


def _client():
    global _kms
    if _kms is None:
        _kms = boto3.client("kms", region_name=config.region())
    return _kms


def context_for(group_id: str, purpose: str, member_id: str | None = None) -> dict[str, str]:
    ctx = {"app": APP, "groupId": group_id, "purpose": purpose}
    if member_id:
        ctx["memberId"] = member_id
    return ctx


def _aad(context: dict[str, str]) -> bytes:
    return json.dumps(context, sort_keys=True, separators=(",", ":")).encode()


def seal(data: dict, context: dict[str, str]) -> dict[str, str]:
    resp = _client().generate_data_key(KeyId=config.key_id(), KeySpec="AES_256", EncryptionContext=context)
    nonce = os.urandom(12)
    plaintext = json.dumps(data, separators=(",", ":")).encode()
    cipher = AESGCM(resp["Plaintext"]).encrypt(nonce, plaintext, _aad(context))
    return {
        "cipher": base64.b64encode(cipher).decode(),
        "nonce": base64.b64encode(nonce).decode(),
        "encKey": base64.b64encode(resp["CiphertextBlob"]).decode(),
    }


def open_sealed(sealed: dict, context: dict[str, str]) -> dict:
    key = _client().decrypt(
        CiphertextBlob=base64.b64decode(sealed["encKey"]),
        EncryptionContext=context,
        KeyId=config.key_id(),
    )["Plaintext"]
    plaintext = AESGCM(key).decrypt(
        base64.b64decode(sealed["nonce"]), base64.b64decode(sealed["cipher"]), _aad(context)
    )
    return json.loads(plaintext)

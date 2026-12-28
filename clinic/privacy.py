"""Stable made-up IDs. The same original always gets the same one, and only the key links them."""

import hashlib
import hmac
import os
import secrets
from pathlib import Path


def load_key(path: Path) -> bytes:
    """Return the secret key, creating it the first time. It must never be shared."""
    if not path.exists():
        # 0o600: only the owner of the file can read it.
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as handle:
            handle.write(secrets.token_hex(32))
    key = path.read_text().strip().encode()
    if len(key) < 32:
        raise SystemExit(f"The secret key in {path.name} is too short. Delete it to create a new one.")
    return key


def pseudonym(key: bytes, kind: str, *values: str) -> str | None:
    """Return a made-up ID such as 'patient_3f9a0c...' for one or more original values.

    HMAC mixes the values with the key, so nobody without the key can try every SSN
    and find which one matches. Blank values stay blank.
    """
    values = tuple(value.strip() for value in values)
    if not any(values):
        return None
    message = "\x1f".join((kind, *values)).encode()
    return f"{kind}_{hmac.digest(key, message, hashlib.sha256).hex()[:16]}"

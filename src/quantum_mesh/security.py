"""Demonstration integrity helper. Not a peer-authentication or PQ protocol."""

import hashlib
import hmac


def tag(shared_secret: bytes, message: bytes) -> bytes:
    if len(shared_secret) < 32:
        raise ValueError("demonstration key must contain at least 32 bytes")
    return hmac.new(shared_secret, message, hashlib.sha256).digest()


def verify(shared_secret: bytes, message: bytes, supplied_tag: bytes) -> bool:
    return hmac.compare_digest(tag(shared_secret, message), supplied_tag)

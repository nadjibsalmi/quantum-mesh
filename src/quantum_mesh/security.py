"""Demonstration integrity helper. Not a peer-authentication or PQ protocol."""

import hashlib
import hmac
import secrets
from dataclasses import replace
import time

from .protocol import Packet


def tag(shared_secret: bytes, message: bytes) -> bytes:
    if len(shared_secret) < 32:
        raise ValueError("demonstration key must contain at least 32 bytes")
    return hmac.new(shared_secret, message, hashlib.sha256).digest()


def verify(shared_secret: bytes, message: bytes, supplied_tag: bytes) -> bool:
    return hmac.compare_digest(tag(shared_secret, message), supplied_tag)


class PeerAuthenticator:
    """Out-of-band pre-shared-key authentication helper for simulation only.

    This does not implement encryption, public-key identity, key agreement,
    session lifecycle, or post-quantum cryptography.
    """

    def __init__(self) -> None:
        self._keys: dict[str, bytes] = {}
        self._issued_challenges: dict[bytes, float] = {}

    def register(self, node_id: str, shared_secret: bytes) -> None:
        if not node_id or len(node_id) > 128:
            raise ValueError("node_id must contain 1–128 characters")
        if len(shared_secret) < 32:
            raise ValueError("demonstration key must contain at least 32 bytes")
        self._keys[node_id] = bytes(shared_secret)

    def challenge(self) -> bytes:
        now = time.monotonic()
        self._issued_challenges = {
            challenge: expiry for challenge, expiry in self._issued_challenges.items()
            if expiry > now
        }
        if len(self._issued_challenges) >= 1024:
            oldest = min(self._issued_challenges, key=self._issued_challenges.__getitem__)
            del self._issued_challenges[oldest]
        challenge = secrets.token_bytes(32)
        self._issued_challenges[challenge] = now + 60
        return challenge

    def prove_challenge(self, node_id: str, challenge: bytes) -> bytes:
        key = self._keys.get(node_id)
        if key is None:
            raise ValueError("unknown peer identity")
        return tag(key, b"quantum-mesh-peer-proof-v1\0" + challenge)

    def verify_challenge(self, node_id: str, challenge: bytes, proof: bytes) -> bool:
        expiry = self._issued_challenges.pop(challenge, None)
        key = self._keys.get(node_id)
        return (expiry is not None and expiry > time.monotonic() and key is not None
                and verify(
            key, b"quantum-mesh-peer-proof-v1\0" + challenge, proof
        ))

    def sign_packet(self, packet: Packet) -> Packet:
        key = self._keys.get(packet.source)
        if key is None:
            raise ValueError("source identity is not registered")
        return replace(packet, auth_tag=tag(key, packet.authenticated_bytes()))

    def verify_packet(self, packet: Packet) -> bool:
        key = self._keys.get(packet.source)
        return key is not None and verify(key, packet.authenticated_bytes(), packet.auth_tag)

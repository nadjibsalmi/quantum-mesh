"""Small validated packet model for simulation; not a wire-compatible standard."""

from dataclasses import dataclass
import json
import math
import time
import uuid

MAX_PAYLOAD_BYTES = 64 * 1024
MAX_HOPS = 32
MAX_PACKET_TTL_SECONDS = 30 * 24 * 60 * 60


@dataclass(frozen=True, slots=True)
class Packet:
    packet_id: str
    source: str
    destination: str
    created_at: float
    expires_at: float
    hop_limit: int
    payload: bytes
    priority: int = 0
    auth_tag: bytes = b""
    protocol_version: int = 1

    @classmethod
    def create(cls, source: str, destination: str, payload: bytes, *, ttl: float = 3600,
               hop_limit: int = 16, priority: int = 0, now: float | None = None,
               packet_id: str | None = None) -> "Packet":
        instant = time.time() if now is None else now
        if not isinstance(payload, (bytes, bytearray, memoryview)):
            raise ValueError("packet payload must be bytes-like")
        packet = cls(packet_id or str(uuid.uuid4()), source, destination, instant, instant + ttl,
                     hop_limit, bytes(payload), priority)
        packet.validate(now=instant)
        return packet

    def authenticated_bytes(self) -> bytes:
        """Canonical signed fields for this prototype's shared-key integrity tag."""
        body = {
            "created_at": float(self.created_at),
            "destination": self.destination,
            "expires_at": float(self.expires_at),
            "hop_limit": self.hop_limit,
            "packet_id": self.packet_id,
            "payload_hex": self.payload.hex(),
            "priority": self.priority,
            "protocol_version": self.protocol_version,
            "source": self.source,
        }
        return json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")

    def validate(self, *, now: float | None = None) -> None:
        instant = time.time() if now is None else now
        if not all(isinstance(value, str) for value in
                   (self.packet_id, self.source, self.destination)):
            raise ValueError("packet and node identifiers must be strings")
        if (not self.packet_id or not self.source or not self.destination
                or max(map(len, (self.packet_id, self.source, self.destination))) > 128):
            raise ValueError("packet and node identifiers must be 1–128 characters")
        if (any(isinstance(value, bool) or not isinstance(value, (int, float))
                for value in (self.created_at, self.expires_at))
                or not all(math.isfinite(value) for value in
                           (self.created_at, self.expires_at))):
            raise ValueError("packet timestamps must be finite")
        if self.expires_at <= self.created_at or self.expires_at <= instant:
            raise ValueError("packet is expired or has invalid expiry")
        if self.expires_at - self.created_at > MAX_PACKET_TTL_SECONDS:
            raise ValueError("packet lifetime exceeds the configured maximum")
        if (not isinstance(self.hop_limit, int) or isinstance(self.hop_limit, bool)
                or not 1 <= self.hop_limit <= MAX_HOPS):
            raise ValueError("hop_limit is outside the supported range")
        if not isinstance(self.payload, bytes):
            raise ValueError("packet payload must be bytes")
        if len(self.payload) > MAX_PAYLOAD_BYTES:
            raise ValueError("payload exceeds the configured size limit")
        if not isinstance(self.priority, int) or isinstance(self.priority, bool):
            raise ValueError("priority must be an integer")
        if not isinstance(self.auth_tag, bytes):
            raise ValueError("authentication tag must be bytes")
        if self.auth_tag and len(self.auth_tag) != 32:
            raise ValueError("HMAC-SHA-256 authentication tag must be 32 bytes")
        if not 0 <= self.priority <= 7:
            raise ValueError("priority must be between 0 and 7")
        if (not isinstance(self.protocol_version, int)
                or isinstance(self.protocol_version, bool)
                or self.protocol_version != 1):
            raise ValueError("unsupported packet protocol version")


def remaining_hops(packet: Packet, hops_used: int) -> int:
    if hops_used < 0 or hops_used >= packet.hop_limit:
        return 0
    return packet.hop_limit - hops_used

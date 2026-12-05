"""Small validated packet model for simulation; not a wire-compatible standard."""

from dataclasses import dataclass
import time
import uuid

MAX_PAYLOAD_BYTES = 64 * 1024
MAX_HOPS = 32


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

    @classmethod
    def create(cls, source: str, destination: str, payload: bytes, *, ttl: float = 3600,
               hop_limit: int = 16, priority: int = 0, now: float | None = None) -> "Packet":
        instant = time.time() if now is None else now
        packet = cls(str(uuid.uuid4()), source, destination, instant, instant + ttl,
                     hop_limit, bytes(payload), priority)
        packet.validate(now=instant)
        return packet

    def validate(self, *, now: float | None = None) -> None:
        instant = time.time() if now is None else now
        if not self.packet_id or not self.source or not self.destination:
            raise ValueError("packet and node identifiers must be non-empty")
        if self.expires_at <= self.created_at or self.expires_at <= instant:
            raise ValueError("packet is expired or has invalid expiry")
        if not 1 <= self.hop_limit <= MAX_HOPS:
            raise ValueError("hop_limit is outside the supported range")
        if len(self.payload) > MAX_PAYLOAD_BYTES:
            raise ValueError("payload exceeds the configured size limit")
        if not 0 <= self.priority <= 7:
            raise ValueError("priority must be between 0 and 7")


def remaining_hops(packet: Packet, hops_used: int) -> int:
    if hops_used < 0 or hops_used >= packet.hop_limit:
        return 0
    return packet.hop_limit - hops_used

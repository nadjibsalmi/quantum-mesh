# Internal simulation packet model

`Packet` is an in-memory Python dataclass, not an interoperable wire format or BPv7 implementation. It carries UUID, source/destination labels, creation/expiry times, bounded hop limit, payload bytes, and priority. Validation rejects empty identifiers, expired/invalid timestamps, payloads above 64 KiB, hop limits outside 1–32, and priorities outside 0–7. Serialization, fragmentation, acknowledgements, signatures, and wire version negotiation remain future work.

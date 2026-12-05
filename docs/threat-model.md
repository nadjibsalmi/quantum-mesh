# Threat model (initial)

| Threat | Impact | Current mitigation | Residual risk / evidence |
|---|---|---|---|
| Oversized or malformed packets | Memory/resource exhaustion | 64 KiB payload cap, identifier/TTL/hop/priority validation | No fuzzing or wire parser yet |
| Forwarding loops | Repeated propagation | shortest-path routing, packet ID suppression, bounded hop limit | Simulator uses centralized graph knowledge |
| Replay/duplicate delivery | Duplicate application effect | per-process seen-ID set; SQLite primary key | Seen IDs are not persistent; no cryptographic replay window |
| Unauthorized gateway | Unwanted transit | explicit authorization + health + lease checks | Registry is local simulation state, not signed advertisement |
| Queue exhaustion | Disk exhaustion | SQLite payload quota and expiry cleanup | No encryption at rest; quota is per instance |
| Malicious relay / blackhole | Loss or delay | Not mitigated | Trust scoring and multipath delivery are future work |
| Sybil / identity impersonation | Routing manipulation | Not mitigated | No identity issuance or authenticated handshake |
| Traffic analysis / compromised device | Privacy loss | Not mitigated | Payload encryption and metadata minimization absent |

HMAC-SHA-256 helper tests validate constant-time tag comparison and tamper rejection only. Shared key creation/distribution, confidentiality, signatures, and ML-KEM/ML-DSA integration are absent. No security certification or audit is claimed.

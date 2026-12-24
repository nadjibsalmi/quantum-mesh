# Threat model (initial)

| Threat | Impact | Current mitigation | Residual risk / evidence |
|---|---|---|---|
| Oversized or malformed packets | Memory/resource exhaustion | 64 KiB payload cap, identifier/TTL/hop/priority validation | No fuzzing or wire parser yet |
| Forwarding loops | Repeated propagation | shortest-path routing, packet ID suppression, bounded hop limit | Simulator uses centralized graph knowledge |
| Replay/duplicate delivery | Duplicate application effect | one-time random PSK challenge, bounded expiry-aware seen-ID cache, SQLite primary key | challenge/session state and seen IDs are per process; no durable delivery ledger |
| Unauthorized gateway | Unwanted transit | explicit authorization + health + lease checks | Registry is local simulation state, not signed advertisement |
| Queue exhaustion | Disk exhaustion | SQLite payload quota and expiry cleanup | No encryption at rest; quota is per instance |
| Malicious relay / blackhole | Loss or delay | Not mitigated | Trust scoring and multipath delivery are future work |
| Sybil / identity impersonation | Routing manipulation | Not mitigated | No identity issuance or authenticated handshake |
| Traffic analysis / compromised device | Privacy loss | Not mitigated | Payload encryption and metadata minimization absent |

HMAC-SHA-256 pre-shared-key proof and packet-tag tests validate constant-time tag comparison, single-use challenges, and tamper rejection. Keys must be provisioned out of band; the current simulator holds trusted secrets centrally. There is no real transport handshake, confidentiality, public-key signature, secure storage, or ML-KEM/ML-DSA integration. No security certification or independent audit is claimed.

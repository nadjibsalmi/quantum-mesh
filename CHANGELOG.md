# Changelog

## 0.1.2 — desktop transport prototype

- Added mutual TLS/TCP with certificate verification, peer certificate fingerprints, and bounded versioned packet framing.
- Added loopback integration coverage that creates ephemeral certificates during tests.
- Documented that TLS/TCP is not yet integrated with the simulated routing engine and is classical cryptography only.

## 0.1.1 — phase 1 reliability fixes

- Added authenticated five-node simulation with one-time PSK challenges and HMAC packet integrity tags.
- Persisted complete packet metadata for queued delivery across process restarts.
- Added bounded duplicate state, message-count quotas, finite timestamp validation, and TTL limits.
- Added gateway selection/failover and expanded acceptance tests.
- Corrected Ruff failures that previously prevented notebook CI execution.

## 0.1.0 — initial prototype

- Deterministic multi-hop simulation with expiry, hop limits, and duplicate suppression.
- SQLite store-and-forward queue and explicitly authorized simulated gateways.
- Reproducible research notebook and standard-library tests.
- No real transport or post-quantum cryptography integration.

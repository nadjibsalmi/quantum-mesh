# Changelog

## Unreleased

- Run the research notebook with SVG charts and a smaller execution environment.
- Close SQLite connections after each transaction for Windows compatibility.

- Added contributor instructions, project progress and capability references.
- Added general quality checks and a reproducible simulation benchmark.

- Added per-message event outcomes and cached shortest-hop routes.
- Added the `events` CLI command and module entry point.
- Added validation for simulation parameters and CLI ranges.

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

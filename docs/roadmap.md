# Roadmap

1. **Phase 0/1 prototype:** validated packet model, topology simulation, bounded SQLite queue, gateway policy model, reproducible notebook, tests. Implemented locally; tests require Python, unavailable in the current environment.
2. **Phase 1 hardening:** add property-based tests, delivery receipts, persistent dedupe, fragmentation, explicit partition/outage experiment matrix, notebook execution in CI.
3. **Phase 2 transport:** authenticated local TCP adapter and real two-process integration tests; only after protocol review.
4. **Phase 3 crypto:** review maintained libraries and implement a standards-conformant hybrid handshake with downgrade protection and independent review. No silent fallback.
5. **Mobile and resilience:** evaluate platform-native discovery, permissions, power costs, and physical device tests.

Do not mark later milestones complete without implementation and reproducible evidence.

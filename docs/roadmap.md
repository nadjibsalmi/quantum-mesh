# Roadmap

1. **Phase 0/1 prototype:** validated packet model, topology simulation, bounded SQLite queue, gateway policy model, reproducible notebook, and CI. Implemented; CI evidence is published on the repository.
2. **Phase 1 hardening:** property-based tests, durable end-to-end delivery ledger, fragmentation/reassembly, and richer congestion/resource experiment matrices remain open.
3. **Phase 2 transport:** mutual TLS/TCP adapter and loopback integration test are prototyped. Integration with routing, cross-process forwarding, resource quotas, and protocol review remain open.
4. **Phase 3 crypto:** review maintained libraries and implement a standards-conformant hybrid handshake with downgrade protection and independent review. No silent fallback.
5. **Mobile and resilience:** evaluate platform-native discovery, permissions, power costs, and physical device tests.

Do not mark later milestones complete without implementation and reproducible evidence.

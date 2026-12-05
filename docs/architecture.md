# Architecture (phase 0/1)

The first milestone deliberately keeps a single Python reference package. `Packet` validates bounds and time validity; `Mesh` owns a simulated undirected adjacency graph, shortest-hop routing, and duplicate suppression; `MessageStore` offers bounded SQLite persistence; and `GatewayRegistry` filters explicit authorization, health, and lease state.

```mermaid
sequenceDiagram
  participant S as Source
  participant R as Relay(s)
  participant D as Destination
  S->>R: Validated packet (bounded hop limit)
  R->>D: Forward along shortest available path
  D-->>S: Delivery is modeled locally
```

The routing model is a discrete graph simulation and does not model radio interference. A separate TLS/TCP transport prototype uses bounded, versioned JSON frames and caller-supplied mutual-trust certificate contexts. It is not yet wired into the graph router. HMAC proof and packet tags are available only with centrally registered, out-of-band shared secrets. A production release still needs reviewed post-quantum key establishment, durable replay handling, congestion behavior, interoperable protocol negotiation, and independent security review.

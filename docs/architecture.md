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

This implementation is a discrete graph simulation: it does not transmit packets, model radio interference, or establish real peer identities. A production transport must define framing, authenticated key establishment, replay windows, congestion behavior, and interoperable protocol versions before connecting this model to sockets.

# Routing

The reference simulator uses breadth-first search on an undirected graph to select a deterministic shortest-hop route (neighbors sorted lexically). This is a centralized simulation oracle; it is not a distributed distance-vector or link-state protocol. `simulate()` samples random geometric links with a fixed seed and reports reachability, hop count, edge count, and a modeled gateway count. It does not benchmark routing overhead on real nodes.

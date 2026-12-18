# Classical event simulation

`quantum_mesh.simulation` provides a classical, fixed-topology simulation.
It does not model quantum communication or a physical radio network.

```python
from quantum_mesh.simulation import Link, Message, simulate_events

links = [Link("a", "b", latency=0.1, bytes_per_second=100),
         Link("b", "c", latency=0.2, bytes_per_second=100)]
result = simulate_events(links, [Message("a", "c", size=10)], seed=7)
assert result.delivered == 1
assert abs(result.latencies[0] - 0.5) < 1e-9
```

Links are directed. Add a reverse link explicitly to model two-way traffic.
Routes use shortest hop count with lexicographic tie breaking. Each link has
an independent transmission queue, a packet capacity, an MTU and a loss
probability. Transmission time is message size divided by link bandwidth.
The queue capacity includes packets currently transmitting. Propagation time
does not occupy the queue. A local seeded generator makes loss repeatable.

`SimulationResult` reports message counts, drop reasons, delivered-message
latencies in seconds, total attempted hops and transmitted bytes. A lost
transmission still consumes bandwidth. Drop reasons are `no_route`,
`hop_limit`, `mtu`, `queue_full` and `loss`.

The model omits retransmission, fragmentation, routing updates, interference,
and changing topology. It is separate from the existing `Mesh` and
`simulate` interfaces. Results describe the configured simulation only.

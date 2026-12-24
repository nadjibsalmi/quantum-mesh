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
latencies in seconds in arrival order, total attempted hops and transmitted
bytes. The `outcomes` tuple follows input order and records each message's
index, delivery status, latency, hop count and drop reason. A lost
transmission still consumes bandwidth. Drop reasons are `no_route`,
`hop_limit`, `mtu`, `queue_full` and `loss`.

Routes are cached by destination for the duration of a simulation. Integer
sizes and capacities must be positive and no greater than 2,147,483,647.
The hop limit is between 1 and 64. Times and rates must be finite.

To run a directed-chain experiment:

```powershell
python -m quantum_mesh events --nodes 5 --messages 10 --loss 0.05 --seed 7 --details
```

The CLI injects all messages at time zero. Omit `--details` to hide
individual outcomes. Chains longer than the hop limit produce drops.

## Scheduled link changes

Pass `changes=[LinkChange("a", "b", at=1.0, up=False)]` to
`simulate_events` to disable a configured link. A later change with
`up=True` restores it. Changes at the same time are applied in input order
before forwarding at that time. Transmissions already accepted remain in
flight. Routes are recalculated after changes.

`summarize(messages, result)` computes delivery ratio, mean latency,
nearest-rank latency percentiles and delivered payload bytes per second.
Latency statistics include delivered messages only. Goodput uses the interval
from first injection to last delivery. Empty delivery sets return zeros.

The model omits retransmission, fragmentation and interference. It is separate from the existing `Mesh` and
`simulate` interfaces. Results describe the configured simulation only.

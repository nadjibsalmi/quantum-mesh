"""Classical discrete-event simulation of a directed, fixed-topology mesh."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import heapq
import math
import random


@dataclass(frozen=True)
class Link:
    """A directed link. Queue capacity counts waiting and transmitting packets."""

    source: str
    destination: str
    latency: float = 0.01
    bytes_per_second: float = 100_000
    loss: float = 0.0
    mtu: int = 1500
    capacity: int = 64

    def __post_init__(self) -> None:
        if not self.source or not self.destination or self.source == self.destination:
            raise ValueError("link endpoints must be distinct and nonempty")
        if not math.isfinite(self.latency) or self.latency < 0:
            raise ValueError("latency must be finite and nonnegative")
        if not math.isfinite(self.bytes_per_second) or self.bytes_per_second <= 0:
            raise ValueError("bytes_per_second must be finite and positive")
        if not 0 <= self.loss <= 1 or self.mtu < 1 or self.capacity < 1:
            raise ValueError("invalid loss, mtu or capacity")


@dataclass(frozen=True)
class Message:
    """A message injected at a simulated time, with a size in bytes."""

    source: str
    destination: str
    size: int
    at: float = 0.0
    hop_limit: int = 16

    def __post_init__(self) -> None:
        if not self.source or not self.destination or self.source == self.destination:
            raise ValueError("message endpoints must be distinct and nonempty")
        if self.size < 1 or self.hop_limit < 1 or not math.isfinite(self.at) or self.at < 0:
            raise ValueError("invalid size, hop_limit or injection time")


@dataclass(frozen=True)
class SimulationResult:
    """Measured outcomes. Latencies are seconds for delivered messages only."""

    sent: int
    delivered: int
    dropped: dict[str, int]
    latencies: tuple[float, ...]
    hops: int
    transmitted_bytes: int


def simulate_events(links: list[Link], messages: list[Message], *, seed: int = 7) -> SimulationResult:
    """Simulate shortest-hop forwarding with per-link serialization and random loss.

    Ties use lexicographic neighbor order. Each call owns its random generator.
    A packet exceeding the MTU is dropped. No fragmentation or retransmission is modeled.
    """
    edges: dict[tuple[str, str], Link] = {}
    neighbors: dict[str, list[str]] = {}
    for link in links:
        key = (link.source, link.destination)
        if key in edges:
            raise ValueError("duplicate directed link")
        edges[key] = link
        neighbors.setdefault(link.source, []).append(link.destination)
    for adjacent in neighbors.values():
        adjacent.sort()

    def next_hop(source: str, destination: str) -> str | None:
        queue = deque([(source, "")])
        visited = {source}
        while queue:
            node, first = queue.popleft()
            for neighbor in neighbors.get(node, []):
                if neighbor in visited:
                    continue
                hop = first or neighbor
                if neighbor == destination:
                    return hop
                visited.add(neighbor)
                queue.append((neighbor, hop))
        return None

    rng = random.Random(seed)
    # The serial number provides a stable ordering for simultaneous events.
    events: list[tuple[float, int, int, str, int]] = []
    serial = 0
    for index, message in enumerate(messages):
        heapq.heappush(events, (message.at, serial, index, message.source, 0))
        serial += 1
    departures: dict[tuple[str, str], deque[float]] = {}
    dropped: dict[str, int] = {}
    latencies: list[float] = []
    hops = transmitted = 0

    def drop(reason: str) -> None:
        dropped[reason] = dropped.get(reason, 0) + 1

    while events:
        now, _, index, node, used = heapq.heappop(events)
        message = messages[index]
        if node == message.destination:
            latencies.append(now - message.at)
            continue
        if used >= message.hop_limit:
            drop("hop_limit")
            continue
        target = next_hop(node, message.destination)
        if target is None:
            drop("no_route")
            continue
        key = (node, target)
        link = edges[key]
        if message.size > link.mtu:
            drop("mtu")
            continue
        pending = departures.setdefault(key, deque())
        while pending and pending[0] <= now:
            pending.popleft()
        if len(pending) >= link.capacity:
            drop("queue_full")
            continue
        finish = max(now, pending[-1] if pending else now) + message.size / link.bytes_per_second
        pending.append(finish)
        hops += 1
        transmitted += message.size
        if rng.random() < link.loss:
            drop("loss")
            continue
        heapq.heappush(events, (finish + link.latency, serial, index, target, used + 1))
        serial += 1
    return SimulationResult(len(messages), len(latencies), dropped, tuple(latencies), hops, transmitted)

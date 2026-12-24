"""Classical discrete-event simulation of a directed, fixed-topology mesh."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import heapq
import math
import random

MAX_HOPS = 64


def _positive_integer(value: object, maximum: int) -> bool:
    return type(value) is int and 0 < value <= maximum


def _finite_number(value: object) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _endpoints(source: object, destination: object) -> bool:
    return (isinstance(source, str) and isinstance(destination, str)
            and bool(source) and bool(destination) and source != destination)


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
        if not _endpoints(self.source, self.destination):
            raise ValueError("link endpoints must be distinct and nonempty")
        if not _finite_number(self.latency) or self.latency < 0:
            raise ValueError("latency must be finite and nonnegative")
        if not _finite_number(self.bytes_per_second) or self.bytes_per_second <= 0:
            raise ValueError("bytes_per_second must be finite and positive")
        if (not _finite_number(self.loss) or not 0 <= self.loss <= 1
                or not _positive_integer(self.mtu, 2**31 - 1)
                or not _positive_integer(self.capacity, 2**31 - 1)):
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
        if not _endpoints(self.source, self.destination):
            raise ValueError("message endpoints must be distinct and nonempty")
        if (not _positive_integer(self.size, 2**31 - 1)
                or not _positive_integer(self.hop_limit, MAX_HOPS)
                or not _finite_number(self.at) or self.at < 0):
            raise ValueError("invalid size, hop_limit or injection time")


@dataclass(frozen=True)
class LinkChange:
    """Change the availability of a directed link at a simulated time."""

    source: str
    destination: str
    at: float
    up: bool

    def __post_init__(self) -> None:
        if (not _endpoints(self.source, self.destination) or not _finite_number(self.at)
                or self.at < 0 or type(self.up) is not bool):
            raise ValueError("invalid link change")


@dataclass(frozen=True)
class MessageOutcome:
    """Result for one input message, identified by its zero-based index."""

    index: int
    delivered: bool
    latency: float | None
    hops: int
    reason: str | None


@dataclass(frozen=True)
class SimulationResult:
    """Measured outcomes. Latencies are in arrival order, in seconds."""

    sent: int
    delivered: int
    dropped: dict[str, int]
    latencies: tuple[float, ...]
    hops: int
    transmitted_bytes: int
    outcomes: tuple[MessageOutcome, ...]


def summarize(messages: list[Message], result: SimulationResult) -> dict[str, float]:
    """Summarize delivered latencies using nearest-rank percentiles.

    Goodput is delivered payload bytes divided by the interval from the first
    injection to the last delivery. Empty runs report zero values.
    """
    if len(messages) != result.sent:
        raise ValueError("message count does not match result")
    values = sorted(result.latencies)
    if not values:
        return {"delivery_ratio": 0.0, "mean_latency": 0.0, "p50_latency": 0.0,
                "p95_latency": 0.0, "p99_latency": 0.0, "goodput_bytes_per_second": 0.0}

    def percentile(fraction: float) -> float:
        return values[max(0, math.ceil(fraction * len(values)) - 1)]

    start = min(message.at for message in messages)
    end = max(messages[item.index].at + item.latency for item in result.outcomes
              if item.latency is not None)
    delivered_bytes = sum(messages[item.index].size for item in result.outcomes if item.delivered)
    duration = end - start
    return {"delivery_ratio": result.delivered / result.sent,
            "mean_latency": sum(values) / len(values), "p50_latency": percentile(0.5),
            "p95_latency": percentile(0.95), "p99_latency": percentile(0.99),
            "goodput_bytes_per_second": delivered_bytes / duration if duration > 0 else 0.0}


def simulate_events(links: list[Link], messages: list[Message], *, seed: int = 7,
                    changes: list[LinkChange] | None = None) -> SimulationResult:
    """Simulate shortest-hop forwarding with per-link serialization and random loss.

    Ties use lexicographic neighbor order. Each call owns its random generator.
    A packet exceeding the MTU is dropped. No fragmentation or retransmission is modeled.
    """
    edges: dict[tuple[str, str], Link] = {}
    neighbors: dict[str, list[str]] = {}
    incoming: dict[str, list[str]] = {}
    for link in links:
        key = (link.source, link.destination)
        if key in edges:
            raise ValueError("duplicate directed link")
        edges[key] = link
        neighbors.setdefault(link.source, []).append(link.destination)
        incoming.setdefault(link.destination, []).append(link.source)
    for adjacent in neighbors.values():
        adjacent.sort()

    routes: dict[str, dict[str, str]] = {}
    active = set(edges)
    scheduled = sorted(changes or [], key=lambda change: change.at)
    for change in scheduled:
        if (change.source, change.destination) not in edges:
            raise ValueError("link change references an unknown link")
    change_index = 0

    def apply_changes(now: float) -> None:
        nonlocal change_index
        changed = False
        while change_index < len(scheduled) and scheduled[change_index].at <= now:
            change = scheduled[change_index]
            key = (change.source, change.destination)
            if change.up:
                active.add(key)
            else:
                active.discard(key)
            change_index += 1
            changed = True
        if changed:
            neighbors.clear()
            incoming.clear()
            for source, destination in sorted(active):
                neighbors.setdefault(source, []).append(destination)
                incoming.setdefault(destination, []).append(source)
            routes.clear()

    def next_hop(source: str, destination: str) -> str | None:
        if destination not in routes:
            distance = {destination: 0}
            queue = deque([destination])
            while queue:
                node = queue.popleft()
                for previous in incoming.get(node, []):
                    if previous not in distance:
                        distance[previous] = distance[node] + 1
                        queue.append(previous)
            routes[destination] = {
                node: next(neighbor for neighbor in adjacent
                           if distance.get(neighbor) == distance[node] - 1)
                for node, adjacent in neighbors.items() if node in distance and node != destination
            }
        return routes[destination].get(source)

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
    outcomes: dict[int, MessageOutcome] = {}
    hops = transmitted = 0

    def drop(reason: str, index: int, used: int) -> None:
        dropped[reason] = dropped.get(reason, 0) + 1
        outcomes[index] = MessageOutcome(index, False, None, used, reason)

    while events:
        now, _, index, node, used = heapq.heappop(events)
        apply_changes(now)
        message = messages[index]
        if node == message.destination:
            latency = now - message.at
            latencies.append(latency)
            outcomes[index] = MessageOutcome(index, True, latency, used, None)
            continue
        if used >= message.hop_limit:
            drop("hop_limit", index, used)
            continue
        target = next_hop(node, message.destination)
        if target is None:
            drop("no_route", index, used)
            continue
        key = (node, target)
        link = edges[key]
        if message.size > link.mtu:
            drop("mtu", index, used)
            continue
        pending = departures.setdefault(key, deque())
        while pending and pending[0] <= now:
            pending.popleft()
        if len(pending) >= link.capacity:
            drop("queue_full", index, used)
            continue
        finish = max(now, pending[-1] if pending else now) + message.size / link.bytes_per_second
        if not math.isfinite(finish + link.latency):
            raise ValueError("simulated time exceeds finite range")
        pending.append(finish)
        hops += 1
        transmitted += message.size
        if rng.random() < link.loss:
            drop("loss", index, used + 1)
            continue
        heapq.heappush(events, (finish + link.latency, serial, index, target, used + 1))
        serial += 1
    return SimulationResult(len(messages), len(latencies), dropped, tuple(latencies), hops,
                            transmitted, tuple(outcomes[i] for i in range(len(messages))))

"""Deterministic graph-based simulator; edges stand in for available links."""

from collections import deque
from dataclasses import dataclass, field
import random
import time
from .protocol import Packet


@dataclass
class Mesh:
    adjacency: dict[str, set[str]] = field(default_factory=dict)
    delivered: dict[str, list[bytes]] = field(default_factory=dict)
    seen: set[str] = field(default_factory=set)
    gateways: set[str] = field(default_factory=set)

    def add_node(self, node: str) -> None:
        if not node:
            raise ValueError("node id is required")
        self.adjacency.setdefault(node, set())
        self.delivered.setdefault(node, [])

    def connect(self, a: str, b: str) -> None:
        if a == b:
            raise ValueError("self links are not allowed")
        self.add_node(a); self.add_node(b)
        self.adjacency[a].add(b); self.adjacency[b].add(a)

    def disconnect(self, a: str, b: str) -> None:
        self.adjacency.get(a, set()).discard(b)
        self.adjacency.get(b, set()).discard(a)

    def route(self, source: str, destination: str) -> list[str] | None:
        if source not in self.adjacency or destination not in self.adjacency:
            return None
        queue = deque([source]); parents = {source: None}
        while queue:
            node = queue.popleft()
            if node == destination:
                path = []
                while node is not None:
                    path.append(node); node = parents[node]
                return list(reversed(path))
            for neighbor in sorted(self.adjacency[node]):
                if neighbor not in parents:
                    parents[neighbor] = node; queue.append(neighbor)
        return None

    def send(self, packet: Packet, *, now: float | None = None) -> bool:
        instant = time.time() if now is None else now
        packet.validate(now=instant)
        if packet.packet_id in self.seen:
            return False
        path = self.route(packet.source, packet.destination)
        if path is None or len(path) - 1 > packet.hop_limit:
            return False
        self.seen.add(packet.packet_id)
        self.delivered[packet.destination].append(packet.payload)
        return True


def simulate(nodes: int = 10, *, seed: int = 7, edge_probability: float = 0.2) -> dict[str, float | int]:
    if nodes < 2 or not 0 <= edge_probability <= 1:
        raise ValueError("nodes must be >= 2 and probability in [0,1]")
    rng = random.Random(seed); mesh = Mesh()
    ids = [f"n{i}" for i in range(nodes)]
    for node in ids: mesh.add_node(node)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if rng.random() < edge_probability: mesh.connect(a, b)
    mesh.gateways.add(ids[-1])
    trials = min(nodes, 100); delivered = 0; hops = 0
    for i in range(trials):
        src = ids[i % (nodes - 1)]; dst = ids[-1]
        path = mesh.route(src, dst)
        if path and len(path) - 1 <= 16:
            delivered += 1; hops += len(path) - 1
    return {"nodes": nodes, "seed": seed, "delivery_probability": delivered / trials,
            "mean_hops": hops / delivered if delivered else 0.0,
            "edges": sum(map(len, mesh.adjacency.values())) // 2,
            "gateway_count": len(mesh.gateways)}


class GatewayRegistry:
    """Only explicitly authorized, currently healthy gateways are eligible."""
    def __init__(self) -> None:
        self._entries: dict[str, tuple[bool, bool, float]] = {}

    def advertise(self, node: str, *, authorized: bool, healthy: bool, lease_until: float) -> None:
        self._entries[node] = (authorized, healthy, lease_until)

    def available(self, *, now: float | None = None) -> list[str]:
        instant = time.time() if now is None else now
        return sorted(node for node, (auth, health, lease) in self._entries.items()
                      if auth and health and lease > instant)

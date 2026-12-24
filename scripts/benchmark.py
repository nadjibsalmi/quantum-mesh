"""Measure a reproducible directed-chain event simulation."""

import argparse
import json
from time import perf_counter

from quantum_mesh.simulation import Link, Message, simulate_events


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nodes", type=int, default=20)
    parser.add_argument("--messages", type=int, default=100)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    if not 2 <= args.nodes <= 1000 or not 1 <= args.messages <= 10000:
        parser.error("nodes must be 2..1000 and messages 1..10000")
    links = [Link(str(i), str(i + 1)) for i in range(args.nodes - 1)]
    messages = [Message("0", str(args.nodes - 1), 100, at=i / 1000, hop_limit=64)
                for i in range(args.messages)]
    start = perf_counter()
    result = simulate_events(links, messages, seed=args.seed)
    elapsed = perf_counter() - start
    print(json.dumps({"nodes": args.nodes, "seed": args.seed, "sent": result.sent,
                      "delivered": result.delivered, "dropped": result.dropped,
                      "elapsed_seconds": elapsed}, indent=2))


if __name__ == "__main__":
    main()

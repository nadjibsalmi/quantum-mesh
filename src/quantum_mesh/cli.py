"""Command-line entry points for the classical mesh simulations."""

import argparse
from dataclasses import asdict
import json

from . import __version__
from .simulation import MAX_HOPS, Link, Message, simulate_events


def _integer_between(low: int, high: int):
    def parse(value: str) -> int:
        try:
            number = int(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError("expected an integer") from exc
        if not low <= number <= high:
            raise argparse.ArgumentTypeError(f"expected {low}..{high}")
        return number

    return parse


def _probability(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected a probability") from exc
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError("expected a probability in [0, 1]")
    return number


def main() -> None:
    parser = argparse.ArgumentParser(prog="quantum-mesh", description="Experimental mesh simulator")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    sim = sub.add_parser("simulate", help="run a seeded topology simulation")
    sim.add_argument("--nodes", type=_integer_between(2, 1000), default=10)
    sim.add_argument("--seed", type=int, default=7)
    events = sub.add_parser("events", help="simulate messages along a directed chain")
    events.add_argument("--nodes", type=_integer_between(2, 1000), default=5)
    events.add_argument("--messages", type=_integer_between(1, 10000), default=10)
    events.add_argument("--size", type=_integer_between(1, 2**31 - 1), default=100)
    events.add_argument("--hop-limit", type=_integer_between(1, MAX_HOPS), default=MAX_HOPS)
    events.add_argument("--loss", type=_probability, default=0.0)
    events.add_argument("--seed", type=int, default=7)
    events.add_argument("--details", action="store_true", help="include individual outcomes")
    args = parser.parse_args()
    if args.command == "simulate":
        from .network import simulate

        result = simulate(args.nodes, seed=args.seed)
    else:
        links = [Link(f"n{i}", f"n{i + 1}", loss=args.loss) for i in range(args.nodes - 1)]
        messages = [Message("n0", f"n{args.nodes - 1}", args.size, hop_limit=args.hop_limit)
                    for _ in range(args.messages)]
        result = asdict(simulate_events(links, messages, seed=args.seed))
        if not args.details:
            del result["outcomes"]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

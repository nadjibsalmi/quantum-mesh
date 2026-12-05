import argparse
import json
from .network import simulate


def main() -> None:
    parser = argparse.ArgumentParser(prog="quantum-mesh", description="Experimental mesh simulator")
    sub = parser.add_subparsers(dest="command", required=True)
    sim = sub.add_parser("simulate", help="run a seeded topology simulation")
    sim.add_argument("--nodes", type=int, default=10)
    sim.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    if args.command == "simulate":
        print(json.dumps(simulate(args.nodes, seed=args.seed), indent=2))


if __name__ == "__main__":
    main()

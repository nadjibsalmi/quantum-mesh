"""Run general software checks from the repository root."""

import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    checks = [
        ("tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]),
        ("lint", [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"]),
        ("types", [sys.executable, "-m", "mypy", "--strict", "src"]),
    ]
    failures = []
    for name, command in checks:
        print(f"Running {name}", flush=True)
        result = subprocess.run(command, cwd=root, check=False)
        if result.returncode:
            failures.append(name)
    print("Failed checks:", ", ".join(failures) if failures else "none")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())

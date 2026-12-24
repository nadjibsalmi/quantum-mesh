# Project progress

## Current state

The repository contains an experimental messaging reference and a separate
classical event simulator. The simulator supports directed links, bounded
queues, loss and per-message outcomes. It does not model physical quantum
communication.

## Milestones

| Milestone | Status | Evidence |
| --- | --- | --- |
| Classical event simulation | Implemented | `tests/test_event_simulation.py` |
| Event simulation CLI | Implemented | `python -m quantum_mesh events --help` |
| General quality checks | Added | `python scripts/gates.py` |
| Reproducible benchmark scenario | Added | `python scripts/benchmark.py` |
| Scheduled link changes in simulation | Implemented | `tests/test_event_simulation.py` |
| Integrated dynamic mesh | Planned | See roadmap |
| Physical quantum networking | Unavailable | No hardware integration |

## Continuing work

Local targeted verification: `python -m unittest discover -s tests -v`
on the simulator and capability tests passed 15 tests after adding scheduled link changes and delivery metrics. The full repository
checks require the complete checkout and development dependencies.

The 20-node, 100-message benchmark with seed 7 delivered 100 messages in
the configured simulation. Elapsed time depends on the machine.

Run the checks in a development environment and record results with the
corresponding commit. The benchmark reports elapsed time for the current
machine, so timings may vary. Update this table when capabilities change.

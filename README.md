# Quantum Mesh

An experimental, local-first reference for resilient messaging over intermittent peer networks. The current release is a **simulation and protocol prototype**, not a deployable radio mesh or security product.

## Status

| Capability | Status | Evidence |
|---|---|---|
| Multi-hop forwarding | Implemented in reference simulator | `Mesh.route`, five-node test |
| Peer discovery | Simulated topology | deterministic links in simulator |
| Peer authentication | Simulated HMAC PSK proof and packet tags | `PeerAuthenticator`, replay test |
| Desktop transport | Mutual TLS/TCP framing prototype | loopback certificate-auth test |
| Store-and-forward | SQLite persistence and retry after partition | restart/recovery test |
| Gateway recovery | Authorized, healthy, leased gateway failover | closest eligible gateway test |
| Hybrid post-quantum cryptography | Not implemented | no PQ guarantees are claimed |
| Android / iOS | Not implemented | platform limits documented |
| Network simulation | Implemented | `simulate()` |
| Jupyter Notebook | Reproducible experiment notebook | `notebooks/Quantum_Mesh_Network_Research.ipynb` |
| Security tests | Prototype-level validation | `tests/` |

## Architecture

```mermaid
flowchart LR
  A[Node identity and policy] --> B[Packet validation]
  B --> C[Routing and forwarding]
  C --> D[SQLite delayed queue]
  C --> E[Authorized gateway registry]
  C <--> F[Transport adapter interface]
```

The simulator models reachability, hop limits, packet expiry, bounded duplicate suppression, partitions, and intermittent delivery. The SQLite queue persists signed packet metadata and opaque payload bytes across restarts, with an explicit byte quota. An HMAC PSK helper demonstrates challenge proof and packet integrity when nodes already share provisioned secrets; it is **not** a real transport handshake, encryption, public-key identity, forward secrecy, or post-quantum construction. SQLite payloads are not encrypted at rest.

## Classical event simulation

The standalone event simulator models directed links, serialization, queues and loss.
Run `python -m quantum_mesh events --nodes 5 --messages 10 --details` for a
JSON example. See [event simulation](docs/event-simulation.md) for assumptions.

## Quick start

Requires Python 3.10+ (runtime code uses only the standard library):

```powershell
python -m pip install -e .
python -m unittest discover -s tests -v
python -m quantum_mesh --help
```

Run from the repository root. To run the notebook, install its optional packages with `python -m pip install -e .[notebook]`, then run `python -m jupyter nbconvert --to notebook --execute notebooks/Quantum_Mesh_Network_Research.ipynb` from the repository root. The notebook renders charts as SVG.

## Scope and limitations

No radio discovery, QUIC, WebRTC, gateway tunneling, mobile application, hybrid X25519/ML-KEM handshake, signature credential lifecycle, or production security audit is included. TLS/TCP is a transport prototype and requires correctly provisioned mutual-trust certificate contexts. The notebook's cryptography cell only reports whether optional libraries can be imported; availability does not establish correct integration. Simulation results are not physical-network measurements. See [architecture](docs/architecture.md), [threat model](docs/threat-model.md), and [platform limitations](docs/platform-limitations.md).

## French overview

Quantum Mesh est un prototype expérimental de messagerie différée et de routage multi-sauts simulés. Il ne fournit pas encore de réseau radio réel, de chiffrement post-quantique, ni de garantie de sécurité en production. Les simulations sont reproductibles et leurs limites sont explicites.

## Development

```powershell
python -m unittest discover -s tests -v
python -m quantum_mesh.cli simulate --nodes 10 --seed 7
```

See [contributing](CONTRIBUTING.md), [security policy](SECURITY.md), and [roadmap](docs/roadmap.md).

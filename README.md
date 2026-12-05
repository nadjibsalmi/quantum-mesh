# Quantum Mesh

An experimental, local-first reference for resilient messaging over intermittent peer networks. The current release is a **simulation and protocol prototype**, not a deployable radio mesh or security product.

## Status

| Capability | Status | Evidence |
|---|---|---|
| Multi-hop forwarding | Implemented in reference simulator | `src/quantum_mesh/network.py`, unit tests |
| Peer discovery | Simulated topology | deterministic links in simulator |
| Store-and-forward | Implemented with SQLite | `src/quantum_mesh/storage.py` |
| Gateway recovery | Simulated and policy-gated | `GatewayRegistry`, tests |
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

The simulator models reachability, hop limits, packet expiry, duplicate suppression, partitions, and intermittent delivery. The SQLite queue persists opaque payload bytes and expiry metadata. An HMAC helper demonstrates integrity checks when peers already share a secret; it is **not** a peer key exchange, public-key identity, end-to-end messaging protocol, or post-quantum construction.

## Quick start

Requires Python 3.10+ (runtime code uses only the standard library):

```powershell
python -m pip install -e .
python -m unittest discover -s tests -v
python -m quantum_mesh.cli --help
```

Run from the repository root. To run the notebook, install its optional packages with `python -m pip install -e .[notebook]`, then launch Jupyter and open `notebooks/Quantum_Mesh_Network_Research.ipynb`.

## Scope and limitations

No real radio discovery, socket transport, QUIC, WebRTC, gateway tunneling, mobile application, hybrid X25519/ML-KEM handshake, signature credential lifecycle, or production security audit is included. The notebook's cryptography cell only reports whether optional libraries can be imported; availability does not establish correct integration. Results are simulated, not measurements of physical networks. See [architecture](docs/architecture.md), [threat model](docs/threat-model.md), and [platform limitations](docs/platform-limitations.md).

## French overview

Quantum Mesh est un prototype expérimental de messagerie différée et de routage multi-sauts simulés. Il ne fournit pas encore de réseau radio réel, de chiffrement post-quantique, ni de garantie de sécurité en production. Les simulations sont reproductibles et leurs limites sont explicites.

## Development

```powershell
python -m unittest discover -s tests -v
python -m quantum_mesh.cli simulate --nodes 10 --seed 7
```

See [contributing](CONTRIBUTING.md), [security policy](SECURITY.md), and [roadmap](docs/roadmap.md).


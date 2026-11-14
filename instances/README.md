# Frozen benchmark instances

The JSON files in this directory are fixed benchmark inputs. Each suite has a manifest containing instance identifiers, generation metadata and SHA-256 hashes. The committed JSON files are the reproduction source of truth; a seed alone is not enough to identify an instance across software versions.

| Suite | Instances | Task sizes | Independent graph skeletons | Exact references |
|---|---:|---|---:|---:|
| `core_v1/` (Track A) | 270 | 12, 40, 100 | 10 per size | 90 twelve-task instances |
| `expanded_v2_5rep/` (Track A) | 675 | 12, 40, 100 | 25 per size | 225 twelve-task instances |
| `track_b_v1/` (Track B) | 240 | 6, 12, 20 | 20 per size | 80 six-task instances |

## Paired conditions and independent units

Track A pairs nine communication/area profiles with each graph skeleton. Track B pairs four communication/FPGA-area profiles with each graph skeleton. Variants sharing a skeleton are related conditions; they must be grouped when estimating uncertainty or testing across graph instances. They are not additional independent graph samples.

Each suite folder has its own README and `manifest.json`. Exact optimum assignments and schedules are stored separately under [`../references/`](../references/README.md).

# Track B scheduling benchmark suite

Suite: `hwsw-track-b-synthetic-v1`. It contains 240 frozen instances built from 60 independent directed-acyclic-graph skeletons. Each skeleton is reused across four paired conditions: two communication profiles and two FPGA-area profiles.

The suite covers four graph families (`chain`, `fork_join`, `layered`, `sparse_random`) and three task sizes (6, 12 and 20), with five independent replicates per family/size combination. This gives 20 graph skeletons per task size.

All 80 six-task instances have exhaustive exact references in [`../../references/track_b_exact_v1.json`](../../references/track_b_exact_v1.json). The 12- and 20-task instances do not have proven exact references in this release.

The JSON files and `manifest.json` are the frozen reproduction inputs. The manifest records instance identifiers, design factors and file hashes. Track B's CPU/FPGA architecture and fixed communication-lag assumptions are described in [`../../docs/track-b-problem-formulation.md`](../../docs/track-b-problem-formulation.md).

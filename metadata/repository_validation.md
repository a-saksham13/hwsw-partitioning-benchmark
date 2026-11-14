# Repository validation record

**Software version:** 0.10.0  
**Repository snapshot:** M10 Part B consolidation  
**Status:** Static, test-suite, documentation, data-manifest and archive-integrity checks passed.

## Included research evidence

- Track A core suite: 270 frozen instances and 90 exact twelve-task references.
- Track A expanded suite: 675 frozen instances and 225 exact twelve-task references.
- Track B v1 suite: 240 frozen instances and 80 exact six-task references.
- Track A evaluation-budget result archives: 286,200 records across three related study groups.
- Track A process-CPU-time calibration pilot: 1,215 records.
- Track A elapsed-wall-time calibration pilot: 1,395 records.
- Track A final elapsed-wall-time comparison: 356,400 records, stored as three task-size archives.
- Track B full evaluation-budget study: 43,680 records.
- Earlier exploratory and software-validation outputs are included separately and are not added to the confirmatory totals.

The machine-readable artifact inventories are `archive_manifest.csv` and `benchmark_asset_manifest.csv`. Their recorded sizes, SHA-256 hashes and record/entry counts were checked against the included files. All result archive record counts were independently recounted from their JSONL/CSV members. The convergence JSONL count refers to convergence checkpoints, not algorithm runs.

## Software checks

- Automated tests: **121 passed, 1 skipped**.
- Python syntax: **56 Python files parsed; zero syntax errors**.
- Command-line interfaces and standalone script help: **16 of 16 succeeded**.
- The full-scale multi-hour research experiments were not rerun as part of repository packaging; the included result archives and analyses are preserved research evidence.
- Ruff linting was not run in the packaging environment. Ruff is listed in the development dependencies.

## Documentation and packaging checks

- Markdown files checked: **55**.
- Local Markdown links and image references checked: **126**.
- Embedded local images checked: **52**.
- Broken local links or image paths: **0**.
- ZIP files included in the repository: **14**; all passed ZIP integrity checks.
- Archive-manifest entries verified: **14**.
- Benchmark-manifest and exact-reference assets verified: **6**.
- Largest individual file: **96,135,916 bytes**. No individual file reaches GitHub's 100 MB file-size limit.
- Generated Python caches and local test caches were removed from the release tree and are excluded by `.gitignore`.

## Interpretation boundaries

Track A is an area-constrained additive-cost assignment model, not a temporal schedule or end-to-end latency model. Track B is a separate CPU/FPGA scheduling model that minimizes makespan under its stated single-core, cumulative-area FPGA and fixed communication-lag assumptions. The two tracks use different objective functions and benchmark designs; their objective values must not be numerically compared or pooled in a joint statistical test.

Both final studies use synthetic task graphs. The independent statistical unit is the underlying graph skeleton, not each paired profile variant or repeated stochastic run. Exact references are limited to the Track A twelve-task subset and Track B six-task subset.

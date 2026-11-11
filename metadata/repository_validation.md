# Repository packaging and validation record

**Snapshot date:** 11 November 2026  
**Package version:** 0.8.1

This record describes the checks performed on the repository snapshot distributed with this release. It is separate from the research results and does not replace the raw run archives or the study's statistical analysis.

## Repository structure and data checks

- The earlier core benchmark contains 270 frozen task-instance JSON files.
- The expanded benchmark contains 675 frozen task-instance JSON files and 75 independent graph skeletons.
- Exact reference files contain 90 core-suite and 225 expanded-suite 12-task solutions, respectively.
- The archive manifest lists five source ZIP archives and two extracted JSONL run files. Their byte sizes, record counts, and SHA-256 hashes were checked against the manifest.
- All five ZIP archives passed the ZIP integrity test. The two JSONL files matched their manifest record counts and checksums.
- The research run-record groups contain 310,590 records: 21,780 in the initial 12-task pilot, 286,200 in the main evaluation-budget study, 1,215 in the process-CPU-time pilot, and 1,395 in the elapsed wall-time pilot. The 52-record development smoke test is documented separately and excluded from this total.

## Code checks

- Automated test suite: **87 passed**.
- Python syntax parsing: all 35 Python files passed.
- The three standalone analysis scripts (`analyze_results.py`, `analyze_convergence.py`, and `generate_plots.py`) accepted `--help` and exited successfully.
- The installed experiment, analysis, time-analysis, and suite-building command-line entry points accepted `--help` and exited successfully.
- Full experiment reruns are not part of this packaging validation. The included result archives and derived tables are retained for inspection and reproducible analysis.

## Documentation and figures

- All 40 Markdown files were checked for broken relative links and embedded-image paths; none were found.
- The report is included in Markdown, PDF, and DOCX formats.
- The top-level README embeds the problem-model schematic and representative plots from the main comparison, the initial pilot, and the timing pilots. Additional plots are catalogued in `figures/README.md` and `figures/EVALUATION_BUDGET_FIGURE_GUIDE.md`.

## Interpretation boundary

These checks establish repository integrity, syntax validity, test-suite success, and documentation-link consistency for this snapshot. They do not extend the scientific scope of the study. The benchmark remains synthetic and area-constrained; the objective is not scheduled end-to-end latency. Process-CPU-time and elapsed wall-time findings are calibration pilots, not confirmatory time-budget experiments.

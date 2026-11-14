# Repository metadata

- `archive_manifest.csv` lists the raw result archives and run-level raw data files included in the repository, with byte sizes, record counts and SHA-256 hashes.
- `benchmark_asset_manifest.csv` lists the frozen benchmark manifests and exact-reference files with SHA-256 hashes and instance counts.
- `repository_validation.md` records software, archive, script, documentation and release checks performed on this repository snapshot.

The hashes identify the exact files included. The three Track A wall-time confirmatory archives are task-size shards of one larger source archive so each individual file remains below GitHub's 100 MB limit. The original combined source hash is recorded in the evidence register.

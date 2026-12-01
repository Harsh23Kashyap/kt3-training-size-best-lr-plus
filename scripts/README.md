# scripts

Runners for the baseline and the sealed extension. Commands run from the package folder with the locked environment.

- `run_baseline.py`: the development baseline (2,000 training and 1,000 test students).
- `run_extension.py <label>`: the sealed two-size experiment; writes `results/extension/<label>/` and refuses to overwrite it.
- `runlib.py`: shared paths (`KT3_CACHE`, `PRT_TOOLKIT`), refusal to overwrite results, and the seal check before a run.
- `with_receipt.py <receipt.json.gz> <timeout> -- <command>`: runs one command with credentials stripped from the environment and keeps a gzip receipt with input hashes.
- `decide_extension.py <label>`: applies the PROTOCOL.md decision rule to one run. Written after the seal, so not covered by it.

Every runner writes once and refuses to overwrite. The extension outputs for `main` and `rerun` and the baseline `dev` already exist in `results/`; the baseline `dev-final` is unrun.

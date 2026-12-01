# validate

Checks written separately from the producer code. Nothing here imports `src/` or `scripts/`.

- `validate_extension.py <label>`: recomputes the six AUCs, the endpoints and the bootstrap intervals from `results/extension/<label>/test-predictions.npz`, checks hashes, splits and the seal, and rejects planted corruptions. Writes `results/extension-validation.json` (label `main`) or `results/extension-<label>-validation.json`.
- `compare_rerun.py <base> <rerun> [--dry-run]`: compares a rerun with a base run under the PROTOCOL.md Rerun tolerance. Writes `results/rerun.json` and refuses to overwrite it; `--dry-run` prints the record and writes nothing.

Both already ran for `main` and `rerun`. Safe to repeat here: `environment/.venv/bin/python -B validate/compare_rerun.py main rerun --dry-run`.

# Feasibility

Checked 2026-12-01 on the package laptop (Apple silicon, CPU only), while other packages' heavy jobs shared the machine.

## Tools and install commands used

- uv 0.11.31 (Homebrew), managing CPython 3.12.13.
- `cd environment && uv lock --python 3.12` resolved 17 packages in 0.9 s. `uv sync --python 3.12 --frozen` installed them in 20.1 s wall.
- Direct pins in `environment/pyproject.toml`: numpy 2.3.5, pandas 2.3.3, scipy 1.16.3, scikit-learn 1.7.2, pytest 8.4.2. `environment/uv.lock` holds the full pinned set.
- The released code ran scikit-learn 0.24.1, and this package uses 1.7.2. The liblinear solver and its defaults (L2, C = 1.0) are the same in both.

## Pinned inputs

| Input | Source | Size | sha256 |
|---|---|---|---|
| EdNet-KT3.zip | Google Drive file 1TVyGIWU1Mn3UCjjeD6bcZ57YspByUV7-, linked as bit.ly/ednet-kt3 from the EdNet README (github.com/riiid/ednet, HEAD 27db572eeaf4455a1f6c029ba27e34f78bb49d73) | 762,774,456 bytes; 297,917 entries, of which 297,915 are user files | cc7823d9a5a0570c81b2c279178547b27ca5c628209f37648f0707484f8efa78 |
| EdNet-Contents.zip | Google Drive file 117aYJAWG3GU48suS66NPaB82HwFj6xWS, linked from the official code README | 173,976 bytes | aa910a0436d9dbac0ba232f55e27b37ad8d39da285fcf15f1c1eb5d064be98e7 |
| Official code (read only, no license) | github.com/rschmucker/Large-Scale-Knowledge-Tracing at c86b338764b4316df55ccd26afe5b11b2f0b8e7e | shallow clone in private/third_party/ | not hashed; nothing from it is copied into public files |

Both archives live in the shared cache (`cache/datasets/ednet/`), not in the package. The KT3 download ran through `prt heavy` and its log is `results/download-kt3.log` (exit 0).

## Preflight results

- Unit tests: `environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests` gave 10 of 10 passed in 58.9 s wall on a shared machine. They cover:
  - the response extraction rule;
  - deterministic cohort order;
  - no row seeing its own label;
  - window boundaries;
  - the pattern index;
  - R-PFA and smoothed-average values;
  - design widths;
  - refusal to overwrite outputs;
  - refusal to run without an intact seal.
- Smoke load (actual local execution, development slice): the first 63 user files in cohort order were read, 30 of them have at least 10 responses, and those 30 give 4,453 responses. Across all 63 files, 4,647 of 5,724 respond actions (81%) remain after keeping only the final answer to each question in a submitted bundle. Load plus features for the 30 students took 4.1 s. The contents archive lists 13,169 questions, which matches Table 2, with question ids up to 18,143 and KC tags up to 300.
- Column counts at this scale: 19,049 for Best-LR, 23,404 for Best-LR+ and 19,068 for compact. The one-hot spans every question id up to 18,143, so columns for unseen questions stay at zero weight.

## Run time

- Development baseline, run `dev` (actual local execution, shared machine): 268.9 s inside the runner and 275.7 s in the receipt.
  - Reading 7,063 files: 14.4 s.
  - Features for 378,057 responses: 49.8 s.
  - Fits: Best-LR 23.9 s, Best-LR+ 80.3 s, compact 30.5 s.
  - 500 bootstrap replicates: 69.9 s.
- Command used:
  `cd toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python -B <pkg>/scripts/with_receipt.py <pkg>/results/receipts/baseline-dev.json.gz 3600 -- <pkg>/environment/.venv/bin/python -B <pkg>/scripts/run_baseline.py`
  The repeat with the sealed code (argument `dev-final`, receipt `baseline-dev-final.json.gz`) is unrun. It waited about 6 minutes for a heavy slot and was stopped before it started.
- The extension is projected at about 20 minutes per run and 40 minutes with its clean rerun. That is more than the 15-minute target, mainly because of the 8,000-student fits and the 6,000-student test cohort that the power check required. The breakdown is in PROTOCOL.md under Costs.

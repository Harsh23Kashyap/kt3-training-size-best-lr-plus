# Training size and the Best-LR+ gain on EdNet KT3

An independent study of "Assessing the Performance of Online Students: New Data, New Approaches, Improved Accuracy" by Schmucker, Wang, Hu and Mitchell (JEDM 2022, arXiv 2109.01753v2); not affiliated with or endorsed by its authors.

Built by Harsh Kashyap.

## The question

The paper's Best-LR+ adds time-window counts and other feature blocks to the Best-LR logistic regression and beats it on full EdNet KT3, AUC 74.65 against 72.94 (Table 5). The paper never varies training size. This study asks whether, on EdNet KT3, the AUC gain of Best-LR+ over Best-LR depends on how many students the models are trained on.

## The finding

Trained on 8,000 students instead of 1,000, Best-LR+ gained 0.81 more AUC points over Best-LR (95% interval 0.74 to 0.89). Both sizes were scored on the same 6,000 test students (767,879 test responses), and the interval is a paired student bootstrap over them with 1,000 replicates.

| Training students | Best-LR AUC (control) | Best-LR+ AUC | Gap, 95% interval |
|---|---|---|---|
| 1,000 | 69.85 | 70.57 | 0.71 (0.58 to 0.85) |
| 8,000 | 72.42 | 73.94 | 1.53 (1.40 to 1.66) |

- Best-LR, the paper's reference model, is the control. It was trained on the same students with the same solver (liblinear) and L2 strength (C = 1.0).
- Mechanism check: a compact Best-LR+ with 19 extra columns kept its gain at both sizes, 1.51 points (1.39 to 1.64) at 1,000 and 1.48 (1.34 to 1.61) at 8,000. From 8,000 down to 1,000 students, full Best-LR+ lost 0.85 more points of its gain than the compact variant (0.80 to 0.90). That direction had been seen on development data before the protocol was sealed, so it is weaker evidence than the primary result.
- Both hypotheses are supported under the sealed decision rule in `PROTOCOL.md`. Details and every caveat are in `FINDINGS.md`; every number is listed with its source in `CLAIMS.md` and `claims.json`.

## What was reproduced, extended and built

- Reproduced (released-output replay): the authors' released per-fold EdNet KT3 test metrics give the Table 5 means, 72.94 and 74.65 AUC, over 5 of 5 folds.
- Reimplemented: the original code has no license, so Best-LR and Best-LR+ were rewritten with scikit-learn from the paper's equations and the released defaults (`src/`). A development baseline on 2,000 training and 1,000 test students gave Best-LR 70.46 and Best-LR+ 71.91 AUC (`BASELINE_FIDELITY.md`).
- Extended and measured: the sealed two-size experiment above (`PROTOCOL.md`, `scripts/run_extension.py`), a separately implemented validation (`validate/`) and a clean rerun (`results/rerun.json`).
- Built: a static site (`website/`) that sets the paper's result beside ours and has a setting bench. The bench compares a training size with the other size, the paper's full data or the clean rerun, and exports a case sheet that `website/tools/check_export.py` checks against the published data.

## How to run it

Everything runs on a CPU, and nothing needs Docker or an account. Commands run from this folder.

1. Environment: install uv, then `cd environment && uv sync --python 3.12 --frozen`. Pins: numpy 2.3.5, pandas 2.3.3, scipy 1.16.3, scikit-learn 1.7.2, pytest 8.4.2.
2. Data: download EdNet-KT3.zip and EdNet-Contents.zip and check their sha256 values as listed in `environment/README.md`. Set `KT3_CACHE` to the folder that holds them. Nothing needs unpacking.
3. Tests: `environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests` (13 tests).
4. Extension run, about 23 to 38 minutes on a laptop CPU: `environment/.venv/bin/python -B scripts/with_receipt.py results/receipts/extension-main.json.gz 5400 -- environment/.venv/bin/python -B scripts/run_extension.py main`. The runner accepts only the labels `main` and `rerun`, both already run here, and refuses to overwrite their result folders, so a new run needs a copy of this folder without `results/extension/` and its receipts. It also refuses to start unless `results/freeze.json` matches the sealed files, and it imports the seal checker from the research toolkit (`PRT_TOOLKIT`), which is not part of this folder.
5. Decision and validation, once per run: `environment/.venv/bin/python -B scripts/decide_extension.py main`, then `environment/.venv/bin/python -B validate/validate_extension.py main` (or `rerun`). Both refuse to overwrite their outputs, which already exist here for both runs. The validator also reads the KT3 zip index, so the data must be present.
6. Rerun comparison without writing anything: `environment/.venv/bin/python -B validate/compare_rerun.py main rerun --dry-run`.
7. Site: `cd website && npm ci && npm run build && npm run check`, then `npm run preview` (binds 127.0.0.1). Set `SITE_BASE` at build time to the path the site is served under (default `./`).

## Evidence labels

- actual local execution: the extension run `main`, the decisions and the development baseline.
- released-output replay: the paper's Table 5 means, from the authors' released metric files.
- separately implemented local validation: `validate/validate_extension.py` passed 100 of 100 checks and rejected 8 of 8 planted corruptions for each run. Its interval bounds replay the run's own bootstrap draw, so they are not an independent Monte Carlo check.
- clean rerun: 51 of 51 compared fields matched with 0 differences and bit-identical predictions. It ran on the same machine with the same locked environment, so it shows the run is deterministic, not that it survives a fresh environment build.
- locally frozen: the protocol, code and lock file sealed in `results/freeze.json` before the run.
- locally QA checked: the site passed 41 of 41 local QA checks (`qa/qa-report.json`).

## Limits

- EdNet KT3 only, with liblinear at the default C = 1.0 for every fit and no tuning at either size. A penalty tuned for 1,000 students might recover part of the full model's lost gain.
- Two training sizes, 0.42% and 3.4% of a full-data training fold of 238,332 students, from one cohort draw with the 1,000 nested inside the 8,000. The intervals cover test-student sampling only, not variation between training draws.
- The features were not compared row by row with the released code. One known deviation: the smoothed-average prior comes from the training students here, while the released code hard-codes a value computed over all students.
- The baseline repeat with the sealed code never ran; the one development baseline used code that differs from the sealed code in four places.
- Peak memory was not measured.

## Licenses and credits

- Our code and text: MIT (`LICENSE`). Files in `results/` derived from EdNet stay under CC BY-NC 4.0 (`DATA_AND_LICENSES.md`).
- Data: EdNet by Riiid (https://github.com/riiid/ednet), CC BY-NC 4.0, for research purposes. Only aggregate results are published here; no dataset rows.
- Paper: Schmucker, Wang, Hu and Mitchell, JEDM 2022, arXiv 2109.01753v2. The authors' code (https://github.com/rschmucker/Large-Scale-Knowledge-Tracing) has no license and is not included.
- Third-party tools and the design review source are listed in `THIRD_PARTY_NOTICES.md` and `DATA_AND_LICENSES.md`.

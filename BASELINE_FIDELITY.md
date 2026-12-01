# Baseline fidelity

Reported, Ours and Tolerance were written on 2026-12-01 before the development-slice baseline ran. Verdict was filled after it ran.

## Reported

- Table 5 (page 24) of arXiv 2109.01753v2, EdNet KT3, 5-fold student-level cross-validation over 297,915 students: Best-LR AUC 72.94% and ACC 70.69%; Best-LR+ AUC 74.65% and ACC 71.69%. Gap: 1.71 AUC points. The caption gives 0.17% as the largest AUC variance over the 5 test folds.
- Released per-fold test metrics in the official repository (commit c86b338, label: released-output replay, nothing retrained): Best-LR mean AUC 0.7294, Best-LR+ mean AUC 0.7465, 5 of 5 folds. The per-fold gaps are 1.63, 1.60, 1.37, 1.88 and 2.02 points.
- The authors release metrics only (about 500-byte JSON files per fold), with no per-row predictions and no fitted models. A pipeline-reproduces-released-outputs check on a slice is therefore impossible, so the baseline is the smallest run that shows the reported ordering.

## Ours

- Data: EdNet KT3 from the shared cache, the first 3,000 students in sha256 order (salt `ednet-kt3-cohort-v1`) that have at least 10 responses. The first 2,000 train and the next 1,000 test. This development slice is never reused in the sealed evaluation.
- One train and test split, not 5-fold cross-validation. The training set holds 2,000 students, 0.84% of a full-data training fold (238,332 students).
- Features are reimplemented from Eq. 1 to 8 and the released defaults: n = 10 pattern steps, smoothing 5, R-PFA decays 0.9 (failures) and 1.0 (proportion) with 3 ghost attempts, PPE b = 0.01, m = 0.02, c = 0.1, x = 0.6, and windows of 1 hour, 1 day, 7 days, 30 days and all time.
- One deviation in the smoothed average: the prior correctness rate comes from the training students. The released code hard-codes 0.661876 computed over all students, test folds included.
- Model: scikit-learn 1.7.2 `LogisticRegression(solver="liblinear", max_iter=5000)` with the default L2 strength C = 1.0. The released code ran scikit-learn 0.24.1.
- A third model, compact Best-LR+, is fitted on the same slice to cost the sealed design. It adds to Best-LR only the window counts at question and total level and the smoothed average.

## Tolerance

Stated before running:

- Ordering, the fidelity criterion: Best-LR+ AUC is above Best-LR AUC on the 1,000 development test students, and the 95% paired student-bootstrap interval of the gap (500 replicates) lies above 0.
- Sanity bounds that would flag a pipeline fault: Best-LR AUC between 68.94% and 76.94% (72.94 plus or minus 4.0 points). That is wide because the training set is 0.84% of the paper's. No model may exceed 80% AUC, since leakage of the current label would show up as an implausibly high AUC.
- The gap's size is recorded but is not part of the verdict. The sealed hypothesis is that the gap depends on training-set size, so a gap smaller than 1.71 points at 2,000 students is not a fidelity failure.
- If the ordering fails, the feature code gets a bug hunt on the development slice before any seal. If no bug is found, the reversal is reported as the baseline result and the extension is redesigned.

## Verdict

Within tolerance: the reported ordering is reproduced on the development slice. Label: actual local execution, run `dev`, 2026-12-01 19:42 to 19:47 IST, 275.7 s in the receipt. Output is in `results/baseline/dev/dev-baseline.json`.

| Model (2,000 training, 1,000 test students; 241,686 and 136,371 responses) | AUC % | ACC % | Columns | Fit s |
|---|---|---|---|---|
| Best-LR | 70.46 | 69.58 | 19,049 | 23.9 |
| Best-LR+ | 71.91 | 70.21 | 23,404 | 80.3 |
| Compact Best-LR+ | 72.30 | 70.46 | 19,068 | 30.5 |

- Ordering: Best-LR+ minus Best-LR is +1.45 AUC points, with a 95% paired student-bootstrap interval of +1.08 to +1.87 (500 replicates, seed 20261201). The interval lies above 0, so the criterion is met.
- Sanity bounds: Best-LR's 70.46 lies inside 68.94 to 76.94, and no model exceeds 80.
- Gap size, recorded only: 1.45 points at 2,000 training students, against 1.71 at full size (Table 5). Absolute AUCs are 2.48 points (Best-LR) and 2.74 points (Best-LR+) below Table 5, as expected for 0.84% of the training data on a different test sample.
- Seen before the seal and recorded in the exposure ledger: compact Best-LR+ beats full Best-LR+ by 0.38 points at this one training size. This is one size on development students, so it does not estimate the sealed endpoint, but it bears on H2.
- Provenance caveat for run `dev`: the code that ran differs from the sealed code in four places, all changed after the run started.
  - The bootstrap switched from copying rows to a weighted AUC with the same draws. This edit was made while the run was going.
  - The sparse triplets moved from Python lists to typed arrays.
  - `scripts/run_baseline.py` gained a run-label argument.
  - `scripts/runlib.py` raised the evaluation test cohort from 3,000 to 6,000, which changes only the projected power numbers.
- The toolkit receipt hashes its inputs after the run ends, so the hashes in `results/receipts/baseline-dev.json.gz` match neither the code that ran nor the sealed code. These edits should not change feature values, fits or AUCs: unit tests check the weighted AUC against scikit-learn, and the feature values on synthetic data. Still, no baseline run with the sealed code exists. The repeat (`run_baseline.py dev-final`) waited from 19:49 to 19:55 IST for a heavy slot and was stopped before it started. It stays unrun, and its exact command is in CONTINUATION.md.


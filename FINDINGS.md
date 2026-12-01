# Findings

Paper: Schmucker, Wang, Hu and Mitchell, JEDM 2022 (arXiv 2109.01753v2). Question: on EdNet KT3, does the AUC gain of Best-LR+ over Best-LR depend on how many students the models are trained on?

## Primary result

Trained on 8,000 students instead of 1,000, Best-LR+ gained 0.81 more AUC points over Best-LR (95% interval 0.74 to 0.89). Both training sizes were scored on the same 6,000 test students (767,879 test responses). The interval is a paired student bootstrap over those 6,000 students, 1,000 replicates.

- Gap at 1,000 training students (137,470 responses): 0.71 AUC points, 95% interval 0.58 to 0.85.
- Gap at 8,000 training students (1,136,327 responses): 1.53 points, 95% interval 1.40 to 1.66.
- Verdict under the sealed rule (lower bound above 0, point at least 0.25): H1 supported.
- Precision: the interval half-width is 0.07 points, inside the sealed 0.25-point floor. The sealed plan projected 0.24; the run came out tighter because both gaps are scored on the same test students.

Label: actual local execution (run `main`), with a matched clean rerun. The Limits section says what that rerun shows and what it does not.

## Control

Best-LR is the paper's reference model. It was trained on the same students with the same solver (liblinear) and the same L2 strength (C = 1.0).

| Training students | Best-LR AUC | Best-LR+ AUC | Gap, 95% interval |
|---|---|---|---|
| 1,000 | 69.85 | 70.57 | 0.71 (0.58 to 0.85) |
| 8,000 | 72.42 | 73.94 | 1.53 (1.40 to 1.66) |

- Best-LR+ beat Best-LR at both sizes, so the paper's ordering holds and H1 is not flagged.
- The two models gave different calls at the 0.5 threshold on 78,987 of 767,879 test responses at 1,000 and on 59,886 of 767,879 at 8,000. Both counts are above the sealed 5,000 floor.
- Accuracy at 0.5: Best-LR 69.08% and Best-LR+ 69.31% at 1,000; 70.19% and 71.10% at 8,000.
- Paper reference: Table 5 reports AUC 72.94 for Best-LR and 74.65 for Best-LR+ on full EdNet KT3, a gap of 1.71 points, from 5-fold cross-validation over 297,915 students. The authors' released per-fold metrics replay those means over 5 of 5 folds (label: released-output replay). The 8,000-student gap here, 1.53, is 0.18 points smaller. The setups differ: one split instead of 5 folds, 3.4% of a full training fold, and reimplemented features. That comparison describes two different setups. It does not test the paper.
- The result agrees with the paper. Its discussion (pages 30 to 32) suggests the window features add parameters that need larger training sets, but the paper never varies training size. This run varies it.

## Mechanism check (H2)

Compact Best-LR+ is Best-LR plus the question-level and total window counts and the smoothed average, 19 extra columns. It kept its gain at both sizes:

- 1.51 AUC points over Best-LR at 1,000 training students (95% interval 1.39 to 1.64);
- 1.48 points at 8,000 (95% interval 1.34 to 1.61).

From 8,000 down to 1,000 training students, full Best-LR+ lost 0.85 more points of its gain than the compact variant (95% interval 0.80 to 0.90). Verdict under the sealed rule: H2 supported. Compact scored 71.36 AUC at 1,000, 0.80 points above full Best-LR+, and 73.89 at 8,000, 0.05 points below it.

So the shortfall at 1,000 students sits in the blocks that add many weights: per-KC window counts, the 1,025-column response pattern, and the per-KC R-PFA and PPE terms. This run does not separate those blocks from each other.

Exposure: before the seal, the H2 direction had already been seen on development data. At 2,000 development training students, compact beat full Best-LR+ by 0.38 points (results/exposure-ledger.md). That makes H2 weaker evidence than H1. The H1 endpoint was not computed on any data before the seal.

## What failed

- The baseline repeat with the sealed code (`dev-final`) never ran. It waited 6 minutes for a heavy slot and was stopped before it started. The only baseline run (`dev`) used code that differs from the sealed code in four places. Its receipt hashes the inputs after the run, so the hashes match neither version.
- The cost projection missed. One run was projected at about 20 minutes and took 2,280.9 s by the runner's clock, about 38 minutes, on a shared laptop CPU.

## Limits

- Scope: EdNet KT3 only. liblinear at the default C = 1.0 for every fit, with no tuning at either size. Two training sizes, 1,000 and 8,000 students, which are 0.42% and 3.4% of a full-data training fold of 238,332. One cohort draw, with the 1,000 students nested inside the 8,000.
- The intervals cover test-student sampling only and not variation between training draws. H1 shows that the gain depends on size for this draw. It does not estimate that dependence for the population.
- The original code has no license, so the features were reimplemented from the paper's equations and the released defaults. One known deviation: the smoothed-average prior here comes from the training students, while the released code hard-codes 0.661876, computed over all students including test folds. scikit-learn 1.7.2 here, 0.24.1 in the released runs.
- Validation is a separately implemented local validation. For each of the two runs, it passed 100 of 100 checks and rejected 8 of 8 planted corruptions. Its interval bounds equal the run's own because it drew the same bootstrap sample (same seed, same generator). So the interval agreement is an exact replay and not an independent Monte Carlo check.
- Clean rerun: 51 of 51 compared fields matched within the sealed tolerance, with 0 differences, and the six prediction arrays are bit-identical. It ran on the same machine with the same locked environment, so it shows the run is deterministic. It does not show that the result survives a fresh environment build.
- Peak memory was not measured. The largest resident size seen at a poll was 3.2 GB.

## Unrun

- The baseline repeat with the sealed code. Run it from the package root:
  `cd ../../toolkit && python3 -m prt heavy -- "$OLDPWD/environment/.venv/bin/python" -B "$OLDPWD/scripts/with_receipt.py" "$OLDPWD/results/receipts/baseline-dev-final.json.gz" 3600 -- "$OLDPWD/environment/.venv/bin/python" -B "$OLDPWD/scripts/run_baseline.py" dev-final`
- A row-level comparison of the reimplemented features with the released code on a few development students. It was not planned at quick depth, and no command for it exists.
- Per-student eligibility from the raw KT3 files (response counts of skipped files, development and training membership). No script for it exists.
- A rerun in a freshly built environment. No command was prepared.
- Table 4 of the paper (page 21, single-feature additions) was not read. The released single-feature result files were used instead.
- Outside the protocol: the paper's other three datasets, tuned regularization, full-size training and the deep models.

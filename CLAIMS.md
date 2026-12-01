# Claims

Every sentence and number meant for the site or the email, with its evidence label and source. claims.json holds the same claims with JSON pointers and display values. Source identifiers in citations (the journal year 2022 and arXiv 2109.01753v2) are not results and are not listed here.

## Primary result and control

- C1, actual local execution. Trained on 8,000 students instead of 1,000, Best-LR+ gained 0.81 more AUC points over Best-LR on EdNet KT3 (95% interval 0.74 to 0.89, 6,000 test students, 767,879 test responses). Source: results/extension/main/extension.json, endpoints_points.delta_gap_full and ci95_points.delta_gap_full.
- C2, actual local execution. The gap between the two models was 0.71 AUC points (0.58 to 0.85) with 1,000 training students and 1.53 points (1.40 to 1.66) with 8,000. Source: extension.json, gap_full_small and gap_full_large.
- C3, actual local execution. Best-LR, the paper's reference model, scored 69.85 AUC with 1,000 training students and 72.42 with 8,000; Best-LR+ scored 70.57 and 73.94. Source: extension.json, fits.
- C4, actual local execution. Best-LR+ beat Best-LR at both sizes, and the two models gave different calls at the 0.5 threshold on 78,987 test responses at 1,000 and 59,886 at 8,000, above the 5,000 floor. Source: results/extension-decision-main.json and extension.json, discordant_rows.
- C19, actual local execution. Accuracy at the 0.5 threshold was 69.08% for Best-LR and 69.31% for Best-LR+ at 1,000 training students, and 70.19% and 71.10% at 8,000. Source: extension.json, fits.
- C9, actual local execution. Under the sealed decision rule both hypotheses are supported: the gain grows with training size (H1), and the full feature set loses more of its gain than the compact one (H2). Source: extension-decision-main.json, with the same verdicts in extension-decision-rerun.json.
- C10, actual local execution. The 95% interval half-width of the primary endpoint was 0.07 points, inside the sealed 0.25-point precision floor. Source: extension.json and PROTOCOL.md.

## Mechanism check

- C5, actual local execution. A compact Best-LR+ with 19 extra columns kept its gain: 1.51 AUC points (1.39 to 1.64) at 1,000 training students and 1.48 (1.34 to 1.61) at 8,000. Source: extension.json, gap_compact_small and gap_compact_large.
- C6, actual local execution. From 8,000 down to 1,000 training students, full Best-LR+ lost 0.85 more AUC points of its gain than the compact variant (95% interval 0.80 to 0.90). Source: extension.json, mechanism_contrast.
- C7, actual local execution. Compact Best-LR+ scored 71.36 AUC at 1,000 training students, 0.80 points above full Best-LR+, and 73.89 at 8,000, 0.05 points below it. Source: extension.json, fits.
- C8, actual local execution. Before the protocol was sealed, compact Best-LR+ had already been seen beating full Best-LR+ by 0.38 points at 2,000 development training students, so H2 is weaker evidence than H1. Source: results/exposure-ledger.md and BASELINE_FIDELITY.md.

## Paper reference and baseline

- C11, released-output replay. Table 5 of the paper reports 72.94 AUC for Best-LR and 74.65 for Best-LR+ on full EdNet KT3, a gap of 1.71 points, from 5-fold cross-validation over 297,915 students; the released per-fold metrics replay those means over 5 of 5 folds. Source: BASELINE_FIDELITY.md, Reported.
- C20, actual local execution. The 8,000-student gap of 1.53 points is 0.18 points smaller than the paper's 1.71, from a different setup: one split instead of 5 folds, 3.4% of a full training fold, and reimplemented features. Source: extension.json and BASELINE_FIDELITY.md.
- C17, actual local execution. On a development slice of 2,000 training and 1,000 test students, Best-LR scored 70.46 AUC and Best-LR+ 71.91, a gap of 1.45 points (1.08 to 1.87); that run used code that differs from the sealed code in four places. Source: results/baseline/dev/dev-baseline.json.

## Limits and checks

- C12, locally frozen. The training sizes of 1,000 and 8,000 students are 0.42% and 3.4% of a full-data training fold of 238,332 students, with one cohort draw and liblinear at C = 1.0, untuned. Source: PROTOCOL.md, Validation scope.
- C13, locally frozen. The intervals cover test-student sampling only, not variation between training draws. Source: PROTOCOL.md, Validation scope.
- C14, separately implemented local validation. A separately implemented local validation passed 100 of 100 checks and rejected 8 of 8 planted corruptions for each run; its interval bounds replay the run's own bootstrap draw, so they are not an independent Monte Carlo check. Source: results/extension-validation.json and results/extension-rerun-validation.json.
- C15, clean rerun. A clean rerun on the same machine and locked environment matched 51 of 51 compared fields with 0 differences and bit-identical predictions; it shows the run is deterministic, not that it survives a fresh environment build. Source: results/rerun.json.
- C16, unrun. The original code has no license, so the features were reimplemented with scikit-learn and were not compared row by row with the released code. Source: PROTOCOL.md and SELECTION.md.
- C18, actual local execution. One run took 2,280.9 seconds, about 38 minutes, on a shared laptop CPU, against about 20 minutes projected. Source: extension.json, seconds_total, and PROTOCOL.md, Costs.

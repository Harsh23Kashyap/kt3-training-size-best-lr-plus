# Protocol: does the Best-LR+ gain on EdNet KT3 depend on training-set size?

## Status at registration

UNRUN; locally frozen. Registered on 2026-12-01, before any student of the evaluation cohort was loaded. The test cohort was raised from 3,000 to 6,000 students before the seal, after the discriminating-power check. The development-slice baseline (BASELINE_FIDELITY.md) had been run and seen, at one training size (2,000 students) only. No estimate of the primary endpoint existed on any data at registration.

## Question

On EdNet KT3, is the AUC gain of Best-LR+ over Best-LR smaller when both models are trained on 1,000 students than when they are trained on 8,000? At full size the gain is 1.71 points (Table 5, arXiv 2109.01753v2). The authors' explanation for the time-window features predicts this shrinkage. If the gain does shrink, is the loss carried by the feature blocks that add many weights?

## Hypothesis

- H1, primary: delta gap = gap(8,000) minus gap(1,000) is above 0. Here gap(N) = AUC(Best-LR+) minus AUC(Best-LR), with both models trained on the same N students and scored on the same test students.
- H2, mechanism check: delta gap (full Best-LR+) minus delta gap (compact Best-LR+) is above 0, meaning the full feature set loses more of its gain than the compact one. In the AUC terms this equals [AUC(full, 8,000) minus AUC(compact, 8,000)] minus [AUC(full, 1,000) minus AUC(compact, 1,000)].
- The mechanism: per-KC window counts (301 KC columns times 5 windows times 2) and the 1,025-column response pattern need many training students under the fixed L2 penalty. The compact additions (19 columns net) do not.

## Data

- EdNet KT3 (Riiid, CC BY-NC 4.0, research use) plus the EdNet contents archive for the answer key and KC tags. Both are pinned by sha256 in FEASIBILITY.md and read from the shared cache.
- A response is the final answer a student gave to a question within one bundle or explanation view, kept once the bundle is submitted or the view is quit. It is correct when user_answer equals the answer key. Students with fewer than 10 responses are excluded, as in the paper.

## Evaluation cohort

- The rule was fixed at registration and is implemented in `src/kt3data.py` and `scripts/runlib.py`. It walks the 297,915 user files in ascending order of sha256 of `ednet-kt3-cohort-v1:<user id>`. Students with fewer than 10 responses are skipped; the rest are eligible and keep their walk order.
- Eligible students 1 to 3,000 form the development slice, which was used before the seal and is never used for evaluation.
- Eligible students 3,001 to 9,000 are the test cohort, 6,000 students.
- Eligible students 9,001 to 17,000 are the training pool of 8,000. The 1,000-student training set is the first 1,000 of the pool, so it is nested inside the 8,000.
- The first draft had 3,000 test students. The discriminating-power check (Analysis plan) showed that 3,000 cannot resolve a tie at the 0.25-point margin, so the cohort was doubled before the seal.
- One fixed cohort, with no redraws.

## Methods

Feature sets, from `src/kt3model.py`. Every feature of a row uses only the student's earlier rows.

- Best-LR, as in the released EdNet KT3 runs, which have no per-student term:
  - question one-hot;
  - KC multi-hot;
  - log(1 + x) of prior attempts and prior correct answers, per KC of the question and in total.
- Best-LR+:
  - question one-hot and KC multi-hot;
  - log(1 + x) window counts of attempts and correct answers at question, KC and total level, with windows of all time, 30 days, 7 days, 1 day and 1 hour;
  - smoothed average correctness, with smoothing 5 and the prior set from the training students;
  - the 10-step response pattern (1,025 columns);
  - R-PFA F (decay 0.9) and R (decay 1.0, 3 ghost attempts) per KC;
  - PPE per KC (b 0.01, m 0.02, c 0.1, x 0.6).
- Compact Best-LR+: Best-LR plus the question-level and total window counts and the smoothed average.

Training: scikit-learn 1.7.2 `LogisticRegression(solver="liblinear", max_iter=5000)` with the default L2 strength C = 1.0, as in the released training script. That is six fits: three feature sets at N = 1,000 and N = 8,000. Each model then predicts every response of the 6,000 test students.

## Control

Best-LR, trained on the same students with the same solver and penalty. It is the paper's own reference model and uses the same question-response logs, so it is the strongest equally informed control for this question. The compact variant also serves as a control for the number of added weights: it shares the window idea but adds 19 columns instead of thousands.

## Primary endpoint

Delta gap (H1), in AUC points, on the 6,000 test students, with AUC pooled over all test responses as in the paper. Numerical target for support: a point estimate of at least 0.25 points with the 95% interval above 0.

## Analysis plan

- Independent unit: the test student. Responses are clustered within students, about 136 per test student on the development slice (136,371 responses from 1,000 students).
- Intervals: every interval comes from a paired student bootstrap. The 6,000 test students are resampled with replacement and all six AUCs are recomputed on the same resample; a student drawn k times gets weight k on each of their rows. There are 1,000 replicates with seed 20261201, and the intervals are 95% percentile intervals.
- Clustering: the training students are one fixed nested draw and are not resampled, so variation between training draws is outside the interval (see Validation scope).
- Minimum detectable effect and sample size: this is the discriminating-power check on the development slice (`results/baseline/dev/dev-baseline.json`, actual local execution).
  - With 2,000 training and 1,000 test students, the gap is 1.45 points, with 95% interval 1.08 to 1.87 and bootstrap SE 0.210 points (500 replicates).
  - Scaling the SE by the square root of the test-cohort ratio gives a gap SE of 0.121 points at 3,000 test students. The SE of delta gap is bounded by the square root of 2 times that, 0.171 points. This bound treats the two gaps as independent, but they share test students and are positively correlated, so the bound is conservative.
  - At 3,000 students the minimum detectable delta gap (80% power, two-sided 0.05, 2.80 SE) is 0.48 points. The 95% half-width would be 0.34 points, wider than the 0.25-point margin, so a tie could not be declared.
  - The precision floor is a half-width of at most 0.25 points, which needs at least 5,411 test students. The protocol uses 6,000, about 10% above the floor to allow for error in the SE estimate.
  - At 6,000 test students the gap SE is 0.086 and the conservative SE of delta gap is 0.121. The minimum detectable delta gap is 0.34 points, and the 95% half-width is 0.24.
- Discordant-pair floor: at each training size, at least 5,000 test responses must get a different call at the 0.5 threshold from Best-LR+ and Best-LR. Below that, the comparison rests on too few disagreeing predictions and is reported as inconclusive.
- Equivalence margin for a tie: 0.25 AUC points either way. That equals the standard deviation of the Best-LR+ minus Best-LR gap across the 5 released full-data folds (per-fold gaps 1.63, 1.60, 1.37, 1.88 and 2.02 points; SD 0.25).
- Method: AUC is pooled over all test responses. Point estimates use scikit-learn `roc_auc_score`. Bootstrap replicates use a weighted rank AUC that equals `roc_auc_score` on the replicated rows, which a unit test checks.
- Decision rule, applied to H1 (delta gap) and to H2 (the mechanism contrast) separately:
  - support: the lower bound is above 0 and the point estimate is at least 0.25;
  - tie: the whole interval lies inside -0.25 to +0.25;
  - reversal: the upper bound is below 0;
  - inconclusive: anything else, or the discordant-pair floor is missed.
- The paper's ordering (Best-LR+ above Best-LR) is checked at both sizes as a secondary fidelity measure. If Best-LR+ does not beat Best-LR at 8,000, the H1 result is reported but flagged.
- Seeds: only the bootstrap draws are random (seed 20261201). The cohort comes from a fixed hash order, and liblinear is deterministic for fixed data.

## Secondary measures

- AUC and ACC of all six fits.
- Gap at each training size, for full and for compact Best-LR+.
- The H2 contrast with its interval.
- Discordant rows at each size.
- Training rows, fit seconds and total seconds.

## Costs

Measured on the development slice (actual local execution, 2026-12-01, shared machine, 268.9 s in total):

- Reading 7,063 user files: 14.4 s.
- Features for 378,057 responses: 49.8 s, about 7,600 responses per second.
- Fits on 241,686 training responses: Best-LR 23.9 s, Best-LR+ 80.3 s, compact 30.5 s.
- 500 bootstrap replicates on 136,371 test responses, using the earlier row-copy bootstrap: 69.9 s.

Projected for one extension run (proposed, not measured):

- About 40,000 files read, about 80 s.
- About 2.7 million feature rows, because the 6,000 test students are built once per training size: about 360 s.
- Fits: about 70 s at 1,000 training students and about 540 s at 8,000, if fit time grows linearly with rows.
- 1,000 weighted bootstrap replicates: under 2 minutes.

That is about 20 minutes per run and 40 minutes with the clean rerun, over the 15-minute target from the selection gate. Peak memory at 8,000 training students is unmeasured. The development run held about 0.86 GB resident during fitting. CPU only, no paid service.

## Rerun tolerance

A clean rerun (`scripts/run_extension.py rerun`) on the same machine and lockfile must reproduce every one of the six AUCs within 0.0001 (0.01 points). It must also reproduce the endpoints and interval bounds within 0.01 points. liblinear is deterministic for fixed data and the bootstrap seed is fixed, so a larger difference means nondeterminism, and the result is reported as not reproduced until the cause is explained.

## Failure handling

- The runner refuses to start unless `results/freeze.json` matches every sealed file, and it refuses to write into an existing `results/extension/<label>/` directory.
- A crash keeps its directory, progress log and receipt. Fixing the cause needs `AMENDMENT-1.md` (what changed, why, and whether any result had been seen), a new seal over the changed files, and a new run label.
- An inconclusive result is reported as inconclusive. The cohort is not enlarged, the margin is not moved, and no feature set is changed after seeing results.

## Validation scope

- The result covers EdNet KT3 only, liblinear with C = 1.0 only, training sizes of 1,000 and 8,000 students (0.42% and 3.4% of a full-data training fold of 238,332), and one cohort draw.
- It does not test the other three datasets, tuned regularization, full-size training, or the deep models.
- The intervals cover test-student sampling only. Variation between training draws is not covered, so a positive H1 shows that the gain depends on size for this draw. It does not give a population estimate of that dependence.
- The features are a reimplementation. Nothing in this package compares them row by row with the released (unlicensed) code.

## Unrun

At registration, all of the following were unrun:

- The extension:
  `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python -B ./scripts/with_receipt.py ./results/receipts/extension-main.json.gz 5400 -- ./environment/.venv/bin/python -B ./scripts/run_extension.py main`
- The clean rerun: the same command with `extension-rerun.json.gz` and `rerun`.
- A row-level comparison of the reimplemented features with the released code on a few development students. It is not planned at quick depth.

# Gap analysis

Paper: Schmucker, Wang, Hu, Mitchell, "Assessing the Performance of Online Students: New Data, New Approaches, Improved Accuracy", JEDM 14(1), 2022; arXiv 2109.01753v2. Page numbers are PDF pages.

## Demonstrated

- Best-LR+ beats Best-LR on 4 of 4 datasets. On EdNet KT3 the AUC is 74.65% against 72.94%, a gap of 1.71 points (Table 5, page 24). The other gaps are +0.91 (ElemMath2021), +1.39 (Eedi) and +2.92 (Junyi15).
- The setting is 5-fold cross-validation split by student, so test students are never seen in training, with students under 10 responses dropped. The model is logistic regression trained with liblinear. The released code uses the default L2 strength C = 1.0 and the paper does not report it. The pattern length n = 10 and the smoothing constant 5 were tuned on ElemMath2021, not on EdNet KT3.
- EdNet KT3 has 297,915 students and 17,954,718 responses (Table 2). A full-data training fold therefore holds about 238,332 students.
- Which feature groups carry the EdNet KT3 gain? The released single-feature runs in the repository answer this (label: released-output replay, mean of 5 of 5 folds, nothing retrained). Each line is the AUC gain over Best-LR:
  - Best-LR plus all window counts (plain counts kept): +1.29 points.
  - Question-level window counts alone: +1.11.
  - KC-level window counts alone: +0.33.
  - The 10-step response pattern: +0.30.
  - R-PFA F and R together: +0.31.
  - Smoothed average correctness: +0.27.
  - PPE: +0.13.
  - Best-LR+ without R-PFA and PPE: +1.55. Full Best-LR+: +1.70 (Table 5 rounds the fold means to 1.71).

## Reproducible here

- Data: EdNet KT3 is public under CC BY-NC 4.0. The 762,774,456-byte archive and the contents archive with the answer key and KC tags are in the shared cache (sha256 in FEASIBILITY.md). Students are read straight from the zip, so no 4.3 GB unpacked copy is made.
- Code: the official repository has no license. It stays in private/ for reading. Best-LR, Best-LR+ and the features were reimplemented in `src/` with scikit-learn, from Eq. 1 to 8 and the released defaults.
- Scale: a full 5-fold run (17.95 million responses, about 16,800 columns, Table 6) does not fit the laptop time box, but a few thousand students do. The deep models (DKT, SAKT, SAINT, SAINT+) and the other three datasets are not reproduced here.

## Weakness

- The paper explains why time-window counts helped here but not for Gervet et al. 2020, who saw no consistent benefit. The authors suggest that the window features add parameters that need larger training sets, and their datasets are about ten times larger (discussion, pages 30 to 32). They never vary the training-set size, so this explanation is untested inside the paper.
- The feature groups differ in how many weights they add. Per-KC window counts add 293 KCs times 5 windows times 2 (attempts and wins), and the response pattern adds 1,025 columns. Question-level and total window counts add 20 and the smoothed average adds 1. The released single-feature runs show that the 10-weight question-level window block alone gives +1.11 of the +1.70 points at full size. Whether the many-weight blocks lose their value with fewer training students is not reported.
- The regularization strength is fixed at C = 1.0 for every dataset and is never tuned or reported. Sample-size effects and regularization are entangled in all reported numbers.

## Prior work

- Gervet, Koedinger, Schneider, Mitchell et al. 2020, "When is deep learning the best approach to knowledge tracing?", JEDM 12(3), 31 to 54, is the closest work met in the reading. It introduced Best-LR, compared methods across datasets of different sizes, and found no consistent benefit from time-window features (as reported in the chosen paper's discussion, pages 30 to 32). I know it only through the chosen paper's text and reference list; I have not read it.
- DAS3H (Choffin et al. 2019) introduced the time-window counts. It is cited in the paper and was not read here.
- No later work was searched (quick depth). Whether anyone has measured the Best-LR+ gain as a function of training-set size on EdNet KT3 is unknown.

## Outcomes

- Useful: the sealed run shows that the Best-LR+ minus Best-LR gap differs between 1,000 and 8,000 training students by more than the equivalence margin, with a 95% interval that excludes 0. That would be evidence for or against the authors' size explanation within this range. A second useful result would be that the compact variant keeps its gain at 1,000 students while full Best-LR+ loses part of it, which points at the many-weight blocks.
- Tie: the gap difference falls inside plus or minus the equivalence margin set in PROTOCOL.md, so the gain does not depend on training size between 1,000 and 8,000 students. That counts against the size explanation in this range.
- Failure: the reimplemented Best-LR+ does not beat Best-LR on the development slice, or the interval is too wide to tell any of the outcomes apart.

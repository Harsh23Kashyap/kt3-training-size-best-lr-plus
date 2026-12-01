# Ideas

## Candidates

1. Training-size test of the authors' explanation. Fit Best-LR and Best-LR+ on nested training sets of 1,000 and 8,000 EdNet KT3 students and score both on the same held-out students. If the window features need large training sets, the gap should be smaller at 1,000. Cost: six logistic regression fits on at most about 0.5 million rows. Chosen.
2. Parameter-count ablation at small size: a compact Best-LR+ that keeps only the additions whose width does not grow with the KC count or the pattern length. Those are question-level and total window counts plus the smoothed average, 19 extra columns net, against 4,355 extra parameters for full Best-LR+ in Table 6 (16,816 minus 12,461). If the size explanation is right, the compact variant should lose less of its gain when training data shrink. Folded into candidate 1 as the mechanism check.
3. Regularization sweep: tune C per training size on held-out training students. If a tuned C closes most of a small-data gap loss, the loss comes from the fixed C = 1.0 rather than from the features. Not chosen: it doubles the fits and answers a different question.
4. Tune the pattern length n on EdNet KT3 instead of ElemMath2021. Not chosen: the released single-feature run gives the pattern only +0.30 points at full size, so the headroom is small.
5. Leave-one-group-out ablation of Best-LR+ at full size. Not chosen: it needs the full 17.95 million responses, beyond the laptop time box.

## Novelty check

Not searched (quick depth). The closest paper met in the reading is Gervet, Koedinger, Schneider, Mitchell et al. 2020, "When is deep learning the best approach to knowledge tracing?", JEDM 12(3), 31 to 54. According to the chosen paper's discussion (pages 30 to 32) it saw no consistent benefit from time-window features on smaller datasets. It compares different datasets, not nested training sets drawn from one dataset, but I have not read it, so that difference is unverified.

## Chosen hypothesis

- Mechanism: the per-KC window counts and the 1,025-column response pattern add thousands of weights. Under the fixed L2 penalty (C = 1.0), those weights are poorly estimated when few students train the model, so their contribution to AUC shrinks. The few-weight additions (question-level and total window counts and the smoothed average) are estimated well even from small training sets.
- Prediction 1, the primary endpoint: the Best-LR+ minus Best-LR AUC gap is larger with 8,000 training students than with 1,000. The quantity is delta gap = gap(8,000) minus gap(1,000).
- Prediction 2, the mechanism check: full Best-LR+ loses more of its gap between 8,000 and 1,000 students than the compact variant does. The contrast is delta gap (full) minus delta gap (compact), which is above 0 under the mechanism.
- Outcomes that can be told apart:
  - Both quantities are positive with 95% intervals above 0: this supports the size explanation and points at the many-weight blocks.
  - Delta gap (full) is positive but the contrast is inside the equivalence margin: the gain depends on size, but parameter count does not explain it.
  - Delta gap (full) is inside the equivalence margin: no size dependence in this range, which counts against the authors' explanation.
  - Delta gap (full) is negative beyond the margin: the gain is larger with less data, which contradicts the explanation.
  - The interval spans both 0 and the margin: inconclusive.

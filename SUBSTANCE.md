# Substance

## What an expert learns

On EdNet KT3 with liblinear at C = 1.0, the Best-LR+ gain over Best-LR falls from 1.53 to 0.71 AUC points when training drops from 8,000 to 1,000 students, while a compact variant with 19 extra columns keeps a gain of 1.51, so the small-data loss comes with the blocks that add many weights and not with the question-level and total window counts.

## Strongest objection

The L2 strength stayed at the scikit-learn default C = 1.0 for all six fits, as in the released training script, and was not tuned at either size. A penalty tuned for 1,000 students could recover much of the full model's lost gain. If it did, this result would describe the untuned default more than the features. A second gap: the intervals cover test students only, and both sizes use one nested training draw, so the run cannot say how much the delta gap moves between training draws.

## Auditor verdict

Accept, not thin. The study tests an explanation the paper offers but never tests (window features need large training sets), with a protocol sealed before the run, Best-LR as the control beside every result, and a primary endpoint whose 95% half-width of 0.07 points sits inside the sealed 0.25-point floor. All 20 claims trace to their evidence files. The result holds for untuned liblinear at C = 1.0 and one training draw per size; H2 is weaker evidence than H1 because its direction was seen on development data before the seal. The public release is blocked on one open decision for Harsh: the two per-response prediction files fail the privacy scan (AUDIT.md).

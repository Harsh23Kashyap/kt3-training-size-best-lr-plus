# Exposure ledger

This file records what data each step looked at before the seal, so readers can check that the evaluation cohort stayed unseen. Student order is the sha256 of `ednet-kt3-cohort-v1:<user id>`, and only students with at least 10 responses count.

| When (2026-12-01) | What was looked at | Students | Outcome seen |
|---|---|---|---|
| Stages 1 to 3 | Released per-fold metrics in the official repository (full data, all feature sets) | none loaded | Full-data AUCs, including the single-feature gains in GAP.md |
| 19:37 | KT3 archive listing and the first user file in archive order (format check) | 1 file (KT3/u533092.csv), not chosen by cohort order | Column names and its first 6 action rows, none of them responses |
| 19:41 | Smoke load: the first 63 files in cohort order (30 eligible, all inside the development training slice) | 30 | Response counts and correct rate only |
| 19:42 to 19:47 | Development baseline, run `dev`: eligible students 1 to 2,000 (train) and 2,001 to 3,000 (test) | 3,000 | AUC at 2,000 training students: Best-LR 70.46, Best-LR+ 71.91, compact 72.30; bootstrap SE of the gap. Compact above full Best-LR+ at this single size bears on H2, and it was seen before the seal |
| 19:49 to 19:55 | Development baseline repeat, run `dev-final`, with the sealed code | none | Queued for a heavy slot and stopped before it started; nothing was loaded |
| 20:24 to 21:03 (after the seal) | Sealed extension, run `main`: development slice walked again to reach the cohort, then the evaluation cohort | 17,000 (3,000 development, 6,000 test, 8,000 training) | Every endpoint of PROTOCOL.md. From here on the evaluation cohort counts as seen |

The evaluation cohort is eligible students 3,001 to 9,000 (test, 6,000) and 9,001 to 17,000 (training pool, 8,000). It was not loaded before the seal. No step computed the training-size contrast (the primary endpoint) on any data before the seal, because the development runs used a single training size.

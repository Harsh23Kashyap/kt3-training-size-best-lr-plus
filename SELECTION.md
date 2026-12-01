# Paper selection

Checked 2026-12-01. Quick depth: at most 2 candidates, first one that passes the gate wins. Candidate 1 came from the intake list; candidate 2 is the student-modeling paper the professor lists under current research on his homepage (https://www.cs.cmu.edu/~tom/).

## Gate used

A candidate passes only if all six hold: authorship verified from the paper itself; open access; code available with a license read from its LICENSE file (no license means private use only and a reimplementation); public data with a license; the primary experiment runs on a CPU-only Apple laptop with free pip or npm tools in about 15 minutes per run (30 minutes with its clean rerun), with no paid API and no local LLM generation of hundreds of completions; and a reduced scale at which the reported effect should still show.

## Candidate 1: Automated Generation and Tagging of Knowledge Components from Multiple-Choice Questions

- Venue and year: Learning @ Scale 2024 (L@S '24), DOI 10.1145/3657604.3662030
- Authors: Steven Moore, Robin Schmucker, Tom Mitchell, John Stamper, all listed as Carnegie Mellon University in the PDF author block. Mitchell is author 3 of 4.
- Open access: https://arxiv.org/abs/2405.20526 (v1, 30 May 2024, CC BY 4.0), 12 pages
- Code: https://github.com/StevenJamesMoore/LearningAtScale24 (HEAD c0d8f8332930bbb54d64f5ded55b19e2957a38c9), LICENSE file is CC0 1.0 Universal
- Data: 80 Chemistry and 80 E-Learning multiple-choice questions from PSLC DataShop datasets 4640 and 5843; the paper says the datasets and code are "available for inspection". The DataShop pages and data terms were not opened.
- Gate result: fails.
  - Authorship: pass.
  - Access: pass.
  - Artifact: pass (CC0).
  - Data: not verified.
  - Compute fit: fail. KC generation and the ontology induction both call the paid gpt-4-0125-preview API (Table 1 reports USD 8.00, 8.00, 3.34 and 2.83 for the four runs). A free local model would mean generating hundreds of completions on the CPU: 160 questions per strategy, and the simulated-expert strategy uses three prompts.
  - Scale: fail. The headline numbers (56% Chemistry and 35% E-Learning direct KC matches) belong to GPT-4. A small local model would test a different model. The preference result also needs three domain experts per subject (the Chemistry raters came through Prolific).
- Substance scores: scientific value 18/30, centrality 15/25 (third author), headroom 12/20, scale invariance 3/15, application and fit 6/10. Total 54/100. These are moot because the gate fails.

## Candidate 2: Assessing the Performance of Online Students: New Data, New Approaches, Improved Accuracy

- Venue and year: Journal of Educational Data Mining 14(1), 1 to 45, 2022 (citation from the code README); preprint arXiv 2109.01753
- Authors: Robin Schmucker, Jingbo Wang, Shijia Hu, Tom M. Mitchell, all listed as Carnegie Mellon University in the arXiv v2 author block. Mitchell is the last (senior) author. The homepage lists the paper under "Tracing the knowledge state of students".
- Open access: https://arxiv.org/abs/2109.01753 (v2, 8 Feb 2022, arXiv non-exclusive distribution license), 44 pages
- Code: https://github.com/rschmucker/Large-Scale-Knowledge-Tracing at commit c86b338764b4316df55ccd26afe5b11b2f0b8e7e (2025-11-03). There is no LICENSE file: raw LICENSE, LICENSE.md, LICENSE.txt, LICENSE.rst and COPYING all return 404, and a shallow clone has 0 files matching "licen" at depth 2. The code stays in private/ for reading only. The mechanism (scikit-learn logistic regression over count, pattern and one-hot features) gets reimplemented with pip packages. The repo also ships per-fold result files for EdNet KT3.
- Data: EdNet KT3 from Riiid. The EdNet README (github.com/riiid/ednet, HEAD 27db572eeaf4455a1f6c029ba27e34f78bb49d73) says "publicly released under Creative Commons Attribution-NonCommercial 4.0 International license ... for research purposes". Download is public with no login: bit.ly/ednet-kt3 resolves to Google Drive file 1TVyGIWU1Mn3UCjjeD6bcZ57YspByUV7-. Sizes are 762.8 MB zipped and 4.3 GB unzipped, so the file goes to the shared cache and a student subsample is read straight from the zip. The paper's other three datasets were not checked for this package: Eedi's license was not verified, Junyi15 needs a DataShop login, and ElemMath2021 was not checked.
- Gate result: passes, with one condition and one risk.
  - Authorship: pass.
  - Access: pass.
  - Artifact: pass with condition (no license, so the code is reimplemented and the original stays private).
  - Data: pass for EdNet KT3 (download unrun).
  - Compute fit: pass by estimate, proposed and unrun. The run is two logistic regression feature sets (Best-LR and Best-LR+) with 5-fold student-level cross-validation on a 10,000-student subsample, about 600,000 responses at the dataset mean of 60.3 responses per student (17,954,718 / 297,915). The estimate is 5 to 15 minutes per run on the laptop CPU, which the scale check must measure.
  - Scale: pass with risk. The effect is a Best-LR+ minus Best-LR AUC gap of 1.71 points on full EdNet KT3 (74.65 vs 72.94, Table 5). The released per-fold test AUCs spread by 0.34 points for Best-LR (0.7283 to 0.7317) and 0.33 points for Best-LR+ (0.7452 to 0.7485). The paper suggests time-window count features need large training sets, so a subsample of 10,000 of 297,915 students (3.4%) may shrink the gap. The scale check runs first.
- Substance scores: scientific value 22/30, centrality 22/25 (senior author, listed current research), headroom 14/20 (it is untested whether the Best-LR+ gain holds at smaller training sizes and which feature group carries it on EdNet KT3), scale invariance 9/15 (the gap is about 5 times the fold spread at full size, but it is untested at subsample size), application and fit 8/10 (CPU only, scikit-learn, public data). Total 75/100.

## Chosen paper

Chosen paper: Assessing the Performance of Online Students: New Data, New Approaches, Improved Accuracy (Schmucker, Wang, Hu, Mitchell; JEDM 2022; arXiv 2109.01753v2).

Why it won: it is the first of the 2 candidates to pass the gate. Candidate 1 needs a paid GPT-4 API and human raters. Candidate 2 needs only scikit-learn and the public EdNet KT3 data under CC BY-NC 4.0. Its primary result (Best-LR+ beats Best-LR on EdNet KT3, Table 5) can be reproduced at reduced scale on a CPU. The released per-fold outputs replay the Table 5 AUCs exactly (mean 0.7294 and 0.7465 over 5 folds, label: released-output replay). Its weak points are that the code has no license and that the gap may shrink at subsample scale.

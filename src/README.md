# src

The reimplemented models. Sealed in `results/freeze.json`; do not edit.

- `kt3data.py`: reads the question table and EdNet KT3 students straight from the zips, orders students by hash and fills the development, test and training slices.
- `kt3model.py`: builds the Best-LR, Best-LR+ and compact feature blocks, fits the logistic regressions (liblinear, C = 1.0), and computes weighted AUC and the paired student bootstrap.

Run through `scripts/run_extension.py`; tests are in `tests/`.

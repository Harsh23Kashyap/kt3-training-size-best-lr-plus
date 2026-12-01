# tests

13 unit tests, sealed in `results/freeze.json`: answer extraction, hash order, label leakage, window counts, response pattern, R-PFA and smoothed average, design widths, refusal to overwrite, refusal to run without an intact seal, weighted AUC against scikit-learn, the seeded paired bootstrap, and the endpoint arithmetic.

Run from the package folder: `environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests`.

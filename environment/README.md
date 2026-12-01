# Environment setup on a fresh machine

CPU only. Needs about 0.8 GB of disk for the two data archives, plus the Python environment. No Docker, no account, no paid service.

1. Install uv (this package used uv 0.11.31 from Homebrew: `brew install uv`).
2. Create the pinned environment from the lockfile:

   ```
   cd environment
   uv sync --python 3.12 --frozen
   ```

   `pyproject.toml` pins numpy 2.3.5, pandas 2.3.3, scipy 1.16.3, scikit-learn 1.7.2 and pytest 8.4.2. `uv.lock` pins every transitive package, and uv installs CPython 3.12 if it is missing.
3. Download the EdNet data (CC BY-NC 4.0, research use, from https://github.com/riiid/ednet) into the shared cache, then check the hashes:

   ```
   mkdir -p ../../../cache/datasets/ednet
   curl -L --fail "https://drive.usercontent.google.com/download?id=1TVyGIWU1Mn3UCjjeD6bcZ57YspByUV7-&export=download&confirm=t" -o ../../../cache/datasets/ednet/EdNet-KT3.zip
   curl -L --fail "https://drive.usercontent.google.com/download?id=117aYJAWG3GU48suS66NPaB82HwFj6xWS&export=download&confirm=t" -o ../../../cache/datasets/ednet/EdNet-Contents.zip
   shasum -a 256 ../../../cache/datasets/ednet/*.zip
   ```

   Expected values:
   - EdNet-KT3.zip: `cc7823d9a5a0570c81b2c279178547b27ca5c628209f37648f0707484f8efa78` (762,774,456 bytes, 297,915 files named `KT3/u<id>.csv`).
   - EdNet-Contents.zip: `aa910a0436d9dbac0ba232f55e27b37ad8d39da285fcf15f1c1eb5d064be98e7` (173,976 bytes).

   Set `KT3_CACHE` to a different directory if the archives live elsewhere. The code reads students straight from the zip, so nothing needs unpacking.
4. Run the tests from the package root: `environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests`.
5. Run the development baseline, then the sealed extension. The runner refuses to start unless `results/freeze.json` matches the files it covers, and it refuses to overwrite an existing results directory:

   ```
   environment/.venv/bin/python -B scripts/with_receipt.py results/receipts/baseline-dev.json.gz 3600 -- environment/.venv/bin/python -B scripts/run_baseline.py
   environment/.venv/bin/python -B scripts/with_receipt.py results/receipts/extension-main.json.gz 5400 -- environment/.venv/bin/python -B scripts/run_extension.py main
   ```

   On the original laptop every heavy command ran inside `cd toolkit && python3 -m prt heavy -- <command>`.

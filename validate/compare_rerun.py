"""Compare a clean rerun of the sealed extension with the first run, by the PROTOCOL.md Rerun tolerance rules.

Usage: environment/.venv/bin/python -B validate/compare_rerun.py [base_label] [rerun_label] [--dry-run]
Writes results/rerun.json (refuses to overwrite). --dry-run prints the record and writes nothing.
"""
import gzip
import hashlib
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUC_TOL = 1e-4
POINTS_TOL = 0.01
EXACT = ("files_read", "students", "test_rows", "discordant_rows", "bootstrap")
FIT_EXACT = ("train_students", "train_rows", "training_correct_rate")
EXCLUDED = ["seconds_total", "seconds_bootstrap", "fits.*.seconds", "label"]
# the rerun was launched with this bytecode prefix, a directory that did not exist: no cached .pyc could be read
# for any module, and with -B none could be written there
PYCACHE_PREFIX = os.path.join(PKG, "private", "rerun-empty-pycache")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load(label):
    d = os.path.join(PKG, "results", "extension", label)
    rec = json.load(open(os.path.join(d, "extension.json")))
    with np.load(os.path.join(d, "test-predictions.npz"), allow_pickle=False) as z:
        arrays = {k: z[k] for k in z.files}
    return rec, arrays


def compare(base, rerun):
    (a, za), (b, zb) = load(base), load(rerun)
    diffs, compared, info = [], [], {}
    for key in EXACT:
        compared.append(key)
        if a.get(key) != b.get(key):
            diffs.append({"field": key, "first": a.get(key), "rerun": b.get(key), "rule": "exact"})
    for fit in a["fits"]:
        for key in FIT_EXACT:
            compared.append(f"fits.{fit}.{key}")
            if a["fits"][fit].get(key) != b.get("fits", {}).get(fit, {}).get(key):
                diffs.append({"field": f"fits.{fit}.{key}", "first": a["fits"][fit].get(key),
                              "rerun": b.get("fits", {}).get(fit, {}).get(key), "rule": "exact"})
        for key, tol in (("auc", AUC_TOL), ("acc", AUC_TOL)):
            compared.append(f"fits.{fit}.{key}")
            x, y = a["fits"][fit][key], b.get("fits", {}).get(fit, {}).get(key, float("nan"))
            if not abs(x - y) <= tol:
                diffs.append({"field": f"fits.{fit}.{key}", "first": x, "rerun": y, "rule": f"within {tol}"})
    for k, v in a["endpoints_points"].items():
        compared.append(f"endpoints_points.{k}")
        w = b.get("endpoints_points", {}).get(k, float("nan"))
        if not abs(v - w) <= POINTS_TOL:
            diffs.append({"field": f"endpoints_points.{k}", "first": v, "rerun": w, "rule": f"within {POINTS_TOL} points"})
    for k, (lo, hi) in a["ci95_points"].items():
        compared.append(f"ci95_points.{k}")
        lo2, hi2 = b.get("ci95_points", {}).get(k, (float("nan"), float("nan")))
        if not (abs(lo - lo2) <= POINTS_TOL and abs(hi - hi2) <= POINTS_TOL):
            diffs.append({"field": f"ci95_points.{k}", "first": [lo, hi], "rerun": [lo2, hi2],
                          "rule": f"within {POINTS_TOL} points"})
    for k in ("y", "groups"):
        compared.append(f"test-predictions.npz:{k}")
        if k not in zb or za[k].shape != zb[k].shape or not np.array_equal(za[k], zb[k]):
            diffs.append({"field": f"test-predictions.npz:{k}", "rule": "exact"})
    info["prediction_max_abs_difference"] = {
        k: (float(np.max(np.abs(za[k] - zb[k]))) if k in zb and za[k].shape == zb[k].shape else None)
        for k in za if k not in ("y", "groups")}
    dec = {lab: os.path.join(PKG, "results", f"extension-decision-{lab}.json") for lab in (base, rerun)}
    if all(os.path.exists(p) for p in dec.values()):
        da, db = (json.load(open(dec[lab])) for lab in (base, rerun))
        for test in da["tests"]:
            compared.append(f"extension-decision.tests.{test}.verdict")
            va, vb = da["tests"][test]["verdict"], db.get("tests", {}).get(test, {}).get("verdict")
            if va != vb:
                diffs.append({"field": f"extension-decision.tests.{test}.verdict", "first": va, "rerun": vb, "rule": "exact"})
        info["verdicts"] = {test: db["tests"][test]["verdict"] for test in db.get("tests", {})}
    return diffs, compared, info


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    base, rerun = (args + ["main", "rerun"][len(args):])[:2]
    receipt = json.load(gzip.open(os.path.join(PKG, "results", "receipts", f"extension-{rerun}.json.gz")))
    freeze = json.load(open(os.path.join(PKG, "results", "freeze.json")))["files"]
    diffs, compared, info = compare(base, rerun)
    seal_ok = all(freeze.get(os.path.relpath(p, PKG)) == h for p, h in receipt.get("input_sha256", {}).items())
    if receipt.get("returncode") != 0 or not seal_ok:
        diffs.append({"field": "receipt", "returncode": receipt.get("returncode"), "inputs_match_seal": seal_ok})
    validation = os.path.join(PKG, "results", f"extension-{rerun}-validation.json")
    if os.path.exists(validation):
        v = json.load(open(validation))
        info["rerun_validation"] = {"file": os.path.relpath(validation, PKG), "passed": v.get("passed"),
                                    "checks_ok": f"{sum(c['ok'] for c in v['checks'])} of {len(v['checks'])}",
                                    "corruptions_rejected": f"{sum(t['rejected'] for t in v['corruption_tests'])} of "
                                                            f"{len(v['corruption_tests'])}"}
    record = {
        "label": "clean rerun",
        "environment": ("same locked environment/.venv (uv.lock sha256 " + freeze["environment/uv.lock"][:16]
                        + "), no new environment build; PYTHONPYCACHEPREFIX set to a directory that did not exist, so no "
                        "cached bytecode was read for any module; python -B plus PYTHONDONTWRITEBYTECODE=1 and "
                        "PYTHONNOUSERSITE=1 (set by scripts/with_receipt.py, which also strips credential variables), so "
                        "none was written; the runner keeps no result cache, the dataset zips are read-only inputs"),
        "environment_checks": {"bytecode_prefix_still_absent_after_run": not os.path.exists(PYCACHE_PREFIX)},
        "commands": [
            "cd ../../toolkit && python3 -m prt heavy -- /usr/bin/env "
            f"PYTHONPYCACHEPREFIX={PYCACHE_PREFIX} " + " ".join(receipt["cmd"][:2])
            + f" {PKG}/scripts/with_receipt.py {PKG}/results/receipts/extension-{rerun}.json.gz 5400 -- " + " ".join(receipt["cmd"]),
            f"cd {PKG} && environment/.venv/bin/python -B scripts/decide_extension.py {rerun}",
            "cd ../../toolkit && python3 -m prt heavy -- "
            f"{PKG}/environment/.venv/bin/python -B {PKG}/validate/validate_extension.py {rerun}",
            f"cd {PKG} && environment/.venv/bin/python -B validate/compare_rerun.py {base} {rerun}",
        ],
        "first_run": f"results/extension/{base}/",
        "rerun_dir": f"results/extension/{rerun}/",
        "rerun_receipt": {"returncode": receipt.get("returncode"), "seconds": receipt.get("seconds"),
                          "inputs_match_seal": seal_ok},
        "inputs": {f"results/extension/{lab}/{f}": sha256_file(os.path.join(PKG, "results", "extension", lab, f))
                   for lab in (base, rerun) for f in ("extension.json", "test-predictions.npz")},
        "compared": compared,
        "excluded_fields": EXCLUDED,
        "tolerances": {"fits.*.auc and fits.*.acc": AUC_TOL, "endpoints_points and ci95_points (points)": POINTS_TOL,
                       "counts, cohort arrays, bootstrap settings": "exact"},
        "matched": not diffs,
        "differences": diffs,
        "information": info,
    }
    if "--dry-run" in sys.argv:
        print(json.dumps(record, indent=1))
        return 0
    with open(os.path.join(PKG, "results", "rerun.json"), "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"matched": record["matched"], "differences": len(diffs)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

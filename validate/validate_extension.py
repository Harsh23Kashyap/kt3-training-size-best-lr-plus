"""Independent validator for one sealed extension run.

Built from the raw outputs, the constants in PROTOCOL.md and the AUC definition the paper uses
(ROC AUC pooled over all test responses). It imports nothing from src/ or scripts/.

Usage: environment/.venv/bin/python -B validate/validate_extension.py [label]
Writes results/extension-validation.json for label main, results/extension-<label>-validation.json otherwise,
and refuses to overwrite an existing file.
"""
import gzip
import hashlib
import json
import os
import re
import sys
import time
import zipfile

import numpy as np
from scipy.stats import norm, rankdata
from sklearn.metrics import roc_auc_score

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
CACHE_DIR = os.path.join(ROOT, "cache", "datasets", "ednet")

# PROTOCOL.md, sections Evaluation cohort, Analysis plan and Rerun tolerance.
DEV_STUDENTS = 3000
TEST_STUDENTS = 6000
TRAIN_SIZES = (1000, 8000)
MIN_RESPONSES = 10
REPLICATES = 1000
SEED = 20261201
MARGIN = 0.25
DISCORDANT_FLOOR = 5000
THRESHOLD = 0.5
COHORT_SALT = "ednet-kt3-cohort-v1:"
MODELS = ("best_lr", "best_lr_plus", "compact_plus")
FIT_KEYS = [f"{m}@{n}" for n in TRAIN_SIZES for m in MODELS]
ENDPOINTS = ("delta_gap_full", "mechanism_contrast", "gap_full_small", "gap_full_large",
             "gap_compact_small", "gap_compact_large")
EXACT_TOL = 1e-9
# The bootstrap here is an independent draw (same seed, own resampling code), so its bounds can only agree
# with the reported ones up to Monte Carlo error. The script reports that error next to each bound.
CI_TOL_POINTS = 0.05
USER_FILE = re.compile(r"(^|/)u(\d+)\.csv$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rank_auc(y, p):
    r = rankdata(p)
    pos = y == 1
    n_pos = int(pos.sum())
    n_neg = len(y) - n_pos
    return float((r[pos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def score_groups(p):
    uniq, inv = np.unique(p, return_inverse=True)
    return inv, len(uniq)


def weighted_auc(inv, n_groups, wy, wn):
    pos = np.bincount(inv, weights=wy, minlength=n_groups)
    neg = np.bincount(inv, weights=wn, minlength=n_groups)
    below = np.cumsum(neg) - neg
    return float((pos @ below + 0.5 * (pos @ neg)) / (pos.sum() * neg.sum()))


def endpoints_points(a):
    gap = {n: {m: 100 * (np.asarray(a[f"{m}@{n}"]) - np.asarray(a[f"best_lr@{n}"])) for m in MODELS[1:]}
           for n in TRAIN_SIZES}
    small, large = TRAIN_SIZES
    e = {"gap_full_small": gap[small]["best_lr_plus"], "gap_full_large": gap[large]["best_lr_plus"],
         "gap_compact_small": gap[small]["compact_plus"], "gap_compact_large": gap[large]["compact_plus"]}
    e["delta_gap_full"] = e["gap_full_large"] - e["gap_full_small"]
    e["mechanism_contrast"] = e["delta_gap_full"] - (e["gap_compact_large"] - e["gap_compact_small"])
    return e


def verdict(point, lo, hi, floor_met):
    if not floor_met:
        return "inconclusive"
    if lo > 0 and point >= MARGIN:
        return "support"
    if lo >= -MARGIN and hi <= MARGIN:
        return "tie"
    if hi < 0:
        return "reversal"
    return "inconclusive"


def walk_order(zip_path):
    """Return {user id: walk position} for both readings of `<user id>` in the cohort rule, plus the file count."""
    with zipfile.ZipFile(zip_path) as z:
        ids = [m.group(2) for m in (USER_FILE.search(n) for n in z.namelist()) if m]
    orders = {}
    for label, key in (("u-prefixed", lambda i: "u" + i), ("numeric", lambda i: i)):
        ranked = sorted(ids, key=lambda i: hashlib.sha256((COHORT_SALT + key(i)).encode()).hexdigest())
        orders[label] = {int(i): pos for pos, i in enumerate(ranked)}
    return orders, len(ids), ids


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": detail})

    def failed(self):
        return [c["name"] for c in self.items if not c["ok"]]


def deterministic_checks(npz, ext, dec, ctx):
    """Every check that does not need the bootstrap. Returns (Checks, recomputed values)."""
    c = Checks()
    rec = {}
    y, groups = npz["y"], npz["groups"]
    n = len(y)
    c.add("npz has labels, groups and the six fit keys",
          set(FIT_KEYS) <= set(npz) and "y" in npz and "groups" in npz, f"keys {sorted(npz)}")
    c.add("arrays have one length", all(len(npz[k]) == n for k in FIT_KEYS) and len(groups) == n, f"{n} rows")
    c.add("labels are 0 or 1", bool(np.isin(y, (0, 1)).all()), f"{int(y.sum())} correct of {n}")
    finite = all(np.isfinite(npz[k]).all() and (npz[k] >= 0).all() and (npz[k] <= 1).all() for k in FIT_KEYS)
    c.add("predictions are probabilities", finite)

    students, per_student = np.unique(groups, return_counts=True)
    rec["test_rows"] = int(n)
    rec["test_students"] = int(len(students))
    c.add("test rows match extension.json", n == ext.get("test_rows"), f"{n} recomputed, {ext.get('test_rows')} reported")
    c.add("test students match PROTOCOL.md and extension.json",
          len(students) == TEST_STUDENTS == ext.get("students", {}).get("eval_test"),
          f"{len(students)} recomputed, {TEST_STUDENTS} in PROTOCOL.md, {ext.get('students', {}).get('eval_test')} reported")
    c.add("every test student has at least 10 responses", per_student.min() >= MIN_RESPONSES,
          f"fewest {int(per_student.min())}, most {int(per_student.max())}")

    auc, acc = {}, {}
    for k in FIT_KEYS:
        p = npz[k]
        auc[k] = float(roc_auc_score(y, p))
        second = rank_auc(y, p)
        reported = ext.get("fits", {}).get(k, {})
        c.add(f"AUC {k} recomputed", abs(auc[k] - reported.get("auc", np.nan)) <= EXACT_TOL,
              f"{auc[k]:.12f} recomputed, {reported.get('auc')} reported")
        c.add(f"AUC {k} agrees with a midrank implementation", abs(auc[k] - second) <= EXACT_TOL, f"{second:.12f}")
        acc_ge = float(np.mean((p >= THRESHOLD) == (y == 1)))
        acc_gt = float(np.mean((p > THRESHOLD) == (y == 1)))
        acc[k] = acc_ge
        c.add(f"ACC {k} recomputed at 0.5",
              min(abs(acc_ge - reported.get("acc", np.nan)), abs(acc_gt - reported.get("acc", np.nan))) <= EXACT_TOL,
              f"{acc_ge:.12f} (p >= 0.5), {acc_gt:.12f} (p > 0.5), {reported.get('acc')} reported")
        c.add(f"{k} train_students equals the size in its key", reported.get("train_students") == int(k.split("@")[1]))
    rec["auc"] = auc
    rec["acc"] = acc

    for size in TRAIN_SIZES:
        rows = {ext.get("fits", {}).get(f"{m}@{size}", {}).get("train_rows") for m in MODELS}
        c.add(f"the three fits at {size} share one training set", len(rows) == 1, f"train_rows {sorted(map(str, rows))}")
    small, large = (ext.get("fits", {}).get(f"best_lr@{s}", {}).get("train_rows") or 0 for s in TRAIN_SIZES)
    c.add("training rows grow with the nested training set", 0 < small < large, f"{small} at 1,000, {large} at 8,000")
    c.add("training pool size matches PROTOCOL.md", ext.get("students", {}).get("eval_train") == max(TRAIN_SIZES))

    disc = {}
    for size in TRAIN_SIZES:
        a = npz[f"best_lr_plus@{size}"] >= THRESHOLD
        b = npz[f"best_lr@{size}"] >= THRESHOLD
        disc[str(size)] = int((a != b).sum())
        c.add(f"discordant rows at {size} recomputed", disc[str(size)] == ext.get("discordant_rows", {}).get(str(size)),
              f"{disc[str(size)]} recomputed, {ext.get('discordant_rows', {}).get(str(size))} reported")
    rec["discordant_rows"] = disc
    floor_met = min(disc.values()) >= DISCORDANT_FLOOR

    ep = {k: float(v) for k, v in endpoints_points(auc).items()}
    rec["endpoints_points"] = ep
    for k in ENDPOINTS:
        r = ext.get("endpoints_points", {}).get(k, np.nan)
        c.add(f"endpoint {k} recomputed from the predictions", abs(ep[k] - r) <= 100 * EXACT_TOL,
              f"{ep[k]:.10f} recomputed, {r} reported")
    rep_auc = {k: ext.get("fits", {}).get(k, {}).get("auc", np.nan) for k in FIT_KEYS}
    from_reported = endpoints_points(rep_auc)
    direct = 100 * ((rep_auc["best_lr_plus@8000"] - rep_auc["compact_plus@8000"])
                    - (rep_auc["best_lr_plus@1000"] - rep_auc["compact_plus@1000"]))
    c.add("identity: mechanism contrast equals the AUC form in PROTOCOL.md H2",
          abs(direct - ext.get("endpoints_points", {}).get("mechanism_contrast", np.nan)) <= 100 * EXACT_TOL,
          f"{direct:.10f} from reported AUCs")
    c.add("identity: delta gap equals gap(8,000) minus gap(1,000) in the reported record",
          abs(float(from_reported["delta_gap_full"]) - ext.get("endpoints_points", {}).get("delta_gap_full", np.nan))
          <= 100 * EXACT_TOL)
    for k in ENDPOINTS:
        lo, hi = ext.get("ci95_points", {}).get(k, (np.nan, np.nan))
        c.add(f"reported interval for {k} contains its point", lo <= ext["endpoints_points"].get(k, np.nan) <= hi,
              f"[{lo}, {hi}]")

    for h, key in (("H1", "delta_gap_full"), ("H2", "mechanism_contrast")):
        t = dec.get("tests", {}).get(h, {})
        lo, hi = ext.get("ci95_points", {}).get(key, (np.nan, np.nan))
        v = verdict(ep[key], lo, hi, floor_met)
        rec[f"{h}_verdict"] = v
        c.add(f"{h} verdict follows the PROTOCOL.md rule", v == t.get("verdict"), f"{v} recomputed, {t.get('verdict')} recorded")
        c.add(f"{h} decision record copies the run record", t.get("point_points") == ext["endpoints_points"].get(key)
              and list(t.get("ci95_points", [])) == list(ext.get("ci95_points", {}).get(key, [])))
    c.add("discordant floor flag", dec.get("discordant_floor_met") == floor_met, f"{floor_met} recomputed")
    for size in TRAIN_SIZES:
        order = auc[f"best_lr_plus@{size}"] > auc[f"best_lr@{size}"]
        c.add(f"paper ordering at {size}", dec.get("paper_ordering_best_lr_plus_above_best_lr", {}).get(str(size)) == order,
              f"Best-LR+ above Best-LR: {order}")
    c.add("decision AUC points equal 100 x run AUC", all(
        abs(dec.get("auc_points", {}).get(k, np.nan) - 100 * rep_auc[k]) <= 100 * EXACT_TOL for k in FIT_KEYS))

    orders, n_files = ctx["orders"], ctx["n_user_files"]
    files_read = ext.get("files_read", -1)
    matches = []
    for label, order in orders.items():
        pos = np.array([order.get(int(u), -1) for u in students])
        if (pos >= 0).all() and pos.max() < files_read:
            matches.append((label, pos))
    c.add("test students sit inside the walked prefix of the hash order", len(matches) == 1,
          f"readings that fit: {[m[0] for m in matches]}; {files_read} of {n_files} files walked")
    if len(matches) == 1:
        label, pos = matches[0]
        rec["cohort_key_reading"] = label
        first, last = int(pos.min()), int(pos.max())
        rec["test_walk_positions"] = [first, last]
        c.add("at least 3,000 files precede the first test student (development slice)", first >= DEV_STUDENTS,
              f"first test student at walk position {first}")
        c.add("the prefix up to the last test student holds 9,000 or more files", last + 1 >= DEV_STUDENTS + TEST_STUDENTS,
              f"last test student at walk position {last}")
        c.add("at least 8,000 walked files follow the test cohort (training pool)",
              files_read - (last + 1) >= max(TRAIN_SIZES), f"{files_read - (last + 1)} files after it")
    c.add("KT3 zip holds the pinned number of user files", n_files == 297915, f"{n_files}")

    for name, ok, detail in ctx["static"]:
        c.add(name, ok, detail)
    c.add("receipt stdout is the run record", ctx["receipt_stdout"] == ext, "parsed stdout compared with extension.json")
    return c, rec


def static_checks(label, ext_path):
    """Hash and provenance checks that corruptions of the run outputs cannot change."""
    out = []
    freeze = json.load(open(os.path.join(PKG, "results/freeze.json")))
    for rel, digest in freeze["files"].items():
        now = sha256_file(os.path.join(PKG, rel))
        out.append((f"sealed file unchanged: {rel}", now == digest, now[:16]))
    receipt = json.load(gzip.open(os.path.join(PKG, f"results/receipts/extension-{label}.json.gz")))
    out.append(("receipt exit code 0, no timeout, empty stderr",
                receipt.get("returncode") == 0 and receipt.get("timed_out") is False and receipt.get("stderr") == "",
                f"{receipt.get('seconds')} s"))
    out.append(("receipt command runs the sealed runner with this label",
                receipt.get("cmd", [])[-2:] == [os.path.join(PKG, "scripts/run_extension.py"), label], " ".join(receipt.get("cmd", [])[-2:])))
    for path, digest in receipt.get("input_sha256", {}).items():
        rel = os.path.relpath(path, PKG)
        out.append((f"receipt input hash equals the seal: {rel}", freeze["files"].get(rel) == digest, digest[:16]))
    feas = open(os.path.join(PKG, "FEASIBILITY.md"), encoding="utf-8").read()
    for name in ("EdNet-KT3.zip", "EdNet-Contents.zip"):
        pin = re.search(rf"^\|\s*{re.escape(name)}\s*\|.*\|\s*([0-9a-f]{{64}})\s*\|\s*$", feas, re.M)
        now = sha256_file(os.path.join(CACHE_DIR, name))
        out.append((f"{name} matches its FEASIBILITY.md pin", bool(pin) and pin.group(1) == now, now[:16]))
    try:
        stdout = json.loads(receipt.get("stdout", ""))
    except json.JSONDecodeError:
        stdout = None
    return out, stdout


def bootstrap(y, groups, preds):
    students, sidx = np.unique(groups, return_inverse=True)
    n_students = len(students)
    prepared = {k: score_groups(v) for k, v in preds.items()}
    yf = y.astype(np.float64)
    ones = np.ones_like(yf)
    unit = {k: weighted_auc(inv, g, yf, ones - yf) for k, (inv, g) in prepared.items()}
    rng = np.random.default_rng(SEED)
    reps = {k: np.empty(REPLICATES) for k in preds}
    for r in range(REPLICATES):
        w = np.bincount(rng.integers(0, n_students, n_students), minlength=n_students).astype(np.float64)[sidx]
        wy = w * yf
        wn = w - wy
        for k, (inv, g) in prepared.items():
            reps[k][r] = weighted_auc(inv, g, wy, wn)
    return reps, unit


def monte_carlo_se(values, q):
    sd = float(np.std(values, ddof=1))
    z = abs(float(norm.ppf(q)))
    density = np.exp(-z * z / 2) / np.sqrt(2 * np.pi) / sd
    return float(np.sqrt(q * (1 - q) / len(values)) / density)


def corruptions(npz, ext, dec, ctx):
    rng = np.random.default_rng(7)
    tests = []

    def run(name, n2=None, e2=None, d2=None):
        c, _ = deterministic_checks(n2 or npz, e2 or ext, d2 or dec, ctx)
        failed = c.failed()
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:6]})

    n2 = dict(npz)
    n2["best_lr_plus@8000"] = rng.permutation(npz["best_lr_plus@8000"])
    run("reorder: shuffle the best_lr_plus@8000 predictions against the labels", n2=n2)

    n2 = dict(npz)
    n2["y"] = np.roll(npz["y"], 1)
    run("reorder: shift the labels by one row", n2=n2)

    e2 = json.loads(json.dumps(ext))
    e2["fits"]["best_lr_plus@8000"]["auc"] += 0.0001
    run("score change: reported best_lr_plus@8000 AUC raised by 0.0001", e2=e2)

    n2 = dict(npz)
    p = npz["best_lr@1000"].copy()
    one = npz["groups"] == npz["groups"][0]
    p[one] = 1 - p[one]
    n2["best_lr@1000"] = p
    run("score change: one test student's best_lr@1000 predictions inverted", n2=n2)

    keep = npz["groups"] != npz["groups"][0]
    run("membership change: drop one test student", n2={k: v[keep] for k, v in npz.items()})

    outside = ctx["walk_tail_user"]
    n2 = dict(npz)
    g = npz["groups"].copy()
    g[g == g[0]] = outside
    n2["groups"] = g
    run(f"membership change: one test student relabelled as user {outside}, outside the walked files", n2=n2)

    n2 = dict(npz)
    y = npz["y"].copy()
    flip = rng.choice(len(y), 50, replace=False)
    y[flip] = 1 - y[flip]
    n2["y"] = y
    run("label flip: 50 labels flipped", n2=n2)

    d2 = json.loads(json.dumps(dec))
    d2["tests"]["H1"]["verdict"] = "tie"
    run("verdict change: H1 recorded as tie", d2=d2)
    return tests


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "main"
    t0 = time.time()
    run_dir = os.path.join(PKG, "results", "extension", label)
    ext_path = os.path.join(run_dir, "extension.json")
    dec_path = os.path.join(PKG, "results", f"extension-decision-{label}.json")
    npz_path = os.path.join(run_dir, "test-predictions.npz")
    out_name = "extension-validation.json" if label == "main" else f"extension-{label}-validation.json"
    out_path = os.path.join(PKG, "results", out_name)
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")

    with np.load(npz_path, allow_pickle=False) as z:
        npz = {k: z[k] for k in z.files}
    ext = json.load(open(ext_path))
    dec = json.load(open(dec_path))
    static, stdout = static_checks(label, ext_path)
    orders, n_files, ids = walk_order(os.path.join(CACHE_DIR, "EdNet-KT3.zip"))
    walked = ext.get("files_read", 0)
    outside = next(int(i) for i in ids if all(o[int(i)] >= walked for o in orders.values()))
    ctx = {"orders": orders, "n_user_files": n_files, "static": static, "receipt_stdout": stdout,
           "walk_tail_user": outside}

    checks, rec = deterministic_checks(npz, ext, dec, ctx)

    reps, unit = bootstrap(npz["y"], npz["groups"], {k: npz[k] for k in FIT_KEYS})
    for k in FIT_KEYS:
        checks.add(f"weighted AUC with unit weights equals roc_auc_score: {k}", abs(unit[k] - rec["auc"][k]) <= 1e-12,
                   f"{unit[k]:.12f}")
    ep_reps = endpoints_points(reps)
    ci, mc = {}, {}
    for k in ENDPOINTS:
        lo, hi = (float(v) for v in np.percentile(ep_reps[k], [2.5, 97.5]))
        ci[k] = [lo, hi]
        mc[k] = [monte_carlo_se(ep_reps[k], 0.025), monte_carlo_se(ep_reps[k], 0.975)]
        r_lo, r_hi = ext["ci95_points"][k]
        diff = max(abs(lo - r_lo), abs(hi - r_hi))
        checks.add(f"95% interval for {k} within {CI_TOL_POINTS} points of the reported one", diff <= CI_TOL_POINTS,
                   f"[{lo:.4f}, {hi:.4f}] recomputed, [{r_lo:.4f}, {r_hi:.4f}] reported, largest bound difference "
                   f"{diff:.4f}, Monte Carlo SE of one bound about {max(mc[k]):.4f}")
    for h, key in (("H1", "delta_gap_full"), ("H2", "mechanism_contrast")):
        v = verdict(rec["endpoints_points"][key], ci[key][0], ci[key][1], min(rec["discordant_rows"].values()) >= DISCORDANT_FLOOR)
        checks.add(f"{h} verdict with the independently drawn interval", v == dec["tests"][h]["verdict"], v)

    tests = corruptions(npz, ext, dec, ctx)
    passed = not checks.failed() and all(t["rejected"] for t in tests)
    inputs = {os.path.relpath(p, PKG): sha256_file(p) for p in (
        npz_path, ext_path, dec_path, os.path.join(PKG, f"results/receipts/extension-{label}.json.gz"),
        os.path.join(PKG, "results/freeze.json"), os.path.join(PKG, "PROTOCOL.md"), os.path.join(PKG, "FEASIBILITY.md"))}
    for name in ("EdNet-KT3.zip", "EdNet-Contents.zip"):
        inputs[f"cache/datasets/ednet/{name}"] = sha256_file(os.path.join(CACHE_DIR, name))
    record = {
        "validator": "validate/validate_extension.py",
        "label": label,
        "evidence": "separately implemented local validation",
        "inputs": inputs,
        "passed": passed,
        "checks": checks.items,
        "corruption_tests": tests,
        "corruption_note": "each corruption is applied to an in-memory copy and the full non-bootstrap check list is rerun",
        "recomputed": {
            "primary_endpoint": rec["endpoints_points"]["delta_gap_full"],
            "primary_endpoint_name": "delta_gap_full (points)",
            "endpoints_points": rec["endpoints_points"],
            "ci95_points_independent_draw": ci,
            "ci_bound_monte_carlo_se_points": mc,
            "auc": rec["auc"],
            "acc_at_p_ge_0.5": rec["acc"],
            "discordant_rows": rec["discordant_rows"],
            "test_rows": rec["test_rows"],
            "test_students": rec["test_students"],
            "verdicts": {"H1": rec["H1_verdict"], "H2": rec["H2_verdict"]},
            "cohort_key_reading": rec.get("cohort_key_reading"),
            "test_walk_positions": rec.get("test_walk_positions"),
        },
        "tolerances": {"auc_and_endpoints": EXACT_TOL, "ci_bounds_points": CI_TOL_POINTS},
        "bootstrap": {"replicates": REPLICATES, "seed": SEED, "unit": "test student",
                      "draw": "numpy default_rng integers over students sorted by id, own code"},
        "seconds": round(time.time() - t0, 1),
    }
    with open(out_path, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"passed": passed, "failed_checks": checks.failed(),
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)} of {len(tests)}",
                      "primary_endpoint": record["recomputed"]["primary_endpoint"], "ci": ci["delta_gap_full"],
                      "seconds": record["seconds"]}, indent=1))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

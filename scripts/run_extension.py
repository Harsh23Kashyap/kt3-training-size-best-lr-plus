"""Sealed extension run: does the Best-LR+ gain over Best-LR shrink from 8,000 to 1,000 training students, and does
the compact variant (few added parameters) lose less of its gain than full Best-LR+?

Usage: run_extension.py main | rerun
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runlib  # noqa: E402
from src import kt3data, kt3model  # noqa: E402

LABELS = ("main", "rerun")
MODELS = tuple(kt3model.FEATURE_SETS)


def endpoints(a):
    small, large = runlib.TRAIN_SIZES
    gap = {(m, n): a[f"{m}@{n}"] - a[f"best_lr@{n}"] for m in ("best_lr_plus", "compact_plus") for n in (small, large)}
    delta_full = gap["best_lr_plus", large] - gap["best_lr_plus", small]
    delta_compact = gap["compact_plus", large] - gap["compact_plus", small]
    return (delta_full, delta_full - delta_compact, gap["best_lr_plus", small], gap["best_lr_plus", large],
            gap["compact_plus", small], gap["compact_plus", large])


ENDPOINT_NAMES = ("delta_gap_full", "mechanism_contrast", "gap_full_small", "gap_full_large",
                  "gap_compact_small", "gap_compact_large")


def main(argv=None, pkg=runlib.PKG):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or argv[0] not in LABELS:
        sys.exit(f"usage: run_extension.py {' | '.join(LABELS)}")
    problems = runlib.seal_problems(pkg)
    if problems:
        sys.exit("refusing to run, seal check failed: " + "; ".join(problems))
    out = runlib.new_dir(os.path.join(pkg, "results", "extension", argv[0]))
    log = os.path.join(out, "progress.jsonl")
    t0 = time.time()
    answer, kcs = kt3data.load_questions(runlib.CONTENTS_ZIP)
    n_q, n_kc = max(kcs) + 1, max(max(v) for v in kcs.values()) + 1
    slices, files_read = kt3data.select_slices(runlib.KT3_ZIP, answer, runlib.EVAL_SLICES)
    test, pool = slices["eval_test"], slices["eval_train"]
    runlib.progress(log, step="loaded", files_read=files_read, seconds=round(time.time() - t0, 1),
                    test_rows=sum(len(s) for _, s in test), pool_rows=sum(len(s) for _, s in pool))
    preds, fits, y_te, g_te = {}, {}, None, None
    for n in runlib.TRAIN_SIZES:
        train = pool[:n]
        rbar = kt3model.training_rbar(train)
        t1 = time.time()
        tr_blocks, y_tr, _ = kt3model.build_blocks(train, kcs, n_q, n_kc, rbar)
        te_blocks, y_te, g_te = kt3model.build_blocks(test, kcs, n_q, n_kc, rbar)
        runlib.progress(log, step="features", train_students=n, rows=int(len(y_tr)), seconds=round(time.time() - t1, 1))
        for m in MODELS:
            t2 = time.time()
            key = f"{m}@{n}"
            preds[key] = kt3model.fit_predict(kt3model.design(tr_blocks, m), y_tr, kt3model.design(te_blocks, m))
            fits[key] = {"train_students": n, "train_rows": int(len(y_tr)), "training_correct_rate": rbar,
                         "auc": kt3model.auc(y_te, preds[key]),
                         "acc": float(((preds[key] >= 0.5) == y_te).mean()), "seconds": round(time.time() - t2, 1)}
            runlib.progress(log, step="fit", model=key, **fits[key])
    point = dict(zip(ENDPOINT_NAMES, endpoints({k: v["auc"] for k, v in fits.items()})))
    t3 = time.time()
    boot = kt3model.student_bootstrap(g_te, y_te, preds, endpoints, runlib.N_BOOT, runlib.SEED)
    ci = {name: [float(x) for x in np.percentile(boot[:, i], [2.5, 97.5])] for i, name in enumerate(ENDPOINT_NAMES)}
    # test rows whose 0.5-threshold call differs between Best-LR+ and Best-LR at each training size
    discordant = {str(n): int(((preds[f"best_lr_plus@{n}"] >= 0.5) != (preds[f"best_lr@{n}"] >= 0.5)).sum())
                  for n in runlib.TRAIN_SIZES}
    np.savez_compressed(os.path.join(out, "test-predictions.npz"), y=y_te, groups=g_te, **preds)
    runlib.write_json(os.path.join(out, "extension.json"), {
        "label": argv[0], "evidence": "actual local execution", "files_read": files_read,
        "students": {k: len(v) for k, v in slices.items()}, "test_rows": int(len(y_te)), "fits": fits,
        "discordant_rows": discordant,
        "endpoints_points": {k: 100 * v for k, v in point.items()},
        "ci95_points": {k: [100 * x for x in v] for k, v in ci.items()},
        "bootstrap": {"replicates": runlib.N_BOOT, "seed": runlib.SEED, "unit": "test student"},
        "seconds_total": round(time.time() - t0, 1), "seconds_bootstrap": round(time.time() - t3, 1),
    })
    print(open(os.path.join(out, "extension.json")).read())


if __name__ == "__main__":
    main()

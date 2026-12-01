"""Development-slice baseline (before the seal): Best-LR, Best-LR+ and compact Best-LR+ on 2,000 training and
1,000 test students, plus the discriminating-power numbers for the sealed design."""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runlib  # noqa: E402
from src import kt3data, kt3model  # noqa: E402

OUT = os.path.join(runlib.PKG, "results", "baseline")
EVAL_TEST_STUDENTS = dict(runlib.EVAL_SLICES)["eval_test"]


def main(label="dev"):
    out = runlib.new_dir(os.path.join(OUT, label))
    log = os.path.join(out, "progress.jsonl")
    t0 = time.time()
    answer, kcs = kt3data.load_questions(runlib.CONTENTS_ZIP)
    n_q, n_kc = max(kcs) + 1, max(max(v) for v in kcs.values()) + 1
    slices, files_read = kt3data.select_slices(runlib.KT3_ZIP, answer, runlib.DEV_SLICES)
    runlib.progress(log, step="loaded", files_read=files_read, seconds=round(time.time() - t0, 1),
                    rows={k: sum(len(s) for _, s in v) for k, v in slices.items()})
    train, test = slices["dev_train"], slices["dev_test"]
    rbar = kt3model.training_rbar(train)
    t1 = time.time()
    tr_blocks, y_tr, _ = kt3model.build_blocks(train, kcs, n_q, n_kc, rbar)
    te_blocks, y_te, g_te = kt3model.build_blocks(test, kcs, n_q, n_kc, rbar)
    runlib.progress(log, step="features", seconds=round(time.time() - t1, 1))
    preds, fits = {}, {}
    for name in kt3model.FEATURE_SETS:
        t2 = time.time()
        x_tr, x_te = kt3model.design(tr_blocks, name), kt3model.design(te_blocks, name)
        preds[name] = kt3model.fit_predict(x_tr, y_tr, x_te)
        fits[name] = {"columns": x_tr.shape[1], "seconds": round(time.time() - t2, 1),
                      "auc": kt3model.auc(y_te, preds[name]), "acc": float(((preds[name] >= 0.5) == y_te).mean())}
        runlib.progress(log, step="fit", model=name, **fits[name])

    def gaps(a):
        return a["best_lr_plus"] - a["best_lr"], a["compact_plus"] - a["best_lr"]

    t3 = time.time()
    boot = kt3model.student_bootstrap(g_te, y_te, preds, gaps, 500, runlib.SEED)
    se_gap = float(boot[:, 0].std(ddof=1))
    se_proj = se_gap * math.sqrt(len(test) / EVAL_TEST_STUDENTS)
    # conservative: treats the two training sizes' gaps as independent although they share test students
    se_delta = math.sqrt(2) * se_proj
    record = {
        "label": "actual local execution (development slice, before the seal)",
        "students": {"dev_train": len(train), "dev_test": len(test)},
        "rows": {"dev_train": int(len(y_tr)), "dev_test": int(len(y_te))},
        "files_read": files_read, "training_correct_rate": rbar, "fits": fits,
        "gap_full_points": 100 * (fits["best_lr_plus"]["auc"] - fits["best_lr"]["auc"]),
        "gap_compact_points": 100 * (fits["compact_plus"]["auc"] - fits["best_lr"]["auc"]),
        "bootstrap": {"replicates": 500, "seed": runlib.SEED,
                      "gap_full_ci95_points": [100 * float(x) for x in np.percentile(boot[:, 0], [2.5, 97.5])],
                      "se_gap_full_points": 100 * se_gap},
        "power": {"eval_test_students": EVAL_TEST_STUDENTS, "se_gap_projected_points": 100 * se_proj,
                  "se_delta_gap_conservative_points": 100 * se_delta,
                  "mde_delta_gap_80pct_points": 100 * 2.80 * se_delta},
        "seconds_total": round(time.time() - t0, 1), "seconds_bootstrap": round(time.time() - t3, 1),
    }
    runlib.write_json(os.path.join(out, "dev-baseline.json"), record)
    print(record)


if __name__ == "__main__":
    main(*sys.argv[1:2])

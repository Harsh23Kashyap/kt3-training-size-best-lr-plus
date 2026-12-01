import json
import math
import os
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PKG)
sys.path.insert(0, os.path.join(PKG, "scripts"))

import runlib  # noqa: E402
import run_extension  # noqa: E402
from src import kt3data, kt3model  # noqa: E402

KCS = {1: [0, 2], 2: [1], 3: [2]}
N_Q, N_KC = 4, 3


def _students(seed=0, n_students=3, n_rows=14):
    rng = np.random.default_rng(seed)
    out = []
    for u in range(n_students):
        t = np.cumsum(rng.integers(30, 200000, n_rows)).astype(float)
        seq = [(float(t[i]), int(rng.integers(1, 4)), int(rng.integers(0, 2))) for i in range(n_rows)]
        out.append((u, seq))
    return out


def test_extract_keeps_final_answer_of_submitted_bundles_only():
    answer = {"q1": "a", "q2": "b"}
    actions = [
        (1000, "enter", "b1", None), (2000, "respond", "q1", "c"), (3000, "respond", "q1", "a"),
        (4000, "respond", "q2", "c"), (5000, "submit", "b1", None),
        (6000, "enter", "b2", None), (7000, "respond", "q2", "b"),
    ]
    assert kt3data.extract_responses(actions, answer) == [(3.0, 1, 1), (4.0, 2, 0)]


def test_hash_order_is_deterministic():
    assert kt3data.hash_order([5, 1, 9, 3]) == kt3data.hash_order([3, 9, 1, 5])


def test_no_row_sees_its_own_label():
    students = _students()
    base, _, _ = kt3model.build_blocks(students, KCS, N_Q, N_KC, 0.66)
    u, seq = students[1]
    row = len(students[0][1]) + 6
    flipped = list(seq)
    t, q, c = flipped[6]
    flipped[6] = (t, q, 1 - c)
    changed = [students[0], (u, flipped), students[2]]
    other, _, _ = kt3model.build_blocks(changed, KCS, N_Q, N_KC, 0.66)
    for name in base:
        a, b = base[name].getrow(row).toarray(), other[name].getrow(row).toarray()
        assert np.array_equal(a, b), name
    later = [n for n in base if (base[n].getrow(row + 1) != other[n].getrow(row + 1)).nnz]
    assert later, "flipping a label must change some later feature"


def test_window_counts_exclude_old_events():
    wc = kt3model.WindowCounter()
    for t in (0.0, 1000.0, 5000.0):
        wc.push(t)
    assert wc.counts(5000.0 + 3000.0) == [3, 3, 3, 3, 1]
    assert wc.counts(40 * 86400.0) == [3, 0, 0, 0, 0]


def test_n_gram_uses_previous_labels():
    seq = [(float(i * 100), 2, c) for i, c in enumerate([1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0])]
    blocks, _, _ = kt3model.build_blocks([(0, seq)], KCS, N_Q, N_KC, 0.5)
    cols = blocks["n_gram"].tocsr().indices
    cap = 2 ** kt3model.N_STEPS
    assert list(cols[:kt3model.N_STEPS]) == [cap] * kt3model.N_STEPS
    first = int("".join(str(c) for _, _, c in seq[:10]), 2)
    assert cols[10] == first


def test_rpfa_and_smoothed_average_values():
    seq = [(0.0, 2, 0), (100.0, 2, 1), (200.0, 2, 1)]
    blocks, _, _ = kt3model.build_blocks([(0, seq)], KCS, N_Q, N_KC, 0.5)
    f = blocks["rpfa_F"].toarray()[:, 1]
    r = blocks["rpfa_R"].toarray()[:, 1]
    avg = blocks["user_avg_correct"].toarray()[:, 0]
    assert np.allclose(f, [0.0, 0.9, 0.81])
    assert np.allclose(r, [0.0, 0.0, 1 / 5])
    assert np.allclose(avg, [2.5 / 5, 2.5 / 6, 3.5 / 7])
    assert math.isclose(blocks["scA"].toarray()[2, 1], math.log1p(2))


def test_design_widths_match_feature_sets():
    blocks, y, g = kt3model.build_blocks(_students(), KCS, N_Q, N_KC, 0.6)
    w = kt3model.widths(N_Q, N_KC)
    for name, parts in kt3model.FEATURE_SETS.items():
        assert kt3model.design(blocks, name).shape == (len(y), sum(w[p] for p in parts))
    assert len(g) == len(y)


def test_new_dir_and_write_json_refuse_to_overwrite(tmp_path):
    d = runlib.new_dir(str(tmp_path / "run"))
    with pytest.raises(FileExistsError):
        runlib.new_dir(d)
    runlib.write_json(os.path.join(d, "x.json"), {"a": 1})
    with pytest.raises(FileExistsError):
        runlib.write_json(os.path.join(d, "x.json"), {"a": 2})


def test_extension_refuses_without_intact_seal(tmp_path):
    assert runlib.seal_problems(str(tmp_path)) == ["no seal: results/freeze.json is missing"]
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("sealed text\n")
    record = {"files": {"PROTOCOL.md": "0" * 64}}
    (tmp_path / "results" / "freeze.json").write_text(json.dumps(record))
    assert runlib.seal_problems(str(tmp_path)) == ["changed: PROTOCOL.md"]
    with pytest.raises(SystemExit):
        run_extension.main(["main"], pkg=str(tmp_path))


def test_extension_rejects_unknown_label(tmp_path):
    with pytest.raises(SystemExit):
        run_extension.main(["other"], pkg=str(tmp_path))


def test_weighted_auc_matches_sklearn_with_ties_and_weights():
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(3)
    y = rng.integers(0, 2, 400)
    p = np.round(rng.random(400), 1)
    f = kt3model.WeightedAUC(y, p)
    assert math.isclose(f(np.ones(400)), roc_auc_score(y, p), rel_tol=1e-12)
    w = rng.integers(0, 3, 400)
    rows = np.repeat(np.arange(400), w)
    assert math.isclose(f(w), roc_auc_score(y[rows], p[rows]), rel_tol=1e-12)


def test_student_bootstrap_is_seeded_and_paired():
    rng = np.random.default_rng(4)
    groups = np.repeat(np.arange(50), 8)
    y = rng.integers(0, 2, 400)
    preds = {"a": rng.random(400), "b": rng.random(400)}
    one = kt3model.student_bootstrap(groups, y, preds, lambda a: (a["a"] - a["b"],), 20, 7)
    two = kt3model.student_bootstrap(groups, y, preds, lambda a: (a["a"] - a["b"],), 20, 7)
    assert one.shape == (20, 1) and np.array_equal(one, two)


def test_extension_endpoints_arithmetic():
    a = {"best_lr@1000": 0.70, "best_lr_plus@1000": 0.71, "compact_plus@1000": 0.715,
         "best_lr@8000": 0.72, "best_lr_plus@8000": 0.74, "compact_plus@8000": 0.735}
    d_full, contrast, g_fs, g_fl, g_cs, g_cl = run_extension.endpoints(a)
    assert math.isclose(d_full, 0.02 - 0.01) and math.isclose(contrast, (0.02 - 0.01) - (0.015 - 0.015))
    assert math.isclose(g_fs, 0.01) and math.isclose(g_cl, 0.015)

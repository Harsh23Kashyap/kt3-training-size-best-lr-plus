"""Best-LR, Best-LR+ and a compact Best-LR+ variant, reimplemented from the paper and the released code's defaults.

Every feature of a row is computed from the student's earlier rows only; the row's own label enters
the running state after the row is written.
"""
import math
from array import array
from collections import defaultdict

import numpy as np
import scipy.sparse as sp
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

WINDOWS = (30 * 86400, 7 * 86400, 86400, 3600)  # seconds; slot 0 of every window block is the all-time count
NW = len(WINDOWS) + 1
N_STEPS = 10
N_AVG = 5
RPFA_F_DECAY, RPFA_R_DECAY, RPFA_GHOST = 0.9, 1.0, 3
PPE_B, PPE_M, PPE_C, PPE_X = 0.01, 0.02, 0.1, 0.6

FEATURE_SETS = {
    "best_lr": ("i", "s", "scA", "scW", "tcA", "tcW"),
    "best_lr_plus": ("i", "s", "icA_TW", "icW_TW", "scA_TW", "scW_TW", "tcA_TW", "tcW_TW",
                     "user_avg_correct", "n_gram", "rpfa_F", "rpfa_R", "ppe"),
    # Best-LR plus only the additions whose width does not grow with the number of KCs or patterns
    "compact_plus": ("i", "s", "scA", "scW", "icA_TW", "icW_TW", "tcA_TW", "tcW_TW", "user_avg_correct"),
}


def phi(x):
    return math.log1p(x)


def widths(n_q, n_kc):
    return {"i": n_q, "s": n_kc, "scA": n_kc, "scW": n_kc, "tcA": 1, "tcW": 1,
            "icA_TW": NW, "icW_TW": NW, "scA_TW": n_kc * NW, "scW_TW": n_kc * NW, "tcA_TW": NW, "tcW_TW": NW,
            "user_avg_correct": 1, "n_gram": 2 ** N_STEPS + 1, "rpfa_F": n_kc, "rpfa_R": n_kc, "ppe": n_kc}


class WindowCounter:
    """Event times of one stream; counts the events strictly inside each look-back window."""

    def __init__(self):
        self.times = []
        self.cursors = [0] * len(WINDOWS)

    def counts(self, t):
        n = len(self.times)
        for k, length in enumerate(WINDOWS):
            c = self.cursors[k]
            while c < n and t - self.times[c] >= length:
                c += 1
            self.cursors[k] = c
        return [n] + [n - c for c in self.cursors]

    def push(self, t):
        self.times.append(t)


def ppe_value(times_s):
    """PPE spacing feature as in the released code (times include the current attempt as the last entry)."""
    if len(times_s) < 2:
        return 0.0
    t = np.asarray(times_s, dtype=float) / 86400.0
    ts = 0.0001 + t[-1] - t[:-1]
    lags = t[1:] - t[:-1]
    ti_x = ts ** (-PPE_X)
    wi = ti_x * np.sum(1 / ti_x)
    nc = lags.shape[0] ** PPE_C
    big_t = np.sum(ts * wi)
    d = PPE_B + PPE_M * np.sum(1 / np.log(np.e + lags)) / lags.shape[0]
    return float(nc * big_t ** (-d))


def build_blocks(students, kcs_of, n_q, n_kc, rbar):
    """students: [(user_id, [(t, question, correct), ...])]. Returns ({block: csr}, y, groups)."""
    w = widths(n_q, n_kc)
    trip = {b: (array("q"), array("q"), array("d")) for b in w}
    y, groups = [], []
    cap = 2 ** N_STEPS
    ghost_init = sum(RPFA_R_DECAY ** i for i in range(1, RPFA_GHOST + 1))
    r = 0

    def add(block, col, value):
        if value != 0:
            rows, cols, vals = trip[block]
            rows.append(r)
            cols.append(col)
            vals.append(value)

    for user_id, seq in students:
        tot, tot_w = WindowCounter(), WindowCounter()
        item, item_w = defaultdict(WindowCounter), defaultdict(WindowCounter)
        kc, kc_w = defaultdict(WindowCounter), defaultdict(WindowCounter)
        kc_att, kc_win = defaultdict(int), defaultdict(int)
        fail, prop = defaultdict(float), defaultdict(float)
        wacc = defaultdict(lambda: ghost_init)
        ppe_times = defaultdict(list)
        att = win = pattern = 0
        for pos, (t, q, c) in enumerate(seq):
            ks = kcs_of[q]
            add("i", q, 1.0)
            for k in ks:
                add("s", k, 1.0)
                add("scA", k, phi(kc_att[k]))
                add("scW", k, phi(kc_win[k]))
                for j, v in enumerate(kc[k].counts(t)):
                    add("scA_TW", k * NW + j, phi(v))
                for j, v in enumerate(kc_w[k].counts(t)):
                    add("scW_TW", k * NW + j, phi(v))
                add("rpfa_F", k, fail[k])
                add("rpfa_R", k, prop[k] / wacc[k])
                ppe_times[k].append(t)
                add("ppe", k, ppe_value(ppe_times[k]))
            add("tcA", 0, phi(att))
            add("tcW", 0, phi(win))
            for j, v in enumerate(tot.counts(t)):
                add("tcA_TW", j, phi(v))
            for j, v in enumerate(tot_w.counts(t)):
                add("tcW_TW", j, phi(v))
            for j, v in enumerate(item[q].counts(t)):
                add("icA_TW", j, phi(v))
            for j, v in enumerate(item_w[q].counts(t)):
                add("icW_TW", j, phi(v))
            add("user_avg_correct", 0, (win + rbar * N_AVG) / (att + N_AVG))
            add("n_gram", cap if pos < N_STEPS else pattern, 1.0)

            pattern = ((2 * pattern) % cap) + c
            att += 1
            win += c
            tot.push(t)
            item[q].push(t)
            if c:
                tot_w.push(t)
                item_w[q].push(t)
            for k in ks:
                kc_att[k] += 1
                kc_win[k] += c
                kc[k].push(t)
                if c:
                    kc_w[k].push(t)
                fail[k] = RPFA_F_DECAY * ((1 - c) + fail[k])
                prop[k] = RPFA_R_DECAY * (c + prop[k])
                wacc[k] = RPFA_R_DECAY * (1 + wacc[k])
            y.append(c)
            groups.append(user_id)
            r += 1
    blocks = {b: sp.csr_matrix((np.frombuffer(vals, dtype=np.float64), (np.frombuffer(rows, dtype=np.int64),
                                                                        np.frombuffer(cols, dtype=np.int64))),
                               shape=(r, w[b])) for b, (rows, cols, vals) in trip.items()}
    return blocks, np.asarray(y, dtype=np.int8), np.asarray(groups)


def design(blocks, feature_set):
    return sp.hstack([blocks[b] for b in FEATURE_SETS[feature_set]], format="csr")


def training_rbar(students):
    n = sum(len(seq) for _, seq in students)
    return sum(c for _, seq in students for _, _, c in seq) / n


def fit_predict(x_train, y_train, x_test):
    # liblinear with the default L2 strength C = 1.0, as in the released training script
    model = LogisticRegression(solver="liblinear", max_iter=5000)
    model.fit(x_train, y_train)
    return model.predict_proba(x_test)[:, 1]


class WeightedAUC:
    """ROC AUC with per-row weights, ties counted as one half; sorts once so each bootstrap replicate is O(rows)."""

    def __init__(self, y, p):
        self.order = np.argsort(p, kind="stable")
        _, self.group = np.unique(np.asarray(p)[self.order], return_inverse=True)
        self.y = np.asarray(y, dtype=float)[self.order]

    def __call__(self, w):
        w = np.asarray(w, dtype=float)[self.order]
        pos = np.bincount(self.group, weights=w * self.y)
        neg = np.bincount(self.group, weights=w * (1 - self.y))
        below = np.cumsum(neg) - neg
        return float(np.sum(pos * (below + 0.5 * neg)) / (pos.sum() * neg.sum()))


def student_bootstrap(groups, y, preds, statistic, n_boot, seed):
    """Resample test students with replacement (a drawn student's rows get weight = times drawn).

    statistic receives {model: AUC on the resample}. Returns one row per replicate.
    """
    _, inverse = np.unique(groups, return_inverse=True)
    n_users = inverse.max() + 1
    aucs = {k: WeightedAUC(y, v) for k, v in preds.items()}
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_boot):
        counts = np.bincount(rng.integers(0, n_users, n_users), minlength=n_users)
        w = counts[inverse]
        out.append(statistic({k: f(w) for k, f in aucs.items()}))
    return np.asarray(out)


def auc(y, p):
    return float(roc_auc_score(y, p))

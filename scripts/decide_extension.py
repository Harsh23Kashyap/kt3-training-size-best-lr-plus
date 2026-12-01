"""Apply the PROTOCOL.md decision rule to one finished extension run.

Usage: decide_extension.py <label>
Reads results/extension/<label>/extension.json and writes results/extension-decision-<label>.json (never overwritten).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runlib  # noqa: E402

MARGIN = 0.25  # AUC points: support needs a point estimate at least this large; a tie needs the interval inside +/- this
FLOOR = 5000  # discordant test responses (Best-LR+ vs Best-LR at the 0.5 threshold) needed at each training size
TESTS = {"H1": "delta_gap_full", "H2": "mechanism_contrast"}


def classify(point, lo, hi, floor_ok):
    met = {"support": lo > 0 and point >= MARGIN, "tie": -MARGIN <= lo and hi <= MARGIN, "reversal": hi < 0}
    hits = [k for k, v in met.items() if v]
    if not floor_ok:
        verdict = "inconclusive"
    elif len(hits) == 1:
        verdict = hits[0]
    elif not hits:
        verdict = "inconclusive"
    else:
        # the protocol lists the categories without a precedence order
        verdict = " and ".join(hits) + " (both met; the protocol sets no precedence)"
    return verdict, met


def main(label):
    run = json.load(open(os.path.join(runlib.PKG, "results", "extension", label, "extension.json")))
    point, ci = run["endpoints_points"], run["ci95_points"]
    discordant = {n: run["discordant_rows"][str(n)] for n in runlib.TRAIN_SIZES}
    floor_ok = all(v >= FLOOR for v in discordant.values())
    large = max(runlib.TRAIN_SIZES)
    tests = {}
    for name, key in TESTS.items():
        verdict, met = classify(point[key], ci[key][0], ci[key][1], floor_ok)
        tests[name] = {"endpoint": key, "point_points": point[key], "ci95_points": ci[key], "verdict": verdict,
                       "conditions": met, "target_met": met["support"] and floor_ok}
    fits = run["fits"]
    ordering = {str(n): fits[f"best_lr_plus@{n}"]["auc"] > fits[f"best_lr@{n}"]["auc"] for n in runlib.TRAIN_SIZES}
    record = {
        "label": label, "evidence": "actual local execution", "source": f"results/extension/{label}/extension.json",
        "rule": {"margin_points": MARGIN, "discordant_floor": FLOOR, "tie_bounds": "inclusive",
                 "support": "lower bound > 0 and point >= margin", "tie": "interval inside -margin to +margin",
                 "reversal": "upper bound < 0", "inconclusive": "anything else, or the discordant floor missed"},
        "discordant_rows": {str(k): v for k, v in discordant.items()}, "discordant_floor_met": floor_ok,
        "tests": tests,
        "paper_ordering_best_lr_plus_above_best_lr": ordering,
        "h1_flagged": not ordering[str(large)],
        "auc_points": {k: 100 * v["auc"] for k, v in fits.items()},
    }
    runlib.write_json(os.path.join(runlib.PKG, "results", f"extension-decision-{label}.json"), record)
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

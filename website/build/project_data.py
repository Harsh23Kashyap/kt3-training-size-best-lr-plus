"""Write public/data.json from validated results only. Fails if a validation did not pass, an input hash changed,
or a projected value is not one of its claim's display values."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
MODELS = [("best_lr", "Best-LR"), ("best_lr_plus", "Best-LR+"), ("compact_plus", "Compact Best-LR+")]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def check_validations():
    """Package inputs must match their validated hashes; shared-cache datasets are checked when the cache is present."""
    skipped = []
    for name in sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")):
        rec = load(os.path.join("results", name))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            path = os.path.join(ROOT if rel.startswith("cache/") else PKG, rel)
            if rel.startswith("cache/") and not os.path.exists(path):
                skipped.append(rel)
                continue
            assert sha256(path) == digest, f"{rel} changed after {name}"
    return sorted(set(skipped))


def points(x):
    return f"{100 * x:.2f}"


def gap(run, key):
    lo, hi = run["ci95_points"][key]
    return {"value": f"{run['endpoints_points'][key]:.2f}", "lo": f"{lo:.2f}", "hi": f"{hi:.2f}"}


def setting(run, size, run_dir):
    ev = f"{run_dir}extension.json#"
    small = size == 1000
    return {
        "train_students": f"{size:,}",
        "models": [{"key": k, "name": n, "auc": points(run["fits"][f"{k}@{size}"]["auc"]),
                    "claim": "C7" if k == "compact_plus" else "C3", "evidence": f"{ev}/fits/{k}@{size}/auc"} for k, n in MODELS],
        "acc": {"best_lr": points(run["fits"][f"best_lr@{size}"]["acc"]), "best_lr_plus": points(run["fits"][f"best_lr_plus@{size}"]["acc"]), "claim": "C19"},
        "gap_full": {**gap(run, "gap_full_small" if small else "gap_full_large"), "claim": "C2",
                     "evidence": f"{ev}/endpoints_points/gap_full_{'small' if small else 'large'}"},
        "gap_compact": {**gap(run, "gap_compact_small" if small else "gap_compact_large"), "claim": "C5",
                        "evidence": f"{ev}/endpoints_points/gap_compact_{'small' if small else 'large'}"},
        "discordant": {"value": f"{run['discordant_rows'][str(size)]:,}", "of": f"{run['test_rows']:,}", "claim": "C4", "evidence": f"{ev}/discordant_rows"},
        "test_students": f"{run['students']['eval_test']:,}",
    }


def build(claims):
    main_run = load("results/extension/main/extension.json")
    rerun = load("results/extension/rerun/extension.json")
    rerun_rec = load("results/rerun.json")
    decision = load("results/extension-decision-main.json")
    cases = []
    for size in (1000, 8000):
        cases.append({"id": f"train-{size}", "title": f"{size:,} training students", "label": "actual local execution",
                      **setting(main_run, size, "results/extension/main/")})
    reruns = {f"train-{size}": setting(rerun, size, "results/extension/rerun/") for size in (1000, 8000)}
    by_id = {c["id"]: c for c in claims}
    p = by_id["C11"]["display_values"]
    assert "72.94 AUC for Best-LR and 74.65 for Best-LR+" in by_id["C11"]["text"]
    paper = {"id": "paper", "title": "The paper, full EdNet KT3 (Table 5)", "label": by_id["C11"]["label"], "folds": p[0],
             "best_lr": p[1], "best_lr_plus": p[2], "gap": p[3], "students": p[4], "claim": "C11"}
    return {
        "cases": cases,
        "reruns": reruns,
        "rerun": {"matched": rerun_rec["matched"], "compared": str(len(rerun_rec["compared"])), "differences": str(len(rerun_rec["differences"])),
                  "label": rerun_rec["label"], "claim": "C15"},
        "paper": paper,
        "primary": {**gap(main_run, "delta_gap_full"), "verdict": decision["tests"]["H1"]["verdict"], "claim": "C1"},
        "mechanism": {**gap(main_run, "mechanism_contrast"), "verdict": decision["tests"]["H2"]["verdict"], "claim": "C6"},
        "labels": {c["id"]: c["label"] for c in claims},
    }


def assert_backed(data, claims):
    """Each projected figure must be a display value of the claim it cites."""
    dv = {c["id"]: set(c["display_values"]) for c in claims}
    for case in data["cases"] + list(data["reruns"].values()):
        for m in case["models"]:
            assert m["auc"] in dv[m["claim"]], (m, "not in claim")
        for part in ("gap_full", "gap_compact"):
            g = case[part]
            assert {g["value"], g["lo"], g["hi"]} <= dv[g["claim"]], (part, g)
        assert {case["discordant"]["value"]} <= dv["C4"] and case["discordant"]["of"] in dv["C1"]
        assert {case["acc"]["best_lr"], case["acc"]["best_lr_plus"]} <= dv["C19"]
        assert case["train_students"] in dv["C3"] and case["test_students"] in dv["C1"]
    for key, cid in (("primary", "C1"), ("mechanism", "C6")):
        g = data[key]
        assert {g["value"], g["lo"], g["hi"]} <= dv[cid], (key, g)
    assert {data["rerun"]["compared"], data["rerun"]["differences"]} <= dv["C15"]


def main():
    skipped = check_validations()
    claims = load("claims.json")["claims"]
    data = {"schema": 1, "package_version": "1.0.0", "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims]}
    data.update(build(claims))
    assert_backed(data, claims)
    for sid, rr in data["reruns"].items():
        case = next(c for c in data["cases"] if c["id"] == sid)
        assert [m["auc"] for m in rr["models"]] == [m["auc"] for m in case["models"]], f"rerun differs for {sid}"
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG), "data_sha256", data["data_sha256"][:12])
    for rel in skipped:
        print("not hashed (shared cache absent):", rel)


if __name__ == "__main__":
    main()

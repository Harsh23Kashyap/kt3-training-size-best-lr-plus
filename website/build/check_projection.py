"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import project_data  # noqa: E402

PKG = project_data.PKG
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def main():
    data = json.load(open(DIST))
    source = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    claims = {c["id"]: c for c in source}
    problems = []
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    if len(data["claims"]) != len(source):
        problems.append("claim count differs from claims.json")
    expected = project_data.build(source)
    for key, value in expected.items():
        if data.get(key) != value:
            problems.append(f"field {key} differs from results/")
    extra = set(data) - set(expected) - {"schema", "package_version", "claims", "data_sha256"}
    problems += [f"unexpected field {k}" for k in sorted(extra)]
    body = json.dumps({k: v for k, v in data.items() if k != "data_sha256"}, sort_keys=True)
    if hashlib.sha256(body.encode()).hexdigest() != data.get("data_sha256"):
        problems.append("data_sha256 does not match the data")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()

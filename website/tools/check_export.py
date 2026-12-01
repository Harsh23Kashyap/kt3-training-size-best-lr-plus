"""Check a downloaded case sheet against the site's data.json and claims.json. Exit 0 when every field matches.

Usage: python3 website/tools/check_export.py <case-sheet.json> [data.json]
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))


def find_data(arg):
    for path in ([arg] if arg else []) + [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]:
        if path and os.path.exists(path):
            return path
    sys.exit("FAIL no data.json found; build the site first")


def values_in(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in ("claim", "evidence", "key", "name", "id", "title", "label", "kind", "verdict", "matched"):
                yield from values_in(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from values_in(v)
    elif isinstance(obj, str):
        yield obj


def side(data, kind, ref):
    if kind == "setting":
        return next((c for c in data["cases"] if c["id"] == ref), None)
    if kind == "rerun":
        return data["reruns"].get(ref)
    if kind == "paper":
        return data["paper"] if ref == "paper" else None
    return None


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sheet = json.load(open(sys.argv[1]))
    data = json.load(open(find_data(sys.argv[2] if len(sys.argv) > 2 else None)))
    problems = []
    body = json.dumps({k: v for k, v in data.items() if k != "data_sha256"}, sort_keys=True)
    if hashlib.sha256(body.encode()).hexdigest() != data["data_sha256"]:
        problems.append("data.json does not match its own data_sha256")
    for key in ("schema", "package_version", "data_sha256"):
        if sheet.get(key) != data.get(key):
            problems.append(f"{key} {sheet.get(key)!r} does not match data.json {data.get(key)!r}")
    claims = {c["id"]: c for c in data["claims"]}
    cited = sheet.get("claim_ids") or []
    problems += [f"unknown claim id {c}" for c in cited if c not in claims]
    for role in ("selected", "compared"):
        part = sheet.get(role)
        if not isinstance(part, dict):
            problems.append(f"missing {role}")
            continue
        expected = side(data, part.get("kind"), part.get("ref"))
        if expected is None:
            problems.append(f"{role}: unknown {part.get('kind')} {part.get('ref')!r}")
        elif part.get("values") != expected:
            problems.append(f"{role}: values differ from data.json for {part.get('ref')}")
    shown = set()
    for cid in cited:
        if cid in claims:
            shown.update(claims[cid]["display_values"])
    for role in ("selected", "compared"):
        for v in values_in((sheet.get(role) or {}).get("values", {})):
            if any(ch.isdigit() for ch in v) and v not in shown:
                problems.append(f"{role}: value {v} is not a display value of the cited claims")
    note = sheet.get("difference")
    if note is not None and (note.get("claim") not in cited or note.get("text") != claims.get(note.get("claim"), {}).get("text")):
        problems.append("difference statement does not equal its cited claim text")
    for p in problems:
        print("FAIL", p)
    print("case sheet check", "FAIL" if problems else "PASS", f"({len(cited)} claims cited)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()

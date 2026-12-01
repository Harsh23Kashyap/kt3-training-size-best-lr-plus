"""Run one expensive command with credentials stripped from the environment and keep a gzip receipt.

Usage: with_receipt.py <receipt.json.gz> <timeout_seconds> -- <command ...>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runlib  # noqa: E402

SECRET = re.compile(r"TOKEN|SECRET|KEY|PASS|CRED|AUTH|^AWS_|^SSH_")
INPUTS = ("src/kt3data.py", "src/kt3model.py", "scripts/runlib.py", "scripts/run_baseline.py",
          "scripts/run_extension.py", "environment/uv.lock")


def main():
    receipt, timeout, sep, *cmd = sys.argv[1:]
    if sep != "--" or not cmd:
        sys.exit(__doc__)
    env = {k: v for k, v in os.environ.items() if not SECRET.search(k.upper())}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    inputs = [os.path.join(runlib.PKG, p) for p in INPUTS if os.path.exists(os.path.join(runlib.PKG, p))]
    before = {p: runlib.integrity.sha256_file(p) for p in inputs}
    r = runlib.integrity.run_with_receipt(cmd, receipt, cwd=runlib.PKG, timeout=int(timeout), env=env, inputs=inputs)
    # the toolkit receipt hashes inputs after the run; keep the pre-run hashes too so an edit during the run shows
    changed = sorted(p for p in inputs if before[p] != r["input_sha256"].get(p))
    runlib.write_json(receipt.replace(".json.gz", "") + ".inputs-before.json",
                      {"before": before, "changed_during_run": changed})
    sys.stdout.write(r["stdout"][-4000:])
    sys.stderr.write(r["stderr"][-4000:])
    print(f"returncode={r['returncode']} seconds={r['seconds']} timed_out={r['timed_out']} changed_during_run={changed}")
    sys.exit(r["returncode"] if r["returncode"] is not None else 124)


if __name__ == "__main__":
    main()

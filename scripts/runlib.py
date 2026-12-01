"""Paths, cohort sizes and output guards shared by the baseline and extension runners."""
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
TOOLKIT = os.environ.get("PRT_TOOLKIT", os.path.join(ROOT, "toolkit"))
CACHE = os.environ.get("KT3_CACHE", os.path.join(ROOT, "cache", "datasets", "ednet"))
KT3_ZIP = os.path.join(CACHE, "EdNet-KT3.zip")
CONTENTS_ZIP = os.path.join(CACHE, "EdNet-Contents.zip")
for p in (PKG, TOOLKIT):
    if p not in sys.path:
        sys.path.insert(0, p)

from prt import integrity  # noqa: E402

DEV_SLICES = [("dev_train", 2000), ("dev_test", 1000)]
EVAL_SLICES = DEV_SLICES + [("eval_test", 6000), ("eval_train", 8000)]
TRAIN_SIZES = (1000, 8000)
N_BOOT = 1000
SEED = 20261201


def new_dir(path):
    """Create an output directory that must not exist yet."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    os.mkdir(path)
    return path


def write_json(path, record):
    with integrity.open_new(path) as f:
        json.dump(record, f, indent=1)
        f.write("\n")


def progress(path, **record):
    integrity.append_progress(path, {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **record})


def seal_problems(pkg=PKG):
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        return ["no seal: results/freeze.json is missing"]
    return integrity.check_seal(pkg)

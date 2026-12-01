"""EdNet KT3 loading for a student subsample read straight from the zip archives.

A response row is the final answer a student gave to a question inside one bundle (or one
explanation view), kept once that bundle is submitted or the explanation is quit. This follows
the released preparation code for EdNet KT3; correctness compares user_answer with the answer key.
"""
import hashlib
import io
import re
import zipfile

import pandas as pd

SALT = "ednet-kt3-cohort-v1"
MIN_RESPONSES = 10
USER_FILE = re.compile(r"(?:^|/)u(\d+)\.csv$")


def load_questions(contents_zip):
    with zipfile.ZipFile(contents_zip) as z:
        name = next(n for n in z.namelist() if n.endswith("contents/questions.csv") and "__MACOSX" not in n)
        q = pd.read_csv(io.BytesIO(z.read(name)), dtype=str)
    answer = dict(zip(q.question_id, q.correct_answer))
    # tag -1 marks an untagged question; the released code maps it to KC 0
    kcs = {int(qid[1:]): sorted({max(int(t), 0) for t in tags.split(";")}) for qid, tags in zip(q.question_id, q.tags)}
    return answer, kcs


def user_members(kt3_zip):
    with zipfile.ZipFile(kt3_zip) as z:
        out = {}
        for name in z.namelist():
            m = USER_FILE.search(name)
            if m and "__MACOSX" not in name:
                out[int(m.group(1))] = name
    return out


def hash_order(user_ids):
    return sorted(user_ids, key=lambda u: hashlib.sha256(f"{SALT}:{u}".encode()).hexdigest())


def extract_responses(actions, answer):
    """actions: iterable of (timestamp_ms, action_type, item_id, user_answer). Returns [(t_seconds, question_int, correct)]."""
    rows, buffer = [], {}
    for idx, (ts, action, item, user_answer) in enumerate(actions):
        kind = item[:1]
        if action == "enter":
            buffer = {}
        elif action == "respond" and kind == "q":
            buffer[item] = (idx, ts / 1000.0, int(item[1:]), int(user_answer == answer.get(item)))
        elif (action == "submit" and kind == "b") or (action == "quit" and kind == "e"):
            rows.extend(buffer.values())
            buffer = {}
    rows.sort()
    return [(t, q, c) for _, t, q, c in rows]


def read_user(z, member, answer):
    df = pd.read_csv(io.BytesIO(z.read(member)), usecols=["timestamp", "action_type", "item_id", "user_answer"])
    return extract_responses(df.itertuples(index=False, name=None), answer)


def select_slices(kt3_zip, answer, slices):
    """Walk students in hash order, skip those with fewer than MIN_RESPONSES responses, fill the named slices in order.

    slices: list of (name, count). Returns {name: [(user_id, responses), ...]} and the number of files read.
    """
    members = user_members(kt3_zip)
    order = hash_order(members)
    out = {name: [] for name, _ in slices}
    pos, read = 0, 0
    with zipfile.ZipFile(kt3_zip) as z:
        for name, count in slices:
            while len(out[name]) < count:
                if pos >= len(order):
                    raise RuntimeError(f"ran out of students while filling slice {name}")
                u = order[pos]
                pos += 1
                read += 1
                seq = read_user(z, members[u], answer)
                if len(seq) >= MIN_RESPONSES:
                    out[name].append((u, seq))
    return out, read

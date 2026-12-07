#!/usr/bin/env python3
"""Builds the large fixture for S25, S29 and S38: a ledger of at least 20,000 events and 1,000 nodes.

usage: make_large.py OUT_DIR [--events N]     (drives whichever wf WF_CMD selects; see tests/helpers.py)

The script has 52 cells: a table, 20 tables sliced from it, then 48 cells of 20 chained steps each, a
decision, a protected split used once, a group of alternatives, one check per cell and two claims.
Each later run edits one constant near the end of the chain, so dead ends accumulate as they would
over a long session, and every run also reuses everything else (cached events dominate the ledger).
"""
import os, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from tests.helpers import wf  # noqa: E402

N_CHAIN, WIDTH = 48, 20


def script(consts):
    c = ['''# %% setup
import pandas as pd
WF_TITLE = "Large synthetic workflow (fixture for S25, S29, S38)"


def make_base(n):
    """A small table with a group column."""
    return pd.DataFrame({"id": range(n), "a": [i * 0.5 for i in range(n)], "g": [i % 7 for i in range(n)]})


def slice_table(t, j):
    """The rows of one group, with one new column."""
    out = t[t.g == j % 7].copy()
    out["w%d" % j] = out.a * j
    return out.reset_index(drop=True)


def split_hold(t):
    """Hold back every third row."""
    return t[t.id % 3 == 0].reset_index(drop=True)


def score(hold, r):
    """Score the held-back rows with a chained result."""
    return {"v": float(hold.a.mean()) + r["v"] * 0.001, "n": int(len(hold))}
''', '''# %% base table
base = step(make_base, n=210)
alpha = decide("alpha", {"level": 0.05}, why="fixed before anything ran")
check("base_rows", base, lambda d: d["rows"] == 210, blocking=True)
''', '''# %%%% twenty slices
tables = [step(slice_table, base, name="t_%%02d" %% j, j=j) for j in range(%d)]
check("slices_nonempty", tables[0], lambda d: d["rows"] > 0)
''' % WIDTH]
    prev = "tables"
    for i in range(2, N_CHAIN + 2):
        first = i == 2
        body = ('    return {"v": float(x.a.sum()) * K%d + j, "n": int(len(x))}' % i) if first else \
               ('    return {"v": x["v"] * 0.5 + K%d + j, "n": x["n"]}' % i)
        extra = ", alpha" if i % 10 == 0 else ""
        sig = "x, alpha, j" if i % 10 == 0 else "x, j"
        grp = ', group="spec"' if i == 30 else ""
        c.append('''# %%%% chain %d
K%d = %r


def f%d(%s):
    """Chain step %d."""
%s


c%d = [step(f%d, %s[j]%s, name="c%02d_%%02d" %% j, j=j%s) for j in range(%d)]
check("c%d_positive", c%d[0], lambda d: d["v"] >= 0)
''' % (i, i, consts.get(i, 1), i, sig, i, body, i, i, prev, extra, i, grp, WIDTH, i, i))
        prev = "c%d" % i
    c.append('''# %% holdout
hold = step(split_hold, base, protect=True, budget=1)
conf = step(score, hold, c49[0])
k = trials("spec")
check_budget("hold_used_once", hold)
claim("final", "Chain 0 ends at {r.v:.4g}; {k.k} alternatives were tried.", r=c49[0], k=k)
claim("held", "On held-back rows the score is {s.v:.4g}.", s=conf)
''')
    return "\n\n".join(c)


def main():
    out = os.path.abspath(sys.argv[1])
    target = int(sys.argv[sys.argv.index("--events") + 1]) if "--events" in sys.argv else 20000
    os.makedirs(out, exist_ok=True)
    consts, run, t0 = {}, 0, time.time()
    path = os.path.join(out, "analysis.py")
    while True:
        run += 1
        if run > 1:
            i = N_CHAIN + 1 - (run % 4)   # edit one of the last four cells
            consts[i] = consts.get(i, 1) + 1
        with open(path, "w") as f:
            f.write(script(consts))
        rc, txt = wf(out, "exec", "analysis.py")
        if rc != 0:
            sys.exit("run %d failed:\n%s" % (run, txt[-3000:]))
        with open(os.path.join(out, ".wf", "ledger.jsonl")) as f:
            n_ev = sum(1 for _ in f)
        print("run %d: %s | %d events | %.1fs" % (run, txt.splitlines()[0], n_ev, time.time() - t0), flush=True)
        if n_ev >= target:
            break


if __name__ == "__main__":
    main()

"""Conflict probes: real scripts that meet helpers, libraries and tools, run through wf and through plain python.
python conflicts.py WF_PY OUT_DIR [probe ...]
Each probe is a folder of files and a list of actions; the outcome of every action is printed, cut short."""
import os
import subprocess
import sys
import textwrap
import time

WF, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
ONLY = set(sys.argv[3:])
PY = sys.executable
D = textwrap.dedent

DATA = "id,amount,region\n" + "".join("%d,%s,%s\n" % (i, (i * 37 % 500) / 10.0, "NSEW"[i % 4]) for i in range(1, 401))

P = {}

P["a01_helper_module_edit"] = dict(files={
    "data.csv": DATA,
    "helpers.py": "RATE = 0.2\n\ndef tax(df):\n    return float(df.amount.sum() * RATE)\n",
    "analysis.py": D('''
        # %% a
        import pandas as pd
        from helpers import tax
        df = step(pd.read_csv, ref("data.csv"), name="df")
        t = step(tax, df)
        claim("tax", "Tax is {t:.2f}", t=t)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ("edit", "helpers.py", "RATE = 0.2", "RATE = 0.3"), ["wf", "exec", "analysis.py"],
          ("edit", "helpers.py", "df.amount.sum()", "df.amount.sum() + 1"), ["wf", "exec", "analysis.py"]])

P["a02_helper_edits_input_in_place"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import pandas as pd
        def add_col(df):
            df["double"] = df.amount * 2
            return df
        def total(df):
            return {"cols": list(df.columns), "sum": float(df.amount.sum())}
        df = step(pd.read_csv, ref("data.csv"), name="df")
        wide = step(add_col, df)
        t = step(total, df)
        ''')},
    acts=[["wf", "exec", "analysis.py"]])

P["a03_side_effect_file_then_cache"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import pandas as pd
        def export(df):
            df.head(3).to_csv("top.csv", index=False)
            return len(df)
        df = step(pd.read_csv, ref("data.csv"), name="df")
        n = step(export, df)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ("rm", "top.csv"), ["wf", "exec", "analysis.py"], ("exists", "top.csv")])

P["a04_fitted_model_result"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import pandas as pd
        from sklearn.linear_model import LinearRegression
        def fit(df):
            return LinearRegression().fit(df[["id"]], df.amount)
        def score(m, df):
            return float(m.score(df[["id"]], df.amount))
        df = step(pd.read_csv, ref("data.csv"), name="df")
        m = step(fit, df)
        r2 = step(score, m, df)
        check("has_coef", m, lambda d: True)
        claim("r2", "R2 is {r:.4f}", r=r2)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py", "--cold"], ["wf", "show", "analysis.py", "m"]])

P["a05_unpicklable_result"] = dict(files={
    "analysis.py": D('''
        # %% a
        import sqlite3
        def connect():
            c = sqlite3.connect(":memory:")
            c.execute("create table t (x int)")
            c.executemany("insert into t values (?)", [(i,) for i in range(5)])
            return c
        def total(c):
            return c.execute("select sum(x) from t").fetchone()[0]
        con = step(connect)
        t = step(total, con)
        ''')},
    acts=[["wf", "exec", "analysis.py"]])

P["a06_own_randomness"] = dict(files={
    "analysis.py": D('''
        # %% a
        import numpy as np
        def draw(n):
            return float(np.random.default_rng().normal(size=n).mean())
        m = step(draw, 1000)
        claim("m", "Mean is {m:.4f}", m=m)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py", "--cold"]])

P["a07_multiprocessing_in_step"] = dict(files={
    "analysis.py": D('''
        # %% a
        from multiprocessing import Pool
        def sq(x):
            return x * x
        def run(n):
            with Pool(2) as p:
                return sum(p.map(sq, range(n)))
        t = step(run, 100)
        ''')},
    acts=[["wf", "exec", "analysis.py"]])

P["a08_main_guard"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import argparse
        import pandas as pd
        def main():
            ap = argparse.ArgumentParser()
            ap.add_argument("--data", default="data.csv")
            a = ap.parse_args()
            df = step(pd.read_csv, ref(a.data), name="df")
            t = step(lambda d: float(d.amount.sum()), df, name="total")
            claim("total", "Total {t:.1f}", t=t)
        if __name__ == "__main__":
            main()
        ''')},
    acts=[["wf", "exec", "analysis.py"]])

P["a09_plain_python_on_wf_script"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import pandas as pd
        df = step(pd.read_csv, ref("data.csv"), name="df")
        ''')},
    acts=[["py", "analysis.py"], ["py", "-m", "pyflakes", "analysis.py"]])

P["a10_matplotlib"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import pandas as pd
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        def chart(df):
            fig, ax = plt.subplots()
            df.groupby("region").amount.sum().plot.bar(ax=ax)
            fig.savefig("by_region.png")
            return fig
        df = step(pd.read_csv, ref("data.csv"), name="df")
        fig = step(chart, df)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py", "--cold"]])

P["a11_subprocess_cli"] = dict(files={
    "data.csv": DATA,
    "tool.py": "import sys, json\nrows = open(sys.argv[1]).read().splitlines()[1:]\njson.dump({'n': len(rows)}, open(sys.argv[2], 'w'))\n",
    "analysis.py": D('''
        # %% a
        import json, subprocess, sys
        def run_tool(path):
            subprocess.run([sys.executable, "tool.py", path, "count.json"], check=True)
            return json.load(open("count.json"))
        c = step(run_tool, ref("data.csv"))
        claim("n", "Rows {c.n}", c=c)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ("edit", "tool.py", "len(rows)", "len(rows) * 2"), ["wf", "exec", "analysis.py"],
          ["wf", "exec", "analysis.py", "--cold"]])

P["a12_polars"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import polars as pl
        df = step(pl.read_csv, ref("data.csv"), name="df")
        by = step(lambda d: d.group_by("region").agg(pl.col("amount").sum()).sort("region"), df, name="by")
        check("four", by, lambda d: d["rows"] == 4)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py", "--cold"]])

P["a13_big_table_time"] = dict(files={
    "make.py": "import numpy as np, pandas as pd\nr = np.random.default_rng(0)\nn = 2_000_000\npd.DataFrame({'k': r.integers(0, 1000, n), 'x': r.normal(size=n), 'y': r.normal(size=n), 's': r.choice(list('abcdef'), n)}).to_parquet('big.parquet')\n",
    "plain.py": "import pandas as pd\ndf = pd.read_parquet('big.parquet')\ndf['z'] = df.x * df.y\nby = df.groupby('k').z.mean()\nprint(round(float(by.mean()), 6))\n",
    "analysis.py": D('''
        # %% a
        import pandas as pd
        def add(df):
            return df.assign(z=df.x * df.y)
        def agg(df):
            return df.groupby("k").z.mean()
        df = step(pd.read_parquet, ref("big.parquet"), name="df")
        wide = step(add, df)
        by = step(agg, wide)
        m = step(lambda s: round(float(s.mean()), 6), by, name="m")
        ''')},
    acts=[["py", "make.py"], ["py", "plain.py"], ["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py"],
          ["wf", "exec", "analysis.py", "--cold"], ("du", ".wf")])

P["a14_import_wf_in_script"] = dict(files={
    "analysis.py": D('''
        # %% a
        from wf import step, claim
        t = step(lambda: 3, name="t")
        ''')},
    acts=[["wf", "exec", "analysis.py"]])

P["a16_pytest_imports_script"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import pandas as pd
        def total(df):
            return float(df.amount.sum())
        df = step(pd.read_csv, ref("data.csv"), name="df")
        t = step(total, df)
        '''),
    "test_it.py": "import pandas as pd\nfrom analysis import total\n\ndef test_total():\n    assert total(pd.DataFrame({'amount': [1.0, 2.0]})) == 3.0\n"},
    acts=[["py", "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_it.py"]])

P["a17_callables"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import functools
        import pandas as pd
        class Scaler:
            def __init__(self, k):
                self.k = k
            def apply(self, df):
                return float(df.amount.sum() * self.k)
            def __call__(self, df):
                return self.apply(df)
        @functools.lru_cache(maxsize=None)
        def rate(region):
            return {"N": 1.0}.get(region, 0.5)
        def weighted(df):
            return float(sum(rate(r) * a for r, a in zip(df.region, df.amount)))
        def scaled(df, k):
            return float(df.amount.sum() * k)
        df = step(pd.read_csv, ref("data.csv"), name="df")
        a = step(Scaler(2).apply, df, name="bound")
        b = step(Scaler(3), df, name="callable")
        c = step(functools.partial(scaled, k=4), df, name="partial")
        d = step(weighted, df)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py"], ("edit", "analysis.py", "Scaler(2)", "Scaler(5)"),
          ["wf", "exec", "analysis.py"]])

P["a18_global_data_in_function"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import pandas as pd
        raw = pd.read_csv("data.csv")
        LIMIT = 30
        def total():
            return float(raw[raw.amount < LIMIT].amount.sum())
        t = step(total)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ("edit", "analysis.py", "LIMIT = 30", "LIMIT = 40"), ["wf", "exec", "analysis.py"]])

P["a19_prints_logs_progress"] = dict(files={
    "analysis.py": D('''
        # %% a
        import logging, sys, warnings
        logging.basicConfig(level=logging.INFO)
        def work(n):
            print("working on", n)
            logging.info("log line from the step")
            warnings.warn("a library warning")
            print("to stderr", file=sys.stderr)
            return n * 2
        t = step(work, 21)
        print("top-level print", t.value)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py"]])

P["a20_plain_code_between_steps"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import pandas as pd
        df = step(pd.read_csv, ref("data.csv"), name="df")
        small = df.value[df.value.amount < 10]
        share = len(small) / len(df.value)
        print("share", share)
        t = step(lambda d: float(d.amount.sum()), small, name="small_total")
        claim("s", "Small orders total {t:.1f}, a share of {s:.3f}", t=t, s=share)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "why", "analysis.py", "s"]])

P["a21_dataclass_result"] = dict(files={
    "analysis.py": D('''
        # %% a
        from dataclasses import dataclass
        from typing import NamedTuple
        @dataclass
        class Fit:
            slope: float
            n: int
        class Pair(NamedTuple):
            lo: float
            hi: float
        f = step(lambda: Fit(1.5, 10), name="fit")
        p = step(lambda: Pair(0.1, 0.9), name="pair")
        check("slope_pos", f, lambda d: d["slope"] > 0)
        claim("c", "Slope {f.slope}, interval {p.lo} to {p.hi}", f=f, p=p)
        ''')},
    acts=[["wf", "exec", "analysis.py"]])

P["a22_none_result"] = dict(files={
    "analysis.py": D('''
        # %% a
        def write_note():
            open("note.txt", "w").write("hello")
        n = step(write_note)
        ''')},
    acts=[["wf", "exec", "analysis.py"]])

P["a24_clock_and_env"] = dict(files={
    "analysis.py": D('''
        # %% a
        import datetime, os
        def stamp():
            return {"day": datetime.date.today().isoformat(), "user": os.environ.get("ANALYSIS_MODE", "default")}
        s = step(stamp)
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py", "--cold"]])

P["a26_two_scripts_one_folder"] = dict(files={
    "one.py": "# %% a\na = step(lambda: 1, name='a')\n",
    "two.py": "# %% a\nb = step(lambda: 2, name='b')\n"},
    acts=[["wf", "exec", "one.py"], ["wf", "exec", "two.py"], ["wf", "status", "one.py"]])

P["a27_script_args"] = dict(files={
    "data.csv": DATA,
    "analysis.py": D('''
        # %% a
        import sys
        import pandas as pd
        path = sys.argv[1] if len(sys.argv) > 1 else "data.csv"
        df = step(pd.read_csv, ref(path), name="df")
        ''')},
    acts=[["wf", "exec", "analysis.py"], ["wf", "exec", "analysis.py", "data.csv"]])

P["a28_other_cwd"] = dict(files={
    "sub/data.csv": DATA,
    "sub/helpers.py": "def n(df):\n    return len(df)\n",
    "sub/analysis.py": D('''
        # %% a
        import pandas as pd
        from helpers import n
        df = step(pd.read_csv, ref("data.csv"), name="df")
        k = step(n, df)
        ''')},
    acts=[["wf", "exec", "sub/analysis.py"]])


def run(name, spec):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    for rel, text in spec["files"].items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.lstrip("\n"))
    print("\n=== " + name)
    for act in spec["acts"]:
        if isinstance(act, tuple):
            if act[0] == "edit":
                p = os.path.join(d, act[1])
                s = open(p, encoding="utf-8").read()
                assert act[2] in s, act
                time.sleep(1.1)
                open(p, "w", encoding="utf-8").write(s.replace(act[2], act[3]))
                print("  [edit %s: %s -> %s]" % act[1:])
            elif act[0] == "rm":
                os.rename(os.path.join(d, act[1]), os.path.join(d, act[1] + ".gone"))
                print("  [removed %s]" % act[1])
            elif act[0] == "exists":
                print("  [%s exists: %s]" % (act[1], os.path.exists(os.path.join(d, act[1]))))
            elif act[0] == "du":
                n = sum(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(os.path.join(d, act[1])) for f in fs)
                print("  [%s holds %.1f MB]" % (act[1], n / 1e6))
            continue
        cmd = [PY, WF] + act[1:] if act[0] == "wf" else [PY] + act[1:]
        t0 = time.time()
        try:
            r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=300)
            out = (r.stdout + ("\n[stderr] " + r.stderr.strip() if r.stderr.strip() else "")).strip().split("\n")
            rc = r.returncode
        except subprocess.TimeoutExpired:
            out, rc = ["TIMEOUT after 300s"], -1
        print("  $ %s  -> exit %s in %.1fs" % (" ".join(act), rc, time.time() - t0))
        keep = out if len(out) <= 14 else out[:7] + ["      ... %d lines ..." % (len(out) - 13)] + out[-6:]
        for ln in keep:
            print("      " + ln[:250])


for name, spec in P.items():
    if not ONLY or name in ONLY or any(name.startswith(o) for o in ONLY):
        run(name, spec)

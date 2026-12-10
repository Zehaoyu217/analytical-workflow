"""Does recording a plain script change it? Python features, helper code and libraries, each as a small script run
under python and under `wf run`, compared on stdout, stderr, exit status and files; then recorded with `wf exec`
and verified with `wf exec --cold`.   python plain.py REPO OUT [--dist WF.PY] [--only a,b] [--py PYTHON]
"""
import json
import os
import shutil
import subprocess
import sys
import textwrap
import time

repo, out = sys.argv[1], os.path.abspath(sys.argv[2])
opt = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
dist, only, PY = opt("--dist"), opt("--only"), opt("--py", sys.executable)
WF = [dist] if dist else ["-m", "wf"]
env = dict(os.environ, PYTHONPATH=repo, PYTHONDONTWRITEBYTECODE="1")
D = textwrap.dedent
DATA = "id,amount,region\n" + "".join("%d,%s,%s\n" % (i, (i * 37 % 500) / 10.0, "NSEW"[i % 4]) for i in range(1, 401))
C = {}


def case(name, src, files=None, args=(), stdin=None, needs=(), note=""):
    C[name] = dict(src=D(src).lstrip("\n"), files=dict(files or {}), args=list(args), stdin=stdin, needs=needs, note=note)


# ---------------------------------------------------------------- the language
case("future_import", '''
    """Module docstring."""
    from __future__ import annotations
    from dataclasses import dataclass

    @dataclass
    class P:
        x: int
        y: "int"

    p = P(1, 2)
    print(p, __doc__)
    ''')
case("shebang_coding", '''
    #!/usr/bin/env python3
    # -*- coding: utf-8 -*-
    """Doc."""
    name = "Zoë"
    print(name, len(name))
    ''')
case("argparse_main", '''
    import argparse, sys

    def main(argv=None):
        ap = argparse.ArgumentParser()
        ap.add_argument("--n", type=int, default=3)
        ap.add_argument("--flag", action="store_true")
        a = ap.parse_args(argv)
        total = sum(range(a.n))
        print(total, a.flag)
        return 0 if total else 2

    if __name__ == "__main__":
        raise SystemExit(main())
    ''', args=["--n", "5", "--flag"])
case("argparse_bad_option", '''
    import argparse
    ap = argparse.ArgumentParser(prog="tool")
    ap.add_argument("--n", type=int)
    a = ap.parse_args()
    print(a.n)
    ''', args=["--nope"])
case("logging_streams", '''
    import logging, sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    log = logging.getLogger("a")
    log.info("starting")
    print("out 1")
    sys.stderr.write("err 1\\n")
    sys.stdout.write("out 2\\n")
    sys.stdout.flush()
    sys.stdout.buffer.write(b"bytes 3\\n")
    print("no newline", end="")
    print("", flush=True)
    print(sys.stdout.isatty(), sys.stdout.encoding.lower().replace("-", ""))
    ''')
case("classes", '''
    from dataclasses import dataclass, field
    from enum import Enum

    class Colour(Enum):
        RED = 1
        BLUE = 2

    @dataclass(frozen=True)
    class Fit:
        slope: float
        tags: tuple = ()

    class Model:
        def __init__(self, k):
            self.k = k
            self.seen = []
        def fit(self, xs):
            self.seen.extend(xs)
            return Fit(sum(xs) / len(xs) * self.k)
        @property
        def n(self):
            return len(self.seen)

    m = Model(2)
    f = m.fit([1, 2, 3])
    g = m.fit([4])
    c = Colour.RED
    print(f, g, m.n, c)
    ''')
case("decorators_generators", '''
    import functools

    def twice(fn):
        @functools.wraps(fn)
        def inner(*a, **k):
            return fn(*a, **k) * 2
        return inner

    @twice
    def area(w, h):
        return w * h

    @functools.lru_cache(maxsize=None)
    def fib(n):
        return n if n < 2 else fib(n - 1) + fib(n - 2)

    def evens(n):
        for i in range(n):
            if i % 2 == 0:
                yield i

    a = area(3, 4)
    f = fib(25)
    e = sum(evens(10))
    g = (x * x for x in range(5))
    s = sum(g)
    print(a, f, e, s, area.__name__)
    ''')
case("async_main", '''
    import asyncio

    async def fetch(i):
        await asyncio.sleep(0)
        return i * 2

    async def main():
        rs = await asyncio.gather(*(fetch(i) for i in range(4)))
        return sum(rs)

    total = asyncio.run(main())
    print(total)
    ''')
case("closures_globals", '''
    COUNT = 0
    LOG = []

    def bump(by=1):
        global COUNT
        COUNT += by
        LOG.append(COUNT)
        return COUNT

    def make(k):
        def add(x):
            nonlocal k
            k += 1
            return x + k
        return add

    add = make(10)
    a = add(1)
    b = add(1)
    bump()
    bump(5)
    rows = sorted([("b", 2), ("a", 3)], key=lambda r: r[1])
    print(a, b, COUNT, LOG, rows)
    ''')
case("control_flow", '''
    import json
    xs = [3, 1, 2]
    try:
        v = xs[10]
    except IndexError as ex:
        v = -1
    else:
        v = 0
    finally:
        done = True
    with open("o.txt", "w") as f:
        f.write("x")
    i = 0
    while i < 5:
        i += 1
        if i == 3:
            continue
    else:
        tail = i
    for k in range(3):
        pass
    a, *rest = xs
    b = c = 7
    n: int = 3
    n += 1
    if (m := len(xs)) > 2:
        big = True
    del b
    kind = "many" if m > 2 else "few"
    print(v, done, tail, k, a, rest, c, n, m, big, kind, json.dumps({"k": [1, 2]}))
    ''')
case("match_statement", '''
    def kind(x):
        match x:
            case {"type": "a", "v": v}:
                return ("a", v)
            case [first, *_]:
                return ("list", first)
            case int() | float():
                return ("num", x)
            case _:
                return ("other", None)

    r1 = kind({"type": "a", "v": 3})
    r2 = kind([9, 8])
    r3 = kind(2.5)
    print(r1, r2, r3)
    ''')
case("introspection", '''
    import inspect, sys, os

    def f(x):
        return x + 1

    print(__name__, os.path.basename(__file__), os.path.isabs(__file__), os.path.basename(sys.argv[0]), __spec__, __package__)
    print(inspect.getsource(f).strip().splitlines()[0], f.__module__, f.__qualname__, f.__code__.co_firstlineno)
    print(sorted(n for n in dir() if not n.startswith("_")))
    print(sys.modules["__main__"].f is f, "analysis.py" in inspect.getfile(f))
    v = eval("f(1) + 1")
    exec("w = f(v)")
    print(v, w, callable(locals), len([k for k in globals() if k.startswith("__wf")]))
    ''')
case("mutation_in_place", '''
    rows = [{"a": 1}, {"a": 2}]
    totals = {}
    for r in rows:
        r["b"] = r["a"] * 2
        totals[r["a"]] = r["b"]
    alias = rows
    alias.append({"a": 3, "b": 6})
    s = set()
    s.add(1)
    s |= {2}
    text = "x"
    text += "y"
    nested = {"k": [1]}
    nested["k"].append(2)
    print(rows, totals, s, text, nested, alias is rows)
    ''')
case("exit_paths", '''
    import atexit, sys
    atexit.register(lambda: print("bye"))

    def deep(n):
        if n == 0:
            sys.exit(4)
        deep(n - 1)

    print("start")
    deep(20)
    ''')
case("os_exit", '''
    import os, sys
    print("going")
    sys.stdout.flush()
    os._exit(7)
    ''')
case("keyboard", '''
    import sys
    name = input("name? ")
    rest = sys.stdin.readline().strip()
    print("hello", name, rest)
    ''', stdin="ann\nmore\n")
case("unicode_error_message", '''
    def parse(s):
        return int(s)

    vals = [parse(x) for x in ["1", "2", "x3"]]
    ''')
case("warnings_traceback", '''
    import traceback, warnings
    warnings.warn("careful", UserWarning)

    def g():
        raise ValueError("inner")

    try:
        g()
    except ValueError:
        tb = traceback.format_exc()
    print(tb.count("File"), "g()" in tb)
    ''')
case("chdir_and_relative", '''
    import os
    os.makedirs("out", exist_ok=True)
    os.chdir("out")
    with open("r.txt", "w") as f:
        f.write("1")
    print(os.path.basename(os.getcwd()), os.path.exists("r.txt"))
    ''')
case("lists_folder", '''
    import glob, os
    print(sorted(glob.glob("*")), sorted(n for n in os.listdir(".") if n.startswith(".")))
    ''', note="the record lives in the folder: a script that lists hidden entries sees .wf")
case("big_loop", '''
    total = 0
    for i in range(3_000_000):
        total += i % 7
    big = list(range(400_000))
    for j in range(5):
        big.append(j)
    half = [x for x in big if x % 2]
    print(total, len(big), len(half))
    ''')
case("recursion_depth", '''
    import sys

    def depth(n):
        return 0 if n == 0 else 1 + depth(n - 1)

    print(depth(900), sys.getrecursionlimit())
    ''')

# ---------------------------------------------------------------- helper code
case("helper_module", '''
    import helpers
    from helpers import tax, RATE
    import csv
    rows = list(csv.DictReader(open("data.csv")))
    t = tax(rows)
    print(round(t, 2), RATE, helpers.__name__)
    ''', files={"data.csv": DATA, "helpers.py": "RATE = 0.2\n\n\ndef tax(rows):\n    return sum(float(r['amount']) for r in rows) * RATE\n"})
case("helper_package", '''
    from lib.stats import mean
    from lib import VERSION
    print(mean([1, 2, 3]), VERSION)
    ''', files={"lib/__init__.py": "from .stats import mean\nVERSION = '1'\n", "lib/stats.py": "from .util import total\n\n\ndef mean(xs):\n    return total(xs) / len(xs)\n",
                "lib/util.py": "def total(xs):\n    return sum(xs)\n"})
case("subprocess_tools", '''
    import os, subprocess, sys
    r = subprocess.run([sys.executable, "-c", "print(6 * 7)"], capture_output=True, text=True)
    n = int(r.stdout)
    r2 = subprocess.run([sys.executable, "other.py", "3"], capture_output=True, text=True)
    code = os.system("exit 3") >> 8
    print(n, r2.stdout.strip(), r2.returncode, code)
    ''', files={"other.py": "import sys\nprint(int(sys.argv[1]) * 2)\n"})
case("threads_and_pools", '''
    import threading
    from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

    def work(i):
        assert i >= 0
        return i * i

    if __name__ == "__main__":
        out = []
        ts = [threading.Thread(target=lambda i=i: out.append(work(i))) for i in range(4)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        with ThreadPoolExecutor(2) as ex:
            a = list(ex.map(work, range(5)))
        with ProcessPoolExecutor(2) as ex:
            b = list(ex.map(work, range(5)))
        print(sorted(out), a, b)
    ''')
case("pickle_main_function", '''
    import pickle

    def score(x):
        assert x == x
        return x * 3

    class Box:
        def __init__(self, v):
            self.v = v

    blob = pickle.dumps((score, Box(2)))
    f, b = pickle.loads(blob)
    print(f(2), b.v, len(blob) > 0)
    ''')
case("cloudpickle_worker", '''
    import cloudpickle, pickle

    BIAS = 10

    def score(x):
        assert x >= 0, "negative"
        return x * 3 + BIAS

    def main():
        blob = cloudpickle.dumps(score)
        f = pickle.loads(blob)
        return f(2), len(blob) < 5000

    print(main())
    ''', needs=("cloudpickle",))
case("joblib_parallel", '''
    from joblib import Parallel, delayed

    def score(x):
        assert x >= 0
        return x * x

    if __name__ == "__main__":
        r = Parallel(n_jobs=2)(delayed(score)(i) for i in range(6))
        print(r)
    ''', needs=("joblib",))
case("unpicklable_values", '''
    import threading
    lock = threading.Lock()
    gen = (i for i in range(3))
    fh = open("data.csv")
    head = fh.readline().strip()
    fn = lambda x: x + 1
    total = sum(gen) + fn(1)
    fh.close()
    print(head, total, lock.acquire(False))
    ''', files={"data.csv": DATA})

# ---------------------------------------------------------------- files and libraries
case("sqlite_db", '''
    import sqlite3
    con = sqlite3.connect("s.db")
    con.execute("create table if not exists t(a int)")
    con.execute("delete from t")
    con.executemany("insert into t values (?)", [(1,), (2,), (3,)])
    con.commit()
    total = con.execute("select sum(a) from t").fetchone()[0]
    con.close()
    print(total)
    ''')
case("formats", '''
    import csv, gzip, json, pickle, zipfile
    rows = list(csv.DictReader(open("data.csv")))
    by = {}
    for r in rows:
        by[r["region"]] = round(by.get(r["region"], 0) + float(r["amount"]), 2)
    json.dump(by, open("by.json", "w"), sort_keys=True)
    with gzip.open("by.json.gz", "wt") as f:
        json.dump(by, f)
    pickle.dump(by, open("by.pkl", "wb"))
    with zipfile.ZipFile("by.zip", "w") as z:
        z.writestr(zipfile.ZipInfo("by.json", date_time=(2020, 1, 1, 0, 0, 0)), json.dumps(by))
    with open("raw.bin", "wb") as f:
        f.write(bytes(range(8)))
    print(len(rows), by)
    ''', files={"data.csv": DATA})
case("pandas_numpy", '''
    import numpy as np, pandas as pd
    SEED = 7
    df = pd.read_csv("data.csv")
    df["big"] = df.amount > 25
    by = df.groupby("region").amount.agg(["sum", "mean"]).round(3)
    rng = np.random.default_rng(SEED)
    boot = [float(df.amount.sample(frac=1, replace=True, random_state=rng.integers(1 << 30)).mean()) for _ in range(20)]
    ci = [round(float(np.quantile(boot, q)), 4) for q in (0.025, 0.975)]
    by.to_csv("by.csv")
    df.head(5).to_json("head.json", orient="records")
    print(by.to_string(), ci, df.shape)
    ''', files={"data.csv": DATA}, needs=("pandas", "numpy"))
case("matplotlib_figure", '''
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    xs = list(range(10))
    fig, ax = plt.subplots()
    ax.plot(xs, [x * x for x in xs])
    fig.savefig("fig.png", metadata={"Software": None})
    plt.close(fig)
    print("saved")
    ''', needs=("matplotlib",))
case("duckdb_native_reader", '''
    import duckdb
    n, total = duckdb.sql("select count(*), round(sum(amount), 2) from 'data.csv'").fetchone()
    duckdb.sql("copy (select region, sum(amount) s from 'data.csv' group by 1 order by 1) to 'by.csv' (header)")
    print(n, total)
    ''', files={"data.csv": DATA}, needs=("duckdb",))
case("polars_frame", '''
    import polars as pl
    df = pl.read_csv("data.csv")
    by = df.group_by("region").agg(pl.col("amount").sum().round(2)).sort("region")
    by.write_csv("by.csv")
    print(by.shape, df.height)
    ''', files={"data.csv": DATA}, needs=("polars",))
case("sklearn_model", '''
    import numpy as np
    from sklearn.linear_model import LinearRegression
    rng = np.random.default_rng(0)
    X = rng.normal(size=(200, 3))
    y = X @ np.array([1.0, -2.0, 0.5]) + rng.normal(scale=0.1, size=200)
    model = LinearRegression().fit(X, y)
    r2 = round(float(model.score(X, y)), 4)
    coef = [round(float(c), 2) for c in model.coef_]
    print(r2, coef)
    ''', needs=("sklearn", "numpy"))
case("tqdm_progress", '''
    from tqdm import tqdm
    total = 0
    for i in tqdm(range(50), disable=False, file=open("progress.log", "w")):
        total += i
    print(total)
    ''', needs=("tqdm",))

case("pdf_and_svg_figures", '''
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2)
    axes[0].plot([1, 2, 3])
    axes[1].bar(["a", "b"], [3, 4])
    fig.savefig("fig.pdf")
    fig.savefig("fig.svg")
    fig.savefig("fig.png")
    print("saved")
    ''', needs=("matplotlib",))
case("excel_gzip_npz", '''
    import numpy as np, pandas as pd
    df = pd.read_csv("data.csv")
    by = df.groupby("region", as_index=False).amount.sum().round(2)
    by.to_excel("by.xlsx", index=False)
    by.to_csv("by.csv.gz", index=False)
    np.savez("arrays.npz", a=df.amount.to_numpy())
    np.save("amount.npy", df.amount.to_numpy())
    by.to_pickle("by.pkl")
    print(by.shape)
    ''', files={"data.csv": DATA}, needs=("pandas", "numpy", "openpyxl"))
case("dill_by_value", '''
    import dill

    def score(x):
        assert x >= 0
        return x * 3

    f = dill.loads(dill.dumps(score, recurse=True))
    print(f(2))
    ''', needs=("dill",))
case("stamped_report", '''
    import datetime, json
    total = sum(range(10))
    with open("report.md", "w") as f:
        f.write("# Report\\n\\ngenerated %s\\n\\ntotal %d\\n" % (datetime.datetime.now().isoformat(), total))
    json.dump({"total": total}, open("answer.json", "w"))
    print(total)
    ''')
case("near_recursion_limit", '''
    import sys

    def depth(n):
        try:
            return depth(n + 1)
        except RecursionError:
            return n

    print(sys.getrecursionlimit() - depth(0))
    ''')
case("seaborn_grid", '''
    import matplotlib
    matplotlib.use("Agg")
    import pandas as pd, seaborn as sns
    df = pd.read_csv("data.csv")
    g = sns.relplot(data=df, x="id", y="amount", col="region")
    g.savefig("grid.png")
    print(len(g.axes.flat))
    ''', files={"data.csv": DATA}, needs=("seaborn", "pandas"))


def have(mod):
    r = subprocess.run([PY, "-c", "import %s" % mod], capture_output=True)
    return r.returncode == 0


def setup(d, c):
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    for n, text in dict(c["files"], **{"analysis.py": c["src"]}).items():
        os.makedirs(os.path.dirname(os.path.join(d, n)) or d, exist_ok=True)
        open(os.path.join(d, n), "w", encoding="utf-8").write(text)


def run(cmd, d, stdin):
    t = time.perf_counter()
    try:
        r = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, input=stdin, timeout=180,
                           stdin=None if stdin is not None else subprocess.DEVNULL)
        return (r.returncode, r.stdout, r.stderr), time.perf_counter() - t
    except subprocess.TimeoutExpired:
        return ("TIMEOUT", "", ""), time.perf_counter() - t


def files(d):
    o = {}
    for base, dirs, names in os.walk(d):
        dirs[:] = [x for x in dirs if x not in (".wf", "__pycache__")]
        for n in names:
            p = os.path.join(base, n)
            o[os.path.relpath(p, d)] = open(p, "rb").read()
    return o


rows, bad = [], 0
for name, c in C.items():
    if only and name not in only.split(","):
        continue
    miss = [m for m in c["needs"] if not have(m)]
    if miss:
        print("%-22s skipped: %s is not installed" % (name, ", ".join(miss)))
        continue
    res = {}
    for how in ("python", "wfrun"):
        d = os.path.join(out, name, how)
        setup(d, c)
        cmd = [PY] + (WF + ["run"] if how == "wfrun" else []) + ["analysis.py"] + c["args"]
        a, ta = run(cmd, d, c["stdin"])
        b, tb = run(cmd, d, c["stdin"])
        res[how] = (a, b, files(d), min(ta, tb))
    p, w = res["python"], res["wfrun"]
    norm = lambda s: s.replace(os.sep + "wfrun" + os.sep, os.sep + "python" + os.sep)
    same = lambda x, y: (x[0], norm(x[1]), norm(x[2])) == (y[0], norm(y[1]), norm(y[2]))
    ok1, ok2 = same(p[0], w[0]), same(p[1], w[1])
    okf = set(p[2]) == set(w[2]) and all(p[2][k] == w[2][k] for k in p[2] if not k.endswith((".gz", ".db", ".pkl", ".png", ".log")))
    d = os.path.join(out, name, "exec")
    setup(d, c)
    e1, _ = run([PY] + WF + ["exec", "analysis.py"] + (["--"] + c["args"] if c["args"] else []), d, c["stdin"])
    e2, _ = run([PY] + WF + ["exec", "analysis.py", "--cold"] + (["--"] + c["args"] if c["args"] else []), d, c["stdin"])
    head = next((l for l in e1[1].split("\n") if l.startswith("wf run ")), "(no report line)")
    cold = next((l for l in e2[1].split("\n") if l.startswith("wf run ")), "(no report line) " + (e2[2].strip().split("\n")[-1][:100] if e2[2].strip() else ""))
    extra = [l for l in e2[1].split("\n") if l.startswith(("  !", "  note"))]
    good = ok1 and ok2 and okf
    bad += not good
    print("%-22s %s  exit %s/%s  %.2fs/%.2fs  | %s | %s%s" % (
        name, "same     " if good else "DIFFERENT", p[0][0], w[0][0], p[3], w[3], head[:86],
        cold.replace("(cold verification): ", "cold ")[8:60], "  [exit %s]" % e2[0] if e2[0] != 0 else ""))
    for l in extra[:2]:
        print("     " + l.strip()[:200])
    if c["note"]:
        print("     (%s)" % c["note"])
    if not good:
        for i, (x, y) in enumerate(((p[0], w[0]), (p[1], w[1]))):
            if not same(x, y):
                print("     run %d python: %r" % (i + 1, tuple(str(v)[-400:] for v in x)))
                print("     run %d wf run: %r" % (i + 1, tuple(str(v)[-400:] for v in y)))
        if not okf:
            print("     files python %s | wf %s | differing %s" % (sorted(p[2]), sorted(w[2]), [k for k in p[2] if k in w[2] and p[2][k] != w[2][k]]))
print("%d case(s) behave differently under wf run" % bad)

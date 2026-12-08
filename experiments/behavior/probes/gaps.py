"""Three gaps raised for the passive mode, tried on a build.   python gaps.py WF.PY OUT
A  a helper module outside the script's folder: is an edit to it seen
B  a helper run as the script from another folder: where does the record land
C  files read by native code (polars, duckdb, pyarrow): which are recorded as input files"""
import json
import os
import subprocess
import sys

wf, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
py = sys.executable


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def run(cwd, *words):
    r = subprocess.run([py, wf] + list(words), cwd=cwd, capture_output=True, text=True, timeout=300)
    return r.returncode, r.stdout, r.stderr


def events(folder):
    p = os.path.join(folder, ".wf", "ledger.jsonl")
    if not os.path.exists(p):
        return []
    return [json.loads(line) for line in open(p, encoding="utf-8") if line.strip()]


def refs(folder):
    return sorted({e.get("path") or e.get("name") or "?" for e in events(folder) if e.get("t") == "ref"})


# ---------------------------------------------------------------- A
a, tools = os.path.join(out, "A", "work"), os.path.join(out, "A", "skill")
write(os.path.join(tools, "extmod.py"), "RATE = 2\n\n\ndef scale(x):\n    return x * RATE\n")
write(os.path.join(a, "analysis.py"), "import sys\nsys.path.insert(0, %r)\nimport extmod\n\ntotal = extmod.scale(21)\n"
      "with open('answer.txt', 'w') as f:\n    f.write(str(total))\nprint(total)\n" % tools)
print("A1", run(a, "run", "analysis.py"))
print("A2", run(a, "run", "analysis.py"))
write(os.path.join(tools, "extmod.py"), "RATE = 3\n\n\ndef scale(x):\n    return x * RATE\n")
print("A3 after the helper changed", run(a, "run", "analysis.py"))
print("A  fp of total:", [e.get("fp") for e in events(a) if e.get("t") == "step" and e.get("name") == "total"])

# ---------------------------------------------------------------- B
b, btools = os.path.join(out, "B", "work"), os.path.join(out, "B", "tools")
write(os.path.join(btools, "fit.py"), "import sys\nrows = [float(x) for x in open(sys.argv[1]).read().split()]\n"
      "mean = sum(rows) / len(rows)\nopen('fit.txt', 'w').write(str(mean))\nprint(mean)\n")
write(os.path.join(b, "data.txt"), "1 2 3 6\n")
print("B1", run(b, "run", os.path.join(btools, "fit.py"), "data.txt"))
print("B  .wf in work:", os.path.isdir(os.path.join(b, ".wf")), "| .wf in tools:", os.path.isdir(os.path.join(btools, ".wf")))
for folder in (b, btools):
    for e in events(folder):
        if e.get("t") in ("ref", "run_start") or (e.get("obs") or {}).get("how") == "wrote":
            print("   ", os.path.basename(folder), {k: e[k] for k in ("t", "script", "name", "path") if k in e})

# ---------------------------------------------------------------- C
c = os.path.join(out, "C")
os.makedirs(os.path.join(c, "parts"), exist_ok=True)
for name in ("orders.csv", "extra.csv", os.path.join("parts", "p1.csv"), os.path.join("parts", "p2.csv")):
    write(os.path.join(c, name), "id,amount\n1,10\n2,20\n3,30\n")
write(os.path.join(c, "lib.py"), "import polars as pl\n\n\ndef prep(path):\n    return pl.read_csv(path)\n\n\n"
      "def hidden():\n    return pl.read_csv('extra.csv')\n")
cases = {
    "polars_literal": "import polars as pl\ndf = pl.read_csv('orders.csv')\nn = df.height\n",
    "polars_variable": "import polars as pl\nSRC = 'orders.csv'\ndf = pl.read_csv(SRC)\nn = df.height\n",
    "polars_glob": "import polars as pl\ndf = pl.read_csv('parts/*.csv')\nn = df.height\n",
    "helper_named": "from lib import prep\ndf = prep('orders.csv')\nn = df.height\n",
    "helper_hidden": "from lib import hidden\ndf = hidden()\nn = df.height\n",
    "duckdb_sql": "import duckdb\nn = duckdb.sql(\"select sum(amount) from 'orders.csv'\").fetchone()[0]\n",
    "duckdb_glob": "import duckdb\nn = duckdb.sql(\"select sum(amount) from read_csv('parts/*.csv')\").fetchone()[0]\n",
    "pyarrow_csv": "import pyarrow.csv as pc\nt = pc.read_csv('orders.csv')\nn = t.num_rows\n",
    "pyarrow_dir": "import pyarrow.dataset as ds\nt = ds.dataset('parts', format='csv').to_table()\nn = t.num_rows\n",
    "pandas_csv": "import pandas as pd\ndf = pd.read_csv('orders.csv')\nn = len(df)\n",
    "print_names_it": "import polars as pl\ndf = pl.read_csv('orders.csv')\nprint('rows in extra.csv are not read')\nn = df.height\n",
    "native_write": "import polars as pl\ndf = pl.read_csv('orders.csv')\ndf.write_csv('clean.csv')\nn = df.height\n",
}
for name, text in cases.items():
    d = os.path.join(c, name)
    os.makedirs(d, exist_ok=True)
    for f in ("orders.csv", "extra.csv", "lib.py"):
        write(os.path.join(d, f), open(os.path.join(c, f)).read())
    for f in ("p1.csv", "p2.csv"):
        write(os.path.join(d, "parts", f), open(os.path.join(c, "parts", f)).read())
    write(os.path.join(d, "analysis.py"), text + "print(n)\n")
    rc, so, se = run(d, "run", "analysis.py")
    rc2, so2, se2 = run(d, "run", "analysis.py")
    wrote = sorted(e.get("name") for e in events(d) if (e.get("obs") or {}).get("how") == "wrote")
    print("C %-16s rc=%s out=%r err=%r | input files: %s | wrote: %s | 2nd err=%r" % (
        name, rc, so.strip()[:30], se.strip()[:80], refs(d), sorted(set(wrote)), se2.strip()[:120]))

"""More forms of a path handed to a reader python does not see, and calls that must not become inputs.
python handed.py WF.PY OUT"""
import json
import os
import subprocess
import sys

wf, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
tools, d = os.path.join(out, "skill"), os.path.join(out, "work")
os.makedirs(tools, exist_ok=True)
os.makedirs(os.path.join(d, "data"), exist_ok=True)
open(os.path.join(tools, "nat.py"), "w").write('''import subprocess, sys

CAT = "import sys\\nfor p in sys.argv[1:]:\\n    sys.stdout.write(open(p).read())"


def read_table(*paths):
    flat = [str(q) for p in paths for q in (p if isinstance(p, (list, tuple)) else [p])]
    return subprocess.run([sys.executable, "-c", CAT] + flat, capture_output=True, text=True).stdout.split()


class Config:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def title(text):
    return text.upper()
''')
for name in ("train.csv", "test.csv", "y2023.csv", "y2024.csv"):
    open(os.path.join(d, "data", name), "w").write("id,amount\n1,10\n")
open(os.path.join(d, "analysis.py"), "w").write('''import os, sys
sys.path.insert(0, %r)
import nat

ROOT = "data"
YEAR = 2024
PATHS = {"train": "data/train.csv", "test": "data/test.csv"}
LIST = ["data/y2023.csv", "data/y2024.csv"]
cfg = nat.Config(train="data/train.csv", test="data/test.csv")
a = nat.read_table(os.path.join(ROOT, "train.csv"))
b = nat.read_table(f"{ROOT}/y{YEAR}.csv")
c = nat.read_table(PATHS["train"])
d = nat.read_table(LIST[0])
e = nat.read_table(LIST)
f = [nat.read_table(p) for p in LIST]
g = nat.read_table(cfg.train)
h = nat.read_table(ROOT + "/train.csv")
label = nat.title("data/test.csv")
keys = sorted(PATHS)
n = len(a) + len(keys)
print(n)
''' % tools)
r = subprocess.run([sys.executable, wf, "run", "analysis.py"], cwd=d, capture_output=True, text=True)
print("exit", r.returncode, repr(r.stdout), repr(r.stderr[:300]))
ev = [json.loads(x) for x in open(os.path.join(d, ".wf", "ledger.jsonl"))]
by_key = {e["key"]: e["name"] for e in ev if e.get("key") and e.get("name")}
for e in ev:
    if e["t"] == "step" and e.get("name") in list("abcdefgh") + ["cfg", "label", "keys", "n"]:
        print("%-6s <- %s" % (e["name"], sorted(by_key.get(i["key"], "?") for i in e.get("inputs", [])
                                              if by_key.get(i["key"], "?") not in ("ROOT", "YEAR", "PATHS", "LIST", "nat"))))

"""S87 to S106: a plain Python script, recorded from outside (contracts section 20), end to end through the CLI.

`wf exec` observes a script that calls no verb; `wf run` is the same recording with nothing added to what the script
prints; `wf hook` turns the `python script.py` of a Bash command into `wf run`. Every test compares with what
python itself does, or reads the ledger.

Run: python -m unittest tests.test_kernel_observe        (WF_CMD chooses the wf under test, see tests/helpers.py)
"""
import json, os, subprocess, sys, unittest

from tests.helpers import ledger_events, tmpdir, wf, wf_command, wf_env

ORDERS = "order_id,amount\n1,40.5\n2,250\n3,9.5\n"
PLAIN = '''import csv, json
from pathlib import Path

HERE = Path(__file__).parent
CAP = 100  # one-off orders above this are capped


def load(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def capped(rows, cap):
    out = [min(float(r["amount"]), cap) for r in rows]
    assert len(out) == len(rows)
    return out


rows = load(HERE / "orders.csv")
amounts = capped(rows, CAP)
total = round(sum(amounts), 2)
assert total > 0, "no revenue"
answer = {"total": total, "orders": len(rows)}
print("total", total)
(HERE / "answer.json").write_text(json.dumps(answer))
'''


def write(d, name, text):
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def project(src=PLAIN, name="analysis.py"):
    d = tmpdir("obs")
    write(d, name, src)
    write(d, "orders.csv", ORDERS)
    return d


def python(d, *args, stdin=None):
    r = subprocess.run([sys.executable] + list(args), cwd=d, text=True, capture_output=True, input=stdin, timeout=300)
    return r.returncode, r.stdout, r.stderr


def wf3(d, *args, stdin=None):
    """(exit status, stdout, stderr) of one wf command: `wf run` is judged on each of the three."""
    r = subprocess.run(wf_command() + list(args), cwd=d, text=True, capture_output=True, env=wf_env(), input=stdin,
                       timeout=300)
    return r.returncode, r.stdout, r.stderr


def named(d):
    """key -> name, and name -> the latest full event of that name."""
    by_key, by_name = {}, {}
    for e in ledger_events(d):
        if e.get("key") and e.get("name"):
            by_key[e["key"]] = e["name"]
            if not e.get("cached") and e["t"] in ("step", "decide", "ref"):
                by_name[e["name"]] = e
    return by_key, by_name


def hook(d, command, **more):
    ev = {"tool_name": "Bash", "hook_event_name": "PreToolUse", "cwd": d,
          "tool_input": dict({"command": command, "description": "x"}, **more)}
    r = subprocess.run(wf_command() + ["hook"], cwd=d, text=True, capture_output=True, env=wf_env(), input=json.dumps(ev),
                       timeout=120)
    assert r.returncode == 0 and not r.stderr.strip(), (r.returncode, r.stderr)
    return json.loads(r.stdout) if r.stdout.strip() else None


class Observed(unittest.TestCase):
    def test_S87_a_plain_script_is_recorded_as_it_runs(self):
        d = project()
        twin = project()
        rc, out, err = python(twin, "analysis.py")
        self.assertEqual((rc, out, err), (0, "total 150.0\n", ""))
        rc, got = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, got)
        # what python prints, then what was recorded and the file written, with its content
        self.assertEqual(got, 'total 150.0\nwf run 1: 8 results, 1 input file, 1 setting, 2 asserts held\n'
                              '  wrote answer.json (29 bytes): {"total": 150.0, "orders": 3}\n')
        with open(os.path.join(d, "answer.json")) as a, open(os.path.join(twin, "answer.json")) as b:
            self.assertEqual(a.read(), b.read())
        self.assertFalse(os.path.exists(os.path.join(d, "monitor.html")))  # nothing beside the script but its own files
        self.assertEqual(os.listdir(os.path.join(d, ".wf", "cache")), [])  # nothing is stored, so nothing is reused
        by_key, ev = named(d)
        ins = lambda n: sorted(by_key[i["key"]] for i in ev[n].get("inputs", []))
        self.assertEqual(ins("rows"), ["HERE", "orders.csv"])       # a file read is an input
        self.assertEqual(ins("amounts"), ["CAP", "out", "rows"])    # a call: its arguments and what it returned
        self.assertEqual(ins("out"), ["CAP", "rows"])               # inside the function, by the caller's names
        self.assertEqual(ins("total"), ["amounts"])
        self.assertEqual(ins("answer.json"), ["HERE", "answer"])    # the file written, from what went into it
        self.assertEqual(ev["answer.json"]["obs"]["how"], "wrote")
        self.assertEqual(ev["answer.json"]["digest"]["value"], {"total": 150.0, "orders": 3})
        self.assertEqual(ev["HERE"]["digest"]["value"], ".")        # a path under the script's folder: no home path
        self.assertEqual((ev["CAP"]["t"], ev["CAP"]["value"], ev["CAP"]["why"]),
                         ("decide", 100, "one-off orders above this are capped"))
        checks = [e for e in ledger_events(d) if e["t"] == "check"]
        self.assertEqual([(c["name"], c["ok"]) for c in checks], [("assert len(out) == len(rows)", True), ("assert total > 0", True)])
        self.assertTrue([e for e in ledger_events(d) if e["t"] == "run_start"][0]["observed"])
        # every rerun compares: a cold one says so in one line, and writes nothing new for an unchanged script
        self.assertEqual(wf(d, "exec", "analysis.py", "--cold"), (0, "wf run 2 (cold verification): 8 of 8 results reproduced\n"))
        self.assertEqual(wf(d, "exec", "analysis.py")[1].split("\n")[1], "wf run 3: 8 results (8 as recorded), 1 input file, 1 setting, 2 asserts held")
        rc, got = wf(d, "verify", "analysis.py")
        self.assertEqual(rc, 0, got)
        self.assertIn("8 of 8 results reproduced", got)

    def test_S88_S89_values_python_scripts_hold(self):
        d = tmpdir("obs")
        write(d, "analysis.py", '''from collections import namedtuple
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


@dataclass
class Fit:
    slope: float
    n: int


Point = namedtuple("Point", "x y")
fit = Fit(0.5, 12)
point = Point(1, 2)
price = Decimal("19.90") * 3
share = Fraction(1, 4) + Fraction(1, 4)
day = date(2026, 6, 30)
tags = {"b", "a", "c"}
where = Path(__file__).parent / "out"
''')
        self.assertEqual(wf(d, "exec", "analysis.py"), (0, "wf run 1: 7 results\n"))
        _k, ev = named(d)
        dg = lambda n: ev[n]["digest"]
        self.assertEqual((dg("fit")["type"], dg("fit")["of"], dg("fit")["value"]), ("record", "Fit", {"slope": 0.5, "n": 12}))
        self.assertEqual((dg("point")["of"], dg("point")["value"]), ("Point", {"x": 1, "y": 2}))
        self.assertEqual((dg("price")["type"], dg("price")["of"], dg("price")["value"]), ("scalar", "Decimal", 59.7))
        self.assertEqual(dg("share")["value"], 0.5)
        self.assertEqual(dg("day")["value"], "2026-06-30")
        self.assertEqual((dg("tags")["of"], dg("tags")["value"]), ("set", ["a", "b", "c"]))  # in one order, whatever the process
        self.assertEqual(dg("where")["value"], "./out")
        self.assertEqual(wf(d, "exec", "analysis.py", "--cold"), (0, "wf run 2 (cold verification): 7 of 7 results reproduced\n"))
        try:
            import numpy  # noqa: F401
        except ImportError:
            return
        write(d, "analysis.py", 'import numpy as np\nnames = np.array(["ann", "bo", None], dtype=object)\n'
                                'blank = np.empty(4)\nfilled = np.zeros(4) + len(names)\n')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        # an array of objects is hashed by what it holds, not by where they live; memory nobody wrote has no value yet
        self.assertEqual(wf(d, "exec", "analysis.py", "--cold"), (0, "wf run 4 (cold verification): 3 of 3 results reproduced\n"))

    def test_S90_a_revision_is_compared_with_the_version_just_before_it(self):
        d = tmpdir("obs")
        v1 = ('import json\nBAR = 10\nxs = [int(x) for x in open("xs.txt").read().split()]\nkept = [x for x in xs if x < BAR]\n'
              'json.dump({"kept": kept}, open("answer.json", "w"))\n')
        v3 = v1.replace("BAR = 10", "BAR = 4  # stricter, after review")
        for src, data in ((v1, "3 9 14"), (v1, "3 9 14 5"), (v3, "3 9 14 5")):  # the data changes, then the bar is revised
            write(d, "analysis.py", src)
            write(d, "xs.txt", data)
            self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, got = wf(d, "lessons", "analysis.py")
        self.assertEqual(rc, 0, got)
        self.assertIn("decision BAR changed in run 3 after 4 results existed: 10 -> 4", got)  # kept and the file, twice
        self.assertIn("why: stricter, after review", got)
        self.assertIn("effect on kept: [3, 9, 5] -> [3]\n", got)  # from the version of run 2, not the [3, 9] of run 1
        self.assertIn("effect on answer.json: kept [3, 9, 5] -> [3]\n", got)
        self.assertNotIn("[3, 9] ->", got)
        rc, got = wf(d, "brief")
        self.assertIn("BAR = 4 (run 3; revised after results existed, was 10)  why: stricter, after review", got)
        self.assertIn("the script changed 1 time between runs: it ran as runs 1-2, then run 3", got)
        self.assertIn("  xs.txt: read in runs 1-3, 2 versions of its content; now feeds xs, kept, answer.json", got)

    def test_S91_each_plain_script_of_a_folder_has_its_own_record(self):
        d = project('import csv, json\nSEED = 0\nrows = list(csv.DictReader(open("orders.csv")))\n'
                    'total = sum(float(r["amount"]) for r in rows)\njson.dump({"total": total}, open("answer.json", "w"))\n')
        write(d, "explore.py", 'import csv\nSEED = 1\nrows = list(csv.DictReader(open("orders.csv")))\nn = len(rows)\nprint("rows", n)\n')
        for s in ("explore.py", "analysis.py", "explore.py", "analysis.py"):
            rc, out, err = wf3(d, "run", s)
            self.assertEqual((rc, err), (0, ""), out)
        rc, a = wf(d, "brief")  # the folder's brief is of the script that ran last, and names the other
        self.assertIn("wf brief: analysis.py is recorded in this folder: 2 runs, last ok", a)
        self.assertIn("also recorded in this folder: explore.py (2 runs)", a)
        self.assertIn("  SEED = 0\n", a)
        self.assertIn("settings 1 (0 revised)", a)  # explore.py's SEED = 1 is another script's setting, not a revision
        self.assertNotIn("refused", a)
        self.assertNotIn(" n  ", a)
        rc, b = wf(d, "brief", "explore.py")
        self.assertIn("wf brief: explore.py is recorded in this folder: 2 runs, last ok", b)
        self.assertIn("orders.csv: read in runs 1, 3; now feeds rows, n", b)
        self.assertNotIn("total", b)
        for s in ("analysis.py", "explore.py"):
            self.assertEqual(wf(d, "submit", s), (0, "submittable: last run ok, no blocking check failing\n"))
            self.assertEqual(wf(d, "verify", s)[0], 0)
        # the statement both scripts share has one key, and each script's record holds it in full
        full = [e for e in ledger_events(d) if e["t"] == "step" and e.get("name") == "rows" and not e.get("cached")]
        self.assertEqual((len(full), len({e["key"] for e in full}), sorted(e["run"] for e in full)), (2, 1, [1, 2]))

    def test_S92_wf_run_is_python(self):
        cases = {
            "args": ("import sys\nprint(sys.argv)\n", ["--n", "4", "-x", "--", "y", "--cold"], None),
            "exit": ("import sys\nprint('before')\nsys.exit(3)\n", [], None),
            "message": ("import sys\nsys.exit('bad input')\n", [], None),
            "error": ("def f(x):\n    return 1 / x\n\n\nprint('start')\nv = f(0)\n", [], None),
            "syntax": ("def f(:\n    pass\n", [], None),
            "stdin": ("import sys\ndata = sys.stdin.read()\nprint(len(data), data.upper().strip())\n", [], "hello\nworld\n"),
            "streams": ("import sys\nprint('to out')\nprint('to err', file=sys.stderr)\n", [], None),
            "module": ("from helper import double\nprint(double(21), __name__, __file__.endswith('analysis.py'))\n", [], None),
            "guard": ("import multiprocessing as mp\n\n\ndef sq(x):\n    return x * x\n\n\nif __name__ == '__main__':\n"
                      "    with mp.Pool(2) as p:\n        r = p.map(sq, [1, 2, 3])\n    print(r)\n", [], None),
        }
        for name, (src, args, stdin) in cases.items():
            with self.subTest(name):
                a, b = project(src), project(src)
                for d in (a, b):
                    write(d, "helper.py", "def double(x):\n    return 2 * x\n")
                want = python(a, "analysis.py", *args, stdin=stdin)
                got = wf3(b, "run", "analysis.py", *args, stdin=stdin)
                self.assertEqual(got, tuple(x.replace(a, b) if isinstance(x, str) else x for x in want))
                self.assertEqual(os.path.isdir(os.path.join(b, ".wf")), name != "syntax")  # python's own error, no record
        d = project()
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "total 150.0\n", ""))  # not a word added
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "total 150.0\n", ""))
        for n in (".gitignore", ".ignore"):  # a record nobody asked for stays out of commits and searches
            with open(os.path.join(d, ".wf", n)) as f:
                self.assertEqual(f.read(), "*\n")
        self.assertEqual(len([e for e in ledger_events(d) if e["t"] == "run_end" and e["status"] == "ok"]), 2)
        rc, got = wf(d, "brief")
        self.assertIn("answer.json (file written) total=150, orders=3  <- HERE, answer", got)
        self.assertIn("reproduced: run 2 recomputed results the record already held, and every one matched", got)
        # a script of verbs is not plain: `run` is python there too, and python says what it finds
        v = project('# %% a\nr = step(lambda: 7, name="r")\n')
        got = wf3(v, "run", "analysis.py")
        asis = subprocess.run([sys.executable, "analysis.py"], cwd=v, text=True, capture_output=True, timeout=300)
        self.assertEqual(got, (asis.returncode, asis.stdout, asis.stderr))
        self.assertIn("NameError: name 'step' is not defined", got[2])
        self.assertFalse(os.path.isdir(os.path.join(v, ".wf")))
        # a folder another run holds is no reason not to run
        import fcntl
        fd = os.open(os.path.join(d, ".wf", "lock"), os.O_RDWR | os.O_CREAT)
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            n = len(ledger_events(d))
            self.assertEqual(wf3(d, "run", "analysis.py"), (0, "total 150.0\n", ""))
            self.assertEqual(len(ledger_events(d)), n)  # ran, unrecorded
        finally:
            os.close(fd)

    def test_S93_what_differs_from_the_record(self):
        # a file written differently by the same code from the same inputs: `wf run` says so on stderr, and that is all
        d = project('import json, random\nr = random.random()\njson.dump({"r": round(r, 6)}, open("answer.json", "w"))\nprint("done")\n')
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "done\n", ""))
        rc, out, err = wf3(d, "run", "analysis.py")
        self.assertEqual((rc, out), (0, "done\n"))
        lines = err.split("\n")
        self.assertEqual(lines[0], "wf (it records this folder's python runs in .wf/): run 2 did not write what the same "
                                   "code wrote from the same inputs before")
        self.assertTrue(lines[1].startswith("  ! answer.json is not what run 1 recorded for the same code and inputs (recorded -> now: r "), err)
        self.assertEqual(lines[2], "    it follows r (line 2), which differed first")
        self.assertIn("a random draw without a seed", lines[3])
        rc, got = wf(d, "exec", "analysis.py", "--cold")  # the author's own check: exit 2
        self.assertEqual(rc, 2, got)
        self.assertIn("(cold verification): 0 of 2 results reproduced", got)
        self.assertIn("  ! answer.json is not what run", got)
        rc, got = wf(d, "verify", "analysis.py")  # and the reader's
        self.assertEqual(rc, 2, got)
        self.assertIn("NOT verified", got)
        self.assertNotIn("not in the record", got)  # the code is the recorded code: what differs is said as a difference
        # a value that differs on the way and reaches nothing written is a note, and the run is not failed for it
        d = project('import json, random\nnoise = random.random()\nxs = [1, 2, 3]\ntotal = sum(xs)\n'
                    'json.dump({"total": total}, open("answer.json", "w"))\n')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, got = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 0, got)
        self.assertIn("  note: noise (line 2) differed from the record on the way, and nothing written did", got)
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "", ""))
        rc, got = wf(d, "verify", "analysis.py")  # the reader's rerun is judged the same way
        self.assertEqual(rc, 0, got)
        self.assertRegex(got, r"\nverified: what the run leaves behind came out the same \(1 of \d values on the way did not: above\)\n")
        # a failing assert is python's AssertionError, and a check that failed
        d = project(PLAIN.replace("total > 0", "total > 1000"))
        rc, out, err = wf3(d, "run", "analysis.py")
        self.assertEqual((rc, out), (1, ""))
        self.assertTrue(err.rstrip().endswith("AssertionError: no revenue"), err)
        self.assertEqual([(c["name"], c["ok"]) for c in ledger_events(d) if c["t"] == "check"][-1], ("assert total > 1000", False))
        rc, got = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, got)
        self.assertIn("1 assert held, 1 FAILED; stopped by AssertionError: no revenue", got)

    def test_S94_the_reading_commands_on_an_observed_record(self):
        d = project()
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, got = wf(d, "why", "analysis.py", "answer.json")
        self.assertEqual(rc, 0, got)
        self.assertEqual(got.split("\n")[0], 'answer.json, written by (line 25): (HERE / "answer.json").write_text(json.dumps(answer))  [current]  run 1')
        self.assertIn("data path: HERE > rows > out > amounts > total > answer > answer.json", got)
        self.assertIn("  CAP = 100  run 1\n    why: one-off orders above this are capped", got)
        self.assertIn("  pass: assert len(out) == len(rows), assert total > 0", got)
        self.assertNotIn("order:", got)  # nothing was protected by a verb: the order rule has nothing to say
        rc, got = wf(d, "show", "analysis.py", "total")
        self.assertIn("call: total = round(sum(amounts), 2) (line 21)", got)
        self.assertNotIn("order:", got)
        self.assertEqual(wf(d, "plan", "analysis.py"), (0, "analysis.py is a plain Python script: it declares nothing to wf. "
                                                           "`wf exec` records it as it runs\n"))
        self.assertEqual(wf(d, "status", "analysis.py")[1].split("\n")[0], "analysis.py: 1 runs, last ok")
        rc, got = wf(d, "trace", "analysis.py", "total")
        self.assertEqual(rc, 0, got)
        rc, got = wf(d, "brief")
        self.assertIn("a plain Python script, recorded as it ran: no line of it was written for wf", got)
        self.assertIn("results 5 (+0 from earlier runs, no longer current) | files written 1 | asserts 2 pass, 0 failing | settings 1 (0 revised)", got)
        # a value bound inside a function the flow called is how the caller's value was made, not a result of its own
        self.assertIn("NAME() is a function of the script: the 2 values inside the calls are not listed, `wf why analysis.py NAME` shows them", got)
        self.assertRegex(got, r"\n  amounts +\[40\.5, 100, 9\.5\]  <- CAP, rows, capped\(\)  \(line 20\)\n")
        self.assertNotRegex(got, r"\n  out +\[")
        self.assertIn("  orders.csv: read in run 1; now feeds rows, amounts, total, answer, answer.json", got)
        self.assertIn("checks passing: assert len(out) == len(rows), assert total > 0\n", got)
        # `# %%` lines in a plain script are comments: it is one unit, whatever they say
        d = project("# %% load\n" + PLAIN.replace("rows = load", "# %% compute\nrows = load"))
        self.assertEqual(wf(d, "exec", "analysis.py")[1].split("\n")[1], "wf run 1: 8 results, 1 input file, 1 setting, 2 asserts held")
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 0)

    def test_S99_the_brief_says_what_each_change_of_a_plain_script_did(self):
        v1 = ('import csv\n\n\ndef total_of(rows, cap):\n    kept = [min(float(r["amount"]), cap) for r in rows]\n'
              '    return round(sum(kept), 2)\n\n\nrows = list(csv.DictReader(open("orders.csv")))\n'
              'total = total_of(rows, 100)\nprint(total)\n')
        v3 = v1.replace("total_of(rows, 100)", "total_of(rows, 300)")
        v2 = v3.replace("print(total)\n", 'extra = list(csv.DictReader(open("held.csv")))\npeek = total_of(extra, 300)\n'
                                           'share = round(total / (total + peek), 3)\nprint(total, peek, share)\n')
        d = project(v1)
        write(d, "held.csv", "order_id,amount\n9,60\n")
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "150.0\n", ""))
        write(d, "analysis.py", v2)  # the cap is raised, and a number is computed from another file
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "300.0 60.0 0.833\n", ""))
        write(d, "analysis.py", v3)  # and then left out
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "300.0\n", ""))
        rc, got = wf(d, "brief")
        self.assertEqual(rc, 0, got)
        self.assertIn("\nthe script changed 2 times between runs: it ran as run 1, then run 2, then run 3\n"
                      "changes between runs, read from the runs themselves: what the script was, what it became, what moved\n"
                      "  run 1 -> run 2\n"
                      "    changed  total (line 10): was `total = total_of(rows, 100)`, now `total = total_of(rows, 300)`: 150.0 -> 300.0\n"
                      "    new      extra (line 11), peek (line 12), share (line 13)\n"
                      "  run 2 -> run 3\n", got)
        self.assertIn("\n    left     peek (line 12): `peek = total_of(extra, 300)` held 60.0; it rested on held.csv\n", got)
        self.assertIn("\n    left     share (line 13): `share = round(total / (total + peek), 3)` held 0.833; it rested on orders.csv, held.csv\n", got)
        self.assertRegex(got, r"\n  held\.csv: read in run 2; now feeds nothing current; in earlier runs also extra \(run 2: .*\), peek \(run 2: 60\.0\), share \(run 2: 0\.833\)\n")
        self.assertNotIn("kept", got)  # inside total_of: `wf why analysis.py total` shows it
        self.assertIn("kept", wf(d, "why", "analysis.py", "total")[1])
        self.assertNotIn("history: no fix", got)  # the changes above are the history of a script nobody annotated


class Away(unittest.TestCase):
    def test_S97_a_function_that_leaves_the_process_takes_no_wf_with_it(self):
        # cloudpickle (so joblib's workers) and dill send a function of the script to another process by value, with
        # the names it uses. The names the observer put there travel as functions that do nothing, made from builtins
        d = project('import pickle\n\n\ndef score(x):\n    assert x >= 0\n    return x * 3\n\n\n'
                    'names = {k: v for k, v in globals().items() if k.startswith("__wf")}\n'
                    'blob = pickle.dumps(names)\nback = pickle.loads(blob)\n'
                    'print(len(names), b"wf" in blob.replace(b"__wf_", b""), b"Observer" in blob,\n'
                    '      [back[k](1, 2, 3, 4) for k in sorted(back) if k != "__wf_l__"], score(2))\n')
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "4 False False [None, None, 3] 6\n", ""))
        try:
            import cloudpickle  # noqa: F401
        except ImportError:
            return
        d = project('import cloudpickle, pickle\n\nBIAS = 10\n\n\ndef score(x):\n    assert x >= 0\n    return x * 3 + BIAS\n\n\n'
                    'print(pickle.loads(cloudpickle.dumps(score))(2))\n')
        self.assertEqual(python(d, "analysis.py"), (0, "16\n", ""))
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "16\n", ""))

    def test_S98_a_file_is_compared_by_what_it_holds_and_a_difference_is_said_once(self):
        # one payload in a gzip file and in a zip, each written at another time: other bytes, the same content. A page
        # with an id that changes: its format never gives the same bytes, and nothing that went into it differs
        d = project('import gzip, os, zipfile\n\nrows = "a,b\\n1,2\\n"\n'
                    'with gzip.GzipFile("rows.csv.gz", "wb", mtime=os.getpid()) as f:\n    f.write(rows.encode())\n'
                    'with zipfile.ZipFile("rows.zip", "w") as z:\n'
                    '    z.writestr(zipfile.ZipInfo("rows.csv", (1980 + os.getpid() % 90, 1 + os.getpid() % 12, 1, 0, 0, 0)), rows)\n'
                    '    z.writestr(zipfile.ZipInfo("docProps/core.xml", (1980, 1, 1, 0, 0, 0)), "<created>%d</created>" % os.getpid())\n'
                    'open("page.html", "w").write("<p id=x%d>%s</p>" % (os.getpid(), rows))\n')
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "", ""))
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "", ""))
        rc, got = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 0, got)
        self.assertIn("  note: page.html is not byte for byte what was written before, and everything that went into it is as "
                      "recorded: the format keeps a date, a counter or a random id\n", got)
        self.assertIn("(cold verification): 3 of 4 results reproduced\n", got)  # the gzip file and the zip are two of the three
        self.assertNotIn("  !", got)
        rc, got = wf(d, "verify", "analysis.py")
        self.assertEqual(rc, 0, got)
        self.assertIn("\nverified: what the run leaves behind came out the same (1 of ", got)
        # a text file that differs on every run is named the first time it does, and not again; asked, always
        d = project('import os\nopen("report.md", "w").write("made by process %d\\n" % os.getpid())\n')
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "", ""))
        rc, out, err = wf3(d, "run", "analysis.py")
        self.assertEqual((rc, out), (0, ""))
        self.assertIn("\n  ! report.md is not what run 1 recorded for the same code and inputs", err)
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "", ""))
        rc, got = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 2, got)
        self.assertIn("\n  ! report.md is not what run 1 recorded", got)

    def test_S92_exec_gives_the_script_every_word_after_two_dashes(self):
        d = project('import sys\nargs = sys.argv[1:]\nprint(args)\n')
        self.assertEqual(wf(d, "exec", "analysis.py", "--", "--n", "5")[1].split("\n")[0], "['--n', '5']")
        for n, cmd in enumerate((["exec", "analysis.py", "--cold", "--", "--n", "5"],
                                 ["exec", "--cold", "analysis.py", "--", "--n", "5"])):  # wf's own options, before or after
            rc, got = wf(d, *cmd)
            self.assertEqual((rc, got.split("\n")[0]), (0, "wf run %d (cold verification): 1 of 1 results reproduced" % (n + 2)), got)


class Helpers(unittest.TestCase):
    """Code and tools that are not the script's own lines: a helper module of another skill, a tool run from another
    folder, a reader that opens its file without python."""

    def test_S100_a_helper_kept_outside_the_folder_is_the_analysis_own_code(self):
        tools = tmpdir("skill")
        write(tools, "extmod.py", "import extcore\n\n\ndef scale(x):\n    return extcore.rate() * x\n")
        write(tools, "extcore.py", "def rate():\n    return 2\n")
        d = project('import sys\nsys.path.insert(0, %r)\nimport extmod\n\ntotal = extmod.scale(21)\n'
                    'with open("answer.txt", "w") as f:\n    f.write(str(total))\nprint(total)\n' % tools)
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "42\n", ""))
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "42\n", ""))
        # the module the helper uses is edited: another number from the same script is a change of code, and no run
        # that failed to reproduce
        write(tools, "extcore.py", "def rate():\n    return 3\n")
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "63\n", ""))
        fps = [e["fp"] for e in ledger_events(d) if e["t"] == "step" and e.get("name") == "total" and e.get("fp")]
        self.assertEqual([sorted(f) for f in fps], [["module:extcore", "module:extmod"]] * 2)
        self.assertEqual(fps[0]["module:extmod"], fps[1]["module:extmod"])
        self.assertNotEqual(fps[0]["module:extcore"], fps[1]["module:extcore"])
        rc, out = wf(d, "brief", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("code     extcore: the file of a module the script uses is not what it was; the script itself is the same", out)
        self.assertRegex(out, r"moved    total \(line 5\), its statement unchanged: 42 -> 63")
        self.assertNotIn("did not reproduce", out)

    def test_S101_no_record_is_started_outside_the_folder_a_command_runs_in(self):
        import shlex
        tools, d = tmpdir("tools"), tmpdir("work")
        write(tools, "fit.py", "import sys\nrows = [float(x) for x in open(sys.argv[1]).read().split()]\n"
                               "mean = sum(rows) / len(rows)\nopen('fit.txt', 'w').write(str(mean))\nprint(mean)\n")
        write(d, "data.txt", "1 2 3 6\n")
        tool = os.path.join(tools, "fit.py")
        # a tool of another folder, run on this folder's files: python, and no record in the tool's folder
        self.assertEqual(wf3(d, "run", tool, "data.txt"), (0, "3.0\n", ""))
        self.assertEqual(read(os.path.join(d, "fit.txt")), "3.0")
        self.assertEqual((os.path.exists(os.path.join(tools, ".wf")), os.path.exists(os.path.join(d, ".wf"))), (False, False))
        self.assertIsNone(hook(d, "python3 %s data.txt" % shlex.quote(tool)))
        rc, out, err = wf3(d, "exec", tool, "data.txt")
        self.assertEqual((rc, out), (0, "3.0\n"))
        self.assertIn("is kept outside this folder and has no record: it runs as plain python, not recorded", err)
        self.assertFalse(os.path.exists(os.path.join(tools, ".wf")))
        # a record that is beside a script goes on, wherever the script is run from
        write(tools, "data.txt", "1 2 3 6\n")
        self.assertEqual(wf3(tools, "run", "fit.py", "data.txt"), (0, "3.0\n", ""))
        self.assertEqual(wf3(d, "run", tool, "data.txt"), (0, "3.0\n", ""))
        self.assertEqual(len([e for e in ledger_events(tools) if e["t"] == "run_end"]), 2)
        self.assertIn(" run ", hook(d, "python3 %s data.txt" % shlex.quote(tool))["hookSpecificOutput"]["updatedInput"]["command"])
        self.assertFalse(os.path.exists(os.path.join(d, ".wf")))

    def test_S102_a_file_read_without_python_is_found_from_what_the_call_was_handed(self):
        tools = tmpdir("skill")
        # a reader python does not see open its file: another process reads it, as native code would
        write(tools, "nat.py", r"""import glob, os, subprocess, sys

CAT = "import sys\nfor p in sys.argv[1:]:\n    sys.stdout.write(open(p).read())"
PUT = "import sys\nopen(sys.argv[1], 'w').write(sys.argv[2])"


def _cat(paths):
    return subprocess.run([sys.executable, "-c", CAT] + list(paths), capture_output=True, text=True).stdout.split()


def read_table(path):
    path = os.fspath(path)
    return _cat(sorted(glob.glob(os.path.join(path, "*"))) if os.path.isdir(path) else sorted(glob.glob(path)))


def prep(path):
    return _cat([path])


def hidden():
    return _cat(["extra.csv"])


def keep(path, rows):
    subprocess.run([sys.executable, "-c", PUT, path, " ".join(rows)], check=True)


class Config:
    def __init__(self, **kw):
        self.__dict__.update(kw)
""")
        d = project("""import argparse, sys
from pathlib import Path
sys.path.insert(0, %r)
import nat

DATA = Path("parts")
args = argparse.Namespace(src="orders.csv")
a = nat.read_table(args.src)
b = nat.read_table(DATA / "p1.csv")
c = nat.read_table("parts/*.csv")
d = nat.read_table("parts")
e = nat.prep("orders.csv")
f = nat.hidden()
print("extra.csv is named here and read by nothing")
g = len(a) + len(f)
LIST = ["parts/p1.csv", "parts/p2.csv"]
h = nat.read_table(LIST[0])
i = [nat.read_table(p) for p in LIST]
j = nat.read_table(f"{DATA}/p{2}.csv")
cfg = nat.Config(train="orders.csv", test="extra.csv")
k = nat.read_table(cfg.train)
nat.keep("kept.txt", b)
print(g)
""" % tools)
        os.makedirs(os.path.join(d, "parts"))
        for name in ("extra.csv", os.path.join("parts", "p1.csv"), os.path.join("parts", "p2.csv")):
            write(d, name, "id,amount\n1,10\n")
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "extra.csv is named here and read by nothing\n6\n", ""))
        by_key, ev = named(d)
        ins = lambda n: sorted(by_key[x["key"]] for x in ev[n].get("inputs", []) if by_key[x["key"]] not in ("nat", "DATA", "args"))
        self.assertEqual(ins("a"), ["orders.csv"])                          # an attribute of a plain object
        self.assertEqual(ins("b"), ["parts/p1.csv"])                        # a path joined with /
        self.assertEqual(ins("c"), ["parts/p1.csv", "parts/p2.csv"])        # a pattern: the files it matches
        self.assertEqual(ins("d"), ["parts/p1.csv", "parts/p2.csv"])        # a folder: the files below it
        self.assertEqual(ins("e"), ["orders.csv"])                          # a helper whose name says nothing, handed a file
        self.assertEqual(ins("f"), [])        # the limit: a path the helper builds itself is nowhere in the script
        self.assertEqual(ins("g"), ["a", "f"])                               # and a file a print names feeds nothing
        self.assertEqual(ins("h"), ["LIST", "parts/p1.csv"])                # one item of a list of paths: that file
        self.assertEqual(ins("i"), ["LIST", "parts/p1.csv", "parts/p2.csv"])  # a loop over the list: every file
        self.assertEqual(ins("j"), ["parts/p2.csv"])                        # an f-string
        self.assertEqual(ins("cfg"), [])      # a class built from file names holds them: it reads nothing,
        self.assertEqual(ins("k"), ["cfg", "orders.csv"])                   # so the held-out name does not ride along
        refs = {e["name"]: (e.get("obs") or {}).get("how") for e in ledger_events(d) if e["t"] == "ref"}
        self.assertEqual(refs, {"orders.csv": "named", "parts/p1.csv": "named", "parts/p2.csv": "named"})
        # a file written without python is the statement's own output, in the first run and in a rerun that writes the same
        self.assertEqual(wf3(d, "run", "analysis.py")[2], "")
        wrote = [(e["run"], e["name"], sorted(by_key[x["key"]] for x in e.get("inputs", [])))
                 for e in ledger_events(d) if e["t"] == "step" and (e.get("obs") or {}).get("how") == "wrote"]
        self.assertEqual(wrote, [(1, "kept.txt", ["b"])])
        again = [(e["run"], e["ok"]) for e in ledger_events(d) if e["t"] == "verify" and e.get("name") == "kept.txt"]
        self.assertEqual(again, [(2, True)])  # the rerun wrote it again, and it was compared
        rc, out = wf(d, "brief", "analysis.py")
        self.assertIn("orders.csv: named in a call (python did not open it) in runs 1-2; now feeds", out)


class Hook(unittest.TestCase):
    def test_S95_the_hook_turns_python_script_into_wf_run(self):
        d = project()
        write(d, "verbs.py", '# %% a\nr = step(lambda: 1, name="r")\n')
        os.makedirs(os.path.join(d, ".claude", "skills", "x"))
        write(d, os.path.join(".claude", "skills", "x", "tool.py"), "print(1)\n")
        os.makedirs(os.path.join(d, "sub"))
        write(d, os.path.join("sub", "inner.py"), "print(2)\n")
        write(d, "away.py", "x = 6\nprint(x * 7)\n")
        far = tmpdir("far")
        import shlex
        cmd = wf_command()
        me = " ".join(shlex.quote(w) for w in (["-m", "wf"] if cmd[1:] == ["-m", "wf"] else [os.path.abspath(cmd[-1])])) + " run "
        table = [
            ("python3 analysis.py", "python3 %sanalysis.py"),
            ("python3 -I analysis.py && echo --- && python3 -I analysis.py > /tmp/run2.txt",
             "python3 -I %sanalysis.py && echo --- && python3 -I %sanalysis.py > /tmp/run2.txt"),
            ("cd sub && python3 inner.py --n 3 2>&1 | head -5", "cd sub && python3 %sinner.py --n 3 2>&1 | head -5"),
            ("cat orders.csv | python3 analysis.py; ls", "cat orders.csv | python3 %sanalysis.py; ls"),
            ("FOO=1 timeout 60 python3 -u analysis.py --flag", "FOO=1 timeout 60 python3 -u %sanalysis.py --flag"),
            ('X=$(python3 "analysis.py" a b)', 'X=$(python3 %s"analysis.py" a b)'),
            # a script the command itself writes before it runs it is not there when the hook is asked
            ("cat > new.py <<'E'\nprint(40 + 2)\nE\npython3 new.py", "cat > new.py <<'E'\nprint(40 + 2)\nE\npython3 %snew.py"),
            ("cp analysis.py copy.py && python3 -I copy.py", "cp analysis.py copy.py && python3 -I %scopy.py"),
            ("cd sub && cat > ./late.py <<'E'\nprint(1)\nE\npython3 late.py", "cd sub && cat > ./late.py <<'E'\nprint(1)\nE\npython3 %slate.py"),
            # nor is what the hook can read what will run, when the command writes the script again first
            ("cat > verbs.py <<'E'\nprint(1)\nE\npython3 verbs.py", "cat > verbs.py <<'E'\nprint(1)\nE\npython3 %sverbs.py"),
            ("echo sub/new.py; python3 new.py", None),                         # another file of that name; this one is not there
            # the session's own script, run from outside the session's folder, is still the session's
            ("cd %s && python3 -I %s/away.py a" % (far, d), "cd %s && python3 -I %%s--own %s/away.py a" % (far, d)),
            ("cd sub && python3 ../away.py", None),                            # inside it, a script kept above is a tool
            ("python3 %s/tool.py" % far, None),                                # and so is one kept outside it
            ("python3 -c 'print(1)'", None),                                   # not a script
            ("python3 -m pytest analysis.py", None),
            ("python3 - <<'EOF'\nimport os\npython3 analysis.py\nEOF", None),  # text in a here-document
            ("echo 'python3 analysis.py'", None),                              # text in quotes
            ('git commit -m "run python3 analysis.py daily"', None),
            ("# python3 analysis.py\nls", None),                               # a comment
            ("python3 .claude/skills/x/tool.py", None),                        # a tool kept in a hidden folder
            ("python3 missing.py", None),                                      # python says so itself
            ("python3 verbs.py", None),                                        # a script of verbs is not plain
            ("ls -la", None),
        ]
        for before, after in table:
            with self.subTest(before):
                got = hook(d, before, timeout=5000)
                if after is None:
                    self.assertIsNone(got)
                    continue
                o = got["hookSpecificOutput"]
                # the command and nothing else changes; no decision is stated, so the user's permission rules decide
                self.assertEqual(sorted(o), ["hookEventName", "updatedInput"])
                self.assertEqual(o["hookEventName"], "PreToolUse")
                self.assertEqual(o["updatedInput"], {"command": after.replace("%s", me), "description": "x", "timeout": 5000})
        # whatever arrives, the hook is silent and exits 0: the command then runs as the agent wrote it
        for bad in ("", "not json", "[]", '{"tool_name": "Bash"}', '{"tool_name": "Read", "tool_input": {"command": "python3 analysis.py"}}'):
            r = subprocess.run(wf_command() + ["hook"], cwd=d, text=True, capture_output=True, env=wf_env(), input=bad, timeout=120)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""), bad)
        # and the command it writes does what it replaced
        got = hook(d, "python3 analysis.py && python3 analysis.py")["hookSpecificOutput"]["updatedInput"]["command"]
        r = subprocess.run(got.replace("python3", shlex.quote(sys.executable)), shell=True, cwd=d, text=True, capture_output=True, env=wf_env(), timeout=300)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "total 150.0\ntotal 150.0\n", ""))
        self.assertEqual(len([e for e in ledger_events(d) if e["t"] == "run_end"]), 2)
        # written and run in one command, as agents do: the same output, and the run is recorded
        got = hook(d, "cat > new.py <<'E'\nprint(40 + 2)\nE\npython3 new.py")["hookSpecificOutput"]["updatedInput"]["command"]
        r = subprocess.run(got.replace("python3", shlex.quote(sys.executable)), shell=True, cwd=d, text=True, capture_output=True, env=wf_env(), timeout=300)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "42\n", ""))
        self.assertEqual([e["script"] for e in ledger_events(d) if e["t"] == "run_start"][-1], "new.py")
        # the session's own script from another folder: the record is started beside the script
        got = hook(d, "cd %s && python3 %s/away.py" % (far, d))["hookSpecificOutput"]["updatedInput"]["command"]
        r = subprocess.run(got.replace("python3", shlex.quote(sys.executable)), shell=True, cwd=d, text=True, capture_output=True, env=wf_env(), timeout=300)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "42\n", ""))
        self.assertEqual([e["script"] for e in ledger_events(d) if e["t"] == "run_start"][-1], "away.py")
        self.assertEqual(os.listdir(far), [])
        # a script the command writes again is recorded as written: the hook read the old one
        n = len([e for e in ledger_events(d) if e["t"] == "run_end"])
        got = hook(d, "cat > analysis.py <<'E'\nx = 6\nprint(x * 7)\nE\npython3 analysis.py")["hookSpecificOutput"]["updatedInput"]["command"]
        r = subprocess.run(got.replace("python3", shlex.quote(sys.executable)), shell=True, cwd=d, text=True, capture_output=True, env=wf_env(), timeout=300)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "42\n", ""))
        self.assertEqual(len([e for e in ledger_events(d) if e["t"] == "run_end"]), n + 1)
        # and when what the command wrote is not a plain script after all, or it wrote none, the command does what was
        # typed: python speaks for itself, and nothing is recorded
        n = len(ledger_events(d))
        for typed, name in (("cat > late.py <<'E'\nr = step(lambda: 1, name=\"r\")\nE\npython3 late.py", "late.py"),
                            ("cat > bad.py <<'E'\nprint(\nE\npython3 bad.py", "bad.py"),
                            ("echo gone.py > /dev/null; python3 gone.py", "gone.py")):
            with self.subTest(name):
                got = hook(d, typed)["hookSpecificOutput"]["updatedInput"]["command"]
                r = subprocess.run(got.replace("python3", shlex.quote(sys.executable)), shell=True, cwd=d, text=True, capture_output=True, env=wf_env(), timeout=300)
                asis = subprocess.run([sys.executable, name], cwd=d, text=True, capture_output=True, timeout=300)
                self.assertNotEqual(asis.returncode, 0)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (asis.returncode, asis.stdout, asis.stderr))
        self.assertEqual(len(ledger_events(d)), n)

    def test_S96_installing_the_hook_changes_one_entry_of_one_file(self):
        d = tmpdir("hook")
        path = os.path.join(d, ".claude", "settings.local.json")
        rc, got = wf(d, "hook", "--install")
        self.assertEqual(rc, 0, got)
        self.assertIn("wf hook: added to", got)
        self.assertIn("The hook approves nothing", got)
        with open(path) as f:
            s = json.load(f)
        (entry,) = s["hooks"]["PreToolUse"]
        self.assertEqual((entry["matcher"], entry["hooks"][0]["type"]), ("Bash", "command"))
        self.assertTrue(entry["hooks"][0]["command"].endswith(" hook"))
        self.assertIn("is already in", wf(d, "hook", "--install")[1])  # twice is once
        with open(path) as f:
            self.assertEqual(json.load(f), s)
        other = {"matcher": "Write", "hooks": [{"type": "command", "command": "echo mine"}]}
        s["permissions"] = {"allow": ["Bash(ls *)"]}
        s["hooks"]["PreToolUse"].insert(0, other)
        s["hooks"]["Stop"] = [{"hooks": [{"type": "command", "command": "echo stop"}]}]
        with open(path, "w") as f:
            json.dump(s, f)
        self.assertIn("wf hook: removed from", wf(d, "hook", "--remove")[1])
        with open(path) as f:  # everything that was not wf's is as it was
            self.assertEqual(json.load(f), {"permissions": {"allow": ["Bash(ls *)"]}, "hooks": {
                "PreToolUse": [other], "Stop": [{"hooks": [{"type": "command", "command": "echo stop"}]}]}})
        self.assertIn("was not in", wf(d, "hook", "--remove")[1])
        with open(path, "w") as f:
            f.write("{not json")
        rc, got = wf(d, "hook", "--install")
        self.assertEqual(rc, 1, got)
        self.assertIn("is not JSON", got)
        with open(path) as f:
            self.assertEqual(f.read(), "{not json")  # left as it is


NOTED = '''"""Average order value for the pilot.

A second paragraph that is not the note."""
# orders under this amount are test orders
MIN_AMOUNT = 5


def clean(rows):
    """Drop test orders."""
    return [r for r in rows if r >= MIN_AMOUNT]


def mean_of(xs):
    """The plain average."""
    return sum(xs) / len(xs)


rows = [3, 10, 20, 30]
# what is left after the test orders are gone
kept = clean(rows)
mean = mean_of(kept)  # noqa: E501
print(mean)
'''


class Notes(unittest.TestCase):
    """S103 to S106: the script's own words (its docstring, each function's, the comment on an assignment) are kept
    as notes beside the recorded values, and are no part of any key."""

    def notes(self, d):
        return [e["notes"] for e in ledger_events(d) if e["t"] == "run_end" and "notes" in e]

    def test_S103_rewording_a_docstring_or_a_comment_changes_no_result(self):
        d = project(NOTED)
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "20.0\n", ""))
        keys = {e["name"]: e["key"] for e in ledger_events(d) if e["t"] == "step"}
        self.assertEqual(sorted(keys), ["kept", "mean"])
        text = NOTED.replace('"""Drop test orders."""', '"""Drop test orders: anything under MIN_AMOUNT is a test.\n\n    Says the pilot team."""') \
                    .replace('    """The plain average."""\n', "") \
                    .replace("# orders under this amount", "# orders below this amount") \
                    .replace('"""Average order value for the pilot.', '"""Average order value, pilot stores only.')
        self.assertEqual(text.count("pilot team") + text.count("below this amount") + text.count("pilot stores only"), 3)
        self.assertNotIn("plain average", text)
        write(d, "analysis.py", text)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("2 results (2 as recorded)", out)  # a docstring reworded, one taken out, a comment reworded
        again = [e for e in ledger_events(d) if e["t"] == "step" and e["run"] == 2]
        self.assertEqual({e["name"]: e["key"] for e in again}, keys)
        self.assertTrue(all(e.get("cached") for e in again))
        # the code under the words still counts: one changed character of the function is a change
        write(d, "analysis.py", text.replace("r >= MIN_AMOUNT", "r > MIN_AMOUNT"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("2 as recorded", out)
        self.assertNotEqual([e["key"] for e in ledger_events(d) if e["t"] == "step" and e["run"] == 3 and e["name"] == "kept"], [keys["kept"]])

    def test_S104_the_notes_are_recorded_when_they_change_and_only_then(self):
        d = project(NOTED)
        for _ in range(2):
            self.assertEqual(wf3(d, "run", "analysis.py"), (0, "20.0\n", ""))
        self.assertEqual(self.notes(d), [{
            "script": "Average order value for the pilot.",
            "fns": {"clean": "Drop test orders.", "mean_of": "The plain average."},
            "names": {"MIN_AMOUNT": "orders under this amount are test orders", "kept": "what is left after the test orders are gone"}}])
        # a comment written for a tool is no note: `mean` has none
        write(d, "analysis.py", NOTED.replace("# what is left after the test orders are gone\n", "").replace('"""The plain average."""', '"""The mean."""'))
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "20.0\n", ""))
        got = self.notes(d)
        self.assertEqual(len(got), 2)
        self.assertEqual(got[1]["fns"]["mean_of"], "The mean.")
        self.assertEqual(got[1]["names"], {"MIN_AMOUNT": "orders under this amount are test orders"})  # a note taken out is gone
        # every note taken out: recorded as none, so no reader shows words the script no longer holds
        write(d, "analysis.py", "X = 2\ny = X * 3\nprint(y)\n")
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "6\n", ""))
        self.assertEqual(self.notes(d)[-1], {})
        rc, out = wf(d, "brief", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("the script says of itself", out)
        self.assertNotIn("the script's own note", out)
        # a script with no words of its own writes no notes at all
        e = project("X = 2\ny = X * 3\nprint(y)\n")
        self.assertEqual(wf3(e, "run", "analysis.py"), (0, "6\n", ""))
        self.assertEqual(self.notes(e), [])

    def test_S105_a_reader_sees_each_note_beside_the_value_it_is_about(self):
        d = project(NOTED)
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "20.0\n", ""))
        rc, out = wf(d, "brief", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("  the script says of itself: Average order value for the pilot.", out)
        self.assertIn("# the script's own note on it, not checked", out)
        self.assertRegex(out, r"  kept +\[10, 20, 30\]  <- MIN_AMOUNT, rows  \(line \d+\)  # what is left after the test orders are gone")
        self.assertRegex(out, r"  mean +20\.0  <- kept  \(line \d+\)  # The plain average\.")  # no comment: its function's docstring
        self.assertIn("MIN_AMOUNT = 5  why: orders under this amount are test orders", out)
        rc, out = wf(d, "show", "analysis.py", "kept")
        self.assertEqual(rc, 0, out)
        self.assertIn("\nnote: what is left after the test orders are gone\n", out)
        # a reworded comment on a setting is shown as it reads now, though the setting itself was recorded once
        write(d, "analysis.py", NOTED.replace("# orders under this amount are test orders", "# under 5 is a test order (pilot team, March)"))
        self.assertEqual(wf3(d, "run", "analysis.py"), (0, "20.0\n", ""))
        self.assertEqual(sum(1 for e in ledger_events(d) if e["t"] == "decide" and e["name"] == "MIN_AMOUNT" and not e.get("cached")), 1)
        rc, out = wf(d, "brief", "analysis.py")
        self.assertIn("MIN_AMOUNT = 5  why: under 5 is a test order (pilot team, March)", out)
        # the page holds the same words: for the script, and for the value
        rc, out = wf(d, "view", "analysis.py")
        self.assertEqual(rc, 0, out)
        page = read(os.path.join(d, "monitor.html"))
        data = json.loads(page.split('<script type="application/json" id="wf-data">')[1].split("</script>")[0])
        self.assertEqual(data["meta"]["doc"], "Average order value for the pilot.")
        self.assertEqual({n["name"]: n.get("doc") for n in data["nodes"].values() if n["kind"] == "step"},
                         {"kept": "what is left after the test orders are gone", "mean": "The plain average."})
        self.assertIn("Author's note", page)

    def test_S106_a_docstring_is_no_part_of_a_verbs_step_either(self):
        src = ('from wf import step\n\n\ndef double(x):\n    """Twice the input."""\n    return x * 2\n\n\n'
               'def plain(x):\n    return x + 1\n\n\na = step(double, 21, name="a")\nb = step(plain, a, name="b")\nprint(b.value)\n')
        d = project(src)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        first = {e["name"]: e["key"] for e in ledger_events(d) if e["t"] == "step"}
        write(d, "analysis.py", src.replace('"""Twice the input."""', '"""Twice the input,\n    as the pricing rule asks."""'))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        again = [e for e in ledger_events(d) if e["t"] == "step" and e["run"] == 2]
        self.assertEqual({e["name"]: e["key"] for e in again}, first)
        self.assertTrue(all(e.get("cached") for e in again))  # nothing was computed again
        write(d, "analysis.py", src.replace("return x * 2", "return x * 3"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        third = {e["name"]: (e["key"], bool(e.get("cached"))) for e in ledger_events(d) if e["t"] == "step" and e["run"] == 3}
        self.assertNotEqual(third["a"][0], first["a"])
        self.assertEqual((third["a"][1], third["b"][1]), (False, False))


if __name__ == "__main__":
    unittest.main()

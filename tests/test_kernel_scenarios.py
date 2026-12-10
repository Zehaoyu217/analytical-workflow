"""S18 to S27 and S69: the kernel's acceptance scenarios (plan section 11), end to end through the CLI.

Run: python -m unittest tests.test_kernel_scenarios        (WF_CMD chooses the wf under test, see tests/helpers.py)
"""
import json, os, signal, statistics, subprocess, sys, time, unittest

from tests.helpers import (HERE, ROOT, copy_demo, edit, ledger_events, state, tmpdir, wf, wf_command, wf_env)


def write(d, name, text):
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def first_line(out):
    return out.strip().splitlines()[0]


def steps(d, name=None, cached=False):
    return [e for e in ledger_events(d) if e["t"] == "step" and bool(e.get("cached")) == cached
            and (name is None or e["name"] == name)]


def wait_for(cond, timeout=20.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


class KernelScenarios(unittest.TestCase):
    def test_S18_ref_key_follows_the_fingerprint(self):
        try:
            import duckdb
        except ImportError:
            self.skipTest("duckdb is not installed")
        d = tmpdir("s18")
        db = os.path.join(d, "sales.duckdb")
        con = duckdb.connect(db)
        con.execute("create table sales(id integer, amount double)")
        con.execute("insert into sales values (1, 10.0), (2, 32.5)")
        con.close()
        write(d, "analysis.py", '''# %% sales, by reference
import duckdb


def table_fp(loc):
    path, table = loc.split(":")
    con = duckdb.connect(path, read_only=True)
    n, total = con.execute("select count(*), sum(amount) from " + table).fetchone()
    con.close()
    return "%d rows, sum %r" % (n, total)


def total(loc):
    """Total sales, read in place."""
    path, table = loc.split(":")
    con = duckdb.connect(path, read_only=True)
    v = con.execute("select sum(amount) from " + table).fetchone()[0]
    con.close()
    return {"total": float(v)}


sales = ref("sales.duckdb:sales", table_fp, name="sales")
t = step(total, sales)
''')
        rc1, out1 = wf(d, "exec", "analysis.py")
        rc2, out2 = wf(d, "exec", "analysis.py")
        con = duckdb.connect(db)
        con.execute("insert into sales values (3, 7.5)")
        con.close()
        rc3, out3 = wf(d, "exec", "analysis.py")
        self.assertEqual((rc1, rc2, rc3), (0, 0, 0), out1 + out2 + out3)
        self.assertIn("1 computed", first_line(out1))
        self.assertIn("0 computed, 1 reused", first_line(out2))
        self.assertIn("1 computed", first_line(out3))
        ev = ledger_events(d)
        refs = [e for e in ev if e["t"] == "ref"]
        self.assertEqual([bool(e.get("cached")) for e in refs], [False, True, False])
        self.assertEqual(refs[0]["key"], refs[1]["key"])
        self.assertNotEqual(refs[0]["key"], refs[2]["key"])
        runs = {e["run"]: e["key"] for e in ev if e["t"] == "step" and e["name"] == "total"}
        self.assertEqual(runs[1], runs[2])
        self.assertNotEqual(runs[2], runs[3])
        st = state(d)
        cur = [n for n in st["nodes"].values() if n["kind"] == "ref" and n["current"]]
        self.assertEqual([(n["location"], n["fingerprint"]) for n in cur], [("sales.duckdb:sales", "3 rows, sum 50.0")])
        tot = [n for n in st["nodes"].values() if n["name"] == "total" and n["current"]][0]
        self.assertEqual(tot["digest"]["value"]["total"], 50.0)
        self.assertEqual([i["key"] for i in tot["inputs"]], [cur[0]["key"]])

    def test_S19_registered_digester_in_report_and_monitor(self):
        d = tmpdir("s19")
        write(d, "analysis.py", '''# %% a fitted line
class Line:
    def __init__(self, a, b):
        self.a, self.b = a, b


register_digester(Line, lambda m: {"type": "line", "slope": m.a, "intercept": m.b})


def fit(n):
    """Fit a line."""
    return Line(2.5, -1.0)


m = step(fit, n=3)
check("slope_positive", m, lambda d: d["slope"] > 0)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("line slope=2.5, intercept=-1", out)
        self.assertIn("ok check slope_positive", out)
        n = [n for n in state(d)["nodes"].values() if n["name"] == "fit"][0]
        self.assertEqual(n["digest"], {"type": "line", "slope": 2.5, "intercept": -1.0})

    def test_S20_registered_serializer_round_trips_and_hash_is_stable(self):
        d = tmpdir("s20")
        write(d, "analysis.py", '''# %% polynomials
import json


class Poly:
    def __init__(self, coefs):
        self.coefs = list(coefs)


register_serializer(Poly, lambda p: json.dumps(p.coefs).encode(), lambda b: Poly(json.loads(b)))


def make(n):
    return Poly(range(1, n + 1))


def evaluate(p, x):
    return {"y": sum(c * x ** i for i, c in enumerate(p.coefs)), "kind": type(p).__name__}


p = step(make, n=3)
y = step(evaluate, p, x=2)
''')
        rc1, out1 = wf(d, "exec", "analysis.py")
        rc2, out2 = wf(d, "exec", "analysis.py", "--cold")  # a second process recomputes and compares the hashes
        self.assertEqual((rc1, rc2), (0, 0), out1 + out2)
        made = steps(d, "make")[0]
        self.assertEqual(made["ser"], "custom:__wf__.Poly")
        with open(os.path.join(d, ".wf", "cache", made["key"] + ".bin"), "rb") as f:
            self.assertEqual(f.read(), b"[1, 2, 3]")
        self.assertEqual(steps(d, "evaluate")[0]["digest"]["value"], {"y": 17, "kind": "Poly"})
        ver = [e for e in ledger_events(d) if e["t"] == "verify"]
        self.assertEqual([(e["name"], e["exact"]) for e in ver], [("make", True), ("evaluate", True)])

    def test_S21_two_runs_at_once(self):
        d = tmpdir("s21")
        write(d, "analysis.py", '''# %% slow
import time


def slow(n):
    time.sleep(1.5)
    return {"n": n}


s = step(slow, n=1)
''')
        lock = os.path.join(d, ".wf", "lock")
        held = lambda: os.path.exists(lock) and os.path.getsize(lock) > 0
        a = subprocess.Popen(wf_command() + ["exec", "analysis.py"], cwd=d, env=wf_env(), text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertTrue(wait_for(held), "the first run never took the lock")
        b = subprocess.Popen(wf_command() + ["exec", "analysis.py"], cwd=d, env=wf_env(), text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out_a, out_b = a.communicate(timeout=120)[0], b.communicate(timeout=120)[0]
        self.assertEqual((a.returncode, b.returncode), (0, 0), out_a + out_b)
        self.assertIn("1 computed", first_line(out_a))
        self.assertIn("0 computed, 1 reused", first_line(out_b))  # the second waited for the first
        # a second writer that cannot wait long enough exits 3 and names the holder
        edit(d, lambda s: s.replace("n=1", "n=2"))
        a = subprocess.Popen(wf_command() + ["exec", "analysis.py"], cwd=d, env=wf_env(), text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertTrue(wait_for(held), "the run never took the lock")
        r = subprocess.run(wf_command() + ["exec", "analysis.py"], cwd=d, env=dict(wf_env(), WF_LOCK_TIMEOUT="0.3"),
                           text=True, capture_output=True, timeout=60)
        a.communicate(timeout=120)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("pid %d: wf exec analysis.py" % a.pid, r.stdout)
        raw = read(os.path.join(d, ".wf", "ledger.jsonl"))
        self.assertTrue(raw.endswith("\n"))
        ev = [json.loads(l) for l in raw.splitlines()]
        self.assertEqual([e["seq"] for e in ev], list(range(1, len(ev) + 1)))
        self.assertEqual([e["run"] for e in ev if e["t"] in ("run_start", "run_end")], [1, 1, 2, 2, 3, 3])
        self.assertEqual([e["run"] for e in ev], sorted(e["run"] for e in ev))  # no interleaving

    def test_S22_killed_run_recovers_and_torn_line_is_repaired(self):
        d = tmpdir("s22")
        write(d, "analysis.py", '''# %% quick
def quick(n):
    return {"n": n}


q = step(quick, n=1)

# %% slow
import time


def slow(q):
    time.sleep(60)
    return {"n": q["n"] + 1}


s = step(slow, q)
''')
        p = subprocess.Popen(wf_command() + ["exec", "analysis.py"], cwd=d, env=wf_env(),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        led = os.path.join(d, ".wf", "ledger.jsonl")
        self.assertTrue(wait_for(lambda: os.path.exists(led) and '"i": 0' in read(led)))
        time.sleep(0.3)  # inside the slow step now
        p.send_signal(signal.SIGKILL)
        p.wait(timeout=30)
        torn = '{"seq": 99, "t": "step", "run": 1, "ts": 1.0, "na'
        with open(led, "a") as f:  # what a kill in the middle of a write leaves behind
            f.write(torn)
        edit(d, lambda s: s.replace("time.sleep(60)", "time.sleep(0)"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("1 computed, 1 reused", first_line(out))
        self.assertIn("repaired the ledger: cut a torn last line of %d bytes" % len(torn), out)
        ev = ledger_events(d)
        rep = [e for e in ev if e["t"] == "repair"]
        self.assertEqual(len(rep), 1)
        self.assertEqual((rep[0]["dropped_bytes"], rep[0]["dropped"]), (len(torn), torn))
        self.assertEqual([e["seq"] for e in ev], list(range(1, len(ev) + 1)))
        self.assertEqual(state(d)["meta"]["status"], "ok")

    def test_S23_local_module_edit_recomputes_dependents(self):
        d = tmpdir("s23")
        write(d, "helpers_mod.py", "def scale(x):\n    return x * 2\n")
        write(d, "analysis.py", '''# %% steps
import helpers_mod
from helpers_mod import scale


def via_module(n):
    return {"v": helpers_mod.scale(n)}


def via_import(n):
    return {"v": scale(n) + 1}


def unrelated(n):
    return {"v": n}


a = step(via_module, n=3)
b = step(via_import, n=3)
c = step(unrelated, n=3)
''')
        rc1, out1 = wf(d, "exec", "analysis.py")
        edit(d, lambda s: s.replace("x * 2", "x * 3 + 0"), name="helpers_mod.py")
        rc2, out2 = wf(d, "exec", "analysis.py")
        self.assertEqual((rc1, rc2), (0, 0), out1 + out2)
        self.assertIn("2 computed, 1 reused", first_line(out2))
        cur = {n["name"]: n for n in state(d)["nodes"].values() if n["current"]}
        self.assertEqual((cur["via_module"]["digest"]["value"]["v"], cur["via_import"]["digest"]["value"]["v"]), (9, 10))
        self.assertIn("mod:helpers_mod", cur["via_module"]["fp"])
        self.assertIn("mod:helpers_mod", cur["via_import"]["fp"])
        self.assertNotIn("mod:helpers_mod", cur["unrelated"]["fp"])

    def test_S24_literal_file_path_is_an_undeclared_input(self):
        d = tmpdir("s24")
        write(d, "data.csv", "x\n1\n2\n")
        write(d, "analysis.py", '''# %% load
import pandas as pd


def load():
    return pd.read_csv("data.csv")


t = step(load)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn('warning: undeclared input: load reads "data.csv" by a literal path', out)
        self.assertTrue(any("data.csv" in w for w in steps(d, "load")[0]["warnings"]))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertLessEqual(len(out.strip().splitlines()), 4, out)  # said once, when the step ran
        self.assertNotIn("warning", out)

    def test_S25_large_ledger_stays_fast(self):
        d = tmpdir("s25")
        r = subprocess.run([sys.executable, os.path.join(HERE, "fixtures", "large", "make_large.py"), d],
                           text=True, capture_output=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])

        def timed(*args):
            t0 = time.perf_counter()
            rc, out = wf(d, *args)
            return time.perf_counter() - t0, rc, out

        start = statistics.median(timed("--version")[0] for _ in range(3))
        ex = [timed("exec", "analysis.py") for _ in range(3)]
        vw = [timed("view", "analysis.py") for _ in range(3)]
        t_ex, t_vw = statistics.median(x[0] for x in ex), statistics.median(x[0] for x in vw)
        rc, out = ex[-1][1], ex[-1][2]
        self.assertEqual(rc, 0, out)
        self.assertIn("0 computed", first_line(out))
        self.assertLessEqual(len(out.strip().splitlines()), 4, out)
        st = state(d)
        self.assertGreaterEqual(len(st["events"]), 20000)
        self.assertGreaterEqual(len(st["nodes"]), 1000)
        print("\nS25: %d events, %d nodes; startup %.2fs, unchanged exec %.2fs, view %.2fs"
              % (len(st["events"]), len(st["nodes"]), start, t_ex, t_vw))
        self.assertLess(t_ex - start, 2.0)
        self.assertLess(t_vw - start, 3.0)

    def test_S26_apply_a_valid_and_an_invalid_patch(self):
        d = copy_demo()
        sha = state(d)["meta"]["script_sha"]
        script = os.path.join(d, "analysis.py")
        with open(script, encoding="utf-8") as f:
            before = f.read()
        head = {"wf_patch": 2, "script": "analysis.py", "script_sha": sha, "title": "checks added from the monitor"}
        bad = dict(head, checks=[{"form": "rows", "name": "join_keeps_rows", "on": "nope", "n": 1},
                                 {"form": "python", "name": "x", "on": "panel", "src": "import os"}])
        good = dict(head, checks=[{"form": "rows", "name": "panel_has_rows", "on": "panel", "n": 1}])
        pd = tmpdir("patch")
        for name, p in (("bad.json", bad), ("good.json", good)):
            write(pd, name, json.dumps(p))
        rc, out = wf(d, "apply", "analysis.py", os.path.join(pd, "bad.json"))
        with open(script, encoding="utf-8") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual(rc, 1, out)
        for why in ("not applied", "check 1: a check named 'join_keeps_rows' is already in the script",
                    'check 1: on "nope" is not the var of a current recorded result', "check 2: the form must be one of"):
            self.assertIn(why, out)
        rc, out = wf(d, "apply", "analysis.py", os.path.join(pd, "good.json"))
        self.assertEqual(rc, 0, out)
        with open(script, encoding="utf-8") as f:
            self.assertEqual(f.read(), before + '\n\n# %% checks added from the monitor\ncheck("panel_has_rows", panel, lambda d: d["rows"] >= 1)\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("ok check panel_has_rows", out)
        self.assertTrue({c["name"]: c for c in state(d)["checks"]}["panel_has_rows"]["ok"])
        rc, out = wf(d, "apply", "analysis.py", os.path.join(pd, "good.json"))  # the script changed: now stale
        self.assertEqual(rc, 1, out)
        self.assertIn("the script changed after the patch was made", out)

    def test_S27_for_loops_over_literal_lists_in_the_plan(self):
        d = tmpdir("s27")
        write(d, "analysis.py", '''# %% helpers
def est(spec):
    """Estimate one specification."""
    return {"spec": spec}


def score(r, k):
    """Score a fit."""
    return {"k": k}

# %% loops
fits = {}
for s in ["naive", "adjusted", "ancova"]:
    fits[s] = step(est, spec=s, name="est_" + s)
scores = []
for k in range(2):
    scores.append(step(score, fits["ancova"], k=k, name="score_%d" % k))
for s in ("naive", "ancova"):
    check("has_" + s, fits[s], lambda d: d["spec"] != "")
''')
        rc, out = wf(d, "plan", "analysis.py")
        self.assertEqual(rc, 0, out)
        pl = state(d)["plan"]
        ids = ["fits[naive]", "fits[adjusted]", "fits[ancova]", "scores[0]", "scores[1]"]
        self.assertEqual([n["id"] for n in pl["nodes"]], ids)
        self.assertEqual([n["label"] for n in pl["nodes"]], ["est_naive", "est_adjusted", "est_ancova", "score_0", "score_1"])
        self.assertFalse(any(n["dynamic"] for n in pl["nodes"]))
        self.assertEqual(pl["nodes"][3]["inputs"], ["fits[ancova]"])
        self.assertEqual([(c["name"], c["on"]) for c in pl["checks"]], [("has_naive", ["fits[naive]"]), ("has_ancova", ["fits[ancova]"])])
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertEqual([e["var"] for e in steps(d)], ids)  # the run records the same variables at the call site

    def test_S69_log_kind_takes_only_the_event_types(self):
        with open(os.path.join(ROOT, "contracts", "ledger.schema.json"), encoding="utf-8") as f:
            kinds = list(dict.fromkeys(ev["properties"]["t"]["const"] for ev in json.load(f)["anyOf"]))
        self.assertEqual(kinds, ["run_start", "run_end", "cell", "step", "verify", "decide", "count", "ref", "check",
                                 "claim", "review", "peek", "repair"])  # the table of plan 4.3, in its order
        d = tmpdir("s69")
        write(d, "analysis.py", '# %% one\ndef one():\n    return {"x": 1}\n\nr = step(one)\n'
                                'check("x_is_one", r, lambda d: d["x"] == 1)\n')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        before = read(os.path.join(d, ".wf", "ledger.jsonl"))
        for bad in ("bogus", "steps", "STEP", ""):  # no event can have it: name the kinds, in find's wording (S62)
            rc, out = wf(d, "log", "analysis.py", "--kind", bad)
            self.assertEqual((rc, out.strip()), (1, "--kind is one of %s, not '%s'" % (", ".join(kinds), bad)))
        rc, out = wf(d, "log", "analysis.py", "--kind", "a\nb\x1b[2J" + "x" * 200)  # printed on one line, escaped and cut
        self.assertEqual((rc, len(out.strip().splitlines())), (1, 1), out)
        self.assertIn("not 'a\\nb\\x1b[2J", out)
        self.assertLess(len(out), 400)
        for kind in kinds:  # every type of 4.3 is taken; one that no event has answers as before, exit 0
            rc, out = wf(d, "log", "analysis.py", "--kind", kind)
            got = {l.split()[3] for l in out.splitlines() if l != "no event matches"}
            self.assertEqual((rc, got or {kind}), (0, {kind}), out)
        self.assertEqual(wf(d, "log", "analysis.py", "--kind", "peek"), (0, "no event matches\n"))
        self.assertEqual(len(wf(d, "log", "analysis.py", "--kind", "check")[1].splitlines()), 1)
        rc, out = wf(d, "log", "--help")
        self.assertEqual(rc, 0, out)
        self.assertIn("one event type: " + ", ".join(kinds), " ".join(out.split()))  # the help prints the same list
        self.assertEqual(read(os.path.join(d, ".wf", "ledger.jsonl")), before)  # log only reads


if __name__ == "__main__":
    unittest.main()

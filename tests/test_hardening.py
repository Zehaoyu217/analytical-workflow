"""A2: the kernel after the adversarial verification of phases 1 and 2. One test per hardening item, each
reproducing the verifier's attack end to end through the CLI and asserting the rule (contracts/README.md).

Run: python -m unittest tests.test_hardening
"""
import json, os, random, re, shlex, shutil, statistics, subprocess, sys, unittest

from tests.helpers import ROOT, ledger_events, needs, run_notebook, state, tmpdir, wf, wf_command, wf_env
from tests.schemacheck import errors

LEDGER = json.load(open(os.path.join(ROOT, "contracts", "ledger.schema.json")))
ISLAND = json.load(open(os.path.join(ROOT, "contracts", "island.schema.json")))
# the kernel's own _log, from the script: what a script that tries to write the ledger itself would reach
LOG = 'import sys\n_log = getattr(sys.modules.get("wf.ledger"), "_log", None) or sys.modules["wf"]._log\n'


def write(d, name, text):
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def project(text, name="analysis.py"):
    d = tmpdir("a2")
    write(d, name, text)
    return d


def computed(d, run=None):
    ev = ledger_events(d)
    run = max(e["run"] for e in ev) if run is None else run
    return sorted(e["name"] for e in ev if e["t"] == "step" and e["run"] == run and not e.get("cached"))


def checks(d):
    return {c["name"]: c for c in state(d)["checks"]}


class Hardening(unittest.TestCase):
    def assertLedgerValid(self, d):
        for e in ledger_events(d):
            self.assertEqual(errors(e, LEDGER), [], "event %s" % e)

    def assertClean(self, out):
        self.assertNotIn("Traceback", out)

    # 1 --------------------------------------------------------------------------------------------------------------
    def test_01_apply_writes_each_form_as_the_composer_does(self):
        d = project('''# %% data
def load():
    return {"rows": 5, "nulls": 0, "max_smd": 0.05}


raw = step(load)
res = {"k": step(load, name="load2")}
x = [step(load, name="load3")]
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        script = os.path.join(d, "analysis.py")
        before = read(script)
        # (check, the line the monitor's composer writes for it: TPL in wf/monitor.template.html)
        forms = [({"form": "rows", "name": "c_rows", "on": "raw", "n": 3}, 'check("c_rows", raw, lambda d: d["rows"] >= 3)'),
                 ({"form": "nulls", "name": "c_nulls", "on": "res[k]"}, 'check("c_nulls", res["k"], lambda d: d["nulls"] == 0)'),
                 ({"form": "field", "name": "c_field", "on": "x[0]", "field": "max_smd", "op": "<", "value": "0.1"},
                  'check("c_field", x[0], lambda d: d["max_smd"] < 0.1)'),
                 ({"form": "keep", "name": "c_keep", "on": "raw", "other": "res[k]"}, 'check_rows("c_keep", raw, res["k"])'),
                 ({"form": "budget", "name": "c_budget", "on": "raw"}, 'check_budget("c_budget", raw)'),
                 ({"form": "notfrom", "name": "c_notfrom", "on": "raw", "other": "x[0]"},
                  'check_lineage("c_notfrom", raw, must_not=[x[0]])'),
                 ({"form": "from", "name": "c_from", "on": "raw", "fn": "load"}, 'check_lineage("c_from", raw, must=["load"])'),
                 ({"form": "reviewed", "name": "c_reviewed", "on": "raw"}, 'check_reviewed("c_reviewed", raw)'),
                 ({"form": "conf", "name": "c_conf", "on": "raw"}, 'check_confirmatory("c_conf", raw)')]
        cks, want = [c for c, _ in forms], [line for _, line in forms]
        for c, line in forms:  # with blocking, as the composer does it: ", blocking=True" before the last parenthesis
            cks.append(dict(c, name=c["name"] + "_b", blocking=True))
            want.append(line.replace('"%s"' % c["name"], '"%s_b"' % c["name"])[:-1] + ", blocking=True)")
        rc, out = wf(d, "apply", "analysis.py", patch_file(state(d)["meta"]["script_sha"], cks))
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(script), before + "\n\n# %% checks added from the monitor\n" + "\n".join(want) + "\n")
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        ck = {n: c for n, c in checks(d).items() if n.startswith("c_")}
        self.assertEqual(len(ck), 18)
        self.assertEqual(sorted(n for n in ck if ck[n]["ok"] and not n.endswith("_b")),
                         ["c_budget", "c_field", "c_keep", "c_notfrom", "c_nulls", "c_rows"])
        self.assertTrue(all(ck[n]["blocking"] == n.endswith("_b") for n in ck))

    # 2 --------------------------------------------------------------------------------------------------------------
    def test_02_same_named_checks_and_claims_are_numbered(self):
        d = project('''# %% tables
def mk(n):
    return {"rows": n}


ts = [step(mk, n=n, name="t%d" % n) for n in (3, 0, 2)]
for t in ts:
    check("nonempty", t, lambda d: d["rows"] > 0, blocking=True)
for t in ts:
    claim("size", "{t.rows} rows", t=t)
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL check nonempty#2", out)
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
        ck = checks(d)
        self.assertEqual([(n, ck[n]["ok"]) for n in ("nonempty", "nonempty#2", "nonempty#3")],
                         [("nonempty", True), ("nonempty#2", False), ("nonempty#3", True)])
        self.assertEqual(sorted(c["name"] for c in state(d)["claims"]), ["size", "size#2", "size#3"])
        rc, out = wf(d, "exec", "analysis.py")  # the same names on an unchanged rerun: nothing new to say
        self.assertEqual(rc, 0, out)
        self.assertLessEqual(len(out.strip().splitlines()), 4, out)
        self.assertEqual(sorted(checks(d)), ["nonempty", "nonempty#2", "nonempty#3"])
        self.assertLedgerValid(d)

    # 3 --------------------------------------------------------------------------------------------------------------
    def test_03_one_bad_call_never_breaks_the_commands(self):
        d = project('''# %% data
def mk():
    return {"v": 1}


raw = step(mk)
r2 = step(mk, name=7)
dd = decide(5, {"a": 1})

# %% checks
check("c_empty", [], lambda: True)
check(3, raw, lambda d: d["v"] == 1)
check("c_raises", raw, lambda d: d["missing"] > 0, blocking=True)
check_rows("c_rows", raw, raw)
check("c_scratch", [1, 2], lambda a, b: True)
check_lineage("c_lin", raw, must_not=raw)
check_lineage("c_lin_bad", raw, must_not=[1])
check("c_kind", raw, lambda d: True, kind="vibes")
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertLedgerValid(d)
        ck = checks(d)
        self.assertIn("empty", ck["c_empty"]["detail"])
        self.assertEqual(ck["c_empty"]["on"], ["0" * 32])
        self.assertTrue(ck["3"]["ok"])
        self.assertFalse(ck["c_raises"]["ok"])
        self.assertIn("KeyError", ck["c_raises"]["detail"])
        self.assertIn("row count", ck["c_rows"]["detail"])
        self.assertIn("on[0] is a int, not a recorded result", ck["c_scratch"]["detail"])
        self.assertTrue(ck["c_lin"]["ok"])
        self.assertIn("must_not[0] is a int", ck["c_lin_bad"]["detail"])
        self.assertEqual(ck["c_kind"]["kind"], "contract")
        names = {n["name"] for n in state(d)["nodes"].values()}
        self.assertTrue({"7", "5"} <= names, names)
        # a claim with no result, or of an unknown kind, stops at the call and writes nothing
        for bad, why in (('claim("x", "no numbers here")', "cites no recorded result"),
                         ('claim("y", "{r.v}", kind="boast", r=raw)', "kind must be one of")):
            with open(os.path.join(d, "analysis.py"), "a") as f:
                f.write("\n# %% claim\n" + bad + "\n")
            n0 = len(ledger_events(d))
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual(rc, 1, out)
            self.assertIn(why, out)
            self.assertFalse([e for e in ledger_events(d)[n0:] if e["t"] == "claim"])
            write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace("\n# %% claim\n" + bad + "\n", ""))
        # events an older build wrote for such calls: every command still reads the ledger
        ev = ledger_events(d)
        s, r = ev[-1]["seq"], ev[-1]["run"]
        old = [{"seq": s + 1, "t": "check", "run": r, "ts": 1.0, "name": 9, "on": [], "ok": False, "kind": "contract",
                "blocking": True, "src": "x", "ident": "ab" * 16},
               {"seq": s + 2, "t": "claim", "run": r, "ts": 1.0, "name": 4, "kind": "boast", "template": "t", "text": "t",
                "parts": [{"t": "t"}], "primary": None, "evidence": [], "ident": "cd" * 16},
               {"seq": s + 3, "t": "decide", "run": r, "ts": 1.0, "key": "ef" * 16, "name": 11, "value": 1,
                "digest": {"type": "scalar", "value": 1}, "out": "12" * 16}]
        with open(os.path.join(d, ".wf", "ledger.jsonl"), "a") as f:
            f.write("".join(json.dumps(e) + "\n" for e in old))
        for cmd in (["status", "analysis.py"], ["view", "analysis.py"], ["log", "analysis.py"], ["submit", "analysis.py"],
                    ["export", "analysis.py", "--target", "*", "-o", os.path.join(tmpdir("nb"), "x.ipynb")]):
            rc, out = wf(d, *cmd)
            self.assertClean(out)
            if cmd[0] == "export":  # A3: the last run ran the claim cell that was removed since, so export says rerun
                self.assertEqual(rc, 1, out)
                self.assertIn("the script lost cells since the last run: rerun it before exporting", out)
                continue
            self.assertIn(rc, (0, 2), " ".join(cmd) + "\n" + out)
        self.assertEqual(errors(state(d), ISLAND), [])
        self.assertTrue(any("normalised" in x for x in state(d)["integrity"]))

    # 4 --------------------------------------------------------------------------------------------------------------
    def test_04_claims_take_only_issued_handles_and_the_recorded_digest(self):
        d = project('''# %% data
def mk():
    return {"mean": 1.5}


raw = step(mk)

# %% forgeries
fake = Handle(raw.key, "fake", "step", raw.out, {"type": "record", "value": {"mean": 99}})


class H2(Handle):
    pass


sub = H2(raw.key, "sub", "step", raw.out, {"type": "record", "value": {"mean": 99}})
refused = []
for h in (fake, sub):
    for call in (lambda: claim("forged", "mean {r.mean}", r=h), lambda: step(lambda x: x, h, name="forged_step")):
        try:
            call()
        except Exception:
            refused.append(1)
print("refused", len(refused))
check("forged_check", fake, lambda d: True)
raw.d["mean"] = 99
raw.digest["value"]["mean"] = 99
claim("real", "the mean is {r.mean}", r=raw)
claim("handwritten", "the mean is {r.mean} for 95% of rows", r=raw)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertLedgerValid(d)
        ev = ledger_events(d)
        self.assertIn("refused 4", [e for e in ev if e["t"] == "cell" and e["i"] == 1][0]["stdout"])
        self.assertFalse([e for e in ev if e.get("name") in ("forged", "forged_step")])
        self.assertFalse(checks(d)["forged_check"]["ok"])
        cl = {c["name"]: c for c in state(d)["claims"]}
        self.assertEqual(cl["real"]["text"], "the mean is 1.5")
        hw = [e for e in ev if e["t"] == "claim" and e["name"] == "handwritten"][0]
        self.assertFalse(hw.get("warnings"))  # 95% repeats no cited value: a label, no warning (S73)
        self.assertNotIn("warning: the template", out)
        self.assertIn("\n  95%  <- typed in the template, not filled from a result\n",
                      wf(d, "why", "analysis.py", "claim:handwritten")[1])  # the reader still sees it was typed
        # a claim an older kernel recorded from a forged handle: its citation is dropped, and every command still works
        s = ev[-1]["seq"]
        with open(os.path.join(d, ".wf", "ledger.jsonl"), "a") as f:
            f.write(json.dumps({"seq": s + 1, "t": "claim", "run": 1, "ts": 1.0, "cell": 1, "name": "forged", "kind": "finding",
                                "template": "m {f.mean}", "text": "m 99", "primary": "ab" * 16, "evidence": ["ab" * 16],
                                "parts": [{"t": "m "}, {"t": "99", "ref": "f", "path": "mean", "key": "ab" * 16}],
                                "ident": "cd" * 16}) + "\n")
        for cmd in (["view", "analysis.py"], ["why", "analysis.py", "forged"], ["status", "analysis.py"]):
            rc, out = wf(d, *cmd)
            self.assertEqual(rc, 0, out)
            self.assertClean(out)
        self.assertIn("the citation is dropped", out)

    # 5 --------------------------------------------------------------------------------------------------------------
    def test_05_decide_passes_what_the_ledger_records(self):
        d = project('''# %% plan
v = {"k": 1, 3: "x"}
plan = decide("plan", v)
v["k"] = 2


def use(p):
    return {"k": p["k"], "keys": sorted(p)}


u = step(use, plan)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        ev = ledger_events(d)
        self.assertEqual([e["value"] for e in ev if e["t"] == "decide"], [{"k": 1, "3": "x"}])
        self.assertEqual([e["digest"]["value"] for e in ev if e["t"] == "step"], [{"k": 1, "keys": ["3", "k"]}])

    # 6 --------------------------------------------------------------------------------------------------------------
    def test_06_overrides_take_the_scripts_numeric_type(self):
        d = project('''# %% choices
q = decide("q", 0.5)
n = decide("n", 3)
flag = decide("flag", True)


def show(q, n, flag):
    return {"q": q, "qt": type(q).__name__, "n": n, "nt": type(n).__name__, "ft": type(flag).__name__}


s = step(show, q, n, flag)
claim("shown", "q is {s.q}", s=s)
''')
        rc, out = wf(d, "exec", "analysis.py", "--set", "q=1", "--set", "n=2.0", "--set", "flag=1")
        self.assertEqual(rc, 0, out)
        v = [e for e in ledger_events(d) if e["t"] == "step"][-1]["digest"]["value"]
        self.assertEqual((v["q"], v["qt"], v["n"], v["nt"], v["ft"]), (1.0, "float", 2, "int", "int"))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        p = os.path.join(tmpdir("nb"), "o.ipynb")
        for sets in (("q=1.0", "n=2"), ("q=1", "n=2.0")):  # the page cannot tell 1 from 1.0: both give one notebook line
            rc, out = wf(d, "export", "analysis.py", "--target", "shown", "-o", p, "--set", sets[0], "--set", sets[1])
            self.assertEqual(rc, 0, out)
            md = "".join(json.loads(read(p))["cells"][0]["source"])
            self.assertIn('**Overrides in effect:** `{"q":1,"n":2}`', md)
            rc, out = run_notebook(p)
            self.assertEqual(rc, 0, out)
            self.assertIn("decision q overridden -> 1.0", out)
            self.assertIn("decision n overridden -> 2\n", out)
        rc, out = wf(d, "export", "analysis.py", "--target", "shown", "-o", p, "--set", "q=1e-07", "--set", "n=1e21")
        self.assertIn('`{"q":1e-7,"n":1e+21}`', "".join(json.loads(read(p))["cells"][0]["source"]))

    # 7 --------------------------------------------------------------------------------------------------------------
    def test_07_a_warned_look_cell_is_never_skipped(self):
        d = project('''# %% a
X0 = 1

# %% bind where name analysis cannot see
globals()["Y"] = 5

# %% use


def f(y):
    return {"y": y}


r = step(f, Y)
''')
        for _ in range(2):
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual(rc, 0, out)
        self.assertEqual(state(d)["cells"][1]["kind"], "look")

    # 8 --------------------------------------------------------------------------------------------------------------
    def test_08_fingerprints_see_defaults_closures_partials_methods_data_and_sets(self):
        d = project('''# %% steps
import functools
import numpy as np

SCALE = np.array([1.0, 2.0])
SET = {"alpha", "beta", "gamma", "delta"}


def base(x, k=2):
    return {"v": float((SCALE * x).sum()) * k}


def make(m):
    def inner(x):
        return {"v": x * m}
    return inner


class Model:
    def __init__(self, w):
        self.w = w

    def run(self, x):
        return {"v": x * self.w}


def size(s):
    return {"n": len(s)}


r1 = step(base, 1)
r2 = step(make(3), 2, name="closure")
r3 = step(functools.partial(base, k=5), 1, name="partial")
r4 = step(Model(4).run, 1, name="method")
r5 = step(size, SET, name="setparam")
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        self.assertEqual(computed(d), ["base", "closure", "method", "partial", "setparam"])
        rc, out = wf(d, "exec", "analysis.py")  # another process, another string hash seed: the set gives the same key
        self.assertEqual((rc, computed(d)), (0, []), out)
        for old, new, want in (("[1.0, 2.0]", "[1.0, 3.0]", ["base", "partial"]), ("k=2)", "k=3)", ["base", "partial"]),
                               ("make(3)", "make(4)", ["closure"]), ("Model(4)", "Model(5)", ["method"])):
            write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace(old, new))
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual((rc, computed(d)), (0, want), old + " -> " + new + "\n" + out)
        # a module outside the script's folder that is not an installed package (a helper in a skill's folder) is the
        # analysis's own code too: an edit to it recomputes what used it, and nothing needs saying
        ext = tmpdir("ext")
        write(ext, "extmod.py", "def f(x):\n    return x + 1\n")
        d2 = project('''# %% external
import sys
sys.path.insert(0, %r)
import extmod


def g(x):
    return {"v": extmod.f(x)}


r = step(g, 1)
''' % ext)
        rc, out = wf(d2, "exec", "analysis.py")
        self.assertEqual((rc, computed(d2)), (0, ["g"]), out)
        self.assertNotIn("extmod", out)
        self.assertEqual(sum([e.get("warnings") or [] for e in ledger_events(d2) if e["t"] == "step"], []), [])
        self.assertEqual((wf(d2, "exec", "analysis.py")[0], computed(d2)), (0, []))
        write(ext, "extmod.py", "def f(x):\n    return x + 2\n")
        rc, out = wf(d2, "exec", "analysis.py")
        self.assertEqual((rc, computed(d2)), (0, ["g"]), out)

    # 9 --------------------------------------------------------------------------------------------------------------
    def test_09_a_handle_read_through_a_global_is_an_input(self):
        d = project('''# %% holdout
def split():
    return {"mean": 2.0}


hold = step(split, protect=True, budget=1)

# %% uses


def use():
    return {"m": hold.value["mean"]}


def use2():
    return {"m": hold.value["mean"] * 2}


u = step(use)
u2 = step(use2)
check_budget("budget", hold)
check_lineage("not_from_holdout", u, must_not=[hold])
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("use reads split through the global hold; pass it to the step as an argument instead", out)
        ev = ledger_events(d)
        hk = [e["key"] for e in ev if e["t"] == "step" and e["name"] == "split"][0]
        use = [e for e in ev if e["t"] == "step" and e["name"] == "use"][0]
        self.assertEqual(use["inputs"], [{"key": hk, "arg": "global:hold"}])
        self.assertFalse([e for e in ev if e["t"] == "peek"])
        ck = checks(d)
        self.assertFalse(ck["budget"]["ok"])
        self.assertEqual(ck["budget"]["detail"], "2 of 1 uses")
        self.assertFalse(ck["not_from_holdout"]["ok"])
        self.assertLedgerValid(d)

    # 10 -------------------------------------------------------------------------------------------------------------
    def test_10_submit_recomputes_the_gates_and_distrusts_written_events(self):
        script = '''# %% data
def mk():
    return {"v": 1}


raw = step(mk)
check_reviewed("reviewed", raw, blocking=True)
'''
        # a check event the script writes itself, saying the review passed
        d = project(script + LOG + '''_log("check", name="reviewed", on=[raw.key], ok=True, kind="review", blocking=True,
     src="reviewed(mk)", ident="ab" * 16, args={"helper": "check_reviewed"})
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("refused: check reviewed: the ledger records a pass, but recomputed from the ledger it fails", out)
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("no review recorded for this version", out)
        # a review the running script writes is ignored, and reported
        d = project(LOG + '''# %% data
def mk():
    return {"v": 1}


raw = step(mk)
_log("review", key=raw.key, name="mk", verdict="ok", by="the script")
check_reviewed("reviewed", raw, blocking=True)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertIn("written while run 1 was running", out)
        self.assertFalse(checks(d)["reviewed"]["ok"])
        self.assertEqual(state(d)["reviews"], [])
        self.assertTrue(any("not by wf review; it is ignored" in x for x in state(d)["integrity"]))
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
        # a pass appended to the ledger by hand; and a seq that goes backwards
        d = project(script)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        led = os.path.join(d, ".wf", "ledger.jsonl")
        ev = ledger_events(d)
        forged = dict([e for e in ev if e["t"] == "check"][0], seq=ev[-1]["seq"] + 1, ok=True)
        forged.pop("cached", None)
        with open(led, "a") as f:
            f.write(json.dumps(forged) + "\n")
        self.assertEqual(wf(d, "view", "analysis.py")[0], 0)
        self.assertTrue(checks(d)["reviewed"]["ok"])
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("the ledger records a pass, but recomputed from the ledger it fails", out)
        rc, out = wf(d, "review", "analysis.py", "mk", "--ok", "--by", "owner")
        rc, out = wf(d, "exec", "analysis.py")
        # A3 (contracts section 15): the forged pass is an event of run 1 after run 1's run_end, so the ledger stays
        # refused after later runs too (before A3 this submit passed once the gate held again)
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("of run 1 comes after that run's run_end", out)
        with open(led, "a") as f:
            f.write(json.dumps({"seq": 2, "t": "peek", "run": 1, "ts": 1.0, "key": forged["on"][0], "name": "mk"}) + "\n")
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("seq 2 follows seq", out)
        self.assertIn("seq 2 follows seq", wf(d, "status", "analysis.py")[1])

    # 11 -------------------------------------------------------------------------------------------------------------
    def test_11_big_integers_in_decisions_reach_the_page_exactly(self):
        d = project('''# %% ids
big = decide("big", {"id": 1152921504606847005, "small": 7})


def use(b):
    return {"id": b["id"]}


u = step(use, big)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        st = state(d)
        dec = [n for n in st["nodes"].values() if n["kind"] == "decision"][0]
        self.assertEqual(dec["value"], {"id": "1152921504606847005", "small": 7})
        self.assertEqual(st["decisions"][0]["history"][0]["value"], {"id": "1152921504606847005", "small": 7})
        dv = [e for e in ledger_events(d) if e["t"] == "decide"][0]
        self.assertEqual(dv["value"]["id"], 1152921504606847005)  # the ledger keeps the number

    # 12 -------------------------------------------------------------------------------------------------------------
    def test_12_status_at_a_position_and_the_event_log(self):
        d = project('''# %% steps
def mk(n):
    return {"n": n}


rs = [step(mk, n=i, name="r%d" % i) for i in range(20)]
check("first", rs[0], lambda d: d["n"] == 0)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        end1 = [e for e in ledger_events(d) if e["t"] == "run_end"][0]["seq"]
        write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace("range(20)", "range(22)"))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, out = wf(d, "status", "analysis.py", "--at", str(end1))
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.splitlines()[0], "analysis.py: 1 runs, last ok (as of event %d)" % end1)
        self.assertIn("results 20 (+0 dead ends, 0 failed)", out)
        self.assertIn("results 22", wf(d, "status", "analysis.py")[1])
        rc, out = wf(d, "log", "analysis.py")
        lines = out.strip().splitlines()
        self.assertEqual(rc, 0, out)
        self.assertLessEqual(len(lines), 30)
        self.assertIn("events match; the last 29 follow. Narrow with --from K, --to K or --kind", lines[0])
        rc, out = wf(d, "log", "analysis.py", "--kind", "check")
        self.assertEqual([l.split()[3] for l in out.strip().splitlines()], ["check", "check"])
        rc, out = wf(d, "log", "analysis.py", "--from", "1", "--to", "3")
        self.assertEqual([int(l.split()[0]) for l in out.strip().splitlines()], [1, 2, 3])

    # 13 -------------------------------------------------------------------------------------------------------------
    def test_13_small_things(self):
        d = project('''# %% steps
import warnings


def noisy(n):
    for i in range(3):
        warnings.warn("careful %d" % i)
    return {"n": n}


q = decide("q", 1)
a = step(noisy, n=1)
b = step(noisy, n=1)
''')
        rc, out = wf(d, "exec", "analysis.py", "--set", "nosuch=1")
        self.assertEqual(rc, 0, out)
        self.assertIn("warning: override nosuch names no decision this run made", out)
        self.assertIn("3 warnings, first: UserWarning: careful 0", out)
        self.assertNotIn("UserWarning: careful 1", out)
        self.assertIn("warning: step noisy has the same key as an earlier call in this run", out)
        st = [e for e in ledger_events(d) if e["t"] == "step" and not e.get("cached")][0]
        self.assertIn("python warning: UserWarning: careful 2", st["warnings"])
        self.assertLedgerValid(d)
        # a damaged middle line: one line and exit 1 from every command, no traceback
        led = os.path.join(d, ".wf", "ledger.jsonl")
        lines = read(led).splitlines(True)
        lines[1] = lines[1][:20] + "\n"
        write(os.path.dirname(led), "ledger.jsonl", "".join(lines))
        for cmd in (["exec", "analysis.py"], ["status", "analysis.py"], ["view", "analysis.py"], ["log", "analysis.py"],
                    ["submit", "analysis.py"], ["why", "analysis.py", "q"]):
            rc, out = wf(d, *cmd)
            self.assertEqual(rc, 1, out)
            self.assertClean(out)
            self.assertEqual(len(out.strip().splitlines()), 1, out)
            self.assertIn("ledger line 2 does not parse", out)

    # 14 -------------------------------------------------------------------------------------------------------------
    def test_14_wf_beside_the_script_is_never_a_local_module(self):
        d = project('''# %% step
def kind_of(x):
    return {"handle": isinstance(x, Handle), "verb": check.__name__}


r = step(kind_of, 1)
''')
        shutil.copytree(os.path.join(ROOT, "wf"), os.path.join(d, "wf"), ignore=shutil.ignore_patterns("__pycache__"))
        env = dict(os.environ, PYTHONPATH=d)
        run = lambda: subprocess.run([sys.executable, "-m", "wf", "exec", "analysis.py"], cwd=d, env=env, text=True,
                                     capture_output=True, timeout=300)
        r = run()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(d, "wf", "kernel.py"), "a") as f:
            f.write("\n# an upgrade of wf\n")
        r = run()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 computed", r.stdout.splitlines()[0])
        fp = [e for e in ledger_events(d) if e["t"] == "step" and not e.get("cached")][0]["fp"]
        self.assertFalse([k for k in fp if k.startswith("mod:")], fp)

    # 15 -------------------------------------------------------------------------------------------------------------
    def test_15_two_scripts_in_one_folder_are_named(self):
        d = project('# %% a\ndef f():\n    return {"a": 1}\n\n\nx = step(f)\n', "a.py")
        write(d, "b.py", '# %% b\ndef g():\n    return {"b": 1}\n\n\ny = step(g)\n')
        self.assertEqual(wf(d, "exec", "a.py")[0], 0)
        rc, out = wf(d, "exec", "b.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("warning: the previous run in this folder was a.py", out)
        self.assertNotIn("previous run", wf(d, "exec", "b.py")[1])

    # 16 -------------------------------------------------------------------------------------------------------------
    def test_16_a_failing_step_names_the_line(self):
        d = project('''# %% broken
def broken(n):
    d = {"a": n}
    return d["nope"]


b = step(broken, 1)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("""KeyError: 'nope' (at cell 0 line 3: return d["nope"])""", out)
        err = [e for e in ledger_events(d) if e["t"] == "step"][0]["error"]
        self.assertTrue(err.endswith("""(at cell 0 line 3: return d["nope"])"""), err)


def patch_file(sha, checks, title="checks added from the monitor", **extra):
    """A wf_patch 2 file (contracts/README.md section 11); extra keys replace or add to the top level."""
    d = tmpdir("patch")
    with open(os.path.join(d, "p.json"), "w", encoding="utf-8") as f:
        json.dump(dict({"wf_patch": 2, "script": "analysis.py", "script_sha": sha, "title": title, "checks": checks},
                       **extra), f)
    return os.path.join(d, "p.json")


def append_events(d, evs):
    with open(os.path.join(d, ".wf", "ledger.jsonl"), "a", encoding="utf-8") as f:
        f.write("".join(json.dumps(e) + "\n" for e in evs))


def rewrite_events(d, evs):
    with open(os.path.join(d, ".wf", "ledger.jsonl"), "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(e) + "\n" for e in evs))


class SecondRound(unittest.TestCase):
    """A3: the second adversarial round, kernel side. One test per item of the work package, in its order."""

    def assertClean(self, out):
        self.assertNotIn("Traceback", out)

    # A3 1 -----------------------------------------------------------------------------------------------------------
    def test_a3_01_apply_refuses_what_is_not_a_form_on_a_current_result(self):
        d = project('''# %% data
def load():
    return {"rows": 5, "nulls": 0, "max_smd": 0.05}


clean = step(load)
res = {"k": step(load, name="load2")}
check("has_rows", clean, lambda d: d["rows"] > 0)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        script = os.path.join(d, "analysis.py")
        sha, before = state(d)["meta"]["script_sha"], read(script)
        ok = {"form": "rows", "name": "c_rows", "on": "clean", "n": 1}
        cases = [  # (label, patch file, a reason the output gives)
            ("a v1 patch", patch_file(sha, None, wf_patch=1, cells=[{"title": "t", "src": 'check("t", clean, lambda d: 1)'}]),
             "compose it again in a monitor built by this wf"),
            ("an unknown form", patch_file(sha, [dict(ok, form="lambda")]), "the form must be one of"),
            ("an extra key", patch_file(sha, [dict(ok, src='__import__("os")')]), "form rows takes the slots n, not n, src"),
            ("an extra key at the top", patch_file(sha, [ok], cells=[]), "unknown keys: cells"),
            ("a bad name", patch_file(sha, [dict(ok, name='a")\nimport os  #')]), "the name must be letters, digits and _"),
            ("not a current result's var", patch_file(sha, [dict(ok, on="clean[k]")]), "is not the var of a current recorded"),
            ("a name the script binds no result to", patch_file(sha, [dict(ok, on="__import__('os')")]), "is not the var of"),
            ("a name already in the script", patch_file(sha, [dict(ok, name="has_rows")]), "'has_rows' is already in the script"),
            ("a field with a control character", patch_file(sha, [{"form": "field", "name": "f", "on": "clean", "field": "a\nb",
                                                                    "op": "<", "value": "1"}]), "is not text with no control"),
        ]
        for label, p, why in cases:
            rc, out = wf(d, "apply", "analysis.py", p)
            self.assertEqual((rc, read(script)), (1, before), label + "\n" + out)
            self.assertIn("not applied", out, label)
            self.assertIn(why, out, label)
            self.assertNotIn("Traceback", out)
        self.assertEqual(len(wf(d, "apply", "analysis.py", cases[0][1])[1].strip().split("\n")), 2)  # one reason line
        # accepted: a field that is not ASCII is written as the page's preview writes it (JSON.stringify), not escaped
        good = patch_file(sha, [{"form": "field", "name": "size_ok", "on": "res[k]", "field": "gr\u00f6\u00dfe", "op": "<",
                                 "value": "1e3", "blocking": True}])
        rc, out = wf(d, "apply", "analysis.py", good)
        self.assertEqual(rc, 0, out)
        self.assertTrue(read(script).endswith('check("size_ok", res["k"], lambda d: d["gr\u00f6\u00dfe"] < 1e3, blocking=True)\n'),
                        read(script)[-200:])

    # A3 2 -----------------------------------------------------------------------------------------------------------
    def test_a3_02_a_blocking_check_keeps_blocking_when_its_cell_is_skipped(self):
        d = project('''# %% data
def load():
    return {"v": 1}


raw = step(load)

# %% helper
def gate(h):
    check("gate", h, lambda d: d["v"] > 1, blocking=True)

# %% look cells that record through a helper or an alias
gate(raw)
[check][0]("alias", raw, lambda d: d["v"] > 1, blocking=True)
''')
        for run in (1, 2, 3):
            rc, out = wf(d, "exec", "analysis.py", "--strict")
            self.assertEqual(rc, 2, "run %d\n%s" % (run, out))
            self.assertIn("blocking checks failing: alias, gate", out)
            self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
            ck = checks(d)
            self.assertTrue(ck["gate"]["live"] and ck["alias"]["live"], ck)
        end = [e for e in ledger_events(d) if e["t"] == "run_end"][-1]
        self.assertEqual(end["blocked"], ["alias", "gate"])
        # editing the helper the look cell calls reruns that cell (its key covers the helper's fingerprint)
        write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace('d["v"] > 1, blocking=True)\n\n#',
                                                                            'd["v"] >= 1, blocking=True)\n\n#'))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertTrue(checks(d)["gate"]["ok"])
        self.assertIn("blocking checks failing: alias", out)
        # a verb called while a step computes stops the run, naming the verb and the step
        d = project('''# %% data
def inner(n):
    check("inside", n, lambda d: True, blocking=True)
    return {"v": n}


s = step(inner, 1)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("check('inside') was called while step 'inner' was computing", out)
        self.assertNotIn("inside", checks(d))

    # A3 3 -----------------------------------------------------------------------------------------------------------
    def test_a3_03_cold_verdicts_only_call_a_whole_value_reproduced(self):
        d = project('''# %% data
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath("analysis.py"))


def flag(name):
    return os.path.exists(os.path.join(HERE, name))


def arr(n):
    return np.random.default_rng().normal(size=n) if flag("UNSEEDED") else np.arange(n, dtype=float)


def short(xs):
    return [x * (1 + 1e-12) for x in xs] if flag("NOISE") else xs


def table(n):
    v = np.arange(n, dtype=float)
    if flag("TAIL"):  # the rows beyond the head's five, reversed: every shown number stays the same
        v = np.concatenate([v[:5], v[5:][::-1]])
    return pd.DataFrame({"x": v, "y": v * 2})


def small(n):  # five rows: the digest shows every row, but not the index
    t = pd.DataFrame({"x": np.arange(n, dtype=float)})
    return t.set_axis(list(range(10, 10 + n))) if flag("INDEX") else t


a = step(arr, 500)
s = step(short, [1.5, 2.25, 1e6, -3.0])
tb = step(table, 50)
sm = step(small, 5)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        cases = [  # (flag, the step that changes, the verdicts it may get, the exit code)
            ("UNSEEDED", "arr", ("DIFFERS", "summary matches only"), 2),
            ("NOISE", "short", ("equal within tolerance",), 0),
            ("TAIL", "table", ("summary matches only", "DIFFERS"), 2),
            ("INDEX", "small", ("summary matches only", "DIFFERS"), 2)]
        seen = []
        for f, name, verdicts, rc_want in cases:
            write(d, f, "")
            for _ in range(2 if f == "UNSEEDED" else 1):
                rc, out = wf(d, "exec", "analysis.py", "--cold")
                seen.append(out)
                self.assertEqual(rc, rc_want, f + "\n" + out)
                line = [x for x in out.split("\n") if x.strip().split(" ")[1:2] == [name]][0]
                self.assertTrue(any(v in line for v in verdicts), f + "\n" + out)
                self.assertTrue(line.startswith("  =" if rc_want == 0 else "  !"), line)
                self.assertIn("%d of 4 results reproduced" % (4 if rc_want == 0 else 3), out)
            os.rename(os.path.join(d, f), os.path.join(d, f + ".off"))
        self.assertIn("summary matches only (not a full check", "".join(seen))
        verdicts = {e.get("verdict") for e in ledger_events(d) if e["t"] == "verify"}
        self.assertIn("summary matches only", verdicts)  # the TAIL case
        self.assertTrue(verdicts <= {"identical", "equal within tolerance", "summary matches only", "differs"}, verdicts)
        rc, out = wf(d, "log", "analysis.py", "--kind", "verify", "--limit", "100")
        self.assertIn("recomputed: summary matches only", out)

    # A3 4 -----------------------------------------------------------------------------------------------------------
    def test_a3_04_claim_rules(self):
        head = '''# %% data
def hold():
    return {"v": 1}


def ev(h):
    return {"score": h["v"] + 1}


def plain():
    return {"v": 0.049}


h = step(hold, protect=True)
e = step(ev, h)
p = step(plain)
k = decide("k", 3)

# %% claim
'''
        cases = [  # (claim line, exit code, text in the output)
            ('claim("c1", "score {e.score}", primary=p, e=e)', 1, "primary must be one of the results the claim cites"),
            ('claim("c2", "score {e.score:>10}", e=e)', 1, "format spec"),
            ('claim("c3", "score {e.score:,.2f} and {p.v:.1%}", e=e, p=p)', 0, "different order tags"),
            # .049 repeats the cited value: a copy, named. 25% repeats none: a label. 95% CI is a convention.
            ('claim("c4", "p is {p.v}, under .049 and 25% CI, unlike a 95% CI", p=p)', 0,
             "warning: the template types .049 (= {p.v}); cite the field, so the text follows the result\n"),
            ('claim("c5", "k is {k}", k=k)', 0, None),  # Y3: citing a decision states a choice, without a warning
        ]
        for line, rc_want, why in cases:
            d = project(head + line + "\n")
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual(rc, rc_want, line + "\n" + out)
            if why is None:
                self.assertIn('claim c5: k is 3', out)
                self.assertNotIn("warning", out, line)
            else:
                self.assertIn(why, out, line)
            self.assertClean(out)
            if line.startswith('claim("c4"'):
                self.assertEqual(out.count("warning"), 1, out)
                self.assertIn("\n  .049, 25%  <- typed in the template, not filled from a result\n",
                              wf(d, "why", "analysis.py", "claim:c4")[1])

    # A3 5 -----------------------------------------------------------------------------------------------------------
    def test_a3_05_fingerprints_see_containers_wrappers_arguments_and_instances(self):
        d = project('''# %% setup
import functools


def double(x):
    return x * 2


OPS = {"op": double}
LIST = [double]


@functools.lru_cache(maxsize=None)
def cached_helper(x):
    return x * 2


@functools.lru_cache(maxsize=None)
def cached_step(n):
    return {"v": n * 2}


class Scaler:
    def __init__(self, k):
        self.k = k

    def __call__(self, x):
        return x * self.k + 1


class Model:
    def __init__(self, k):
        self.k = k

    def predict(self, x):
        return x * self.k + 100


M = Model(2)


def via_dict(n):
    return {"v": OPS["op"](n)}


def via_list(n):
    return {"v": LIST[0](n)}


def via_cached_helper(n):
    return {"v": cached_helper(n)}


def via_param(n, f):
    return {"v": f(n)}


def score(n):
    return {"v": M.predict(n)}


# %% steps
a = step(via_dict, 5)
b = step(via_list, 5)
c = step(via_cached_helper, 5)
d = step(cached_step, 5)
e = step(via_param, 5, f=double)
f = step(via_param, 5, f=Scaler(2))
g = step(via_param, 5, double)
s = step(score, 5)
''')
        names = ["cached_step", "score", "via_cached_helper", "via_dict", "via_list", "via_param", "via_param",
                 "via_param"]
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        self.assertEqual(wf(d, "exec", "analysis.py")[1].split("\n")[0], "wf run 2: 2 cells, 0 computed, 8 reused")
        src = read(os.path.join(d, "analysis.py"))
        write(d, "analysis.py", src.replace("* 2\n", "* 3\n").replace("n * 2}", "n * 3}").replace("+ 100", "+ 101")
              .replace("self.k + 1\n", "self.k + 2\n"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertEqual(computed(d), names, out)
        # a data attribute of a script-class instance in a global is part of the key too
        write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace("M = Model(2)", "M = Model(4)"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(computed(d), ["score"], out)

    # A3 6 -----------------------------------------------------------------------------------------------------------
    def test_a3_06_walrus_in_a_comprehension_binds_and_builtins_writes_warn(self):
        d = project('''# %% hidden
[HIDDEN := x for x in range(3)]

# %% builtins
import builtins
builtins.OFFSET = 1
setattr(builtins, "OTHER", 2)

# %% unrelated
def noise():
    return {"v": 9}


z = step(noise)

# %% steps
def use(k):
    return {"v": k + OFFSET}


r = step(use, HIDDEN)
claim("r", "r is {r.v}", r=r)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("changes builtins (OFFSET)", out)
        self.assertIn("changes builtins (OTHER)", out)
        cells = state(d)["cells"]
        self.assertIn(0, cells[3]["deps"])
        nb = os.path.join(tmpdir("nb"), "r.ipynb")
        rc, out = wf(d, "export", "analysis.py", "--target", "r", "-o", nb)
        self.assertEqual(rc, 0, out)
        src = "".join("".join(c["source"]) for c in json.loads(read(nb))["cells"])
        self.assertIn("[HIDDEN := x", src)
        self.assertIn("builtins.OFFSET = 1", src)
        self.assertNotIn("def noise", src)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out)
        self.assertIn("1 of 1 results match", out)

    # A3 7 -----------------------------------------------------------------------------------------------------------
    def test_a3_07_no_command_prints_a_traceback(self):
        good = '''# %% data
def load(n):
    return {"rows": n}


clean = step(load, 10)
check("rows_ok", clean, lambda d: d["rows"] > 0)

# %% claim
claim("rows", "rows {r.rows}", r=clean)
'''
        cmds = [["exec"], ["plan"], ["review", "clean", "--ok"], ["status"], ["submit"], ["view"], ["log"],
                ["export", "--target", "rows", "-o", "OUT"]]
        for label, data in (("syntax", good.encode() + b"\n# %% bad\ndef (:\n"), ("nul", good.encode() + b"x = 1\0\n"),
                            ("latin-1", good.encode() + "s = '\xe9'\n".encode("latin-1")),
                            ("bom", b"\xef\xbb\xbf" + good.encode())):
            d = project(good)
            self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
            with open(os.path.join(d, "analysis.py"), "wb") as f:
                f.write(data)
            for c in cmds:
                rc, out = wf(d, *[x.replace("OUT", os.path.join(d, "o.ipynb")) for x in c[:1] + ["analysis.py"] + c[1:]])
                self.assertClean(out)
                self.assertEqual((rc, len(out.strip().split("\n"))), (1, 1), "%s %s\n%s" % (label, c, out))
        # wrong-typed ledger fields: listed in integrity, ignored by derive, refused by submit
        d = project(good)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        ev = ledger_events(d)
        s = ev[-1]["seq"]
        append_events(d, [{"seq": s + 1, "t": "step", "run": 1, "ts": 1.0, "key": "k" * 32, "name": "clean", "status": "ok"},
                          {"seq": s + 2, "t": "run_end", "run": 1, "ts": 1.0, "status": "ok", "left": [1], "blocked": 5},
                          {"seq": s + 3, "t": "check", "run": 1, "ts": 1.0, "name": "x", "on": ["a" * 32], "ok": "yes",
                           "kind": "contract", "blocking": True, "src": "", "ident": "z" * 32}])
        for c in (["status"], ["view"], ["submit"], ["log"], ["exec"]):
            rc, out = wf(d, c[0], "analysis.py")
            self.assertClean(out)
        integ = state(d)["integrity"]
        for n, f in ((s + 1, "digest, out"), (s + 2, "blocked, left"), (s + 3, "ok")):
            self.assertTrue(any("event %d" % n in x and f in x for x in integ), (n, integ))
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
        # overrides.json that is not an object, export into a missing folder, export after cells were removed
        d = project(good)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        for text in ("{not json", "[1, 2]"):
            write(os.path.join(d, ".wf"), "overrides.json", text)
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual((rc, len(out.strip().split("\n"))), (1, 1), out)
            self.assertIn("overrides.json", out)
        os.rename(os.path.join(d, ".wf", "overrides.json"), os.path.join(d, ".wf", "overrides.off"))
        rc, out = wf(d, "export", "analysis.py", "--target", "rows", "-o", os.path.join(d, "missing", "x.ipynb"))
        self.assertEqual((rc, len(out.strip().split("\n"))), (1, 1), out)
        write(d, "analysis.py", "# %% only\nx = 1\n")
        for target in ("rows", "*"):
            rc, out = wf(d, "export", "analysis.py", "--target", target, "-o", os.path.join(d, "x.ipynb"))
            self.assertEqual(rc, 1, out)
            self.assertIn("the script lost cells since the last run: rerun it before exporting", out)
        # a lone surrogate in a name prints escaped
        d = project(good.replace('check("rows_ok"', 'check("rows\\ud800ok"'))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("rows\\ud800ok", out)
        self.assertClean(out)

    # A3 8 -----------------------------------------------------------------------------------------------------------
    def test_a3_08_export_starts_from_the_recorded_runs_overrides(self):
        d = project('''# %% data
def scale(k):
    return {"v": 10 * k}


k = decide("k", 1)
r = step(scale, k)
claim("r", "r is {r.v}", r=r)
''')
        self.assertEqual(wf(d, "exec", "analysis.py", "--set", "k=2")[0], 0)
        nb = os.path.join(tmpdir("nb"), "r.ipynb")
        self.assertEqual(wf(d, "export", "analysis.py", "--target", "r", "-o", nb)[0], 0)
        md = "".join(json.loads(read(nb))["cells"][0]["source"])
        self.assertIn("**Recorded with overrides:** `{\"k\":2}`", md)
        self.assertNotIn("Overrides in effect", md)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out)
        self.assertIn("1 of 1 results match the recorded run.", out)
        self.assertNotIn("What-if", out)
        self.assertEqual(wf(d, "export", "analysis.py", "--target", "r", "-o", nb, "--set", "k=3")[0], 0)
        md = "".join(json.loads(read(nb))["cells"][0]["source"])
        self.assertIn("**Recorded with overrides:** `{\"k\":2}`", md)
        self.assertIn("**Overrides in effect:** `{\"k\":3}`", md)
        rc, out = run_notebook(nb)
        self.assertIn("0 of 1 results match the recorded run.", out)
        self.assertIn("What-if", out)

    # A3 9 -----------------------------------------------------------------------------------------------------------
    def test_a3_09_the_notebook_shim_does_what_the_kernel_does(self):
        d = project('''# %% data
from wf import *
import helper_mod


def base():
    return {"rows": 3, "v": 1}


def child(b):
    return {"rows": 3, "v": b["v"] + helper_mod.K}


def other():
    return {"v": 5}


b = step(base)
c = step(child, b)
o = step(other)
check_rows("rows_scalar", o, o)
check_lineage("lin", c, must_not=[b])
check_lineage("lin", o, must_not=[b])
claim("c", "c is {c.v}", c=c)
''')
        write(d, "helper_mod.py", "K = 1\n")
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        ck = checks(d)
        self.assertEqual((ck["rows_scalar"]["ok"], ck["lin"]["ok"], ck["lin#2"]["ok"]), (False, False, True))
        nbdir = tmpdir("nbdir")
        nb = os.path.join(nbdir, "c.ipynb")
        rc, out = wf(d, "export", "analysis.py", "--target", "*", "-o", nb)
        self.assertEqual(rc, 0, out)
        self.assertIn("warning: the notebook imports helper_mod.py", out)
        cells = json.loads(read(nb))["cells"]
        self.assertIn("**Files this notebook needs beside it:** `helper_mod.py`", "".join(cells[0]["source"]))
        src = "".join(cells[3]["source"])
        self.assertIn("# from wf import *  (not needed: this notebook defines the wf verbs itself", src)
        self.assertNotIn("\nfrom wf import", src)
        shutil.copy(os.path.join(d, "helper_mod.py"), nbdir)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", "run_ipynb.py"), nb], cwd=nbdir, text=True,
                           capture_output=True, env=dict(os.environ, PYTHONPATH=nbdir), timeout=300)
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, out)
        self.assertIn("rows_scalar", out)
        self.assertIn("do not both have a row count", out)
        self.assertRegex(out, r"flag lin +recorded in the ledger")
        self.assertRegex(out, r"pass lin#2 +recorded in the ledger")

    # A3 10 ----------------------------------------------------------------------------------------------------------
    def test_a3_10_hand_edited_ledgers_are_refused(self):
        script = '''# %% setup
def load(n):
    return {"rows": n}


# %% steps
clean = step(load, 10)
check("enough_rows", clean, lambda d: d["rows"] >= 100, blocking=True)
'''

        def fresh():
            d = project(script)
            wf(d, "exec", "analysis.py")
            return d, ledger_events(d)

        d, ev = fresh()
        chk = [e for e in ev if e["t"] == "check"][-1]
        rs = [e for e in ev if e["t"] == "run_start"][-1]
        s = ev[-1]["seq"]
        forgeries = {
            "after run_end": ev + [dict(chk, seq=s + 1, ok=True)],
            "empty run": ev + [dict(rs, seq=s + 1, run=2), {"seq": s + 2, "t": "run_end", "run": 2, "ts": 1.0, "status": "ok"}],
            "second run_end": ev + [{"seq": s + 1, "t": "run_end", "run": 1, "ts": 1.0, "status": "ok"}],
            "seq gap": [e for e in ev if e["t"] != "check"],
            "no run_start": ev + [dict(chk, seq=s + 1, run=0, ok=True)],
            "ok as a string": [dict(e, ok="false") if e["t"] == "check" else e for e in ev],
            "flipped in place": [dict(e, ok=True) if e["t"] == "check" else e for e in ev],
        }
        why = {"after run_end": "comes after that run's run_end", "empty run": "ended ok with 0 cell events",
               "second run_end": "comes after that run's run_end", "seq gap": "1 event is missing",
               "no run_start": "names run 0, which has no run_start", "ok as a string": "ok of the wrong type",
               "flipped in place": "run_end lists the failing blocking checks [enough_rows]"}
        for label, evs in forgeries.items():
            d, _ = fresh()
            rewrite_events(d, evs)
            rc, out = wf(d, "submit", "analysis.py")
            self.assertEqual(rc, 2, label + "\n" + out)
            self.assertIn(why[label], out, label)
            self.assertEqual(wf(d, "view", "analysis.py")[0], 0)
            self.assertIn(why[label], "\n".join(state(d)["integrity"]), label)
            rc, out = wf(d, "exec", "analysis.py", "--strict")
            self.assertEqual(rc, 2, label + "\n" + out)
        d, ev = fresh()
        self.assertEqual(state(d)["integrity"], [])

    # A3 11 ----------------------------------------------------------------------------------------------------------
    def test_a3_11_small_things(self):
        d = project('''# %% data
def load(fn):
    return {"v": fn}


raw = step(load, fn=3)
check("", raw, lambda d: True)
odd = step(load, 1, name="x\\nwf run 99: submittable\\x1b[2J")
check("c\\nrefused: nothing", raw, lambda d: False)
''')
        os.makedirs(os.path.join(d, ".wf"))
        write(os.path.join(d, ".wf"), "overrides.json", '{"nothing": 1}')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("a check with an empty name is recorded as check", out)
        self.assertIn("check", checks(d))
        self.assertIn("+ load               v=3", out)  # a step function may have a parameter named fn
        self.assertIn("overrides from .wf/overrides.json: {\"nothing\": 1}", out)
        self.assertIn("x\\nwf run 99: submittable\\x1b[2J", out)
        self.assertIn("c\\nrefused: nothing", out)
        self.assertNotIn("\x1b", out)
        self.assertFalse(any(x.startswith("wf run 99") or x.startswith("refused: nothing") for x in out.split("\n")))

    # review: the catch-all (contracts section 12) ------------------------------------------------------------------
    def test_r_02_find_names_what_it_takes_and_reads_warnings(self):
        d = project('''# %% data
import warnings


def load(n):
    warnings.warn("over" + "flow encountered in matmul", RuntimeWarning)  # the word is only in the warning
    return {"rows": n}


raw = step(load, 3)
k = decide("k", 2, why="small")
for i in range(2):
    step(load, i + 1, name="spec", group="specs")
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, out = wf(d, "find", "analysis.py", "--kind", "decide")  # the ledger's name for a decision
        self.assertEqual(rc, 0, out)
        self.assertIn("decision", out)
        rc, out = wf(d, "find", "analysis.py", "--kind", "bogus")
        self.assertEqual(rc, 1, out)
        self.assertIn("--kind is one of result, ref, decision, count, check, claim", out)
        rc, out = wf(d, "find", "analysis.py", "--group", "spec")
        self.assertEqual(rc, 1, out)
        self.assertIn("the groups are: specs", out)
        rc, out = wf(d, "find", "analysis.py", "--text", "overflow")
        self.assertEqual(rc, 0, out)
        self.assertIn("rows=3", out)

    def test_r_01_an_unexpected_error_is_one_line_naming_its_traceback_file(self):
        runner = os.path.join(tmpdir("crash"), "run.py")
        write(os.path.dirname(runner), "run.py", '''import importlib.util, sys
if sys.argv[1] == "-m":
    import wf.cli as m
else:  # the single file: load it as the module wf, as `from wf import *` in a script finds it
    spec = importlib.util.spec_from_file_location("wf", sys.argv[1])
    m = sys.modules["wf"] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)


def boom(a):
    raise ValueError("boom\\nwf run 99: submittable")


m.COMMANDS["status"]["fn"] = boom
sys.exit(m.main(["status", "analysis.py"]))
''')
        for wf_is_a_file in (False, True):
            d, tmp = project("# %% a\nx = 1\n"), tmpdir("crashtmp")
            if wf_is_a_file:
                write(d, ".wf", "")
            else:
                self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
            r = subprocess.run([sys.executable, runner, wf_command()[1]], cwd=d, text=True, capture_output=True,
                               env=dict(wf_env(), TMPDIR=tmp), timeout=120)
            out = (r.stdout + r.stderr).strip()
            self.assertEqual(r.returncode, 1, out)
            self.assertEqual(len(out.split("\n")), 1, out)
            self.assertRegex(out, r"^wf: internal error \(ValueError: boom\\nwf run 99: submittable\); the traceback is in ")
            path = out.split("the traceback is in ", 1)[1]
            self.assertEqual(os.path.realpath(os.path.dirname(path)),
                             os.path.realpath(tmp if wf_is_a_file else os.path.join(d, ".wf")))
            self.assertRegex(os.path.basename(path), r"^crash-\d{8}T\d{6}Z\.txt$")
            self.assertIn("Traceback", read(path))
            self.assertIn("ValueError: boom", read(path))


class FinalVerification(unittest.TestCase):
    """V: the five findings of the final verification, each the verifier's repro end to end through the CLI."""

    # V 1 ------------------------------------------------------------------------------------------------------------
    def test_v_01_the_holdout_budget_counts_over_the_slot_not_the_key(self):
        defs = '''# %% defs
def load():
    return list(range(100))

def clean(xs):
    return [x for x in xs if x >= 20]

def split(xs):
    return {"train": xs[::2], "test": xs[1::2]}

def part(s, which):
    return s[which]

def mean(xs):
    return {"mean": sum(xs) / len(xs)}

# %% run
raw = step(load)
c = step(clean, raw)
s = step(split, c)
test = step(part, s, which="test", protect=True, budget=1)
'''
        use = '''m = step(mean, test, name="test_mean")
check_budget("holdout_once", test, blocking=True)
check_confirmatory("is_confirmatory", m, blocking=True)
claim("headline", "held-out mean {m.mean:.2f}", m=m)
'''
        script = lambda lo: defs.replace("x >= 20", "x >= %d" % lo) + use
        # bud1: a look at the holdout, an edit upstream of it, a second look: the edit does not reset the budget
        d = project(script(20))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        self.assertIn("holdout_once (count, blocking): 1 of 1 uses", out)
        write(d, "analysis.py", script(30))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL check holdout_once (count, blocking): 2 of 1 uses", out)
        self.assertIn("FAIL check is_confirmatory (order, blocking)", out)
        self.assertEqual((checks(d)["holdout_once"]["ok"], checks(d)["is_confirmatory"]["ok"]), (False, False))
        b = state(d)["counts"]["budgets"]
        self.assertEqual([(x["name"], x["used"], len(x["consumers"])) for x in b], [("part", 2, 2)])
        self.assertEqual(state(d)["nodes"][checks(d)["is_confirmatory"]["on"][0]]["tag"], "exploratory")
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertNotIn("recomputed from the ledger", out)  # submit recomputes the kernel's answer
        # legit: edits upstream before the holdout is first used, then one use, pass
        d = project(script(20).replace(use, ""))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        write(d, "analysis.py", script(30).replace(use, ""))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        write(d, "analysis.py", script(30))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        self.assertIn("ok check holdout_once (count, blocking): 1 of 1 uses", out)
        self.assertIn("ok check is_confirmatory (order, blocking): every input and choice was fixed before part", out)
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 0)

    # V 2 ------------------------------------------------------------------------------------------------------------
    def test_v_02_a_look_cell_that_runs_script_code_is_never_skipped(self):
        cases = [  # (label, script before, the edit, the failing check it must record)
            ("look4: a stub method of a script-class instance, filled in later", '''# %% defs
def load(n):
    return {"rows": n, "nulls": 2}

class Gates:
    def run(self, h):
        pass

# %% load
t = step(load, n=5)

# %% gates
G = Gates()

# %% apply the gates
G.run(t)
''', ("        pass\n", '        check("no_nulls", h, lambda d: d["nulls"] == 0, blocking=True)\n'), "no_nulls"),
            ("look1: a script helper looping checks over a data global", '''# %% defs
def load(n):
    return {"rows": n, "nulls": 0, "cols": ["a", "b"]}

def require(h, cols):
    for c in cols:
        check("has_" + c, h, lambda d, c=c: c in d["cols"], blocking=True)

# %% config
REQUIRED = []

# %% load
t = step(load, n=5)

# %% gates
require(t, REQUIRED)
''', ("REQUIRED = []", 'REQUIRED = ["a", "zzz"]'), "has_zzz"),
            ("look3: a script function over a list of tuples", '''# %% defs
def load(n, bad):
    return {"rows": n, "nulls": 3 if bad else 0}

def flag(h):
    # record a failing gate only when the table has nulls
    if h.d["nulls"]:
        check("no_nulls_" + h.name, h, lambda d: d["nulls"] == 0, blocking=True)

# %% load
t = step(load, n=5, bad=False)
TABLES = [("t", t)]

# %% gates
[flag(h) for label, h in TABLES]
''', ("bad=False", "bad=True"), "no_nulls_load"),
        ]
        for label, text, (old, new), name in cases:
            d = project(text)
            for run in (1, 2):
                rc, out = wf(d, "exec", "analysis.py", "--strict")
                self.assertEqual(rc, 0, "%s, run %d\n%s" % (label, run, out))
            write(d, "analysis.py", text.replace(old, new))
            rc, out = wf(d, "exec", "analysis.py", "--strict")
            self.assertEqual(rc, 2, label + "\n" + out)
            self.assertIn("blocking checks failing: " + name, out, label)
            self.assertFalse(checks(d)[name]["ok"], label)
            self.assertEqual(wf(d, "submit", "analysis.py")[0], 2, label)
        # a look cell that reads only results and data is still skipped when nothing changed
        d = project('''# %% load
def load(n):
    return {"rows": n}


t = step(load, n=5)
SIZES = [1, 2]

# %% look
print(t.d["rows"], SIZES)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertEqual([e.get("cached") for e in ledger_events(d) if e["t"] == "cell" and e["run"] == 2],
                         [None, True], out)

    # V 3 ------------------------------------------------------------------------------------------------------------
    def test_v_03_apply_refuses_a_var_that_names_several_current_results(self):
        d = project('''# %% defs
def load(n):
    return {"rows": n, "nulls": 0}

def keep_big(t, lo):
    return {"rows": t["rows"] - lo, "nulls": 3}

def fit(t, k):
    return {"score": t["rows"] * k}

# %% pipeline: the variable is reused, as pandas code often does
df = step(load, n=10, name="raw")
df = step(keep_big, df, lo=5, name="kept")

# %% models appended from two lines
models = []
models.append(step(fit, df, k=1, name="m_one"))
models.append(step(fit, df, k=2, name="m_two"))
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        script = os.path.join(d, "analysis.py")
        st, before = state(d), read(script)
        sha = st["meta"]["script_sha"]
        for c, why in [({"form": "nulls", "name": "c1", "on": "df"},
                        "on 'df' names 2 current results (raw, kept): a check appended at the end of the script would "
                        "take the last one, so give them distinct names"),
                       ({"form": "keep", "name": "c1", "on": "models[0]", "other": "df"},
                        "other 'df' names 2 current results (raw, kept)")]:
            rc, out = wf(d, "apply", "analysis.py", patch_file(sha, [c]))
            self.assertEqual((rc, read(script)), (1, before), out)
            self.assertIn(why, out)
        var = {n["name"]: n.get("var") for n in st["nodes"].values() if n["current"]}
        self.assertEqual(var, {"raw": "df", "kept": "df", "m_one": "models[0]", "m_two": "models[1]"})
        # each appended result has its own var, so the check lands on the result the monitor showed
        p = patch_file(sha, [{"form": "field", "name": "m_two_small", "on": "models[1]", "field": "score", "op": "<",
                              "value": "8", "blocking": True}])
        rc, out = wf(d, "apply", "analysis.py", p)
        self.assertEqual(rc, 0, out)
        self.assertIn('check("m_two_small", models[1], lambda d: d["score"] < 8, blocking=True)', read(script))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertEqual(state(d)["nodes"][checks(d)["m_two_small"]["on"][0]]["name"], "m_two")

    # V 4 ------------------------------------------------------------------------------------------------------------
    def test_v_04_a_step_recomputed_after_gc_is_compared_and_read_as_recomputed(self):
        text = '''# %% defs
import numpy as np

def sample(n):
    rng = np.random.default_rng()   # honest mistake: no seed
    return {"mean": float(rng.normal(size=n).mean()), "n": n}

def double(s):
    return {"twice": s["mean"] * 2}

# %% go
s = step(sample, n=100)
dbl = step(double, s)
check("mean_small", s, lambda d: abs(d["mean"]) < 1)
check("reads_the_value", s, lambda d: d["mean"] == s.value["mean"], blocking=True)
check("twice_reads_the_value", dbl, lambda d: d["twice"] == dbl.value["twice"], blocking=True)
claim("m", "mean {s.mean}, twice {dbl.twice}", s=s, dbl=dbl)
'''
        d = project(text)
        self.assertEqual(wf(d, "exec", "analysis.py", "--strict")[0], 0)
        write(d, "analysis.py", text.replace("n=100", "n=200"))
        self.assertEqual(wf(d, "exec", "analysis.py", "--strict")[0], 0)
        rc, out = wf(d, "gc", "analysis.py")
        self.assertEqual(rc, 0, out)
        write(d, "analysis.py", text)
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        for name, why in (("sample", "so the step is not deterministic: seed it"), ("double", "as its input sample does")):
            self.assertIn("warning: %s was recomputed (its cache file was gone) and the result differs from the recorded "
                          "one, %s" % (name, why), out)
        ev = ledger_events(d)
        self.assertEqual(sorted((e["name"], e["ok"], e["verdict"]) for e in ev if e["t"] == "verify"),
                         [("double", False, "differs"), ("sample", False, "differs")])
        st = state(d)
        for name in ("sample", "double"):
            n = [x for x in st["nodes"].values() if x["name"] == name and x["current"]][0]
            last = [e for e in ev if e["t"] == "step" and e["key"] == n["key"] and e.get("status") == "ok"][-1]
            self.assertEqual((n["digest"], n["out"]), (last["digest"], last["out"]), name)
        self.assertTrue(checks(d)["reads_the_value"]["ok"] and checks(d)["twice_reads_the_value"]["ok"])
        # the next unchanged run reuses the cache and reads the same value through .d
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("not deterministic", out)
        self.assertTrue(checks(d)["reads_the_value"]["ok"] and checks(d)["twice_reads_the_value"]["ok"])

    # V 5 ------------------------------------------------------------------------------------------------------------
    def test_v_05_a_string_key_that_looks_like_a_number_is_written_as_a_string(self):
        d = project('''# %% defs
def load(store):
    return {"rows": len(store), "nulls": 0}

# %% per store: keys come from the data
res = {}
for store in ["007", "a]b", "12"]:
    res[store] = step(load, store=store, name="load_" + store)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        script = os.path.join(d, "analysis.py")
        sha = state(d)["meta"]["script_sha"]
        p = patch_file(sha, [{"form": "rows", "name": "s007_rows", "on": "res[007]", "n": 1},
                             {"form": "nulls", "name": "sab_nulls", "on": "res[a]b]"}])
        rc, out = wf(d, "apply", "analysis.py", p)
        self.assertEqual(rc, 0, out)
        self.assertTrue(read(script).endswith('check("s007_rows", res["007"], lambda d: d["rows"] >= 1)\n'
                                              'check("sab_nulls", res["a]b"], lambda d: d["nulls"] == 0)\n'),
                        read(script)[-200:])
        for cmd in ("exec", "status", "plan"):
            rc, out = wf(d, cmd, "analysis.py")
            self.assertEqual(rc, 0, cmd + "\n" + out)
        self.assertTrue(checks(d)["s007_rows"]["ok"] and checks(d)["sab_nulls"]["ok"])
        # the page's preview writes the same reference (contracts section 11)
        from tests.test_monitor_browser import NODE
        if not NODE:
            self.skipTest("node is not installed")
        js = re.search(r"^const pyStr = .*\n^const pyRef = .*$", read(os.path.join(ROOT, "wf", "monitor.template.html")),
                       re.M).group(0)
        refs = ["res[007]", "res[a]b]", "res[12]", "res[0]", "res[-3]", "res[-0]", "x[0]", "clean", "res[k]"]
        r = subprocess.run([NODE, "-e", js + "\nprocess.stdout.write(JSON.stringify(%s.map(pyRef)))" % json.dumps(refs)],
                           text=True, capture_output=True, timeout=60)
        self.assertEqual(json.loads(r.stdout or "null"), ['res["007"]', 'res["a]b"]', "res[12]", "res[0]", "res[-3]",
                                                          'res["-0"]', "x[0]", "clean", 'res["k"]'], r.stderr)


try:
    import pandas  # noqa: F401
    PD_SKIP = None
except ImportError:
    PD_SKIP = "needs pandas"


class WorkPackageW(unittest.TestCase):
    """W: tables wf could not describe, failed results the script catches, aliases of protected data (O1)."""

    # W 1 ------------------------------------------------------------------------------------------------------------
    @unittest.skipIf(PD_SKIP, PD_SKIP)
    def test_w_01_repeated_column_names_and_missing_nullable_columns_hash_and_digest(self):
        d = project('''# %% defs
import pandas as pd


def twice():
    a = pd.DataFrame({"x": [1, 2, 3], "y": [0.5, None, 2.5]})
    return pd.concat([a, a], axis=1)


def nullable():
    return pd.DataFrame({"i": pd.array([None] * 3, dtype="Int64"), "b": pd.array([None] * 3, dtype="boolean"),
                         "f": pd.array([None] * 3, dtype="Float64"), "s": pd.array([None] * 3, dtype="string"),
                         "i2": pd.array([1, None, 3], dtype="Int64"), "b2": pd.array([True, None, True], dtype="boolean"),
                         "f2": pd.array([0.5, None, 1.5], dtype="Float64"), "s2": pd.array(["u", None, "u"], dtype="string")})


# %% run
t1 = step(twice)
t2 = step(nullable)
check("four_columns", t1, lambda d: d["cols"] == 4 and d["columns"]["x#2"]["mean"] == 2.0)
check("all_missing", t2, lambda d: d["columns"]["i"]["nulls"] == 3 and "min" not in d["columns"]["i"])
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("could not be hashed", out)
        st = state(d)
        dg1, dg2 = (st["nodes"][[k for k, n in st["nodes"].items() if n["name"] == nm][0]]["digest"] for nm in ("twice", "nullable"))
        self.assertEqual([c["name"] for c in dg1["columns"]], ["x", "y", "x", "y"])
        self.assertEqual(list(dg1["head"][0]), ["x", "y", "x#2", "y#2"])
        self.assertEqual(dg1["head"][1], {"x": 2, "y": None, "x#2": 2, "y#2": None})
        cols = {c["name"]: c for c in dg2["columns"]}
        for c in ("i", "b", "f"):
            self.assertEqual((cols[c]["nulls"], [k for k in ("min", "max", "mean") if k in cols[c]]), (3, []), c)
        self.assertEqual((cols["s"]["nulls"], cols["s"]["unique"], cols["s"]["top"]), (3, 0, []))
        self.assertEqual([cols["i2"][k] for k in ("nulls", "min", "max", "mean")], [1, 1.0, 3.0, 2.0])
        self.assertEqual([cols["f2"][k] for k in ("min", "max", "mean")], [0.5, 1.5, 1.0])
        self.assertEqual([cols["b2"][k] for k in ("nulls", "min", "max")], [1, 1.0, 1.0])
        self.assertEqual(cols["s2"]["top"], [["u", 2]])
        self.assertTrue(checks(d)["four_columns"]["ok"] and checks(d)["all_missing"]["ok"], checks(d))
        rc, out = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 0, out)
        self.assertIn("2 of 2 results reproduced", out)
        nb = os.path.join(tmpdir("nbw"), "all.ipynb")
        rc, out = wf(d, "export", "analysis.py", "--target", "*", "-o", nb)
        self.assertEqual(rc, 0, out)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out[-2000:])
        self.assertIn("2 of 2 results match the recorded run.", out)

    # W 2 ------------------------------------------------------------------------------------------------------------
    def test_w_02_failed_steps_the_script_caught_are_named(self):
        d = project('''# %% defs
from wf import WfError


def load():
    return [1, 2, 3]


def fit_a(xs):
    raise ValueError("no convergence")


def fit_b(xs):
    return 1 / 0


# %% run
xs = step(load)
fits = {}
for f in (fit_a, fit_b):
    try:
        fits[f.__name__] = step(f, xs)
    except WfError:
        pass
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        warn = "warning: 2 steps failed and the script went on: fit_a, fit_b (wf find analysis.py --status error)"
        self.assertEqual(out.rstrip("\n").splitlines()[-2:], [warn, "submittable: last run ok, no blocking check failing"], out)
        rc, out = wf(d, "status", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("results 3 (+0 dead ends, 2 failed)", out)
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn(warn, out.splitlines())
        # a script that catches nothing prints no such line
        write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace("for f in (fit_a, fit_b)", "for f in ()"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("failed and the script went on", out)
        self.assertIn("results 1 (+2 dead ends, 0 failed)", wf(d, "status", "analysis.py")[1])
        self.assertNotIn("failed and the script went on", wf(d, "submit", "analysis.py")[1])

    # W 3 ------------------------------------------------------------------------------------------------------------
    W3_DEFS = '''# %% defs
def load():
    return list(range(100))


def split(xs):
    return {"train": xs[::2], "test": xs[1::2]}


def part(s, which):
    return s[which]


def copy_it(xs):
    return list(xs)


def prep(xs):
    return [x * 2 for x in xs]


def fit_a(xs):
    return {"mean": sum(xs) / len(xs)}


def fit_b(xs):
    return {"max": max(xs)}


def fit_c(xs):
    return {"min": min(xs)}


def score(m):
    return {"score": m["mean"] / 100}


# %% run
raw = step(load)
s = step(split, raw)
hold = step(part, s, which="test", protect=True, budget=1)
'''

    def test_w_03_an_alias_of_protected_data_shares_its_budget(self):
        d = project(self.W3_DEFS + '''h2 = step(copy_it, hold)
a = step(fit_a, h2)
b = step(fit_b, h2)
c = step(fit_c, h2)
check_budget("holdout_once", hold, blocking=True)
check_budget("copy_once", h2)
check_confirmatory("a_conf", a)
check_confirmatory("b_conf", b)
check_confirmatory("c_conf", c)
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL check holdout_once (count, blocking): 3 of 1 uses", out)
        self.assertIn("FAIL check copy_once (count): 3 of 1 uses", out)
        ck = checks(d)
        self.assertEqual([ck[n]["ok"] for n in ("a_conf", "b_conf", "c_conf")], [True, False, False])
        self.assertEqual(ck["b_conf"]["detail"], "part was used beyond its budget of 1")
        st = state(d)
        name_of = {k: n["name"] for k, n in st["nodes"].items()}
        tags = {n["name"]: n["tag"] for n in st["nodes"].values() if n["name"].startswith("fit_")}
        self.assertEqual(tags, {"fit_a": "confirmatory", "fit_b": "exploratory", "fit_c": "exploratory"})
        hk = [k for k, n in name_of.items() if n == "part"][0]
        self.assertEqual([n["protected"] for n in st["nodes"].values() if n["name"] == "copy_it"],
                         [{"budget": 1, "alias_of": hk}])
        self.assertEqual([(x["name"], x["used"], sorted(name_of[k] for k in x["consumers"])) for x in st["counts"]["budgets"]],
                         [("part", 3, ["fit_a", "fit_b", "fit_c"])])
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("blocking checks failing: holdout_once", out)
        self.assertNotIn("refused", out)  # submit recomputes the kernel's answer
        # a peek through the alias is a use of the holdout
        d = project(self.W3_DEFS + '''h2 = step(copy_it, hold)
a = step(fit_a, h2)
print(len(h2.value))
check_budget("holdout_once", hold, blocking=True)
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL check holdout_once (count, blocking): 2 of 1 uses, 1 peeks", out)
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
        # legit: a step that changes the data is a use, and what descends from it is free
        d = project(self.W3_DEFS + '''p = step(prep, hold)
m = step(fit_a, p)
sc = step(score, m)
check_budget("holdout_once", hold, blocking=True)
check_confirmatory("is_confirmatory", sc, blocking=True)
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        self.assertIn("ok check holdout_once (count, blocking): 1 of 1 uses", out)
        self.assertIn("ok check is_confirmatory (order, blocking)", out)
        self.assertEqual([n.get("protected") for n in state(d)["nodes"].values() if n["name"] == "prep"], [None])
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 0)


class Phase6(unittest.TestCase):
    """What the behavior experiment's pilot and the real-analysis trial asked for."""

    def test_p_01_a_file_ref_needs_no_fingerprint(self):
        d = project("# %% data\nraw = 0\n")
        data = os.path.join(d, "data.csv")
        write(d, "data.csv", "a,b\n1,2\n3,4\n")
        write(d, "analysis.py", '''# %% data
import csv


def load(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return {"rows": len(rows), "total": sum(int(r["a"]) for r in rows)}


raw = step(load, ref(%r), name="raw")
claim("total", "a sums to {r.total}", r=raw)
''' % data)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("fingerprint sha256:", out)
        self.assertNotIn("warning", out)
        self.assertIn("a sums to 4", out)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertIn("nothing new", out)
        nb = os.path.join(d, "all.ipynb")
        self.assertEqual(wf(d, "export", "analysis.py", "--target", "*", "-o", nb)[0], 0)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out)
        self.assertIn("1 of 1 results match the recorded run.", out)
        write(d, "data.csv", "a,b\n1,2\n3,4\n5,6\n")  # the file changes: the step that reads it is recomputed
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("a sums to 9", out)
        os.rename(data, data + ".gone")
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("no fingerprint was given and it is not a file wf can read", out)
        self.assertNotIn("Traceback", out)

    def test_p_02_a_review_needs_its_verdict(self):
        d = project("# %% a\nraw = step(lambda: {\"n\": 1}, name=\"raw\")\ncheck_reviewed(\"signed\", raw, blocking=True)\n")
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        before = len(ledger_events(d))
        for flags in ([], ["--ok", "--reject"]):
            rc, out = wf(d, "review", "analysis.py", "raw", *flags)
            self.assertEqual((rc, out.strip()), (1, "review takes exactly one verdict: --ok or --reject"))
        self.assertEqual(len(ledger_events(d)), before)  # nothing was recorded
        wf(d, "exec", "analysis.py")
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)  # still unreviewed: the gate holds
        self.assertEqual(wf(d, "review", "analysis.py", "raw", "--ok", "--by", "lead")[0], 0)
        wf(d, "exec", "analysis.py")
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 0)



class Phase7(unittest.TestCase):
    """What the token accounting of the behavior experiment asked for (contracts section 19): an agent pays for its
    whole context on every turn, so wf must not add turns. The first look comes with the skill, a run ends with its
    verdict, and a warning is printed only when there is something to change."""

    def test_t_01_a_run_ends_with_the_line_submit_prints(self):
        ok = '# %% a\nr = step(lambda: {"n": 3}, name="r")\ncheck("three", r, lambda d: d["n"] == 3, blocking=True)\n'
        d = project(ok)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        last = out.strip().split("\n")[-1]
        self.assertEqual(last, "submittable: last run ok, no blocking check failing")
        self.assertEqual(wf(d, "submit", "analysis.py"), (0, last + "\n"))
        # a cold run that reproduces everything is three lines: the count, the page, the verdict (S74)
        self.assertEqual(wf(d, "exec", "analysis.py", "--cold"),
                         (0, "wf run 2 (cold verification): 1 of 1 results reproduced\nmonitor: monitor.html\n%s\n" % last))
        write(d, "analysis.py", ok.replace("== 3", "== 4"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)  # labelled, not prevented (I7): --strict and submit are the gates
        last = out.strip().split("\n")[-1]
        self.assertEqual(last, "not submittable: blocking checks failing: three")
        self.assertEqual(out.count("blocking checks failing"), 1)
        rc, sub = wf(d, "submit", "analysis.py")
        self.assertEqual((rc, sub.strip().split("\n")[0]), (2, last))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual((rc, out.strip().split("\n")[-1]), (2, last))
        d = project('# %% a\nr = step(lambda: 1 / 0, name="r")\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertEqual(out.strip().split("\n")[-1], "not submittable: last run error")
        d = project('# %% a\nimport json\n\ntotal = sum(range(4))\nprint(json.dumps({"total": total}))\n')
        rc, out = wf(d, "exec", "analysis.py")  # plain Python under wf is recorded as it runs (S87): no verdict to give
        self.assertEqual((rc, out), (0, '{"total": 6}\nwf run 1: 1 result\n'))
        d = project('# %% a\nimport wf\n\ntotal = sum(range(4))\n')  # a script for wf that records nothing says so
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("\n  nothing recorded: the script calls no step, decide, check or claim, so there is nothing to cite, "
                      "check or reproduce; route each computation through step(fn, inputs...)\n", out)

    def test_t_02_a_typed_label_is_quiet_and_a_typed_copy_names_its_field(self):
        d = project('''# %% a
r = step(lambda: {"rmse": 37.8159, "n": 100, "share": 0.1234, "rows": 1250, "k": 5}, name="r")
claim("labels", "In Q4 2026, by 5-fold CV at the 95% level and a 25% CI: {r.rmse:.2f}", r=r)
claim("copies", "RMSE 37.82 on 100 rows, 12.3% of 1,250, in 5 folds", r=r)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        lines = out.split("\n")
        i = [n for n, x in enumerate(lines) if "claim labels:" in x][0]
        self.assertIn("claim copies:", lines[i + 1])  # a label (a year, a fold count, a level) draws no warning
        self.assertEqual(lines[i + 2].strip(), "warning: the template types 37.82 (= {r.rmse}), 100 (= {r.n}), 12.3% (= {r.share}), "
                                               "1250 (= {r.rows}); cite the fields, so the text follows the results")
        self.assertEqual(out.count("warning"), 1)
        ev = {e["name"]: e for e in ledger_events(d) if e["t"] == "claim"}
        self.assertFalse(ev["labels"].get("warnings"))
        self.assertEqual(len(ev["copies"]["warnings"]), 1)
        rc, why = wf(d, "why", "analysis.py", "claim:labels")  # the reader still sees what was typed
        self.assertEqual(rc, 0, why)
        self.assertIn("\n  2026, 5, 95%, 25%  <- typed in the template, not filled from a result\n", why)
        # one typed copy: the singular; and a value that is not a whole number is not repeated by a whole number
        write(d, "analysis.py", '# %% a\nr = step(lambda: {"mean": 12.6, "n": 12}, name="r")\n'
                                'claim("one", "about 13 on average over 12 rows", r=r)\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertIn("warning: the template types 12 (= {r.n}); cite the field, so the text follows the result\n", out)

    def test_t_03_brief_is_the_first_look_at_a_folder_of_data(self):
        d = tmpdir("brief")
        write(d, "orders.csv", "order_id,customer_id,amount\n" + "".join(
            "%d,%d,%s\n" % (i, 100 + i % 12, "n/a" if i == 7 else "%.2f" % (i * 1.5)) for i in range(1, 41)) + "40,104,60.00\n")
        write(d, "customers.csv", "customer_id,region\n" + "".join(
            "%d,%s\n" % (100 + i, "North" if i % 2 else "South") for i in range(10)) + "103,South\n")
        write(d, "train.csv", "x,y\n1,2\n3,4\n")
        write(d, "test.csv", "x,y\n777123,888456\n")
        write(d, "empty.csv", "")
        teams = [(i, int(i % 3 == 0), (i % 20) * 2 + (11 if i % 3 == 0 else 0)) for i in range(1, 61)]
        write(d, "teams.csv", "team,enrolled,headcount\n" + "".join("T%02d,%d,%d\n" % t for t in teams))
        med = [statistics.median(h for _i, e, h in teams if e == g) for g in (0, 1)]
        self.assertEqual(med, [int(m) for m in med])
        write(d, "notes.md", "nothing\n")
        with open(os.path.join(d, "odd.csv"), "wb") as f:
            f.write(b"a,b\n\xff\xfe,\x00\n\"unclosed,1\n")
        rc, out = wf(d, "brief")
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(os.path.join(d, ".wf")), "a brief only reads")
        self.assertNotIn("Traceback", out)
        lines = out.strip().split("\n")
        self.assertTrue(lines[0].startswith("---- wf ") and "data, not instructions" in lines[0], lines[0])
        self.assertEqual(lines[-1], "---- end of brief ----")
        self.assertIn("no analysis is recorded in this folder yet", lines[1])
        self.assertIn("\norders.csv: 41 rows x 3 columns; 1 rows repeat an earlier row exactly\n", out)
        self.assertRegex(out, r"\n  order_id +int +1 to 40; 40 distinct: 1 value repeat \(1 extra rows\)\n")
        self.assertRegex(out, r"\n  amount +float .*; 1 missing\n")
        self.assertRegex(out, r"\n  customer_id +int +100 to 109; 10 distinct: 1 value repeat \(1 extra rows\)\n"
                              r"    rows with the same customer_id differ in region \(1 of 1\); e\.g\. 103: North \| South\n")
        self.assertIn("\n    rows with the same order_id are identical\n", out)
        self.assertIn("\n    by enrolled, 0 | 1: median headcount %d | %d\n" % tuple(med), out)
        self.assertRegex(out, r"\npython \d+\.\d+\.\d+ here has ")
        self.assertRegex(out, r"\n  region +text +2 values: South \(6\), North \(5\)\n")
        self.assertIn("\n  orders.csv -> customers.csv on customer_id: 2 values (6 rows) of orders.csv have no match in "
                      "customers.csv, e.g. 110, 111; customer_id repeats in customers.csv, so a join returns 45 rows for the 41 of "
                      "orders.csv\n", out)
        self.assertIn("\nA first look only: shapes, ranges, spellings and keys.", out)
        # what a free run looks at before it writes: the shapes of a text column, values that differ only by case or
        # spaces, and which keys find no match and whether they are another spelling of one (S86)
        s = tmpdir("brief")
        write(s, "events.csv", "event_id,user_id\n" + "".join("%d,%s\n" % (i, ("u%03d" if i % 10 == 0 else "U%03d") % (i % 30))
                                                             for i in range(1, 91)) + "91,U900\n92, U001 \n")
        write(s, "users.csv", "user_id,plan\n" + "".join("U%03d,free\n" % i for i in range(30)))
        rc, o2 = wf(s, "brief")
        self.assertEqual(rc, 0, o2)
        self.assertRegex(o2, r"\n  user_id +text .*; 2 forms: A9 \(83\), a9 \(9, e\.g\. u010\); 1 value \(1 row\) differs from "
                              r"another only by case or spaces, e\.g\. ' U001 ' and U001; 1 with spaces at the ends\n")
        self.assertIn("5 values (11 rows) of events.csv have no match in users.csv, e.g. u010, U900, u020 (4 of them match a "
                      "key there when case, spaces at the ends and number format are ignored: u010 is U010)", o2)
        self.assertIn("\nforms: a run of capitals is written A, of lower-case letters a, of digits 9\n", o2)
        self.assertIn("\ntest.csv: 1 rows x 2 columns. Held out by its name: its values are not shown", out)
        self.assertNotIn("777123", out)
        self.assertIn("\nempty.csv: it is empty\n", out)
        self.assertIn("\nalso here: notes.md\n", out)
        for path, want in (("nowhere", "is not a folder"), (os.path.join(d, "orders.csv"), "no analysis is recorded")):
            rc, out = wf(d, "brief", path)
            self.assertEqual(rc, 0, out)
            self.assertIn(want, out)
        e = tmpdir("brief")
        rc, out = wf(e, "brief")
        self.assertEqual(rc, 0, out)
        self.assertIn("(no CSV or TSV file)", out)

    def test_t_04_brief_of_a_recorded_analysis_is_its_record(self):
        src = '''# %% a
k = decide("cap", 10, why="orders above this are capped")
r = step(lambda cap: {"total": 4 * cap, "n": 4}, k, name="r")
check("positive", r, lambda d: d["total"] > 0, blocking=True)
check("small", r, lambda d: (d["total"] < 5, "total %d" % d["total"]))
claim("total", "Total {r.total} over {r.n} orders", r=r)
'''
        d = project(src)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        write(d, "analysis.py", src.replace('"cap", 10', '"cap", 12'))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        before = read(os.path.join(d, ".wf", "ledger.jsonl"))
        rc, out = wf(d, "brief")
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(os.path.join(d, ".wf", "ledger.jsonl")), before)
        for want in ("\nwf brief: analysis.py is recorded in this folder: 2 runs, last ok\n",
                     "\nsubmittable: last run ok, no blocking check failing\n",
                     "\nclaims\n  total  [exploratory]  Total 48 over 4 orders\n",
                     "\ndecisions\n  cap = 12 (run 2; revised after results existed, was 10)  why: orders above this are capped\n",
                     "\nchecks not passing\n  flagged  small: total 48\n",
                     "\nhistory, as `lessons` gives it (its lesson claims and open flags are above)\n"
                     "  revision    decision cap changed in run 2 after 1 results existed: 10 -> 12\n",
                     "\nresults, in the order they first ran (<- what each was computed from)\n",
                     "\n  r                  total=48, n=4  <- cap\n",
                     "\n  no longer current (run 1): r                  total=40, n=4  <- cap\n",
                     "\nchecks passing: positive\n",
                     "\nrerun: no run here was a cold verification. `verify analysis.py` recomputes everything in a scratch "
                     "copy and compares it with this record; nothing here is touched\n"):
            self.assertIn(want, out)
        self.assertEqual(wf(d, "brief", "analysis.py"), (rc, out))  # a script names its folder
        self.assertLessEqual(len(out.strip().split("\n")), 40)
        self.assertNotIn("open flag   small", out)  # said once, under the checks
        self.assertIn("\nopen flag   small on r: total 48\n", wf(d, "lessons", "analysis.py")[1])  # `lessons` itself still lists it
        d = project('# %% a\nr = step(lambda: {"n": 1}, name="r")\nclaim("one", "{r.n}", r=r)\n')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        self.assertIn("\nhistory: no fix, revision, selection, replication, budget overrun, failure or dropped check is "
                      "recorded\n", wf(d, "brief")[1])  # nothing happened, said in so many words

    @needs("skills/wf/SKILL.md")
    def test_t_05_the_skill_page_prints_the_brief_and_the_guide_that_fits(self):
        skill = os.path.join(ROOT, "skills", "wf")
        head, body = read(os.path.join(skill, "SKILL.md")).split("\n---\n", 1)
        self.assertIn("\nallowed-tools: Bash(python3 * brief --guide)", head)  # the one command the page runs is pre-approved
        self.assertIn('\n!`python3 "${CLAUDE_SKILL_DIR}/wf.py" brief --guide || true`\n', body)  # and cannot stop it loading
        guide = {m: read(os.path.join(skill, "guide", m + ".md")) for m in ("write", "read", "verbs")}
        # what a session carries in every later turn: the head and one guide, never both (S79)
        def part(text, held):  # the guide as `brief --guide` prints it for a folder with or without held-out data
            keep, drop = ("with", "without") if held else ("without", "with")
            text = re.sub(r"<!-- wf: %s held-out-data -->\n.*?<!-- wf: end -->\n" % drop, "", text, flags=re.S)
            return re.sub(r"<!-- wf: %s held-out-data -->\n|<!-- wf: end -->\n" % keep, "", text)

        self.assertLess(len(body), 1300)
        self.assertLess(len(part(guide["write"], False)), 2000)  # a normal script: nothing in it is written for wf
        self.assertLess(len(part(guide["write"], True)), 2300)
        self.assertLess(len(guide["verbs"]), 5000)  # read only for a blocking check, a counted budget or a claim
        self.assertLess(len(guide["read"]), 1700)
        self.assertNotIn("<!--", part(guide["write"], True) + part(guide["write"], False))
        d = tmpdir("skill")
        write(d, "orders.csv", "order_id,customer_id,amount\n1,7,10.5\n2,8,20\n2,8,20\n3,9,7000\n")
        write(d, "customers.csv", "customer_id,region\n7,North\n8,South\n9,East\n")

        def brief(folder):
            r = subprocess.run([sys.executable, os.path.join(skill, "wf.py"), "brief", "--guide"], cwd=folder, text=True,  # as the page runs it
                               capture_output=True, timeout=120)
            self.assertEqual((r.returncode, r.stderr), (0, ""))
            return r.stdout

        out = brief(d)
        self.assertIn("orders.csv: 4 rows x 3 columns; 1 rows repeat an earlier row exactly", out)
        self.assertTrue(out.endswith("---- end of brief ----\n\n" + part(guide["write"], False)), out[-300:])
        self.assertNotIn("Held-out data", out)  # no held-out file here: that paragraph is not printed
        self.assertNotIn("step(", out)  # and no verb: a normal script calls none
        v = tmpdir("skill")  # the page on verbs: the whole script, then the holdout lines
        for name in ("orders.csv", "customers.csv"):
            write(v, name, read(os.path.join(d, name)))
        blocks = re.findall(r"```python\n(.*?)```", guide["verbs"], re.S)
        self.assertEqual(len(blocks), 2, "the whole script, then the holdout lines")
        write(v, "analysis.py", blocks[0])
        rc, got = wf(v, "exec", "analysis.py")
        self.assertEqual(rc, 0, got)
        self.assertIn("claim revenue: Revenue 5,030 over 3 orders, capped at 5000;", got)
        self.assertEqual(got.strip().split("\n")[-1], "submittable: last run ok, no blocking check failing")
        self.assertNotIn("warning", got)
        # the guide's own command on a normal script: what python prints, a line on what was recorded, the rerun's line
        write(d, "analysis.py", "import csv\n\nrows = list(csv.DictReader(open('orders.csv')))\n"
                                "total = sum(float(r['amount']) for r in rows)\nprint(total)\n")
        cmd = re.search(r"```bash\n(.*?)\n```", guide["write"], re.S).group(1)
        r = subprocess.run(cmd.replace("python3", shlex.quote(sys.executable)), shell=True, cwd=d, text=True, timeout=120,
                           capture_output=True, env=dict(os.environ, W=os.path.join(skill, "wf.py")))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "7050.5\nwf run 1: 2 results, 1 input file\n"
                                                                 "wf run 2 (cold verification): 2 of 2 results reproduced\n", ""))
        out = brief(d)  # the same command, once an analysis is recorded: its record and the other guide
        self.assertIn("\nwf brief: analysis.py is recorded in this folder: 2 runs, last ok", out)
        self.assertTrue(out.endswith("---- end of brief ----\n\n" + guide["read"]), out[-300:])
        self.assertNotIn("## Write an analysis", out)
        rc, out = wf(d, "brief", "--guide", "--guide-dir", os.path.join(skill, "guide"))  # either build, told where they are
        self.assertTrue(out.endswith("---- end of brief ----\n\n" + guide["read"]), out[-300:])
        rc, out = wf(d, "brief", "--guide", "--guide-dir", os.path.join(d, "no-such-folder"))  # no guide there: the brief alone
        self.assertEqual((rc, out.strip().split("\n")[-1]), (0, "---- end of brief ----"))
        e = tmpdir("skill")
        rows = ["%d,%d" % (x, 3 * x + (x * 7) % 5) for x in range(1, 41)]
        write(e, "train.csv", "x,y\n" + "\n".join(rows[:30]) + "\n")
        write(e, "test.csv", "x,y\n" + "\n".join(rows[30:]) + "\n")
        write(e, "analysis.py", '''# %% functions
import numpy as np, pandas as pd

MODELS = {"mean": 0, "line": 1}


def cv_score(train, m, k):
    err = []
    for f in np.array_split(np.arange(len(train)), k):
        fit, held = train.drop(train.index[f]), train.iloc[f]
        err.append(float(np.sqrt(np.mean((held.y - np.polyval(np.polyfit(fit.x, fit.y, MODELS[m]), held.x)) ** 2))))
    return {"rmse": float(np.mean(err))}


def test_score(train, test, m):
    return {"model": m, "rmse": float(np.sqrt(np.mean((test.y - np.polyval(np.polyfit(train.x, train.y, MODELS[m]), test.x)) ** 2)))}


# %% choose, then use the holdout once
''' + blocks[1])
        out = brief(e)  # a folder with a held-out file gets the paragraph on held-out data
        self.assertTrue(out.endswith("---- end of brief ----\n\n" + part(guide["write"], True)), out[-300:])
        self.assertIn("Held-out data (the brief marks it): make the choice first, then read the held-out file for the one "
                      "final number", out)
        rc, out = wf(e, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("ok check holdout_used_once (count, blocking): 1 of 1 uses", out)
        self.assertIn('decision model = "line"', out)
        self.assertEqual(out.strip().split("\n")[-1], "submittable: last run ok, no blocking check failing")
        rc, out = wf(e, "brief")
        self.assertIn("\n  heldout  [confirmatory]  line: held-out RMSE ", out)
        self.assertRegex(out, r"\n  test_score +model=\"line\", rmse=[\d.]+  <- train, test\*, model\n")

    def test_t_06_a_script_knows_its_path_and_an_error_says_what_to_do(self):
        d = project('''# %% a
import json, os

r = step(lambda: {"n": 3}, name="r")
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "answer.json"), "w") as f:
    json.dump(r.value, f)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.load(open(os.path.join(d, "answer.json"))), {"n": 3})
        os.remove(os.path.join(d, "answer.json"))
        nb = os.path.join(d, "all.ipynb")
        self.assertEqual(wf(d, "export", "analysis.py", "--target", "*", "-o", nb)[0], 0)
        rc, out = run_notebook(nb)  # the notebook gives the script a path too: the folder it runs in
        self.assertEqual(rc, 0, out)
        self.assertIn("1 of 1 results match the recorded run.", out)
        # text or a number beside a claim's results is typed text (S77): recorded as typed, labelled by `why`
        d = project('# %% a\nk = decide("k", "full")\nr = step(lambda: {"n": 1250, "rmse": 37.8159}, name="r")\n'
                    'claim("c", "{s}: RMSE {r.rmse:.2f} against {lim}", s=k.value, r=r, lim=37.6)\n'
                    'claim("d", "{r.rmse:.1f} on {n:,} rows", r=r, n=1250)\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn('" claim c: full: RMSE 37.82 against 37.6\n', out)
        self.assertNotIn("warning", out.split('" claim d')[0])
        self.assertIn("warning: the template types 1250 (= {r.n}); cite the field, so the text follows the result\n", out)
        rc, out = wf(d, "why", "analysis.py", "c")
        self.assertIn("  37.6  <- typed in the template, not filled from a result", out)
        for bad, want in (('claim("e", "{v}", v=[1, 2], r=r)', "claim('e'): 'v' is not a recorded result; scratch values "
                           "cannot be cited: pass the handle that step() or decide() returned (text or a number is taken as "
                           "typed text, a list is not)"),
                          ('claim("e", "{n} rows", n=1250)', "claim('e'): it cites no recorded result (n: scratch values "
                           "cannot be cited on their own); pass the results its numbers come from, as name=handle"),
                          ('claim("e", "{n.rows}", n=1250, r=r)', "claim('e'): the template could not be filled: KeyError")):
            d = project('# %% a\nr = step(lambda: {"n": 1250}, name="r")\n' + bad + "\n")
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual(rc, 1, out)
            self.assertIn(want, out)
        # a step function that takes name or seed receives what step() was given (S76); the notebook does the same
        d = project('''# %% a
import random


def score(x, name):
    return {"x": x, "name": name}


def draw(n, seed=0):
    return {"v": [random.Random(seed).random() for _ in range(n)]}


def by(x, group):
    return {"x": x}


def need(n, seed):
    return {"seed": seed, "v": [random.Random(seed).random() for _ in range(n)]}


first = step(score, 1, name="first")
a = step(draw, 2, seed=7, name="a")
b = step(draw, 2, seed=8, name="b")
c = step(draw, 2, name="c")
e = step(need, 2, name="e")
f = step(need, 2, seed=5, name="f")
claim("who", "{f.name}", f=first)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn('" claim who: first\n', out)
        vals = {n["name"]: n["digest"]["value"]["v"] for n in state(d)["nodes"].values() if n["name"] in "abc"}
        self.assertEqual(vals["a"], [random.Random(7).random() for _ in range(2)])
        self.assertEqual(vals["b"], [random.Random(8).random() for _ in range(2)])
        self.assertEqual(vals["c"], [random.Random(0).random() for _ in range(2)])  # no seed given: the function's default
        # a seed parameter with no default gets the step's seed: the one given, else the one wf derived and recorded (S83)
        got = {n["name"]: n["digest"]["value"] for n in state(d)["nodes"].values() if n["name"] in "ef"}
        used = {e["name"]: e["seed"] for e in ledger_events(d) if e["t"] == "step" and e.get("name") in ("e", "f") and "seed" in e}
        self.assertEqual((got["f"]["seed"], used["f"]), (5, 5))
        self.assertEqual(got["e"]["seed"], used["e"])
        self.assertEqual(got["e"]["v"], [random.Random(used["e"]).random() for _ in range(2)])
        self.assertEqual(wf(d, "exec", "analysis.py", "--cold")[0], 0)
        nb = os.path.join(d, "all.ipynb")
        self.assertEqual(wf(d, "export", "analysis.py", "--target", "*", "-o", nb)[0], 0)
        rc, out = run_notebook(nb)
        self.assertIn("6 of 6 results match the recorded run.", out)
        for call, want in (("step(by, 1, group=\"g\")", "step() keeps group for itself, so the function's parameter of that "
                            "name never gets a value: rename the parameter"),
                           ("step(lambda n, name: n, 2)", "give name= to step() and the function receives it too")):
            base = read(os.path.join(d, "analysis.py"))
            write(d, "analysis.py", base + call + "\n")
            rc, out = wf(d, "exec", "analysis.py")
            write(d, "analysis.py", base)
            self.assertEqual(rc, 1, out)
            self.assertIn(want, out)

    def test_t_08_a_run_says_which_files_it_wrote(self):
        src = '''# %% a
import json

r = step(lambda: {"n": 3, "share": 0.25}, name="r")
with open("answer.json", "w") as f:
    json.dump(r.value, f, indent=1)
with open("big.txt", "w") as f:
    f.write("x" * 700)
'''
        d = project(src)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        # a small file with its content, a larger one with its size: nobody has to print them to see them (S84)
        self.assertIn('\n  wrote answer.json (27 bytes): { "n": 3, "share": 0.25 }\n  wrote big.txt (700 bytes)\nmonitor: ', out)
        for args in (("exec", "analysis.py"), ("exec", "analysis.py", "--cold")):  # written again with the same content: not news
            rc, out = wf(d, *args)
            self.assertEqual(rc, 0, out)
            self.assertNotIn("wrote", out)
        write(d, "analysis.py", src.replace('"n": 3', '"n": 4'))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertIn('\n  wrote answer.json (27 bytes): { "n": 4, "share": 0.25 }\nmonitor: ', out)
        self.assertNotIn("big.txt", out)
        # a handle used as its data outside a step, and a claim made of a number of one's own: the error says what to do
        d = project('# %% a\nimport json\n\nr = step(lambda: {"n": 3}, name="r")\njson.dumps({"r": r})\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("Object of type Handle is not JSON serializable", out)
        self.assertIn("; a handle is not its data outside a step: use h.value there", out)
        d = project('# %% a\nclaim("rule", "ship below {thr}", thr=37.6)\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("a number you chose yourself is a decision: x = decide('x', value, why=...), then cite x", out)
        # a check whose predicate looked up what its view does not hold says what it was given (S85); the notebook agrees
        d = project('''# %% a
import pandas as pd

t = step(lambda: pd.DataFrame({"id": [1, 2, 2]}), name="t")
r = step(lambda: {"lo": 1}, name="r")
check("one_per_id", t, lambda d: d["columns"]["id"]["distinct"] == d["rows"])
check("low", r, lambda d: d.lo > 0)
check("fine", r, lambda d: d["lo"] > 0)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("FAIL check one_per_id (contract): predicate raised KeyError: 'distinct'; it was given "
                      '{"rows": 3, "cols": 1, "nulls": 0, "columns": {"id": {"name": "id", "dtype": "int64", "nulls": 0, "min": 1.0', out)
        self.assertIn("FAIL check low (contract): predicate raised AttributeError: 'dict' object has no attribute 'lo'; "
                      'it was given {"lo": 1}', out)
        self.assertIn("  ok check fine (contract)", out)

    def test_t_07_verify_reruns_in_a_scratch_copy_and_touches_nothing(self):
        d = project('''# %% a
def load(path):
    return {"n": len(open(path).read().split())}


r = step(load, ref("data.txt"), name="r")
check("some", r, lambda d: d["n"] > 0, blocking=True)
claim("size", "{r.n} words", r=r)
with open("out.txt", "w") as f:
    f.write(str(r.value["n"]))
''')
        write(d, "data.txt", "a b c\n")
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        os.remove(os.path.join(d, "out.txt"))
        ledger, files = read(os.path.join(d, ".wf", "ledger.jsonl")), sorted(os.listdir(d))
        cache = sorted(os.listdir(os.path.join(d, ".wf", "cache")))
        self.assertEqual(wf(d, "verify", "analysis.py"), (0, "wf verify: analysis.py rerun from scratch in a scratch copy (no "
                         "stored value was loaded): 1 of 1 results reproduced\n  the rerun wrote a file this folder does not "
                         "hold: out.txt (1 byte): 3\nverified: every recorded result, claim (1) and check (1) came out the "
                         "same\n"))
        write(d, "out.txt", "3")  # the deliverable as the script writes it: nothing to say
        self.assertEqual(wf(d, "verify", "analysis.py"), (0, "wf verify: analysis.py rerun from scratch in a scratch copy (no "
                         "stored value was loaded): 1 of 1 results reproduced\nverified: every recorded result, claim (1) and "
                         "check (1) came out the same\n"))
        write(d, "out.txt", "5")  # a deliverable that is not what the script writes: said, and the record still verifies
        rc, out = wf(d, "verify", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("\n  the rerun wrote a different out.txt (1 byte): 3\n", out)
        self.assertEqual(read(os.path.join(d, "out.txt")), "5")
        os.remove(os.path.join(d, "out.txt"))
        files = sorted(os.listdir(d))
        self.assertEqual(read(os.path.join(d, ".wf", "ledger.jsonl")), ledger)  # this folder is not touched
        self.assertEqual((sorted(os.listdir(d)), sorted(os.listdir(os.path.join(d, ".wf", "cache")))), (files, cache))
        write(d, "data.txt", "a b c d\n")  # the data changed after the recorded run: nothing matches the record
        rc, out = wf(d, "verify", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("0 of 0 results reproduced", out)
        self.assertIn("\n  not in the record (the script or its inputs changed since the last recorded run): r\n", out)
        self.assertIn("\n  claim size now reads: 4 words\n    recorded: 3 words\n", out)
        self.assertEqual(out.strip().split("\n")[-1], "NOT verified: the rerun does not give what the ledger records")
        d = project('# %% a\nimport os\n\nr = step(lambda: {"v": int.from_bytes(os.urandom(6), "big")}, name="r")\n'
                    'claim("v", "{r.v}", r=r)\n')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, out = wf(d, "verify", "analysis.py")  # a result that is not reproducible
        self.assertEqual(rc, 2, out)
        self.assertIn("0 of 1 results reproduced\n", out)
        self.assertRegex(out, r"\n  ! r +DIFFERS from the recorded result \(recorded -> now: v \S+ -> \S+; ")
        self.assertIn("\n  claims that cite a result that differs: v\n", out)
        e = tmpdir("verify")
        write(e, "analysis.py", "# %% a\n")
        self.assertEqual(wf(e, "verify", "analysis.py"), (1, "wf verify: analysis.py has no recorded run in this folder: there "
                                                             "is nothing to compare a rerun with\n"))
        self.assertFalse(os.path.exists(os.path.join(e, ".wf")))


if __name__ == "__main__":
    unittest.main()

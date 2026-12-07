#!/usr/bin/env python3
"""Acceptance scenarios for the wf proof of concept. Each runs in its own copy of the demo ledger and prints PASS or FAIL."""
import json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WF = os.path.join(ROOT, "wf.py")
WORK = os.path.join(ROOT, "demo", "work")
results = []


def wf(cwd, *args):
    r = subprocess.run([sys.executable, WF] + list(args), cwd=cwd, text=True, capture_output=True)
    return r.returncode, r.stdout + r.stderr


def copy():
    d = tempfile.mkdtemp(prefix="wfsc_")
    shutil.copytree(WORK, os.path.join(d, "w"))
    return os.path.join(d, "w")


def fresh(stage):
    d = tempfile.mkdtemp(prefix="wfsc_")
    shutil.copy(os.path.join(WORK, "analysis.stage%d.py" % stage), os.path.join(d, "analysis.py"))
    return d


def state(d):
    html = open(os.path.join(d, "monitor.html")).read()
    m = re.search(r'<script type="application/json" id="wf-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


def edit(d, fn):
    p = os.path.join(d, "analysis.py")
    s = open(p).read()
    s2 = fn(s)
    assert s2 != s, "edit changed nothing"
    open(p, "w").write(s2)


def record(name, ok, note):
    results.append((name, ok, note))
    print("%s  %-44s %s" % ("PASS" if ok else "FAIL", name, note))


def by_name(st, name, current=True):
    return [n for n in st["nodes"].values() if n["name"] == name and n["current"] == current]


# S1 unchanged rerun computes nothing
d = copy(); rc, out = wf(d, "exec", "analysis.py")
record("S1 rerun of an unchanged script", rc == 0 and "0 computed" in out and "nothing new" in out, out.splitlines()[0])

# S2 failed blocking check stops a strict run and a submit
d = fresh(2); rc, out = wf(d, "exec", "analysis.py", "--strict"); rc2, out2 = wf(d, "submit", "analysis.py")
record("S2 blocking check fails: strict exec, submit", rc == 2 and rc2 == 2 and "join_keeps_rows" in out2, "exit %d and %d; %s" % (rc, rc2, out2.strip()))

# S3 the fix passes and the failed attempt is kept as a dead end
st = state(WORK); chk = [c for c in st["checks"] if c["name"] == "join_keeps_rows"][0]
record("S3 fix passes, dead end kept", chk["ok"] and [h["ok"] for h in chk["history"]] == [False, True] and len(by_name(st, "join_vendor", False)) == 1,
       "history %s, %d dead join" % ([h["ok"] for h in chk["history"]], len(by_name(st, "join_vendor", False))))

# S4 a decision revised after results existed is flagged, and the trial count includes the dead ends
dec = [x for x in st["decisions"] if x["name"] == "outliers"][0]; grp = st["counts"]["groups"][0]
record("S4 revision flagged, k counts dead ends", len(dec["history"]) == 2 and len(dec["history"][1]["after_results"]) == 3 and grp["k"] == 6 and grp["current"] == 3,
       "after_results=%s, k=%d (%d current)" % (dec["history"][1]["after_results"], grp["k"], grp["current"]))

# S5 order: confirm is confirmatory, exploration is not
record("S5 confirmatory vs exploratory tags", by_name(st, "confirm")[0]["tag"] == "confirmatory" and by_name(st, "est_ancova")[0]["tag"] == "exploratory"
       and {c["name"]: c["tag"] for c in st["claims"]}["effect"] == "confirmatory", "confirm=%s est_ancova=%s" % (by_name(st, "confirm")[0]["tag"], by_name(st, "est_ancova")[0]["tag"]))

# S6 exported notebook reproduces every result with no wf and no agent
nb = os.path.join(tempfile.mkdtemp(), "rerun.ipynb"); wf(WORK, "export", "analysis.py", "--target", "effect", "-o", nb)
r = subprocess.run([sys.executable, os.path.join(HERE, "run_ipynb.py"), nb], cwd=tempfile.gettempdir(), text=True, capture_output=True)
record("S6 CLI notebook reproduces (plain Python)", "15 of 15 results match" in r.stdout, (re.findall(r"\d+ of \d+ results match.*", r.stdout) or [r.stderr[-200:]])[0])

# S7 sliced notebook holds fewer cells
nb2 = os.path.join(tempfile.mkdtemp(), "rerun.ipynb"); wf(WORK, "export", "analysis.py", "--target", "est_naive", "-o", nb2)
n_all, n_sl = len(json.load(open(nb))["cells"]), len(json.load(open(nb2))["cells"])
r = subprocess.run([sys.executable, os.path.join(HERE, "run_ipynb.py"), nb2], cwd=tempfile.gettempdir(), text=True, capture_output=True)
record("S7 lineage slice is smaller and still runs", n_sl < n_all and "13 of 13 results match" in r.stdout, "%d cells vs %d; %s" % (n_sl, n_all, (re.findall(r"\d+ of \d+ results match.*", r.stdout) or ["?"])[0]))

# S8 agent-free what-if: overriding a decision recomputes downstream only, and the ledger notices the holdout was used again
d = copy(); rc, out = wf(d, "exec", "analysis.py", "--set", 'spec="adj_headcount"', "--strict"); st8 = state(d)
ck = {c["name"]: c for c in st8["checks"]}
record("S8 override reruns downstream; budget gate fires", rc == 2 and "2 computed" in out and not ck["holdout_used_once"]["ok"] and not ck["effect_is_confirmatory"]["ok"]
       and by_name(st8, "confirm")[0]["tag"] == "exploratory", "%s; holdout %s; confirm now %s" % (out.splitlines()[0], ck["holdout_used_once"]["detail"], by_name(st8, "confirm")[0]["tag"]))

# S9 reading protected data outside a step counts against its budget
d = copy(); edit(d, lambda s: s.replace("# %% choices made before estimating", "# %% peek\nholdout.value.describe()\n\n# %% choices made before estimating"))
rc, out = wf(d, "exec", "analysis.py"); st9 = state(d); ck = {c["name"]: c for c in st9["checks"]}
record("S9 a peek at the holdout is counted", not ck["holdout_used_once"]["ok"] and "peek" in ck["holdout_used_once"]["detail"] and by_name(st9, "confirm")[0]["tag"] == "exploratory",
       "%s; confirm now %s" % (ck["holdout_used_once"]["detail"], by_name(st9, "confirm")[0]["tag"]))

# S10 editing a helper invalidates exactly the results that depend on it
d = copy(); edit(d, lambda s: s.replace("    XtX = X.T @ X\n", "    XtX = X.T @ X  # normal equations\n"))
rc, out = wf(d, "exec", "analysis.py")
record("S10 helper edit invalidates dependents only", "5 computed, 10 reused" in out, out.splitlines()[0])

# S11 a nondeterministic step is caught by cold verification
d = fresh(1); edit(d, lambda s: s + "\n# %% noise\ndef noisy(teams):\n    return {\"x\": float(np.random.default_rng().normal())}\n\nz = step(noisy, teams)\n")
wf(d, "exec", "analysis.py"); rc, out = wf(d, "exec", "analysis.py", "--cold")
record("S11 cold run flags a nondeterministic step", rc == 2 and "DIFFERS" in out and "4 of 5" in out, out.splitlines()[0])

# S12 a failing step stops the run, is recorded, and the next run recovers
d = fresh(1); edit(d, lambda s: s + "\n# %% broken\ndef broken(teams):\n    return teams[\"no_such_column\"]\n\nb = step(broken, teams)\n")
rc, out = wf(d, "exec", "analysis.py"); st12 = state(d)
edit(d, lambda s: s.replace('teams["no_such_column"]', 'teams[["team_id"]]')); rc2, out2 = wf(d, "exec", "analysis.py")
record("S12 failing step: recorded, then recovered", rc == 1 and st12["meta"]["status"] == "error" and by_name(st12, "broken")[0]["status"] == "error" and rc2 == 0 and "1 computed" in out2,
       "exit %d then %d; %s" % (rc, rc2, out2.splitlines()[0]))

# S13 a claim cannot cite a scratch value
d = fresh(1); edit(d, lambda s: s + '\n# %% bad claim\nn = len(teams.value)\nclaim("size", "There are {n} teams.", n=n)\n')
rc, out = wf(d, "exec", "analysis.py")
record("S13 scratch values cannot be cited", rc == 1 and "scratch values cannot be cited" in out, "exit %d" % rc)

# S14 plan without running: the declared graph, inputs and exit conditions
d = fresh(10); rc, out = wf(d, "plan", "analysis.py"); st14 = state(d)
record("S14 static plan before any run", rc == 0 and not st14["runs"] and len(st14["plan"]["nodes"]) == 17 and len(st14["plan"]["checks"]) == 10 and "exit: join_keeps_rows [blocking]" in out,
       "%d declared nodes, %d exit conditions, %d claims, 0 runs" % (len(st14["plan"]["nodes"]), len(st14["plan"]["checks"]), len(st14["plan"]["claims"])))
shutil.copy(os.path.join(d, "monitor.html"), os.path.join(tempfile.gettempdir(), "wf_plan_only.html"))

# S16 a review is bound to one exact version: change the reviewed decision and the approval no longer counts
d = copy(); wf(d, "exec", "analysis.py", "--set", 'spec="adj_headcount"'); ck = {c["name"]: c for c in state(d)["checks"]}
record("S16 review is void once the reviewed thing changes", not ck["spec_was_reviewed"]["ok"] and "no review" in ck["spec_was_reviewed"]["detail"], ck["spec_was_reviewed"]["detail"])

# S17 receipt: a required function must be upstream; bypass it and the lineage check fails
d = copy(); edit(d, lambda s: s.replace("joined = step(join_vendor, spend, vmap)", "joined = step(join_vendor, spend, vendor_map)"))
rc, out = wf(d, "exec", "analysis.py", "--strict"); ck = {c["name"]: c for c in state(d)["checks"]}
record("S17 required function bypassed: receipt check fails", rc == 2 and not ck["dedupe_ran_upstream"]["ok"] and "dedupe_vendor_map" in ck["dedupe_ran_upstream"]["detail"] and not ck["join_keeps_rows"]["ok"],
       "%s; join: %s" % (ck["dedupe_ran_upstream"]["detail"], ck["join_keeps_rows"]["detail"]))

# Q1 to Q4: the ledger read as a knowledge graph. Answers must be exact and fit one screen.
rc, out = wf(WORK, "why", "analysis.py", "effect"); n = len(out.strip().splitlines())
record("Q1 why a claim says what it says", all(x in out for x in ["<- confirm", "data path: load_teams", "outliers =", "REVISED after results existed", "reviewed ok by owner",
       "flag significant_at_alpha", "order: confirmatory"]) and n <= 25, "%d lines, %d chars" % (n, len(out)))
rc, out = wf(WORK, "trace", "analysis.py", "join_vendor"); rc2, out2 = wf(WORK, "trace", "analysis.py", "spend")
record("Q2 trace a result and a column over time", "2 versions" in out and "failed join_keeps_rows" in out and "rewired load_vendor_map -> dedupe_vendor_map" in out
       and "born    load_spend" in out2 and "new columns: pre, post" in out2 and "claims downstream" in out2,
       "result: %d lines; column: %d lines" % (len(out.strip().splitlines()), len(out2.strip().splitlines())))
rc, out = wf(WORK, "lessons", "analysis.py"); kinds = [l.split()[0] for l in out.splitlines()[1:] if l and not l.startswith(" ")]
record("Q3 lessons are derived with cause and effect", {"lesson", "fix", "revision", "selection", "replication", "open"} <= set(kinds) and "cause: input vendor_map" in out
       and "p 8.825e-06 -> 0.05626" in out and len(out.strip().splitlines()) <= 30, "%s; %d lines" % (sorted(set(kinds)), len(out.strip().splitlines())))
f = lambda *a: wf(WORK, "find", "analysis.py", *a)[1].strip().splitlines()
g = json.loads(wf(WORK, "graph", "analysis.py")[1])
record("Q4 find on any dimension; graph has typed edges", len(f("--status", "dead")) == 5 and len(f("--down", "holdout")) == 1 and len(f("--col", "soft_share")) == 3
       and len(f("--tag", "confirmatory")) == 1 and len(f("--kind", "result", "--group", "spec", "--status", "current")) == 3 and {e["type"] for e in g["edges"]} <= set(g["edge_types"])
       and {"input", "decides", "evidence", "cites", "checks", "revises", "supersedes", "reviews", "counts", "replicates"} == {e["type"] for e in g["edges"]},
       "%d nodes, %d edges, %d edge types" % (len(g["nodes"]), len(g["edges"]), len({e["type"] for e in g["edges"]})))

# S15 live mode: while a run is open, the page on disk says it is running and asks to be refreshed
import time
d = fresh(1); edit(d, lambda s: s + "\n# %% slow\nimport time\ndef slow(teams):\n    time.sleep(2.5)\n    return {\"n\": len(teams)}\n\ns = step(slow, teams)\n")
pr = subprocess.Popen([sys.executable, WF, "exec", "analysis.py", "--live"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
mid = None
for _ in range(40):
    time.sleep(0.1)
    if os.path.exists(os.path.join(d, "monitor.html")):
        try:
            mid = state(d)["meta"]
        except Exception:
            mid = None
        if mid and mid["live"]:
            break
pr.wait(); end = state(d)["meta"]
record("S15 live mode: page follows an open run", bool(mid) and mid["live"] and mid["status"] == "running" and end["live"] is False and end["status"] == "ok",
       "mid-run: live=%s status=%s; after: live=%s status=%s" % (mid and mid["live"], mid and mid["status"], end["live"], end["status"]))

print("\n%d of %d scenarios passed" % (sum(1 for _, ok, _ in results if ok), len(results)))
json.dump([{"name": n, "ok": ok, "note": note} for n, ok, note in results], open(os.path.join(tempfile.gettempdir(), "wf_scenarios.json"), "w"), indent=1)

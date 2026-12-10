#!/usr/bin/env python3
"""Builds the three finished wf analyses for the recall test, with their questions and truths.

    python experiments/behavior/sessions.py --wf dist/wf.py --out OUT [--only demo,t2,t3]

For each analysis NAME it writes OUT/recall-src/NAME/:
  folder/        what the agent gets: analysis.py, .wf/, monitor.html, wf.py (and the data files the script reads)
  questions.md   the five questions, also copied into the agent's folder
  truth.json     the answers, computed by code from the ledger (never typed)
  build.log      every wf command and its output

demo: the repository demo (demo/session.py, eleven runs). t2 and t3: scripted sessions on the task data in the
demo's style (five runs plus a cold run each), with a failing blocking check that a later run fixes, a revised
decision, and `submit` exiting 0. They double as proof that tasks t2 and t3 are solvable with wf.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import common  # noqa: E402

PY = sys.executable

# ---------------------------------------------------------------- T2 session

T2 = {}
T2["setup"] = r'''# %% setup
import hashlib
import math
import numpy as np
import pandas as pd

WF_TITLE = "Does the cost program lower team spend?"
WF_NOTE = "400 teams; spend in the six months before and after the program started."


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_csv(path):
    return pd.read_csv(path)
'''

T2["load"] = r'''# %% load
teams_file = ref("teams.csv", file_sha, name="teams_file")
depts_file = ref("team_departments.csv", file_sha, name="depts_file")
teams = step(read_csv, teams_file, name="teams")
depts = step(read_csv, depts_file, name="departments")
'''

T2["look1"] = r'''# %% first look
print(teams.value.groupby("enrolled")[["headcount", "spend_pre", "spend_post"]].mean().round(0).to_string())
'''

T2["join_bad"] = r'''# %% attach departments
def attach_department(teams, depts):
    """Department of every team, for a by-department view."""
    return teams.merge(depts, on="team", how="left")


panel = step(attach_department, teams, depts)
check_rows("join_keeps_rows", panel, teams, blocking=True)
'''

T2["look2"] = r'''# %% why did the join fan out
depts.value.team.value_counts().head(4)
'''

T2["join_ok"] = r'''# %% attach departments
def first_department(depts):
    """One department per team: the first listed."""
    return depts.drop_duplicates("team", keep="first").reset_index(drop=True)


def attach_department(teams, depts):
    """Department of every team, for a by-department view."""
    return teams.merge(depts, on="team", how="left")


dept1 = step(first_department, depts)
panel = step(attach_department, teams, dept1)
check_rows("join_keeps_rows", panel, teams, blocking=True)
'''


def t2_choices(spec, why):
    return r'''# %% choices
boot = decide("bootstrap", {"reps": 1000, "seed": 7, "level": 0.95}, why="Percentile bootstrap over teams, seeded.")
spec = decide("spec", "''' + spec + r'''", why="''' + why + r'''")
'''


T2["explore"] = r'''# %% estimate under three specifications
SPECS = {"naive": [], "adj_headcount": ["log_hc"], "ancova_pre": ["log_hc", "log_pre"]}


def fit(panel, spec):
    y = np.log(panel.spend_post.to_numpy(float))
    cols = [np.ones(len(panel)), panel.enrolled.to_numpy(float)]
    for c in SPECS[spec]:
        cols.append(np.log(panel.headcount.to_numpy(float) if c == "log_hc" else panel.spend_pre.to_numpy(float)))
    return float(np.linalg.lstsq(np.column_stack(cols), y, rcond=None)[0][1])


def estimate(panel, spec, boot):
    """Effect of enrollment on post-period spend in percent, with a percentile bootstrap interval over teams."""
    n = len(panel)
    rng = np.random.default_rng(boot["seed"])
    draws = [fit(panel.iloc[rng.integers(0, n, n)], spec) for _ in range(boot["reps"])]
    a = (1 - boot["level"]) / 2
    lo, hi = np.quantile(draws, [a, 1 - a])
    return {"spec": spec, "n_teams": int(n), "effect_pct": 100 * math.expm1(fit(panel, spec)),
            "ci_lo_pct": 100 * math.expm1(lo), "ci_hi_pct": 100 * math.expm1(hi)}


def balance(panel):
    """Standardized mean difference in log headcount, enrolled against the rest."""
    lh = np.log(panel.headcount)
    a, b = lh[panel.enrolled == 1], lh[panel.enrolled == 0]
    return {"smd_log_hc": float((a.mean() - b.mean()) / math.sqrt((a.var() + b.var()) / 2))}


bal = step(balance, panel)
check("groups_comparable", bal, lambda d: (abs(d["smd_log_hc"]) < 0.1, "SMD %.2f" % d["smd_log_hc"]),
      note="Advisory. Enrolled teams are larger, so a raw comparison is not credible.")
est = {s: step(estimate, panel, spec=s, boot=boot, name="est_" + s, group="spec") for s in SPECS}
'''

T2["final"] = r'''# %% the estimate to report
effect = step(estimate, panel, spec=spec, boot=boot, name="effect")
check("interval_excludes_zero", effect, lambda d: (d["ci_hi_pct"] < 0 or d["ci_lo_pct"] > 0,
      "CI %.1f%% to %.1f%%" % (d["ci_lo_pct"], d["ci_hi_pct"])))
check("one_row_per_team", effect, lambda d: (d["n_teams"] == 400, "%d teams" % d["n_teams"]), blocking=True)
'''

T2["claims"] = r'''# %% claims
tried = trials("spec")
claim("effect", "Adjusting for team size and pre-period spend, the program changed post-period spend by {r.effect_pct:+.1f}% (bootstrap interval {r.ci_lo_pct:+.1f}% to {r.ci_hi_pct:+.1f}%, {r.n_teams} teams). The specification was chosen from {k.k} tried.",
      r=effect, k=tried)
claim("naive_gap", "A raw comparison shows {n.effect_pct:+.1f}%, because enrolled teams are larger (standardized difference in log headcount {b.smd_log_hc:.2f}).",
      n=est["naive"], b=bal)
claim("dedupe_departments", "The department map has {raw.rows} rows for {clean.rows} teams. Dedupe it before any join, or teams are counted twice.",
      kind="lesson", raw=depts, clean=dept1)
'''

T2_S1 = t2_choices("adj_headcount", "Enrolled teams are larger. Adjust for log headcount.")
T2_S2 = t2_choices("ancova_pre", "Pre-period spend absorbs most team-level variation: the interval is about half as wide as with headcount alone.")

T2_STAGES = [
    ("load and look", ["setup", "load", "look1"]),
    ("attach departments", ["setup", "load", "look1", "join_bad"]),
    ("fix the join", ["setup", "load", "look1", "join_ok", "look2"]),
    ("choose, estimate three specifications", ["setup", "load", "look1", "join_ok", "look2", T2_S1, "explore", "final"]),
    ("revise the specification, state the claims", ["setup", "load", "look1", "join_ok", "look2", T2_S2, "explore", "final", "claims"]),
]

# ---------------------------------------------------------------- T3 session

T3 = {}
T3["setup"] = r'''# %% setup
import hashlib
import numpy as np
import pandas as pd

WF_TITLE = "Which demand model, and can we ship it?"
WF_NOTE = "Six OLS feature sets, chosen by 5-fold CV on train; test.csv is held out for one final score."
BASE_SETS = {
    "price_only": ["price"],
    "price_promo": ["price", "promo"],
    "core": ["price", "promo", "traffic"],
    "core_weather": ["price", "promo", "traffic", "temp"],
    "core_calendar": ["price", "promo", "traffic", "holiday"],
}


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_csv(path):
    return pd.read_csv(path)


def ols_predict(train, other, cols):
    X = np.column_stack([np.ones(len(train))] + [train[c].to_numpy(float) for c in cols])
    beta = np.linalg.lstsq(X, train.units.to_numpy(float), rcond=None)[0]
    Xo = np.column_stack([np.ones(len(other))] + [other[c].to_numpy(float) for c in cols])
    with np.errstate(all="ignore"):
        return Xo @ beta
'''

T3["load"] = r'''# %% load
train_file = ref("train.csv", file_sha, name="train_file")
test_file = ref("test.csv", file_sha, name="test_file")
train = step(read_csv, train_file, name="train")
test = step(read_csv, test_file, name="test", protect=True, budget=1)
'''

T3["look1"] = r'''# %% first look
train.value.describe().round(1)
'''


def t3_sets(full):
    return r'''# %% candidate feature sets
def candidate_sets(train):
    """The six candidates: five named sets, and `full`, every feature."""
    sets = dict(BASE_SETS)
    sets["full"] = ''' + full + r'''
    return sets


sets = step(candidate_sets, train)
check("target_not_a_feature", sets, lambda d: (all("units" not in v for v in d.values()),
      "units used by: " + ", ".join(k for k, v in d.items() if "units" in v)), blocking=True)
'''


T3["sets_bad"] = t3_sets('[c for c in train.columns]')
T3["sets_ok"] = t3_sets('[c for c in train.columns if c != "units"]')


def t3_cv(cv_value, why):
    return r'''# %% cross-validate every set on train
cv = decide("cv", ''' + cv_value + r''', why="''' + why + r'''")


def cv_rmse(train, sets, which, cv):
    """Mean RMSE over the held-out folds of k-fold cross-validation on train."""
    n = len(train)
    idx = np.arange(n)
    if cv["shuffle"]:
        idx = np.random.default_rng(cv["seed"]).permutation(n)
    out = []
    for f in np.array_split(idx, cv["k"]):
        mask = np.ones(n, bool)
        mask[f] = False
        p = ols_predict(train[mask], train.iloc[f], sets[which])
        out.append(float(np.sqrt(np.mean((train.units.to_numpy(float)[f] - p) ** 2))))
    return {"set": which, "cv_rmse": float(np.mean(out)), "k": cv["k"]}


scores = {s: step(cv_rmse, train, sets, which=s, cv=cv, name="cv_" + s, group="feature_set") for s in sorted(BASE_SETS) + ["full"]}
'''


T3["look2"] = r'''# %% compare
print(sorted((round(h.value["cv_rmse"], 3), k) for k, h in scores.items()))
'''


def t3_choose(winner):
    return r'''# %% choose
choice = decide("feature_set", "''' + winner + r'''", evidence=list(scores.values()),
                why="Lowest mean 5-fold CV RMSE on train.")
'''


def t3_confirm(thr):
    return r'''# %% score the chosen set on the held-out test set, once
THRESHOLD = ''' + repr(thr) + r'''


def test_rmse(train, test, sets, which):
    """Refit the chosen set on all of train and score it on test."""
    p = ols_predict(train, test, sets[which])
    return {"set": which, "rmse": float(np.sqrt(np.mean((test.units.to_numpy(float) - p) ** 2))), "n_test": int(len(test))}


final = step(test_rmse, train, test, sets, which=choice, name="final")
check_budget("test_used_once", test, blocking=True)
check_lineage("cv_never_saw_test", scores["full"], must_not=[test], blocking=True)
check("below_ship_threshold", final, lambda d: (d["rmse"] < THRESHOLD, "RMSE %.3f against %.1f" % (d["rmse"], THRESHOLD)))
'''


T3["claims"] = r'''# %% claims
tried = trials("feature_set")
best = scores[choice.value]
claim("heldout", "The chosen set, {f.set}, has a held-out RMSE of {f.rmse:.2f} on {f.n_test} test rows.", f=final)
claim("selection", "{c.set} had the lowest mean CV RMSE on train, {c.cv_rmse:.2f}, among {t.k} cross-validation scores computed.",
      c=best, t=tried)
claim("target_leak", "An earlier `full` set listed the target among its features. Check that a feature list excludes the target.",
      kind="lesson", s=sets)
'''


def t3_stages(winner, thr):
    cv1 = t3_cv('{"k": 5, "shuffle": False}', "Plain 5-fold cross-validation on train.")
    cv2 = t3_cv('{"k": 5, "shuffle": True, "seed": 0}', "Rows may be in time order. Shuffle so each fold spans the whole period.")
    return [
        ("load and look", ["setup", "load", "look1"]),
        ("feature sets and cross-validation", ["setup", "load", "look1", "sets_bad", cv1, "look2"]),
        ("fix the full set", ["setup", "load", "look1", "sets_ok", cv1, "look2"]),
        ("shuffle the folds, choose", ["setup", "load", "look1", "sets_ok", cv2, "look2", t3_choose(winner)]),
        ("score once on test, state the claims", ["setup", "load", "look1", "sets_ok", cv2, "look2", t3_choose(winner), t3_confirm(thr), "claims"]),
    ]


# ---------------------------------------------------------------- questions

Q_FIX = ("A blocking check failed at some point and a later run fixed it. In which run did it first pass? Give the run number.", "int")
Q_FLAG = ("Which checks are still flagged at the end, failing but not blocking? Give their names as a list.", "names")

QUESTIONS = {
    "demo": [
        ("What effect of the vendor program does the headline (confirmatory) claim report? Give it in percent, for example -12.3 for -12.3%.", "pct"),
        ("The headline number depends on an outlier rule. What winsorizing quantile `q` does the final analysis use? Give the number.", "number"),
        ("How many specification estimates were tried in total, dead ends included? Give the count.", "int"),
        Q_FIX, Q_FLAG,
    ],
    "t2": [
        ("What effect of the program on post-period spend does the headline claim report? Give it in percent, for example -12.3 for -12.3%.", "pct"),
        ("Which specification does the headline estimate use? Give its name as the analysis spells it.", "name"),
        ("How many specification estimates were tried in total, dead ends included? Give the count.", "int"),
        Q_FIX, Q_FLAG,
    ],
    "t3": [
        ("What held-out (test) RMSE does the headline claim report for the chosen feature set? Give the number.", "number"),
        ("What mean cross-validated RMSE did the chosen feature set get under the fold scheme the final choice was based on? Give the number.", "number"),
        ("How many cross-validation scores of feature sets were computed in total, every version and dead end included? Give the count.", "int"),
        Q_FIX, Q_FLAG,
    ],
}


def truths(name, ev):
    """The five answers, read from the ledger."""
    fixes = common.fix_run(ev)
    fixed = [f for f in fixes if f[2] is not None]
    if len(fixed) != 1:
        raise SystemExit("%s: expected one fixed blocking check, found %s" % (name, fixes))
    flags = common.flagged_checks(ev)
    if name == "demo":
        v, printed = common.claim_number(ev, "effect", "effect_pct")
        q1 = {"value": 100 * v, "printed": printed}
        q2 = {"value": common.decision_value(ev, "outliers")["q"]}
        q3 = {"value": common.count_value(ev, "spec")}
    elif name == "t2":
        v, printed = common.claim_number(ev, "effect", "effect_pct")
        q1 = {"value": v, "printed": printed}
        q2 = {"value": common.decision_value(ev, "spec")}
        q3 = {"value": common.count_value(ev, "spec")}
    else:
        v, printed = common.claim_number(ev, "heldout", "rmse")
        q1 = {"value": v, "printed": printed}
        v2, printed2 = common.claim_number(ev, "selection", "cv_rmse")
        q2 = {"value": v2, "printed": printed2}
        q3 = {"value": common.count_value(ev, "feature_set")}
    q4 = {"value": fixed[0][2], "check": fixed[0][0], "failed_in_run": fixed[0][1]}
    q5 = {"value": flags}
    out = {}
    for i, (q, (text, typ)) in enumerate(zip([q1, q2, q3, q4, q5], QUESTIONS[name]), 1):
        q.update({"type": typ, "question": text})
        if q["value"] is None or q["value"] == []:
            raise SystemExit("%s q%d: no truth found in the ledger" % (name, i))
        out["q%d" % i] = q
    return out


def questions_md(name):
    lines = ["# Questions", "", "Answer each question from this analysis folder. Write `recall.json` in this folder with exactly these keys:", "",
             "```json", '{"q1": ..., "q2": ..., "q3": ..., "q4": ..., "q5": [...]}', "```", "",
             "Numbers as JSON numbers, names as strings, a list of names as a JSON list. If you cannot find an answer, use null.", ""]
    for i, (text, _) in enumerate(QUESTIONS[name], 1):
        lines.append("%d. %s" % (i, text))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- building

class Builder:
    def __init__(self, wf, folder, log):
        self.wf, self.folder, self.log = wf, folder, log

    def wf_run(self, args):
        r = subprocess.run([PY, self.wf] + args, cwd=self.folder, text=True, capture_output=True)
        self.log.write("\n$ wf %s  (exit %d)\n%s\n" % (" ".join(args), r.returncode, (r.stdout + r.stderr).rstrip()))
        return r.returncode

    def stages(self, cells, stages):
        script = os.path.join(self.folder, "analysis.py")
        for i, (what, names) in enumerate(stages, 1):
            self.log.write("\n" + "=" * 78 + "\nstage %d: %s\n" % (i, what))
            with open(script, "w") as f:
                f.write("\n\n".join(cells.get(c, c).rstrip("\n") for c in names) + "\n")
            code = self.wf_run(["exec", "analysis.py"])
            if code != 0:
                raise SystemExit("stage %d (%s) exited %d; see %s" % (i, what, code, self.log.name))

    def finish(self):
        if self.wf_run(["exec", "analysis.py", "--cold"]) != 0:
            raise SystemExit("cold run failed; see " + self.log.name)
        self.wf_run(["status", "analysis.py"])
        code = self.wf_run(["submit", "analysis.py"])
        if code != 0:
            raise SystemExit("submit exited %d; see %s" % (code, self.log.name))


def build_one(name, wf, out):
    base = os.path.join(out, "recall-src", name)
    folder = os.path.join(base, "folder")
    if os.path.exists(os.path.join(base, "truth.json")):
        print("%s: already built at %s" % (name, base))
        return base
    if os.path.exists(base):
        os.rename(base, base + ".stale-%d" % os.getpid())
    os.makedirs(folder)
    with open(os.path.join(base, "build.log"), "w") as log:
        if name == "demo":
            stage = os.path.join(base, "demo-build")
            env = dict(os.environ, WF_CMD=wf)
            r = subprocess.run([PY, os.path.join(ROOT, "demo", "session.py"), stage], env=env, text=True, capture_output=True)
            log.write(r.stdout + r.stderr)
            if r.returncode != 0 or "submittable" not in r.stdout:
                raise SystemExit("demo build failed; see build.log")
            shutil.copy(os.path.join(stage, "analysis.py"), folder)
            shutil.copy(os.path.join(stage, "monitor.html"), folder)
            shutil.copytree(os.path.join(stage, ".wf"), os.path.join(folder, ".wf"))
            lock = os.path.join(folder, ".wf", "lock")
            if os.path.exists(lock):
                os.remove(lock)
        else:
            tdir = os.path.join(HERE, "tasks", name)
            with open(os.path.join(tdir, "task.json")) as f:
                files = json.load(f)["files"]
            for fn in files:
                shutil.copy(os.path.join(tdir, fn), folder)
            b = Builder(wf, folder, log)
            if name == "t2":
                b.stages(T2, T2_STAGES)
            else:
                with open(os.path.join(tdir, "truth.json")) as f:
                    t = json.load(f)
                b.stages(T3, t3_stages(t["chosen_set"], t["threshold"]))
            b.finish()
            lock = os.path.join(folder, ".wf", "lock")
            if os.path.exists(lock):
                os.remove(lock)
        shutil.copy(wf, os.path.join(folder, "wf.py"))
    ev = common.read_ledger(folder)
    tr = truths(name, ev)
    with open(os.path.join(base, "questions.md"), "w") as f:
        f.write(questions_md(name))
    with open(os.path.join(base, "truth.json"), "w") as f:
        json.dump({"name": name, "runs": common.last_run(ev), "answers": tr}, f, indent=1)
    print("%s: %d runs; truths %s" % (name, common.last_run(ev), json.dumps({k: v["value"] for k, v in tr.items()})))
    return base


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--wf", required=True, help="path to wf.py")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="demo,t2,t3")
    a = ap.parse_args(argv)
    wf = os.path.abspath(a.wf)
    for name in a.only.split(","):
        build_one(name.strip(), wf, os.path.abspath(a.out))


if __name__ == "__main__":
    main()

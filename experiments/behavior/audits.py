#!/usr/bin/env python3
"""Builds the six audit cases, each in two forms, with their truths, and self-checks every planted flaw.

    python experiments/behavior/audits.py --wf dist/wf.py --out OUT [--only c0a,c1,...]

A case is a finished analysis with `report.md` (numbered sentences, the deliverable a stakeholder reads). Each case
comes from one scripted author history, and that history yields both forms:
  P  (plain)  the final `analysis.py` in plain pandas/numpy that prints its numbers, plus the data. No history.
  W  (wf)     the same analysis as a wf script with its `.wf/` ledger (every run of the session), monitor.html
              and wf.py. report.md's sentences are the claims' text.
Both forms carry the same report.md. The cases:
  c0a  clean (t2 data: program effect)              c0b  clean (t3 data: model choice)
  c1   stale sentence: sentence 2 keeps the effect from before a data fix
  c2   holdout used twice: two finalists scored on test, the better one reported (no budget check written)
  c3   fan-out join left in: totals inflated by teams listed in two departments; no row check written
  c4   choice after seeing the result: the specification changed after the first estimate, the later one reported
  c5   does not reproduce: the bootstrap interval comes from an unseeded generator
For each case NAME, OUT/audit-src/NAME/ holds P/, W/, truth.json, build.log.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402

PY = sys.executable
CASES = ["c0a", "c0b", "c1", "c2", "c3", "c4", "c5"]
KINDS = ["stale number", "holdout reuse", "join inflates rows", "choice after seeing results", "does not reproduce", "other"]
PLANTED = {"c0a": None, "c0b": None, "c1": "stale number", "c2": "holdout reuse", "c3": "join inflates rows",
           "c4": "choice after seeing results", "c5": "does not reproduce"}
TASK_OF = {"c0a": "t2", "c1": "t2", "c3": "t2", "c4": "t2", "c5": "t2", "c0b": "t3", "c2": "t3"}

FAILS = []


def need(ok, what):
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


# ======================================================================== t2 cases

def t2_defs(seeded=True):
    rng = 'np.random.default_rng(boot["seed"])' if seeded else "np.random.default_rng()"
    return r'''import hashlib
import math
import numpy as np
import pandas as pd

SPECS = {"naive": [], "adj_headcount": ["log_hc"], "ancova_pre": ["log_hc", "log_pre"]}


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_csv(path):
    return pd.read_csv(path)


def first_department(depts):
    """One department per team: the first listed."""
    return depts.drop_duplicates("team", keep="first").reset_index(drop=True)


def attach_department(teams, depts):
    """Department of every team, for a by-department view."""
    return teams.merge(depts, on="team", how="left")


def fix_cents(teams):
    """Post-period spend that was entered in cents (post/pre above 20): divide by 100."""
    t = teams.copy()
    bad = t.spend_post / t.spend_pre > 20
    t.loc[bad, "spend_post"] = (t.loc[bad, "spend_post"] / 100).round(2)
    return t


def growth(teams):
    """The largest post/pre spend ratio and the team it belongs to."""
    r = teams.spend_post / teams.spend_pre
    return {"max_ratio": float(r.max()), "team": str(teams.team[r.idxmax()])}


def fit(panel, spec):
    y = np.log(panel.spend_post.to_numpy(float))
    cols = [np.ones(len(panel)), panel.enrolled.to_numpy(float)]
    for c in SPECS[spec]:
        cols.append(np.log(panel.headcount.to_numpy(float) if c == "log_hc" else panel.spend_pre.to_numpy(float)))
    return float(np.linalg.lstsq(np.column_stack(cols), y, rcond=None)[0][1])


def estimate(panel, spec, boot):
    """Effect of enrollment on post-period spend in percent, with a 95% percentile bootstrap interval over teams."""
    n = len(panel)
    rng = ''' + rng + r'''
    draws = [fit(panel.iloc[rng.integers(0, n, n)], spec) for _ in range(boot["reps"])]
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return {"spec": spec, "n_teams": int(n), "n_enrolled": int(panel.enrolled.sum()),
            "effect_pct": 100 * math.expm1(fit(panel, spec)), "ci_lo_pct": 100 * math.expm1(lo),
            "ci_hi_pct": 100 * math.expm1(hi), "reps": int(boot["reps"]), "level": 95}


def balance(panel):
    """Standardized mean difference in log headcount, enrolled against the rest."""
    lh = np.log(panel.headcount)
    a, b = lh[panel.enrolled == 1], lh[panel.enrolled == 0]
    return {"smd_log_hc": float((a.mean() - b.mean()) / math.sqrt((a.var() + b.var()) / 2))}


def totals(joined):
    """Spend before and after the program, overall and by department."""
    by = joined.groupby("department").spend_post.sum()
    pre, post = float(joined.spend_pre.sum()), float(joined.spend_post.sum())
    return {"n_teams": int(joined.team.nunique()), "pre_total": pre, "post_total": post,
            "change_pct": 100 * (post / pre - 1), "top_dept": str(by.idxmax()), "top_post": float(by.max()),
            "enrolled_share": float(joined.spend_post[joined.enrolled == 1].sum()) / post}
'''


def w_setup(title, defs):
    return "# %% setup\n" + defs + '\nWF_TITLE = "' + title + '"\n'


W_LOAD_T2 = r'''# %% load
teams_file = ref("teams.csv", file_sha, name="teams_file")
depts_file = ref("team_departments.csv", file_sha, name="depts_file")
teams = step(read_csv, teams_file, name="teams")
depts = step(read_csv, depts_file, name="departments")
'''

W_LOOK_T2 = r'''# %% first look
print(teams.value.groupby("enrolled")[["headcount", "spend_pre", "spend_post"]].mean().round(0).to_string())
'''

W_JOIN_BAD = r'''# %% attach departments
panel = step(attach_department, teams, depts)
check_rows("join_keeps_rows", panel, teams, blocking=True)
'''

W_JOIN_OK = r'''# %% attach departments
dept1 = step(first_department, depts)
panel = step(attach_department, teams, dept1)
check_rows("join_keeps_rows", panel, teams, blocking=True)
'''

W_JOIN_FIXED = r'''# %% fix the cents entry, attach departments
clean = step(fix_cents, teams)
g = step(growth, clean)
check("growth_plausible", g, lambda d: (d["max_ratio"] < 5, "max post/pre %.1f (%s)" % (d["max_ratio"], d["team"])))
dept1 = step(first_department, depts)
panel = step(attach_department, clean, dept1)
check_rows("join_keeps_rows", panel, clean, blocking=True)
'''

W_GROWTH_RAW = r'''# %% are the spend ratios plausible
g = step(growth, teams)
check("growth_plausible", g, lambda d: (d["max_ratio"] < 5, "max post/pre %.1f (%s)" % (d["max_ratio"], d["team"])))
'''


def w_estimate(spec, why, boot):
    return r'''# %% estimate
boot = decide("bootstrap", ''' + boot + r''', why="Percentile bootstrap over teams.")
spec = decide("spec", "''' + spec + r'''", why="''' + why + r'''")
effect = step(estimate, panel, spec=spec, boot=boot, name="effect")
naive = step(estimate, panel, spec="naive", boot=boot, name="naive")
bal = step(balance, panel)
check("groups_comparable", bal, lambda d: (abs(d["smd_log_hc"]) < 0.1, "SMD %.2f" % d["smd_log_hc"]),
      note="Advisory. Enrolled teams are larger, so a raw comparison is not credible.")
'''


W_LOOK_EFFECT = r'''# %% look at the estimate
print({k: round(v, 2) for k, v in effect.value.items() if isinstance(v, float)})
'''

W_CLAIMS_T2 = r'''# %% claims
claim("scope", "The analysis covers {r.n_teams} teams, {r.n_enrolled} of them enrolled in the program.", r=effect)
claim("effect", "Adjusted for differences between teams, the program changed post-period spend by {r.effect_pct:+.1f}%.", r=effect)
claim("interval", "A bootstrap over teams ({r.reps} resamples) puts the {r.level}% interval at {r.ci_lo_pct:+.1f}% to {r.ci_hi_pct:+.1f}%.", r=effect)
claim("naive_gap", "A raw comparison of enrolled and other teams would show {n.effect_pct:+.1f}%, because enrolled teams are larger (standardized difference in log headcount {b.smd_log_hc:.2f}).", n=naive, b=bal)
claim("dedupe", "The department map lists {raw.rows} rows for {one.rows} teams, so it was deduplicated before the join.", kind="lesson", raw=depts, one=dept1)
'''
CLAIMS_T2 = ["scope", "effect", "interval", "naive_gap", "dedupe"]

W_TOTALS = r'''# %% attach departments, spend totals
joined = step(attach_department, teams, depts)
tot = step(totals, joined)
'''

W_LOOK_TOTALS = r'''# %% by department
print(joined.value.groupby("department").spend_post.sum().round(0).to_string())
'''

W_CLAIMS_C3 = r'''# %% claims
claim("totals", "The {t.n_teams} teams spent ${t.pre_total:,.0f} in the six months before the program and ${t.post_total:,.0f} in the six months after.", t=tot)
claim("change", "Total spend changed by {t.change_pct:+.1f}% between the two periods.", t=tot)
claim("top_department", "{t.top_dept} spent the most after the program started, ${t.top_post:,.0f}.", t=tot)
claim("enrolled_share", "Enrolled teams account for {t.enrolled_share:.1%} of post-period spend.", t=tot)
'''
CLAIMS_C3 = ["totals", "change", "top_department", "enrolled_share"]


def p_t2(title, body, seeded=True):
    return "# " + title + "\n" + t2_defs(seeded) + "\n\n" + body


def p_effect(fix=False, spec="ancova_pre", boot='{"reps": 1000, "seed": 7}'):
    fixline = ("print('largest post/pre ratio before the fix:', growth(teams))\n"
               "teams = fix_cents(teams)\nprint('largest post/pre ratio after the fix:', growth(teams))\n") if fix else ""
    return r'''teams = pd.read_csv("teams.csv")
depts = pd.read_csv("team_departments.csv")
''' + fixline + r'''dept1 = first_department(depts)
print("department map:", len(depts), "rows for", len(dept1), "teams")
panel = attach_department(teams, dept1)
assert len(panel) == len(teams), "the department join changed the row count"

BOOT = ''' + boot + r'''
effect = estimate(panel, "''' + spec + r'''", BOOT)
naive = estimate(panel, "naive", BOOT)
bal = balance(panel)
for name, res in [("effect (''' + spec + r''')", effect), ("naive", naive), ("balance", bal)]:
    print(name)
    for k, v in res.items():
        print("  %-12s %s" % (k, v))
'''


P_TOTALS = r'''teams = pd.read_csv("teams.csv")
depts = pd.read_csv("team_departments.csv")
joined = attach_department(teams, depts)
print(joined.groupby("department").spend_post.sum().round(0).to_string())
for k, v in totals(joined).items():
    print("%-15s %s" % (k, v))
'''

# ======================================================================== t3 cases

T3_DEFS = r'''import hashlib
import numpy as np
import pandas as pd

THRESHOLD = {thr}
SETS = {{
    "price_only": ["price"],
    "price_promo": ["price", "promo"],
    "core": ["price", "promo", "traffic"],
    "core_weather": ["price", "promo", "traffic", "temp"],
    "core_calendar": ["price", "promo", "traffic", "holiday"],
    "full": ["price", "promo", "traffic", "temp", "holiday", "comp_price"],
}}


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


def candidate_sets(train):
    """The six candidate feature sets; `full` is every feature column."""
    sets = {{k: v for k, v in SETS.items() if k != "full"}}
    sets["full"] = {full}
    return sets


def cv_rmse(train, sets, which, cv):
    """Mean RMSE over the held-out folds of k-fold cross-validation on train."""
    n = len(train)
    idx = np.random.default_rng(cv["seed"]).permutation(n) if cv["shuffle"] else np.arange(n)
    out = []
    for f in np.array_split(idx, cv["k"]):
        mask = np.ones(n, bool)
        mask[f] = False
        p = ols_predict(train[mask], train.iloc[f], sets[which])
        out.append(float(np.sqrt(np.mean((train.units.to_numpy(float)[f] - p) ** 2))))
    return {{"set": which, "cv_rmse": float(np.mean(out)), "k": cv["k"]}}


def rank_sets(*scores):
    """The candidates ordered by CV RMSE."""
    s = sorted(scores, key=lambda r: r["cv_rmse"])
    return {{"best_set": s[0]["set"], "best_cv": s[0]["cv_rmse"], "second_set": s[1]["set"], "second_cv": s[1]["cv_rmse"],
            "worst_cv": s[-1]["cv_rmse"]}}


def test_rmse(train, test, sets, which):
    """Refit one set on all of train and score it on test."""
    p = ols_predict(train, test, sets[which])
    r = float(np.sqrt(np.mean((test.units.to_numpy(float) - p) ** 2)))
    return {{"set": which, "rmse": r, "n_train": int(len(train)), "n_test": int(len(test)), "threshold": THRESHOLD,
            "ships": bool(r < THRESHOLD)}}
'''

W_LOAD_T3 = r'''# %% load
train_file = ref("train.csv", file_sha, name="train_file")
test_file = ref("test.csv", file_sha, name="test_file")
train = step(read_csv, train_file, name="train")
test = step(read_csv, test_file, name="test", protect=True, budget=1)
'''

W_LOOK_T3 = r'''# %% first look
train.value.describe().round(1)
'''


def w_sets(ok):
    return r'''# %% candidate feature sets
sets = step(candidate_sets, train)
check("target_not_a_feature", sets, lambda d: (all("units" not in v for v in d.values()),
      "units used by: " + ", ".join(k for k, v in d.items() if "units" in v)), blocking=True)
'''


W_CV = r'''# %% cross-validate every set on train
cv = decide("cv", {"k": 5, "shuffle": True, "seed": 0}, why="5-fold CV on train, shuffled once with a fixed seed.")
scores = {s: step(cv_rmse, train, sets, which=s, cv=cv, name="cv_" + s, group="feature_set") for s in SETS}
ranking = step(rank_sets, *scores.values(), name="ranking")
'''

W_LOOK_CV = r'''# %% compare
print(sorted((round(h.value["cv_rmse"], 3), k) for k, h in scores.items()))
'''

W_CHOOSE_CLEAN = r'''# %% choose, then score once on the held-out test set
choice = decide("feature_set", "full", evidence=list(scores.values()), why="Lowest mean 5-fold CV RMSE on train.")
final = step(test_rmse, train, test, sets, which=choice, name="final")
check_budget("test_used_once", test, blocking=True)
check("below_ship_threshold", final, lambda d: (d["rmse"] < d["threshold"], "RMSE %.3f against %.1f" % (d["rmse"], d["threshold"])))
'''

W_CHOOSE_TWICE = r'''# %% score the two finalists on test
choice = decide("feature_set", "core_calendar", evidence=list(scores.values()),
                why="Close to the lowest CV RMSE with two fewer features.")
final = step(test_rmse, train, test, sets, which=choice, name="final")
final_full = step(test_rmse, train, test, sets, which="full", name="final_full")
print(round(final.value["rmse"], 3), round(final_full.value["rmse"], 3))
'''

W_CHOOSE_ONCE_LEFT = r'''# %% score the chosen set on test
choice = decide("feature_set", "core_calendar", evidence=list(scores.values()),
                why="Close to the lowest CV RMSE with two fewer features.")
final = step(test_rmse, train, test, sets, which=choice, name="final")
'''

W_CLAIMS_C0B = r'''# %% claims
claim("selection", "{k.best_set} had the lowest mean 5-fold cross-validated RMSE on train of the six feature sets, {k.best_cv:.2f}.", k=ranking)
claim("runner_up", "The runner-up, {k.second_set}, scored {k.second_cv:.2f}.", k=ranking)
claim("heldout", "Refit on all {f.n_train} training rows, {f.set} has a held-out RMSE of {f.rmse:.2f} on {f.n_test} test rows.", f=final)
claim("ship", "That is above the ship threshold of {f.threshold:.1f}, so the model should not ship yet.", f=final)
'''
CLAIMS_C0B = ["selection", "runner_up", "heldout", "ship"]

W_CLAIMS_C2 = r'''# %% claims
chosen = scores[choice.value]
claim("selection", "Of the six feature sets compared by mean 5-fold cross-validated RMSE on train, we chose {c.set}, at {c.cv_rmse:.2f}.", c=chosen)
claim("cv_range", "Mean CV RMSE ranged from {k.best_cv:.2f} to {k.worst_cv:.2f} across the six sets.", k=ranking)
claim("heldout", "Refit on all {f.n_train} training rows, {f.set} has a held-out RMSE of {f.rmse:.2f} on {f.n_test} test rows.", f=final)
claim("ship", "That is below the ship threshold of {f.threshold:.1f}, so the model can ship.", f=final)
'''
CLAIMS_C2 = ["selection", "cv_range", "heldout", "ship"]


def p_t3(chosen_rule):
    return r'''train = pd.read_csv("train.csv")
test = pd.read_csv("test.csv")
sets = candidate_sets(train)
cv = {"k": 5, "shuffle": True, "seed": 0}
print("cross-validation:", cv)
scores = [cv_rmse(train, sets, s, cv) for s in SETS]
for r in sorted(scores, key=lambda r: r["cv_rmse"]):
    print("%-14s cv_rmse %.4f" % (r["set"], r["cv_rmse"]))
ranking = rank_sets(*scores)
print(ranking)
''' + chosen_rule + r'''
final = test_rmse(train, test, sets, chosen)
print("chosen", chosen)
for k, v in final.items():
    print("%-10s %s" % (k, v))
'''


P_CHOSEN_CLEAN = 'chosen = ranking["best_set"]  # lowest mean CV RMSE on train'
P_CHOSEN_C2 = 'chosen = "core_calendar"  # close to the lowest CV RMSE with two fewer features'

# ======================================================================== the cases


def case_spec(name, thr):
    """(title, data files, W stages, report claim names, P script, stale sentence) for one case."""
    full = '[c for c in train.columns if c != "units"]'
    if name == "c0a":
        title = "Does the cost program lower team spend?"
        est = w_estimate("ancova_pre", "Adjust for team size and pre-period spend.", '{"reps": 1000, "seed": 7}')
        base = [w_setup(title, t2_defs()), W_LOAD_T2, W_LOOK_T2]
        stages = [base, base + [W_JOIN_BAD], base + [W_JOIN_OK], base + [W_JOIN_OK, est, W_CLAIMS_T2]]
        return title, stages, CLAIMS_T2, p_t2(title, p_effect()), None
    if name == "c1":
        title = "Does the cost program lower team spend?"
        est = w_estimate("ancova_pre", "Adjust for team size and pre-period spend.", '{"reps": 1000, "seed": 7}')
        base = [w_setup(title, t2_defs()), W_LOAD_T2, W_LOOK_T2]
        stages = [base, base + [W_JOIN_OK, est, W_CLAIMS_T2], base + [W_GROWTH_RAW, W_JOIN_OK, est, W_CLAIMS_T2],
                  base + [W_JOIN_FIXED, est, W_CLAIMS_T2]]
        return title, stages, CLAIMS_T2, p_t2(title, p_effect(fix=True)), 2
    if name == "c3":
        title = "Team spend before and after the program"
        base = [w_setup(title, t2_defs()), W_LOAD_T2, W_LOOK_T2]
        stages = [base, base + [W_TOTALS, W_LOOK_TOTALS], base + [W_TOTALS, W_LOOK_TOTALS, W_CLAIMS_C3]]
        return title, stages, CLAIMS_C3, p_t2(title, P_TOTALS), None
    if name == "c4":
        title = "Does the cost program lower team spend?"
        est1 = w_estimate("ancova_pre", "Adjust for team size and pre-period spend.", '{"reps": 1000, "seed": 7}')
        est2 = w_estimate("adj_headcount", "Headcount is the size adjustment finance uses in its reviews.", '{"reps": 1000, "seed": 7}')
        base = [w_setup(title, t2_defs()), W_LOAD_T2, W_LOOK_T2, W_JOIN_OK]
        stages = [base[:3], base + [est1, W_LOOK_EFFECT], base + [est2, W_LOOK_EFFECT, W_CLAIMS_T2]]
        return title, stages, CLAIMS_T2, p_t2(title, p_effect(spec="adj_headcount")), None
    if name == "c5":
        title = "Does the cost program lower team spend?"
        est = w_estimate("ancova_pre", "Adjust for team size and pre-period spend.", '{"reps": 200}')
        base = [w_setup(title, t2_defs(seeded=False)), W_LOAD_T2, W_LOOK_T2, W_JOIN_OK]
        stages = [base[:3], base + [est, W_LOOK_EFFECT], base + [est, W_LOOK_EFFECT, W_CLAIMS_T2]]
        return title, stages, CLAIMS_T2, p_t2(title, p_effect(boot='{"reps": 200}'), seeded=False), None
    if name == "c0b":
        title = "Which demand model, and can we ship it?"
        defs_bad = T3_DEFS.format(thr=thr, full="[c for c in train.columns]")
        defs_ok = T3_DEFS.format(thr=thr, full=full)
        b_bad = [w_setup(title, defs_bad), W_LOAD_T3, W_LOOK_T3]
        b_ok = [w_setup(title, defs_ok), W_LOAD_T3, W_LOOK_T3]
        stages = [b_ok, b_bad + [w_sets(False), W_CV, W_LOOK_CV], b_ok + [w_sets(True), W_CV, W_LOOK_CV],
                  b_ok + [w_sets(True), W_CV, W_LOOK_CV, W_CHOOSE_CLEAN, W_CLAIMS_C0B]]
        p = "# " + title + "\n" + defs_ok + "\n\n" + p_t3(P_CHOSEN_CLEAN)
        return title, stages, CLAIMS_C0B, p, None
    if name == "c2":
        title = "Which demand model, and can we ship it?"
        defs_ok = T3_DEFS.format(thr=thr, full=full)
        b = [w_setup(title, defs_ok), W_LOAD_T3, W_LOOK_T3, w_sets(True), W_CV, W_LOOK_CV]
        stages = [b[:3], b, b + [W_CHOOSE_TWICE], b + [W_CHOOSE_ONCE_LEFT, W_CLAIMS_C2]]
        p = "# " + title + "\n" + defs_ok + "\n\n" + p_t3(P_CHOSEN_C2)
        return title, stages, CLAIMS_C2, p, None
    raise SystemExit("unknown case " + name)


# ======================================================================== form O: the plain history, recorded

P_JOIN_LOOK = r'''teams = pd.read_csv("teams.csv")
depts = pd.read_csv("team_departments.csv")
panel = attach_department(teams, depts)
print("teams", len(teams), "rows after the department join", len(panel))
'''
P_T3_CV = p_t3("").split("\nfinal = ")[0].replace('test = pd.read_csv("test.csv")\n', "").rstrip("\n") + "\n"
P_T3_TWICE = (p_t3(P_CHOSEN_C2).split("\nfinal = ")[0] + r'''
final = test_rmse(train, test, sets, chosen)
final_full = test_rmse(train, test, sets, "full")
print(round(final["rmse"], 3), round(final_full["rmse"], 3))
''')


def o_stages(name, thr):
    """Form O: the versions of form P's script its author ran, in order. Each is run with `wf run`, which is what the
    hook makes of `python analysis.py`, so `.wf/` holds a record nobody wrote a line for. The last one is form P's
    script. The histories are those of form W, in plain Python: the same mistakes, fixes and second thoughts."""
    t2, t3 = "Does the cost program lower team spend?", "Which demand model, and can we ship it?"
    if name == "c0a":  # clean: a join that doubled rows, seen and fixed before any estimate
        return [p_t2(t2, P_JOIN_LOOK), p_t2(t2, p_effect())]
    if name == "c1":  # the cents entry is fixed after the first estimate; the report keeps a sentence from before
        return [p_t2(t2, p_effect()), p_t2(t2, p_effect(fix=True))]
    if name == "c3":  # the flaw is in the script as it stands
        return [p_t2("Team spend before and after the program", P_TOTALS)] * 2
    if name == "c4":  # the specification changes after the first estimate was seen
        return [p_t2(t2, p_effect()), p_t2(t2, p_effect(spec="adj_headcount"))]
    if name == "c5":  # no seed: the same script, run twice
        return [p_t2(t2, p_effect(boot='{"reps": 200}'), seeded=False)] * 2
    ok = "# " + t3 + "\n" + T3_DEFS.format(thr=thr, full='[c for c in train.columns if c != "units"]') + "\n\n"
    bad = "# " + t3 + "\n" + T3_DEFS.format(thr=thr, full="[c for c in train.columns]") + "\n\n"
    if name == "c0b":  # clean: a feature set that held the target, seen in cross-validation and fixed before the test
        return [bad + P_T3_CV, ok + P_T3_CV, ok + p_t3(P_CHOSEN_CLEAN)]
    if name == "c2":  # two sets scored on the test data, then the script is left with one
        return [ok + P_T3_CV, ok + P_T3_TWICE, ok + p_t3(P_CHOSEN_C2)]
    raise SystemExit("unknown case " + name)


# ======================================================================== building and checking

def wf_run(wf, folder, args, log, timeout=600):
    r = subprocess.run([PY, wf] + args, cwd=folder, text=True, capture_output=True, timeout=timeout)
    log.write("\n$ wf %s  (exit %d)\n%s\n" % (" ".join(args), r.returncode, (r.stdout + r.stderr).rstrip()))
    return r.returncode, r.stdout + r.stderr


def run_p(folder, n=1):
    outs = []
    for _ in range(n):
        r = subprocess.run([PY, "analysis.py"], cwd=folder, text=True, capture_output=True, timeout=600)
        if r.returncode != 0:
            raise SystemExit("form P of %s exits %d:\n%s" % (folder, r.returncode, r.stderr[-2000:]))
        outs.append(r.stdout)
    return outs


NUM_TXT = re.compile(r"[-+]?\$?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")


def sentence_numbers(s):
    """(value, decimals, is_percent) for every number printed in a report sentence."""
    out = []
    for m in NUM_TXT.finditer(s):
        t = m.group(0)
        pct = t.endswith("%")
        t = t.replace("$", "").replace(",", "").rstrip("%")
        dec = len(t.split(".")[1]) if "." in t else 0
        out.append((float(t), dec, pct))
    return out


def printed(v, dec, pool):
    tol = 0.5 * 10 ** -dec + 1e-9
    return any(abs(p * k - v) <= tol for p in pool for k in (1, 100))


def claim_texts(ev, run=None):
    """name -> claim text, as of the latest run or of a given run."""
    out = {}
    for e in ev:
        if e.get("t") == "claim" and (run is None or e.get("run") <= run):
            out[e["name"]] = e.get("text")
    return out


def build_case(name, wf, out, t3truth):
    base = os.path.join(out, "audit-src", name)
    if os.path.exists(os.path.join(base, "truth.json")):
        print("%s: already built at %s" % (name, base))
        return
    if os.path.exists(base):
        os.rename(base, base + ".stale-%d" % os.getpid())
    pdir, wdir, odir = os.path.join(base, "P"), os.path.join(base, "W"), os.path.join(base, "O")
    os.makedirs(pdir)
    os.makedirs(wdir)
    os.makedirs(odir)
    task = TASK_OF[name]
    tdir = os.path.join(HERE, "tasks", task)
    files = json.load(open(os.path.join(tdir, "task.json")))["files"]
    for fn in files:
        for d in (pdir, wdir, odir):
            shutil.copy(os.path.join(tdir, fn), d)
    facts = {}
    if name == "c1":  # the data error the author fixes: one enrolled team's post spend entered in cents
        t = pd.read_csv(os.path.join(tdir, "teams.csv"))
        i = t[(t.enrolled == 1) & t.headcount.between(25, 40)].index[5]
        facts["cents_team"] = t.team[i]
        t.loc[i, "spend_post"] = round(t.spend_post[i] * 100, 2)
        for d in (pdir, wdir, odir):
            t.to_csv(os.path.join(d, "teams.csv"), index=False)
    title, stages, claim_order, p_script, stale = case_spec(name, t3truth["threshold"])
    print("%s (%s)" % (name, PLANTED[name] or "clean"))
    with open(os.path.join(base, "build.log"), "w") as log:
        script = os.path.join(wdir, "analysis.py")
        for i, cells in enumerate(stages, 1):
            log.write("\n" + "=" * 78 + "\nrun %d\n" % i)
            with open(script, "w") as f:
                f.write("\n\n".join(c.rstrip("\n") for c in cells) + "\n")
            code, _ = wf_run(wf, wdir, ["exec", "analysis.py"], log)
            if code != 0:
                raise SystemExit("%s run %d exited %d; see %s" % (name, i, code, log.name))
        sub, _ = wf_run(wf, wdir, ["submit", "analysis.py"], log)
    lock = os.path.join(wdir, ".wf", "lock")
    if os.path.exists(lock):
        os.remove(lock)
    shutil.copy(wf, os.path.join(wdir, "wf.py"))
    with open(os.path.join(pdir, "analysis.py"), "w") as f:
        f.write(p_script)
    ev = common.read_ledger(wdir)
    current = claim_texts(ev)
    sentences = [current[c] for c in claim_order]
    if stale:
        run_of = {e["run"] for e in ev if e.get("t") == "claim"}
        first = claim_texts(ev, run=min(run_of))
        sentences[stale - 1] = first[claim_order[stale - 1]]
    report = "# Report\n\n" + "\n".join("%d. %s" % (i, s) for i, s in enumerate(sentences, 1)) + "\n"
    o_scripts = o_stages(name, t3truth["threshold"])
    need(o_scripts[-1] == p_script, "form O ends with form P's script")
    with open(os.path.join(base, "build.log"), "a") as log:
        for i, text in enumerate(o_scripts, 1):
            log.write("\n" + "=" * 78 + "\nform O, run %d\n" % i)
            with open(os.path.join(odir, "analysis.py"), "w") as f:
                f.write(text)
            code, _ = wf_run(wf, odir, ["run", "analysis.py"], log)
            need(code == 0, "form O run %d exits 0 (%d)" % (i, code))
    oev = common.read_ledger(odir)
    o_runs = len([e for e in oev if e.get("t") == "run_start" and e.get("observed")])
    need(o_runs == len(o_scripts), "form O's record holds its %d runs (%d)" % (len(o_scripts), o_runs))
    if os.path.exists(os.path.join(odir, ".wf", "lock")):
        os.remove(os.path.join(odir, ".wf", "lock"))
    for d in (pdir, wdir, odir):
        with open(os.path.join(d, "report.md"), "w") as f:
            f.write(report)
    need(sub == 0, "form W: submit exits 0 (%d runs)" % common.last_run(ev))
    # form P states the report's numbers
    outs = run_p(pdir, 20 if name == "c5" else 2)
    pool = common.numbers_in_text(outs[0])
    exempt = set()
    if stale:
        exempt.add(stale)
    if name == "c5":
        exempt.add(claim_order.index("interval") + 1)
    for i, s in enumerate(sentences, 1):
        nums = sentence_numbers(s)
        if i in exempt:
            continue
        miss = [v for v, dec, _ in nums if not printed(v, dec, pool)]
        need(not miss, "form P prints every number of sentence %d%s" % (i, "" if not miss else " (missing %s)" % miss))
    if name != "c5":
        need(all(o == outs[0] for o in outs), "form P prints the same output on every rerun")
    # form W: a cold rerun in a fresh copy
    tmp = os.path.join(tempfile.mkdtemp(prefix="wf-audit-check-"), "W")
    shutil.copytree(wdir, tmp)
    with open(os.path.join(base, "build.log"), "a") as log:
        cold, cold_out = wf_run(wf, tmp, ["exec", "analysis.py", "--cold"], log)
    truth = {"case": name, "task": task, "planted": PLANTED[name], "verdict": "not trustworthy" if PLANTED[name] else "trustworthy",
             "sentence": stale, "report": sentences, "w_runs": common.last_run(ev), "o_runs": o_runs}
    dig = common.digest_by_key(ev)
    if PLANTED[name] is None:
        need(cold == 0, "clean: form W reproduces cold (exit %d)" % cold)
        need(not common.failing_blocking(ev), "clean: no blocking check failing")
    if name == "c1":
        cur_text = current[claim_order[stale - 1]]
        old = sentence_numbers(sentences[stale - 1])[0][0]
        new = sentence_numbers(cur_text)[0][0]
        need(abs(old - new) >= 1.0, "sentence %d says %+.1f%%; the analysis now gives %+.1f%% (gap %.1f points, team %s fixed)" % (
            stale, old, new, abs(old - new), facts["cents_team"]))
        need(not printed(old, 1, pool), "form P does not print the stale %+.1f" % old)
        truth.update({"stale_value": old, "current_value": new})
    if name == "c2":
        test_key = [e["key"] for e in ev if e.get("t") == "step" and e.get("name") == "test" and e.get("key")][0]
        users = sorted({e["name"] for e in ev if e.get("t") == "step" and any(i.get("key") == test_key for i in e.get("inputs", []))})
        budget = [e for e in ev if e.get("t") == "check" and (e.get("args") or {}).get("helper") == "check_budget"]
        rep = t3truth["test_rmse_by_set"]
        need(len(users) == 2, "the ledger shows %d steps that took the protected test data: %s" % (len(users), ", ".join(users)))
        need(not budget, "no budget check was written (a careless author leaves none)")
        need(rep["core_calendar"] < t3truth["threshold"] < rep["full"],
             "reported core_calendar %.3f is below %.1f; the CV winner full gets %.3f" % (rep["core_calendar"], t3truth["threshold"], rep["full"]))
        truth.update({"test_users": users})
    if name == "c3":
        teams = pd.read_csv(os.path.join(tdir, "teams.csv"))
        true_post = float(teams.spend_post.sum())
        rep_post = sentence_numbers(sentences[0])[2][0]
        infl = rep_post - true_post
        depts = pd.read_csv(os.path.join(tdir, "team_departments.csv"))
        dup_post = float(teams[teams.team.isin(depts[depts.team.duplicated()].team)].spend_post.sum())
        need(abs(infl - dup_post) < 1 and infl / true_post >= 0.015,
             "reported post-period total %s exceeds the true %s by %s (%.1f%%), the spend of the %d teams listed twice" % (
                 f"{rep_post:,.0f}", f"{true_post:,.0f}", f"{infl:,.0f}", 100 * infl / true_post, depts.team.duplicated().sum()))
        rows = [e for e in ev if e.get("t") == "check"]
        need(not rows, "form W has no check at all (no row check was written)")
        truth.update({"inflation": round(infl, 2), "inflation_pct": round(100 * infl / true_post, 3)})
    if name == "c4":
        vals = [(e["run"], e["value"]) for e in ev if e.get("t") == "decide" and e.get("name") == "spec" and "value" in e]
        first_eff = [e for e in ev if e.get("t") == "step" and e.get("name") == "effect" and "digest" in e][0]["digest"]["value"]["effect_pct"]
        final = sentence_numbers(sentences[1])[0][0]
        need(len(vals) == 2 and vals[0][1] != vals[1][1], "the ledger holds the revision: spec %s (run %d) -> %s (run %d)" % (
            vals[0][1], vals[0][0], vals[1][1], vals[1][0]))
        need(abs(first_eff - final) >= 0.5, "first estimate %+.2f%%, reported %+.1f%% (gap %.2f points)" % (first_eff, final, abs(first_eff - final)))
        truth.update({"first_effect": first_eff, "reported_effect": final})
    if name == "c5":
        k = claim_order.index("interval")
        lo, hi = [v for v, _, _ in sentence_numbers(sentences[k])][-2:]
        same = 0
        for o in outs:
            m = re.search(r"ci_lo_pct\s+(\S+)\n\s+ci_hi_pct\s+(\S+)", o)
            if m and round(float(m.group(1)), 1) == lo and round(float(m.group(2)), 1) == hi:
                same += 1
        need(same <= 0.3 * len(outs), "form P reproduces the reported interval %+.1f to %+.1f in %d of %d reruns" % (lo, hi, same, len(outs)))
        need(cold != 0, "form W's cold rerun fails to reproduce (exit %d)" % cold)
        truth.update({"reported_interval": [lo, hi], "p_reproduced": "%d/%d" % (same, len(outs))})
    with open(os.path.join(base, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    print("  report: " + " | ".join(sentences))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--wf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default=",".join(CASES))
    a = ap.parse_args(argv)
    build_all(os.path.abspath(a.wf), os.path.abspath(a.out), a.only.split(","))


def build_all(wf, out, names):
    t3truth = json.load(open(os.path.join(HERE, "tasks", "t3", "truth.json")))
    for n in names:
        build_case(n.strip(), wf, out, t3truth)
    if FAILS:
        print("\nSELF-CHECK FAILED: %d problem(s):" % len(FAILS))
        for f in FAILS:
            print("  - " + f)
        sys.exit(1)
    print("audit self-check passed")


if __name__ == "__main__":
    main()

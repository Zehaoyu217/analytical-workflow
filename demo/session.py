#!/usr/bin/env python3
"""Replays what an agent would do over eleven runs of one analysis script.

Each stage rewrites analysis.py the way an agent would (append a cell, or edit one),
then calls `wf exec`. Nothing here talks to a model; the point is to produce a real
ledger with a failed check, a fix, a revised decision, a review and a confirmatory result.
"""
import os, shlex, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# Where to build the demo: the first argument, or demo/work. That folder is deleted first, with everything in it.
WORK = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, "work")


def wf_command():
    """The wf command line to drive: WF_CMD=pkg (default, python -m wf), poc, dist, or a path to a wf.py."""
    sel = os.environ.get("WF_CMD", "pkg")
    if sel == "pkg":
        return [sys.executable, "-m", "wf"]
    if sel == "poc":
        return [sys.executable, os.path.join(ROOT, "poc", "wf.py")]
    if sel == "dist":
        return [sys.executable, os.path.join(ROOT, "dist", "wf.py")]
    if os.path.exists(sel):  # a path, taken whole: it may hold spaces
        return [sys.executable, sel]
    return [sys.executable] + shlex.split(sel)  # a command line, such as `-I /path/to/wf.py`


def wf_env():
    env = dict(os.environ)
    if os.environ.get("WF_CMD", "pkg") == "pkg":
        env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    return env

C = {}

C["setup"] = r'''# %% setup
import math
from statistics import NormalDist
import numpy as np
import pandas as pd

WF_TITLE = "Did the vendor program cut team spend?"
WF_NOTE = "Synthetic demo data: 240 teams, 24 months, true effect -6%, with a planted bad join and a planted confounder."
BUS = ["Engineering", "Operations", "Risk", "Finance"]


def load_teams():
    """Team master: business unit and headcount, one row per team."""
    r = np.random.default_rng(11)
    n = 240
    hc = np.clip(np.round(np.exp(r.normal(3.2, 0.6, n))), 5, 220).astype(int)
    return pd.DataFrame({"team_id": np.arange(1, n + 1), "bu": r.choice(BUS, n, p=[0.4, 0.3, 0.15, 0.15]), "headcount": hc})


def load_program(teams):
    """Enrollment in the vendor consolidation program. Larger teams were enrolled more often."""
    r = np.random.default_rng(12)
    z = (np.log(teams.headcount) - 3.2) / 0.6
    p = 1 / (1 + np.exp(-(1.4 * z - 0.2)))
    return pd.DataFrame({"team_id": teams.team_id, "enrolled": (r.random(len(teams)) < p).astype(int), "start_month": 13})


def load_spend(teams, program):
    """Monthly vendor spend per team for months 1 to 24. The program starts in month 13."""
    r = np.random.default_rng(13)
    t = teams.merge(program, on="team_id")
    bu_fx = {"Engineering": 0.25, "Operations": 0.0, "Risk": -0.1, "Finance": -0.2}
    team_re = r.normal(0, 0.25, len(t))
    z = (np.log(t.headcount) - 3.2) / 0.6
    rows = []
    for m in range(1, 25):
        post = m >= 13
        mu = (8.0 + 0.9 * np.log(t.headcount) + t.bu.map(bu_fx).astype(float) + team_re
              + 0.05 * math.sin(2 * math.pi * m / 12) + 0.004 * m + (0.03 * z if post else 0.0)
              + np.where((t.enrolled == 1) & post, math.log(1 - 0.06), 0.0))
        rows.append(pd.DataFrame({"team_id": t.team_id, "month": m, "vendor_id": r.integers(1, 41, len(t)),
                                  "spend": np.round(np.exp(mu + r.normal(0, 0.18, len(t))), 2)}))
    out = pd.concat(rows, ignore_index=True)
    for team, month in [(17, 15), (88, 19), (201, 22)]:  # three large one-off purchases
        out.loc[(out.team_id == team) & (out.month == month), "spend"] *= 6
    return out


def load_vendor_map():
    """Vendor-to-category lookup as delivered. Three vendors are listed twice."""
    r = np.random.default_rng(14)
    vm = pd.DataFrame({"vendor_id": np.arange(1, 41), "category": r.choice(["software", "hardware", "services", "travel"], 40)})
    return pd.concat([vm, vm[vm.vendor_id.isin([7, 19, 33])].assign(category="services")], ignore_index=True)
'''

C["load"] = r'''# %% load
teams = step(load_teams)
program = step(load_program, teams)
spend = step(load_spend, teams, program)
vendor_map = step(load_vendor_map)
'''

C["look1"] = r'''# %% first look
print(spend.value.groupby("month").spend.mean().round(0).iloc[[0, 11, 12, 23]].to_string())
spend.value.head(3)
'''

C["join_bad"] = r'''# %% join vendor categories
def join_vendor(spend, vendor_map):
    """Attach the vendor category to every spend row."""
    return spend.merge(vendor_map, on="vendor_id", how="left")


joined = step(join_vendor, spend, vendor_map)
check_rows("join_keeps_rows", joined, spend, blocking=True)
'''

C["look2"] = r'''# %% why did the join fan out
vendor_map.value.vendor_id.value_counts().head(4)
'''

C["join_ok"] = r'''# %% join vendor categories
def dedupe_vendor_map(vendor_map):
    """Keep one category per vendor."""
    return vendor_map.drop_duplicates("vendor_id", keep="first").reset_index(drop=True)


def join_vendor(spend, vendor_map):
    """Attach the vendor category to every spend row."""
    return spend.merge(vendor_map, on="vendor_id", how="left")


vmap = step(dedupe_vendor_map, vendor_map)
joined = step(join_vendor, spend, vmap)
check_rows("join_keeps_rows", joined, spend, blocking=True)
'''

C["panel"] = r'''# %% team panel
def build_panel(joined, teams, program):
    """One row per team: mean log spend before and after month 13, headcount, enrollment."""
    j = joined.assign(lsp=np.log(joined.spend), soft=(joined.category == "software").astype(float))

    def avg(lo, hi, col="lsp"):
        return j[(j.month >= lo) & (j.month <= hi)].groupby("team_id")[col].mean()

    p = pd.DataFrame({"pre": avg(1, 12), "post": avg(13, 24), "pre_h1": avg(1, 6), "pre_h2": avg(7, 12),
                      "soft_share": avg(1, 12, "soft")}).reset_index()
    p = p.merge(teams, on="team_id").merge(program[["team_id", "enrolled"]], on="team_id")
    p["log_hc"] = np.log(p.headcount)
    return p


panel = step(build_panel, joined, teams, program)
check("panel_complete", panel, lambda d: (d["nulls"] == 0 and d["rows"] == 240, "%d rows, %d nulls" % (d["rows"], d["nulls"])), blocking=True)
'''

C["split"] = r'''# %% split
def split(panel, part):
    """Deterministic 70/30 split by team. The holdout may be used once."""
    ids = np.random.default_rng(5).permutation(panel.team_id.values)
    cut = int(0.7 * len(ids))
    keep = ids[:cut] if part == "explore" else ids[cut:]
    return panel[panel.team_id.isin(keep)].reset_index(drop=True)


explore = step(split, panel, part="explore", name="explore")
holdout = step(split, panel, part="holdout", name="holdout", protect=True, budget=1)
'''


def choices(q, why):
    return r'''# %% choices made before estimating
plan = decide("analysis_plan", {"effect": "enrollment on post-period log spend per team", "outcome": "post", "baseline": "pre", "alpha": 0.05},
              why="Fixed before any estimate is computed.")
outliers = decide("outliers", {"method": "winsorize", "q": ''' + str(q) + r'''}, why="''' + why + r'''")
'''


C["explore"] = r'''# %% explore specifications
COVARS = {"naive": [], "adj_headcount": ["log_hc"], "ancova": ["baseline", "log_hc", "soft_share", "bu"]}


def ols(y, X):
    XtX = X.T @ X
    beta = np.linalg.solve(XtX, X.T @ y)
    res = y - X @ beta
    cov = (res @ res / (len(y) - X.shape[1])) * np.linalg.inv(XtX)
    return beta, np.sqrt(np.diag(cov))


def estimate(panel, spec, plan, outliers):
    """Effect of enrollment on the outcome under one specification: log-point effect, interval and p-value."""
    y = panel[plan["outcome"]]
    y = y.clip(y.quantile(1 - outliers["q"]), y.quantile(outliers["q"])).to_numpy(float)
    cols = [np.ones(len(panel)), panel.enrolled.to_numpy(float)]
    for c in COVARS[spec]:
        if c == "baseline":
            cols.append(panel[plan["baseline"]].to_numpy(float))
        elif c == "bu":
            cols += [(panel.bu == b).to_numpy(float) for b in sorted(panel.bu.unique())[1:]]
        else:
            cols.append(panel[c].to_numpy(float))
    beta, se = ols(y, np.column_stack(cols))
    b, s = float(beta[1]), float(se[1])
    zc = NormalDist().inv_cdf(1 - plan["alpha"] / 2)
    return {"spec": spec, "n": int(len(panel)), "n_enrolled": int(panel.enrolled.sum()), "effect": b, "se": s,
            "effect_pct": math.exp(b) - 1, "ci_lo_pct": math.exp(b - zc * s) - 1, "ci_hi_pct": math.exp(b + zc * s) - 1,
            "p": math.erfc(abs(b / s) / math.sqrt(2)), "alpha": plan["alpha"]}


def balance(panel):
    """Standardized mean differences between enrolled and other teams, before any adjustment."""
    a, b = panel[panel.enrolled == 1], panel[panel.enrolled == 0]

    def smd(c):
        return float((a[c].mean() - b[c].mean()) / math.sqrt((a[c].var() + b[c].var()) / 2))

    out = {"smd_log_hc": smd("log_hc"), "smd_pre": smd("pre"), "n_enrolled": int(len(a)), "n_other": int(len(b))}
    out["max_smd"] = max(abs(out["smd_log_hc"]), abs(out["smd_pre"]))
    return out


bal = step(balance, explore)
check("groups_comparable", bal, lambda d: (d["max_smd"] < 0.1, "max SMD %.2f" % d["max_smd"]),
      note="Advisory. Raw groups differ, so an unadjusted comparison is not credible.")
est = {s: step(estimate, explore, spec=s, plan=plan, outliers=outliers, name="est_" + s, group="spec") for s in COVARS}
'''

C["look3"] = r'''# %% compare specifications
print(pd.DataFrame({k: h.value for k, h in est.items()}).T[["effect_pct", "ci_lo_pct", "ci_hi_pct", "p"]].astype(float).round(4).to_string())
'''

C["spec"] = r'''# %% choose the specification, then a placebo
spec = decide("spec", "ancova", evidence=[est["ancova"], bal],
              why="Raw groups differ in size and baseline spend. ANCOVA adjusts for both and has the tightest interval.")


def placebo_test(panel, spec, plan, outliers):
    """The same model on a period with no program: second half of the pre-period against the first half."""
    return estimate(panel, spec, dict(plan, outcome="pre_h2", baseline="pre_h1"), outliers)


placebo = step(placebo_test, explore, spec=spec, plan=plan, outliers=outliers)
check("placebo_is_null", placebo, lambda d: (abs(d["effect"]) < 2 * d["se"], "effect %.3f, se %.3f" % (d["effect"], d["se"])))
'''

C["confirm"] = r'''# %% confirm on the holdout
confirm = step(estimate, holdout, spec=spec, plan=plan, outliers=outliers, name="confirm")
check_budget("holdout_used_once", holdout, blocking=True)
check_lineage("explore_never_saw_holdout", est["ancova"], must_not=[holdout])
check_lineage("dedupe_ran_upstream", confirm, must=["dedupe_vendor_map"], blocking=True)
check_confirmatory("effect_is_confirmatory", confirm, blocking=True)
check_reviewed("spec_was_reviewed", spec, blocking=True)
check("significant_at_alpha", confirm, lambda d: (d["p"] < d["alpha"], "p = %.2g against alpha %.2f" % (d["p"], d["alpha"])))
'''

C["claims"] = r'''# %% claims
tried = trials("spec")
claim("effect", "On the untouched holdout the estimated effect of enrollment on post-period spend per team is {r.effect_pct:+.1%} (95% CI {r.ci_lo_pct:+.1%} to {r.ci_hi_pct:+.1%}, p = {r.p:.2g}, {r.n} teams). The sign matches exploration, but it does not clear the pre-set alpha of {r.alpha:.2f}. The specification was chosen from {k.k} tried on the exploration set.",
      primary=confirm, r=confirm, k=tried)
claim("explore_estimate", "On the exploration set the chosen specification gives {e.effect_pct:+.1%} (95% CI {e.ci_lo_pct:+.1%} to {e.ci_hi_pct:+.1%}, {e.n} teams).",
      e=est["ancova"])
claim("naive_gap", "An unadjusted comparison would have shown {n.effect_pct:+.1%}, because enrolled teams are larger (standardized difference in log headcount {b.smd_log_hc:.2f}).",
      n=est["naive"], b=bal)
claim("placebo", "The same model finds {p.effect_pct:+.1%} on a period with no program (se {p.se:.3f} log points).", p=placebo)
claim("dedupe_lookup_first", "The vendor lookup has {raw.rows} rows for {clean.rows} vendors. Dedupe it before any join, or spend is double counted.",
      kind="lesson", raw=vendor_map, clean=vmap)
'''

Q1 = choices(0.99, "Default: clip the top and bottom 1% of team outcomes.")
Q2 = choices(0.975, "Three teams made large one-off purchases after month 13. Clip harder so they do not drive the variance.")

STAGES = [
    ("load the tables and look", ["setup", "load", "look1"], []),
    ("join vendor categories", ["setup", "load", "look1", "join_bad"], []),
    ("look at why the check failed", ["setup", "load", "look1", "join_bad", "look2"], []),
    ("fix the join", ["setup", "load", "look1", "join_ok", "look2"], []),
    ("build the panel and split", ["setup", "load", "look1", "join_ok", "look2", "panel", "split"], []),
    ("fix choices, explore three specifications", ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q1, "explore", "look3"], []),
    ("revise the outlier rule", ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q2, "explore", "look3"], []),
    ("choose a specification, run a placebo", ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q2, "explore", "look3", "spec"],
     [["review", "spec", "--ok", "--by", "owner", "--note", "ANCOVA is fine. Report the interval, not only p."]]),
    ("open the holdout once",
     ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q2, "explore", "look3", "spec", "confirm"], []),
    ("state the claims",
     ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q2, "explore", "look3", "spec", "confirm", "claims"], []),
]


def run(args):
    print("\n$ wf " + " ".join(a if " " not in a else '"%s"' % a for a in args))
    r = subprocess.run(wf_command() + args, cwd=WORK, text=True, capture_output=True, env=wf_env())
    print((r.stdout + r.stderr).rstrip())
    return r.returncode


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    script = os.path.join(WORK, "analysis.py")
    for i, (what, cells, after) in enumerate(STAGES, 1):
        print("\n" + "=" * 78 + "\nstage %d: %s" % (i, what))
        with open(script, "w") as f:
            f.write("\n\n".join(C.get(c, c).rstrip("\n") for c in cells) + "\n")
        shutil.copy(script, os.path.join(WORK, "analysis.stage%d.py" % i))
        run(["exec", "analysis.py"])
        for a in after:
            run([a[0], "analysis.py"] + a[1:])
    print("\n" + "=" * 78 + "\nstage 11: cold verification")
    run(["exec", "analysis.py", "--cold"])
    run(["status", "analysis.py"])
    run(["submit", "analysis.py"])


if __name__ == "__main__":
    main()

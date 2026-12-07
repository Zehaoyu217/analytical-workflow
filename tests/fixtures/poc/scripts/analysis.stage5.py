# %% setup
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

# %% load
teams = step(load_teams)
program = step(load_program, teams)
spend = step(load_spend, teams, program)
vendor_map = step(load_vendor_map)

# %% first look
print(spend.value.groupby("month").spend.mean().round(0).iloc[[0, 11, 12, 23]].to_string())
spend.value.head(3)

# %% join vendor categories
def dedupe_vendor_map(vendor_map):
    """Keep one category per vendor."""
    return vendor_map.drop_duplicates("vendor_id", keep="first").reset_index(drop=True)


def join_vendor(spend, vendor_map):
    """Attach the vendor category to every spend row."""
    return spend.merge(vendor_map, on="vendor_id", how="left")


vmap = step(dedupe_vendor_map, vendor_map)
joined = step(join_vendor, spend, vmap)
check_rows("join_keeps_rows", joined, spend, blocking=True)

# %% why did the join fan out
vendor_map.value.vendor_id.value_counts().head(4)

# %% team panel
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

# %% split
def split(panel, part):
    """Deterministic 70/30 split by team. The holdout may be used once."""
    ids = np.random.default_rng(5).permutation(panel.team_id.values)
    cut = int(0.7 * len(ids))
    keep = ids[:cut] if part == "explore" else ids[cut:]
    return panel[panel.team_id.isin(keep)].reset_index(drop=True)


explore = step(split, panel, part="explore", name="explore")
holdout = step(split, panel, part="holdout", name="holdout", protect=True, budget=1)

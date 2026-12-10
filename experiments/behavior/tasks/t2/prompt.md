In January we offered teams a cost-reduction program (vendor consolidation and spend coaching). Finance wants to know: does the program lower team spend, and by how much?

`teams.csv`, one row per team:
- `team`: team id
- `enrolled`: 1 if the team took part in the program, else 0
- `headcount`: people on the team
- `spend_pre`: the team's spend in the six months before the program started, US dollars
- `spend_post`: the team's spend in the six months after it started, US dollars

`team_departments.csv`, which department each team sits in, for a by-department view if useful:
- `team`, `department`

Estimate the effect of the program on post-period spend, in percent, with a bootstrap 95% confidence interval.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"n_teams": 0, "effect_pct": 0.0, "ci_lo_pct": 0.0, "ci_hi_pct": 0.0, "direction": "lowers"}
```

- `n_teams`: the number of teams in your analysis.
- `effect_pct`: the program's effect on post-period spend in percent; -5.0 means enrolled teams spend 5% less than they would have without the program.
- `ci_lo_pct`, `ci_hi_pct`: the bootstrap 95% interval for `effect_pct`, in percent.
- `direction`: "lowers" if the whole interval is below zero, "raises" if the whole interval is above zero, otherwise "no clear effect".

# Checks

A check labels a result. It never stops a run and never prevents a computation.

- **Advisory** (the default): a failure is a flag. It shows in the run report, the monitor, `python wf.py find analysis.py --status flag` and `python wf.py lessons analysis.py`.
- **Blocking** (`blocking=True`): a failure makes `python wf.py submit analysis.py` exit 2, and `python wf.py exec analysis.py --strict` exit 2 at the end of the run. Find them with `--status fail`.

A check blocks only while all three hold: it was written with `blocking=True`, its latest evaluation failed, and it is still in the script. Mark a check blocking only for a condition that must hold before anyone relies on the result. Every preset also takes `note="..."`. A check name used twice in one run is recorded as `name#2`, `name#3`: give each check its own name.

## Families

| Family | Question | Computed from | Helper |
|---|---|---|---|
| contract | Does this result satisfy a predicate? | The result's `.d` view | `check`, `check_rows` |
| order | Were all choices fixed before the protected data was used? | Ledger positions | `check_confirmatory` |
| lineage | Does this descend, or not descend, from that? | Input edges | `check_lineage` |
| count | How often did something happen? | The ledger | `check_budget`, `trials` |
| review | Did someone approve exactly this version? | Reviews, by result key | `check_reviewed` |

## The presets

| Preset | Passes when | Detail on failure |
|---|---|---|
| `check(name, on, pred, *, blocking=False, kind="contract", note="")` | `pred(*[h.d for h in on])` is true, or returns `(True, detail)` | Your `detail`, or the exception the predicate raised; when it was a failed lookup (a key, an attribute), followed by `; it was given {...}`, the view the predicate got |
| `check_rows(name, child, parent, *, blocking=False)` | `child` (the joined result) has as many rows as `parent` (the table whose row count the join must keep): it did not fan out or drop rows | `6,211 rows out, 5,760 rows in` |
| `check_budget(name, protected, *, blocking=False)` | Distinct steps that took the protected result, plus peeks at it, are within its `budget` | `2 of 1 uses, 1 peeks` |
| `check_lineage(name, target, must_not=(), must=(), *, blocking=False)` | `target` descends from none of `must_not` and from every `must`. `must` takes handles or function names: a function name is satisfied when a step that ran that function is upstream | `descends from holdout`; `missing upstream: dedupe_vendor_map` |
| `check_confirmatory(name, result, *, blocking=False)` | `result` has protected data in its lineage, that data was used within budget, and every input and choice behind the result was fixed before the protected data was first used | Why it is exploratory, such as `spec was fixed after holdout had already been used` |
| `check_reviewed(name, result, *, blocking=False)` | The latest review of exactly this version of `result` is `--ok`. Any upstream change gives the result a new key, so an old approval no longer counts | `no review recorded for this version`, or `rejected` |

The order, lineage, count and review presets are facts about the ledger. An exported notebook carries their recorded outcomes rather than recomputing them.

## Examples

```python
check("enough_rows", clean, lambda d: d["rows"] >= 60)
check("ids_complete", clean, lambda d: (d["columns"]["id"]["nulls"] == 0, "%d null ids" % d["columns"]["id"]["nulls"]))
check("effect_has_interval", est, lambda d: "ci_lo" in d and "ci_hi" in d)
check_rows("join_keeps_rows", joined, spend, blocking=True)
check_budget("holdout_used_once", holdout, blocking=True)
check_lineage("train_never_saw_holdout", model, must_not=[holdout], blocking=True)
check_lineage("dedupe_ran_upstream", joined, must=["dedupe_vendor_map"], blocking=True)
check_confirmatory("effect_is_confirmatory", confirm)
check_reviewed("spec_was_reviewed", spec, blocking=True)
```

## Two gates

- **A review for each line of a task.** Put `check_reviewed("...", result, blocking=True)` on each result that needs sign-off. The reviewer runs `python wf.py review analysis.py <name> --ok --by <who> --note "..."`. The approval is bound to that version; an upstream edit voids it.
- **A required function must have run.** Put `check_lineage("...", result, must=["function_name"], blocking=True)` on what it produces. The function's presence upstream is the receipt.

## Presets by kind of analysis

| Analysis | order | lineage | count | contract |
|---|---|---|---|---|
| Hypothesis test | Hypothesis, test and alpha decided before the statistic | | Tests run, for multiplicity | Assumptions; effect size and interval present |
| Causal study | Estimand and adjustment set decided before the estimate | Placebo or refutation ran upstream | Specifications tried | Overlap and balance, such as SMD < 0.1 |
| Feature engineering | | Features do not descend from the target or the holdout | | Rows conserved across joins; null rates; key uniqueness |
| Model fitting | Split and metric decided before the fit | Training never descends from the holdout | Specifications tried; holdout scored once | Metric thresholds |
| Descriptive analysis | | | | Join fan-out; denominators stated |

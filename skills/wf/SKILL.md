---
name: wf
description: Record a data analysis as a reproducible workflow that a later reader can question, audit and rerun without its author: every result, choice, check and reported number is kept with where it came from. Use when an analysis will be handed over, reviewed, revisited in a later session or reported from, when it holds data back for a confirmatory result, or to read or audit an analysis that was run with wf. A quick one-off number does not need it.
---
# wf: recorded analysis

`wf.py` in this skill's folder is the whole tool: one file, standard library only. Run it from where it is, `python <this skill's folder>/wf.py <command> analysis.py` (written `python wf.py` below); do not copy it. One analysis per folder (`.wf/` belongs to the folder). Write the analysis as one `# %%` script, here `analysis.py`. After every change run `python wf.py exec analysis.py`. The run prints only what is new. The verbs below are already defined inside the script: do not import them.

| You are about to | Do this |
|---|---|
| Look at something quickly | Plain Python in its own cell. Read data with `h.value`. Free, logged, not citable. |
| Read a data file | `raw = step(pd.read_csv, ref("data.csv"), name="raw")`: the file's content is part of the key. A path typed inside a step function warns instead. |
| Compute something you may report or build on | `x = step(fn, inputs..., name="...")` |
| Choose among options or set a threshold | `c = decide("name", value, why="...", evidence=[...])`, then pass `c` into the steps it affects |
| State what a result must satisfy | `check("name", x, lambda d: ...)`. Add `blocking=True` only for conditions that must hold. |
| Join a lookup onto a table | `check_rows("join_keeps_rows", joined, left, blocking=True)`: the joined result first, then the table whose row count it must keep. A key the lookup lists twice makes it fail |
| Hold data back for confirmation | `holdout = step(split, ..., protect=True, budget=1)`, then `check_budget("holdout_used_once", holdout, blocking=True)`. Use it once, after every choice is fixed. |
| Try alternatives | The same step in a loop with `group="..."`. Leave the losers in the script or delete them; the ledger keeps them either way. |
| Report a number | `claim("name", "text {r.field:.1%}", r=result)`. Never type a number yourself. State a choice by citing its decision, `{c}` with `c=decision`: no warning. |
| Keep something you learned about the data or the process | `claim("name", "text {r.rows}", kind="lesson", r=result)` |
| Come back to an analysis, or lose the thread | `python wf.py lessons analysis.py`, then `python wf.py why analysis.py <claim>` |
| Audit an analysis someone else ran | Ask, do not run: `lessons`, `why <claim>`, `trace`, `show` read the ledger and never load the cache. Do not `exec` in their folder. To see it reproduce, `python wf.py export analysis.py --target "*" -o check.ipynb` and run the notebook. In `lessons`, a `fix` is a problem a check caught and a later run resolved; what is still open is `open flag`, `budget` and `dropped`. |
| Find where something comes from or what depends on it | `python wf.py trace analysis.py <result or column>`, or `python wf.py find analysis.py --up X` (or `--down X`) |
| Finish | `python wf.py submit analysis.py` exits 0 |

## A whole script

This runs as it stands and is enough for most analyses; open the reference pages only for what it does not show.

```python
# %% functions: arguments in, result out
import numpy as np, pandas as pd

def clean(orders):
    return orders.drop_duplicates("order_id")

def join(orders, customers):
    return orders.merge(customers, on="customer_id", how="left")

def total(joined, cap):
    return {"revenue": float(joined.amount.clip(upper=cap).sum()), "orders": len(joined)}

def boot(joined, n):  # wf seeds random and numpy.random before each step: take no seed argument
    m = [joined.amount.sample(frac=1, replace=True).mean() for _ in range(n)]
    return {"lo": float(np.quantile(m, 0.025)), "hi": float(np.quantile(m, 0.975))}

# %% data
orders = step(pd.read_csv, ref("orders.csv"), name="orders")
customers = step(pd.read_csv, ref("customers.csv"), name="customers")

# %% a look: plain Python, printed, not recorded; a handle's data is h.value
orders.value.describe()

# %% compute
tidy = step(clean, orders)
joined = step(join, tidy, customers)
check_rows("join_keeps_rows", joined, tidy, blocking=True)
check("amounts_present", joined, lambda d: d["columns"]["amount"]["nulls"] == 0)  # a table's d is its summary
cap = decide("cap", 5000, why="one-off purchases above this are capped")
t = step(total, joined, cap)
check("every_order_counted", [t, tidy], lambda t, tidy: (t["orders"] == tidy["rows"], "%d of %d" % (t["orders"], tidy["rows"])))
ci = step(boot, joined, n=500)

# %% report
claim("revenue", "Revenue {t.revenue:,.0f} over {t.orders} orders, capped at {k}; mean order {c.lo:.0f} to {c.hi:.0f}", t=t, c=ci, k=cap)
```

- Inside a step function a handle arrives as its data. Anywhere else a handle is not its data: read `h.value` (for example `t.value["revenue"]` when writing an output file).
- A check's function gets one argument per handle, each the small view `h.d`: a dict result is the dict itself (`t["orders"]`), a table is its summary (`d["rows"]`, `d["nulls"]`, `d["columns"]["amount"]["max"]`), never the rows. To test the rows, compute what you need in a step and check that.
- A claim cites fields by dotted path (`{t.revenue}`, `{t.by_region.North}`), and every number in it comes from a result or a decision.

## Rules

1. Never write to `.wf/`. The runner owns the ledger.
2. A step function takes its inputs as arguments and returns its result. No global data, no editing inputs in place.
3. One name per logical result. In a loop, pass `name=`.
4. When a check fails, look first, then fix the cause. Do not tune until it passes: the ledger counts attempts.
5. Do not read protected data outside a step. A peek is recorded and spends the budget.
6. One idea per cell. Edit a cell in place when it was wrong. Append a cell when you are adding.
7. Ask the ledger before you reread the script or your own earlier output. Its answers are exact and fit one screen.

Two more facts to keep in mind:

- A look cell may only print. It is skipped while its source and the results it reads are unchanged, so any other effect it has (a file written, an object changed in place) is not redone.
- Cached results are pickles, and loading a pickle runs code. Never run wf against a `.wf/` ledger or cache you did not make: copy the script into a fresh folder and run it there.

## Two modes

- **Trace-first** (default, for discovery). No plan is needed. Explore; the ledger records, and the graph is a map of what was tried.
- **Plan-first** (for repeatable pipelines). Write function stubs and the verb calls, run `python wf.py plan analysis.py`, and get the graph and its exit conditions approved before anything executes.

## Seeing and sharing

- The monitor is `monitor.html` beside the script, rebuilt after every run. It never makes a network request.
- A rerun without you: `python wf.py export analysis.py --target <claim or result> -o rerun.ipynb` (`--target '*'` for the whole script). The notebook needs neither wf nor an agent.
- Someone signs off a result: `python wf.py review analysis.py <name> --ok --by <who>`; pair it with `check_reviewed(..., blocking=True)`.

## Reference

- [reference/api.md](reference/api.md): every verb and command with its arguments (holdouts, groups of alternatives, seeds, large data by reference).
- [reference/checks.md](reference/checks.md): the check presets and when each one blocks.
- [reference/queries.md](reference/queries.md): `lessons`, `why`, `trace`, `diff`, `find`, `show`, `graph` and their flags.
- [reference/troubleshooting.md](reference/troubleshooting.md): exit codes, the lock, a failed run, a cold run that differs.

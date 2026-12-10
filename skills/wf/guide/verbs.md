## Write an analysis with verbs

For an analysis that needs a check that blocks a report, a counted budget on held-out data, or sentences whose numbers are filled in from results. Any other analysis is a normal Python script and needs none of this (`guide/write.md`).

One `# %%` script, here `analysis.py`; one analysis per folder (`.wf/` belongs to the folder). A script that calls a verb is run as cells and records what goes through its verbs, which are already defined in it (do not import them): every computation is a `step(fn, inputs...)`, and plain Python in a cell is a look that is not recorded.

Write the whole script and run it in the same turn:

```bash
python3 "$W" exec analysis.py && python3 "$W" exec analysis.py --cold
```

`exec` prints every new result, check and claim, each file the script wrote (a small one with its content), and `submittable: ...` or what blocks it. `--cold` recomputes everything and compares it with the record: `N of N results reproduced` is the proof that a rerun gives the same numbers. After that pair there is nothing more to run, print or verify. When a check fails, fix the cause in the script and run the pair again: unchanged steps are reused.

This script runs as it stands:

```python
# %% functions: arguments in, result out
import json
import numpy as np, pandas as pd

def clean(orders):
    return orders.drop_duplicates("order_id")

def join(orders, customers):
    return orders.merge(customers, on="customer_id", how="left")

def total(joined, cap):
    return {"revenue": float(joined.amount.clip(upper=cap).sum()), "orders": len(joined)}

def boot(joined, n):  # wf seeds random and numpy.random before each step
    m = [joined.amount.sample(frac=1, replace=True).mean() for _ in range(n)]
    return {"lo": float(np.quantile(m, 0.025)), "hi": float(np.quantile(m, 0.975))}

# %% data
orders = step(pd.read_csv, ref("orders.csv"), name="orders")
customers = step(pd.read_csv, ref("customers.csv"), name="customers")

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
with open("revenue.json", "w") as f:  # an output file is plain Python, values through .value
    json.dump({"revenue": t.value["revenue"]}, f)
```

- Inside a step function a handle arrives as its data. Anywhere else read `h.value`, as the last line does.
- A check's function gets one argument per handle, each the small view `h.d`: a dict result is the dict itself (`d["lo"]`), a table is its summary, never the rows: `d["rows"]`, `d["nulls"]`, and per column `d["columns"]["amount"]` with `nulls`, `min`, `max`, `mean` (text: `nulls`, `unique`, `top`). To test anything else, compute it in a step and check that.
- A claim cites results by handle (`t=t`, `k=cap`) and their fields by dotted path (`{t.revenue}`, `{t.by_region.North}`). A number you chose is a decision: cite it. Text or a number passed beside the results, or typed into the sentence (a year, a level), is kept as typed text.
- A function that takes `seed` receives the step's seed; `seed=` on the step picks it.

Data held back for the final number, and alternatives to choose among:

```python
train = step(pd.read_csv, ref("train.csv"), name="train")
test = step(pd.read_csv, ref("test.csv"), name="test", protect=True, budget=1)  # held out: one use, after the choice
scores = {m: step(cv_score, train, m, k=5, name="cv_" + m, group="models") for m in MODELS}  # every alternative is kept
best = decide("model", min(scores, key=lambda m: scores[m].value["rmse"]), why="lowest CV RMSE", evidence=list(scores.values()))
final = step(test_score, train, test, best)  # the one use; pass the decision, not its value
check_budget("holdout_used_once", test, blocking=True)
claim("heldout", "{m}: held-out RMSE {f.rmse:.2f}", m=best, f=final)
```

Rules: never write to `.wf/`. A step function takes its inputs as arguments and returns its result: no global data, no editing inputs in place. One name per logical result; in a loop, pass `name=`. When a check fails, fix the cause, not the check: the ledger counts attempts. Read protected data only inside a step: a peek is recorded and spends the budget.

Do not open the reference pages before writing; open one only when a run prints an error this guide does not explain.

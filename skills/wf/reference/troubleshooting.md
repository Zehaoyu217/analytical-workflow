# Troubleshooting

## Exit codes

| Code | Meaning | What to do |
|---|---|---|
| 0 | Done | |
| 1 | A cell failed, or the command could not do what was asked (no such target, an invalid patch) | Read the report: it names the cell and the error |
| 2 | `exec --strict` with a blocking check failing, `exec --cold` with a result that differs, or `submit` refused | The report names the checks or results |
| 3 | Another wf process holds the lock | See "The lock" |

## Reading a failed run

The report names the cell, its kind and the error, and the run stops there: later cells did not run, and what they recorded before keeps its last value. Work before the failure is cached, so after the fix only the failed and later work runs.

```text
cell 3  join vendor categories  [record]
  x join_vendor        FAILED  KeyError: 'vendor_id'
```

A failing step shows only its exception. To see the traceback, call the function on the inputs' values in a look cell, such as `join_vendor(spend.value, vendors.value)`: a look cell that raises prints the traceback in the report. Fix the function, then remove that cell. `python wf.py find analysis.py --status error` lists failed results; the monitor's Script view shows each cell's output.

## The lock

`exec`, `review`, `apply` and `gc` take an exclusive lock on `.wf/lock`. A second one waits up to `WF_LOCK_TIMEOUT` seconds (default 30), then exits 3 with a message naming the holder (pid and command). Wait for that process to finish, or raise the wait: `WF_LOCK_TIMEOUT=300 python wf.py exec analysis.py`. A lock left by a killed process is released by the system, or cleared once its pid is gone. Do not delete `.wf/lock`. Queries, `view`, `status` and `export` take no lock.

## A torn line

A run killed mid-write can leave a partial last line in the ledger. The next `exec` cuts it off, records a `repair` event, and says `repaired the ledger: cut a torn last line of N bytes left by a killed run`. Nothing else is needed. If a line that is not the last one does not parse, the ledger was edited by hand: stop and say so. Do not try to fix it.

## DIFFERS on --cold

`exec --cold` recomputes every step and compares it with the record. Its first line counts the results that reproduced, and a result that is identical gets no line of its own. The verdicts: `identical` (same content hash), `equal within tolerance` (floating-point noise, relative 1e-9, judged only when the digest shows the whole value: a scalar, a short record or list, a table of at most 5 rows), `summary matches only (not a full check; ...)` (an array, a long list or a longer table whose summary agrees: not a reproduction), or `DIFFERS from the recorded result (recorded -> now: ...)`, which names the values that moved. Anything but the first two exits 2. `verify` gives the same report for a folder you did not make, from a scratch copy. Common causes:

- Randomness that the step's seed does not reach: a generator made without a seed (`np.random.default_rng()`), the clock, or iteration order over a set of strings. Seed it from a parameter, such as `np.random.default_rng(seed)` with `seed` passed to the step.
- A file read inside the step that changed since. The run report warned about it as an undeclared input. Read it in its own step, or wrap it with `ref(path, fingerprint)` so a change gives a new key.
- **Packages changed.** The parentheses name what differs from the run that recorded the result, such as `versions changed since run 4: pandas 2.1.4 -> 2.2.2`, or say that no package version differs. A table's content hash can change across pandas versions; when the digests still agree, the result is equal within tolerance if the digest shows every row, and summary matches only otherwise.

## NameError after a cached look cell

A look cell (no verb, no ordinary assignment or import) is skipped while its source and the results it reads are unchanged. Anything it did besides printing is then not redone: names bound through `from m import *`, `globals()` or `exec`, and objects changed in place (`df["x"] = ...`, `obj.attr = ...`). A later cell that relied on that fails with a `NameError` or sees the old object. Move the binding into a defs cell as a plain assignment or import, or make the change inside a step that returns the new value. Look cells may only print.

## A patch refused by apply

`python wf.py apply analysis.py patch.json` takes the patch the monitor's composer writes: data, not code. Each check names one of nine forms (`rows nulls field keep budget notfrom from reviewed conf`) and its slots, and wf writes the Python line itself. The result a check is on must be the variable of a current recorded result, as the monitor shows it (such as `clean`, or `res[k]`), not the step's name. The refusal names the check: `the form must be one of ...`, `form rows takes the slots n, not ...`, `on "x" is not the var of a current recorded result`, or `a check named 'x' is already in the script`. `the script changed after the patch was made` means the patch was composed on an older monitor, and `wf_patch 1` that the monitor was built by an older wf: run `python wf.py view analysis.py`, reload the page and compose again. An invalid patch changes nothing.

## Budget spent

`check_budget` fails with `2 of 1 uses` when protected data was used by more distinct steps than its budget, or peeked at (`.value` outside a step). Every result built from it after that is exploratory, and `check_confirmatory` on them fails. The ledger keeps the count: deleting the extra step does not undo it. Report those results as exploratory. A new confirmation needs new protected data, used once, after every choice is fixed.

## Warnings in the run report

| Warning | Meaning |
|---|---|
| `undeclared input: f reads "x.csv" by a literal path` | The file's contents are not part of the key; a changed file is not noticed. Read it in its own step or pass it through `ref` |
| A result read through a global | The step used a result without taking it as an argument; it is recorded as an input. Pass it as an argument |
| `local module m: its source could not be read` | Edits to that module are not seen by the cache |
| `from m import *`, `globals()`, `exec` | Name analysis cannot see what the cell binds; notebook slices include such cells to be safe |
| `changes x (bound in cell 2) by attribute assignment` | A cell changes an object another cell made; keep changes inside the cell that binds it, or in a step |
| A claim template with a literal number | Cite the number from a result instead of typing it (a confidence level such as `95% CI` is not counted) |

## A plain script: `!`, notes and what is not seen

- `! NAME is not what run K recorded for the same code and inputs`: a file the run wrote (or, when it wrote none, a last value) came out differently with nothing recorded having changed. Look for a random draw without a seed, the clock, the order of a set, a database or the network. A file of a format that keeps a date or a counter (a PDF, an SVG, a log, a SQLite file) is a note, not an alarm, when everything that went into it is as recorded.
- `named in a call (python did not open it)` beside an input file in the brief: a reader that opens files in native code (pyarrow, polars, duckdb), or a helper of another module, was handed that file. wf saw the name, not the read. A file whose path only a package or a helper holds is not in the record; when it changes, a rerun differs with no input that differs.
- `is kept outside this folder and has no record: it runs as plain python, not recorded`: the script is a tool of another folder. A record is started only from the script's own folder or one above it, so a shared tool's folder is never written to.
- A helper module that is not an installed package is part of the record wherever it is kept: after an edit to it the brief says `code     NAME: the file of a module the script uses is not what it was`.
- `NameError: name 'step' is not defined` from `wf run`: the script calls verbs, and `run` is python. Run it with `exec`.

## One analysis per folder

For scripts of verbs, the ledger, cache and monitor in `.wf/` and `monitor.html` belong to the folder, not to one script. Two scripts in one folder share one ledger and mix their runs (plain scripts each keep their own record in the folder's ledger). Give each analysis its own folder, with its own copy of `wf.py`.

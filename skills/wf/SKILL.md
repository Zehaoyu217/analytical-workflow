---
name: wf
description: Run any data analysis as a recorded, reproducible workflow with an HTML monitor and an agent-free notebook export. Use for data analysis, hypothesis tests, causal studies, feature engineering and model fitting, or whenever numbers will be reported.
---
# wf: recorded analysis

`wf.py` in this skill's folder is the whole tool: one file, standard library only. Copy it beside the analysis script once and leave it there, one analysis per folder (`.wf/` belongs to the folder). Write the analysis as one `# %%` script, here `analysis.py`. After every change run `python wf.py exec analysis.py`. The run prints only what is new. The verbs below are already defined inside the script: do not import them.

| You are about to | Do this |
|---|---|
| Look at something quickly | Plain Python in its own cell. Read data with `h.value`. Free, logged, not citable. |
| Compute something you may report or build on | `x = step(fn, inputs..., name="...")` |
| Choose among options or set a threshold | `c = decide("name", value, why="...", evidence=[...])`, then pass `c` into the steps it affects |
| State what a result must satisfy | `check("name", x, lambda d: ...)`. Add `blocking=True` only for conditions that must hold. |
| Join a lookup onto a table | `check_rows("join_keeps_rows", joined, left, blocking=True)`: a key the lookup lists twice makes it fail |
| Hold data back for confirmation | `step(split, ..., protect=True, budget=1)`. Use it once, after every choice is fixed. |
| Try alternatives | The same step in a loop with `group="..."`. Leave the losers in the script or delete them; the ledger keeps them either way. |
| Report a number | `claim("name", "text {r.field:.1%}", r=result)`. Never type a number yourself. |
| Keep something you learned about the data or the process | `claim("name", "text {r.rows}", kind="lesson", r=result)` |
| Come back to an analysis, or lose the thread | `python wf.py lessons analysis.py`, then `python wf.py why analysis.py <claim>` |
| Find where something comes from or what depends on it | `python wf.py trace analysis.py <result or column>`, or `python wf.py find analysis.py --up X` (or `--down X`) |
| Finish | `python wf.py submit analysis.py` exits 0 |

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

- [reference/api.md](reference/api.md): every verb and command with its arguments.
- [reference/checks.md](reference/checks.md): the check presets and when each one blocks.
- [reference/queries.md](reference/queries.md): `lessons`, `why`, `trace`, `diff`, `find`, `show`, `graph` and their flags.
- [reference/troubleshooting.md](reference/troubleshooting.md): exit codes, the lock, a failed run, a cold run that differs.

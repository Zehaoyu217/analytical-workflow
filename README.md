# analytical workflow (`wf`)

`wf` makes an agent's data analysis a recorded, reproducible workflow. You write the analysis as one `# %%` Python script. `wf` runs it cell by cell, caches every result by the hash of its code and inputs, and appends what happened to a ledger that only the runner writes. From that ledger it builds:

- a one-file HTML **monitor** (`monitor.html`) that replays the analysis, shows every result, decision, check and claim, and works offline;
- a standalone **notebook** that recomputes any claim or the whole script without `wf` and without an agent, and says for each result whether it matches the recorded run;
- **answers** to "what did we conclude and why" (`wf why`, `wf lessons`, `wf trace`, ...) that fit one screen, so an agent that lost its context asks the ledger instead of rereading everything.

It was built for Claude Code and ships as a skill, but it is plain Python: the tool is one file, `dist/wf.py`, standard library only. pandas, numpy and pyarrow are used when the analysis uses them.

## Quick start

Put `wf.py` beside your script, one analysis per folder:

```python
# %% data
import pandas as pd


def load():
    return pd.DataFrame({"group": ["a", "a", "b", "b", "b"], "y": [1.0, 2.0, 3.0, 5.0, 4.0]})


def group_gap(df, min_n):
    g = df.groupby("group").y.agg(["mean", "count"])
    g = g[g["count"] >= min_n]
    return {"gap": float(g.loc["b", "mean"] - g.loc["a", "mean"]), "groups": len(g)}


raw = step(load)
check("has_rows", raw, lambda d: d["rows"] > 0, blocking=True)

# %% estimate
min_n = decide("min_n", 2, why="ignore groups with fewer than two rows")
gap = step(group_gap, raw, min_n)
claim("gap", "Group b is higher than group a by {g.gap:.2f}.", g=gap)
```

```
$ python wf.py exec analysis.py
wf run 1: 2 cells, 2 computed, 0 reused
cell 0  data  [record]
  + load               table 5 x 2, 0 nulls  (0.00s)
  ok check has_rows (contract, blocking)
cell 1  estimate  [record]
  + decision min_n = 2
  + group_gap          gap=2.5, groups=2  (0.00s)
  " claim gap: Group b is higher than group a by 2.50.
monitor: monitor.html

$ python wf.py exec analysis.py          # nothing changed: nothing recomputed
wf run 2: 2 cells, 0 computed, 2 reused
  nothing new

$ python wf.py why analysis.py gap       # where the number comes from
claim gap  [exploratory]  run 2
  Group b is higher than group a by 2.50.
numbers
  2.50  <- group_gap 565da474
data path: load > group_gap
decisions behind it
  min_n = 2  run 1
    why: ignore groups with fewer than two rows
checks on the path
  pass: has_rows

$ python wf.py export analysis.py --target gap -o rerun.ipynb
$ python wf.py submit analysis.py        # exits 0 only if no blocking check fails
```

The four verbs are defined inside the script by the runner; do not import them.

| Verb | Use it to |
|---|---|
| `step(fn, inputs..., name=...)` | compute something you may report or build on; cached by code, inputs, parameters and seed |
| `decide(name, value, why=..., evidence=[...])` | make a choice explicit, so it is an input you can change later (`wf exec --set name=value`) |
| `check(name, result, predicate, blocking=False)` | state what a result must satisfy; only `submit` and `--strict` refuse, and only for blocking checks |
| `claim(name, template, r=result)` | report a number; the runner fills it in from a recorded result |

Plain Python in its own cell is free for looking around: it is logged but cannot be cited. Data can be held back for confirmation with `step(split, ..., protect=True, budget=1)`; the ledger counts its uses and tags each claim exploratory or confirmatory.

## As a Claude Code skill

Copy `skills/wf/` to `~/.claude/skills/wf/` (or a project's `.claude/skills/`). `SKILL.md` is a decision table, one whole script and seven rules; `reference/` holds the API, the check presets, the query commands and troubleshooting. The skill carries its own copy of `wf.py` and runs it from there.

When it pays, measured (`experiments/behavior/results/`): on a short analysis done in one sitting, current models reached the same correct answers with and without wf, and wf cost 1.6 times the tokens. Questions about a finished analysis were answered as correctly from the ledger on 13% to 27% fewer tokens, and an auditor with the record found a holdout used twice and a choice made after the result was seen, which a final script cannot show. So the skill is for an analysis that will be handed over, reviewed, revisited or reported from, not for a quick one-off number.

## Commands

`exec`, `plan`, `status` (`--at K` for any point in the ledger), `log`, `view`, `submit`, `review`, `apply` (append checks drafted in the monitor), `gc`, `export`, and the queries `lessons`, `why`, `trace`, `diff`, `find`, `show`, `graph`. `python wf.py <command> --help` for each. Exit codes: 0 ok; 1 a cell failed or the command could not do what was asked; 2 `--strict`, `--cold` or `submit` failed (a blocking check, or a result that differs from the recorded one); 3 another run holds the lock.

## Repository

| Path | What it is |
|---|---|
| `wf/` | the package, one module per concern (kernel, ledger, derive, cells, monitor, export, query, ...) |
| `dist/wf.py` | the single-file tool, built by `python tools/package.py` |
| `skills/wf/` | the Claude Code skill |
| `contracts/` | the rules the modules agree on: ownership, packaging, ledger and island schemas, notebook layout, patch forms, verdicts, budgets, the threat-model line |
| `tests/` | acceptance scenarios S1 to S43 and the hardening tests (S44 onward), end to end through the CLI |
| `demo/session.py` | an 11-run demo analysis that exercises everything |
| `poc/` | the proof of concept the build started from (reference only) |
| `experiments/behavior/` | the behavior experiment: tasks with planted traps, the headless runner, the exact grader, and the results of 182 runs |
| `wf-build-plan.md` | the build plan, v0.2: reusable for a future build, with everything this build learned folded in; its appendices carry the package, the packager, the contracts and the tests, so `split.py` (its section 0) writes a tree that builds this `wf.py` and passes its own suite from the plan alone |
| `wf-build-plan-v0.1.md` | the plan this build started from, as written |
| `wf-build-notes.md` | what the build found wrong or missing in v0.1, what was decided, and what is still open |

## Tests

```
python -m unittest discover -s tests -t .                  # the package
WF_CMD=dist python -m unittest discover -s tests -t .      # the single file
```

Browser tests need Node and Playwright (`WF_NODE`, `WF_PLAYWRIGHT` if they are not on the path); notebook tests need nbformat, nbclient and ipykernel. Without them those tests skip with a message. Tested with Python 3.11.

## Limits

`wf` keeps an honest record of an honest process. It is built to catch honest mistakes and careless shortcuts, or label them loudly, and to keep hostile data from reaching you through its output and patch files. It does not defend against code that sets out to defeat it: the script runs in the same process as the runner, so the ledger checks are best-effort tamper detection, not a security boundary. Pickled results are trusted code: do not open a ledger or cache you did not make.

A cold rerun (`--cold`) calls a result reproduced only when it is identical, or equal within a relative 1e-9 where the digest shows the whole value. For a large array or table that differs only in its unseen part it says "summary matches only" and exits 2. The full threat-model line is in `contracts/README.md`, section 17; the limits kept on purpose are in `wf-build-notes.md`, sections 3, 3b and 3e.

## License

MIT, see `LICENSE`.

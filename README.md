# analytical workflow (`wf`)

`wf` makes an agent's data analysis a recorded, reproducible workflow. A normal Python script is recorded as it runs, with nothing in it written for `wf` (below: a plain script). An analysis that needs checks that block, a counted budget on held-out data or sentences filled in from results is written as one `# %%` Python script that calls four verbs: `wf` runs it cell by cell, caches every result by the hash of its code and inputs, and appends what happened to a ledger that only the runner writes. From that ledger it builds:

- a one-file HTML **monitor** (`monitor.html`) that replays the analysis, shows every result, decision, check and claim, and works offline;
- a standalone **notebook** that recomputes any claim or the whole script without `wf` and without an agent, and says for each result whether it matches the recorded run;
- **answers** to "what did we conclude and why" (`wf why`, `wf lessons`, `wf trace`, ...) that fit one screen, so an agent that lost its context asks the ledger instead of rereading everything.

**An illustrated version of this page:** [`README.html`](README.html) explains how `wf` works in plain language, with diagrams, a step-by-step replay of a script being recorded, and four recorded agent sessions side by side. GitHub shows HTML files as source, so download it or open it from a clone.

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

## A plain script, recorded as it runs

Since 0.3.0 a script does not have to be written for `wf`. A normal Python script, with no call to `wf` in it, is recorded from outside:

```
$ python wf.py exec analysis.py           # python analysis.py, and one line: what was recorded
$ python wf.py exec analysis.py --cold    # run it again and compare every value with the record
$ python wf.py run analysis.py --n 5      # python itself: the same output and exit status, nothing added
$ python wf.py hook --install             # Claude Code: the agent's own `python analysis.py` becomes `wf run`
$ python wf.py brief                      # the record in one screen
```

What is recorded: every value the script binds on its way (at the top level and in the functions the top level calls) with the values it was computed from, every file it reads and writes, every constant, every `assert`. Nothing is cached and nothing is stored but a description of each value, so every run computes everything and every rerun is a check that the same code and inputs give the same result. When the script changes between runs, the brief says what each change did to the numbers, and what was computed once and then left out.

Pages for people are made with [archify](https://archify.si): `python wf.py archify analysis.py` writes, from the record, a lineage diagram of the answer, a timeline of the runs and a one-page answer that embeds both, and archify validates them and checks each in a browser (`contracts/README.md`, section 21).

**We recommend archify for every page people will rely on.** Where archify cannot be installed, `wf archify analysis.py --lite` (or `wf lite FOLDER` after editing the drafts) also draws them with wf's own lite renderer: offline pages from the same drafts, with no Node and no network, checked by their own layout (no box over another, no line through a box or on top of another, no label over either). It is a small fallback, not a replacement: archify's layout, interaction and browser checks go much further. The lite renderer is written from scratch for wf, shares no code with archify, and is not affiliated with or endorsed by archify; archify is Apache-2.0 software by its own authors (https://archify.si).

Since 0.3.1 the script's own words are kept as notes: its docstring, each function's docstring, and the comment above an assignment. The brief, `wf show` and the monitor page show each note beside the value it is about, named as the author's note, because nothing checks it. The one rule asked of an author is to write each as one plain sentence for a colleague who has not seen the code. Rewording a note never changes a result: a docstring is no part of the code fingerprint.

There are three levels, by what the author has to know:

| Level | The author | The session carries |
|---|---|---|
| verbs (`# %%` cells, as in the quick start) | writes the script for wf: 8 to 20 calls in the measured analyses | a guide of 4,800 characters; in return a cache, checks that block, counted budgets on held-out data, claims filled in from results, the monitor and the notebook |
| a plain script through `exec` | runs `wf exec` where it would run `python` | a guide of 1,900 characters and one line a run |
| the hook | is told nothing | nothing, unless a rerun writes a file that differs from what the same code wrote from the same inputs before |

The script's content decides which one applies: a script that calls a verb runs as cells under `exec`, any other is observed. A plain script still runs under `python` alone, and `wf run` is python for anything that is not a plain script.

**The hook** is a Claude Code `PreToolUse` handler for one project (`.claude/settings.local.json`). It turns `python script.py` in a Bash command into `python wf.py run script.py` before the command runs, also when the same command writes the script first (`cat > analysis.py <<'EOF' ... EOF` and `python analysis.py` after it), which is how agents often work. It approves nothing: the command it writes meets your permission rules like any other. Code given to `python -c` or on standard input is not a script and is not recorded.

**Beside other code and tools.** Recording does not ask the script to route anything through `wf`, so a helper function of another skill is called as that skill says. `experiments/behavior/probes/` holds what was tried: 44 small scripts (language features, subprocesses, thread and process pools, pickle, cloudpickle, dill, joblib, pandas, numpy, scikit-learn, matplotlib, duckdb, polars, SQLite, gzip, Excel) run under `python` and under `wf run` and compared on output, exit status and files; the 50 scripts that agents wrote on their own in the experiment; and the commands of 65 recorded sessions followed through the hook.

- A helper module kept outside the script's folder (a skill's folder) is the analysis's own code: an edit to it is seen as a change of code.
- A tool run as the script from another folder (`python /skills/x/fit.py data.csv`) runs as python and is not recorded, so a tool's folder is never written to. The files it left are inputs of whatever recorded script reads them.
- A file that python opens is seen exactly. A reader that opens its file in native code (pyarrow, polars, duckdb) is followed through what the call was handed: a path built from names, a pattern, a folder of files. A file whose path only a package or a helper holds is not seen.
- What a script can notice of being recorded: `.wf/` when it lists the hidden entries of its folder, four names starting with `__wf` in its globals, and eleven frames less before the recursion limit. A run takes about 0.06 seconds longer.

## As a Claude Code skill

Copy `skills/wf/` to `~/.claude/skills/wf/` (or a project's `.claude/skills/`). As it loads, `SKILL.md` prints a brief of the folder and the guide that fits it: `guide/write.md` (a plain script, run through `wf exec`) or `guide/read.md` (reading or auditing a record). `guide/verbs.md` is for the analysis that needs the verbs; `reference/` holds the API, the check presets, the query commands and troubleshooting. The skill carries its own copy of `wf.py` and runs it from there.

What it costs, measured (`experiments/behavior/results/`). The first experiment found that a short analysis done with the skill cost 1.6 times the tokens of the same analysis done without it, for the same correct answers. The cause was turns, not text: an agent pays for its whole context on every turn, and the skill added several. Version 0.3.0 removed them, and then removed the writing itself: the script is plain Python. Measured again, each time against free runs of the same batch, a short analysis with the skill cost 1.01 times (a small model) and 0.94 times (a mid-size one) the tokens of a free run, and an audit of a finished analysis 0.88 times, with the same correct answers. With the hook alone the agent's context is the free run's. These are small samples (34 runs), and the results page says what they can and cannot show.

What it buys is on the reader's side: questions about a finished analysis were answered as correctly from the ledger on 13% to 27% fewer tokens, and an auditor with the record found a holdout used twice and a choice made after the result was seen, which a final script cannot show.

## Commands

`exec`, `run` (python itself, a plain script recorded), `hook` (Claude Code: `--install`, `--remove`), `verify` (the audit rerun in a scratch copy), `brief`, `plan`, `status` (`--at K` for any point in the ledger), `log`, `view`, `submit`, `review`, `apply` (append checks drafted in the monitor), `gc`, `export`, and the queries `lessons`, `why`, `trace`, `diff`, `find`, `show`, `graph`. `python wf.py <command> --help` for each. Exit codes: 0 ok; 1 a cell failed or the command could not do what was asked; 2 `--strict`, `--cold` or `submit` failed (a blocking check, or a result that differs from the recorded one); 3 another run holds the lock. `run` exits as the script does.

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
| `experiments/behavior/` | the behavior experiment: tasks with planted traps, the headless runner, the exact grader, the results of three rounds (372 runs), and `probes/`, the checks that need no agent |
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

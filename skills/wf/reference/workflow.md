# Working with wf: what the skill page leaves out

Commands are written `python wf.py <command> analysis.py`; run them with the `wf.py` in the skill's folder.

## What to reach for

| You are about to | Do this |
|---|---|
| Look at something quickly | Plain Python in its own cell. Read data with `h.value`. Free, logged, not citable. |
| Read a data file | `raw = step(pd.read_csv, ref("data.csv"), name="raw")`: the file's content is part of the key. A path typed inside a step function warns instead. |
| Compute something you may report or build on | `x = step(fn, inputs..., name="...")` |
| Choose among options or set a threshold | `c = decide("name", value, why="...", evidence=[...])`, then pass `c` into the steps it affects |
| State what a result must satisfy | `check("name", x, lambda d: ...)`. Add `blocking=True` only for conditions that must hold. |
| Join a lookup onto a table | `check_rows("join_keeps_rows", joined, left, blocking=True)`: the joined result first, then the table whose row count it must keep. A key the lookup lists twice makes it fail. |
| Hold data back for confirmation | `test = step(pd.read_csv, ref("test.csv"), name="test", protect=True, budget=1)`, then `check_budget("holdout_used_once", test, blocking=True)`. Use it once, after every choice is fixed. |
| Try alternatives | The same step in a loop with `group="..."`. Leave the losers in the script or delete them; the ledger keeps them either way. |
| Report a number | `claim("name", "text {r.field:.1%}", r=result)`. State a choice by citing its decision, `{c}` with `c=decision`. |
| Keep something you learned about the data or the process | `claim("name", "text {r.rows}", kind="lesson", r=result)`. It shows under `lessons` and in the brief. |
| Come back to an analysis, or lose the thread | `python wf.py brief`, then `python wf.py why analysis.py <claim>` |
| Check that someone else's analysis still gives its numbers | `python wf.py verify analysis.py`: a rerun from scratch in a scratch copy, compared with the record. Never `exec` in a folder whose `.wf/` you did not make. |
| Find where something comes from or what depends on it | `python wf.py trace analysis.py <result or column>`, or `python wf.py find analysis.py --up X` (or `--down X`) |
| Gate a pipeline on the analysis | `python wf.py submit analysis.py` exits 0 when the last run is clean. It prints the line every `exec` ends with. |

## Numbers typed into a claim

A claim's numbers are filled from results and decisions. A number typed into the template is kept as typed:

- When it repeats a value of a cited result or decision, the run warns and names the field, for example `the template types 37.82 (= {f.rmse}); cite the field, so the text follows the result`. A copy goes stale the next time the result changes.
- When it repeats none, it is a label (a year, a confidence level, a fold count) and the run says nothing. `python wf.py why analysis.py claim:NAME` lists every typed number for a reader, under `typed in the template, not filled from a result`.

## More rules

- One idea per cell. Edit a cell in place when it was wrong. Append a cell when you are adding.
- Ask the ledger before you reread the script or your own earlier output. Its answers are exact and fit one screen.
- A look cell may only print. It is skipped while its source and the results it reads are unchanged, so any other effect it has (a file written, an object changed in place) is not redone.
- Cached results are pickles, and loading a pickle runs code. Never run wf against a `.wf/` ledger or cache you did not make: copy the script into a fresh folder and run it there.

## Two modes

- **Trace-first** (default, for discovery). No plan is needed. Explore; the ledger records, and the graph is a map of what was tried.
- **Plan-first** (for repeatable pipelines). Write function stubs and the verb calls, run `python wf.py plan analysis.py`, and get the graph and its exit conditions approved before anything executes.

## Seeing and sharing

- The monitor is `monitor.html` beside the script, rebuilt after every run. It never makes a network request.
- Pages for people are made with archify (https://archify.si), not by hand. `python wf.py archify analysis.py` writes three drafts from the record into `.archify/wf-analysis-<time>/`: `lineage.dataflow.json` (where the answer came from, `--target NAME` for another claim or result), `runs.timeline.json` and `answer.archify.md` (a one-page answer that embeds both). Rewrite the answer's first paragraph for the reader, then run the three `finalize` commands it prints, in that folder. archify checks each page in a browser; when it refuses one, repair the draft as archify's own skill says, never the HTML. If archify is not installed, the command prints how to install it; when it cannot be installed, add `--lite` for wf's own offline fallback pages (`*.lite.html`, or `python wf.py lite FOLDER` after editing the drafts). Say to the reader that archify is the recommended tool and the lite pages are a fallback.
- A rerun without you: `python wf.py export analysis.py --target <claim or result> -o rerun.ipynb` (`--target '*'` for the whole script). The notebook needs neither wf nor an agent.
- Someone signs off a result: `python wf.py review analysis.py <name> --ok --by <who>`; pair it with `check_reviewed(..., blocking=True)`.

## The brief the skill prints when it loads

The skill page runs `python3 wf.py brief --guide` as it loads and shows the output in place: the first look at the folder's data files and the writing guide, or the analysis recorded there and the reading guide. A session carries the page in every later turn, so it gets only the guide its folder calls for. What that means:

- It reads the CSV and TSV files of the working folder and one level below it (at most 8 files, about a million cells a file, 10 seconds in all) and prints column summaries and the first three rows of each. A file whose name says it is held out (`holdout`, or `test` beside `train`) is listed with its shape and column names only.
- It only reads, and it exits 0 whatever it finds, so it cannot stop the skill from loading.
- The page pre-approves that one command (`allowed-tools: Bash(python3 * brief --guide)`). Where shell commands in skills are turned off (`disableSkillShellExecution`), or the command is not allowed, no brief shows and the page says to run it by hand. Where an organization's managed permission rules ignore a skill's `allowed-tools`, the skill does not load until `Bash(python3 * brief --guide)` is allowed there.
- The guides are `guide/write.md` and `guide/read.md` in the skill's folder. `brief --guide` finds them beside the `wf.py` that was run; `--guide-dir DIR` names another place. A part of a guide between `<!-- wf: with held-out-data -->` and `<!-- wf: end -->` is printed only for a folder that holds a held-out file (and a `without` part only for one that does not), so a session carries the parts its folder calls for; the file read whole shows them all.

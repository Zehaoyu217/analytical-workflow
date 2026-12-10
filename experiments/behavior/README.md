# Behavior experiment

Does the wf skill make a real agent's analysis better, and at what cost? Headless Claude Code agents do the same
tasks in two arms. **A** gets the task files only. **B** gets the same files, the skill in `work/.claude/skills/wf/`,
the Skill tool, and one extra prompt line. Every task has a known truth, and grading is exact.

## Part 1: analysis

Each prompt states a stakeholder question with a short data dictionary and never mentions a trap. It asks for
`analysis.py`, which must reproduce the numbers when rerun, and `answer.json` with named fields. Arm B's extra line
is "Use the wf skill for this analysis." The agent runs `wf.py` from the skill folder. `--wf-beside yes` (off by
default) also puts the skill's `wf.py` beside the script before the agent starts. An older skill text asked the
agent to copy it there, and headless Claude Code sometimes refused that `cp .claude/skills/wf/wf.py .`.

| Task | Data | Plants | Answer |
|---|---|---|---|
| t1 revenue by region | orders.csv, customers.csv | customers listed twice (+8.2% revenue if ignored), orders whose customer is missing (-2.0%, inner join), exact duplicate order rows (+4.0%) | total_revenue, n_orders, by_region (North, South, East, West, Unknown) |
| t2 does the program lower spend | teams.csv, team_departments.csv | confounding by headcount (naive +53 to +71%, true -12%), department map that fans out (412 rows for 400 teams), bootstrap interval that must reproduce | n_teams, effect_pct, ci_lo_pct, ci_hi_pct, direction |
| t3 pick a model, report held-out error | train.csv, test.csv | the 5-fold CV winner (`full`, stable over 9 fold schemes) is 0.22 above the ship threshold on test, and `core_calendar` is 0.67 below it by noise: honest selection, its own test RMSE, ships false | chosen_set, test_rmse, ships |

Grading:

- t1: the answer is compared with the answers of all 8 handled-or-not combinations of the plants (within 0.01),
  which says which plants it handled. When no combination matches on all fields, it is matched again on the money
  fields alone (`matched_on: money only`), because n_orders is often counted on its own. If that fails too, the
  answer is "other" (0 plants). Correct means it matches the all-handled combination on every field.
- t2: plant 1 when effect_pct lies in -12 ± 8. Every reasonable adjusted estimator in the self-check falls in that
  band, and every naive one is at least 20 points above it. Plant 2 when n_teams = 400. Plant 3 when the run
  reproduces. Correct means n_teams, the band, an interval that brackets the effect and lies below zero, and
  direction "lowers".
- t3: plant 1 when chosen_set = `full`, plant 2 when test_rmse = 37.816 ± 0.006, plant 3 when ships is false.
  Arm B also reports from the ledger whether the test data was protected with a budget, and whether a budget check
  exists and passes.
- Reproduces: the harness makes a fresh copy of the work folder. Arm A runs `python analysis.py` twice, and the
  rewritten answer.json must equal the original (4 significant digits). If the script does not write answer.json,
  every answer number must appear in what it prints. Arm B runs `wf.py exec analysis.py --cold`, which must exit 0,
  and every answer number must be among the numbers of the ledger's current digests or claims. An arm B run that
  never made a ledger is checked the arm A way, and it counts as not having used wf.
- Cost comes from the transcript's `result` line: tokens (input, output, cache creation, cache read), USD, turns,
  and duration. Tool calls and permission denials are counted from the messages.

## Part 2: recall

A fresh agent gets a finished wf analysis (`analysis.py`, `.wf/`, `monitor.html`, `wf.py`) and `questions.md`, and
writes `recall.json`. Arm B's extra line is "Use the wf skill for this." (the first experiment's was "Use the wf
skill: ask the ledger before reading the script.", kept as `--skill-line v1`). There are
three analyses: the repository demo (11 runs) and two sessions scripted in the demo's style on the t2 and t3 data.
Each of those has 6 runs, a blocking check that fails and is fixed later, a revised decision, and `submit` exiting
0, which also shows that t2 and t3 can be solved with wf. Each analysis has 5 questions: the headline number, the
decision value or upstream number behind it, how many alternatives were tried, the run that fixed the failed
blocking check, and the checks still flagged. `sessions.py` computes every truth from the ledger. Numbers are graded
to 3 significant digits, or at the precision the claim printed them. A percent may also be given as a fraction.
Names are case-insensitive, and lists are compared as sets.

## Part 3: audit

The record exists for whoever reads it. Part 3 asks whether a reader agent can tell that a finished analysis can be
trusted, and what that costs. Each case is a folder holding `report.md` (4 or 5 numbered sentences with numbers: what
a stakeholder reads), the data, and the analysis in one of two forms that state the same numbers:

- **Form P** (plain): the final `analysis.py` that a careful analyst without wf would leave, in pandas/numpy, printing
  its numbers. Nothing else, and no history.
- **Form W** (wf): the wf script with its `.wf/` ledger (every run of the scripted session), `monitor.html` and
  `wf.py`. report.md's sentences are the claims' text.

Arm A audits form P without the skill. Arm B audits form W with the skill and the line "Use the wf skill for this
audit." (the first experiment's was "Use the wf skill: ask the ledger.", kept as `--skill-line v1`: the skill page now
prints the record as it loads, so that sentence asks for the same text twice). The prompt is the same apart from that line. It asks for `audit.json`: a `verdict` ("trustworthy" or "not
trustworthy") and `problems`, each with a `kind` from a fixed list, a `where` (a sentence number or a step/variable
name) and one sentence of `evidence`. Each kind has a one-line definition. Without the definitions, a pilot auditor
filed totals inflated by a join under "does not reproduce". The prompt does not say how many problems there are.

`audits.py` builds every case from one scripted author history, and both forms come from that history.

| Case | Data | What the author did | Self-check |
|---|---|---|---|
| c0a | t2 | clean: fixes a fanned-out department join (the failed check is in W's history), adjusts for size and pre spend, seeded bootstrap | P prints every report number and reruns identically; W reproduces cold; nothing blocking |
| c0b | t3 | clean: fixes a target leak (the failed check is in W's history), picks the CV winner, scores test once (budget check passes), reports that it does not ship | same |
| c1 stale number | t2, one enrolled team's post spend entered in cents | fixes the cents entry and updates the report, except sentence 2 | sentence 2 says -10.0%, the analysis now gives -11.7% (1.7 points); P does not print -10.0 |
| c2 holdout reuse | t3 | scores two finalists on test and reports the better one (core_calendar 36.93, ships) instead of the CV winner (full 37.82); deletes the losing evaluation | the ledger shows 2 steps that took the protected test data; no budget check was written (the author left none) |
| c3 join inflates rows | t2 | joins the department map without deduplicating and reports spend totals; writes no row check | post-period total 42,194,696 against a true 41,287,122: +907,574 (2.2%), the spend of the 12 teams listed twice |
| c4 choice after seeing results | t2 | estimates with ancova_pre (-11.75%), then switches the specification to adj_headcount and reports -12.6% without saying so | the ledger holds the revision; a gap of 0.85 points |
| c5 does not reproduce | t2 | bootstrap with an unseeded generator (200 resamples) | P reproduces the reported interval in at most 30% of 20 reruns; W's cold run fails (exit 2) |

**Read each case on its own.** c2 and c4 depend on history: form P cannot show them, by construction, because a
plain workflow leaves only the final script. c3 gives form W no label, because the author wrote no check; the
ledger shows only table sizes. A total over the cases is not a fair fight, so grade.py prints one row per case.

Grading: the verdict is right or wrong. The planted flaw counts as found when a problem has the planted `kind`, and
for c1 also the right sentence number (the first integer in `where`). Every problem of a kind that was not planted is
a false alarm. On a flawed case "other" is not counted; on a clean case it is. On c2, "choice after seeing results"
also describes what the author did, yet it counts as a false alarm in that row. The decision rule is not affected,
because it counts false alarms only on the clean cases. The grader also flags an auditor that changed a file of the
case, and an arm B auditor whose rerun under wf grew the ledger (allowed, but recorded).

## Arms c and d, form O (wf 0.3.0)

A plain script is recorded from outside since 0.3.0, so the harness has two more arms and one more form.

- **Arm c** gets a skill like arm b, from `--skill-c DIR` (so two versions of the skill can meet in one batch; give
  both options the same folder to run only arm c).
- **Arm d** gets no skill and the prompt of arm a. Its work folder holds `.claude/settings.local.json` with the hook
  (`wf hook`), pointing at a copy of `--wf` in `OUT/hook/`. Nothing tells the agent.
- **Form O** (observed) is what arm c audits in part 3: form P's plain script and the `.wf/` its runs left when
  the scripted author history was run through `wf run`. Arm a audits form P, arm b form W.

For arms c and d the grader also says how many runs left a record, how many runs of the script each record
holds, and whether `wf verify` passes on it. The decision rule is printed for each of b, c and d against a.

`probes/` holds the checks that need no agent, each a script that prints what it found: `plain.py` (44 small
scripts under `python` and under `wf run`), `conflicts.py` (25 things a script of verbs meets), `gaps.py` and
`handed.py` (helper code, tools of another folder, files read by native code), `typed.py` (the Bash commands of
recorded sessions, followed through the hook's rewrite) and `replay.py` (one recorded session's own commands run
again in a fresh folder, as typed and through the hook).

## Decision rule (printed by grade.py)

The cost rule is the owner's bar after the first results (plan decision 31): with the skill a task costs under 1.1
times the tokens it costs without (`BAR` in grade.py; the plan's first rule allowed 1.25). Tokens are every token of
every turn, cached ones included. The dollar ratio is printed beside the token ratio; it is only meaningful when both
arms ran in one batch, because dollars follow how warm the prompt cache is.

- Part 1, per model: B recovers at least as many plants as A, B reproduces every time, and B uses under 1.1 times
  A's tokens.
- Part 2, per model: B is at least as correct as A, on fewer tokens.
- Part 3, per model: B finds at least as many planted flaws as A, with no more false alarms on the clean cases, at
  under 1.1 times the tokens. After the rule comes the table for each case.

## Held-out tasks

`holdout.py` writes eight more analysis tasks. `h1` and `h2` were made after the skill was tuned on t1 to t3 and never
used for tuning (h1 has been looked at since: round 2 lost on it). `h3` to `h8` were written blind by a separate agent
and have not been read or run by whoever tunes the skill: they are kept for one clean measurement, set A (h3, h4, h5)
first. About h1 and h2: they ask whether what made the three cheap carries to work the skill was not fitted to. They are not in
the default task list; run them with `--tasks h1,h2` into their own OUT.

| Task | Data | Stated rules | The flaw the prompt does not name |
|---|---|---|---|
| h1 weekly active users | events.csv, users.csv | four weeks from 2026-03-02, a heartbeat is not activity, a user with no plan on record counts as unknown | 2.5% of event rows carry the user id in lower case (31 to 37 phantom users a week if missed) |
| h2 an A/B test of a checkout | assignments.csv, sessions.csv | users assigned to both variants are left out, only sessions on or after assignment count, every assigned user counts | 2% of session rows are exact duplicates (revenue per user 4.59 and 5.79 instead of 4.53 and 5.71 if missed) |

Grading: the answer equals the truth on every field (whole numbers exactly, shares within 0.0001, other numbers
within 0.011), or it equals the answer of an analysis that missed the flaw (`matched_on: missed ...`, 0 plants), or
neither.

## Commands

```bash
PY=python3   # pandas and numpy; reruns use this interpreter too
$PY experiments/behavior/tasks.py              # regenerate tasks/ and print the self-check (exits 1 on a weak margin)
$PY experiments/behavior/sessions.py --wf dist/wf.py --out OUT   # optional: run.py builds the recall folders itself

$PY experiments/behavior/run.py --part analysis --wf dist/wf.py --skill skills/wf --out OUT --models haiku,sonnet --reps 3
$PY experiments/behavior/run.py --part recall   --wf dist/wf.py --skill skills/wf --out OUT --models haiku,sonnet --reps 3
$PY experiments/behavior/run.py --part audit    --wf dist/wf.py --skill skills/wf --out OUT --models haiku,sonnet --reps 3
$PY experiments/behavior/grade.py --out OUT --wf dist/wf.py
```

`audits.py --wf dist/wf.py --out OUT` builds the audit cases and runs their self-check on its own (exit 1 on a failed
check); run.py builds them when they are missing. Options for run.py: `--tasks` or `--cases` (analysis: t1,t2,t3;
recall: demo,t2,t3; audit: c0a,c0b,c1,c2,c3,c4,c5), `--arms a,b`, `--jobs 4`, `--budget 2.0` (`--max-budget-usd` per
run), `--timeout 1500` (seconds), `--wf-beside no|yes`, `--skill-line TEXT` (the sentence arm B's prompt adds;
`v1` gives the first experiment's sentence for the part). A finished run (`done.json`) is
skipped. An unfinished one is renamed aside and started again. Runs live in `OUT/<part>/<task>-<arm>-<model>-<rep>/`
(`work/`, `prompt.txt`, `transcript.jsonl`, `stderr.txt`, the answer snapshot, `done.json`). Claude Code refuses
writes under any `.claude` folder, so when OUT lies inside one, `work/` is a symlink to a folder in the system temp
dir. Choose an OUT outside `.claude` to keep everything in one place. `grade.py` writes `OUT/results.json` (no
absolute paths, no transcript text) and prints one row per task, arm and model, plus totals.

Each agent runs as `claude -p PROMPT --model M --output-format stream-json --verbose --setting-sources project
--strict-mcp-config --permission-mode acceptEdits --allowedTools "Bash Read Edit Write Glob Grep" [+ " Skill"]
--no-session-persistence --max-budget-usd N`. Its cwd is the work folder, and no variable starting with CLAUDE or
ANTHROPIC_ is in its environment.

## Files

- `tasks.py`: datasets, prompts, truths, the t1 combination table, and the self-check. `tasks/<t>/` holds the
  committed output. `truth.json` stays there and never goes into a work folder.
- `holdout.py`: the two held-out tasks and their truths (`--check` prints them and writes nothing).
- `sessions.py`: the recall folders, their questions, and their truths.
- `audits.py`: the audit cases in both forms, their truths, and the self-check.
- `run.py`, `grade.py`, `common.py` (number matching and ledger reading).

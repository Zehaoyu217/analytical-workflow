# Results of the behavior experiment

Headless Claude Code agents, one fresh agent per run, on Claude Haiku 5.5 (the small model below) and Claude Sonnet 5.5
(the mid-size one). Three rounds:

| Round | Date | Runs | What it measured | Files |
|---|---|---|---|---|
| 1 | 2026-12-07 | 182 | the skill as first shipped (a script of verbs), and one revision of its page | `full.*`, `rev1-skill-arm.*` |
| 2 | 2026-12-07 | 156 | the same skill after the cost was traced to its causes and they were removed | `r5.*`, `r5-held.*` |
| 3 | 2026-12-08 | 34 | a plain script recorded as it runs: with the skill, and with the hook alone | `r7.*`, `r7-held.*` |

The `.txt` files are the tables `grade.py` printed and the `.results.json` files the per-run grades. Transcripts and
work folders are not kept in the repository. "Tokens" is every token of every turn, cached ones included. A ratio
compares two arms of one batch. The same three tasks cost a free run of the small model 149k, 157k and 141k tokens in
the three rounds, so numbers of different rounds are not compared with each other.

## Where it stands (wf 0.3.0)

The owner's bar after round 1: with wf a task costs under 1.1 times the tokens it costs without, and less where it can.

| What was done | Model | Runs per arm | Free run | With wf | Tokens | Dollars | Right, free / wf |
|---|---|---|---|---|---|---|---|
| A short analysis, plain script, the skill (round 3) | small | 6 | 141k | 143k | 1.01x | 0.93x | 6 of 6 / 6 of 6 |
| | mid | 3 | 104k | 98k | 0.94x | 0.98x | 3 of 3 / 3 of 3 |
| The same, the hook alone, nothing said (round 3) | small | 6 / 3 | 141k | 157k | 1.11x | 1.01x | 6 of 6 / 3 of 3 |
| | mid | 1 | 119k | 94k | one run | | 1 of 1 / 1 of 1 |
| A held-out analysis, plain script, the skill (round 3) | small | 2 | 152k | 162k | 1.07x | 1.07x | 2 of 2 / 2 of 2 |
| An audit, the record of a plain script (round 3) | small | 4 | 153k | 134k | 0.88x | 0.98x | flaws found 1 of 3 / 3 of 3 |
| A short analysis, a script of verbs (round 2) | small | 15 | 157k | 116k | 0.74x | 0.88x | 15 of 15 / 15 of 15 |
| | mid | 15 | 101k | 89k | 0.88x | 1.05x | 15 of 15 / 15 of 15 |
| Two held-out analyses, a script of verbs (round 2) | small | 10 | 153k | 134k | 0.87x | 1.26x | 10 of 10 / **5 of 10** |
| | mid | 10 | 106k | 88k | 0.83x | 1.00x | 10 of 10 / 10 of 10 |
| An audit, the record of a script of verbs (round 2) | small | 14 | 155k | 127k | 0.83x | 0.87x | flaws found 6 of 10 / 10 of 10 |
| | mid | 14 | 120k | 126k | 1.06x | 1.11x | flaws found 6 of 10 / 10 of 10 |
| Five questions about a finished analysis (round 1) | small | 9 | 236k | 206k | 0.87x | | 45 of 45 / 45 of 45 |
| | mid | 9 | 170k | 124k | 0.73x | | 45 of 45 / 45 of 45 |

How to read it:

- **Round 3 is small on purpose.** The owner asked for fewer agent runs, so it has 34: 6, 3 or 2 runs a cell and one
  run for each audit case. A free run's tokens vary by about a tenth from run to run on one task (over 5 runs a
  task in round 2 the standard deviation was 12% or less for nine of ten pairs of task and model, and 21% for the
  tenth). A ratio of two means of 3 to 6 runs is good to about 0.1 either way. Round 3 shows that nothing is far above the bar; it does not rank the arms.
- **The hook row is the free run measured twice.** With the hook the agent is told nothing and no skill is loaded.
  The first request of a session held 21,897 tokens with the hook and 21,883 without (small model, same tasks), the
  hook's answer to Claude Code never enters the conversation, and the commands print what they print under plain
  python (below). So 1.11 from three runs is the spread of free runs, the same size as the difference between the
  free runs of round 2 and round 3.
- **Dollars** follow new text more than context read again, so a ratio in dollars can sit on the other side of 1
  from the ratio in tokens. The bar is stated in tokens; two dollar ratios are above 1.1, both in round 2.
- **The bold cell is a loss in correctness**, found on a task the skill was not tuned on. What caused it and what
  round 3 shows for it is under round 2 below.

## Round 1: what the skill cost

182 runs: 152, then 30 more for the revised skill page. Arm A works without wf. Arm B has the skill installed and is
told to use it.

### Part 1: doing an analysis (3 tasks with planted traps, 5 runs per task, arm and model: 30 runs per arm)

| | Traps caught | Answer correct | Reproduces | Tokens per run | Cost per run | Turns |
|---|---|---|---|---|---|---|
| Haiku, without wf | 45 of 45 | 15 of 15 | 15 of 15 | 149k | $0.007 | 6.1 |
| Haiku, with wf | 45 of 45 | 15 of 15 | 15 of 15 | 396k (2.65x) | $0.014 | 13.9 |
| Haiku, with wf, revised skill page | 45 of 45 | 15 of 15 | 15 of 15 | 240k (1.61x) | $0.010 | 10.5 |
| Sonnet, without wf | 45 of 45 | 15 of 15 | 15 of 15 | 97k | $0.086 | 4.1 |
| Sonnet, with wf | 45 of 45 | 15 of 15 | 15 of 15 | 180k (1.85x) | $0.138 | 7.2 |
| Sonnet, with wf, revised skill page | 45 of 45 | 15 of 15 | 15 of 15 | 155k (1.60x) | $0.121 | 6.7 |

The plan's rule (the skill arm catches at least as many traps, reproduces every time, and costs at most 1.25 times the
tokens) fails on cost for both models, before and after the revision. Both arms are at the ceiling on every measure of
correctness, so these tasks cannot show a gain in correctness, only the price.

Where the extra turns went, and what the revision changed: every skill-arm run read the API page after the skill page,
and Haiku had 0.9 failed runs of its script per analysis (a check function written for rows instead of the
summary view, a `seed` argument the step function was expected to take, a handle used as its value). The revised skill
page carries one whole script that shows those three things. After it, the API page was read in 0.3 of the analyses and there were 0.2
failed runs per analysis.

In the model-choice task the skill arm protected the test data in 3 of 5 runs (Haiku) and 5 of 5 (Sonnet), and wrote a
budget check in 0 of 5 and 2 of 5.

### Part 2: answering five questions about a finished analysis (3 analyses, 3 runs each: 9 runs per arm and model)

Arm A reads the script and its outputs. Arm B asks the ledger.

| | Fields right | Tokens per run | Cost per run |
|---|---|---|---|
| Haiku, reading files | 45 of 45 | 236k | $0.010 |
| Haiku, asking the ledger | 45 of 45 | 206k (0.87x) | $0.007 |
| Sonnet, reading files | 45 of 45 | 170k | $0.138 |
| Sonnet, asking the ledger | 45 of 45 | 124k (0.73x) | $0.081 |

The rule (at least as correct, on fewer tokens) passes for both models. Correctness is at the ceiling here too.

### Part 3: auditing a finished analysis (7 cases, 2 runs per case, arm and model: 14 runs per arm and model)

Arm A audits the plain final script. Arm B audits the wf script and its ledger. Both get the same report and data.

| Case | What a final script can show | Found, plain script | Found, wf record |
|---|---|---|---|
| Two clean controls | | 0 false alarms in 8 | 0 false alarms in 8 |
| A stale number in the report | everything | 4 of 4 | 4 of 4 |
| A join that inflates the total | everything | 4 of 4 | 4 of 4 |
| A number that does not reproduce | everything | 4 of 4 | 4 of 4 |
| The holdout scored twice, the better result reported | nothing: the second use is not in the final script | 0 of 4 | 4 of 4 |
| A specification changed after seeing the estimate | nothing: only the final choice is in the script | 0 of 4 | 4 of 4 |

Tokens per audit: Haiku 161k against 297k (1.84x), Sonnet 117k against 185k (1.57x).

Read this table with two limits in mind. The two history cases are won by construction: the plain form has no history
at all, and an author who commits every step to version control would leave one. And the three cases a final script can
show are found equally well without wf.

## Round 2: where the 1.6 times went

**The accounting.** An agent pays for its whole context on every turn. Claude Code's own prompt and tools are about
21,000 tokens, so a turn costs 21,000 to 35,000 tokens whatever it does, and tokens follow turns. The skill arm of
round 1 did not read much more text than the free run. It took more turns:

| Per analysis | Turns | Bash | Write | Edit | Skill | `wf exec` | `wf submit` |
|---|---|---|---|---|---|---|---|
| Small model, free run | 6.1 | 4.0 | 1.0 | 0.1 | | | |
| with the skill, first page | 13.9 | 7.0 | 1.1 | 2.7 | 1.0 | 2.9 | 1.1 |
| with the skill, revised page | 10.5 | 5.1 | 1.0 | 1.5 | 1.0 | 1.9 | 1.1 |
| Mid-size model, free run | 4.1 | 3.1 | | | | | |
| with the skill, first page | 7.2 | 4.2 | | | 1.0 | 2.0 | 1.5 |
| with the skill, revised page | 6.7 | 3.7 | | | 1.0 | 1.7 | 1.3 |

Read from the 90 transcripts of the skill arm, the added turns were these:

- loading the skill, and with the first page a second turn for the API page;
- the same first look at the data a free run takes, after the skill had loaded;
- a run of the script that failed and an edit after it (0.9 an analysis on the small model with the first page);
- one command to run, another for the cold check, another for `submit`;
- printing the answer file to see it: a whole turn in 6 of 15 runs of the small model;
- a warning on every number typed into a claim: it fired on 30 claim versions in 60 sessions, each time on a label
  such as a year, and cost one to three turns each time;
- a plain value refused in a claim, typed into the template two turns later.

**What changed** (wf 0.3.0; `contracts/README.md` section 19 has each change with its scenario). The skill page runs
`wf brief` as it loads and prints a first look at the folder (each file's columns, keys that repeat, what a join
would return) with only the part of its guide that folder calls for. A run ends with the verdict `submit` would give
and names each file it wrote, with a small file's content. The run and its cold check are one command. A typed number
warns only when it repeats a value the claim cites. A claim takes plain values. A step function may take its own
`seed`. An error says what to write instead.

**The result** (`r5.txt`, 60 analysis runs and 56 audits in one batch):

| Per analysis | Turns | Bash | Write | Edit | Skill | Tokens |
|---|---|---|---|---|---|---|
| Small model, free run | 6.3 | 4.3 | 1.0 | | | 157k |
| with the skill | 5.9 | 1.7 | 1.0 | 0.2 | 1.0 | 116k (0.74x) |
| Mid-size model, free run | 4.2 | 3.2 | | | | 101k |
| with the skill | 4.6 | 1.5 | 0.1 | | 1.0 | 89k (0.88x) |

Every run of both arms caught every trap, gave the right answer and reproduced. The audits: 10 of 10 planted flaws
found with the record against 6 of 10 without, no false alarm on a clean case in either arm, at 0.83 times (small) and
1.06 times (mid) the tokens.

**And what it broke** (`r5-held.txt`). Two tasks were written after the tuning and never used for it. On one of them,
weekly active users from an event log in which 2.5% of the rows carry the user id in lower case, the small model was
right in 0 of 5 runs with the skill and 5 of 5 without. The first look that the skill printed had replaced the agent's
own, and a column-by-column summary does not show two spellings of one id. The mid-size model was right 5 of 5 either
way, and both models were right on the other task. Two changes followed: the brief now shows what a free run's first
look shows and no longer stands in for it, and the guide says to look at the rows where the question turns on something the brief does
not show. The verbs form has not been measured again since. The plain form was, in round 3: 2 of 2 right on that task.

## Round 3: a plain script, recorded as it runs

The next question was what the skill still asked of an author. A script of verbs is written for wf: 8 to 20 calls to
wf in each script of round 2 (11 at the median for the small model, 16 for the mid-size one), every computation
wrapped in a function, a guide of 4,800 characters in the context, and Python that other tools and skills do not
expect. wf 0.3.0 records a normal script from outside instead (`contracts/README.md` section 20), at three levels:

| Arm | The agent is given | What it does differently from a free run |
|---|---|---|
| a | nothing | |
| c | the skill; its guide for a new analysis is 1,900 characters | runs `wf exec analysis.py` where it would run `python analysis.py` |
| d | nothing: `wf hook --install` was run in the project beforehand | nothing; its `python analysis.py` is turned into `wf run analysis.py` before it runs |

`r7.txt`, three tasks:

| Per analysis | Runs | Right, traps caught, reproduces | Tokens | Dollars | Turns | Left a record |
|---|---|---|---|---|---|---|
| Small model, free run | 6 | all | 141k | $0.007 | 6.0 | |
| the skill, a plain script | 6 | all | 143k (1.01x) | $0.006 (0.93x) | 7.2 | 6 of 6 |
| the hook alone | 3 | all | 157k (1.11x) | $0.007 (1.01x) | 6.0 | 2 of 3 |
| Mid-size model, free run | 3 | all | 104k | $0.104 | 4.3 | |
| the skill, a plain script | 3 | all | 98k (0.94x) | $0.102 (0.98x) | 5.0 | 3 of 3 |
| the hook alone (one task) | 1 | all | 94k, against 119k for the free run of that task | $0.130 against $0.138 | 4.0 | 0 of 1 |

Every record held two runs of the script, the second a comparison of every value with the first, and `wf verify`
passed on each. On the held-out task of round 2 the small model was right 2 of 2 with the skill and 2 of 2 without, at
1.07 times the tokens (`r7-held.txt`).

**The hook sessions that left no record.** Two of the four hook sessions recorded nothing. Their agents had written
the script and run it in one command (`cat > analysis.py <<'E' ... E` and `python3 analysis.py` after it;
`cp draft.py analysis.py && python3 analysis.py`), so the file was not there when the hook was asked. The hook now
takes a script that the command names before it runs it, and `wf run` judges it when it runs. So that this is safe,
`wf run` is python for everything that is not a plain script. Three checks of the change, none with a new agent run:

- `probes/typed.py` follows recorded sessions through the hook's rewrite without running anything. Of the 65 sessions
  of rounds 2 and 3 that had no skill, the hook as first built would have recorded 77 of their 121 runs of a script,
  in 41 sessions. As it is now: 121 of 121, in all 65. Three of those sessions ran their script only from another
  folder (`cd /tmp && python3 /work/analysis.py`), which needed a rule of its own (`run --own`).
- `probes/replay.py` runs a recorded session's own commands again in a fresh folder, as typed and through the hook.
  All four hook sessions now leave a record. Of their 15 commands, 14 gave the same exit status, stdout and stderr
  both ways; the one that differed was not a command the hook touched (it prints a Python set, whose order changes
  from process to process).
- Not recorded, by design: code given to `python -c` (95 times in those sessions) or on standard input (42 times).
  It is the looking around, not the analysis.

**The audit** (4 of the 7 cases, small model, one run a case). Arm a audits the plain final script. Arm c audits the
same plain script with the record of its runs, which nobody wrote anything for.

| Case | Plain script | With the record | Tokens |
|---|---|---|---|
| A clean control | no false alarm | no false alarm | 152k / 169k |
| The holdout scored twice, the better result reported | not found | found | 149k / 102k |
| A specification changed after seeing the estimate | not found, and the verdict wrong | found | 157k / 130k |
| A number that does not reproduce | found | found | 154k / 136k |

Mean tokens 0.88 times, dollars 0.98 times. On the last case the auditor with the record also reported that the
interval in the report is not the recorded one. That follows from the planted flaw; the grader's exact rule counts it
as a false alarm on a flawed case. The two history cases are won by construction here as in round 1.

## Round 4: the script's own words (0.3.1)

One question: does the docstring rule of 0.3.1 cost tokens? Small model, analysis tasks t1 to t3, two runs a task, all on
one day. Arm a is a free run; arm c is the skill with a plain script.

| arm | skill | runs | tokens a run | turns | correct | functions with a docstring |
| --- | --- | --- | --- | --- | --- | --- |
| a, first batch | none | 6 | 145k | 6.2 | 6/6 | 6 of 25 |
| a, second batch | none | 6 | 157k | 6.3 | 6/6 | 8 of 27 |
| c | 0.3.0, no rule | 6 | 161k | 7.8 | 6/6 | 4 of 21 |
| c, first wording of the rule (408 characters) | 0.3.1 | 6 | 155k | 7.7 | 6/6 | 30 of 31 |
| c, final wording (307 characters) | 0.3.1 | 6 | 165k | 7.8 | 6/6 | 20 of 22 |

- Twelve runs of 0.3.1 against twelve free runs: 160k against 151k, 1.06 times. The 0.3.0 skill on the same day: 161k.
  The rule adds nothing that this batch can see.
- The rule is followed: 50 of 53 functions carry a docstring with it, 18 of 73 without it.
- Every run with the skill left a record, and the audit rerun (`wf verify`) passed for all 18.
- A batch of six is noisy: one arm moved by 10k between two batches of the same setup. The 1.01 of round 3 came from a
  larger batch on another day and is not contradicted by this one.

## What was checked without agents

All in `experiments/behavior/probes/`, each a script that prints what it found:

- `plain.py`: 44 small scripts (language features, exit paths, helper modules, subprocesses, thread and process
  pools, pickle, cloudpickle, dill, joblib, pandas, numpy, scikit-learn, matplotlib, duckdb, polars, SQLite, gzip,
  Excel, tqdm) run under `python` and under `wf run`, compared on
  stdout, stderr, exit status and files. 37 are identical and 1 was skipped (a package not installed). Three differ
  because a script can notice it is recorded: one lists its globals and sees four names starting with `__wf`, one
  lists hidden entries and sees `.wf/`, one recurses to the limit and has 11 frames less. Three differ because they
  write a file that holds the time of writing (an SVG, a stamped report, and a gzip and an Excel file when the two
  runs fall in different seconds), which no two runs of plain python give alike either. Of those only the stamped
  report raises the alarm, once: a gzip is compared by its payload and an Excel file by its members.
- The 50 scripts that free-run agents wrote in round 2, run under `python` and under `wf run`: the same output and
  the same files.
- `conflicts.py`: 25 things a script of verbs meets (a helper module that is edited, an input changed in place, a
  fitted model as a result, a result that cannot be pickled, the script's own randomness, multiprocessing, a
  `__main__` guard, matplotlib, a subprocess, polars, pytest importing the script, two scripts in one folder).
- `gaps.py` and `handed.py`: three gaps a review raised for the passive mode. Each was reproduced before it was
  fixed: an edit to a helper module kept outside the script's folder looked like a run that does not reproduce; a
  tool run from another folder left its record in the tool's folder; a file read by native code (pyarrow, polars,
  duckdb) was not an input.

## What this says

- The bar is met where it was measured. With the skill and a plain script a short analysis cost 1.01 and 0.94 times
  the tokens of a free run, a held-out one 1.07 times, an audit 0.88 times, with the same right answers. The samples
  are small.
- The hook costs an agent nothing it can see: no skill, no instruction, the same context, the same output. It
  records every script run of the 65 free-run sessions when they are followed through it.
- What the record buys is on the reader's side: an auditor found the two flaws that only history shows, for fewer
  tokens than reading the script alone, and questions about a finished analysis cost 13% to 27% fewer tokens.
- The verbs are for what observation cannot do: a check that blocks a report, a counted budget on held-out data, a
  sentence filled in from results. They cost 0.74 and 0.88 times a free run in round 2, and they lost correctness on
  one held-out task for the small model; that form has not been measured since its fix.

Not measured: the mid-size model on audits and held-out tasks in round 3; the verbs form after round 2; the six
held-out tasks h3 to h8, which were written blind for this and are still unread and unrun; and an analysis long enough
to lose its thread (several sessions, or a context summarized part way), where the record should matter most. Every
measure of correctness but one sat at the ceiling, so these tasks still say more about price than about quality.

What observation does not see is listed in `contracts/README.md`, section 20: a value inside a loop is not a result of
its own, a file whose path only a package or a helper holds is not an input, a notebook or `python -m` is not
recorded, and one-off code on the command line is not a script.

# Results of the behavior experiment

Run on 2026-12-07 with Claude Haiku 5.5 and Claude Sonnet 5.5, headless, one fresh agent per run: 152 runs, then 30 more
for the revised skill page. The tables printed by `grade.py` are in `full.txt` and `rev1-skill-arm.txt`; the per-run
grades are in the two `.results.json` files. Transcripts and work folders are not kept in the repository.

Arm A works without wf. Arm B has the skill installed and is told to use it. "Tokens" is every token of every turn,
cached ones included, so it follows the number of turns closely.

## Part 1: doing an analysis (3 tasks with planted traps, 5 runs per task, arm and model: 30 runs per arm)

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
failed runs per analysis. What remains is fixed: loading the skill, running the script, and reading its report, about three turns
on a task that takes four to six without wf.

In the model-choice task the skill arm protected the test data in 3 of 5 runs (Haiku) and 5 of 5 (Sonnet), and wrote a
budget check in 0 of 5 and 2 of 5. The skill page's holdout row now names the check.

## Part 2: answering five questions about a finished analysis (3 analyses, 3 runs each: 9 runs per arm and model)

Arm A reads the script and its outputs. Arm B asks the ledger.

| | Fields right | Tokens per run | Cost per run |
|---|---|---|---|
| Haiku, reading files | 45 of 45 | 236k | $0.010 |
| Haiku, asking the ledger | 45 of 45 | 206k (0.87x) | $0.007 |
| Sonnet, reading files | 45 of 45 | 170k | $0.138 |
| Sonnet, asking the ledger | 45 of 45 | 124k (0.73x) | $0.081 |

The rule (at least as correct, on fewer tokens) passes for both models. Correctness is at the ceiling here too.

## Part 3: auditing a finished analysis (7 cases, 2 runs per case, arm and model: 14 runs per arm and model)

Arm A audits the plain final script. Arm B audits the wf script and its ledger. Both get the same report and data.

| Case | What a final script can show | Found, plain script | Found, wf record |
|---|---|---|---|
| Two clean controls | | 0 false alarms in 8 | 0 false alarms in 8 |
| A stale number in the report | everything | 4 of 4 | 4 of 4 |
| A join that inflates the total | everything | 4 of 4 | 4 of 4 |
| A number that does not reproduce | everything | 4 of 4 | 4 of 4 |
| The holdout scored twice, the better result reported | nothing: the second use is not in the final script | 0 of 4 | 4 of 4 |
| A specification changed after seeing the estimate | nothing: only the final choice is in the script | 0 of 4 | 4 of 4 |

Tokens per audit: Haiku 161k against 297k (1.84x), Sonnet 117k against 185k (1.57x). The printed rule asks for no more
tokens, so it prints "no"; read the rows instead of the total.

Read this table with two limits in mind. The two history cases are won by construction: the plain form has no history
at all, and an author who commits every step to version control would leave one. And the three cases a final script can
show are found equally well without wf.

## What this says

- On a short analysis done in one sitting, a current model catches the planted traps without wf. wf costs 1.6 times the
  tokens there and buys the record, not a better answer.
- The record is cheaper to question than the files are to read, and it shows an auditor two kinds of flaw that a final
  script cannot: a holdout used more than once, and a choice made after the result was seen.
- So the skill's description now says when to reach for it (an analysis that will be handed over, reviewed, revisited or
  reported from, or that holds data back) and that a quick one-off number does not need it.
- Not measured: an analysis long enough to lose its thread (many sessions, or a context that is summarized part way),
  which is where the fixed cost would be small and the record would matter most. Every measure of correctness sat at the
  ceiling, so harder tasks are needed before a claim about correctness in either direction.
- Hooks (plan section 6) are not built: nothing in these runs needed enforcing.

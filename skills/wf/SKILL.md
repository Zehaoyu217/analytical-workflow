---
name: wf
description: Record a data analysis as it runs, with no change to how it is written: a normal Python script is run through wf, and every result, constant, input file and written file is kept with where it came from, so a later reader can question, audit and rerun it without its author. Use when an analysis will be handed over, reviewed, revisited in a later session or reported from, when it holds data back for a confirmatory result, or to read or audit an analysis that was run with wf.
allowed-tools: Bash(python3 * brief --guide)
---
# wf: recorded analysis

`wf.py` in this skill's folder is the whole tool: one file, standard library only. Run it from where it is; do not copy it.

```bash
W="${CLAUDE_SKILL_DIR}/wf.py"   # the wf.py beside this page
```

## This folder, and how to work in it

!`python3 "${CLAUDE_SKILL_DIR}/wf.py" brief --guide || true`

If no brief shows above, run `python3 "$W" brief --guide` first: it prints what this folder holds and the guide that fits, [guide/write.md](guide/write.md) or [guide/read.md](guide/read.md). [guide/verbs.md](guide/verbs.md) is only for an analysis that needs blocking checks, a held-out budget or sentences filled in from results.

To show the analysis to people as diagrams or a one-page answer, run `python3 "$W" archify analysis.py` and finish its drafts with archify ([workflow](reference/workflow.md)).

Reference, for an error the guide does not explain: [api](reference/api.md) (verbs and commands), [checks](reference/checks.md), [queries](reference/queries.md), [workflow](reference/workflow.md) (plan-first, the monitor page, a notebook without wf, sign-off), [troubleshooting](reference/troubleshooting.md).

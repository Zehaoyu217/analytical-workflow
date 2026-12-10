## Write an analysis

Write it as you would without wf: a normal Python script, here `analysis.py`, that reads the data, computes, prints what you want to see and writes its output files. Nothing in it is written for wf. Run it through wf instead of python, and it is recorded as it runs:

```bash
python3 "$W" exec analysis.py && python3 "$W" exec analysis.py --cold
```

The first command is `python3 analysis.py` with a line or two added at the end: what was recorded, and each file the script wrote (a small one with its content, so there is no need to print it). The second runs it again without its output and compares every value with the first: `N of N results reproduced` is the proof that a rerun gives the same numbers. A line that starts with `!` names a written value that came out differently: fix the cause and run the pair again.

The brief above is a first look at the data. Where it shows something irregular, or the question turns on something it does not show, look at the rows yourself before you write.

What is recorded, with no call in the script: every value the script binds on its way (at the top level, and in the functions the top level calls) with the values it was computed from, every file it reads and writes, every constant, and every `assert` as a check that held. A comment on a constant is kept as the reason for it. Never write to `.wf/`.

The script's own words are kept too, and a reader sees them beside each value: the docstring at the top (the question), each function's docstring (what it gives back and why), a comment above an assignment. One plain sentence each, for a colleague who has not seen the code. Rewording one changes no result.
<!-- wf: with held-out-data -->

Held-out data (the brief marks it): make the choice first, then read the held-out file for the one final number. The record shows what every value was computed from, so a reader sees whether the choice used it.
<!-- wf: end -->

Only for a check that must block a report, a counted budget on held-out data, or a sentence whose numbers are filled in from results, wf has verbs to call: `guide/verbs.md` in this skill's folder. A normal analysis needs none of them.

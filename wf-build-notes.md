# wf build notes: what the build learned and corrected

The build followed `wf-build-plan-v0.1.md`, kept as written. This file records where building it showed that plan was wrong, silent or unsafe, what was decided instead, and what is still open. Each decision is also written, normatively, in `contracts/README.md`.

Everything here is folded back into `wf-build-plan.md` (v0.2), so the plan can be reused for a future build on its own: same section numbers as v0.1, the contracts inlined, the schemas in Appendix B, the new gaps (24 to 46) and scenarios (S44 to S59), an attack list per invariant for the verifiers, and an updated kickoff prompt. After the architecture review (section 3c), Appendix A carries the built tool and its demo instead of the POC, generated from the build and tested to equal it, so `split.py` regenerates a working `wf.py` from the plan alone; the POC stays in `wf-build-plan-v0.1.md` and `poc/`.

Status words: **fixed** (built and tested), **decided** (a rule the plan left open, now in the contracts), **kept** (a known limit, documented, not fixed), **open** (needs the owner's call).

## 1. How the build ran

| Plan | What happened |
|---|---|
| 9, 14: phase 0 by the lead | The POC was regenerated from appendix A and run: 21 of 21 scenarios (S1-S17, Q1-Q4) passed on the POC and again on the package split from it, so the split was faithful before anything changed. |
| 9: phases 1+2, then 3+4, then 5, a verifier after each | Followed, with two deviations. (1) The phase 1+2 verifier broke invariants that no scenario reached, so a hardening round (A2) was added before phases 3+4 were verified. (2) Packaging (phase 5) ran in parallel with A2: it only concatenates modules by the packaging rules, and the single file is rebuilt from the final tree. |
| 10: one CLI | Each owner adds commands in its own module through a small registry (`base.command`), so parallel packages never edit one shared argument parser. |
| 10: verification after phases 3 and 4 | A second verifier broke the kernel again, mostly from inside the script's own process; a second hardening round (A3 kernel, D2 queries and page) closed every finding (section 3b). |
| (not in the plan): an architecture review | Before shipping, a senior reviewer read the contracts and the round-2 diffs against the plan's goals (section 3c). Its calls were binding: a threat-model line, four mechanisms removed, the page assembling what Python computes. Two packages (P1 kernel, P2 page) did the pruning in parallel. |
| 9: phase 6 | Not the behavior experiment, but a smoke run: three fresh agents with only the skill (section 3d). |
| 0: `check_skills.py`, the R9 body cap | Neither is in this repository. `tools/check_skills.py` is a local stand-in with stated rules (frontmatter, name, description length, body length, links, no home paths or emails). Run the library's own checker before shipping to that library. |

## 2. Corrections to the contracts (plan section 4)

| Plan | Finding | Decision | Status |
|---|---|---|---|
| 4.3 cell `sha` | The POC writes 10 hex characters; a schema written from the plan rejected the POC's own ledger. | Readers accept 10 to 64 hex; the build writes 32 everywhere (contracts 4). | fixed |
| 4.4 keys and hashes | Mixed lengths (10, 12, 16) across the POC. | 32 hex for every key and hash the build writes; POC ledgers stay readable. Consequence: the first run of the build kernel on a POC ledger recomputes every step once, old nodes become dead ends, and reviews bound to old keys no longer count. | fixed |
| 4.6, gap 1: "current" | The POC heuristic showed old versions as current after a failed run. | Membership slots: (step, name, occurrence), (decision, name), (count, group), (ref, name, occurrence), (check, name), (claim, name). A run that ends ok empties the slots it did not touch; a failed or unfinished run keeps them. Every node carries `alive` intervals, and alive at k equals current in derive of the prefix up to k. Checked with 0 mismatches on the demo (303 events), a failed-run ledger, and by the verifier over 38 positions including a killed run, in Python and in the browser (contracts 5). | fixed |
| 4.6 first appearance | A step that failed and later succeeded under the same key moved its `first_seq` to the success, while its `alive` interval began at the failure, so the page's replay disagreed with derive. Found while building replay. | `first_seq` and `first_run` are those of the first event with the key, whatever its status (contracts 5). | fixed |
| 4.4, gap 16: default seed | The seed now comes from the step name, input keys and literal parameters. Three consequences the plan did not state: notebooks must carry the recorded seed (the old `seed_for(name, occurrence)` no longer matches); identical calls in a loop now collapse into one result; a what-if notebook reuses recorded seeds while `wf exec --set` derives new ones, so steps with unseeded randomness downstream of an override can differ. | Notebooks carry each step's recorded seed. Identical repeated calls print a warning to pass `seed=` for replicates. The what-if difference is documented in the skill. | fixed, documented |
| 4.10 notebook layout | Too loose for S36, which requires the page's notebook to equal the CLI's. | Contracts 10 fixes the markdown lines, the UTC time of the last run's start, the slice rule, splitting source on `\n` only, the payload, and equality as joined sources with the payload compared as JSON. | decided |
| 4.10, S35 | "Refuse when inclusion cannot be decided" has no workable test of "cannot be decided". | Never refuse: include every warned cell that runs before the last included cell, with what it depends on. | decided |
| 4.10 overrides | Python's `json.dumps` and JavaScript's `JSON.stringify` disagree on numbers (`1.0` vs `1`, `1e-07` vs `1e-7`), so the two notebooks differed and the value arrived as float in one and int in the other. | The CLI formats override numbers as JavaScript does, and an integral override takes the numeric type of the script's own value, in the kernel and the notebook alike (`override_like` in the WF-CORE block). | fixed |
| 4.9, 4.11 patches (`wf apply`) | The plan's rule, "every name the patch reads is bound by the script", lets a patch run anything the script imports. | A whitelist grammar for check calls and their predicates (contracts 11). | fixed, section 3 |
| 4.12 `why` | Following only a claim's main result missed a failing check behind another cited result (S39). | `why` covers decisions and checks behind every result the claim cites. | fixed |
| 4.12 graph | Review edges pointed at ids that were not nodes. | Six node kinds with id forms: result and ref, decision and count (`<key>`), claim (`claim:<name>`), check (`check:<name>`), review (`review:<seq>`). Every edge endpoint resolves (S43). | fixed |
| 4.12 rule 1, one screen | On the 24,000-event fixture the POC printed 59 lines for `trace c49_00` and 41 for `find --status dead`. | Every default answer fits 30 lines, says how many more match and how to narrow; a hard guard sits behind every text answer. | fixed |
| 4.12 exit codes | The POC exited 0 on a miss. | A query that finds nothing, or an address that does not resolve, exits 1 ("could not do what was asked"). | decided |
| 4.12, gap 22 shared lessons | Lesson identity was not defined. | Ledger path + type + title + ids; changed wording appends a new line. | decided |
| Gap 18 large integers | Digests were fixed; decision values were not, so the page showed `2**60+5` as 1152921504606847000. | Decision values and run overrides follow the same integer-to-string rule in the island; the ledger keeps the numbers. | fixed |
| Gap 12 script-safe embedding | Escaping `</` was not enough for every string. | The island is embedded with every `<` written as `<`. | fixed |

## 3. What adversarial verification found after phases 1 and 2

All 48 scenarios passed at this point. A verifier who had not seen the build then tried to break each invariant directly. All of these were fixed in a hardening round before phases 3 to 5 were verified; each rule has an end-to-end test in `tests/test_hardening.py` that replays the attack.

| Invariant | Attack that worked | Rule now |
|---|---|---|
| I11, plan 4.9 | `wf apply` appended arbitrary code four ways: a newline in a cell title, a lambda default named `__import__`, `lambda d: os.system(...)` when the script imports `os`, and attribute chains to `__globals__`. | Titles are one line. Every statement is a check call; its arguments are references to script variables, literals, or one predicate lambda that may use only its own parameters, safe builtins and a short list of methods, with no names from the script and no underscore attributes. |
| I7 | Three blocking checks with one name in a loop: the failing one was hidden by the last, and `submit` exited 0. | The second and later uses of a check or claim name in a run are recorded as `name#2`, `name#3`. |
| I7, I1 | `check("c", [], ...)` or `check(3, ...)` wrote an event that made every later command crash, for good. A check that could not be evaluated stopped the run. | Names are text. A check on nothing, or one whose predicate raises, is recorded as failed with the reason, and the run continues. Derive tolerates any such event already written. |
| I3 | A `Handle` built by the script, a `Handle` subclass, or an in-place edit of a handle's digest put numbers in a claim that no result produced. | Steps, checks and claims accept only handles the kernel issued; a claim is filled from the digest recorded in the ledger. A literal number in a claim's template gets a warning. |
| I6 | Mutating a dict after `decide` changed what the step used but not what the ledger recorded. | `decide` keeps and passes a copy normalised through JSON. |
| I4, gap 3 | Ten fingerprint holes: default arguments, closures, `functools.partial`, bound-method state, global arrays, sets and DataFrames, helpers reached through a dict, modules outside the script's folder, paths held in constants. A set literal parameter got a new key every run. | Defaults, closures, partials, bound-method state and global data values enter the fingerprint; sets hash in sorted order; a module outside the folder and the standard library gets a warning. Paths held in constants stay a documented limit. |
| Plan 4.6 budgets | A step that read protected data through a global recorded no input and spent no budget. | Handles reachable from a step function's globals or closure become recorded inputs, with a warning. |
| I2 | Hand-appended ledger lines, or a script calling the ledger writer, made `submit` pass: it trusted recorded outcomes. | `submit` recomputes the ledger-derived checks (budget, review, order, lineage) and refuses on disagreement; a ledger whose `seq` does not increase is reported; a review written during a run is ignored and reported. |
| I11 | Replay to a position and the event list had no CLI. | `wf status --at K` and `wf log`. |
| I4, packaging | With `wf.py` installed beside the script, a step that used a name from wf hashed the whole tool into its key, so upgrading wf recomputed everything. | wf's own files are never local modules. Library functions are fingerprinted by source; only script and local functions contribute globals and defaults. |
| gap 17 | A look cell whose only effect is `globals()[...] = ...` was skipped once cached, and the next cell hit a NameError. | A look cell with name-analysis warnings is never skipped. |
| usability | An unknown `--set` name was ignored silently; a damaged middle ledger line printed a traceback from every command; numpy warnings flooded the report; identical repeated calls collapsed without a word; two scripts in one folder mixed their runs; a failing step showed only its exception. | A warning line for each; one line and exit 1 for a damaged ledger; `N warnings, first: ...` per step; the failing line named on screen and in the ledger. |
| I3 | The new hand-typed-number warning fired on "95% CI". | Confidence, credible, prediction and interval levels are exempt. |

Kept as documented limits (not fixed):

- **Holdout budget through a copy.** Plan 4.6 counts only direct consumers of protected data, so `h2 = step(copy, hold)` followed by three fits on `h2` spends one use. Counting every descendant would also charge a legitimate prep, fit and score chain. This needs a design decision: see section 5.
- **In-process code can still write the ledger.** The script runs in the same process as the runner. `wf` keeps an honest record of an honest process and detects the tampering above, but it is not a security boundary.
- **Content hashes follow JSON.** `{1: "x"}` hashes like `{"1": "x"}`, and a list like a tuple.
- **`var` is empty for computed subscript keys** such as `res[name + str(k)] = step(...)`.
- **Pickled results are trusted code** (gap 13). Never open a ledger or cache you did not make.
- **Protected data's digest shows head rows** in the monitor and through `.d`, which is not counted as a peek.
- **`submit` recomputes the ledger-derived checks only.** Contract (predicate) checks are trusted as recorded, and a ledger forged consistently from end to end still passes; a hash chain is left open.
- **Ledgers written before the hardening need one rerun** before `submit` passes: their lineage checks carry no arguments to recompute.
- **A review the script writes in a run killed before `run_end`** is caught by other commands only if it carries a `cell` field.

## 3b. The second verification and round 2, by actor

The second verifier ran after phases 3 and 4. Its findings, and what the architecture review then did with each, by the actor that can reach it: an **honest** mistake, a **careless** shortcut, a **hostile input** reaching an honest agent, or **intent** from inside the process (outside the line the review drew; see section 3c).

| Finding | Actor | Round 2 rule | After the review |
|---|---|---|---|
| A blocking check recorded through a helper in a look cell stopped blocking on an unchanged rerun: the cell was skipped from cache | honest | Look cells that recorded anything are never skipped; slots of skipped cells kept | The look-cell rule kept; slot keeping removed (the look-cell rule alone covers it) |
| A verb called inside a step function is never recorded again once the step is reused | honest | A verb inside a step raises, naming the verb and the step | Kept |
| "Equal within tolerance" called a result reproduced when it differed beyond what its digest shows | honest | Digest sketches of every number | Replaced: four verdicts; a summary match is not a reproduction (owner's decision) |
| Export after cells were removed from the script built a notebook from code no longer there; export ignored the recorded run's overrides | honest | Export refuses until a rerun; the recorded overrides are the notebook's baseline | Kept; the page takes the same text from the island |
| `wf apply`'s whitelist grammar was bypassed again (attribute reads) | hostile input | No attribute reads in a predicate; node and depth limits | Replaced: patches are data, nine forms (gap 47) |
| Data strings with control characters reached the terminal raw in query answers | hostile input | One print path, `base.tty`, everywhere (D2) | Kept |
| Hand-edited ledgers: cut lines, a second `run_start`, events after `run_end`, a forged `blocked` list | intent | Integrity checks in `derive`; `submit` refuses | Kept as best-effort tamper detection, frozen |
| Claim format specs that print more digits than the result has; a digester registered for a built-in type | intent | A format-spec whitelist; a refusal of built-in types | The whitelist kept, frozen; the refusal removed (it narrowed I8) |

Round 2's kernel half added 1,742 lines; about half of them defended against intent. That is what the review stopped.

## 3c. The architecture review

A senior reviewer, who had not built anything, read the plan's goals, the contracts and the round-2 diffs, and judged the direction. Verdict: keep the design (append-only ledger, derived views, four verbs, one stdlib file); the hardening loop had drifted into defending wf against the process it runs in, which cannot converge and which the README already disclaimed. Its calls, all applied:

- **A threat-model line and a stop rule** (contracts section 17, plan section 2): inside, honest mistakes, careless shortcuts and hostile inputs reaching an honest agent; outside, intent from inside the process or by editing `.wf/`. A finding is fixed only when an inside actor reaches a silent wrong answer, a gate bypass or a bricked folder.
- **Removed**: the patch grammar (now data forms), digest sketches (now four verdicts), slot keeping for skipped cells, the refusal of digesters for built-in types.
- **Added**: a catch-all in `cli.main` (one line, the traceback saved under `.wf/`); the island carries the notebook text Python computes, and the page assembles it (S36 now covers `--set`, `from wf import *` and a local module).
- **The owner decided**: Appendix A carries the built tool; the four verdicts; I2 reworded to the honest-process assumption.

Size: the single file went from 7,170 lines to 6,815 after the prescribed removals; the reviewer had estimated 6,285, so the estimate was about 530 lines too low, and nothing was cut beyond what it named. With the follow-ups below it is 6,877.

Follow-ups the lead found while merging (fixed): `wf apply` escaped non-ASCII text while the page's preview did not, so a preview could differ from the line written; a summary match showed as DIFFERS in `wf log` and the page; a five-row table whose index alone changed passed as equal within tolerance, because the digest's head rows do not show the index; after a cold run the page's pill was green even when results differed (gap 52).

## 3d. Phase 6: a smoke run with fresh agents

The plan's phase 6 is a behavior experiment. It was run after shipping (3g). Before shipping, three fresh agents got only the skill:

| Agent | Task | Outcome |
|---|---|---|
| Sonnet | Revenue by region from orders and customers; `customers.csv` lists 6 of 40 customers under two regions, so a plain join double-counts their orders | Found the duplicated keys by profiling, kept those orders out of the regional split as "unassigned" (15% of revenue), total 38,001.01 (correct), `submit` exit 0. About 15 tool calls, two failed runs on the claim-path syntax. |
| Haiku | The same | The same answer, with the choice recorded as a `decide`. About 11 tool calls, no failed runs. |
| Haiku | Recover a finished 11-run analysis cold, using only wf's commands (no script, no `.wf/`, no page) | Stated the question, the confirmatory result (-4.9%, p = 0.056, not significant), the fan-out fix, the outlier revision and the open flags. Most useful: `lessons`, `why`, `show`, `find`. |

What they tripped on, fixed (gap 53): claim paths with brackets (`{r.by_region[North]}`) gave a bare KeyError, so the error now names dotted paths and the API page says so; `find --kind decide` and an unknown `--group` answered "no match", so `find` now names the values it takes and accepts the ledger's event names; `find --text` did not read step warnings. Kept: `wf log --from A --to B` shows the last 29 events of a long window unless `--limit` is raised (it says so); neither analyst used `check_rows`, because both deduplicated before joining (the skill's table now names it for joins).

## 3e. The final verification

One fresh verifier, briefed with the threat-model line and the stop rule, worked for about 15 minutes on the pruned build. It found five defects inside the line; all five were fixed, each with an end-to-end test that failed before its fix (`tests/test_hardening.py`, class `FinalVerification`). The fixes added 110 lines to the single file (6,987). A downstream step that differs only because its input did is told so, instead of being told to seed itself.

| # | Finding | Actor | Class | Rule now |
|---|---|---|---|---|
| F1 | The holdout budget and the confirmatory tag reset whenever anything upstream of the protected step changed: uses were counted per key, and an upstream edit gives the holdout a new key. Look, tune the cleaning, look again: every look was "1 of 1 uses" and confirmatory | careless | gate bypass | Uses are counted over the protected step's slot (every key that has filled it, dead ones included); "fixed before first use" dates from the slot's first use |
| F2 | A look cell that runs gate code through a script-class instance, a data global or a mixed container was skipped after that code changed, so a blocking check was never evaluated (write a stub gate, run, fill it in) | honest | gate bypass | A look cell that loads script or local-module code, directly or inside a container, or an instance of a script class, is never skipped |
| F3 | `wf apply` wrote a reference by variable name, and one name can hold several current results (`df = step(...)` then `df = step(..., df)`), so the check landed on whichever the name held last | honest | silent wrong answer | A reference must be the var of exactly one current result; the composer offers only those |
| F4 | After `gc`, a step whose key came back was recomputed without comparison; an unseeded step's claims kept the old numbers while downstream steps got the new value | honest | silent wrong answer | The recomputed result is compared with the recorded one; a difference is a `verify` event and a warning; the latest ok event of a key is the one views read |
| F5 | A string key that looks like an integer (`"007"`) was written as `res[007]`: the script no longer parsed, and every command refused it | honest data | bricked folder | Integer subscripts only for canonical integers; every line `wf apply` writes must parse |

Not fixed, by the stop rule (each is loud, not silent, or a display matter), and kept as limits:

- (Fixed later, 3f.) A table with repeated column names, or a nullable column (`Int64`, `boolean`, `Float64`) that is all missing, cannot be described: the step fails with "could not be hashed or described". Rename the columns, or fill or drop the column, before returning it.
- (Fixed later, 3f.) A step error that the script catches itself leaves the run ok: `submit` passes, and `status` does not mention the failed results (`find --status error` lists them).
- (Fixed later, 3h.) `wf log --kind` with an unknown kind answers "no event matches" instead of naming the kinds.
- `--set name=` with a malformed value becomes a text value; the run then fails inside the step that uses it.
- Crash files are named to the second, so two crashes in one second keep only the last traceback.
- A string key that is a canonical integer (`"12"`) is written into a patch as the integer `12`; the check then fails loudly at the next run with a KeyError. The island's `var` does not carry the key's type.
- A renamed protected step starts a new slot, so its budget starts again: the rename itself is visible in the ledger and in `trace`.

## 3f. After shipping: wf on a real analysis

The scoring of a published forecast comparison (four methods, 53 origins, 13 horizons) was redone through wf by a fresh agent with only the skill. Every published number came out the same, the cold run was identical for 29 of 29 results, and the exported notebook matched. wf also surfaced one thing the write-up had wrong: 32 segments exist in the scored window, not the 34 it states.

Two limits kept by the final verification were removed first, because honest data hits them: a table with repeated column names or an all-missing nullable column is now described (gap 69), and a step error the script catches is named in the run report, `status` and `submit` (gap 70). The open decision on the holdout budget was taken: a step that returns protected data unchanged is an alias of it (gap 34, decision 29).

What the trial found was in the query layer, not the kernel (gap 71): `why` listed a renamed-away check as passing, `why` on a claim explained one of the four results it cited, citing a decision drew a warning, a deleted failing check left no lesson, and `status` said "0 blocking". All fixed, with tests shaped like the real analysis.

## 3g. The behavior experiment (plan section 12)

Run in full, with an audit part added: 182 headless runs on a small and a mid-size current model. The tables are in `experiments/behavior/results/`.

- **Doing a short analysis**: every run in both arms caught every planted trap, gave the right answer and reproduced. With the skill it cost 2.65 and 1.85 times the tokens. The plan's rule (at most 1.25 times) fails; nothing can be said about correctness, since both arms sat at the ceiling.
- **Why it cost that**: every skill-arm run opened the API page after the skill page, and the small model's script failed about once per analysis, on three things the page did not show (a check function gets the summary view, not the rows; a step function takes no seed; a handle is not its value outside a step). One revision, a whole script on the skill page, brought both models to 1.6 times. The rest is about three fixed turns.
- **Answering questions about a finished analysis**: as correct from the ledger as from the files, on 13% and 27% fewer tokens. The rule passes.
- **Auditing a finished analysis**: flaws a final script can show were found equally (12 of 12 each). The two that only history shows, a holdout scored twice and a specification changed after the estimate, were found 8 of 8 with the record and 0 of 8 without. That win is by construction, and version control would give a plain script the same history.

What changed because of it: the skill's description says when to reach for wf and that a quick one-off number does not need it; the skill page carries the whole script, runs the tool in place, and has rows for reading a file, joining, and auditing; `ref(path)` needs no fingerprint function. The hook layer stays unbuilt.

What it did not measure is the case wf is for: an analysis long enough to lose its thread. The next experiment should use tasks that span sessions and report the fixed cost in turns, not a token ratio.

## 3h. The plan, rebuilt cold

A fresh agent got only `wf-build-plan.md` and an empty folder, with no network. Regenerating and running the tool worked, to the stated checksum. Phase 0 as written did not: the single file cannot be cut back into modules mechanically (the packager strips the imports between them), and the packager, the tests and the contracts file were named but not carried. The agent wrote all three before it could add a one-line requirement.

So the plan now carries the tree, not the product: the package, the packager, the demo, the contracts and the text tests, as file blocks that survive fences and markers inside the files. `split.py` writes them, `tools/package.py` builds the single file to a stated sha256, and the plan is a fixed point of its own tree. In a tree split from the plan the suite runs 103 tests and skips 13 that need fixtures the plan does not carry. Section 4.11 became the full command line, generated from the command registry and tested against `--help`.

Writing 4.11 down showed that commands of one kind do not exit alike (gap 64). One of those touched a gate and was fixed: `wf review` with no verdict recorded an approval (gap 67). The rest are stated and left alone, by the stop rule.

## 3i. The cost, found and removed; then the writing itself (0.3.0)

The owner's answer to the experiment was a bar: with the skill a task must cost under 1.1 times the tokens it costs without, and repositioning the skill is not an answer. `experiments/behavior/results/README.md` has the tables of what followed.

- **The cause was turns.** An agent pays for its whole context on every turn, about 21,000 tokens of host prompt before a word of the task, so tokens follow turns. The skill arm had read little more text than the free run; it had taken 10.5 turns against 6.1. The transcripts said where: loading the skill, a second first look at the data, a run that failed and its edit, separate commands to run, to check cold and to submit, a turn to print the answer file, a warning on every typed number (30 firings in 60 sessions, every one a label). Each cause got a change and a scenario (contract section 19). Measured in one batch with free runs, the same skill then cost 0.74 and 0.88 times a free run.
- **A summary that stands in for looking hides what summaries hide.** The cheapest change was a first look at the data printed as the skill loads. On a task held out from the tuning, the small model then missed a flaw that only rows show (one id in two spellings), 0 of 5 right against 5 of 5 without the skill. The brief now shows what a free run's first look shows and the guide says to look at the rows. Only a held-out task could show this: the tuned tasks were at the ceiling throughout.
- **The burden question.** Asked what the skill still required of an author, the honest list was the verbs themselves: 8 to 20 calls a script, each computation wrapped in a function, and Python written in a way other tools do not expect. So 0.3.0 records a plain script from outside (contract section 20): the file is compiled with a call after each statement of its flow, and names, constants, files read and written, and asserts become the record. `wf run` is python with that record kept, and `wf hook` makes an agent's own `python script.py` that run. The verbs stay for what observation cannot do: a check that blocks, a counted budget, a claim filled in from results.
- **A review from outside found three gaps, and each got a probe before it got a fix.** An edit to a helper module kept outside the script's folder looked like a run that does not reproduce. A tool run from another folder left its record in the tool's folder. A file read by native code was not an input. All three were real on the build (`experiments/behavior/probes/gaps.py`).
- **The first hook sessions found what the hook's tests had not.** Two of four agents wrote the script and ran it in one command, so the file was not there when the hook was asked and nothing was recorded. The rule had been written from the manual's `python script.py`, not from what agents type. The fix made a second rule necessary: `wf run` must be python for everything that is not a plain script, because a command the hook rewrote has to do what was typed. Recorded transcripts were the test set, with no new agent run: followed through the rewrite, the first hook would have recorded 41 of 65 free-run sessions, the fixed one all 65; replayed in a fresh folder, the four hook sessions each left a record and 14 of their 15 commands printed the same both ways (the fifteenth prints a set).
- **The last measurement was kept small at the owner's request**: 34 runs. With the skill and a plain script a short analysis cost 1.01 and 0.94 times a free run, a held-out one 1.07 times, an audit 0.88 times, all answers right. A sample that size shows nothing is far above the bar and cannot rank the arms; for the hook the argument is structural (the same context, the same output), and the measured 1.11 from three runs is the spread of free runs.

Still open: the verbs form has not been measured since the brief changed; six blind held-out tasks (h3 to h8) are unread and unrun; no experiment yet uses an analysis long enough to lose its thread.

## 3j. The script's own words (0.3.1)

The owner asked whether a light rule for docstrings would help both the record and the pages drawn from it. It does, and it costs nothing that could be measured.

- **What is kept.** The first paragraph of the script's docstring, of each top-level function's or class's docstring, and the comment on or above a top-level assignment (three lines at most), each cut at 300 characters. They are logged as `notes` on `run_end`, and only when they differ from the last notes of that script. A tool's comment (`noqa`, `type:`, `pragma` and the like) is not a note.
- **Where it shows.** The brief prints what the script says of itself and each result's note; `wf show` prints `note:`; the monitor page shows "The script says" in its header and an "Author's note" in a value's detail. Each place names the note as the author's words, because nothing checks it.
- **The fix that had to come first.** A function's docstring was part of its fingerprint, so rewording one made every result of the function new. The fingerprint now leaves docstrings out (`observe._o_dump` for a plain script, `kernel._undoc` for a script of verbs). The price is one recompute: a record written by 0.3.0 sees the results of a function that has a docstring as new, once.
- **The rule, and its size.** One paragraph of 307 characters in `guide/write.md`: one plain sentence each, for a colleague who has not seen the code. The first wording was 408 characters and broke the guard that keeps the writing guide under 2,000 characters (2,023), so it was cut.
- **What it changed in the scripts.** With the rule, 50 of 53 functions had a docstring (12 runs); without it, 14 of 52 in free runs and 4 of 21 under the 0.3.0 skill. Every script had a docstring at the top in every arm.
- **What it cost.** Same day, small model, tasks t1 to t3: free 151k tokens a run (12 runs), 0.3.1 skill 160k (12 runs), 0.3.0 skill 161k (6 runs). So 1.06 times a free run, and no difference from 0.3.0. Correct 30 of 30, and the audit rerun passed for all 18 runs with the skill.
- **What a small batch cannot show.** Six runs of one arm moved between 155k and 165k, and six free runs between 145k and 157k. The ratio of the day's first batch alone was 1.07, the second arm-c batch against the first free batch 1.14; twelve against twelve gives 1.06. The earlier 1.01 came from a larger batch on another day.
- **Tests.** S103 to S106 in `tests/test_kernel_observe.py`: rewording changes no result (plain and verbs), notes are logged when they change and only then, a reader sees each note beside its value. 145 tests pass on the package and on the single file.

## 3k. Pages for people come from archify (`wf archify`)

The owner asked for archify (https://archify.si) to be where wf points for visuals. wf does not draw these pages; it writes archify's drafts from the ledger, and archify validates them, lays them out and checks each one in a real browser.

- **The command.** `wf archify analysis.py [--target NAME] [-o DIR]` writes `lineage.dataflow.json`, `runs.timeline.json` and `answer.archify.md` into `.archify/wf-<script>-<time>/` and prints the three `finalize` commands. wf stays stdlib-only: it never runs Node and needs no archify to write the drafts. It prints archify's install line when archify is not found, and never runs the installer itself.
- **What the first drafts got wrong, and the fix for each.** Seen in screenshots of archify's own pages, on the demo, a plain revenue script and a 51-value chain.
  - A plain script drew its plumbing: `HERE`, the locals of `load_customers()`, and `total = 0` beside the total after the loop. Such values are now drawn through, not as boxes: an earlier binding of a name bound again, a helper's local, a constant that holds only a path.
  - That rule first dropped a script's whole analysis, because the analysis ran inside `main()`. The function the result is made in now counts as the analysis.
  - A loop that sums three totals from five inputs drew fifteen arrows. Values one line makes from the same inputs now hang off one box for that line, and settings read by the same values are one Settings box. The revenue lineage went from 17 crossing boxes to 12 that read left to right.
  - A written file sat a stage after its value, and the main-path highlight broke where it did. The file now sits beside its value, and the main path is traced back from the result through each box's deepest input.
  - An input file said "Recorded value: null"; it now names the file and its fingerprint.
  - Long timeline titles collided in archify's browser check, and empty table cells failed its schema.
- **What archify said.** All 12 pages (3 drafts each for the demo, the revenue script, the 51-value chain and the test script) pass `finalize` with no diagnostics. Dataflow and timeline pages pass the browser check; explainer pages skip it, which is archify's own behaviour for them.
- **What it costs a session.** The skill page grew by one sentence (967 to 1,144 characters); the details are in `reference/workflow.md`, read only when wanted. That is an estimate of under 1% of a free run, not a measurement: no agent batch was run for it.
- **Tests.** S107 to S110 in `tests/test_archify.py`, checking each draft against the rules archify states (2 to 5 stages, at most 5 boxes a stage, its id pattern, a label on every flow). Two of them cover plumbing, the loop box and a script that works inside `main()`. S110 runs archify itself when `ARCHIFY` names its `archify.mjs`, and is skipped otherwise.

## 3l. A fallback for archify, from scratch (the lite renderer)

The owner asked for a light, self-contained version of the archify step inside wf, with the honest disclaimer that archify is the recommended tool. It is `wf/lite.py`: `wf lite FOLDER...` and `wf archify --lite`.

- **Is it allowed.** archify is Apache-2.0, which would even allow copying its code with its notice. None was copied: the renderer is written from the draft files wf itself writes, and its look is wf's own. The one limit that matters is the name: archify's NOTICE says the licence grants no trademark permission, so the module is the lite renderer, and archify is named only to recommend it and to say wf is not affiliated with it. This is a reading of the licence, not legal advice.
- **How it lays out.** In Python, before the page is written, so the page is plain SVG plus a small script for clicks. Columns are the draft's stages; crossings are reduced by barycentre sweeps; a chain inside a stage stays a column; lines are right-angled, with one track each in the gap after a stage, a shared trunk for lines that leave one box together, and corridors between rows for lines that skip stages.
- **What the screenshots changed.** The first pass cut the result column off a 1,440-pixel window (now the drawing scales to the page), left an empty top row (rows nothing uses are dropped), drew the 51-value chain as loops round its stages (a chain now stays together, and only its head lines up with what feeds it), and let a line leaving one box run along a line entering the next (one of the two ports moves).
- **The check.** Every coordinate is known, so the page checks itself without a browser. On 1,000 random drafts of every shape wf can produce, the first version left two lines along the same stretch in one; it moved both ports together, so they met again. One change a pass fixed it: 0 of 1,000. A third of those dense random drafts still leave one label off the drawing, kept in the detail; wf's own drafts leave at most one.
- **Tests.** S111 (both kinds of script, through `wf archify --lite`: offline, the recommendation and the disclaimer on every page, every box and arrow of the draft on the page), S112 (60 random drafts through one `wf lite` call, no finding), S113 (the answer draft is text: markup, script and a `javascript:` link come out escaped or inert).

## 4. Measured against the plan's numbers

| Plan budget | Measured |
|---|---|
| Unchanged rerun under 1 s beyond startup, 3 lines or fewer | 0.18 s, 3 lines |
| S25: unchanged exec on 24,000 events under 2 s; `wf view` under 3 s | 0.46 s; 0.25 s |
| S29: the large monitor opens under 3 s, usable with groups collapsed | 70 to 80 ms (9 MB page), replay step 7 to 13 ms |
| S38: every query under 1 s beyond startup, 30 lines or fewer | 0.13 s each, at most 30 lines |
| Phase 5: one file, standard library only | `dist/wf.py`: 6,007 lines, 327 KB, template inlined; all 78 tests pass against it (`WF_CMD=dist`) as against the package |
| After round 2, the review and the final verification | `dist/wf.py`: 6,987 lines, 385 KB; all 101 tests pass on the package and on the single file; unchanged demo rerun 3 lines |

## 5. What I would change in the plan

1. **Make the verifier adversarial in the plan, with an attack list per invariant.** Every scenario passed while I2, I3, I4, I6 and I7 could be broken. Scenarios show the happy path; the invariants need attacks.
2. **Make patches from the page data, not code**: named forms whose lines `wf apply` writes. (The first fix, a whitelist grammar, was broken twice.)
3. **State that names are unique per run**, or the suffix rule, because the membership slots key on names.
4. **State handle identity**: only handles the runner issued count as recorded results.
5. **Decide what a holdout budget counts** when protected data flows through an intermediate step.
6. **Specify the notebook byte for byte from the start**, including line splitting and number formatting across Python and JavaScript, since S36 compares two implementations.
7. **State the consequences of the gap 16 seed rule**: replicates and what-if notebooks.
8. **List the CLI commands that give I11 parity** (replay position, event list) next to the monitor's views.
9. **Vendor the skills checker, or write its rules into the plan.** Phase 5's pass condition depends on a file the repository does not have.
10. **Let packaging run in parallel** with late phases: it depends on the packaging rules, not on finished modules.
11. **Draw the threat-model line before the first verification**, with a stop rule, so hardening rounds converge. Without it, the second round spent half its code on attacks that need intent from inside the process.
12. **Carry the built tool in the plan**, generated and tested to equal the build, so the next build is regenerate, verify, adapt. Carry it as the tree it is built from (package, packager, contracts, tests), not as the product: a cold rebuild showed the single file cannot be cut back into modules (3h).
18. **Test the plan cold before calling it reusable**: one fresh agent, the plan file alone, an empty folder, one small new requirement. It took eight minutes and found what three reviews of the text had not.
19. **Use the tool on one real analysis before the experiment.** It found five wrong or unhelpful answers in the query layer that no scenario had asked about.
20. **Price the skill in fixed turns, and design the experiment so correctness can move**: tasks every current model gets right can only show what the tool costs.
13. **Make a smoke run with fresh agents part of "done"**: the skill had never been used by an agent before it, and three cheap runs found four things to fix.
16. **Brief the final verifier with the threat-model line and the stop rule.** Scoped that way, one verifier found five real defects in 15 minutes, all reachable by honest or careless agents, and none of the findings asked for a new defence against intent.
17. **Count a holdout's uses by its slot, not its key** (plan 4.6): a key changes with every upstream edit.
14. **State two design rules**: one reducer (`derive` is the only code that turns the ledger into state) and the page assembles (Python computes every text a view shows). The page's re-implementation of export text is where the views drifted.
15. **Define the reproduction verdicts by what the digest shows**: a summary that matches is not a reproduction.
21. **State the cost bar before the first experiment, as tokens against a free run of the same batch, and count turns before text.** A turn costs the host's whole prompt; a page of guidance costs its length times the turns after it.
22. **Start from the passive form.** Record what a normal script does, and keep verbs for what cannot be observed. The first design asked every author to write for the tool, and the price of that was the whole first experiment.
23. **Test a hook on what agents type.** Transcripts of free runs are a test set that costs nothing: follow them through the rewrite, and replay them as typed and as rewritten (3i).
24. **Give a rewritten command one promise.** It does what was typed, and records when it can. Every exception to that (a script of verbs run as cells, a tool recorded in its own folder) came back as a bug.
25. **Hold tasks back from the tuning, and write some blind.** The only loss in correctness the experiment found was on a held-out task, caused by a change that made the tuned tasks cheaper.
26. **A probe before a fix.** Each objection of a review was first reproduced by a script that prints what happens, and the script stayed as the check that the fix holds.
27. **Keep agent batches small, say what a small batch cannot show, and prefer evidence that needs no agent.**

Items 1 to 20 are in `wf-build-plan.md` v0.2; items 21 to 27 are in its sections 4.15 and 12.

# wf: an analytical workflow kernel for Claude Code

**Build plan and handoff · v0.2 · 2026-12-07**

For the lead agent, its implementer subagents, and the owner.
Status: v0.1 was built in full (phases 0 to 5) and verified adversarially. This version folds in what the build learned, and carries the built tool as a tree that builds and tests itself (Appendices A to C).

---

## 0. Read this first

This one file holds the plan, the contracts, and the built tool (v0.2) as the tree it is built from: the `wf/` package, the packager that joins it into one file, a demo, and the tests. It is meant to be handed to a lead agent as is, in a closed environment with no repository and no network.

| Sections | What they are | Status |
|---|---|---|
| 1 to 3 | What we are building, the invariants, the vocabulary | Read first |
| 4 | Contracts: API, ledger, hashing, execution, derived state, checks, monitor, export, CLI, the query layer that reads the ledger as a knowledge graph, and the packaging rules | **Normative** |
| 5, 6 | The skill text and the optional hook layer | Normative for behavior, draft for wording |
| 7, 8 | What the POC proved and what the v0.1 build measured; what the POC gets wrong or skips, and what the build closed | Evidence |
| 9 to 12 | Build phases, orchestration for a lead plus subagents, acceptance scenarios, behavior experiment | The work |
| 13, 14 | Decisions taken and still open, and the kickoff prompt | Start here when ready to build |
| Appendix A | The tool: the `wf/` package, the packager and the demo, as file blocks generated from the tree | **Normative**: the tool this plan describes |
| Appendix B | The contracts: `contracts/README.md` (the lead's record of decisions) and the two schemas, as file blocks | **Normative**, with section 4 |
| Appendix C | The tests and their helpers, as file blocks, with a table of what each covers | The floor (rule 2) |

Five rules for reading it:

1. Section 4 and Appendix B are one contract, and Appendix A is the tool that meets it. Where they disagree, one of them has a bug: record it in the build notes and decide which is right before building on it.
2. The acceptance scenarios of section 11 are the floor. Whatever is built must keep them passing before anything new is added.
3. Nothing may be added that breaks an invariant in section 2, even if it makes a scenario easier to pass.
4. Scenarios show the happy path. In the v0.1 build every scenario passed while several invariants could still be broken. A phase is not done until a verifier who did not see it has attacked each invariant (section 10).
5. Judge every finding against the threat-model line in section 2 before building anything for it. Fix only what its stop rule admits; list the rest as limits.

The v0.1 proof of concept (POC) that sections 7 and 8 discuss is Appendix A of plan v0.1 (`wf-build-plan-v0.1.md`), and in the repository's `poc/`.

### What changed since v0.1

The v0.1 build kept notes on every place the plan was wrong, silent or unsafe. They are folded in here.

- **§0.** `split.py` also writes the contract schemas from Appendix B. The skills checker is not assumed present: its stand-in's rules are stated.
- **§1 to §3.** `wf` is not a security boundary (§1). Each invariant the build could break gets a clarification under the table: what the runner detects (I2), handle identity (I3), `decide` copies (I6), checks that cannot be evaluated (I7), the CLI twins of the monitor (I11). New terms: slot, alive, repeat, ref (§3).
- **§4.3.** The ledger's build additions (`env`, `packages`, `left`, `warnings`, `var`, `ser`, and the `ref` and `repair` events). The schema is Appendix B.
- **§4.4.** Every key and hash is 32 hex. The fingerprint covers defaults, closures, partials, bound-method state, global data and local modules. Sets hash sorted. The default seed comes from the name, input keys and literal parameters, and its consequences are stated.
- **§4.5.** Check and claim names are unique per run (`name#2`). Only issued handles count. Handles read through globals become inputs. `decide` copies its value. One lock, one torn-line repair, typed overrides. A look cell with warnings is never skipped.
- **§4.6.** "Current" is defined by membership slots with `alive` intervals and `superseded_by`. `first_seq` is the first event of a key. `submit` recomputes the ledger-derived checks.
- **§4.7.** A check that cannot be evaluated is recorded as failed, and the run goes on.
- **§4.9.** The replay state at position $k$ is specified. Patches from the page are data: nine check forms, whose lines `wf apply` writes itself. (The first hardening's whitelist grammar for check calls was broken twice and is gone.)
- **§4.10.** The notebook is specified byte for byte, so the page and the CLI produce equal notebooks (S36); the page assembles text Python computes. Export never refuses for a warned cell (S35). Reproductions get one of four verdicts: identical, equal within tolerance (only when the digest shows the whole value), summary matches only (not a reproduction), differs.
- **§4.11, §4.12.** New commands `apply`, `gc`, `status --at`, `log`, `lessons --export`. Exit codes 0, 1, 2, 3. Six graph node kinds with id forms, a hard one-screen guard, lesson identity, exit 1 on a miss.
- **§4.13 (new).** Packaging rules, so a package written by several owners concatenates into one file.
- **§7, §8.** Numbers measured in the v0.1 build. A Status column on every gap, and gaps 24 to 46 from adversarial verification and the packaging work.
- **§9, §10.** Contracts first at a pinned commit. A hardening round after any verification that breaks an invariant. Packaging runs alongside late phases. An attack list per invariant for verifiers. Implementers break their own code to show each test bites.
- **§11.** S21, S22, S26, S28, S35, S36, S39, S41 and S43 restated. S44 to S59 added, one per hardening rule.
- **§13, §14.** v0.1 decisions marked taken, three left open. The kickoff prompt follows the process above.
- **After the final verification.** Holdout uses are counted by the protected step's slot, not its key (gap 54); four more fixes (gaps 55 to 58, S64 to S68).
- **After the architecture review (end of the v0.1 build).** Appendix A is now the built tool, not the POC, so a new build starts from working code: regenerate, verify, adapt. Section 2 draws a threat-model line with a stop rule, and I2 says wf assumes an honest process. Four mechanisms were removed because they cost more than they bought: the patch grammar, digest sketches, slot keeping for skipped cells, and the refusal of digesters for built-in types. Section 9 makes a smoke run by fresh agents part of "done". Appendix B prints the schemas compactly.
- **After the trials of phase 6.** The behavior experiment was run (182 runs) and section 12 carries its results, an audit part, and what a next experiment should measure; the skill's description and page changed from it (section 5). wf was used on a real analysis, which changed five answers of the query layer (gap 71). The holdout budget follows an unchanged copy (decision 29, was O1), `ref(path)` fingerprints a file itself, and `review` needs its verdict (gaps 67 to 72).
- **After a cold rebuild from this file alone.** An agent given only this file regenerated the tool and ran it, but could not do phase 0 as it was written: cutting the single file back into modules is not mechanical, and the packager, the tests and the lead's contract notes were named here but not carried (gaps 59 to 66). So the appendices now carry the tree instead of the single file: the package, the packager and the demo (A), the contracts with `contracts/README.md` (B), the tests (C). `dist/wf.py` is built from them and checked by its sha256 (§0, S70). §4.11 lists every command and option, generated from the parser, with exit codes command by command (S71). §4.13 says what the packager writes. `wf log --kind` refuses a kind that is not an event type (S69). Phase 0 (§9) and the kickoff (§14) start from the built tree.

### Regenerate, build and test the tool

Put this file in an empty folder, save the script below beside it as `split.py`, and run the commands that follow from that folder. `split.py` writes every file block of the appendices: the `wf/` package, `tools/`, `demo/`, `contracts/` and `tests/`.

```python
import os, re, sys
text = open(sys.argv[1], encoding="utf-8", newline="").read()
pat = r"<!-- wf:file (\S+) -->\n(`{4,})[a-z]*\n(.*?)\2\n<!-- wf:end -->"
for path, fence, body in re.findall(pat, text, re.S):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8", newline="").write(body)
    print("wrote", path)
```

A block is a marker line that names the path, a fence line of four or more backticks, the file's text, the same fence again, and an end-marker line. The fence is longer than any run of backticks in the file, so nothing inside a file can close its block, and each file comes out byte for byte as the repository has it. The two schemas are the exception: they come out as the compact JSON printed here.

```bash
python split.py wf-build-plan.md                        # writes the tree
python tools/package.py                                 # builds dist/wf.py from wf/, and prints its sha256
python -m unittest discover -s tests -t .               # the suite on the package, about 90 seconds
WF_CMD=dist python -m unittest discover -s tests -t .   # the same suite on the single file
python demo/session.py work                             # replays an 11-run analysis; writes work/monitor.html
python -m wf lessons work/analysis.py                   # what the analysis taught, derived from the ledger
python -m wf why work/analysis.py effect                # why the main claim says what it says
python -m wf submit work/analysis.py                    # exits 0: the last run is ok and no blocking check fails
```

<!-- wf:gen build -->
The build is wf 0.2.0: `dist/wf.py` has 7,196 lines and 397,125 bytes, and its sha256 is `4bbfb3e7e1edcce1d441f50d6b865e964e036ad2aceb02537a0c85a6d6325d28`. The suite has 117 tests. In a tree split from this file 104 of them run and 13 skip, because they read files the plan does not carry (`skills/wf/SKILL.md`, `tests/fixtures/large/island.json.gz`, `tests/fixtures/poc/island.json`, `tests/fixtures/poc/ledger.jsonl`, `tests/fixtures/poc/notebooks`, `tools/check_skills.py`); in the repository none skip for that reason.
<!-- wf:gen-end build -->

Check the build before anything else. `python tools/package.py` must print that sha256, and its last line must be `package: wf-build-plan.md unchanged: it carries this tree`: the packager regenerates this plan's appendices from the tree, and from a tree that `split.py` wrote it must get this file back. If either differs, the split or the build went wrong: stop there. Then both runs of the suite must end `OK`, with every skip naming the file it needs (Appendix C lists them). Only then change the package; after every change run `python tools/package.py` again, which rebuilds `dist/wf.py` and rewrites the generated parts of this plan to match, and rerun the suite (section 9, phase 0).

`python -m wf` runs the package from the folder that holds `wf/`. `python dist/wf.py` is the same tool as one file, which is what the skill ships; in it, lines `# ==== ... wf/<module>.py` mark where each module begins (4.13). The demo deletes the folder it is given before it writes, so give it one that holds nothing else. The demo and the tests need Python 3.10 or later with pandas and numpy; `wf` itself imports only the standard library.

### Constraints assumed here

Correct any that are wrong before phase 1.

- **Python only.** The tool uses the standard library. pandas, numpy and DuckDB appear only when an analysis uses them.
- **The target environment is closed.** No network and no MCP servers at run time. That includes the monitor: it may not fetch fonts, scripts or data.
- **Skills library rules apply.** The skill lives in `skills/wf/`, must pass the library's `check_skills.py`, keeps SKILL.md under the R9 body cap, and keeps its build-source bundle in `.specs/wf/`. The v0.1 build did not have that checker. It used a local stand-in, `tools/check_skills.py`, with stated rules: frontmatter, name, description length, body length, links, no home paths or emails. Run the library's own checker before shipping to that library (open decision O3).
- **Hooks are optional.** Every guarantee has to hold without them. Hooks may only harden.
- **HTML is one file.** No build step, no dependencies, data embedded as a JSON island.
- **Browser tests need Node and Playwright with Chromium.** Where either is missing they skip with a message. On the build machine they must run.

### A correction to an earlier estimate

Earlier in the design discussion the kernel was described as "one file, a few hundred lines". The POC kernel is 2,024 lines and the monitor template is 780. Roughly: 210 for the hashing and digest core shared with notebooks, 430 for the verbs, cache and ledger, 170 for cells and runs, 260 for derived state, 90 for the static plan, 200 for the notebook shim and export, 530 for the query layer, 140 for the command line. Plan for that size plus tests. It is still one file with no dependencies. The v0.1 build wrote it as a package of twelve modules that concatenate into that one file (4.13).

---

## 1. What we are building

Analysis done by an agent is hard to inspect while it runs, hard to gate, and hard to rerun without the agent. `wf` fixes that with one move borrowed from Code Mode: the agent writes the analysis as a program, a runner executes it and hands back only a short report, and the program is what you keep.

There are five parts.

| Part | What it is |
|---|---|
| Kernel, `wf.py` | Runs a `# %%` script, caches results by hash, writes an append-only ledger. Built as the package `wf/`, shipped as one file. |
| Skill, `SKILL.md` | A short decision table that teaches the agent four verbs |
| Monitor, `monitor.html` | One HTML file rebuilt from the ledger: graph, per-node inputs and outputs, checks, decisions, claims, replay |
| Export | A notebook for any claim or result that reruns with no agent and without `wf` installed |
| Query layer | `wf lessons`, `wf why`, `wf trace`, `wf find`: the ledger read as a knowledge graph, one screen per answer |

### The loop

1. The agent writes or extends one `# %%` Python script.
2. `wf exec script.py` runs it from the top. Unchanged work is reused from cache, so only new or edited work runs. The agent reads a report of what is new, usually a few hundred characters.
3. Every event lands in `.wf/ledger.jsonl`. The agent never writes to it.
4. `monitor.html` is rebuilt from the ledger after each run.
5. A human picks a claim or a result in the monitor, or on the command line, and gets a notebook that recomputes it.
6. Later, or after its context is gone, the agent asks the ledger what was concluded, why, and what was learned. It does not reread the script or its own old output.

### The four verbs

| Verb | Records | Returns |
|---|---|---|
| `step(fn, *inputs, **params)` | A computation: function source, inputs, parameters, output hash, a small digest | A handle |
| `decide(name, value, why, evidence)` | A choice, as plain JSON, with its reason | A handle that steps take as an input |
| `check(name, on, predicate)` | Whether a condition holds on a result | `True` or `False` |
| `claim(name, template, **results)` | A sentence whose numbers are filled in from results | The rendered text |

```python
# %% load
raw = step(load, table="spend")
clean = step(dedupe, raw)

# %% a quick look (scratch: free, logged, not citable)
clean.value.groupby("bu").spend.mean()

# %% test
plan = decide("test", {"kind": "welch", "alpha": 0.05}, why="unequal variances")
res = step(run_test, clean, plan)
check("enough_rows", clean, lambda d: d["rows"] >= 60)
claim("lift", "Lift is {r.diff:.1%} (p = {r.p:.2g}).", r=res)
```

### Non-goals

- Not an orchestrator of agents. Claude Code's dynamic workflows coordinate subagents; this records computations. They can coexist.
- Not a workflow language. The program is ordinary Python.
- Not a statistics or modeling library. Method knowledge stays in the skills that already own it.
- No scheduler, no server, no database, no column-level lineage.
- Not a hook framework. Hooks are an optional layer described in section 6.
- Not a general knowledge base. The graph covers one analysis. A memory layer can point into it (section 4.12).
- Not a security boundary. The script runs in the runner's process. `wf` keeps an honest record of an honest process and detects the tampering it can (I2).

---

## 2. Invariants

Number these in commit messages and reviews. A change that breaks one is wrong even if tests pass.

| # | Invariant |
|---|---|
| I1 | The ledger is append-only and is the only source of truth. Every view (monitor, status, export) is a pure function of the ledger plus the current script text. |
| I2 | The runner writes the ledger. The agent never does. Recording is a side effect of running, so it costs the agent no extra steps. wf assumes an honest process: the script runs in the runner's process, so the ledger checks are best-effort tamper detection, not a security boundary. Prevention, if it is ever wanted, belongs to the optional hooks (I10, section 6). |
| I3 | Constrain the claim, not the search. Scratch work is free and unrecorded as evidence. A claim accepts only recorded results, and its numbers are filled in by the tool. |
| I4 | A node is identified by its name, the fingerprint of its code, the keys of its inputs, its literal parameters and its seed. The same node key means the same result, or a flagged mismatch. |
| I5 | A step receives fresh copies of its inputs. No step can change what another step sees. |
| I6 | Judgment is data. Any choice that changes a result is a `decide` value that flows into steps as an input, so it can be changed later without touching code. |
| I7 | Nothing prevents a computation. Checks label results; only `wf submit` (and `--strict`) refuse, and only for checks marked blocking. |
| I8 | The kernel is agnostic. It knows nothing about data types, tests or models. Type-specific behavior enters through registered digesters and check presets. |
| I9 | No dependencies. Standard library for the kernel. The monitor is one file that makes no network request. |
| I10 | Everything works with no hooks. Hooks, where present, only turn detection into prevention. |
| I11 | No state lives only in the page. Anything the monitor can do is also a CLI command, and the page never writes to disk. |
| I12 | An exported notebook runs without `wf` and without an agent, and says for each result whether it matches the recorded run. |
| I13 | The knowledge graph is a reading of the ledger, never a second store. No edge is extracted or guessed by a model. Every answer fits one screen and names what to ask next. |

**Clarifications the build needed.** Each one closed a way the v0.1 verifier broke the invariant (gaps 24 to 32).

- **I2: what the runner detects.** `wf submit` does not trust recorded outcomes. It recomputes the ledger-derived checks (budget, review, order, lineage) from the ledger and refuses when they disagree with what was recorded. A ledger whose `seq` does not strictly increase is reported. A review written while a run is open is ignored and reported. The script runs in the runner's process, so in-process code can still write the ledger: this is best-effort detection, not a security boundary, and it is frozen (the threat-model line below).
- **I3: handle identity.** Only handles the runner issued count as recorded results. Steps, checks and claims refuse a `Handle` the script built and a `Handle` subclass. A claim's numbers are filled from the digest recorded in the ledger, never from the handle object, so editing `.d` in place changes nothing. A literal number in a claim template gets a warning.
- **I6: decide copies.** `decide` records its value and passes on a copy normalised through JSON. Mutating the original object after the call changes neither what the step receives nor what the ledger holds.
- **I7: checks that cannot be evaluated.** A check on nothing, a check whose name is not text, or a check whose predicate raises, is recorded as failed with the reason, and the run continues. Derive tolerates any such event already written, so no later command can crash on it. The second and later uses of a check name in one run are recorded as `name#2`, `name#3`, so a later check cannot hide a failing one of the same name.
- **I11: the CLI twins of the monitor.** Header: `wf status`. Replay to a position: `wf status --at K`. Ledger view: `wf log`. Decisions box: `--set` on `exec` and `export`. Check composer: `wf apply`. Export view: `wf export`. Ask view: the query commands. The page writes nothing; `wf apply` is the only way a patch from the page reaches the script.

**The threat-model line.** Judge every hardening finding against it before building anything (contracts section 17 has the full list).

- *Inside: must be right, or loudly labelled.* Honest mistakes in ordinary Python: no silent wrong answer, no gate that quietly stops gating, no folder bricked by one bad call, no traceback. Careless shortcuts through the public API (protected data read through a global, a hand-typed number in a claim, tuning until a check passes): recorded and labelled, never prevented. Hostile inputs that reach an honest agent (data strings in reports, queries and the page; patch files; a torn ledger line; someone else's `.wf/`): closed structurally, by one print path, one embedding rule, data-form patches and repair.
- *Outside: documented limits, not built.* Anything that needs intent to defeat wf from inside the script or by editing `.wf/`: forged or subclassed handles, the script calling the ledger writer, hand-forged ledger lines, reviews written in a run, verb aliases, writes to `builtins`, a digester that lies. What the build already has against these stays and is frozen.
- *Stop rule.* A finding is fixed only when an inside-the-line actor can reach it and it causes a silent wrong answer, a gate bypass or a bricked folder. Everything else goes to the limits in the build notes. Hardening ends after one round per verification; a further round only for findings the stop rule admits.

Two design rules keep the views honest. **One reducer:** `derive` is the only code that turns the ledger into state; every view reads its output (the island), and the kernel's own bookkeeping must agree with it. **The page assembles:** every text a view shows that Python can compute (a notebook's cells and notes, a check's line, a verdict) is computed in Python and carried in the island; the page only lays it out.

---

## 3. Vocabulary

| Term | Meaning |
|---|---|
| Cell | A block of the script that starts with `# %%`. Kinds: **record** (calls a verb), **defs** (binds names, no verbs), **look** (neither: scratch). |
| Handle | What a verb returns. `.value` loads a fresh copy of the result, `.d` is the small view that checks and claims see, `.key` is the node key. Only handles the runner issued count (I3). |
| Node key | Identity of a computation (I4). Changing code, inputs, parameters or seed gives a new key. |
| Content hash | Identity of a result's value. |
| Digest | A bounded description of a result: for a table, its shape, per-column summary and first rows; for a record, the record. The agent, the checks, the claims and the monitor all see digests. |
| Run | One `wf exec`. The script always executes from the top. |
| Slot | A place in the script that holds one thing: a step by name and occurrence, a decision by name, a count by group, a ref by name and occurrence, a check or a claim by name (4.6). |
| Current / dead end | A node in at least one slot is current. A node that left its last slot is a dead end: `superseded_by` names what took the slot, or is null when the slot was emptied. Dead ends stay in the ledger and count. |
| Alive | The ledger intervals during which a node or claim was current. Replay reads them. |
| Protected | A result marked `protect=True` with a `budget`, such as a holdout. |
| Peek | Reading a protected result outside a step. It is recorded and spends budget. |
| Confirmatory / exploratory | A result is confirmatory when every input and choice behind it was fixed before its protected data was first used. Everything else is exploratory. |
| Group | A label on alternatives of the same thing (`group="spec"`). `trials(group)` counts every alternative ever tried. |
| Review | An approval or rejection bound to one node key. Any change to the thing reviewed gives it a new key, so the review no longer applies. |
| Version | Nodes that share a name, in order of first appearance. `name@2` is the second. The latest current one is what the bare name means. |
| Repeat | A check or claim name used again in the same run. The repeats are recorded as `name#2`, `name#3`. Not to be confused with a version. |
| Ref | A by-reference handle, `ref(location, fingerprint)`, for a data file or for data too large to copy. Its key follows the fingerprint; for a file wf computes it. |
| Lesson | A contrast with a cause and an effect: a fix, a revision, a selection, a replication. Derived from the ledger, or written by the agent as a claim of kind `lesson`. |

---

## 4. Contracts (normative)

Section 4 and the schemas in Appendix B are the contract. The v0.1 build kept its decisions in a contracts file beside the schemas; they are folded in below, each in the subsection it belongs to. A build from this plan keeps the same arrangement: section 4 is the starting contract, and the lead records every further decision in `contracts/README.md` (section 10). Appendix B carries that file as the v0.1 build left it, and a new build continues it.

### 4.1 Public API

```python
step(fn, *inputs, name=None, seed=None, protect=False, budget=1, group=None, **params) -> Handle
decide(name, value, why="", evidence=()) -> Handle          # value must be plain JSON
trials(group) -> Handle                                      # {"k": n, "group": group}, citable
check(name, on, pred, *, blocking=False, kind="contract", note="") -> bool
check_rows(name, child, parent, *, blocking=False) -> bool                    # contract
check_budget(name, protected, *, blocking=False) -> bool                      # count
check_lineage(name, target, must_not=(), must=(), *, blocking=False) -> bool  # lineage
check_confirmatory(name, result, *, blocking=False) -> bool                   # order
check_reviewed(name, result, *, blocking=False) -> bool                       # review
claim(name, template, primary=None, kind="finding", **results) -> str   # kind: finding, lesson or caveat
ref(location, fingerprint=None, name=None) -> Handle                       # build
register_digester(type, fn)                                             # build
register_serializer(type, dump, load)                                   # build
```

Rules:

- `inputs` and `params` may be handles or plain JSON-able literals. Handles become edges. Literals become part of the node key.
- `name` defaults to the function name. One name per logical result. In a loop, pass `name=`.
- `pred` receives the `.d` view of each handle in `on`. It returns a bool, or `(bool, detail_text)`.
- `.d` is what the digest shows of the value, not the digest record. For a step that returns a dict, a list or a scalar it is that value itself (cut where the digest cuts a large one), so a predicate reads `d["x"]`, never `d["value"]["x"]`. For a table it is `{rows, cols, nulls, columns}`. For anything else it is the digest. The sample lines in 4.3 show digests as the ledger records them, with the dict of a record under `value`.
- `must` in `check_lineage` accepts handles or function names. A function name is satisfied when a step that ran that function is upstream. This is how "a required function must have run" is expressed.
- `claim` raises if any keyword value is not a handle the runner issued. Template fields look like `{alias.path:format}` and resolve against the digest recorded in the ledger.
- `primary` names the result that decides whether the claim is confirmatory. It defaults to the first result the template cites.
- The verbs are injected into the script's namespace. `from wf import *` also works.

Build additions. All three are verbs: they are injected into the script, exported by `from wf import *`, and a cell that calls one is a record cell. A cell that registers is never skipped as a look cell and is always included in a notebook slice.

- `register_digester(type, fn)`. `fn(obj)` returns a small plain-JSON dict with a `"type"` field. `digest()` consults registrations first (latest wins, by `isinstance`). It lives in the WF-CORE block (4.13), so notebooks digest the same way (S19).
- `register_serializer(type, dump, load)`. `dump(obj) -> bytes`, `load(bytes) -> obj`. The cache file is `.wf/cache/<key>.bin` with `ser = "custom:<module>.<qualname>"`. Its content hash is sha256 over a type tag plus the dump bytes, so it is stable across processes (S20). It lives in WF-CORE.
- `ref(location, fingerprint=None, name=None)`. A by-reference handle for a data file or for data too large to copy. `fingerprint` is a string, or a callable `fingerprint(location) -> str` evaluated every run. Omitted, the location must be a readable file, and the fingerprint is a hash of its bytes up to 64 MB and its size and modification time beyond (`core.file_fingerprint`, inside the block notebooks inline, so an exported notebook computes the same key): `step(pd.read_csv, ref("data.csv"), name="raw")` is how a script reads a file (gap 68). `.value` is the location string; the step opens the data itself. The kernel stays agnostic (I8): a DuckDB fingerprint is the caller's function, shown in the skill's reference.

### 4.2 On-disk layout

```
analysis.py            the script (the deliverable)
monitor.html           rebuilt after every run
.wf/ledger.jsonl       append-only event log (I1)
.wf/cache/<key>.*      one file per computed node: pickle, parquet, or .bin for a registered serializer
.wf/overrides.json     optional decision overrides, same shape as --set
.wf/code/script.py     copy of the script as last run
.wf/lock               held by every command that writes (4.5)
```

### 4.3 Ledger events

One JSON object per line. Common fields: `seq` (strictly increasing integer), `t` (type), `run`, `ts`, and `cell` when inside a cell. Strict JSON: no NaN or Infinity. The normative schema of one line is `contracts/ledger.schema.json` in Appendix B. Readers accept every ledger valid under it, including the POC's; writers write 32-hex keys and hashes (4.4).

| `t` | When | Fields |
|---|---|---|
| `run_start` | A run begins | `script`, `script_sha`, `n_cells`, `overrides?`, `cold?`, `env?` |
| `run_end` | A run ends | `status` (`ok` or `error`), `blocked?` (names of failing blocking checks), `title?`, `note?`, `left?`, `packages?` |
| `cell` | A cell finished or was skipped | `i`, `title`, `sha`, `kind`, `status`, `error?`, `stdout?`, `dur_ms?`, `binds?` (variable to node key), `lkey?`, `cached?`, `warnings?` |
| `step` | A step was computed | `key`, `name`, `occ`, `fn`, `src`, `fp` (name to hash for the function, each helper, each constant it reads, and each local module), `inputs[{key, arg}]`, `params`, `seed`, `dur_ms`, `stdout?`, `group?`, `protected?{budget}`, `status`, `error?`, `out`, `digest`, `var?`, `ser?`, `warnings?` |
| `step` | A step was reused | `key`, `name`, `occ`, `cached: true`, `var?` |
| `verify` | A cold run recomputed a known step | `key`, `name`, `occ`, `ok`, `exact`, `verdict`, `out`, `expected`, `dur_ms` |
| `decide` | A decision got a new value | `key`, `name`, `value`, `why?`, `evidence?`, `revises?` (previous key), `overridden?`, `digest`, `out` |
| `decide` | Unchanged | `key`, `name`, `cached: true` |
| `count` | `trials(group)` | `key`, `name`, `group`, `value`, `keys`, `digest`, `out`; or the `cached` form |
| `ref` | A by-reference input was first seen or got a new fingerprint (build) | `key`, `name`, `occ?`, `location`, `fingerprint`, `digest`, `out`; or the `cached` form |
| `check` | A check was evaluated | `name`, `on[]`, `ok`, `kind`, `blocking`, `src`, `detail?`, `note?`, `ident`, `cached?` (same outcome as its latest record) |
| `claim` | A claim was stated | `name`, `kind`, `template`, `text`, `parts[{t, ref?, path?, key?}]`, `primary`, `evidence[]`, `ident`, `cached?` |
| `review` | `wf review` | `key`, `name`, `verdict` (`ok` or `reject`), `by`, `note?` |
| `peek` | A protected result was read outside a step | `key`, `name` |
| `repair` | Opening the ledger found a torn last line (build) | `dropped_bytes`, `dropped` (the fragment, cut to 300 characters) |

These thirteen types, in this order, are one list in the code (`ledger.EVENT_TYPES`, the keys of the table that says what type each field has). `wf log --kind` takes exactly these (S69).

Build additions in detail. They are optional in the schema, so POC ledgers stay valid. The build writes them.

| Event | Field | Meaning |
|---|---|---|
| `run_start` | `env` | `{"python", "platform", "wf"}` versions (gaps 3, 5) |
| `run_end` | `packages` | `{name: version}` of the packages the script had imported when the run ended (gaps 3, 5) |
| `run_end` | `left` | Every node that stopped being current during the run, mapped to what took its slot, or `null`. It must agree with the slot rule in 4.6; derive does not need it. |
| `cell` | `warnings` | What name analysis cannot see in this cell: `import *`, `globals()`, `exec`, attribute or item assignment to a name bound in another cell (gap 9) |
| `step` | `var` | The script variable the call is assigned to, read from the call site (gap 10). Also on the cached form. Empty for computed subscript keys (gap 37). |
| `step` | `ser` | Serializer of the cache file: `pickle`, `parquet`, or `custom:<module>.<qualname>` (gap 2) |
| `step` | `warnings` | Undeclared inputs: a literal file path opened inside the step; a local module the fingerprint could not read (gap 3) |
| `ref` | (new event) | First sight or a new fingerprint of a by-reference input; the cached form when unchanged (S18) |
| `repair` | (new event) | A torn last line cut off when the ledger was opened under the lock (4.5, S22) |

Names. A check or claim `name` is text. Its second and later uses in one run carry `#2`, `#3` (4.5).

Sample lines from the POC ledger, trimmed, with the reviewer's name replaced. POC keys are 12 hex; the build writes 32.

```json
{"seq": 12, "t": "step", "run": 2, "ts": 1796615168.665, "cell": 1, "key": "e1da692e55e5", "name": "load_teams", "occ": 0, "cached": true}
{"seq": 18, "t": "step", "run": 2, "ts": 1796615168.674, "cell": 3, "status": "ok", "out": "daee3a977c2bad92", "digest": {"type": "table", "rows": 6211, "cols": 5, "nulls": 0, "columns": "...", "head": "..."}, "key": "cbbdabba3e03", "name": "join_vendor", "occ": 0, "fn": "join_vendor", "src": "def join_vendor(spend, vendor_map):     \"\"\"Attach the ven...", "inputs": [{"key": "e0f02a3700e1", "arg": "spend"}, {"key": "0440ac55454a", "arg": "vendor_map"}], "params": {}, "seed": 1778336526, "dur_ms": 2, "fp": {"join_vendor": "89ca2434"}}
{"seq": 19, "t": "check", "run": 2, "ts": 1796615168.675, "cell": 3, "name": "join_keeps_rows", "on": ["cbbdabba3e03", "e0f02a3700e1"], "ok": false, "kind": "contract", "blocking": true, "src": "rows(join_vendor) == rows(load_spend)", "detail": "6,211 rows out, 5,760 rows in", "ident": "2b0cd43a3cca"}
{"seq": 119, "t": "decide", "run": 7, "ts": 1796615170.674, "cell": 7, "key": "bba1c7f92573", "name": "outliers", "value": {"method": "winsorize", "q": 0.975}, "why": "Three teams made large one-off purchases after month 13. Clip harder so they do not drive the variance.", "revises": "1c4798e295bb", "digest": {"type": "record", "value": {"method": "winsorize", "q": 0.975}}, "out": "7bc4ae6190123376"}
{"seq": 163, "t": "review", "run": 8, "ts": 1796615171.309, "key": "1457b71bca27", "name": "spec", "verdict": "ok", "by": "owner", "note": "ANCOVA is fine. Report the interval, not only p."}
{"seq": 248, "t": "claim", "run": 10, "ts": 1796615172.178, "cell": 12, "name": "effect", "template": "On the untouched holdout the estimated effect of enrollme...", "text": "On the untouched holdout the estimated effect of enrollme...", "parts": [{"t": "On the untouched holdout the estimated effect of enrollment on post-period spend per team is "}, {"t": "-4.9%", "ref": "r", "path": "effect_pct", "key": "9fd3c5b98f3c"}, {"t": " (95% CI "}, "..."], "primary": "9fd3c5b98f3c", "kind": "finding", "evidence": ["9fd3c5b98f3c", "ed691c8f5351"], "ident": "3d0de8e1039b"}
```

### 4.4 Hashing, node keys, cache

**Length.** The build writes 32 lowercase hex characters for every key and hash: node keys, content hashes (`out`, `expected`), check and claim `ident`, look-cell `lkey`, cell `sha`, `script_sha`. Readers accept 10 or more, because the POC wrote 10, 12 and 16. Consequence: the first run of a build kernel on a POC ledger recomputes every step once, the old nodes become dead ends, and reviews bound to old keys no longer count.

**Content hash.** Tables hash by cell values, column names and dtypes. Arrays hash by bytes, dtype and shape. Plain data hashes by canonical JSON, with sets in sorted order. Anything else hashes by its pickle bytes, which is weak and should be flagged. A result with a registered serializer hashes by sha256 over a type tag plus its dump bytes. Because plain data goes through JSON, `{1: "x"}` hashes like `{"1": "x"}` and a list like a tuple (gap 36, kept).

**Node key.**

$$\text{key} = H\big(\text{name},\ \text{fingerprint}(fn),\ \text{input keys},\ \text{literal params},\ \text{seed}\big)$$

For a ref: $\text{key} = H(\texttt{ref},\ \text{name},\ \text{location},\ \text{fingerprint})$, so a step that takes it gets a new key exactly when the fingerprint changes (S18).

**Fingerprint.** `fingerprint(fn)` covers:

- the source of `fn` and of every script-defined function it references, transitively;
- the value of every plain constant and every global data value it reads (arrays, sets, DataFrames);
- its default arguments, its closure, the arguments of a `functools.partial`, and the state of a bound method's object;
- `mod:<name>`: a hash of the source of each local module it reaches, through a module object it reads or a function whose `__module__` is that module. A local module is one whose file lives under the script's folder.

These are one rule: everything a step's code can reach that is defined in the script's folder is part of its key. What the rule cannot see (a file read through a path held in a constant, a library's own state) has one fallback, `--cold`: recompute and compare (the verdicts of 4.10). Editing a helper, a constant or a local module therefore invalidates exactly the results that depend on it. A module outside the script's folder and outside the standard library gets a warning. A file path opened by literal inside a step gets a warning as an undeclared input. A path held in a constant is a stated limit (gap 29). Package versions are not part of the key: they are recorded per run (`env`, `packages`) and named by `--cold` when a result differs.

**Seed.** The seed is the explicit `seed=` or, by default, a value derived from the step name, its input keys and its literal parameters. It is not derived from the occurrence index, so the order of same-named steps no longer matters (gap 16). Before a step runs, `random` and `numpy.random` are seeded with it, so unseeded randomness through those is still reproducible. The `step` event records the seed actually used. Consequences:

1. Notebooks carry each step's recorded seed. A notebook that derives its own seed will not match.
2. Identical calls in a loop now have one key and collapse into one result. The runner prints a warning to pass `seed=` for replicates.
3. A what-if notebook reuses the recorded seeds, while `wf exec --set` derives new ones. Steps with unseeded randomness downstream of an override can therefore differ between the two. The skill says so.

**Cache.** A step whose key has a successful record and a cache file is reused. Otherwise it runs. Inputs are deserialized fresh for every step (I5). Pickle is the fallback for anything. When `pyarrow` is importable, a DataFrame is cached as parquet, but only if reading it back gives the same content hash. A registered serializer writes `.bin`. Loading a pickle runs code, so the cache is trusted-only (gap 13).

**Tolerance.** Two results match when their content hashes are equal, or when their digests agree to a relative tolerance of $10^{-9}$ on every numeric leaf. The second rule exists for floating-point noise across platforms.

### 4.5 Execution model

- The script is split at lines that match `^#\s*%%`. A cell's kind comes from static analysis: it calls a verb (record), or binds module-level names (defs), or neither (look).
- Every run executes all cells in order in one fresh namespace. There is no kernel state between runs and no pause or resume.
- A **look** cell echoes its last expression like a notebook. Its output is cached by its source and the keys of the handles it reads, and it is skipped while those are unchanged. A look cell with `warnings` (4.3) is never skipped, because name analysis cannot see what it reads. Look cells must not have side effects (gap 17).
- A cell that raises stops the run. Exit code 1.
- `--strict`: exit 2 if any blocking check is failing at the end.
- `--cold`: ignore the cache, recompute every step, compare with the record, write `verify` events with their verdict (4.10), exit 2 unless every result is identical or equal within tolerance.
- `--set NAME=JSON` and `.wf/overrides.json`: replace decision values for this run.
- `--live`: rebuild the monitor after every cell. A page built during a run reloads itself every two seconds.

**Names are unique per run.** Membership slots key on names (4.6). Steps are told apart by occurrence. The second and later uses of a check or claim name in one run are recorded as `name#2`, `name#3`. Without this, three blocking checks with one name in a loop let the last hide a failing one, and `submit` passed.

**Handle identity (I3).** Steps, checks and claims accept only handles the runner issued. Handles reachable from a step function's globals or closure become recorded inputs, with a warning, so protected data read through a global spends budget.

**Decide copies (I6).** `decide` records the value and passes on a copy normalised through JSON.

**Override typing.** The CLI formats override numbers as JavaScript does (`1` not `1.0`, `1e-7` not `1e-07`). An integral override takes the numeric type of the script's own value, in the kernel and in the notebook alike.

**Lock.** `exec`, `review`, `apply` and `gc` hold an exclusive lock on `.wf/lock`: `fcntl.flock`, or where that is missing an `O_EXCL` lock file holding the owner's pid. A second writer waits up to `WF_LOCK_TIMEOUT` seconds (default 30), then exits 3 with a message naming the holder. Readers (`view`, `status`, `log`, queries, `export`) take no lock: they read up to the last complete line.

**Torn-line repair.** The ledger is never rewritten, with one exception. A torn last line (bytes after the last newline, or a last line that does not parse) is cut off when the ledger is opened under the lock, and a `repair` event records what was cut.

**What the agent sees.** Only what is new in this run:

```text
$ wf exec analysis.py        # run 2: the join is added
wf run 2: 4 cells, 1 computed, 4 reused
cell 3  join vendor categories  [record]
  + join_vendor        table 6,211 x 5, 0 nulls  (0.00s)
  FAIL check join_keeps_rows (contract, blocking): 6,211 rows out, 5,760 rows in
blocking checks failing: join_keeps_rows
monitor: monitor.html

$ wf exec analysis.py        # run 3: one look cell added, nothing recomputed
wf run 3: 5 cells, 0 computed, 5 reused
cell 4  why did the join fan out  [look]
  | vendor_id
  | 7     2
  | 19    2
  | 33    2
  | 1     1
  | Name: count, dtype: int64
blocking checks failing: join_keeps_rows
monitor: monitor.html

$ wf exec analysis.py        # run 7: the outlier rule is revised
wf run 7: 10 cells, 3 computed, 10 reused
cell 7  choices made before estimating  [record]
  ~ decision outliers = {"method": "winsorize", "q": 0.975}   (revised)
cell 8  explore specifications  [record]
  + est_naive          spec="naive", n=168, n_enrolled=77, effect=0.4864, se=0.08413 ...  (0.00s)
  + est_adj_headcount  spec="adj_headcount", n=168, n_enrolled=77, effect=0.01363, se=0.05731 ...  (0.00s)
  + est_ancova         spec="ancova", n=168, n_enrolled=77, effect=-0.06197, se=0.01394 ...  (0.00s)
cell 9  compare specifications  [look]
  | effect_pct  ci_lo_pct  ci_hi_pct       p
  | naive              0.6265     0.3792     0.9180  0.0000
  | adj_headcount      0.0137    -0.0940     0.1342  0.8121
  | ancova            -0.0601    -0.0854    -0.0340  0.0000
monitor: monitor.html
```

Measured over the 11 POC runs: 6 to 24 lines and 235 to 1,043 characters per run. An unchanged rerun prints three lines. Keep it this small: the per-run cost at scale is the number that matters.

### 4.6 Derived state

Everything below is recomputed from the ledger. The build's `derive()` is the executable reference; the POC's `derive()` is its ancestor.

**Membership (gap 1).** This replaces the POC's heuristic, which showed old versions as current after a failed run.

- Every step, decision, count, ref, check and claim fills a **slot**: `(step, name, occ)` (a `verify` event fills the slot of its step), `(decision, name)`, `(count, group)`, `(ref, name, occ)`, `(check, name)`, `(claim, name)`.
- The latest thing recorded in a slot is in it. A run that ends `ok` empties every slot it did not touch: that part of the script is gone. A run that ends in `error`, or has not ended (live or killed), empties nothing, so the parts it did not reach keep their last value.
- A node is **current** when it is in at least one slot. A node that leaves its last slot gets `superseded_by`: the key that took the slot, or `null` when the slot was emptied. A decision, check or claim is `live` when its slot is filled.
- **`alive`**: for each node and each claim, the closed ledger intervals `[from_seq, to_seq]` during which it is current (`to_seq` null: still current). By construction, for every position $k$, $k \in \mathrm{alive}(N)$ in `derive(all events)` equals `current(N)` in `derive(events with seq ≤ k)`. A contract test checks this at every position of the POC ledger.
- **Nodes.** A node's `first_seq` and `first_run` are those of the first event with its key, whatever its status. A step that failed and was later recomputed ok under the same key keeps the position of the failure: that is where it first appears. Its other fields come from the ok event. `touch` lists every run that used it.
- `run_end.left` records what the kernel saw leave. It must agree with this rule.

**Lineage.** $\mathrm{anc}(N)$ is the transitive closure over step inputs. Evidence listed on a decision is shown as an edge but is not lineage.

**Decisions.** History per name. A revision records which results had already been computed with the old value.

**Checks.** Latest outcome per name, plus the history of changes. Derive tolerates check events that could not be evaluated (4.7).

**Counts.** $k$ per group over every alternative ever computed. Uses and peeks per protected result. A use is a distinct step that takes the protected result directly as an input, including through a handle read from a global or closure (4.5). A step that takes protected data and returns it unchanged (the same content hash) is an alias of it: protected with the same budget, not itself a use, and its consumers and peeks count against the original, through any chain of aliases. A step that changes the data at all (a slice, a renamed column) is one use, and what is built on its result is not counted: a prep, fit and score chain spends one (gap 34, decision 29).

**Recomputed by submit.** `wf submit` recomputes the ledger-derived checks (budget, review, order, lineage) from the ledger and refuses when they disagree with the recorded outcomes (I2).

**Order rule.** Let $P$ be a protected result with budget $b$. $P$ stands for the protected step's slot (its name and occurrence): every key that has filled the slot, dead ones included, is $P$, so its consumers, peeks and first touch are those of all of them. An upstream edit gives the holdout a new key, and must not give it a new budget (gap 54). Let $t_0(N)$ be the ledger position where node $N$ first appears. Let $C(P)$ be the distinct steps that take $P$ directly as an input, ordered by $t_0$, and let $q$ be the number of peeks at $P$. Define

$$t_{\text{touch}}(P) = \min\Big(\{\,t_0(N) : P \in \mathrm{anc}(N)\,\} \cup \{\text{positions of peeks at } P\}\Big).$$

A step $R$ is **confirmatory** when it has at least one protected ancestor and, for every protected ancestor $P$ and every $N \in \mathrm{anc}(R) \cup \{R\}$ with $N \ne P$:

- if $P \in \mathrm{anc}(N)$: $\big(\{N\} \cup \mathrm{anc}(N)\big) \cap C(P) \subseteq$ the first $b - q$ elements of $C(P)$;
- otherwise: $t_0(N) < t_{\text{touch}}(P)$.

Every other step is **exploratory**. A claim takes the tag of its primary result.

In words: the holdout was used within budget, and nothing that feeds the result (code, data, decisions) appeared after the holdout was first touched.

### 4.7 Checks

| Family | Question | Computed from | Helper |
|---|---|---|---|
| contract | Does this result satisfy a predicate? | The result's digest | `check`, `check_rows` |
| order | Were all choices fixed before the protected data was used? | Ledger positions | `check_confirmatory` |
| lineage | Does this descend, or not descend, from that? | Input edges | `check_lineage` |
| count | How often did something happen? | The ledger | `check_budget`, `trials` |
| review | Did someone approve exactly this version? | `review` events by node key | `check_reviewed` |

A failing check never stops a run (I7). Advisory failures show as flags. Blocking failures make `wf submit` and `--strict` exit 2.

**A check that cannot be evaluated** is a failing check, not an error. A check on nothing, a check whose name is not text, and a check whose predicate raises are each recorded as failed with the reason, and the run continues. Derive tolerates any such event already written. Before this rule, `check("c", [], ...)` or `check(3, ...)` wrote an event that made every later command crash for good.

**Repeated names** are recorded as `name#2`, `name#3` (4.5), so each repeat is its own check with its own outcome.

How the two gates from the original request map:

- **"Submit a review for each line of a task."** Put `check_reviewed("...", result, blocking=True)` on each result that needs sign-off. A reviewer runs `wf review script.py <name> --ok --by <who> --note "..."`. The approval is bound to the node key, so an upstream edit voids it without anyone remembering to.
- **"A designed function must run if a skill was used."** Put `check_lineage("...", result, must=["function_name"], blocking=True)` on what the skill produces. The function's presence upstream is the receipt.

How analysis types map onto the families. These are presets for domain skills to ship, not kernel features.

| Analysis | order | lineage | count | contract |
|---|---|---|---|---|
| Hypothesis test | Hypothesis, test and $\alpha$ decided before the statistic | | $m$ tests run, for multiplicity | Assumptions; effect size and interval present |
| Causal study | Estimand and adjustment set decided before the estimate | Placebo or refutation ran upstream | Specifications tried | Overlap and balance, such as $\mathrm{SMD} < 0.1$ |
| Feature engineering | | Features do not descend from the target or the holdout | | Rows conserved across joins; null rates; key uniqueness |
| Model fitting | Split and metric decided before the fit | Training never descends from the holdout | $k$ specifications; holdout scored once | Metric thresholds |
| Descriptive analysis | | | | Join fan-out; denominators stated |

### 4.8 Static plan

`wf plan script.py` reads the script without running it and reports, per declared result: its inputs (by variable), the first line of its function's docstring, and its exit conditions (the checks written against it). The monitor shows declared nodes with a dashed outline until they have run. A declaration inside a `for` loop over a literal iterable is one declared node per item (S27). Any other loop or comprehension is one "dynamic" node.

Declared and actual nodes are matched by the variable the step event records (`var`, 4.3), not by inference.

This is the prototype view: the agent writes cells with function stubs and verb calls, the human reads the graph and the exit conditions, and nothing has executed yet.

### 4.9 Monitor

One HTML file. The data island is `<script type="application/json" id="wf-data">`. Its normative schema is `contracts/island.schema.json` in Appendix B. The page embeds the island with every `<` written as the JSON escape `<` (gap 12), so no string can close the script element.

| Key | Content |
|---|---|
| `meta` | Title, note, script name, version, build time, status, `live`; build: `script_sha` (sha256 of the current script, first 32 hex) and `env` |
| `runs` | Per run: start and end positions, status, counts of computed, reused and verified |
| `nodes`, `order` | Derived nodes by key, and their order of first appearance. Build: `superseded_by`, `alive`, `var`, `ser`, `warnings`; for kind `ref`, `location` and `fingerprint` |
| `cells` | The current script's cells with source, kind, dependencies, last status, output, the steps each produced; build: `warnings` |
| `decisions`, `checks`, `claims`, `reviews`, `counts` | Derived state from 4.6. Claims carry `alive` |
| `summary` | The header's counts |
| `events` | The ledger without heavy fields, each with a one-line message |
| `plan` | The static plan from 4.8 |
| `frozen`, `export.shim` | What a notebook needs: recorded counts and ledger-only check outcomes, and the shim source |
| `ask` | A few query-layer answers, precomputed, for the Ask view |

**Large integers (gap 18).** Integers beyond $\pm 2^{53}$ are carried as strings, in digests and in decision values alike. Without it the page showed `2**60+5` as 1152921504606847000.

Views and behavior:

| View | Must do |
|---|---|
| Header | Status, and one strip of counts: results and dead ends, checks, decisions and revisions, $k$ per group, uses per protected result, claims by tag |
| Replay | A slider over ledger positions and a play button. The graph is redrawn from the island's `alive` intervals at that position (below). Position 0 is the declared plan. |
| Graph | Layered top to bottom. Layers wrap to the box width, so there is no sideways scrolling at 100%. Shapes and marks, not only color: pill for a decision, double outline for confirmatory, dashed for declared or dead end, a stripe for protected data, a circle, diamond or square for a passed, flagged or blocking-failed check. Toggle for dead ends. Lineage tracing. Search. Groups collapse above about 60 nodes. |
| Detail | For the selected node, at the replay position: what the script declared (purpose, inputs, exit conditions), what went in, what came out (digest), checks and reviews on it, why it is confirmatory or exploratory, the function source |
| Script | Every cell with its kind, whether it ran or was reused, its output, and the results it produced |
| Claims | Each claim with its tag and reason. Every number links to the result it came from. |
| Decisions | History and revision flags. A JSON box to try another value, which produces the rerun command and feeds the export. |
| Checks | All checks by state, with family, subject, detail and source. A composer that writes a patch for `wf apply`. |
| Ask | Ready answers from the query layer, shown word for word as the agent reads them |
| Ledger | Every event. Tapping one moves the graph to that moment. |
| Export | Target picker. Shows which cells are included. Builds the notebook in the page, equal to the CLI's (4.10). |

Constraints: no network request of any kind; usable at 380 px wide with no sideways page scroll; light and dark themes from one token block; keyboard reachable; no `alert`, `confirm` or `prompt`; the page never writes to disk (I11).

**Replay state at position $k$ (gap 6).** One spec, computed from the island. The page and `derive` must agree.

| For | Shown at $k$ | State at $k$ |
|---|---|---|
| node N | `N.first_seq ≤ k` | current iff $k \in$ `N.alive`, otherwise dead |
| claim C | `C.first_seq ≤ k` | live iff $k \in$ `C.alive` |
| check badges on N | | for each check c: the last `h` in `c.history` with `h.seq ≤ k` and `h.on[0] = N.key` gives `(c.name, h.ok)` |

The page exposes a test hook, `window.wfReplayState(k)`, returning `{nodes: {key: {current}}, claims: {name: {live}}, badges: {key: [[name, ok], ...]}}` for shown things only. S28 compares it with the same structure computed in Python from `derive(events with seq ≤ k)`. Position 0 is the declared plan: nothing recorded is shown. `wf status --at K` is the CLI twin (I11).

**Patches from the monitor (`wf apply`, S26, S44).** The page never writes. Its check composer produces a patch that the user copies or downloads. A patch is data: each check names one of nine forms and fills its slots, and `wf apply` writes the Python line from its own table. No Python from the patch is parsed or run, so there is no grammar to escape.

```json
{"wf_patch": 2, "script": "analysis.py", "script_sha": "<island.meta.script_sha>", "title": "checks added from the monitor",
 "checks": [{"form": "rows", "name": "clean_rows", "on": "clean", "n": 1000, "blocking": true},
            {"form": "field", "name": "balance_ok", "on": "balance", "field": "max_smd", "op": "<", "value": "0.1"}]}
```

| Form | Slots | Line written (`N` the name, `R` the reference) |
|---|---|---|
| `rows` | `n`, an integer of at least 1 | `check(N, R, lambda d: d["rows"] >= n)` |
| `nulls` | | `check(N, R, lambda d: d["nulls"] == 0)` |
| `field` | `field` (text), `op` (`< <= > >= == !=`), `value` (a number written as text) | `check(N, R, lambda d: d[F] op value)` |
| `keep` | `other`, a reference | `check_rows(N, R, O)` |
| `budget` | | `check_budget(N, R)` |
| `notfrom` | `other`, a reference | `check_lineage(N, R, must_not=[O])` |
| `from` | `fn`, a Python identifier | `check_lineage(N, R, must=[FN])` |
| `reviewed` | | `check_reviewed(N, R)` |
| `conf` | | `check_confirmatory(N, R)` |

`blocking: true` adds `, blocking=True`. A reference equals the `var` of a current recorded result as the monitor shows it (`clean`, `res[k]`, `x[0]`) and is written as Python (`res["k"]`); strings are written as JavaScript's `JSON.stringify` writes them, so the page's preview is exactly the line that lands. `wf_patch` is 2, `script_sha` is the script's sha as it is now, the title is one line of 1 to 120 characters, there are 1 to 50 checks with only the keys their form takes, and no check name is already used. A valid patch appends `\n\n# %% <title>\n<line>...` and does not run it; an invalid one changes nothing, prints its reasons and exits 1. Contracts section 11 is the full rule.

### 4.10 Notebook export

The page and the CLI must produce the same notebook (S36), so the layout is fixed byte for byte.

**Target** $T$: a live claim name (page: `claim:<name>`), a current result's name, key or variable (page: the node key), or `*` for the whole script (S34). Export refuses only when the target is not a live claim or a current step with a cell.

**Cells, in order.**

1. Markdown. Its source, as a list of strings:

   ```text
   "# Rerun: <label>\n"
   "\n"
   "Exported from the wf ledger of `<script>` (run <n>, <time>).\n"
   "\n"
   ```

   `<label>` is the claim or result name, or `the whole script` for `*`. `<n>` is the last run. `<time>` is that run's `run_start.ts` as `YYYY-MM-DD HH:MM UTC`. Then, for a slice, two items (the first ends in one space):

   ```text
   "This notebook holds <k> of the script's <N> cells: the ones `<label>` depends on. "
   "It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n"
   ```

   For `*`, one item:

   ```text
   "This notebook holds all <N> of the script's cells. It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n"
   ```

   With overrides, two more items, where `<json>` is `json.dumps(overrides, separators=(",", ":"), ensure_ascii=False)` with numbers formatted as JavaScript formats them, so it equals `JSON.stringify`:

   ```text
   "\n"
   "**Overrides in effect:** `<json>`. Results downstream of them are expected to differ, and the claims keep their original wording.\n"
   ```

2. The shim: the WF-CORE block (hashing, digests, seeds, claim rendering, digester and serializer registries) plus plain implementations of the verbs, verbatim from `island.export.shim`. `step` calls the function with its recorded seed, hashes the result and compares it with the recorded hash. `decide` returns its value, or an override typed as in 4.5.
3. The data line: `_WF.update(json.loads(<a JSON string literal of the payload>))`. Payload: `{"expected": {step name: [{"occ", "out", "digest", "seed"}, ...]}, "frozen": island.frozen, "overrides": {...}}`. `expected` lists the steps of the included cells in cell order, then event order.
4. The included script cells, in script order, verbatim, each as `# %% <title or "cell <i>">\n<src>`.
5. `wf_report()`.

**Slice rule.** The page's slicer is the reference. Computed in this order:

1. `need` = the dependency closure (cell `deps`, transitively) of the target's cell, together with every cell that registers. A cell registers when some line of its source, with everything from `#` to the end of the line removed, matches `(^|[^\w.])register_(digester|serializer)\s*\(`.
2. Repeat until nothing changes: let `last` be the largest index in `need`. Every cell with non-empty `warnings` whose index is below `last` and is not in `need` is added, with its dependency closure.

Export never refuses for a warned cell (S35): the cell is included. Dependencies between cells come from the names each cell binds and reads. Over-inclusion is safe; under-inclusion is not.

**Cell and notebook objects.** Markdown: `{"cell_type": "markdown", "metadata": {}, "source": [...]}`. Code: `{"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": [...]}`. A source list is the text split on `\n` only (not `\r` or other line breaks), each piece but the last keeping its `\n`, and an empty last piece dropped. Notebook: `{"cells": [...], "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}`. The CLI writes it with `json.dump(nb, f, indent=1, ensure_ascii=False)`.

**S36 equality.** Both files parse; same number of cells; equal cell types; equal sources compared as joined strings, except the data line, whose payload is compared after `json.loads` of its string literal.

**Verdicts.** A reproduction (`--cold`, the notebook's report) gives each result one of four: **identical** (same content hash); **equal within tolerance** (the hashes differ, but the digest shows the whole value and every shown number agrees within a relative $10^{-9}$); **summary matches only** (the digest shows only a summary, such as an array's shape, min, max and mean or a table's head, and it agrees: not a reproduction); **differs**. Only the first two count as reproduced. A table counts as whole only when its index is the default and its digest shows every row and column.

**`wf_report()`** prints, in order: one reproduction line per result (`identical`, `equal within tolerance`, `summary matches only (not a full check)` or `differs`), then `<m> of <n> results match the recorded run.`; when overrides are active, the what-if banner; the checks; when overrides are active, the banner again directly above the claims (gap 19); the claims.

Rules:

- Cells are copied, never rewritten. The only generated code is the shim and the data line.
- Order, lineage, count and review outcomes are facts about the ledger. A notebook carries them as recorded. When an override is active they are reported as not applicable, and the report says the run is a what-if whose downstream results are exploratory.
- The same notebook must come out of the CLI and out of the page, equal under the S36 rule.
- A what-if notebook reuses recorded seeds; `wf exec --set` derives new ones (4.4). Unseeded randomness downstream of an override can differ between the two.

### 4.11 CLI

`wf <command> script ...`: `python -m wf` for the package, `python wf.py` for the single file. `script` is the path of the `# %%` script; its ledger is `.wf/` beside it. `wf --help` lists the commands, `wf <command> --help` one command's arguments, `wf --version` the version.

The next two tables are the whole command line. They are generated from the command registry, which is what `cli.main` gives to argparse, so they list what the parser takes and nothing else; a test compares them with `--help` (S71). Commands are in the order `--help` lists them in the package.

<!-- wf:gen cli -->
| Command, with every argument | Does (the parser's help) |
|---|---|
| `wf why script ref` | why a claim or result says what it says |
| `wf trace script ref` | the story of a result, a decision or a column over time (NAME@N: around version N) |
| `wf show script ref [--code]` | one result in full |
| `wf diff script a b` | two versions: what caused the difference and what it did |
| `wf lessons script [--json] [--type TYPE] [--export FILE]` | fixes, revisions, selections, replications, dropped checks and open flags, with cause and effect |
| `wf find script [--kind KIND] [--name NAME] [--status STATUS] [--tag TAG] [--group GROUP] [--run RUN] [--col COL] [--text TEXT] [--up X] [--down X] [--limit N] [--all]` | filter results, refs, decisions, checks and claims on any mix of dimensions |
| `wf graph script` | the whole graph as JSON nodes and typed edges |
| `wf view script` | rebuild the HTML monitor from the ledger |
| `wf exec script [--set NAME=JSON] [--cold] [--strict] [--live]` | run a script; only new work is computed |
| `wf plan script` | show what the script declares, without running it |
| `wf status script [--at K]` | one-screen summary of the ledger |
| `wf log script [--from K] [--to K] [--kind KIND] [--limit N]` | list ledger events, one line each (the page's ledger view) |
| `wf submit script` | exit non-zero unless the last run is clean and no blocking check fails |
| `wf review script target [--ok] [--reject] [--by BY] [--note NOTE]` | record a review of the current version of a result or decision |
| `wf apply script patch` | append checks composed in the monitor to the script, after validation |
| `wf gc script` | remove the cache files of results that are not current; the ledger is not touched |
| `wf export script --target TARGET -o OUT [--set NAME=JSON]` | write a standalone notebook for a claim, a result, or the whole script (--target '\*') |

| Command | Option | Meaning (the parser's help; empty where it has none) |
|---|---|---|
| `show` | `--code` | also print its source, uncut |
| `lessons` | `--json` | one JSON object per lesson, one per line |
| `lessons` | `--type TYPE` | only lessons of this type (open: flags and failures; dropped: failing checks that left the script) |
| `lessons` | `--export FILE` | append the lessons to a shared JSON-lines file, skipping those already in it |
| `find` | `--kind KIND` | result, ref, decision, count, check or claim |
| `find` | `--name NAME` | a name, or a pattern with \* ? [ ]; a plain word matches every name that contains it |
| `find` | `--status STATUS` | current, dead or error (results); pass, fail or flag (checks) |
| `find` | `--tag TAG` | a result's order tag: confirmatory or exploratory |
| `find` | `--group GROUP` | the results of one group, as named in step(..., group=...) |
| `find` | `--run RUN` | what run number RUN first recorded |
| `find` | `--col COL` | the tables that carry this column |
| `find` | `--text TEXT` | text in a name, source, reason, value, parameter, warning, check detail or claim, case ignored |
| `find` | `--up X` | only what X rests on (a claim: the results it cites and everything upstream of them) |
| `find` | `--down X` | only what rests on X |
| `find` | `--limit N` | list at most N hits. Without --all an answer stays one screen of 30 lines: when more hits match than fit, it lists 29 and a last line saying how many more match and how to narrow |
| `find` | `--all` | no one-screen cut: list every hit, or the first N with --limit N |
| `exec` | `--set NAME=JSON` | override a decision for this run; may be repeated |
| `exec` | `--cold` | ignore the cache and compare every result with the record |
| `exec` | `--strict` | exit 2 when a blocking check fails |
| `exec` | `--live` | rebuild the monitor after every cell |
| `status` | `--at K` | the status as derived from the events with seq <= K (the page's replay) |
| `log` | `--from K` | from event K |
| `log` | `--to K` | up to event K |
| `log` | `--kind KIND` | one event type: run_start, run_end, cell, step, verify, decide, count, ref, check, claim, review, peek, repair |
| `log` | `--limit N` | at most N lines (default 30) |
| `review` | `--ok` | record the verdict ok |
| `review` | `--reject` | record the verdict reject |
| `review` | `--by BY` | who reviewed (default reviewer) |
| `review` | `--note NOTE` | a note kept with the review |
| `export` | `--target TARGET` | a claim name, a result's name, key or variable, or '\*' for the whole script; required |
| `export` | `-o, --out OUT` | the notebook file to write; required |
| `export` | `--set NAME=JSON` | override a decision in the notebook, as exec --set does; may be repeated |
<!-- wf:gen-end cli -->

What each command does, and how it exits. This table is written by hand and describes the tool as it behaves; the test of S71 checks that it has a row for every command.

| Command | Does | Exit codes |
|---|---|---|
| `why` | Why a claim or result says what it says | 0. 1 the address does not resolve |
| `trace` | The story of a result, a decision or a column; `NAME@N` centres it on version N | 0. 1 the address does not resolve |
| `show` | One result in full, bounded; `--code` prints its source uncut | 0. 1 the address does not resolve |
| `diff` | Two versions: what caused the difference and what it did | 0. 1 either address does not resolve |
| `lessons` | What the analysis taught, with cause and effect; `--json` one JSON object per line; `--export` appends the lessons a shared file does not have yet | 0, also when there are none, and for a `--type` no lesson has. 1 `--export` cannot write the file |
| `find` | One line per match, on any mix of filters (4.12) | 0 at least one match. 1 no match, a value a filter does not take (`--kind`, `--status`, `--group`, `--run`, `--limit`), or an `--up` or `--down` address that does not resolve; the line names what it takes |
| `graph` | Nodes and typed edges as JSON | 0 |
| `view` | Rebuild the monitor from the ledger | 0 |
| `exec` | Run; compute only what is new | 0 the run ended ok, even with a blocking check failing: that is for `--strict` and `submit`. 1 a cell failed, or the script cannot be read. 2 the run ended ok but, with `--strict`, a blocking check fails or the ledger is refused (4.6), or, with `--cold`, a result was not reproduced. 3 locked. A failed cell gives 1 whatever the flags |
| `plan` | Print what the script declares, without running it, and rebuild the monitor, which draws it | 0. 1 the script cannot be read |
| `status` | One-screen summary; with `--at K`, the state at ledger position K as the replay shows it | 0, also with no ledger and for a K outside it (the answer is `0 runs, last planned`, or the whole ledger) |
| `log` | The event list, the Ledger view's twin: one line per event, the last `--limit` lines when more match | 0, also when no event matches (`no event matches`). 1 `--kind` is not an event type of 4.3; the line names the types (S69) |
| `submit` | Gate: last run clean, no blocking check failing, and the ledger-derived checks agree when recomputed | 0 submittable. 2 not, which includes a script that was never run |
| `review` | Record a review of the current version of a result or decision, with exactly one verdict: `--ok` or `--reject` | 0 recorded. 1 nothing current has that name or key, or the verdict is missing or given twice (nothing is recorded). 3 locked |
| `apply` | Validate a data-form patch from the monitor and append the lines it names (4.9) | 0 appended. 1 the patch is invalid or cannot be read, and nothing changed. 3 locked |
| `gc` | Drop the cache files of results that are not current; the ledger is not touched | 0, also when there is no cache. 3 locked |
| `export` | Standalone notebook (4.10); `--target` may be `*` | 0 written. 1 no script at that path, no folder for the output, or a target that is not a live claim or a current result |

**Exit codes.** 0: the command did what was asked. 1: it could not. For `exec` that is a failed cell. For the others it is a name or address that does not resolve, a `find` with no match, a value an option does not take, an invalid patch, or a file that cannot be read or written. 2: a gate refused: `submit`, `exec --strict`, `exec --cold`. 3: another wf process holds the lock; only `exec`, `review`, `apply` and `gc` take it, and readers never wait. Three more hold for every command. A damaged ledger, an operating-system error or an error inside wf exits 1 with one line on stderr and no traceback (an internal error's traceback goes to a file under `.wf/`, S61). An interrupt exits 130. A command line the parser rejects (an unknown command or option, a missing argument, text where `--at`, `--from`, `--to` or `log --limit` wants a number) exits 2 with a usage message before anything runs: that is argparse's code, and it is the same number as a refused gate.

The codes are not even across commands of one kind, and the table says what each does today rather than what a rule would give (gap 64). A listing with nothing to list exits 0 from `log` and `lessons` and 1 from `find`. A script path that does not exist exits 1 from `exec`, `plan` and `export`, 2 from `submit`, 1 from the queries that look something up, and 0 from `status`, `log`, `lessons`, `graph`, `gc` and `view`, which answer as for an empty ledger (`view` writes a page). `find` and `log --kind` refuse a value they do not take; `lessons --type` and `status --at` accept any. `find --limit 0` is refused, `log --limit 0` is read as 2. One of these was changed, because it touched a gate: `review` with neither `--ok` nor `--reject` recorded `ok`, and `check_reviewed` reads that verdict, so `review` now takes exactly one of the two and otherwise exits 1 and records nothing (gap 67).

**Registry.** A module adds a command with `@command(name, help, arg(...), ...)` from `base.py` (4.13). The function takes the parsed arguments and returns an exit code. `cli.main` builds argparse from the registry, so each owner edits only its own module. Commands by owner: kernel `exec plan status log submit review apply gc`; monitor `view`; export `export`; query `why trace show diff lessons find graph`. `--help` lists commands in the order their modules were first imported. That order differs between the two builds in one place: `export` is last in the package and before `view` in the single file.

### 4.12 Query layer: the ledger as a knowledge graph

The ledger already holds a graph. Nodes are results, decisions, counts, claims, checks and reviews. Edges are what the run recorded: this result took that one as input, this decision fed that step, this claim cites that field. So there is no second store and nothing to keep in sync (I13). The query layer derives nodes and edges on demand and answers in plain text. On the POC ledger a query takes under 0.1 s, and it never loads data: it reads only the ledger.

This is what keeps retrieval free of noise. No edge is extracted or guessed by a model. An edge exists because code ran.

**Node kinds.** Six, each with its id form. Every edge endpoint is one of these ids (S43).

| Kind | Id |
|---|---|
| result (a by-reference input is a result of kind `ref`) | `<key>` |
| decision | `<key>` |
| count | `<key>` |
| claim | `claim:<name>` |
| check | `check:<name>` |
| review | `review:<seq>` |

**Edge types.** A closed list of ten.

| Edge | From, to | Exists when |
|---|---|---|
| `input` | result, result | A step takes a result |
| `decides` | decision, result | A step takes a decision |
| `evidence` | result, decision | `decide(..., evidence=[...])` |
| `cites` | claim, result and field | A claim template uses a field |
| `checks` | check, result | A check is evaluated |
| `revises` | decision value, the value before it | A decision gets a new value |
| `supersedes` | version, the version before it | Derived: same name, order of first appearance |
| `reviews` | review, the exact version reviewed | `wf review` |
| `counts` | count, each alternative | `trials(group)` |
| `replicates` | confirmatory result, exploratory result | Derived: same function and same non-data arguments, different data |

**Questions.** Every command takes the script path first. The table leaves it out.

| Command | Question | Shape of the answer |
|---|---|---|
| `wf lessons` | What did this analysis teach? | Contrasts, each with a cause and an effect |
| `wf why X` | Why does this claim or result say what it says? | Its numbers and the result each came from; the call; the data path; each decision with its reason, revisions and reviews; the checks on the path, failures first; why it is confirmatory or exploratory. For a claim, the decisions and checks behind every result it cites, not only its primary (S39). |
| `wf trace X` | What is the story of this over time? | Every version, why each was replaced, what that did to the output, what it feeds, which claims rest on it |
| `wf trace COLUMN` | Where does this variable go? | Where it is born, where it is carried and how its distribution changes, where it ends and what comes out instead, where it is named, which claims are downstream |
| `wf diff A B` | What differs? | Cause, followed to the root: a decision, code, a helper, a constant, a parameter or a rewired input. Effect: the fields that moved. |
| `wf find` | Which things match? | One line per hit. Filters combine: `--kind --name --status --tag --group --run --col --text --up --down` |
| `wf show X` | Everything about one result | Call, output fields or column summary, checks, order. `--code` adds the source. |
| `wf graph` | The whole graph, for another tool | JSON: nodes and typed edges |

**Addressing.** A name means its current version. `name@2` is its second version. A script variable works, and so does a key prefix of six or more characters, a claim name, or a column name. When a word is both a result and a column, `trace` answers both readings. An address that does not resolve, or a query that finds nothing, exits 1.

**Rules for every answer.**

1. One screen: 30 lines or fewer by default. If more would match, say how many and how to narrow. A hard guard sits behind every text answer, so no command can exceed it. On the large fixture the POC printed 59 lines for one `trace` and 41 for `find --status dead`.
2. One line per thing, and every line carries a name or id that can go straight into the next query.
3. Recorded facts only. Cache reuse and unchanged repeats never appear.
4. Plain text. JSON only from `wf graph` and `wf lessons --json`.
5. Where an answer stops being exact, its first line says so. A column trace is by name, not by column-level lineage. Where the name ends, the answer lists the new columns or fields that come out, so the next hop is one query away.

**Lessons.** A lesson is a contrast with a cause and an effect.

| Type | Detected from | Cause | Effect |
|---|---|---|---|
| fix | A check that failed and later passed | The difference between the failing and the passing version | What changed in the output; the check's detail before and after |
| revision | A decision that got a new value | The stated reason | The fields that moved in each dependent result |
| selection | A group with more than one alternative | The decision that cites one as evidence | The alternatives side by side |
| replication | The same analysis run once on exploration data and once on protected data | Different data | The fields that moved |
| open flag, open failure | A check failing now | | Its detail |
| budget | Protected data used beyond its budget, or peeked at | | Uses and peeks |
| lesson, caveat | `claim(..., kind="lesson")`, written by the agent | | The sentence, with its numbers bound to results |

The derived types need no model. They hand the agent the contrast pairs that lessons are made of, and the agent only words them. Authored lessons are ordinary claims, so their numbers are bound like any other.

From the POC ledger:

```text
$ wf lessons analysis.py
lessons from analysis.py (11 runs)
lesson      dedupe_lookup_first: The vendor lookup has 43 rows for 40 vendors. Dedupe it before any join, or spend is double counted.
fix         join_keeps_rows failed in run 2 and passed in run 4
            cause: input vendor_map of join_vendor rewired load_vendor_map -> dedupe_vendor_map
            effect: rows 6,211 -> 5,760
            before: 6,211 rows out, 5,760 rows in  after: 5,760 rows out, 5,760 rows in
revision    decision outliers changed in run 7 after 3 results existed: {"method": "winsorize", "q": 0.99} -> {"method": "winsorize", "q": 0.975}
            why: Three teams made large one-off purchases after month 13. Clip harder so they do not drive the variance.
            effect on est_naive: effect 0.4935 -> 0.4864; se 0.08518 -> 0.08413
            effect on est_adj_headcount: effect 0.01456 -> 0.01363; se 0.05796 -> 0.05731
            effect on est_ancova: effect -0.0616 -> -0.06197; se 0.01402 -> 0.01394
selection   spec: 6 tried, 3 in the script now; chosen "ancova" by decision spec
            est_naive: effect=0.4864, se=0.08413, effect_pct=0.6265
            est_adj_headcount: effect=0.01363, se=0.05731, effect_pct=0.01372
            est_ancova: effect=-0.06197, se=0.01394, effect_pct=-0.06009
replication est_ancova on explore (exploratory) vs confirm on holdout (confirmatory): same analysis, different data
            effect -0.06197 -> -0.05068; se 0.01394 -> 0.02655; effect_pct -0.06009 -> -0.04941; ci_lo_pct -0.08543 -> -0.09761; ci_hi_pct -0.03405 -> 0.001353; p 8.825e-06 -> 0.05626
open flag   groups_comparable on balance: max SMD 1.09
open flag   significant_at_alpha on confirm: p = 0.056 against alpha 0.05
```

```text
$ wf trace analysis.py join_vendor
join_vendor: 2 versions
  @1 cbbdabba  run 2  dead end table 6,211 x 5
       failed join_keeps_rows: 6,211 rows out, 5,760 rows in
       replaced because: input vendor_map of join_vendor rewired load_vendor_map -> dedupe_vendor_map
       effect: rows 6,211 -> 5,760
  @2 bd537b79  run 4  current  table 5,760 x 5
data path: load_teams > load_program > load_spend > join_vendor
feeds: build_panel
claims that rest on it: effect (confirmatory), explore_estimate (exploratory), naive_gap (exploratory), placebo (exploratory)
```

```text
$ wf trace analysis.py spend          # second half of the answer: the column reading
column spend  (matched by name: wf records tables, not column-level lineage)
  born    load_spend             run 1  5,760 rows, 0 nulls, min 8310 mean 7.278e+04 max 5.185e+05
  carried join_vendor            run 4  5,760 rows, 0 nulls, min 8310 mean 7.278e+04 max 5.185e+05
  ends at build_panel (table; new columns: pre, post, pre_h1, pre_h2, soft_share, log_hc)
  named in the code of: load_spend, build_panel
  named in cells: [0] setup, [2] first look, [5] team panel
  claims downstream of where it is born: effect (confirmatory), explore_estimate (exploratory), naive_gap (exploratory), placebo (exploratory)
  also in dead ends: join_vendor@1

$ wf trace analysis.py post           # the next hop
column post  (matched by name: wf records tables, not column-level lineage)
  born    build_panel            run 5  240 rows, 0 nulls, min 9.291 mean 11.01 max 12.46
  carried explore                run 5  168 rows, 0 nulls, min 9.564 mean 10.99 max 12.46
  carried holdout (protected)    run 5  72 rows, 0 nulls, min 9.291 mean 11.04 max 12.21
  ends at balance (record: smd_log_hc, smd_pre, max_smd, ...)
  ends at est_naive, est_adj_headcount, est_ancova, confirm (record: effect, se, effect_pct, ...)
  ends at placebo_test (record: effect, se, effect_pct, ...)
  named in the code of: build_panel
  named in cells: [5] team panel, [7] choices made before estimating
  named in decisions: analysis_plan
  claims downstream of where it is born: effect (confirmatory), explore_estimate (exploratory), naive_gap (exploratory), placebo (exploratory)
```

```text
$ wf find analysis.py --status dead
result   join_vendor          cbbdabba  run 2  dead    table 6,211 x 5
decision outliers             1c4798e2  run 6  dead    {"method": "winsorize", "q": 0.99}
result   est_naive            13e33d2f  run 6  dead    effect=0.4935, se=0.08518
result   est_adj_headcount    30756811  run 6  dead    effect=0.01456, se=0.05796
result   est_ancova           3b848870  run 6  dead    effect=-0.0616, se=0.01402

$ wf find analysis.py --status flag
check    groups_comparable    contract run 11 flag    max SMD 1.09
check    significant_at_alpha contract run 11 flag    p = 0.056 against alpha 0.05

$ wf find analysis.py --down holdout
result   confirm              9fd3c5b9  run 9  current effect=-0.05068, se=0.02655  [confirmatory]

$ wf find analysis.py --col soft_share --kind result
result   build_panel          d2111094  run 5  current table 240 x 10
result   explore              8a5f3ada  run 5  current table 168 x 10
result   holdout              479d9d4b  run 5  current table 72 x 10

$ wf find analysis.py --text winsor
decision outliers             1c4798e2  run 6  dead    {"method": "winsorize", "q": 0.99}
decision outliers             bba1c7f9  run 7  current {"method": "winsorize", "q": 0.975}
```

**Beyond one analysis.** `wf lessons --json` prints one object per lesson: its type, title, lines, and the ledger ids it rests on. `wf lessons --export FILE` appends them to a shared file. A lesson's identity there is ledger path + type + title + ids: a lesson whose wording changes in a later run is appended as a new line, and the old line stays. A project memory can file the sentence and keep the ids as pointers back into the ledger, so the memory stays small and the evidence stays exact. Patterns across analyses are then a group-by on type and cause over those lines. Nothing in the kernel depends on this.

### 4.13 Packaging rules

The tool ships as one file, but several owners write it in parallel. So it is built as a package, `wf/`, that `python -m wf` runs from the repo root, and phase 5 concatenates the modules into `dist/wf.py`. These rules make the concatenation safe. A layout test enforces 1 to 3, and the packager, `tools/package.py` (Appendix A), refuses to build a module that breaks one.

**Module order.** The import graph is acyclic, and a module imports only modules before it: `base`, `core`, `ledger`, `cells`, `derive`, `shim`, `island`, `query`, `export`, `monitor`, `kernel`, `cli`.

1. **Relative, top-level imports.** Siblings are imported only at module top level, as `from .module import a, b` or `from . import module`. Never `import wf...`, and never a relative import inside a function.
2. **Unique top-level names.** No two modules define the same top-level name. Give private helpers a module-specific name when in doubt.
3. **Standard library at module level.** Module-level imports are standard library only (I9). Optional libraries (pandas, numpy, pyarrow, duckdb) are imported inside functions, guarded.
4. **No module reads its own file**, except through two functions. `shim._core_src()` reads the file that defines `chash`, so it works in both the package and the single file. `monitor._template()` returns `_TEMPLATE_INLINE` when the packager has set it, so the template is inlined in the single file.
5. **The WF-CORE block** in `core.py`, between `# ==== WF-CORE-BEGIN ====` and `# ==== WF-CORE-END ====`, stays self-contained: its own imports, no names from other modules. It is pasted into notebooks verbatim. It holds hashing, digests, seeds, claim rendering, and the digester and serializer registries.
6. **The command registry.** `base.py` holds the version, the verbs (`VERBS`, `CHECK_VERBS`), `WfError`, the command registry and `--set` parsing. Importing a module registers its commands; `cli.main` builds argparse from the registry (4.11). No owner edits a shared argument parser.

**What the packager writes.** `tools/package.py` is the reference; this is what to check it against. `dist/wf.py` is, in order: a header (the shebang line, then a docstring that names the version and the sources hash); any `from __future__` lines; then the text of each module in the module order above, followed by `__init__` and `__main__`. Each module sits under a line of `# `, 64 `=` and ` wf/<module>.py`, with its relative imports removed (`from .a import b as c` leaves `c = b`) and the blank lines at its ends trimmed. `__init__` comes after `cli` because it only sets `__version__` and `__all__`; `__main__` comes last because it calls `main()` when the file is run. The module order is read from the `Import graph` line of `contracts/README.md`.

- **The sources hash** in the header is the first 32 hex digits of sha256 over, for each of those modules in that order, the bytes `wf/<module>.py`, a NUL, the module's text and a NUL, and then `wf/monitor.template.html`, a NUL and the template's text.
- **The template.** In the package `monitor.py` has the top-level line `_TEMPLATE_INLINE = None`, and `_template()` reads `wf/monitor.template.html` from beside the module. The packager replaces that line with `_TEMPLATE_INLINE = """..."""  # wf/monitor.template.html`: a triple-quoted literal of the template's text in which every backslash is doubled, every third double quote in a row and every double quote at the very end is written `\"`, and a control character other than newline and tab is written `\xNN`.
- **Checks.** The build stops, with one line per problem and nothing written, when a module breaks a rule above, when the single file does not parse, when the literal does not evaluate to the template exactly, or when the WF-CORE block differs from `core.py`'s. Two builds of the same sources are byte-identical.
- **After the single file.** The packager copies it to `skills/wf/wf.py` where `skills/wf/SKILL.md` exists, rewrites the generated parts of this plan where the plan is in the folder (the appendices, section 0's numbers and 4.11's tables), and writes the sha256 of every build source to `.specs/wf/MANIFEST.sha256`. In a tree split from this plan the rewrite changes nothing (S70).

Three things in the package cannot be found by reading names, so a tool that cuts the single file back into modules gets them wrong; the package is carried so that nobody has to. The kernel fills a script's namespace with `globals()[v] for v in VERBS`, so `kernel.py` must import every verb, `register_digester` and `register_serializer` included, though it never names them otherwise. `__init__`'s `__all__` names its exports as strings. And the order in which modules are first imported is the order of commands in `--help` (4.11).

Interfaces between owners: `island.load_state(script)` opens the ledger beside the script and returns the derived state plus `meta`, `plan` and `export.shim`. `monitor.build_island(script)` adds `ask`; `monitor.render(island)` returns the page; `monitor.view(script)` writes it. Status, submit, queries and export read `load_state`.

Tests choose the wf under test with `WF_CMD`: `pkg` (default, `python -m wf`), `poc` (the repository's `poc/wf.py`), `dist`, or a path to a `wf.py`. A value that is a path that exists is taken whole, so it may hold spaces; any other value is split as a shell would split it, so `-I /path/to/wf.py` passes a flag to Python. Tests drive the CLI and import `wf` only for pure functions (`derive`, `render`). The same suite therefore runs against the POC, the package and the single file.

---

## 5. The skill

The protocol lives in the tool. The skill is a decision table, one whole script and seven rules. The draft below is v0.1's; the built page is `skills/wf/SKILL.md` in the repository, and what the trials of phase 6 changed in it is listed after the draft.

````markdown
---
name: wf
description: Run any data analysis as a recorded, reproducible workflow with an HTML monitor and an agent-free notebook export. Use for data analysis, hypothesis tests, causal studies, feature engineering and model fitting, or whenever numbers will be reported.
---
# wf: recorded analysis

Write the analysis as one `# %%` script. After every change run `python wf.py exec analysis.py`. The run prints only what is new.

| You are about to | Do this |
|---|---|
| Look at something quickly | Plain Python in its own cell. Read data with `h.value`. Free, logged, not citable. |
| Compute something you may report or build on | `x = step(fn, inputs..., name="...")` |
| Choose among options or set a threshold | `c = decide("name", value, why="...", evidence=[...])`, then pass `c` into the steps it affects |
| State what a result must satisfy | `check("name", x, lambda d: ...)`. Add `blocking=True` only for conditions that must hold. |
| Hold data back for confirmation | `step(split, ..., protect=True, budget=1)`. Use it once, after every choice is fixed. |
| Try alternatives | The same step in a loop with `group="..."`. Leave the losers in the script or delete them; the ledger keeps them either way. |
| Report a number | `claim("name", "text {r.field:.1%}", r=result)`. Never type a number yourself. |
| Keep something you learned about the data or the process | `claim("name", "text {r.rows}", kind="lesson", r=result)` |
| Come back to an analysis, or lose the thread | `python wf.py lessons analysis.py`, then `python wf.py why analysis.py <claim>` |
| Find where something comes from or what depends on it | `python wf.py trace analysis.py <result or column>`, or `find --up X` / `--down X` |
| Finish | `python wf.py submit analysis.py` exits 0 |

Rules

1. Never write to `.wf/`. The runner owns the ledger.
2. A step function takes its inputs as arguments and returns its result. No global data, no editing inputs in place.
3. One name per logical result. In a loop, pass `name=`.
4. When a check fails, look first, then fix the cause. Do not tune until it passes: the ledger counts attempts.
5. Do not read protected data outside a step. A peek is recorded and spends the budget.
6. One idea per cell. Edit a cell in place when it was wrong. Append a cell when you are adding.
7. Ask the ledger before you reread the script or your own earlier output. Its answers are exact and fit one screen.

The monitor is `monitor.html` beside the script. For a rerun without you: `python wf.py export analysis.py --target <claim or result> -o rerun.ipynb`.
````

What the built page has that the draft does not, each from a measured failure (section 12, gap 68):

- **A description that says when.** "Use when an analysis will be handed over, reviewed, revisited in a later session or reported from, when it holds data back for a confirmatory result, or to read or audit an analysis that was run with wf. A quick one-off number does not need it." The draft's "any data analysis" sends every small task through wf, where it costs 1.6 times the tokens and changes no answer.
- **One whole script that runs as it stands**, about 35 lines: two files read with `ref`, a look cell, a join with `check_rows`, a check on a table's summary, a check on two results, a decision, a seeded bootstrap that takes no seed argument, and a claim citing results and the decision. With only the table of rows, every agent opened the API page, and the weaker model's first run failed about once per analysis.
- **Three sentences under the script**: a handle is its data only inside a step (`h.value` elsewhere); a check's function gets one argument per handle, each the small view, never the rows; a claim cites fields by dotted path.
- **Run the tool where it is.** `python <the skill's folder>/wf.py ...`; the draft's "copy it beside the script" was refused by the agents' sandbox seven times in one pilot.
- **Rows for reading a data file, for a join (`check_rows`, which argument is which), and for auditing an analysis someone else ran** (ask, do not run; what `fix`, `open flag`, `budget` and `dropped` mean in `lessons`). The holdout row names `check_budget`.

Two modes, same tool:

- **Trace-first (default, for discovery).** No plan is required. The agent explores, the ledger records, and the graph is a map of what was tried.
- **Plan-first (for repeatable pipelines).** The agent writes stubs and verb calls, runs `wf plan`, and the human approves the graph and exit conditions before anything executes.

What the skill's reference files must also say, from the v0.1 build:

- Replicates of the same call need distinct `seed=` values. Identical calls collapse into one result (4.4).
- A what-if notebook and `wf exec --set` can differ on unseeded randomness downstream of an override (4.4).
- Look cells must not have side effects (gap 17).
- Never open a ledger or cache you did not make: cached results are pickles, and loading one runs code (gap 13).
- A DuckDB table goes in through `ref(location, fingerprint)`, with the fingerprint function written by the caller; a file goes in through `ref(path)` alone (4.1).

---

## 6. Optional hook layer

Build this last, and only if the behavior experiment in section 12 shows the hook-free version leaks. Every row works without the right-hand column.

| Guarantee | Without hooks | What a hook adds |
|---|---|---|
| Results come from recorded code | Claims accept only handles; reports assemble only from the ledger | `PreToolUse` can refuse tool calls that fall outside what the current stage allows |
| Complete record of tool use | The ledger covers everything run through `wf`; the session transcript covers the rest after the fact | `PostToolUse` receives each call's input and response as it happens |
| Review before a task line closes | `check_reviewed(..., blocking=True)` and `wf submit` | `TaskCompleted` can refuse to mark the task complete |
| A required function ran | `check_lineage(..., must=[...])` | A hook that matches the `Skill` tool can require or trigger it |
| No finishing with blocking failures | `wf submit` exit code | A `Stop` hook can run `wf submit` and refuse to stop |

Facts checked against the Claude Code docs on 2026-12-06. Check them again against the build in the target environment:

- Hooks can be declared in a skill's frontmatter, so the layer can ship inside the skill.
- A `PreToolUse` hook that matches `Skill` fires when the model calls the tool, and not when a person types `/skillname`. Do not rely on it as the only trigger.
- With Code Mode on, tool calls made from the generated JavaScript still pass permission rules and `PreToolUse` hooks under each tool's usual name. The code itself is visible to a hook on the `REPL` tool as `tool_input.code`.
- Code Mode is experimental, runs only in interactive terminal sessions, and is not offered through gateways or to organizations on zero data retention. `wf` borrows its pattern and does not depend on it.

---

## 7. What the POC proved

The POC is the kernel, the monitor template, a scripted 11-run session and a scenario suite. No model was in the loop: `demo/session.py` rewrites the script the way an agent would and calls `wf exec`.

### The demo analysis

Synthetic data: 240 teams, 24 months of spend, a vendor program that starts in month 13 with a true effect of -6%. Two problems are planted: a lookup table with duplicate keys, and enrollment that depends on team size.

| Run | What the "agent" did | What the ledger shows |
|---|---|---|
| 1 | Load four tables, look | 4 results |
| 2 | Join the vendor lookup | Blocking check fails: 6,211 rows out, 5,760 in |
| 3 | Look at the lookup table | Three vendors listed twice. Nothing recomputed. |
| 4 | Dedupe, join again | Check passes. The failed join stays as a dead end. |
| 5 | Team panel, 70/30 split | Holdout marked protected, budget 1 |
| 6 | Fix the plan and the outlier rule, try 3 specifications | Advisory flag: groups differ, max SMD 1.09 |
| 7 | Change the outlier rule | Decision flagged as revised after 3 results existed. 3 new results, 3 dead ends. |
| 8 | Choose ANCOVA, run a placebo; the owner approves the choice | Review bound to that version of the decision |
| 9 | Open the holdout once | Result tagged confirmatory. Budget 1 of 1. |
| 10 | State four claims and one lesson | 1 confirmatory, 4 exploratory |
| 11 | Cold verification | 15 of 15 results identical |

The result is worth reading. Exploration says -6.0% with a tight interval. The holdout says -4.9% with a 95% interval of -9.8% to +0.1% and $p = 0.056$, which misses the pre-set $\alpha = 0.05$. The claim says so, cites 6 specifications tried, and the monitor flags the significance check. Scenario S8 then shows what happens if someone tries a different specification on the holdout afterwards: the budget check fails and the new result is tagged exploratory.

### Numbers

| Measure | Value |
|---|---|
| Ledger | 303 events, 103 KB, 11 runs |
| Monitor | One file, 216 KB, no external URL |
| Results | 15 current, 4 dead ends, 3 decisions (1 revised), 10 checks, 4 claims and 1 authored lesson |
| Graph | 39 nodes, 83 edges, 10 edge types |
| Query answers | `why` for the main claim: 19 lines, 1,561 characters. `lessons`: 19 lines, 1,706 characters. `trace` for a result with two versions: 9 lines, 524 characters |
| Report printed to the agent | 6 to 24 lines, 235 to 1,043 characters per run |
| Unchanged rerun | 0.35 s wall, most of it Python and pandas starting |
| One query | Under 0.1 s wall. Queries read only the ledger and load no data. |
| Notebook for the main claim | 14 cells (10 of the script's 13), 47 KB. 15 of 15 results identical, in plain Python and in a Jupyter kernel |
| Notebook for one exploratory result | 11 cells: 7 of the script's 13 cells |
| Notebook built by the page's JavaScript | Same outcome: 15 of 15 identical |
| Override `spec` in the notebook | 13 of 15 match; the two downstream results differ, as they should |

### Scenarios

| # | Scenario | Result | Observed |
|---|---|---|---|
| S1 | Rerun of an unchanged script | pass | wf run 12: 13 cells, 0 computed, 15 reused |
| S2 | Blocking check fails: strict exec, submit | pass | exit 2 and 2; not submittable: blocking checks failing: join_keeps_rows |
| S3 | Fix passes, dead end kept | pass | history [False, True], 1 dead join |
| S4 | Revision flagged, k counts dead ends | pass | after_results=['est_adj_headcount', 'est_ancova', 'est_naive'], k=6 (3 current) |
| S5 | Confirmatory vs exploratory tags | pass | confirm=confirmatory est_ancova=exploratory |
| S6 | CLI notebook reproduces (plain Python) | pass | 15 of 15 results match the recorded run. |
| S7 | Lineage slice is smaller and still runs | pass | 11 cells vs 14; 13 of 13 results match the recorded run. |
| S8 | Override reruns downstream; budget gate fires | pass | wf run 12: 13 cells, 2 computed, 13 reused; holdout 2 of 1 uses; confirm now exploratory |
| S9 | A peek at the holdout is counted | pass | 2 of 1 uses, 1 peeks; confirm now exploratory |
| S10 | Helper edit invalidates dependents only | pass | wf run 12: 13 cells, 5 computed, 10 reused |
| S11 | Cold run flags a nondeterministic step | pass | wf run 2 (cold verification): 4 of 5 results reproduced |
| S12 | Failing step: recorded, then recovered | pass | exit 1 then 0; wf run 2: 4 cells, 1 computed, 4 reused |
| S13 | Scratch values cannot be cited | pass | exit 1 |
| S14 | Static plan before any run | pass | 17 declared nodes, 10 exit conditions, 5 claims, 0 runs |
| S15 | Live mode: page follows an open run | pass | mid-run: live=True status=running; after: live=False status=ok |
| S16 | Review is void once the reviewed thing changes | pass | no review recorded for this version |
| S17 | Required function bypassed: receipt check fails | pass | missing upstream: dedupe_vendor_map; join: 6,211 rows out, 5,760 rows in |
| Q1 | Why a claim says what it says | pass | 19 lines, 1562 chars |
| Q2 | Trace a result and a column over time | pass | result: 9 lines; column: 14 lines |
| Q3 | Lessons are derived with cause and effect | pass | ['fix', 'lesson', 'open', 'replication', 'revision', 'selection']; 19 lines |
| Q4 | Find on any dimension; graph has typed edges | pass | 39 nodes, 83 edges, 10 edge types |

### Measured in the v0.1 build

| Measure | Plan budget | Measured |
|---|---|---|
| POC regenerated from Appendix A of plan v0.1 | 21 of 21 | 21 of 21 on the POC, and again on the package split from it |
| Unchanged rerun of the demo | Under 1 s beyond startup, 3 lines or fewer | 0.18 s, 3 lines |
| S25: unchanged `exec` on the large fixture (24,000 events) | Under 2 s beyond startup | 0.46 s |
| S25: `wf view` on the large fixture | Under 3 s | 0.25 s |
| S29: the large monitor | Opens under 3 s, usable with groups collapsed | 70 to 80 ms (9 MB page); one replay step 7 to 13 ms |
| S38: every query on the large fixture | Under 1 s beyond startup, 30 lines or fewer | 0.13 s each, at most 30 lines |
| Phase 0 baseline, POC code on the large fixture (21,840 events, 1,943 nodes) | | Unchanged `exec` 0.52 s, `view` 0.26 s, queries about 0.16 s each; but `trace c49_00` printed 59 lines and `find --status dead` 41, so S38 failed |
| Replay equals derive on the prefix (gaps 1, 6) | 0 mismatches | 0 on the demo (303 events), on a failed-run ledger, and over 38 verifier positions including a killed run, in Python and in the browser |
| Scenarios before adversarial verification | All pass | 48 of 48 passed. The verifier then broke I1, I2, I3, I4, I6, I7 and I11 directly (gaps 24 to 32). |

### Not tested

- **Agent behavior.** No model ran. Whether an agent follows the skill, how much it explores under it, and what it costs in tokens are open. Section 12 tests them.
- **Scale.** The largest table has 5,760 rows and the ledger has 303 events.
- **Other analysis types.** One example: feature engineering, a small specification search, a hypothesis-style confirmation. No model fitting library, no time series.
- **Concurrency, interruption, Windows.**
- **The hook layer.** Nothing in section 6 is built.
- **Whether an agent uses the query layer well.** The answers are exact and small. Whether a model reaches for `wf why` instead of rereading is a behavior question for section 12.
- **The hosted save button.** The published copy of the monitor offers to save the notebook through its host. That path could not be exercised from the build sandbox.

The v0.1 build since covered scale on the large fixture (S25, S29, S38) and concurrency and interruption (S21, S22). It did not run phases 6 and 7, so agent behavior, the query layer in an agent's hands, and the hook layer are still untested.

---

## 8. What the POC gets wrong or skips

A build must close 1 to 12, 16, 18, 19, 21, 22, 24 to 33, 39, 41 and 44. The others are limits to state plainly, not bugs to fix. Gaps 24 to 38 were found by the adversarial verifier of the v0.1 build, after every scenario passed; gaps 39 to 46 by the packaging work and the hardening round; gaps 59 to 66 by an agent that rebuilt from this file alone, after the build. Status is what the v0.1 build did; a new build starts from the "What to build" column.

| # | Gap | What to build | Status in the v0.1 build |
|---|---|---|---|
| 1 | "Current" is a heuristic: touched by the last run, or by the one before if the last run failed | Explicit membership per run, and a `superseded_by` link from a dead end to what replaced it | Closed. Membership slots and `alive` intervals (4.6); 0 replay mismatches |
| 2 | Pickle only. No size policy, no eviction, no data by reference | Serializer registry, parquet for tables when available, by-reference handles with fingerprints, `wf gc` | Closed. Registry, parquet when it round-trips, `ref()`, `wf gc` (4.1, 4.4); S18, S20 |
| 3 | The fingerprint sees functions and plain constants defined in the script. It misses imported local modules, files read inside a step, and package versions | Record package versions per run. Fingerprint local modules. Warn on literal file reads inside a step (an undeclared input). | Closed (S23, S24), then widened by gap 29 |
| 4 | Hashes are 12 and 16 hex characters | 32 or more | Closed. 32 hex written, 10 or more read (4.4) |
| 5 | Table hashing relies on pandas and is not stable across pandas versions | Keep the tolerance rule as the fallback. Store library versions. Say so in the report. | Closed. `env` and `packages` per run; `--cold` names them on a difference |
| 6 | Replay logic exists twice: `derive()` in Python and a lighter version in the page | One written spec, and a test that the page's state at position $k$ equals `derive` on the first $k$ events | Closed. Replay spec (4.9); S28 |
| 7 | Several calls rescan the whole ledger (`trials`, `check_budget`, `check_confirmatory`) | Incremental indexes | Closed. S25: 0.46 s on 24,000 events |
| 8 | No locking. Two runs at once would interleave. A killed run can leave a torn last line. | A lock file. Tolerate and repair a torn last line. | Closed. Lock with exit 3, `repair` event (4.5); S21, S22 |
| 9 | Cell dependencies come from names only. `import *`, `globals()` and attribute mutation are invisible. | Keep over-inclusion, which is safe. Add warnings for the invisible cases. | Closed. Cell `warnings`; warned cells included in slices (S35) |
| 10 | The static plan handles straight-line code and comprehensions. Declared and actual nodes are matched by variable name. | Handle `for` loops with literal iterables. Record the variable on the step event instead of inferring it. | Closed. S27; `var` on the step event. Limit: gap 37 |
| 11 | In the monitor: the detail panel shows the latest state while the graph replays; no search; no collapsing for large graphs; the check composer only writes a line to paste | Detail follows the replay position. Search. Group collapse above about 60 nodes. `wf apply`. | Closed. S26, S29; the patch grammar was then tightened (gap 24) |
| 12 | The island escapes only `</` | Escape every `<` as `<` | Closed. Escaping `</` was not enough for every string |
| 13 | Loading a pickle runs code | Treat `.wf/cache` as trusted-only. Never load a cache from someone else. State it in the skill. | Kept. Pickled results are trusted code; the skill says so |
| 14 | Numbers in a claim are bound to results. The words are not. A claim can say "significant" beside $p = 0.056$. | Optional: `claim(..., requires=[check names])`, so a sentence can only be stated when named checks pass | Kept as an option. Not in the v0.1 build's scope |
| 15 | Without hooks, an agent can still learn about protected data through code that never goes through `wf` | Detect-only by design (I10). The hook layer is the prevention. | Kept. Phase 7 did not run |
| 16 | Default seeds depend on the order of same-named steps | Require unique names, or derive the seed from the node's inputs | Closed. Seed from name, input keys and literal parameters; consequences stated (4.4) |
| 17 | A look cell with side effects is skipped when cached | Document it: look cells must not have side effects | Kept. Documented. A look cell with warnings is never skipped (4.5) |
| 18 | Integers above $2^{53}$ lose precision in the page | Write them as strings in digests | Closed. Digests, decision values and run overrides reach the island as strings beyond $2^{53}$; the ledger keeps the numbers (S54) |
| 19 | A what-if notebook keeps the original claim wording | Print the what-if banner above the claims, as the POC does, and say so in the export view | Closed. Banner directly above the claims (4.10) |
| 20 | A column trace matches by name. A renamed or derived column ends the trace, and the answer lists what comes out instead. | Keep it by name. Do not attempt column-level lineage. | Kept. By design |
| 21 | Queries rebuild the whole derived state each time | Fine at POC size. Reuse the indexes from gap 7. | Closed. S38: 0.13 s per query |
| 22 | Lessons are per ledger | `wf lessons --export FILE` for a shared file. No automatic sync. | Closed. Lesson identity defined (4.12); S41 |
| 23 | Replication pairs are found only when the function and every non-data argument are equal | State the rule in the answer. Do not loosen it: a looser match would add noise. | Kept. By design |
| 24 | `wf apply` accepted any patch whose names the script binds. That ran arbitrary code four ways: a newline in a title, a lambda default named `__import__`, `lambda d: os.system(...)` when the script imports `os`, attribute chains to `__globals__` (I11) | A whitelist grammar (4.9) | Fixed in the hardening round |
| 25 | Three blocking checks with one name in a loop: the failing one was hidden by the last, and `submit` exited 0 (I7) | Repeats recorded as `name#2`, `name#3` (4.5) | Fixed in the hardening round |
| 26 | `check("c", [], ...)` or `check(3, ...)` wrote an event that made every later command crash for good. A check that could not be evaluated stopped the run (I7, I1) | Names are text. Recorded as failed with the reason; the run continues; derive tolerates (4.7) | Fixed in the hardening round |
| 27 | A `Handle` built by the script, a `Handle` subclass, or an in-place edit of a handle's digest put numbers in a claim that no result produced (I3) | Issued handles only; claims filled from the recorded digest; a warning on a literal number in a template (I3) | Fixed in the hardening round. Best effort, frozen: forging is outside the threat-model line; the issued-handle registry stays because it also catches honest wrong-object mistakes |
| 28 | Mutating a dict after `decide` changed what the step used but not what the ledger recorded (I6) | A JSON-normalised copy (I6) | Fixed in the hardening round |
| 29 | Ten fingerprint holes: default arguments, closures, `functools.partial`, bound-method state, global arrays, sets and DataFrames, helpers reached through a dict, modules outside the script's folder, paths held in constants. A set literal parameter got a new key every run (I4) | The fingerprint of 4.4; sets hash sorted; a warning for a module outside the folder and the standard library | Fixed in the hardening round, except paths held in constants: kept as a stated limit. The build notes name no rule for helpers reached through a dict. |
| 30 | A step that read protected data through a global recorded no input and spent no budget | Handles reachable from a step function's globals or closure become recorded inputs, with a warning (4.5) | Fixed in the hardening round |
| 31 | Hand-appended ledger lines, or a script calling the ledger writer, made `submit` pass: it trusted recorded outcomes (I2) | `submit` recomputes the ledger-derived checks; non-increasing `seq` reported; a review written during a run ignored and reported (I2) | Fixed in the hardening round, as detection (see 35). Best effort, frozen: do not extend |
| 32 | Replay to a position and the event list had no CLI (I11) | `wf status --at K` and `wf log` (4.11) | Fixed in the hardening round |
| 33 | Python's `json.dumps` and JavaScript's `JSON.stringify` disagree on numbers (`1.0` vs `1`, `1e-07` vs `1e-7`), so the two notebooks differed, and an override arrived as float in one and int in the other | JavaScript number formatting for overrides; an integral override takes the numeric type of the script's value (4.5, 4.10) | Fixed in the hardening round (S53) |
| 34 | Holdout budget through a copy: `h2 = step(copy, hold)` followed by three fits on `h2` spends one use. Counting every descendant would also charge a legitimate prep, fit and score chain. | A step that returns protected data unchanged is an alias: same budget, not a use, its consumers count against the original (4.7) | Fixed (decision 29, `test_w_03`) |
| 35 | In-process code can still write the ledger. The script runs in the runner's process. | Detection only (I2). Not a security boundary. | Kept |
| 36 | Content hashes follow JSON: `{1: "x"}` hashes like `{"1": "x"}`, and a list like a tuple | State it | Kept |
| 37 | `var` is empty for computed subscript keys, such as `res[name + str(k)] = step(...)` | State it | Kept |
| 38 | Protected data's digest shows head rows in the monitor and through `.d`, which is not counted as a peek | State it | Kept |
| 39 | With `wf.py` installed beside the script, a step using a name from wf hashed the whole tool into its key, so upgrading wf recomputed everything | wf's own files are never local modules (4.4) | Fixed in the hardening round (S57) |
| 40 | The ledger belongs to the folder, so two scripts in one folder mix their runs | A run warns when the folder's previous run was a different script; the skill says one analysis per folder | Fixed (warning, S58); one ledger per folder kept |
| 41 | A failing step showed only its exception | The error ends with `(at cell i line n: <line>)`, or the module file and line, on screen and in the step event | Fixed in the hardening round (S59) |
| 42 | `submit` recomputes the ledger-derived checks but not contract (predicate) checks, and a ledger forged consistently from end to end still passes | Detection only; no hash chain (O2 closed as no) | Kept. Best effort, frozen: do not extend |
| 43 | A lineage check recorded before the hardening has no `args`, so it cannot be recomputed | `submit` refuses it; one rerun records the arguments | Kept. Documented. Best effort, frozen |
| 44 | The hand-typed-number warning fired on "95% CI" | Confidence, credible, prediction and interval levels are exempt; other literals ("top 10") still warn | Fixed |
| 45 | Library functions' globals and defaults are large and change with versions | Fingerprints read globals and defaults only for functions defined in the script or a local module; library functions by source, and their versions through `run_end.packages` (gap 5) | Decided |
| 46 | A review written by the script in a run killed before `run_end` is caught by other commands only if it carries a `cell` field | State it | Kept. Best effort, frozen: outside the threat-model line |
| 47 | The whitelist grammar for patch check calls (gap 26's fix) was broken twice by adversarial verification, and every fix grew it | Patches are data: nine forms, and `wf apply` writes the lines (4.9) | Fixed after the architecture review |
| 48 | Digest sketches (projections of every number) let "equal within tolerance" cover big arrays, at 240 lines in every notebook and twice the digest time on big tables, and stayed a heuristic | Four verdicts; a summary match is not a reproduction (4.10) | Decided by the owner |
| 49 | Slot keeping for cells skipped from cache duplicated the look-cell rule (a look cell that recorded anything is never skipped) | Removed; the look-cell rule alone keeps every check live | Decided after the architecture review |
| 50 | `register_digester` refused built-in types, narrowing the extension point of I8 to defend against a lying digester | Removed: a digester that lies misleads only its own script, outside the threat-model line | Decided after the architecture review |
| 51 | The page re-implemented text Python computes for notebooks (wf imports stripped, the recorded-overrides note, the files-needed note) and drifted from `wf export` | The island carries the text; the page assembles it (S36) | Fixed after the architecture review |
| 52 | A summary match showed as DIFFERS in `wf log` and the page; a five-row table whose index alone changed passed as equal within tolerance; the page's pill after a cold run was green with failures | The `verify` event carries its verdict; a table is whole only with the default index; the pill counts reproductions | Fixed after the architecture review |
| 54 | The holdout budget and the confirmatory tag were per key, so any upstream edit gave the holdout a fresh budget and a fresh "fixed before first use" | Uses counted over the protected step's slot; first use dated from the slot (S64) | Fixed in the final verification |
| 55 | A look cell that ran gate code through an instance, a data global or a mixed container was skipped after that code changed, so a blocking check was never evaluated | A look cell that loads script or local-module code, directly or in a container, or an instance of a script class, is never skipped (S65) | Fixed in the final verification |
| 56 | One variable name can hold several current results, and `wf apply` wrote references by name | A reference must name exactly one current result (S66) | Fixed in the final verification |
| 57 | After `gc`, a recomputed key was not compared with its record, so an unseeded step's claims kept the old numbers | Compared; a difference is a `verify` event and a warning; views read the latest ok event of a key (S67) | Fixed in the final verification |
| 58 | `wf apply` could write a line that does not parse (`res[007]`), so every command refused the script | Integer subscripts only for canonical integers; every written line must parse (S68) | Fixed in the final verification |
| 53 | The smoke run's agents tripped on claim paths with brackets, on `find --kind decide` and unknown groups answering only "no match", and on `find --text` not reading step warnings | A hint naming dotted paths; `find` names the values it takes; `--text` reads warnings | Fixed in phase 6 |
| 59 | The plan carried the single file, and phase 0 began by cutting it back into modules. The cut is not mechanical: the packager removes every relative import, and three dependencies cannot be found by reading names (verbs looked up through `globals()`, `__all__`'s strings, the order in which modules register commands) | Carry the tree the single file is built from; build it, and check it by its sha256 (section 0, 4.13, S70) | Fixed after the cold rebuild |
| 60 | `tools/package.py`, `tools/plan_appendix.py`, `contracts/README.md` and the tests were named and not carried. The sources hash, the template literal and the place of `__init__` and `__main__` were unstated, so a rebuilt single file could not match | Appendices A to C carry them; 4.13 says what the packager writes; the packager runs in a tree split from the plan and leaves the plan unchanged | Fixed after the cold rebuild |
| 61 | A file block ended at the first line of four backticks followed by the end marker, so a file holding that could not be carried, and an empty file came back as one newline | The fence is longer than any run of backticks in the file, and the block holds the file's bytes (S70) | Fixed after the cold rebuild |
| 62 | 4.11 listed no options for `log`, and its exit-code paragraph contradicted its rows | 4.11's command and option tables are generated from the parser and tested against `--help`; exit codes are stated command by command, as the tool behaves (S71). Every option has help text | Fixed after the cold rebuild |
| 63 | `wf log --kind bogus` answered `no event matches` and exited 0. The event types were written out in two places, and the ledger's list left out `peek` | One list in the ledger module, in 4.3's order; an unknown kind exits 1 and names the types, as `find` does (S69) | Fixed after the cold rebuild |
| 64 | Commands of one kind exit differently: an empty listing is 0 from `log` and `lessons` and 1 from `find`; a script that does not exist is 1, 2 or 0 by command, and `view` writes a page for it; `lessons --type` and `status --at` accept any value; a rejected command line exits 2, the code of a refused gate; `--help` orders the commands differently in the two builds | State what each command does (4.11). Changing any of it is a decision for the owner | Kept, and stated |
| 65 | The ownership table's globs missed real files: `tests/test_hardening.py` had no owner, `tests/test_package.py` matched no glob, and `tests/__init__.py`, which `unittest discover -t .` needs, was nowhere | Table corrected; a test matches every carried file to exactly one owner | Fixed after the cold rebuild |
| 66 | Small things the plan left unsaid: what `.d` is for a dict result; that the demo deletes its target folder; that `WF_CMD` was split as a command line, so a path with spaces broke | Said (4.1, section 0); a `WF_CMD` that is a path that exists is taken whole | Fixed after the cold rebuild |
| 67 | `wf review script NAME` with neither `--ok` nor `--reject` recorded the verdict `ok`, and with both it recorded `reject`: an approval by default, on the event `check_reviewed` gates on | `review` takes exactly one of `--ok` and `--reject`; otherwise one line, exit 1, nothing recorded (`test_p_02_a_review_needs_its_verdict`) | Fixed: a gate, so inside the stop rule |
| 68 | The skill arm of the behavior experiment read the API page in every run and its first run failed about once per analysis (Haiku): the skill page showed rows of a table, not a whole script, and the three things agents got wrong were not on it (a check function gets the summary view, a step function takes no seed, a handle is not its value outside a step). A file needed a hand-written fingerprint function to be read by reference | The skill page carries one whole script that runs as it stands; `ref(path)` with no fingerprint hashes the file (`test_p_01_a_file_ref_needs_no_fingerprint`); the tool is run from the skill's folder, not copied; a row for auditing someone else's analysis | Fixed; measured in section 12 |
| 69 | A table with repeated column names, or with a nullable column that is all missing, could not be described: the step failed with "could not be hashed or described" | Tables are digested by position, repeated names become `name#2`, and a column with no values has no min, max or mean | Fixed (`test_w_01`) |
| 70 | A step error that the script catches itself left the run ok, and nothing said so: `submit` passed and `status` did not count the failed results | The run report, `status` (`F failed`) and `submit` name the caught failures. Still exit 0: recorded and labelled, never refused (I7) | Fixed (`test_w_02`) |
| 71 | Found by using wf on a real analysis (a published forecast comparison, 29 results, 6 claims): `why` listed a check that had been renamed away as passing; `why` on a claim explained only the first of the results it cites; citing a decision in a claim drew the typed-number warning; a failing check that was then deleted left no trace in `lessons`; `status` said "0 blocking" for "none failing" | Queries list only checks still in the script; `why` on a claim gives each cited result its call and data path, and falls back to one line each beyond a screen; a cited decision is labelled `chosen`, with no warning; a new lesson type `dropped`; `status` says `N failing` | Fixed (class `RealTrial`) |
| 72 | The behavior experiment's rule compared total tokens, and both arms were at the ceiling on every measure of correctness, so the experiment could price wf but not show a gain. An audit of a finished analysis, the reader's side, was not in the design | Section 12 now carries the audit part, the results, and what a next experiment needs: tasks long enough to lose the thread | Stated |

---

## 9. Build phases

Each phase ends with commands whose output is pasted into the report. "Done" without output is not done. Every merge of a phase is followed by an adversarial verification (section 10). A verification that breaks an invariant adds a hardening round, owned by the package whose code broke, and that round lands before the next phases are verified.

```text
phase 0  regenerate, contracts, fixtures (lead) ....... commit pinned; every brief starts from it
phase 1  kernel (A)  ||  phase 2  monitor (B) ......... merge, verify, harden if an invariant broke
phase 3  export (C)  ||  phase 4  query (D) ........... built from the merged 1+2; verified after the hardening lands
phase 5  packaging (E) ................................ may run alongside 3, 4 and the hardening round
phase 6  smoke run, then behavior experiment (F) ...... smoke run is part of done; the experiment was not run
phase 7  hook layer (G, optional) ..................... not run in the v0.1 build
```

### Phase 0: regenerate, contracts and fixtures (lead)

- Regenerate the tree and build it, exactly as section 0 says: split, `python tools/package.py`, check the sha256 and that the packager left this plan unchanged, then the suite on the package and on the single file. Nothing changes before both runs are green. There is nothing to cut apart: the package is carried, and `dist/wf.py` is built from it.
- Read `contracts/README.md` (Appendix B). It is the previous lead's record: the ownership table of section 10, the packaging rules, and every decision that build took. Continue it. Write the decisions the new requirements need into it, and show them to the owner before phase 1.
- `base.py` holds the verbs, `WfError`, the command registry and `--set` parsing, so parallel packages never edit one argument parser. A new command is one `@command` in its owner's module, with help text on every option; 4.11's tables follow when the packager runs.
- For each new requirement, write its scenario into section 11 and a test named for it, and show the test failing before the change (section 10, rule 4).
- Fixtures. The frozen fixtures are not in this file, and Appendix C lists the tests that skip without them: the contract tests on the POC ledger, and every browser scenario (S28 to S33). The large fixture can be rebuilt here: `python tests/fixtures/large/make_large.py OUT` writes it (at least 20,000 events and 1,000 nodes), and its frozen island is the island of `OUT/monitor.html` (`tests.helpers.island`), saved as gzipped JSON in `tests/fixtures/large/island.json.gz`. The POC fixtures (its ledger, the island derived from it, three notebooks it exported) can only be rebuilt from the POC, which is Appendix A of plan v0.1, with the repository's `tools/freeze_fixtures.py`. Where they cannot be had, those tests stay skipped: say so in the report, and do not count S28 to S33 as covered.
- After any change to the package, the tests, the contracts or the demo, run `python tools/package.py`. It rebuilds `dist/wf.py` and rewrites the generated parts of this plan, so the plan the build hands on carries the tree it built. `test_package_is_deterministic_and_current` fails until it has run.
- Record baseline numbers on the large fixture.
- Commit, and pin that commit. Every implementer brief names it as its base.

Pass: the build has the sha256 section 0 states, and the packager leaves the plan unchanged. The suite is green on the package and on the single file, with no skip beyond those Appendix C lists and those of the machine (Node, Playwright, DuckDB, `jsonschema`). The contract and layout tests are green. The contracts carry the decisions for the new requirements.

### Phase 1: kernel (work package A)

Rebuild the kernel to section 4 and close gaps 1 to 5, 7 to 10 and 16, and the kernel's share of 18 and 24 to 33. In v0.1 the hardening rules came after the first verification. Build them in from the start; still expect the verifier to find more.

Pass: S1 to S27 and S44 to S53 are green. An unchanged rerun prints at most three lines. `wf exec` on an unchanged 13-cell script takes under one second beyond interpreter startup.

### Phase 2: monitor (work package B, parallel with phase 1)

Works from the frozen fixtures only, so it does not wait for the kernel. Rebuild the page to 4.9 and close gaps 6, 11, 12 and 18.

Pass: S28 to S33 are green, and S54 once the kernel is merged. No console errors on the fixtures at 390 px and 1,320 px. Zero network requests. The replay equivalence test passes at 20 sampled positions.

### Verification of phases 1 and 2, and the hardening round

A fresh verifier runs every scenario, then the attack list in section 10. Every attack that works becomes a scenario (S44 onward) and a task for the package that owns the code. The lead accepts phases 1 and 2 when the hardening round is green and the verifier's attacks are rerun and fail.

### Phase 3: export (work package C, after phase 1)

Build the notebook to 4.10, byte for byte: recorded seeds, the slice rule, the whole-script export, typed overrides. Close gap 19.

Pass: S6, S7, S8 and S34 to S36 are green, and the notebook half of S53. Notebooks validate against nbformat and run in a Jupyter kernel.

### Phase 4: query layer (work package D, after phase 1, parallel with phase 3)

Rebuild section 4.12 on the kernel's derived state and close gaps 21 and 22: node kinds and ids, the one-screen guard, exit 1 on a miss, lesson identity.

Pass: Q1 to Q4 and S38 to S43 are green. Every default answer on the fixtures is 30 lines or fewer.

### Phase 5: skill packaging (work package E, alongside phases 3 and 4 and the hardening round)

- `skills/wf/SKILL.md` from section 5, plus `reference/` files for the API, the check presets, the query commands and the troubleshooting list.
- `tools/package.py` concatenates the package into `dist/wf.py` by the rules in 4.13, with the monitor template inlined, so the tool is one file. It depends on the packaging rules, not on finished modules. Rebuild the single file from the final tree at the end. The packager also rewrites the generated parts of this plan (`tools/plan_appendix.py`): the appendices, section 0's numbers and 4.11's tables.
- Bundle source in `.specs/wf/`.

Pass: the skills checker reports zero findings for `skills/wf/` (the library's own `check_skills.py` where it exists, otherwise the stand-in of section 0). S37 is green.

### Phase 6: behavior experiment (work package F)

First a smoke run, which is part of "done" for the build: two fresh agents with only the skill (one a small model) do a small analysis on data with a planted fan-out join, and a third recovers a finished analysis cold, using only wf's own commands. Fix what they trip on. In the v0.1 build both analysts found the duplicated keys and kept them out of the regional split, with the right total and `submit` at exit 0, in 11 to 15 tool calls; the recovering agent rebuilt the question, the conclusions, the fan-out fix and the open items. They tripped on the claim-path syntax and on three `find` answers (gap 53).

Then the behavior experiment of section 12, the first time a model is measured under the skill. Expect to revise the skill text, the run report and the query answers after it. Not run in the v0.1 build.

### Phase 7: hook layer (work package G, optional)

Only if phase 6 shows leaks that the hook-free design cannot close. Section 6. Not run in the v0.1 build.

---

## 10. Orchestration: one lead, several implementers

| Role | Model | Owns |
|---|---|---|
| Lead | Fable | Contracts, the fixtures, integration, small cross-package fixes, final acceptance, all questions to the owner |
| Implementer, one per work package | Opus subagent | Only the files listed for its package |
| Verifier, one per phase | A fresh Opus subagent | Running the scenarios and attacking the invariants |

Rules:

1. **Contracts first, and only the lead changes them.** Phase 0 commits the contracts and the lead pins that commit. Every brief names its base commit, and every implementer starts from it. An implementer that needs a contract change stops and reports. It does not work around it.
2. **One owner per file.** No two subagents edit the same file. The ownership table lives in `contracts/README.md`. Packages A and B meet only at the fixtures. Commands go through the registry (4.11), so no one shares a parser.
3. **The lead integrates small cross-package fixes itself.** When a merge shows a one-line gap between two packages, the lead makes the fix and records it in the contracts, rather than sending a package back.
4. **Implementers show that each test bites.** For each new test, break the code it guards on purpose, show the test failing, restore the code, show it passing. Paste both outputs.
5. **The verifier has not seen the work being made.** It gets the contracts, the built tree, the scenario commands and the attack list below. It does not get the implementers' transcripts. It runs the scenarios, then attacks each invariant and reports what happened. Every attack that works becomes a scenario and a hardening task.
6. **Evidence, not assertion.** Every report carries the commands run and their output. The lead reruns the acceptance commands itself before accepting a phase.
7. **No new dependencies, no hooks before phase 7, no network.** These are scope limits, not suggestions.
8. **Small reports.** Each subagent returns: what changed (files), the pass output, what it could not do, and open questions. Nothing else.
9. **Tests stay few and end to end.** The scenarios are the acceptance. Add a unit test only where no scenario reaches. Name scenario tests `test_S18_...` so the number shows. Scratch work goes in a temp directory. Never delete files with `rm` from a shell.

Template for an implementer's task:

```text
Work package <A to G>: <title>
Base commit: <sha>. Start from it.
Read: wf-build-plan.md sections 2, 4.<n>, 4.13, 8 (gaps <list>), contracts/README.md and contracts/*.json.
Do not read other packages' code.
You own: <files>. Touch nothing else.
Build: <one paragraph>.
Done when these commands pass, with output pasted: <commands>.
For every new test, show it failing on deliberately broken code, then passing.
Out of scope: <list>.
If a contract seems wrong, stop and report. Do not change it.
Report: files changed, pass output, what you could not do, open questions.
```

Template for a verifier's task:

```text
Verify phase <n> of wf. You have not seen it being built.
Read: wf-build-plan.md sections 2, 4 and 10 (attack list), contracts/README.md and contracts/*.json.
Tree: <path> at commit <sha>. Scenario commands: <commands>.
1. Run every scenario. Paste the output.
2. For each invariant I1 to I13, try the attacks in section 10 and any others you think of.
   For each: what you did (a command or a short script), what happened, broken or held.
Do not fix anything. Report: scenario output, attacks that worked, attacks that held, open questions.
```

File ownership:

| Owner | Files |
|---|---|
| Lead | `wf/base.py` (version, verbs, `WfError`, command registry, `--set` parsing), `wf/island.py` (`load_state`), `wf/cli.py`, `wf/__init__.py`, `wf/__main__.py`, `contracts/**`, `demo/**`, `tests/__init__.py`, `tests/helpers.py`, `tests/schemacheck.py`, `tests/run_ipynb.py`, `tests/test_contracts.py`, `tests/test_scenarios.py`, `tests/test_layout.py`, `tests/test_hardening.py`, `tests/fixtures/**`, `tools/freeze_fixtures.py`, `tools/split.py`, `tools/plan_appendix.py` |
| A kernel | `wf/core.py`, `wf/ledger.py`, `wf/kernel.py`, `wf/cells.py`, `wf/derive.py`, `tests/test_kernel_*.py` |
| B monitor | `wf/monitor.py`, `wf/monitor.template.html`, `tests/browser/**`, `tests/test_monitor_*.py` |
| C export | `wf/export.py`, `wf/shim.py`, `tests/test_export_*.py` |
| D query | `wf/query.py`, `tests/test_query_*.py` |
| E packaging | `skills/wf/**`, `.specs/wf/**`, `tools/package.py`, `tools/check_skills.py`, `dist/wf.py`, `tests/test_package.py` |
| F experiment | `experiments/**` |
| G hooks | `skills/wf/hooks/**` |

Every file the plan carries matches exactly one row, and a test checks it against this table and the copy in `contracts/README.md`. `tests/test_hardening.py` holds the hardening tests of every package in one file, so the lead owns it: an implementer puts a new hardening test in its own package's test file, or hands it to the lead. `tests/__init__.py` is empty, and makes `tests` the package that `python -m unittest discover -s tests -t .` needs.

The schema checker in `tests/schemacheck.py` is standard library only; `jsonschema` cross-checks when it is installed.

**Attack list per invariant.** Judge each attack against the threat-model line of section 2 first: an attack that needs intent from inside the process is a stated limit, not a task. What the v0.1 verifier broke, generalised, plus at least one attack for each invariant it did not reach. A verifier tries every row and may add its own.

| # | Attacks |
|---|---|
| I1 | Truncate the ledger mid-line, then run every command. Write an event a reader cannot use (a check on nothing, a name that is not text) and run every later command. Compare each view (status, monitor, export, queries) with `derive` on the same ledger. |
| I2 | Append a line by hand that makes a failing check pass, then `submit`. Call the ledger writer from inside the script. Append a line with a `seq` that does not increase. Write a review from inside a run. Each must be refused or reported. |
| I3 | Build a `Handle` in the script; subclass it; edit `.d` of a real handle in place; cite a look-cell value; type a literal number into a template. No number may reach a claim that the ledger did not record. |
| I4 | Change, one at a time, each thing a key must see: a default argument, a closure variable, a `functools.partial` argument, a bound method's object state, a global array, set or DataFrame, a helper reached through a dict, a local module, a module outside the folder, a path held in a constant. Each must give a new key or a warning. Pass a set literal parameter twice: the key must not change. Read a handle through a global or closure inside a step: it must become a recorded input. |
| I5 | Mutate an input inside a step and read it in the next step. Mutate `.value` in a look cell and read the handle again. |
| I6 | Mutate a decided dict after `decide`. Override an integer with a float and a float with an integer, through `--set` and through a notebook. What the step used must equal what the ledger recorded. |
| I7 | Three blocking checks with one name in a loop, one failing. A check on nothing, a check with a non-text name, a predicate that raises. The run must continue, every outcome must be recorded, and `submit` must refuse. |
| I8 | A custom class with no registration, then with a digester and a serializer. Both runs must record it, with no type-specific code added to the kernel. |
| I9 | Run the single file with only the standard library importable. Open the monitor with the network blocked and count requests. List every module-level import. |
| I10 | Run every scenario with no hooks installed. |
| I11 | For each monitor view, find its CLI twin and compare the answers. Send `wf apply` a newline in a title, a lambda default named `__import__`, a lambda that calls a module the script imports, an attribute chain to `__globals__`, and a stale `script_sha`. Each must change nothing and exit 1. Confirm the page writes nothing to disk. |
| I12 | Run an exported notebook where `wf` is not importable. Export with an override. Compare the page's and the CLI's notebook under the S36 rule. Put unseeded randomness downstream of an override. |
| I13 | Resolve every edge endpoint of `wf graph`. Run every query on the large fixture and count lines. Ask for an address that does not exist (exit 1). Ask `why` of a claim that cites two results, with a failing check behind the one that is not primary. |

---

## 11. Acceptance scenarios for the build

S1 to S17 and Q1 to Q4 are in the POC and listed in section 7. S18 to S43 were written for the v0.1 build. S44 onward come from the adversarial verification of that build: one per rule it forced. In the v0.1 build all 48 scenarios then defined passed before the verifier broke invariants that none of them reached.

Run everything with `python -m unittest discover -s tests -t .`. Set `WF_CMD` to choose the wf under test (4.13). Appendix C carries the tests and says which scenario each file covers. Most scenarios are a line here and a test there: the test is the exact statement. S69 to S71 come from the cold rebuild.

| # | Scenario | Pass condition |
|---|---|---|
| S18 | A by-reference handle to a DuckDB table | The node key changes when the table's fingerprint changes, and not otherwise |
| S19 | A registered digester for a custom type | Its digest appears in the run report and in the monitor |
| S20 | A registered serializer | The result round-trips; the content hash is stable across two processes |
| S21 | Two `wf exec` at once on one script | The second waits, then exits 3 naming the holder if the lock is not freed in time. The ledger has no interleaved or torn line. |
| S22 | A run killed in the middle of a step | The next run recovers. A torn last line is cut off and a `repair` event records it. |
| S23 | Editing a function in an imported local module | Dependents recompute, or a warning names the module |
| S24 | A step reads a file by literal path | A warning names it as an undeclared input |
| S25 | A ledger with 20,000 events and 1,000 nodes | `wf exec` on an unchanged script stays under 2 s beyond startup. `wf view` stays under 3 s. |
| S26 | `wf apply` with a valid and an invalid patch | The valid one appends a cell that runs on the next `wf exec`. The invalid one changes nothing, says why, and exits 1. |
| S27 | A script with `for` loops over literal lists | The static plan shows the right number of declared nodes |
| S28 | Replay equivalence | At 20 sampled positions, `window.wfReplayState(k)` equals the same structure computed from `derive` on that prefix (4.9) |
| S29 | The monitor on the large fixture from S25 | Opens in under 3 s. The graph is usable with groups collapsed. |
| S30 | Offline | Zero network requests. Works from `file://`. |
| S31 | 390 px wide | No sideways page scroll in any view |
| S32 | Keyboard only | Every node and control is reachable and has a visible focus state |
| S33 | Hostile strings in names, notes and cell output | Nothing is interpreted as markup |
| S34 | Whole-script notebook | Running it gives the same hashes as `wf exec --cold` |
| S35 | A sliced notebook where a look cell defines a variable that a later cell uses, with warned and registering cells | The cell is included, with what it depends on. Export never refuses for a warned cell. |
| S36 | The CLI notebook and the page notebook for the same target | Equal under the S36 rule of 4.10 |
| S37 | The packaged single-file `wf.py` | Runs the demo session with no other file present |
| S38 | Every query on the large fixture from S25 | Default answers are 30 lines or fewer and return in under 1 s beyond startup |
| S39 | `wf why` on every live claim | Names every decision in the lineage of every result the claim cites, and every failing check on those paths, checked against the derived state |
| S40 | `wf diff` after a code edit, a helper edit, a constant edit, a literal edit and a rewired input | Names the right cause in each of the five cases |
| S41 | `wf lessons --json` and `--export` | Every lesson has a type, a title and ids, and every id resolves. Exporting twice appends each lesson once. |
| S42 | A column name that also appears in prose, in a comment and as a local variable | Reported as named only where it is a quoted name or an attribute |
| S43 | `wf graph` | Uses only the ten edge types and the six node kinds, and every edge endpoint resolves |
| S44 | `wf apply` with a v1 patch, an unknown form, an extra key, a bad name, a reference that is not a current result, a name already in the script, and a field with a control character; then a valid patch whose field is not ASCII | Each invalid one changes nothing and exits 1 with its reason; the valid one appends exactly the line the composer previewed |
| S45 | Three blocking checks with one name in a loop, one of them failing | Recorded as `name`, `name#2`, `name#3`. The failing one shows as failing, and `submit` exits 2. |
| S46 | `check("c", [], ...)`, `check(3, ...)`, and a predicate that raises | Each is recorded as failed with the reason. The run continues. Every later command (`status`, `view`, queries, `export`, `submit`) runs. |
| S47 | Forged handles: a `Handle` built by the script, a `Handle` subclass, an in-place edit of a real handle's digest | Steps, checks and claims refuse the first two. The claim's numbers equal the recorded digest. A literal number in a template prints a warning. |
| S48 | A dict mutated after `decide` | The step receives the recorded value. Ledger and step input agree. |
| S49 | Fingerprint holes: a default argument, a closure variable, a `partial` argument, bound-method state, a global array, set and DataFrame, each edited between runs; a module outside the folder; a set literal parameter | Each edit gives a new key for the dependent step and only for it. The outside module gets a warning. The set literal keeps its key across two unchanged runs. |
| S50 | A step reads protected data through a global handle | The handle is a recorded input, with a warning. The budget is spent, and a result over budget is exploratory. |
| S51 | Ledger trust: a hand-appended line that flips a check, the ledger writer called from the script, a non-increasing `seq`, a review written during a run | `submit` recomputes the ledger-derived checks and exits 2 on disagreement. The `seq` problem is reported. The review is ignored and reported. |
| S52 | CLI parity | `wf status --at K` gives the state that `derive` gives on the prefix up to K, at sampled positions. `wf log` lists every event. |
| S53 | Override typing: `--set` with an integral value where the script has a float, and a small float such as `1e-7` | The kernel and the notebook give the step the script's numeric type. The page's and the CLI's notebooks are equal under the S36 rule. |
| S54 | A decision value of `2**60+5` | The island carries it as a string, and the page shows 1152921504606846981 |
| S55 | A look cell whose only effect is `globals()[...] = ...`, then an unchanged rerun | The cell has a warning, is never skipped from cache, and the later cell that reads the name does not hit a NameError |
| S56 | Small things: `--set` naming a decision the run never makes; a damaged middle ledger line; Python warnings raised inside a step; the same step called twice with the same key | A warning line; one line and exit 1 from every command, no traceback; `N warnings, first: ...` per step; a warning to pass `seed=` for replicates |
| S57 | `wf` placed inside the script's folder (the package on the path, or `wf.py` beside the script), then edited | Nothing recomputes; no `mod:` entry for wf in any fingerprint |
| S58 | Two scripts run in one folder | The second run warns that the folder's previous run was a different script |
| S59 | A step that raises | The printed error and the step event end with the cell (or module file), line number and line text |
| S60 | `--cold` after unseeded noise in an array, $10^{-12}$ relative noise in a short list, a change beyond a table's head rows, and a five-row table whose index alone changed | Noise in the list is equal within tolerance (exit 0); the others are summary matches only or differ, exit 2; the `verify` events and `wf log` carry the verdict |
| S61 | An exception wf does not expect, in any command | One line naming the traceback file under `.wf/`, exit 1 |
| S62 | `find --kind decide`, `--kind bogus`, `--group` with a name that is not a group, `--text` with a word only a step warning holds | The ledger's name works; the others name the values `find` takes; the warning is found |
| S63 | The smoke run of phase 6 | The analysts reach the right total without double counting and `submit` exits 0; the recovering agent states the question, conclusions, fixes and open items from wf's commands alone |
| S64 | A protected step used once; an upstream edit gives it a new key; used again | `check_budget` fails (2 of 1 uses), the second result is not confirmatory, `submit` exits 2; upstream edits before the first use cost nothing |
| S65 | A look cell runs a gate through a script-class instance (a stub method filled in later), a helper over a data global, a function over a list of tuples | The cell reruns after each change and the blocking check is evaluated |
| S66 | Two current results share a variable name (`df` rebound; two `append` lines) | `wf apply` refuses a reference to that name, naming the results; the composer does not offer it |
| S67 | An unseeded step, `gc`, and its key coming back | The recomputed result is compared with the record; the difference is a `verify` event and a warning; claims read the new digest |
| S68 | A result under the string key `"007"` | The patch writes `res["007"]`; no patch line that fails to parse is ever written |
| S69 | `wf log --kind` with a value that is not an event type of 4.3 (`bogus`, `steps`, `STEP`, an empty value, one holding a newline), then with each of the thirteen types | Exit 1 and one line that names the types in 4.3's order, in `find`'s wording, the value printed safely; every type is accepted, and one that no event has still answers `no event matches`, exit 0. `--help` prints the same list. The ledger is not touched |
| S70 | This file split into an empty folder by section 0's `split.py`, then `python tools/package.py` there. Separately, files that hold fences of three, four and five backticks and both block markers, and an empty file | Every block is the repository's file. `dist/wf.py` is byte-identical to the build's and has the sha256 section 0 states. The packager reports the plan unchanged, and it is. Each hostile file comes back byte for byte |
| S71 | 4.11's tables against `wf --help` and every command's `--help` | The same commands; for each, the same options, each with help text. The exit-code table has one row per command, in the same order |

---

## 12. Behavior experiment

The question the POC cannot answer: does the skill make a real agent's analysis better, and at what cost? Keep it small.

**Design.** Two arms on the same model with the same task prompt: A without the skill, B with it. Three tasks, three runs per cell: 18 runs.

**Tasks.** Three small datasets, each with a written question and three planted findings: a join that fans out, a confounder that flips the naive answer, and a holdout where trying again would "help". The truth is known.

| Measure | How |
|---|---|
| Planted findings recovered | 0 to 3 per run, scored against the plant list |
| Final answer correct | Against the known truth |
| Reproduces | B: the exported notebook matches. A: rerun whatever script it left. |
| Unbound numbers | Numbers in the final answer that no executed code produced |
| Holdout uses | From the ledger for B, from the transcript for A |
| Cost | Tokens, tool calls, wall time |

**Recall test.** A second, smaller run for the query layer. Start a fresh session on a finished ledger with no other context. Ask three questions: what was concluded, why one specific number is what it is, and what was tried and dropped. Arm A may read the script and the files. Arm B may also use `wf lessons`, `wf why` and `wf trace`. Score correctness against the ledger, and count tokens read. Three ledgers, three runs per cell.

**Audit test** (added by the v0.2 build, because the first two parts measure the author and the record is for the reader). An auditor gets a finished analysis, its report and its data, in one of two forms that state the same numbers: the plain final script (arm A), or the wf script with its ledger and the skill (arm B). Seven cases built from one scripted author history each: two clean, and five with one planted flaw (a stale number in the report, a holdout scored twice with the better result reported, a join that inflates a total with no check written, a specification changed after the estimate was seen, a number from an unseeded step). The auditor writes a verdict and a list of problems by kind; grading is exact. Two of the cases depend on history, which a final script cannot show by construction: report every case on its own row and never a total.

**Decision rule.** Ship the skill when B recovers at least as many planted findings as A, reproduces every time, and costs no more than 1.25 times A in tokens. If B explores less than A, the friction is in the skill text or the run report: fix those and rerun the losing task before touching the kernel. For the recall test, B should answer at least as correctly as A on fewer tokens read. If it does not use the queries, shorten the skill rows that point to them before changing the tool.

**Results of the v0.2 build** (182 headless runs on two current models, a small and a mid-size one; harness and tables in `experiments/behavior/`).

| Part | Measure | Without wf | With wf |
|---|---|---|---|
| Analysis, 30 runs per arm | Planted findings recovered, answer correct, reproduces | all, in every run | all, in every run |
| | Tokens per run, small / mid model | 149k / 97k | 396k / 180k (2.65x, 1.85x); 240k / 155k (1.61x, 1.60x) with the revised skill page |
| Recall, 18 runs per arm | Fields right | 90 of 90 | 90 of 90 |
| | Tokens per run | 236k / 170k | 206k / 124k (0.87x, 0.73x) |
| Audit, 28 runs per arm | Flaws a final script can show (3 cases) | 12 of 12 | 12 of 12 |
| | Flaws only history shows (2 cases) | 0 of 8 | 8 of 8 |
| | False alarms on the clean cases | 0 | 0 |
| | Tokens per audit | 161k / 117k | 297k / 185k (1.84x, 1.57x) |

What follows from it:

- The analysis rule fails on cost and cannot speak on correctness: both arms sat at the ceiling. On a short analysis in one sitting, wf buys the record, not a better answer, for about three fixed turns (load the skill, run, read the report). The skill's description was changed to say when to reach for it (section 5), and one revision of the skill page took the cost from 2.65x to 1.61x on the small model.
- The recall rule passes: the ledger is cheaper to question than the files are to read, and as correct.
- The audit shows what the record adds for a reader, and its limit: the two history flaws are invisible in a final script, and an author who commits every step to version control would leave that history too.
- Hooks (section 6) stay unbuilt: no run needed enforcing. In the model-choice task the skill arm protected the test data in 8 of 10 runs but wrote a budget check in 2 of 10; `lessons` reports an overspent budget either way.
- The measure to change next time: total tokens follow the number of turns, so a ratio on a four-turn task prices the fixed turns and little else. Report the fixed cost in turns, and use tasks long enough to lose the thread (several sessions, or a context summarized part way), which is where the claim for wf lies and where nothing has been measured.

---

## 13. Decisions for the owner

### Taken

Rows 1 to 12 are v0.1's defaults as the build applied them. Rows 13 to 21 are decisions the build had to take where v0.1 was silent. Rows 22 to 24 are the owner's, after the architecture review. Rows 25 to 28 follow the cold rebuild from this file alone. Rows 29 and 30 follow the trials of phase 6.

| # | Decision | Chosen |
|---|---|---|
| 1 | Name and location | `wf`. Ledger in `.wf/` beside the script. |
| 2 | Canonical form | The `# %%` script. Notebooks are exports, per claim and whole-script. |
| 3 | Serialization | Pickle for anything, parquet for tables when it round-trips, by-reference handles with a caller's fingerprint function (DuckDB is one use) or, for a file, wf's own |
| 4 | Gate policy | Checks advisory unless marked blocking. `wf submit` is the gate. Holdout budget 1. |
| 5 | Detail panel during replay | Follows the replay position |
| 6 | Visual style | The POC's token block |
| 7 | Test runner | Standard library `unittest`, to stay dependency-free |
| 8 | Hook layer | Deferred until after the behavior experiment. No hooks before phase 7. After the experiment: not built, nothing in 182 runs needed enforcing (section 12) |
| 9 | Tolerance for "same result" | Relative $10^{-9}$ on digest numbers when hashes differ, and only when the digest shows the whole value; otherwise "summary matches only", which is not a reproduction (refined by the owner after the review, 4.10) |
| 10 | Where the builders run | Wherever Fable and Opus are available. The closed environment is the target, not the workshop. |
| 11 | Lessons across analyses | `wf lessons --json` lines, and `wf lessons --export FILE` with a defined lesson identity. A project memory keeps the sentence and the ledger ids as pointers. |
| 12 | Column-level lineage | Not built. Column traces stay by name and say so. |
| 13 | Dependencies and network | No new dependencies. No network, at build time or run time. |
| 14 | Hash length | 32 hex written, 10 or more read (4.4) |
| 15 | What "current" means | Membership slots with `alive` intervals (4.6) |
| 16 | Default seed | From name, input keys and literal parameters; recorded and carried into notebooks (4.4) |
| 17 | Repeated names in one run | `name#2`, `name#3` for checks and claims (4.5) |
| 18 | Notebook slices with warned cells | Never refuse; include them (4.10, S35) |
| 19 | `wf apply` | Data-form patches: nine forms, the lines written by wf (4.9; replaced the whitelist grammar after the review) |
| 20 | Exit codes | 0 ok; 1 failed or could not do what was asked, including a query miss; 2 gate failed; 3 locked (4.11) |
| 21 | One CLI, many owners | A command registry in `base.py`; the package concatenates into one file (4.13) |
| 22 | What Appendix A carries | The built tool, generated from the build and tested to equal it; the POC stays in plan v0.1. Since the cold rebuild it is carried as its tree (row 25) |
| 23 | I2 | The honest-process assumption stated; ledger checks are best-effort tamper detection; prevention belongs to hooks |
| 24 | A hash chain (O2) | Not built: it would detect only what the threat-model line puts outside |
| 25 | What the plan carries | The tree the tool is built from, as file blocks: the package, the packager and the demo (A), the contracts with the lead's `README.md` (B), the tests (C). The single file is built from it and checked by its sha256, not printed. No tool to cut the single file back into modules: with the package carried, none is needed |
| 26 | Tests that need what the plan does not carry | Marked `@needs(path)`: they skip and name the file. The frozen fixtures, the skill folder and the POC stay in the repository |
| 27 | 4.11 | The command and option tables are generated from the command registry and tested against `--help`. Exit codes are stated per command as the tool behaves; where commands of one kind differ, nothing was changed (gap 64) |
| 28 | `wf log --kind` | A value that is not an event type exits 1 and names the types, as `find` does for its filters. A type that no event has still answers `no event matches`, exit 0 |
| 29 | The holdout budget through an intermediate step (was O1) | A step that returns protected data unchanged is an alias of it and its consumers count against the original; a step that changes the data is one use, and a prep, fit and score chain is left alone (4.7) |
| 30 | When the skill is for | An analysis that will be handed over, reviewed, revisited or reported from, or that holds data back; not a quick one-off number. From the behavior experiment (section 12) |

### Open

Defaults are what the plan assumes if nothing is said.

| # | Decision | Default |
|---|---|---|
| O3 | Whether to vendor the skills library's checker into the plan or the repository, or write its rules here. Phase 5's pass condition depends on it, and the v0.1 build did not have it. | The stand-in's stated rules (section 0); run the library's checker before shipping there. Still open after the v0.2 build: no such checker was on the build machine |

---

## 14. Kickoff prompt

```text
You are the lead for building `wf`, an analytical workflow kernel. The plan, the contracts and the built
tool (v0.2) are in wf-build-plan.md: the tool is carried as its tree, with the packager, a demo and the
tests. Read sections 0 to 14 before doing anything. Skim the headings of the appendices.

Step 1. Put wf-build-plan.md in an empty folder and do exactly what section 0 says: split, build, check
the sha256 and that the packager left the plan unchanged, run the suite on the package and on the single
file, run the demo. Paste the last lines of each command. If any fails, stop and tell me.

Step 2. Open the generated work/monitor.html and read section 7 against it, so you know what the product
should feel like.

Step 3. Phase 0 from section 9, starting from the tree you built: read contracts/README.md and continue
it, write a scenario and a failing test for each new requirement, and rebuild the fixtures you can. Tell
me which tests still skip and why. Commit and pin that commit. Show me the contracts and what the new
requirements change in them before you go on.

Step 4. Build only what the new requirements change, in the phases of section 9, with one Opus subagent
per work package, using the task template and the file ownership table in section 10, all starting from
the pinned commit. Merge. Send a fresh Opus subagent as verifier with the contracts, the tree, the scenario
commands, the attack list of section 10 and the threat-model line of section 2 only. Every attack that
works inside the line becomes a scenario and a hardening task for the package that owns the code; one
round, then the stop rule.

Step 5. Rebuild the single file from the final tree with python tools/package.py, which also rewrites
the generated parts of the plan. Run the phase 6 smoke run with fresh agents that get only the skill, and
fix what they trip on.

Rules. You alone change contracts. Record every decision you take, and every small cross-package fix you
make yourself, in contracts/README.md. One owner per file. No new dependencies, no network, no hooks
before phase 7. Implementers show each new test failing on broken code. Every "done" carries command
output, and you rerun the acceptance commands yourself before you accept a phase. Section 2's invariants
outrank any scenario, and its threat-model line decides what is a finding. Keep build notes as you go:
every place this plan was wrong, silent or unsafe, with a status of fixed, decided, kept or open.

Ask me the open questions in section 13 now if their defaults are not acceptable. Otherwise use the
defaults. Stop after the smoke run and report: what passed, what did not, what the verifiers broke, and
what you would change in the plan.
```

---

## References

Claude Code documentation, read on 2026-12-06:

- Hooks: https://code.claude.com/docs/en/hooks
- Skills: https://code.claude.com/docs/en/skills
- Subagents: https://code.claude.com/docs/en/sub-agents
- Dynamic workflows: https://code.claude.com/docs/en/workflows
- Code Mode: https://code.claude.com/docs/en/code-mode

---

## Appendix A: the tool

Normative: this is the tool the plan describes, as built. It is carried as the tree it is built from: the `wf/` package, the packager and the demo here, the contracts in Appendix B and the tests in Appendix C. `split.py` (section 0) writes every block to the path its marker names, byte for byte as the repository has it. `dist/wf.py`, the single file, is not printed: `python tools/package.py` builds it from the package by the rules of 4.13, and section 0 states its sha256. The appendices are generated from the tree by `tools/plan_appendix.py`, and a test splits this file into an empty folder, builds there, and checks that the single file and this plan come out the same (S70). A new build starts here: split, build, run the tests, then change what the new requirements change (section 9).

### The package

The modules of `wf/` in build order (4.13), then the monitor's page template, which the packager inlines.

### `wf/base.py`

<!-- wf:file wf/base.py -->
````python
"""Names every module shares: the version, the verbs, the error type, and the command registry.

Packaging contract (contracts/README.md): every module in wf/ imports its siblings only as
`from .module import a, b` (or `from . import module`) at the top level, and no two modules
define the same top-level name, so tools/package.py can concatenate them into one wf.py.
"""
import json

VERSION = "0.2.0"
VERBS = {"step", "decide", "check", "claim", "trials", "check_rows", "check_budget",
         "check_lineage", "check_confirmatory", "check_reviewed",
         "ref", "register_digester", "register_serializer"}   # build additions (contracts/README.md, API)
CONTROL_KW = {"name", "seed", "protect", "budget", "group"}


class WfError(Exception):
    pass


# ---------------------------------------------------------------- command registry
# A module adds a command with @command(name, help, arg(...), ...). The function takes the parsed
# arguments and returns an exit code. cli.main builds argparse from this table, in registration order.
COMMANDS = {}


def arg(*names, **kw):
    return (names, kw)


def command(name, help, *args):
    def deco(fn):
        COMMANDS[name] = {"help": help, "args": args, "fn": fn, "order": len(COMMANDS)}
        return fn
    return deco


def _parse_sets(items):
    """NAME=JSON pairs from --set into a dict. A value that is not JSON is taken as a string."""
    out = {}
    for it in items or []:
        k, _, v = it.partition("=")
        try:
            out[k] = json.loads(v)
        except Exception:
            out[k] = v
    return out


def tty(text, limit=200):
    """Untrusted text (names, details, error messages, cell titles) made safe for one terminal line.

    Every control character (Unicode category C: newline, carriage return, tab, ESC, format characters, lone
    surrogates) and every line or paragraph separator is written as a visible escape such as \\n or \\x1b, so no
    name can start a new line, forge a report line or move the cursor. Text longer than `limit` characters is
    cut and says how much was cut. Every command that prints a name or a detail goes through this."""
    import unicodedata
    s = text if isinstance(text, str) else str(text)
    out = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat[0] == "C" or cat in ("Zl", "Zp"):
            named = {"\n": "\\n", "\r": "\\r", "\t": "\\t"}.get(ch)
            out.append(named or ("\\x%02x" % ord(ch) if ord(ch) < 0x100 else "\\u%04x" % ord(ch)))
        else:
            out.append(ch)
    s = "".join(out)
    if limit and len(s) > limit:
        s = s[:limit] + "... (+%d characters)" % (len(s) - limit)
    return s
````
<!-- wf:end -->

### `wf/core.py`

<!-- wf:file wf/core.py -->
````python
"""Hashing, digests, seeds and claim rendering.

The block between the WF-CORE markers is inlined verbatim into exported notebooks (see shim.py),
so it must stay self-contained: standard library only, its own imports, no names from other modules.
"""
# ==== WF-CORE-BEGIN ====  (this block is inlined verbatim into exported notebooks)
import copy, hashlib, json, math, os, random, re, string, sys, zlib

_DIGESTERS, _SERIALIZERS = [], []   # (type, fn) and (type, dump, load); the latest registration wins


def register_digester(typ, fn):
    """Describe results of type typ (any type, built-in ones included) with fn(obj) -> small plain-JSON dict that has
    a "type" field. The latest registration wins."""
    for t in (typ if isinstance(typ, tuple) else (typ,)):
        if not isinstance(t, type):
            raise TypeError("register_digester: %r is not a type" % (t,))
    _DIGESTERS.insert(0, (typ, fn))


def register_serializer(typ, dump, load):
    """Cache and hash results of type typ with dump(obj) -> bytes and load(bytes) -> obj."""
    _SERIALIZERS.insert(0, (typ, dump, load))


def _ser_for(o):
    """The registered (type, dump, load) for o, or None."""
    for reg in _SERIALIZERS:
        if isinstance(o, reg[0]):
            return reg
    return None


def _ser_label(typ):
    return "custom:%s.%s" % (getattr(typ, "__module__", "?"), getattr(typ, "__qualname__", typ.__name__))


def _np():
    # A value can only be a numpy or pandas object when the analysis imported the library, so never import it here.
    return sys.modules.get("numpy")


def _pd():
    return sys.modules.get("pandas")


def _canon(o):
    """Canonical JSON-able form of plain data, used for hashing. A set is its canonical elements, sorted, so it gives
    the same key in every process (string hashing, and so set order, differs between processes)."""
    np = _np()
    if np is not None and isinstance(o, np.generic):
        o = o.item()
    if o is None or isinstance(o, (bool, int, float, str)):
        return o
    if isinstance(o, (list, tuple)):
        return [_canon(x) for x in o]
    if isinstance(o, dict):
        return {str(k): _canon(v) for k, v in o.items()}
    if isinstance(o, (set, frozenset)):
        return {"__set__": sorted((_canon(x) for x in o), key=lambda c: json.dumps(c, sort_keys=True))}
    return {"__h__": chash(o)}


def override_like(orig, new):
    """The value an override gives a decision: a number takes the numeric type of the script's own value when it is
    integral (script 0.5, override 2 -> 2.0; script 1, override 2.0 -> 2), because the monitor cannot tell 1 from
    1.0. Dicts and lists are matched item by item; a bool never converts."""
    if isinstance(orig, bool) or isinstance(new, bool):
        return new
    if isinstance(orig, float) and isinstance(new, int):
        return float(new)
    if isinstance(orig, int) and isinstance(new, float) and math.isfinite(new) and new.is_integer():
        return int(new)
    if isinstance(orig, dict) and isinstance(new, dict):
        return {k: override_like(orig[k], v) if k in orig else v for k, v in new.items()}
    if isinstance(orig, list) and isinstance(new, list) and len(orig) == len(new):
        return [override_like(a, b) for a, b in zip(orig, new)]
    return new


def chash(o):
    """Content hash of a result (32 hex). Registered types hash by their dump bytes; tables by cell values."""
    pd, np = _pd(), _np()
    h = hashlib.sha256()
    reg = _ser_for(o)
    if reg is not None:
        h.update(b"sr")
        h.update(getattr(reg[0], "__qualname__", reg[0].__name__).encode())
        h.update(reg[1](o))
        return h.hexdigest()[:32]
    if np is not None and isinstance(o, np.generic):
        o = o.item()
    if pd is not None and isinstance(o, pd.DataFrame):
        h.update(b"df")
        h.update(json.dumps([str(c) for c in o.columns]).encode())
        h.update(json.dumps([str(t) for t in o.dtypes]).encode())
        h.update(pd.util.hash_pandas_object(o, index=True).values.tobytes())
    elif pd is not None and isinstance(o, pd.Series):
        h.update(b"se")
        h.update(str(o.dtype).encode())
        h.update(pd.util.hash_pandas_object(o, index=True).values.tobytes())
    elif np is not None and isinstance(o, np.ndarray):
        h.update(b"np")
        h.update(str(o.dtype).encode())
        h.update(str(o.shape).encode())
        h.update(np.ascontiguousarray(o).tobytes())
    elif o is None or isinstance(o, (bool, int, float, str, list, tuple, dict, set, frozenset)):
        h.update(b"js")
        h.update(json.dumps(_canon(o), sort_keys=True).encode())
    else:
        import pickle
        h.update(b"pk")
        h.update(pickle.dumps(o, protocol=4))
    return h.hexdigest()[:32]


def _j(o, depth=0):
    """Bounded, strictly-JSON copy of a value (digests must never carry NaN or huge payloads)."""
    np = _np()
    if np is not None and isinstance(o, np.generic):
        o = o.item()
    if o is None or isinstance(o, bool):
        return o
    if isinstance(o, int):  # beyond 2**53 a JavaScript number loses digits, so the page would show the wrong value
        return o if -2 ** 53 <= o <= 2 ** 53 else str(o)
    if isinstance(o, str):
        return o if len(o) <= 300 else o[:300] + "..."
    if isinstance(o, float):
        return o if math.isfinite(o) else str(o)
    if depth > 4:
        return "..."
    if isinstance(o, dict):
        return {str(k): _j(v, depth + 1) for k, v in list(o.items())[:60]}
    if isinstance(o, (list, tuple)):
        return [_j(x, depth + 1) for x in list(o)[:60]]
    if isinstance(o, (set, frozenset)):
        return _j(_canon(o)["__set__"], depth)
    return repr(o)[:300]


def _cut(o, depth=0):
    """True when _j(o) does not show all of o: a long text, list or dict, deep nesting, or an object shown by repr."""
    np = _np()
    if np is not None and isinstance(o, np.generic):
        o = o.item()
    if o is None or isinstance(o, (bool, int, float)):
        return False
    if isinstance(o, str):
        return len(o) > 300
    if depth > 4:
        return True
    if isinstance(o, dict):
        return len(o) > 60 or any(_cut(v, depth + 1) for v in o.values())
    if isinstance(o, (list, tuple)):
        return len(o) > 60 or any(_cut(v, depth + 1) for v in o)
    if isinstance(o, (set, frozenset)):
        return _cut(_canon(o)["__set__"], depth)
    return True


def digest(o):
    """Small description of a result: what the model, the checks, the claims and the monitor see. A record, list or
    scalar that _j shortens says so ("cut"), so a reproduction knows the digest is not the whole value."""
    for typ, fn in _DIGESTERS:
        if isinstance(o, typ):
            d = fn(o)
            d = dict(d) if isinstance(d, dict) else {"value": d}
            d["type"] = str(d.get("type", typ.__name__))
            return _j(d)
    pd, np = _pd(), _np()
    if pd is not None and isinstance(o, pd.DataFrame):
        cols = []
        for i, c in enumerate(list(o.columns)[:40]):
            s = o.iloc[:, i]  # by position: a repeated column name is described once for each of its columns (W)
            d = {"name": str(c), "dtype": str(s.dtype), "nulls": int(s.isna().sum())}
            if pd.api.types.is_numeric_dtype(s) and s.dtype.kind in "biuf":
                x = s.dropna()  # a nullable column (Int64, boolean, Float64) with no values has no min, max or mean
                if len(x):
                    d.update(min=_j(float(x.min())), max=_j(float(x.max())), mean=_j(float(x.mean())))
            else:
                d["unique"] = int(s.nunique(dropna=True))
                d["top"] = [[_j(k if isinstance(k, (str, int, float, bool)) else str(k)), int(v)]
                            for k, v in s.value_counts(dropna=True).head(3).items()]
            cols.append(d)
        h = o.head(5)
        names = _uniq_names([str(c) for c in o.columns])
        if names != [str(c) for c in o.columns]:  # head rows are JSON objects: a repeated name is shown as name#2
            h = h.set_axis(names, axis=1)
        head = json.loads(h.to_json(orient="records", date_format="iso", default_handler=str))
        ix = o.index  # the head rows do not show the index: say whether it is the default 0..n-1 (section 16)
        rng = type(ix).__name__ == "RangeIndex" and ix.start == 0 and ix.step == 1
        return {"type": "table", "rows": int(len(o)), "cols": int(o.shape[1]),
                "nulls": int(o.isna().sum().sum()), "columns": cols, "head": head, "index": "range" if rng else "other"}
    if np is not None and isinstance(o, np.ndarray):
        d = {"type": "array", "shape": list(o.shape), "dtype": str(o.dtype)}
        if o.dtype.kind in "biuf":  # min, max and mean of the finite values (contracts/README.md section 16)
            x = o[np.isfinite(o)] if o.dtype.kind == "f" else o
            if x.size:
                d.update(min=_j(float(x.min())), max=_j(float(x.max())), mean=_j(float(x.mean(dtype=np.float64))))
        return d
    if np is not None and isinstance(o, np.generic):
        o = o.item()
    if isinstance(o, dict):
        d = {"type": "record", "value": _j(o)}
    elif isinstance(o, (list, tuple)):
        d = {"type": "list", "len": len(o), "value": _j(o)}
    elif o is None or isinstance(o, (bool, int, float, str)):
        d = {"type": "scalar", "value": _j(o)}
    else:
        return {"type": type(o).__name__, "repr": repr(o)[:300]}
    if _cut(o):
        d["cut"] = True
    return d


def _uniq_names(names):
    """Column names as keys of a JSON object: the second and later uses of a name become name#2, name#3, ... (a name
    already taken is skipped)."""
    taken, seen, out = set(names), {}, []
    for n in names:
        if n in seen:
            k = seen[n] + 1
            while "%s#%d" % (n, k) in taken:
                k += 1
            seen[n] = k
            n = "%s#%d" % (n, k)
            taken.add(n)
        else:
            seen[n] = 1
        out.append(n)
    return out


def view_of(dg):
    """What predicates and claim templates receive: a record's dict, a table's summary, a scalar. A repeated column
    name is keyed name#2, name#3, ... as in the digest's head rows."""
    t = dg.get("type")
    if t in ("record", "list", "scalar"):
        return dg.get("value")
    if t == "table":
        cs = dg["columns"]
        return {"rows": dg["rows"], "cols": dg["cols"], "nulls": dg["nulls"],
                "columns": dict(zip(_uniq_names([c["name"] for c in cs]), cs))}
    return dg


def seed_for(name, occurrence=0):
    """The POC's default seed (name and occurrence). The build records the seed it used on every step event."""
    return zlib.crc32(("%s#%d" % (name, occurrence)).encode()) & 0x7FFFFFFF


def seed_all(seed):
    random.seed(seed)
    np = _np()
    if np is not None:
        np.random.seed(seed % (2 ** 32 - 1))


# A claim's format spec: [sign][,|_][.precision][type], type one of f e g % d s. No fill, alignment or width: a spec
# such as {r.n:1<3} would write digits that no result holds (5 -> "511").
_CLAIM_SPEC = re.compile(r"[+\- ]?[,_]?(\.\d{1,2})?[feg%ds]?\Z")


def render_claim(template, views):
    """Fill {alias.path:format} from result views. Returns (text, parts)."""
    out, parts = [], []
    for lit, field, spec, _conv in string.Formatter().parse(template):
        if lit:
            out.append(lit)
            parts.append({"t": lit})
        if field is None:
            continue
        if spec and not _CLAIM_SPEC.match(spec):
            raise ValueError("the format spec ':%s' of {%s} is not allowed; a claim's spec is [sign][,|_][.precision][type] "
                             "with type f, e, g, %%, d or s (no fill, alignment or width)" % (spec, field))
        alias, _, path = field.partition(".")
        if alias not in views:
            raise KeyError("claim cites '%s', which was not passed as a result" % alias)
        v = views[alias]
        for p in [p for p in path.split(".") if p]:
            v = v[p] if isinstance(v, dict) else v[int(p)]
        txt = format(v, spec or "")
        out.append(txt)
        parts.append({"t": txt, "ref": alias, "path": path})
    return "".join(out), parts


def _leaves(o, pre="", acc=None):
    acc = {} if acc is None else acc
    if isinstance(o, dict):
        for k, v in o.items():
            _leaves(v, pre + "/" + str(k), acc)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            _leaves(v, pre + "/" + str(i), acc)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        acc[pre] = float(o)
    else:
        acc[pre] = o
    return acc


def _complete(d):
    """A digest that shows its whole value: a scalar, record or list that _j did not shorten, or a table with the
    default index whose every row and column it shows."""
    t = d.get("type")
    if t in ("scalar", "record", "list"):
        return not d.get("cut")
    return t == "table" and isinstance(d.get("head"), list) and d.get("rows") == len(d["head"]) \
        and d.get("cols") == len(d.get("columns") or ()) and d.get("index") == "range"


def verdict(out, dg, rec_out, rec_dg, rtol=1e-9):
    """A recomputed result against the recorded one (contracts/README.md section 16): "identical" (same content hash),
    "equal within tolerance" (the digests show the whole value and every leaf agrees, floats within rtol),
    "summary matches only" (they show a summary that agrees: not a reproduction), or "differs"."""
    if out == rec_out:
        return "identical"
    if not (isinstance(dg, dict) and isinstance(rec_dg, dict)):
        return "differs"
    a, b = _leaves(dg), _leaves(rec_dg)
    if a.keys() != b.keys():
        return "differs"
    for k in a:
        x, y = a[k], b[k]
        if isinstance(x, float) and isinstance(y, float):
            if not (x == y or abs(x - y) <= rtol * max(1.0, abs(x), abs(y))):
                return "differs"
        elif x != y:
            return "differs"
    return "equal within tolerance" if _complete(dg) and _complete(rec_dg) else "summary matches only"


def file_fingerprint(path, whole=64 << 20):
    """The fingerprint ref() gives a file when the caller gives none: a hash of its bytes up to 64 MB, and of its
    size and modification time beyond that (reading a large file on every run would cost more than the run)."""
    size = os.path.getsize(path)
    if size > whole:
        return "size:%d:mtime:%d" % (size, os.stat(path).st_mtime_ns)
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return "sha256:" + h.hexdigest()[:32]
# ==== WF-CORE-END ====


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _key(*parts):
    """A node key, check or claim ident, or look-cell key: 32 hex of sha256 over canonical JSON."""
    return hashlib.sha256(json.dumps(_canon(parts), sort_keys=True).encode()).hexdigest()[:32]


def seed_from(name, a_spec, k_spec):
    """Default seed (gap 16): from the step name, its input keys and its literal parameters, not its position."""
    return int(_key("seed", name, a_spec, k_spec)[:8], 16) & 0x7FFFFFFF
````
<!-- wf:end -->

### `wf/ledger.py`

<!-- wf:file wf/ledger.py -->
````python
"""The ledger: the append-only event log .wf/ledger.jsonl, its in-memory indexes, and the writer lock (I1, I2).

The indexes are updated per event as the ledger is read or written, so no verb rescans the ledger (gap 7).
Membership (contracts/README.md section 5) lives here because the kernel keeps it incrementally to write
run_end.left; derive() runs the same class over the events it is given.
"""
import json, os, time

from .base import WfError


class _Membership:
    """Which recorded things are current, as the ledger is read in order (contracts/README.md, "Membership").

    Every step, decision, count, ref, check and claim fills a slot: (step, name, occurrence), (decision, name),
    (count, group), (ref, name, occurrence), (check, name), (claim, name). The latest thing recorded in a slot is
    in it. When a run ends ok, every slot that run did not touch is emptied: that part of the script is gone. A run
    that fails, or has not ended yet, empties nothing, so the parts of the script it never reached keep their value.
    A member is current. A node that leaves its last slot gets superseded_by = what took the slot, or None.
    alive lists the closed ledger intervals [from_seq, to_seq] (to_seq None: still current) where it is current.
    gone holds what left since the latest run_start (the kernel writes it as run_end.left). No slot is kept for a
    skipped look cell: a look cell whose last execution recorded anything is never skipped.
    """

    def __init__(self):
        self.slot_of, self.n, self.run_slots = {}, {}, set()
        self.alive, self.sup, self.gone = {}, {}, set()

    def _join(self, key, seq):
        self.n[key] = self.n.get(key, 0) + 1
        if self.n[key] == 1:
            self.alive.setdefault(key, []).append([seq, None])
            self.sup.pop(key, None)

    def _leave(self, key, seq, by):
        self.n[key] -= 1
        if self.n[key] == 0:
            self.alive[key][-1][1] = seq - 1
            self.sup[key] = by
            self.gone.add(key)

    def fill(self, slot, key, seq):
        self.run_slots.add(slot)
        old = self.slot_of.get(slot)
        if old == key:
            return
        self.slot_of[slot] = key
        self._join(key, seq)
        if old is not None:
            self._leave(old, seq, key)

    def run_start(self):
        self.run_slots = set()
        self.gone = set()

    def run_end(self, ok, seq):
        if ok:
            for slot in [s for s in self.slot_of if s not in self.run_slots]:
                self._leave(self.slot_of.pop(slot), seq, None)

    def current(self, key):
        return self.n.get(key, 0) > 0

    def leaving(self, ok):
        """What run_end(ok) would leave behind: node key -> what took its slot, or None (run_end.left)."""
        out = {k: self.sup.get(k) for k in self.gone if not self.current(k)}
        if ok:
            emptied = {}
            for slot, k in self.slot_of.items():
                if slot not in self.run_slots:
                    emptied[k] = emptied.get(k, 0) + 1
            out.update({k: None for k, c in emptied.items() if self.n.get(k, 0) == c})
        return {k: v for k, v in out.items() if not k.startswith(("check:", "claim:"))}


NO_RESULT = "0" * 32   # the key a check is recorded on when `on` holds no recorded result; no node has it
CHECK_KINDS = ("contract", "order", "lineage", "count", "review")
CLAIM_KINDS = ("finding", "lesson", "caveat")
_EV_REQ = {"run_end": ("status",), "cell": ("i", "sha", "status"), "step": ("key", "name"), "verify": ("key", "name", "ok"),
           "decide": ("key", "name"), "count": ("key", "name"), "ref": ("key", "name"), "check": ("name",),
           "claim": ("name",), "review": ("key", "verdict"), "peek": ("key",)}


# The type every field must have when present (A3): an event with a field of another type is skipped, listed in
# derive's integrity, and refused by submit and --strict. "strs" is a list of text, "left" run_end.left's
# {key: key or null}, "num" an int or float, "int" an int that is not a bool.
_EV_TYPES = {
    "run_start": {"script": str, "script_sha": str, "n_cells": "int", "overrides": dict, "cold": bool, "env": dict},
    "run_end": {"blocked": "strs", "left": "left", "packages": dict},
    "cell": {"i": "int", "sha": str, "title": str, "kind": str, "status": str, "error": str, "stdout": str,
             "dur_ms": "num", "binds": dict, "lkey": str, "cached": bool, "warnings": "strs"},
    "step": {"occ": "int", "fn": str, "src": str, "fp": dict, "params": dict, "seed": "int", "dur_ms": "num",
             "stdout": str, "group": str, "protected": dict, "status": str, "out": str, "digest": dict, "error": str,
             "var": str, "ser": str, "warnings": "strs", "cached": bool},
    "verify": {"occ": "int", "ok": bool, "exact": bool, "verdict": str, "out": str, "expected": str, "dur_ms": "num"},
    "decide": {"why": str, "evidence": "strs", "revises": str, "overridden": bool, "digest": dict, "out": str,
               "cached": bool},
    "count": {"group": str, "value": dict, "keys": "strs", "digest": dict, "out": str, "cached": bool},
    "ref": {"occ": "int", "location": str, "fingerprint": str, "digest": dict, "out": str, "cached": bool},
    "check": {"ok": bool, "blocking": bool, "src": str, "detail": str, "note": str, "args": dict, "cached": bool},
    "claim": {"warnings": "strs", "cached": bool},
    "review": {"verdict": str, "by": str, "note": str},
    "peek": {},
    "repair": {"dropped_bytes": "int", "dropped": str},
}
# Every event type, in the order of the table in plan 4.3. This is the one list: the keys of the table above, so a
# type cannot be added without saying what its fields hold. `wf log --kind` checks against it and prints it (S69).
EVENT_TYPES = tuple(_EV_TYPES)


def _typed(v, want):
    if want == "int":
        return isinstance(v, int) and not isinstance(v, bool)
    if want == "num":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if want == "strs":
        return isinstance(v, list) and all(isinstance(x, str) for x in v)
    if want == "left":
        return isinstance(v, dict) and all(isinstance(x, str) or x is None for x in v.values())
    return isinstance(v, want)


def _sane(e):
    """(event, problem): what the readers may rely on. A well-formed event comes back as it is. One that an older
    build or a bad call wrote (a name that is not text, a check on no result, an unknown kind) comes back normalised,
    with a note; one that cannot be read at all, or has a field of the wrong type (a check whose ok is not true or
    false, a step ok without a digest), comes back as None, with the reason. No reader ever sees the rest."""
    if not isinstance(e, dict) or not isinstance(e.get("seq"), int) or not isinstance(e.get("t"), str) \
            or not isinstance(e.get("run"), int) or isinstance(e.get("seq"), bool) or isinstance(e.get("run"), bool):
        return None, "a line that is not a ledger event (it needs integer seq and run, and a type t): %s" % str(e)[:80]
    t = e["t"]
    for f in _EV_REQ.get(t, ()):
        if f not in e:
            return None, "event %d (%s) has no %s, so it is skipped" % (e["seq"], t, f)
    if "key" in e and not isinstance(e["key"], str):
        return None, "event %d (%s) has a key that is not text, so it is skipped" % (e["seq"], t)
    bad = [f for f, want in _EV_TYPES.get(t, {}).items() if e.get(f) is not None and not _typed(e[f], want)]
    if t == "step" and e.get("status") == "ok" and not e.get("cached") and not all(
            isinstance(e.get(f), w) for f, w in (("digest", dict), ("out", str))):
        bad += [f for f, w in (("digest", dict), ("out", str)) if not isinstance(e.get(f), w) and f not in bad]
    if t in ("check", "verify") and not isinstance(e.get("ok"), bool) and "ok" not in bad:
        bad.append("ok")
    if bad:
        return None, "event %d (%s) has %s of the wrong type, so it is skipped" % (e["seq"], t, ", ".join(sorted(bad)))
    fix = {}
    if not isinstance(e.get("ts"), (int, float)):
        fix["ts"] = 0
    if "name" in e and not isinstance(e["name"], str):
        fix["name"] = str(e["name"])
    if t == "step" and not e.get("cached"):
        ins = e.get("inputs")
        if not isinstance(ins, list) or not all(isinstance(i, dict) and isinstance(i.get("key"), str) for i in ins):
            fix["inputs"] = [{"key": i["key"], "arg": str(i.get("arg", ""))} for i in (ins if isinstance(ins, list) else [])
                             if isinstance(i, dict) and isinstance(i.get("key"), str)]
    elif t == "check":
        on = e.get("on")
        if not isinstance(on, list) or not on or not all(isinstance(k, str) for k in on):
            fix["on"] = [k for k in (on if isinstance(on, list) else []) if isinstance(k, str)] or [NO_RESULT]
        if e.get("kind") not in CHECK_KINDS:
            fix["kind"] = "contract"
        if not isinstance(e.get("blocking"), bool):  # missing or null: not blocking
            fix["blocking"] = False
        if not isinstance(e.get("ident"), str):
            fix["ident"] = "check:" + str(e.get("name"))
    elif t == "claim":
        if e.get("kind", "finding") not in CLAIM_KINDS:
            fix["kind"] = "finding"
        for f in ("template", "text"):
            if not isinstance(e.get(f), str):
                fix[f] = str(e.get(f, ""))
        if not isinstance(e.get("parts"), list) or not all(isinstance(p, dict) for p in e["parts"]):
            fix["parts"] = [p for p in (e.get("parts") if isinstance(e.get("parts"), list) else []) if isinstance(p, dict)]
        if not isinstance(e.get("evidence"), list) or not all(isinstance(k, str) for k in e["evidence"]):
            fix["evidence"] = [k for k in (e.get("evidence") if isinstance(e.get("evidence"), list) else []) if isinstance(k, str)]
        if e.get("primary") is not None and not isinstance(e.get("primary"), str):
            fix["primary"] = None
        if not isinstance(e.get("ident"), str):
            fix["ident"] = "claim:" + str(e.get("name"))
    elif t == "run_end":
        if e.get("status") not in ("ok", "error"):
            fix["status"] = "error"
        for f in ("title", "note"):
            if e.get(f) is not None and not isinstance(e[f], str):
                fix[f] = str(e[f])
    elif t == "cell" and (not isinstance(e.get("i"), int) or not isinstance(e.get("sha"), str)):
        return None, "event %d (cell) has no cell index or sha, so it is skipped" % e["seq"]
    if not fix:
        return e, None
    what = ", ".join(sorted(k for k in fix if k != "ts")) or "ts"
    return dict(e, **fix), "event %d (%s %s) was written by an older or a bad call; read with %s normalised" % (
        e["seq"], t, fix.get("name", e.get("name", "")), what)


def _review_in_run(e, open_run, ended, live_run=None):
    """A review written between a run_start and its run_end, so by the running script and not by `wf review`, which
    waits for the lock. A run with no run_end (killed) only covers the reviews that carry a cell, or, in the process
    that is running it, every review."""
    return open_run is not None and (open_run in ended or open_run == live_run or "cell" in e)


def _slot(e):
    t = e["t"]
    if t in ("step", "verify"):
        return ("step", e["name"], e.get("occ", 0))
    if t == "decide":
        return ("decision", e["name"])
    if t == "count":
        return ("count", e.get("group") or e["name"])
    if t == "ref":
        return ("ref", e["name"], e.get("occ", 0))
    if t == "check":
        return ("check", e["name"])
    if t == "claim":
        return ("claim", e["name"])
    return None


class _State:
    def __init__(self):
        self.root = None
        self.here = None     # the script's folder
        self.run = 0
        self.seq = 0
        self.cell = None
        self.events = []
        self.fh = None       # the ledger, open for appending while this process writes
        self.idx = {}        # node key -> first successful full event (or the first error, until one succeeds), with
                             # out and digest of the latest successful one (V)
        self.first = {}      # node key -> position of its first full event, whatever its status (t0 in plan 4.6)
        self.inp = {}        # node key -> input keys
        self.ser = {}        # step key -> serializer of its cache file (latest computed event)
        self.dec_cur = {}    # decision name -> key of the latest decide event
        self.cnt_cur = {}    # group -> key of the latest count event
        self.seen = {}       # ident of a check / claim -> its latest recorded outcome
        self.look = {}       # look-cell key -> first event
        self.look_rec = set()  # look-cell keys whose execution recorded a verb event (through a helper, A3)
        self.rec_cells = set() # (run, cell index) of the cells that recorded a verb event
        self.grp = {}        # group -> keys of successful steps in it, ever
        self.cons = {}       # node key -> distinct steps that took it directly as an input, in ledger order
        self.peeks = {}      # protected key -> positions of peeks
        self.slot_keys = {}  # step slot (name, occ) -> {key: position of its first fill}, dead keys included (V)
        self.key_slots = {}  # step key -> {slot (name, occ): position of its first fill}
        self.alias = {}      # alias key -> the protected key it copies (W3, derive._alias_roots)
        self.aliases_of = {} # protected key -> {alias key: position of its first event}
        self.rev = {}        # node key -> review events
        self.prot = []       # protected node keys, in order of first appearance
        self.pdesc = {}      # protected key -> keys of nodes that descend from it
        self.panc = {}       # node key -> protected keys among its ancestors
        self.anc = {}        # memo: node key -> all ancestors (inputs never change for a key)
        self.pkgs = {}       # run -> package versions recorded at its end
        self.env = {}        # run -> env recorded at its start
        self.shas = set()    # cell shas that ran before
        self.mem = _Membership()
        self.occ = {}
        self.rocc = {}
        self.overrides = {}
        self.cold = False
        self.in_step = False
        self.say = []
        self.notes = []      # what reading the ledger found wrong: lines skipped or normalised, reviews ignored
        self.open_run = None # the run between its run_start and its run_end, as the ledger is read
        self.ended = set()   # runs that have a run_end in the ledger as it was opened
        self.live_run = None # the run this process is executing
        self.used = {}       # (check or claim, name) -> calls so far in this run (#2, #3 for the later ones)
        self.taken = set()   # (check or claim, recorded name) in this run
        self.run_keys = set()  # step keys computed or reused in this run
        self.decided = set()   # decision names made in this run


S = _State()

_CACHE_EXT = {"pickle": ".pkl", "parquet": ".parquet"}


def _cpath(key, ser=None):
    """Cache file of a node: .pkl for pickle, .parquet for tables, .bin for a registered serializer."""
    ser = ser or S.ser.get(key) or "pickle"
    return os.path.join(S.root, "cache", key + _CACHE_EXT.get(ser, ".bin"))


def _index(e):
    e, note = _sane(e)
    if note:
        S.notes.append(note)
    if e is None:
        return
    t = e["t"]
    sl = _slot(e)
    if sl is not None:
        S.mem.fill(sl, e["key"] if sl[0] not in ("check", "claim") else "%s:%s" % sl, e["seq"])
        if isinstance(e.get("cell"), int):
            S.rec_cells.add((e["run"], e["cell"]))
        if t == "step":
            S.slot_keys.setdefault(sl[1:], {}).setdefault(e["key"], e["seq"])
            S.key_slots.setdefault(e["key"], {}).setdefault(sl[1:], e["seq"])
    elif t == "cell":
        if not e.get("cached") and e.get("lkey") and (e["run"], e["i"]) in S.rec_cells:
            S.look_rec.add(e["lkey"])  # a look cell that recorded something: never reused from cache (A3)
    elif t == "run_start":
        S.mem.run_start()
        S.open_run = e["run"]
        if e.get("env"):
            S.env[e["run"]] = e["env"]
    elif t == "run_end":
        S.mem.run_end(e.get("status") == "ok", e["seq"])
        S.open_run = None
        if e.get("packages"):
            S.pkgs[e["run"]] = e["packages"]
    if t in ("step", "decide", "count", "ref") and not e.get("cached"):
        k = e["key"]
        new = k not in S.idx
        if new:
            S.first[k] = e["seq"]
        if new or (S.idx[k].get("status") == "error" and e.get("status") == "ok"):
            S.idx[k] = e
        elif t == "step" and e.get("status") == "ok":  # V: a key recomputed after gc: .d reads what the cache holds
            S.idx[k] = dict(S.idx[k], out=e.get("out"), digest=e.get("digest"))
        if t == "step":
            ins = [i["key"] for i in e.get("inputs", [])]
            S.inp[k] = ins
            if e.get("status") == "ok":
                S.ser[k] = e.get("ser") or "pickle"
                if e.get("group"):
                    S.grp.setdefault(e["group"], set()).add(k)
            for i in ins:
                c = S.cons.setdefault(i, [])
                if k not in c:
                    c.append(k)
            if e.get("status") == "ok" and k not in S.alias:  # W3: the same rule as derive._alias_roots
                for i in ins:
                    ie = S.idx.get(i) or {}
                    r = S.alias.get(i, i if ie.get("protected") else None)
                    if r is not None and ie.get("t") == "step" and ie.get("status") == "ok" and ie.get("out") == S.idx[k].get("out"):
                        S.alias[k] = r
                        S.aliases_of.setdefault(r, {})[k] = S.first[k]
                        break
        else:
            S.inp.setdefault(k, [])
        if new:
            if e.get("protected"):
                S.prot.append(k)
            pa = set()
            for i in S.inp[k]:
                pa |= S.panc.get(i, set())
                if i in S.idx and S.idx[i].get("protected"):
                    pa.add(i)
            S.panc[k] = pa
            for p in pa:
                S.pdesc.setdefault(p, []).append(k)
    if t == "decide":
        S.dec_cur[e["name"]] = e["key"]
    elif t == "count":
        S.cnt_cur[e["group"]] = e["key"]
    elif t in ("check", "claim"):
        S.seen[e["ident"]] = e.get("ok", "stated")
    elif t == "cell":
        S.shas.add(e["sha"])
        if e.get("lkey") and e.get("status") == "ok" and not e.get("cached"):
            S.look.setdefault(e["lkey"], e)
    elif t == "peek":
        S.peeks.setdefault(e["key"], []).append(e["seq"])
    elif t == "review":
        if _review_in_run(e, S.open_run, S.ended, S.live_run):
            S.notes.append("review of %s at event %d was written while run %d was running, not by wf review; it is ignored"
                           % (e.get("name"), e["seq"], S.open_run))
        else:
            S.rev.setdefault(e["key"], []).append(e)


def _read_ledger(path):
    """Complete events of the ledger, and the torn tail (bytes after the last complete line) with its offset."""
    with open(path, "rb") as f:
        data = f.read()
    cut = data.rfind(b"\n") + 1
    body, tail = data[:cut], data[cut:]
    lines = body.split(b"\n")[:-1]
    events = []
    for n, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            if n == len(lines) - 1:  # a last line that does not parse is torn too
                cut -= len(line) + 1
                tail = line + b"\n" + tail
                break
            raise WfError("ledger line %d does not parse; the ledger is damaged: %s"
                          % (n + 1, line[:120].decode("utf-8", "replace")))
    return events, cut, tail


def _mkdirs(path):
    """os.makedirs, or a WfError of one line when the folder cannot be made (.wf is a file, no permission)."""
    try:
        os.makedirs(path, exist_ok=True)
    except OSError as ex:
        raise WfError("wf: cannot make the folder %s: %s (is .wf a file?)" % (path, ex.strerror or ex))


def _open(root, repair=False):
    """Read the ledger into memory. A writer (holding the lock) passes repair=True: a torn last line, left by a
    killed run, is cut off and a repair event records it. Readers skip a torn tail and change nothing."""
    _ledger_close()
    S.__init__()
    S.root = root
    _mkdirs(os.path.join(root, "cache"))
    p = os.path.join(root, "ledger.jsonl")
    tail, cut = b"", 0
    if os.path.exists(p):
        try:
            S.events, cut, tail = _read_ledger(p)
        except WfError as ex:  # every command stops here with one line, not a traceback
            raise WfError("wf: %s (%s)" % (ex, p))
        except OSError as ex:
            raise WfError("wf: the ledger %s cannot be read: %s" % (p, ex.strerror or ex))
        S.ended = {e.get("run") for e in S.events if isinstance(e, dict) and e.get("t") == "run_end"}
        for e in S.events:
            _index(e)
    S.seq = max([e["seq"] for e in S.events if isinstance(e, dict) and isinstance(e.get("seq"), int)], default=0)
    S.run = max([e["run"] for e in S.events if isinstance(e, dict) and isinstance(e.get("run"), int)], default=0)
    if repair and tail:
        os.truncate(p, cut)
        return _log("repair", dropped_bytes=len(tail), dropped=tail.decode("utf-8", "replace")[:300])
    return None


def _log(t, **kw):
    """Append one event to the ledger. The ledger is never rewritten."""
    S.seq += 1
    e = {"seq": S.seq, "t": t, "run": S.run, "ts": round(time.time(), 3)}
    if S.cell is not None:
        e["cell"] = S.cell
    e.update({k: v for k, v in kw.items() if v is not None})
    line = json.dumps(e, allow_nan=False, default=str)
    if S.fh is None:
        S.fh = open(os.path.join(S.root, "ledger.jsonl"), "a", encoding="utf-8")
    S.fh.write(line + "\n")
    S.fh.flush()
    S.events.append(e)
    _index(e)
    return e


def _ledger_close():
    if S.fh is not None:
        S.fh.close()
        S.fh = None


# ---------------------------------------------------------------- the writer lock (contracts section 9)

class LockBusy(WfError):
    pass


def _lock_take(root, what):
    """Take the exclusive writer lock on .wf/lock, waiting up to WF_LOCK_TIMEOUT seconds (default 30).
    Returns a token for _lock_drop. Raises LockBusy, naming the holder, when the wait runs out."""
    _mkdirs(root)
    path = os.path.join(root, "lock")
    try:
        wait = float(os.environ.get("WF_LOCK_TIMEOUT", "30"))
    except ValueError:
        wait = 30.0
    me = "pid %d: wf %s (since %s)" % (os.getpid(), what, time.strftime("%H:%M:%S"))
    end = time.time() + wait
    try:
        import fcntl
    except ImportError:
        fcntl = None
    if fcntl is not None:
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() >= end:
                    os.close(fd)
                    raise LockBusy("wf: another wf process holds the lock on %s (%s); waited %gs (WF_LOCK_TIMEOUT)"
                                   % (path, _lock_holder(path), wait))
                time.sleep(0.05)
        os.ftruncate(fd, 0)
        os.write(fd, me.encode())
        return ("flock", fd, path)
    while True:  # no fcntl: an O_EXCL lock file holding the owner's pid
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            os.write(fd, me.encode())
            os.close(fd)
            return ("excl", None, path)
        except FileExistsError:
            h = _lock_holder(path)
            try:
                os.kill(int(h.split()[1].rstrip(":")), 0)
            except (OSError, ValueError, IndexError):  # the holder is gone: a stale lock file
                try:
                    os.remove(path)
                except OSError:
                    pass
                continue
            if time.time() >= end:
                raise LockBusy("wf: another wf process holds the lock on %s (%s); waited %gs (WF_LOCK_TIMEOUT)"
                               % (path, h, wait))
            time.sleep(0.05)


def _lock_holder(path):
    try:
        with open(path) as f:
            return f.read().strip() or "holder unknown"
    except OSError:
        return "holder unknown"


def _lock_drop(tok):
    kind, fd, path = tok
    if kind == "flock":
        import fcntl
        os.ftruncate(fd, 0)
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    else:
        try:
            os.remove(path)
        except OSError:
            pass
````
<!-- wf:end -->

### `wf/cells.py`

<!-- wf:file wf/cells.py -->
````python
"""Cells: split a `# %%` script, classify each cell (record, defs, look), and read the declared plan without running it."""
import ast, re

from .base import CONTROL_KW, VERBS, WfError, tty
from .core import _sha

# ---------------------------------------------------------------- cells and runs

def read_script(path):
    """The text of a script, or a WfError whose one line says why it is not a script wf can read (A3): a folder,
    bytes that are not UTF-8, a byte order mark, a NUL byte."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except IsADirectoryError:
        raise WfError("wf: %s is a folder, not a script" % tty(path))
    except OSError as ex:
        raise WfError("wf: the script cannot be read: %s" % tty(ex.strerror or ex))
    if data.startswith(b"\xef\xbb\xbf"):
        raise WfError("wf: the script starts with a byte order mark (U+FEFF); save it as UTF-8 without one")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as ex:
        raise WfError("wf: the script is not UTF-8 text (byte %d, line %d); save it as UTF-8"
                      % (ex.start, data[:ex.start].count(b"\n") + 1))
    if "\0" in text:
        raise WfError("wf: the script has a NUL byte on line %d" % (text[:text.index("\0")].count("\n") + 1))
    return text.replace("\r\n", "\n").replace("\r", "\n")  # as open() in text mode reads it (universal newlines)


def script_cells(text):
    """split_cells, with a script that does not parse as one WfError line instead of a SyntaxError."""
    try:
        return split_cells(text)
    except SyntaxError as ex:
        raise WfError("wf: the script does not parse: %s (line %s of a cell: %s)"
                      % (tty(ex.msg, 120), ex.lineno, tty((ex.text or "").strip(), 80)))
    except (ValueError, RecursionError, MemoryError) as ex:
        raise WfError("wf: the script does not parse: %s" % tty("%s: %s" % (type(ex).__name__, ex), 160))


def split_cells(text):
    out, title, cur = [], "", []

    def flush():
        src = "\n".join(cur).strip("\n")
        if src.strip():
            out.append({"title": title, "src": src})

    for line in text.splitlines():
        m = re.match(r"^#\s*%%(.*)$", line)
        if m:
            flush()
            title, cur = m.group(1).strip(), []
        else:
            cur.append(line)
    flush()
    for i, c in enumerate(out):
        c["i"], c["sha"] = i, _sha(c["src"])[:32]
    return analyze_cells(out)


def _walrus_out(node):
    """Targets of := inside a comprehension: Python binds them in the enclosing scope, so at module level (A3)."""
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, (ast.Lambda, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(ch, ast.NamedExpr) and isinstance(ch.target, ast.Name):
            yield ch.target.id
        yield from _walrus_out(ch)


def _stores(node):
    """Names a statement binds at module level (comprehension and lambda targets are local, so they do not count;
    a := target inside a comprehension does)."""
    if isinstance(node, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
        yield from _walrus_out(node)
        return
    if isinstance(node, (ast.Lambda, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        yield node.id
    for ch in ast.iter_child_nodes(node):
        yield from _stores(ch)


def _top_stmts(body):
    """Statements that run at module level: the cell's own, and those inside its loops, ifs, withs and trys."""
    for st in body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        yield st
        for field in ("body", "orelse", "finalbody", "handlers"):
            sub = getattr(st, field, None)
            if isinstance(sub, list):
                yield from _top_stmts(sub)


def _base_name(t):
    while isinstance(t, (ast.Attribute, ast.Subscript, ast.Starred)):
        t = t.value
    return t.id if isinstance(t, ast.Name) else None


def _cell_warnings(tree, binds, binders, bi=frozenset()):
    """What name analysis cannot see in a cell (gap 9). Cell dependencies stay over-inclusive; these are warnings.
    bi: the names that refer to the builtins module (import builtins, import builtins as b; A3)."""
    out = []
    bi = set(bi) | {"__builtins__"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            bi |= {a.asname or a.name for a in n.names if a.name == "builtins"}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names):
            out.append("from %s import * binds names that name analysis cannot see" % (n.module or "."))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("globals", "locals", "vars", "exec", "eval"):
            if n.func.id != "vars" or not n.args:
                out.append("%s() can read or bind names that name analysis cannot see" % n.func.id)
        elif isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Delete)):
            for tg in (n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target]):
                for t in (tg.elts if isinstance(tg, (ast.Tuple, ast.List)) else [tg]):
                    if isinstance(t, (ast.Attribute, ast.Subscript)) and isinstance(t.value, ast.Name) and t.value.id in bi:
                        what = t.attr if isinstance(t, ast.Attribute) else "an item"
                        out.append("changes builtins (%s), which every cell reads without name analysis seeing it" % what)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("setattr", "delattr") and n.args \
                and isinstance(n.args[0], ast.Name) and n.args[0].id in bi:
            a = n.args[1] if len(n.args) > 1 else None
            what = a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else "a name"
            out.append("changes builtins (%s) with %s(), which every cell reads without name analysis seeing it"
                       % (what, n.func.id))
    for st in _top_stmts(tree.body):
        if isinstance(st, ast.Assign):
            targets = st.targets
        elif isinstance(st, (ast.AugAssign, ast.AnnAssign)):
            targets = [st.target]
        elif isinstance(st, ast.Delete):
            targets = st.targets
        else:
            targets = []
        for tg in targets:
            for t in ([tg] if not isinstance(tg, (ast.Tuple, ast.List)) else tg.elts):
                if isinstance(t, (ast.Attribute, ast.Subscript)):
                    b = _base_name(t)
                    if b and b in binders and b not in binds:
                        how = "attribute" if isinstance(t, ast.Attribute) else "item"
                        out.append("changes %s (bound in cell %d) by %s assignment" % (b, binders[b], how))
        if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and isinstance(st.value.func, ast.Name) \
                and st.value.func.id in ("setattr", "delattr") and st.value.args:
            b = _base_name(st.value.args[0])
            if b and b in binders and b not in binds:
                out.append("changes %s (bound in cell %d) with %s()" % (b, binders[b], st.value.func.id))
    return list(dict.fromkeys(out))


def analyze_cells(cells):
    """Per cell: names it binds, names it reads, its kind, which earlier cells it depends on, and warnings."""
    binders, bi = {}, set()
    for c in cells:
        tree = ast.parse(c["src"])
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                bi |= {a.asname or a.name for a in n.names if a.name == "builtins"}
        binds, loads, verbs = set(), set(), False
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                binds.add(node.name)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                binds |= {(a.asname or a.name).split(".")[0] for a in node.names if a.name != "*"}
            else:
                binds |= set(_stores(node))
        for n in ast.walk(tree):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                loads.add(n.id)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in VERBS:
                verbs = True
        c["binds"], c["loads"] = sorted(binds), sorted(loads)
        c["kind"] = "record" if verbs else ("defs" if binds else "look")
        c["deps"] = sorted({binders[n] for n in loads if n in binders})
        w = _cell_warnings(tree, binds, binders, bi)
        if w:
            c["warnings"] = w
        for n in binds:
            binders[n] = c["i"]
    return cells


def call_targets(tree):
    """Where each verb call's result is stored, read from the call site (gap 10): (line, col) of the call ->
    (form, variable, detail). form: name (x = step()), key (x[k] = step(), {k: step() for ...}), seq (a list
    comprehension or x.append(step())), const (a literal list or dict of calls)."""
    out = {}

    def is_verb(n):
        return isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in VERBS

    def mark(call, form, var, detail=None):
        if is_verb(call):
            out[(call.lineno, call.col_offset)] = (form, var, detail)

    for st in _top_stmts(tree.body):
        if isinstance(st, (ast.Assign, ast.AnnAssign)) and st.value is not None:
            tgs = st.targets if isinstance(st, ast.Assign) else [st.target]
            if len(tgs) != 1:
                continue
            tg, v = tgs[0], st.value
            if isinstance(tg, ast.Name):
                if isinstance(v, ast.Call):
                    mark(v, "name", tg.id)
                elif isinstance(v, ast.ListComp):
                    mark(v.elt, "seq", tg.id)
                elif isinstance(v, ast.DictComp):
                    mark(v.value, "key", tg.id, v.key)
                elif isinstance(v, (ast.List, ast.Tuple)):
                    for i, x in enumerate(v.elts):
                        mark(x, "const", tg.id, i)
                elif isinstance(v, ast.Dict):
                    for k, x in zip(v.keys, v.values):
                        if isinstance(k, ast.Constant):
                            mark(x, "const", tg.id, k.value)
            elif isinstance(tg, ast.Subscript) and isinstance(tg.value, ast.Name) and isinstance(v, ast.Call):
                mark(v, "key", tg.value.id, tg.slice)
            elif isinstance(tg, ast.Tuple) and isinstance(v, ast.Tuple) and len(tg.elts) == len(v.elts):
                for t, x in zip(tg.elts, v.elts):
                    if isinstance(t, ast.Name):
                        mark(x, "name", t.id)
        elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call):
            c = st.value
            if isinstance(c.func, ast.Attribute) and c.func.attr == "append" and isinstance(c.func.value, ast.Name) and c.args:
                mark(c.args[0], "seq", c.func.value.id, "append")
    return out


# ---------------------------------------------------------------- static plan (no execution)

_PLAN_NO = object()


def _plan_eval(node, env):
    """Value of a small expression built from literals and loop variables, or _PLAN_NO."""
    try:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return env[node.id] if node.id in env else _PLAN_NO
        if isinstance(node, (ast.Tuple, ast.List)):
            vals = [_plan_eval(x, env) for x in node.elts]
            return _PLAN_NO if any(v is _PLAN_NO for v in vals) else (tuple(vals) if isinstance(node, ast.Tuple) else vals)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod, ast.Mult)):
            a, b = _plan_eval(node.left, env), _plan_eval(node.right, env)
            if a is _PLAN_NO or b is _PLAN_NO:
                return _PLAN_NO
            return a + b if isinstance(node.op, ast.Add) else a % b if isinstance(node.op, ast.Mod) else a * b
        if isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant):
                    parts.append(str(v.value))
                    continue
                x = _plan_eval(v.value, env)
                spec = _plan_eval(v.format_spec, env) if v.format_spec is not None else ""
                if x is _PLAN_NO or spec is _PLAN_NO:
                    return _PLAN_NO
                x = repr(x) if v.conversion == ord("r") else str(x) if v.conversion == ord("s") else x
                parts.append(format(x, spec))
            return "".join(parts)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("str", "int") and len(node.args) == 1:
            x = _plan_eval(node.args[0], env)
            return _PLAN_NO if x is _PLAN_NO else (str(x) if node.func.id == "str" else int(x))
    except Exception:
        return _PLAN_NO
    return _PLAN_NO


def _literal_items(node, consts):
    """The items of a literal iterable (a literal list, tuple, set or dict, range of literals, or a name bound to
    one), or None."""
    try:
        if isinstance(node, ast.Name):
            v = consts.get(node.id, _PLAN_NO)
            if v is _PLAN_NO:
                return None
            return list(v) if isinstance(v, (list, tuple, dict, set, frozenset, str)) else None
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            args = [ast.literal_eval(a) for a in node.args]
            if node.func.id == "range":
                return list(range(*args))
            if node.func.id == "enumerate" and len(node.args) == 1:
                inner = _literal_items(node.args[0], consts)
                return None if inner is None else list(enumerate(inner))
            return None
        v = ast.literal_eval(node)
        return list(v) if isinstance(v, (list, tuple, dict, set, frozenset)) else None
    except Exception:
        return None


def _plan_bind(target, item, env):
    if isinstance(target, ast.Name):
        env[target.id] = item
        return True
    if isinstance(target, (ast.Tuple, ast.List)) and isinstance(item, (tuple, list)) and len(item) == len(target.elts):
        return all(_plan_bind(t, x, env) for t, x in zip(target.elts, item))
    return False


def static_plan(cells):
    """Read the script without running it: which results it declares, their inputs and their exit conditions.
    A `for` loop over a literal iterable declares one node per item (gap 10); other loops and comprehensions
    declare one dynamic node."""
    docs, known, consts = {}, {}, {}
    nodes, checks, claims = [], [], []
    for c in cells:
        for n in ast.walk(ast.parse(c["src"])):
            if isinstance(n, ast.FunctionDef):
                docs[n.name] = (ast.get_docstring(n) or "").strip().split("\n")[0]

    def ids():
        return {n["id"] for n in nodes}

    def refs(node, env):
        out, have, queue = [], ids(), [node]

        def add(x):
            for y in (x if isinstance(x, list) else [x]):
                if y not in out:
                    out.append(y)

        while queue:  # breadth first, like ast.walk
            n = queue.pop(0)
            if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
                sub = _plan_eval(n.slice, env)
                if sub is not _PLAN_NO and "%s[%s]" % (n.value.id, sub) in have:
                    add("%s[%s]" % (n.value.id, sub))
                    queue.append(n.slice)
                    continue
            if isinstance(n, ast.Name) and n.id in known:
                add(known[n.id])
            queue.extend(ast.iter_child_nodes(n))
        return out

    def const(node, env, default=None):
        if node is None:
            return default
        v = _plan_eval(node, env)
        if v is not _PLAN_NO:
            return v
        if isinstance(node, ast.JoinedStr):
            return "".join(v.value if isinstance(v, ast.Constant) else "*" for v in node.values)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)) and isinstance(node.left, ast.Constant):
            return str(node.left.value) + "*"
        return default

    def calls(node, dyn=False):
        loop = isinstance(node, (ast.For, ast.While, ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in VERBS:
            yield node, dyn
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.Lambda)):
                continue
            yield from calls(ch, dyn or loop)

    def declare(target, nid, in_loop):
        if not target:
            return
        if in_loop and isinstance(known.get(target), list):
            known[target].append(nid)
        elif in_loop and nid.startswith(target + "["):
            known[target] = [nid]
        else:
            known[target] = nid

    def do_stmt(stmt, c, src, env, loop):
        if isinstance(stmt, ast.For):
            items = _literal_items(stmt.iter, consts)
            if items is not None and all(_plan_bind(stmt.target, it, {}) for it in items):
                for idx, item in enumerate(items):
                    env2 = dict(env)
                    _plan_bind(stmt.target, item, env2)
                    env2["__i__"] = idx
                    for s in stmt.body:
                        do_stmt(s, c, src, env2, True)
                for s in stmt.orelse:
                    do_stmt(s, c, src, env, loop)
                return
        if not loop and isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            try:
                consts[stmt.targets[0].id] = ast.literal_eval(stmt.value)
            except Exception:
                consts.pop(stmt.targets[0].id, None)
        target, direct, sub = None, False, None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            tg = stmt.targets[0]
            if isinstance(tg, ast.Name):
                target, direct = tg.id, isinstance(stmt.value, ast.Call)
            elif isinstance(tg, ast.Subscript) and isinstance(tg.value, ast.Name):
                target = tg.value.id
                if loop and isinstance(stmt.value, ast.Call):
                    s = _plan_eval(tg.slice, env)
                    if s is not _PLAN_NO:
                        sub, direct = s, True
        elif loop and isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            f = stmt.value.func
            if isinstance(f, ast.Attribute) and f.attr == "append" and isinstance(f.value, ast.Name) \
                    and stmt.value.args and isinstance(stmt.value.args[0], ast.Call):
                target, direct, sub = f.value.id, True, env.get("__i__")
        for call, dyn in calls(stmt):
            f, kw = call.func.id, {k.arg: k.value for k in call.keywords if k.arg}
            if f == "step" and call.args:
                a0 = call.args[0]
                fn = a0.id if isinstance(a0, ast.Name) else getattr(a0, "attr", "fn")
                label = str(const(kw.get("name"), env, fn) or fn)
                if target and direct and not dyn:
                    nid = "%s[%s]" % (target, sub) if sub is not None else (label if loop else target)
                else:
                    nid = "%s[*]" % target if target else label
                ins = []
                for a in list(call.args[1:]) + [v for k, v in kw.items() if k not in CONTROL_KW]:
                    ins += [r for r in refs(a, env) if r not in ins]
                nodes.append({"id": nid, "label": label, "kind": "step", "fn": fn, "doc": docs.get(fn, ""),
                              "inputs": ins, "cell": c["i"], "dynamic": bool(dyn or not direct),
                              "protect": bool(const(kw.get("protect"), env, False)), "group": const(kw.get("group"), env)})
                declare(target, nid, loop and not dyn)
            elif f == "decide" and call.args:
                label = str(const(call.args[0], env, "decision"))
                nid = "%s[%s]" % (target, sub) if (target and sub is not None) else (target if target and not loop else label)
                val = ast.get_source_segment(src, call.args[1]) if len(call.args) > 1 else ""
                nodes.append({"id": nid, "label": label, "kind": "decision", "inputs": [], "cell": c["i"],
                              "dynamic": False, "doc": (val or "")[:160]})
                declare(target, nid, loop)
            elif f == "trials" and call.args:
                nid = target or "trials"
                nodes.append({"id": nid, "label": "trials:%s" % const(call.args[0], env, "?"), "kind": "count",
                              "inputs": [], "cell": c["i"], "dynamic": False, "doc": ""})
                declare(target, nid, False)
            elif f == "ref" and call.args:
                label = str(const(kw.get("name"), env, None) or const(call.args[0], env, "ref"))
                nid = target or label
                nodes.append({"id": nid, "label": label, "kind": "ref", "inputs": [], "cell": c["i"],
                              "dynamic": bool(dyn), "doc": str(const(call.args[0], env, ""))[:160]})
                declare(target, nid, False)
            elif f.startswith("check") and len(call.args) > 1:
                pred = call.args[2] if f == "check" and len(call.args) > 2 else None
                checks.append({"name": const(call.args[0], env, "check"), "on": refs(call.args[1], env), "cell": c["i"],
                               "helper": f, "blocking": bool(const(kw.get("blocking"), env, False)),
                               "src": (ast.get_source_segment(src, pred if pred is not None else call) or f)[:240]})
            elif f == "claim" and len(call.args) > 1:
                ev = []
                for v in kw.values():
                    ev += [r for r in refs(v, env) if r not in ev]
                claims.append({"name": const(call.args[0], env, "claim"), "template": const(call.args[1], env, ""),
                               "refs": ev, "cell": c["i"]})

    for c in cells:
        src = c["src"]
        for stmt in ast.parse(src).body:
            do_stmt(stmt, c, src, {}, False)
    return {"nodes": nodes, "checks": checks, "claims": claims}
````
<!-- wf:end -->

### `wf/derive.py`

<!-- wf:file wf/derive.py -->
````python
"""Derived state: a pure function of the ledger events plus the current script's cells (I1).

derive() is the executable reference for section 4.6 of the plan and for contracts/README.md
(membership, lineage, the order rule, decisions, checks, claims, counts). It reads the events once;
membership (_Membership, _slot) is defined in ledger.py, where the kernel also keeps it incrementally.
"""
import json

from .ledger import NO_RESULT, _Membership, _review_in_run, _sane, _slot


def _summ(dg, n=5):
    """One-line summary of a digest, for the agent-facing run report."""
    t = dg.get("type")
    if t == "table":
        return "table %s x %d, %d nulls" % (format(dg["rows"], ","), dg["cols"], dg["nulls"])
    if t == "record":
        bits = []
        for k, v in list(dg["value"].items())[:n]:
            bits.append("%s=%s" % (k, ("%.4g" % v) if isinstance(v, float) else json.dumps(v)[:28]))
        return ", ".join(bits) + (" ..." if len(dg["value"]) > n else "")
    if t in ("scalar", "list"):
        return json.dumps(dg.get("value"))[:80]
    if t == "ref":
        return "ref %s, fingerprint %s" % (dg.get("location"), str(dg.get("fingerprint"))[:40])
    if t == "array":
        return "array %s %s" % ("x".join(str(x) for x in dg.get("shape") or []) or "scalar", dg.get("dtype"))
    if "repr" in dg or len(dg) == 1:
        return str(dg.get("repr", t or "?"))[:80]
    bits = []  # a registered digester: its type, then its fields
    for k, v in [kv for kv in dg.items() if kv[0] != "type"][:n]:
        bits.append("%s=%s" % (k, ("%.4g" % v) if isinstance(v, float) else json.dumps(v)[:28]))
    return ("%s " % t + ", ".join(bits) + (" ..." if len(dg) - 1 > n else ""))[:160]


# ---------------------------------------------------------------- derived state (pure function of the ledger)

def _anc_closure(roots, inputs_of, memo):
    """Ancestors over inputs, post-order and iterative (deep chains never hit the recursion limit). Fills memo."""
    for k0 in roots:
        if k0 in memo:
            continue
        stack, path = [(k0, False)], set()
        while stack:
            k, done = stack.pop()
            if done:
                s = set()
                for i in inputs_of(k):
                    s.add(i)
                    s |= memo.get(i, set())
                memo[k] = s
                path.discard(k)
                continue
            if k in memo or k in path:  # keys hash their inputs, so a cycle cannot happen; guard anyway
                continue
            path.add(k)
            stack.append((k, True))
            stack.extend((i, False) for i in inputs_of(k) if i not in memo and i not in path)
    return memo


def _anc_all(nodes):
    """Ancestors of every node over step inputs."""
    return _anc_closure(nodes, lambda k: [i["key"] for i in nodes[k].get("inputs", []) if i["key"] in nodes], {})


def _step_slots(events):
    """Step slots over the ledger (V): (name, occ) -> {key: position of its first fill}, and key -> {slot: position}."""
    slots, kslots = {}, {}
    for e in events:
        if e["t"] == "step":
            so = (e["name"], e.get("occ", 0))
            slots.setdefault(so, {}).setdefault(e["key"], e["seq"])
            kslots.setdefault(e["key"], {}).setdefault(so, e["seq"])
    return slots, kslots


def _family(p, slots, kslots, s=None, aliases=None):
    """Every key that filled a slot the protected step p filled, dead keys included, before position s when given (V):
    a holdout's uses are counted over its slot, so an edit upstream of it does not give it a fresh budget. With
    `aliases` (protected key -> {alias key: position}, from _alias_roots), also every alias of those keys (W3)."""
    fam = {p}
    for so, at in kslots.get(p, {}).items():
        if s is None or at < s:
            fam.update(q for q, at2 in slots.get(so, {}).items() if s is None or at2 < s)
    if aliases:
        fam.update(a for q in list(fam) for a, at in aliases.get(q, {}).items() if s is None or at < s)
    return fam


def _alias_roots(keys, inputs_of, out_of, protected):
    """W3 (O1): alias key -> the protected key it copies. A step that takes a protected result (or an alias of one) as
    an input and whose own result has that input's content hash (`out`: a copy, an identity, a no-op transform) is an
    alias of it, transitively. An alias is protected with the same budget and is not itself a use: its consumers and
    peeks count against the protected key. A step that changes the data at all is a consumer, not an alias.
    `keys` in ledger order (inputs come first); out_of(k) is None for anything but a step that ended ok. The kernel
    applies the same rule as it indexes the ledger (ledger._index)."""
    root = {}
    for k in keys:
        o = out_of(k)
        if o is None:
            continue
        for i in inputs_of(k):
            r = root.get(i, i if protected(i) else None)
            if r is not None and out_of(i) == o:
                root[k] = r
                break
    return root


def _aliases_of(root, first):
    """protected key -> {alias key: position of its first event}, the form _family takes."""
    out = {}
    for a, r in root.items():
        out.setdefault(r, {})[a] = first(a)
    return out


def _bigs(o):
    """A value with every integer beyond +-2^53 written as a string (gap 18): JavaScript would show it rounded."""
    if isinstance(o, bool):
        return o
    if isinstance(o, int):
        return o if -2 ** 53 <= o <= 2 ** 53 else str(o)
    if isinstance(o, dict):
        return {k: _bigs(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_bigs(v) for v in o]
    return o


def _sane_events(events):
    """(the events derive reads, what is wrong with the ledger, what of that submit and --strict refuse).

    Wrong: lines skipped or normalised (_sane), reviews written by a running script. Refused (contracts/README.md
    section 15): a line skipped because it is not an event or has a field of the wrong type; a seq that does not
    strictly increase, or skips a number; an event that names a run with no run_start, or comes after its run's
    run_end (review and repair events are written between runs and are exempt); a run that ends ok with fewer cell
    events than its run_start declares; a run_end whose blocked list is not what the run's own check events give."""
    evs, notes, refuse, prev, open_run = [], [], [], None, None
    ended = {e.get("run") for e in events if isinstance(e, dict) and e.get("t") == "run_end"}
    starts, ends, n_cell, last_chk = {}, {}, {}, {}

    def bad(msg):
        notes.append(msg)
        refuse.append(msg)

    for raw in events:
        e, note = _sane(raw)
        if e is None:
            bad(note)
            s = raw.get("seq") if isinstance(raw, dict) else None
            if type(s) is int:  # a skipped line still holds its place: the next seq is not "missing"
                prev = s if prev is None else max(prev, s)
            continue
        if note:
            notes.append(note)
        s, t, r = e["seq"], e["t"], e["run"]
        if prev is not None and s <= prev:
            bad("seq %d follows seq %d: the ledger was edited or written out of order" % (s, prev))
        elif (prev is None and s != 1) or (prev is not None and s > prev + 1):
            bad("seq %d follows %s: %d event%s missing, so lines were cut from the ledger"
                % (s, "the start" if prev is None else "seq %d" % prev, s - (prev or 0) - 1,
                   " is" if s - (prev or 0) - 1 == 1 else "s are"))
        prev = s if prev is None else max(prev, s)
        if t == "run_start":
            if r in starts:
                bad("event %d starts run %d again (it started at event %d)" % (s, r, starts[r]["seq"]))
            starts.setdefault(r, e)
            open_run = r
        elif t not in ("review", "repair"):
            if r not in starts:
                bad("event %d (%s) names run %d, which has no run_start" % (s, t, r))
            elif r in ends:
                bad("event %d (%s) of run %d comes after that run's run_end (event %d)" % (s, t, r, ends[r]["seq"]))
            elif t == "run_end":
                ends[r] = e
            elif t == "cell":
                n_cell[r] = n_cell.get(r, 0) + 1
            elif t == "check":
                last_chk.setdefault(r, {})[e["name"]] = e
        if t == "run_end":
            open_run = None
        elif t == "review" and _review_in_run(e, open_run, ended):
            notes.append("review of %s at event %d was written while run %d was running, not by wf review; it is ignored"
                         % (e.get("name"), s, open_run))
            continue
        evs.append(e)
    for r, end in ends.items():
        want = starts[r].get("n_cells")
        if end["status"] == "ok" and isinstance(want, int) and n_cell.get(r, 0) < want:
            bad("run %d ended ok with %d cell events, but its run_start declares %d cells" % (r, n_cell.get(r, 0), want))
        got = sorted(n for n, c in last_chk.get(r, {}).items() if c["blocking"] and not c["ok"])
        if sorted(end.get("blocked") or []) != got:
            bad("run %d's run_end lists the failing blocking checks [%s], but its check events give [%s]"
                % (r, ", ".join(end.get("blocked") or []), ", ".join(got)))
    return evs, notes, refuse


def derive(events, cells=None):
    events, integrity, _refuse = _sane_events(events)
    runs, nodes, order = [], {}, []
    touched, last_cell, occ_last, var_last, cur = {}, {}, {}, {}, None
    decide_ev, check_ev, claim_ev, review_ev, peeks, look_out, light = [], [], [], [], {}, {}, []
    last_start = None
    mem = _Membership()
    for pos, e in enumerate(events):
        t = e["t"]
        sl = _slot(e)
        if sl is not None:
            mem.fill(sl, e["key"] if sl[0] not in ("check", "claim") else "%s:%s" % sl, e["seq"])
        elif t == "run_start":
            mem.run_start()
        elif t == "run_end":
            mem.run_end(e.get("status") == "ok", e["seq"])
        if t == "run_start":
            cur = {"run": e["run"], "start": e["seq"], "ts": e["ts"], "cold": bool(e.get("cold")), "status": "running",
                   "n_exec": 0, "n_cached": 0, "n_verified": 0, "overrides": _bigs(e.get("overrides")), "end": e["seq"]}
            runs.append(cur)
            last_start = pos
        elif t == "run_end" and cur:
            cur.update(end=e["seq"], status=e["status"], blocked=e.get("blocked") or [],
                       title=e.get("title"), note=e.get("note"))
        elif cur:
            cur["end"] = max(cur["end"], e["seq"]) if e["run"] == cur["run"] else cur["end"]
        if t in ("step", "decide", "count", "verify", "ref"):
            k = e["key"]
            touched.setdefault(k, []).append([e["run"], e["seq"]])
            if "cell" in e:
                last_cell[k] = (e["run"], e["cell"])
            if "occ" in e:
                occ_last[k] = e["occ"]
            if e.get("var"):
                var_last[k] = e["var"]
            if t == "step" and cur:
                cur["n_cached" if e.get("cached") else "n_exec"] += 1
            if t == "verify":
                if cur:
                    cur["n_verified"] += 1
                if k in nodes:
                    nodes[k].setdefault("verified", []).append({"run": e["run"], "seq": e["seq"], "ok": e["ok"], "exact": e.get("exact")})
            elif not e.get("cached"):
                n = nodes.get(k)
                if n is None or (n.get("status") == "error" and e.get("status") == "ok"):
                    new = n is None  # a key that failed first and succeeded later keeps where it first appeared
                    n = {"key": k, "name": e["name"], "first_seq": e["seq"] if new else n["first_seq"],
                         "first_run": e["run"] if new else n["first_run"], "n_exec": 0,
                         "digest": e.get("digest"), "out": e.get("out"), "inputs": e.get("inputs", [])}
                    if t == "step":
                        n.update(kind="step", fn=e.get("fn"), src=e.get("src"), params=e.get("params") or {},
                                 seed=e.get("seed"), status=e.get("status"), error=e.get("error"),
                                 dur_ms=e.get("dur_ms"), stdout=e.get("stdout"), group=e.get("group"),
                                 protected=e.get("protected"), fp=e.get("fp") or {})
                    elif t == "decide":
                        n.update(kind="decision", value=_bigs(e.get("value")), why=e.get("why"), status="ok",
                                 evidence=e.get("evidence") or [], revises=e.get("revises"), overridden=bool(e.get("overridden")))
                    elif t == "ref":
                        n.update(kind="ref", status="ok", location=e.get("location", ""), fingerprint=e.get("fingerprint", ""))
                    else:
                        n.update(kind="count", value=e.get("value"), group=e.get("group"), status="ok", keys=e.get("keys") or [])
                    nodes[k] = n
                    if new:
                        order.append(k)
                if t == "step" and e.get("status") == "ok":  # V: digest and out of the latest ok event (after gc)
                    nodes[k].update(ser=e.get("ser") or "pickle", digest=e.get("digest"), out=e.get("out"))
                if t == "step" and e.get("warnings"):
                    nodes[k]["warnings"] = e["warnings"]
                nodes[k]["n_exec"] += 1
        if t == "decide":
            decide_ev.append(e)
        elif t == "check":
            check_ev.append(e)
        elif t == "claim":
            claim_ev.append(e)
        elif t == "review":
            review_ev.append(e)
        elif t == "peek":
            peeks.setdefault(e["key"], []).append(e["seq"])
        elif t == "cell" and e.get("lkey") and not e.get("cached"):
            look_out[e["lkey"]] = e
        le = {k: e[k] for k in ("seq", "t", "run", "ts", "cell", "key", "name", "cached", "status", "ok", "kind",
                                "verdict", "i", "title", "blocking") if k in e}
        if t == "check":
            le["on0"] = e["on"][0]
        le["msg"] = _msg(e)
        light.append(le)
    last = runs[-1] if runs else None
    anc = _anc_all(nodes)

    for k, n in nodes.items():
        n["touch"] = touched.get(k, [])
        n["current"] = mem.current(k)
        n["superseded_by"] = None if n["current"] else mem.sup.get(k)
        n["alive"] = mem.alive.get(k, [])
        n["cell"] = last_cell[k][1] if k in last_cell and n["current"] else None
        n["occ"] = occ_last.get(k, 0)
        n["anc"] = sorted(anc[k], key=lambda x: nodes[x]["first_seq"])
        if k in var_last:
            n["var"] = var_last[k]

    # order family: confirmatory vs exploratory. A protected step's uses and its first use are counted over every key
    # that ever filled its slot (V), so the consumers and peeks of its dead versions count too, and over its aliases
    # (W3), so a copy of it is not a fresh budget
    alias = _alias_roots(order, lambda k: [i["key"] for i in nodes[k]["inputs"] if i["key"] in nodes],
                         lambda k: nodes[k]["out"] if nodes[k]["kind"] == "step" and nodes[k].get("status") == "ok" else None,
                         lambda k: bool(nodes[k].get("protected")))
    prot = [k for k, n in nodes.items() if n.get("protected") and k not in alias]
    slots, kslots = _step_slots(events)
    als = _aliases_of(alias, lambda k: nodes[k]["first_seq"])
    fam = {p: _family(p, slots, kslots, aliases=als) for p in prot}
    for a, r in alias.items():  # an alias is protected with the budget of the data it copies
        nodes[a]["protected"] = {"budget": nodes[r]["protected"]["budget"], "alias_of": r}
    pk = {p: sorted(x for q in fam[p] for x in peeks.get(q, [])) for p in prot}
    cons = {p: sorted([k for k in nodes if k not in fam[p] and any(i["key"] in fam[p] for i in nodes[k]["inputs"])],
                      key=lambda k: nodes[k]["first_seq"]) for p in prot}
    touch = {p: min([nodes[k]["first_seq"] for k in cons[p]] + pk[p] + [10 ** 12]) for p in prot}
    cons_set = {p: set(cons[p]) for p in prot}
    within = {p: set(cons[p][:max(0, nodes[p]["protected"]["budget"] - len(pk[p]))]) for p in prot}
    for k, n in nodes.items():
        if n["kind"] != "step":
            continue
        ps = [p for p in prot if p in anc[k]]
        if not ps:
            n["tag"], n["tag_why"] = "exploratory", "no protected data in its lineage, so it was found by looking"
            continue
        why = None
        for p in ps:
            for m in sorted(anc[k] | {k}, key=lambda x: nodes[x]["first_seq"]):
                if m == p or why:
                    continue
                if p in anc[m]:
                    if not (({m} | anc[m]) & cons_set[p]) <= within[p]:
                        why = "%s was used beyond its budget of %d" % (nodes[p]["name"], nodes[p]["protected"]["budget"])
                elif nodes[m]["first_seq"] > touch[p]:
                    why = "%s was fixed after %s had already been used" % (nodes[m]["name"], nodes[p]["name"])
        n["tag"] = "exploratory" if why else "confirmatory"
        n["tag_why"] = why or "every input and choice was fixed before %s was first used" % ", ".join(nodes[p]["name"] for p in ps)

    # decisions
    decisions, dmap = [], {}
    for e in decide_ev:
        d = dmap.get(e["name"])
        if d is None:
            d = dmap[e["name"]] = {"name": e["name"], "history": [], "current": None, "live": False}
            decisions.append(d)
        if not e.get("cached"):
            item = {"key": e["key"], "value": _bigs(e.get("value")), "why": e.get("why"), "evidence": e.get("evidence") or [],
                    "seq": e["seq"], "run": e["run"], "revises": e.get("revises"), "overridden": bool(e.get("overridden"))}
            if item["revises"]:
                item["after_results"] = sorted(
                    [nodes[k]["name"] for k in nodes if nodes[k]["kind"] == "step" and item["revises"] in anc[k]
                     and nodes[k]["first_seq"] < e["seq"]])
            d["history"].append(item)
        d["current"] = e["key"]
        d["live"] = mem.current(e["key"]) and mem.slot_of.get(("decision", e["name"])) == e["key"]

    # checks, claims, reviews
    checks, cmap = [], {}
    for e in check_ev:
        c = cmap.get(e["name"])
        if c is None:
            c = cmap[e["name"]] = {"name": e["name"], "history": []}
            checks.append(c)
        if not e.get("cached"):
            c["history"].append({"run": e["run"], "seq": e["seq"], "ok": e["ok"], "detail": e.get("detail"), "on": e["on"]})
        c.update(kind=e["kind"], blocking=e["blocking"], on=e["on"], ok=e["ok"], detail=e.get("detail"), src=e.get("src"),
                 note=e.get("note"), seq=e["seq"], run=e["run"], live=mem.current("check:" + e["name"]), cell=e.get("cell"))
    claims, kmap = [], {}
    for e in claim_ev:
        c = kmap.get(e["name"])
        if c is None:
            c = kmap[e["name"]] = {"name": e["name"], "versions": 0}
            claims.append(c)
        if not e.get("cached"):
            c["versions"] += 1
            c["first_seq"] = c.get("first_seq", e["seq"])
        pn = nodes.get(e.get("primary"), {})
        cited = set(e["evidence"]) | {p["key"] for p in e["parts"] if "key" in p} | ({e["primary"]} if e.get("primary") else set())
        if not cited <= set(nodes):  # a citation of a key no recorded result has (a forged handle): drop it, say so
            integrity.append("claim %s at event %d cites %s, which no recorded result has; the citation is dropped"
                             % (e["name"], e["seq"], ", ".join(sorted(str(k) for k in cited - set(nodes)))))
            e = dict(e, evidence=[k for k in e["evidence"] if k in nodes],
                     parts=[{k: v for k, v in p.items() if k != "key"} if "key" in p and p["key"] not in nodes else p
                            for p in e["parts"]], primary=e.get("primary") if e.get("primary") in nodes else None)
        c.update(template=e["template"], text=e["text"], parts=e["parts"], primary=e.get("primary"), kind=e.get("kind", "finding"),
                 evidence=e["evidence"], seq=e["seq"], run=e["run"], live=mem.current("claim:" + e["name"]), cell=e.get("cell"), alive=mem.alive.get("claim:" + e["name"], []),
                 tag=pn.get("tag", "exploratory"), tag_why=pn.get("tag_why", ""))
    reviews = [{"key": e["key"], "name": e.get("name"), "verdict": e["verdict"], "by": e.get("by"), "note": e.get("note"),
                "seq": e["seq"], "valid": nodes.get(e["key"], {}).get("current", False)} for e in review_ev]
    chk_on, rev_on = {}, {}
    for c in checks:
        if c.get("live") and c["on"][0] != NO_RESULT:
            chk_on.setdefault(c["on"][0], []).append(c["name"])
    for r in reviews:
        rev_on.setdefault(r["key"], []).append(r)
    for n in nodes.values():
        n["checks"] = chk_on.get(n["key"], [])
        n["reviews"] = rev_on.get(n["key"], [])

    groups = {}
    for k, n in nodes.items():
        if n["kind"] == "step" and n.get("group") and n.get("status") == "ok":
            g = groups.setdefault(n["group"], {"group": n["group"], "k": 0, "current": 0, "keys": []})
            g["k"] += 1
            g["current"] += 1 if n["current"] else 0
            g["keys"].append(k)
    budgets = [{"key": p, "name": nodes[p]["name"], "budget": nodes[p]["protected"]["budget"], "peeks": len(pk[p]),
                "consumers": cons[p], "used": len(cons[p]) + len(pk[p])} for p in prot if nodes[p]["current"]]

    # the script as it stands, merged with what the latest run did in each cell
    cell_out = []
    if cells is not None:
        ev_by_cell, touches, seen = {}, {}, {}
        for x in (events[last_start:] if last_start is not None else []):
            if x["run"] != last["run"]:
                continue
            if x["t"] == "cell":
                ev_by_cell[x["i"]] = x
            if "cell" in x:
                if x["t"] in ("step", "verify"):
                    touches.setdefault(x["cell"], []).append({"name": x["name"], "occ": x.get("occ", 0), "key": x["key"]})
                if x.get("key") in nodes:
                    s = seen.setdefault(x["cell"], [])
                    if x["key"] not in s:
                        s.append(x["key"])
        for c in cells:
            e = ev_by_cell.get(c["i"], {})
            src_e = look_out.get(e.get("lkey"), e) if e.get("cached") else e
            item = {"i": c["i"], "title": c["title"], "kind": c["kind"], "src": c["src"], "deps": c["deps"],
                    "status": e.get("status", "not run"), "cached": bool(e.get("cached")), "error": e.get("error"),
                    "stdout": src_e.get("stdout"), "dur_ms": src_e.get("dur_ms"),
                    "steps": touches.get(c["i"], []), "nodes": seen.get(c["i"], [])}
            if c.get("warnings"):
                item["warnings"] = c["warnings"]
            for var, hk in (e.get("binds") or {}).items():
                for sub, key in ([(None, hk)] if isinstance(hk, str) else list(hk.items())):
                    if key in nodes and key not in var_last:
                        nodes[key]["var"] = var if sub is None else "%s[%s]" % (var, sub)
            cell_out.append(item)

    summ = {
        "results": sum(1 for n in nodes.values() if n["kind"] == "step" and n["current"]),
        "dead_ends": sum(1 for n in nodes.values() if n["kind"] == "step" and not n["current"]),
        "failed": sum(1 for n in nodes.values() if n["kind"] == "step" and n["current"] and n.get("status") == "error"),
        "checks_pass": sum(1 for c in checks if c.get("live") and c["ok"]),
        "checks_block": sum(1 for c in checks if c.get("live") and not c["ok"] and c["blocking"]),
        "checks_flag": sum(1 for c in checks if c.get("live") and not c["ok"] and not c["blocking"]),
        "decisions": sum(1 for d in decisions if d["live"]),
        "revised": sum(1 for d in decisions if d["live"] and len(d["history"]) > 1),
        "claims_conf": sum(1 for c in claims if c.get("live") and c["tag"] == "confirmatory"),
        "claims_expl": sum(1 for c in claims if c.get("live") and c["tag"] != "confirmatory"),
    }
    frozen = {"trials": {n["group"]: n["value"] for n in nodes.values() if n["kind"] == "count" and n["current"]},
              "checks": {c["name"]: {"ok": c["ok"], "detail": c.get("detail")} for c in checks
                         if c.get("live") and c["kind"] in ("count", "lineage", "order", "review")}}
    if last and last.get("overrides"):  # the recorded run's overrides: a notebook's baseline (contracts section 10)
        frozen["overrides"] = last["overrides"]
    return {"runs": runs, "nodes": nodes, "order": order, "decisions": decisions, "checks": checks, "claims": claims,
            "reviews": reviews, "counts": {"groups": list(groups.values()), "budgets": budgets}, "cells": cell_out,
            "events": light, "summary": summ, "frozen": frozen, "integrity": integrity}


# ---------------------------------------------------------------- ledger trust (I2): recompute the gate checks

_GATES = ("check_budget", "check_reviewed", "check_confirmatory", "check_lineage")


def _order_at(nodes, peeks, key, s, memo, slots):
    """The order rule (plan 4.6) for node `key` over what the ledger held before position s: what the kernel saw
    when a check_confirmatory recorded at s was evaluated. `slots`: _step_slots of the ledger (V) and the aliases
    (W3)."""
    n = nodes.get(key)
    if n is None or n.get("kind") != "step":
        return "exploratory", "it is not a recorded step"
    A = lambda k: memo.setdefault(k, set(nodes[k]["anc"]) if k in nodes else set())
    first = lambda k: nodes[k]["first_seq"]
    anc = A(key)
    ps = [p for p in anc if p in nodes and nodes[p].get("protected") and not nodes[p]["protected"].get("alias_of")]
    if not ps:
        return "exploratory", "no protected data in its lineage, so it was found by looking"
    for p in ps:
        fam = _family(p, slots[0], slots[1], s, slots[2])
        b, pk = nodes[p]["protected"].get("budget", 1), [x for q in fam for x in peeks.get(q, []) if x < s]
        cons = sorted([k for k in nodes if nodes[k]["first_seq"] < s and k not in fam
                       and any(i["key"] in fam for i in nodes[k].get("inputs", []))], key=first)
        cons_set, within = set(cons), set(cons[:max(0, b - len(pk))])
        touch = min([first(k) for k in cons] + pk + [10 ** 12])
        for m in sorted((anc | {key}) & set(nodes), key=first):
            if m == p:
                continue
            if p in A(m):
                if not (({m} | A(m)) & cons_set) <= within:
                    return "exploratory", "%s was used beyond its budget of %d" % (nodes[p]["name"], b)
            elif first(m) > touch:
                return "exploratory", "%s was fixed after %s had already been used" % (nodes[m]["name"], nodes[p]["name"])
    return "confirmatory", "every input and choice was fixed before %s was first used" % ", ".join(nodes[p]["name"] for p in ps)


def _gate_at(st, helper, key, args, s, peeks, memo, slots):
    """(ok, detail) of a gate check on `key`, recomputed from the derived state before position s, or (None, why)."""
    nodes = st["nodes"]
    n = nodes.get(key)
    if n is None:
        return False, "it names no recorded result"
    if helper == "check_reviewed":
        rv = [r for r in st["reviews"] if r["key"] == key and r["seq"] < s]
        ok = bool(rv) and rv[-1]["verdict"] == "ok"
        return ok, ("approved by %s" % rv[-1].get("by")) if ok else ("rejected" if rv else "no review recorded for this version")
    if helper == "check_budget":  # an alias (W3) counts against the protected data it copies
        p = (n.get("protected") or {}).get("alias_of") or key
        b, fam = (n.get("protected") or {}).get("budget", 1), _family(p, slots[0], slots[1], s, slots[2])
        cons = [k for k, m in nodes.items() if m["first_seq"] < s and k not in fam
                and any(i["key"] in fam for i in m.get("inputs", []))]
        q = len([x for f in fam for x in peeks.get(f, []) if x < s])
        return len(cons) + q <= b, "%d of %d uses%s" % (len(cons) + q, b, ", %d peeks" % q if q else "")
    if helper == "check_confirmatory":
        tag, why = _order_at(nodes, peeks, key, s, memo, slots)
        return tag == "confirmatory", why
    if not isinstance(args, dict):
        return None, "the ledger does not record what it was checked against"
    anc = memo.setdefault(key, set(n["anc"]))
    bad = [nodes[k]["name"] if k in nodes else k for k in args.get("must_not") or [] if k in anc]
    miss = [nodes[k]["name"] if k in nodes else k for k in args.get("must") or [] if k not in anc]
    miss += [f for f in args.get("must_fn") or [] if not any(nodes[k].get("fn") == f or nodes[k]["name"] == f
                                                            for k in anc if k in nodes)]
    return not bad and not miss, "; ".join((["descends from " + ", ".join(bad)] if bad else []) +
                                           (["missing upstream: " + ", ".join(miss)] if miss else [])) or "lineage as required"


def recheck(st, events):
    """Why `wf submit` and `--strict` must refuse a ledger beyond a failing blocking check (I2): a seq that does not
    strictly increase, and a live gate check (check_budget, check_reviewed, check_confirmatory, check_lineage) whose
    recorded outcome is not what the derived state gives at the check's own position. Which helper made a check is
    read from the script (its plan) when it says, otherwise from the check event. An empty list: nothing to refuse.
    Before them, what _sane_events finds that the runner would never have written (contracts section 15)."""
    evs, _, out = _sane_events(events)
    out = list(out)
    slots = _step_slots(evs) + (_aliases_of({k: n["protected"]["alias_of"] for k, n in st["nodes"].items()
                                             if (n.get("protected") or {}).get("alias_of")},
                                            lambda k: st["nodes"][k]["first_seq"]),)
    plan = {}
    for c in (st.get("plan") or {}).get("checks", []):
        plan.setdefault(str(c.get("name")), c.get("helper"))
    by_seq = {}
    for e in events:
        if isinstance(e, dict) and e.get("t") == "check":
            by_seq[e.get("seq")] = e
    peeks = {}
    for e in st["events"]:
        if e["t"] == "peek":
            peeks.setdefault(e.get("key"), []).append(e["seq"])
    memo = {}
    for c in st["checks"]:
        if not c.get("live"):
            continue
        ev = by_seq.get(c["seq"]) or {}
        args = ev.get("args") if isinstance(ev.get("args"), dict) else None
        rec = args.get("helper") if args else None
        helper = plan.get(c["name"]) or plan.get(c["name"].rsplit("#", 1)[0])
        if helper not in _GATES:
            helper = rec
        if helper not in _GATES:
            continue
        if rec != helper:
            out.append("check %s: the script makes it with %s, but the ledger records %s; rerun the script"
                       % (c["name"], helper, "it from %s" % rec if rec else "no helper for it"))
            continue
        ok, why = _gate_at(st, helper, c["on"][0], args, c["seq"], peeks, memo, slots)
        if ok is None:
            out.append("check %s cannot be recomputed: %s" % (c["name"], why))
        elif ok != c["ok"]:
            out.append("check %s: the ledger records %s, but recomputed from the ledger it %s (%s)"
                       % (c["name"], "a pass" if c["ok"] else "a failure", "passes" if ok else "fails", why))
    return out


def _msg(e):
    t, n = e["t"], e.get("name", "")
    if t == "run_start":
        return "run %d started%s" % (e["run"], " (cold verification)" if e.get("cold") else "")
    if t == "run_end":
        return "run %d finished: %s" % (e["run"], e["status"]) + (
            "; blocking: " + ", ".join(e["blocked"]) if e.get("blocked") else "")
    if t == "cell":
        return "cell %d %s: %s%s" % (e["i"], e.get("title") or e.get("kind"), e["status"], " (reused)" if e.get("cached") else "")
    if t == "step":
        if e.get("cached"):
            return "%s reused from cache" % n
        return "%s %s" % (n, "FAILED: " + e.get("error", "") if e.get("status") == "error" else
                          "computed in %.2fs: %s" % (e.get("dur_ms", 0) / 1000, _summ(e["digest"], 3)))
    if t == "verify":
        return "%s recomputed: %s" % (n, e.get("verdict") or (  # older ledgers have no verdict
            "identical" if e.get("exact") else "equal within tolerance" if e["ok"] else "DIFFERS"))
    if t == "decide":
        if e.get("cached"):
            return "decision %s unchanged" % n
        return "decision %s %s %s" % (n, "revised to" if e.get("revises") else "set to", json.dumps(e.get("value"))[:60])
    if t == "count":
        return "%s counted%s" % (n, "" if e.get("cached") else ": k = %s" % (e.get("value") or {}).get("k"))
    if t == "ref":
        return "ref %s %s" % (n, "unchanged" if e.get("cached") else "at %s, fingerprint %s" % (e.get("location"), str(e.get("fingerprint"))[:40]))
    if t == "check":
        return "check %s %s%s" % (n, "passed" if e["ok"] else "FAILED", ": " + e["detail"] if e.get("detail") else "")
    if t == "claim":
        return "claim %s%s" % (n, " (unchanged)" if e.get("cached") else " stated")
    if t == "review":
        return "review of %s by %s: %s" % (n, e.get("by", "?"), e["verdict"])
    if t == "peek":
        return "%s was read outside a step (counts against its budget)" % n
    if t == "repair":
        return "ledger repaired: a torn last line of %d bytes was cut (a run was killed mid-write)" % e.get("dropped_bytes", 0)
    return t
````
<!-- wf:end -->

### `wf/shim.py`

<!-- wf:file wf/shim.py -->
````python
"""The notebook shim: the verbs as plain calls, so an exported notebook runs with no agent and without wf (I12).

It is the WF-CORE block of core.py (hashing, digests, seeds, claim rendering, and the digester and serializer
registries) followed by SHIM_TAIL. The island carries it as export.shim, so the page and the CLI paste the same text.
"""
from .core import chash


def _core_src():
    """The WF-CORE block, read from whichever file defines chash: wf/core.py, or the single-file wf.py."""
    with open(chash.__code__.co_filename, encoding="utf-8") as f:
        src = f.read()
    a, b = src.index("# ==== WF-CORE-BEGIN ===="), src.index("# ==== WF-CORE-END ====")
    return src[a:b].split("\n", 1)[1].rstrip() + "\n"


SHIM_TAIL = r'''
# ---- notebook shim: the verbs as plain calls, each result compared with the recorded run ----
# register_digester and register_serializer come with the shared code above, so results are hashed and described
# the way the recorded run did it.
_WF = {"expected": {}, "frozen": {}, "overrides": {}, "n": {}, "log": [], "claims": [], "checks": [], "used": {},
       "taken": set()}


def _uniq(kind, name):
    # the name the kernel records a check or claim under: its own the first time, then name#2, name#3, ...
    name = str(name)
    if kind == "check" and not name.strip():
        name = "check"
    k = _WF["used"].get((kind, name), 0)
    while True:
        k += 1
        cand = name if k == 1 else "%s#%d" % (name, k)
        if (kind, cand) not in _WF["taken"]:
            break
    _WF["used"][(kind, name)] = k
    _WF["taken"].add((kind, cand))
    return cand


class Handle:
    def __init__(self, name, value, kind="step", dg=None, out=None):
        self.name, self.kind, self._v = name, kind, value
        self.digest = digest(value) if dg is None else dg
        self.out = chash(value) if out is None else out
        self.key, self.protected = None, None

    @property
    def value(self):
        return self._v if self.kind == "ref" else copy.deepcopy(self._v)

    @property
    def d(self):
        return view_of(self.digest)

    def __repr__(self):
        return "<%s %s>" % (self.kind, self.name)


def step(fn, /, *args, name=None, seed=None, protect=False, budget=1, group=None, **params):
    name = name or getattr(fn, "__name__", "step")
    i = _WF["n"].get(name, 0)
    _WF["n"][name] = i + 1
    exp = _WF["expected"].get(name, [])
    e = exp[i] if i < len(exp) else None
    vals = [a.value if isinstance(a, Handle) else copy.deepcopy(a) for a in args]
    kv = {k: (v.value if isinstance(v, Handle) else copy.deepcopy(v)) for k, v in params.items()}
    if seed is None:  # the seed the recorded run used; only a step it did not record falls back to name and position
        seed = e["seed"] if e and e.get("seed") is not None else seed_for(name, e["occ"] if e else i)
    seed_all(seed)
    h = Handle(name, fn(*vals, **kv))
    status = "not in the recorded run" if e is None else verdict(h.out, h.digest, e["out"], e["digest"])
    if status == "summary matches only":
        status += " (not a full check)"
    _WF["log"].append({"name": name, "occ": e["occ"] if e else i, "out": h.out, "status": status})
    return h


def ref(location, fingerprint=None, name=None):
    # data by reference: .value is the location, and the step opens the data itself
    loc = str(location)
    fpv = str(file_fingerprint(loc) if fingerprint is None else fingerprint(loc) if callable(fingerprint) else fingerprint)
    return Handle(name or loc, loc, "ref", {"type": "ref", "location": _j(loc), "fingerprint": _j(fpv)}, chash([loc, fpv]))


def decide(name, value, why="", evidence=()):
    value = json.loads(json.dumps(value))  # what the ledger records, as the kernel's decide passes it
    base = _WF["frozen"].get("overrides") or {}  # the recorded run's own overrides: the baseline
    if name in _WF["overrides"]:  # an integral number takes the type of the script's own value, as in the kernel
        value = override_like(value, _WF["overrides"][name])
        print("decision %s overridden -> %r" % (name, value))
    elif name in base:
        value = override_like(value, base[name])
        print("decision %s -> %r, as the recorded run overrode it" % (name, value))
    return Handle(name, value, "decision")


def trials(group):
    return Handle("trials:" + group, _WF["frozen"].get("trials", {}).get(group, {"k": None, "group": group}), "count")


def check(name, on, pred, *, blocking=False, kind="contract", note=""):
    name = _uniq("check", name)
    hs = list(on) if isinstance(on, (list, tuple)) else [on]
    try:
        r = pred(*[h.d for h in hs])
        ok, detail = (bool(r[0]), str(r[1])) if isinstance(r, tuple) else (bool(r), "")
    except Exception as ex:
        ok, detail = False, "predicate raised %s: %s" % (type(ex).__name__, ex)
    _WF["checks"].append((name, ok, detail, blocking))
    return ok


def check_rows(name, child, parent, blocking=False, **kw):
    # as in the kernel: two results without a row count are a failed check, not an error
    name = _uniq("check", name)
    try:
        c, p = child.d["rows"], parent.d["rows"]
        ok, detail = c == p, "%s rows out, %s rows in" % (format(c, ","), format(p, ","))
    except Exception:
        ok, detail = False, "check_rows compares two tables, and %s and %s do not both have a row count" % (
            getattr(child, "name", "?"), getattr(parent, "name", "?"))
    _WF["checks"].append((name, ok, detail, blocking))
    return ok


def _recorded(name, *a, blocking=False, **kw):
    """Order, lineage, budget and review are facts about the ledger. A notebook can only carry them as recorded."""
    name = _uniq("check", name)  # a repeated check is recorded as name#2, name#3, ... and looked up so
    r = _WF["frozen"].get("checks", {}).get(name)
    if _WF["overrides"]:
        _WF["checks"].append((name, None, "recorded for the original decisions; it does not carry over to an override", blocking))
        return False
    _WF["checks"].append((name, bool(r and r["ok"]), "recorded in the ledger: " + str((r or {}).get("detail") or "no record"), blocking))
    return bool(r and r["ok"])


check_budget = check_lineage = check_confirmatory = check_reviewed = _recorded


def claim(name, template, primary=None, kind="finding", **results):
    text, _ = render_claim(template, {a: h.d for a, h in results.items()})
    _WF["claims"].append((_uniq("claim", name), text))
    return text


def _what_if():
    print("What-if run: overrides are active (%s). Results downstream of them are expected to differ," % ", ".join(_WF["overrides"]))
    print("and everything downstream is exploratory: the choice was changed after the recorded results existed.")


def wf_report():
    log = _WF["log"]
    same = sum(1 for r in log if r["status"] in ("identical", "equal within tolerance"))
    print("Reproduction report")
    for r in log:
        print("  %-22s %s" % (r["name"], r["status"]))
    print("%d of %d results match the recorded run." % (same, len(log)))
    if _WF["overrides"]:
        _what_if()
    if _WF["checks"]:
        print("Checks")
        for name, ok, detail, blocking in _WF["checks"]:
            print("  %-4s %-28s %s" % ("n/a" if ok is None else "pass" if ok else "FAIL" if blocking else "flag", name, detail))
    if _WF["claims"]:
        if _WF["overrides"] and _WF["checks"]:  # again, directly above the claims: their wording is the recorded run's
            _what_if()
        print("Claims")
        for name, text in _WF["claims"]:
            print("  %s: %s" % (name, text))
    return {"results": len(log), "matching": same}
'''


def shim_source():
    return ("# wf notebook shim. It turns step / decide / check / claim into plain function calls,\n"
            "# so this notebook runs with no agent and without wf installed.\n" + _core_src() + SHIM_TAIL)
````
<!-- wf:end -->

### `wf/island.py`

<!-- wf:file wf/island.py -->
````python
"""Opens the ledger beside a script and derives the state that every view reads: monitor, status, queries, export.

It also derives every notebook text that Python computes (contracts section 10): a cell's source without its wf
imports (cells[].nb_src) and the markdown lines of export.lines. The page copies them into its notebook and
`wf export` builds its own from the same strings, so the two cannot drift (S36)."""
import ast, json, math, os, re, time

from .base import VERSION
from .cells import read_script, script_cells, static_plan
from .core import _sha
from .derive import derive
from .ledger import S, _open
from .shim import shim_source


def _js_number(x):
    """A number as ECMAScript's Number::toString writes it (and so JSON.stringify): 1.0 -> 1, 1e-07 -> 1e-7,
    1e-05 -> 0.00001, 1e21 -> 1e+21. An integer beyond 2^53 is the double the page would hold."""
    if isinstance(x, int) and -2 ** 53 <= x <= 2 ** 53:
        return str(x)
    x = float(x)
    if not math.isfinite(x):
        return "null"
    if x == 0:
        return "0"
    sign, x = ("-" if x < 0 else ""), abs(x)
    m = re.match(r"^(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?$", repr(x))  # repr is the shortest round trip, as in ECMAScript
    ip, fp, ex = m.group(1), m.group(2) or "", int(m.group(3) or 0)
    digits = (ip + fp).lstrip("0")
    n = ex + len(ip) - (len(ip + fp) - len((ip + fp).lstrip("0")))  # position of the decimal point after digits[0..]
    digits = digits.rstrip("0")
    k = len(digits)
    if k <= n <= 21:
        out = digits + "0" * (n - k)
    elif 0 < n <= 21:
        out = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        out = digits[0] + ("." + digits[1:] if k > 1 else "") + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return sign + out


def js_json(o):
    """JSON.stringify(o) for the plain JSON a --set or the page gives: no spaces, strings as json.dumps with
    ensure_ascii=False, numbers as _js_number (contracts/README.md section 10)."""
    if o is None or isinstance(o, bool):
        return json.dumps(o)
    if isinstance(o, (int, float)):
        return _js_number(o)
    if isinstance(o, str):
        return json.dumps(o, ensure_ascii=False)
    if isinstance(o, dict):
        return "{" + ",".join(json.dumps(str(k), ensure_ascii=False) + ":" + js_json(v) for k, v in o.items()) + "}"
    if isinstance(o, (list, tuple)):
        return "[" + ",".join(js_json(v) for v in o) + "]"
    return json.dumps(str(o), ensure_ascii=False)


_NB_NOWF = "  (not needed: this notebook defines the wf verbs itself, in the shim cell above)"
# The notebook's markdown lines that depend on the ledger or the script (contracts section 10). _NB_FILES has %s where
# the backticked, comma-separated file names go (export.local_files; the page joins them the same way).
_NB_RECORDED = "**Recorded with overrides:** `%s`. The notebook starts from them, as the recorded run did.\n"
_NB_FILES = ("**Files this notebook needs beside it:** %s. The script imports them from its folder, so copy them "
             "into the notebook's folder.\n")


def _col(line, b):
    """A column as a character index: ast gives UTF-8 byte offsets."""
    return len(line.encode("utf-8")[:b].decode("utf-8", "ignore"))


def strip_wf_imports(src):
    """A cell's source with every `from wf import ...` and `import wf` statement replaced by a comment saying the
    notebook defines the verbs (contracts section 10): an installed wf must not replace the shim's verbs. An indented
    one becomes `pass  # ...`; one that shares its line with another statement becomes `pass`; `import wf, numpy`
    keeps `import numpy`."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return src
    hits = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and not n.level and n.module and n.module.split(".")[0] == "wf":
            hits.append((n, None))
        elif isinstance(n, ast.Import) and any(a.name.split(".")[0] == "wf" for a in n.names):
            keep = [a for a in n.names if a.name.split(".")[0] != "wf"]
            hits.append((n, "import " + ", ".join(a.name + (" as " + a.asname if a.asname else "") for a in keep)
                         if keep else None))
    if not hits:
        return src
    lines = src.split("\n")
    for n, repl in sorted(hits, key=lambda h: (h[0].lineno, h[0].col_offset), reverse=True):
        a, b = n.lineno - 1, n.end_lineno - 1
        ca, cb = _col(lines[a], n.col_offset), _col(lines[b], n.end_col_offset)
        pre, post = lines[a][:ca], lines[b][cb:]
        orig = " ".join(x.strip() for x in lines[a:b + 1])[:100] if a != b else lines[a][ca:cb]
        alone = not pre.strip() and (not post.strip() or post.strip().startswith("#"))
        if not alone:
            new = pre + (repl or "pass") + post
        elif repl:
            new = pre + repl + "  # " + orig + _NB_NOWF
        else:
            new = pre + ("pass  # " if ca else "# ") + orig + _NB_NOWF
        lines[a:b + 1] = [new]
    return "\n".join(lines)


def _local_imports(src, here):
    """The local modules a cell imports (a .py file or a package folder beside the script), as file names: what an
    exported notebook needs beside it (contracts section 10). `wf` itself is not one."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            mods = [n.module]
        else:
            continue
        for m in mods:
            top = m.split(".")[0]
            if top == "wf":
                continue
            if os.path.isfile(os.path.join(here, top + ".py")):
                out.append(top + ".py")
            elif os.path.isfile(os.path.join(here, top, "__init__.py")):
                out.append(top + "/")
    return sorted(set(out))


def load_state(script_path, at=None):
    """Derived state of the ledger beside script_path, with the page metadata, the static plan and the notebook shim.
    With at=K, the state as derived from the events with seq <= K (what the page's replay shows at K, I11).

    A script that cannot be read or parsed is a WfError of one line (contracts section 12), for every command."""
    here = os.path.dirname(os.path.abspath(script_path))
    text = read_script(script_path) if os.path.exists(script_path) else ""
    cells = script_cells(text)
    if S.root != os.path.join(here, ".wf"):
        _open(os.path.join(here, ".wf"))
    evs = S.events if at is None else [e for e in S.events if isinstance(e, dict) and isinstance(e.get("seq"), int)
                                       and e["seq"] <= at]
    st = derive(evs, cells)
    for item in st["cells"]:  # the local modules each cell imports: export names them beside the notebook
        c = cells[item["i"]] if 0 <= item["i"] < len(cells) and cells[item["i"]]["i"] == item["i"] else None
        loc = _local_imports(c["src"], here) if c is not None else []
        if loc:
            item["local"] = loc
        nb = strip_wf_imports(item["src"])  # what the notebook holds for this cell, when it is not the source itself
        if nb != item["src"]:
            item["nb_src"] = nb
    last = st["runs"][-1] if st["runs"] else None
    titled = [r for r in st["runs"] if r.get("title")]
    st["meta"] = {"title": (titled[-1]["title"] if titled else os.path.basename(script_path)),
                  "note": titled[-1].get("note") if titled else None,
                  "script": os.path.basename(script_path), "script_sha": _sha(text)[:32], "version": VERSION,
                  "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
                  "status": last["status"] if last else "planned", "live": False}
    env = {}
    for e in evs:  # python, platform and package versions of the latest run (gaps 3 and 5)
        if not isinstance(e, dict):
            continue
        if e.get("t") == "run_start":
            env = dict(e.get("env") or {})
        elif e.get("t") == "run_end" and e.get("packages"):
            env["packages"] = e["packages"]
    if env:
        st["meta"]["env"] = env
    st["plan"] = static_plan(cells)
    base = st["frozen"].get("overrides")
    st["export"] = {"shim": shim_source(),
                    "lines": {"recorded": _NB_RECORDED % js_json(base) if base else None, "files": _NB_FILES}}
    return st
````
<!-- wf:end -->

### `wf/query.py`

<!-- wf:file wf/query.py -->
````python
"""The query layer: the ledger read as a small knowledge graph (plan 4.12, I13).

Nothing here is stored and no edge is guessed. Nodes are what the ledger recorded: results, by-reference inputs,
decisions, counts, claims, checks and reviews. Edges are of ten types, each one something that ran. Every answer is
plain text that fits one screen (30 lines by default; when more would match, the answer says how many and how to
narrow), and every line carries a name or id that can go straight into the next query. The lookups a query needs are
built once per derived state and shared by every query on that state (gap 21).

Every name, title, detail, note, error and claim text an answer prints goes through base.tty (names 80 characters,
details and notes 200, claim text 400), so a hostile name can neither start a new line nor move the cursor, and the
line count of an answer is the count of its lines. The JSON outputs (`wf graph`, `wf lessons --json` and `--export`)
keep the text exact: JSON escapes it.
"""
import ast, bisect, copy, io, json, os, re, tokenize
from collections import Counter

from .base import arg, command, tty
from .core import render_claim, view_of
from .derive import _summ
from .island import load_state

EDGE_TYPES = ("input", "decides", "evidence", "cites", "checks", "revises", "supersedes", "reviews", "counts", "replicates")
SCREEN = 30  # rule 1: the most lines of a default answer
_Q_KIND = {"step": "result", "decision": "decision", "count": "count", "ref": "ref"}
_Q_DATA = ("step", "ref")  # kinds that carry data: a ref takes part in every query as a result does


class _QMiss(list):
    """An answer saying nothing matched: the command exits 1."""


_QRAW = [False]  # True while the JSON outputs are built: their text stays exact (JSON escapes it; nothing is cut)


def _qs(s, limit):
    """Untrusted text for one answer line: control characters shown escaped and long text cut (base.tty)."""
    s = "" if s is None else s if isinstance(s, str) else str(s)
    return s if _QRAW[0] else tty(s, limit)


def _qn(s):
    """A name: a result, decision, check, claim, column, group, cell title, function, field or argument."""
    return _qs(s, 80)


def _qd(s):
    """A detail, a note, a reason, an error, a location, a check's source."""
    return _qs(s, 200)


def _qc(s):
    """A claim's text."""
    return _qs(s, 400)


class _qraw:
    """Within it, answers are built for JSON: text exact. Restores the previous mode on the way out."""

    def __enter__(self):
        self.was, _QRAW[0] = _QRAW[0], True

    def __exit__(self, *exc):
        _QRAW[0] = self.was


# ---------------------------------------------------------------- indexes, built once per derived state (gap 21)

class _QIndex:
    """Versions by name, consumers, variables, columns, check outcomes by subject, claim lineages, and memoized
    ancestor and descendant sets. Read-only over the derived state: it never adds a field to it."""

    def __init__(self, st):
        self.st, self.nodes = st, st["nodes"]
        nodes = self.nodes
        self.by_name, self.children, self.by_var, self.columns = {}, {}, {}, {}
        for k in st["order"]:
            n = nodes[k]
            self.by_name.setdefault(n["name"], []).append(n)
            for i in n.get("inputs") or []:
                if i["key"] in nodes:
                    self.children.setdefault(i["key"], []).append(k)
            v = n.get("var")
            if v:
                self.by_var.setdefault(v, []).append(n)
                if "[" in v:
                    self.by_var.setdefault(v.split("[")[0], []).append(n)
            dg = n.get("digest") or {}
            if n["kind"] == "step" and dg.get("type") == "table":
                for c in dg.get("columns") or []:
                    self.columns.setdefault(c["name"], []).append(n)
        self.vno = {}
        for vs in self.by_name.values():
            vs.sort(key=lambda n: n["first_seq"])
            for i, n in enumerate(vs, 1):
                self.vno[n["key"]] = i
        self.decision = {d["name"]: d for d in st["decisions"]}
        self.check = {c["name"]: c for c in st["checks"]}
        self.check_pos = {c["name"]: i for i, c in enumerate(st["checks"])}
        self.claim = {c["name"]: c for c in st["claims"]}
        self.review = {r["seq"]: r for r in st.get("reviews") or []}
        self.on_subject = {}  # subject key -> [(live check, its latest evaluation on that subject)]
        for c in st["checks"]:
            if not c.get("live"):  # Y1: a check that is no longer in the script is on nothing (wf why check:NAME still answers)
                continue
            last = {}
            for h in c["history"]:
                last[h["on"][0]] = h
            last[c["on"][0]] = {"ok": c["ok"], "detail": c.get("detail"), "on": c["on"], "run": c["run"], "seq": c["seq"]}
            for k, h in last.items():
                self.on_subject.setdefault(k, []).append((c, h))
        self.run_starts = [r["start"] for r in st["runs"]]
        self._anc, self._desc, self._lin, self._tok, self._eff = {}, {}, {}, {}, {}
        self._claim_runs = None

    def versions(self, name):
        return self.by_name.get(name, [])

    def vname(self, n):
        """name@N when the name has more than one version, else the bare name; escaped for an answer line."""
        return _qn(n["name"]) if len(self.by_name.get(n["name"], ())) <= 1 else "%s@%d" % (_qn(n["name"]), self.vno[n["key"]])

    def claim_runs(self, name):
        """(the run that last recorded this claim, the later runs that reused it from cache)."""
        if self._claim_runs is None:
            self._claim_runs = {}
            for e in self.st.get("events") or []:
                if e.get("t") != "claim" or not isinstance(e.get("run"), int):
                    continue
                fresh, reused = self._claim_runs.setdefault(e.get("name"), [None, []])
                if not e.get("cached") or fresh is None:
                    self._claim_runs[e.get("name")] = [e["run"], []]
                elif e["run"] != fresh and e["run"] not in reused:
                    reused.append(e["run"])
        return self._claim_runs.get(name, (None, []))

    def anc(self, k):
        s = self._anc.get(k)
        if s is None:
            s = self._anc[k] = set(self.nodes[k]["anc"])
        return s

    def desc(self, k):
        s = self._desc.get(k)
        if s is None:
            s, todo = set(), list(self.children.get(k, ()))
            while todo:
                x = todo.pop()
                if x not in s:
                    s.add(x)
                    todo.extend(self.children.get(x, ()))
            self._desc[k] = s
        return s

    def lineage(self, keys):
        """These keys and everything upstream of them."""
        out = set()
        for k in keys:
            if k in self.nodes:
                out.add(k)
                out |= self.anc(k)
        return out

    def claim_lineage(self, c):
        s = self._lin.get(c["name"])
        if s is None:
            s = self._lin[c["name"]] = self.lineage(c.get("evidence") or [])
        return s

    def claims_on(self, key):
        return [c for c in self.st["claims"] if c.get("live") and key in self.claim_lineage(c)]

    def consumers(self, key):
        return [self.nodes[k] for k in self.children.get(key, ()) if self.nodes[k]["current"]]

    def checks_on(self, keys):
        """The latest outcome of every live check evaluated on one of these subjects, in script order. A check that
        is gone from the script (not live as of the last ok run) is listed neither as pass nor as fail (Y1)."""
        best = {}
        for k in keys:
            for c, h in self.on_subject.get(k, ()):
                b = best.get(c["name"])
                if b is None or h["seq"] > b[1]["seq"]:
                    best[c["name"]] = (c, h)
        return [dict(h, name=c["name"], blocking=c["blocking"], kind=c["kind"])
                for c, h in sorted(best.values(), key=lambda ch: self.check_pos[ch[0]["name"]])]

    def run_at(self, seq):
        i = bisect.bisect_right(self.run_starts, seq) - 1
        return self.st["runs"][i]["run"] if i >= 0 else 0

    def tokens(self, src):
        """(quoted names, attribute names) of a source text, or None when it does not tokenize. Cached per text."""
        if src not in self._tok:
            self._tok[src] = _q_tokens(src)
        return self._tok[src]

    def eff_args(self, n):
        """Arguments that are not data: literals and the values of decisions (gap 23)."""
        r = self._eff.get(n["key"])
        if r is None:
            out = dict(n.get("params") or {})
            for i in n.get("inputs") or []:
                d = self.nodes.get(i["key"])
                if d and d["kind"] == "decision":
                    out[i["arg"]] = d.get("value")
            r = self._eff[n["key"]] = json.dumps(out, sort_keys=True, default=str)
        return r


_QX = [None, None]


def _qx(st):
    """The index of this derived state, built on first use and reused by every later query on it."""
    if _QX[0] is not st:
        _QX[0], _QX[1] = st, _QIndex(st)
    return _QX[1]


def _q_tokens(src):
    quoted, attrs = set(), set()
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(src).readline)
                if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT)]
    except (tokenize.TokenError, SyntaxError):
        return None
    for i, t in enumerate(toks):
        if t.type == tokenize.STRING:
            try:
                v = ast.literal_eval(t.string)
            except Exception:
                continue
            if isinstance(v, str):
                quoted.add(v)
        elif t.type == tokenize.NAME and i and toks[i - 1].type == tokenize.OP and toks[i - 1].string == ".":
            if not (i + 1 < len(toks) and toks[i + 1].string == "("):  # a method call is not a column
                attrs.add(t.string)
    return quoted, attrs


def _q_names_col(ix, src, col):
    """Is col named in this source as a quoted name or an attribute? Prose, comments and local variables do not count (S42)."""
    if not src or col not in src:
        return False
    tk = ix.tokens(src)
    if tk is None:  # not Python on its own: drop comments and match quoted names and attributes
        text = "\n".join(l.split("#")[0] for l in src.splitlines())
        return bool(re.search(r"""(["']%s["']|\.%s(?![\w(]))""" % (re.escape(col), re.escape(col)), text))
    return col in tk[0] or col in tk[1]


def _q_json_names(v, col):
    if isinstance(v, str):
        return v == col
    if isinstance(v, dict):
        return any(k == col or _q_json_names(x, col) for k, x in v.items())
    if isinstance(v, list):
        return any(_q_json_names(x, col) for x in v)
    return False


# ---------------------------------------------------------------- formatting

def _k8(k):
    return _qn(str(k)[:8])


def _g(v):
    return ("%.4g" % v) if isinstance(v, (int, float)) and not isinstance(v, bool) else _qn(str(v))


def _q_val(v, w=48):
    s = json.dumps(v, default=str)
    return s if len(s) <= w else s[:w - 3] + "..."


def _q_names(names, n=8):
    names = list(names)
    return ", ".join(names[:n]) + (" and %d more" % (len(names) - n) if len(names) > n else "")


def _q_chain(names, n=10):
    names = list(names)
    if len(names) <= n:
        return " > ".join(names)
    return " > ".join(names[:3] + ["(%d more)" % (len(names) - 8)] + names[-5:])


def _q_status(n):
    return "current" if n["current"] else "dead end" if n["kind"] in _Q_DATA else "superseded"


def _heads(n, limit=3):
    """The few fields of a node worth a line: its floats first."""
    kind = n["kind"]
    if kind == "decision":
        return _q_val(n.get("value"), 60)
    if kind == "count":
        return "k=%s" % (n.get("value") or {}).get("k")
    if kind == "ref":
        return "ref %s, fingerprint %s" % (_qd(n.get("location")), _qs(str(n.get("fingerprint"))[:40], 40))
    if n.get("status") == "error":
        return "FAILED: %s" % _qs((n.get("error") or "")[:60], 60)
    dg = n.get("digest") or {}
    if dg.get("type") == "table":
        return "table %s x %d" % (format(dg["rows"], ","), dg["cols"])
    if dg.get("type") == "record" and isinstance(dg.get("value"), dict):
        fl = [(k, v) for k, v in dg["value"].items() if isinstance(v, float)]
        items = fl[:limit] or list(dg["value"].items())[:limit]
        return ", ".join("%s=%s" % (_qn(k), _g(v) if isinstance(v, float) else json.dumps(v, default=str)[:24]) for k, v in items)
    return _qd(_summ(dg)) if dg else "?"


def _q_take(items, room, more):
    """At most room lines: the first items, then one line from more(rest) naming what was left out."""
    if len(items) <= room:
        return list(items)
    keep = max(0, room - 1)
    return list(items[:keep]) + [more(items[keep:])]


def _q_miss(ref):
    return _QMiss(["nothing is named '%s'. Try: wf find --text %s" % (_qn(ref), _qn(ref))])


# ---------------------------------------------------------------- addressing

def _q_latest(vs):
    """The version a bare name means: its latest current version, else its latest."""
    return ([n for n in vs if n["current"]] or vs)[-1]


def _q_resolve(ix, ref):
    """claim:NAME, check:NAME, review:SEQ, name, name@N (Nth version), claim name, variable, key prefix (6 or more),
    column or check name. Returns (what, thing, note); a note is a first line saying that the word also names
    something else, and how to ask for that.

    A bare name that is both a result and a claim answers for the result (claim:NAME asks for the claim). Only a
    trailing @<digits> is a version suffix, and only when the name before it has versions: any other @ is part of the
    name. When NAME@N is both version N of NAME and the literal name of another result, the version wins and the note
    gives the other one's key."""
    nodes, ref = ix.nodes, str(ref)
    if ref.startswith("claim:") and ref[6:] in ix.claim:
        return "claim", ix.claim[ref[6:]], None
    if ref.startswith("check:") and ref[6:] in ix.check:
        return "check", ix.check[ref[6:]], None
    if ref.startswith("review:") and ref[7:].isdigit() and int(ref[7:]) in ix.review:
        return "review", ix.review[int(ref[7:])], None
    literal = ix.versions(ref)
    m = re.match(r"^(.*)@(\d+)$", ref, re.S)
    if m and ix.versions(m.group(1)):
        vs, i = ix.versions(m.group(1)), int(m.group(2))
        if 1 <= i <= len(vs):
            note = None if not literal else "%s is version %d of %s and also the name of another result: this answers for the version; for the other, ask for its key %s" % (
                _qn(ref), i, _qn(m.group(1)), _k8(_q_latest(literal)["key"]))
            return "node", vs[i - 1], note
        if not literal:
            return "range", (m.group(1), len(vs)), None
    if literal:
        note = None if ref not in ix.claim else \
            "%s is a result and a claim: this answers for the result; for the claim, ask for claim:%s" % (_qn(ref), _qn(ref))
        return "node", _q_latest(literal), note
    if ref in ix.claim:
        return "claim", ix.claim[ref], None
    byvar = [n for n in ix.by_var.get(ref, ()) if n["current"]]
    if byvar:
        return "node", byvar[-1], None
    if len(ref) >= 6:
        hit = [n for k, n in nodes.items() if k.startswith(ref)]
        if len(hit) == 1:
            return "node", hit[0], None
        if len(hit) > 1:
            return "range", ("key prefix %s" % ref, len(hit)), None
    if ref in ix.columns:
        return "column", ref, None
    if ref in ix.check:
        return "check", ix.check[ref], None
    return None, None, None


def _q_node_or_miss(ix, ref):
    """((what, thing, note), None), or (None, an answer saying why the address does not resolve)."""
    what, o, note = _q_resolve(ix, ref)
    if what == "range" and o[0].startswith("key prefix "):
        return None, _QMiss(["%s matches %d nodes: give more characters" % (_qn(o[0]), o[1])])
    if what == "range":
        nm = _qn(o[0])
        return None, _QMiss(["%s has %d version%s: %s@1 to %s@%d" % (nm, o[1], "" if o[1] == 1 else "s", nm, nm, o[1])])
    return (what, o, note), None


# ---------------------------------------------------------------- cause and effect

def _q_causes(ix, a, b):
    """Why two versions differ: a decision, code, a helper, a constant, a local module, a parameter, a rewired input or
    the data behind a ref. Inputs that changed under the same name are followed to the root."""
    nodes, out, seen, todo = ix.nodes, [], set(), [(a, b, 0)]
    while todo:
        x, y, depth = todo.pop(0)
        if x["key"] == y["key"] or (x["key"], y["key"]) in seen:
            continue
        seen.add((x["key"], y["key"]))
        yn = _qn(y["name"])
        at = "" if depth == 0 else ", upstream in %s" % yn
        if x["kind"] != y["kind"]:
            out.append("%s (%s) replaced by %s (%s)" % (_qn(x["name"]), _Q_KIND[x["kind"]], yn, _Q_KIND[y["kind"]]))
            continue
        if x["kind"] == "decision":
            out.append("decision %s changed %s -> %s" % (yn, _q_val(x.get("value"), 50), _q_val(y.get("value"), 50)))
            continue
        if x["kind"] == "ref":
            if x.get("location") != y.get("location"):
                out.append("ref %s moved %s -> %s" % (yn, _qd(x.get("location")), _qd(y.get("location"))))
            if x.get("fingerprint") != y.get("fingerprint"):
                out.append("data behind ref %s changed: fingerprint %s -> %s" % (
                    yn, _qs(str(x.get("fingerprint"))[:32], 32), _qs(str(y.get("fingerprint"))[:32], 32)))
            continue
        if x["kind"] == "count":
            out.append("group %s: %s -> %s alternatives" % (_qn(y.get("group")), (x.get("value") or {}).get("k"), (y.get("value") or {}).get("k")))
            continue
        mine, inputs_moved = [], False
        if x.get("fn") != y.get("fn"):
            mine.append("function %s -> %s" % (_qn(x.get("fn")), _qn(y.get("fn"))))
        fa, fb = x.get("fp") or {}, y.get("fp") or {}
        for k in sorted(set(fa) | set(fb)):
            if fa.get(k) == fb.get(k) or (k == x.get("fn") and x.get("fn") != y.get("fn")):
                continue
            if k.startswith("const:"):
                s = "constant %s changed" % _qn(k[6:])
            elif k.startswith("mod:"):
                s = "local module %s changed" % _qn(k[4:])
            elif k == y.get("fn"):
                s = "code of %s changed" % _qn(k)
            else:
                s = "helper %s changed" % _qn(k)
            mine.append(s + at)
        pa, pb = x.get("params") or {}, y.get("params") or {}
        for k in sorted(set(pa) | set(pb)):
            if pa.get(k) != pb.get(k):
                mine.append("parameter %s of %s changed %s -> %s" % (_qn(k), yn, _q_val(pa.get(k), 30), _q_val(pb.get(k), 30)))
        ia = {i["arg"]: i["key"] for i in x.get("inputs") or []}
        ib = {i["arg"]: i["key"] for i in y.get("inputs") or []}
        for name in sorted(set(ia) | set(ib), key=str):
            ka, kb = ia.get(name), ib.get(name)
            if ka == kb:
                continue
            inputs_moved = True
            na, nb = nodes.get(ka), nodes.get(kb)
            if na and nb and na["name"] == nb["name"]:
                todo.append((na, nb, depth + 1))
            else:
                mine.append("input %s of %s rewired %s -> %s" % (_qn(name), yn, _qn(na["name"]) if na else "nothing", _qn(nb["name"]) if nb else "nothing"))
        if not mine and not inputs_moved and x.get("seed") != y.get("seed"):
            mine.append("seed of %s changed %s -> %s" % (yn, _qn(str(x.get("seed"))), _qn(str(y.get("seed")))))
        out += mine
    return list(dict.fromkeys(out)) or ["no recorded difference (seed or call order)"]


def _q_effect(a, b, limit=4):
    """What moved in the output between two versions."""
    if a["kind"] == "ref" and b["kind"] == "ref":
        return ["fingerprint %s -> %s" % (_qs(str(a.get("fingerprint"))[:32], 32), _qs(str(b.get("fingerprint"))[:32], 32))] \
            if a.get("fingerprint") != b.get("fingerprint") else ["same fingerprint"]
    if a["kind"] in ("decision", "count") or b["kind"] in ("decision", "count"):
        return ["%s -> %s" % (_heads(a), _heads(b))] if a.get("out") != b.get("out") else ["identical"]
    da, db = a.get("digest") or {}, b.get("digest") or {}
    if da.get("type") == "table" and db.get("type") == "table":
        bits = ["%s %s -> %s" % (k, format(da[k], ","), format(db[k], ",")) for k in ("rows", "cols", "nulls") if da.get(k) != db.get(k)]
        ca = {c["name"]: c for c in da.get("columns") or []}
        cb = {c["name"]: c for c in db.get("columns") or []}
        new, gone = [c for c in cb if c not in ca], [c for c in ca if c not in cb]
        if new:
            bits.append("new columns: " + _q_names(map(_qn, new), 5))
        if gone:
            bits.append("columns gone: " + _q_names(map(_qn, gone), 5))
        if not bits:
            for c in [c for c in cb if c in ca and ca[c] != cb[c]][:limit]:
                x, y = ca[c], cb[c]
                bits.append("%s mean %s -> %s" % (_qn(c), _g(x["mean"]), _g(y["mean"])) if "mean" in x and "mean" in y and x["mean"] != y["mean"]
                            else "%s changed" % _qn(c))
        return bits[:limit] or (["same shape and column summaries, different values"] if a.get("out") != b.get("out") else ["identical"])
    if da.get("type") == "record" and db.get("type") == "record" and isinstance(da.get("value"), dict) and isinstance(db.get("value"), dict):
        fl, other = [], []
        for k, x in da["value"].items():
            y = db["value"].get(k)
            if x == y:
                continue
            (fl if isinstance(x, float) or isinstance(y, float) else other).append(
                "%s %s -> %s" % (_qn(k), _g(x) if not isinstance(x, str) else _qs(x, 60), _g(y) if not isinstance(y, str) else _qs(y, 60)))
        return (fl + other)[:limit] or ["identical"]
    return ["output changed"] if a.get("out") != b.get("out") else ["identical"]


def _q_path(ix, key):
    """The longest chain of data inputs (results and refs) ending at this node. Decisions are listed separately."""
    nodes, best = ix.nodes, {}
    for k in [k for k in nodes[key]["anc"] if nodes[k]["kind"] in _Q_DATA] + [key]:  # anc is in order of first appearance
        length, prev = 0, None
        for i in nodes[k].get("inputs") or []:
            if i["key"] in best and best[i["key"]][0] > length:
                length, prev = best[i["key"]][0], i["key"]
        best[k] = (length + 1, prev)
    out, k = [], key
    while k:
        out.append(k)
        k = best[k][1]
    return out[::-1]


def _call(ix, n):
    nodes = ix.nodes
    if n["kind"] == "ref":
        return "%s = ref(%s, %s)" % (_qn(n["name"]), _qd(json.dumps(n.get("location"))), _q_val(n.get("fingerprint"), 40))
    args = ["%s=%s" % (_qn(i["arg"]), _qn(nodes[i["key"]]["name"])) for i in n.get("inputs") or [] if i["key"] in nodes]
    args += ["%s=%s" % (_qn(k), _q_val(v, 30)) for k, v in (n.get("params") or {}).items()]
    return "%s = %s(%s)" % (_qn(n["name"]), _qn(n.get("fn") or "fn"), ", ".join(args))


def _q_revision_pairs(ix, old, new):
    """Results computed with the old value of a decision, each beside its version computed with the new one."""
    nodes, pairs = ix.nodes, []
    for k in sorted(ix.desc(old["key"]), key=lambda k: nodes[k]["first_seq"]):
        x = nodes[k]
        if x["kind"] != "step" or new["key"] in ix.anc(k):
            continue
        y = next((y for y in ix.versions(x["name"]) if new["key"] in ix.anc(y["key"])), None)
        if y:
            pairs.append((x, y))
    return pairs


# ---------------------------------------------------------------- why

def _q_behind(ix, lin, room):
    """The decisions in a lineage and the checks on it, failures first, in at most room lines."""
    nodes = ix.nodes
    decs = [nodes[k] for k in sorted(lin, key=lambda k: nodes[k]["first_seq"]) if nodes[k]["kind"] == "decision"]
    cks = ix.checks_on(lin)
    fails = [c for c in cks if not c["ok"]]
    good = [_qn(c["name"]) for c in cks if c["ok"]]
    full, short = [], []
    for d in decs:
        item = next((h for h in ix.decision.get(d["name"], {"history": []})["history"] if h["key"] == d["key"]), {})
        flags = (["REVISED after results existed"] if item.get("after_results") else []) + \
                ["reviewed %s by %s" % (_qn(r["verdict"]), _qn(r["by"])) for r in d.get("reviews", [])]
        line = "  %s = %s  run %d%s" % (_qn(d["name"]), _q_val(d.get("value"), 48), d["first_run"], "  [%s]" % "; ".join(flags) if flags else "")
        short.append((line, _qn(d["name"])))
        full.append((line, _qn(d["name"])))
        if d.get("why"):
            full.append(("    why: " + _qs(d["why"], 120), None))
    F = [("  %s %s (%s): %s" % ("FAIL" if c["blocking"] else "flag", _qn(c["name"]), ix.vname(nodes[c["on"][0]]) if not nodes[c["on"][0]]["current"]
                                else _qn(nodes[c["on"][0]]["name"]), _qd(c.get("detail") or "")), _qn(c["name"]))
         for c in fails if c["on"][0] in nodes]
    room -= (1 if decs else 0) + (1 if cks else 0) + (1 if good else 0)
    if len(full) + len(F) <= room:
        D = full
    elif len(short) + len(F) <= room:
        D = short
    else:
        rf = min(len(F), max(1, room // 2)) if F else 0
        D = _q_take(short, max(1, room - rf), lambda rest: ("  and %d more: %s" % (len(rest), _q_names([n for _, n in rest], 10)), None))
        F = _q_take(F, max(1, room - len(D)), lambda rest: ("  and %d more failing: %s" % (len(rest), _q_names([n for _, n in rest], 10)), None))
    L = (["decisions behind it"] + [l for l, _ in D] if decs else []) + (["checks on the path"] if cks else []) + [l for l, _ in F]
    if good:
        L.append("  pass: " + _q_names(good, 8))
    return L


def _q_why_decision(ix, n):
    nodes = ix.nodes
    d = ix.decision.get(n["name"], {"history": []})
    L = ["decision %s = %s  [%s]  run %d" % (_qn(n["name"]), _q_val(n.get("value"), 70), _q_status(n), n["first_run"])]
    if n.get("why"):
        L.append("  why: " + _qd(n["why"]))
    if n.get("evidence"):
        ev = [k for k in n["evidence"] if k in nodes]
        L.append("  evidence: " + "; ".join("%s (%s)" % (_qn(nodes[k]["name"]), _heads(nodes[k], 2)) for k in ev[:4]) + (" and %d more" % (len(ev) - 4) if len(ev) > 4 else ""))
    for h in d["history"][-4:]:
        if h.get("after_results"):
            L.append("  revised in run %d after these already existed: %s" % (h["run"], _q_names(map(_qn, h["after_results"]), 8)))
    for r in n.get("reviews", [])[-3:]:
        L.append("  reviewed %s by %s%s  review:%s" % (_qn(r["verdict"]), _qn(r["by"]), ": " + _qd(r["note"]) if r.get("note") else "", r["seq"]))
    cks = ix.checks_on({n["key"]})
    if cks:
        L.append("  checks: " + ", ".join("%s %s" % (_qn(c["name"]), "pass" if c["ok"] else "FAIL" if c["blocking"] else "flag") for c in cks[:6]))
    used = [_qn(x["name"]) for x in ix.consumers(n["key"])]
    if used:
        L.append("  goes into: " + _q_names(used, 10))
    cl = ix.claims_on(n["key"])
    if cl:
        L.append("  claims that rest on it: " + _q_names(("%s (%s)" % (_qn(c["name"]), c["tag"]) for c in cl), 6))
    return L


def _q_why_count(ix, n):
    nodes = ix.nodes
    ks = [k for k in n.get("keys", []) if k in nodes]
    return ["%s = %s alternatives ever computed in group %s  [%s]  run %d" % (_qn(n["name"]), (n.get("value") or {}).get("k"), _qn(n.get("group")), _q_status(n), n["first_run"]),
            "  " + _q_names(("%s%s" % (_qn(nodes[k]["name"]), "" if nodes[k]["current"] else " (dead end)") for k in ks), 10),
            "  list them: wf find --group %s" % _qn(n.get("group"))]


def _q_why_node(ix, n, room=SCREEN, lin=None):
    """Why a result says what it says: the call, its output, the data path, the decisions behind it, the checks on its
    path and the order tag. lin widens the lineage (a claim passes everything it cites)."""
    if n["kind"] == "decision":
        return _q_why_decision(ix, n)[:room]
    if n["kind"] == "count":
        return _q_why_count(ix, n)
    if n["kind"] == "ref":
        L = [_q_head(ix, n)]
        used = [_qn(x["name"]) for x in ix.consumers(n["key"])]
        if used:
            L.append("  goes into: " + _q_names(used, 10))
    else:
        L = [_q_head(ix, n), "  out: " + _heads(n, 6), "data path: " + _q_chain(_q_path_names(ix, _q_path(ix, n["key"])))]
    tail = _q_order(n)
    lin = ix.lineage([n["key"]]) if lin is None else lin
    return L + _q_behind(ix, lin, room - len(L) - len(tail)) + tail


def _q_head(ix, n):
    """The call line of a result or ref: the call, its status and the run it first appeared in."""
    return "%s  [%s%s]  run %d" % (_call(ix, n), _q_status(n), ", confirmatory" if n.get("tag") == "confirmatory" else "", n["first_run"])


def _q_path_names(ix, path):
    return [_qn(ix.nodes[k]["name"]) + (" (protected)" if ix.nodes[k].get("protected") else "") for k in path]


def _q_order(n):
    return ["order: %s, because %s" % (n["tag"], _qd(n["tag_why"]))] if n.get("tag") else []


def _q_behind_need(ix, lin):
    """The lines _q_behind needs to show all of a lineage in its short form (the decisions without their reasons)."""
    nodes = ix.nodes
    decs = sum(1 for k in lin if nodes[k]["kind"] == "decision")
    cks = ix.checks_on(lin)
    fails = sum(1 for c in cks if not c["ok"] and c["on"][0] in nodes)
    return (1 + decs if decs else 0) + (1 if cks else 0) + fails + (1 if any(c["ok"] for c in cks) else 0)


def _q_why_results(ix, data, lin, room):
    """Why a claim that cites several results says what it says (Y2): one block per cited result, its call line and
    its data path (a stretch of upstream already shown above is written as `... > <where it joins>`), then the
    decisions and the checks behind all of them, then the order tag of the first (the primary). When the blocks do not
    fit one screen, each becomes its call line alone and the last line names what to ask next."""
    seen, blocks = set(), []
    for n in data:
        if n["kind"] == "ref":
            blocks.append([_q_head(ix, n)])
            continue
        path = _q_path(ix, n["key"])
        j = 0
        while j < len(path) - 1 and path[j] in seen:
            j += 1
        seen.update(path)
        names = _q_path_names(ix, path)
        blocks.append([_q_head(ix, n), "  data path: " + _q_chain(["..."] + names[j - 1:] if j >= 2 else names)])
    tail, need = _q_order(data[0]), _q_behind_need(ix, lin)
    full = sum(len(b) for b in blocks)
    if full + need + len(tail) <= room:
        return [l for b in blocks for l in b] + _q_behind(ix, lin, room - full - len(tail)) + tail
    ask = ["the call, data path, decisions and checks of one cited result: wf why %s %s" % (_qn(ix.st["meta"]["script"]), ix.vname(data[0]))]
    avail = room - len(tail) - len(ask)
    rows = _q_take([(b[0], ix.vname(n)) for b, n in zip(blocks, data)], max(1, avail - min(need, avail // 2)),
                   lambda rest: ("and %d more cited results: %s" % (len(rest), _q_names([nm for _l, nm in rest], 6)), None))
    return [l for l, _n in rows] + _q_behind(ix, lin, avail - len(rows)) + tail + ask


def _q_why_check(ix, c):
    nodes = ix.nodes
    subj = nodes.get(c["on"][0])
    st = "pass" if c["ok"] else "FAIL" if c["blocking"] else "flag"
    L = ["check %s  [%s, %s, %s]  run %d: %s%s" % (_qn(c["name"]), _qn(c["kind"]), "blocking" if c["blocking"] else "advisory",
                                                  "live" if c.get("live") else "no longer in the script", c["run"], st, ": " + _qd(c["detail"]) if c.get("detail") else "")]
    if subj:
        L.append("  on: " + ", ".join(ix.vname(nodes[k]) if not nodes[k]["current"] else _qn(nodes[k]["name"]) for k in c["on"] if k in nodes))
    if c.get("src"):
        L.append("  test: " + _qs(c["src"], 160))
    if c.get("note"):
        L.append("  note: " + _qd(c["note"]))
    ch = [h for i, h in enumerate(c["history"]) if i == 0 or h["ok"] != c["history"][i - 1]["ok"]]
    L.append("history (changes only)")
    rows = ["  %s run %d on %s%s" % ("passed" if h["ok"] else "failed", h["run"], ix.vname(nodes[h["on"][0]]) if h["on"][0] in nodes else "?",
                                     ": " + _qd(h["detail"]) if h.get("detail") else "") for h in ch]
    return L + _q_take(rows, SCREEN - len(L), lambda rest: "  and %d more changes" % len(rest))


def _q_why_review(ix, r):
    n = ix.nodes.get(r["key"])
    return ["review:%d of %s %s by %s: %s  [%s]" % (r["seq"], ix.vname(n) if n else _qn(r.get("name")), _k8(r["key"]), _qn(r.get("by")), _qn(r["verdict"]),
                                                  "valid: the reviewed version is current" if r.get("valid") else "void: the reviewed version is no longer current")] + \
        (["  note: " + _qd(r["note"])] if r.get("note") else [])


def _q_rerender(ix, c):
    """The claim's template filled again (core.render_claim) from the digests the ledger recorded for the keys its
    parts cite. Returns (text, parts, None), or (None, None, why it cannot be filled)."""
    views = {}
    for p in c.get("parts") or []:
        if "ref" not in p or p["ref"] in views:
            continue
        n = ix.nodes.get(p.get("key"))
        if n is None or not isinstance(n.get("digest"), dict):
            return None, None, "%s cites no recorded result" % p["ref"]
        views[p["ref"]] = view_of(copy.deepcopy(n["digest"]))
    try:
        text, parts = render_claim(c.get("template") or "", views)
    except Exception as ex:  # a template the ledger's results cannot fill: say so, never fail the query
        return None, None, "%s: %s" % (type(ex).__name__, ex)
    return text, parts, None


def _q_claim_check(ix, c):
    """One line when the recorded text is not what the ledger's results give (I3), else nothing."""
    text, parts, err = _q_rerender(ix, c)
    if err:
        return ["  recorded text cannot be filled again from the ledger's results: " + _qd(err)]
    if text == c.get("text"):
        return []
    rec = [p for p in c.get("parts") or [] if "ref" in p]
    now = [p for p in parts if "ref" in p]
    moved = ["{%s%s} reads %s, the ledger gives %s" % (_qn(p["ref"]), "." + _qn(p["path"]) if p.get("path") else "", _qs(p.get("t"), 40), _qs(q["t"], 40))
             for p, q in zip(rec, now) if p.get("t") != q["t"]] if len(rec) == len(now) else []
    return ["  recorded text differs from the ledger's results: " + ("; ".join(moved[:3]) + (" and %d more" % (len(moved) - 3) if len(moved) > 3 else "")
                                                                    if moved else "they give: " + _qc(text))]


def _q_why_claim(ix, o):
    """A claim: its text as of the run that last recorded it, whether that text is what the ledger's results give,
    each number with the result and order tag it came from (or the decision that chose it), then why its cited results
    say what they say: the primary alone, or one block per cited result (_q_why_results)."""
    nodes = ix.nodes
    kind = o.get("kind", "finding")
    fresh, reused = ix.claim_runs(o["name"])
    when = "run %d" % (fresh if fresh is not None else o["run"])
    if reused:
        when += "; reused from cache in run%s %s" % ("" if len(reused) == 1 else "s", _q_runs(reused))
    L = ["claim %s  [%s%s]  %s%s" % (_qn(o["name"]), o["tag"], "" if kind == "finding" else ", " + _qn(kind), when,
                                     "" if o.get("live") else "  (no longer in the script)"), "  " + _qc(o["text"])]
    L += _q_claim_check(ix, o)
    cites = {}
    for p in o["parts"]:
        if "key" in p:
            cites.setdefault(p["key"], []).append(_qs(p["t"], 40))

    def source(k):
        n = nodes.get(k)
        if n is None:
            return "? %s" % _k8(k)
        if n["kind"] == "decision":  # a choice stated in the claim (Y3): labelled as chosen, with the run that fixed it
            return "decision %s (chosen, run %d%s)" % (ix.vname(n), n["first_run"], "" if n["current"] else ", " + _q_status(n))
        bits = [_Q_KIND[n["kind"]]] + ([n["tag"]] if n.get("tag") else []) + ([] if n["current"] else [_q_status(n)])
        return "%s %s (%s)" % (ix.vname(n), _k8(k), ", ".join(bits))

    rows = ["  %s  <- %s" % (", ".join(vals), source(k)) for k, vals in cites.items()]
    L += ["numbers"] + _q_take(rows, 5, lambda rest: "  and %d more cited results" % len(rest))
    lin = ix.claim_lineage(o)
    # every cited result, the primary first (Y2); the decisions and checks behind them all come from lin
    data = [nodes[k] for k in dict.fromkeys([o.get("primary")] + list(cites) + list(o.get("evidence") or []))
            if k in nodes and nodes[k]["kind"] in _Q_DATA]
    if len(data) == 1:
        return L + _q_why_node(ix, data[0], SCREEN - len(L), lin)
    if data:
        return L + _q_why_results(ix, data, lin, SCREEN - len(L))
    return L + _q_behind(ix, lin, SCREEN - len(L))


def _q_runs(runs):
    """Run numbers as ranges: 4 to 9, 11."""
    out, runs = [], sorted(runs)
    i = 0
    while i < len(runs):
        j = i
        while j + 1 < len(runs) and runs[j + 1] == runs[j] + 1:
            j += 1
        out.append(str(runs[i]) if i == j else "%d to %d" % (runs[i], runs[j]))
        i = j + 1
    return _q_names(out, 4)


def q_why(st, ref):
    """Why a claim or a result says what it says: its numbers, the call, the data path, the choices, the checks."""
    ix = _qx(st)
    got, miss = _q_node_or_miss(ix, ref)
    if miss:
        return miss
    what, o, note = got
    head = [note] if note else []
    if what == "claim":
        return head + _q_why_claim(ix, o)
    if what == "check":
        return head + _q_why_check(ix, o)
    if what == "review":
        return head + _q_why_review(ix, o)
    if what == "column":
        return head + _q_trace_column(ix, o, SCREEN - len(head))
    return head + _q_why_node(ix, o, SCREEN - len(head)) if what == "node" else _q_miss(ref)


# ---------------------------------------------------------------- trace

def _q_trace_column(ix, col, budget):
    nodes = ix.nodes
    allc = ix.columns.get(col, [])
    carriers = [n for n in allc if n["current"]]
    dead = [n for n in allc if not n["current"]]
    if not allc:
        return _q_miss(col)
    cn = _qn(col)
    head = "column %s  (matched by name: wf records tables, not column-level lineage)" % cn

    def stat(n):
        c = next(c for c in n["digest"]["columns"] if c["name"] == col)
        s = "%s rows, %d nulls" % (format(n["digest"]["rows"], ","), c.get("nulls", 0))
        return s + (", min %s mean %s max %s" % (_g(c.get("min")), _g(c["mean"]), _g(c.get("max"))) if "mean" in c else ", %d distinct" % c.get("unique", 0))

    rows = [("  %-7s %-22s run %-2d %s" % ("born" if i == 0 else "carried", _qn(n["name"]) + (" (protected)" if n.get("protected") else ""), n["first_run"], stat(n)),
             _qn(n["name"])) for i, n in enumerate(carriers)]
    ck = {n["key"] for n in carriers}
    ends = {}
    for k in sorted({x for c in ck for x in ix.children.get(c, ())} - ck, key=lambda k: nodes[k]["first_seq"]):
        x = nodes[k]  # where the name stops, say what comes out instead, so the next hop is one query away
        if not x["current"] or x["kind"] != "step":
            continue
        dg = x.get("digest") or {}
        if dg.get("type") == "table":
            had = {c["name"] for i in x["inputs"] if i["key"] in nodes for c in ((nodes[i["key"]].get("digest") or {}).get("columns") or [])}
            what = "table; new columns: " + (_q_names([_qn(c["name"]) for c in dg.get("columns") or [] if c["name"] not in had], 8) or "none")
        elif dg.get("type") == "record" and isinstance(dg.get("value"), dict):
            fl = [k2 for k2, v in dg["value"].items() if isinstance(v, float)][:3] or list(dg["value"])[:3]
            what = "record: " + ", ".join(map(_qn, fl)) + (", ..." if len(dg["value"]) > 3 else "")
        else:
            what = _qn(dg.get("type", "?"))
        ends.setdefault(((x.get("fn") or x["name"]), what), []).append(_qn(x["name"]))
    end_rows = [("  ends at %s (%s)" % (_q_names(names, 4), what), _q_names(names, 4)) for (_fn, what), names in ends.items()]
    end_rows = _q_take(end_rows, 4, lambda rest: ("  ends at %d more: %s" % (len(rest), _q_names([nm for _r, nm in rest], 4)), None))
    tail = []
    used = list(dict.fromkeys(_qn(x.get("fn") or x["name"]) for x in ix.st["nodes"].values()
                              if x["current"] and x["kind"] == "step" and _q_names_col(ix, x.get("src"), col)))
    if used:
        tail.append("  named in the code of: " + _q_names(used, 10))
    cells = ["[%d] %s" % (c["i"], _qn(c["title"])) for c in ix.st.get("cells", []) if _q_names_col(ix, c.get("src"), col)]
    if cells:
        tail.append("  named in cells: " + _q_names(cells, 8))
    decs = [_qn(d["name"]) for d in nodes.values() if d["kind"] == "decision" and d["current"] and _q_json_names(d.get("value"), col)]
    if decs:
        tail.append("  named in decisions: " + _q_names(decs, 8))
    if carriers:
        cl = ix.claims_on(carriers[0]["key"])
        if cl:
            tail.append("  claims downstream of where it is born: " + _q_names(("%s (%s)" % (_qn(c["name"]), c["tag"]) for c in cl), 6))
    if dead:
        tail.append("  also in dead ends: " + _q_names((ix.vname(n) for n in dead), 6))
    room = max(2, budget - 1 - len(end_rows) - len(tail))
    rows = _q_take(rows, room, lambda rest: ("  carried by %d more: %s  (all: wf find --col %s)" % (
        len(rest), _q_names([nm for _r, nm in rest], 6), cn), None))
    return [head] + [r for r, _n in rows] + [r for r, _n in end_rows] + tail


def _q_version_block(ix, vs, i):
    """The lines for version i (0-based) of a name: what it was, what failed on it, and why it was replaced."""
    v, nodes = vs[i], ix.nodes
    L = ["  @%d %s  run %-2d %-10s %s" % (i + 1, _k8(v["key"]), v["first_run"], _q_status(v), _heads(v, 3))]
    if v["kind"] == "decision":
        if v.get("why"):
            L.append("       why: " + _qs(v["why"], 120))
    bad = ["       %s %s: %s" % ("failed" if c["blocking"] else "flagged", _qn(c["name"]), _qd(c.get("detail") or "")) for c in ix.checks_on({v["key"]}) if not c["ok"]]
    L += _q_take(bad, 2, lambda rest: "       and %d more failing: wf show %s" % (len(rest), ix.vname(v)))
    if v["current"]:
        return L
    r = nodes.get(v.get("superseded_by"))
    if r is None:
        alive = v.get("alive") or []
        if alive and alive[-1][1] is not None:  # its slot was emptied: that part of the script is gone
            L.append("       removed from the script in run %d" % ix.run_at(alive[-1][1] + 1))
            return L
        r = vs[i + 1] if i + 1 < len(vs) else None  # a ledger without membership: the next version replaced it
        if r is None:
            return L
    by = "" if ix.vno.get(r["key"]) == i + 2 else " by @%d" % ix.vno.get(r["key"], 0)
    if v["kind"] == "decision":
        L.append("       replaced%s: %s" % (by, "; ".join(_q_causes(ix, v, r))))
        pairs = _q_revision_pairs(ix, v, r)
        if pairs:
            L.append("       effect: " + "; ".join("%s %s" % (_qn(x["name"]), "; ".join(_q_effect(x, y, 2))) for x, y in pairs[:2])
                     + ("; and %d more result%s moved" % (len(pairs) - 2, "" if len(pairs) == 3 else "s") if len(pairs) > 2 else ""))
        return L
    L.append("       replaced%s because: %s" % (by, "; ".join(_q_causes(ix, v, r)[:4])))
    if v["kind"] == "step":
        L.append("       effect: " + "; ".join(_q_effect(v, r, 3)))
    return L


def _q_trace_node(ix, o, budget):
    nodes = ix.nodes
    vs = ix.versions(o["name"])
    t = ix.vno[o["key"]] - 1
    foot = []
    if o["kind"] == "step":
        foot.append("data path: " + _q_chain(_qn(nodes[k]["name"]) for k in _q_path(ix, o["key"])))
    cons = [_qn(x["name"]) for x in ix.consumers(o["key"])]
    if cons:
        foot.append(("goes into: " if o["kind"] == "decision" else "feeds: ") + _q_names(cons, 10))
    evd = [_qn(x["name"]) for x in nodes.values() if x["current"] and x["kind"] == "decision" and o["key"] in (x.get("evidence") or [])]
    if evd:
        foot.append("evidence for: " + _q_names(evd, 6))
    cl = ix.claims_on(o["key"])
    if cl:
        foot.append("claims that rest on it: " + _q_names(("%s (%s)" % (_qn(c["name"]), c["tag"]) for c in cl), 6))
    dead = sum(1 for v in vs if not v["current"])
    head = "%s: %d version%s%s" % (_qn(o["name"]), len(vs), "" if len(vs) == 1 else "s",
                                   ", %d dead end%s" % (dead, "" if dead == 1 else "s") if o["kind"] in _Q_DATA and len(vs) > 1 else "")
    room = max(3, budget - 1 - len(foot))
    blocks = {}

    def block(j):
        if j not in blocks:
            blocks[j] = _q_version_block(ix, vs, j)
        return blocks[j]

    if len(vs) <= 12 and sum(len(block(j)) for j in range(len(vs))) <= room:
        body = [l for j in range(len(vs)) for l in block(j)]
    else:  # one screen: the addressed (or latest) version, the first, and as many neighbours as fit; the rest summarized
        shown, used, reserve = {t}, len(block(t)), 2
        order = [0] + [j for d in range(1, len(vs)) for j in (t - d, t + d) if 0 <= j < len(vs)]
        for j in order:
            if j in shown:
                continue
            if used + len(block(j)) + reserve > room:
                if j == 0:
                    continue
                break
            shown.add(j)
            used += len(block(j))
        body, j = [], 0
        while j < len(vs):
            if j in shown:
                body += block(j)
                j += 1
                continue
            g = j
            while j < len(vs) and j not in shown:
                j += 1
            why = Counter()
            for x in range(max(g, j - 40), j):  # the causes of at most 40 of them
                v = vs[x]
                r = nodes.get(v.get("superseded_by"))
                if not v["current"] and r is not None:
                    why.update(set(_q_causes(ix, v, r)[:2]))
            body.append("  ... @%d%s: %d version%s not shown%s; one at a time: wf trace %s@%d" % (
                g + 1, "" if j - g == 1 else " to @%d" % j, j - g, "" if j - g == 1 else "s",
                "; causes: " + "; ".join("%s (%d)" % kv for kv in why.most_common(3)) if why else "", _qn(o["name"]), g + 1))
    return [head] + body + foot


def q_trace(st, ref):
    """The story of one thing over time: every version, why each was replaced, what it feeds, which claims rest on it."""
    ix = _qx(st)
    got, miss = _q_node_or_miss(ix, ref)
    if miss:
        return miss
    what, o, note = got
    head = [note] if note else []
    nodes = ix.nodes
    if what == "column":
        return head + _q_trace_column(ix, o, SCREEN - len(head))
    if what == "claim":
        fresh, reused = ix.claim_runs(o["name"])
        return head + ["claim %s  [%s]  run %d%s cites: %s" % (
            _qn(o["name"]), o["tag"], fresh if fresh is not None else o["run"], "" if not reused else " (reused from cache in run%s %s)" % (
                "" if len(reused) == 1 else "s", _q_runs(reused)),
            _q_names(sorted({ix.vname(nodes[k]) for k in o["evidence"] if k in nodes}), 10)),
            "next: wf why claim:%s" % _qn(o["name"])]
    if what == "check":
        return head + _q_why_check(ix, o)
    if what == "review":
        return head + _q_why_review(ix, o)
    if what != "node":
        return _q_miss(ref)
    if ref not in ix.columns:
        return head + _q_trace_node(ix, o, SCREEN - len(head))
    # the same word is also a column: answer both readings, and say on the first line that the second is by name (rule 5)
    room = SCREEN - 1 - len(head)
    col = _q_trace_column(ix, ref, room)
    node = _q_trace_node(ix, o, room)
    if len(node) + len(col) + 1 > room:
        cb = max(8, room - 1 - len(node))
        node = _q_trace_node(ix, o, room - 1 - min(cb, len(col)))
        col = _q_trace_column(ix, ref, room - 1 - len(node))
    return head + ["%s is a result (%s) and a column: both readings follow; the column reading is matched by name" % (_qn(ref), _qn(o["name"]))] + \
        node + [""] + col


# ---------------------------------------------------------------- diff

def q_diff(st, ra, rb):
    """Two versions side by side: what caused the difference, followed to the root, and what it did to the output."""
    ix = _qx(st)
    (ga, ma), (gb, mb) = _q_node_or_miss(ix, ra), _q_node_or_miss(ix, rb)
    if ma or mb:
        return ma or mb
    (wa, a, na), (wb, b, nb) = ga, gb
    if wa != "node" or wb != "node":
        return _q_miss(ra if wa != "node" else rb)
    L = [x for x in dict.fromkeys((na, nb)) if x]
    L.append("%s %s (run %d)  vs  %s %s (run %d)" % (ix.vname(a), _k8(a["key"]), a["first_run"], ix.vname(b), _k8(b["key"]), b["first_run"]))
    if a is b:
        return L + ["the same node: nothing differs"]
    cs = _q_causes(ix, a, b)
    L.append("cause: " + "; ".join(cs[:6]) + (" and %d more" % (len(cs) - 6) if len(cs) > 6 else ""))
    L.append("effect: " + "; ".join(_q_effect(a, b, 8)))
    return L


# ---------------------------------------------------------------- lessons

def lessons(st, raw=False):
    """What this ledger has to teach, as contrasts with a cause and an effect. Computed, not written by a model.
    raw: the text stays exact, for JSON (--json, --export, graph); otherwise it is escaped and cut for a terminal."""
    if raw and not _QRAW[0]:
        with _qraw():
            return lessons(st)
    ix = _qx(st)
    nodes, out = ix.nodes, []
    for c in st["claims"]:
        if c.get("live") and c.get("kind", "finding") != "finding":
            out.append({"type": c["kind"], "title": "%s: %s" % (_qn(c["name"]), _qc(c["text"])), "lines": [], "ids": [k for k in c["evidence"] if k in nodes]})
    for c in st["checks"]:
        h = c["history"]
        for i in range(1, len(h)):
            if h[i - 1]["ok"] or not h[i]["ok"]:
                continue
            a, b = nodes.get(h[i - 1]["on"][0]), nodes.get(h[i]["on"][0])
            if not (a and b):
                continue
            if a is b:  # the subject is the same: a review, another input of the check moved, or the check itself changed
                pairs = [(nodes[x], nodes[y]) for x, y in zip(h[i - 1]["on"][1:], h[i]["on"][1:]) if x != y and x in nodes and y in nodes]
                cause = [s for x, y in pairs for s in _q_causes(ix, x, y)] or _q_review_cause(ix, c, a, h[i - 1], h[i]) or \
                    ["the check itself changed; %s did not" % _qn(a["name"])]
                ids = [a["key"]] + [k for p in pairs for k in (p[0]["key"], p[1]["key"])]
                eff = ["%s unchanged" % _qn(a["name"])]
            else:
                cause, ids, eff = _q_causes(ix, a, b), [a["key"], b["key"]], _q_effect(a, b, 3)
            out.append({"type": "fix", "title": "%s failed in run %d and passed in run %d" % (_qn(c["name"]), h[i - 1]["run"], h[i]["run"]),
                        "lines": ["cause: " + "; ".join(cause[:4]), "effect: " + "; ".join(eff),
                                  "before: %s  after: %s" % (_qd(h[i - 1].get("detail") or "-"), _qd(h[i].get("detail") or "-"))], "ids": ids})
    for d in st["decisions"]:
        for item in d["history"]:
            old, new = nodes.get(item.get("revises")), nodes.get(item["key"])
            if not (old and new):
                continue
            pairs = _q_revision_pairs(ix, old, new)
            eff = [("effect on %s: %s" % (_qn(x["name"]), "; ".join(_q_effect(x, y, 2))), _qn(x["name"])) for x, y in pairs]
            eff = [l for l, _n in _q_take(eff, 4, lambda rest: ("effect on %d more: %s" % (len(rest), _q_names([n for _l, n in rest], 6)), None))]
            out.append({"type": "revision", "title": "decision %s changed in run %d%s: %s -> %s" % (
                _qn(d["name"]), item["run"], " after %d results existed" % len(item["after_results"]) if item.get("after_results") else "",
                _q_val(old.get("value"), 40), _q_val(new.get("value"), 40)),
                "lines": (["why: " + _qd(item["why"])] if item.get("why") else []) + eff, "ids": [old["key"], new["key"]]})
    for g in st["counts"]["groups"]:
        if g["k"] < 2:
            continue
        keys = [k for k in g["keys"] if k in nodes]
        cur = [nodes[k] for k in keys if nodes[k]["current"]]
        pick = next((x for x in nodes.values() if x["kind"] == "decision" and x["current"] and set(x.get("evidence") or []) & set(keys)), None)
        rows = _q_take(["%s: %s" % (_qn(n["name"]), _heads(n, 3)) for n in cur], 5,
                       lambda rest: "and %d more in the script: wf find --group %s --status current" % (len(rest), _qn(g["group"])))
        out.append({"type": "selection", "title": "%s: %d tried, %d in the script now%s" % (
            _qn(g["group"]), g["k"], g["current"], "; chosen %s by decision %s" % (_q_val(pick["value"], 30), _qn(pick["name"])) if pick else ""),
            "lines": rows, "ids": keys + ([pick["key"]] if pick else [])})
    by_fn = {}  # replication (gap 23): the same function and equal non-data arguments, on different data; nothing looser
    for n in nodes.values():
        if n["kind"] == "step" and n["current"] and (n.get("digest") or {}).get("type") == "record" and n.get("tag"):
            by_fn.setdefault((n.get("fn"), ix.eff_args(n)), []).append(n)
    for (fn, _args), ns in by_fn.items():
        for a in [n for n in ns if n["tag"] == "exploratory"]:
            for b in [n for n in ns if n["tag"] == "confirmatory"]:
                da = [_qn(nodes[i["key"]]["name"]) for i in a["inputs"] if i["key"] in nodes and nodes[i["key"]]["kind"] in _Q_DATA]
                dbb = [_qn(nodes[i["key"]]["name"]) for i in b["inputs"] if i["key"] in nodes and nodes[i["key"]]["kind"] in _Q_DATA]
                out.append({"type": "replication", "title": "%s on %s (exploratory) vs %s on %s (confirmatory): same function %s and non-data arguments, different data" % (
                    _qn(a["name"]), ", ".join(da), _qn(b["name"]), ", ".join(dbb), _qn(fn)), "lines": ["; ".join(_q_effect(a, b, 6))], "ids": [a["key"], b["key"]]})
    for c in st["checks"]:
        if c.get("live") and not c["ok"]:
            out.append({"type": "open " + ("failure" if c["blocking"] else "flag"), "title": "%s on %s: %s" % (
                _qn(c["name"]), _qn(nodes[c["on"][0]]["name"]) if c["on"][0] in nodes else "?", _qd(c.get("detail") or "")), "lines": [],
                "ids": [k for k in c["on"] if k in nodes]})
    for c in st["checks"]:  # Y4: a check whose last outcome was a failure and that has since left the script
        if not c.get("live") and not c["ok"]:
            out.append({"type": "dropped", "title": "%s failed in run %d%s and is no longer in the script" % (
                _qn(c["name"]), c["run"], " (%s)" % _qd(c["detail"]) if c.get("detail") else ""), "lines": [],
                "ids": [k for k in c["on"] if k in nodes]})
    for b in st["counts"]["budgets"]:
        if b["peeks"] or b["used"] > b["budget"]:
            out.append({"type": "budget", "title": "protected %s used %d times against a budget of %d (%d peeks)" % (_qn(b["name"]), b["used"], b["budget"], b["peeks"]),
                        "lines": [], "ids": [b["key"]]})
    return out


def _q_review_cause(ix, c, subj, before, after):
    """Why a review check on an unchanged subject passed: the review recorded between the two evaluations, by its id."""
    if c.get("kind") != "review":
        return []
    keys = set(after.get("on") or []) | {subj["key"]}
    rv = [r for r in ix.st.get("reviews") or [] if r["key"] in keys and before["seq"] < r["seq"] < after["seq"]] or \
         [r for r in ix.st.get("reviews") or [] if r["key"] in keys and r["seq"] < after["seq"]][-1:]
    if not rv:
        return []
    r = rv[-1]
    return ["review:%d of %s: %s by %s%s" % (r["seq"], _qn(subj["name"]), _qn(r["verdict"]), _qn(r.get("by")),
                                             ": " + _qd(r["note"]) if r.get("note") else "")]


def _q_type_ok(x, typ):
    return not typ or x["type"] == typ or x["type"].startswith(typ + " ")


def q_lessons(st, typ=None):
    ls = [x for x in lessons(st) if _q_type_ok(x, typ)]
    L = ["lessons from %s (%d runs)%s" % (_qn(st["meta"]["script"]), len(st["runs"]), "" if not typ else ", type %s" % _qn(typ))]
    if not ls:
        return L + ["  nothing yet: no fix, revision, selection, replication, dropped check or open flag in this ledger" if not typ else "  no lesson of type %s" % _qn(typ)]
    room = SCREEN - 1
    cap = max(len(x["lines"]) for x in ls)
    while cap > 0 and sum(1 + min(len(x["lines"]), cap) for x in ls) > room:
        cap -= 1  # shorten the longest details first, then drop whole lessons
    shown, used = [], 0
    for x in ls:
        n = 1 + min(len(x["lines"]), cap)
        if used + n > room - (1 if len(shown) < len(ls) - 1 else 0):
            break
        shown.append(x)
        used += n
    for x in shown:
        L.append("%-11s %s" % (_qn(x["type"]), x["title"]))
        det = x["lines"] if len(x["lines"]) <= cap else x["lines"][:max(0, cap - 1)] + (["... %d more lines: wf lessons --json" % (len(x["lines"]) - cap + 1)] if cap else [])
        L += ["            " + l for l in det]
    rest = ls[len(shown):]
    if rest:
        L.append("... %d more lessons (%s); narrow with --type TYPE" % (len(rest), ", ".join("%s %d" % kv for kv in Counter(x["type"] for x in rest).most_common())))
    return L


def _q_export(st, script, path, typ=None):
    """Append this ledger's lessons to a shared file, one JSON line each, skipping any lesson already in it (gap 22).

    A lesson is the same lesson when its ledger, type, title and ids are equal. The file is locked while it is read
    and appended, so two exports at once neither interleave nor duplicate."""
    script = os.path.abspath(script)
    ledger = os.path.join(os.path.dirname(script), ".wf", "ledger.jsonl")
    recs = [{"type": x["type"], "title": x["title"], "lines": x["lines"], "ids": x["ids"], "script": script, "ledger": ledger}
            for x in lessons(st, raw=True) if _q_type_ok(x, typ)]
    ident = lambda r: (r.get("ledger"), r.get("type"), r.get("title"), tuple(r.get("ids") or ()))
    with open(path, "a+", encoding="utf-8") as f:
        try:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        except (ImportError, OSError):
            pass
        f.seek(0)
        text = f.read()
        have = set()
        for line in text.splitlines():
            try:
                have.add(ident(json.loads(line)))
            except (ValueError, TypeError, AttributeError):
                continue  # a torn or foreign line is left as it is
        new = []
        for r in recs:
            if ident(r) not in have:
                have.add(ident(r))
                new.append(r)
        if new:
            f.write(("\n" if text and not text.endswith("\n") else "") + "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in new))
            f.flush()
    return len(new), len(recs) - len(new)


# ---------------------------------------------------------------- find

def _q_narrow(hits, shown, more):
    """How to narrow a long list: the filters that split the hits, with their biggest values; then how to see more."""
    bits = []
    kinds = Counter(h[0] for h in hits)
    if len(kinds) > 1:
        bits.append("--kind " + ", ".join("%s (%d)" % kv for kv in kinds.most_common(3)))
    runs = Counter(h[2] for h in hits)
    if len(runs) > 1:
        bits.append("--run " + ", ".join("%s (%d)" % kv for kv in runs.most_common(2)))
    stems = Counter(re.sub(r"\d+$", "", h[1]) for h in hits)
    top = [(s, c) for s, c in stems.most_common(2) if s and c > 1] if len(stems) > 1 else []
    if top:
        bits.append("--name " + ", ".join("%s (%d)" % (_qn(s), c) for s, c in top))
    return "... %d more (%d match); narrow with %s; %s" % (len(hits) - shown, len(hits), " | ".join(bits) or "another filter", more)


FIND_LIMIT_HELP = ("list at most N hits. Without --all an answer stays one screen of %d lines: when more hits match than fit, it "
                   "lists %d and a last line saying how many more match and how to narrow" % (SCREEN, SCREEN - 1))
FIND_ALL_HELP = "no one-screen cut: list every hit, or the first N with --limit N"
FIND_FILTER_HELP = (
    ("kind", "result, ref, decision, count, check or claim"),
    ("name", "a name, or a pattern with * ? [ ]; a plain word matches every name that contains it"),
    ("status", "current, dead or error (results); pass, fail or flag (checks)"),
    ("tag", "a result's order tag: confirmatory or exploratory"),
    ("group", "the results of one group, as named in step(..., group=...)"),
    ("run", "what run number RUN first recorded"),
    ("col", "the tables that carry this column"),
    ("text", "text in a name, source, reason, value, parameter, warning, check detail or claim, case ignored"))


def _q_set(ix, flag, ref):
    """(the keys upstream (flag up) or downstream (down) of ref, a note or None), or (None, the answer saying why not).
    Upstream of a claim are the results it cites and everything they rest on; of a check, its subjects and theirs."""
    w, o, note = _q_resolve(ix, ref)
    if w == "node":
        return (ix.anc(o["key"]) if flag == "up" else ix.desc(o["key"])), note
    if w in ("claim", "check", "review"):
        idn = "claim:%s" % _qn(o["name"]) if w == "claim" else "check:%s" % _qn(o["name"]) if w == "check" else "review:%d" % o["seq"]
        if flag == "down":
            return None, _QMiss(["nothing is downstream of %s: nothing takes a %s as input; what it rests on: wf find --up %s" % (idn, w, idn)])
        if w == "claim":
            keys = o.get("evidence") or []
        elif w == "check":
            keys = o.get("on") or []
        else:
            keys = [o["key"]]
        return ix.lineage([k for k in keys if k in ix.nodes]), note
    if w == "range":
        return None, _q_node_or_miss(ix, ref)[1]
    if w == "column":
        return None, _QMiss(["%s is a column, not a node: wf find --col %s lists the tables that carry it" % (_qn(ref), _qn(ref))])
    return None, _q_miss(ref)


def q_find(st, kind=None, name=None, status=None, tag=None, group=None, run=None, col=None, text=None, up=None, down=None, limit=None,
           all_=False):
    """Filter on any mix of dimensions. One line per hit, one screen unless all_ (see FIND_LIMIT_HELP)."""
    import fnmatch
    if run is not None and not str(run).isdigit():
        return _QMiss(["--run takes a number, not '%s'" % _qn(run)])
    if limit is not None and (not str(limit).isdigit() or int(limit) < 1):
        return _QMiss(["--limit takes a number of 1 or more, not '%s'" % _qn(limit)])
    kind = {"step": "result", "decide": "decision"}.get(kind, kind)  # the ledger's event names work too
    if kind and kind not in ("result", "ref", "decision", "count", "check", "claim"):
        return _QMiss(["--kind is one of result, ref, decision, count, check, claim, not '%s'" % _qn(kind)])
    if status and status not in ("current", "dead", "error", "pass", "fail", "flag"):
        return _QMiss(["--status is one of current, dead, error (results) or pass, fail, flag (checks), not '%s'" % _qn(status)])
    groups = sorted({str(n["group"]) for n in st["nodes"].values() if n.get("group")})
    if group and group not in groups:
        return _QMiss(["no group is named '%s'; the groups are: %s" % (_qn(group), _qs(", ".join(groups) or "none", 200))])
    ix = _qx(st)
    nodes, hits, head = ix.nodes, [], []
    anc_of = desc_of = None
    for flag, ref in (("up", up), ("down", down)):
        if ref:
            got, note = _q_set(ix, flag, ref)
            if got is None:
                return note
            if note and note not in head:
                head.append(note)
            if flag == "up":
                anc_of = got
            else:
                desc_of = got
    cols = {n["key"] for n in ix.columns.get(col, [])} if col else None
    rx = re.compile(re.escape(text), re.I) if text else None
    pat = None if not name else name if any(c in name for c in "*?[") else "*" + name + "*"
    for k in st["order"]:
        n = nodes[k]
        stt = "error" if n.get("status") == "error" else "current" if n["current"] else "dead"
        if ((kind and _Q_KIND[n["kind"]] != kind) or (pat and not fnmatch.fnmatchcase(n["name"], pat))
                or (status and stt != status) or (tag and n.get("tag") != tag) or (group and n.get("group") != group) or (run and n["first_run"] != int(run))
                or (cols is not None and k not in cols) or (anc_of is not None and k not in anc_of) or (desc_of is not None and k not in desc_of)):
            continue
        if rx and not rx.search(" ".join(str(x) for x in (n["name"], n.get("fn"), n.get("src"), n.get("why"), n.get("location"), n.get("fingerprint"),
                                                           json.dumps(n.get("value"), default=str) if n["kind"] != "step" else "", json.dumps(n.get("params") or {}, default=str),
                                                           json.dumps(n.get("warnings") or [], default=str)))):
            continue
        hits.append((_Q_KIND[n["kind"]], n["name"], n["first_run"], "%-8s %-20s %s  run %-2d %-7s %s%s" % (
            _Q_KIND[n["kind"]], _qn(n["name"]), _k8(k), n["first_run"], stt, _heads(n, 2), "  [confirmatory]" if n.get("tag") == "confirmatory" else "")))
    if not (group or col or up or down or run or tag):
        for c in st["checks"]:
            stt = "pass" if c["ok"] else "fail" if c["blocking"] else "flag"
            hay = " ".join(str(x) for x in (c["name"], c.get("src"), c.get("detail"), c.get("note")))
            if c.get("live") and (kind in (None, "check")) and (not pat or fnmatch.fnmatchcase(c["name"], pat)) and (not status or status == stt) \
                    and (not rx or rx.search(hay)) and (kind == "check" or status in ("pass", "fail", "flag") or rx):
                hits.append(("check", c["name"], c["run"], "%-8s %-20s %-8s run %-2d %-7s %s" % (
                    "check", _qn(c["name"]), _qn(c["kind"]), c["run"], stt, _qd(c.get("detail") or ""))))
        for c in st["claims"]:
            hay = " ".join((c["name"], c["text"], c.get("kind", "")))
            if c.get("live") and (kind in (None, "claim")) and (not pat or fnmatch.fnmatchcase(c["name"], pat)) and (not status) \
                    and (not rx or rx.search(hay)) and (kind == "claim" or rx):
                r = ix.claim_runs(c["name"])[0]
                r = c["run"] if r is None else r
                hits.append(("claim", c["name"], r, "%-8s %-20s %-8s run %-2d %-12s %s" % (
                    "claim", _qn(c["name"]), _qn(c.get("kind", "finding")), r, c["tag"], _qs(c["text"], 90))))
    if not hits:
        return _QMiss(head + ["no match"])
    room = SCREEN - len(head)
    n, screen_cut = (min(int(limit), len(hits)) if limit else len(hits)), False
    if not all_ and (n > room or (n < len(hits) and n > room - 1)):
        n, screen_cut = room - 1, True  # one screen: the hits that fit and a line saying how many more
    if all_:
        more = "or raise --limit"
    elif screen_cut:
        more = "or add --all to list %s" % ("every one" if not limit or int(limit) >= len(hits) else "the first %s" % limit)
    else:
        more = "or raise --limit (one screen holds %d; more with --all)" % (room - 1)
    return head + [h[3] for h in hits[:n]] + ([_q_narrow(hits, n, more)] if len(hits) > n else [])


# ---------------------------------------------------------------- show

def q_show(st, ref, code=False):
    """One thing in full, still bounded (the source that --code adds is not cut, but it is escaped)."""
    ix = _qx(st)
    got, miss = _q_node_or_miss(ix, ref)
    if miss:
        return miss
    what, n, note = got
    if what != "node":
        return q_why(st, ref)
    L = ([note] if note else []) + ["%s %s %s  [%s]  run %d%s" % (_Q_KIND[n["kind"]], ix.vname(n), _qn(n["key"]), _q_status(n),
                                                                   n["first_run"], "  cell %d" % n["cell"] if n.get("cell") is not None else "")]
    if n["kind"] in ("decision", "count"):
        return L + _q_why_node(ix, n, SCREEN - len(L) + 1)[1:]
    L.append("call: " + _call(ix, n))
    dg = n.get("digest") or {}
    if n.get("status") == "error":
        L.append("FAILED: " + _qd(n.get("error") or ""))
    elif n["kind"] == "ref":
        L.append("out: %s; a step that takes it opens the data itself" % _heads(n))
    elif dg.get("type") == "table":
        L.append("out: table %s rows x %d columns, %d nulls" % (format(dg["rows"], ","), dg["cols"], dg["nulls"]))
        rows = [("  %-16s %-9s nulls %-4d %s" % (_qn(c["name"]), _qn(c.get("dtype", "")), c.get("nulls", 0), ("min %s mean %s max %s" % (_g(c.get("min")), _g(c["mean"]), _g(c.get("max"))))
                                                 if "mean" in c else "%d distinct" % c.get("unique", 0)), _qn(c["name"])) for c in dg.get("columns") or []]
        L += [r for r, _n in _q_take(rows, 14, lambda rest: ("  and %d more columns: %s" % (len(rest), _q_names([nm for _r, nm in rest], 8)), None))]
    elif dg.get("type") == "record" and isinstance(dg.get("value"), dict):
        items = list(dg["value"].items())
        L.append("out: " + ", ".join("%s=%s" % (_qn(k), _g(v) if not isinstance(v, str) else _qs(v, 80)) for k, v in items[:16]) + (" and %d more fields" % (len(items) - 16) if len(items) > 16 else ""))
    else:
        L.append("out: " + _qd(_summ(dg)) if dg else "out: ?")
    for w in (n.get("warnings") or [])[:3]:
        L.append("warning: " + _qs(w, 160))
    cks = [(("check %s: %s %s" % (_qn(c["name"]), "pass" if c["ok"] else "FAIL" if c["blocking"] else "flag", _qd(c.get("detail") or ""))).rstrip(), _qn(c["name"]))
           for c in ix.checks_on({n["key"]})]
    L += [r for r, _n in _q_take(cks, 8, lambda rest: ("and %d more checks: %s" % (len(rest), _q_names([nm for _r, nm in rest], 8)), None))]
    used = [_qn(x["name"]) for x in ix.consumers(n["key"])]
    if used:
        L.append("feeds: " + _q_names(used, 10))
    if n.get("tag"):
        L.append("order: %s, because %s" % (n["tag"], _qd(n["tag_why"])))
    if code:
        L += ["code:"] + ["  " + _qs(l.expandtabs(4), 0) for l in str(n.get("src") or "").splitlines()]
    return L


# ---------------------------------------------------------------- graph

def kg(st):
    """The whole graph as plain nodes and typed edges, for other tools. Derived on demand; never stored.
    Every edge is one of the ten types, and both its ends are nodes of the graph (S43). Its text is exact (JSON)."""
    with _qraw():
        return _q_kg(st)


def _q_kg(st):
    ix = _qx(st)
    nodes, N, E = ix.nodes, [], []

    def edge(t, a, b, **kw):
        E.append(dict({"type": t, "from": a, "to": b}, **kw))

    for k in st["order"]:
        n = nodes[k]
        N.append({"id": k, "kind": _Q_KIND[n["kind"]], "name": n["name"], "current": n["current"], "run": n["first_run"],
                  "tag": n.get("tag"), "summary": _heads(n, 3)})
        for i in n.get("inputs") or []:
            if i["key"] in nodes:
                edge("decides" if nodes[i["key"]]["kind"] == "decision" else "input", i["key"], k, arg=i["arg"])
        for e in n.get("evidence") or []:
            if e in nodes:
                edge("evidence", e, k)
        if n.get("revises") in nodes:
            edge("revises", k, n["revises"])
        for x in n.get("keys") or []:
            if x in nodes:
                edge("counts", k, x)
    for vs in ix.by_name.values():
        for a, b in zip(vs, vs[1:]):
            if a["kind"] == b["kind"] and a["kind"] != "decision":  # a decision's versions are linked by revises
                edge("supersedes", b["key"], a["key"])
    for r in st.get("reviews") or []:
        N.append({"id": "review:%d" % r["seq"], "kind": "review", "name": r.get("name"), "current": bool(r.get("valid")), "run": ix.run_at(r["seq"]),
                  "tag": r["verdict"], "summary": "%s by %s%s" % (r["verdict"], r.get("by"), ": " + r["note"] if r.get("note") else "")})
        if r["key"] in nodes:
            edge("reviews", "review:%d" % r["seq"], r["key"], verdict=r["verdict"], by=r.get("by"))
    for c in st["claims"]:
        if c.get("live"):
            N.append({"id": "claim:" + c["name"], "kind": "claim", "name": c["name"], "current": True, "run": c["run"], "tag": c["tag"], "summary": c["text"][:120]})
            seen = set()
            for p in c["parts"]:
                if "key" in p and p["key"] in nodes and (p["key"], p.get("path")) not in seen:
                    seen.add((p["key"], p.get("path")))
                    edge("cites", "claim:" + c["name"], p["key"], field=p.get("path"), value=p["t"])
    for c in st["checks"]:
        if c.get("live"):
            N.append({"id": "check:" + c["name"], "kind": "check", "name": c["name"], "current": True, "run": c["run"], "tag": c["kind"],
                      "summary": ("pass" if c["ok"] else "fail" if c["blocking"] else "flag") + (": " + c["detail"] if c.get("detail") else "")})
            for k in dict.fromkeys(c["on"]):
                if k in nodes:
                    edge("checks", "check:" + c["name"], k)
    for x in lessons(st):
        if x["type"] == "replication":
            edge("replicates", x["ids"][1], x["ids"][0])
    return {"edge_types": list(EDGE_TYPES), "nodes": N, "edges": E}


def ask_samples(st):
    """Ready answers for the monitor's Ask view: exactly the text an agent would read."""
    if not st["runs"]:
        return []
    ix = _qx(st)
    out = [("wf lessons", q_lessons(st))]
    for c in [c for c in st["claims"] if c.get("live")][:5]:
        ref = c["name"] if c["name"] not in ix.by_name else "claim:" + c["name"]  # a bare name that is also a result asks for the result
        out.append(("wf why " + _qn(ref), q_why(st, ref)))
    multi = [n for n, vs in ix.by_name.items() if len(vs) > 1]
    for n in multi[:4]:
        out.append(("wf trace " + _qn(n), q_trace(st, n)))
    cols = sorted(ix.columns.items(), key=lambda kv: -len([n for n in kv[1] if n["current"]]))
    for c, _ in cols[:5]:
        out.append(("wf trace " + _qn(c), q_trace(st, c)))
    out += [("wf find --status dead", q_find(st, status="dead")), ("wf find --status flag", q_find(st, status="flag")),
            ("wf find --tag confirmatory", q_find(st, tag="confirmatory"))]
    if multi:
        out.append(("wf diff %s@1 %s@2" % (_qn(multi[0]), _qn(multi[0])), q_diff(st, multi[0] + "@1", multi[0] + "@2")))
    return [{"q": q, "out": "\n".join(_q_screen(l))} for q, l in out]


# ---------------------------------------------------------------- commands

def _q_screen(lines):
    """Rule 1, as a last resort behind the per-answer fitting: never more than one screen of text. Every line is
    escaped once more (base.tty, no cut: escaping is idempotent), so no line can hold a newline or a control character
    that a formatter above let through, and the count of items is the count of printed lines."""
    lines = type(lines)(tty(l, 0) for l in lines)
    if len(lines) <= SCREEN:
        return lines
    return type(lines)(lines[:SCREEN - 1] + ["... %d more lines cut to fit one screen: ask about one part (wf show NAME, wf trace NAME@N, wf find ...)"
                                             % (len(lines) - SCREEN + 1)])


def _q_answer(lines, screen=True, cut=True):
    """Print an answer. screen: escaped lines (as _q_screen), and cut to one screen unless cut is False.
    JSON (screen False) is printed as it is: json.dumps already escapes every control character."""
    if screen:
        lines = _q_screen(lines) if cut else type(lines)(tty(l, 0) for l in lines)
    print("\n".join(lines))
    return 1 if isinstance(lines, _QMiss) else 0


@command("why", "why a claim or result says what it says", arg("script"), arg("ref"))
def cmd_why(a):
    return _q_answer(q_why(load_state(os.path.abspath(a.script)), a.ref))


@command("trace", "the story of a result, a decision or a column over time (NAME@N: around version N)", arg("script"), arg("ref"))
def cmd_trace(a):
    return _q_answer(q_trace(load_state(os.path.abspath(a.script)), a.ref))


@command("show", "one result in full", arg("script"), arg("ref"),
         arg("--code", action="store_true", help="also print its source, uncut"))
def cmd_show(a):
    return _q_answer(q_show(load_state(os.path.abspath(a.script)), a.ref, a.code), cut=not a.code)


@command("diff", "two versions: what caused the difference and what it did", arg("script"), arg("a"), arg("b"))
def cmd_diff(a):
    return _q_answer(q_diff(load_state(os.path.abspath(a.script)), a.a, a.b))


@command("lessons", "fixes, revisions, selections, replications, dropped checks and open flags, with cause and effect",
         arg("script"), arg("--json", action="store_true", help="one JSON object per lesson, one per line"), arg("--type", default=None, help="only lessons of this type (open: flags and failures; dropped: failing checks that left the script)"),
         arg("--export", default=None, metavar="FILE", help="append the lessons to a shared JSON-lines file, skipping those already in it"))
def cmd_lessons(a):
    st = load_state(os.path.abspath(a.script))
    if a.export:
        try:
            new, had = _q_export(st, a.script, a.export, a.type)
        except OSError as ex:
            print(tty("cannot write %s: %s" % (a.export, ex), 400))
            return 1
        print("%d lesson%s appended to %s; %d already in it" % (new, "" if new == 1 else "s", tty(a.export, 200), had))
        return 0
    if a.json:
        return _q_answer([json.dumps(x) for x in lessons(st, raw=True) if _q_type_ok(x, a.type)], screen=False)
    return _q_answer(q_lessons(st, a.type))


@command("find", "filter results, refs, decisions, checks and claims on any mix of dimensions", arg("script"),
         *[arg("--" + f, help=h) for f, h in FIND_FILTER_HELP],
         arg("--up", help="only what X rests on (a claim: the results it cites and everything upstream of them)", metavar="X"),
         arg("--down", help="only what rests on X", metavar="X"),
         arg("--limit", default=None, metavar="N", help=FIND_LIMIT_HELP), arg("--all", action="store_true", help=FIND_ALL_HELP))
def cmd_find(a):
    st = load_state(os.path.abspath(a.script))
    return _q_answer(q_find(st, a.kind, a.name, a.status, a.tag, a.group, a.run, a.col, a.text, a.up, a.down, a.limit, a.all), cut=not a.all)


@command("graph", "the whole graph as JSON nodes and typed edges", arg("script"))
def cmd_graph(a):
    return _q_answer([json.dumps(kg(load_state(os.path.abspath(a.script))), separators=(",", ":"))], screen=False)
````
<!-- wf:end -->

### `wf/export.py`

<!-- wf:file wf/export.py -->
````python
"""Notebook export: a standalone notebook that recomputes a claim, a result or the whole script with no agent and
without wf (I12), and says for each result whether it matches the recorded run.

The layout is contracts/README.md section 10. The page builds the same notebook in JavaScript (buildNotebook,
sliceCells, nbLines and fmtUTC in monitor.template.html), so every rule here is written to match it exactly (S36).
The texts Python derives (a cell's source without its wf imports, the "Recorded with overrides" and "Files this
notebook needs beside it" lines) come from the island (island.load_state), which the page copies as they are.
js_json and strip_wf_imports live in island.py, which comes first in the import order; they are named here as well.
"""
import json, math, os, re, sys, time

from .base import WfError, _parse_sets, arg, command, tty
from .island import js_json, load_state, strip_wf_imports  # noqa: F401  export.js_json, export.strip_wf_imports

_NB_RUN = "It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n"
# The page strips a comment with /#.*$/ and finds registrations with /(^|[^\w.])register_(digester|serializer)\s*\(/.
# These are the same patterns in Python terms: JavaScript's "." stops at \n \r    , its \w is ASCII, and
# its \s is the class spelled out below.
_EX_COMMENT = re.compile("#[^\n\r  ]*\\Z")
_EX_REGISTERS = re.compile("(^|[^A-Za-z0-9_.])register_(digester|serializer)"
                           "[\t\n\v\f\r    -     　﻿]*\\(")


def cell_closure(cells, start):
    """The cells in start and every cell they depend on, transitively, sorted."""
    need = set(start)
    grew = True
    while grew:
        grew = False
        for i in list(need):
            for j in cells[i].get("deps") or []:
                if j not in need:
                    need.add(j)
                    grew = True
    return sorted(need)


def _ex_registers(c):
    """A cell registers when a line of it, comment removed, calls register_digester or register_serializer."""
    return any(_EX_REGISTERS.search(_EX_COMMENT.sub("", line, count=1)) for line in str(c.get("src") or "").split("\n"))


def slice_cells(cells, start):
    """The cells a notebook for the result or claim in cell `start` holds (contracts/README.md section 10, step 4)."""
    need = set(cell_closure(cells, [start] + [c["i"] for c in cells if _ex_registers(c)]))
    grew = True
    while grew:  # a cell whose bindings name analysis cannot see may be needed by any later included cell
        grew = False
        last = max(need)
        for c in cells:
            if c.get("warnings") and c["i"] < last and c["i"] not in need:
                need.update(cell_closure(cells, [c["i"]]))
                grew = True
    return sorted(need)


def local_files(st, need):
    """The local module files the included cells import (island cells[].local), in first-use order."""
    out = []
    for i in need:
        for f in st["cells"][i].get("local") or []:
            if f not in out:
                out.append(f)
    return out


def nb_lines(src):
    """A notebook source list: split on \\n only, each piece but the last keeps its \\n, an empty last piece dropped."""
    p = str(src).split("\n")
    out = [x + "\n" for x in p[:-1]] + [p[-1]]
    return out[:-1] if out[-1] == "" else out


def fmt_utc(ts):
    """A ledger timestamp as YYYY-MM-DD HH:MM UTC, truncated to the millisecond first, as JavaScript's Date does."""
    try:
        return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(math.trunc(float(ts) * 1000) // 1000))
    except (TypeError, ValueError, OverflowError, OSError):
        return str(ts)


def export_target(st, target):
    """(label, cell) for a target: a live claim (or claim:<name>), a current result by key, name or variable, or '*'
    for the whole script (cell None). A bare name means the latest current result of that name."""
    t = str(target)
    if t == "*":
        if st["cells"] and st["runs"]:
            return "the whole script", None
        raise WfError("export: nothing to export yet: run the script first")
    name = t[len("claim:"):] if t.startswith("claim:") else t
    for c in st["claims"]:
        if c["name"] == name and c.get("live") and c.get("cell") is not None:
            return c["name"], c["cell"]
    if not t.startswith("claim:"):
        steps = [n for n in st["nodes"].values() if n.get("kind") == "step" and n.get("current") and n.get("cell") is not None]
        for hit in ([n for n in steps if n["key"] == t], [n for n in steps if n["name"] == t],
                    [n for n in steps if n.get("var") == t]):
            if hit:
                n = max(hit, key=lambda x: x["first_seq"])
                return n["name"], n["cell"]
    raise WfError("export: '%s' is not a live claim or a current result of the script. A target is a claim name, "
                  "a result's name, key or variable, or '*' for the whole script." % t)


def cells_gone(st):
    """True when a cell index the island records (a current node's or a live claim's cell, or a cell event of the
    last run) is beyond the script's current cells: cells were removed since the last run (the page's cellsGone)."""
    n = len(st["cells"])
    idx = [x.get("cell") for x in st["nodes"].values() if x.get("current")]
    idx += [c.get("cell") for c in st["claims"] if c.get("live")]
    last = st["runs"][-1]["run"] if st["runs"] else None
    idx += [e.get("i") for e in st.get("events") or () if e.get("t") == "cell" and e.get("run") == last]
    return any(type(i) is int and i >= n for i in idx)


def build_notebook(st, target, overrides=None):
    """The notebook for target, as a dict (contracts/README.md section 10). Raises WfError for an unknown target.

    The recorded run's own overrides (island.frozen.overrides) are the notebook's baseline, as that run used them;
    `overrides` are what-if additions on top of them."""
    overrides = dict(overrides or {})
    if st["runs"] and cells_gone(st):
        raise WfError("export: the script lost cells since the last run: rerun it before exporting")
    label, cell = export_target(st, target)
    cells, nodes = st["cells"], st["nodes"]
    need = [c["i"] for c in cells] if cell is None else slice_cells(cells, cell)
    lines = st["export"]["lines"]  # the island's texts: the page copies the same ones
    expected = {}
    for i in need:
        for s in cells[i].get("steps") or []:
            n = nodes.get(s["key"])
            if n is not None:
                expected.setdefault(s["name"], []).append(
                    {"occ": s["occ"], "out": n.get("out"), "digest": n.get("digest"), "seed": n.get("seed")})
    last = st["runs"][-1]
    md = ["# Rerun: %s\n" % label, "\n",
          "Exported from the wf ledger of `%s` (run %s, %s).\n" % (st["meta"]["script"], last["run"], fmt_utc(last["ts"])), "\n"]
    if cell is None:
        md.append("This notebook holds all %d of the script's cells. " % len(cells) + _NB_RUN)
    else:
        md += ["This notebook holds %d of the script's %d cells: the ones `%s` depends on. " % (len(need), len(cells), label),
               _NB_RUN]
    if lines["recorded"]:
        md += ["\n", lines["recorded"]]
    if overrides:
        md += ["\n", "**Overrides in effect:** `%s`. Results downstream of them are expected to differ, and the claims keep "
                     "their original wording.\n" % js_json(overrides)]
    local = local_files(st, need)
    if local:
        md += ["\n", lines["files"].replace("%s", ", ".join("`%s`" % f for f in local), 1)]
    payload = json.dumps({"expected": expected, "frozen": st["frozen"], "overrides": overrides}, separators=(",", ":"),
                         ensure_ascii=False)

    def code(src):
        return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": nb_lines(src)}

    nb_cells = [{"cell_type": "markdown", "metadata": {}, "source": md}, code(st["export"]["shim"]),
                code("_WF.update(json.loads(%s))" % json.dumps(payload, ensure_ascii=False))]
    nb_cells += [code("# %% " + (cells[i]["title"] or "cell %d" % i) + "\n" + cells[i].get("nb_src", cells[i]["src"]))
                 for i in need]
    nb_cells.append(code("wf_report()"))
    return {"cells": nb_cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                             "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}


@command("export", "write a standalone notebook for a claim, a result, or the whole script (--target '*')", arg("script"),
         arg("--target", required=True, help="a claim name, a result's name, key or variable, or '*' for the whole script"),
         arg("-o", "--out", required=True, help="the notebook file to write"),
         arg("--set", action="append", metavar="NAME=JSON", help="override a decision in the notebook, as exec --set does"))
def cmd_export(a):
    path = os.path.abspath(a.script)
    if not os.path.exists(path):
        print("wf export: no script at %s" % tty(a.script, 200), file=sys.stderr)
        return 1
    folder = os.path.dirname(os.path.abspath(a.out))
    if not os.path.isdir(folder):
        print("wf export: the folder %s does not exist" % tty(folder, 200), file=sys.stderr)
        return 1
    st = load_state(path)
    try:
        nb = build_notebook(st, a.target, _parse_sets(a.set))
    except WfError as ex:
        print("wf %s" % tty(ex, 300), file=sys.stderr)
        return 1
    try:  # a lone surrogate in a recorded name is written as its JSON escape, not refused
        with open(a.out, "w", encoding="utf-8", errors="backslashreplace") as f:
            json.dump(nb, f, indent=1, ensure_ascii=False)
    except OSError as ex:
        print("wf export: cannot write %s: %s" % (tty(a.out, 200), ex.strerror or ex), file=sys.stderr)
        return 1
    print("%s: %d cells, %d of the script's %d" % (tty(a.out, 200), len(nb["cells"]), len(nb["cells"]) - 4, len(st["cells"])))
    _label, cell = export_target(st, a.target)
    for f in local_files(st, [c["i"] for c in st["cells"]] if cell is None else slice_cells(st["cells"], cell)):
        print("  warning: the notebook imports %s from the script's folder; copy it beside the notebook" % tty(f, 120))
    return 0
````
<!-- wf:end -->

### `wf/monitor.py`

<!-- wf:file wf/monitor.py -->
````python
"""The monitor: one HTML file rebuilt from the ledger. The page reads the island and never writes to disk (I9, I11)."""
import json, os

from .base import arg, command
from .island import load_state
from .query import ask_samples

_TEMPLATE_INLINE = None  # the single-file build (tools/package.py) sets this to the template's text


def _template():
    if _TEMPLATE_INLINE is not None:
        return _TEMPLATE_INLINE
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "monitor.template.html"), encoding="utf-8") as f:
        return f.read()


def build_island(script_path):
    """The page's data island: the derived state plus ready query answers for the Ask view."""
    st = load_state(script_path)
    st["ask"] = ask_samples(st)
    return st


def render(island):
    """The monitor page for an island: the template with the island embedded as JSON.

    Every "<" in the JSON is written as \\u003c (gap 12). A "<" can only occur inside a JSON string, where the escape
    means the same character, so no name, note or output can close the script element or open a comment in it.
    """
    data = json.dumps(island, allow_nan=False, default=str, separators=(",", ":")).replace("<", "\\u003c")
    return _template().replace("/*WF_DATA*/{}", data, 1)


def view(script_path, out=None, live=False):
    """Rebuild monitor.html beside the script (or at out) from the ledger. Returns its path."""
    st = build_island(script_path)
    st["meta"]["live"] = bool(live)
    out = out or os.path.join(os.path.dirname(os.path.abspath(script_path)), "monitor.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(st))
    return out


@command("view", "rebuild the HTML monitor from the ledger", arg("script"))
def cmd_view(a):
    print(os.path.relpath(view(os.path.abspath(a.script)), os.getcwd()))
    return 0
````
<!-- wf:end -->

### `wf/kernel.py`

<!-- wf:file wf/kernel.py -->
````python
"""The kernel: the verbs, the cache, and the runner that executes a script cell by cell."""
import ast, contextlib, copy, functools, hashlib, inspect, io, itertools, json, linecache, os, pickle, platform, re, \
    string, sys, textwrap, time, traceback, types, warnings

from .base import VERBS, VERSION, WfError, _parse_sets, arg, command, tty
from .cells import call_targets, read_script, script_cells, split_cells, static_plan
from .core import (_SERIALIZERS, _canon, _j, _key, _ser_for, _ser_label, _sha, chash, digest, file_fingerprint, override_like,
                   register_digester, register_serializer, render_claim, seed_all, seed_from, verdict, view_of)
from .derive import _anc_closure, _family, _summ, recheck
from .island import js_json, load_state
from .ledger import (CHECK_KINDS, CLAIM_KINDS, EVENT_TYPES, NO_RESULT, S, LockBusy, _ledger_close, _cpath, _lock_take,
                     _log, _open, _lock_drop)
from .monitor import view

_KRUN = {"sites": {}, "site_n": {}, "pos": {}, "mod": {}, "gl": {}, "arrow": None, "prefixes": None,
         "own": None}  # per-process scratch
_ISSUED = {}   # id(handle) -> (handle, record): every Handle the kernel issued in this process (I3)


class Handle:
    """A recorded result. `.value` loads a fresh copy; `.d` is the small view checks and claims see.

    The verbs accept only a Handle the kernel issued in this process, and read its key, kind, value and digest from
    the kernel's own record of the issue, never from the object: a Handle built or changed by the script proves nothing.
    """

    def __init__(self, key, name, kind, out, dg, inputs=(), protected=None, group=None, val=None):
        self.key, self.name, self.kind, self.out, self._dg = key, name, kind, out, dg
        self.inputs, self.protected, self.group, self._val = list(inputs), protected, group, val

    @property
    def value(self):
        r = _hrec(self)
        if r is None:
            raise WfError("this Handle was not issued by wf in this run; use the handle a verb returned")
        if r["kind"] == "ref":
            return r["val"]  # the location: the step opens the data itself
        if r["kind"] != "step":
            return copy.deepcopy(r["val"])
        if r["protected"] and not S.in_step:
            _log("peek", key=r["key"], name=r["name"])
        return _cache_load(r["key"])

    @property
    def digest(self):
        r = _hrec(self)
        return copy.deepcopy(r["digest"] if r is not None else self._dg)

    @property
    def d(self):
        return view_of(self.digest)

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):  # a handle is a reference to a recorded result: copies of the data keep it as it is
        return self

    def __repr__(self):
        return "<%s %s %s: %s>" % (self.kind, self.name, self.key, _summ(self.digest or {}))


def _issue(key, name, kind, out, dg, inputs=(), protected=None, group=None, val=None):
    """A new Handle, registered as issued by the kernel. The record keeps what the verbs read."""
    h = Handle(key, name, kind, out, None, inputs, copy.deepcopy(protected), group, None)
    _ISSUED[id(h)] = (h, {"key": key, "name": name, "kind": kind, "out": out, "digest": dg, "inputs": list(inputs),
                          "protected": protected, "group": group, "val": val})
    return h


def _hrec(h):
    """The kernel's record of a Handle it issued in this process, or None (built by the script, or a subclass)."""
    if type(h) is not Handle:
        return None
    ent = _ISSUED.get(id(h))
    return ent[1] if ent is not None and ent[0] is h else None


def _hview(r):
    """A private copy of the view of a recorded result, from the digest the ledger holds for its key."""
    e = S.idx.get(r["key"])
    return view_of(copy.deepcopy(e["digest"] if e is not None and isinstance(e.get("digest"), dict) else r["digest"]))


def _what(x):
    return "a Handle that wf did not issue in this run" if isinstance(x, Handle) else "a %s" % type(x).__name__


# ---------------------------------------------------------------- cache: serializers (contracts section 7)

def _have_arrow():
    if _KRUN["arrow"] is None:
        try:
            import pyarrow  # noqa: F401
            _KRUN["arrow"] = True
        except Exception:
            _KRUN["arrow"] = False
    return _KRUN["arrow"]


def _cache_write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _cache_store(key, out, oh):
    """Write a result to the cache and return its serializer: a registered one, parquet for a table whose round
    trip keeps its content hash, or pickle."""
    reg = _ser_for(out)
    if reg is not None:
        label = _ser_label(reg[0])
        _cache_write(_cpath(key, label), reg[1](out))
        return label
    pd = sys.modules.get("pandas")
    if pd is not None and isinstance(out, pd.DataFrame) and _have_arrow():
        path = _cpath(key, "parquet")
        tmp = path + ".tmp"
        try:
            out.to_parquet(tmp, engine="pyarrow")
            if chash(pd.read_parquet(tmp, engine="pyarrow")) == oh:
                os.replace(tmp, path)
                return "parquet"
        except Exception:
            pass
        if os.path.exists(tmp):
            os.remove(tmp)
    _cache_write(_cpath(key, "pickle"), pickle.dumps(out, protocol=4))
    return "pickle"


def _cache_load(key):
    ser = S.ser.get(key) or "pickle"
    path = _cpath(key, ser)
    if ser == "parquet":
        import pandas
        return pandas.read_parquet(path, engine="pyarrow")
    if ser.startswith("custom:"):
        for typ, _dump, load in _SERIALIZERS:
            if _ser_label(typ) == ser:
                with open(path, "rb") as f:
                    return load(f.read())
        raise WfError("no serializer is registered for %s; register it before the step that reads it" % ser[7:])
    with open(path, "rb") as f:
        return pickle.load(f)


# ---------------------------------------------------------------- fingerprints (plan 4.4, contracts section 8)

def _fn_name(fn):
    f = fn.func if isinstance(fn, functools.partial) else fn
    return str(getattr(f, "__name__", None) or type(f).__name__)


def _fn_src(fn):
    if isinstance(fn, functools.partial):
        fn = fn.func
    while getattr(fn, "__code__", None) is None and callable(getattr(fn, "__wrapped__", None)):
        fn = fn.__wrapped__  # lru_cache and other wrappers without code of their own
    try:
        return textwrap.dedent(inspect.getsource(fn)).strip("\n")
    except Exception:
        c = getattr(fn, "__code__", None)
        return repr((c.co_code, c.co_consts)) if c is not None else "<%s %s>" % (type(fn).__name__, _fn_name(fn))


def _is_wf_own(path):
    """A file of wf itself: the single-file wf.py, or a file of the wf package. Never part of a key, so upgrading wf
    beside a script recomputes nothing."""
    if _KRUN["own"] is None:
        f = os.path.realpath(chash.__code__.co_filename)
        d = os.path.dirname(f)
        pkg = os.path.basename(f) == "core.py" and os.path.exists(os.path.join(d, "kernel.py"))
        _KRUN["own"] = (f, d + os.sep if pkg else None)
    f, d = _KRUN["own"]
    p = os.path.realpath(path)
    return p == f or (d is not None and p.startswith(d))


def _is_local_file(path):
    """A file under the script's folder that is not an installed package, and not wf itself."""
    if not path or not S.here:
        return False
    p = os.path.abspath(path)
    return p.startswith(S.here + os.sep) and "site-packages" not in p and "dist-packages" not in p \
        and os.sep + ".wf" + os.sep not in p and not _is_wf_own(p)


def _is_installed(path):
    """A file of the standard library or of an installed package: edits to it are recorded as versions, not keys."""
    p = os.path.realpath(path)
    if "site-packages" in p or "dist-packages" in p:
        return True
    if _KRUN["prefixes"] is None:
        _KRUN["prefixes"] = tuple({os.path.realpath(x) + os.sep for x in (sys.prefix, sys.base_prefix, sys.exec_prefix,
                                                                          sys.base_exec_prefix) if x})
    return p.startswith(_KRUN["prefixes"])


def _mod_fp(name, seen, warn):
    """Add mod:<name> = hash of a local module's source to a fingerprint, and the local modules it reaches. A module
    outside the script's folder that is neither standard library nor an installed package gets a warning."""
    hit = _KRUN["mod"].get(name, 0)
    if hit == 0:
        hit, m = None, sys.modules.get(name)
        f = getattr(m, "__file__", None) if m is not None else None
        if m is None and S.here:  # imported inside a step, or not yet: look for it beside the script
            for cand in (os.path.join(S.here, name + ".py"), os.path.join(S.here, name, "__init__.py")):
                if os.path.exists(cand):
                    f = cand
                    break
        if f and _is_local_file(f):
            src = f[:-1] if f.endswith(".pyc") else f
            try:
                with open(src, "rb") as fh:
                    hit = ("mod:" + name, hashlib.sha256(fh.read()).hexdigest()[:32])
            except OSError:
                hit = ("warn", "local module %s: its source could not be read, so edits to it are not seen" % name)
        elif f and isinstance(f, str) and not _is_installed(f) and not _is_wf_own(f) \
                and name.split(".")[0] not in ("wf", "__wf__", "__main__"):
            hit = ("warn", "module %s (%s) is outside the script's folder and is not an installed package, so edits "
                           "to it are not seen" % (name, f))
        _KRUN["mod"][name] = hit
    if hit is None:
        return
    if hit[0] == "warn":
        if hit[1] not in warn:
            warn.append(hit[1])
        return
    if hit[0] in seen:
        return
    seen[hit[0]] = [hit[0], hit[1]]
    m = sys.modules.get(name)
    for v in list(vars(m).values()) if m is not None else []:
        if isinstance(v, types.ModuleType):
            _mod_fp(v.__name__, seen, warn)
        elif callable(v) and isinstance(getattr(v, "__module__", None), str) and v.__module__ != name:
            _mod_fp(v.__module__, seen, warn)


def _code_names(code):
    """The names a function's code reads as globals and the modules it imports, nested code included (memoised).
    Read from the bytecode, so an attribute (x.spend) is not mistaken for a global of the same name."""
    hit = _KRUN["gl"].get(code)
    if hit is None:
        import dis
        g, imp, stack = set(), set(), [code]
        while stack:
            c = stack.pop()
            for ins in dis.get_instructions(c):
                if ins.opname in ("LOAD_GLOBAL", "LOAD_NAME") and isinstance(ins.argval, str):
                    g.add(ins.argval)
                elif ins.opname == "IMPORT_NAME" and isinstance(ins.argval, str):
                    imp.add(ins.argval)
            stack += [k for k in c.co_consts if isinstance(k, types.CodeType)]
        hit = _KRUN["gl"][code] = (g, imp)
    return hit


def _hcanon(v, label, hs, depth=0):
    """v with every Handle in it (lists, tuples and dicts of up to 1,000 items, three levels deep) replaced by
    {"__handle__": key}. The handles found go to hs, label -> record: they are inputs of the step."""
    if isinstance(v, Handle):
        r = _hrec(v)
        if r is None:
            raise WfError("%s is a Handle that wf did not issue in this run (built by the script, or a subclass); pass the "
                          "handle a verb returned" % label)
        hs[label] = r
        return {"__handle__": r["key"]}
    if depth >= 3:
        return v
    if isinstance(v, (list, tuple)) and len(v) <= 1000 and any(isinstance(x, (Handle, list, tuple, dict)) for x in v):
        return [_hcanon(x, "%s[%d]" % (label, i), hs, depth + 1) for i, x in enumerate(v)]
    if isinstance(v, dict) and len(v) <= 1000 and any(isinstance(x, (Handle, list, tuple, dict)) for x in v.values()):
        return {k: _hcanon(x, "%s[%s]" % (label, k), hs, depth + 1) for k, x in v.items()}
    return v


def _data_text(v, label, warn, hs):
    """Fingerprint text of a data value a step function reaches: canonical JSON up to 4,000 characters, else its
    content hash (chash)."""
    try:
        t = json.dumps(_canon(_hcanon(v, label, hs)), sort_keys=True)
        return t if len(t) <= 4000 else "chash:" + chash(v)
    except WfError:
        raise
    except Exception as ex:
        w = "%s: its value could not be hashed (%s), so a change to it is not seen" % (label, type(ex).__name__)
        if w not in warn:
            warn.append(w)
        return "unhashable:" + type(v).__name__


def _is_cell_code(f):
    return str(getattr(getattr(f, "__code__", None), "co_filename", "")).startswith("<wf-cell")


def _fp_class(cls, label, seen, warn, hs, home):
    """A class the script defines (and its script-defined bases): the source of its methods and properties, and its
    plain class attributes as data."""
    for c in [k for k in getattr(cls, "__mro__", (cls,)) if getattr(k, "__module__", None) == home]:
        if ("class:" + c.__qualname__) in seen:
            continue
        seen["class:" + c.__qualname__] = ["class:" + c.__qualname__, c.__qualname__]
        for an, v in sorted(vars(c).items()):
            f2 = v.fget if isinstance(v, property) else getattr(v, "__func__", v)
            if _is_cell_code(f2) or (callable(f2) and getattr(f2, "__wrapped__", None) is not None):
                _fingerprint(f2, seen, warn, hs)
            elif not an.startswith("__") and not callable(v) and not isinstance(v, (type, types.ModuleType,
                                                                                  classmethod, staticmethod)):
                _fp_value(v, "class:%s.%s" % (c.__qualname__, an), seen, warn, hs, home)


def _strip_fns(v, depth=0):
    """v with every callable in it (lists, tuples and dicts of up to 1,000 items, three levels deep) replaced by its
    name: the callables are fingerprinted by their source instead (A3)."""
    if callable(v) and not isinstance(v, Handle):
        return {"__fn__": "%s.%s" % (getattr(v, "__module__", "?"), getattr(v, "__qualname__", type(v).__qualname__))}
    if depth >= 3:
        return v
    if isinstance(v, (list, tuple)) and len(v) <= 1000:
        return [_strip_fns(x, depth + 1) for x in v]
    if isinstance(v, dict) and len(v) <= 1000:
        return {k: _strip_fns(x, depth + 1) for k, x in v.items()}
    return v


def _fp_items(v, label, seen, warn, hs, home, depth=0):
    """Fingerprint every callable held in a list, tuple or dict (A3: OPS = {"op": double})."""
    if depth >= 3:
        return
    items = list(enumerate(v)) if isinstance(v, (list, tuple)) else list(v.items()) if isinstance(v, dict) else []
    if len(items) > 1000:
        return
    for k, x in items:
        if isinstance(x, (list, tuple, dict)):
            _fp_items(x, "%s[%s]" % (label, k), seen, warn, hs, home, depth + 1)
        elif callable(x) and not isinstance(x, Handle):
            _fp_value(x, "%s[%s]" % (label, k), seen, warn, hs, home)


def _has_fns(v, depth=0):
    if callable(v) and not isinstance(v, Handle):
        return True
    if depth >= 3:
        return False
    vals = list(v) if isinstance(v, (list, tuple)) else list(v.values()) if isinstance(v, dict) else []
    return len(vals) <= 1000 and any(_has_fns(x, depth + 1) for x in vals)


def _fp_value(o, label, seen, warn, hs, home="__wf__"):
    """Add what a function reaches through one name (a global, a closure cell, a default or a step argument) to its
    fingerprint."""
    if isinstance(o, Handle):
        hs[label] = r = _hrec(o)
        if r is None:
            raise WfError("%s is a Handle that wf did not issue in this run (built by the script, or a subclass)" % label)
        seen["handle:" + label] = ["handle:" + label, r["key"]]
    elif isinstance(o, types.ModuleType):
        _mod_fp(o.__name__, seen, warn)
    elif isinstance(o, (functools.partial, types.MethodType)):
        _fingerprint(o, seen, warn, hs)
    elif _is_cell_code(o):
        _fingerprint(o, seen, warn, hs)
    elif not isinstance(o, type) and callable(o) and getattr(o, "__wrapped__", None) is not None:
        _fingerprint(o, seen, warn, hs)  # functools.wraps and lru_cache: the function inside
    elif isinstance(o, type) and o.__module__ == home:  # a class defined in the script
        _fp_class(o, label, seen, warn, hs, home)
    elif not isinstance(o, type) and getattr(type(o), "__module__", None) == home:
        # an instance of a class the script defines (M = Model(2)): its class's code and its own data
        _fp_class(type(o), label, seen, warn, hs, home)
        d = getattr(o, "__dict__", None)
        if isinstance(d, dict) and ("self:" + label) not in seen:
            _fp_items(d, "self:" + label, seen, warn, hs, home)
            seen["self:" + label] = ["self:" + label, _data_text(_strip_fns(dict(d)), "self:" + label, warn, hs)]
    elif callable(o) or isinstance(o, type):
        m = getattr(o, "__module__", None)
        if isinstance(m, str) and m in sys.modules:
            _mod_fp(m, seen, warn)
    elif label not in seen:  # data: plain constants as their JSON, anything else by content hash
        if _has_fns(o):
            _fp_items(o, label, seen, warn, hs, home)
            o = _strip_fns(o)
        seen[label] = [label, _data_text(o, label, warn, hs)]


def _fingerprint(fn, seen=None, warn=None, hs=None):
    """Source of fn, of every script-defined function and class it reaches, of the data it reads from the script's
    globals, its closure and its defaults, and of the local modules it uses (mod:<name>). A functools.partial adds its
    arguments, a bound method the content of its instance. Returns (fingerprint parts, warnings, handles), handles =
    the recorded results it reaches without being passed them, label -> record.

    This is what makes an edit to a helper, a constant or a local module invalidate the results that depend on it.
    """
    seen = {} if seen is None else seen
    warn = [] if warn is None else warn
    hs = {} if hs is None else hs
    if id(fn) in seen:
        return seen, warn, hs
    if isinstance(fn, functools.partial):
        lab = "partial:" + _fn_name(fn)
        seen[id(fn)] = [lab, _data_text([list(fn.args), dict(fn.keywords or {})], lab, warn, hs)]
        return _fingerprint(fn.func, seen, warn, hs)
    if isinstance(fn, types.MethodType):
        own, lab = fn.__self__, "self:" + str(getattr(fn.__func__, "__qualname__", "method"))
        seen[id(fn)] = [lab, ("class:" + own.__qualname__) if isinstance(own, type) else
                        _data_text(_strip_fns(dict(getattr(own, "__dict__", {}))), lab, warn, hs)]
        cls = own if isinstance(own, type) else type(own)
        if getattr(cls, "__module__", None) == "__wf__":  # the other methods it may call through self (A3)
            _fp_class(cls, lab, seen, warn, hs, "__wf__")
        return _fingerprint(fn.__func__, seen, warn, hs)
    code = getattr(fn, "__code__", None)
    wrapped = getattr(fn, "__wrapped__", None) if not isinstance(fn, type) else None
    if wrapped is not None and callable(wrapped) and wrapped is not fn:
        # functools.wraps or lru_cache (A3): the function inside is what computes, so its source is in the key
        if code is None:
            seen[id(fn)] = ["wrapper:" + _fn_name(fn), type(fn).__qualname__]
            return _fingerprint(wrapped, seen, warn, hs)
        _fingerprint(wrapped, seen, warn, hs)
    if code is None:
        call = getattr(type(fn), "__call__", None)
        if not isinstance(fn, type) and getattr(type(fn), "__module__", None) == "__wf__":
            lab = "self:" + type(fn).__qualname__  # a callable object of a class the script defines: all its methods
            seen[id(fn)] = [lab, _data_text(_strip_fns(dict(getattr(fn, "__dict__", {}))), lab, warn, hs)]
            _fp_class(type(fn), lab, seen, warn, hs, "__wf__")
            return _fingerprint(call, seen, warn, hs) if _is_cell_code(call) else (seen, warn, hs)
        if isinstance(fn, type) and fn.__module__ == "__wf__":
            seen[id(fn)] = ["class:" + fn.__qualname__, fn.__qualname__]
            _fp_class(fn, "class:" + fn.__qualname__, seen, warn, hs, "__wf__")
            return seen, warn, hs
        m = getattr(type(fn) if not isinstance(fn, type) else fn, "__module__", None)
        if isinstance(m, str) and m in sys.modules:
            _mod_fp(m, seen, warn)  # an object of a class from a local module: that module's source
        return seen, warn, hs
    qual = str(getattr(fn, "__qualname__", "fn")).split(".<locals>.")[-1]
    seen[id(fn)] = [qual, _fn_src(fn)]
    if not (str(code.co_filename).startswith("<wf-cell") or _is_local_file(code.co_filename)):
        return seen, warn, hs  # a library function: its source; its package's version is recorded per run
    dfl, kwd = getattr(fn, "__defaults__", None) or (), getattr(fn, "__kwdefaults__", None) or {}
    if dfl or kwd:
        pos = code.co_varnames[:code.co_argcount][len(code.co_varnames[:code.co_argcount]) - len(dfl):]
        for p, v in list(zip(pos, dfl)) + sorted(kwd.items()):
            _fp_value(v, "default:%s.%s" % (qual, p), seen, warn, hs)
    for var, cell in zip(code.co_freevars, getattr(fn, "__closure__", None) or ()):
        try:
            v = cell.cell_contents
        except ValueError:  # not bound yet
            continue
        _fp_value(v, "closure:%s.%s" % (qual, var), seen, warn, hs)
    g = getattr(fn, "__globals__", {})
    names, imports = _code_names(code)
    for n in sorted(imports):  # a module imported inside the function
        if n:
            _mod_fp(n, seen, warn)
    for n in sorted(names):
        if n in g and not n.startswith("__"):
            _fp_value(g[n], "const:" + n, seen, warn, hs, g.get("__name__", "__wf__"))
    return seen, warn, hs


_READERS = {"open", "connect", "load", "loadtxt", "genfromtxt", "fromfile", "imread", "load_workbook", "ParquetFile"}
_PATH_KW = {"path", "file", "fname", "filename", "filepath_or_buffer", "io", "database", "source", "path_or_buf"}


def _callee(call):
    f = call.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""


def _literal_reads(fpd):
    """Files a step opens by a literal path: undeclared inputs, because their contents are not in the key (gap 3)."""
    out = []
    for label, src in fpd.values():
        if ":" in label:  # constants, modules, closures, defaults, handles: only function sources are read here
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            if not isinstance(n, ast.Call):
                continue
            f, cands = _callee(n), []
            if f in ("read_text", "read_bytes", "open") and isinstance(n.func, ast.Attribute) \
                    and isinstance(n.func.value, ast.Call) and _callee(n.func.value) in ("Path", "PurePath"):
                cands = n.func.value.args[:1]  # Path("x").read_text()
            elif f == "open":
                mode = n.args[1] if len(n.args) > 1 else next((k.value for k in n.keywords if k.arg == "mode"), None)
                if not (isinstance(mode, ast.Constant) and isinstance(mode.value, str) and set(mode.value) & set("wax")):
                    cands = list(n.args[:1]) + [k.value for k in n.keywords if k.arg == "file"]
            elif f in _READERS or (f.startswith("read_") and "sql" not in f):
                cands = list(n.args[:1]) + [k.value for k in n.keywords if k.arg in _PATH_KW]
            for a in cands:
                if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.strip() \
                        and "\n" not in a.value and a.value != ":memory:":
                    w = 'undeclared input: %s reads "%s" by a literal path, so the file is not part of the key' \
                        % (label, a.value[:120])
                    if w not in out:
                        out.append(w)
    return out


def _anc_of(key):
    return _anc_closure([key], lambda k: S.inp.get(k, []), S.anc)[key]


# ---------------------------------------------------------------- call sites (gap 10)

_NOV = object()


def _frame_value(node, f):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        for d in (f.f_locals, f.f_globals):
            if node.id in d:
                return d[node.id]
    if isinstance(node, ast.Tuple):
        vals = [_frame_value(x, f) for x in node.elts]
        return _NOV if any(v is _NOV for v in vals) else tuple(vals)
    return _NOV


def _call_var(f):
    """The script variable a verb call's result goes to, read from the call site: x, x[k] or x[i]."""
    code = f.f_code
    if code.co_filename != _KRUN.get("fname") or code.co_name not in ("<module>", "<listcomp>", "<dictcomp>", "<genexpr>"):
        return None  # called from inside a function, or from another cell: no assignment to read
    if hasattr(code, "co_positions"):
        pos = _KRUN["pos"].get(code)
        if pos is None:
            pos = _KRUN["pos"][code] = list(code.co_positions())
        try:
            site = pos[f.f_lasti // 2][0], pos[f.f_lasti // 2][2]
        except (IndexError, TypeError):
            return None
    else:
        hits = [s for s in _KRUN["sites"] if s[0] == f.f_lineno]
        site = hits[0] if len(hits) == 1 else None
    t = _KRUN["sites"].get(site)
    if t is None:
        return None
    form, var, det = t
    if form == "name":
        return var
    if form == "const":
        return "%s[%s]" % (var, det)
    if form == "seq":
        if det == "append":  # x.append(step()): the index is the list's length at the call (V), whatever line appends
            for d in (f.f_locals, f.f_globals):
                if isinstance(d.get(var), list):
                    return "%s[%d]" % (var, len(d[var]))
        i = _KRUN["site_n"].get(site, 0)
        _KRUN["site_n"][site] = i + 1
        return "%s[%d]" % (var, i)
    v = _frame_value(det, f)
    return None if v is _NOV else "%s[%s]" % (var, v)


# ---------------------------------------------------------------- the four verbs

def _user_frame(tb):
    """Where in the user's code an exception was raised: the innermost frame in a cell or in a local module file, as
    `cell 3 line 5: <line>` or `helpers.py line 2: <line>`; empty when no frame is the user's."""
    hit = None
    while tb is not None:
        fn = tb.tb_frame.f_code.co_filename
        if str(fn).startswith("<wf-cell") or _is_local_file(fn):
            hit = (fn, tb.tb_lineno)
        tb = tb.tb_next
    if hit is None:
        return ""
    fn, ln = hit
    line = linecache.getline(fn, ln).strip()
    m = re.match(r"<wf-cell (\d+):", str(fn))
    where = "cell %s line %d" % (m.group(1), ln) if m else "%s line %d" % (os.path.relpath(fn, S.here or "."), ln)
    return "%s: %s" % (where, line[:160]) if line else where


def _int_arg(v, what, name):
    """A whole number argument (seed, budget) as an int, or a WfError naming the call."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or (isinstance(v, float) and not v.is_integer()):
        raise WfError("step '%s': %s must be a whole number, not %r" % (name, what, v))
    return int(v)


def _not_in_step(verb, name=""):
    """Verbs run in cells. Called while a step function computes, a verb would be hidden by the cache the next time
    (the step is reused, so its body never runs again): a WfError naming the verb and the step (A3)."""
    if S.in_step:
        raise WfError("%s(%s) was called while step '%s' was computing; call verbs in a cell, not inside a step "
                      "function (a reused step does not run its body, so the call would not be recorded again)"
                      % (verb, tty(repr(name), 60) if name != "" else "", tty(S.in_step, 80)))


def _fn_label(a):
    """A callable step argument by name; its code goes into the fingerprint (A3)."""
    m = getattr(a, "__module__", None) or getattr(type(a), "__module__", "?")
    q = getattr(a, "__qualname__", None) or type(a).__qualname__
    return "%s.%s" % (m, q)


def _prot(key, prot):
    """The protection a step's handle carries: its own, or for an alias (W3: a step whose result has the content hash
    of the protected input it takes) the budget of the data it copies, so reading it is a peek of that data."""
    r = S.alias.get(key)
    if r is None:
        return prot
    return {"budget": (S.idx[r].get("protected") or {}).get("budget", 1), "alias_of": r}


def step(fn, /, *args, name=None, seed=None, protect=False, budget=1, group=None, **params):
    """Compute something. Reuses the cached result when the function, its inputs and its parameters are unchanged."""
    _not_in_step("step", name if name is not None else _fn_name(fn) if callable(fn) else "")
    if not callable(fn):
        raise WfError("step(fn, ...): the first argument must be a function")
    name = str(name) if name is not None and name != "" else _fn_name(fn)
    seed = None if seed is None else _int_arg(seed, "seed", name)
    budget = _int_arg(budget, "budget", name)
    if protect and budget < 0:
        raise WfError("step '%s': budget must be 0 or more, not %d" % (tty(name), budget))
    group = None if group is None else str(group)
    occ = S.occ.get(name, 0)
    S.occ[name] = occ + 1
    var = _call_var(sys._getframe(1))
    ins = []
    fpd, fwarn, ghs = {}, [], {}

    def spec(a, label):
        if isinstance(a, Handle):
            r = _hrec(a)
            if r is None:
                raise WfError("step '%s': %s is a Handle that wf did not issue in this run (built by the script, or a "
                              "subclass); pass the handle a verb returned" % (tty(name), label))
            ins.append({"key": r["key"], "arg": label})
            return ["h", r["key"]]
        if callable(a):  # a function or callable object passed in: fingerprinted like the step function (A3)
            _fp_value(a, "arg:" + label, fpd, fwarn, ghs)
            return ["f", _fn_label(a)]
        if _has_fns(a):
            _fp_items(a, "arg:" + label, fpd, fwarn, ghs, "__wf__")
            a = _strip_fns(a)
        nested = {}
        c = _hcanon(a, label, nested)
        for lab, r in nested.items():  # handles inside a list or dict argument are inputs too
            ins.append({"key": r["key"], "arg": lab})
        return ["v", _canon(c)]

    try:
        pnames = [q.name for q in inspect.signature(fn).parameters.values()
                  if q.kind in (q.POSITIONAL_ONLY, q.POSITIONAL_OR_KEYWORD)]
    except (TypeError, ValueError):
        pnames = []
    label = lambda i: pnames[i] if i < len(pnames) else str(i)
    a_spec = [spec(a, label(i)) for i, a in enumerate(args)]
    k_spec = [[k, spec(v, k)] for k, v in sorted(params.items())]
    eff_seed = seed if seed is not None else seed_from(name, a_spec, k_spec)
    _fingerprint(fn, fpd, fwarn, ghs)
    hwarn = []
    for lab, r in sorted(ghs.items()):  # handles the function reads without being passed them (item 9 of A2)
        ins.append({"key": r["key"], "arg": lab.replace("const:", "global:", 1)})
        hwarn.append("%s reads %s through %s; pass it to the step as an argument instead"
                     % (_fn_name(fn), r["name"], lab.replace("const:", "the global ", 1)))
    fp = sorted(fpd.values())
    fp_map = {n: _sha(t)[:32] for n, t in fp}
    key = _key("step", name, fp, a_spec, k_spec, eff_seed)
    lits = {label(i): a for i, a in enumerate(args) if not isinstance(a, Handle)}
    lits.update({k: v for k, v in params.items() if not isinstance(v, Handle)})
    first = S.idx.get(key)
    have = first is not None and first.get("status") == "ok"
    in_keys = [i["key"] for i in ins]
    if key in S.run_keys:
        S.say.append("  warning: step %s has the same key as an earlier call in this run (same function, inputs, "
                     "parameters and seed), so its result is identical; pass seed= for replicates" % tty(name, 80))
    S.run_keys.add(key)

    if have and not S.cold and os.path.exists(_cpath(key)):
        _log("step", key=key, name=name, occ=occ, cached=True, var=var)
        return _issue(key, name, "step", first["out"], first["digest"], in_keys, _prot(key, first.get("protected")),
                      first.get("group"))

    buf, t0, err, out, caught = io.StringIO(), time.time(), None, None, []
    S.in_step = name or "step"
    try:
        # inputs are loaded fresh for every step, so a step can never mutate what another step sees
        vals = [a.value if isinstance(a, Handle) else copy.deepcopy(a) for a in args]
        kvals = {k: (v.value if isinstance(v, Handle) else copy.deepcopy(v)) for k, v in params.items()}
        seed_all(eff_seed)
        t0 = time.time()
        try:
            with warnings.catch_warnings(record=True) as caught, contextlib.redirect_stdout(buf):
                warnings.simplefilter("always")
                out = fn(*vals, **kvals)
        except BaseException as ex:  # KeyboardInterrupt and SystemExit too: the step failed, the run ends in error
            at = _user_frame(ex.__traceback__)
            err = "%s: %s" % (type(ex).__name__, ex) + (" (at %s)" % at if at else "")
    finally:
        S.in_step = None
    dur = int((time.time() - t0) * 1000)
    prot = {"budget": budget} if protect else None
    pyw = list(dict.fromkeys("python warning: %s: %s" % (w.category.__name__, str(w.message)[:200]) for w in caught or []))
    warns = fwarn + hwarn + _literal_reads(fpd)
    base = dict(key=key, name=name, occ=occ, fn=_fn_name(fn), src=_fn_src(fn), inputs=ins,
                params=_j(lits), seed=eff_seed, dur_ms=dur, stdout=buf.getvalue()[-1500:] or None,
                group=group, protected=prot, fp=fp_map, var=var, warnings=(warns + pyw[:20]) or None)
    oh = dg = None
    if not err:
        try:
            oh, dg = chash(out), digest(out)
        except Exception as ex:
            err = "the result could not be hashed or described: %s: %s" % (type(ex).__name__, ex)
    if err:
        _log("step", status="error", error=err, **base)
        S.say.append("  x %-18s FAILED  %s" % (tty(name, 60), tty(err, 300)))
        raise WfError("step '%s' failed: %s" % (name, err))
    if have and S.cold:  # cold verification: recompute and compare with the recorded result
        v = verdict(oh, dg, first["out"], first["digest"])
        ok = v in ("identical", "equal within tolerance")  # summary matches only is not a reproduction
        _log("verify", key=key, name=name, occ=occ, ok=ok, out=oh, expected=first["out"], dur_ms=dur, exact=v == "identical", verdict=v)
        if not os.path.exists(_cpath(key)):  # the cache was collected: keep this copy for the steps downstream
            S.ser[key] = _cache_store(key, out, oh)
        S.say.append("  %s %-18s %s" % ("=" if ok else "!", tty(name, 60), v if ok else
                                        "DIFFERS from the recorded result (%s)" % _pkg_diff(first["run"]) if v == "differs"
                                        else "summary matches only (not a full check; %s)" % _pkg_diff(first["run"])))
        return _issue(key, name, "step", first["out"], first["digest"], in_keys, _prot(key, first.get("protected")),
                      first.get("group"))
    try:
        ser = _cache_store(key, out, oh)
    except Exception as ex:
        err = "the result could not be cached: %s: %s" % (type(ex).__name__, ex)
        _log("step", status="error", error=err, **base)
        S.say.append("  x %-18s FAILED  %s" % (tty(name, 60), tty(err, 300)))
        raise WfError("step '%s' failed: %s" % (name, err))
    _log("step", status="ok", out=oh, digest=dg, ser=ser, **base)
    S.say.append("  + %-18s %s  (%.2fs)" % (tty(name, 60), tty(_summ(dg), 160), dur / 1000))
    if have:  # V: a recorded key whose cache file was gone (wf gc): the recomputed result must be the recorded one
        v = verdict(oh, dg, first["out"], first["digest"])
        if v not in ("identical", "equal within tolerance"):
            _log("verify", key=key, name=name, occ=occ, ok=False, out=oh, expected=first["out"], dur_ms=dur, exact=False,
                 verdict=v)
            up = [str(e.get("name")) for e in S.events if isinstance(e, dict) and e.get("t") == "verify"
                  and e.get("run") == S.run and e.get("ok") is False and e.get("key") in in_keys]  # the cause is upstream
            S.say.append("    warning: %s was recomputed (its cache file was gone) and the result differs from the recorded "
                         "one%s, %s" % (tty(name, 60), "" if v == "differs" else " (%s)" % v,
                                        "as its input %s does" % tty(", ".join(dict.fromkeys(up)), 120) if up else
                                        "so the step is not deterministic: seed it"))
    S.say += ["    warning: " + tty(w, 300) for w in warns]
    if pyw:
        S.say.append("    %d warning%s, first: %s" % (len(pyw), "" if len(pyw) == 1 else "s",
                                                     tty(pyw[0][len("python warning: "):], 200)))
    return _issue(key, name, "step", oh, dg, in_keys, _prot(key, prot), group)


def decide(name, value, why="", evidence=()):
    """Fix a choice. Pass the returned Handle to steps so the choice is a recorded input.

    The value is stored and passed as a copy normalised through JSON, so a step sees exactly what the ledger records,
    and a later change to the script's own object changes nothing."""
    _not_in_step("decide", name)
    name = str(name)
    try:
        value = json.loads(json.dumps(value, allow_nan=False))
    except Exception:
        raise WfError("decide('%s'): the value must be plain JSON (numbers, text, true, false, null, lists, and dicts "
                      "with text keys)" % name)
    over = name in S.overrides
    if over:
        try:
            value = json.loads(json.dumps(override_like(value, S.overrides[name]), allow_nan=False))
        except Exception:
            raise WfError("decide('%s'): the override is not plain JSON" % name)
    S.decided.add(name)
    key = _key("decision", name, value)
    ev = evidence if isinstance(evidence, (list, tuple)) else [evidence]
    ev = [r["key"] for r in map(_hrec, ev) if r is not None]
    cur = S.dec_cur.get(name)
    dg, oh = digest(value), chash(value)
    if cur == key:
        _log("decide", key=key, name=name, cached=True)
    else:
        _log("decide", key=key, name=name, value=value, why=(why if isinstance(why, str) else str(why)) or None,
             evidence=ev or None, revises=cur, overridden=True if over else None, digest=dg, out=oh)
        S.say.append("  %s decision %s = %s" % ("~" if cur else "+", tty(name, 60), tty(json.dumps(value), 70)) +
                     ("   (revised)" if cur else ""))
    return _issue(key, name, "decision", oh, dg, val=value)


def trials(group):
    """How many distinct alternatives were ever tried in a group, dead ends included."""
    _not_in_step("trials", group)
    group = str(group)
    keys = sorted(S.grp.get(group, ()))
    val = {"k": len(keys), "group": group}
    key = _key("count", group, keys)
    if S.cnt_cur.get(group) == key:
        _log("count", key=key, name="trials:" + group, group=group, cached=True)
    else:
        _log("count", key=key, name="trials:" + group, group=group, value=val, keys=keys,
             digest=digest(val), out=chash(val))
    return _issue(key, "trials:" + group, "count", chash(val), digest(val), val=val)


def ref(location, fingerprint=None, name=None):
    """A by-reference input: a data file, or data too large to copy, such as a DuckDB table. `fingerprint` is a
    string, or a function of the location evaluated every run, or nothing for a file (wf fingerprints its content); a step that takes this handle gets a new key exactly when the
    fingerprint changes. `.value` is the location: the step opens the data itself."""
    _not_in_step("ref", location)
    loc = str(location)
    name = loc if name is None or name == "" else str(name)
    occ = S.rocc.get(name, 0)
    S.rocc[name] = occ + 1
    if fingerprint is None:
        try:
            fpv = file_fingerprint(loc)
        except OSError as ex:
            raise WfError("ref('%s'): no fingerprint was given and it is not a file wf can read (%s): pass "
                          "fingerprint=, a string or a function of the location" % (tty(name, 80), type(ex).__name__))
    else:
        try:
            fpv = fingerprint(loc) if callable(fingerprint) else fingerprint
        except Exception as ex:
            raise WfError("ref('%s'): the fingerprint function raised %s: %s" % (name, type(ex).__name__, ex))
    fpv = str(fpv)
    key = _key("ref", name, loc, fpv)
    dg = {"type": "ref", "location": _j(loc), "fingerprint": _j(fpv)}
    out = chash([loc, fpv])
    if S.mem.slot_of.get(("ref", name, occ)) == key:
        _log("ref", key=key, name=name, occ=occ, cached=True)
    else:
        _log("ref", key=key, name=name, occ=occ, location=loc, fingerprint=fpv, digest=dg, out=out)
        S.say.append("  + ref %-14s %s, fingerprint %s" % (tty(name, 60), tty(loc, 120), tty(fpv, 40)))
    return _issue(key, name, "ref", out, dg, val=loc)


def _lambda_src(pred):
    src = _fn_src(pred)
    try:
        tree = ast.parse(src)
        for n in ast.walk(tree):
            if isinstance(n, ast.Lambda):
                return ast.get_source_segment(src, n)
    except Exception:
        pass
    return src if len(src) < 400 else src[:400] + " ..."


def _uniq(kind, name):
    """The name a check or claim is recorded under: its own the first time in a run, then name#2, name#3, ... in
    call order, so a loop cannot hide one outcome behind another and names are stable across unchanged runs."""
    name = str(name)
    k = S.used.get((kind, name), 0)
    while True:
        k += 1
        cand = name if k == 1 else "%s#%d" % (name, k)
        if (kind, cand) not in S.taken:
            break
    S.used[(kind, name)] = k
    S.taken.add((kind, cand))
    return cand


def _on(on):
    """(items, records of the issued handles among them, why the others are not results)."""
    hs = list(on) if isinstance(on, (list, tuple)) else [on]
    recs, bad = [], []
    for i, h in enumerate(hs):
        r = _hrec(h)
        if r is None:
            bad.append("%s is %s, not a recorded result" % ("`on`" if len(hs) == 1 else "on[%d]" % i, _what(h)))
        else:
            recs.append(r)
    if not hs:
        bad.append("`on` is empty: there is no result to check")
    return hs, recs, bad


def _check(name, recs, ok, detail, kind, blocking, src, note=None, args=None):
    name = str(name)
    if not name.strip():  # an empty name is recorded as `check`, so the check still has a name to be found by (A3)
        S.say.append("  warning: a check with an empty name is recorded as check")
        name = "check"
    name = _uniq("check", name)
    keys = [r["key"] for r in recs] or [NO_RESULT]
    ident = _key("check", name, keys, src)
    cached = S.seen.get(ident, "never") == bool(ok)
    _log("check", name=name, on=keys, ok=bool(ok), kind=kind if kind in CHECK_KINDS else "contract",
         blocking=bool(blocking), src=str(src), detail=str(detail) if detail else None, note=str(note) if note else None,
         args=args, ident=ident, cached=True if cached else None)
    if not cached:
        S.say.append("  %s check %s (%s%s)%s" % ("ok" if ok else "FAIL", tty(name, 80),
                                                 kind if kind in CHECK_KINDS else "contract",
                                                 ", blocking" if blocking else "", ": " + tty(detail, 300) if detail else ""))
    return bool(ok)


def check(name, on, pred, *, blocking=False, kind="contract", note=""):
    """Assert a condition on one or more results. The predicate sees their small views, not raw data.

    Nothing is refused (I7): `on` without a recorded result, or a predicate that raises, is a failed check."""
    _not_in_step("check", name)
    hs, recs, bad = _on(on)
    if bad:
        ok, detail = False, "; ".join(bad)
    else:
        try:
            r = pred(*[_hview(x) for x in recs])
            ok, detail = (bool(r[0]), str(r[1])) if isinstance(r, tuple) else (bool(r), "")
        except Exception as ex:
            ok, detail = False, "predicate raised %s: %s" % (type(ex).__name__, ex)
    if kind not in CHECK_KINDS:
        detail = (detail + "; " if detail else "") + "kind %r is not one of %s, so it is recorded as contract" % (
            kind, ", ".join(CHECK_KINDS))
    return _check(name, recs, ok, detail, kind, blocking, _lambda_src(pred), note)


def _rname(r):
    return r["name"] if r is not None else "?"


def check_rows(name, child, parent, **kw):
    """Contract: child has exactly as many rows as parent (a join must not fan out or drop rows)."""
    _not_in_step("check_rows", name)
    hs, recs, bad = _on([child, parent])
    src = "rows(%s) == rows(%s)" % (_rname(_hrec(child)), _rname(_hrec(parent)))
    if bad:
        return _check(name, recs, False, "; ".join(bad), "contract", kw.get("blocking", False), src, kw.get("note"))
    try:
        c, p = _hview(recs[0])["rows"], _hview(recs[1])["rows"]
        ok, detail = c == p, "%s rows out, %s rows in" % (format(c, ","), format(p, ","))
    except Exception:
        ok, detail = False, "check_rows compares two tables, and %s and %s do not both have a row count" % (
            recs[0]["name"], recs[1]["name"])
    return _check(name, recs, ok, detail, "contract", kw.get("blocking", False), src, kw.get("note"))


def check_budget(name, protected, **kw):
    """Count: a protected result (a holdout) is consumed by at most `budget` distinct steps, ever."""
    _not_in_step("check_budget", name)
    hs, recs, bad = _on([protected])
    r = recs[0] if recs else None
    src, args = "uses(%s) <= %s" % (_rname(r), (r["protected"] or {}).get("budget", 1) if r else "?"), {"helper": "check_budget"}
    if bad:
        return _check(name, recs, False, "; ".join(bad), "count", kw.get("blocking", False), src, kw.get("note"), args)
    p = S.alias.get(r["key"], r["key"])  # W3: an alias counts against the protected data it copies
    b, fam = (r["protected"] or {}).get("budget", 1), _family(p, S.slot_keys, S.key_slots, None, S.aliases_of)
    # V: counted over the slot, so the uses of the versions an upstream edit replaced count too; W3: and over its
    # aliases, which are not uses themselves
    cons = {c for q in fam for c in S.cons.get(q, []) if c not in fam}
    peeks = sum(len(S.peeks.get(q, [])) for q in fam)
    used = len(cons) + peeks
    return _check(name, recs, used <= b, "%d of %d uses%s" % (used, b, ", %d peeks" % peeks if peeks else ""),
                  "count", kw.get("blocking", False), src, kw.get("note"), args)


def check_lineage(name, target, must_not=(), must=(), **kw):
    """Lineage: target descends from every `must` and from none of `must_not`."""
    _not_in_step("check_lineage", name)
    mn = [must_not] if isinstance(must_not, Handle) else list(must_not) if isinstance(must_not, (list, tuple, set)) \
        else [] if must_not is None else [must_not]
    mu = [must] if isinstance(must, (Handle, str)) else list(must) if isinstance(must, (list, tuple, set)) \
        else [] if must is None else [must]
    hs, recs, bad = _on([target])
    nots, keys, fns = [], [], []
    for i, h in enumerate(mn):
        r = _hrec(h)
        (nots.append(r) if r is not None else bad.append("must_not[%d] is %s, not a recorded result" % (i, _what(h))))
    for i, m in enumerate(mu):
        r = _hrec(m)
        if r is not None:
            keys.append(r)
        elif isinstance(m, str):
            fns.append(m)
        else:
            bad.append("must[%d] is %s, not a recorded result or a function name" % (i, _what(m)))
    args = {"helper": "check_lineage", "must_not": [r["key"] for r in nots], "must": [r["key"] for r in keys],
            "must_fn": fns}
    src = "lineage(%s): not from [%s]; from [%s]" % (_rname(recs[0] if recs else None), ", ".join(r["name"] for r in nots),
                                                     ", ".join([r["name"] for r in keys] + fns))
    if bad:
        return _check(name, recs, False, "; ".join(bad), "lineage", kw.get("blocking", False), src, kw.get("note"), args)
    anc = _anc_of(recs[0]["key"])
    no = [r["name"] for r in nots if r["key"] in anc]
    miss = [r["name"] for r in keys if r["key"] not in anc]
    miss += [m for m in fns if not any(S.idx[k].get("fn") == m or S.idx[k].get("name") == m for k in anc if k in S.idx)]
    detail = "; ".join((["descends from " + ", ".join(no)] if no else []) +
                       (["missing upstream: " + ", ".join(miss)] if miss else [])) or "lineage as required"
    return _check(name, recs, not no and not miss, detail, "lineage", kw.get("blocking", False), src, kw.get("note"), args)


def _order_tag(k):
    """Confirmatory or exploratory (plan 4.6, the order rule), from the indexes: the same answer as derive()."""
    e = S.idx.get(k)
    if e is None or e["t"] != "step":
        return None, "it is not a recorded step"
    anc = _anc_of(k)
    ps = [p for p in S.prot if p in anc and p not in S.alias]  # an alias (W3) is counted with the data it copies
    if not ps:
        return "exploratory", "no protected data in its lineage, so it was found by looking"
    first = lambda x: S.first[x]
    name = lambda x: S.idx[x]["name"]
    why = None
    for p in ps:
        fam = _family(p, S.slot_keys, S.key_slots, None, S.aliases_of)  # V: over every key that filled its slot; W3
        b, pk = S.idx[p]["protected"]["budget"], [x for q in fam for x in S.peeks.get(q, [])]
        cons = sorted({c for q in fam for c in S.cons.get(q, []) if c in S.idx and c not in fam}, key=first)
        cons_set, within = set(cons), set(cons[:max(0, b - len(pk))])
        touch = min([first(x) for x in cons] + pk + [10 ** 12])
        for m in sorted(anc | {k}, key=first):
            if m == p or why:
                continue
            if p in _anc_of(m):
                if not (({m} | _anc_of(m)) & cons_set) <= within:
                    why = "%s was used beyond its budget of %d" % (name(p), b)
            elif first(m) > touch:
                why = "%s was fixed after %s had already been used" % (name(m), name(p))
    if why:
        return "exploratory", why
    return "confirmatory", "every input and choice was fixed before %s was first used" % ", ".join(name(p) for p in ps)


def check_confirmatory(name, result, **kw):
    """Order: every input and choice behind this result was fixed before its protected data was first used."""
    _not_in_step("check_confirmatory", name)
    hs, recs, bad = _on([result])
    src, args = "confirmatory(%s)" % _rname(recs[0] if recs else None), {"helper": "check_confirmatory"}
    if bad:
        return _check(name, recs, False, "; ".join(bad), "order", kw.get("blocking", False), src, kw.get("note"), args)
    tag, why = _order_tag(recs[0]["key"])
    return _check(name, recs, tag == "confirmatory", why, "order", kw.get("blocking", False), src, kw.get("note"), args)


def check_reviewed(name, result, **kw):
    """Review: someone approved exactly this result. Any change to it gives it a new key and voids the review."""
    _not_in_step("check_reviewed", name)
    hs, recs, bad = _on([result])
    src, args = "reviewed(%s)" % _rname(recs[0] if recs else None), {"helper": "check_reviewed"}
    if bad:
        return _check(name, recs, False, "; ".join(bad), "review", kw.get("blocking", False), src, kw.get("note"), args)
    rv = S.rev.get(recs[0]["key"], [])
    ok = bool(rv) and rv[-1]["verdict"] == "ok"
    detail = ("approved by %s" % rv[-1].get("by", "?")) if ok else ("rejected" if rv else "no review recorded for this version")
    return _check(name, recs, ok, detail, "review", kw.get("blocking", False), src, kw.get("note"), args)


_HAND_NUMBER = re.compile(r"(?<![A-Za-z_\d.])(?:\d+(?:\.\d+)?|\.\d+)%?")
# a conventional confidence or credible level ("95% CI", "90% interval") names a convention, not a result; only the
# levels 80, 90, 95, 99 and 99.9 are conventions (A3: "25% CI" is a number written by hand)
_HAND_LEVEL = re.compile(r"(?<![A-Za-z_\d.])(?:99\.9|80|90|95|99)%[ -]?(?:CI|CrI|confidence|credible|prediction|interval)",
                         re.I)


def claim(name, template, primary=None, kind="finding", **results):
    """State a conclusion. Every number comes from a recorded result, never from the model.

    kind is "finding" by default. Use "lesson" or "caveat" for what was learned about the data or the process.
    The template is filled from the digests the ledger holds for the cited results, not from the objects.
    """
    _not_in_step("claim", name)
    name = str(name)
    nm = tty(name, 80)
    if kind not in CLAIM_KINDS:
        raise WfError("claim('%s'): kind must be one of %s, not %s" % (nm, ", ".join(CLAIM_KINDS), tty(repr(kind), 60)))
    if not isinstance(template, str):
        raise WfError("claim('%s'): the template must be text" % nm)
    if not results:
        raise WfError("claim('%s'): it cites no recorded result; pass the results its numbers come from, as name=handle"
                      % nm)
    recs = {}
    for a, h in results.items():
        r = _hrec(h)
        if r is None:
            raise WfError("claim('%s'): '%s' is not a recorded result; scratch values cannot be cited%s"
                          % (nm, a, " (it is a Handle that wf did not issue in this run)" if isinstance(h, Handle) else ""))
        recs[a] = r
    if primary is not None:
        pr = _hrec(primary)
        if pr is None:
            raise WfError("claim('%s'): primary must be a result a verb returned, not %s" % (nm, _what(primary)))
        if pr["key"] not in {r["key"] for r in recs.values()}:  # A3: the claim takes its tag from a result it cites
            raise WfError("claim('%s'): primary must be one of the results the claim cites (%s), not %s"
                          % (nm, ", ".join(sorted(recs)), tty(pr["name"], 80)))
    try:
        text, parts = render_claim(template, {a: _hview(r) for a, r in recs.items()})
        lits = "".join(lit for lit, _f, _s, _c in string.Formatter().parse(template))
    except Exception as ex:
        hint = ("; a field is a dotted path, with keys and list indexes as segments: {r.by_region.North}, "
                "{r.rows.0}, not {r.by_region[North]}" if "[" in template else "")
        raise WfError("claim('%s'): the template could not be filled: %s: %s%s" % (nm, type(ex).__name__, tty(ex, 300), hint))
    warns = []
    hand = list(dict.fromkeys(m.group(0) for m in _HAND_NUMBER.finditer(_HAND_LEVEL.sub(" ", lits))))
    if hand:
        warns.append("the template writes %s by hand, outside the placeholders; a number in a claim should come from a "
                     "result" % ", ".join(hand))
    # a cited decision is how a claim states a choice (Y3): no warning; `wf why` labels its number as chosen
    tags = {}
    for a, r in sorted(recs.items()):
        if r["kind"] == "step":
            tags.setdefault(_order_tag(r["key"])[0], []).append(a)
    if len(tags) > 1:
        warns.append("it cites results with different order tags (%s); the claim takes the tag of its primary result"
                     % "; ".join("%s: %s" % (t, ", ".join(v)) for t, v in sorted(tags.items())))
    warns = warns or None
    for p in parts:
        if "ref" in p:
            p["key"] = recs[p["ref"]]["key"]
    refs = [p["key"] for p in parts if "key" in p]
    prim = _hrec(primary)["key"] if primary is not None else (refs[0] if refs else None)
    name = _uniq("claim", name)
    ident = _key("claim", name, template, sorted([a, r["key"]] for a, r in recs.items()), prim, kind)
    cached = S.seen.get(ident, "never") == "stated"
    _log("claim", name=name, template=template, text=text, parts=parts, primary=prim, kind=kind,
         evidence=sorted({r["key"] for r in recs.values()}), ident=ident, warnings=warns, cached=True if cached else None)
    if not cached:
        S.say.append("  \" %s %s: %s" % ("claim" if kind == "finding" else kind, tty(name, 80), tty(text, 400)))
        S.say += ["    warning: " + tty(w, 300) for w in warns or []]
    return text


# ---------------------------------------------------------------- cells and runs

def _handles_in(v):
    """The key of a handle the kernel issued, or of every one in a dict or list of them (cell binds)."""
    if isinstance(v, Handle):
        r = _hrec(v)
        return r["key"] if r is not None else None
    if isinstance(v, dict) and v and all(_hrec(x) is not None for x in v.values()):
        return {str(k): _hrec(x)["key"] for k, x in v.items()}
    if isinstance(v, (list, tuple)) and v and all(_hrec(x) is not None for x in v):
        return {str(i): _hrec(x)["key"] for i, x in enumerate(v)}
    return None


def _own_code(v):
    """A callable whose code is the script's or a local module's: what a look cell's key covers (A3)."""
    if isinstance(v, (Handle, types.ModuleType)) or not callable(v):
        return False
    if isinstance(v, (functools.partial, types.MethodType)) or _is_cell_code(v):
        return True
    if getattr(v, "__wrapped__", None) is not None and not isinstance(v, type):
        return True
    if (v.__module__ if isinstance(v, type) else getattr(type(v), "__module__", None)) == "__wf__":
        return True
    code = getattr(v, "__code__", None)
    return code is not None and _is_local_file(code.co_filename)


def _own_class(cls):
    """A class defined in the script or in a local module, or one with such a base (V)."""
    memo = _KRUN.setdefault("own_cls", {})
    try:
        return memo[cls]
    except (KeyError, TypeError):
        pass
    own = any(getattr(k, "__module__", None) == "__wf__" or _is_local_file(
        getattr(sys.modules.get(str(getattr(k, "__module__", ""))), "__file__", None)) for k in getattr(cls, "__mro__", ()))
    try:
        memo[cls] = own
    except TypeError:
        pass
    return own


def _loads_own(v, depth=0, left=None):
    """V: script or local-module code (a function, class or module), or an instance of a class defined there, held
    directly or inside a list, tuple, dict or set (three levels, the first 1,000 items of each, 10,000 values in all).
    A look cell that loads one may run gate code its key does not cover (a stub method filled in later, a helper
    looping over data), so it is never skipped."""
    left = [10000] if left is None else left
    left[0] -= 1
    if left[0] < 0 or isinstance(v, Handle):
        return False
    if isinstance(v, types.ModuleType):
        return _is_local_file(getattr(v, "__file__", None))
    if _own_code(v) or _own_class(v if isinstance(v, type) else type(v)):
        return True
    if depth < 3 and isinstance(v, (list, tuple, set, frozenset, dict)):
        try:
            if isinstance(v, dict):
                return any(_loads_own(k, depth + 1, left) or _loads_own(x, depth + 1, left)
                           for k, x in itertools.islice(v.items(), 1000))
            return any(_loads_own(x, depth + 1, left) for x in itertools.islice(v, 1000))
        except Exception:
            return True  # a container that cannot be read through: run the cell
    return False


def _look_key(c, ns):
    """A look cell's cache key: its source, the keys of the results it reads, and (A3) the fingerprints of the
    script and local functions it reads, so editing a helper the cell calls reruns the cell."""
    refs, seen = [], {}
    for n in c["loads"]:
        v = ns.get(n)
        hk = _handles_in(v)
        refs += [hk] if isinstance(hk, str) else sorted(hk.values()) if hk else []
        if n not in VERBS and _own_code(v):
            try:
                _fingerprint(v, seen, [], {})
            except WfError:
                seen["bad:" + n] = ["bad:" + n, "a forged handle"]
    fps = sorted(seen.values())
    return _key("look", c["sha"], sorted(refs), fps) if fps else _key("look", c["sha"], sorted(refs))


def _trail(tb):
    """Where in the user's code an exception passed, innermost last: one line per frame in a cell or a local module."""
    out = []
    while tb is not None:
        fn = tb.tb_frame.f_code.co_filename
        if str(fn).startswith("<wf-cell") or _is_local_file(fn):
            m = re.match(r"<wf-cell (\d+):", str(fn))
            where = "cell %s line %d" % (m.group(1), tb.tb_lineno) if m else "%s line %d" % (
                os.path.relpath(fn, S.here or "."), tb.tb_lineno)
            out.append("  at %s: %s" % (where, linecache.getline(fn, tb.tb_lineno).strip()[:160]))
        tb = tb.tb_next
    return out[-8:]


def _run_cell(c, ns):
    fname = "<wf-cell %d:%s>" % (c["i"], c["sha"][:12])
    src = c["src"]
    linecache.cache[fname] = (len(src), None, src.splitlines(True), fname)
    new = c["sha"] not in S.shas
    warns = c.get("warnings")
    lkey = _look_key(c, ns) if c["kind"] == "look" else None
    # a warned cell may bind names nobody can see, and one whose last run recorded something (through a helper) must
    # record it again: both run every time
    if lkey and lkey in S.look and lkey not in S.look_rec and not S.cold and not warns \
            and not any(n not in VERBS and _loads_own(ns.get(n)) for n in c["loads"]):
        _log("cell", i=c["i"], title=c["title"], sha=c["sha"], kind=c["kind"], lkey=lkey, status="ok", cached=True,
             warnings=warns)
        return True
    buf, t0, err, trail = io.StringIO(), time.time(), None, []
    n_say = len(S.say)
    try:
        tree = ast.parse(src, fname)
        _KRUN.update(sites=call_targets(tree), site_n={}, fname=fname)
        last = None
        if c["kind"] != "record" and tree.body and isinstance(tree.body[-1], ast.Expr):
            last = ast.Expression(tree.body.pop().value)
        with contextlib.redirect_stdout(buf):
            exec(compile(tree, fname, "exec"), ns)
            if last is not None:
                v = eval(compile(last, fname, "eval"), ns)
                if v is not None:
                    print(v)
    except BaseException as ex:  # KeyboardInterrupt and SystemExit too: the cell failed and the run ends in error
        err = "%s: %s" % (type(ex).__name__, ex)
        if isinstance(ex, SyntaxError):
            err += " (cell %d line %s)" % (c["i"], ex.lineno)
        trail = _trail(ex.__traceback__)
    out = buf.getvalue()
    if err:  # the ledger keeps where it was raised (the monitor shows it); no command prints a Python traceback
        buf.write("\nerror: %s\n%s" % (err, "".join(x + "\n" for x in trail)))
    binds = {}
    for n in c["binds"]:
        hk = _handles_in(ns.get(n))
        if hk:
            binds[n] = hk
    _log("cell", i=c["i"], title=c["title"], sha=c["sha"], kind=c["kind"], lkey=lkey,
         status="error" if err else "ok", error=err, stdout=buf.getvalue()[-3000:] or None,
         dur_ms=int((time.time() - t0) * 1000), binds=binds or None, warnings=warns)
    if new and warns:
        S.say[n_say:n_say] = ["  warning: " + tty(w, 300) for w in warns]
    if len(S.say) > n_say or err or (c["kind"] == "look" and out.strip() and not S.cold):
        S.say.insert(n_say, "cell %d  %s  [%s]" % (c["i"], tty(c["title"] or "(untitled)", 120), c["kind"]))
        if c["kind"] == "look" and out.strip() and not S.cold:
            S.say += ["  | " + tty(x, 300) for x in out.strip()[:1200].split("\n")]
        if err:
            S.say.append("  x " + tty(err, 300))
            if trail and "(at " not in err:
                S.say.append(tty(trail[-1], 300))
    return not err


def _run_env():
    return {"python": platform.python_version(), "platform": "%s-%s" % (sys.platform, platform.machine()), "wf": VERSION}


def _packages():
    """Versions of the packages loaded when the run ends: what the script imported (gaps 3 and 5)."""
    std = getattr(sys, "stdlib_module_names", ())
    out = {}
    for name, m in list(sys.modules.items()):
        if "." in name or name.startswith("_") or name in std or name == "wf" or m is None:
            continue
        f = getattr(m, "__file__", None)
        if not f or _is_local_file(f):
            continue
        v = getattr(m, "__version__", None)
        if not isinstance(v, str):
            try:
                import importlib.metadata
                v = importlib.metadata.version(name)
            except Exception:
                continue
        out[name] = v
    return dict(sorted(out.items()))


def _pkg_diff(run):
    """Which package versions differ from the run that recorded a result (gap 5)."""
    old = S.pkgs.get(run)
    py_old = (S.env.get(run) or {}).get("python")
    if not old and not py_old:
        return "run %d recorded no package versions" % run
    now = _packages()
    ch = ["%s %s -> %s" % (k, old[k], now[k]) for k in sorted(old or {}) if k in now and now[k] != old[k]]
    if py_old and py_old != platform.python_version():
        ch.insert(0, "python %s -> %s" % (py_old, platform.python_version()))
    return ("versions changed since run %d: " % run + ", ".join(ch)) if ch else "no package version differs from run %d" % run


def _root_of(script):
    return os.path.join(os.path.dirname(os.path.abspath(script)), ".wf")


def exec_script(path, sets=None, cold=False, strict=False, quiet=False, live=False):
    path = os.path.abspath(path)
    try:
        tok = _lock_take(_root_of(path), "exec " + os.path.basename(path))
    except LockBusy as ex:
        print(ex)
        return 3
    try:
        return _exec_locked(path, sets, cold, strict, quiet, live)
    finally:
        _ledger_close()
        _lock_drop(tok)


def _file_overrides(root):
    """The overrides in .wf/overrides.json, or {} when there is none; a file that is not a JSON object is a WfError."""
    p = os.path.join(root, "overrides.json")
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            ov = json.load(f)
    except (OSError, ValueError, RecursionError) as ex:
        raise WfError("wf: .wf/overrides.json is not JSON (%s); fix it or remove it" % tty(ex, 120))
    if not isinstance(ov, dict):
        raise WfError("wf: .wf/overrides.json must be a JSON object of decision names and values, not a %s"
                      % type(ov).__name__)
    return ov


def _exec_locked(path, sets, cold, strict, quiet, live):
    here = os.path.dirname(path)
    text = read_script(path)
    cells = script_cells(text)
    file_ov = _file_overrides(_root_of(path))
    rep = _open(_root_of(path), repair=True)
    S.here = here
    _KRUN.update(sites={}, site_n={}, pos={}, mod={})
    prev = next((e.get("script") for e in reversed(S.events) if isinstance(e, dict) and e.get("t") == "run_start"), None)
    S.run += 1
    S.live_run = S.run
    S.cold = cold
    S.overrides.update(file_ov)
    S.overrides.update(sets or {})
    if file_ov:
        S.say.append("  overrides from .wf/overrides.json: %s" % tty(json.dumps(file_ov, default=str), 160))
    os.makedirs(os.path.join(S.root, "code"), exist_ok=True)
    with open(os.path.join(S.root, "code", "script.py"), "w", encoding="utf-8") as f:
        f.write(text)
    if here not in sys.path:
        sys.path.insert(0, here)  # local modules import as they would with `python analysis.py`
    sys.dont_write_bytecode = True  # a local module edited within a second must not run from a stale .pyc
    i0 = len(S.events)
    _log("run_start", script=os.path.basename(path), script_sha=_sha(text)[:32], n_cells=len(cells),
         overrides=S.overrides or None, cold=True if cold else None, env=_run_env())
    n_notes = len(S.notes)
    if prev and prev != os.path.basename(path):
        S.say.append("  warning: the previous run in this folder was %s; the ledger belongs to the folder, so the runs "
                     "of both scripts are mixed in it" % tty(prev, 80))
    if rep:
        S.say.append("  repaired the ledger: cut a torn last line of %d bytes left by a killed run" % rep["dropped_bytes"])
    mod = types.ModuleType("__wf__")  # a real module, so pickle can find classes the script defines (__wf__.Name)
    sys.modules["__wf__"] = mod
    ns = mod.__dict__
    ns["Handle"] = Handle
    ns.update({v: globals()[v] for v in VERBS})
    status = "ok"
    for c in cells:
        S.cell = c["i"]
        ok = _run_cell(c, ns)
        if live:
            view(path, live=True)
        if not ok:
            status = "error"
            break
    S.cell = None
    S.say += ["  warning: override %s names no decision this run made" % tty(k, 80) for k in sorted(S.overrides)
              if k not in S.decided and status == "ok"]
    S.say += ["  warning: " + tty(x, 300) for x in S.notes[n_notes:]]
    mine = S.events[i0:]
    latest = {}
    for e in mine:
        if e["t"] == "check" and isinstance(e.get("name"), str):
            latest[e["name"]] = e
    blocked = sorted(n for n, e in latest.items() if e.get("blocking") is True and e.get("ok") is not True)
    n_exec = sum(1 for e in mine if e["t"] == "step" and not e.get("cached"))
    n_hit = sum(1 for e in mine if e["t"] == "step" and e.get("cached"))
    n_ver = [e for e in mine if e["t"] == "verify"]
    title, note = ns.get("WF_TITLE"), ns.get("WF_NOTE")
    _log("run_end", status=status, blocked=blocked or None, title=None if title is None else str(title),
         note=None if note is None else str(note), packages=_packages() or None,
         left=S.mem.leaving(status == "ok") or None)
    out = view(path)
    refused = recheck(load_state(path), S.events) if strict else []
    if not quiet:
        head = "wf run %d: %d cells, %d computed, %d reused" % (S.run, len(cells), n_exec, n_hit)
        if cold:
            head = "wf run %d (cold verification): %d of %d results reproduced" % (
                S.run, sum(1 for e in n_ver if e["ok"]), len(n_ver))
        print(head)
        print("\n".join(S.say) if S.say else "  nothing new")
        if blocked:
            print("blocking checks failing: " + ", ".join(tty(b, 80) for b in blocked))
        for x in refused[:20]:
            print("refused: " + tty(x, 300))
        if len(refused) > 20:
            print("refused: ... and %d more" % (len(refused) - 20))
        print("monitor: " + tty(os.path.relpath(out, os.getcwd()), 300))
        caught = _caught_line(mine, path) if status == "ok" else None
        if caught:
            print(caught)
    if status != "ok":
        return 1
    if (strict and (blocked or refused)) or (cold and not all(e["ok"] for e in n_ver)):
        return 2
    return 0


def _caught_line(evs, script):
    """W: the warning that steps failed in a run that ended ok (the script caught the WfError), or None. Labelled,
    never prevented (I7): the run report and `wf submit` print the same line."""
    names = [e.get("name") for e in evs if e.get("t") == "step" and e.get("status") == "error"]
    if not names:
        return None
    return "warning: %d step%s failed and the script went on: %s (wf find %s --status error)" % (
        len(names), "" if len(names) == 1 else "s", tty(", ".join(dict.fromkeys(str(n) for n in names)), 200),
        tty(os.path.relpath(script, os.getcwd()), 120))


# ---------------------------------------------------------------- commands

@command("exec", "run a script; only new work is computed", arg("script"),
         arg("--set", action="append", metavar="NAME=JSON", help="override a decision for this run"),
         arg("--cold", action="store_true", help="ignore the cache and compare every result with the record"),
         arg("--strict", action="store_true", help="exit 2 when a blocking check fails"),
         arg("--live", action="store_true", help="rebuild the monitor after every cell"))
def cmd_exec(a):
    return exec_script(os.path.abspath(a.script), _parse_sets(a.set), cold=a.cold, strict=a.strict, live=a.live)


@command("plan", "show what the script declares, without running it", arg("script"))
def cmd_plan(a):
    script = os.path.abspath(a.script)
    pl = static_plan(script_cells(read_script(script)))
    for n in pl["nodes"]:
        exits = [c for c in pl["checks"] if c["on"] and c["on"][0] == n["id"]]
        print("%-9s %-22s <- %s" % (n["kind"], tty(str(n["label"]) + (" (dynamic)" if n["dynamic"] else ""), 80),
                                   tty(", ".join(n["inputs"]), 200) or "-"))
        if n.get("doc"):
            print("          %s" % tty(n["doc"], 160))
        for c in exits:
            print("          exit: %s%s  %s" % (tty(str(c["name"]), 80), " [blocking]" if c["blocking"] else "",
                                               tty(c["src"], 160)))
    for c in pl["claims"]:
        print("claim     %-22s <- %s" % (tty(str(c["name"]), 80), tty(", ".join(c["refs"]), 200)))
    print("monitor: " + os.path.relpath(view(script), os.getcwd()))
    return 0


@command("status", "one-screen summary of the ledger", arg("script"),
         arg("--at", type=int, metavar="K", help="the status as derived from the events with seq <= K (the page's replay)"))
def cmd_status(a):
    st = load_state(os.path.abspath(a.script), at=a.at)
    s = st["summary"]
    print("%s: %d runs, last %s%s" % (tty(st["meta"]["script"], 120), len(st["runs"]), st["meta"]["status"],
                                      "" if a.at is None else " (as of event %d)" % a.at))
    print("results %d (+%d dead ends, %d failed) | checks %d pass, %d failing, %d flagged | decisions %d (%d revised) | claims %d confirmatory, %d exploratory"
          % (s["results"], s["dead_ends"], s.get("failed", 0), s["checks_pass"], s["checks_block"], s["checks_flag"],
             s["decisions"], s["revised"], s["claims_conf"], s["claims_expl"]))
    for x in st["integrity"][:5]:
        print("ledger: " + tty(x, 300))
    if len(st["integrity"]) > 5:
        print("ledger: ... and %d more" % (len(st["integrity"]) - 5))
    return 0


@command("log", "list ledger events, one line each (the page's ledger view)", arg("script"),
         arg("--from", dest="frm", type=int, metavar="K", help="from event K"),
         arg("--to", type=int, metavar="K", help="up to event K"),
         arg("--kind", metavar="KIND", help="one event type: " + ", ".join(EVENT_TYPES)),
         arg("--limit", type=int, default=30, metavar="N", help="at most N lines (default 30)"))
def cmd_ledger_log(a):
    if a.kind is not None and a.kind not in EVENT_TYPES:  # no event can have it: name the types, as find does (S69)
        print("--kind is one of %s, not '%s'" % (", ".join(EVENT_TYPES), tty(a.kind, 80)))
        return 1
    st = load_state(os.path.abspath(a.script))
    evs = [e for e in st["events"] if (a.frm is None or e["seq"] >= a.frm) and (a.to is None or e["seq"] <= a.to)
           and (a.kind is None or e["t"] == a.kind)]
    if not evs:
        print("no event matches")
        return 0
    lim = max(2, a.limit)
    if len(evs) > lim:
        kinds = sorted({e["t"] for e in evs})
        print("%d events match; the last %d follow. Narrow with --from K, --to K or --kind (%s), or raise --limit"
              % (len(evs), lim - 1, ", ".join(kinds)))
        evs = evs[-(lim - 1):]
    for e in evs:
        print("%6d  run %-3s %-9s %s" % (e["seq"], e["run"], tty(e["t"], 20), tty(e["msg"], 120)))
    return 0


@command("submit", "exit non-zero unless the last run is clean and no blocking check fails", arg("script"))
def cmd_submit(a):
    st = load_state(os.path.abspath(a.script))
    bad = [c["name"] for c in st["checks"] if c.get("live") and c["blocking"] and not c["ok"]]
    refused = recheck(st, S.events)
    if st["meta"]["status"] != "ok" or bad or refused:
        print("not submittable: " + ("last run %s; " % st["meta"]["status"] if st["meta"]["status"] != "ok" else "") +
              ("blocking checks failing: " + ", ".join(tty(b, 80) for b in bad) if bad else "") +
              ("the ledger disagrees with itself" if refused and not bad else ""))
        for x in refused[:20]:
            print("  refused: " + tty(x, 300))
        if len(refused) > 20:
            print("  refused: ... and %d more" % (len(refused) - 20))
        return 2
    for x in st["integrity"][:5]:
        print("ledger: " + tty(x, 300))
    print("submittable: last run ok, no blocking check failing")
    last = st["runs"][-1]["run"] if st["runs"] else None
    caught = _caught_line([e for e in st["events"] if e.get("run") == last], a.script)
    if caught:  # W: labelled, never refused (I7)
        print(caught)
    return 0


@command("review", "record a review of the current version of a result or decision", arg("script"), arg("target"),
         arg("--ok", action="store_true", help="record the verdict ok"),
         arg("--reject", action="store_true", help="record the verdict reject"),
         arg("--by", default="reviewer", help="who reviewed (default reviewer)"),
         arg("--note", default="", help="a note kept with the review"))
def cmd_review(a):
    if a.ok == a.reject:  # a review with no verdict used to record ok, and check_reviewed gates on it
        print("review takes exactly one verdict: --ok or --reject")
        return 1
    script = os.path.abspath(a.script)
    try:
        tok = _lock_take(_root_of(script), "review " + os.path.basename(script))
    except LockBusy as ex:
        print(ex)
        return 3
    try:
        _open(_root_of(script), repair=True)
        st = load_state(script)
        hit = [n for n in st["nodes"].values() if n["current"] and (n["name"] == a.target or n["key"] == a.target)]
        if not hit:
            print("no current result or decision named '%s'" % tty(a.target, 80))
            return 1
        _log("review", key=hit[-1]["key"], name=hit[-1]["name"], verdict="reject" if a.reject else "ok", by=a.by,
             note=a.note or None)
        view(script)
        print("review recorded for %s %s" % (tty(hit[-1]["name"], 80), hit[-1]["key"]))
        return 0
    finally:
        _ledger_close()
        _lock_drop(tok)


# A patch is data (contracts/README.md section 11): each check names a form and fills its slots, and the line is
# written from this table (N the name, R the reference, the slots by name), never from the patch.
_PATCH_FORMS = {"rows": (("n",), 'check({N}, {R}, lambda d: d["rows"] >= {n})'),
                "nulls": ((), 'check({N}, {R}, lambda d: d["nulls"] == 0)'),
                "field": (("field", "op", "value"), 'check({N}, {R}, lambda d: d[{field}] {op} {value})'),
                "keep": (("other",), 'check_rows({N}, {R}, {other})'),
                "budget": ((), 'check_budget({N}, {R})'),
                "notfrom": (("other",), 'check_lineage({N}, {R}, must_not=[{other}])'),
                "from": (("fn",), 'check_lineage({N}, {R}, must=[{fn}])'),
                "reviewed": ((), 'check_reviewed({N}, {R})'),
                "conf": ((), 'check_confirmatory({N}, {R})')}
_PATCH_OPS = ("<", "<=", ">", ">=", "==", "!=")
_PATCH_WANT = {"n": "a whole number of at least 1", "field": "text with no control or separator characters", "op": "one of " + " ".join(_PATCH_OPS),
               "value": "a number written as text, such as \"0.1\" or \"-2e-3\"", "fn": "a Python identifier"}
_PATCH_MAX_FILE = 1 << 20


def _patch_ref(v, refs):
    """A reference as Python (res[k] -> res["k"], x[0] stays), or None when it is not the var of a current result."""
    if not (isinstance(v, str) and v in refs):
        return None
    m = re.fullmatch(r"(?s)([^\[\]]+)\[(.*)\]", v)
    if m and m[1].isidentifier():
        # V: an integer only when the key is written as Python writes an int (res["007"] is a string key)
        return m[1] + "[%s]" % (m[2] if re.fullmatch(r"0|-?[1-9][0-9]*", m[2]) else js_json(m[2]))
    return v if v.isidentifier() else None


def _patch_slot(k, v, refs):
    """A slot's value as it is written into the line, or None when the slot does not take it."""
    if k == "n":
        return str(v) if type(v) is int and v >= 1 else None
    if k == "field":
        return js_json(v) if isinstance(v, str) and v and tty(v, 0) == v else None  # as the page writes it
    if k == "op":
        return v if v in _PATCH_OPS else None
    if k == "value":
        return v if isinstance(v, str) and re.fullmatch(r"-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?", v) else None
    if k == "fn":
        return js_json(v) if isinstance(v, str) and v.isidentifier() else None
    return _patch_ref(v, refs)  # other


def _patch_lines(patch, text, refs=None):
    """(problems, lines): why a patch from the monitor may not be applied, or the lines it appends. `refs` maps each
    var to the names of the current results that have it (_patch_refs)."""
    refs = refs or {}
    if not isinstance(patch, dict):
        return ["the patch is not a JSON object"], []
    if patch.get("wf_patch") == 1:
        return ["this patch was made by an older monitor (wf_patch 1): compose it again in a monitor built by this wf"], []
    probs, lines, sha = [], [], _sha(text)[:32]
    if patch.get("wf_patch") != 2:
        probs.append("wf_patch must be 2, not %s" % tty(json.dumps(patch.get("wf_patch")), 40))
    extra = sorted(set(patch) - {"wf_patch", "script", "script_sha", "title", "checks"})
    if extra:
        probs.append("the patch has unknown keys: %s" % tty(", ".join(extra), 120))
    if patch.get("script_sha") != sha:
        probs.append("the script changed after the patch was made (patch script_sha %s, script now %s): make it again "
                     "from a monitor built from the current script" % (tty(patch.get("script_sha"), 32), sha))
    t = patch.get("title")
    if not (isinstance(t, str) and 1 <= len(t) <= 120 and tty(t, 0) == t):
        probs.append("the title must be one line of 1 to 120 characters with no control or separator characters")
    cks = patch.get("checks")
    if not (isinstance(cks, list) and 1 <= len(cks) <= 50):
        return probs + ["checks must be a list of 1 to 50 checks"], []
    used = {str(c["name"]) for c in static_plan(script_cells(text))["checks"]}
    for i, c in enumerate(cks, 1):
        form = c.get("form") if isinstance(c, dict) else None
        if form not in _PATCH_FORMS:
            probs.append("check %d: the form must be one of %s, not %s" % (i, ", ".join(_PATCH_FORMS), tty(json.dumps(form), 40)))
            continue
        slots, tpl = _PATCH_FORMS[form]
        keys = set(c) - {"form", "name", "on", "blocking"}
        if keys != set(slots):
            probs.append("check %d: form %s takes %s%s" % (i, form, "the slots " + ", ".join(slots) if slots else "no slots",
                                                         ", not " + tty(", ".join(sorted(keys)), 120) if keys else ""))
            continue
        nm = c.get("name")
        if not (isinstance(nm, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,119}", nm)):
            probs.append("check %d: the name must be letters, digits and _ (1 to 120, not starting with a digit), not %s"
                         % (i, tty(json.dumps(nm), 60)))
        elif nm in used:
            probs.append("check %d: a check named '%s' is already in the script or earlier in the patch" % (i, nm))
        used.add(nm)
        vals = {"N": json.dumps(nm), "R": _patch_ref(c.get("on"), refs)}
        vals.update({k: _patch_slot(k, c[k], refs) for k in slots})
        for k, slot in [("on", "R")] + [(k, k) for k in slots]:
            if k in ("on", "other") and vals[slot] is not None and len(refs[c[k]]) > 1:  # V: the name is ambiguous
                probs.append("check %d: %s '%s' names %d current results (%s): a check appended at the end of the script "
                             "would take the last one, so give them distinct names"
                             % (i, k, tty(c[k], 60), len(refs[c[k]]), tty(", ".join(refs[c[k]]), 200)))
            elif vals[slot] is None:
                probs.append("check %d: %s %s is not %s" % (i, k, tty(json.dumps(c.get(k)), 60), _PATCH_WANT.get(k) or (
                    "the var of a current recorded result, as the monitor shows it" if refs else
                    "a recorded result: no run is recorded yet, so run the script first")))
        if c.get("blocking") not in (None, True, False):
            probs.append("check %d: blocking must be true or false" % i)
        if not probs:
            line = tpl.format(**vals)
            line = line[:-1] + ", blocking=True)" if c.get("blocking") else line
            try:  # V: every line written must parse, so a patch can never leave a script that no command reads
                ast.parse(line)
                lines.append(line)
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                probs.append("check %d: the line it would write does not parse as Python: %s" % (i, tty(line, 200)))
    return list(dict.fromkeys(probs)), lines


def _patch_refs(script):
    """The references a patch may use: the `var` of every current recorded result, as the monitor shows it, mapped to
    the names of the current results that have it, in order of first appearance (V: a var they share is refused)."""
    try:
        st = load_state(script)
    except WfError:
        return {}
    refs = {}
    for n in sorted(st["nodes"].values(), key=lambda n: n["first_seq"]):
        if n.get("current") and isinstance(n.get("var"), str):
            refs.setdefault(n["var"], []).append(str(n["name"]))
    return refs


def _patch_read(path):
    """The patch file as JSON, or a WfError of one line (missing, too large, not JSON, nested too deeply)."""
    try:
        if os.path.getsize(path) > _PATCH_MAX_FILE:
            raise WfError("the patch file is larger than 1 MB")
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, UnicodeDecodeError) as ex:
        raise WfError("the patch could not be read: %s" % tty(ex, 160))
    except ValueError as ex:
        raise WfError("the patch is not JSON: %s" % tty(ex, 160))
    except (RecursionError, MemoryError):
        raise WfError("the patch is not JSON wf can read: it nests too deeply")


@command("apply", "append checks composed in the monitor to the script, after validation", arg("script"), arg("patch"))
def cmd_apply(a):
    script = os.path.abspath(a.script)
    text = read_script(script)
    try:
        tok = _lock_take(_root_of(script), "apply " + os.path.basename(script))
    except LockBusy as ex:
        print(ex)
        return 3
    try:
        try:
            patch = _patch_read(a.patch)
            probs, lines = _patch_lines(patch, text, _patch_refs(script))
        except WfError as ex:
            probs = [str(ex)]
        if probs:
            print("wf apply: the patch was not applied and nothing changed:")
            print("\n".join("  " + tty(p, 300) for p in probs[:20]))
            if len(probs) > 20:
                print("  ... and %d more" % (len(probs) - 20))
            return 1
        n0 = len(split_cells(text))
        with open(script, "a", encoding="utf-8") as f:
            f.write("\n\n# %%%% %s\n%s\n" % (patch["title"], "\n".join(lines)))
        print("wf apply: appended %d check%s to %s as cell %d (not run yet):" % (
            len(lines), "" if len(lines) == 1 else "s", tty(os.path.basename(script), 120), n0))
        print("\n".join("  " + tty(x, 300) for x in lines))
        print("run: wf exec %s" % tty(os.path.basename(script), 120))
        return 0
    finally:
        _lock_drop(tok)


@command("gc", "remove the cache files of results that are not current; the ledger is not touched", arg("script"))
def cmd_gc(a):
    script = os.path.abspath(a.script)
    root = _root_of(script)
    if not os.path.isdir(os.path.join(root, "cache")):
        print("gc: no cache beside %s" % os.path.basename(script))
        return 0
    try:
        tok = _lock_take(root, "gc " + os.path.basename(script))
    except LockBusy as ex:
        print(ex)
        return 3
    try:
        _open(root)  # read only: gc never writes the ledger
        cache, gone, kept = os.path.join(root, "cache"), [], 0
        for f in sorted(os.listdir(cache)):
            key = f.split(".")[0]
            if S.mem.current(key) and f == os.path.basename(_cpath(key)):
                kept += 1
                continue
            p = os.path.join(cache, f)
            size = os.path.getsize(p)
            os.remove(p)
            e = S.idx.get(key)
            why = ("partial write" if f.endswith(".tmp") else "not in ledger" if e is None else
                   "older format" if S.mem.current(key) else "dead end")
            gone.append((e["name"] if e else "?", key, size, why))
        for name, key, size, why in gone[:30]:
            print("  removed %-20s %s  %-13s %s bytes" % (name, key[:12], why, format(size, ",")))
        if len(gone) > 30:
            print("  ... and %d more" % (len(gone) - 30))
        print("gc: removed %d cache file%s, %s bytes freed; kept %d current; the ledger is unchanged"
              % (len(gone), "" if len(gone) == 1 else "s", format(sum(g[2] for g in gone), ","), kept))
        return 0
    finally:
        _ledger_close()
        _lock_drop(tok)
````
<!-- wf:end -->

### `wf/cli.py`

<!-- wf:file wf/cli.py -->
````python
"""Command line: `python -m wf <command> script.py ...`, or `python wf.py ...` for the single-file build."""
import argparse, os, sys, tempfile, time, traceback

from . import export, kernel, monitor, query  # noqa: F401  importing a module registers its commands
from .base import COMMANDS, VERSION, WfError, tty


def _one_line(msg):
    """An error as one line on stderr (contracts section 12): no command prints a Python traceback."""
    try:
        sys.stdout.flush()
    except Exception:
        pass
    s = tty(msg, 400)
    sys.stderr.write((s if s.startswith("wf") else "wf: " + s) + "\n")


def main(argv=None):
    sys.modules.setdefault("wf", sys.modules[__name__])  # single-file build: `from wf import *` in a script finds this file
    for f in (sys.stdout, sys.stderr):  # a lone surrogate or an unencodable name prints escaped, never raises
        try:
            f.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(prog="wf", description="wf: run an analysis as a recorded, reproducible workflow")
    ap.add_argument("--version", action="version", version="wf " + VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, c in sorted(COMMANDS.items(), key=lambda kv: kv[1]["order"]):
        p = sub.add_parser(name, help=c["help"])
        for names, kw in c["args"]:
            p.add_argument(*names, **kw)
    a = ap.parse_args(argv)
    try:
        return COMMANDS[a.cmd]["fn"](a) or 0
    except WfError as ex:
        _one_line(str(ex))
        return 1
    except KeyboardInterrupt:
        _one_line("wf: interrupted")
        return 130
    except OSError as ex:
        _one_line("wf: %s%s" % (ex.strerror or ex, ": %s" % ex.filename if getattr(ex, "filename", None) else ""))
        return 1
    except (RecursionError, MemoryError) as ex:
        _one_line("wf: %s: the input nests too deeply or is too large" % type(ex).__name__)
        return 1
    except Exception as ex:  # a bug in wf: one line, and the traceback in a file beside the script
        return _crash(a, ex)


def _crash(a, ex):
    """An exception wf did not expect (contracts section 12): one line, and the traceback in .wf/crash-<UTC time>.txt
    beside the script, or in the temp directory when .wf cannot be written."""
    sc, tb, path = getattr(a, "script", None), traceback.format_exc(), "(nowhere: no folder could be written)"
    name = "crash-%s.txt" % time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    dirs = ([os.path.join(os.path.dirname(os.path.abspath(sc)), ".wf")] if isinstance(sc, str) else []) + [tempfile.gettempdir()]
    for d in dirs:
        try:
            with open(os.path.join(d, name), "w", encoding="utf-8", errors="backslashreplace") as f:
                f.write(tb)
            path = os.path.join(d, name)
            break
        except OSError:
            continue
    _one_line("wf: internal error (%s: %s); the traceback is in %s" % (type(ex).__name__, tty(ex, 160), path))
    return 1
````
<!-- wf:end -->

### `wf/__init__.py`

<!-- wf:file wf/__init__.py -->
````python
"""wf: a small kernel for agent-run analytical workflows.

Four verbs record what any analysis does:

    step(fn, *inputs, **params)    compute something        -> Handle
    decide(name, value, why=...)   fix a choice              -> Handle
    check(name, on, predicate)     assert a condition        -> bool
    claim(name, template, **h)     state a conclusion; its numbers are filled in from results

Run a `# %%` script with `python -m wf exec analysis.py` (or `python wf.py exec analysis.py`). Every run re-executes the
script from the top; results are cached by hash, so only new work runs. The ledger
(.wf/ledger.jsonl, append-only) is the single source of truth for the HTML monitor
and for the notebook export.

Standard library only. pandas / numpy are used when the analysis itself uses them.
"""
from .base import VERSION, WfError
from .kernel import (Handle, check, check_budget, check_confirmatory, check_lineage, check_reviewed, check_rows, claim,
                     decide, ref, register_digester, register_serializer, step, trials)

__version__ = VERSION
__all__ = ["step", "decide", "trials", "check", "check_rows", "check_budget", "check_lineage", "check_confirmatory",
           "check_reviewed", "claim", "ref", "register_digester", "register_serializer", "Handle", "WfError"]
````
<!-- wf:end -->

### `wf/__main__.py`

<!-- wf:file wf/__main__.py -->
````python
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
````
<!-- wf:end -->

### `wf/monitor.template.html`

<!-- wf:file wf/monitor.template.html -->
````html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>wf workflow monitor</title>
<style>
:root{ /* plan: a ledger you can scrub. Mono for names and hashes, hairline rules, one ink-blue accent; pass/flag/fail colors are separate from the accent */
  --paper:#f4f5f8; --card:#ffffff; --ink:#141922; --muted:#5c6574; --line:#dbe0e8; --accent:#1d4ed0; --accent-soft:#e6ecfc;
  --ok:#16764a; --ok-soft:#e1f2e8; --bad:#be3427; --bad-soft:#fbe5e2; --warn:#a35f00; --warn-soft:#fbedd3;
  --sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  --mono:ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,"Liberation Mono",monospace; color-scheme:light }
@media (prefers-color-scheme:dark){ :root:not([data-theme="light"]){ --paper:#0f1218; --card:#171b24; --ink:#e8ebf1; --muted:#9aa4b3; --line:#2b313d; --accent:#84a6ff; --accent-soft:#1b2744;
  --ok:#52c48d; --ok-soft:#173326; --bad:#ff8375; --bad-soft:#3d1d1a; --warn:#eeb04c; --warn-soft:#3a2b10; color-scheme:dark } }
:root[data-theme="dark"]{ --paper:#0f1218; --card:#171b24; --ink:#e8ebf1; --muted:#9aa4b3; --line:#2b313d; --accent:#84a6ff; --accent-soft:#1b2744;
  --ok:#52c48d; --ok-soft:#173326; --bad:#ff8375; --bad-soft:#3d1d1a; --warn:#eeb04c; --warn-soft:#3a2b10; color-scheme:dark }
*{box-sizing:border-box} html,body{margin:0} [hidden]{display:none!important}
body{background:var(--paper);color:var(--ink);font:15px/1.5 var(--sans);-webkit-text-size-adjust:100%;overflow-wrap:anywhere}
.wrap{max-width:1240px;margin:0 auto;padding:0 16px} a{color:var(--accent)} :focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
</head>
<body>

<style>
.top{padding-top:18px}
.eyebrow{margin:0;color:var(--muted);font:12px/1.5 var(--mono)}
h1{font:600 22px/1.25 var(--sans);margin:4px 0 8px;text-wrap:balance}
.pill{display:inline-block;font:600 12px/1 var(--sans);padding:5px 9px;border-radius:999px;border:1px solid currentColor;vertical-align:3px;margin-left:4px;white-space:nowrap}
.pill.ok{color:var(--ok);background:var(--ok-soft)} .pill.bad{color:var(--bad);background:var(--bad-soft)} .pill.warn{color:var(--warn);background:var(--warn-soft)}
.note{margin:0 0 12px;color:var(--muted);font-size:13px;max-width:70ch}
.chip{display:inline-block;font:600 11px/1.15 var(--sans);padding:4px 7px;border-radius:4px;border:1px solid var(--line);color:var(--muted);background:var(--card);max-width:100%}
.chip.ok{color:var(--ok);background:var(--ok-soft);border-color:transparent} .chip.bad{color:var(--bad);background:var(--bad-soft);border-color:transparent}
.chip.warn{color:var(--warn);background:var(--warn-soft);border-color:transparent} .chip.acc{color:var(--accent);background:var(--accent-soft);border-color:transparent}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(138px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);margin:0}
.stats div{background:var(--card);padding:9px 12px;min-width:0}
.stats dt{font-size:12px;color:var(--muted)} .stats dd{margin:0;font:600 18px/1.3 var(--mono);font-variant-numeric:tabular-nums}
.stats small{display:block;font:12px/1.35 var(--sans);color:var(--muted);font-weight:400}
.env{margin:0 0 10px;font-size:12.5px;color:var(--muted)} .env summary{cursor:pointer;font:12px/1.5 var(--mono);color:var(--muted)}
.live{margin:0 0 10px;font-size:13px;color:var(--warn)}
</style>
<header class="top wrap">
  <p class="eyebrow" id="m-eyebrow"></p>
  <h1><span id="m-title"></span> <span class="pill" id="m-status"></span></h1>
  <p class="note" id="m-note" hidden><span class="chip">Sample data</span> <span id="m-note-text"></span></p>
  <p class="live" id="m-live" hidden>A run is open. This page reloads every two seconds until it ends.</p>
  <details class="env" id="m-env" hidden><summary id="m-env-sum"></summary><div id="m-env-body"></div></details>
  <dl class="stats" id="stats"></dl>
</header>

<style>
.replay{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;margin-top:14px}
.replay input{flex:1 1 180px;min-width:0;accent-color:var(--accent)}
.replay p{flex:1 1 100%;margin:0;font:12px/1.45 var(--mono);color:var(--muted);min-height:2.9em}
button,.btn{font:600 13px/1.2 var(--sans);padding:7px 12px;border:1px solid var(--muted);background:var(--card);color:var(--ink);border-radius:6px;cursor:pointer;text-decoration:none;display:inline-block;max-width:100%}
button:hover,.btn:hover{border-color:var(--ink)} button.pri,.btn.pri{background:var(--accent);border-color:var(--accent);color:var(--card)}
button[aria-pressed="true"]{background:var(--accent-soft);border-color:var(--accent);color:var(--accent)}
button:disabled{opacity:.45;cursor:default}
</style>
<section class="replay wrap" aria-label="Ledger replay">
  <button type="button" id="play">Replay</button>
  <input type="range" id="seq" min="0" max="0" step="1" value="0" aria-label="Position in the ledger">
  <button type="button" id="latest">Latest</button>
  <p id="cap" aria-live="polite"></p>
</section>

<style>
.views{display:flex;gap:2px;overflow-x:auto;border-bottom:1px solid var(--line);margin-top:6px}
@media (max-width:640px){.views{flex-wrap:wrap;overflow-x:visible} .views a{padding:9px 10px}}
.views a{flex:none;padding:9px 12px;font:600 14px/1 var(--sans);color:var(--muted);text-decoration:none;border-bottom:2px solid transparent}
.views a:focus-visible{outline-offset:-2px}
.views a[aria-current="page"]{color:var(--ink);border-bottom-color:var(--accent)}
.views a span{font:12px var(--mono);color:var(--muted);margin-left:3px}
main{padding:14px 16px 56px}
h2{font:600 16px/1.3 var(--sans);margin:0 0 4px} h3{font:600 12px/1.3 var(--sans);color:var(--muted);margin:16px 0 5px}
.lead{margin:0 0 12px;color:var(--muted);font-size:13.5px;max-width:74ch}
.mono{font-family:var(--mono)} .k{font-size:12.5px;color:var(--muted);margin:4px 0}
pre.code{font:12px/1.5 var(--mono);background:var(--paper);border:1px solid var(--line);border-radius:4px;padding:9px 10px;overflow-x:auto;margin:6px 0;white-space:pre;tab-size:4;overflow-wrap:normal}
.scroll{overflow-x:auto;max-width:100%}
table.t{border-collapse:collapse;font:12px/1.4 var(--mono)} .t th,.t td{padding:3px 9px 3px 0;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
.t th{font-weight:600;color:var(--muted)} .t td.r,.t th.r{text-align:right;font-variant-numeric:tabular-nums}
dl.kv{display:grid;grid-template-columns:minmax(0,max-content) minmax(0,1fr);gap:2px 14px;margin:4px 0;font:12.5px/1.5 var(--mono)} dl.kv dt{color:var(--muted)} dl.kv dd{margin:0}
ul.plain{list-style:none;margin:4px 0;padding:0} ul.plain li{padding:6px 0;border-bottom:1px solid var(--line);font-size:13.5px} ul.plain li:last-child{border-bottom:0} ul.plain.card{padding:4px 14px}
.row{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:baseline} .row>*{min-width:0}
a.nl{font-family:var(--mono);font-size:12.5px} .grow{flex:1 1 200px;min-width:0}
</style>
<nav class="views wrap" aria-label="Views">
  <a href="#graph">Graph</a><a href="#script">Script</a><a href="#claims">Claims<span id="c-claims"></span></a><a href="#decisions">Decisions<span id="c-decisions"></span></a>
  <a href="#checks">Checks<span id="c-checks"></span></a><a href="#ask">Ask</a><a href="#ledger">Ledger<span id="c-ledger"></span></a><a href="#export">Export</a>
</nav>

<main class="wrap">

<style>
.tools{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin-bottom:8px;font-size:13px;color:var(--muted)}
.tools label{display:inline-flex;gap:6px;align-items:center;color:var(--ink)} .tools .z button{padding:5px 9px}
.find{position:relative;flex:1 1 220px;min-width:0;max-width:420px}
.find input{width:100%}
.qres{list-style:none;margin:4px 0 0;padding:4px;border:1px solid var(--line);background:var(--card);border-radius:4px;max-height:320px;overflow-y:auto}
.qres button{display:block;width:100%;text-align:left;border:0;border-radius:4px;padding:5px 7px;font:12.5px/1.35 var(--mono);color:var(--ink);background:none}
.qres button:hover{background:var(--accent-soft)} .qres button span{color:var(--muted);font-family:var(--sans);font-weight:400}
.qres li.k{padding:4px 7px;margin:0}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:var(--muted);margin:8px 0 0} .legend svg{vertical-align:-3px;margin-right:4px}
.split{display:grid;grid-template-columns:minmax(0,1fr);gap:14px;align-items:start}
@media (min-width:1000px){.split{grid-template-columns:minmax(0,1fr) 420px} #detail{position:sticky;top:10px;max-height:calc(100vh - 20px);overflow-y:auto}}
#g{border:1px solid var(--line);background:var(--card);overflow-x:auto;overflow-y:hidden;border-radius:4px}
#g svg{display:block;margin:0 auto}
.n{cursor:pointer} .n:focus{outline:none}
.n .box{fill:var(--card);stroke:var(--muted);stroke-width:1} .n .ring{fill:none;stroke:var(--accent);stroke-width:1.4}
.n .stack{fill:var(--card);stroke:var(--muted);stroke-width:1}
.n .fr{fill:none;stroke:var(--ink);stroke-width:2;display:none} .n:focus-visible .fr{display:inline}
.n .seal{fill:var(--warn)} .n text{pointer-events:none}
.n text.nm{font:600 12px var(--mono);fill:var(--ink)} .n text.sb{font:11px var(--sans);fill:var(--muted)}
.n.k-claim .box{fill:var(--accent-soft)} .n.k-count .box{stroke-dasharray:1.5 2.5} .n.k-ref .box{stroke-width:2.2;stroke-dasharray:8 2 1 2}
.n.k-group .box{stroke-width:1.3}
.n.planned .box{stroke-dasharray:5 3} .n.planned text.nm{fill:var(--muted)}
.n.dead{opacity:.48} .n.dead .box{stroke-dasharray:5 3}
.n.err .box{stroke:var(--bad);stroke-width:1.6}
.n.sel .box,.n:focus-visible .box{stroke:var(--accent);stroke-width:2.4} .n.active .box{stroke:var(--accent);stroke-width:2.4;fill:var(--accent-soft)}
.n.dim{opacity:.2}
.b{stroke:var(--card);stroke-width:1.5} .b.ok{fill:var(--ok)} .b.bad{fill:var(--bad)} .b.warn{fill:var(--warn)}
.e{fill:none;stroke:var(--muted);stroke-width:1.1;opacity:.7} .e.dec{stroke-dasharray:5 3} .e.ev,.e.cnt{stroke-dasharray:1.5 3.5}
.e.pl{opacity:.3} .e.hl{stroke:var(--accent);stroke-width:1.9;opacity:1} .e.dim{opacity:.1}
.ah{fill:var(--muted)} .ah2{fill:var(--accent)}
#detail{border:1px solid var(--line);background:var(--card);border-radius:4px;padding:14px 14px 16px;min-width:0}
#detail h2{font-family:var(--mono)} .chips{display:flex;flex-wrap:wrap;gap:5px;margin:6px 0 2px}
.acts{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px} details summary{cursor:pointer;font:600 12px var(--sans);color:var(--muted);margin-top:14px}
</style>
<section id="v-graph">
  <div class="tools">
    <div class="find" role="search">
      <input type="search" id="q" placeholder="Find a node: name, variable or key" aria-label="Find a node by name, variable or key" autocomplete="off" aria-controls="q-res">
      <ul class="qres" id="q-res" hidden></ul>
    </div>
    <label><input type="checkbox" id="dead"> Show dead ends <span class="mono" id="dead-n"></span></label>
    <button type="button" id="grp" aria-pressed="false" hidden>Group similar nodes</button>
    <span class="z"><button type="button" id="zout" aria-label="Zoom out">-</button> <button type="button" id="zin" aria-label="Zoom in">+</button> <button type="button" id="zfit">Fit width</button></span>
    <button type="button" id="lin" aria-pressed="false">Trace lineage of selection</button>
  </div>
  <div class="split">
    <div>
      <div id="g" tabindex="0" aria-label="Workflow graph, scrolls sideways"></div>
      <p class="legend" id="legend"></p>
    </div>
    <aside id="detail" tabindex="-1" aria-live="polite" aria-label="Selected node"></aside>
  </div>
</section>

<style>
.cell{border:1px solid var(--line);background:var(--card);border-radius:4px;margin-bottom:10px;min-width:0}
.cell header{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:baseline;padding:8px 12px;border-bottom:1px solid var(--line)}
.cell header b{font:600 13px var(--mono)} .cell pre.code{border:0;border-radius:0;margin:0;background:none;max-height:340px;overflow:auto}
.cell pre.out{border-top:1px dashed var(--line);background:var(--paper);color:var(--muted)}
.cell .warns{margin:0;padding:6px 12px;border-bottom:1px solid var(--line);font-size:12.5px;color:var(--warn)}
</style>
<section id="v-script" hidden>
  <p class="lead">The script is the deliverable. Every run executes it from the top and reuses cached results, so a cell marked reused cost nothing. Look cells are scratch: free to write, logged, and not citable in a claim.</p>
  <div id="script-list"></div>
</section>

<style>
.card{border:1px solid var(--line);background:var(--card);border-radius:4px;padding:13px 14px;margin-bottom:10px;min-width:0}
.card.conf{border-left:4px solid var(--accent)} .card.expl{border-left:4px dashed var(--muted)}
.claim{font-size:15.5px;line-height:1.55;margin:8px 0 6px;max-width:70ch}
a.num{font:600 14px var(--mono);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px}
textarea,select,input[type=text],input[type=search]{font:13px/1.45 var(--mono);color:var(--ink);background:var(--card);border:1px solid var(--muted);border-radius:4px;padding:6px 8px;max-width:100%}
textarea{width:100%;resize:vertical} select,input[type=text]{width:100%;min-width:0} .err{color:var(--bad);font-size:12.5px;margin:4px 0 0} .form{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;max-width:640px} .form label{display:grid;grid-template-columns:minmax(0,1fr);gap:3px;font-size:12.5px;color:var(--muted)}
</style>
<section id="v-claims" hidden>
  <p class="lead">A claim is a sentence whose numbers are filled in from recorded results. Tap a number to open the result it came from. A claim is confirmatory only when every choice behind it was fixed before its protected data was first used.</p>
  <div id="claims-list"></div>
</section>

<section id="v-decisions" hidden>
  <p class="lead">Decisions are judgment stored as data. Change a value here and export: downstream results recompute from the same code, with no agent, as long as the code already takes that choice as an input.</p>
  <div id="decisions-list"></div>
  <div class="card" id="ovbox" hidden>
    <h2>Overrides in effect</h2>
    <p class="k">Rerun the script with these values, or export a notebook from the Export view. Nothing on this page writes to disk.</p>
    <pre class="code" id="ovcmd"></pre>
    <button type="button" id="ovcopy">Copy command</button>
  </div>
</section>

<section id="v-checks" hidden>
  <p class="lead">Checks report while you explore and block only at submit. Four families come from the ledger itself: contract (a predicate on a result), order, lineage and count. Review is a fifth: an approval bound to one exact version.</p>
  <div id="checks-list"></div>
  <div class="card">
    <h2>Draft checks</h2>
    <p class="k">Pick a result and a condition, then add the line to a patch. The page never edits the script: copy or download the patch and run the command below. It checks the patch against the script as it is now, appends one cell, and does not run it.</p>
    <form class="form" id="mk">
      <label>Result <select id="mk-on"></select></label>
      <label>Condition <select id="mk-tpl"></select></label>
      <label id="mk-val-l"><span id="mk-val-t">Value</span> <input type="text" id="mk-val" autocomplete="off"></label>
      <label id="mk-other-l">Other result <select id="mk-other"></select></label>
      <label>Name <input type="text" id="mk-name" autocomplete="off"></label>
      <label style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="mk-block" style="flex:none"> <span>Blocking: wf submit refuses while it fails</span></label>
    </form>
    <pre class="code" id="mk-out"></pre>
    <p class="err" id="mk-err" hidden></p>
    <div class="acts"><button type="button" class="pri" id="mk-add">Add to patch</button><button type="button" id="mk-clear">Clear patch</button></div>
    <h3 id="mk-ph">Patch</h3>
    <pre class="code" id="mk-patch"></pre>
    <p class="k" id="mk-lines-l" hidden>wf apply appends these lines to the script, as one cell:</p>
    <pre class="code" id="mk-lines" hidden></pre>
    <div class="acts"><button type="button" id="mk-copy">Copy patch</button><button type="button" id="mk-dl">Download wf-patch.json</button><button type="button" id="mk-cmd">Copy apply command</button></div>
    <pre class="code" id="mk-apply"></pre>
  </div>
</section>

<style>
#ledger-list{border:1px solid var(--line);background:var(--card);border-radius:4px}
.ev{display:grid;grid-template-columns:44px 46px minmax(0,1fr);gap:8px;padding:5px 10px;border-bottom:1px solid var(--line);font:12px/1.45 var(--mono);cursor:pointer;color:var(--ink);text-decoration:none}
.ev:last-child{border-bottom:0} .ev span:first-child,.ev span:nth-child(2){color:var(--muted)} .ev.at{background:var(--accent-soft)} .ev.fail span:last-child{color:var(--bad)} .ev.runstart{background:var(--paper);font-weight:600}
.ev:focus-visible{outline-offset:-2px}
</style>
<section id="v-ledger" hidden>
  <p class="lead">The ledger is append-only and is the only thing this page reads. Tap an event to move the graph to that moment.</p>
  <div class="tools"><label><input type="checkbox" id="hidereuse" checked> Hide cache reuse and unchanged repeats</label></div>
  <div id="ledger-list"></div>
  <div class="acts"><button type="button" id="ledger-more" hidden></button></div>
</section>

<section id="v-ask" hidden>
  <p class="lead">The ledger read as a small knowledge graph. These are the answers an agent gets from the command line, word for word. Nothing here was written by a model: each answer is derived from the recorded nodes and edges, fits one screen, and every name in it can go straight into the next question.</p>
  <div class="form"><label>Question <select id="ask-q"></select></label></div>
  <pre class="code" id="ask-out" style="margin-top:10px;white-space:pre-wrap;overflow-wrap:anywhere"></pre>
  <p class="k" id="ask-n"></p>
</section>

<section id="v-export" hidden>
  <p class="lead">Pick a claim, a result or the whole script. A notebook for a claim or a result holds only the script cells it depends on, plus a small shim that turns the verbs into plain calls and compares every recomputed result with the recorded hash. It runs without an agent and without wf installed.</p>
  <div class="form">
    <label>Target <select id="ex-target"></select></label>
  </div>
  <div class="card" style="margin-top:10px">
    <div id="ex-info"></div>
    <p class="k" id="ex-whatif">With an override set in the Decisions view, the notebook is a what-if: results downstream of the override are expected to differ, and the claims keep their original wording. The report prints a what-if banner directly above the claims, so their sentences are not read as findings of the new values.</p>
    <div class="acts"><button type="button" class="pri" id="ex-copy">Copy notebook JSON</button><button type="button" id="ex-dl" hidden>Download .ipynb</button><button type="button" id="ex-cmd">Copy rerun command</button></div>
    <p class="k" id="ex-hint">Paste into a file named rerun.ipynb. If copying is blocked, select the text below.</p>
    <textarea id="ex-text" rows="9" readonly aria-label="Notebook JSON"></textarea>
  </div>
</section>

</main>

<script type="application/json" id="wf-data">/*WF_DATA*/{}</script>
<script>
(function () {
'use strict';
/* The page is a pure function of the island (I1). It never writes to disk (I11) and makes no network request (I9). */
let D = null;
try { D = JSON.parse(document.getElementById('wf-data').textContent); } catch (e) { D = null; }
if (!D || typeof D !== 'object') D = {};
const DEF = {meta: {title: 'No ledger yet', script: '', status: 'planned', generated: ''}, runs: [], nodes: {}, order: [], cells: [], decisions: [], checks: [],
  claims: [], reviews: [], counts: {groups: [], budgets: []}, events: [], summary: {}, frozen: {trials: {}, checks: {}}, plan: {nodes: [], checks: [], claims: []},
  export: {shim: ''}, ask: []};
Object.keys(DEF).forEach(k => { if (D[k] == null) D[k] = DEF[k]; });
['nodes', 'checks', 'claims'].forEach(k => { if (D.plan[k] == null) D.plan[k] = []; });
const N = D.nodes, EV = D.events, maxSeq = EV.length ? EV[EV.length - 1].seq : 0;
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const evBySeq = new Map(EV.map(e => [e.seq, e]));
const $ = (s, r) => (r || document).querySelector(s);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const COLLAPSE_AT = 60;
const st = {cur: maxSeq, sel: null, lineage: false, dead: window.matchMedia('(min-width: 760px)').matches, zoom: 1, ov: Object.create(null), timer: null, target: null,
  collapse: null, open: new Set(), patch: [], ledgerLimit: 500, done: {}};
const fmtInt = v => Number(v).toLocaleString('en-US');
function fmtVal(k, v) {
  if (v === null || v === undefined) return '-';
  if (typeof v === 'number') {
    if (/_pct$/.test(k || '')) return (v >= 0 ? '+' : '') + (v * 100).toFixed(1) + '%';
    if (Number.isInteger(v)) return fmtInt(v);
    const a = Math.abs(v);
    if (a >= 1000) return v.toLocaleString('en-US', {maximumFractionDigits: 1});
    if (a !== 0 && a < 0.001) return v.toExponential(2);
    return String(+v.toPrecision(4));
  }
  return typeof v === 'string' ? v : JSON.stringify(v);   /* integers beyond 2^53 arrive as strings (gap 18): shown as given */
}
const isNumText = v => typeof v === 'number' || (typeof v === 'string' && /^-?\d+$/.test(v));
const trunc = (s, n) => (s = String(s), s.length > n ? s.slice(0, Math.max(1, n - 1)) + '…' : s);
const chip = (t, c) => `<span class="chip ${c || ''}">${esc(t)}</span>`;
function shortVal(v) {
  if (v && typeof v === 'object' && !Array.isArray(v)) {
    const en = Object.entries(v).sort((a, b) => (typeof b[1] === 'number') - (typeof a[1] === 'number'));
    return en.map(([k, x]) => k + '=' + (typeof x === 'string' ? x : JSON.stringify(x))).join(', ');
  }
  return JSON.stringify(v);
}
const plural = (n, one, many) => n + ' ' + (n === 1 ? one : (many || one + 's'));

/* ---------- replay: the state at ledger position k, read from the island exactly as contracts/README.md section 5 says ----------
   node N is shown when N.first_seq <= k, and is current iff k is inside one of N.alive;
   claim C is shown when C.first_seq <= k, and is live iff k is inside one of C.alive;
   the badges on N: for each check c, the last h in c.history with h.seq <= k and h.on[0] = N.key gives (c.name, h.ok).
   Nothing of derive() is recomputed here. */
const inAlive = (al, k) => { for (const iv of al || []) { if (iv[0] <= k && (iv[1] == null || k <= iv[1])) return true; } return false; };
const claimFirst = c => c.first_seq != null ? c.first_seq : (c.alive && c.alive.length ? c.alive[0][0] : c.seq);
let snapMemo = null;
function snap(k) {
  if (snapMemo && snapMemo.k === k) return snapMemo;
  const nodes = new Map(), claims = new Map(), badges = new Map();
  for (const key of D.order) { const n = N[key]; if (n && n.first_seq <= k) { nodes.set(key, {current: inAlive(n.alive, k)}); badges.set(key, []); } }
  for (const c of D.claims) if (claimFirst(c) <= k) claims.set(c.name, {live: inAlive(c.alive, k)});
  for (const c of D.checks) {
    const last = new Map();
    for (const h of c.history || []) if (h.seq <= k && h.on && badges.has(h.on[0])) last.set(h.on[0], h);
    last.forEach((h, key) => badges.get(key).push({c, h}));
  }
  return (snapMemo = {k, nodes, claims, badges});
}
function replayState(k) {
  const s = snap(Number(k)), out = {nodes: Object.create(null), claims: Object.create(null), badges: Object.create(null)};   /* keyed by names from the ledger */
  s.nodes.forEach((v, key) => { out.nodes[key] = {current: v.current}; });
  s.claims.forEach((v, name) => { out.claims[name] = {live: v.live}; });
  s.badges.forEach((v, key) => { out.badges[key] = v.map(b => [b.c.name, b.h.ok]); });
  return out;
}
window.wfReplayState = replayState;
function runAt(seq) { let r = {run: 0, start: 0}; for (const x of D.runs) { if (x.start <= seq) r = x; else break; } return r; }
let evByKey = null;
function eventsOf(key) {
  if (!evByKey) { evByKey = new Map(); EV.forEach(e => { if (e.key) { if (!evByKey.has(e.key)) evByKey.set(e.key, []); evByKey.get(e.key).push(e); } }); }
  return evByKey.get(key) || [];
}

/* ---------- graph model: recorded nodes, claims, and anything the script declares but has not run ---------- */
const base = v => v ? String(v).replace(/\[.*$/, '') : null;
const planFor = v => { const b = base(v); return b ? (D.plan.nodes.find(p => base(p.id) === b) || null) : null; };
const G = [], E = [], gById = new Map();
const addG = g => { if (!gById.has(g.id)) { G.push(g); gById.set(g.id, g); } };
D.order.forEach(k => { const n = N[k]; if (n) addG({id: k, kind: n.kind, name: n.name, n, ord: n.first_seq, live: !!n.current}); });
D.claims.forEach(c => addG({id: 'claim:' + c.name, kind: 'claim', name: c.name, c, ord: claimFirst(c), live: !!c.live}));
const liveBases = new Set(Object.values(N).filter(n => n.current && n.var).map(n => base(n.var)));
D.plan.nodes.forEach((p, i) => { if (!liveBases.has(base(p.id))) addG({id: 'plan:' + p.id, kind: p.kind, name: p.label, p, planned: true, ord: 1e9 + i, live: true}); });
D.plan.claims.forEach((pc, i) => { if (!D.claims.some(c => c.name === pc.name && c.live)) addG({id: 'pclaim:' + pc.name, kind: 'claim', name: pc.name, pc, planned: true, ord: 2e9 + i, live: true}); });
const resolvePlan = id => gById.has('plan:' + id) ? ['plan:' + id] : Object.values(N).filter(n => n.current && base(n.var) === base(id)).map(n => n.key);
(function edges() {
  const seen = new Set();
  const add = (from, to, type) => { const k = from + '>' + to; if (gById.has(from) && !seen.has(k)) { seen.add(k); E.push({from, to, type}); } };
  const kindEdge = f => gById.get(f) && gById.get(f).kind === 'decision' ? 'dec' : 'data';
  G.forEach(g => {
    if (g.n) {
      (g.n.inputs || []).forEach(i => add(i.key, g.id, kindEdge(i.key)));
      (g.n.kind === 'count' ? g.n.keys || [] : []).forEach(k => add(k, g.id, 'cnt'));
      (g.n.kind === 'decision' ? g.n.evidence || [] : []).forEach(k => add(k, g.id, 'ev'));   /* what the choice was based on */
    }
    else if (g.c) (g.c.evidence || []).forEach(k => add(k, g.id, 'ev'));
    else if (g.p) (g.p.inputs || []).forEach(id => resolvePlan(id).forEach(f => add(f, g.id, kindEdge(f))));
    else if (g.pc) (g.pc.refs || []).forEach(id => resolvePlan(id).forEach(f => add(f, g.id, 'ev')));
  });
})();
/* groups for large graphs: alternatives of one group, or names that differ only in a trailing number (c49_00 ... c49_19) */
const stemOf = s => String(s).replace(/\d+$/, '*');
G.forEach(g => {
  if (g.planned) return;
  if (g.n && g.n.kind === 'step' && g.n.group) { g.gk = 'grp:g:' + g.n.group; g.glabel = 'group ' + g.n.group; return; }
  g.gk = 'grp:' + g.kind + ':' + stemOf(g.name); g.glabel = stemOf(g.name);
});
function lineageSet(id) {
  const s = new Set([id]);
  const add1 = i => { const g = gById.get(i); if (!g) return; s.add(i); if (g.n) (g.n.anc || []).forEach(k => s.add(k)); if (g.c) (g.c.evidence || []).forEach(k => { s.add(k); if (N[k]) (N[k].anc || []).forEach(a => s.add(a)); }); };
  if (String(id).indexOf('grp:') === 0) G.forEach(g => { if (g.gk === id) add1(g.id); }); else add1(id);
  return s;
}
function itemState(g, S) {
  if (g.planned) return {planned: true};
  if (g.c) { const s = S.claims.get(g.c.name); if (s) return {shown: true, current: s.live}; return g.c.live ? {planned: true} : {gone: true}; }
  const s = S.nodes.get(g.id);
  if (s) return {shown: true, current: s.current, err: g.n.status === 'error'};
  return g.n.current ? {planned: true} : {gone: true};
}
/* the units drawn: items, with groups collapsed into one box when the graph is large */
function model() {
  const all = st.dead || st.cur < maxSeq, items = all ? G : G.filter(g => g.live);
  const sizes = new Map();
  items.forEach(g => { if (g.gk) sizes.set(g.gk, (sizes.get(g.gk) || 0) + 1); });
  const nGroups = Array.from(sizes.values()).filter(v => v >= 2).length;
  const collapsed = nGroups > 0 && (st.collapse == null ? items.length > COLLAPSE_AT : st.collapse);
  const rid = new Map(), U = new Map();
  items.forEach(g => {
    const grp = collapsed && g.gk && sizes.get(g.gk) >= 2 && !st.open.has(g.gk), id = grp ? g.gk : g.id;
    rid.set(g.id, id);
    let u = U.get(id);
    if (!u) { u = {id, group: grp, members: [], name: grp ? g.glabel : g.name, kind: grp ? 'group' : g.kind, ord: g.ord, g: grp ? null : g, live: false}; U.set(id, u); }
    u.members.push(g); if (g.ord < u.ord) u.ord = g.ord; if (g.live) u.live = true;
  });
  return {all, items, sizes, nGroups, collapsed, rid, U};
}
let W = 152;
const H = 46, GX = 14, GY = 34, GYS = 12, PAD = 16;
const layouts = {};
function boxWidth() {
  const bw = $('#g').clientWidth;
  if (bw) return bw;
  const m = Math.min(window.innerWidth, 1240) - 34;
  return window.innerWidth >= 1000 ? m - 434 : m;
}
function getLayout(M) {
  /* layers by longest path; a layer wider than the box wraps onto sub-rows, dead ends last, so the graph never needs sideways scrolling at 100% */
  const bw = boxWidth();
  const w0 = bw < 2 * 152 + GX + 2 * PAD ? Math.max(118, Math.floor((bw - 2 * PAD - GX) / 2)) : 152;
  const per = Math.max(2, Math.min(8, Math.floor((bw - 2 * PAD + GX) / (w0 + GX))));
  const key = [M.all ? 'all' : 'live', per, w0, M.collapsed ? 'c' : 'x', M.collapsed ? Array.from(st.open).sort().join('\u0001') : ''].join('|');
  W = w0;
  if (layouts[key]) return layouts[key];
  const vis = Array.from(M.U.values());
  const seen = new Set(), edges = [];
  E.forEach(e => {
    const a = M.rid.get(e.from), b = M.rid.get(e.to);
    if (a == null || b == null || a === b) return;
    const k = a + '>' + b;
    if (!seen.has(k)) { seen.add(k); edges.push({from: a, to: b, type: e.type, raw: e}); }
  });
  const ins = new Map(vis.map(u => [u.id, []])), outs = new Map(vis.map(u => [u.id, []]));
  edges.forEach(e => { ins.get(e.to).push(e.from); outs.get(e.from).push(e.to); });
  const L = new Map();
  const depth = id => { if (L.has(id)) return L.get(id); L.set(id, 0); const p = ins.get(id); let d = 0; for (const q of p) d = Math.max(d, 1 + depth(q)); L.set(id, d); return d; };
  vis.forEach(u => depth(u.id));
  vis.forEach(u => { if (!ins.get(u.id).length && outs.get(u.id).length) L.set(u.id, Math.max(0, Math.min.apply(null, outs.get(u.id).map(c => L.get(c))) - 1)); });
  let rows = [];
  vis.forEach(u => { const l = L.get(u.id); (rows[l] = rows[l] || []).push(u); });
  for (let i = 0; i < rows.length; i++) rows[i] = (rows[i] || []).sort((a, b) => a.ord - b.ord);
  rows = rows.filter(r => r.length);
  const pos = new Map();
  const place = () => rows.forEach(r => r.forEach((u, i) => pos.set(u.id, i - (r.length - 1) / 2)));
  place();
  const bary = (u, nb) => { const xs = nb.get(u.id).map(id => pos.get(id)); return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : pos.get(u.id); };
  for (let it = 0; it < 4; it++) {
    for (let l = 1; l < rows.length; l++) { rows[l] = rows[l].map(u => [bary(u, ins), u]).sort((a, b) => a[0] - b[0]).map(x => x[1]); place(); }
    for (let l = rows.length - 2; l >= 0; l--) { rows[l] = rows[l].map(u => [bary(u, outs), u]).sort((a, b) => a[0] - b[0]).map(x => x[1]); place(); }
  }
  const vrows = [];
  rows.forEach(r => {
    const o = r.filter(u => u.live).concat(r.filter(u => !u.live)), parts = Math.ceil(o.length / per), size = Math.ceil(o.length / parts);
    for (let i = 0; i < parts; i++) vrows.push({nodes: o.slice(i * size, (i + 1) * size), first: i === 0});
  });
  const maxN = Math.max.apply(null, vrows.map(v => v.nodes.length).concat([1]));
  const w = PAD * 2 + maxN * W + (maxN - 1) * GX, xy = new Map();
  let y = PAD + 6;
  vrows.forEach((v, i) => {
    if (i) y += H + (v.first ? GY : GYS);
    const x0 = (w - (v.nodes.length * W + (v.nodes.length - 1) * GX)) / 2;
    v.nodes.forEach((u, j) => xy.set(u.id, {x: Math.round(x0 + j * (W + GX)), y}));
  });
  return (layouts[key] = {vis, edges, xy, w, h: y + H + PAD + 2});
}
function unitState(u, S) {
  if (!u.group) return itemState(u.g, S);
  let cur = 0, dead = 0, planned = 0, err = false;
  u.members.forEach(g => { const s = itemState(g, S); if (s.gone) return; if (s.planned) planned++; else if (s.current) cur++; else dead++; if (s.err) err = true; });
  if (!cur && !dead && !planned) return {gone: true};
  if (!cur && !dead) return {planned: true, cur, dead, planned};
  return {shown: true, current: cur > 0, cur, dead, planned, err};
}
function badgesAt(key, S) { return (S.badges.get(key) || []).map(b => ({name: b.c.name, ok: b.h.ok, blocking: b.c.blocking, detail: b.h.detail, kind: b.c.kind, src: b.c.src, run: b.h.run, note: b.c.note, seq: b.h.seq})); }
function subLabel(g, s0) {
  if (g.kind === 'claim') return s0.planned ? 'claim, not stated yet' : (g.c ? g.c.tag + ' claim' : 'claim');
  if (g.planned) return g.p.dynamic ? 'declared, one per item' : 'declared';
  const n = g.n;
  if (s0.planned) return 'declared';
  let s = '';
  if (n.kind === 'decision') s = shortVal(n.value);
  else if (n.kind === 'count') s = 'k = ' + ((n.value || {}).k) + ' tried';
  else if (n.kind === 'ref') s = 'ref ' + (n.location || '');
  else if (n.status === 'error') s = 'failed';
  else {
    const d = n.digest || {};
    s = d.type || '';
    if (d.type === 'table') s = fmtVal('', d.rows) + ' × ' + fmtVal('', d.cols);
    else if (d.type === 'record' && d.value) { const f = Object.entries(d.value).find(x => typeof x[1] === 'number' && !Number.isInteger(x[1])); s = f ? f[0] + ' ' + fmtVal(f[0], f[1]) : Object.keys(d.value).length + ' fields'; }
    if (n.protected) s += ' · protected';
  }
  if (n.warnings && n.warnings.length) s += ' · warning';
  return s;
}
function glyph(x, y, b, label) {
  const t = `<title>${esc(label || (b.name + ': ' + (b.ok ? 'passed' : b.blocking ? 'failed, blocking' : 'flagged')))}</title>`;
  if (b.ok) return `<circle class="b ok" cx="${x}" cy="${y}" r="5">${t}</circle>`;
  if (b.blocking) return `<rect class="b bad" x="${x - 5}" y="${y - 5}" width="10" height="10" rx="1.5">${t}</rect>`;
  return `<path class="b warn" d="M${x} ${y - 6.5}L${x + 6.5} ${y}L${x} ${y + 6.5}L${x - 6.5} ${y}Z">${t}</path>`;
}
const isConf = g => !!g && ((g.n && g.n.kind === 'step' && g.n.tag === 'confirmatory') || (g.c && g.c.tag === 'confirmatory'));
let lastM = null;
function renderGraph() {
  const M = (lastM = model()), lay = getLayout(M), cur = st.cur, S = snap(cur), e = evBySeq.get(cur);
  const actItem = e && cur < maxSeq ? (e.t === 'claim' ? 'claim:' + e.name : (e.key || e.on0 || null)) : null, act = actItem ? M.rid.get(actItem) : null;
  const lin = st.lineage && st.sel ? lineageSet(st.sel) : null;
  const S0 = new Map(lay.vis.map(u => [u.id, unitState(u, S)]));
  const hidden = s0 => s0.gone || (!st.dead && s0.shown && !s0.current);
  const inLin = u => lin && u.members.some(g => lin.has(g.id));
  const selU = st.sel ? (M.rid.get(st.sel) || st.sel) : null;
  let s = `<svg viewBox="0 0 ${lay.w} ${lay.h}" width="${Math.round(lay.w * st.zoom)}" height="${Math.round(lay.h * st.zoom)}" role="group" aria-label="Workflow graph with ${lay.vis.length} boxes">` +
    '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="ah" d="M0 1.5L10 5L0 8.5z"/></marker>' +
    '<marker id="ah2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="ah2" d="M0 1.5L10 5L0 8.5z"/></marker></defs>';
  const uById = new Map(lay.vis.map(u => [u.id, u]));
  lay.edges.forEach(ed => {
    const a = lay.xy.get(ed.from), b = lay.xy.get(ed.to), sa = S0.get(ed.from), sb = S0.get(ed.to);
    if (hidden(sa) || hidden(sb)) return;
    const x1 = a.x + W / 2, y1 = a.y + H, x2 = b.x + W / 2, y2 = b.y - 3, dy = (y2 - y1) * 0.45;
    const hl = lin && inLin(uById.get(ed.from)) && inLin(uById.get(ed.to));
    const cls = ['e', ed.type, sa.planned || sb.planned ? 'pl' : '', hl ? 'hl' : '', lin && !hl ? 'dim' : ''].join(' ');
    s += `<path class="${cls}" d="M${x1} ${y1}C${x1} ${y1 + dy} ${x2} ${y2 - dy} ${x2} ${y2}" marker-end="url(#${hl ? 'ah2' : 'ah'})"/>`;
  });
  lay.vis.forEach(u => {
    const p = lay.xy.get(u.id), s0 = S0.get(u.id);
    if (hidden(s0)) return;
    const g = u.g, conf = !u.group && isConf(g) && !s0.planned, rx = u.kind === 'decision' ? 23 : 5;
    const stateCls = s0.planned ? 'planned' : (s0.current ? '' : 'dead') + (s0.err ? ' err' : '');
    const cls = ['n', 'k-' + String(u.kind).replace(/[^\w-]/g, ''), stateCls, u.id === selU ? 'sel' : '', u.id === act ? 'active' : '', lin && !inLin(u) ? 'dim' : ''].join(' ');
    let sub, name = u.name;
    if (u.group) {
      sub = s0.cur + ' current' + (s0.dead ? ' · ' + s0.dead + ' dead' : '') + (s0.planned ? ' · ' + s0.planned + ' declared' : '');
      name = u.name + ' ×' + u.members.length;
    } else sub = subLabel(g, s0);
    const aria = u.group ? 'group ' + u.name + ', ' + plural(u.members.length, 'node') + ', ' + sub + '. Enter lists its members, Enter again draws them.' : u.kind + ' ' + u.name + ', ' + sub + '. Enter selects it, Enter again moves into its details.';
    s += `<g class="${cls}" data-id="${esc(u.id)}" tabindex="0" role="button" aria-label="${esc(aria)}" transform="translate(${p.x},${p.y})">`;
    if (u.group) s += `<rect class="stack" x="4" y="-4" width="${W}" height="${H}" rx="${rx}"/>`;
    if (conf) s += `<rect class="ring" x="-3.5" y="-3.5" width="${W + 7}" height="${H + 7}" rx="${rx + 3}"/>`;
    s += `<rect class="box" width="${W}" height="${H}" rx="${rx}"/>`;
    if (u.members.some(m => (m.n && m.n.protected) || (m.p && m.p.protect))) s += `<rect class="seal" x="0.5" y="0.5" width="5" height="${H - 1}" rx="2"/>`;
    const tx = u.kind === 'decision' ? 16 : 12;
    s += `<text class="nm" x="${tx}" y="19">${esc(trunc(name, Math.floor((W - 22) / 7.3)))}</text><text class="sb" x="${tx}" y="35">${esc(trunc(sub, Math.floor((W - 20) / 5.7)))}</text>`;
    if (!s0.planned) {
      if (u.group) {
        const tally = {bad: 0, warn: 0, ok: 0};
        u.members.forEach(m => { if (m.n) badgesAt(m.id, S).forEach(b => { tally[b.ok ? 'ok' : b.blocking ? 'bad' : 'warn']++; }); });
        let i = 0;
        if (tally.bad) s += glyph(W - 9 - 13 * i++, 0, {ok: false, blocking: true}, tally.bad + ' failed, blocking');
        if (tally.warn) s += glyph(W - 9 - 13 * i++, 0, {ok: false, blocking: false}, tally.warn + ' flagged');
        if (tally.ok) s += glyph(W - 9 - 13 * i++, 0, {ok: true}, tally.ok + ' passed');
      } else if (g.n) badgesAt(g.id, S).slice(0, 5).forEach((b, i) => { s += glyph(W - 9 - i * 13, 0, b); });
    }
    s += `<rect class="fr" x="-6" y="-6" width="${W + 12}" height="${H + 12}" rx="${rx + 5}"/></g>`;
  });
  const box = $('#g'), had = document.activeElement && box.contains(document.activeElement) ? document.activeElement.getAttribute('data-id') : null;
  box.innerHTML = s + '</svg>';
  if (had) { const el = unitEl(had); if (el) el.focus({preventScroll: true}); }
  const grp = $('#grp');
  grp.hidden = !M.nGroups;
  grp.setAttribute('aria-pressed', String(M.collapsed));
  grp.textContent = M.collapsed ? 'Groups collapsed (' + M.nGroups + ')' : 'Group similar nodes (' + M.nGroups + ')';
}
function unitEl(id) { for (const el of document.querySelectorAll('#g .n')) if (el.getAttribute('data-id') === id) return el; return null; }
function centerOn(id, vertical) {
  if (!lastM) return;
  const uid = lastM.rid.get(id) || id, lay = getLayout(lastM), p = lay.xy.get(uid), box = $('#g');
  if (p) box.scrollLeft = Math.max(0, (p.x + W / 2) * st.zoom - box.clientWidth / 2);
  if (vertical) { const el = unitEl(uid); if (el && el.scrollIntoView) el.scrollIntoView({block: 'nearest', inline: 'nearest'}); }
}

/* ---------- detail panel: the selected node as it was at the replay position (decision 5) ---------- */
const nlink = k => { const g = gById.get(k); return g ? `<a class="nl" href="#graph" data-go="${esc(k)}">${esc(g.name)}</a>` : `<span class="mono">${esc(k)}</span>`; };
function digestHTML(d) {
  if (!d) return '';
  if (d.type === 'table') {
    let h = `<p class="k">${esc(fmtVal('', d.rows))} rows × ${esc(fmtVal('', d.cols))} columns, ${esc(fmtVal('', d.nulls))} nulls</p><div class="scroll"><table class="t"><thead><tr><th>column</th><th>type</th><th class="r">nulls</th><th class="r">min</th><th class="r">mean</th><th class="r">max</th></tr></thead><tbody>`;
    (d.columns || []).forEach(c => { h += `<tr><td>${esc(c.name)}</td><td>${esc(c.dtype)}</td><td class="r">${esc(fmtVal('', c.nulls))}</td>` + ('mean' in c ? `<td class="r">${esc(fmtVal('', c.min))}</td><td class="r">${esc(fmtVal('', c.mean))}</td><td class="r">${esc(fmtVal('', c.max))}</td>` : `<td colspan="3">${esc(fmtVal('', c.unique))} distinct: ${esc((c.top || []).map(t => t[0] + ' (' + t[1] + ')').join(', '))}</td>`) + '</tr>'; });
    h += '</tbody></table></div>';
    if (d.head && d.head.length) {
      const cols = Object.keys(d.head[0]);
      h += `<p class="k">First rows</p><div class="scroll"><table class="t"><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>` +
        d.head.map(r => `<tr>${cols.map(c => `<td class="${isNumText(r[c]) ? 'r' : ''}">${esc(fmtVal('', r[c]))}</td>`).join('')}</tr>`).join('') + '</tbody></table></div>';
    }
    return h;
  }
  if (d.type === 'record' && d.value && typeof d.value === 'object') return '<dl class="kv">' + Object.entries(d.value).map(([k, v]) => `<dt>${esc(k)}</dt><dd title="${esc(typeof v === 'string' ? v : JSON.stringify(v))}">${esc(fmtVal(k, v))}</dd>`).join('') + '</dl>';
  return `<pre class="code">${esc(JSON.stringify(d.value !== undefined ? d.value : d, null, 1))}</pre>`;
}
function checkLine(b) {
  return `<li><div class="row">${chip(b.ok ? 'pass' : b.blocking ? 'fail, blocking' : 'flag', b.ok ? 'ok' : b.blocking ? 'bad' : 'warn')} <b class="mono">${esc(b.name)}</b> ${chip(b.kind)}${b.run != null ? ' <span class="k">run ' + esc(b.run) + '</span>' : ''}</div>` +
    `<div class="k">${esc(b.detail || '')}</div><div class="k mono">${esc(b.src || '')}</div>${b.note ? `<div class="k">${esc(b.note)}</div>` : ''}</li>`;
}
function declaredHTML(p) {
  if (!p) return '';
  const ex = D.plan.checks.filter(c => (c.on || [])[0] === p.id);
  let h = '<h3>Declared in the script</h3>';
  if (p.doc) h += `<p style="margin:2px 0">${esc(p.doc)}</p>`;
  h += `<p class="k">Goes in: <span class="mono">${esc((p.inputs || []).join(', ') || 'nothing')}</span></p>`;
  h += ex.length ? '<p class="k">Exit conditions:</p><ul class="plain">' + ex.map(c => `<li><b class="mono">${esc(c.name)}</b> ${c.blocking ? chip('blocking') : chip('advisory')}<div class="k mono">${esc(c.src)}</div></li>`).join('') + '</ul>' : '<p class="k">No exit condition declared.</p>';
  return h;
}
function claimText(c) { return (c.parts || []).map(p => p.key ? `<a class="num" href="#graph" data-go="${esc(p.key)}" title="${esc((N[p.key] || {}).name + '.' + p.path)}">${esc(p.t)}</a>` : esc(p.t)).join(''); }
const stateChip = (s, k) => !s ? chip('not recorded yet', 'warn') : s.current ? chip(k >= maxSeq ? 'current' : 'current at event ' + k, 'ok') : chip('dead end, kept', 'warn');
function claimDetail(g, S, k) {
  if (!g.c) return `<h2>${esc(g.name)}</h2><div class="chips">${chip('claim')}${chip('declared, not stated yet')}</div><h3>Template</h3><p class="k mono">${esc(g.pc.template)}</p><p class="k">Will cite: <span class="mono">${esc((g.pc.refs || []).join(', '))}</span></p>`;
  const c = g.c, s = S.claims.get(c.name);
  let h = `<h2>${esc(c.name)}</h2><div class="chips">${chip('claim')}${chip(c.tag, c.tag === 'confirmatory' ? 'acc' : '')}${c.kind && c.kind !== 'finding' ? chip(c.kind, 'warn') : ''}` +
    (!s ? chip('not stated yet', 'warn') : s.live ? (k < maxSeq ? chip('live at event ' + k, 'ok') : '') : chip('no longer in the script', 'warn')) + '</div>';
  if (!s) return h + `<p class="k">First stated at event ${esc(claimFirst(c))}. <a href="#graph" data-seqgo="${esc(claimFirst(c))}">Move the replay there</a></p><h3>Template</h3><p class="k mono">${esc(c.template)}</p>`;
  h += `<p class="claim">${claimText(c)}</p>` + (c.versions > 1 ? `<p class="k">Wording as last stated; this claim was stated in ${esc(c.versions)} versions.</p>` : '') +
    `<p class="k">${esc(c.tag === 'confirmatory' ? 'Confirmatory: ' : 'Exploratory: ')}${esc(c.tag_why)}.${k < maxSeq ? ' The tag is read from the whole ledger.' : ''}</p>` +
    `<h3>Evidence</h3><ul class="plain">${(c.evidence || []).map(key => { const gg = gById.get(key); return `<li>${nlink(key)} ${stateChip(S.nodes.get(key), k)} <span class="k">${esc(gg ? subLabel(gg, {}) : '')}</span></li>`; }).join('')}</ul>` +
    `<h3>Template</h3><p class="k mono">${esc(c.template)}</p>` + (c.live && c.cell != null ? `<div class="acts"><a class="btn pri" href="#export" data-export="claim:${esc(c.name)}">Export notebook for this claim</a></div>` : '');
  return h;
}
function groupDetail(gk, S, k) {
  const ms = G.filter(g => g.gk === gk).sort((a, b) => a.ord - b.ord);
  if (!ms.length) return '<p class="k">This group is empty.</p>';
  let cur = 0, dead = 0, later = 0;
  const st0 = ms.map(g => { const s = itemState(g, S); if (s.shown) { if (s.current) cur++; else dead++; } else later++; return s; });
  const isOpen = st.open.has(gk);
  let h = `<h2>${esc(ms[0].glabel)}</h2><div class="chips">${chip('group')}${chip(plural(ms.length, 'node'))}${chip(cur + ' current' + (k < maxSeq ? ' at event ' + k : ''), cur ? 'ok' : '')}${dead ? chip(dead + ' dead', 'warn') : ''}${later ? chip(later + ' not recorded yet') : ''}</div>` +
    `<p class="k">${gk.indexOf('grp:g:') === 0 ? 'Alternatives recorded in one group.' : 'Nodes whose names differ only in a trailing number, or versions of one name.'} While the graph has more than ${COLLAPSE_AT} boxes, a group is drawn as one box.</p>` +
    `<div class="acts"><button type="button" class="pri" data-${isOpen ? 'collapse' : 'expand'}="${esc(gk)}">${isOpen ? 'Collapse this group' : 'Expand this group'}</button></div><h3>Members</h3><ul class="plain">`;
  const cap = 300;
  ms.slice(0, cap).forEach((g, i) => { const s = st0[i]; h += `<li>${nlink(g.id)} ${s.shown ? (s.current ? chip('current', 'ok') : chip('dead', 'warn')) : chip(s.planned ? 'declared' : 'not recorded yet')} <span class="k">${esc(subLabel(g, s.planned ? {planned: true} : {}))}</span></li>`; });
  if (ms.length > cap) h += `<li class="k">and ${ms.length - cap} more: use Find to reach one.</li>`;
  return h + '</ul>';
}
function renderDetail() {
  const el = $('#detail'), k = st.cur, S = snap(k), id = st.sel;
  if (id && String(id).indexOf('grp:') === 0) { el.innerHTML = groupDetail(id, S, k); return; }
  const g = gById.get(id);
  if (!g) { el.innerHTML = '<p class="k">Select a node to see what it declared, what went in and what came out.</p>'; return; }
  const note = k < maxSeq ? '<p class="k" style="margin:0 0 8px">' + chip('as of event ' + k, 'warn') + ' This panel shows the selection as it was at this position of the replay.</p>' : '';
  const ingroup = g.gk && lastM && lastM.collapsed && st.open.has(g.gk) ? `<p class="k">In group <span class="mono">${esc(g.glabel)}</span>. <button type="button" data-collapse="${esc(g.gk)}">Collapse group</button></p>` : '';
  if (g.kind === 'claim') { el.innerHTML = note + claimDetail(g, S, k) + ingroup; return; }
  if (g.planned) { el.innerHTML = `<h2>${esc(g.name)}</h2><div class="chips">${chip(g.kind)}${chip('declared, not run yet')}</div>` + declaredHTML(g.p); return; }
  const n = g.n, s = S.nodes.get(n.key);
  const evs = eventsOf(n.key).filter(e => e.seq <= k), reused = evs.filter(e => e.t === 'step' && e.cached).length;
  const ver = (n.verified || []).filter(v => v.seq <= k).slice(-1)[0];
  let h = `<h2>${esc(n.name)}</h2><div class="chips">${chip(n.kind)}${stateChip(s, k)}` +
    (n.kind === 'step' && s ? chip(n.status === 'error' ? 'failed' : 'computed in run ' + n.first_run + (n.dur_ms != null ? ', ' + (n.dur_ms / 1000).toFixed(2) + ' s' : ''), n.status === 'error' ? 'bad' : '') + chip('reused ' + plural(reused, 'time')) : '') +
    (ver ? chip(ver.ok ? 'recomputed in run ' + ver.run + ': ' + (ver.verdict || (ver.exact === false ? 'equal within tolerance' : 'identical')) : 'recomputed: ' + (ver.verdict || 'DIFFERS'), ver.ok ? 'ok' : 'bad') : '') +
    (n.kind === 'step' && n.tag === 'confirmatory' && s ? chip('confirmatory', 'acc') : '') + (n.protected ? chip('protected, budget ' + n.protected.budget, 'warn') : '') + (n.ser ? chip('stored as ' + n.ser) : '') + '</div>';
  if (!s) {
    el.innerHTML = note + h + `<p class="k">First recorded at event ${esc(n.first_seq)} (run ${esc(n.first_run)}). <a href="#graph" data-seqgo="${esc(n.first_seq)}">Move the replay there</a></p>` + declaredHTML(planFor(n.var)) + ingroup;
    return;
  }
  if (!s.current) {
    const al = n.alive || [], last = al.length ? al[al.length - 1] : null;
    if (last && last[1] != null && k > last[1]) h += n.superseded_by ? `<p class="k">Replaced by ${nlink(n.superseded_by)} at event ${esc(last[1] + 1)}.</p>` : `<p class="k">Its part of the script was removed at event ${esc(last[1] + 1)}; nothing took its place.</p>`;
    else h += '<p class="k">Not current at this position of the replay.</p>';
  }
  if (n.var) h += `<p class="k">Variable in the script: <span class="mono">${esc(n.var)}</span>${n.cell != null ? ', cell ' + esc(n.cell) : ''}</p>`;
  if (n.warnings && n.warnings.length) h += '<h3>Warnings</h3><ul class="plain">' + n.warnings.map(w => `<li>${chip('warning', 'warn')} ${esc(typeof w === 'string' ? w : JSON.stringify(w))}</li>`).join('') + '</ul>';
  if (n.kind === 'decision') {
    const d = D.decisions.find(x => x.name === n.name);
    h += `<h3>Value</h3><pre class="code">${esc(JSON.stringify(n.value, null, 1))}</pre>` + (n.why ? `<h3>Why</h3><p style="margin:2px 0">${esc(n.why)}</p>` : '') +
      ((n.evidence || []).length ? `<h3>Decided on the evidence of</h3><p class="row">${n.evidence.map(nlink).join(' ')}</p>` : '');
    const hist = d ? d.history.filter(x => x.seq <= k) : [];
    if (hist.length) h += '<h3>History' + (k < maxSeq ? ' up to event ' + k : '') + '</h3><ul class="plain">' + hist.map(x => `<li><span class="mono">run ${esc(x.run)}, event ${esc(x.seq)}</span>: ${esc(shortVal(x.value))}${x.key === n.key ? ' ' + chip('this version', 'acc') : ''}` +
      (x.why && x.key !== n.key ? `<div class="k">${esc(x.why)}</div>` : '') +
      (x.after_results && x.after_results.length ? `<div>${chip('revised after results existed', 'warn')} <span class="k">${esc(x.after_results.join(', '))}</span></div>` : '') + '</li>').join('') + '</ul>';
  } else if (n.kind === 'count') {
    h += `<h3>Value</h3><p style="margin:2px 0"><b class="mono">k = ${esc((n.value || {}).k)}</b> alternatives tried in group <span class="mono">${esc(n.group)}</span>, dead ends included.</p><ul class="plain">` +
      (n.keys || []).map(key => `<li>${nlink(key)} ${N[key] ? stateChip(S.nodes.get(key), k) : ''} <span class="k">${esc(N[key] ? subLabel(gById.get(key), {}) : '')}</span></li>`).join('') + '</ul>';
  } else if (n.kind === 'ref') {
    h += '<h3>By reference</h3><dl class="kv">' + `<dt>location</dt><dd>${esc(n.location)}</dd><dt>fingerprint</dt><dd>${esc(n.fingerprint)}</dd>` + '</dl>' +
      '<p class="k">The data stays where it is. A step that takes it gets a new key exactly when the fingerprint changes.</p>';
    const users = G.filter(x => x.n && (x.n.inputs || []).some(i => i.key === n.key));
    if (users.length) h += '<h3>Taken by</h3><p class="row">' + users.map(x => nlink(x.id)).join(' ') + '</p>';
  } else {
    h += declaredHTML(planFor(n.var));
    h += '<h3>What went in</h3><ul class="plain">' + ((n.inputs || []).length || Object.keys(n.params || {}).length ? '' : '<li class="k">Nothing.</li>') +
      (n.inputs || []).map(i => `<li><span class="mono k">${esc(i.arg)}</span> ${nlink(i.key)} <span class="k">${esc(gById.get(i.key) ? subLabel(gById.get(i.key), {}) : '')}</span></li>`).join('') +
      Object.entries(n.params || {}).map(([pk, v]) => `<li><span class="mono k">${esc(pk)}</span> <span class="mono">${esc(JSON.stringify(v))}</span> <span class="k">literal</span></li>`).join('') + '</ul>';
    h += '<h3>What came out</h3>' + (n.status === 'error' ? `<p class="err">${esc(n.error)}</p>` : digestHTML(n.digest)) +
      `<p class="k mono">content ${esc(n.out || '-')} · node ${esc(n.key)} · seed ${esc(n.seed)}</p>` + (n.stdout ? `<pre class="code">${esc(n.stdout)}</pre>` : '');
    if (n.tag) h += `<h3>Order</h3><p class="k">${esc(n.tag === 'confirmatory' ? 'Confirmatory: ' : 'Exploratory: ')}${esc(n.tag_why)}.${k < maxSeq ? ' The tag is read from the whole ledger.' : ''}</p>`;
  }
  const bs = badgesAt(n.key, S);
  if (bs.length) h += '<h3>Checks on this result' + (k < maxSeq ? ' at event ' + k : '') + '</h3><ul class="plain">' + bs.map(checkLine).join('') + '</ul>';
  const rv = (n.reviews || []).filter(r => r.seq <= k);
  if (rv.length) h += '<h3>Reviews of this exact version</h3><ul class="plain">' + rv.map(r => `<li>${chip(r.verdict === 'ok' ? 'approved' : 'rejected', r.verdict === 'ok' ? 'ok' : 'bad')} <b>${esc(r.by)}</b> ${s.current ? '' : chip('void: that version is not current', 'warn')} <span class="k">${esc(r.note || '')}</span></li>`).join('') + '</ul>';
  const cl = D.claims.filter(c => claimFirst(c) <= k && ((c.evidence || []).indexOf(n.key) >= 0 || c.primary === n.key));
  if (cl.length) h += '<h3>Claims that cite it</h3><ul class="plain">' + cl.map(c => { const cs = S.claims.get(c.name); return `<li>${nlink('claim:' + c.name)} ${chip(c.tag, c.tag === 'confirmatory' ? 'acc' : '')} ${cs && cs.live ? '' : chip('no longer stated', 'warn')}</li>`; }).join('') + '</ul>';
  if (n.src) h += `<details><summary>Function source</summary><pre class="code">${esc(n.src)}</pre></details>`;
  if (n.current && n.cell != null && n.kind === 'step') h += `<div class="acts"><a class="btn pri" href="#export" data-export="${esc(n.key)}">Export notebook for this result</a></div>`;
  el.innerHTML = note + h + ingroup;
}
function reveal(id) {
  const g = gById.get(id);
  if (!g) return;
  const M = lastM || model();
  if (g.gk && M.collapsed && !st.open.has(g.gk) && (M.sizes.get(g.gk) || 0) >= 2) st.open.add(g.gk);
  const s = itemState(g, snap(st.cur));
  if (!st.dead && (!g.live || (s.shown && !s.current))) { st.dead = true; $('#dead').checked = true; }
}
function select(id, opts) {
  opts = opts || {};
  if (id == null || (!gById.has(id) && String(id).indexOf('grp:') !== 0)) return;
  if (opts.reveal !== false) reveal(id);
  st.sel = id;
  renderGraph(); renderDetail();
  if (opts.center !== false) centerOn(id, !!opts.vertical);
}

/* ---------- search ---------- */
function findNodes(q) {
  q = q.trim().toLowerCase();
  if (!q) return [];
  const hits = [];
  G.forEach(g => {
    let sc = -1;
    const look = (t, keyLike) => { if (t == null) return; t = String(t).toLowerCase(); if (t === q) sc = Math.max(sc, 3); else if (t.indexOf(q) === 0) sc = Math.max(sc, 2); else if (!keyLike && t.indexOf(q) > 0) sc = Math.max(sc, 1); };
    look(g.name); if (g.n) { look(g.n.var); look(g.n.fn); look(g.n.key, true); } if (g.p) { look(g.p.id); look(g.p.fn); }
    if (sc >= 0) hits.push([sc, g]);
  });
  hits.sort((a, b) => (b[0] - a[0]) || (b[1].live - a[1].live) || (a[1].ord - b[1].ord));
  return hits.map(x => x[1]);
}
function renderFind() {
  const q = $('#q').value, ul = $('#q-res');
  if (!q.trim()) { ul.hidden = true; ul.innerHTML = ''; return; }
  const hits = findNodes(q), S = snap(st.cur), cap = 12;
  ul.hidden = false;
  ul.innerHTML = hits.slice(0, cap).map(g => { const s = itemState(g, S); return `<li><button type="button" data-go="${esc(g.id)}">${esc(g.name)} <span>${esc(g.kind)}${g.n && g.n.var ? ' · ' + esc(g.n.var) : ''}${g.n ? ' · run ' + esc(g.n.first_run) : ''} · ${s.planned ? 'declared' : s.gone || !s.shown ? 'not recorded yet' : s.current ? 'current' : 'dead end'}</span></button></li>`; }).join('') +
    (hits.length > cap ? `<li class="k">${hits.length - cap} more: type more of the name.</li>` : '') + (hits.length ? '' : '<li class="k">No node matches.</li>');
}

/* ---------- header, replay ---------- */
function renderHeader() {
  const m = D.meta, s = D.summary, last = D.runs[D.runs.length - 1];
  document.title = 'wf workflow monitor';
  $('#m-eyebrow').textContent = [m.script, plural(D.runs.length, 'run'), 'built ' + m.generated, 'wf ' + (m.version || '')].filter(Boolean).join(' · ');
  $('#m-title').textContent = m.title || m.script;
  let pill = ['Declared, not run yet', 'warn'];
  if (last) {
    const ver = EV.filter(e => e.run === last.run && e.t === 'verify');
    if (m.status === 'running') pill = ['Running', 'warn'];
    else if (m.status !== 'ok') pill = ['Last run failed', 'bad'];
    else if (s.checks_block) pill = [s.checks_block + ' blocking check' + (s.checks_block > 1 ? 's' : '') + ' failing', 'bad'];
    else if (last.cold) { const k = ver.filter(e => e.ok).length; pill = ['Recomputed cold: ' + k + ' of ' + ver.length + ' reproduced', k === ver.length ? 'ok' : 'bad']; }
    else pill = ['Last run clean', 'ok'];
  }
  $('#m-status').textContent = pill[0]; $('#m-status').className = 'pill ' + pill[1];
  if (m.note) { $('#m-note').hidden = false; $('#m-note-text').textContent = m.note; }
  $('#m-live').hidden = !(m.live && m.status === 'running');
  const env = m.env && typeof m.env === 'object' ? m.env : null;
  if (env) {
    const pk = env.packages && typeof env.packages === 'object' ? env.packages : null, rest = Object.keys(env).filter(k => k !== 'packages');
    $('#m-env').hidden = false;
    $('#m-env-sum').textContent = 'Environment of the latest run: ' + rest.map(k => k + ' ' + (typeof env[k] === 'string' ? env[k] : JSON.stringify(env[k]))).join(' · ') + (pk ? ' · ' + plural(Object.keys(pk).length, 'package') : '');
    $('#m-env-body').innerHTML = pk && Object.keys(pk).length ? '<div class="scroll"><table class="t"><thead><tr><th>package</th><th>version</th></tr></thead><tbody>' +
      Object.keys(pk).sort().map(k => `<tr><td>${esc(k)}</td><td>${esc(typeof pk[k] === 'string' ? pk[k] : JSON.stringify(pk[k]))}</td></tr>`).join('') + '</tbody></table></div>' : '<p class="k">No package versions recorded.</p>';
  }
  const cells = [];
  const stat = (dt, dd, sm) => cells.push(`<div><dt>${esc(dt)}</dt><dd>${esc(dd)}<small>${esc(sm)}</small></dd></div>`);
  if (last) {
    stat('Results', s.results, s.dead_ends + ' dead ends kept');
    stat('Checks', s.checks_pass + ' pass', s.checks_flag + ' flagged, ' + s.checks_block + ' blocking');
    stat('Decisions', s.decisions, s.revised + ' revised');
    D.counts.groups.forEach(g => stat('Tried: ' + g.group, 'k = ' + g.k, g.current + ' in the script now'));
    D.counts.budgets.forEach(b => stat('Protected: ' + b.name, b.used + ' of ' + b.budget, 'uses' + (b.peeks ? ', ' + b.peeks + ' peeks' : '')));
    stat('Claims', s.claims_conf + ' confirmatory', s.claims_expl + ' exploratory');
  } else {
    stat('Declared results', D.plan.nodes.filter(p => p.kind === 'step').length, 'nothing has run');
    stat('Decisions', D.plan.nodes.filter(p => p.kind === 'decision').length, 'declared');
    stat('Exit conditions', D.plan.checks.length, D.plan.checks.filter(c => c.blocking).length + ' blocking');
    stat('Claims', D.plan.claims.length, 'declared');
  }
  $('#stats').innerHTML = cells.join('');
  $('#c-claims').textContent = D.claims.filter(c => c.live).length || '';
  $('#c-decisions').textContent = D.decisions.filter(d => d.live).length || '';
  $('#c-checks').textContent = D.checks.filter(c => c.live).length || '';
  $('#c-ledger').textContent = EV.length || '';
  $('#dead-n').textContent = '(' + G.filter(g => !g.live).length + ')';
  $('#legend').innerHTML = '<span><svg width="26" height="14" aria-hidden="true"><rect x="1" y="1" width="24" height="12" rx="6" fill="none" stroke="currentColor"/></svg>decision</span>' +
    '<span><svg width="26" height="14" aria-hidden="true"><rect x="4" y="3" width="18" height="8" rx="2" fill="none" stroke="currentColor"/><rect x="1" y="0.7" width="24" height="12.6" rx="4" fill="none" stroke="var(--accent)"/></svg>confirmatory</span>' +
    '<span><svg width="26" height="14" aria-hidden="true"><rect x="1" y="1" width="24" height="12" rx="2" fill="none" stroke="currentColor" stroke-dasharray="4 3"/></svg>declared or dead end</span>' +
    '<span><svg width="30" height="16" aria-hidden="true"><rect x="5" y="1" width="24" height="11" rx="2" fill="none" stroke="currentColor"/><rect x="1" y="4.5" width="24" height="11" rx="2" fill="var(--card)" stroke="currentColor"/></svg>group of similar nodes</span>' +
    '<span><svg width="8" height="14" aria-hidden="true"><rect x="1" y="1" width="5" height="12" rx="2" fill="var(--warn)"/></svg>protected data</span>' +
    '<span><svg width="14" height="14" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="var(--ok)"/></svg>check passed</span><span><svg width="14" height="14" aria-hidden="true"><path d="M7 .5L13.5 7L7 13.5L.5 7Z" fill="var(--warn)"/></svg>flagged</span>' +
    '<span><svg width="14" height="14" aria-hidden="true"><rect x="2" y="2" width="10" height="10" rx="1.5" fill="var(--bad)"/></svg>failed, blocking</span>';
}
function renderCap() {
  const e = evBySeq.get(st.cur), sl = $('#seq');
  sl.max = maxSeq; sl.value = st.cur;
  sl.setAttribute('aria-valuetext', st.cur >= maxSeq ? 'latest, event ' + maxSeq : 'event ' + st.cur);
  $('#cap').textContent = !EV.length ? 'Nothing has run. The graph shows what the script declares.' :
    st.cur >= maxSeq ? 'Latest state, event ' + maxSeq + ' of ' + maxSeq + '. Drag the slider or press Replay: the graph and the selected node are redrawn as they were at that event.' :
    st.cur <= 0 ? 'Before the first run: everything the script declares, nothing computed.' :
    'Event ' + st.cur + ' of ' + maxSeq + ', run ' + (e ? e.run : runAt(st.cur).run) + ': ' + (e ? e.msg : '');
  document.querySelectorAll('#ledger-list .ev.at').forEach(a => a.classList.remove('at'));
  const at = document.querySelector('#ledger-list .ev[data-seq="' + Number(st.cur) + '"]'); if (at) at.classList.add('at');
}
let raf = 0;
function setCur(v) {
  st.cur = Math.max(0, Math.min(maxSeq, Math.round(Number(v) || 0)));
  if (raf) return;
  raf = requestAnimationFrame(() => { raf = 0; renderGraph(); renderCap(); renderDetail(); if (!$('#q-res').hidden) renderFind(); });
}
function setCurNow(v) { st.cur = Math.max(0, Math.min(maxSeq, Math.round(Number(v) || 0))); renderGraph(); renderCap(); renderDetail(); }
const interesting = e => !e.cached && ['step', 'decide', 'check', 'claim', 'review', 'verify', 'run_start', 'peek', 'ref'].indexOf(e.t) >= 0;
function stop() { if (st.timer) { clearInterval(st.timer); st.timer = null; } $('#play').textContent = 'Replay'; }
function play() {
  if (st.timer) return stop();
  if (st.cur >= maxSeq) setCurNow(0);
  $('#play').textContent = 'Pause';
  st.timer = setInterval(() => {
    const i = EV.findIndex(e => e.seq > st.cur && interesting(e));
    if (i < 0) { setCur(maxSeq); return stop(); }
    setCur(EV[i].seq);
  }, 320);
}

/* ---------- script, claims, decisions, checks, ledger ---------- */
function renderScript() {
  $('#script-list').innerHTML = D.cells.map(c => {
    const kind = c.kind === 'record' ? chip('recorded', 'acc') : c.kind === 'look' ? chip('look, scratch') : chip('definitions');
    const stt = c.status === 'error' ? chip('failed', 'bad') : c.status === 'not run' ? chip('not run') : c.cached ? chip('reused') : chip('ran', 'ok');
    const ws = c.warnings && c.warnings.length ? `<p class="warns">${chip('warning', 'warn')} Name analysis cannot see everything here: ${esc(c.warnings.map(w => typeof w === 'string' ? w : JSON.stringify(w)).join('; '))}</p>` : '';
    return `<article class="cell"><header><b>[${esc(c.i)}] ${esc(c.title || 'untitled')}</b>${kind}${stt}${ws ? chip('warning', 'warn') : ''}<span class="grow"></span>${(c.nodes || []).map(nlink).join(' ')}</header>` + ws +
      `<pre class="code">${esc(c.src)}</pre>${c.error ? `<pre class="code out">${esc(c.error)}</pre>` : ''}${c.stdout ? `<pre class="code out">${esc(c.stdout)}</pre>` : ''}</article>`;
  }).join('') || '<p class="k">No script cells.</p>';
}
function renderClaims() {
  const live = D.claims.filter(c => c.live), old = D.claims.filter(c => !c.live);
  const card = c => `<article class="card ${c.tag === 'confirmatory' ? 'conf' : 'expl'}"><div class="row">${chip(c.tag, c.tag === 'confirmatory' ? 'acc' : '')}${c.kind && c.kind !== 'finding' ? chip(c.kind, 'warn') : ''}<b class="mono">${esc(c.name)}</b></div>` +
    `<p class="claim">${claimText(c)}</p><p class="k">${esc(c.tag_why)}.</p><div class="acts"><a class="btn" href="#graph" data-go="claim:${esc(c.name)}">Show in graph</a>${c.live && c.cell != null ? `<a class="btn" href="#export" data-export="claim:${esc(c.name)}">Export notebook</a>` : ''}</div></article>`;
  $('#claims-list').innerHTML = (live.map(card).join('') || '<p class="k">No claims stated yet.' + (D.plan.claims.length ? ' The script declares: ' + esc(D.plan.claims.map(c => c.name).join(', ')) + '.' : '') + '</p>') +
    (old.length ? '<h3>No longer in the script</h3>' + old.map(card).join('') : '');
}
const ovId = name => 'ov-' + Array.from(String(name)).map(ch => /\w/.test(ch) ? ch : '_' + ch.charCodeAt(0).toString(16)).join('');
function renderDecisions() {
  $('#decisions-list').innerHTML = D.decisions.filter(d => d.live).map(d => {
    const cur = d.history.filter(x => x.key === d.current).slice(-1)[0] || d.history[d.history.length - 1] || {}, id = ovId(d.name);
    const has = own(st.ov, d.name);
    return `<article class="card"><div class="row"><b class="mono">${esc(d.name)}</b>${d.history.length > 1 ? chip(d.history.length - 1 + ' revision' + (d.history.length > 2 ? 's' : ''), 'warn') : ''}${has ? chip('override set', 'acc') : ''}` +
      `<span class="grow"></span><a class="nl" href="#graph" data-go="${esc(d.current)}">show in graph</a></div>` +
      (cur.why ? `<p style="margin:6px 0 2px">${esc(cur.why)}</p>` : '') +
      '<ul class="plain">' + d.history.map(x => `<li><span class="mono k">run ${esc(x.run)}, event ${esc(x.seq)}</span> <span class="mono">${esc(JSON.stringify(x.value))}</span>` +
        (x.after_results && x.after_results.length ? `<div>${chip('revised after results existed', 'warn')} <span class="k">${esc(x.after_results.join(', '))} had already been computed with the old value</span></div>` : '') + '</li>').join('') + '</ul>' +
      `<div class="form" style="margin-top:8px"><label for="${esc(id)}">Try another value (JSON)</label><textarea id="${esc(id)}" rows="2" data-ov="${esc(d.name)}">${esc(JSON.stringify(has ? st.ov[d.name] : cur.value))}</textarea>` +
      `<div class="row"><button type="button" data-ovset="${esc(d.name)}">Use in export</button>${has ? `<button type="button" data-ovclr="${esc(d.name)}">Clear</button>` : ''}</div><p class="err" id="${esc(id)}-err" hidden></p></div></article>`;
  }).join('') || '<p class="k">No decisions recorded.</p>';
  $('#ovbox').hidden = !Object.keys(st.ov).length;
  $('#ovcmd').textContent = rerunCmd();
}
const shq = s => "'" + String(s).replace(/'/g, "'\\''") + "'";
function rerunCmd() { return 'python wf.py exec ' + shq(D.meta.script || 'analysis.py') + Object.keys(st.ov).map(k => ' --set ' + shq(k + '=' + JSON.stringify(st.ov[k]))).join(''); }
function renderChecks() {
  const live = D.checks.filter(c => c.live).sort((a, b) => (a.ok - b.ok) || (b.blocking - a.blocking));
  $('#checks-list').innerHTML = (live.length ? '<ul class="plain card">' + live.map(c => {
    const hist = c.history.map(x => 'run ' + x.run + (x.ok ? ' pass' : ' fail')).join(', then ');
    return `<li><div class="row">${chip(c.ok ? 'pass' : c.blocking ? 'fail, blocking' : 'flag', c.ok ? 'ok' : c.blocking ? 'bad' : 'warn')}<b class="mono">${esc(c.name)}</b>${chip(c.kind)}${c.blocking ? chip('blocking') : chip('advisory')}<span class="grow"></span>on ${nlink((c.on || [])[0])}</div>` +
      `<div class="k">${esc(c.detail || '')}${c.history.length > 1 ? ' · history: ' + esc(hist) : ''}</div><div class="k mono">${esc(c.src || '')}</div>${c.note ? `<div class="k">${esc(c.note)}</div>` : ''}</li>`;
  }).join('') + '</ul>' : '<p class="k">No checks recorded yet.' + (D.plan.checks.length ? ' The script declares ' + D.plan.checks.length + '.' : '') + '</p>') +
    (D.reviews.length ? '<h3>Reviews</h3><ul class="plain card">' + D.reviews.map(r => `<li>${chip(r.verdict === 'ok' ? 'approved' : 'rejected', r.verdict === 'ok' ? 'ok' : 'bad')} ${nlink(r.key)} by <b>${esc(r.by)}</b> ${r.valid ? '' : chip('void: that version is gone', 'warn')}<div class="k">${esc(r.note || '')}</div></li>`).join('') + '</ul>' : '');
}

/* ---------- check composer: a patch for wf apply (contracts/README.md section 11) ----------
   The patch is data: each check names a form and fills its slots, and wf apply writes the Python line from its own table.
   TPL renders the same table here, so the preview is the line that lands in the script. */
const pyStr = s => JSON.stringify(String(s));
const pyRef = v => { const s = String(v), m = /^([^[\]]+)\[([\s\S]*)\]$/.exec(s); return m && /^[\p{L}\p{Nl}_][\p{L}\p{Nl}\p{Mn}\p{Mc}\p{Nd}\p{Pc}]*$/u.test(m[1]) ? m[1] + '[' + (/^(0|-?[1-9][0-9]*)$/.test(m[2]) ? m[2] : pyStr(m[2])) + ']' : s; };
const CHECK_NAME = /^[A-Za-z_][A-Za-z0-9_]{0,119}$/, NUMBER = /^-?\d+(\.\d+)?([eE][+-]?\d+)?$/;
/* form: label, the value input's caption (val) or an other-result select (other), slots(text) -> the form's slots or null, line(N, R, slots) */
const TPL = {
  rows: {label: 'has at least N rows', val: 'N', err: 'Write the row count as a whole number, 1 or more.',
    slots: x => { const t = String(x || '').trim() || '1', n = Number(t); return /^\d+$/.test(t) && Number.isSafeInteger(n) && n >= 1 ? {n} : null; },
    line: (N, R, s) => `check(${N}, ${R}, lambda d: d["rows"] >= ${s.n})`},
  nulls: {label: 'has no nulls', line: (N, R) => `check(${N}, ${R}, lambda d: d["nulls"] == 0)`},
  keep: {label: 'keeps the row count of another result', other: true, line: (N, R, s) => `check_rows(${N}, ${R}, ${pyRef(s.other)})`},
  field: {label: 'a field meets a threshold', val: 'Condition, for example max_smd < 0.1', err: 'Write the condition as: field < number.',
    slots: x => { const m = /^\s*(\w+)\s*(<=|>=|<|>|==|!=)\s*(\S+)\s*$/.exec(x || ''); return m && NUMBER.test(m[3]) ? {field: m[1], op: m[2], value: m[3]} : null; },
    line: (N, R, s) => `check(${N}, ${R}, lambda d: d[${pyStr(s.field)}] ${s.op} ${s.value})`},
  budget: {label: 'is used within its budget (protected data)', line: (N, R) => `check_budget(${N}, ${R})`},
  notfrom: {label: 'does not descend from another result', other: true, line: (N, R, s) => `check_lineage(${N}, ${R}, must_not=[${pyRef(s.other)}])`},
  from: {label: 'descends from a required function', val: 'Function name, for example validate_model', err: 'Write the function name, for example validate_model.',
    slots: x => { const f = String(x || '').trim(); return /^[A-Za-z_]\w*$/.test(f) ? {fn: f} : null; },
    line: (N, R, s) => `check_lineage(${N}, ${R}, must=[${pyStr(s.fn)}])`},
  reviewed: {label: 'was reviewed in this exact version', line: (N, R) => `check_reviewed(${N}, ${R})`},
  conf: {label: 'is confirmatory', line: (N, R) => `check_confirmatory(${N}, ${R})`}
};
/* the line wf apply writes for one check of the patch (section 11's table) */
const patchLine = c => { const l = TPL[c.form].line(pyStr(c.name), pyRef(c.on), c); return c.blocking ? l.slice(0, -1) + ', blocking=True)' : l; };
const PATCH_TITLE = 'checks added from the monitor';
const usedCheckNames = () => new Set(D.checks.map(c => c.name).concat(D.plan.checks.map(c => c.name), st.patch.map(p => p.check.name)));
const comp = {check: null, line: null, err: null};
function composeLine() {
  const form = own(TPL, $('#mk-tpl').value) ? $('#mk-tpl').value : 'rows', t = TPL[form], v = $('#mk-on').value, used = usedCheckNames();
  $('#mk-val-l').hidden = !t.val; $('#mk-other-l').hidden = !t.other;
  if (t.val) $('#mk-val-t').textContent = t.val;
  let name = $('#mk-name').value.trim(), err = null;
  if (name) { if (!CHECK_NAME.test(name)) err = 'A check name starts with a letter or an underscore and has only letters, digits and underscores, at most 120 characters.'; else if (used.has(name)) err = 'A check named ' + name + ' already exists in the script or in this patch; wf apply would refuse it.'; }
  else { let b0 = (base(v) || 'result').replace(/\W/g, '_').slice(0, 100); if (/^\d/.test(b0)) b0 = '_' + b0; b0 += '_' + form; name = b0; for (let i = 2; used.has(name); i++) name = b0 + '_' + i; }
  let check = null;
  if (!v) err = err || 'Nothing to check yet: run the script first.';
  else if (st.patch.length >= 50) err = 'A patch holds at most 50 checks: apply this one, then compose the rest.';
  else if (!err) {
    const slots = t.slots ? t.slots($('#mk-val').value) : t.other ? {other: $('#mk-other').value || v} : {};
    if (!slots) err = t.err;
    else { check = Object.assign({form, name, on: v}, slots); if ($('#mk-block').checked) check.blocking = true; }
  }
  const line = check ? patchLine(check) : null;
  comp.check = check; comp.line = line; comp.err = err;
  $('#mk-out').textContent = line || '# ' + (err || '');
  $('#mk-err').hidden = !err; $('#mk-err').textContent = err || '';
  $('#mk-add').disabled = !line;
}
function patchObj() {
  return {wf_patch: 2, script: D.meta.script || '', script_sha: D.meta.script_sha || '', title: PATCH_TITLE, checks: st.patch.map(p => p.check)};
}
const patchText = () => JSON.stringify(patchObj(), null, 1) + '\n';
const applyCmd = () => 'python wf.py apply ' + shq(D.meta.script || 'analysis.py') + ' wf-patch.json';
function renderPatch() {
  const n = st.patch.length;
  $('#mk-ph').textContent = n ? 'Patch: ' + plural(n, 'check') : 'Patch: nothing added yet';
  $('#mk-patch').textContent = n ? patchText() : 'Add a check above. The patch names the script and its sha, so wf apply refuses it if the script changed since this page was built.';
  $('#mk-lines-l').hidden = !n;
  $('#mk-lines').hidden = !n;
  $('#mk-lines').textContent = n ? '# %% ' + PATCH_TITLE + '\n' + st.patch.map(p => p.line).join('\n') : '';
  $('#mk-apply').textContent = applyCmd();
  ['#mk-copy', '#mk-dl', '#mk-clear'].forEach(s => { $(s).disabled = !n; });
}
function composer() {
  /* a reference is the var of a current recorded result (section 11): planned results are not recorded yet, so wf apply would refuse them;
     so would it a var several current results share (df = step(load); df = step(clean, df)), which names only the last one at the end of the script */
  const shared = new Map(); Object.values(N).forEach(n => { if (n.current && n.var) shared.set(n.var, (shared.get(n.var) || 0) + 1); });
  const vars = Array.from(new Set(Object.values(N).filter(n => n.current && n.var && n.kind !== 'count' && shared.get(n.var) === 1).sort((a, b) => a.first_seq - b.first_seq).map(n => n.var)));
  const opts = vars.map(v => `<option value="${esc(v)}">${esc(v)}</option>`).join('');
  $('#mk-on').innerHTML = opts; $('#mk-other').innerHTML = opts;
  $('#mk-tpl').innerHTML = Object.keys(TPL).map(k => `<option value="${k}">${esc(TPL[k].label)}</option>`).join('');
  $('#mk').addEventListener('input', composeLine); $('#mk').addEventListener('change', composeLine); $('#mk').addEventListener('submit', e => e.preventDefault());
  $('#mk-add').addEventListener('click', () => { composeLine(); if (!comp.check) return; st.patch.push({check: comp.check, line: comp.line}); $('#mk-name').value = ''; composeLine(); renderPatch(); });
  $('#mk-clear').addEventListener('click', () => { st.patch = []; composeLine(); renderPatch(); });
  $('#mk-copy').addEventListener('click', ev => copy(patchText(), ev.currentTarget));
  $('#mk-cmd').addEventListener('click', ev => copy(applyCmd(), ev.currentTarget));
  $('#mk-dl').addEventListener('click', ev => download('wf-patch.json', patchText(), 'application/json', ev.currentTarget));
  composeLine(); renderPatch();
}
function renderLedger() {
  const hide = $('#hidereuse').checked;
  const rows = EV.filter(e => !hide || !(e.cached || e.t === 'cell')), shown = rows.slice(0, st.ledgerLimit);
  $('#ledger-list').innerHTML = shown.map(e =>
    `<a class="ev ${e.t === 'run_start' ? 'runstart' : ''} ${(e.t === 'check' && e.ok === false) || e.status === 'error' || (e.t === 'verify' && e.ok === false) ? 'fail' : ''} ${e.seq === st.cur ? 'at' : ''}" href="#graph" data-seq="${esc(e.seq)}"><span>${esc(e.seq)}</span><span>run ${esc(e.run)}</span><span>${esc(e.msg)}</span></a>`).join('') || '<p class="k" style="padding:10px">The ledger is empty.</p>';
  const more = $('#ledger-more'), left = rows.length - shown.length;
  more.hidden = left <= 0;
  more.textContent = 'Show ' + fmtInt(Math.min(500, left)) + ' more (' + fmtInt(left) + ' not shown)';
}
function renderAsk() {
  const qs = D.ask || [], sel = $('#ask-q');
  if (!sel.options.length) sel.innerHTML = qs.map((x, i) => `<option value="${i}">${esc(x.q)}</option>`).join('');
  const x = qs[+sel.value || 0];
  $('#ask-out').textContent = x ? '$ ' + x.q + '\n' + x.out : 'Run the script first: there is nothing to ask yet.';
  $('#ask-n').textContent = x ? x.out.split('\n').length + ' lines, ' + x.out.length + ' characters. Other questions: wf find with --kind, --status, --tag, --group, --run, --col, --text, --up, --down; wf show; wf diff; wf graph for the nodes and typed edges as JSON.' : '';
}

/* ---------- notebook export, built in the page exactly as contracts/README.md section 10 says (S36 compares it with the CLI).
   The page assembles; Python computes: a cell's source without its wf imports (cells[].nb_src) and the markdown lines
   that depend on the ledger or the script (export.lines) come from the island as they are. ---------- */
function closure(start) {
  const need = new Set(start); let grew = true;
  while (grew) { grew = false; Array.from(need).forEach(i => ((D.cells[i] || {}).deps || []).forEach(j => { if (!need.has(j)) { need.add(j); grew = true; } })); }
  return need;
}
const REGISTERS = /(^|[^\w.])register_(digester|serializer)\s*\(/;
const registers = c => String(c.src || '').split('\n').some(l => REGISTERS.test(l.replace(/#.*$/, '')));
function sliceCells(start) {
  /* the dependency closure of the target's cell, every cell that registers a digester or serializer, and every cell with a
     name-analysis warning that runs before an included cell (its bindings cannot be seen, so it may be needed) */
  const need = closure([start].concat(D.cells.filter(registers).map(c => c.i)));
  for (let grew = true; grew;) {
    grew = false;
    const last = Math.max.apply(null, Array.from(need));
    D.cells.forEach(c => { if (c.warnings && c.warnings.length && c.i < last && !need.has(c.i)) { closure([c.i]).forEach(j => need.add(j)); grew = true; } });
  }
  return Array.from(need).sort((a, b) => a - b);
}
const nbLines = src => { const p = String(src).split('\n'); return p.map((l, i) => i < p.length - 1 ? l + '\n' : l).filter((l, i, a) => !(i === a.length - 1 && l === '')); };
const fmtUTC = ts => { const d = new Date(Number(ts) * 1000); if (isNaN(d.getTime())) return String(ts); const s = d.toISOString(); return s.slice(0, 10) + ' ' + s.slice(11, 16) + ' UTC'; };
function targetInfo(t) {
  if (!t) return null;
  if (t === '*') return D.cells.length && D.runs.length ? {label: 'the whole script', all: true} : null;
  if (t.indexOf('claim:') === 0) { const c = D.claims.find(x => 'claim:' + x.name === t && x.live); return c && c.cell != null ? {label: c.name, cell: c.cell, kind: 'claim'} : null; }
  const n = own(N, t) ? N[t] : null; return n && n.current && n.cell != null && n.kind === 'step' ? {label: n.name, cell: n.cell, kind: n.kind} : null;
}
function cellsGone() {
  /* cells were removed from the script after its last run: a cell number the island records (a current node's or a live
     claim's cell, or a cell event of the last run) no longer names a script cell, so no notebook can be built from them
     until the script is run again (export.cells_gone) */
  const last = D.runs[D.runs.length - 1], n = D.cells.length, gone = i => Number.isInteger(i) && i >= n;
  return !!last && (Object.values(N).some(x => x.current && gone(x.cell)) || D.claims.some(c => c.live && gone(c.cell)) ||
    EV.some(e => e.t === 'cell' && e.run === last.run && gone(e.i)));
}
function localFiles(need) {
  /* the local module files the included cells import (island cells[].local), in first-use order: export.local_files */
  const out = [];
  need.forEach(i => (D.cells[i].local || []).forEach(f => { if (out.indexOf(f) < 0) out.push(f); }));
  return out;
}
function buildNotebook(t, overrides) {
  const ti = targetInfo(t); if (!ti) return null;
  if (cellsGone() || (!ti.all && !D.cells[ti.cell])) return {stale: true, ti};
  const ov = overrides || st.ov, last = D.runs[D.runs.length - 1];
  const need = ti.all ? D.cells.map(c => c.i) : sliceCells(ti.cell), expected = Object.create(null);
  if (need.some(i => !D.cells[i])) return {stale: true, ti};
  need.forEach(i => (D.cells[i].steps || []).forEach(s => { const n = N[s.key]; if (!n) return; (expected[s.name] = expected[s.name] || []).push({occ: s.occ, out: n.out == null ? null : n.out, digest: n.digest == null ? null : n.digest, seed: n.seed == null ? null : n.seed}); }));
  const md = ['# Rerun: ' + ti.label + '\n', '\n', 'Exported from the wf ledger of `' + D.meta.script + '` (run ' + last.run + ', ' + fmtUTC(last.ts) + ').\n', '\n'];
  if (ti.all) md.push('This notebook holds all ' + D.cells.length + ' of the script\'s cells. It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n');
  else md.push('This notebook holds ' + need.length + ' of the script\'s ' + D.cells.length + ' cells: the ones `' + ti.label + '` depends on. ',
    'It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n');
  const lines = D.export.lines || {recorded: null, files: null}, local = localFiles(need);
  if (lines.recorded) md.push('\n', lines.recorded);
  if (Object.keys(ov).length) md.push('\n', '**Overrides in effect:** `' + JSON.stringify(ov) + '`. Results downstream of them are expected to differ, and the claims keep their original wording.\n');
  if (local.length && lines.files) md.push('\n', lines.files.replace('%s', () => local.map(f => '`' + f + '`').join(', ')));
  const code = src => ({cell_type: 'code', execution_count: null, metadata: {}, outputs: [], source: nbLines(src)});
  const cells = [{cell_type: 'markdown', metadata: {}, source: md}, code(D.export.shim), code('_WF.update(json.loads(' + JSON.stringify(JSON.stringify({expected, frozen: D.frozen, overrides: ov})) + '))')]
    .concat(need.map(i => code('# %% ' + (D.cells[i].title || 'cell ' + i) + '\n' + (typeof D.cells[i].nb_src === 'string' ? D.cells[i].nb_src : D.cells[i].src))), [code('wf_report()')]);
  return {nb: {cells, metadata: {kernelspec: {display_name: 'Python 3', language: 'python', name: 'python3'}, language_info: {name: 'python'}}, nbformat: 4, nbformat_minor: 4}, need, expected, ti};
}
function renderExport() {
  const sel = $('#ex-target');
  if (!sel.options.length) {
    const o = (D.cells.length && D.runs.length ? [['*', 'the whole script']] : []).concat(D.claims.filter(c => c.live && c.cell != null).map(c => ['claim:' + c.name, 'claim: ' + c.name]))
      .concat(Object.values(N).filter(n => n.current && n.cell != null && n.kind === 'step').sort((a, b) => a.first_seq - b.first_seq).map(n => [n.key, 'result: ' + n.name + (n.var ? '  (' + n.var + ')' : '')]));
    sel.innerHTML = o.map(x => `<option value="${esc(x[0])}">${esc(x[1])}</option>`).join('');
    const first = D.claims.find(c => c.live && c.cell != null);
    if (!st.target && first) st.target = 'claim:' + first.name;
  }
  if (st.target && targetInfo(st.target)) sel.value = st.target;
  st.target = sel.value;
  const b = buildNotebook(st.target);
  exOffer(!!b && !b.stale);
  if (!b) { $('#ex-info').innerHTML = '<p class="k">Nothing to export yet: run the script first.</p>'; $('#ex-text').value = ''; return; }
  if (b.stale) {
    $('#ex-info').innerHTML = '<p class="k" id="ex-stale">Cells were removed from the script after its last run, so the cells the ledger recorded are no longer the script\'s cells: rerun the script before exporting (Copy rerun command), then rebuild this page.</p>';
    $('#ex-text').value = '';
    return;
  }
  const nres = Object.values(b.expected).reduce((a, x) => a + x.length, 0), ovk = Object.keys(st.ov);
  $('#ex-info').innerHTML = `<h2 class="mono">${esc(b.ti.label)}</h2><div class="chips">${chip(b.need.length + ' of ' + D.cells.length + ' cells', 'acc')}${chip(plural(nres, 'result') + ' to recompute')}${b.ti.all ? '' : chip(D.cells.length - b.need.length + ' cells left out')}${ovk.length ? chip('what-if, overrides: ' + ovk.join(', '), 'warn') : ''}</div>` +
    `<p class="k">Cells included: ${b.need.map(i => '[' + i + '] ' + esc(D.cells[i].title || '')).join(', ')}.</p>` +
    '<p class="k">Counts and ledger-derived checks (order, lineage, budget, review) travel as recorded facts, because a notebook has no ledger to recompute them from.</p>';
  $('#ex-whatif').innerHTML = ovk.length ? chip('what-if', 'warn') + ' ' + esc('Overrides are set, so this notebook is a what-if: results downstream of them are expected to differ, and the claims keep their original wording. The report prints a what-if banner directly above the claims.')
    : esc('With an override set in the Decisions view, the notebook becomes a what-if: results downstream of the override are expected to differ, and the claims keep their original wording. The report prints a what-if banner directly above the claims.');
  $('#ex-text').value = JSON.stringify(b.nb, null, 1);
}
function copy(text, btn) {
  const old = btn.textContent, done = ok => { btn.textContent = ok ? 'Copied' : 'Copy blocked: select the text'; setTimeout(() => { btn.textContent = old; }, 1800); };
  const fallback = () => { try { const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.left = '0'; ta.style.top = '0'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select(); const ok = document.execCommand('copy'); ta.remove(); btn.focus(); done(ok); } catch (e) { done(false); } };
  try { navigator.clipboard.writeText(text).then(() => done(true), fallback); } catch (e) { fallback(); }
}
const flash = (btn, msg) => { const old = btn.textContent; btn.textContent = msg; setTimeout(() => { btn.textContent = old; }, 1800); };
let hostSave = null;
const exState = {canSave: false, ok: true};
function exOffer(ok) {
  /* the Export view offers a download and a copy only for a notebook it could build */
  exState.ok = ok;
  $('#ex-dl').hidden = !(exState.canSave && ok);
  $('#ex-copy').disabled = !ok;
}
function download(name, text, type, btn) {
  /* a download the user asked for: the browser saves it; the page itself never writes (I11) */
  if (hostSave) { hostSave({filename: /\.json$/.test(name) ? name : name + '.json', data: text}).then(() => flash(btn, 'Saved'), e => flash(btn, e && e.code === 'declined' ? 'Not saved' : 'Saving is unavailable here')); return; }
  const a = document.createElement('a'), url = URL.createObjectURL(new Blob([text], {type}));
  a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

/* ---------- routing and events ---------- */
const VIEWS = ['graph', 'script', 'claims', 'decisions', 'checks', 'ask', 'ledger', 'export'];
function route() {
  const h = (location.hash || '').slice(1), v = VIEWS.indexOf(h) >= 0 ? h : 'graph';
  VIEWS.forEach(x => { $('#v-' + x).hidden = x !== v; });
  document.querySelectorAll('nav.views a').forEach(a => { if (a.getAttribute('href') === '#' + v) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  if (!st.done[v]) {
    st.done[v] = true;
    if (v === 'script') renderScript();
    if (v === 'claims') renderClaims();
    if (v === 'checks') { renderChecks(); composer(); }
    if (v === 'ask') renderAsk();
    if (v === 'ledger') renderLedger();
  }
  if (v === 'export') renderExport();
  if (v === 'decisions') renderDecisions();
  const nav = $('nav.views');
  if (st.view !== undefined && st.view !== v && nav.getBoundingClientRect().top < 0) nav.scrollIntoView({block: 'start'});   /* a new view starts at its top */
  st.view = v;
  if (v === 'graph') { renderGraph(); if (st.sel) centerOn(st.sel, st.wantScroll); st.wantScroll = false; }
}
function go(hash) { if (location.hash === hash) route(); else location.hash = hash; }
document.addEventListener('click', ev => {
  const t = ev.target && ev.target.closest ? ev.target : (ev.target && ev.target.parentNode);
  if (!t || !t.closest) return;
  const node = t.closest('#g .n'), goEl = t.closest('[data-go]'), ex = t.closest('[data-export]'), sq = t.closest('[data-seq]'), sg = t.closest('[data-seqgo]');
  if (node) { select(node.getAttribute('data-id'), {center: false, reveal: false}); if (window.matchMedia('(max-width: 999px)').matches) $('#detail').scrollIntoView({block: 'nearest'}); return; }
  if (goEl) { ev.preventDefault(); const id = goEl.getAttribute('data-go'); if ($('#q-res').contains(goEl)) { $('#q').value = ''; renderFind(); } select(id, {vertical: true}); st.wantScroll = true; go('#graph'); return; }
  if (ex) { ev.preventDefault(); st.target = ex.getAttribute('data-export'); go('#export'); return; }
  if (sg) { ev.preventDefault(); stop(); setCurNow(+sg.getAttribute('data-seqgo')); return; }
  if (sq) { ev.preventDefault(); stop(); setCurNow(+sq.getAttribute('data-seq')); go('#graph'); return; }
  const exp = t.closest('[data-expand]'), col = t.closest('[data-collapse]');
  if (exp) { expandGroup(exp.getAttribute('data-expand')); return; }
  if (col) { const gk = col.getAttribute('data-collapse'); st.open.delete(gk); st.sel = gk; renderGraph(); renderDetail(); const el = unitEl(gk); if (el) el.focus(); return; }
  const set = t.closest('[data-ovset]'), clr = t.closest('[data-ovclr]');
  if (set) {
    const name = set.getAttribute('data-ovset'), ta = document.getElementById(ovId(name)), er = document.getElementById(ovId(name) + '-err');
    try { st.ov[name] = JSON.parse(ta.value); renderDecisions(); } catch (e) { er.hidden = false; er.textContent = 'That is not valid JSON. Strings need double quotes, for example "ancova".'; }
  }
  if (clr) { delete st.ov[clr.getAttribute('data-ovclr')]; renderDecisions(); }
});
function expandGroup(gk) {
  /* draw the members of a group; the selection moves to its first current member, which takes the focus */
  st.open.add(gk);
  const ms = G.filter(g => g.gk === gk), m = ms.find(g => g.live) || ms[0];
  if (m) st.sel = m.id;
  renderGraph(); renderDetail();
  const el = unitEl((lastM.rid.get(st.sel)) || st.sel); if (el) el.focus();
}
$('#g').addEventListener('keydown', ev => {
  const n = ev.target.closest && ev.target.closest('.n');
  if (!n || (ev.key !== 'Enter' && ev.key !== ' ')) return;
  ev.preventDefault();
  const id = n.getAttribute('data-id');
  if (String(id).indexOf('grp:') === 0 && st.sel === id) expandGroup(id);   /* Enter on a selected group draws its members */
  else if (st.sel === id) { const d = $('#detail'); d.focus({preventScroll: true}); d.scrollIntoView({block: 'nearest'}); }   /* and on a selected box, moves into its details */
  else select(id, {center: false, reveal: false});
});
$('#seq').addEventListener('input', ev => { stop(); setCur(+ev.target.value); });
$('#play').addEventListener('click', play);
$('#latest').addEventListener('click', () => { stop(); setCurNow(maxSeq); });
$('#dead').addEventListener('change', ev => { st.dead = ev.target.checked; renderGraph(); });
$('#grp').addEventListener('click', () => { st.collapse = !(lastM && lastM.collapsed); st.open.clear(); renderGraph(); renderDetail(); });
$('#q').addEventListener('input', renderFind);
$('#q').addEventListener('keydown', ev => {
  if (ev.key === 'Enter') { ev.preventDefault(); const h = findNodes($('#q').value)[0]; if (h) { $('#q').value = ''; renderFind(); select(h.id, {vertical: true}); const el = unitEl(lastM.rid.get(h.id) || h.id); if (el) el.focus(); } }
  if (ev.key === 'Escape') { $('#q').value = ''; renderFind(); }
});
$('#zin').addEventListener('click', () => { st.zoom = Math.min(1.6, st.zoom * 1.2); renderGraph(); });
$('#zout').addEventListener('click', () => { st.zoom = Math.max(0.3, st.zoom / 1.2); renderGraph(); });
$('#zfit').addEventListener('click', () => { st.zoom = Math.max(0.3, Math.min(1, ($('#g').clientWidth - 2) / getLayout(model()).w)); renderGraph(); });
$('#lin').addEventListener('click', ev => { st.lineage = !st.lineage; ev.currentTarget.setAttribute('aria-pressed', String(st.lineage)); renderGraph(); });
$('#hidereuse').addEventListener('change', () => { st.ledgerLimit = 500; renderLedger(); });
$('#ledger-more').addEventListener('click', () => { st.ledgerLimit += 500; renderLedger(); });
$('#ask-q').addEventListener('change', renderAsk);
$('#ex-target').addEventListener('change', ev => { st.target = ev.target.value; renderExport(); });
$('#ex-copy').addEventListener('click', ev => { if (exState.ok) copy($('#ex-text').value, ev.currentTarget); });
$('#ex-cmd').addEventListener('click', ev => copy(rerunCmd(), ev.currentTarget));
$('#ovcopy').addEventListener('click', ev => copy(rerunCmd(), ev.currentTarget));
const nbName = ext => 'rerun_' + String((targetInfo(st.target) || {}).label || 'result').replace(/[^\w]+/g, '_') + ext;
$('#ex-dl').addEventListener('click', ev => { if (exState.ok) download(nbName('.ipynb'), $('#ex-text').value, 'application/x-ipynb+json', ev.currentTarget); });
if (window.claude && typeof window.claude.use === 'function' && location.protocol !== 'file:') {
  /* hosted viewer: saving goes through the host, which does not accept .ipynb, so files are offered as .json */
  window.claude.use('downloads').then(dl => {
    if (!dl) return;
    hostSave = x => dl.save(x);
    const b = $('#ex-dl'); exState.canSave = true; b.hidden = !exState.ok; b.textContent = 'Save notebook (.json)';
    $('#ex-hint').textContent = 'The file is saved as .json here: rename it to .ipynb. If saving or copying is blocked, select the text below.';
  }, () => {});
} else {
  exState.canSave = true; $('#ex-dl').hidden = false;
}
window.addEventListener('hashchange', route);
let rz = null;
window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(renderGraph, 120); });

$('#dead').checked = st.dead;
renderHeader();
const firstConf = D.claims.find(c => c.live && c.tag === 'confirmatory');
const liveSteps = G.filter(g => g.live && g.n && g.n.kind === 'step');
st.sel = firstConf && firstConf.primary && gById.has(firstConf.primary) ? firstConf.primary : liveSteps.length ? liveSteps[liveSteps.length - 1].id : (G[0] ? G[0].id : null);
renderGraph(); renderDetail(); renderCap(); route();
if (st.sel) centerOn(st.sel);
if (D.meta.live && D.meta.status === 'running') setTimeout(() => location.reload(), 2000);
window.__wf = {D, st, buildNotebook, select, setCur: setCurNow, replayState, findNodes, model: () => lastM};
window.__wfReady = performance.now();
})();
</script>
</body>
</html>
````
<!-- wf:end -->

### The packager

`tools/package.py` builds `dist/wf.py` and then calls `tools/plan_appendix.py`, which rewrites the generated parts of this plan. It copies the single file into `skills/wf/` only where that folder has a `SKILL.md`.

### `tools/package.py`

<!-- wf:file tools/package.py -->
````python
#!/usr/bin/env python3
"""Build the single-file wf.py from the wf/ package (plan phase 5; contracts/README.md sections 1 and 2).

    python tools/package.py              write dist/wf.py and what follows from it (below)
    python tools/package.py --out PATH   write PATH only
    python tools/package.py --src DIR --out PATH   build from another copy of the package (for tests)

The modules are concatenated in the contract's import order (read from the "Import graph" line of
contracts/README.md), then wf/__init__.py (the exports) and wf/__main__.py (the entry point). Package-relative
imports are removed, and wf/monitor.template.html is inlined as _TEMPLATE_INLINE, so the result needs no other file.

A module that breaks a packaging rule stops the build before anything is written: exit 1, one line per problem,
naming the module and line. The rules: siblings are imported only at module top level, relatively, from a module
earlier in the order; no absolute import of wf; no two modules bind the same top-level name; module-level imports are
standard library only; no module reads its own file except monitor._template; no `if __name__ == "__main__"` block
outside __main__.py. The output depends only on the source files, so two builds give identical bytes.

After dist/wf.py the default build writes three more things, each only where it has a place, so it runs the same
in the repository and in a tree split from the build plan (plan section 0):

- skills/wf/wf.py, a copy of the single file, when skills/wf/SKILL.md exists (the skill is not part of the plan);
- the generated parts of wf-build-plan.md (tools/plan_appendix.py), when the plan is in the tree. In a tree split
  from the plan this rewrites nothing: the last line says the plan is unchanged;
- .specs/wf/MANIFEST.sha256: the sha256 of every build source that exists (the modules, the template, the plan, the
  contracts and this tool) and of dist/wf.py, in `shasum -a 256 -c` format, paths relative to the root.
"""
import argparse, ast, hashlib, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "wf")
TEMPLATE_NAME = "monitor.template.html"
CONTRACT = os.path.join(ROOT, "contracts", "README.md")
DIST = os.path.join(ROOT, "dist", "wf.py")
SKILL_COPY = os.path.join(ROOT, "skills", "wf", "wf.py")
MANIFEST = os.path.join(ROOT, ".specs", "wf", "MANIFEST.sha256")
BEGIN, END = "# ==== WF-CORE-BEGIN ====", "# ==== WF-CORE-END ===="
TAIL = ["__init__", "__main__"]          # after the import order: the package's exports, then the entry point
ORDER_FREE = {"__all__", "__version__"}  # may be bound by more than one module; the last one (__init__) wins
OWN_FILE_OK = {("monitor", "_template")}  # the only function allowed to read its own file through __file__
STD = set(sys.stdlib_module_names)


class Problems(list):
    def add(self, mod, node_or_line, msg):
        line = node_or_line if isinstance(node_or_line, int) else getattr(node_or_line, "lineno", 0)
        self.append("wf/%s.py:%d: %s" % (mod, line, msg))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def import_order(problems):
    """The module order from contracts/README.md: the backticked names after 'Import graph ...:'."""
    for line in read(CONTRACT).splitlines():
        if line.startswith("Import graph"):
            names = re.findall(r"`(\w+)`", line.split(":", 1)[1] if ":" in line else "")
            if names:
                return names
    problems.append("contracts/README.md: no 'Import graph ...: `a`, `b`, ...' line giving the module order")
    return []


def core_block(src):
    """What shim._core_src() returns for a file: the lines between the WF-CORE markers (first occurrences)."""
    a, b = src.index(BEGIN), src.index(END)
    return src[a:b].split("\n", 1)[1].rstrip() + "\n"


def walk_module_level(tree, into_classes=True):
    """Nodes that run when the module is imported: everything but the bodies of functions, lambdas and
    comprehensions (and of classes, when into_classes is false: names bound there are not module names)."""
    stack = list(tree.body)
    while stack:
        n = stack.pop(0)
        yield n
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp,
                          ast.GeneratorExp)) or (isinstance(n, ast.ClassDef) and not into_classes):
            continue
        stack[0:0] = list(ast.iter_child_nodes(n))


def bindings(tree):
    """Top-level names a module binds: {name: (source, line)}. Source is 'def' for a definition or assignment (a
    clash with any other module), or 'import:<what>' for an import (two modules may import the same thing)."""
    out = {}
    for n in walk_module_level(tree, into_classes=False):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.setdefault(n.name, ("def", n.lineno))
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.setdefault(n.id, ("def", n.lineno))
        elif isinstance(n, ast.Import):
            for a in n.names:
                top = a.name.split(".")[0]
                out.setdefault(a.asname or top, ("import:" + (a.name if a.asname else top), n.lineno))
        elif isinstance(n, ast.ImportFrom) and not n.level:
            for a in n.names:
                out.setdefault(a.asname or a.name, ("import:%s.%s" % (n.module, a.name), n.lineno))
    for n in ast.walk(tree):  # `global x` in a function creates a module name at run time
        if isinstance(n, ast.Global):
            for g in n.names:
                out.setdefault(g, ("def", n.lineno))
    return out


def is_main_guard(n):
    t = n.test if isinstance(n, ast.If) else None
    return isinstance(t, ast.Compare) and isinstance(t.left, ast.Name) and t.left.id == "__name__" and \
        any(isinstance(c, ast.Constant) and c.value == "__main__" for c in t.comparators)


def analyse(mod, src, earlier, exports, problems):
    """Check one module against the packaging rules, given the modules before it and the names each binds.
    Returns (line ranges to drop, {line: alias lines}, its top-level bindings, the names it imports from siblings)."""
    try:
        tree = ast.parse(src, "wf/%s.py" % mod)
    except SyntaxError as ex:
        problems.add(mod, ex.lineno or 0, "does not parse: %s" % ex.msg)
        return [], {}, {}, set()
    top = {id(n): i for i, n in enumerate(tree.body)}
    drop, alias, aliased, rel = [], {}, {}, set()
    used_names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.level:
            if id(n) not in top:
                problems.add(mod, n, "relative import inside a block: siblings are imported only at module top level (rule 1)")
                continue
            if n.level != 1:
                problems.add(mod, n, "relative import with level %d: only `from .module import names` (rule 1)" % n.level)
                continue
            i = top[id(n)]
            prev_end = tree.body[i - 1].end_lineno if i else 0
            next_start = tree.body[i + 1].lineno if i + 1 < len(tree.body) else 10 ** 9
            if n.col_offset != 0 or prev_end >= n.lineno or next_start <= n.end_lineno:
                problems.add(mod, n, "a relative import must be the only statement on its lines")
                continue
            drop.append((n.lineno, n.end_lineno))
            lines = []
            if n.module is None:  # from . import a, b: importing for side effects, or using a.attr
                for a in n.names:
                    if a.name not in earlier:
                        problems.add(mod, n, "imports module %s, which is not before %s in the contract's import order"
                                     % (a.name, mod))
                    nm = a.asname or a.name
                    if nm in used_names:  # `a.attr` must still work: a is this one file
                        lines.append('%s = __import__("sys").modules[__name__]  # was: from . import %s' % (nm, a.name))
                        aliased[nm] = n.lineno
            else:
                if n.module not in earlier:
                    problems.add(mod, n, "imports from %s, which is not before %s in the contract's import order"
                                 % (n.module, mod))
                for a in n.names:
                    if a.name == "*":
                        problems.add(mod, n, "`from .%s import *` cannot be packaged: name what is imported" % n.module)
                    elif n.module in earlier and a.name not in exports.get(n.module, ()):
                        problems.add(mod, n, "imports %s from %s, which does not bind it at top level" % (a.name, n.module))
                    elif a.asname and a.asname != a.name:
                        lines.append("%s = %s  # was: from .%s import %s as %s" % (a.asname, a.name, n.module, a.name, a.asname))
                        aliased[a.asname] = n.lineno
                    else:
                        rel.add(a.name)
            if lines:
                alias[n.lineno] = lines
        elif isinstance(n, ast.Import) and any(a.name == "wf" or a.name.startswith("wf.") for a in n.names):
            problems.add(mod, n, "imports wf by absolute name; use `from .module import names` (rule 1)")
        elif isinstance(n, ast.ImportFrom) and not n.level and (n.module or "").split(".")[0] == "wf":
            problems.add(mod, n, "imports from wf by absolute name; use `from .module import names` (rule 1)")
    for n in walk_module_level(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in STD | {"wf"}:
                    problems.add(mod, n, "imports %s at module level: not standard library (rule 3); import it inside "
                                 "the function that needs it" % a.name)
        elif isinstance(n, ast.ImportFrom) and not n.level and (n.module or "").split(".")[0] not in STD | {"wf"}:
            problems.add(mod, n, "imports from %s at module level: not standard library (rule 3); import it inside "
                         "the function that needs it" % n.module)
        elif isinstance(n, ast.If) and is_main_guard(n) and mod != "__main__":
            problems.add(mod, n, "an `if __name__ == \"__main__\"` block would run in the middle of the single file")
    allowed = {id(x) for f in tree.body if isinstance(f, ast.FunctionDef) and (mod, f.name) in OWN_FILE_OK
               for x in ast.walk(f)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id in ("__file__", "__package__", "__spec__", "__path__") and id(n) not in allowed:
            problems.add(mod, n, "uses %s: a module never reads its own file or package (rule 4)" % n.id)
    binds = bindings(tree)
    binds.update({nm: ("def", ln) for nm, ln in aliased.items()})
    return drop, alias, binds, rel


def template_literal(text):
    """A triple-quoted Python literal that evaluates to text exactly (checked by the caller)."""
    out, run = [], 0
    for ch in text:
        if ch == '"':
            if run == 2:
                out.append('\\"')
                run = 0
                continue
            run += 1
            out.append(ch)
            continue
        run = 0
        o = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch in "\n\t" or (o >= 32 and o != 127):
            out.append(ch)
        else:
            out.append("\\x%02x" % o)
    s = "".join(out)
    k = len(s) - len(s.rstrip('"'))  # quotes at the very end would merge with the closing delimiter
    if k:
        s = s[:-k] + '\\"' * k
    return '"""' + s + '"""'


def build(pkg=PKG):
    """Returns (text of the single file, problems). Writes nothing."""
    problems = Problems()
    order = import_order(problems)
    files = sorted(f[:-3] for f in os.listdir(pkg) if f.endswith(".py"))
    for f in files:
        if f not in order and f not in TAIL:
            problems.append("wf/%s.py: not in the contract's import order (contracts/README.md, 'Import graph')" % f)
    for m in order:
        if m not in files:
            problems.append("contracts/README.md: module %s is in the import order but wf/%s.py does not exist" % (m, m))
    if problems:
        return None, problems
    mods = order + [t for t in TAIL if t in files]
    srcs = {m: read(os.path.join(pkg, m + ".py")) for m in mods}
    template = read(os.path.join(pkg, TEMPLATE_NAME))
    defined, exports, chunks, future = {}, {}, [], []
    for k, m in enumerate(mods):
        if "\r" in srcs[m]:
            problems.add(m, 1, "has carriage returns; use \\n line endings")
        drop, alias, binds, rel = analyse(m, srcs[m], mods[:k], exports, problems)
        exports[m] = set(binds) | rel
        for name, (how, line) in sorted(binds.items(), key=lambda kv: kv[1][1]):
            if name in ORDER_FREE:
                continue
            for other, how2, line2 in defined.get(name, []):
                if how == "def" or how2 == "def" or how != how2:
                    problems.add(m, line, "binds %s at top level, already bound at wf/%s.py:%d; give it a module-specific "
                                 "name (rule 2)%s" % (name, other, line2, "" if how == how2 == "def" else
                                                      " (%s here, %s there)" % (how, how2)))
            defined.setdefault(name, []).append((m, how, line))
        lines = srcs[m].split("\n")
        dropped = set()
        for a, b in drop:
            dropped |= set(range(a, b + 1))
        keep = []
        for i, line in enumerate(lines, 1):
            if i in alias:
                keep += alias[i]
            if i in dropped:
                continue
            if line.startswith("from __future__ import"):
                future.append(line)
                continue
            if m == "monitor" and re.match(r"_TEMPLATE_INLINE\s*=\s*None\b", line):
                keep.append("_TEMPLATE_INLINE = " + template_literal(template) + "  # wf/monitor.template.html")
                continue
            keep.append(line)
        chunks.append("# " + "=" * 64 + " wf/%s.py\n" % m + "\n".join(keep).strip("\n") + "\n")
    if problems:
        return None, problems
    version = ast.literal_eval(next(n.value for n in ast.parse(srcs["base"]).body if isinstance(n, ast.Assign)
                                    and any(getattr(t, "id", "") == "VERSION" for t in n.targets)))
    h = hashlib.sha256()
    for m in mods:
        h.update(("wf/%s.py\0" % m).encode() + srcs[m].encode() + b"\0")
    h.update(b"wf/monitor.template.html\0" + template.encode())
    head = ('#!/usr/bin/env python3\n'
            '"""wf %s: run an analysis as a recorded, reproducible workflow. One file, standard library only.\n\n'
            '    python wf.py exec analysis.py      run a `# %%%%` script; only new work is computed\n'
            '    python wf.py --help                every command\n\n'
            'Generated by tools/package.py from the wf/ package and wf/monitor.template.html (sources sha256 %s).\n'
            'Do not edit this file: change the modules and rebuild.\n"""\n' % (version, h.hexdigest()[:32]))
    text = head + "".join(f + "\n" for f in sorted(set(future), key=future.index)) + "\n" + "\n\n".join(chunks)
    # the single file must parse, carry the template exactly, and keep the WF-CORE block that notebooks embed
    try:
        out_tree = ast.parse(text, "wf.py")
    except SyntaxError as ex:
        return None, ["dist/wf.py:%s: the concatenation does not parse: %s" % (ex.lineno, ex.msg)]
    lit = [n.value for n in out_tree.body if isinstance(n, ast.Assign)
           and any(getattr(t, "id", "") == "_TEMPLATE_INLINE" for t in n.targets)]
    if not lit:
        problems.append("wf/monitor.py: no top-level line `_TEMPLATE_INLINE = None` for the template to fill")
    elif len(lit) != 1 or ast.literal_eval(lit[0]) != template:
        problems.append("dist/wf.py: _TEMPLATE_INLINE does not equal wf/monitor.template.html")
    try:
        if core_block(text) != core_block(srcs["core"]):
            problems.append("dist/wf.py: the block between the WF-CORE markers differs from wf/core.py's")
    except ValueError:
        problems.append("dist/wf.py: the WF-CORE markers are missing")
    return (None if problems else text), problems


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def manifest(text):
    """sha256 lines for the build sources and for dist/wf.py (whose text is given), sorted by path."""
    srcs = ["wf/" + f for f in os.listdir(PKG) if f.endswith(".py") or f == TEMPLATE_NAME]
    srcs += ["contracts/" + f for f in os.listdir(os.path.join(ROOT, "contracts")) if f.endswith((".md", ".json"))]
    srcs += ["wf-build-plan.md", "tools/package.py"]
    lines = []
    for p in sorted(p for p in srcs if os.path.exists(os.path.join(ROOT, p))):
        with open(os.path.join(ROOT, p), "rb") as f:
            lines.append("%s  %s" % (hashlib.sha256(f.read()).hexdigest(), p))
    lines.append("%s  dist/wf.py" % hashlib.sha256(text.encode("utf-8")).hexdigest())
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="build the single-file wf.py from wf/")
    ap.add_argument("--out", help="write only this file (default: dist/wf.py, and what follows from it)")
    ap.add_argument("--src", default=PKG, help="the package folder to build from (default: wf/); needs --out")
    a = ap.parse_args(argv)
    if a.src != PKG and not a.out:
        ap.error("--src needs --out: only the repository's wf/ may write dist/wf.py")
    text, problems = build(os.path.abspath(a.src))
    if problems:
        print("package: %d problem%s; nothing written" % (len(problems), "" if len(problems) == 1 else "s"))
        for p in problems:
            print("  " + p)
        return 1
    has_skill = os.path.exists(os.path.join(os.path.dirname(SKILL_COPY), "SKILL.md"))
    outs = [os.path.abspath(a.out)] if a.out else [DIST] + [SKILL_COPY] * has_skill
    for p in outs:
        write(p, text)
    show = lambda p: p if os.path.relpath(p).startswith("..") else os.path.relpath(p)
    print("package: wrote %s (%s lines, %s bytes)" % (", ".join(show(p) for p in outs),
                                                      format(text.count("\n"), ","), format(len(text.encode()), ",")))
    if not a.out:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import plan_appendix  # the plan carries the tree this file is built from, and states what the build gives
        changed = plan_appendix.update(text)
        write(MANIFEST, manifest(text))
        print("package: sha256 %s" % hashlib.sha256(text.encode("utf-8")).hexdigest())
        print("package: wf-build-plan.md %s" % ("is not in this folder" if changed is None else "rewritten: its "
              "generated parts were not what this tree gives" if changed else "unchanged: it carries this tree"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
````
<!-- wf:end -->

### `tools/plan_appendix.py`

<!-- wf:file tools/plan_appendix.py -->
````python
"""Write the generated parts of the build plan from the tree, so the plan always carries the tool it describes.

    python tools/plan_appendix.py            rewrite wf-build-plan.md
    python tools/plan_appendix.py --check    exit 1 when the plan is not what the tree gives

tools/package.py calls update() after it writes dist/wf.py. Generated:

- the appendices: A the tool's sources (the wf/ package, the packager, the demo), B the contracts, C the tests. Each
  file is in a block that split.py (plan section 0) writes back out, byte for byte; the two schemas are printed as
  compact JSON instead.
- the regions of the body between `<!-- wf:gen NAME -->` and `<!-- wf:gen-end NAME -->`: `build` in section 0 (the
  numbers of the build and of the tests) and `cli` in 4.11 (every command and option, read from the registry that
  cli.main builds argparse from).

Everything written is a function of the files the plan carries, so the plan rewritten in a tree that split.py wrote
is the same plan (tests/test_package.py, S70).
"""
import ast
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, "wf-build-plan.md")
SCHEMAS = ("ledger.schema.json", "island.schema.json")
LANG = {".py": "python", ".html": "html", ".json": "json", ".md": "markdown", ".js": "javascript"}
TEST_SUPPORT = ("tests/browser/driver.js", "tests/fixtures/large/make_large.py")  # beside tests/*.py
BUILT = ("dist/wf.py", "wf-build-plan.md")  # not carried, but in a tree split from the plan once it is built
COVERS = {  # what a test file covers beyond the scenarios its test names carry
    "test_contracts.py": "the schemas; replay at every ledger position equals derive (4.6)",
    "test_hardening.py": "one test per hardening rule: S44 to S59 (round 1), then round 2 and the architecture review",
    "test_layout.py": "the packaging rules (4.13), on every module",
    "test_package.py": "the single file is current and the plan carries the tree it is built from; the block format; "
                       "the ownership tables; `WF_CMD` as a path; the skill folder passes its checker",
    "test_scenarios.py": "Q1 to Q4",
}


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as f:
        return f.read()


# ---------------------------------------------------------------- what the plan carries, and the block format

def carried():
    """[(appendix, path)] for every file the plan carries, in the plan's order. The package is listed in build order
    (the import order of contracts/README.md, then __init__ and __main__), so the list is the same in the repository
    and in a tree split from the plan."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import package
    problems = []
    order = package.import_order(problems)
    if problems:
        raise SystemExit("plan_appendix: " + problems[0])
    out = [("A", "wf/%s.py" % m) for m in order + package.TAIL]
    out += [("A", "wf/" + package.TEMPLATE_NAME), ("A", "tools/package.py"), ("A", "tools/plan_appendix.py"),
            ("A", "demo/session.py"), ("B", "contracts/README.md")]
    out += [("B", "contracts/" + n) for n in SCHEMAS]
    tests = sorted(f for f in os.listdir(os.path.join(ROOT, "tests")) if f.endswith(".py"))
    out += [("C", "tests/" + f) for f in tests if not f.startswith("test_")]
    out += [("C", p) for p in TEST_SUPPORT]
    out += [("C", "tests/" + f) for f in tests if f.startswith("test_")]
    return out


def block(path, text):
    """One file as split.py reads it back: a marker naming the path, a fence, the text, the same fence, an end marker.
    The fence is longer than any run of backticks in the text, so no line of the file can close its own block."""
    if re.search(r"\s", path) or (text and not text.endswith("\n")):
        raise SystemExit("plan_appendix: the plan cannot carry %s: it needs a path without spaces and text that ends "
                         "with a newline" % path)
    fence = "`" * max([3] + [len(r) for r in re.findall("`+", text)]) + "`"
    return "<!-- wf:file %s -->\n%s%s\n%s%s\n<!-- wf:end -->\n" % (
        path, fence, LANG.get(os.path.splitext(path)[1], ""), text, fence)


def compact(o, ind=0, lead=0, width=110):
    """JSON with every object or list that fits in `width` characters (with its indent and key) on one line, the
    rest one item per line, one more space of indent per level."""
    one = json.dumps(o, ensure_ascii=False)
    if not isinstance(o, (dict, list)) or not o or ind + lead + len(one) <= width:
        return one
    pad = " " * (ind + 1)
    if isinstance(o, dict):
        items = []
        for k, v in o.items():
            key = json.dumps(k, ensure_ascii=False) + ": "
            items.append(pad + key + compact(v, ind + 1, len(key), width))
        return "{\n" + ",\n".join(items) + "\n" + " " * ind + "}"
    return "[\n" + ",\n".join(pad + compact(v, ind + 1, 0, width) for v in o) + "\n" + " " * ind + "]"


def carried_text(path):
    """The text the plan carries for a file: the file itself, or compact JSON for the two schemas."""
    text = _read(path)
    if path.startswith("contracts/") and path.endswith(".json"):
        return compact(json.loads(text)) + "\n"
    return text


# ---------------------------------------------------------------- the tests: what each file covers, and what skips

def _needs(node):
    """The paths of a `@needs("path", ...)` mark (tests/helpers.py) on a test or a test class."""
    out = []
    for d in node.decorator_list:
        if isinstance(d, ast.Call) and getattr(d.func, "id", getattr(d.func, "attr", "")) == "needs":
            out += [a.value for a in d.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    return out


def test_map(paths):
    """(file, scenario numbers, tests, tests that skip without the repository, the paths those need) for every
    tests/test_*.py. A test skips when it or its class is marked @needs with a path the plan neither carries nor
    builds."""
    have = lambda p: p in paths or p in BUILT or any(q.startswith(p.rstrip("/") + "/") for q in paths)
    rows = []
    for path in paths:
        fn = os.path.basename(path)
        if not (path.startswith("tests/test_") and fn.endswith(".py")):
            continue
        names, skip, gone = [], 0, set()
        for cls in ast.parse(_read(path)).body:
            if not isinstance(cls, ast.ClassDef):
                continue
            for f in cls.body:
                if isinstance(f, ast.FunctionDef) and f.name.startswith("test_"):
                    names.append(f.name)
                    miss = [p for p in _needs(cls) + _needs(f) if not have(p)]
                    skip += bool(miss)
                    gone |= set(miss)
        sc = sorted({int(n) for n in re.findall(r"test_S(\d+)", " ".join(names))})
        rows.append((fn, sc, len(names), skip, sorted(gone)))
    return rows


def _ranges(ns):
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        out.append("S%d" % ns[i] if i == j else "S%d%sS%d" % (ns[i], ", " if j == i + 1 else " to ", ns[j]))
        i = j + 1
    return ", ".join(out)


# ---------------------------------------------------------------- 4.11: the commands, from the registry

def commands():
    """[(name, help, args)] in --help order, from the registry of the package in this tree (base.COMMANDS, which
    cli.main turns into argparse): each arg is (names, keywords) as given to add_argument."""
    sys.path.insert(0, ROOT)
    try:
        import wf.cli  # noqa: F401  importing cli registers every command
        from wf.base import COMMANDS
    finally:
        sys.path.remove(ROOT)
    return [(n, c["help"], c["args"]) for n, c in sorted(COMMANDS.items(), key=lambda kv: kv[1]["order"])]


def _md(s):
    return str(s).replace("|", "\\|").replace("*", "\\*")


def _arg(names, kw):
    """(how it shows in the command line, how it shows in the option table or None for a positional, its meaning)."""
    if not names[0].startswith("-"):
        return names[0], None, ""
    longs = [n for n in names if n.startswith("--")]
    takes = kw.get("action") not in ("store_true", "store_false", "count")
    value = " " + (kw.get("metavar") or (kw.get("dest") or (longs or names)[0].lstrip("-").replace("-", "_")).upper())
    use = names[0] + (value if takes else "")
    notes = [kw["help"]] if kw.get("help") else []
    if kw.get("required"):
        notes.append("required")
    if kw.get("action") == "append":
        notes.append("may be repeated")
    if kw.get("default") not in (None, False, "") and "default" not in (kw.get("help") or ""):
        notes.append("default `%s`" % kw["default"])
    return (use if kw.get("required") else "[%s]" % use), ", ".join(names) + (value if takes else ""), "; ".join(notes)


def cli_tables():
    cmds, opts = [], []
    for name, help, args in commands():
        shown = [_arg(names, kw) for names, kw in args]
        cmds.append("| `wf %s` | %s |" % (" ".join([name] + [s[0] for s in shown]), _md(help)))
        opts += ["| `%s` | `%s` | %s |" % (name, s[1], _md(s[2])) for s in shown if s[1]]
    return ("| Command, with every argument | Does (the parser's help) |\n|---|---|\n%s\n\n"
            "| Command | Option | Meaning (the parser's help; empty where it has none) |\n|---|---|---|\n%s\n"
            % ("\n".join(cmds), "\n".join(opts)))


# ---------------------------------------------------------------- the plan

def fill(body, name, text):
    a, b = "<!-- wf:gen %s -->\n" % name, "<!-- wf:gen-end %s -->" % name
    if a not in body or b not in body.split(a, 1)[1]:
        raise SystemExit("plan_appendix: wf-build-plan.md has no region %sto %s" % (a.replace("\n", " "), b))
    i = body.index(a) + len(a)
    return body[:i] + text + body[body.index(b, i):]


def build_note(wf_text, rows):
    ver = re.search(r'^VERSION = "([^"]+)"', wf_text, re.M)
    total, skip = sum(r[2] for r in rows), sum(r[3] for r in rows)
    gone = sorted({p for r in rows for p in r[4]})
    return ("The build is wf %s: `dist/wf.py` has %s lines and %s bytes, and its sha256 is `%s`. The suite has %d "
            "tests. In a tree split from this file %d of them run and %d skip, because they read files the plan does "
            "not carry (%s); in the repository none skip for that reason.\n"
            % (ver[1] if ver else "?", format(wf_text.count("\n"), ","), format(len(wf_text.encode("utf-8")), ","),
               hashlib.sha256(wf_text.encode("utf-8")).hexdigest(), total, total - skip, skip,
               ", ".join("`%s`" % p for p in gone) or "none"))


def appendices(files, rows):
    def blocks(letter, pick=lambda p: True):
        return "".join("\n### `%s`\n\n%s" % (p, block(p, carried_text(p))) for a, p in files if a == letter and pick(p))

    tbl = "\n".join("| `tests/%s` | %s | %d | %s |" % (
        fn, "; ".join(x for x in (_ranges(sc), COVERS.get(fn)) if x) or "-", k,
        "%d: %s" % (skip, ", ".join("`%s`" % p for p in gone)) if skip else "0") for fn, sc, k, skip, gone in rows)
    a = ("## Appendix A: the tool\n\n"
         "Normative: this is the tool the plan describes, as built. It is carried as the tree it is built from: the "
         "`wf/` package, the packager and the demo here, the contracts in Appendix B and the tests in Appendix C. "
         "`split.py` (section 0) writes every block to the path its marker names, byte for byte as the repository has "
         "it. `dist/wf.py`, the single file, is not printed: `python tools/package.py` builds it from the package by "
         "the rules of 4.13, and section 0 states its sha256. The appendices are generated from the tree by "
         "`tools/plan_appendix.py`, and a test splits this file into an empty folder, builds there, and checks that "
         "the single file and this plan come out the same (S70). A new build starts here: split, build, run the "
         "tests, then change what the new requirements change (section 9).\n\n"
         "### The package\n\n"
         "The modules of `wf/` in build order (4.13), then the monitor's page template, which the packager inlines.\n"
         + blocks("A", lambda p: p.startswith("wf/")) +
         "\n### The packager\n\n"
         "`tools/package.py` builds `dist/wf.py` and then calls `tools/plan_appendix.py`, which rewrites the generated "
         "parts of this plan. It copies the single file into `skills/wf/` only where that folder has a `SKILL.md`.\n"
         + blocks("A", lambda p: p.startswith("tools/")) +
         "\n### The demo\n\n"
         "`python demo/session.py work` replays an 11-run analysis into the folder `work`: it writes "
         "`work/analysis.py`, its ledger and `work/monitor.html` (needs pandas and numpy). It deletes that folder "
         "first, so name one that holds nothing else. `WF_CMD` chooses the wf it drives, as for the tests (4.13): the "
         "package by default, `WF_CMD=dist` for the single file.\n"
         + blocks("A", lambda p: p.startswith("demo/")))
    b = ("\n## Appendix B: the contracts\n\n"
         "Normative, with section 4. `contracts/README.md` is the lead's record: the ownership table, the packaging "
         "rules, and every decision the build took where section 4 was silent. Its first paragraph says which of the "
         "two wins where they differ. A new build continues it. The two schemas are printed compactly (an object or "
         "list that fits in 110 characters is on one line); the JSON is the same as in the repository's `contracts/`. "
         "`ledger.schema.json` describes one line of `.wf/ledger.jsonl` (4.3). `island.schema.json` describes the "
         "island, the JSON every view reads (4.6). Fields marked (build) are optional, so POC ledgers stay valid.\n"
         + blocks("B"))
    c = ("\n## Appendix C: the tests\n\n"
         "The acceptance tests as the repository has them. Section 11 states every scenario; this table says where "
         "each is tested, and which tests skip in a tree split from this file because they read a file the plan does "
         "not carry. Such a test is marked `@needs(path)` (`tests/helpers.py`) and names the file when it skips.\n\n"
         "| Test file | Covers | Tests | Skip without the repository |\n|---|---|---|---|\n%s\n\n"
         "Carried with them: `tests/__init__.py` (empty; `python -m unittest discover -s tests -t .` needs `tests` to "
         "be a package), the helpers, the browser driver, and the generator of the large fixture. Not carried: the "
         "frozen fixtures (`tests/fixtures/poc/`, the POC's ledger with the island and notebooks derived from it, and "
         "`tests/fixtures/large/island.json.gz`; 2.8 MB together, part of it binary), the skill folder (section 5 has "
         "the draft of its text), the POC (Appendix A of plan v0.1), and the repository's `tools/freeze_fixtures.py` and "
         "`tools/check_skills.py`. Tests also skip, on any machine, where Node and Playwright with Chromium, DuckDB or "
         "`jsonschema` are missing.\n" % tbl
         + blocks("C"))
    return a + b + c


def render(plan_text, wf_text):
    files = carried()
    rows = test_map([p for _, p in files])
    if "\n## Appendix A" not in plan_text:
        raise SystemExit("plan_appendix: wf-build-plan.md has no '## Appendix A' heading to write the appendices from")
    i = plan_text.index("\n## Appendix A")
    body = fill(plan_text[:i + 1], "build", build_note(wf_text, rows))
    return fill(body, "cli", cli_tables()) + appendices(files, rows)


def update(wf_text=None):
    """Rewrite the plan's generated parts. True when the file changed, False when it already carried this tree, None
    when there is no plan here."""
    if not os.path.exists(PLAN):
        return None
    old = _read("wf-build-plan.md")
    new = render(old, _read("dist/wf.py") if wf_text is None else wf_text)
    if new != old:
        with open(PLAN, "w", encoding="utf-8", newline="") as f:
            f.write(new)
    return new != old


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--check"]:
        old = _read("wf-build-plan.md")
        if render(old, _read("dist/wf.py")) != old:
            print("plan_appendix: wf-build-plan.md does not carry the current tree: run python tools/package.py")
            return 1
        print("plan_appendix: the plan carries the current tree")
        return 0
    did = update()
    print("plan_appendix: %s" % ("no wf-build-plan.md here" if did is None else
                                 "rewrote the generated parts of wf-build-plan.md" if did else "the plan is current"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
````
<!-- wf:end -->

### The demo

`python demo/session.py work` replays an 11-run analysis into the folder `work`: it writes `work/analysis.py`, its ledger and `work/monitor.html` (needs pandas and numpy). It deletes that folder first, so name one that holds nothing else. `WF_CMD` chooses the wf it drives, as for the tests (4.13): the package by default, `WF_CMD=dist` for the single file.

### `demo/session.py`

<!-- wf:file demo/session.py -->
````python
#!/usr/bin/env python3
"""Replays what an agent would do over eleven runs of one analysis script.

Each stage rewrites analysis.py the way an agent would (append a cell, or edit one),
then calls `wf exec`. Nothing here talks to a model; the point is to produce a real
ledger with a failed check, a fix, a revised decision, a review and a confirmatory result.
"""
import os, shlex, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# Where to build the demo: the first argument, or demo/work. That folder is deleted first, with everything in it.
WORK = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, "work")


def wf_command():
    """The wf command line to drive: WF_CMD=pkg (default, python -m wf), poc, dist, or a path to a wf.py."""
    sel = os.environ.get("WF_CMD", "pkg")
    if sel == "pkg":
        return [sys.executable, "-m", "wf"]
    if sel == "poc":
        return [sys.executable, os.path.join(ROOT, "poc", "wf.py")]
    if sel == "dist":
        return [sys.executable, os.path.join(ROOT, "dist", "wf.py")]
    if os.path.exists(sel):  # a path, taken whole: it may hold spaces
        return [sys.executable, sel]
    return [sys.executable] + shlex.split(sel)  # a command line, such as `-I /path/to/wf.py`


def wf_env():
    env = dict(os.environ)
    if os.environ.get("WF_CMD", "pkg") == "pkg":
        env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    return env

C = {}

C["setup"] = r'''# %% setup
import math
from statistics import NormalDist
import numpy as np
import pandas as pd

WF_TITLE = "Did the vendor program cut team spend?"
WF_NOTE = "Synthetic demo data: 240 teams, 24 months, true effect -6%, with a planted bad join and a planted confounder."
BUS = ["Engineering", "Operations", "Risk", "Finance"]


def load_teams():
    """Team master: business unit and headcount, one row per team."""
    r = np.random.default_rng(11)
    n = 240
    hc = np.clip(np.round(np.exp(r.normal(3.2, 0.6, n))), 5, 220).astype(int)
    return pd.DataFrame({"team_id": np.arange(1, n + 1), "bu": r.choice(BUS, n, p=[0.4, 0.3, 0.15, 0.15]), "headcount": hc})


def load_program(teams):
    """Enrollment in the vendor consolidation program. Larger teams were enrolled more often."""
    r = np.random.default_rng(12)
    z = (np.log(teams.headcount) - 3.2) / 0.6
    p = 1 / (1 + np.exp(-(1.4 * z - 0.2)))
    return pd.DataFrame({"team_id": teams.team_id, "enrolled": (r.random(len(teams)) < p).astype(int), "start_month": 13})


def load_spend(teams, program):
    """Monthly vendor spend per team for months 1 to 24. The program starts in month 13."""
    r = np.random.default_rng(13)
    t = teams.merge(program, on="team_id")
    bu_fx = {"Engineering": 0.25, "Operations": 0.0, "Risk": -0.1, "Finance": -0.2}
    team_re = r.normal(0, 0.25, len(t))
    z = (np.log(t.headcount) - 3.2) / 0.6
    rows = []
    for m in range(1, 25):
        post = m >= 13
        mu = (8.0 + 0.9 * np.log(t.headcount) + t.bu.map(bu_fx).astype(float) + team_re
              + 0.05 * math.sin(2 * math.pi * m / 12) + 0.004 * m + (0.03 * z if post else 0.0)
              + np.where((t.enrolled == 1) & post, math.log(1 - 0.06), 0.0))
        rows.append(pd.DataFrame({"team_id": t.team_id, "month": m, "vendor_id": r.integers(1, 41, len(t)),
                                  "spend": np.round(np.exp(mu + r.normal(0, 0.18, len(t))), 2)}))
    out = pd.concat(rows, ignore_index=True)
    for team, month in [(17, 15), (88, 19), (201, 22)]:  # three large one-off purchases
        out.loc[(out.team_id == team) & (out.month == month), "spend"] *= 6
    return out


def load_vendor_map():
    """Vendor-to-category lookup as delivered. Three vendors are listed twice."""
    r = np.random.default_rng(14)
    vm = pd.DataFrame({"vendor_id": np.arange(1, 41), "category": r.choice(["software", "hardware", "services", "travel"], 40)})
    return pd.concat([vm, vm[vm.vendor_id.isin([7, 19, 33])].assign(category="services")], ignore_index=True)
'''

C["load"] = r'''# %% load
teams = step(load_teams)
program = step(load_program, teams)
spend = step(load_spend, teams, program)
vendor_map = step(load_vendor_map)
'''

C["look1"] = r'''# %% first look
print(spend.value.groupby("month").spend.mean().round(0).iloc[[0, 11, 12, 23]].to_string())
spend.value.head(3)
'''

C["join_bad"] = r'''# %% join vendor categories
def join_vendor(spend, vendor_map):
    """Attach the vendor category to every spend row."""
    return spend.merge(vendor_map, on="vendor_id", how="left")


joined = step(join_vendor, spend, vendor_map)
check_rows("join_keeps_rows", joined, spend, blocking=True)
'''

C["look2"] = r'''# %% why did the join fan out
vendor_map.value.vendor_id.value_counts().head(4)
'''

C["join_ok"] = r'''# %% join vendor categories
def dedupe_vendor_map(vendor_map):
    """Keep one category per vendor."""
    return vendor_map.drop_duplicates("vendor_id", keep="first").reset_index(drop=True)


def join_vendor(spend, vendor_map):
    """Attach the vendor category to every spend row."""
    return spend.merge(vendor_map, on="vendor_id", how="left")


vmap = step(dedupe_vendor_map, vendor_map)
joined = step(join_vendor, spend, vmap)
check_rows("join_keeps_rows", joined, spend, blocking=True)
'''

C["panel"] = r'''# %% team panel
def build_panel(joined, teams, program):
    """One row per team: mean log spend before and after month 13, headcount, enrollment."""
    j = joined.assign(lsp=np.log(joined.spend), soft=(joined.category == "software").astype(float))

    def avg(lo, hi, col="lsp"):
        return j[(j.month >= lo) & (j.month <= hi)].groupby("team_id")[col].mean()

    p = pd.DataFrame({"pre": avg(1, 12), "post": avg(13, 24), "pre_h1": avg(1, 6), "pre_h2": avg(7, 12),
                      "soft_share": avg(1, 12, "soft")}).reset_index()
    p = p.merge(teams, on="team_id").merge(program[["team_id", "enrolled"]], on="team_id")
    p["log_hc"] = np.log(p.headcount)
    return p


panel = step(build_panel, joined, teams, program)
check("panel_complete", panel, lambda d: (d["nulls"] == 0 and d["rows"] == 240, "%d rows, %d nulls" % (d["rows"], d["nulls"])), blocking=True)
'''

C["split"] = r'''# %% split
def split(panel, part):
    """Deterministic 70/30 split by team. The holdout may be used once."""
    ids = np.random.default_rng(5).permutation(panel.team_id.values)
    cut = int(0.7 * len(ids))
    keep = ids[:cut] if part == "explore" else ids[cut:]
    return panel[panel.team_id.isin(keep)].reset_index(drop=True)


explore = step(split, panel, part="explore", name="explore")
holdout = step(split, panel, part="holdout", name="holdout", protect=True, budget=1)
'''


def choices(q, why):
    return r'''# %% choices made before estimating
plan = decide("analysis_plan", {"effect": "enrollment on post-period log spend per team", "outcome": "post", "baseline": "pre", "alpha": 0.05},
              why="Fixed before any estimate is computed.")
outliers = decide("outliers", {"method": "winsorize", "q": ''' + str(q) + r'''}, why="''' + why + r'''")
'''


C["explore"] = r'''# %% explore specifications
COVARS = {"naive": [], "adj_headcount": ["log_hc"], "ancova": ["baseline", "log_hc", "soft_share", "bu"]}


def ols(y, X):
    XtX = X.T @ X
    beta = np.linalg.solve(XtX, X.T @ y)
    res = y - X @ beta
    cov = (res @ res / (len(y) - X.shape[1])) * np.linalg.inv(XtX)
    return beta, np.sqrt(np.diag(cov))


def estimate(panel, spec, plan, outliers):
    """Effect of enrollment on the outcome under one specification: log-point effect, interval and p-value."""
    y = panel[plan["outcome"]]
    y = y.clip(y.quantile(1 - outliers["q"]), y.quantile(outliers["q"])).to_numpy(float)
    cols = [np.ones(len(panel)), panel.enrolled.to_numpy(float)]
    for c in COVARS[spec]:
        if c == "baseline":
            cols.append(panel[plan["baseline"]].to_numpy(float))
        elif c == "bu":
            cols += [(panel.bu == b).to_numpy(float) for b in sorted(panel.bu.unique())[1:]]
        else:
            cols.append(panel[c].to_numpy(float))
    beta, se = ols(y, np.column_stack(cols))
    b, s = float(beta[1]), float(se[1])
    zc = NormalDist().inv_cdf(1 - plan["alpha"] / 2)
    return {"spec": spec, "n": int(len(panel)), "n_enrolled": int(panel.enrolled.sum()), "effect": b, "se": s,
            "effect_pct": math.exp(b) - 1, "ci_lo_pct": math.exp(b - zc * s) - 1, "ci_hi_pct": math.exp(b + zc * s) - 1,
            "p": math.erfc(abs(b / s) / math.sqrt(2)), "alpha": plan["alpha"]}


def balance(panel):
    """Standardized mean differences between enrolled and other teams, before any adjustment."""
    a, b = panel[panel.enrolled == 1], panel[panel.enrolled == 0]

    def smd(c):
        return float((a[c].mean() - b[c].mean()) / math.sqrt((a[c].var() + b[c].var()) / 2))

    out = {"smd_log_hc": smd("log_hc"), "smd_pre": smd("pre"), "n_enrolled": int(len(a)), "n_other": int(len(b))}
    out["max_smd"] = max(abs(out["smd_log_hc"]), abs(out["smd_pre"]))
    return out


bal = step(balance, explore)
check("groups_comparable", bal, lambda d: (d["max_smd"] < 0.1, "max SMD %.2f" % d["max_smd"]),
      note="Advisory. Raw groups differ, so an unadjusted comparison is not credible.")
est = {s: step(estimate, explore, spec=s, plan=plan, outliers=outliers, name="est_" + s, group="spec") for s in COVARS}
'''

C["look3"] = r'''# %% compare specifications
print(pd.DataFrame({k: h.value for k, h in est.items()}).T[["effect_pct", "ci_lo_pct", "ci_hi_pct", "p"]].astype(float).round(4).to_string())
'''

C["spec"] = r'''# %% choose the specification, then a placebo
spec = decide("spec", "ancova", evidence=[est["ancova"], bal],
              why="Raw groups differ in size and baseline spend. ANCOVA adjusts for both and has the tightest interval.")


def placebo_test(panel, spec, plan, outliers):
    """The same model on a period with no program: second half of the pre-period against the first half."""
    return estimate(panel, spec, dict(plan, outcome="pre_h2", baseline="pre_h1"), outliers)


placebo = step(placebo_test, explore, spec=spec, plan=plan, outliers=outliers)
check("placebo_is_null", placebo, lambda d: (abs(d["effect"]) < 2 * d["se"], "effect %.3f, se %.3f" % (d["effect"], d["se"])))
'''

C["confirm"] = r'''# %% confirm on the holdout
confirm = step(estimate, holdout, spec=spec, plan=plan, outliers=outliers, name="confirm")
check_budget("holdout_used_once", holdout, blocking=True)
check_lineage("explore_never_saw_holdout", est["ancova"], must_not=[holdout])
check_lineage("dedupe_ran_upstream", confirm, must=["dedupe_vendor_map"], blocking=True)
check_confirmatory("effect_is_confirmatory", confirm, blocking=True)
check_reviewed("spec_was_reviewed", spec, blocking=True)
check("significant_at_alpha", confirm, lambda d: (d["p"] < d["alpha"], "p = %.2g against alpha %.2f" % (d["p"], d["alpha"])))
'''

C["claims"] = r'''# %% claims
tried = trials("spec")
claim("effect", "On the untouched holdout the estimated effect of enrollment on post-period spend per team is {r.effect_pct:+.1%} (95% CI {r.ci_lo_pct:+.1%} to {r.ci_hi_pct:+.1%}, p = {r.p:.2g}, {r.n} teams). The sign matches exploration, but it does not clear the pre-set alpha of {r.alpha:.2f}. The specification was chosen from {k.k} tried on the exploration set.",
      primary=confirm, r=confirm, k=tried)
claim("explore_estimate", "On the exploration set the chosen specification gives {e.effect_pct:+.1%} (95% CI {e.ci_lo_pct:+.1%} to {e.ci_hi_pct:+.1%}, {e.n} teams).",
      e=est["ancova"])
claim("naive_gap", "An unadjusted comparison would have shown {n.effect_pct:+.1%}, because enrolled teams are larger (standardized difference in log headcount {b.smd_log_hc:.2f}).",
      n=est["naive"], b=bal)
claim("placebo", "The same model finds {p.effect_pct:+.1%} on a period with no program (se {p.se:.3f} log points).", p=placebo)
claim("dedupe_lookup_first", "The vendor lookup has {raw.rows} rows for {clean.rows} vendors. Dedupe it before any join, or spend is double counted.",
      kind="lesson", raw=vendor_map, clean=vmap)
'''

Q1 = choices(0.99, "Default: clip the top and bottom 1% of team outcomes.")
Q2 = choices(0.975, "Three teams made large one-off purchases after month 13. Clip harder so they do not drive the variance.")

STAGES = [
    ("load the tables and look", ["setup", "load", "look1"], []),
    ("join vendor categories", ["setup", "load", "look1", "join_bad"], []),
    ("look at why the check failed", ["setup", "load", "look1", "join_bad", "look2"], []),
    ("fix the join", ["setup", "load", "look1", "join_ok", "look2"], []),
    ("build the panel and split", ["setup", "load", "look1", "join_ok", "look2", "panel", "split"], []),
    ("fix choices, explore three specifications", ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q1, "explore", "look3"], []),
    ("revise the outlier rule", ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q2, "explore", "look3"], []),
    ("choose a specification, run a placebo", ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q2, "explore", "look3", "spec"],
     [["review", "spec", "--ok", "--by", "owner", "--note", "ANCOVA is fine. Report the interval, not only p."]]),
    ("open the holdout once",
     ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q2, "explore", "look3", "spec", "confirm"], []),
    ("state the claims",
     ["setup", "load", "look1", "join_ok", "look2", "panel", "split", Q2, "explore", "look3", "spec", "confirm", "claims"], []),
]


def run(args):
    print("\n$ wf " + " ".join(a if " " not in a else '"%s"' % a for a in args))
    r = subprocess.run(wf_command() + args, cwd=WORK, text=True, capture_output=True, env=wf_env())
    print((r.stdout + r.stderr).rstrip())
    return r.returncode


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    script = os.path.join(WORK, "analysis.py")
    for i, (what, cells, after) in enumerate(STAGES, 1):
        print("\n" + "=" * 78 + "\nstage %d: %s" % (i, what))
        with open(script, "w") as f:
            f.write("\n\n".join(C.get(c, c).rstrip("\n") for c in cells) + "\n")
        shutil.copy(script, os.path.join(WORK, "analysis.stage%d.py" % i))
        run(["exec", "analysis.py"])
        for a in after:
            run([a[0], "analysis.py"] + a[1:])
    print("\n" + "=" * 78 + "\nstage 11: cold verification")
    run(["exec", "analysis.py", "--cold"])
    run(["status", "analysis.py"])
    run(["submit", "analysis.py"])


if __name__ == "__main__":
    main()
````
<!-- wf:end -->

## Appendix B: the contracts

Normative, with section 4. `contracts/README.md` is the lead's record: the ownership table, the packaging rules, and every decision the build took where section 4 was silent. Its first paragraph says which of the two wins where they differ. A new build continues it. The two schemas are printed compactly (an object or list that fits in 110 characters is on one line); the JSON is the same as in the repository's `contracts/`. `ledger.schema.json` describes one line of `.wf/ledger.jsonl` (4.3). `island.schema.json` describes the island, the JSON every view reads (4.6). Fields marked (build) are optional, so POC ledgers stay valid.

### `contracts/README.md`

<!-- wf:file contracts/README.md -->
````markdown
# wf build contracts

Owner: the lead. Implementers read this, plan sections 2, 4 and 8, and the two schemas. Where this file and plan section 4 disagree, this file wins, because it records the lead's decisions for the build; where it is silent, section 4 is normative. An implementer that needs a change here stops and reports. Nothing here may break an invariant of plan section 2.

| File | What |
|---|---|
| `ledger.schema.json` | One line of `.wf/ledger.jsonl` (plan 4.3 plus the build additions below) |
| `island.schema.json` | The data island of `monitor.html` (plan 4.9 plus the build additions below) |
| `README.md` | This file: everything the schemas cannot say |

Check them with `python -m unittest tests.test_contracts` (stdlib checker in `tests/schemacheck.py`; `jsonschema` cross-checks when installed).

## 1. Layout and ownership

One owner per file (plan section 10, rule 2). The package is `wf/`; `python -m wf` runs it from the repo root. Phase 5 concatenates it into one file, `dist/wf.py`.

| Owner | Files |
|---|---|
| Lead | `wf/base.py` (version, verbs, `WfError`, command registry, `_parse_sets`), `wf/island.py` (`load_state`), `wf/cli.py`, `wf/__init__.py`, `wf/__main__.py`, `contracts/**`, `demo/**`, `tests/__init__.py`, `tests/helpers.py`, `tests/schemacheck.py`, `tests/run_ipynb.py`, `tests/test_contracts.py`, `tests/test_scenarios.py`, `tests/test_layout.py`, `tests/test_hardening.py`, `tests/fixtures/**`, `tools/freeze_fixtures.py`, `tools/split.py`, `tools/plan_appendix.py` |
| A kernel | `wf/core.py`, `wf/ledger.py`, `wf/kernel.py`, `wf/cells.py`, `wf/derive.py`, `tests/test_kernel_*.py` |
| B monitor | `wf/monitor.py`, `wf/monitor.template.html`, `tests/browser/**`, `tests/test_monitor_*.py` |
| C export | `wf/export.py`, `wf/shim.py`, `tests/test_export_*.py` |
| D query | `wf/query.py`, `tests/test_query_*.py` |
| E packaging | `skills/wf/**`, `.specs/wf/**`, `tools/package.py`, `tools/check_skills.py`, `dist/wf.py`, `tests/test_package.py` |

Every file the plan carries has exactly one owner here and in plan section 10 (`tests/test_package.py` checks both tables). `tests/test_hardening.py` holds every package's hardening tests, so the lead owns it.

Import graph (acyclic; a module imports only from modules before it): `base`, `core`, `ledger`, `cells`, `derive`, `shim`, `island`, `query`, `export`, `monitor`, `kernel`, `cli`.

`island.load_state(script)` opens the ledger beside the script and returns the derived state plus `meta`, `plan` and `export.shim`. `monitor.build_island(script)` adds `ask`; `monitor.render(island)` returns the page; `monitor.view(script)` writes it. Status, submit, queries and export read `load_state`.

## 2. Packaging rules (enforced by `tests/test_layout.py`)

1. Siblings are imported only at module top level, as `from .module import a, b` or `from . import module`. Never `import wf...`, never a relative import inside a function.
2. No two modules define the same top-level name. Give private helpers a module-specific name when in doubt.
3. Module-level imports are standard library only (I9). Optional libraries (pandas, numpy, pyarrow, duckdb) are imported inside functions, guarded.
4. A module never reads its own file except through `shim._core_src()` (which reads the file defining `chash`, so it works in both forms) and `monitor._template()` (which returns `_TEMPLATE_INLINE` when the packager set it).
5. The WF-CORE block in `core.py` stays self-contained (its own imports, no names from other modules): it is pasted into notebooks.

What `tools/package.py` writes from modules that keep these rules (the header and its sources hash, the place of `__init__` and `__main__`, the template literal, its checks) is stated in plan 4.13.

## 3. Commands

A module adds a command with `@command(name, help, arg(...), ...)` from `base.py`. The function takes the parsed arguments and returns an exit code. `cli.main` builds argparse from the registry, so each owner edits only its own module. Exit codes: 0 ok; 1 a cell failed, or the command could not do what was asked; 2 `--strict`, `--cold` or `submit` failed; 3 another run holds the lock (section 9). Plan 4.11 states them command by command, as the tool behaves (section 18).

Commands by owner: A `exec plan status log submit review apply gc`; B `view`; C `export`; D `why trace show diff lessons find graph`.

Kernel command rules (A2):

- `wf status script [--at K]`: with `--at K`, the status as derived from the events with seq <= K, the same state the page's replay shows at K (I11). Problems derive found in the ledger (section 15) follow as `ledger: ...` lines, five at most.
- `wf log script [--from K] [--to K] [--kind KIND] [--limit N]`: one line per event (`seq  run R  type  message`, the page's ledger view). `KIND` is one of the event types of plan 4.3. The code keeps them in one list, `ledger.EVENT_TYPES`: the keys of the type table `_EV_TYPES`, in 4.3's order, `peek` included. `log` checks `--kind` against it and prints it in its help. Any other value prints `--kind is one of <the types>, not '<value>'` and exits 1, in `find`'s wording for its own filters (S69); a type that no event has still prints `no event matches` and exits 0. At most `N` lines (default 30): when more events match, the first line gives the count and how to narrow, and the last `N - 1` follow.
- `wf submit` and `wf exec --strict` also refuse (exit 2, one `refused: ...` line each) what section 15 lists: a seq that does not strictly increase, and a gate check whose recorded outcome differs from the recomputed one.
- A ledger with a line that does not parse before its last line: every command prints one line (`wf: ledger line N does not parse; the ledger is damaged: ...`) and exits 1, with no traceback.

Tests choose the wf under test with `WF_CMD`: `pkg` (default, `python -m wf`), `poc`, `dist`, or a path to a `wf.py`. A value that is a path that exists is taken whole, so it may hold spaces; any other value is split as a shell would split it (`-I /path/to/wf.py`). Tests drive the CLI through `tests/helpers.py` and import `wf` only for pure functions (`derive`, `render`).

## 4. Hashes

The build writes 32 lowercase hex characters for every key and hash: node keys, content hashes (`out`, `expected`), check and claim `ident`, look-cell `lkey`, cell `sha`, `script_sha`. Readers accept 10 or more (the POC wrote 10, 12 and 16), so the frozen POC ledger stays readable: `derive` must accept every ledger valid under `ledger.schema.json`.

## 5. Membership, dead ends and replay (gaps 1 and 6)

Normative. `derive._Membership` is the reference implementation.

- Every step, decision, count, ref, check and claim fills a **slot**: `(step, name, occ)` (a `verify` event fills the slot of its step), `(decision, name)`, `(count, group)`, `(ref, name, occ)`, `(check, name)`, `(claim, name)`.
- The latest thing recorded in a slot is in it. A run that ends `ok` empties every slot it did not touch: that part of the script is gone. A run that ends in `error`, or has not ended (live, or killed), empties nothing, so the parts it did not reach keep their last value.
- A node is **current** when it is in at least one slot. A node that leaves its last slot gets `superseded_by` = the key that took the slot, or `null` when the slot was emptied. A decision, check or claim is `live` when its slot is filled.
- `alive`: for each node and each claim, the closed ledger intervals `[from_seq, to_seq]` (`to_seq` null: still current) where it is current. By construction, for every position k, `k ∈ alive(N)` in `derive(all events)` equals `current(N)` in `derive(events with seq ≤ k)`. `tests/test_contracts.py` checks this at every position of the POC ledger.
- A node's `first_seq` and `first_run` are those of the first event with its key, whatever its status: a step that failed and was later recomputed ok under the same key keeps the position of the failure (it is where the node first appears, plan 4.6). Its other fields come from the ok event, except (V) `digest` and `out`, which come from the latest ok event of its key, in the kernel's index and in `derive` alike, so `.d`, checks and claims read the value the cache holds and downstream steps receive. A recorded key whose cache file is gone (after `wf gc`) is recomputed in a run that is not `--cold`, and the result is compared with the recorded one (`verdict`, section 16): when it is not identical or equal within tolerance, the run writes a `verify` event (`ok` false, its `verdict`) after the step event and the report warns `<name> was recomputed (its cache file was gone) and the result differs from the recorded one, so the step is not deterministic: seed it` (or `..., as its input <x> does` when an input of the step differed the same way in this run).
- `run_end.left` (build, written by the kernel): every node that stopped being current during that run, mapped to what took its slot or `null`. It must agree with the rule above; `derive` does not need it.
- Look cells. A look cell is skipped from cache only when its `lkey` was seen before, it has no warnings, the run is not `--cold`, its last execution recorded nothing (no verb event carries its cell in that run), and (V) it loads no code of the script or of a local module: a look cell that records through a helper (`gate(raw)`) or an alias (`[check][0](...)`) runs every time, so its checks stay live and blocking; so does (V) a look cell that loads a function, class or module of the script or of a local module, or an instance of a class defined there, directly or inside a list, tuple, dict or set (three levels deep, the first 1,000 items of each, 10,000 values in all), because that code can start recording a check without the cell's key changing (a stub method filled in later, a helper looping over a data global, a function mapped over a list of tuples of handles). Other look cells (reading results, data and installed libraries) keep the rule above. Because every cell that recorded anything runs on every run, no slot needs keeping for a skipped cell (the review removed that rule: a skipped cell never recorded anything). Its `lkey` is H(`look`, cell sha, sorted keys of the results it reads) and, when the cell reads a function or class of the script or of a local module, also the sorted fingerprints of those (section 8), so editing a helper the cell calls reruns the cell.
- Verbs inside a step (A3). A verb (`step decide trials ref check check_* claim`) called while a step function computes raises `WfError` naming the verb and the step (`check('x') was called while step 'y' was computing; ...`); the step fails. A reused step does not run its body, so such a call could never be recorded again.

**Replay state at position k.** The page's replay must show exactly this, computed from the island:

| For | Shown at k | State at k |
|---|---|---|
| node N | `N.first_seq ≤ k` | current iff `k ∈ N.alive`, otherwise dead |
| claim C | `C.first_seq ≤ k` | live iff `k ∈ C.alive` |
| check badges on N | | for each check c: the last `h` in `c.history` with `h.seq ≤ k` and `h.on[0] = N.key` gives `(c.name, h.ok)` |

S28 compares the page's answer, from a test hook `window.wfReplayState(k)` returning `{nodes: {key: {current}}, claims: {name: {live}}, badges: {key: [[name, ok], ...]}}` for shown things only, with the same structure computed in Python from `derive(events with seq ≤ k)`. Position 0 is the declared plan: nothing recorded is shown.

## 6. Ledger additions (optional in the schema, so POC ledgers stay valid; the build writes them)

| Event | Field | Meaning |
|---|---|---|
| `run_start` | `env` | `{"python", "platform", "wf"}` versions (gaps 3, 5) |
| `run_end` | `packages` | `{name: version}` of the packages the script had imported when the run ended (gaps 3, 5) |
| `run_end` | `left` | Section 5 |
| `cell` | `warnings` | What name analysis cannot see in this cell: `import *`, `globals()`, `exec`, attribute or item assignment to a name bound in another cell (gap 9). A look cell with warnings is never skipped from cache (A2): it may bind names that later cells read. (A3) An assignment, augmented assignment or `del` of an attribute or item of `builtins` (or `__builtins__`, or an alias from `import builtins as b`), and `setattr`/`delattr` on it, warns `changes builtins (<name>), which every cell reads without name analysis seeing it`; such a cell is included in every notebook slice that reaches past it (section 10). |
| `cell` | `binds` | (A3) A walrus target inside a comprehension (`[H := x for x in xs]`) is a binding of the cell, as Python makes it one of the enclosing scope, so a later cell that reads `H` depends on it. |
| `cell` | `error` | (A3) `<Exception>: <message>` for any exception, `KeyboardInterrupt` and `SystemExit` included (the run ends in error, the command exits 1); a `SyntaxError` inside a cell adds ` (cell <i> line <n>)`. The cell's `stdout` ends with `error: ...` and one `  at cell <i> line <n>: <line>` per frame in a cell or local module (at most 8); the report prints the error and the innermost of those lines, never a Python traceback. |
| `step` | `var` | The script variable the call is assigned to, read from the call site (gap 10). Also on the cached form. |
| `step` | `ser` | Serializer of the cache file: `pickle`, `parquet`, or `custom:<module>.<qualname>` (gap 2) |
| `step` | `warnings` | Undeclared inputs: a literal file path opened inside the step; a local module the fingerprint could not read, or one outside the script's folder (gap 3, section 8); a recorded result the function reads through a global, closure or default (A2: pass it as an argument); a value it reads that cannot be hashed. Python warnings raised inside the step, as `python warning: <Category>: <message>` (A2, at most 20, distinct); the report prints them as one line per step, `<n> warnings, first: ...`, instead of raw stderr. |
| `step` | `inputs[].arg` | Besides parameter names (A2): `global:<name>`, `closure:<fn>.<var>`, `default:<fn>.<param>` for a result the function reaches without being passed it, and `<param>[i]` / `<param>[k]` for a handle inside a list or dict argument. All count as consumers (budgets, lineage). |
| `step` | `error` | `<Exception>: <message>`, then ` (at cell <i> line <n>: <line>)` or ` (at <file> line <n>: <line>)`: the innermost frame in a cell or a local module file (A2) |
| `check` | `on` | A check whose `on` holds no recorded result is recorded on the key `000...0` (32 zeros, `ledger.NO_RESULT`), which no node has (A2) |
| `check` | `args` | (A2) `{"helper": ...}` for `check_budget`, `check_reviewed`, `check_confirmatory`; for `check_lineage` also `must_not` (keys), `must` (keys) and `must_fn` (function names). What submit recomputes (section 15). |
| `claim` | `warnings` | (A2) Numbers the template writes by hand outside its placeholders: (A3) `(\d+(\.\d+)?\|\.\d+)%?` not preceded by a letter, digit, `_` or `.`, so `.049` counts. Only the conventional levels `80 90 95 99 99.9` followed by `%`, an optional space or `-`, and `CI CrI confidence credible prediction interval` (any case) are a convention and not counted: `25% CI` counts. (A3) Also: cited steps whose order tags differ (`it cites results with different order tags (confirmatory: a; exploratory: b); the claim takes the tag of its primary result`). Recorded, printed once when the claim is stated, never refused. (Y3) A cited decision is not a warning: citing it is how a claim states a choice, and `wf why` labels its number `<value>  <- decision <name> (chosen, run N)`. |
| `ref` (new) | | A by-reference input was first seen or its fingerprint changed; cached form when unchanged (S18) |
| `repair` (new) | `dropped_bytes`, `dropped` | A torn last line was cut off when the ledger was opened (gap 8, S22) |

The ledger is never rewritten, with one exception: a torn last line (bytes after the last newline, or a last line that does not parse) is cut off when the ledger is opened under the lock, and a `repair` event records what was cut.

## 7. API additions (plan 4.1, "to add in the build")

All are in `base.VERBS`, so they are injected into the script, `from wf import *` exports them, and a cell that calls one is a `record` cell (never skipped as a look cell; if it registers, always included in a notebook slice).

- `register_digester(type, fn)`: `fn(obj)` returns a small plain-JSON dict with a `"type"` field. `digest()` consults registrations first (latest wins, `isinstance`). Lives in the WF-CORE block, so notebooks digest the same way (S19).
- `register_serializer(type, dump, load)`: `dump(obj) -> bytes`, `load(bytes) -> obj`. The cache file for such a result is `.wf/cache/<key>.bin` with `ser = "custom:<module>.<qualname>"`, and its content hash is sha256 over a type tag plus the dump bytes, stable across processes (S20). Lives in WF-CORE.
- `ref(location, fingerprint=None, name=None)`: a by-reference handle for a data file or for data too large to copy. `fingerprint` is a string or a callable `fingerprint(location) -> str`, evaluated every run; when it is omitted the location must be a readable file and the fingerprint is `core.file_fingerprint` (in WF-CORE, so notebooks agree): `sha256:` and 32 hex of the bytes up to 64 MB, `size:<n>:mtime:<ns>` beyond. Node key = H(`ref`, name, location, fingerprint), so a step that takes it gets a new key exactly when the fingerprint changes (S18). `.value` is the location string; the step opens the data itself. The kernel stays agnostic (I8): a DuckDB fingerprint is the caller's function, shown in the skill's reference.
- Tables: when `pyarrow` is importable, a DataFrame is cached as parquet, but only if reading it back gives the same content hash; otherwise pickle. Pickle remains the fallback for anything (decision 3).
- Default seed (gap 16): derived from the step name, its input keys and its literal parameters, not from the occurrence index. The `step` event records the seed actually used; notebooks use the recorded seed.

Verb rules added by the hardening (A2). Every event the kernel writes validates against `ledger.schema.json`.

- Names. The names of `step`, `decide`, `check`, `claim`, `ref` and the `trials` group are coerced to text. `seed` and `budget` must be whole numbers (`budget >= 0`), else `WfError` at the call.
- Repeated names. Within one run, the second and later uses of a check name or a claim name are recorded and printed as `name#2`, `name#3`, ... in call order (a name already taken in the run is skipped), so a loop cannot hide a failing check behind a passing one and the names are stable across unchanged runs. Nothing is refused (I7).
- Issued handles only (I3). Steps, checks and claims accept only a `Handle` the kernel issued in this process: type exactly `Handle`, registered by identity when issued. The kernel reads key, kind, value, protection and digest from its own record of the issue, never from the object; `.d` and `.digest` return private copies; `.value` of a handle it did not issue raises. A step given another Handle (built by the script, or a subclass), also inside a list or dict argument, raises `WfError`; a check given one is a failed check.
- Checks never refuse (I7). A check whose `on` is empty or holds anything but an issued handle, whose predicate raises or cannot be evaluated, or a `check_rows` on results without a row count, is recorded as a failed check (blocking as given) whose detail says why, and the run goes on. `check(kind=...)` outside the five families records `contract` and says so in the detail. `must_not` and `must` of `check_lineage` take one item or a list.
- Claims. A claim that cites no result, has a kind outside `finding lesson caveat`, a template that is not text or cannot be filled, or cites anything but an issued handle raises `WfError` at the call and writes nothing. The template is filled from the digest the ledger records for each cited key (a private copy), never from the object's current `.d`.
- Decisions. `decide` stores and passes a copy normalised through JSON (`json.loads(json.dumps(v))`): the step sees exactly the ledger value (int dict keys become text, tuples lists), and a later change to the script's object changes nothing.
- Overrides (`--set`, `.wf/overrides.json`, the notebook's overrides): `core.override_like(script_value, override)` in WF-CORE, used by the kernel's and the notebook shim's `decide`: a number takes the numeric type of the script's own value when it is integral (script float, override 2 -> 2.0; script int, override 2.0 -> 2), dicts and same-length lists item by item; a bool never converts. An override naming a decision the run never made prints `warning: override <name> names no decision this run made`.
- Report lines: a step called again in one run with exactly the same key prints a warning that its result is identical and to pass `seed=` for replicates; a run whose script differs from the previous run's (`run_start.script`) prints that the folder's ledger mixes both scripts' runs.

Verb rules added by the second round (A3):

- `register_digester` accepts any type, built-in ones included: it is the documented extension point (plan 4.1, I8). A digester that describes a value falsely misleads only the script that registered it, which is outside the threat line (section 17).
- `claim(primary=...)` must be one of the results the claim cites, else `WfError` at the call. A format spec in a placeholder is limited to `[sign][,|_][.precision][type]` with sign `+ - space`, precision 0 to 99 and type one of `f e g % d s` (`core._CLAIM_SPEC`); any other spec (`>10`, `{0.__class__}` style, nested fields) is a `WfError` at the call, in the kernel and in the notebook.
- An empty or blank check name is recorded as `check` (then `check#2`, ...), with the report warning `a check with an empty name is recorded as check`.
- `step(fn, /, *args, ...)`: the function is positional-only, so a step function may take a parameter named `fn` (`step(load, fn=3)`). The notebook shim has the same signature.
- `wf exec` reads `.wf/overrides.json` before it opens the ledger: a file that is not JSON, or JSON that is not an object, stops the command with one line (section 12). When the file holds overrides, the report prints `  overrides from .wf/overrides.json: <json>` (one line, at most 160 characters).
- Every name, title, detail, error, warning and path the run report, `plan`, `status`, `log`, `submit`, `review`, `apply` and `export` print goes through `base.tty`: a newline, carriage return, ESC, lone surrogate or other control character in a step, check, claim or decision name prints as a visible escape (`\n`, `\x1b`, `\ud800`), so no name forges a report line. `sys.stdout` and `sys.stderr` write with `errors="backslashreplace"`.

Verb rule added by the final verification (V):

- A protected step's uses are counted over its slot (section 5), not its key: `check_budget` counts the distinct consumer keys and the peeks of every key that has ever filled the protected step's slot (its name and occurrence), dead keys included, so an edit upstream of a holdout does not give it a fresh budget; the order rule's "fixed before first use" dates from the first use of any key of that slot. The kernel (`check_budget`, `_order_tag`) and `derive` (node `tag`, `counts.budgets`, and `recheck` for `submit` and `--strict`) compute the same, over what the ledger held before the check's position. Upstream edits made before the holdout is first used cost nothing.

Verb rules added by work package W:

- Aliases of protected data (O1, decided). A step that takes a protected result as an input and whose own result has the same content hash (`out`) as that input (a copy, an identity, a no-op transform) is an **alias** of it; so is a step that takes an alias and returns its content unchanged (an alias of an alias). An alias is protected with the same budget (its handle and its island node carry `protected: {budget, alias_of}`; the ledger records nothing new), it is not itself a use of the data, and its consumers and peeks count as uses of the original: the budget, "first use" and the confirmatory order treat the protected slot family above and all its aliases as one, and `check_budget` on an alias counts the same. Anything else stays as before: a direct consumer is one use, and its descendants are free. `derive._alias_roots` is the rule; the kernel applies it as it indexes the ledger (`ledger._index`, then `check_budget` and `_order_tag`), and `derive` in node `tag`, `counts.budgets` (protected results that are not aliases) and `recheck`. Limit: only an identical content hash makes an alias, so a step that changes the data even trivially (a slice, a renamed column, a reordered list) is a consumer, not an alias, and what descends from it is free.
- Failed steps the script caught. When a run ends ok after steps failed in it (the script caught the `WfError`), the run report ends with `warning: N steps failed and the script went on: <names> (wf find <script> --status error)`; `wf submit` still exits 0 and prints the same line, and `wf status` counts current failed results beside results and dead ends (`summary.failed`). Nothing is refused (I7).
- Tables. A table's digest describes its columns by position, so a repeated column name (`pd.concat([a, a], axis=1)`) is listed once for each of its columns; in `head` rows and in a table's view (`.d["columns"]`), which are JSON objects, the second and later uses of a name are `name#2`, `name#3`, ... A numeric column with no values (an all-missing `Int64`, `boolean` or `Float64`, or an all-NaN float column) has no `min`, `max` or `mean`.

## 8. Fingerprints (gap 3)

Beyond the POC's functions and constants, the fingerprint of a step adds `mod:<name>` = hash of the source of each local module the function reaches (a module object it reads, or a function whose `__module__` is that module), where a local module is one whose file lives under the script's folder. Package versions are not part of the key; they are recorded per run and named by `--cold` when a result differs.

Additions (A2):

- The globals a function reads are taken from its bytecode (`LOAD_GLOBAL`, `LOAD_NAME`, nested code included) and the modules it imports from `IMPORT_NAME`, so an attribute such as `x.spend` is not mistaken for a global `spend`.
- Every global it reads whose value is data (not a module, function, class, callable or Handle) is part of the key as `const:<name>`: its canonical JSON when that is at most 4,000 characters, otherwise `chash:<content hash>` (numpy arrays, DataFrames, sets, long lists, other objects by `chash`). A value that cannot be hashed gives a warning.
- Its default argument values (`default:<fn>.<param>`, `__defaults__` and `__kwdefaults__`) and its closure cells (`closure:<fn>.<var>`), by the same rules; a `functools.partial` adds its args and keywords (`partial:<fn>`) and fingerprints its function; a bound method fingerprints its function and the content of its instance `__dict__` (`self:<qualname>`), as does a callable object of a class the script defines.
- A Handle reached through a global, closure cell, default or partial becomes a recorded input of the step (`inputs[].arg` in section 6), counted as a consumer for budgets and lineage, with a warning to pass it as an argument; its key is in the fingerprint as `handle:<label>`.
- `_canon` writes a set or frozenset as `{"__set__": [its canonical elements, sorted by their JSON]}`, and `chash` hashes sets through it, so a set parameter or result gives the same key and hash in every process.
- A module the function reaches whose file is outside the script's folder and is neither standard library (under `sys.prefix`, `sys.base_prefix` or the exec prefixes) nor an installed package (`site-packages`, `dist-packages`) gets the warning `module <name> (<file>) is outside the script's folder and is not an installed package, so edits to it are not seen`.
- wf itself is never a local module: the file that defines `chash` (the single-file `wf.py`) and every file of the `wf` package are excluded, so installing or upgrading wf beside the script recomputes nothing.

Additions (A3), each closing a hole where an edit recomputed nothing:

- Functions inside data. A global (or default, closure, partial argument) that is a dict, list or tuple holding functions or callables (`OPS = {"op": double}`, `[double]`) is fingerprinted item by item: the functions as functions (`fn:<label>`), the rest as data.
- Wrappers. A callable with `__wrapped__` (`functools.wraps`, `functools.lru_cache`, `functools.cache`) is fingerprinted through what it wraps, as a step function and as a global the function reads.
- Functions as arguments. A function, bound method, partial or callable object passed to `step` as an argument or parameter is fingerprinted like a step function (`arg:<label>`), and the step's params record it as `["f", "<module>.<qualname>"]`, not its repr.
- Instances. A global whose value is an instance of a class the script (or a local module) defines adds its class (`class:<qualname>`: the source of every method and property in its MRO that the script defines, and the class's data attributes) and its instance data (`self:<label>`), so editing `Model.predict` or `M = Model(4)` recomputes a step that calls `M.predict`.
- Still a limit: a global read through `globals()["K"]` or `vars()` is not seen; the cell gets the warning `globals() can read or bind names that name analysis cannot see`.

## 9. Concurrency (gap 8)

`exec`, `review`, `apply` and `gc` hold an exclusive lock on `.wf/lock` (`fcntl.flock`; where that is missing, an `O_EXCL` lock file holding the owner's pid). A second writer waits up to `WF_LOCK_TIMEOUT` seconds (default 30), then exits 3 with a message naming the holder. Readers (`view`, `status`, queries, `export`) take no lock: they read up to the last complete line.

## 10. Notebook layout (plan 4.10; the CLI and the page must produce the same notebook, S36)

Target `T`: a live claim name (page: `claim:<name>`), a current result's name, key or variable (page: the node key), or `*` for the whole script (S34).

Cells, in order:

1. Markdown, as a list of lines:
   - `# Rerun: <label>\n`, `\n`. The label is the claim or result name, or `the whole script` for `*`.
   - `` Exported from the wf ledger of `<script>` (run <n>, <time>).\n ``, `\n`. `<n>` is the last run; `<time>` is that run's `run_start.ts` as `YYYY-MM-DD HH:MM UTC`.
   - For a slice, two list items: `` This notebook holds <k> of the script's <N> cells: the ones `<label>` depends on.  `` (ending in one space) and `It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n`. For `*`, one item: `This notebook holds all <N> of the script's cells. It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n`
   - (A3) When the last run had overrides (`run_start.overrides`, carried as `island.frozen.overrides`): `\n`, then `` **Recorded with overrides:** `<json>`. The notebook starts from them, as the recorded run did.\n ``. They are the notebook's baseline: the payload's `frozen` carries them, the shim's `decide` applies them, and results computed with them are expected to match the recorded run (no what-if banner).
   - With overrides (`--set`, or the page's what-if; added on top of the baseline): `\n`, then `` **Overrides in effect:** `<json>`. Results downstream of them are expected to differ, and the claims keep their original wording.\n ``, where `<json>` is `JSON.stringify(overrides)`, in Python `export.js_json`: strings, lists and dicts as `json.dumps(..., ensure_ascii=False)` with no spaces, numbers as ECMAScript's Number::toString (A2: `1.0` -> `1`, `1e-07` -> `1e-7`, `1e-05` -> `0.00001`, `1e21` -> `1e+21`, `1e16` -> `10000000000000000`, integers beyond 2^53 as the double the page holds), because the page cannot tell 1 from 1.0.
   - (A3) When an included cell imports a local module (island `cells[].local`: `name.py`, or `name/` for a package, beside the script; never `wf`): `\n`, then `` **Files this notebook needs beside it:** `a.py`, `pkg/`. The script imports them from its folder, so copy them into the notebook's folder.\n `` (files in first-use order over the included cells). `wf export` also prints `  warning: the notebook imports <file> from the script's folder; copy it beside the notebook` for each.
2. The shim (`island.export.shim`, verbatim).
3. The data line: `_WF.update(json.loads(<a JSON string literal of the payload>))`. Payload: `{"expected": {step name: [{"occ", "out", "digest", "seed"}, ...]}, "frozen": island.frozen, "overrides": {...}}`. `expected` lists the steps of the included cells in cell order, then event order. `overrides` holds only the additions (`--set`); the baseline is `frozen.overrides`.
4. The included script cells, in script order, each as `# %% <title or "cell <i>">\n<src>`, verbatim except (A3) that every `from wf import ...` and `import wf` statement is replaced (`export.strip_wf_imports`), so an installed wf never replaces the shim's verbs: a statement alone on its lines at column 0 becomes `# <statement>  (not needed: this notebook defines the wf verbs itself, in the shim cell above)`; an indented one `pass  # <statement>  (not needed: ...)`; one sharing its line with another statement becomes `pass`; `import wf, numpy as np` keeps `import numpy as np` with the comment. The slice (the page's `sliceCells` is the reference) is computed in this order:
   1. `need` = the dependency closure (cell `deps`, transitively) of the target's cell together with every cell that registers. A cell registers when some line of its source, with everything from `#` to the end of the line removed, matches `(^|[^\w.])register_(digester|serializer)\s*\(`.
   2. Repeat until nothing changes: let `last` = the largest index in `need`; every cell with non-empty `warnings` whose index is below `last` and is not in `need` is added, with its dependency closure.
   Export never refuses for a warned cell (S35: the cell is included). It refuses when the target is not a live claim or a current step with a cell, and (A3) for every target, `*` included, when the script lost cells since the last run: some cell index the island records (a current node's `cell`, a live claim's `cell`, or the `i` of a `cell` event of the last run) is at or beyond the number of the script's cells now (`export.cells_gone`, the page's `cellsGone`). The message is `export: the script lost cells since the last run: rerun it before exporting`, exit 1. `-o` into a folder that does not exist is one line, exit 1. A lone surrogate in a recorded name is written as its JSON escape.

   The shim does what the kernel does (A3): `check_rows` on results without a row count is a failed check with the kernel's detail (`check_rows compares two tables, and <a> and <b> do not both have a row count`), not an error; check and claim names are numbered as the kernel numbers them (an empty check name is `check`; the second `lin` is `lin#2`), so ledger-only checks (budget, lineage, order, review) are looked up in `frozen.checks` under the name the kernel recorded; `step` takes `fn` positional-only.
5. `wf_report()`.

The page assembles; Python computes (review). Every text the notebook needs that Python derives is in the island, so the page copies it instead of re-implementing it: `cells[].nb_src`, a cell's source after `export.strip_wf_imports` (present only when it differs from `src`; the page uses it in place of `src`); `export.lines.recorded`, the whole "Recorded with overrides" markdown line or null; `export.lines.files`, the "Files this notebook needs beside it" line with `%s` where the comma-separated, backticked file names of the included cells' `local` go (the page joins them in script order, without repeats, exactly as `export.local_files` does). The page writes the "Overrides in effect" line itself from the user's overrides with `JSON.stringify`, which `export.js_json` matches. S36 covers a run recorded with `--set`, a cell with `from wf import *`, and a slice that imports a local module.

Cell dicts: markdown `{"cell_type": "markdown", "metadata": {}, "source": [...]}`; code `{"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": [...]}`. A source list is the text split on `\n` only (not `\r` or other line breaks), each piece but the last keeping its `\n`, and an empty last piece dropped. Notebook: `{"cells": [...], "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}`. The CLI writes it with `json.dump(nb, f, indent=1, ensure_ascii=False)`.

S36 equality: both files parse; same number of cells; equal cell types; equal sources compared as joined strings, except the data line, whose payload is compared after `json.loads` of its string literal.

`wf_report()` prints, in order: one reproduction line per result, then `<m> of <n> results match the recorded run.`; when overrides are active, the what-if banner; the checks; when overrides are active, the banner again directly above the claims (gap 19); the claims.

## 11. Patches from the monitor (`wf apply`, S26): data forms

The page never writes (I11). Its check composer produces a patch that the user copies or downloads; `wf apply script.py patch.json` validates it and appends the checks it names. A patch is **data**: each check names one of nine forms and fills its slots, and `wf apply` writes the Python line from its own table. No Python source from the patch is parsed or run, so there is no grammar to escape (the review replaced the v1 whitelist grammar, which was broken twice).

```json
{"wf_patch": 2, "script": "analysis.py", "script_sha": "<island.meta.script_sha>", "title": "checks added from the monitor",
 "checks": [{"form": "rows", "name": "clean_rows", "on": "clean", "n": 1000, "blocking": true},
            {"form": "field", "name": "balance_ok", "on": "balance", "field": "max_smd", "op": "<", "value": "0.1"}]}
```

| form | slots | line written (`N` the name, `R` the reference, as below) |
|---|---|---|
| `rows` | `n` (int >= 1) | `check(N, R, lambda d: d["rows"] >= n)` |
| `nulls` | | `check(N, R, lambda d: d["nulls"] == 0)` |
| `field` | `field` (text), `op` (`< <= > >= == !=`), `value` (a number written as `-?\d+(\.\d+)?([eE][+-]?\d+)?`) | `check(N, R, lambda d: d[F] op value)`, `F` the field as a JSON string |
| `keep` | `other` (a reference) | `check_rows(N, R, O)` |
| `budget` | | `check_budget(N, R)` |
| `notfrom` | `other` (a reference) | `check_lineage(N, R, must_not=[O])` |
| `from` | `fn` (a Python identifier) | `check_lineage(N, R, must=[FN])`, `FN` the name as a JSON string |
| `reviewed` | | `check_reviewed(N, R)` |
| `conf` | | `check_confirmatory(N, R)` |

- `blocking` (optional, bool): when true, `, blocking=True` is added before the closing parenthesis.
- `wf_patch` is 2; `script_sha` equals the first 32 hex of the sha256 of the script as it is now; `title` is one line of 1 to 120 characters with no character of Unicode category C, Zl or Zp; `checks` is a list of 1 to 50 objects with only the keys their form takes (plus `form`, `name`, `on`, `blocking`); unknown keys or forms are refused.
- `name` matches `[A-Za-z_][A-Za-z0-9_]{0,119}` and is not already a check name in the script or earlier in the patch.
- A reference (`on`, `other`) equals the `var` of a current recorded result in the island, as the monitor shows it (`clean`, `res[k]`, `x[0]`); it is written into the line as Python (`res["k"]`, `x[0]`). Before the first run nothing is recorded, so every patch is refused.
- (V) Exactly one current result has that `var`. A var that several current results share (`df = step(load)` then `df = step(keep_big, df)`) is refused with one line naming them: `on 'df' names 2 current results (raw, kept): a check appended at the end of the script would take the last one, so give them distinct names`; the composer does not offer it. A result appended with `x.append(step(...))` takes the index the list has at the call (its length), so two append lines give `x[0]` and `x[1]`.
- (V) Writing a reference `v[k]` (`v` an identifier; `k` everything between the first `[` and the last `]`, so `res[a]b]` has the key `a]b`): the subscript is written as an integer only when `k` is a canonical integer (`0` or `-?[1-9][0-9]*`), otherwise as a JSON string: `res[007]` → `res["007"]`, `res[a]b]` → `res["a]b"]`. The page's `pyRef` is the same rule, so the preview equals the written line. Every line is parsed (`ast.parse`) before anything is written, and a patch with a line that does not parse is refused. Limit: a string key that is itself a canonical integer (`res["12"]`, shown `res[12]`) is written `res[12]` and fails loudly (a `KeyError`) at the next run.
- The JSON file is at most 1 MB; a file that is missing, not JSON or nested too deeply is refused with one line.
- A valid patch appends `\n\n# %% <title>\n<line>\n...` to the script and prints the lines; it does not run them. An invalid one changes nothing, prints at most 20 reasons through `base.tty`, and exits 1. The lines are exactly the ones the composer shows, so the page's preview is what lands in the script.

## 12. Island additions

`meta.script_sha` (section 11) and `meta.env` (gaps 3, 5); node `superseded_by`, `alive`, `var`, `ser`, `warnings`, and for kind `ref`, `location` and `fingerprint`; claim `alive`; cell `warnings`. Digests carry integers beyond ±2^53 as strings (gap 18, done in `core._j`); so do decision values (node `value`, `decisions[].history[].value`) and run `overrides` in the island (`derive._bigs`), while the ledger keeps the numbers. `integrity`: what derive found wrong with the ledger (section 15). The page embeds the island with every `<` written as the JSON escape `\u003c` (gap 12), so no string can close the script element. (A3) `frozen.overrides`: the last run's own overrides, when it had any (section 10); cell `local`: the local module files the cell imports (section 10).

Errors (A3). No command prints a Python traceback. `cli.main` turns a `WfError` into one line on stderr (through `base.tty`, prefixed `wf: ` when it does not start with `wf`) and exit 1; an `OSError` into one line and exit 1; `KeyboardInterrupt` into `wf: interrupted` and exit 130; and (review) any other exception into one line, `wf: internal error (<type>: <message>); the traceback is in <path>`, exit 1, with the traceback written to `.wf/crash-<UTC time>.txt` beside the script (or the system temp directory when `.wf` cannot be written). The script is read by `cells.read_script` and split by `cells.script_cells` in every command that reads it (`exec`, `plan`, `apply`, and through `island.load_state` `status`, `submit`, `view`, `log`, `review`, `export` and the queries): a folder, an unreadable file, a byte order mark, bytes that are not UTF-8 (naming the byte and line), a NUL byte (naming the line), or a script that does not parse (SyntaxError, or ValueError, RecursionError, MemoryError from the parser) is one line, exit 1. `\r\n` and `\r` read as `\n`, as in text mode. A `.wf` that is a file (or a folder that cannot be made) is one line. A cell or a step that raises `KeyboardInterrupt` or `SystemExit` is a failed cell or step: the run ends in error and records it.

Query layer (plan 4.12, phase 4). The knowledge graph has six node kinds, each with its id form: result and ref (`<key>`), decision and count (`<key>`), claim (`claim:<name>`), check (`check:<name>`), review (`review:<seq>`). Every edge endpoint is one of these ids (S43). Lesson types (`wf lessons`, `--type`, `--json`): `fix` (a check failed, then passed under the same name), `revision`, `selection`, `replication`, `open failure`, `open flag`, `budget`, the authored `lesson` and `caveat`, and (Y4) `dropped`: a check whose last recorded outcome was a failure and that is no longer live, titled `<check> failed in run N (<detail>) and is no longer in the script`; `status` does not count it. (Y1) A query that lists the checks on something (`why`, `show`, `trace`) lists live checks only: a check that is gone is neither pass nor fail there, while `wf why check:NAME` still answers for it. A lesson's identity in a shared lessons file (`wf lessons --export FILE`) is ledger path + type + title + ids: a lesson whose wording changes in a later run is appended as a new line, and the old line stays. A query that finds nothing, or is given an address that does not resolve, exits 1 (section 3).

## 13. Budgets

| What | Budget | Scenario |
|---|---|---|
| Unchanged rerun report | 3 lines or fewer | S1, phase 1 |
| `wf exec`, unchanged 13-cell demo script | under 1 s beyond interpreter startup | phase 1 |
| `wf exec`, unchanged, large fixture (at least 20,000 events and 1,000 nodes) | under 2 s beyond startup | S25 |
| `wf view`, large fixture | under 3 s | S25 |
| Monitor, large fixture | opens in under 3 s; graph usable with groups collapsed | S29 |
| Any query, large fixture | 30 lines or fewer by default, under 1 s beyond startup | S38 |

Phase 0 baseline on the large fixture (21,840 events, 1,943 nodes): unchanged `exec` 0.52 s, `view` 0.26 s, queries about 0.16 s each. But `trace c49_00` prints 59 lines and `find --status dead` 41, so S38 fails today.

## 14. Tests

Standard library `unittest` (decision 7). `python -m unittest discover -s tests -t .` runs everything; `tests/__init__.py`, an empty file, makes `tests` the package that command needs. A test that reads a file the plan does not carry is marked `@needs(path, ...)` (`tests/helpers.py`) and skips, naming the file, in a tree that lacks it (section 18). Name scenario tests `test_S18_...` so the number shows. Use `tests/helpers.py` (`wf`, `build_demo`, `copy_demo`, `fresh`, `state`, `edit`, `run_notebook`, `ledger_events`, `tmpdir`). The large fixture is built by `tests/fixtures/large/make_large.py OUT` in about 10 s; its frozen island is `tests/fixtures/large/island.json.gz`. Browser tests use Node and Playwright (found on the path, or named by `WF_NODE` and `WF_PLAYWRIGHT`); when either is missing they skip with a message, but on the build machine they must run. Keep tests few and end to end: the scenarios are the acceptance; add a unit test only where no scenario reaches.

Scratch work goes in a temp directory. Do not delete files with `rm` from a shell.

## 15. Ledger trust (I2, A2): best-effort tamper detection, frozen (section 17)

The runner writes the ledger; nothing else should. Without a hash chain (not built), the readers defend as follows.

- Reading. `ledger._sane(e)` is applied to every line before any reader sees it (the kernel's indexes and `derive`): a line that is not an event (no integer `seq` and `run`, no type, no `key` text, a missing required field) is skipped; an event an older build or a bad call wrote is normalised (a name that is not text becomes text, a check with an empty `on` gets `NO_RESULT`, an unknown check kind becomes `contract`, an unknown claim kind `finding`, a run_end status other than ok or error becomes error). A claim citing a key that no recorded result has (an older kernel accepted forged handles) keeps its text, but the citation is dropped from `evidence`, `parts` and `primary`. `derive` never raises IndexError, TypeError or KeyError on such events, and lists what it skipped, normalised or dropped in `integrity`.
- Order. `derive` reports every event whose seq does not strictly increase (`seq N follows seq M: ...`); `submit` and `--strict` refuse such a ledger.
- Types (A3). A field the build writes with a fixed type (`ledger._EV_TYPES`: for example check `ok` and `blocking` booleans, run_end `blocked` a list of text and `left` an object of text or null, cell `i` an integer) that holds another type makes `_sane` skip the event, and so does a `step` with status ok (not cached) without an object `digest` and a text `out`, or a `check` or `verify` whose `ok` is not true or false: `event N (t) has <fields> of the wrong type, so it is skipped`. A field that is null reads as absent. Derive never reads such an event.
- Trust (A3; `derive._sane_events`). `derive` lists in `integrity`, and `submit` and `--strict` refuse a ledger with, any of: a line `_sane` skips (above); a seq that skips numbers (`seq N follows seq M: k events are missing, so lines were cut from the ledger`; the first seq must be 1; a skipped line keeps its place); a second `run_start` for a run; an event naming a run with no `run_start` (`event N (t) names run R, which has no run_start`); an event of a run after that run's `run_end` (`event N (t) of run R comes after that run's run_end (event M)`; `review` and `repair` events, written between runs, are exempt); a run that ends ok with fewer `cell` events than its `run_start.n_cells`; a `run_end` whose `blocked` is not the list of blocking checks failing in that run's own latest check events. Once there, such an event stays in the ledger, so the ledger stays refused for later runs too: the fix is a fresh ledger, not another run.
- Reviews. A `review` event written between a run_start and its run_end, so by the running script and not by `wf review` (which waits for the lock), is ignored by the kernel and by `derive`, and reported (the run prints it as a warning, `derive` in `integrity`). For a run with no run_end (killed) this covers the reviews that carry a `cell` and, in the process that runs it, every review.
- Gate checks. `submit` and `--strict` (`derive.recheck`) recompute every live `check_budget`, `check_reviewed`, `check_confirmatory` and `check_lineage` from the derived state as it stood before the check's own position (what the kernel saw when it evaluated it), and refuse when the recorded outcome differs. The helper is taken from the script's plan when it names the check (a `#n` suffix stripped), otherwise from the event's `args.helper`; an event that the plan attributes to a helper but that records another, or none, is refused; a lineage check without `args` cannot be recomputed and is refused. Contract checks (predicates) are not recomputed.

## 16. Reproduction verdicts (review; replaces the A3 sketches)

A reproduction (`--cold`, the notebook's report) compares each recomputed result with the recorded one. Three verdicts, in WF-CORE so the kernel and the notebook agree:

- **identical**: the content hashes are equal.
- **equal within tolerance**: the hashes differ, but the digest shows the whole value (`core._complete`: a scalar, a record or list that `core._cut` did not shorten, a table whose every row and column the digest shows) and every shown leaf agrees (floats within `rtol * max(1, |x|, |y|)`, `rtol` 1e-9; the rest exactly).
- **summary matches only**: the hashes differ and the digest shows only a summary (an array, a long list, a table beyond its head) whose shown fields agree, numbers within the same tolerance. It is not a reproduction: `--cold` exits 2, and the notebook says "summary matches only (not a full check)".
- Anything else **differs**.

The `verify` event records the verdict (`verdict`, one of the four; `ok` is true for the first two, `exact` for the first), and `wf log`, `wf why` and the page show it as written. A table digest says whether its index is the default `0..n-1` (`index`: `range` or `other`), since its head rows do not show the index: only a `range` table can be complete.

An array's digest carries `min`, `max` and `mean` of its finite values beside `shape` and `dtype`, so unseeded noise of the same shape shows as **differs** in most cases and never as better than **summary matches only**. Claim numbers are compared field by field from the digests either way.

## 17. The threat-model line (review)

Every hardening finding is judged against this line before anything is built.

**Inside: must be right, or loudly labelled.**
- Honest mistakes in ordinary Python: no silent wrong answer, no gate that quietly stops gating, no folder bricked by one bad call. Examples: a blocking check recorded through a helper, same-named checks in a loop, a check on nothing, false reproduction verdicts, a stale cache through defaults, closures, partials, globals, dispatch dicts and local modules, a `decide` value mutated after the call, export ignoring the recorded overrides, the notebook shim differing from the kernel, tracebacks.
- Careless shortcuts through the public API: recorded and labelled, never prevented. Protected data read through a global, hand-typed numbers in a claim, tuning until a check passes, the holdout budget spent through a copy step (O1, decided: aliases, section 7). Open and next in line: a protected result's digest showing head rows.
- Hostile inputs that reach an honest agent: closed structurally. Data strings in reports, queries and the page (one print path, `base.tty`, and one embedding rule); patch files (data forms, section 11); a torn ledger line (repair); someone else's `.wf/` (stated, never loaded).

**Outside: documented limits, not built.** Anything that needs intent to defeat wf from inside the script or by editing `.wf/`: forged or subclassed handles and edited `.d` (the issued-handle registry stays, because it also catches honest wrong-object mistakes), the script calling the ledger writer, hand-edited or consistently forged ledger lines, reviews written in-run, a hash chain (O2: closed as no), verb aliases, writes to `builtins`, a digester that lies, format specs that invent digits. What is already built for these stays and is frozen; nothing more is added. Ledger integrity checks (section 15) are **best-effort tamper detection**, not a security boundary: the script runs in the runner's process, and the cheap way past `submit` is to weaken a check in the script, which is legal and recorded.

**Stop rule.** A finding is fixed only when an inside-the-line actor can reach it and it causes a silent wrong answer, a gate bypass or a bricked folder. Everything else goes to the limits list in `wf-build-notes.md`.

## 18. The plan carries the tree (after a cold rebuild from the plan alone)

An agent given only `wf-build-plan.md` and an empty folder regenerated the tool and ran it, but could not do phase 0 as the plan wrote it (plan gaps 59 to 66). These are the decisions that followed.

- **What the plan carries.** The tree the single file is built from, one block per file. Appendix A: the modules of `wf/` in build order, `wf/monitor.template.html`, `tools/package.py`, `tools/plan_appendix.py`, `demo/session.py`. Appendix B: this file and the two schemas. Appendix C: `tests/*.py`, `tests/browser/driver.js`, `tests/fixtures/large/make_large.py`. `dist/wf.py` is not carried: the packager builds it, and plan section 0 states its sha256. Not carried: the frozen fixtures (`tests/fixtures/poc/**`, `tests/fixtures/large/island.json.gz`), `skills/**`, `.specs/**`, `poc/**`, `tools/check_skills.py`, `tools/freeze_fixtures.py`. `tools/split.py` is printed in plan section 0 instead, and a test keeps the two equal. The skill's text was left out because carrying it and its checker (39 KB) would save one skipped test.
- **No unpack tool.** Nothing cuts the single file back into modules. The cut cannot be done by reading names (plan 4.13), and with the package carried nobody needs it.
- **The block format.** A marker line naming the path, a fence, the file's text, the same fence, an end-marker line. The fence is four backticks or one more than the longest run of backticks in the file, so no line of a file can close its block, and the text between the fences is the file byte for byte. `plan_appendix.block` refuses a file that does not end with a newline (an empty file is carried) and a path with spaces. The schemas are the one exception to byte for byte: the plan prints them as compact JSON, and `split.py` writes that.
- **The packager runs in any tree.** `python tools/package.py` always writes `dist/wf.py`. It copies it to `skills/wf/wf.py` only where `skills/wf/SKILL.md` exists, rewrites the plan only where `wf-build-plan.md` is in the folder, and lists in `.specs/wf/MANIFEST.sha256` the build sources that exist. It prints the single file's sha256 and whether the plan changed.
- **The plan is a fixed point of its own tree.** Everything `tools/plan_appendix.py` writes is a function of the files the plan carries: the blocks, the test table, and two regions of the body between `wf:gen` comment markers (`build` in section 0: version, size and sha256 of the single file and the test counts; `cli` in 4.11). So in a tree that `split.py` wrote, the packager builds a byte-identical `dist/wf.py` and leaves the plan byte-identical (S70). Anything new the generator reads must be carried, or this breaks.
- **Tests without the repository.** `@needs` marks say which tests read a file the plan does not carry. `plan_appendix.test_map` counts them from the marks, and the plan prints the counts (section 0, Appendix C). The price: in the repository a fixture that goes missing makes its tests skip, not fail. A full run on the build machine has no skips; a skip there is a finding.
- **4.11 is generated.** Its command and option tables come from `base.COMMANDS`, the registry `cli.main` gives to argparse, and S71 compares them with `--help` for both builds. The table of exit codes is written by hand from what each command does; S71 only checks that it has a row per command. The 16 options that had no help text got one (`find`'s eight filters, `show --code`, `lessons --json`, `review`'s four, `export -o` and `--set`); nothing else about them changed.
- **Behaviour that is uneven and was left alone** (plan gap 64; each is the owner's call). An empty listing exits 0 from `log` and `lessons`, 1 from `find`. A script path that does not exist exits 1 (`exec`, `plan`, `export`, the queries), 2 (`submit`) or 0 (`status`, `log`, `lessons`, `graph`, `gc`, `view`, which writes a page). `lessons --type` and `status --at` take any value. `find --limit 0` is refused and `log --limit 0` is read as 2. A command line argparse rejects exits 2, the code of a refused gate. `--help` lists `export` last in the package and before `view` in the single file, because the two import the modules in different orders.
- **`review` takes exactly one verdict** (plan gap 67). With neither `--ok` nor `--reject` it used to record `ok`, and with both `reject`; `check_reviewed` gates on that event, so this one was changed: one line, exit 1, nothing recorded.
````
<!-- wf:end -->

### `contracts/ledger.schema.json`

<!-- wf:file contracts/ledger.schema.json -->
````json
{
 "$schema": "https://json-schema.org/draft/2020-12/schema",
 "$id": "wf/contracts/ledger.schema.json",
 "title": "wf ledger event",
 "description": "One line of .wf/ledger.jsonl. Strict JSON: no NaN or Infinity. seq strictly increases along the file. Plan section 4.3; build additions are marked (build) and are optional so the POC ledger stays valid.",
 "anyOf": [
  {
   "description": "A run begins. env (build): python, platform and wf versions.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "script", "script_sha", "n_cells"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "run_start"},
    "script": {"type": "string"},
    "script_sha": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "n_cells": {"type": "integer", "minimum": 0},
    "overrides": {"type": "object"},
    "cold": {"type": "boolean"},
    "env": {"$ref": "#/$defs/env"}
   },
   "additionalProperties": false
  },
  {
   "description": "A run ends. left (build): every node that stopped being current in this run, mapped to the node that took its slot, or null when its slot was emptied (contracts/README.md, Membership). packages (build): versions of the packages the script had imported.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "status"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "run_end"},
    "status": {"enum": ["ok", "error"]},
    "blocked": {"type": "array", "items": {"type": "string"}},
    "title": {"type": "string"},
    "note": {"type": "string"},
    "left": {"type": "object", "additionalProperties": {"anyOf": [{"$ref": "#/$defs/key"}, {"type": "null"}]}},
    "packages": {"type": "object", "additionalProperties": {"type": "string"}}
   },
   "additionalProperties": false
  },
  {
   "description": "A cell finished, or a look cell was skipped (cached). warnings (build): what static analysis cannot see, such as import *, globals() or attribute mutation.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "i", "title", "sha", "kind", "status"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "cell"},
    "i": {"type": "integer", "minimum": 0},
    "title": {"type": "string"},
    "sha": {"type": "string", "pattern": "^[0-9a-f]{10,64}$"},
    "kind": {"enum": ["record", "defs", "look"]},
    "status": {"enum": ["ok", "error"]},
    "error": {"type": "string"},
    "stdout": {"type": "string"},
    "dur_ms": {"type": "integer", "minimum": 0},
    "binds": {
     "type": "object",
     "additionalProperties": {
      "anyOf": [{"$ref": "#/$defs/key"}, {"type": "object", "additionalProperties": {"$ref": "#/$defs/key"}}]
     }
    },
    "lkey": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "cached": {"const": true},
    "warnings": {"type": "array", "items": {"type": "string"}}
   },
   "additionalProperties": false
  },
  {
   "description": "A step was computed. var (build): the script variable it was assigned to. ser (build): the serializer of its cache file (default pickle). warnings (build): undeclared inputs and the like.",
   "type": "object",
   "required": [
    "seq",
    "t",
    "run",
    "ts",
    "key",
    "name",
    "occ",
    "fn",
    "src",
    "fp",
    "inputs",
    "params",
    "seed",
    "dur_ms",
    "status",
    "out",
    "digest"
   ],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "step"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "occ": {"type": "integer", "minimum": 0},
    "fn": {"type": "string"},
    "src": {"type": "string"},
    "fp": {"type": "object", "additionalProperties": {"type": "string"}},
    "inputs": {"type": "array", "items": {"$ref": "#/$defs/input"}},
    "params": {"type": "object"},
    "seed": {"type": "integer"},
    "dur_ms": {"type": "integer", "minimum": 0},
    "stdout": {"type": "string"},
    "group": {"type": "string"},
    "protected": {"$ref": "#/$defs/protected"},
    "status": {"const": "ok"},
    "out": {"type": "string", "pattern": "^[0-9a-f]{16,64}$"},
    "digest": {"$ref": "#/$defs/digest"},
    "var": {"type": "string"},
    "ser": {"type": "string"},
    "warnings": {"type": "array", "items": {"type": "string"}}
   },
   "additionalProperties": false
  },
  {
   "description": "A step raised. The run stops there.",
   "type": "object",
   "required": [
    "seq",
    "t",
    "run",
    "ts",
    "key",
    "name",
    "occ",
    "fn",
    "src",
    "fp",
    "inputs",
    "params",
    "seed",
    "dur_ms",
    "status",
    "error"
   ],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "step"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "occ": {"type": "integer", "minimum": 0},
    "fn": {"type": "string"},
    "src": {"type": "string"},
    "fp": {"type": "object", "additionalProperties": {"type": "string"}},
    "inputs": {"type": "array", "items": {"$ref": "#/$defs/input"}},
    "params": {"type": "object"},
    "seed": {"type": "integer"},
    "dur_ms": {"type": "integer", "minimum": 0},
    "stdout": {"type": "string"},
    "group": {"type": "string"},
    "protected": {"$ref": "#/$defs/protected"},
    "status": {"const": "error"},
    "error": {"type": "string"},
    "var": {"type": "string"},
    "warnings": {"type": "array", "items": {"type": "string"}}
   },
   "additionalProperties": false
  },
  {
   "description": "A step was reused from cache.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "occ", "cached"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "step"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "occ": {"type": "integer", "minimum": 0},
    "cached": {"const": true},
    "var": {"type": "string"}
   },
   "additionalProperties": false
  },
  {
   "description": "A cold run recomputed a known step and compared it with the record.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "occ", "ok", "exact", "out", "expected", "dur_ms"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "verify"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "occ": {"type": "integer", "minimum": 0},
    "ok": {"type": "boolean"},
    "exact": {"type": "boolean"},
    "verdict": {"enum": ["identical", "equal within tolerance", "summary matches only", "differs"]},
    "out": {"type": "string", "pattern": "^[0-9a-f]{16,64}$"},
    "expected": {"type": "string", "pattern": "^[0-9a-f]{16,64}$"},
    "dur_ms": {"type": "integer", "minimum": 0}
   },
   "additionalProperties": false
  },
  {
   "description": "A decision got a new value.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "value", "digest", "out"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "decide"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "value": {},
    "why": {"type": "string"},
    "evidence": {"type": "array", "items": {"$ref": "#/$defs/key"}},
    "revises": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "overridden": {"const": true},
    "digest": {"$ref": "#/$defs/digest"},
    "out": {"type": "string", "pattern": "^[0-9a-f]{16,64}$"}
   },
   "additionalProperties": false
  },
  {
   "description": "A decision is unchanged.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "cached"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "decide"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "cached": {"const": true}
   },
   "additionalProperties": false
  },
  {
   "description": "trials(group) counted a new set of alternatives.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "group", "value", "keys", "digest", "out"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "count"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "group": {"type": "string"},
    "value": {"type": "object", "required": ["k", "group"]},
    "keys": {"type": "array", "items": {"$ref": "#/$defs/key"}},
    "digest": {"$ref": "#/$defs/digest"},
    "out": {"type": "string", "pattern": "^[0-9a-f]{16,64}$"}
   },
   "additionalProperties": false
  },
  {
   "description": "trials(group) is unchanged.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "group", "cached"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "count"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "group": {"type": "string"},
    "cached": {"const": true}
   },
   "additionalProperties": false
  },
  {
   "description": "(build) A by-reference input, ref(location, fingerprint), got a new fingerprint. Its key changes exactly when the fingerprint does.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "location", "fingerprint", "digest", "out"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "ref"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "occ": {"type": "integer", "minimum": 0},
    "location": {"type": "string"},
    "fingerprint": {"type": "string"},
    "digest": {"$ref": "#/$defs/digest"},
    "out": {"type": "string", "pattern": "^[0-9a-f]{16,64}$"}
   },
   "additionalProperties": false
  },
  {
   "description": "(build) A by-reference input is unchanged.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "cached"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "ref"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "occ": {"type": "integer", "minimum": 0},
    "cached": {"const": true}
   },
   "additionalProperties": false
  },
  {
   "description": "A check was evaluated. cached: the same outcome as its latest record. on: the results it is about; a check whose `on` held no recorded result is recorded on the key 000...0, which no node has (A2). args (build, A2): what check_budget, check_reviewed, check_confirmatory and check_lineage were given, so submit and --strict can recompute them.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "name", "on", "ok", "kind", "blocking", "src", "ident"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "check"},
    "name": {"type": "string"},
    "on": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/key"}},
    "ok": {"type": "boolean"},
    "kind": {"enum": ["contract", "order", "lineage", "count", "review"]},
    "blocking": {"type": "boolean"},
    "src": {"type": "string"},
    "detail": {"type": "string"},
    "note": {"type": "string"},
    "ident": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "cached": {"const": true},
    "args": {
     "type": "object",
     "required": ["helper"],
     "properties": {
      "helper": {"enum": ["check_budget", "check_reviewed", "check_confirmatory", "check_lineage"]},
      "must_not": {"type": "array", "items": {"$ref": "#/$defs/key"}},
      "must": {"type": "array", "items": {"$ref": "#/$defs/key"}},
      "must_fn": {"type": "array", "items": {"type": "string"}}
     },
     "additionalProperties": false
    }
   },
   "additionalProperties": false
  },
  {
   "description": "A claim was stated. warnings (build, A2): numbers the template writes by hand, outside its placeholders.",
   "type": "object",
   "required": [
    "seq",
    "t",
    "run",
    "ts",
    "name",
    "kind",
    "template",
    "text",
    "parts",
    "primary",
    "evidence",
    "ident"
   ],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "claim"},
    "name": {"type": "string"},
    "kind": {"enum": ["finding", "lesson", "caveat"]},
    "template": {"type": "string"},
    "text": {"type": "string"},
    "parts": {"type": "array", "items": {"$ref": "#/$defs/part"}},
    "primary": {"anyOf": [{"$ref": "#/$defs/key"}, {"type": "null"}]},
    "evidence": {"type": "array", "items": {"$ref": "#/$defs/key"}},
    "ident": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "cached": {"const": true},
    "warnings": {"type": "array", "items": {"type": "string"}}
   },
   "additionalProperties": false
  },
  {
   "description": "wf review recorded a verdict on one exact version.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name", "verdict", "by"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "review"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"},
    "verdict": {"enum": ["ok", "reject"]},
    "by": {"type": "string"},
    "note": {"type": "string"}
   },
   "additionalProperties": false
  },
  {
   "description": "A protected result was read outside a step.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "key", "name"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "peek"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
    "name": {"type": "string"}
   },
   "additionalProperties": false
  },
  {
   "description": "(build) Opening the ledger found a torn last line (a run killed mid-write). The fragment was cut off the file and is kept here, truncated to 300 characters.",
   "type": "object",
   "required": ["seq", "t", "run", "ts", "dropped_bytes", "dropped"],
   "properties": {
    "seq": {"type": "integer", "minimum": 1},
    "run": {"type": "integer", "minimum": 0},
    "ts": {"type": "number"},
    "cell": {"type": "integer", "minimum": 0},
    "t": {"const": "repair"},
    "dropped_bytes": {"type": "integer", "minimum": 1},
    "dropped": {"type": "string"}
   },
   "additionalProperties": false
  }
 ],
 "$defs": {
  "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
  "out": {"type": "string", "pattern": "^[0-9a-f]{16,64}$"},
  "input": {
   "type": "object",
   "required": ["key", "arg"],
   "properties": {"key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"}, "arg": {"type": "string"}},
   "additionalProperties": false
  },
  "protected": {
   "type": "object",
   "required": ["budget"],
   "properties": {"budget": {"type": "integer", "minimum": 0}},
   "additionalProperties": false
  },
  "part": {
   "type": "object",
   "required": ["t"],
   "properties": {
    "t": {"type": "string"},
    "ref": {"type": "string"},
    "path": {"type": "string"},
    "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"}
   },
   "additionalProperties": false
  },
  "digest": {"type": "object", "required": ["type"], "properties": {"type": {"type": "string"}}},
  "env": {
   "type": "object",
   "required": ["python", "platform", "wf"],
   "properties": {"python": {"type": "string"}, "platform": {"type": "string"}, "wf": {"type": "string"}},
   "additionalProperties": false
  }
 }
}
````
<!-- wf:end -->

### `contracts/island.schema.json`

<!-- wf:file contracts/island.schema.json -->
````json
{
 "$schema": "https://json-schema.org/draft/2020-12/schema",
 "$id": "wf/contracts/island.schema.json",
 "title": "wf monitor data island",
 "description": "The JSON in <script type=\"application/json\" id=\"wf-data\"> of monitor.html: derived state (plan 4.6) plus what the page needs (plan 4.9). A pure function of the ledger and the current script text (I1). Every '<' in the embedded JSON is written as \\u003c (gap 12).",
 "type": "object",
 "required": [
  "meta",
  "runs",
  "nodes",
  "order",
  "cells",
  "decisions",
  "checks",
  "claims",
  "reviews",
  "counts",
  "events",
  "summary",
  "frozen",
  "plan",
  "export",
  "ask"
 ],
 "additionalProperties": false,
 "properties": {
  "meta": {
   "type": "object",
   "required": ["title", "script", "version", "generated", "status", "live", "script_sha"],
   "properties": {
    "title": {"type": "string"},
    "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "script": {"type": "string"},
    "version": {"type": "string"},
    "generated": {"type": "string"},
    "status": {"enum": ["ok", "error", "running", "planned"]},
    "live": {"type": "boolean"},
    "env": {
     "type": "object",
     "description": "(build) python, platform, wf and package versions of the latest run"
    },
    "script_sha": {
     "type": "string",
     "pattern": "^[0-9a-f]{12,64}$",
     "description": "sha256 of the current script text, first 32 hex. A patch from the page names it, so wf apply can refuse a stale patch."
    }
   },
   "additionalProperties": false
  },
  "runs": {
   "type": "array",
   "items": {
    "type": "object",
    "required": ["run", "start", "end", "ts", "cold", "status", "n_exec", "n_cached", "n_verified"],
    "properties": {
     "run": {"type": "integer"},
     "start": {"type": "integer"},
     "end": {"type": "integer"},
     "ts": {"type": "number"},
     "cold": {"type": "boolean"},
     "status": {"enum": ["ok", "error", "running"]},
     "n_exec": {"type": "integer"},
     "n_cached": {"type": "integer"},
     "n_verified": {"type": "integer"},
     "overrides": {"anyOf": [{"type": "object"}, {"type": "null"}]},
     "blocked": {"type": "array", "items": {"type": "string"}},
     "title": {"anyOf": [{"type": "string"}, {"type": "null"}]},
     "note": {"anyOf": [{"type": "string"}, {"type": "null"}]}
    },
    "additionalProperties": false
   }
  },
  "nodes": {
   "type": "object",
   "description": "Derived nodes by key. kind ref (build) is a by-reference input.",
   "additionalProperties": {"$ref": "#/$defs/node"}
  },
  "order": {"type": "array", "items": {"$ref": "#/$defs/key"}},
  "cells": {
   "type": "array",
   "items": {
    "type": "object",
    "required": ["i", "title", "kind", "src", "deps", "status", "cached", "steps", "nodes"],
    "properties": {
     "i": {"type": "integer"},
     "title": {"type": "string"},
     "kind": {"enum": ["record", "defs", "look"]},
     "src": {"type": "string"},
     "deps": {"type": "array", "items": {"type": "integer"}},
     "status": {"enum": ["ok", "error", "not run"]},
     "cached": {"type": "boolean"},
     "error": {"anyOf": [{"type": "string"}, {"type": "null"}]},
     "stdout": {"anyOf": [{"type": "string"}, {"type": "null"}]},
     "dur_ms": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
     "steps": {
      "type": "array",
      "items": {
       "type": "object",
       "required": ["name", "occ", "key"],
       "properties": {"name": {"type": "string"}, "occ": {"type": "integer"}, "key": {"$ref": "#/$defs/key"}},
       "additionalProperties": false
      }
     },
     "nodes": {"type": "array", "items": {"$ref": "#/$defs/key"}},
     "warnings": {"type": "array", "items": {"type": "string"}},
     "local": {
      "type": "array",
      "items": {"type": "string"},
      "description": "(A3) local module files the cell imports (name.py, or name/ for a package beside the script): what an exported notebook needs beside it (section 10)"
     },
     "nb_src": {
      "type": "string",
      "description": "the cell's source after export.strip_wf_imports, present only when it differs from src: the page's notebook uses it in place of src (section 10)"
     }
    },
    "additionalProperties": false
   }
  },
  "decisions": {
   "type": "array",
   "items": {
    "type": "object",
    "required": ["name", "history", "current", "live"],
    "properties": {
     "name": {"type": "string"},
     "current": {"$ref": "#/$defs/key"},
     "live": {"type": "boolean"},
     "history": {
      "type": "array",
      "items": {
       "type": "object",
       "required": ["key", "seq", "run"],
       "properties": {
        "key": {"$ref": "#/$defs/key"},
        "value": {},
        "why": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "evidence": {"type": "array", "items": {"$ref": "#/$defs/key"}},
        "seq": {"type": "integer"},
        "run": {"type": "integer"},
        "revises": {"anyOf": [{"$ref": "#/$defs/key"}, {"type": "null"}]},
        "overridden": {"type": "boolean"},
        "after_results": {"type": "array", "items": {"type": "string"}}
       },
       "additionalProperties": false
      }
     }
    },
    "additionalProperties": false
   }
  },
  "checks": {
   "type": "array",
   "items": {
    "type": "object",
    "required": ["name", "history", "kind", "blocking", "on", "ok", "src", "seq", "run", "live"],
    "properties": {
     "name": {"type": "string"},
     "history": {
      "type": "array",
      "items": {
       "type": "object",
       "required": ["run", "seq", "ok", "on"],
       "properties": {
        "run": {"type": "integer"},
        "seq": {"type": "integer"},
        "ok": {"type": "boolean"},
        "detail": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "on": {"type": "array", "items": {"$ref": "#/$defs/key"}}
       },
       "additionalProperties": false
      }
     },
     "kind": {"enum": ["contract", "order", "lineage", "count", "review"]},
     "blocking": {"type": "boolean"},
     "on": {"type": "array", "items": {"$ref": "#/$defs/key"}},
     "ok": {"type": "boolean"},
     "detail": {"anyOf": [{"type": "string"}, {"type": "null"}]},
     "src": {"anyOf": [{"type": "string"}, {"type": "null"}]},
     "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
     "seq": {"type": "integer"},
     "run": {"type": "integer"},
     "live": {"type": "boolean"},
     "cell": {"anyOf": [{"type": "integer"}, {"type": "null"}]}
    },
    "additionalProperties": false
   }
  },
  "claims": {
   "type": "array",
   "items": {
    "type": "object",
    "required": [
     "name",
     "versions",
     "template",
     "text",
     "parts",
     "primary",
     "kind",
     "evidence",
     "seq",
     "run",
     "live",
     "alive",
     "tag",
     "tag_why"
    ],
    "properties": {
     "name": {"type": "string"},
     "versions": {"type": "integer"},
     "first_seq": {"type": "integer"},
     "template": {"type": "string"},
     "text": {"type": "string"},
     "parts": {"type": "array", "items": {"type": "object", "required": ["t"]}},
     "primary": {"anyOf": [{"$ref": "#/$defs/key"}, {"type": "null"}]},
     "kind": {"enum": ["finding", "lesson", "caveat"]},
     "evidence": {"type": "array", "items": {"$ref": "#/$defs/key"}},
     "seq": {"type": "integer"},
     "run": {"type": "integer"},
     "live": {"type": "boolean"},
     "alive": {
      "type": "array",
      "items": {
       "type": "array",
       "minItems": 2,
       "maxItems": 2,
       "items": {"anyOf": [{"type": "integer"}, {"type": "null"}]}
      }
     },
     "cell": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
     "tag": {"enum": ["confirmatory", "exploratory"]},
     "tag_why": {"type": "string"}
    },
    "additionalProperties": false
   }
  },
  "reviews": {"type": "array", "items": {"$ref": "#/$defs/review"}},
  "counts": {
   "type": "object",
   "required": ["groups", "budgets"],
   "properties": {
    "groups": {
     "type": "array",
     "items": {
      "type": "object",
      "required": ["group", "k", "current", "keys"],
      "properties": {
       "group": {"type": "string"},
       "k": {"type": "integer"},
       "current": {"type": "integer"},
       "keys": {"type": "array", "items": {"$ref": "#/$defs/key"}}
      },
      "additionalProperties": false
     }
    },
    "budgets": {
     "type": "array",
     "items": {
      "type": "object",
      "required": ["key", "name", "budget", "peeks", "consumers", "used"],
      "properties": {
       "key": {"$ref": "#/$defs/key"},
       "name": {"type": "string"},
       "budget": {"type": "integer"},
       "peeks": {"type": "integer"},
       "consumers": {"type": "array", "items": {"$ref": "#/$defs/key"}},
       "used": {"type": "integer"}
      },
      "additionalProperties": false
     }
    }
   },
   "additionalProperties": false
  },
  "events": {
   "type": "array",
   "items": {
    "type": "object",
    "required": ["seq", "t", "run", "ts", "msg"],
    "properties": {
     "seq": {"type": "integer"},
     "t": {"type": "string"},
     "run": {"type": "integer"},
     "ts": {"type": "number"},
     "msg": {"type": "string"}
    }
   }
  },
  "summary": {
   "type": "object",
   "required": [
    "results",
    "dead_ends",
    "checks_pass",
    "checks_block",
    "checks_flag",
    "decisions",
    "revised",
    "claims_conf",
    "claims_expl"
   ],
   "properties": {
    "results": {"type": "integer"},
    "dead_ends": {"type": "integer"},
    "failed": {"type": "integer"},
    "checks_pass": {"type": "integer"},
    "checks_block": {"type": "integer"},
    "checks_flag": {"type": "integer"},
    "decisions": {"type": "integer"},
    "revised": {"type": "integer"},
    "claims_conf": {"type": "integer"},
    "claims_expl": {"type": "integer"}
   },
   "additionalProperties": false
  },
  "frozen": {
   "type": "object",
   "required": ["trials", "checks"],
   "properties": {
    "trials": {"type": "object"},
    "checks": {
     "type": "object",
     "additionalProperties": {
      "type": "object",
      "required": ["ok"],
      "properties": {"ok": {"type": "boolean"}, "detail": {"anyOf": [{"type": "string"}, {"type": "null"}]}},
      "additionalProperties": false
     }
    },
    "overrides": {
     "type": "object",
     "description": "(A3) the last run's own overrides (its run_start.overrides): a notebook's baseline (section 10). Absent when that run had none."
    }
   },
   "additionalProperties": false
  },
  "plan": {
   "type": "object",
   "required": ["nodes", "checks", "claims"],
   "properties": {
    "nodes": {
     "type": "array",
     "items": {"type": "object", "required": ["id", "label", "kind", "inputs", "cell", "dynamic", "doc"]}
    },
    "checks": {
     "type": "array",
     "items": {"type": "object", "required": ["name", "on", "cell", "helper", "blocking", "src"]}
    },
    "claims": {"type": "array", "items": {"type": "object", "required": ["name", "template", "refs", "cell"]}}
   },
   "additionalProperties": false
  },
  "export": {
   "type": "object",
   "required": ["shim"],
   "properties": {
    "shim": {"type": "string"},
    "lines": {
     "type": "object",
     "description": "notebook markdown lines Python derives, which the page copies (section 10); absent in islands written before them",
     "required": ["recorded", "files"],
     "properties": {
      "recorded": {
       "anyOf": [{"type": "string"}, {"type": "null"}],
       "description": "the whole \"Recorded with overrides\" line, or null when the last run had no overrides"
      },
      "files": {
       "type": "string",
       "description": "the \"Files this notebook needs beside it\" line, with %s where the backticked, comma-separated file names go"
      }
     },
     "additionalProperties": false
    }
   },
   "additionalProperties": false
  },
  "ask": {
   "type": "array",
   "items": {
    "type": "object",
    "required": ["q", "out"],
    "properties": {"q": {"type": "string"}, "out": {"type": "string"}},
    "additionalProperties": false
   }
  },
  "integrity": {
   "type": "array",
   "items": {"type": "string"},
   "description": "(build, A2) What derive found wrong with the ledger: lines skipped or normalised, a seq that does not strictly increase, reviews written by a running script (ignored)."
  }
 },
 "$defs": {
  "key": {"type": "string", "pattern": "^[0-9a-f]{12,64}$"},
  "node": {
   "type": "object",
   "required": [
    "key",
    "name",
    "kind",
    "first_seq",
    "first_run",
    "n_exec",
    "inputs",
    "status",
    "touch",
    "current",
    "superseded_by",
    "alive",
    "cell",
    "occ",
    "anc",
    "checks",
    "reviews"
   ],
   "properties": {
    "key": {"$ref": "#/$defs/key"},
    "name": {"type": "string"},
    "kind": {"enum": ["step", "decision", "count", "ref"]},
    "first_seq": {"type": "integer"},
    "first_run": {"type": "integer"},
    "n_exec": {"type": "integer"},
    "digest": {"anyOf": [{"type": "object"}, {"type": "null"}]},
    "out": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "inputs": {"type": "array", "items": {"type": "object", "required": ["key", "arg"]}},
    "status": {"anyOf": [{"enum": ["ok", "error"]}, {"type": "null"}]},
    "error": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "fn": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "src": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "params": {"type": "object"},
    "seed": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
    "dur_ms": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
    "stdout": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "group": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "protected": {"anyOf": [{"type": "object", "required": ["budget"]}, {"type": "null"}]},
    "fp": {"type": "object"},
    "verified": {
     "type": "array",
     "items": {
      "type": "object",
      "required": ["run", "seq", "ok"],
      "properties": {
       "run": {"type": "integer"},
       "seq": {"type": "integer"},
       "ok": {"type": "boolean"},
       "exact": {"anyOf": [{"type": "boolean"}, {"type": "null"}]}
      },
      "additionalProperties": false
     }
    },
    "value": {},
    "why": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "evidence": {"type": "array", "items": {"$ref": "#/$defs/key"}},
    "revises": {"anyOf": [{"$ref": "#/$defs/key"}, {"type": "null"}]},
    "overridden": {"type": "boolean"},
    "keys": {"type": "array", "items": {"$ref": "#/$defs/key"}},
    "location": {"type": "string"},
    "fingerprint": {"type": "string"},
    "var": {"type": "string"},
    "ser": {"type": "string"},
    "warnings": {"type": "array", "items": {"type": "string"}},
    "touch": {
     "type": "array",
     "items": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "integer"}}
    },
    "current": {"type": "boolean"},
    "superseded_by": {"anyOf": [{"$ref": "#/$defs/key"}, {"type": "null"}]},
    "alive": {
     "type": "array",
     "items": {
      "type": "array",
      "minItems": 2,
      "maxItems": 2,
      "items": {"anyOf": [{"type": "integer"}, {"type": "null"}]}
     }
    },
    "cell": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
    "occ": {"type": "integer"},
    "anc": {"type": "array", "items": {"$ref": "#/$defs/key"}},
    "tag": {"enum": ["confirmatory", "exploratory"]},
    "tag_why": {"type": "string"},
    "checks": {"type": "array", "items": {"type": "string"}},
    "reviews": {"type": "array", "items": {"$ref": "#/$defs/review"}}
   },
   "additionalProperties": false
  },
  "review": {
   "type": "object",
   "required": ["key", "name", "verdict", "by", "seq", "valid"],
   "properties": {
    "key": {"$ref": "#/$defs/key"},
    "name": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "verdict": {"enum": ["ok", "reject"]},
    "by": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "seq": {"type": "integer"},
    "valid": {"type": "boolean"}
   },
   "additionalProperties": false
  }
 }
}
````
<!-- wf:end -->

## Appendix C: the tests

The acceptance tests as the repository has them. Section 11 states every scenario; this table says where each is tested, and which tests skip in a tree split from this file because they read a file the plan does not carry. Such a test is marked `@needs(path)` (`tests/helpers.py`) and names the file when it skips.

| Test file | Covers | Tests | Skip without the repository |
|---|---|---|---|
| `tests/test_contracts.py` | the schemas; replay at every ledger position equals derive (4.6) | 8 | 5: `tests/fixtures/large/island.json.gz`, `tests/fixtures/poc/island.json`, `tests/fixtures/poc/ledger.jsonl`, `tests/fixtures/poc/notebooks` |
| `tests/test_export_scenarios.py` | S6, S34 to S36 | 4 | 0 |
| `tests/test_hardening.py` | one test per hardening rule: S44 to S59 (round 1), then round 2 and the architecture review | 39 | 0 |
| `tests/test_kernel_scenarios.py` | S18 to S27, S69 | 11 | 0 |
| `tests/test_layout.py` | the packaging rules (4.13), on every module | 3 | 0 |
| `tests/test_monitor_browser.py` | S28 to S33 | 7 | 7: `tests/fixtures/large/island.json.gz`, `tests/fixtures/poc/island.json`, `tests/fixtures/poc/ledger.jsonl` |
| `tests/test_package.py` | S37, S70, S71; the single file is current and the plan carries the tree it is built from; the block format; the ownership tables; `WF_CMD` as a path; the skill folder passes its checker | 10 | 1: `skills/wf/SKILL.md`, `tools/check_skills.py` |
| `tests/test_query_scenarios.py` | S38 to S43 | 14 | 0 |
| `tests/test_scenarios.py` | S1 to S17; Q1 to Q4 | 21 | 0 |

Carried with them: `tests/__init__.py` (empty; `python -m unittest discover -s tests -t .` needs `tests` to be a package), the helpers, the browser driver, and the generator of the large fixture. Not carried: the frozen fixtures (`tests/fixtures/poc/`, the POC's ledger with the island and notebooks derived from it, and `tests/fixtures/large/island.json.gz`; 2.8 MB together, part of it binary), the skill folder (section 5 has the draft of its text), the POC (Appendix A of plan v0.1), and the repository's `tools/freeze_fixtures.py` and `tools/check_skills.py`. Tests also skip, on any machine, where Node and Playwright with Chromium, DuckDB or `jsonschema` are missing.

### `tests/__init__.py`

<!-- wf:file tests/__init__.py -->
````python
````
<!-- wf:end -->

### `tests/helpers.py`

<!-- wf:file tests/helpers.py -->
````python
"""Shared test helpers: drive the wf command line, build the demo once per process, read a monitor's island.

Which wf is under test is chosen by WF_CMD: pkg (default, `python -m wf` from this repo), poc (poc/wf.py),
dist (the single-file dist/wf.py), or a path to any wf.py. Tests never import wf when they can drive the CLI.

A test that reads a file the build plan does not carry (the frozen fixtures, the skill folder) is marked with
@needs(path, ...): it skips, naming the file, in a tree regenerated from the plan (plan section 0 and Appendix C).
"""
import json, os, re, shlex, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIXTURES = os.path.join(HERE, "fixtures")
SEL = os.environ.get("WF_CMD", "pkg")
_TMP = tempfile.mkdtemp(prefix="wftest_")
_DEMO = {}


def needs(*rel):
    """For a test or a test class: skip it, naming the files, when the tree lacks any of these paths (relative to
    the repository root). tools/plan_appendix.py reads these marks to count what a regenerated tree skips."""
    gone = [r for r in rel if not os.path.exists(os.path.join(ROOT, r))]
    return unittest.skipIf(gone, "needs %s, which the plan does not carry" % ", ".join(gone))


def wf_command():
    if SEL == "pkg":
        return [sys.executable, "-m", "wf"]
    if SEL == "poc":
        return [sys.executable, os.path.join(ROOT, "poc", "wf.py")]
    if SEL == "dist":
        return [sys.executable, os.path.join(ROOT, "dist", "wf.py")]
    if os.path.exists(SEL):  # a path, taken whole: it may hold spaces
        return [sys.executable, SEL]
    return [sys.executable] + shlex.split(SEL)  # a command line, such as `-I /path/to/wf.py`


def wf_env():
    env = dict(os.environ)
    if SEL == "pkg":
        env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    return env


def wf(cwd, *args, timeout=900):
    """Run one wf command; return (exit code, stdout + stderr)."""
    r = subprocess.run(wf_command() + list(args), cwd=cwd, text=True, capture_output=True, env=wf_env(), timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def tmpdir(prefix="t"):
    return tempfile.mkdtemp(prefix=prefix + "_", dir=_TMP)


def build_demo():
    """The 11-run demo analysis, built once per test process with the wf under test. Treat it as read-only."""
    if "work" not in _DEMO:
        work = os.path.join(tmpdir("demo"), "work")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "demo", "session.py"), work], text=True,
                           capture_output=True, env=dict(wf_env(), WF_CMD=SEL), timeout=900)
        if r.returncode != 0 or not os.path.exists(os.path.join(work, "monitor.html")):
            raise RuntimeError("demo session failed:\n" + r.stdout[-3000:] + r.stderr[-3000:])
        _DEMO["work"], _DEMO["log"] = work, r.stdout
    return _DEMO["work"]


def copy_demo():
    d = os.path.join(tmpdir("copy"), "w")
    shutil.copytree(build_demo(), d)
    return d


def fresh(stage):
    """A new folder holding only the script of one demo stage, with no ledger."""
    d = tmpdir("fresh")
    shutil.copy(os.path.join(build_demo(), "analysis.stage%d.py" % stage), os.path.join(d, "analysis.py"))
    return d


def island(html_path):
    """The data island of a monitor page, parsed."""
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    m = re.search(r'<script type="application/json" id="wf-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


def state(d):
    return island(os.path.join(d, "monitor.html"))


def edit(d, fn, name="analysis.py"):
    p = os.path.join(d, name)
    with open(p, encoding="utf-8") as f:
        s = f.read()
    s2 = fn(s)
    assert s2 != s, "edit changed nothing"
    with open(p, "w", encoding="utf-8") as f:
        f.write(s2)


def by_name(st, name, current=True):
    return [n for n in st["nodes"].values() if n["name"] == name and n["current"] == current]


def run_notebook(path):
    """Run a notebook's code cells in plain Python, in a fresh process; return (exit code, output)."""
    r = subprocess.run([sys.executable, os.path.join(HERE, "run_ipynb.py"), path], cwd=tmpdir("nb"), text=True,
                       capture_output=True, timeout=900)
    return r.returncode, r.stdout + r.stderr


def ledger_events(d):
    with open(os.path.join(d, ".wf", "ledger.jsonl"), encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
````
<!-- wf:end -->

### `tests/run_ipynb.py`

<!-- wf:file tests/run_ipynb.py -->
````python
#!/usr/bin/env python3
"""Run the code cells of a notebook in order, in one fresh namespace. No Jupyter needed; used to test exported notebooks."""
import json, sys
nb = json.load(open(sys.argv[1]))
ns = {"__name__": "__main__"}
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    src = c["source"] if isinstance(c["source"], str) else "".join(c["source"])
    exec(compile(src, "<nb cell %d>" % i, "exec"), ns)
````
<!-- wf:end -->

### `tests/schemacheck.py`

<!-- wf:file tests/schemacheck.py -->
````python
"""A small JSON Schema checker, standard library only (plan decision 7: no test dependencies).

Supports the subset the contracts use: type, enum, const, required, properties, additionalProperties,
items, minItems, maxItems, pattern, minimum, anyOf and local $ref. When an anyOf fails on an object with
a "t" field, the errors reported are those of the alternatives with that t, so a bad event says why.
"""
import re

_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _is(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, _TYPES[t])


def errors(v, s, root=None, path="$"):
    """A list of 'path: problem' strings; empty when v is valid."""
    root = s if root is None else root
    if "$ref" in s:
        target = root
        for part in s["$ref"].lstrip("#/").split("/"):
            target = target[part]
        return errors(v, target, root, path)
    out = []
    if "type" in s:
        ts = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(_is(v, t) for t in ts):
            return ["%s: expected %s, got %s" % (path, "/".join(ts), type(v).__name__)]
    if "const" in s and v != s["const"]:
        out.append("%s: expected %r" % (path, s["const"]))
    if "enum" in s and v not in s["enum"]:
        out.append("%s: %r not in %s" % (path, v, s["enum"]))
    if "anyOf" in s:
        alts = [errors(v, a, root, path) for a in s["anyOf"]]
        if all(alts):
            pick = [e for a, e in zip(s["anyOf"], alts) if isinstance(v, dict) and
                    a.get("properties", {}).get("t", {}).get("const") == v.get("t")] or alts
            out.append("%s: matches no alternative; nearest: %s" % (path, min(pick, key=len)[:4]))
    if isinstance(v, str):
        if "pattern" in s and not re.search(s["pattern"], v):
            out.append("%s: %r does not match %s" % (path, v[:40], s["pattern"]))
    if isinstance(v, (int, float)) and not isinstance(v, bool) and "minimum" in s and v < s["minimum"]:
        out.append("%s: %r below %r" % (path, v, s["minimum"]))
    if isinstance(v, dict):
        for r in s.get("required", []):
            if r not in v:
                out.append("%s: missing %s" % (path, r))
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                out += errors(x, props[k], root, path + "." + k)
            elif s.get("additionalProperties") is False:
                out.append("%s: unexpected field %s" % (path, k))
            elif isinstance(s.get("additionalProperties"), dict):
                out += errors(x, s["additionalProperties"], root, path + "." + k)
    if isinstance(v, list):
        if len(v) < s.get("minItems", 0) or len(v) > s.get("maxItems", 10 ** 12):
            out.append("%s: %d items" % (path, len(v)))
        if "items" in s:
            for i, x in enumerate(v):
                out += errors(x, s["items"], root, "%s[%d]" % (path, i))
    return out
````
<!-- wf:end -->

### `tests/browser/driver.js`

<!-- wf:file tests/browser/driver.js -->
````javascript
#!/usr/bin/env node
/* Browser driver for tests/test_monitor_browser.py (S28 to S33): opens monitor pages from file:// in headless Chromium
   and reports what it saw as one JSON object on stdout. The Python tests decide pass or fail.

   usage: node driver.js JOB.json        (WF_PLAYWRIGHT: path of the playwright package, else require('playwright'))

   A job is {"kind": ..., ...}; see JOBS below. Every page is watched for console errors and warnings, page errors,
   dialogs (each one is dismissed and counted) and requests (anything other than the page itself). */
'use strict';
const fs = require('fs');
const {chromium} = require(process.env.WF_PLAYWRIGHT || 'playwright');

const VIEWS = ['graph', 'script', 'claims', 'decisions', 'checks', 'ask', 'ledger', 'export'];

async function open(browser, url, width, height) {
  const ctx = await browser.newContext({viewport: {width, height: height || 900}, acceptDownloads: true});
  const page = await ctx.newPage();
  const log = {console: [], pageerrors: [], requests: [], local: [], dialogs: []};
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') log.console.push(m.type() + ': ' + m.text()); });
  page.on('pageerror', e => log.pageerrors.push(String(e && e.stack || e)));
  page.on('request', r => {
    const u = r.url();
    if (u === url) return;
    if (/^(blob|data):/.test(u)) log.local.push(u.slice(0, 60)); else log.requests.push(u);
  });
  page.on('dialog', d => { log.dialogs.push(d.type() + ': ' + d.message()); d.dismiss().catch(() => {}); });
  const t0 = Date.now();
  await page.goto(url, {waitUntil: 'load'});
  await page.waitForFunction(() => window.__wfReady !== undefined, null, {timeout: 20000});
  log.openMs = Date.now() - t0;
  log.readyMs = await page.evaluate(() => window.__wfReady);
  return {ctx, page, log};
}

async function view(page, v) {
  await page.evaluate(h => { location.hash = '#' + h; }, v);
  await page.waitForFunction(h => !document.getElementById('v-' + h).hidden, v);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
}

/* sideways page scroll: how far the document is wider than the window, and the elements that stick out of it
   (ignoring those clipped by a scrolling or clipping ancestor that itself fits) */
async function overflow(page) {
  return page.evaluate(() => {
    const doc = document.scrollingElement || document.documentElement, W = doc.clientWidth, over = doc.scrollWidth - W, bad = [];
    if (over > 0) {
      for (const el of document.querySelectorAll('body *')) {
        const r = el.getBoundingClientRect();
        if (!r.width || r.right <= W + 0.5) continue;
        let p = el.parentElement, clipped = false;
        while (p && p !== document.body) {
          if (/(auto|scroll|hidden|clip)/.test(getComputedStyle(p).overflowX) && p.getBoundingClientRect().right <= W + 0.5) { clipped = true; break; }
          p = p.parentElement;
        }
        if (!clipped) bad.push(el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : '') + ' right=' + Math.round(r.right));
      }
    }
    return {over, bad: bad.slice(0, 8)};
  });
}

async function readDownload(page, selector) {
  const [dl] = await Promise.all([page.waitForEvent('download', {timeout: 10000}), page.click(selector)]);
  const p = await dl.path();
  return {name: dl.suggestedFilename(), text: fs.readFileSync(p, 'utf8')};
}

const JOBS = {
  /* S28: the page's replay state at the given positions */
  async replay(browser, job) {
    const {ctx, page, log} = await open(browser, job.url, 1320);
    const states = await page.evaluate(ks => ks.map(k => window.wfReplayState(k)), job.positions);
    // the graph and the detail panel follow the slider without errors at every sampled position
    const drawn = [];
    for (const k of job.positions) {
      await page.evaluate(k => window.__wf.setCur(k), k);
      drawn.push(await page.evaluate(() => ({nodes: document.querySelectorAll('#g .n').length, detail: document.getElementById('detail').textContent.length})));
    }
    await ctx.close();
    return {states, drawn, log};
  },

  /* S30 and S31: every view at each width, with the interactions that build text in the page */
  async scan(browser, job) {
    const out = [];
    for (const width of job.widths) {
      const {ctx, page, log} = await open(browser, job.url, width);
      const res = {width, views: {}, log};
      res.protocol = await page.evaluate(() => location.protocol);
      for (const v of VIEWS) {
        await view(page, v);
        res.views[v] = await overflow(page);
      }
      await view(page, 'graph');
      // select every few boxes, replay to the middle, and look again
      const n = await page.locator('#g .n').count();
      for (let i = 0; i < n; i += Math.max(1, Math.floor(n / 6))) {
        await page.locator('#g .n').nth(i).click();
        const o = await overflow(page);
        if (o.over > 0) res.views['graph+select' + i] = o;
      }
      const mid = await page.evaluate(() => Math.floor(Number(document.getElementById('seq').max) / 2));
      await page.evaluate(k => window.__wf.setCur(k), mid);
      res.views['graph@mid'] = await overflow(page);
      res.boxesAtMid = await page.locator('#g .n').count();
      await page.click('#latest');
      if (job.search) {
        await page.fill('#q', job.search);
        res.searchHits = await page.locator('#q-res button').count();
        if (res.searchHits) { await page.locator('#q-res button').first().click(); res.searchSelected = await page.locator('#detail h2').first().textContent(); }
        res.views['graph+search'] = await overflow(page);
      }
      // decisions: set an override; checks: compose, add to the patch, download it; export: download the notebook
      await view(page, 'decisions');
      const ta = page.locator('#decisions-list textarea').first();
      if (await ta.count()) {
        const val = await ta.inputValue();
        await ta.fill(val);
        await page.locator('#decisions-list [data-ovset]').first().click();
        res.overrideBox = await page.evaluate(() => !document.getElementById('ovbox').hidden);
        res.views['decisions+override'] = await overflow(page);
      }
      await view(page, 'checks');
      if (await page.locator('#mk-on option').count()) {
        // one check of each kind of slot (none, an integer, field/op/value, another result, a function name); the
        // preview of each is read before it is added
        res.previews = [];
        const add = async () => { res.previews.push(await page.locator('#mk-out').textContent()); await page.click('#mk-add'); };
        await page.selectOption('#mk-tpl', 'nulls');
        await add();
        await page.selectOption('#mk-tpl', 'rows');
        await page.fill('#mk-val', '5');
        await page.check('#mk-block');
        await add();
        await page.uncheck('#mk-block');
        await page.selectOption('#mk-tpl', 'field');
        await page.fill('#mk-val', 'max_smd <= 1e-3');
        await add();
        await page.selectOption('#mk-tpl', 'keep');
        await page.selectOption('#mk-other', {index: (await page.locator('#mk-other option').count()) - 1});
        await add();
        await page.selectOption('#mk-tpl', 'from');
        await page.fill('#mk-val', 'validate_model');
        await page.fill('#mk-name', 'from_validate');
        await add();
        res.patch = await readDownload(page, '#mk-dl');
        res.patchShown = await page.locator('#mk-patch').textContent();
        res.patchLines = await page.locator('#mk-lines').textContent();
        res.views['checks+patch'] = await overflow(page);
      }
      await view(page, 'export');
      res.exportTargets = await page.locator('#ex-target option').evaluateAll(os => os.map(o => o.value));
      if (res.exportTargets.length) {
        res.notebook = await readDownload(page, '#ex-dl');
        res.whatif = await page.locator('#ex-whatif').textContent();
        res.views['export+override'] = await overflow(page);
      }
      await view(page, 'ledger');
      const ev = page.locator('#ledger-list .ev').nth(3);
      if (await ev.count()) { await ev.click(); res.ledgerJump = await page.evaluate(() => ({hash: location.hash, cur: window.__wf.st.cur})); }
      await ctx.close();
      out.push(res);
    }
    return out;
  },

  /* S29: the large fixture */
  async large(browser, job) {
    const {ctx, page, log} = await open(browser, job.url, job.width || 1320);
    const r = {log};
    r.boxes = await page.locator('#g .n').count();
    r.groups = await page.locator('#g .n.k-group').count();
    r.grpButton = await page.locator('#grp').textContent();
    // a group box opens its members; expanding it draws them
    const grp = page.locator('#g .n.k-group').first();
    if (await grp.count()) {
      r.groupName = await grp.getAttribute('data-id');
      await grp.click();
      r.groupDetail = (await page.locator('#detail').textContent()).slice(0, 300);
      await page.locator('#detail [data-expand]').click();
      r.boxesExpanded = await page.locator('#g .n').count();
      // the same with the keyboard: Enter selects another group, Enter again draws its members
      const g2 = page.locator('#g .n.k-group').nth(1);
      await g2.focus();
      await page.keyboard.press('Enter');
      await page.keyboard.press('Enter');
      r.boxesExpandedByKeyboard = await page.locator('#g .n').count();
    }
    // search reaches any node, inside a collapsed group, and the detail panel shows it
    await page.fill('#q', job.search);
    r.searchHits = await page.locator('#q-res button').count();
    const t0 = Date.now();
    await page.press('#q', 'Enter');
    r.searchSelected = await page.locator('#detail h2').first().textContent();
    r.searchMs = Date.now() - t0;
    r.focusedAfterSearch = await page.evaluate(() => document.activeElement && document.activeElement.getAttribute('data-id'));
    // replay: move to the middle and back; time a slider step
    const t1 = Date.now();
    const mid = await page.evaluate(() => Math.floor(Number(document.getElementById('seq').max) / 2));
    await page.evaluate(k => window.__wf.setCur(k), mid);
    r.replayStepMs = Date.now() - t1;
    r.detailAtMid = (await page.locator('#detail').textContent()).slice(0, 200);
    const t2 = Date.now();
    r.stateSize = await page.evaluate(k => Object.keys(window.wfReplayState(k).nodes).length, mid);
    r.replayStateMs = Date.now() - t2;
    // every view opens
    r.views = {};
    for (const v of VIEWS) {
      const t = Date.now();
      await view(page, v);
      r.views[v] = Date.now() - t;
    }
    await ctx.close();
    return r;
  },

  /* S32: keyboard only. In each view, Tab from the top: which focusable things are reached, and does each show focus */
  async keyboard(browser, job) {
    const {ctx, page, log} = await open(browser, job.url, job.width || 1320, 1100);
    const res = {log, views: {}};
    for (const v of VIEWS) {
      await view(page, v);
      const expected = await page.evaluate(v => {
        const sel = 'a[href], button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])';
        const roots = [document.querySelector('header.top'), document.querySelector('section.replay'), document.querySelector('nav.views'), document.getElementById('v-' + v)];
        const els = [];
        roots.forEach(r => r.querySelectorAll(sel).forEach(el => {
          if (el.disabled || !el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') return;
          const d = el.closest('details'); if (d && !d.open && el.tagName !== 'SUMMARY') return;
          els.push(el);
        }));
        els.forEach((el, i) => el.setAttribute('data-kbd', String(i)));
        document.activeElement && document.activeElement.blur && document.activeElement.blur();
        window.scrollTo(0, 0);
        return els.map(el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.getAttribute('data-id') ? '[' + el.getAttribute('data-id').slice(0, 24) + ']' : '') + (el.textContent ? ' "' + el.textContent.trim().slice(0, 30) + '"' : ''));
      }, v);
      await page.mouse.click(2, 2);   // the next Tab starts from the top of the page
      const seen = new Set(), invisible = [];
      let presses = 0, started = false;
      while (presses < expected.length + 60) {
        await page.keyboard.press('Tab');
        presses++;
        const a = await page.evaluate(() => {
          const el = document.activeElement;
          if (!el || el === document.body) return null;
          const cs = getComputedStyle(el);
          let vis = el.matches(':focus-visible') && ((cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none');
          if (!vis && el.classList.contains('n')) { const fr = el.querySelector('.fr'); vis = !!fr && getComputedStyle(fr).display !== 'none'; }
          return {kbd: el.getAttribute('data-kbd'), vis, desc: el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.split(' ')[0] : '')};
        });
        if (!a) { if (started) break; continue; }
        started = true;
        if (a.kbd != null) seen.add(a.kbd);
        if (!a.vis) invisible.push(a.desc);
      }
      res.views[v] = {expected: expected.length, reached: seen.size, presses, missing: expected.filter((d, i) => !seen.has(String(i))).slice(0, 10), invisible: invisible.slice(0, 10)};
    }
    // Enter on a focused graph box selects it; Enter on the search box selects the best match
    await view(page, 'graph');
    const box = page.locator('#g .n').nth(2);
    const id = await box.getAttribute('data-id');
    await box.focus();
    await page.keyboard.press('Enter');
    res.enterSelects = await page.evaluate(id => window.__wf.st.sel === id || (window.__wf.model().rid.get(window.__wf.st.sel) === id), id);
    await page.keyboard.press('Enter');   // Enter again moves into the details, with the focus visible there
    res.enterAgain = await page.evaluate(() => { const el = document.activeElement, cs = getComputedStyle(el); return {id: el.id, vis: el.matches(':focus-visible') && cs.outlineStyle !== 'none'}; });
    await page.focus('#q');
    await page.keyboard.type(job.search || 'a');
    await page.keyboard.press('Enter');
    res.searchEnter = await page.evaluate(() => window.__wf.st.sel);
    // the replay slider moves with the arrow keys
    await page.focus('#seq');
    const before = await page.evaluate(() => window.__wf.st.cur);
    await page.keyboard.press('Home');
    await page.keyboard.press('ArrowRight');
    await page.waitForTimeout(50);
    res.slider = {before, after: await page.evaluate(() => window.__wf.st.cur)};
    await ctx.close();
    return res;
  },

  /* S33: a ledger full of markup; nothing may become markup */
  async hostile(browser, job) {
    const {ctx, page, log} = await open(browser, job.url, job.width || 1320);
    const r = {log, views: {}};
    for (const v of VIEWS) { await view(page, v); r.views[v] = await page.evaluate(() => document.body.innerText.length); }
    await view(page, 'graph');
    await page.check('#dead');
    const n = await page.locator('#g .n').count();
    r.details = [];
    for (let i = 0; i < n; i++) { await page.locator('#g .n').nth(i).click(); r.details.push(await page.locator('#detail').textContent()); }
    const seqMax = await page.evaluate(() => Number(document.getElementById('seq').max));
    for (let k = 0; k <= seqMax; k += Math.max(1, Math.floor(seqMax / 12))) {
      await page.evaluate(k => window.__wf.setCur(k), k);
      r.details.push(await page.locator('#detail').textContent());
    }
    await page.click('#latest');
    await page.fill('#q', job.search || 's');
    r.searchHits = await page.locator('#q-res button').count();
    await page.locator('#q-res button').first().click().catch(() => {});
    r.details.push(await page.locator('#detail').textContent());
    await view(page, 'export');
    const targets = await page.locator('#ex-target option').evaluateAll(os => os.map(o => o.value));
    r.notebooks = [];
    for (const t of targets) { await page.selectOption('#ex-target', t); r.notebooks.push(await page.locator('#ex-text').inputValue()); }
    await view(page, 'ask');
    const qs = await page.locator('#ask-q option').count();
    for (let i = 0; i < qs; i++) await page.selectOption('#ask-q', String(i));
    await view(page, 'checks');
    await page.fill('#mk-name', 'x</script><img src=x onerror=window.__pwned=1>');
    await view(page, 'decisions');
    await view(page, 'script');
    r.text = await page.evaluate(() => Array.from(document.querySelectorAll('main section, header')).map(s => s.textContent).join('\n'));
    await view(page, 'graph');
    r.dom = await page.evaluate(() => {
      const onAttrs = [];
      document.querySelectorAll('*').forEach(el => { for (const a of el.attributes) if (/^on/i.test(a.name)) onAttrs.push(el.tagName + ' ' + a.name); });
      return {pwned: window.__pwned === undefined ? null : String(window.__pwned), img: document.querySelectorAll('img').length, iframe: document.querySelectorAll('iframe, object, embed, frame').length,
        scripts: document.querySelectorAll('script').length, bold: Array.from(document.querySelectorAll('b, i, strong, em')).filter(e => ['bold', 'flag', 'x'].indexOf(e.textContent) >= 0).length, onAttrs: onAttrs.slice(0, 10),
        comments: (() => { let c = 0; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_COMMENT); while (w.nextNode()) c++; return c; })(),
        title: document.getElementById('m-title').textContent, detail: document.getElementById('detail').textContent};
    });
    r.detailBig = await page.evaluate(big => {
      const k = Object.keys(window.__wf.D.nodes).find(key => { const d = window.__wf.D.nodes[key].digest; return d && d.value && d.value.big !== undefined; });
      if (!k) return null;
      window.__wf.select(k);
      const dd = Array.from(document.querySelectorAll('#detail dl.kv dt')).find(dt => dt.textContent === 'big');
      return {island: window.__wf.D.nodes[k].digest.value.big, shown: dd ? dd.nextElementSibling.textContent : null};
    });
    await ctx.close();
    return r;
  },
};

(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch({headless: true});
  const out = {};
  try { out.result = await JOBS[job.kind](browser, job); } catch (e) { out.error = String(e && e.stack || e); }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { process.stdout.write(JSON.stringify({error: String(e && e.stack || e)})); process.exit(0); });
````
<!-- wf:end -->

### `tests/fixtures/large/make_large.py`

<!-- wf:file tests/fixtures/large/make_large.py -->
````python
#!/usr/bin/env python3
"""Builds the large fixture for S25, S29 and S38: a ledger of at least 20,000 events and 1,000 nodes.

usage: make_large.py OUT_DIR [--events N]     (drives whichever wf WF_CMD selects; see tests/helpers.py)

The script has 52 cells: a table, 20 tables sliced from it, then 48 cells of 20 chained steps each, a
decision, a protected split used once, a group of alternatives, one check per cell and two claims.
Each later run edits one constant near the end of the chain, so dead ends accumulate as they would
over a long session, and every run also reuses everything else (cached events dominate the ledger).
"""
import os, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from tests.helpers import wf  # noqa: E402

N_CHAIN, WIDTH = 48, 20


def script(consts):
    c = ['''# %% setup
import pandas as pd
WF_TITLE = "Large synthetic workflow (fixture for S25, S29, S38)"


def make_base(n):
    """A small table with a group column."""
    return pd.DataFrame({"id": range(n), "a": [i * 0.5 for i in range(n)], "g": [i % 7 for i in range(n)]})


def slice_table(t, j):
    """The rows of one group, with one new column."""
    out = t[t.g == j % 7].copy()
    out["w%d" % j] = out.a * j
    return out.reset_index(drop=True)


def split_hold(t):
    """Hold back every third row."""
    return t[t.id % 3 == 0].reset_index(drop=True)


def score(hold, r):
    """Score the held-back rows with a chained result."""
    return {"v": float(hold.a.mean()) + r["v"] * 0.001, "n": int(len(hold))}
''', '''# %% base table
base = step(make_base, n=210)
alpha = decide("alpha", {"level": 0.05}, why="fixed before anything ran")
check("base_rows", base, lambda d: d["rows"] == 210, blocking=True)
''', '''# %%%% twenty slices
tables = [step(slice_table, base, name="t_%%02d" %% j, j=j) for j in range(%d)]
check("slices_nonempty", tables[0], lambda d: d["rows"] > 0)
''' % WIDTH]
    prev = "tables"
    for i in range(2, N_CHAIN + 2):
        first = i == 2
        body = ('    return {"v": float(x.a.sum()) * K%d + j, "n": int(len(x))}' % i) if first else \
               ('    return {"v": x["v"] * 0.5 + K%d + j, "n": x["n"]}' % i)
        extra = ", alpha" if i % 10 == 0 else ""
        sig = "x, alpha, j" if i % 10 == 0 else "x, j"
        grp = ', group="spec"' if i == 30 else ""
        c.append('''# %%%% chain %d
K%d = %r


def f%d(%s):
    """Chain step %d."""
%s


c%d = [step(f%d, %s[j]%s, name="c%02d_%%02d" %% j, j=j%s) for j in range(%d)]
check("c%d_positive", c%d[0], lambda d: d["v"] >= 0)
''' % (i, i, consts.get(i, 1), i, sig, i, body, i, i, prev, extra, i, grp, WIDTH, i, i))
        prev = "c%d" % i
    c.append('''# %% holdout
hold = step(split_hold, base, protect=True, budget=1)
conf = step(score, hold, c49[0])
k = trials("spec")
check_budget("hold_used_once", hold)
claim("final", "Chain 0 ends at {r.v:.4g}; {k.k} alternatives were tried.", r=c49[0], k=k)
claim("held", "On held-back rows the score is {s.v:.4g}.", s=conf)
''')
    return "\n\n".join(c)


def main():
    out = os.path.abspath(sys.argv[1])
    target = int(sys.argv[sys.argv.index("--events") + 1]) if "--events" in sys.argv else 20000
    os.makedirs(out, exist_ok=True)
    consts, run, t0 = {}, 0, time.time()
    path = os.path.join(out, "analysis.py")
    while True:
        run += 1
        if run > 1:
            i = N_CHAIN + 1 - (run % 4)   # edit one of the last four cells
            consts[i] = consts.get(i, 1) + 1
        with open(path, "w") as f:
            f.write(script(consts))
        rc, txt = wf(out, "exec", "analysis.py")
        if rc != 0:
            sys.exit("run %d failed:\n%s" % (run, txt[-3000:]))
        with open(os.path.join(out, ".wf", "ledger.jsonl")) as f:
            n_ev = sum(1 for _ in f)
        print("run %d: %s | %d events | %.1fs" % (run, txt.splitlines()[0], n_ev, time.time() - t0), flush=True)
        if n_ev >= target:
            break


if __name__ == "__main__":
    main()
````
<!-- wf:end -->

### `tests/test_contracts.py`

<!-- wf:file tests/test_contracts.py -->
````python
"""Phase 0 contracts: the schemas accept the fixtures and what the wf under test writes, and derived
membership agrees with itself at every position (the replay rule in contracts/README.md).

Run: python -m unittest tests.test_contracts
"""
import gzip, json, os, unittest

from tests.helpers import FIXTURES, ROOT, build_demo, ledger_events, needs, state
from tests.schemacheck import errors

LEDGER = json.load(open(os.path.join(ROOT, "contracts", "ledger.schema.json")))
ISLAND = json.load(open(os.path.join(ROOT, "contracts", "island.schema.json")))


def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def inside(intervals, k):
    return any(a <= k and (b is None or k <= b) for a, b in intervals)


class Schemas(unittest.TestCase):
    def assertValid(self, v, schema, label):
        e = errors(v, schema)
        self.assertEqual(e, [], "%s: %s" % (label, e[:5]))

    @needs("tests/fixtures/poc/ledger.jsonl")
    def test_fixture_poc_ledger(self):
        ev = read_jsonl(os.path.join(FIXTURES, "poc", "ledger.jsonl"))
        for e in ev:
            self.assertValid(e, LEDGER, "poc ledger seq %d" % e["seq"])
        self.assertEqual([e["seq"] for e in ev], sorted({e["seq"] for e in ev}))

    @needs("tests/fixtures/poc/island.json")
    def test_fixture_poc_island(self):
        with open(os.path.join(FIXTURES, "poc", "island.json"), encoding="utf-8") as f:
            self.assertValid(json.load(f), ISLAND, "poc island")

    @needs("tests/fixtures/large/island.json.gz")
    def test_fixture_large_island(self):
        with gzip.open(os.path.join(FIXTURES, "large", "island.json.gz"), "rt", encoding="utf-8") as f:
            st = json.load(f)
        self.assertValid(st, ISLAND, "large island")
        self.assertGreaterEqual(len(st["events"]), 20000)
        self.assertGreaterEqual(len(st["nodes"]), 1000)

    @needs("tests/fixtures/poc/notebooks")
    def test_fixture_notebooks_are_nbformat4(self):
        d = os.path.join(FIXTURES, "poc", "notebooks")
        for f in sorted(os.listdir(d)):
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                nb = json.load(fh)
            self.assertEqual(nb["nbformat"], 4, f)
            self.assertEqual(nb["cells"][-1]["source"], ["wf_report()"], f)

    def test_demo_written_by_wf_under_test(self):
        work = build_demo()
        for e in ledger_events(work):
            self.assertValid(e, LEDGER, "demo ledger seq %d" % e["seq"])
        self.assertValid(state(work), ISLAND, "demo island")

    def test_jsonschema_agrees_when_installed(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed; the stdlib checker is the reference")
        jsonschema.Draft202012Validator.check_schema(LEDGER)
        jsonschema.Draft202012Validator.check_schema(ISLAND)
        work = build_demo()
        for e in ledger_events(work):
            jsonschema.validate(e, LEDGER)
        jsonschema.validate(state(work), ISLAND)


class Membership(unittest.TestCase):
    """alive intervals of the full ledger == current in derive() of every prefix (the replay rule)."""

    def check_ledger(self, ev, step=1):
        try:
            from wf.derive import derive
        except ImportError:
            self.skipTest("needs the wf package importable (WF_CMD=pkg)")
        full = derive(ev)
        for i in range(1, len(ev) + 1, step):
            k = ev[i - 1]["seq"]
            pre = derive(ev[:i])
            for key, n in pre["nodes"].items():
                self.assertEqual(n["current"], inside(full["nodes"][key]["alive"], k), "node %s at seq %d" % (n["name"], k))
            for c in pre["claims"]:
                fc = next(x for x in full["claims"] if x["name"] == c["name"])
                self.assertEqual(c["live"], inside(fc["alive"], k), "claim %s at seq %d" % (c["name"], k))
        for n in full["nodes"].values():
            if n["superseded_by"]:
                self.assertFalse(n["current"])
                self.assertEqual(full["nodes"][n["superseded_by"]]["name"], n["name"])

    @needs("tests/fixtures/poc/ledger.jsonl")
    def test_poc_ledger_every_position(self):
        self.check_ledger(read_jsonl(os.path.join(FIXTURES, "poc", "ledger.jsonl")))

    def test_demo_ledger_sampled(self):
        self.check_ledger(ledger_events(build_demo()), step=7)


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

### `tests/test_export_scenarios.py`

<!-- wf:file tests/test_export_scenarios.py -->
````python
"""S34 to S36, and the notebook side of S6 to S8: exported notebooks (plan 4.10 and 11, contracts/README.md section 10).

An exported notebook runs with no agent and without wf, and says for each result whether it matches the recorded
run (I12). Every notebook these tests export is validated with nbformat; several run in a Jupyter kernel (nbclient),
the others in plain Python (tests/run_ipynb.py). S36 drives the monitor's Export view in headless Chromium through a
small Node + Playwright script written to a temp file, and compares the page's notebook with the CLI's.

Run: python -m unittest tests.test_export_scenarios
"""
import json, os, shutil, subprocess, unittest, warnings

from tests.helpers import build_demo, copy_demo, edit, ledger_events, run_notebook, state, tmpdir, wf

try:
    with warnings.catch_warnings():  # jupyter_core warns about its platformdirs migration on import
        warnings.simplefilter("ignore", DeprecationWarning)
        import nbformat
        from nbclient import NotebookClient
    NB_SKIP = None
except ImportError as _ex:
    NB_SKIP = "export tests need nbformat and nbclient (with ipykernel): %s" % _ex

DATA_LINE = "_WF.update(json.loads("
BANNER = "What-if run: overrides are active"

# A small script for S35: a scratch cell that binds a name a later cell uses, a cell that binds a name where name
# analysis cannot see it (globals()), a registering cell nothing depends on by name, a by-reference input, and an
# unrelated result that the claim's slice leaves out.
S35_SCRIPT = '''# %% setup
import json, os, random

class Box:
    def __init__(self, v):
        self.v = v

DATA = {data!r}

# %% registries
register_digester(Box, lambda b: {{"type": "box", "v": b.v}})
register_serializer(Box, lambda b: json.dumps(b.v).encode(), lambda s: Box(json.loads(s)))

# %% load
def count_rows(path):
    with open(path) as f:
        return {{"rows": sum(1 for _ in f)}}

src = ref(DATA, lambda p: str(os.path.getsize(p)), name="data")
rows = step(count_rows, src)

# %% a quick look, which also fixes the cut
print(rows.d)
cut = 3

# %% settings, bound where name analysis cannot see
SETTINGS = {{"scale": 10}}
globals().update(SETTINGS)

# %% unrelated
def noise():
    return {{"x": random.random()}}

other = step(noise)

# %% box it
def boxed(r, cut, scale):
    return Box((r["rows"] - cut) * scale)

b = step(boxed, rows, cut=cut, scale=scale)

# %% claim
claim("box_size", "The box holds {{b.v}}.", b=b)
'''

# S36's own project, run once with --set: every notebook of it starts from a recorded override; one slice holds a
# cell that imports wf itself, another a cell that imports a module from the script's folder.
S36_SCRIPT = '''# %% setup
k = decide("k", 3, why="the window")

# %% base
def base(n):
    return {"rows": n, "v": n}

b = step(base, k, name="base")
claim("plain", "base holds {r.v}", r=b)

# %% local module
import s36_helper

def twice(r):
    return {"rows": r["rows"], "v": s36_helper.twice(r["v"])}

t = step(twice, b, name="twice")
claim("local_module", "twice is {r.v}", r=t)

# %% with wf
from wf import *

def grow(r):
    return {"rows": r["rows"], "v": r["v"] + 1}

g = step(grow, b, name="grow")
claim("wf_import", "grow is {r.v}", r=g)
'''

# Appended to a copy of the demo for S34: unseeded randomness, reproducible only with the seed the run recorded.
JITTER_CELL = '''
# %% jitter
import random

def jitter(teams):
    return {"r": random.random(), "n": float(np.random.rand()), "teams": len(teams)}

jit = step(jitter, teams)
'''

# S36: open the page, optionally set an override in the Decisions view, read the Export view's notebook per target.
PAGE_JS = r"""'use strict';
const fs = require('fs');
const {chromium} = require(process.env.WF_PLAYWRIGHT);
(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const out = {pages: [], errors: []};
  const browser = await chromium.launch({headless: true});
  try {
    for (const pg of job.pages) {
      const page = await browser.newPage(), got = [];
      page.on('pageerror', e => out.errors.push(String(e)));
      page.on('console', m => { if (m.type() === 'error') out.errors.push(m.text()); });
      await page.goto(pg.url, {waitUntil: 'load'});
      await page.waitForFunction(() => window.__wfReady !== undefined, null, {timeout: 20000});
      const show = async v => {
        await page.evaluate(h => { location.hash = '#' + h; }, v);
        await page.waitForFunction(h => !document.getElementById('v-' + h).hidden, v);
      };
      for (const t of pg.targets) {
        if (t.override) {
          await show('decisions');
          await page.locator('#decisions-list textarea[data-ov="' + t.override.name + '"]').fill(t.override.json);
          await page.locator('#decisions-list [data-ovset="' + t.override.name + '"]').click();
        }
        await show('export');
        await page.selectOption('#ex-target', t.target);
        got.push({target: t.target, selected: await page.locator('#ex-target').inputValue(),
                  text: await page.locator('#ex-text').inputValue()});
      }
      out.pages.push(got);
      await page.close();
    }
  } catch (e) { out.error = String(e && e.stack || e); }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})();
"""


def _node():
    for c in (os.environ.get("WF_NODE"), shutil.which("node"), os.path.expanduser("~/.local/node/bin/node")):
        if c and os.path.exists(c):
            return c
    return None


def _playwright(node):
    cands = [os.environ.get("WF_PLAYWRIGHT")]
    if node:
        cands.append(os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(node))), "lib", "node_modules", "playwright"))
    for c in cands:
        if c and os.path.exists(os.path.join(c, "package.json")):
            return c
    return None


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _payload(src):
    """The data line's payload: json.loads of its string literal."""
    assert src.startswith(DATA_LINE) and src.endswith("))"), src[:80]
    return json.loads(json.loads(src[len(DATA_LINE):-2]))


def _jupyter(nb_json, extra=None):
    """Run a notebook in a Jupyter kernel (nbclient); return everything it printed to stdout."""
    nb = nbformat.reads(json.dumps(nb_json), as_version=4)
    if extra:
        nb.cells.append(nbformat.v4.new_code_cell(extra))
    NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": tmpdir("jk")}}).execute()
    return "".join(o.get("text", "") for c in nb.cells for o in c.get("outputs", [])
                   if o.get("output_type") == "stream" and o.get("name") == "stdout")


@unittest.skipIf(NB_SKIP, NB_SKIP)
class ExportScenarios(unittest.TestCase):
    _s35 = None

    @classmethod
    def s35(cls):
        """The S35 project after one run: (folder, exit code, run report). Built once; treat it as read-only."""
        if cls._s35 is None:
            d = tmpdir("s35")
            data = os.path.join(d, "rows.txt")
            with open(data, "w", encoding="utf-8") as f:
                f.write("".join("row %d\n" % i for i in range(10)))
            with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
                f.write(S35_SCRIPT.format(data=data))
            cls._s35 = (d,) + wf(d, "exec", "analysis.py")
        return cls._s35

    @staticmethod
    def s36_project():
        """S36_SCRIPT beside its helper module, run with --set k=5 (so the run records an override)."""
        d = tmpdir("s36p")
        with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
            f.write(S36_SCRIPT)
        with open(os.path.join(d, "s36_helper.py"), "w", encoding="utf-8") as f:
            f.write("def twice(x):\n    return 2 * x\n")
        return (d,) + wf(d, "exec", "analysis.py", "--set", "k=5")

    def export(self, d, target, *sets):
        """`wf export` one target; the notebook must validate with nbformat. Returns (path, notebook)."""
        p = os.path.join(tmpdir("nb"), "rerun.ipynb")
        args = ["export", "analysis.py", "--target", target, "-o", p]
        for s in sets:
            args += ["--set", s]
        rc, out = wf(d, *args)
        self.assertEqual(rc, 0, out)
        nbformat.validate(nbformat.read(p, as_version=4))
        return p, _load(p)

    def assertS36Equal(self, page, cli, what):
        """contracts/README.md section 10, S36: same cells and types; equal sources as joined strings, except the
        data line, whose payload is compared after parsing. The source lists themselves must agree as well."""
        self.assertEqual(len(page["cells"]), len(cli["cells"]), what)
        for i, (a, b) in enumerate(zip(page["cells"], cli["cells"])):
            self.assertEqual(a["cell_type"], b["cell_type"], "%s, cell %d" % (what, i))
            sa, sb = "".join(a["source"]), "".join(b["source"])
            if sa.startswith(DATA_LINE):
                self.assertEqual(i, 2, what)
                self.assertEqual(_payload(sa), _payload(sb), "%s: payload" % what)
            else:
                self.assertEqual(sa, sb, "%s, cell %d" % (what, i))
                self.assertEqual(a["source"], b["source"], "%s, cell %d: line split" % (what, i))
        self.assertEqual({k: v for k, v in page.items() if k != "cells"}, {k: v for k, v in cli.items() if k != "cells"}, what)

    def test_S06_S07_S08_notebooks_reproduce_slice_and_what_if(self):
        work = build_demo()
        p6, nb = self.export(work, "effect")
        rc, out = run_notebook(p6)
        self.assertEqual(rc, 0, out[-2000:])
        self.assertIn("15 of 15 results match the recorded run.", out)          # S6
        p7, nb7 = self.export(work, "est_naive")
        rc, out7 = run_notebook(p7)
        self.assertEqual(rc, 0, out7[-2000:])
        self.assertEqual((len(nb["cells"]), len(nb7["cells"])), (14, 11))        # S7: plan section 7
        self.assertIn("13 of 13 results match the recorded run.", out7)
        # S8 in the notebook: override spec; the two results downstream differ; the banner sits above checks and claims
        _, nb8 = self.export(work, "effect", 'spec="adj_headcount"')
        md = "".join(nb8["cells"][0]["source"])
        self.assertIn('**Overrides in effect:** `{"spec":"adj_headcount"}`. Results downstream of them are expected to differ, '
                      "and the claims keep their original wording.\n", md)
        self.assertEqual(_payload("".join(nb8["cells"][2]["source"]))["overrides"], {"spec": "adj_headcount"})
        lines = _jupyter(nb8).splitlines()
        self.assertIn("13 of 15 results match the recorded run.", lines)
        self.assertEqual({l.split()[0] for l in lines if l.endswith(" differs")}, {"placebo_test", "confirm"})
        for head in ("Checks", "Claims"):
            i = lines.index(head)
            self.assertTrue(lines[i - 2].startswith(BANNER), "no what-if banner directly above %s:\n%s" % (head, "\n".join(lines)))
        self.assertLess(lines.index("13 of 15 results match the recorded run."), lines.index("Checks"))
        self.assertIn("n/a  holdout_used_once", "\n".join(lines))

    def test_S34_whole_script_notebook_gives_the_cold_run_hashes(self):
        d = copy_demo()
        edit(d, lambda s: s + JITTER_CELL)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        _, nb = self.export(d, "*")
        cells = state(d)["cells"]
        self.assertEqual(len(nb["cells"]), len(cells) + 4)
        self.assertEqual(nb["cells"][0]["source"][4], "This notebook holds all %d of the script's cells. It needs no agent and "
                         "no wf install. Run all cells; the last one compares every result with the recorded run.\n" % len(cells))
        rc, out = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 0, out)
        evs = ledger_events(d)
        last = max(e["run"] for e in evs)
        cold = {(e["name"], e["occ"]): e["out"] for e in evs if e["t"] == "verify" and e["run"] == last}
        printed = _jupyter(nb, 'print("WF_LOG " + json.dumps(_WF["log"]))')
        log = json.loads([l for l in printed.splitlines() if l.startswith("WF_LOG ")][0][7:])
        self.assertEqual(len(cold), 16)
        self.assertEqual({(r["name"], r["occ"]): r["out"] for r in log}, cold)
        self.assertEqual({r["status"] for r in log}, {"identical"})
        self.assertIn("16 of 16 results match the recorded run.", printed)

    def test_S35_slice_includes_scratch_binders_warned_and_registering_cells(self):
        d, rc, out = self.s35()
        self.assertEqual(rc, 0, out)
        self.assertIn("globals() can read or bind names that name analysis cannot see", out)
        cells = state(d)["cells"]
        titles = [c["title"] for c in cells]
        p, nb = self.export(d, "box_size")
        got = [c["source"][0][len("# %% "):].rstrip("\n") for c in nb["cells"][3:-1]]
        self.assertEqual(got, [t for t in titles if t != "unrelated"])
        self.assertEqual(nb["cells"][0]["source"][4],
                         "This notebook holds 7 of the script's 8 cells: the ones `box_size` depends on. ")
        self.assertEqual([x["seed"] for x in _payload("".join(nb["cells"][2]["source"]))["expected"]["boxed"]],
                         [e["seed"] for e in ledger_events(d) if e["t"] == "step" and e["name"] == "boxed"])
        rc, out = run_notebook(p)
        self.assertEqual(rc, 0, out[-2000:])
        self.assertIn("2 of 2 results match the recorded run.", out)
        self.assertIn("box_size: The box holds 70.", out)
        printed = _jupyter(nb)
        self.assertIn("2 of 2 results match the recorded run.", printed)
        # the unrelated result's own notebook: the registering and the warned cell come along, the rest stays out
        _, nb2 = self.export(d, "other")
        self.assertEqual([c["source"][0][len("# %% "):].rstrip("\n") for c in nb2["cells"][3:-1]],
                         ["setup", "registries", "settings, bound where name analysis cannot see", "unrelated"])
        # export refuses only a target that is not a live claim or a current result
        rc, out = wf(d, "export", "analysis.py", "--target", "nosuch", "-o", os.path.join(tmpdir("nb"), "x.ipynb"))
        self.assertEqual(rc, 1, out)
        self.assertIn("'nosuch' is not a live claim or a current result", out)

    def test_S36_page_and_cli_notebooks_are_equal(self):
        node = _node()
        pw = _playwright(node)
        if not (node and pw):
            self.skipTest("S36 needs Node and Playwright (set WF_NODE and WF_PLAYWRIGHT)")
        demo = copy_demo()
        rc, out = wf(demo, "view", "analysis.py")
        self.assertEqual(rc, 0, out)
        s35, rc, out = self.s35()
        self.assertEqual(rc, 0, out)
        p36, rc, out = self.s36_project()
        self.assertEqual(rc, 0, out)
        key = lambda d, name: [n for n in state(d)["nodes"].values() if n["name"] == name and n["current"]][0]["key"]
        # (folder, page target, CLI target, CLI --set): a claim, a result, the whole script, an override set in the
        # Decisions view; on the S35 project, slices with a registering and a warned cell; on S36's own project
        # (recorded with --set), a slice with only the recorded override, one with a cell that imports wf, and one
        # with a cell that imports a module beside the script
        cases = [(demo, {"target": "*"}, "*", ()), (demo, {"target": "claim:effect"}, "effect", ()),
                 (demo, {"target": key(demo, "est_naive")}, "est_naive", ()),
                 (demo, {"target": "claim:effect", "override": {"name": "spec", "json": '"adj_headcount"'}}, "effect",
                  ('spec="adj_headcount"',)),
                 (s35, {"target": "claim:box_size"}, "box_size", ()), (s35, {"target": key(s35, "noise")}, "other", ()),
                 (p36, {"target": "claim:plain"}, "plain", ()), (p36, {"target": "claim:wf_import"}, "wf_import", ()),
                 (p36, {"target": "claim:local_module"}, "local_module", ())]
        folders = [demo, s35, p36]
        isl = state(p36)  # the island carries the texts Python derives, and the page copies them (section 10)
        self.assertEqual(isl["export"]["lines"]["recorded"],
                         "**Recorded with overrides:** `{\"k\":5}`. The notebook starts from them, as the recorded run did.\n")
        self.assertIn("%s", isl["export"]["lines"]["files"])
        self.assertEqual([("nb_src" in c, c.get("local")) for c in isl["cells"]],
                         [(False, None), (False, None), (False, ["s36_helper.py"]), (True, None)])
        job_dir = tmpdir("s36")
        js, job = os.path.join(job_dir, "page_notebooks.js"), os.path.join(job_dir, "job.json")
        with open(js, "w", encoding="utf-8") as f:
            f.write(PAGE_JS)
        with open(job, "w", encoding="utf-8") as f:
            json.dump({"pages": [{"url": "file://" + os.path.join(d, "monitor.html"), "targets": [c[1] for c in cases if c[0] == d]}
                                 for d in folders]}, f)
        r = subprocess.run([node, js, job], capture_output=True, text=True, timeout=300, env=dict(os.environ, WF_PLAYWRIGHT=pw))
        res = json.loads(r.stdout or "{}")
        self.assertNotIn("error", res, res.get("error") or r.stderr[-2000:])
        self.assertEqual(res["errors"], [])
        got = [g for pg in res["pages"] for g in pg]
        self.assertEqual(len(got), len(cases))
        for (d, t, ct, sets), g in zip(cases, got):
            what = "target %s%s" % (t["target"], " with an override" if sets else "")
            self.assertEqual(g["selected"], t["target"], what)
            nbformat.validate(nbformat.reads(g["text"], as_version=4))
            _, cli_nb = self.export(d, ct, *sets)
            self.assertS36Equal(json.loads(g["text"]), cli_nb, what)
        self.assertIn("**Overrides in effect:**", "".join(json.loads(got[3]["text"])["cells"][0]["source"]))
        md = lambda g: "".join(json.loads(g["text"])["cells"][0]["source"])
        code = lambda g: "".join("".join(c["source"]) for c in json.loads(g["text"])["cells"][3:])
        plain, wfi, loc = got[6:9]
        for g in (plain, wfi, loc):
            self.assertIn("**Recorded with overrides:** `{\"k\":5}`", md(g))
            self.assertNotIn("**Overrides in effect:**", md(g))
        self.assertNotIn("from wf import", code(plain) + code(loc))
        self.assertNotIn("needs beside it", md(plain) + md(wfi))
        self.assertIn("\n# from wf import *  (not needed: this notebook defines the wf verbs itself", code(wfi))
        self.assertNotIn("\nfrom wf import", code(wfi))
        self.assertIn("**Files this notebook needs beside it:** `s36_helper.py`. The script imports them", md(loc))


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

### `tests/test_hardening.py`

<!-- wf:file tests/test_hardening.py -->
````python
"""A2: the kernel after the adversarial verification of phases 1 and 2. One test per hardening item, each
reproducing the verifier's attack end to end through the CLI and asserting the rule (contracts/README.md).

Run: python -m unittest tests.test_hardening
"""
import json, os, re, shutil, subprocess, sys, unittest

from tests.helpers import ROOT, ledger_events, run_notebook, state, tmpdir, wf, wf_command, wf_env
from tests.schemacheck import errors

LEDGER = json.load(open(os.path.join(ROOT, "contracts", "ledger.schema.json")))
ISLAND = json.load(open(os.path.join(ROOT, "contracts", "island.schema.json")))
# the kernel's own _log, from the script: what a script that tries to write the ledger itself would reach
LOG = 'import sys\n_log = getattr(sys.modules.get("wf.ledger"), "_log", None) or sys.modules["wf"]._log\n'


def write(d, name, text):
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def project(text, name="analysis.py"):
    d = tmpdir("a2")
    write(d, name, text)
    return d


def computed(d, run=None):
    ev = ledger_events(d)
    run = max(e["run"] for e in ev) if run is None else run
    return sorted(e["name"] for e in ev if e["t"] == "step" and e["run"] == run and not e.get("cached"))


def checks(d):
    return {c["name"]: c for c in state(d)["checks"]}


class Hardening(unittest.TestCase):
    def assertLedgerValid(self, d):
        for e in ledger_events(d):
            self.assertEqual(errors(e, LEDGER), [], "event %s" % e)

    def assertClean(self, out):
        self.assertNotIn("Traceback", out)

    # 1 --------------------------------------------------------------------------------------------------------------
    def test_01_apply_writes_each_form_as_the_composer_does(self):
        d = project('''# %% data
def load():
    return {"rows": 5, "nulls": 0, "max_smd": 0.05}


raw = step(load)
res = {"k": step(load, name="load2")}
x = [step(load, name="load3")]
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        script = os.path.join(d, "analysis.py")
        before = read(script)
        # (check, the line the monitor's composer writes for it: TPL in wf/monitor.template.html)
        forms = [({"form": "rows", "name": "c_rows", "on": "raw", "n": 3}, 'check("c_rows", raw, lambda d: d["rows"] >= 3)'),
                 ({"form": "nulls", "name": "c_nulls", "on": "res[k]"}, 'check("c_nulls", res["k"], lambda d: d["nulls"] == 0)'),
                 ({"form": "field", "name": "c_field", "on": "x[0]", "field": "max_smd", "op": "<", "value": "0.1"},
                  'check("c_field", x[0], lambda d: d["max_smd"] < 0.1)'),
                 ({"form": "keep", "name": "c_keep", "on": "raw", "other": "res[k]"}, 'check_rows("c_keep", raw, res["k"])'),
                 ({"form": "budget", "name": "c_budget", "on": "raw"}, 'check_budget("c_budget", raw)'),
                 ({"form": "notfrom", "name": "c_notfrom", "on": "raw", "other": "x[0]"},
                  'check_lineage("c_notfrom", raw, must_not=[x[0]])'),
                 ({"form": "from", "name": "c_from", "on": "raw", "fn": "load"}, 'check_lineage("c_from", raw, must=["load"])'),
                 ({"form": "reviewed", "name": "c_reviewed", "on": "raw"}, 'check_reviewed("c_reviewed", raw)'),
                 ({"form": "conf", "name": "c_conf", "on": "raw"}, 'check_confirmatory("c_conf", raw)')]
        cks, want = [c for c, _ in forms], [line for _, line in forms]
        for c, line in forms:  # with blocking, as the composer does it: ", blocking=True" before the last parenthesis
            cks.append(dict(c, name=c["name"] + "_b", blocking=True))
            want.append(line.replace('"%s"' % c["name"], '"%s_b"' % c["name"])[:-1] + ", blocking=True)")
        rc, out = wf(d, "apply", "analysis.py", patch_file(state(d)["meta"]["script_sha"], cks))
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(script), before + "\n\n# %% checks added from the monitor\n" + "\n".join(want) + "\n")
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        ck = {n: c for n, c in checks(d).items() if n.startswith("c_")}
        self.assertEqual(len(ck), 18)
        self.assertEqual(sorted(n for n in ck if ck[n]["ok"] and not n.endswith("_b")),
                         ["c_budget", "c_field", "c_keep", "c_notfrom", "c_nulls", "c_rows"])
        self.assertTrue(all(ck[n]["blocking"] == n.endswith("_b") for n in ck))

    # 2 --------------------------------------------------------------------------------------------------------------
    def test_02_same_named_checks_and_claims_are_numbered(self):
        d = project('''# %% tables
def mk(n):
    return {"rows": n}


ts = [step(mk, n=n, name="t%d" % n) for n in (3, 0, 2)]
for t in ts:
    check("nonempty", t, lambda d: d["rows"] > 0, blocking=True)
for t in ts:
    claim("size", "{t.rows} rows", t=t)
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL check nonempty#2", out)
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
        ck = checks(d)
        self.assertEqual([(n, ck[n]["ok"]) for n in ("nonempty", "nonempty#2", "nonempty#3")],
                         [("nonempty", True), ("nonempty#2", False), ("nonempty#3", True)])
        self.assertEqual(sorted(c["name"] for c in state(d)["claims"]), ["size", "size#2", "size#3"])
        rc, out = wf(d, "exec", "analysis.py")  # the same names on an unchanged rerun: nothing new to say
        self.assertEqual(rc, 0, out)
        self.assertLessEqual(len(out.strip().splitlines()), 4, out)
        self.assertEqual(sorted(checks(d)), ["nonempty", "nonempty#2", "nonempty#3"])
        self.assertLedgerValid(d)

    # 3 --------------------------------------------------------------------------------------------------------------
    def test_03_one_bad_call_never_breaks_the_commands(self):
        d = project('''# %% data
def mk():
    return {"v": 1}


raw = step(mk)
r2 = step(mk, name=7)
dd = decide(5, {"a": 1})

# %% checks
check("c_empty", [], lambda: True)
check(3, raw, lambda d: d["v"] == 1)
check("c_raises", raw, lambda d: d["missing"] > 0, blocking=True)
check_rows("c_rows", raw, raw)
check("c_scratch", [1, 2], lambda a, b: True)
check_lineage("c_lin", raw, must_not=raw)
check_lineage("c_lin_bad", raw, must_not=[1])
check("c_kind", raw, lambda d: True, kind="vibes")
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertLedgerValid(d)
        ck = checks(d)
        self.assertIn("empty", ck["c_empty"]["detail"])
        self.assertEqual(ck["c_empty"]["on"], ["0" * 32])
        self.assertTrue(ck["3"]["ok"])
        self.assertFalse(ck["c_raises"]["ok"])
        self.assertIn("KeyError", ck["c_raises"]["detail"])
        self.assertIn("row count", ck["c_rows"]["detail"])
        self.assertIn("on[0] is a int, not a recorded result", ck["c_scratch"]["detail"])
        self.assertTrue(ck["c_lin"]["ok"])
        self.assertIn("must_not[0] is a int", ck["c_lin_bad"]["detail"])
        self.assertEqual(ck["c_kind"]["kind"], "contract")
        names = {n["name"] for n in state(d)["nodes"].values()}
        self.assertTrue({"7", "5"} <= names, names)
        # a claim with no result, or of an unknown kind, stops at the call and writes nothing
        for bad, why in (('claim("x", "no numbers here")', "cites no recorded result"),
                         ('claim("y", "{r.v}", kind="boast", r=raw)', "kind must be one of")):
            with open(os.path.join(d, "analysis.py"), "a") as f:
                f.write("\n# %% claim\n" + bad + "\n")
            n0 = len(ledger_events(d))
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual(rc, 1, out)
            self.assertIn(why, out)
            self.assertFalse([e for e in ledger_events(d)[n0:] if e["t"] == "claim"])
            write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace("\n# %% claim\n" + bad + "\n", ""))
        # events an older build wrote for such calls: every command still reads the ledger
        ev = ledger_events(d)
        s, r = ev[-1]["seq"], ev[-1]["run"]
        old = [{"seq": s + 1, "t": "check", "run": r, "ts": 1.0, "name": 9, "on": [], "ok": False, "kind": "contract",
                "blocking": True, "src": "x", "ident": "ab" * 16},
               {"seq": s + 2, "t": "claim", "run": r, "ts": 1.0, "name": 4, "kind": "boast", "template": "t", "text": "t",
                "parts": [{"t": "t"}], "primary": None, "evidence": [], "ident": "cd" * 16},
               {"seq": s + 3, "t": "decide", "run": r, "ts": 1.0, "key": "ef" * 16, "name": 11, "value": 1,
                "digest": {"type": "scalar", "value": 1}, "out": "12" * 16}]
        with open(os.path.join(d, ".wf", "ledger.jsonl"), "a") as f:
            f.write("".join(json.dumps(e) + "\n" for e in old))
        for cmd in (["status", "analysis.py"], ["view", "analysis.py"], ["log", "analysis.py"], ["submit", "analysis.py"],
                    ["export", "analysis.py", "--target", "*", "-o", os.path.join(tmpdir("nb"), "x.ipynb")]):
            rc, out = wf(d, *cmd)
            self.assertClean(out)
            if cmd[0] == "export":  # A3: the last run ran the claim cell that was removed since, so export says rerun
                self.assertEqual(rc, 1, out)
                self.assertIn("the script lost cells since the last run: rerun it before exporting", out)
                continue
            self.assertIn(rc, (0, 2), " ".join(cmd) + "\n" + out)
        self.assertEqual(errors(state(d), ISLAND), [])
        self.assertTrue(any("normalised" in x for x in state(d)["integrity"]))

    # 4 --------------------------------------------------------------------------------------------------------------
    def test_04_claims_take_only_issued_handles_and_the_recorded_digest(self):
        d = project('''# %% data
def mk():
    return {"mean": 1.5}


raw = step(mk)

# %% forgeries
fake = Handle(raw.key, "fake", "step", raw.out, {"type": "record", "value": {"mean": 99}})


class H2(Handle):
    pass


sub = H2(raw.key, "sub", "step", raw.out, {"type": "record", "value": {"mean": 99}})
refused = []
for h in (fake, sub):
    for call in (lambda: claim("forged", "mean {r.mean}", r=h), lambda: step(lambda x: x, h, name="forged_step")):
        try:
            call()
        except Exception:
            refused.append(1)
print("refused", len(refused))
check("forged_check", fake, lambda d: True)
raw.d["mean"] = 99
raw.digest["value"]["mean"] = 99
claim("real", "the mean is {r.mean}", r=raw)
claim("handwritten", "the mean is {r.mean} for 95% of rows", r=raw)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertLedgerValid(d)
        ev = ledger_events(d)
        self.assertIn("refused 4", [e for e in ev if e["t"] == "cell" and e["i"] == 1][0]["stdout"])
        self.assertFalse([e for e in ev if e.get("name") in ("forged", "forged_step")])
        self.assertFalse(checks(d)["forged_check"]["ok"])
        cl = {c["name"]: c for c in state(d)["claims"]}
        self.assertEqual(cl["real"]["text"], "the mean is 1.5")
        hw = [e for e in ev if e["t"] == "claim" and e["name"] == "handwritten"][0]
        self.assertIn("95%", hw["warnings"][0])
        self.assertEqual(out.count("by hand"), 1)
        # a claim an older kernel recorded from a forged handle: its citation is dropped, and every command still works
        s = ev[-1]["seq"]
        with open(os.path.join(d, ".wf", "ledger.jsonl"), "a") as f:
            f.write(json.dumps({"seq": s + 1, "t": "claim", "run": 1, "ts": 1.0, "cell": 1, "name": "forged", "kind": "finding",
                                "template": "m {f.mean}", "text": "m 99", "primary": "ab" * 16, "evidence": ["ab" * 16],
                                "parts": [{"t": "m "}, {"t": "99", "ref": "f", "path": "mean", "key": "ab" * 16}],
                                "ident": "cd" * 16}) + "\n")
        for cmd in (["view", "analysis.py"], ["why", "analysis.py", "forged"], ["status", "analysis.py"]):
            rc, out = wf(d, *cmd)
            self.assertEqual(rc, 0, out)
            self.assertClean(out)
        self.assertIn("the citation is dropped", out)

    # 5 --------------------------------------------------------------------------------------------------------------
    def test_05_decide_passes_what_the_ledger_records(self):
        d = project('''# %% plan
v = {"k": 1, 3: "x"}
plan = decide("plan", v)
v["k"] = 2


def use(p):
    return {"k": p["k"], "keys": sorted(p)}


u = step(use, plan)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        ev = ledger_events(d)
        self.assertEqual([e["value"] for e in ev if e["t"] == "decide"], [{"k": 1, "3": "x"}])
        self.assertEqual([e["digest"]["value"] for e in ev if e["t"] == "step"], [{"k": 1, "keys": ["3", "k"]}])

    # 6 --------------------------------------------------------------------------------------------------------------
    def test_06_overrides_take_the_scripts_numeric_type(self):
        d = project('''# %% choices
q = decide("q", 0.5)
n = decide("n", 3)
flag = decide("flag", True)


def show(q, n, flag):
    return {"q": q, "qt": type(q).__name__, "n": n, "nt": type(n).__name__, "ft": type(flag).__name__}


s = step(show, q, n, flag)
claim("shown", "q is {s.q}", s=s)
''')
        rc, out = wf(d, "exec", "analysis.py", "--set", "q=1", "--set", "n=2.0", "--set", "flag=1")
        self.assertEqual(rc, 0, out)
        v = [e for e in ledger_events(d) if e["t"] == "step"][-1]["digest"]["value"]
        self.assertEqual((v["q"], v["qt"], v["n"], v["nt"], v["ft"]), (1.0, "float", 2, "int", "int"))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        p = os.path.join(tmpdir("nb"), "o.ipynb")
        for sets in (("q=1.0", "n=2"), ("q=1", "n=2.0")):  # the page cannot tell 1 from 1.0: both give one notebook line
            rc, out = wf(d, "export", "analysis.py", "--target", "shown", "-o", p, "--set", sets[0], "--set", sets[1])
            self.assertEqual(rc, 0, out)
            md = "".join(json.loads(read(p))["cells"][0]["source"])
            self.assertIn('**Overrides in effect:** `{"q":1,"n":2}`', md)
            rc, out = run_notebook(p)
            self.assertEqual(rc, 0, out)
            self.assertIn("decision q overridden -> 1.0", out)
            self.assertIn("decision n overridden -> 2\n", out)
        rc, out = wf(d, "export", "analysis.py", "--target", "shown", "-o", p, "--set", "q=1e-07", "--set", "n=1e21")
        self.assertIn('`{"q":1e-7,"n":1e+21}`', "".join(json.loads(read(p))["cells"][0]["source"]))

    # 7 --------------------------------------------------------------------------------------------------------------
    def test_07_a_warned_look_cell_is_never_skipped(self):
        d = project('''# %% a
X0 = 1

# %% bind where name analysis cannot see
globals()["Y"] = 5

# %% use


def f(y):
    return {"y": y}


r = step(f, Y)
''')
        for _ in range(2):
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual(rc, 0, out)
        self.assertEqual(state(d)["cells"][1]["kind"], "look")

    # 8 --------------------------------------------------------------------------------------------------------------
    def test_08_fingerprints_see_defaults_closures_partials_methods_data_and_sets(self):
        d = project('''# %% steps
import functools
import numpy as np

SCALE = np.array([1.0, 2.0])
SET = {"alpha", "beta", "gamma", "delta"}


def base(x, k=2):
    return {"v": float((SCALE * x).sum()) * k}


def make(m):
    def inner(x):
        return {"v": x * m}
    return inner


class Model:
    def __init__(self, w):
        self.w = w

    def run(self, x):
        return {"v": x * self.w}


def size(s):
    return {"n": len(s)}


r1 = step(base, 1)
r2 = step(make(3), 2, name="closure")
r3 = step(functools.partial(base, k=5), 1, name="partial")
r4 = step(Model(4).run, 1, name="method")
r5 = step(size, SET, name="setparam")
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        self.assertEqual(computed(d), ["base", "closure", "method", "partial", "setparam"])
        rc, out = wf(d, "exec", "analysis.py")  # another process, another string hash seed: the set gives the same key
        self.assertEqual((rc, computed(d)), (0, []), out)
        for old, new, want in (("[1.0, 2.0]", "[1.0, 3.0]", ["base", "partial"]), ("k=2)", "k=3)", ["base", "partial"]),
                               ("make(3)", "make(4)", ["closure"]), ("Model(4)", "Model(5)", ["method"])):
            write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace(old, new))
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual((rc, computed(d)), (0, want), old + " -> " + new + "\n" + out)
        # a module outside the script's folder that is not an installed package: edits to it are not seen, so say so
        ext = tmpdir("ext")
        write(ext, "extmod.py", "def f(x):\n    return x + 1\n")
        d2 = project('''# %% external
import sys
sys.path.insert(0, %r)
import extmod


def g(x):
    return {"v": extmod.f(x)}


r = step(g, 1)
''' % ext)
        rc, out = wf(d2, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("module extmod (%s" % os.path.join(ext, "extmod.py"), out)
        self.assertIn("outside the script's folder",
                      " ".join(sum([e.get("warnings") or [] for e in ledger_events(d2) if e["t"] == "step"], [])))

    # 9 --------------------------------------------------------------------------------------------------------------
    def test_09_a_handle_read_through_a_global_is_an_input(self):
        d = project('''# %% holdout
def split():
    return {"mean": 2.0}


hold = step(split, protect=True, budget=1)

# %% uses


def use():
    return {"m": hold.value["mean"]}


def use2():
    return {"m": hold.value["mean"] * 2}


u = step(use)
u2 = step(use2)
check_budget("budget", hold)
check_lineage("not_from_holdout", u, must_not=[hold])
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("use reads split through the global hold; pass it to the step as an argument instead", out)
        ev = ledger_events(d)
        hk = [e["key"] for e in ev if e["t"] == "step" and e["name"] == "split"][0]
        use = [e for e in ev if e["t"] == "step" and e["name"] == "use"][0]
        self.assertEqual(use["inputs"], [{"key": hk, "arg": "global:hold"}])
        self.assertFalse([e for e in ev if e["t"] == "peek"])
        ck = checks(d)
        self.assertFalse(ck["budget"]["ok"])
        self.assertEqual(ck["budget"]["detail"], "2 of 1 uses")
        self.assertFalse(ck["not_from_holdout"]["ok"])
        self.assertLedgerValid(d)

    # 10 -------------------------------------------------------------------------------------------------------------
    def test_10_submit_recomputes_the_gates_and_distrusts_written_events(self):
        script = '''# %% data
def mk():
    return {"v": 1}


raw = step(mk)
check_reviewed("reviewed", raw, blocking=True)
'''
        # a check event the script writes itself, saying the review passed
        d = project(script + LOG + '''_log("check", name="reviewed", on=[raw.key], ok=True, kind="review", blocking=True,
     src="reviewed(mk)", ident="ab" * 16, args={"helper": "check_reviewed"})
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("refused: check reviewed: the ledger records a pass, but recomputed from the ledger it fails", out)
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("no review recorded for this version", out)
        # a review the running script writes is ignored, and reported
        d = project(LOG + '''# %% data
def mk():
    return {"v": 1}


raw = step(mk)
_log("review", key=raw.key, name="mk", verdict="ok", by="the script")
check_reviewed("reviewed", raw, blocking=True)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertIn("written while run 1 was running", out)
        self.assertFalse(checks(d)["reviewed"]["ok"])
        self.assertEqual(state(d)["reviews"], [])
        self.assertTrue(any("not by wf review; it is ignored" in x for x in state(d)["integrity"]))
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
        # a pass appended to the ledger by hand; and a seq that goes backwards
        d = project(script)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        led = os.path.join(d, ".wf", "ledger.jsonl")
        ev = ledger_events(d)
        forged = dict([e for e in ev if e["t"] == "check"][0], seq=ev[-1]["seq"] + 1, ok=True)
        forged.pop("cached", None)
        with open(led, "a") as f:
            f.write(json.dumps(forged) + "\n")
        self.assertEqual(wf(d, "view", "analysis.py")[0], 0)
        self.assertTrue(checks(d)["reviewed"]["ok"])
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("the ledger records a pass, but recomputed from the ledger it fails", out)
        rc, out = wf(d, "review", "analysis.py", "mk", "--ok", "--by", "owner")
        rc, out = wf(d, "exec", "analysis.py")
        # A3 (contracts section 15): the forged pass is an event of run 1 after run 1's run_end, so the ledger stays
        # refused after later runs too (before A3 this submit passed once the gate held again)
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("of run 1 comes after that run's run_end", out)
        with open(led, "a") as f:
            f.write(json.dumps({"seq": 2, "t": "peek", "run": 1, "ts": 1.0, "key": forged["on"][0], "name": "mk"}) + "\n")
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("seq 2 follows seq", out)
        self.assertIn("seq 2 follows seq", wf(d, "status", "analysis.py")[1])

    # 11 -------------------------------------------------------------------------------------------------------------
    def test_11_big_integers_in_decisions_reach_the_page_exactly(self):
        d = project('''# %% ids
big = decide("big", {"id": 1152921504606847005, "small": 7})


def use(b):
    return {"id": b["id"]}


u = step(use, big)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        st = state(d)
        dec = [n for n in st["nodes"].values() if n["kind"] == "decision"][0]
        self.assertEqual(dec["value"], {"id": "1152921504606847005", "small": 7})
        self.assertEqual(st["decisions"][0]["history"][0]["value"], {"id": "1152921504606847005", "small": 7})
        dv = [e for e in ledger_events(d) if e["t"] == "decide"][0]
        self.assertEqual(dv["value"]["id"], 1152921504606847005)  # the ledger keeps the number

    # 12 -------------------------------------------------------------------------------------------------------------
    def test_12_status_at_a_position_and_the_event_log(self):
        d = project('''# %% steps
def mk(n):
    return {"n": n}


rs = [step(mk, n=i, name="r%d" % i) for i in range(20)]
check("first", rs[0], lambda d: d["n"] == 0)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        end1 = [e for e in ledger_events(d) if e["t"] == "run_end"][0]["seq"]
        write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace("range(20)", "range(22)"))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, out = wf(d, "status", "analysis.py", "--at", str(end1))
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.splitlines()[0], "analysis.py: 1 runs, last ok (as of event %d)" % end1)
        self.assertIn("results 20 (+0 dead ends, 0 failed)", out)
        self.assertIn("results 22", wf(d, "status", "analysis.py")[1])
        rc, out = wf(d, "log", "analysis.py")
        lines = out.strip().splitlines()
        self.assertEqual(rc, 0, out)
        self.assertLessEqual(len(lines), 30)
        self.assertIn("events match; the last 29 follow. Narrow with --from K, --to K or --kind", lines[0])
        rc, out = wf(d, "log", "analysis.py", "--kind", "check")
        self.assertEqual([l.split()[3] for l in out.strip().splitlines()], ["check", "check"])
        rc, out = wf(d, "log", "analysis.py", "--from", "1", "--to", "3")
        self.assertEqual([int(l.split()[0]) for l in out.strip().splitlines()], [1, 2, 3])

    # 13 -------------------------------------------------------------------------------------------------------------
    def test_13_small_things(self):
        d = project('''# %% steps
import warnings


def noisy(n):
    for i in range(3):
        warnings.warn("careful %d" % i)
    return {"n": n}


q = decide("q", 1)
a = step(noisy, n=1)
b = step(noisy, n=1)
''')
        rc, out = wf(d, "exec", "analysis.py", "--set", "nosuch=1")
        self.assertEqual(rc, 0, out)
        self.assertIn("warning: override nosuch names no decision this run made", out)
        self.assertIn("3 warnings, first: UserWarning: careful 0", out)
        self.assertNotIn("UserWarning: careful 1", out)
        self.assertIn("warning: step noisy has the same key as an earlier call in this run", out)
        st = [e for e in ledger_events(d) if e["t"] == "step" and not e.get("cached")][0]
        self.assertIn("python warning: UserWarning: careful 2", st["warnings"])
        self.assertLedgerValid(d)
        # a damaged middle line: one line and exit 1 from every command, no traceback
        led = os.path.join(d, ".wf", "ledger.jsonl")
        lines = read(led).splitlines(True)
        lines[1] = lines[1][:20] + "\n"
        write(os.path.dirname(led), "ledger.jsonl", "".join(lines))
        for cmd in (["exec", "analysis.py"], ["status", "analysis.py"], ["view", "analysis.py"], ["log", "analysis.py"],
                    ["submit", "analysis.py"], ["why", "analysis.py", "q"]):
            rc, out = wf(d, *cmd)
            self.assertEqual(rc, 1, out)
            self.assertClean(out)
            self.assertEqual(len(out.strip().splitlines()), 1, out)
            self.assertIn("ledger line 2 does not parse", out)

    # 14 -------------------------------------------------------------------------------------------------------------
    def test_14_wf_beside_the_script_is_never_a_local_module(self):
        d = project('''# %% step
def kind_of(x):
    return {"handle": isinstance(x, Handle), "verb": check.__name__}


r = step(kind_of, 1)
''')
        shutil.copytree(os.path.join(ROOT, "wf"), os.path.join(d, "wf"), ignore=shutil.ignore_patterns("__pycache__"))
        env = dict(os.environ, PYTHONPATH=d)
        run = lambda: subprocess.run([sys.executable, "-m", "wf", "exec", "analysis.py"], cwd=d, env=env, text=True,
                                     capture_output=True, timeout=300)
        r = run()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(d, "wf", "kernel.py"), "a") as f:
            f.write("\n# an upgrade of wf\n")
        r = run()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 computed", r.stdout.splitlines()[0])
        fp = [e for e in ledger_events(d) if e["t"] == "step" and not e.get("cached")][0]["fp"]
        self.assertFalse([k for k in fp if k.startswith("mod:")], fp)

    # 15 -------------------------------------------------------------------------------------------------------------
    def test_15_two_scripts_in_one_folder_are_named(self):
        d = project('# %% a\ndef f():\n    return {"a": 1}\n\n\nx = step(f)\n', "a.py")
        write(d, "b.py", '# %% b\ndef g():\n    return {"b": 1}\n\n\ny = step(g)\n')
        self.assertEqual(wf(d, "exec", "a.py")[0], 0)
        rc, out = wf(d, "exec", "b.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("warning: the previous run in this folder was a.py", out)
        self.assertNotIn("previous run", wf(d, "exec", "b.py")[1])

    # 16 -------------------------------------------------------------------------------------------------------------
    def test_16_a_failing_step_names_the_line(self):
        d = project('''# %% broken
def broken(n):
    d = {"a": n}
    return d["nope"]


b = step(broken, 1)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("""KeyError: 'nope' (at cell 0 line 3: return d["nope"])""", out)
        err = [e for e in ledger_events(d) if e["t"] == "step"][0]["error"]
        self.assertTrue(err.endswith("""(at cell 0 line 3: return d["nope"])"""), err)


def patch_file(sha, checks, title="checks added from the monitor", **extra):
    """A wf_patch 2 file (contracts/README.md section 11); extra keys replace or add to the top level."""
    d = tmpdir("patch")
    with open(os.path.join(d, "p.json"), "w", encoding="utf-8") as f:
        json.dump(dict({"wf_patch": 2, "script": "analysis.py", "script_sha": sha, "title": title, "checks": checks},
                       **extra), f)
    return os.path.join(d, "p.json")


def append_events(d, evs):
    with open(os.path.join(d, ".wf", "ledger.jsonl"), "a", encoding="utf-8") as f:
        f.write("".join(json.dumps(e) + "\n" for e in evs))


def rewrite_events(d, evs):
    with open(os.path.join(d, ".wf", "ledger.jsonl"), "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(e) + "\n" for e in evs))


class SecondRound(unittest.TestCase):
    """A3: the second adversarial round, kernel side. One test per item of the work package, in its order."""

    def assertClean(self, out):
        self.assertNotIn("Traceback", out)

    # A3 1 -----------------------------------------------------------------------------------------------------------
    def test_a3_01_apply_refuses_what_is_not_a_form_on_a_current_result(self):
        d = project('''# %% data
def load():
    return {"rows": 5, "nulls": 0, "max_smd": 0.05}


clean = step(load)
res = {"k": step(load, name="load2")}
check("has_rows", clean, lambda d: d["rows"] > 0)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        script = os.path.join(d, "analysis.py")
        sha, before = state(d)["meta"]["script_sha"], read(script)
        ok = {"form": "rows", "name": "c_rows", "on": "clean", "n": 1}
        cases = [  # (label, patch file, a reason the output gives)
            ("a v1 patch", patch_file(sha, None, wf_patch=1, cells=[{"title": "t", "src": 'check("t", clean, lambda d: 1)'}]),
             "compose it again in a monitor built by this wf"),
            ("an unknown form", patch_file(sha, [dict(ok, form="lambda")]), "the form must be one of"),
            ("an extra key", patch_file(sha, [dict(ok, src='__import__("os")')]), "form rows takes the slots n, not n, src"),
            ("an extra key at the top", patch_file(sha, [ok], cells=[]), "unknown keys: cells"),
            ("a bad name", patch_file(sha, [dict(ok, name='a")\nimport os  #')]), "the name must be letters, digits and _"),
            ("not a current result's var", patch_file(sha, [dict(ok, on="clean[k]")]), "is not the var of a current recorded"),
            ("a name the script binds no result to", patch_file(sha, [dict(ok, on="__import__('os')")]), "is not the var of"),
            ("a name already in the script", patch_file(sha, [dict(ok, name="has_rows")]), "'has_rows' is already in the script"),
            ("a field with a control character", patch_file(sha, [{"form": "field", "name": "f", "on": "clean", "field": "a\nb",
                                                                    "op": "<", "value": "1"}]), "is not text with no control"),
        ]
        for label, p, why in cases:
            rc, out = wf(d, "apply", "analysis.py", p)
            self.assertEqual((rc, read(script)), (1, before), label + "\n" + out)
            self.assertIn("not applied", out, label)
            self.assertIn(why, out, label)
            self.assertNotIn("Traceback", out)
        self.assertEqual(len(wf(d, "apply", "analysis.py", cases[0][1])[1].strip().split("\n")), 2)  # one reason line
        # accepted: a field that is not ASCII is written as the page's preview writes it (JSON.stringify), not escaped
        good = patch_file(sha, [{"form": "field", "name": "size_ok", "on": "res[k]", "field": "gr\u00f6\u00dfe", "op": "<",
                                 "value": "1e3", "blocking": True}])
        rc, out = wf(d, "apply", "analysis.py", good)
        self.assertEqual(rc, 0, out)
        self.assertTrue(read(script).endswith('check("size_ok", res["k"], lambda d: d["gr\u00f6\u00dfe"] < 1e3, blocking=True)\n'),
                        read(script)[-200:])

    # A3 2 -----------------------------------------------------------------------------------------------------------
    def test_a3_02_a_blocking_check_keeps_blocking_when_its_cell_is_skipped(self):
        d = project('''# %% data
def load():
    return {"v": 1}


raw = step(load)

# %% helper
def gate(h):
    check("gate", h, lambda d: d["v"] > 1, blocking=True)

# %% look cells that record through a helper or an alias
gate(raw)
[check][0]("alias", raw, lambda d: d["v"] > 1, blocking=True)
''')
        for run in (1, 2, 3):
            rc, out = wf(d, "exec", "analysis.py", "--strict")
            self.assertEqual(rc, 2, "run %d\n%s" % (run, out))
            self.assertIn("blocking checks failing: alias, gate", out)
            self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
            ck = checks(d)
            self.assertTrue(ck["gate"]["live"] and ck["alias"]["live"], ck)
        end = [e for e in ledger_events(d) if e["t"] == "run_end"][-1]
        self.assertEqual(end["blocked"], ["alias", "gate"])
        # editing the helper the look cell calls reruns that cell (its key covers the helper's fingerprint)
        write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace('d["v"] > 1, blocking=True)\n\n#',
                                                                            'd["v"] >= 1, blocking=True)\n\n#'))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertTrue(checks(d)["gate"]["ok"])
        self.assertIn("blocking checks failing: alias", out)
        # a verb called while a step computes stops the run, naming the verb and the step
        d = project('''# %% data
def inner(n):
    check("inside", n, lambda d: True, blocking=True)
    return {"v": n}


s = step(inner, 1)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("check('inside') was called while step 'inner' was computing", out)
        self.assertNotIn("inside", checks(d))

    # A3 3 -----------------------------------------------------------------------------------------------------------
    def test_a3_03_cold_verdicts_only_call_a_whole_value_reproduced(self):
        d = project('''# %% data
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath("analysis.py"))


def flag(name):
    return os.path.exists(os.path.join(HERE, name))


def arr(n):
    return np.random.default_rng().normal(size=n) if flag("UNSEEDED") else np.arange(n, dtype=float)


def short(xs):
    return [x * (1 + 1e-12) for x in xs] if flag("NOISE") else xs


def table(n):
    v = np.arange(n, dtype=float)
    if flag("TAIL"):  # the rows beyond the head's five, reversed: every shown number stays the same
        v = np.concatenate([v[:5], v[5:][::-1]])
    return pd.DataFrame({"x": v, "y": v * 2})


def small(n):  # five rows: the digest shows every row, but not the index
    t = pd.DataFrame({"x": np.arange(n, dtype=float)})
    return t.set_axis(list(range(10, 10 + n))) if flag("INDEX") else t


a = step(arr, 500)
s = step(short, [1.5, 2.25, 1e6, -3.0])
tb = step(table, 50)
sm = step(small, 5)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        cases = [  # (flag, the step that changes, the verdicts it may get, the exit code)
            ("UNSEEDED", "arr", ("DIFFERS", "summary matches only"), 2),
            ("NOISE", "short", ("equal within tolerance",), 0),
            ("TAIL", "table", ("summary matches only", "DIFFERS"), 2),
            ("INDEX", "small", ("summary matches only", "DIFFERS"), 2)]
        seen = []
        for f, name, verdicts, rc_want in cases:
            write(d, f, "")
            for _ in range(2 if f == "UNSEEDED" else 1):
                rc, out = wf(d, "exec", "analysis.py", "--cold")
                seen.append(out)
                self.assertEqual(rc, rc_want, f + "\n" + out)
                line = [x for x in out.split("\n") if x.strip().split(" ")[1:2] == [name]][0]
                self.assertTrue(any(v in line for v in verdicts), f + "\n" + out)
                self.assertTrue(line.startswith("  =" if rc_want == 0 else "  !"), line)
                self.assertIn("%d of 4 results reproduced" % (4 if rc_want == 0 else 3), out)
            os.rename(os.path.join(d, f), os.path.join(d, f + ".off"))
        self.assertIn("summary matches only (not a full check", "".join(seen))
        verdicts = {e.get("verdict") for e in ledger_events(d) if e["t"] == "verify"}
        self.assertIn("summary matches only", verdicts)  # the TAIL case
        self.assertTrue(verdicts <= {"identical", "equal within tolerance", "summary matches only", "differs"}, verdicts)
        rc, out = wf(d, "log", "analysis.py", "--kind", "verify", "--limit", "100")
        self.assertIn("recomputed: summary matches only", out)

    # A3 4 -----------------------------------------------------------------------------------------------------------
    def test_a3_04_claim_rules(self):
        head = '''# %% data
def hold():
    return {"v": 1}


def ev(h):
    return {"score": h["v"] + 1}


def plain():
    return {"v": 0.049}


h = step(hold, protect=True)
e = step(ev, h)
p = step(plain)
k = decide("k", 3)

# %% claim
'''
        cases = [  # (claim line, exit code, text in the output)
            ('claim("c1", "score {e.score}", primary=p, e=e)', 1, "primary must be one of the results the claim cites"),
            ('claim("c2", "score {e.score:>10}", e=e)', 1, "format spec"),
            ('claim("c3", "score {e.score:,.2f} and {p.v:.1%}", e=e, p=p)', 0, "different order tags"),
            ('claim("c4", "p is {p.v}, under .049 and 25% CI, unlike a 95% CI", p=p)', 0, "writes .049, 25% by hand"),
            ('claim("c5", "k is {k}", k=k)', 0, None),  # Y3: citing a decision states a choice, without a warning
        ]
        for line, rc_want, why in cases:
            d = project(head + line + "\n")
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual(rc, rc_want, line + "\n" + out)
            if why is None:
                self.assertIn('claim c5: k is 3', out)
                self.assertNotIn("warning", out, line)
            else:
                self.assertIn(why, out, line)
            self.assertClean(out)
            if why == "writes .049, 25% by hand":
                self.assertNotIn("95%", [x for x in out.split("\n") if "by hand" in x][0])

    # A3 5 -----------------------------------------------------------------------------------------------------------
    def test_a3_05_fingerprints_see_containers_wrappers_arguments_and_instances(self):
        d = project('''# %% setup
import functools


def double(x):
    return x * 2


OPS = {"op": double}
LIST = [double]


@functools.lru_cache(maxsize=None)
def cached_helper(x):
    return x * 2


@functools.lru_cache(maxsize=None)
def cached_step(n):
    return {"v": n * 2}


class Scaler:
    def __init__(self, k):
        self.k = k

    def __call__(self, x):
        return x * self.k + 1


class Model:
    def __init__(self, k):
        self.k = k

    def predict(self, x):
        return x * self.k + 100


M = Model(2)


def via_dict(n):
    return {"v": OPS["op"](n)}


def via_list(n):
    return {"v": LIST[0](n)}


def via_cached_helper(n):
    return {"v": cached_helper(n)}


def via_param(n, f):
    return {"v": f(n)}


def score(n):
    return {"v": M.predict(n)}


# %% steps
a = step(via_dict, 5)
b = step(via_list, 5)
c = step(via_cached_helper, 5)
d = step(cached_step, 5)
e = step(via_param, 5, f=double)
f = step(via_param, 5, f=Scaler(2))
g = step(via_param, 5, double)
s = step(score, 5)
''')
        names = ["cached_step", "score", "via_cached_helper", "via_dict", "via_list", "via_param", "via_param",
                 "via_param"]
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        self.assertEqual(wf(d, "exec", "analysis.py")[1].split("\n")[0], "wf run 2: 2 cells, 0 computed, 8 reused")
        src = read(os.path.join(d, "analysis.py"))
        write(d, "analysis.py", src.replace("* 2\n", "* 3\n").replace("n * 2}", "n * 3}").replace("+ 100", "+ 101")
              .replace("self.k + 1\n", "self.k + 2\n"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertEqual(computed(d), names, out)
        # a data attribute of a script-class instance in a global is part of the key too
        write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace("M = Model(2)", "M = Model(4)"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(computed(d), ["score"], out)

    # A3 6 -----------------------------------------------------------------------------------------------------------
    def test_a3_06_walrus_in_a_comprehension_binds_and_builtins_writes_warn(self):
        d = project('''# %% hidden
[HIDDEN := x for x in range(3)]

# %% builtins
import builtins
builtins.OFFSET = 1
setattr(builtins, "OTHER", 2)

# %% unrelated
def noise():
    return {"v": 9}


z = step(noise)

# %% steps
def use(k):
    return {"v": k + OFFSET}


r = step(use, HIDDEN)
claim("r", "r is {r.v}", r=r)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("changes builtins (OFFSET)", out)
        self.assertIn("changes builtins (OTHER)", out)
        cells = state(d)["cells"]
        self.assertIn(0, cells[3]["deps"])
        nb = os.path.join(tmpdir("nb"), "r.ipynb")
        rc, out = wf(d, "export", "analysis.py", "--target", "r", "-o", nb)
        self.assertEqual(rc, 0, out)
        src = "".join("".join(c["source"]) for c in json.loads(read(nb))["cells"])
        self.assertIn("[HIDDEN := x", src)
        self.assertIn("builtins.OFFSET = 1", src)
        self.assertNotIn("def noise", src)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out)
        self.assertIn("1 of 1 results match", out)

    # A3 7 -----------------------------------------------------------------------------------------------------------
    def test_a3_07_no_command_prints_a_traceback(self):
        good = '''# %% data
def load(n):
    return {"rows": n}


clean = step(load, 10)
check("rows_ok", clean, lambda d: d["rows"] > 0)

# %% claim
claim("rows", "rows {r.rows}", r=clean)
'''
        cmds = [["exec"], ["plan"], ["review", "clean", "--ok"], ["status"], ["submit"], ["view"], ["log"],
                ["export", "--target", "rows", "-o", "OUT"]]
        for label, data in (("syntax", good.encode() + b"\n# %% bad\ndef (:\n"), ("nul", good.encode() + b"x = 1\0\n"),
                            ("latin-1", good.encode() + "s = '\xe9'\n".encode("latin-1")),
                            ("bom", b"\xef\xbb\xbf" + good.encode())):
            d = project(good)
            self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
            with open(os.path.join(d, "analysis.py"), "wb") as f:
                f.write(data)
            for c in cmds:
                rc, out = wf(d, *[x.replace("OUT", os.path.join(d, "o.ipynb")) for x in c[:1] + ["analysis.py"] + c[1:]])
                self.assertClean(out)
                self.assertEqual((rc, len(out.strip().split("\n"))), (1, 1), "%s %s\n%s" % (label, c, out))
        # wrong-typed ledger fields: listed in integrity, ignored by derive, refused by submit
        d = project(good)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        ev = ledger_events(d)
        s = ev[-1]["seq"]
        append_events(d, [{"seq": s + 1, "t": "step", "run": 1, "ts": 1.0, "key": "k" * 32, "name": "clean", "status": "ok"},
                          {"seq": s + 2, "t": "run_end", "run": 1, "ts": 1.0, "status": "ok", "left": [1], "blocked": 5},
                          {"seq": s + 3, "t": "check", "run": 1, "ts": 1.0, "name": "x", "on": ["a" * 32], "ok": "yes",
                           "kind": "contract", "blocking": True, "src": "", "ident": "z" * 32}])
        for c in (["status"], ["view"], ["submit"], ["log"], ["exec"]):
            rc, out = wf(d, c[0], "analysis.py")
            self.assertClean(out)
        integ = state(d)["integrity"]
        for n, f in ((s + 1, "digest, out"), (s + 2, "blocked, left"), (s + 3, "ok")):
            self.assertTrue(any("event %d" % n in x and f in x for x in integ), (n, integ))
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
        # overrides.json that is not an object, export into a missing folder, export after cells were removed
        d = project(good)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        for text in ("{not json", "[1, 2]"):
            write(os.path.join(d, ".wf"), "overrides.json", text)
            rc, out = wf(d, "exec", "analysis.py")
            self.assertEqual((rc, len(out.strip().split("\n"))), (1, 1), out)
            self.assertIn("overrides.json", out)
        os.rename(os.path.join(d, ".wf", "overrides.json"), os.path.join(d, ".wf", "overrides.off"))
        rc, out = wf(d, "export", "analysis.py", "--target", "rows", "-o", os.path.join(d, "missing", "x.ipynb"))
        self.assertEqual((rc, len(out.strip().split("\n"))), (1, 1), out)
        write(d, "analysis.py", "# %% only\nx = 1\n")
        for target in ("rows", "*"):
            rc, out = wf(d, "export", "analysis.py", "--target", target, "-o", os.path.join(d, "x.ipynb"))
            self.assertEqual(rc, 1, out)
            self.assertIn("the script lost cells since the last run: rerun it before exporting", out)
        # a lone surrogate in a name prints escaped
        d = project(good.replace('check("rows_ok"', 'check("rows\\ud800ok"'))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("rows\\ud800ok", out)
        self.assertClean(out)

    # A3 8 -----------------------------------------------------------------------------------------------------------
    def test_a3_08_export_starts_from_the_recorded_runs_overrides(self):
        d = project('''# %% data
def scale(k):
    return {"v": 10 * k}


k = decide("k", 1)
r = step(scale, k)
claim("r", "r is {r.v}", r=r)
''')
        self.assertEqual(wf(d, "exec", "analysis.py", "--set", "k=2")[0], 0)
        nb = os.path.join(tmpdir("nb"), "r.ipynb")
        self.assertEqual(wf(d, "export", "analysis.py", "--target", "r", "-o", nb)[0], 0)
        md = "".join(json.loads(read(nb))["cells"][0]["source"])
        self.assertIn("**Recorded with overrides:** `{\"k\":2}`", md)
        self.assertNotIn("Overrides in effect", md)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out)
        self.assertIn("1 of 1 results match the recorded run.", out)
        self.assertNotIn("What-if", out)
        self.assertEqual(wf(d, "export", "analysis.py", "--target", "r", "-o", nb, "--set", "k=3")[0], 0)
        md = "".join(json.loads(read(nb))["cells"][0]["source"])
        self.assertIn("**Recorded with overrides:** `{\"k\":2}`", md)
        self.assertIn("**Overrides in effect:** `{\"k\":3}`", md)
        rc, out = run_notebook(nb)
        self.assertIn("0 of 1 results match the recorded run.", out)
        self.assertIn("What-if", out)

    # A3 9 -----------------------------------------------------------------------------------------------------------
    def test_a3_09_the_notebook_shim_does_what_the_kernel_does(self):
        d = project('''# %% data
from wf import *
import helper_mod


def base():
    return {"rows": 3, "v": 1}


def child(b):
    return {"rows": 3, "v": b["v"] + helper_mod.K}


def other():
    return {"v": 5}


b = step(base)
c = step(child, b)
o = step(other)
check_rows("rows_scalar", o, o)
check_lineage("lin", c, must_not=[b])
check_lineage("lin", o, must_not=[b])
claim("c", "c is {c.v}", c=c)
''')
        write(d, "helper_mod.py", "K = 1\n")
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        ck = checks(d)
        self.assertEqual((ck["rows_scalar"]["ok"], ck["lin"]["ok"], ck["lin#2"]["ok"]), (False, False, True))
        nbdir = tmpdir("nbdir")
        nb = os.path.join(nbdir, "c.ipynb")
        rc, out = wf(d, "export", "analysis.py", "--target", "*", "-o", nb)
        self.assertEqual(rc, 0, out)
        self.assertIn("warning: the notebook imports helper_mod.py", out)
        cells = json.loads(read(nb))["cells"]
        self.assertIn("**Files this notebook needs beside it:** `helper_mod.py`", "".join(cells[0]["source"]))
        src = "".join(cells[3]["source"])
        self.assertIn("# from wf import *  (not needed: this notebook defines the wf verbs itself", src)
        self.assertNotIn("\nfrom wf import", src)
        shutil.copy(os.path.join(d, "helper_mod.py"), nbdir)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", "run_ipynb.py"), nb], cwd=nbdir, text=True,
                           capture_output=True, env=dict(os.environ, PYTHONPATH=nbdir), timeout=300)
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, out)
        self.assertIn("rows_scalar", out)
        self.assertIn("do not both have a row count", out)
        self.assertRegex(out, r"flag lin +recorded in the ledger")
        self.assertRegex(out, r"pass lin#2 +recorded in the ledger")

    # A3 10 ----------------------------------------------------------------------------------------------------------
    def test_a3_10_hand_edited_ledgers_are_refused(self):
        script = '''# %% setup
def load(n):
    return {"rows": n}


# %% steps
clean = step(load, 10)
check("enough_rows", clean, lambda d: d["rows"] >= 100, blocking=True)
'''

        def fresh():
            d = project(script)
            wf(d, "exec", "analysis.py")
            return d, ledger_events(d)

        d, ev = fresh()
        chk = [e for e in ev if e["t"] == "check"][-1]
        rs = [e for e in ev if e["t"] == "run_start"][-1]
        s = ev[-1]["seq"]
        forgeries = {
            "after run_end": ev + [dict(chk, seq=s + 1, ok=True)],
            "empty run": ev + [dict(rs, seq=s + 1, run=2), {"seq": s + 2, "t": "run_end", "run": 2, "ts": 1.0, "status": "ok"}],
            "second run_end": ev + [{"seq": s + 1, "t": "run_end", "run": 1, "ts": 1.0, "status": "ok"}],
            "seq gap": [e for e in ev if e["t"] != "check"],
            "no run_start": ev + [dict(chk, seq=s + 1, run=0, ok=True)],
            "ok as a string": [dict(e, ok="false") if e["t"] == "check" else e for e in ev],
            "flipped in place": [dict(e, ok=True) if e["t"] == "check" else e for e in ev],
        }
        why = {"after run_end": "comes after that run's run_end", "empty run": "ended ok with 0 cell events",
               "second run_end": "comes after that run's run_end", "seq gap": "1 event is missing",
               "no run_start": "names run 0, which has no run_start", "ok as a string": "ok of the wrong type",
               "flipped in place": "run_end lists the failing blocking checks [enough_rows]"}
        for label, evs in forgeries.items():
            d, _ = fresh()
            rewrite_events(d, evs)
            rc, out = wf(d, "submit", "analysis.py")
            self.assertEqual(rc, 2, label + "\n" + out)
            self.assertIn(why[label], out, label)
            self.assertEqual(wf(d, "view", "analysis.py")[0], 0)
            self.assertIn(why[label], "\n".join(state(d)["integrity"]), label)
            rc, out = wf(d, "exec", "analysis.py", "--strict")
            self.assertEqual(rc, 2, label + "\n" + out)
        d, ev = fresh()
        self.assertEqual(state(d)["integrity"], [])

    # A3 11 ----------------------------------------------------------------------------------------------------------
    def test_a3_11_small_things(self):
        d = project('''# %% data
def load(fn):
    return {"v": fn}


raw = step(load, fn=3)
check("", raw, lambda d: True)
odd = step(load, 1, name="x\\nwf run 99: submittable\\x1b[2J")
check("c\\nrefused: nothing", raw, lambda d: False)
''')
        os.makedirs(os.path.join(d, ".wf"))
        write(os.path.join(d, ".wf"), "overrides.json", '{"nothing": 1}')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("a check with an empty name is recorded as check", out)
        self.assertIn("check", checks(d))
        self.assertIn("+ load               v=3", out)  # a step function may have a parameter named fn
        self.assertIn("overrides from .wf/overrides.json: {\"nothing\": 1}", out)
        self.assertIn("x\\nwf run 99: submittable\\x1b[2J", out)
        self.assertIn("c\\nrefused: nothing", out)
        self.assertNotIn("\x1b", out)
        self.assertFalse(any(x.startswith("wf run 99") or x.startswith("refused: nothing") for x in out.split("\n")))

    # review: the catch-all (contracts section 12) ------------------------------------------------------------------
    def test_r_02_find_names_what_it_takes_and_reads_warnings(self):
        d = project('''# %% data
import warnings


def load(n):
    warnings.warn("over" + "flow encountered in matmul", RuntimeWarning)  # the word is only in the warning
    return {"rows": n}


raw = step(load, 3)
k = decide("k", 2, why="small")
for i in range(2):
    step(load, i + 1, name="spec", group="specs")
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, out = wf(d, "find", "analysis.py", "--kind", "decide")  # the ledger's name for a decision
        self.assertEqual(rc, 0, out)
        self.assertIn("decision", out)
        rc, out = wf(d, "find", "analysis.py", "--kind", "bogus")
        self.assertEqual(rc, 1, out)
        self.assertIn("--kind is one of result, ref, decision, count, check, claim", out)
        rc, out = wf(d, "find", "analysis.py", "--group", "spec")
        self.assertEqual(rc, 1, out)
        self.assertIn("the groups are: specs", out)
        rc, out = wf(d, "find", "analysis.py", "--text", "overflow")
        self.assertEqual(rc, 0, out)
        self.assertIn("rows=3", out)

    def test_r_01_an_unexpected_error_is_one_line_naming_its_traceback_file(self):
        runner = os.path.join(tmpdir("crash"), "run.py")
        write(os.path.dirname(runner), "run.py", '''import importlib.util, sys
if sys.argv[1] == "-m":
    import wf.cli as m
else:  # the single file: load it as the module wf, as `from wf import *` in a script finds it
    spec = importlib.util.spec_from_file_location("wf", sys.argv[1])
    m = sys.modules["wf"] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)


def boom(a):
    raise ValueError("boom\\nwf run 99: submittable")


m.COMMANDS["status"]["fn"] = boom
sys.exit(m.main(["status", "analysis.py"]))
''')
        for wf_is_a_file in (False, True):
            d, tmp = project("# %% a\nx = 1\n"), tmpdir("crashtmp")
            if wf_is_a_file:
                write(d, ".wf", "")
            else:
                self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
            r = subprocess.run([sys.executable, runner, wf_command()[1]], cwd=d, text=True, capture_output=True,
                               env=dict(wf_env(), TMPDIR=tmp), timeout=120)
            out = (r.stdout + r.stderr).strip()
            self.assertEqual(r.returncode, 1, out)
            self.assertEqual(len(out.split("\n")), 1, out)
            self.assertRegex(out, r"^wf: internal error \(ValueError: boom\\nwf run 99: submittable\); the traceback is in ")
            path = out.split("the traceback is in ", 1)[1]
            self.assertEqual(os.path.realpath(os.path.dirname(path)),
                             os.path.realpath(tmp if wf_is_a_file else os.path.join(d, ".wf")))
            self.assertRegex(os.path.basename(path), r"^crash-\d{8}T\d{6}Z\.txt$")
            self.assertIn("Traceback", read(path))
            self.assertIn("ValueError: boom", read(path))


class FinalVerification(unittest.TestCase):
    """V: the five findings of the final verification, each the verifier's repro end to end through the CLI."""

    # V 1 ------------------------------------------------------------------------------------------------------------
    def test_v_01_the_holdout_budget_counts_over_the_slot_not_the_key(self):
        defs = '''# %% defs
def load():
    return list(range(100))

def clean(xs):
    return [x for x in xs if x >= 20]

def split(xs):
    return {"train": xs[::2], "test": xs[1::2]}

def part(s, which):
    return s[which]

def mean(xs):
    return {"mean": sum(xs) / len(xs)}

# %% run
raw = step(load)
c = step(clean, raw)
s = step(split, c)
test = step(part, s, which="test", protect=True, budget=1)
'''
        use = '''m = step(mean, test, name="test_mean")
check_budget("holdout_once", test, blocking=True)
check_confirmatory("is_confirmatory", m, blocking=True)
claim("headline", "held-out mean {m.mean:.2f}", m=m)
'''
        script = lambda lo: defs.replace("x >= 20", "x >= %d" % lo) + use
        # bud1: a look at the holdout, an edit upstream of it, a second look: the edit does not reset the budget
        d = project(script(20))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        self.assertIn("holdout_once (count, blocking): 1 of 1 uses", out)
        write(d, "analysis.py", script(30))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL check holdout_once (count, blocking): 2 of 1 uses", out)
        self.assertIn("FAIL check is_confirmatory (order, blocking)", out)
        self.assertEqual((checks(d)["holdout_once"]["ok"], checks(d)["is_confirmatory"]["ok"]), (False, False))
        b = state(d)["counts"]["budgets"]
        self.assertEqual([(x["name"], x["used"], len(x["consumers"])) for x in b], [("part", 2, 2)])
        self.assertEqual(state(d)["nodes"][checks(d)["is_confirmatory"]["on"][0]]["tag"], "exploratory")
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertNotIn("recomputed from the ledger", out)  # submit recomputes the kernel's answer
        # legit: edits upstream before the holdout is first used, then one use, pass
        d = project(script(20).replace(use, ""))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        write(d, "analysis.py", script(30).replace(use, ""))
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        write(d, "analysis.py", script(30))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        self.assertIn("ok check holdout_once (count, blocking): 1 of 1 uses", out)
        self.assertIn("ok check is_confirmatory (order, blocking): every input and choice was fixed before part", out)
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 0)

    # V 2 ------------------------------------------------------------------------------------------------------------
    def test_v_02_a_look_cell_that_runs_script_code_is_never_skipped(self):
        cases = [  # (label, script before, the edit, the failing check it must record)
            ("look4: a stub method of a script-class instance, filled in later", '''# %% defs
def load(n):
    return {"rows": n, "nulls": 2}

class Gates:
    def run(self, h):
        pass

# %% load
t = step(load, n=5)

# %% gates
G = Gates()

# %% apply the gates
G.run(t)
''', ("        pass\n", '        check("no_nulls", h, lambda d: d["nulls"] == 0, blocking=True)\n'), "no_nulls"),
            ("look1: a script helper looping checks over a data global", '''# %% defs
def load(n):
    return {"rows": n, "nulls": 0, "cols": ["a", "b"]}

def require(h, cols):
    for c in cols:
        check("has_" + c, h, lambda d, c=c: c in d["cols"], blocking=True)

# %% config
REQUIRED = []

# %% load
t = step(load, n=5)

# %% gates
require(t, REQUIRED)
''', ("REQUIRED = []", 'REQUIRED = ["a", "zzz"]'), "has_zzz"),
            ("look3: a script function over a list of tuples", '''# %% defs
def load(n, bad):
    return {"rows": n, "nulls": 3 if bad else 0}

def flag(h):
    # record a failing gate only when the table has nulls
    if h.d["nulls"]:
        check("no_nulls_" + h.name, h, lambda d: d["nulls"] == 0, blocking=True)

# %% load
t = step(load, n=5, bad=False)
TABLES = [("t", t)]

# %% gates
[flag(h) for label, h in TABLES]
''', ("bad=False", "bad=True"), "no_nulls_load"),
        ]
        for label, text, (old, new), name in cases:
            d = project(text)
            for run in (1, 2):
                rc, out = wf(d, "exec", "analysis.py", "--strict")
                self.assertEqual(rc, 0, "%s, run %d\n%s" % (label, run, out))
            write(d, "analysis.py", text.replace(old, new))
            rc, out = wf(d, "exec", "analysis.py", "--strict")
            self.assertEqual(rc, 2, label + "\n" + out)
            self.assertIn("blocking checks failing: " + name, out, label)
            self.assertFalse(checks(d)[name]["ok"], label)
            self.assertEqual(wf(d, "submit", "analysis.py")[0], 2, label)
        # a look cell that reads only results and data is still skipped when nothing changed
        d = project('''# %% load
def load(n):
    return {"rows": n}


t = step(load, n=5)
SIZES = [1, 2]

# %% look
print(t.d["rows"], SIZES)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertEqual([e.get("cached") for e in ledger_events(d) if e["t"] == "cell" and e["run"] == 2],
                         [None, True], out)

    # V 3 ------------------------------------------------------------------------------------------------------------
    def test_v_03_apply_refuses_a_var_that_names_several_current_results(self):
        d = project('''# %% defs
def load(n):
    return {"rows": n, "nulls": 0}

def keep_big(t, lo):
    return {"rows": t["rows"] - lo, "nulls": 3}

def fit(t, k):
    return {"score": t["rows"] * k}

# %% pipeline: the variable is reused, as pandas code often does
df = step(load, n=10, name="raw")
df = step(keep_big, df, lo=5, name="kept")

# %% models appended from two lines
models = []
models.append(step(fit, df, k=1, name="m_one"))
models.append(step(fit, df, k=2, name="m_two"))
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        script = os.path.join(d, "analysis.py")
        st, before = state(d), read(script)
        sha = st["meta"]["script_sha"]
        for c, why in [({"form": "nulls", "name": "c1", "on": "df"},
                        "on 'df' names 2 current results (raw, kept): a check appended at the end of the script would "
                        "take the last one, so give them distinct names"),
                       ({"form": "keep", "name": "c1", "on": "models[0]", "other": "df"},
                        "other 'df' names 2 current results (raw, kept)")]:
            rc, out = wf(d, "apply", "analysis.py", patch_file(sha, [c]))
            self.assertEqual((rc, read(script)), (1, before), out)
            self.assertIn(why, out)
        var = {n["name"]: n.get("var") for n in st["nodes"].values() if n["current"]}
        self.assertEqual(var, {"raw": "df", "kept": "df", "m_one": "models[0]", "m_two": "models[1]"})
        # each appended result has its own var, so the check lands on the result the monitor showed
        p = patch_file(sha, [{"form": "field", "name": "m_two_small", "on": "models[1]", "field": "score", "op": "<",
                              "value": "8", "blocking": True}])
        rc, out = wf(d, "apply", "analysis.py", p)
        self.assertEqual(rc, 0, out)
        self.assertIn('check("m_two_small", models[1], lambda d: d["score"] < 8, blocking=True)', read(script))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertEqual(state(d)["nodes"][checks(d)["m_two_small"]["on"][0]]["name"], "m_two")

    # V 4 ------------------------------------------------------------------------------------------------------------
    def test_v_04_a_step_recomputed_after_gc_is_compared_and_read_as_recomputed(self):
        text = '''# %% defs
import numpy as np

def sample(n):
    rng = np.random.default_rng()   # honest mistake: no seed
    return {"mean": float(rng.normal(size=n).mean()), "n": n}

def double(s):
    return {"twice": s["mean"] * 2}

# %% go
s = step(sample, n=100)
dbl = step(double, s)
check("mean_small", s, lambda d: abs(d["mean"]) < 1)
check("reads_the_value", s, lambda d: d["mean"] == s.value["mean"], blocking=True)
check("twice_reads_the_value", dbl, lambda d: d["twice"] == dbl.value["twice"], blocking=True)
claim("m", "mean {s.mean}, twice {dbl.twice}", s=s, dbl=dbl)
'''
        d = project(text)
        self.assertEqual(wf(d, "exec", "analysis.py", "--strict")[0], 0)
        write(d, "analysis.py", text.replace("n=100", "n=200"))
        self.assertEqual(wf(d, "exec", "analysis.py", "--strict")[0], 0)
        rc, out = wf(d, "gc", "analysis.py")
        self.assertEqual(rc, 0, out)
        write(d, "analysis.py", text)
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        for name, why in (("sample", "so the step is not deterministic: seed it"), ("double", "as its input sample does")):
            self.assertIn("warning: %s was recomputed (its cache file was gone) and the result differs from the recorded "
                          "one, %s" % (name, why), out)
        ev = ledger_events(d)
        self.assertEqual(sorted((e["name"], e["ok"], e["verdict"]) for e in ev if e["t"] == "verify"),
                         [("double", False, "differs"), ("sample", False, "differs")])
        st = state(d)
        for name in ("sample", "double"):
            n = [x for x in st["nodes"].values() if x["name"] == name and x["current"]][0]
            last = [e for e in ev if e["t"] == "step" and e["key"] == n["key"] and e.get("status") == "ok"][-1]
            self.assertEqual((n["digest"], n["out"]), (last["digest"], last["out"]), name)
        self.assertTrue(checks(d)["reads_the_value"]["ok"] and checks(d)["twice_reads_the_value"]["ok"])
        # the next unchanged run reuses the cache and reads the same value through .d
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("not deterministic", out)
        self.assertTrue(checks(d)["reads_the_value"]["ok"] and checks(d)["twice_reads_the_value"]["ok"])

    # V 5 ------------------------------------------------------------------------------------------------------------
    def test_v_05_a_string_key_that_looks_like_a_number_is_written_as_a_string(self):
        d = project('''# %% defs
def load(store):
    return {"rows": len(store), "nulls": 0}

# %% per store: keys come from the data
res = {}
for store in ["007", "a]b", "12"]:
    res[store] = step(load, store=store, name="load_" + store)
''')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        script = os.path.join(d, "analysis.py")
        sha = state(d)["meta"]["script_sha"]
        p = patch_file(sha, [{"form": "rows", "name": "s007_rows", "on": "res[007]", "n": 1},
                             {"form": "nulls", "name": "sab_nulls", "on": "res[a]b]"}])
        rc, out = wf(d, "apply", "analysis.py", p)
        self.assertEqual(rc, 0, out)
        self.assertTrue(read(script).endswith('check("s007_rows", res["007"], lambda d: d["rows"] >= 1)\n'
                                              'check("sab_nulls", res["a]b"], lambda d: d["nulls"] == 0)\n'),
                        read(script)[-200:])
        for cmd in ("exec", "status", "plan"):
            rc, out = wf(d, cmd, "analysis.py")
            self.assertEqual(rc, 0, cmd + "\n" + out)
        self.assertTrue(checks(d)["s007_rows"]["ok"] and checks(d)["sab_nulls"]["ok"])
        # the page's preview writes the same reference (contracts section 11)
        from tests.test_monitor_browser import NODE
        if not NODE:
            self.skipTest("node is not installed")
        js = re.search(r"^const pyStr = .*\n^const pyRef = .*$", read(os.path.join(ROOT, "wf", "monitor.template.html")),
                       re.M).group(0)
        refs = ["res[007]", "res[a]b]", "res[12]", "res[0]", "res[-3]", "res[-0]", "x[0]", "clean", "res[k]"]
        r = subprocess.run([NODE, "-e", js + "\nprocess.stdout.write(JSON.stringify(%s.map(pyRef)))" % json.dumps(refs)],
                           text=True, capture_output=True, timeout=60)
        self.assertEqual(json.loads(r.stdout or "null"), ['res["007"]', 'res["a]b"]', "res[12]", "res[0]", "res[-3]",
                                                          'res["-0"]', "x[0]", "clean", 'res["k"]'], r.stderr)


try:
    import pandas  # noqa: F401
    PD_SKIP = None
except ImportError:
    PD_SKIP = "needs pandas"


class WorkPackageW(unittest.TestCase):
    """W: tables wf could not describe, failed results the script catches, aliases of protected data (O1)."""

    # W 1 ------------------------------------------------------------------------------------------------------------
    @unittest.skipIf(PD_SKIP, PD_SKIP)
    def test_w_01_repeated_column_names_and_missing_nullable_columns_hash_and_digest(self):
        d = project('''# %% defs
import pandas as pd


def twice():
    a = pd.DataFrame({"x": [1, 2, 3], "y": [0.5, None, 2.5]})
    return pd.concat([a, a], axis=1)


def nullable():
    return pd.DataFrame({"i": pd.array([None] * 3, dtype="Int64"), "b": pd.array([None] * 3, dtype="boolean"),
                         "f": pd.array([None] * 3, dtype="Float64"), "s": pd.array([None] * 3, dtype="string"),
                         "i2": pd.array([1, None, 3], dtype="Int64"), "b2": pd.array([True, None, True], dtype="boolean"),
                         "f2": pd.array([0.5, None, 1.5], dtype="Float64"), "s2": pd.array(["u", None, "u"], dtype="string")})


# %% run
t1 = step(twice)
t2 = step(nullable)
check("four_columns", t1, lambda d: d["cols"] == 4 and d["columns"]["x#2"]["mean"] == 2.0)
check("all_missing", t2, lambda d: d["columns"]["i"]["nulls"] == 3 and "min" not in d["columns"]["i"])
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("could not be hashed", out)
        st = state(d)
        dg1, dg2 = (st["nodes"][[k for k, n in st["nodes"].items() if n["name"] == nm][0]]["digest"] for nm in ("twice", "nullable"))
        self.assertEqual([c["name"] for c in dg1["columns"]], ["x", "y", "x", "y"])
        self.assertEqual(list(dg1["head"][0]), ["x", "y", "x#2", "y#2"])
        self.assertEqual(dg1["head"][1], {"x": 2, "y": None, "x#2": 2, "y#2": None})
        cols = {c["name"]: c for c in dg2["columns"]}
        for c in ("i", "b", "f"):
            self.assertEqual((cols[c]["nulls"], [k for k in ("min", "max", "mean") if k in cols[c]]), (3, []), c)
        self.assertEqual((cols["s"]["nulls"], cols["s"]["unique"], cols["s"]["top"]), (3, 0, []))
        self.assertEqual([cols["i2"][k] for k in ("nulls", "min", "max", "mean")], [1, 1.0, 3.0, 2.0])
        self.assertEqual([cols["f2"][k] for k in ("min", "max", "mean")], [0.5, 1.5, 1.0])
        self.assertEqual([cols["b2"][k] for k in ("nulls", "min", "max")], [1, 1.0, 1.0])
        self.assertEqual(cols["s2"]["top"], [["u", 2]])
        self.assertTrue(checks(d)["four_columns"]["ok"] and checks(d)["all_missing"]["ok"], checks(d))
        rc, out = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 0, out)
        self.assertIn("2 of 2 results reproduced", out)
        nb = os.path.join(tmpdir("nbw"), "all.ipynb")
        rc, out = wf(d, "export", "analysis.py", "--target", "*", "-o", nb)
        self.assertEqual(rc, 0, out)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out[-2000:])
        self.assertIn("2 of 2 results match the recorded run.", out)

    # W 2 ------------------------------------------------------------------------------------------------------------
    def test_w_02_failed_steps_the_script_caught_are_named(self):
        d = project('''# %% defs
from wf import WfError


def load():
    return [1, 2, 3]


def fit_a(xs):
    raise ValueError("no convergence")


def fit_b(xs):
    return 1 / 0


# %% run
xs = step(load)
fits = {}
for f in (fit_a, fit_b):
    try:
        fits[f.__name__] = step(f, xs)
    except WfError:
        pass
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        warn = "warning: 2 steps failed and the script went on: fit_a, fit_b (wf find analysis.py --status error)"
        self.assertEqual(out.rstrip("\n").splitlines()[-1], warn, out)
        rc, out = wf(d, "status", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("results 3 (+0 dead ends, 2 failed)", out)
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn(warn, out.splitlines())
        # a script that catches nothing prints no such line
        write(d, "analysis.py", read(os.path.join(d, "analysis.py")).replace("for f in (fit_a, fit_b)", "for f in ()"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("failed and the script went on", out)
        self.assertIn("results 1 (+2 dead ends, 0 failed)", wf(d, "status", "analysis.py")[1])
        self.assertNotIn("failed and the script went on", wf(d, "submit", "analysis.py")[1])

    # W 3 ------------------------------------------------------------------------------------------------------------
    W3_DEFS = '''# %% defs
def load():
    return list(range(100))


def split(xs):
    return {"train": xs[::2], "test": xs[1::2]}


def part(s, which):
    return s[which]


def copy_it(xs):
    return list(xs)


def prep(xs):
    return [x * 2 for x in xs]


def fit_a(xs):
    return {"mean": sum(xs) / len(xs)}


def fit_b(xs):
    return {"max": max(xs)}


def fit_c(xs):
    return {"min": min(xs)}


def score(m):
    return {"score": m["mean"] / 100}


# %% run
raw = step(load)
s = step(split, raw)
hold = step(part, s, which="test", protect=True, budget=1)
'''

    def test_w_03_an_alias_of_protected_data_shares_its_budget(self):
        d = project(self.W3_DEFS + '''h2 = step(copy_it, hold)
a = step(fit_a, h2)
b = step(fit_b, h2)
c = step(fit_c, h2)
check_budget("holdout_once", hold, blocking=True)
check_budget("copy_once", h2)
check_confirmatory("a_conf", a)
check_confirmatory("b_conf", b)
check_confirmatory("c_conf", c)
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL check holdout_once (count, blocking): 3 of 1 uses", out)
        self.assertIn("FAIL check copy_once (count): 3 of 1 uses", out)
        ck = checks(d)
        self.assertEqual([ck[n]["ok"] for n in ("a_conf", "b_conf", "c_conf")], [True, False, False])
        self.assertEqual(ck["b_conf"]["detail"], "part was used beyond its budget of 1")
        st = state(d)
        name_of = {k: n["name"] for k, n in st["nodes"].items()}
        tags = {n["name"]: n["tag"] for n in st["nodes"].values() if n["name"].startswith("fit_")}
        self.assertEqual(tags, {"fit_a": "confirmatory", "fit_b": "exploratory", "fit_c": "exploratory"})
        hk = [k for k, n in name_of.items() if n == "part"][0]
        self.assertEqual([n["protected"] for n in st["nodes"].values() if n["name"] == "copy_it"],
                         [{"budget": 1, "alias_of": hk}])
        self.assertEqual([(x["name"], x["used"], sorted(name_of[k] for k in x["consumers"])) for x in st["counts"]["budgets"]],
                         [("part", 3, ["fit_a", "fit_b", "fit_c"])])
        rc, out = wf(d, "submit", "analysis.py")
        self.assertEqual(rc, 2, out)
        self.assertIn("blocking checks failing: holdout_once", out)
        self.assertNotIn("refused", out)  # submit recomputes the kernel's answer
        # a peek through the alias is a use of the holdout
        d = project(self.W3_DEFS + '''h2 = step(copy_it, hold)
a = step(fit_a, h2)
print(len(h2.value))
check_budget("holdout_once", hold, blocking=True)
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL check holdout_once (count, blocking): 2 of 1 uses, 1 peeks", out)
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)
        # legit: a step that changes the data is a use, and what descends from it is free
        d = project(self.W3_DEFS + '''p = step(prep, hold)
m = step(fit_a, p)
sc = step(score, m)
check_budget("holdout_once", hold, blocking=True)
check_confirmatory("is_confirmatory", sc, blocking=True)
''')
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        self.assertEqual(rc, 0, out)
        self.assertIn("ok check holdout_once (count, blocking): 1 of 1 uses", out)
        self.assertIn("ok check is_confirmatory (order, blocking)", out)
        self.assertEqual([n.get("protected") for n in state(d)["nodes"].values() if n["name"] == "prep"], [None])
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 0)


class Phase6(unittest.TestCase):
    """What the behavior experiment's pilot and the real-analysis trial asked for."""

    def test_p_01_a_file_ref_needs_no_fingerprint(self):
        d = project("# %% data\nraw = 0\n")
        data = os.path.join(d, "data.csv")
        write(d, "data.csv", "a,b\n1,2\n3,4\n")
        write(d, "analysis.py", '''# %% data
import csv


def load(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return {"rows": len(rows), "total": sum(int(r["a"]) for r in rows)}


raw = step(load, ref(%r), name="raw")
claim("total", "a sums to {r.total}", r=raw)
''' % data)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("fingerprint sha256:", out)
        self.assertNotIn("warning", out)
        self.assertIn("a sums to 4", out)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertIn("nothing new", out)
        nb = os.path.join(d, "all.ipynb")
        self.assertEqual(wf(d, "export", "analysis.py", "--target", "*", "-o", nb)[0], 0)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out)
        self.assertIn("1 of 1 results match the recorded run.", out)
        write(d, "data.csv", "a,b\n1,2\n3,4\n5,6\n")  # the file changes: the step that reads it is recomputed
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("a sums to 9", out)
        os.rename(data, data + ".gone")
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("no fingerprint was given and it is not a file wf can read", out)
        self.assertNotIn("Traceback", out)

    def test_p_02_a_review_needs_its_verdict(self):
        d = project("# %% a\nraw = step(lambda: {\"n\": 1}, name=\"raw\")\ncheck_reviewed(\"signed\", raw, blocking=True)\n")
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        before = len(ledger_events(d))
        for flags in ([], ["--ok", "--reject"]):
            rc, out = wf(d, "review", "analysis.py", "raw", *flags)
            self.assertEqual((rc, out.strip()), (1, "review takes exactly one verdict: --ok or --reject"))
        self.assertEqual(len(ledger_events(d)), before)  # nothing was recorded
        wf(d, "exec", "analysis.py")
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 2)  # still unreviewed: the gate holds
        self.assertEqual(wf(d, "review", "analysis.py", "raw", "--ok", "--by", "lead")[0], 0)
        wf(d, "exec", "analysis.py")
        self.assertEqual(wf(d, "submit", "analysis.py")[0], 0)


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

### `tests/test_kernel_scenarios.py`

<!-- wf:file tests/test_kernel_scenarios.py -->
````python
"""S18 to S27 and S69: the kernel's acceptance scenarios (plan section 11), end to end through the CLI.

Run: python -m unittest tests.test_kernel_scenarios        (WF_CMD chooses the wf under test, see tests/helpers.py)
"""
import json, os, signal, statistics, subprocess, sys, time, unittest

from tests.helpers import (HERE, ROOT, copy_demo, edit, ledger_events, state, tmpdir, wf, wf_command, wf_env)


def write(d, name, text):
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def first_line(out):
    return out.strip().splitlines()[0]


def steps(d, name=None, cached=False):
    return [e for e in ledger_events(d) if e["t"] == "step" and bool(e.get("cached")) == cached
            and (name is None or e["name"] == name)]


def wait_for(cond, timeout=20.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


class KernelScenarios(unittest.TestCase):
    def test_S18_ref_key_follows_the_fingerprint(self):
        try:
            import duckdb
        except ImportError:
            self.skipTest("duckdb is not installed")
        d = tmpdir("s18")
        db = os.path.join(d, "sales.duckdb")
        con = duckdb.connect(db)
        con.execute("create table sales(id integer, amount double)")
        con.execute("insert into sales values (1, 10.0), (2, 32.5)")
        con.close()
        write(d, "analysis.py", '''# %% sales, by reference
import duckdb


def table_fp(loc):
    path, table = loc.split(":")
    con = duckdb.connect(path, read_only=True)
    n, total = con.execute("select count(*), sum(amount) from " + table).fetchone()
    con.close()
    return "%d rows, sum %r" % (n, total)


def total(loc):
    """Total sales, read in place."""
    path, table = loc.split(":")
    con = duckdb.connect(path, read_only=True)
    v = con.execute("select sum(amount) from " + table).fetchone()[0]
    con.close()
    return {"total": float(v)}


sales = ref("sales.duckdb:sales", table_fp, name="sales")
t = step(total, sales)
''')
        rc1, out1 = wf(d, "exec", "analysis.py")
        rc2, out2 = wf(d, "exec", "analysis.py")
        con = duckdb.connect(db)
        con.execute("insert into sales values (3, 7.5)")
        con.close()
        rc3, out3 = wf(d, "exec", "analysis.py")
        self.assertEqual((rc1, rc2, rc3), (0, 0, 0), out1 + out2 + out3)
        self.assertIn("1 computed", first_line(out1))
        self.assertIn("0 computed, 1 reused", first_line(out2))
        self.assertIn("1 computed", first_line(out3))
        ev = ledger_events(d)
        refs = [e for e in ev if e["t"] == "ref"]
        self.assertEqual([bool(e.get("cached")) for e in refs], [False, True, False])
        self.assertEqual(refs[0]["key"], refs[1]["key"])
        self.assertNotEqual(refs[0]["key"], refs[2]["key"])
        runs = {e["run"]: e["key"] for e in ev if e["t"] == "step" and e["name"] == "total"}
        self.assertEqual(runs[1], runs[2])
        self.assertNotEqual(runs[2], runs[3])
        st = state(d)
        cur = [n for n in st["nodes"].values() if n["kind"] == "ref" and n["current"]]
        self.assertEqual([(n["location"], n["fingerprint"]) for n in cur], [("sales.duckdb:sales", "3 rows, sum 50.0")])
        tot = [n for n in st["nodes"].values() if n["name"] == "total" and n["current"]][0]
        self.assertEqual(tot["digest"]["value"]["total"], 50.0)
        self.assertEqual([i["key"] for i in tot["inputs"]], [cur[0]["key"]])

    def test_S19_registered_digester_in_report_and_monitor(self):
        d = tmpdir("s19")
        write(d, "analysis.py", '''# %% a fitted line
class Line:
    def __init__(self, a, b):
        self.a, self.b = a, b


register_digester(Line, lambda m: {"type": "line", "slope": m.a, "intercept": m.b})


def fit(n):
    """Fit a line."""
    return Line(2.5, -1.0)


m = step(fit, n=3)
check("slope_positive", m, lambda d: d["slope"] > 0)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("line slope=2.5, intercept=-1", out)
        self.assertIn("ok check slope_positive", out)
        n = [n for n in state(d)["nodes"].values() if n["name"] == "fit"][0]
        self.assertEqual(n["digest"], {"type": "line", "slope": 2.5, "intercept": -1.0})

    def test_S20_registered_serializer_round_trips_and_hash_is_stable(self):
        d = tmpdir("s20")
        write(d, "analysis.py", '''# %% polynomials
import json


class Poly:
    def __init__(self, coefs):
        self.coefs = list(coefs)


register_serializer(Poly, lambda p: json.dumps(p.coefs).encode(), lambda b: Poly(json.loads(b)))


def make(n):
    return Poly(range(1, n + 1))


def evaluate(p, x):
    return {"y": sum(c * x ** i for i, c in enumerate(p.coefs)), "kind": type(p).__name__}


p = step(make, n=3)
y = step(evaluate, p, x=2)
''')
        rc1, out1 = wf(d, "exec", "analysis.py")
        rc2, out2 = wf(d, "exec", "analysis.py", "--cold")  # a second process recomputes and compares the hashes
        self.assertEqual((rc1, rc2), (0, 0), out1 + out2)
        made = steps(d, "make")[0]
        self.assertEqual(made["ser"], "custom:__wf__.Poly")
        with open(os.path.join(d, ".wf", "cache", made["key"] + ".bin"), "rb") as f:
            self.assertEqual(f.read(), b"[1, 2, 3]")
        self.assertEqual(steps(d, "evaluate")[0]["digest"]["value"], {"y": 17, "kind": "Poly"})
        ver = [e for e in ledger_events(d) if e["t"] == "verify"]
        self.assertEqual([(e["name"], e["exact"]) for e in ver], [("make", True), ("evaluate", True)])

    def test_S21_two_runs_at_once(self):
        d = tmpdir("s21")
        write(d, "analysis.py", '''# %% slow
import time


def slow(n):
    time.sleep(1.5)
    return {"n": n}


s = step(slow, n=1)
''')
        lock = os.path.join(d, ".wf", "lock")
        held = lambda: os.path.exists(lock) and os.path.getsize(lock) > 0
        a = subprocess.Popen(wf_command() + ["exec", "analysis.py"], cwd=d, env=wf_env(), text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertTrue(wait_for(held), "the first run never took the lock")
        b = subprocess.Popen(wf_command() + ["exec", "analysis.py"], cwd=d, env=wf_env(), text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out_a, out_b = a.communicate(timeout=120)[0], b.communicate(timeout=120)[0]
        self.assertEqual((a.returncode, b.returncode), (0, 0), out_a + out_b)
        self.assertIn("1 computed", first_line(out_a))
        self.assertIn("0 computed, 1 reused", first_line(out_b))  # the second waited for the first
        # a second writer that cannot wait long enough exits 3 and names the holder
        edit(d, lambda s: s.replace("n=1", "n=2"))
        a = subprocess.Popen(wf_command() + ["exec", "analysis.py"], cwd=d, env=wf_env(), text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertTrue(wait_for(held), "the run never took the lock")
        r = subprocess.run(wf_command() + ["exec", "analysis.py"], cwd=d, env=dict(wf_env(), WF_LOCK_TIMEOUT="0.3"),
                           text=True, capture_output=True, timeout=60)
        a.communicate(timeout=120)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("pid %d: wf exec analysis.py" % a.pid, r.stdout)
        raw = read(os.path.join(d, ".wf", "ledger.jsonl"))
        self.assertTrue(raw.endswith("\n"))
        ev = [json.loads(l) for l in raw.splitlines()]
        self.assertEqual([e["seq"] for e in ev], list(range(1, len(ev) + 1)))
        self.assertEqual([e["run"] for e in ev if e["t"] in ("run_start", "run_end")], [1, 1, 2, 2, 3, 3])
        self.assertEqual([e["run"] for e in ev], sorted(e["run"] for e in ev))  # no interleaving

    def test_S22_killed_run_recovers_and_torn_line_is_repaired(self):
        d = tmpdir("s22")
        write(d, "analysis.py", '''# %% quick
def quick(n):
    return {"n": n}


q = step(quick, n=1)

# %% slow
import time


def slow(q):
    time.sleep(60)
    return {"n": q["n"] + 1}


s = step(slow, q)
''')
        p = subprocess.Popen(wf_command() + ["exec", "analysis.py"], cwd=d, env=wf_env(),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        led = os.path.join(d, ".wf", "ledger.jsonl")
        self.assertTrue(wait_for(lambda: os.path.exists(led) and '"i": 0' in read(led)))
        time.sleep(0.3)  # inside the slow step now
        p.send_signal(signal.SIGKILL)
        p.wait(timeout=30)
        torn = '{"seq": 99, "t": "step", "run": 1, "ts": 1.0, "na'
        with open(led, "a") as f:  # what a kill in the middle of a write leaves behind
            f.write(torn)
        edit(d, lambda s: s.replace("time.sleep(60)", "time.sleep(0)"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("1 computed, 1 reused", first_line(out))
        self.assertIn("repaired the ledger: cut a torn last line of %d bytes" % len(torn), out)
        ev = ledger_events(d)
        rep = [e for e in ev if e["t"] == "repair"]
        self.assertEqual(len(rep), 1)
        self.assertEqual((rep[0]["dropped_bytes"], rep[0]["dropped"]), (len(torn), torn))
        self.assertEqual([e["seq"] for e in ev], list(range(1, len(ev) + 1)))
        self.assertEqual(state(d)["meta"]["status"], "ok")

    def test_S23_local_module_edit_recomputes_dependents(self):
        d = tmpdir("s23")
        write(d, "helpers_mod.py", "def scale(x):\n    return x * 2\n")
        write(d, "analysis.py", '''# %% steps
import helpers_mod
from helpers_mod import scale


def via_module(n):
    return {"v": helpers_mod.scale(n)}


def via_import(n):
    return {"v": scale(n) + 1}


def unrelated(n):
    return {"v": n}


a = step(via_module, n=3)
b = step(via_import, n=3)
c = step(unrelated, n=3)
''')
        rc1, out1 = wf(d, "exec", "analysis.py")
        edit(d, lambda s: s.replace("x * 2", "x * 3 + 0"), name="helpers_mod.py")
        rc2, out2 = wf(d, "exec", "analysis.py")
        self.assertEqual((rc1, rc2), (0, 0), out1 + out2)
        self.assertIn("2 computed, 1 reused", first_line(out2))
        cur = {n["name"]: n for n in state(d)["nodes"].values() if n["current"]}
        self.assertEqual((cur["via_module"]["digest"]["value"]["v"], cur["via_import"]["digest"]["value"]["v"]), (9, 10))
        self.assertIn("mod:helpers_mod", cur["via_module"]["fp"])
        self.assertIn("mod:helpers_mod", cur["via_import"]["fp"])
        self.assertNotIn("mod:helpers_mod", cur["unrelated"]["fp"])

    def test_S24_literal_file_path_is_an_undeclared_input(self):
        d = tmpdir("s24")
        write(d, "data.csv", "x\n1\n2\n")
        write(d, "analysis.py", '''# %% load
import pandas as pd


def load():
    return pd.read_csv("data.csv")


t = step(load)
''')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn('warning: undeclared input: load reads "data.csv" by a literal path', out)
        self.assertTrue(any("data.csv" in w for w in steps(d, "load")[0]["warnings"]))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertLessEqual(len(out.strip().splitlines()), 3, out)  # said once, when the step ran

    def test_S25_large_ledger_stays_fast(self):
        d = tmpdir("s25")
        r = subprocess.run([sys.executable, os.path.join(HERE, "fixtures", "large", "make_large.py"), d],
                           text=True, capture_output=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])

        def timed(*args):
            t0 = time.perf_counter()
            rc, out = wf(d, *args)
            return time.perf_counter() - t0, rc, out

        start = statistics.median(timed("--version")[0] for _ in range(3))
        ex = [timed("exec", "analysis.py") for _ in range(3)]
        vw = [timed("view", "analysis.py") for _ in range(3)]
        t_ex, t_vw = statistics.median(x[0] for x in ex), statistics.median(x[0] for x in vw)
        rc, out = ex[-1][1], ex[-1][2]
        self.assertEqual(rc, 0, out)
        self.assertIn("0 computed", first_line(out))
        self.assertLessEqual(len(out.strip().splitlines()), 3, out)
        st = state(d)
        self.assertGreaterEqual(len(st["events"]), 20000)
        self.assertGreaterEqual(len(st["nodes"]), 1000)
        print("\nS25: %d events, %d nodes; startup %.2fs, unchanged exec %.2fs, view %.2fs"
              % (len(st["events"]), len(st["nodes"]), start, t_ex, t_vw))
        self.assertLess(t_ex - start, 2.0)
        self.assertLess(t_vw - start, 3.0)

    def test_S26_apply_a_valid_and_an_invalid_patch(self):
        d = copy_demo()
        sha = state(d)["meta"]["script_sha"]
        script = os.path.join(d, "analysis.py")
        with open(script, encoding="utf-8") as f:
            before = f.read()
        head = {"wf_patch": 2, "script": "analysis.py", "script_sha": sha, "title": "checks added from the monitor"}
        bad = dict(head, checks=[{"form": "rows", "name": "join_keeps_rows", "on": "nope", "n": 1},
                                 {"form": "python", "name": "x", "on": "panel", "src": "import os"}])
        good = dict(head, checks=[{"form": "rows", "name": "panel_has_rows", "on": "panel", "n": 1}])
        pd = tmpdir("patch")
        for name, p in (("bad.json", bad), ("good.json", good)):
            write(pd, name, json.dumps(p))
        rc, out = wf(d, "apply", "analysis.py", os.path.join(pd, "bad.json"))
        with open(script, encoding="utf-8") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual(rc, 1, out)
        for why in ("not applied", "check 1: a check named 'join_keeps_rows' is already in the script",
                    'check 1: on "nope" is not the var of a current recorded result', "check 2: the form must be one of"):
            self.assertIn(why, out)
        rc, out = wf(d, "apply", "analysis.py", os.path.join(pd, "good.json"))
        self.assertEqual(rc, 0, out)
        with open(script, encoding="utf-8") as f:
            self.assertEqual(f.read(), before + '\n\n# %% checks added from the monitor\ncheck("panel_has_rows", panel, lambda d: d["rows"] >= 1)\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("ok check panel_has_rows", out)
        self.assertTrue({c["name"]: c for c in state(d)["checks"]}["panel_has_rows"]["ok"])
        rc, out = wf(d, "apply", "analysis.py", os.path.join(pd, "good.json"))  # the script changed: now stale
        self.assertEqual(rc, 1, out)
        self.assertIn("the script changed after the patch was made", out)

    def test_S27_for_loops_over_literal_lists_in_the_plan(self):
        d = tmpdir("s27")
        write(d, "analysis.py", '''# %% helpers
def est(spec):
    """Estimate one specification."""
    return {"spec": spec}


def score(r, k):
    """Score a fit."""
    return {"k": k}

# %% loops
fits = {}
for s in ["naive", "adjusted", "ancova"]:
    fits[s] = step(est, spec=s, name="est_" + s)
scores = []
for k in range(2):
    scores.append(step(score, fits["ancova"], k=k, name="score_%d" % k))
for s in ("naive", "ancova"):
    check("has_" + s, fits[s], lambda d: d["spec"] != "")
''')
        rc, out = wf(d, "plan", "analysis.py")
        self.assertEqual(rc, 0, out)
        pl = state(d)["plan"]
        ids = ["fits[naive]", "fits[adjusted]", "fits[ancova]", "scores[0]", "scores[1]"]
        self.assertEqual([n["id"] for n in pl["nodes"]], ids)
        self.assertEqual([n["label"] for n in pl["nodes"]], ["est_naive", "est_adjusted", "est_ancova", "score_0", "score_1"])
        self.assertFalse(any(n["dynamic"] for n in pl["nodes"]))
        self.assertEqual(pl["nodes"][3]["inputs"], ["fits[ancova]"])
        self.assertEqual([(c["name"], c["on"]) for c in pl["checks"]], [("has_naive", ["fits[naive]"]), ("has_ancova", ["fits[ancova]"])])
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertEqual([e["var"] for e in steps(d)], ids)  # the run records the same variables at the call site

    def test_S69_log_kind_takes_only_the_event_types(self):
        with open(os.path.join(ROOT, "contracts", "ledger.schema.json"), encoding="utf-8") as f:
            kinds = list(dict.fromkeys(ev["properties"]["t"]["const"] for ev in json.load(f)["anyOf"]))
        self.assertEqual(kinds, ["run_start", "run_end", "cell", "step", "verify", "decide", "count", "ref", "check",
                                 "claim", "review", "peek", "repair"])  # the table of plan 4.3, in its order
        d = tmpdir("s69")
        write(d, "analysis.py", '# %% one\ndef one():\n    return {"x": 1}\n\nr = step(one)\n'
                                'check("x_is_one", r, lambda d: d["x"] == 1)\n')
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        before = read(os.path.join(d, ".wf", "ledger.jsonl"))
        for bad in ("bogus", "steps", "STEP", ""):  # no event can have it: name the kinds, in find's wording (S62)
            rc, out = wf(d, "log", "analysis.py", "--kind", bad)
            self.assertEqual((rc, out.strip()), (1, "--kind is one of %s, not '%s'" % (", ".join(kinds), bad)))
        rc, out = wf(d, "log", "analysis.py", "--kind", "a\nb\x1b[2J" + "x" * 200)  # printed on one line, escaped and cut
        self.assertEqual((rc, len(out.strip().splitlines())), (1, 1), out)
        self.assertIn("not 'a\\nb\\x1b[2J", out)
        self.assertLess(len(out), 400)
        for kind in kinds:  # every type of 4.3 is taken; one that no event has answers as before, exit 0
            rc, out = wf(d, "log", "analysis.py", "--kind", kind)
            got = {l.split()[3] for l in out.splitlines() if l != "no event matches"}
            self.assertEqual((rc, got or {kind}), (0, {kind}), out)
        self.assertEqual(wf(d, "log", "analysis.py", "--kind", "peek"), (0, "no event matches\n"))
        self.assertEqual(len(wf(d, "log", "analysis.py", "--kind", "check")[1].splitlines()), 1)
        rc, out = wf(d, "log", "--help")
        self.assertEqual(rc, 0, out)
        self.assertIn("one event type: " + ", ".join(kinds), " ".join(out.split()))  # the help prints the same list
        self.assertEqual(read(os.path.join(d, ".wf", "ledger.jsonl")), before)  # log only reads


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

### `tests/test_layout.py`

<!-- wf:file tests/test_layout.py -->
````python
"""The packaging rules of contracts/README.md, checked on every module of wf/ (so phase 5 can concatenate them).

1. Siblings are imported only as top-level `from .module import names` or `from . import modules`.
2. No two modules define the same top-level name.
3. Module-level imports are standard library only (I9).
"""
import ast, os, sys, unittest

from tests.helpers import ROOT

PKG = os.path.join(ROOT, "wf")
ORDER_FREE = {"__all__", "__version__"}


def modules():
    for f in sorted(os.listdir(PKG)):
        if f.endswith(".py"):
            with open(os.path.join(PKG, f), encoding="utf-8") as fh:
                yield f, ast.parse(fh.read(), f)


def top_names(tree):
    out = set()
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        out.add(x.id)
    return out - ORDER_FREE


class Layout(unittest.TestCase):
    def test_sibling_imports_are_top_level_and_relative(self):
        for f, tree in modules():
            top = set(map(id, tree.body))
            for n in ast.walk(tree):
                if isinstance(n, ast.ImportFrom) and n.level:
                    self.assertIn(id(n), top, "%s:%d relative import inside a block" % (f, n.lineno))
                    self.assertEqual(n.level, 1, "%s:%d" % (f, n.lineno))
                if isinstance(n, ast.Import) and any(a.name == "wf" or a.name.startswith("wf.") for a in n.names):
                    self.fail("%s:%d imports wf by absolute name" % (f, n.lineno))
                if isinstance(n, ast.ImportFrom) and not n.level and (n.module or "").split(".")[0] == "wf":
                    self.fail("%s:%d imports from wf by absolute name" % (f, n.lineno))

    def test_no_duplicate_top_level_names(self):
        seen = {}
        for f, tree in modules():
            for name in top_names(tree):
                self.assertNotIn(name, seen, "%s defines %s, already defined in %s" % (f, name, seen.get(name)))
                seen[name] = f

    def test_module_level_imports_are_stdlib(self):
        std = set(sys.stdlib_module_names)
        for f, tree in modules():
            for n in tree.body:
                if isinstance(n, ast.Import):
                    for a in n.names:
                        self.assertIn(a.name.split(".")[0], std, "%s:%d imports %s at module level" % (f, n.lineno, a.name))
                elif isinstance(n, ast.ImportFrom) and not n.level:
                    self.assertIn(n.module.split(".")[0], std, "%s:%d imports %s at module level" % (f, n.lineno, n.module))


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

### `tests/test_monitor_browser.py`

<!-- wf:file tests/test_monitor_browser.py -->
````python
"""S28 to S33: the monitor page in a real browser (plan sections 4.9 and 11; contracts/README.md sections 5, 10 to 12).

The pages are rendered here with wf.monitor.render (or by `wf view` for S33) and opened from file:// in headless
Chromium through Playwright, driven from Node by tests/browser/driver.js. The driver reports what it saw; these
tests judge it. They skip with a message only when node or Playwright is missing.

Run: python -m unittest tests.test_monitor_browser
"""
import ast, gzip, json, os, random, re, shutil, subprocess, unittest

from tests.helpers import FIXTURES, HERE, ROOT, island, needs, run_notebook, tmpdir, wf

DRIVER = os.path.join(HERE, "browser", "driver.js")
TEMPLATE = os.path.join(ROOT, "wf", "monitor.template.html")
CHECK_VERBS = {"check", "check_rows", "check_budget", "check_lineage", "check_confirmatory", "check_reviewed"}


def _node():
    for c in (os.environ.get("WF_NODE"), shutil.which("node"), os.path.expanduser("~/.local/node/bin/node")):
        if c and os.path.exists(c):
            return c
    return None


def _playwright(node):
    cands = [os.environ.get("WF_PLAYWRIGHT")]
    if node:
        cands.append(os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(node))), "lib", "node_modules", "playwright"))
        try:
            r = subprocess.run([node, "-p", "require.resolve('playwright/package.json')"], capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                cands.append(os.path.dirname(r.stdout.strip()))
        except (OSError, subprocess.SubprocessError):
            pass
    for c in cands:
        if c and os.path.exists(os.path.join(c, "package.json")):
            return c
    return None


NODE = _node()
PLAYWRIGHT = _playwright(NODE)
SKIP = (None if NODE and PLAYWRIGHT else
        "browser tests need Node and Playwright: %s" % ("node not found (set WF_NODE)" if not NODE else
                                                          "playwright not found (set WF_PLAYWRIGHT to its package folder)"))


def drive(job, timeout=300):
    """Run one driver job; return its result, or fail with the driver's error."""
    d = tmpdir("job")
    p = os.path.join(d, "job.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(job, f)
    r = subprocess.run([NODE, DRIVER, p], capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, WF_PLAYWRIGHT=PLAYWRIGHT))
    try:
        out = json.loads(r.stdout)
    except ValueError:
        raise AssertionError("driver printed no JSON (exit %d):\n%s\n%s" % (r.returncode, r.stdout[-2000:], r.stderr[-2000:]))
    if "error" in out:
        raise AssertionError("driver failed: " + out["error"])
    return out["result"]


def url(path):
    return "file://" + os.path.abspath(path)


def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def derived_replay_state(events, k):
    """contracts/README.md section 5, from derive() on the ledger prefix: what the page must show at position k."""
    from wf.derive import derive
    pre = derive([e for e in events if e["seq"] <= k])
    nodes = {key: {"current": n["current"]} for key, n in pre["nodes"].items()}
    badges = {key: [] for key in nodes}
    for c in pre["checks"]:
        last = {}
        for h in c["history"]:
            if h["on"] and h["on"][0] in badges:
                last[h["on"][0]] = h
        for key, h in last.items():
            badges[key].append([c["name"], h["ok"]])
    return {"nodes": nodes, "claims": {c["name"]: {"live": c["live"]} for c in pre["claims"]},
            "badges": {key: sorted(v) for key, v in badges.items()}}


# contracts/README.md section 11: the slots of each form of a patch check, and the line wf apply writes for it
PATCH_SLOTS = {"rows": {"n"}, "nulls": set(), "field": {"field", "op", "value"}, "keep": {"other"}, "budget": set(),
               "notfrom": {"other"}, "from": {"fn"}, "reviewed": set(), "conf": set()}


def py_ref(ref):
    """A reference as Python: res[k] -> res["k"], x[0] -> x[0], clean -> clean; (V) an integer only when the key is
    a canonical integer (res[007] -> res["007"]), and a key may hold brackets (res[a]b] -> res["a]b"])."""
    m = re.fullmatch(r"(?s)([^\[\]]+)\[(.*)\]", ref)
    if not (m and m.group(1).isidentifier()):
        return ref
    return "%s[%s]" % (m.group(1), m.group(2) if re.fullmatch(r"0|-?[1-9][0-9]*", m.group(2))
                       else json.dumps(m.group(2), ensure_ascii=False))


def section11_line(c):
    n, r = json.dumps(c["name"]), py_ref(c["on"])
    line = {"rows": lambda: 'check(%s, %s, lambda d: d["rows"] >= %d)' % (n, r, c["n"]),
            "nulls": lambda: 'check(%s, %s, lambda d: d["nulls"] == 0)' % (n, r),
            "field": lambda: "check(%s, %s, lambda d: d[%s] %s %s)" % (n, r, json.dumps(c["field"]), c["op"], c["value"]),
            "keep": lambda: "check_rows(%s, %s, %s)" % (n, r, py_ref(c["other"])),
            "budget": lambda: "check_budget(%s, %s)" % (n, r),
            "notfrom": lambda: "check_lineage(%s, %s, must_not=[%s])" % (n, r, py_ref(c["other"])),
            "from": lambda: "check_lineage(%s, %s, must=[%s])" % (n, r, json.dumps(c["fn"])),
            "reviewed": lambda: "check_reviewed(%s, %s)" % (n, r),
            "conf": lambda: "check_confirmatory(%s, %s)" % (n, r)}[c["form"]]()
    return line[:-1] + ", blocking=True)" if c.get("blocking") else line


def patch_errors(c, refs, used):
    """What section 11 refuses in one check of a patch, given the island's references and the names already taken."""
    if c.get("form") not in PATCH_SLOTS:
        return ["unknown form %r" % c.get("form")]
    slots, out = PATCH_SLOTS[c["form"]], []
    if not ({"form", "name", "on"} | slots) <= set(c) <= {"form", "name", "on", "blocking"} | slots:
        out.append("keys %s" % sorted(c))
    if not (isinstance(c.get("name"), str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,119}", c["name"])) or c.get("name") in used:
        out.append("name %r" % c.get("name"))
    for k in ("on", "other"):
        if k in c and c[k] not in refs:
            out.append("%s %r is not a current result's var" % (k, c[k]))
    if "blocking" in c and not isinstance(c["blocking"], bool):
        out.append("blocking")
    if "n" in slots and not (type(c.get("n")) is int and c["n"] >= 1):
        out.append("n")
    if "field" in slots and not (isinstance(c.get("field"), str) and c.get("op") in ("<", "<=", ">", ">=", "==", "!=")
                                 and isinstance(c.get("value"), str)
                                 and re.fullmatch(r"-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?", c["value"])):
        out.append("field/op/value")
    if "fn" in slots and not (isinstance(c.get("fn"), str) and c["fn"].isidentifier()):
        out.append("fn")
    return out


def clean(log):
    """What a page must never do: console errors or warnings, uncaught errors, dialogs, network requests."""
    return {k: log[k] for k in ("console", "pageerrors", "dialogs", "requests") if log.get(k)}


HOSTILE = '</script><img src=x onerror="window.__pwned=1"><!-- <b>bold</b> -->'
HOSTILE_SCRIPT = r'''# %% setup </script><img src=x onerror="window.__pwned=1"> <!--
WF_TITLE = "Title </script><script>window.__pwned=1</script> <!-- end"
WF_NOTE = "Note </script><img src=x onerror=window.__pwned=1>"
H = HOSTILE_VALUE


def make(n):
    """Doc </script><img src=x onerror=window.__pwned=1>"""
    print("printed " + H)
    return {"v": n, "s": H, "big": 2 ** 60 + 1}


def grow(r):
    return {"v": r["v"] + 1, "s": r["s"] + "<i>x</i>"}


# %% look </script><svg onload=window.__pwned=1>
print("look output " + H)

# %% steps <img src=x onerror="window.__pwned=1">
a = step(make, 3, name="s" + H)
b = step(grow, a, name="g<svg onload=window.__pwned=1>")
d = decide("d" + H, {"k": H}, why="why " + H)
check("c" + H, a, lambda r: (r["v"] > 0, "detail " + H), note="note " + H)
check("f<b>flag</b>", b, lambda r: (r["v"] > 100, "flag " + H))
claim("cl" + H, "claim " + H + " {r.v} and {q.v}", r=a, q=b)
'''.replace("HOSTILE_VALUE", repr(HOSTILE))


@needs("tests/fixtures/poc/island.json", "tests/fixtures/poc/ledger.jsonl", "tests/fixtures/large/island.json.gz")
@unittest.skipIf(SKIP, SKIP)
class MonitorBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from wf.monitor import render
        d = tmpdir("monitor")
        with open(os.path.join(FIXTURES, "poc", "island.json"), encoding="utf-8") as f:
            cls.poc = json.load(f)
        with gzip.open(os.path.join(FIXTURES, "large", "island.json.gz"), "rt", encoding="utf-8") as f:
            cls.large = json.load(f)
        cls.poc_html, cls.large_html = os.path.join(d, "poc.html"), os.path.join(d, "large.html")
        for path, isl in ((cls.poc_html, cls.poc), (cls.large_html, cls.large)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(render(isl))
        cls._scans = {}

    def scan(self, name):
        if name not in self._scans:
            path = self.poc_html if name == "poc" else self.large_html
            self._scans[name] = drive({"kind": "scan", "url": url(path), "widths": [380, 390, 1320],
                                       "search": "join_vendor" if name == "poc" else "c49_03"})
        return self._scans[name]

    def test_S28_replay_equivalence(self):
        events = read_jsonl(os.path.join(FIXTURES, "poc", "ledger.jsonl"))
        seqs = [e["seq"] for e in events]
        positions = sorted({0, seqs[-1]} | set(random.Random(28).sample(seqs[:-1], 18)))
        self.assertEqual(len(positions), 20)
        r = drive({"kind": "replay", "url": url(self.poc_html), "positions": positions})
        self.assertEqual(clean(r["log"]), {})
        for k, page in zip(positions, r["states"]):
            page["badges"] = {key: sorted(v) for key, v in page["badges"].items()}
            self.assertEqual(page, derived_replay_state(events, k), "replay state at position %d" % k)
        self.assertEqual(r["states"][0], {"nodes": {}, "claims": {}, "badges": {}})
        self.assertTrue(all(x["nodes"] > 0 and x["detail"] > 0 for x in r["drawn"]), r["drawn"])

    def test_S29_large_fixture_opens_fast_with_groups_collapsed(self):
        self.assertGreaterEqual(len(self.large["nodes"]), 1000)
        r = drive({"kind": "large", "url": url(self.large_html), "search": "c49_03"})
        self.assertEqual(clean(r["log"]), {})
        self.assertLess(r["log"]["openMs"], 3000, "open to first render, wall clock")
        self.assertLessEqual(r["boxes"], 80, r)
        self.assertGreaterEqual(r["groups"], 10, r)
        self.assertGreater(r["boxesExpanded"], r["boxes"], "expanding a group draws its members")
        self.assertGreater(r["boxesExpandedByKeyboard"], r["boxesExpanded"], "Enter, Enter on a group draws its members")
        self.assertGreaterEqual(r["searchHits"], 1)
        self.assertEqual(r["searchSelected"], "c49_03")
        self.assertEqual(r["focusedAfterSearch"] is not None, True, "the found node takes the focus")
        self.assertLess(r["replayStepMs"], 1000)
        self.assertGreater(r["stateSize"], 100)
        self.assertLess(max(r["views"].values()), 2000, r["views"])

    def test_S30_offline_from_file(self):
        with open(TEMPLATE, encoding="utf-8") as f:
            tpl = f.read()
        for pat in (r"https?://", r"<link\b", r"@import", r"url\((?!#)",r"<img\b", r"<iframe\b", r"\bfetch\(", r"XMLHttpRequest",
                    r"WebSocket", r"EventSource", r"sendBeacon", r"\bimport\(", r"\balert\(", r"\bconfirm\(", r"\bprompt\(",
                    r"localStorage", r"indexedDB"):
            self.assertIsNone(re.search(pat, tpl), "template contains " + pat)
        for name in ("poc", "large"):
            for res in self.scan(name):
                self.assertEqual(res["protocol"], "file:")
                self.assertEqual(clean(res["log"]), {}, "%s at %d px" % (name, res["width"]))
        # in the page, from file:// and with no request: a patch for wf apply (section 11) and a notebook (section 10)
        res = self.scan("poc")[-1]
        patch = json.loads(res["patch"]["text"])
        self.assertEqual(res["patch"]["name"], "wf-patch.json")
        self.assertEqual(json.loads(res["patchShown"]), patch)
        self.assertEqual(set(patch), {"wf_patch", "script", "script_sha", "title", "checks"})
        self.assertEqual((patch["wf_patch"], patch["script"], patch["script_sha"], patch["title"]),
                         (2, "analysis.py", self.poc["meta"]["script_sha"], "checks added from the monitor"))
        self.assertEqual([c["form"] for c in patch["checks"]], ["nulls", "rows", "field", "keep", "from"])
        cur = [n["var"] for n in self.poc["nodes"].values() if n["current"] and n.get("var")]
        refs = {n["var"] for n in self.poc["nodes"].values() if n["current"] and n.get("var") and n["kind"] != "count"
                and cur.count(n["var"]) == 1}  # V: a var several current results share is refused
        used = {c["name"] for c in self.poc["checks"]} | {c["name"] for c in self.poc["plan"]["checks"]}
        lines = []
        for c, shown in zip(patch["checks"], res["previews"]):
            self.assertEqual(patch_errors(c, refs, used), [], c)
            used.add(c["name"])
            line = section11_line(c)
            self.assertEqual(shown, line, "the preview is the line wf apply writes")
            call = ast.parse(line).body[0].value
            self.assertIn(call.func.id, CHECK_VERBS)
            self.assertEqual(call.args[0].value, c["name"])
            lines.append(line)
        self.assertEqual(len(lines), 5)
        self.assertEqual(res["patchLines"], "# %% checks added from the monitor\n" + "\n".join(lines))
        self.assertEqual(patch["checks"][1], dict(patch["checks"][1], n=5, blocking=True))
        self.assertTrue(lines[1].endswith(", blocking=True)"))
        self.assertEqual((patch["checks"][2]["field"], patch["checks"][2]["op"], patch["checks"][2]["value"]), ("max_smd", "<=", "1e-3"))
        self.assertEqual((patch["checks"][4]["fn"], patch["checks"][4]["name"]), ("validate_model", "from_validate"))
        self.assertNotIn("blocking", patch["checks"][2])
        nb = json.loads(res["notebook"]["text"])
        self.assertTrue(res["notebook"]["name"].endswith(".ipynb"))
        md = "".join(nb["cells"][0]["source"])
        self.assertIn("**Overrides in effect:** `{", md)
        self.assertIn("the claims keep their original wording", md)
        self.assertIn("UTC).", md)
        self.assertIn("claims keep their original wording", res["whatif"])
        self.assertEqual("".join(nb["cells"][1]["source"]), self.poc["export"]["shim"])
        self.assertEqual(nb["cells"][-1]["source"], ["wf_report()"])
        self.assertEqual(res["exportTargets"][0], "*")
        # the downloaded notebook runs with no wf and no agent (I12); the override repeats the recorded value
        p = os.path.join(tmpdir("pagenb"), res["notebook"]["name"])
        with open(p, "w", encoding="utf-8") as f:
            f.write(res["notebook"]["text"])
        rc, out = run_notebook(p)
        self.assertEqual(rc, 0, out[-2000:])
        self.assertIn("15 of 15 results match the recorded run.", out)

    def test_S31_390px_no_sideways_scroll(self):
        for name in ("poc", "large"):
            for res in self.scan(name):
                for v, o in res["views"].items():
                    if res["width"] < 1000:
                        self.assertLessEqual(o["over"], 0, "%s at %d px, view %s: %s" % (name, res["width"], v, o["bad"]))
                self.assertEqual(clean(res["log"]), {}, "%s at %d px" % (name, res["width"]))
            self.assertEqual(len(self.scan(name)[0]["views"]) >= 8, True)

    def test_S32_keyboard_only(self):
        r = drive({"kind": "keyboard", "url": url(self.poc_html), "search": "confirm"})
        self.assertEqual(clean(r["log"]), {})
        for v, x in r["views"].items():
            self.assertGreater(x["expected"], 10, v)
            self.assertEqual(x["missing"], [], "view %s: not reachable with Tab" % v)
            self.assertEqual(x["invisible"], [], "view %s: focus not visible" % v)
        self.assertTrue(r["enterSelects"])
        self.assertEqual(r["enterAgain"], {"id": "detail", "vis": True})
        self.assertTrue(r["searchEnter"])
        self.assertEqual(r["slider"]["after"], 1, r["slider"])

    def assertInert(self, r, shown):
        """Nothing became markup or ran, and every hostile string is on the page as text."""
        self.assertEqual(clean(r["log"]), {})
        dom = r["dom"]
        self.assertIsNone(dom["pwned"])
        self.assertEqual((dom["img"], dom["iframe"], dom["scripts"], dom["bold"], dom["onAttrs"], dom["comments"]), (0, 0, 2, 0, [], 0), dom)
        text = r["text"] + "\n".join(r["details"])
        for s in shown:
            self.assertIn(s, text, "shown as text: " + s)

    def test_S33_hostile_strings_stay_text(self):
        # 1. a ledger written by `wf exec` from a script whose names, notes, titles and output are markup
        d = tmpdir("hostile")
        with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
            f.write(HOSTILE_SCRIPT)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        rc, out = wf(d, "view", "analysis.py")
        self.assertEqual(rc, 0, out)
        page = os.path.join(d, "monitor.html")
        with open(page, encoding="utf-8") as f:
            html = f.read()
        body = re.search(r'<script type="application/json" id="wf-data">(.*?)</script>', html, re.S).group(1)
        self.assertNotIn("<", body, "gap 12: every '<' in the island is written as \\u003c")
        self.assertIn("s" + HOSTILE, {n["name"] for n in island(page)["nodes"].values()})
        r = drive({"kind": "hostile", "url": url(page), "search": "s</script>"})
        self.assertInert(r, ("s" + HOSTILE, "why " + HOSTILE, "note " + HOSTILE, "detail " + HOSTILE, "printed " + HOSTILE,
                             "look output " + HOSTILE, "f<b>flag</b>", "steps <img src=x onerror=\"window.__pwned=1\">",
                             "Note </script><img src=x onerror=window.__pwned=1>"))
        self.assertEqual(r["dom"]["title"], "Title </script><script>window.__pwned=1</script> <!-- end")
        self.assertTrue(r["notebooks"])
        for nb in r["notebooks"]:
            self.assertIn(HOSTILE, "".join("".join(c["source"]) for c in json.loads(nb)["cells"]))
        # gap 18: an integer beyond 2^53 travels as a string and is shown as given
        self.assertEqual(r["detailBig"], {"island": str(2 ** 60 + 1), "shown": str(2 ** 60 + 1)})
        # 2. the island additions of contracts section 12 (environment, warnings, a by-reference node, serializer), same strings
        from tests.schemacheck import errors
        from wf.monitor import render
        isl = hostile_additions(self.poc)
        with open(os.path.join(ROOT, "contracts", "island.schema.json"), encoding="utf-8") as f:
            self.assertEqual(errors(isl, json.load(f)), [])
        page2 = os.path.join(d, "additions.html")
        with open(page2, "w", encoding="utf-8") as f:
            f.write(render(isl))
        r = drive({"kind": "hostile", "url": url(page2), "search": "ref<"})
        self.assertGreaterEqual(r["searchHits"], 1)
        self.assertInert(r, ("python 3.11 " + HOSTILE, "pandas" + HOSTILE, "literal path " + HOSTILE, "import * " + HOSTILE,
                             "warehouse.duckdb#" + HOSTILE, "fp " + HOSTILE, "custom:" + HOSTILE, "ref" + HOSTILE))

    def test_export_after_cells_were_removed_without_a_rerun(self):
        d = tmpdir("gone")
        script = os.path.join(d, "analysis.py")
        with open(script, "w", encoding="utf-8") as f:
            f.write(GONE_SCRIPT)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        with open(script, "w", encoding="utf-8") as f:
            f.write(GONE_SCRIPT.split("# %% b")[0])  # cells b and c removed, and the script not run again
        rc, out = wf(d, "view", "analysis.py")
        self.assertEqual(rc, 0, out)
        js, job = os.path.join(d, "gone.js"), os.path.join(d, "job.json")
        with open(js, "w", encoding="utf-8") as f:
            f.write(GONE_JS)
        with open(job, "w", encoding="utf-8") as f:
            json.dump({"url": url(os.path.join(d, "monitor.html"))}, f)
        p = subprocess.run([NODE, js, job], capture_output=True, text=True, timeout=300, env=dict(os.environ, WF_PLAYWRIGHT=PLAYWRIGHT))
        r = json.loads(p.stdout or "{}")
        self.assertNotIn("error", r, r.get("error"))
        self.assertEqual(clean(r["log"]), {})  # no TypeError, no console error
        self.assertEqual(set(r["targets"]), {"*", "claim:c"} | {k for k in island(os.path.join(d, "monitor.html"))["nodes"]})
        self.assertEqual(r["built"], ["stale"] * len(r["targets"]))
        for seen in r["seen"] + [r["fromClaim"]]:
            self.assertIn("rerun the script before exporting", seen["info"], seen)
            self.assertEqual((seen["text"], seen["download"], seen["copy"]), ("", False, False), seen)
        self.assertEqual(r["fromClaim"]["target"], "claim:c")
        self.assertNotIn("downloads", r)


# Item 4 of the second hardening round: a script that loses cells after its last run, rebuilt with `wf view` and no rerun.
GONE_SCRIPT = '''# %% a
def f(n):
    return {"v": float(n)}


x = step(f, 1, name="x")

# %% b
y = step(f, 2, name="y")

# %% c
claim("c", "x is {r.v} and y is {q.v}", r=x, q=y)
'''

# Open the page, go to the Export view and pick every target; then the claim's own export button. Report what each showed.
GONE_JS = r"""'use strict';
const fs = require('fs');
const {chromium} = require(process.env.WF_PLAYWRIGHT);
(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const out = {log: {console: [], pageerrors: [], dialogs: [], requests: []}, seen: []};
  const browser = await chromium.launch({headless: true});
  try {
    const ctx = await browser.newContext({acceptDownloads: true});
    const page = await ctx.newPage();
    page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') out.log.console.push(m.type() + ': ' + m.text()); });
    page.on('pageerror', e => out.log.pageerrors.push(String(e && e.stack || e)));
    page.on('dialog', d => { out.log.dialogs.push(d.message()); d.dismiss().catch(() => {}); });
    page.on('request', r => { if (r.url() !== job.url && !/^(blob|data):/.test(r.url())) out.log.requests.push(r.url()); });
    page.on('download', d => { out.downloads = (out.downloads || 0) + 1; });
    await page.goto(job.url, {waitUntil: 'load'});
    await page.waitForFunction(() => window.__wfReady !== undefined, null, {timeout: 20000});
    const show = async v => {
      await page.evaluate(h => { location.hash = '#' + h; }, v);
      await page.waitForFunction(h => !document.getElementById('v-' + h).hidden, v);
    };
    const look = () => page.evaluate(() => ({target: document.getElementById('ex-target').value,
      info: document.getElementById('ex-info').textContent, text: document.getElementById('ex-text').value,
      download: !document.getElementById('ex-dl').hidden, copy: !document.getElementById('ex-copy').disabled}));
    await show('export');
    out.targets = await page.$$eval('#ex-target option', os => os.map(o => o.value));
    for (const t of out.targets) {
      await page.selectOption('#ex-target', t);
      out.seen.push(await look());
    }
    out.built = await page.evaluate(ts => ts.map(t => { const b = window.__wf.buildNotebook(t); return b ? (b.stale ? 'stale' : 'notebook') : null; }), out.targets);
    await show('claims');
    const btn = page.locator('#v-claims [data-export]').first();
    if (await btn.count()) {
      await btn.click();
      await page.waitForFunction(() => !document.getElementById('v-export').hidden);
      out.fromClaim = await look();
    }
    await ctx.close();
  } catch (e) { out.error = String(e && e.stack || e); }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})();
"""


def hostile_additions(poc):
    """The POC island with every build addition present, each carrying markup (contracts/README.md section 12)."""
    isl = json.loads(json.dumps(poc))
    isl["meta"]["env"] = {"python": "3.11 " + HOSTILE, "platform": "darwin", "wf": "0.2",
                          "packages": {"pandas" + HOSTILE: "2.2 " + HOSTILE, "numpy": "2.0"}}
    first = isl["nodes"][isl["order"][0]]
    first["warnings"] = ["reads a file by literal path " + HOSTILE]
    first["ser"] = "custom:" + HOSTILE
    isl["cells"][first["cell"]]["warnings"] = ["import * " + HOSTILE]
    rk = "ab" * 16
    isl["nodes"][rk] = {"key": rk, "name": "ref" + HOSTILE, "kind": "ref", "first_seq": 1, "first_run": 1, "n_exec": 1,
                        "inputs": [], "status": "ok", "touch": [[1, 1]], "current": True, "superseded_by": None,
                        "alive": [[1, None]], "cell": first["cell"], "occ": 0, "anc": [], "checks": [], "reviews": [],
                        "location": "warehouse.duckdb#" + HOSTILE, "fingerprint": "fp " + HOSTILE, "var": "src"}
    isl["order"].insert(0, rk)
    first["inputs"].append({"key": rk, "arg": "src"})
    return isl


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

### `tests/test_package.py`

<!-- wf:file tests/test_package.py -->
````python
"""Phase 5: the single-file wf.py, the plan that carries the tree it is built from, and the skill folder (plan
sections 0, 9 and 11: S37, S70, S71).

Run: python -m unittest tests.test_package
These tests always exercise dist/wf.py, whatever WF_CMD says; S71 drives the package as well.
"""
import fnmatch, hashlib, importlib.util, json, os, re, shlex, shutil, subprocess, sys, unittest

from tests.helpers import ROOT, island, needs, run_notebook, tmpdir

DIST = os.path.join(ROOT, "dist", "wf.py")
PLAN = os.path.join(ROOT, "wf-build-plan.md")
STALE = "dist/wf.py is not what wf/ builds now: run python tools/package.py"
BLOCK = r"<!-- wf:file (\S+) -->\n(`{4,})[a-z]*\n(.*?)\2\n<!-- wf:end -->"  # a file block, as split.py reads it


def _tool_module(name):
    spec = importlib.util.spec_from_file_location("wf_tool_" + name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tool(*args, cwd=ROOT):
    r = subprocess.run([sys.executable] + list(args), cwd=cwd, text=True, capture_output=True, timeout=300)
    return r.returncode, r.stdout + r.stderr


def _bytes(*path):
    with open(os.path.join(*path), "rb") as f:
        return f.read()


def _plan():
    return _bytes(PLAN).decode("utf-8")


def _split_py(plan):
    """split.py as the reader of the plan saves it: the first Python block after section 0 names it."""
    return re.search(r"as `split\.py`.*?\n```python\n(.*?)```\n", plan, re.S)[1]


def _same(rel, text, there):
    """Whether a file split from the plan is the repository's: byte for byte, or the same JSON for the two schemas."""
    if rel.startswith("contracts/") and rel.endswith(".json"):
        return json.loads(text) == json.loads(there)
    return text == there


class SingleFile(unittest.TestCase):
    def test_S37_single_file_runs_the_demo_alone(self):
        """dist/wf.py and the demo driver in an empty folder, run isolated (-I): no wf package, no template file."""
        d = tmpdir("s37")
        shutil.copy(DIST, os.path.join(d, "wf.py"))
        shutil.copy(os.path.join(ROOT, "demo", "session.py"), os.path.join(d, "session.py"))
        wf = os.path.join(d, "wf.py")
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["WF_CMD"] = "-I " + shlex.quote(wf)
        r = subprocess.run([sys.executable, "-I", "session.py", "work"], cwd=d, text=True, capture_output=True,
                           env=env, timeout=900)
        log = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, log[-3000:])
        self.assertEqual(sorted(os.listdir(d)), ["session.py", "wf.py", "work"])
        self.assertIn("wf run 11 (cold verification): 15 of 15 results reproduced", log)
        self.assertIn("submittable: last run ok", log)
        work = os.path.join(d, "work")
        with open(os.path.join(work, "monitor.html"), encoding="utf-8") as f:
            page = f.read()
        with open(os.path.join(ROOT, "wf", "monitor.template.html"), encoding="utf-8") as f:
            head = f.read().split("/*WF_DATA*/{}")[0]
        self.assertTrue(page.startswith(head), "the monitor is not the inlined template")
        self.assertEqual(island(os.path.join(work, "monitor.html"))["meta"]["status"], "ok")
        nb = os.path.join(d, "effect.ipynb")
        r = subprocess.run([sys.executable, "-I", wf, "export", "analysis.py", "--target", "effect", "-o", nb],
                           cwd=work, text=True, capture_output=True, env=env, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(nb, encoding="utf-8") as f:
            shim = "".join(json.load(f)["cells"][1]["source"])
        self.assertIn("def chash(", shim)  # the WF-CORE block, read from the single file itself
        code, out = run_notebook(nb)
        self.assertEqual(code, 0, out[-3000:])
        self.assertIn("15 of 15 results match the recorded run.", out)

    def test_package_is_deterministic_and_current(self):
        d = tmpdir("pkg")
        outs = []
        for name in ("a.py", "b.py"):
            code, out = _tool("tools/package.py", "--out", os.path.join(d, name))
            self.assertEqual(code, 0, out)
            with open(os.path.join(d, name), "rb") as f:
                outs.append(f.read())
        self.assertEqual(outs[0], outs[1], "two builds differ")
        self.assertEqual(_bytes(DIST), outs[0], STALE)
        if os.path.exists(os.path.join(ROOT, "skills", "wf", "SKILL.md")):  # the skill is not in a tree split from the plan
            self.assertEqual(_bytes(ROOT, "skills", "wf", "wf.py"), outs[0], STALE)
        with open(os.path.join(ROOT, ".specs", "wf", "MANIFEST.sha256"), encoding="utf-8") as f:
            self.assertEqual(f.read(), _tool_module("package").manifest(outs[0].decode("utf-8")), STALE)

    def test_package_refuses_a_module_that_breaks_a_rule(self):
        src = os.path.join(tmpdir("bad"), "wf")
        shutil.copytree(os.path.join(ROOT, "wf"), src, ignore=shutil.ignore_patterns("__pycache__"))
        breaks = {"derive.py": "\nimport numpy\n", "query.py": "\n\ndef _sha(s):\n    return s\n",
                  "export.py": "\n\ndef _late():\n    from .core import chash\n    return chash\n"}
        for f, add in breaks.items():
            with open(os.path.join(src, f), "a", encoding="utf-8") as fh:
                fh.write(add)
        out_file = os.path.join(os.path.dirname(src), "wf.py")
        code, out = _tool("tools/package.py", "--src", src, "--out", out_file)
        self.assertEqual(code, 1, out)
        self.assertFalse(os.path.exists(out_file))
        for f, rule in (("derive", "rule 3"), ("query", "rule 2"), ("export", "rule 1")):
            self.assertRegex(out, r"wf/%s\.py:\d+: .*%s" % (f, rule))

    def test_wf_cmd_may_be_a_path_with_spaces(self):
        """WF_CMD is a path that exists, taken whole, or else a command line split as a shell would (S37's `-I path`)."""
        d = os.path.join(tmpdir("sp"), "two words")
        os.makedirs(d)
        shutil.copy(DIST, os.path.join(d, "wf.py"))
        probe = ("import importlib.util, subprocess, sys\n"
                 "spec = importlib.util.spec_from_file_location('probe', sys.argv.pop(1))\n"
                 "mod = importlib.util.module_from_spec(spec)\n"
                 "spec.loader.exec_module(mod)\n"
                 "sys.exit(subprocess.run(mod.wf_command() + ['--version']).returncode)\n")
        for helper in (os.path.join(ROOT, "tests", "helpers.py"), os.path.join(ROOT, "demo", "session.py")):
            for sel in (os.path.join(d, "wf.py"), "-I " + shlex.quote(os.path.join(d, "wf.py"))):
                r = subprocess.run([sys.executable, "-c", probe, helper], cwd=d, text=True, capture_output=True,
                                   env=dict(os.environ, WF_CMD=sel), timeout=60)
                self.assertEqual((r.returncode, r.stdout[:3]), (0, "wf "), "%s with WF_CMD=%s\n%s" % (helper, sel, r.stderr))


class Plan(unittest.TestCase):
    """The build plan carries the tree the single file is built from (plan section 0; contracts/README.md section 18)."""

    @needs("wf-build-plan.md")
    def test_the_plan_carries_the_tree(self):
        """Every block is the file it names, the blocks are every file the tool is built and tested from, and the
        generated parts are current."""
        plan = _plan()
        found = re.findall(BLOCK, plan, re.S)
        blocks = {path: body for path, _, body in found}
        self.assertEqual(len(blocks), len(found), "a path is carried twice")
        want = ["wf/" + f for f in os.listdir(os.path.join(ROOT, "wf")) if f.endswith(".py")]
        want += ["tests/" + f for f in os.listdir(os.path.join(ROOT, "tests")) if f.endswith(".py")]
        want += ["wf/monitor.template.html", "tools/package.py", "tools/plan_appendix.py", "demo/session.py",
                 "contracts/README.md", "contracts/ledger.schema.json", "contracts/island.schema.json",
                 "tests/browser/driver.js", "tests/fixtures/large/make_large.py"]
        self.assertEqual(sorted(blocks), sorted(want))
        for rel, text in blocks.items():
            self.assertTrue(_same(rel, text, _bytes(ROOT, rel).decode("utf-8")),
                            "the plan's %s is stale: run python tools/package.py" % rel)
        self.assertIn("its sha256 is `%s`" % hashlib.sha256(_bytes(DIST)).hexdigest(), plan[:plan.index("\n## 1. ")], STALE)
        if os.path.exists(os.path.join(ROOT, "tools", "split.py")):
            self.assertEqual(_bytes(ROOT, "tools", "split.py").decode("utf-8"), _split_py(plan))
        code, out = _tool("tools/plan_appendix.py", "--check")
        self.assertEqual(code, 0, out)

    @needs("wf-build-plan.md")
    def test_S70_a_tree_split_from_the_plan_builds_the_same_file_and_the_same_plan(self):
        """What plan section 0 tells a reader to do, in an empty folder: split, build, compare."""
        d, plan = tmpdir("s70"), _plan()
        shutil.copy(PLAN, os.path.join(d, "wf-build-plan.md"))
        with open(os.path.join(d, "split.py"), "w", encoding="utf-8") as f:
            f.write(_split_py(plan))
        code, out = _tool("split.py", "wf-build-plan.md", cwd=d)
        self.assertEqual(code, 0, out)
        wrote = [l.split(" ", 1)[1] for l in out.splitlines()]
        self.assertEqual(wrote, [path for path, _, _ in re.findall(BLOCK, plan, re.S)])
        self.assertGreater(len(wrote), 30)
        for rel in wrote:
            self.assertTrue(_same(rel, _bytes(d, rel).decode("utf-8"), _bytes(ROOT, rel).decode("utf-8")), rel)
        self.assertEqual(_bytes(d, "tests", "__init__.py"), b"")  # an empty file comes back empty
        code, out = _tool("tools/package.py", cwd=d)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[-2:], ["package: sha256 " + hashlib.sha256(_bytes(DIST)).hexdigest(),
                                                 "package: wf-build-plan.md unchanged: it carries this tree"], out)
        self.assertEqual(_bytes(d, "dist", "wf.py"), _bytes(DIST), "the tree split from the plan builds another file")
        self.assertEqual(_bytes(d, "wf-build-plan.md"), _bytes(PLAN), "the plan rebuilt from its own tree differs")
        self.assertFalse(os.path.exists(os.path.join(d, "skills")), "no skill folder may appear where there was none")
        self.assertTrue(os.path.exists(os.path.join(d, ".specs", "wf", "MANIFEST.sha256")))

    @needs("wf-build-plan.md")
    def test_S70_a_block_survives_fences_and_markers_in_the_file(self):
        """A file holding backtick fences and the plan's own markers comes back byte for byte."""
        tick = "`"
        files = {
            "a/empty.txt": "",
            "a/fences.md": "\n".join(["text", tick * 3 + "python", "x = 1", tick * 3, tick * 4, "<!-- wf:end -->", "more",
                                      tick * 5 + "json", "<!-- wf:file x/planted.py -->", tick * 4, "print(1)", tick * 4,
                                      "<!-- wf:end -->", ""]),
            "b.py": "s = %r\n" % (tick * 9 + "\n<!-- wf:end -->"),
            "c/ticks": tick * 4 + "\n" + tick * 6 + "\n",
            "d/blank-lines.txt": "\n\n\n",
        }
        block = _tool_module("plan_appendix").block
        d = tmpdir("s70b")
        with open(os.path.join(d, "plan.md"), "w", encoding="utf-8", newline="") as f:
            f.write("# a plan\n\n" + "".join("### `%s`\n\n%s\n" % (path, block(path, text)) for path, text in files.items()))
        with open(os.path.join(d, "split.py"), "w", encoding="utf-8") as f:
            f.write(_split_py(_plan()))
        code, out = _tool("split.py", "plan.md", cwd=d)
        self.assertEqual((code, out.splitlines()), (0, ["wrote " + path for path in files]), out)
        for path, text in files.items():
            self.assertEqual(_bytes(d, path), text.encode("utf-8"), path)
        self.assertFalse(os.path.exists(os.path.join(d, "x")), "a marker inside a file was read as a block")
        for bad in (("no-newline.txt", "abc"), ("two words.txt", "abc\n")):  # what the format cannot carry is refused
            with self.assertRaises(SystemExit, msg=bad[0]):
                block(*bad)

    @needs("wf-build-plan.md")
    def test_S71_the_cli_tables_are_what_the_parser_takes(self):
        """Plan 4.11 against --help, for the package and for the single file."""
        plan = _plan()
        sec = plan[plan.index("\n### 4.11 CLI"):plan.index("\n### 4.12 ")]
        gen = sec[sec.index("<!-- wf:gen cli -->"):sec.index("<!-- wf:gen-end cli -->")]
        usage = dict(re.findall(r"^\| `wf (\w+) ?([^`]*)` \|", gen, re.M))
        order = re.findall(r"^\| `wf (\w+)", gen, re.M)
        rows = re.findall(r"^\| `(\w+)` \| `([^`]+)` \| (.*) \|$", gen, re.M)
        self.assertEqual([r for r in rows if not r[2].strip()], [], "an option without help text")
        by_row = {c: [{x.split()[0] for x in o.split(", ")} for cmd, o, _ in rows if cmd == c] for c in order}
        opts = {c: set().union(*by_row[c]) for c in order}
        exits = re.findall(r"^\| `(\w+)` \| [^|]+ \| [^|]+ \|$", sec[sec.index("<!-- wf:gen-end cli -->"):], re.M)
        self.assertEqual(exits, order, "the exit-code table needs one row per command, in the order of the command table")
        env = dict(os.environ, PYTHONPATH=ROOT + os.pathsep + os.environ.get("PYTHONPATH", ""), COLUMNS="200")
        for what, cmd in (("package", [sys.executable, "-m", "wf"]), ("single file", [sys.executable, DIST])):
            def help_of(*args):
                r = subprocess.run(cmd + list(args) + ["--help"], cwd=ROOT, text=True, capture_output=True, env=env, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                return r.stdout
            listed = re.search(r"\{([\w,]+)\}", help_of())[1].split(",")
            self.assertEqual(sorted(listed), sorted(order), what)
            if what == "package":
                self.assertEqual(listed, order, "4.11 lists the commands in the package's --help order")
            for c in order:
                text = help_of(c)
                head, _, tail = text.partition("\noptions:\n")
                took = {x.split()[0] for l in re.findall(r"^  (-\S.*?)(?:  .*)?$", tail, re.M) for x in l.split(", ")}
                self.assertEqual(took - {"-h", "--help"}, opts[c], "%s: options of `wf %s`" % (what, c))
                pos = re.findall(r"^  (\w+)", head.partition("positional arguments:\n")[2], re.M)
                self.assertEqual(pos, [t for t in usage[c].split() if t[0] not in "-[" and t.islower()], "%s: wf %s" % (what, c))
                shown = set(re.findall(r"(?<![\w-])(--?[a-z][\w-]*)", usage[c]))  # the two tables agree with each other
                self.assertTrue(shown <= opts[c] and all(shown & names for names in by_row[c]), "wf %s: %s" % (c, usage[c]))

    @needs("wf-build-plan.md")
    def test_every_carried_file_has_one_owner(self):
        """The ownership tables (plan section 10, contracts/README.md section 1) against the files the plan carries."""
        plan = _plan()
        files = [path for path, _, _ in re.findall(BLOCK, plan, re.S)] + ["tools/split.py", "dist/wf.py"]
        body = plan[plan.index("\nFile ownership:\n"):plan.index("\n**Attack list per invariant.**")]
        readme = _bytes(ROOT, "contracts", "README.md").decode("utf-8")
        readme = readme[readme.index("\n## 1. "):readme.index("\n## 2. ")]
        for what, text in (("plan section 10", body), ("contracts/README.md", readme)):
            owners = {}
            for owner, cell in re.findall(r"^\| ([^|]+) \| (.*) \|$", text, re.M):
                globs = [g for g in re.findall(r"`([^`]+)`", cell) if re.fullmatch(r"[\w./*-]+", g) and ("/" in g or "." in g)]
                if globs:
                    owners[owner] = [g.replace("**", "*") for g in globs]
            self.assertGreaterEqual(len(owners), 6, what)
            for f in files:
                mine = [o for o, globs in owners.items() if any(fnmatch.fnmatchcase(f, g) for g in globs)]
                self.assertEqual(len(mine), 1, "%s: %s is owned by %s" % (what, f, mine or "nobody"))


class Skill(unittest.TestCase):
    @needs("skills/wf/SKILL.md", "tools/check_skills.py")
    def test_skill_folder_has_no_findings(self):
        code, out = _tool("tools/check_skills.py", "skills/wf")
        self.assertEqual(code, 0, out)
        self.assertIn("0 findings", out)


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

### `tests/test_query_scenarios.py`

<!-- wf:file tests/test_query_scenarios.py -->
````python
"""S38 to S43: the query layer's acceptance scenarios (plan section 11), end to end through the CLI.

Run: python -m unittest tests.test_query_scenarios        (WF_CMD chooses the wf under test, see tests/helpers.py)
"""
import json, os, re, shutil, statistics, subprocess, sys, time, unicodedata, unittest

from tests.helpers import HERE, by_name, build_demo, copy_demo, edit, ledger_events, state, tmpdir, wf

SCREEN = 30
EDGE_TYPES = {"input", "decides", "evidence", "cites", "checks", "revises", "supersedes", "reviews", "counts", "replicates"}

# A small analysis for S42 and S43: a by-reference input, and a column named in prose, in a comment and as a local
# variable in one function, but as a quoted name or an attribute only in the others.
PRICES = '''# %% load
import pandas as pd


def load(src):
    """Read the price list. Every price is in dollars."""
    return pd.DataFrame({"price": [1.0, 2.5, 4.0], "qty": [3, 1, 2]})


prices = ref("prices.csv", "FINGERPRINT", name="prices")
t = step(load, prices)

# %% totals
def total(t):
    """Revenue: price times quantity."""
    return {"revenue": float((t.price * t.qty).sum())}


rev = step(total, t)
check("revenue_positive", rev, lambda d: d["revenue"] > 0)

# %% unrelated
def count_rows(t):
    """How many rows. The price is not used here."""
    # the price column is ignored on purpose
    price = len(t)
    return {"n": price}


n = step(count_rows, t)
claim("revenue", "Revenue is {r.revenue:.2f}.", r=rev)
'''


NL, ESC, LONG = "evil\nname\nwith\nlines", "\x1b[31mRED\x1b[0m\x1b[2J", "L" * 5000

# Rule 1 under attack: names, details, notes, reasons, cell titles, errors, a column, a code comment and claim texts with
# newlines, ANSI escapes, a bell and 5,000 characters. Run twice (K changes, RAWCTL is a raw ESC and BEL), with a
# review between the runs, so there are versions, a fix, a revision, a review, a failed step and open flags.
HOSTILE = r'''# %% setup RAWCTL title
import pandas as pd

NL = "evil\nname\nwith\nlines"
ESC = "\x1b[31mRED\x1b[0m\x1b[2J"
LONG = "L" * 5000
K = KVALUE


def f(n):
    # a raw escape in the code: RAWCTL
    return {"v": n + K, "msg": "line1\nline2\n" * 30, "esc": ESC, ESC + "\nfield": 1.5}


def tab(r):
    return pd.DataFrame({NL: [1.0, 2.0, r["v"]], "ok": [1, 2, 3]})


def use(t, d):
    return {"n": float(len(t)) + K, "k": d["k"]}


def boom(r):
    raise ValueError("boom\n" * 40 + ESC)


# %% steps
a = step(f, 1, name=NL)
b = step(f, 2, name=ESC)
c = step(f, 3, name=LONG)
t = step(tab, a, name="tab" + NL)
d = decide(NL + "dec", {"k": ESC + str(K)}, why="why\n" * 40)
plan = decide(ESC + "plan", {"plan": NL}, why=LONG)
u = step(use, t, d, name="use" + ESC)

# %% checks
check(NL, a, lambda x: (x["v"] > 1.5, "detail\n" * 50), blocking=True, note="note\n" * 30)
check(ESC, b, lambda x: (False, ESC * 3))
check(LONG, c, lambda x: (False, "D" * 20000))
check_reviewed(LONG + "reviewed", plan)

# %% claims
claim(NL + "claim", "value {r.v} and {r.msg}", r=a)
claim(ESC, "esc {r.esc}", r=b)
claim(LONG, "long {r.v}", r=c)
claim(NL, "same name as a result: {r.v}", r=a)
claim("lesson" + NL, "lesson\n" * 30 + "{r.n}", r=u, kind="lesson")

# %% fails
z = step(boom, a, name="boom" + NL)
'''

# Addressing: a claim and a result of one name, a name that ends like a version, an @ inside a name, a claim citing a
# decision, a review check that passes once the decision is reviewed, and more hits than one screen holds.
NAMES = '''# %% steps
def f(n):
    return {"v": float(n)}


a = step(f, 1, name="est")
b = step(f, 2, name="est@2")
c = step(f, 3, name="a@b")
d = decide("spec", "ancova", why="fixed in advance")
e = step(f, 4, name="final")
check_reviewed("spec_reviewed", d)
claim("est", "v is {r.v}", r=b)
claim("solo", "final is {r.v}", r=e)
claim("chosen", "spec is {s} and est is {r.v}", s=d, r=a)

# %% many
for i in range(40):
    step(f, i, name="many%d" % i)
'''


def lines(out):
    return out.rstrip("\n").splitlines()


def raw_controls(text):
    """Control characters (and line or paragraph separators) other than the newlines between lines."""
    return sorted({"U+%04X" % ord(ch) for ch in text if ch != "\n" and (unicodedata.category(ch)[0] == "C" or unicodedata.category(ch) in ("Zl", "Zp"))})


class QueryScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo = build_demo()
        cls.st = state(cls.demo)
        cls.prices = tmpdir("prices")
        for fp in ("v1", "v2"):  # two runs: the data behind the ref changes in between
            with open(os.path.join(cls.prices, "analysis.py"), "w", encoding="utf-8") as f:
                f.write(PRICES.replace("FINGERPRINT", fp))
            rc, out = wf(cls.prices, "exec", "analysis.py")
            assert rc == 0, out

    def q(self, d, *args):
        rc, out = wf(d, args[0], "analysis.py", *args[1:])
        self.assertEqual(rc, 0, "%s: %s" % (" ".join(args), out))
        return out

    def test_S38_every_query_on_the_large_fixture_fits_one_screen_fast(self):
        d = tmpdir("s38")
        r = subprocess.run([sys.executable, os.path.join(HERE, "fixtures", "large", "make_large.py"), d],
                           text=True, capture_output=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])

        def timed(*args):
            t0 = time.perf_counter()
            rc, out = wf(d, *args)
            return time.perf_counter() - t0, rc, out

        start = statistics.median(timed("--version")[0] for _ in range(3))
        queries = [["lessons"], ["lessons", "--json"],
                   ["why", "final"], ["why", "held"], ["why", "c49_00"], ["why", "split_hold"], ["why", "alpha"],
                   ["why", "trials:spec"], ["why", "check:hold_used_once"],
                   ["trace", "c49_00"], ["trace", "c49_00@7"], ["trace", "a"], ["trace", "id"], ["trace", "w3"], ["trace", "alpha"],
                   ["diff", "c49_00@1", "c49_00@19"], ["diff", "c49_00@18", "c49_00@19"], ["diff", "t_00", "t_01"],
                   ["find"], ["find", "--status", "dead"], ["find", "--status", "current"], ["find", "--kind", "result"],
                   ["find", "--kind", "check"], ["find", "--status", "flag"], ["find", "--name", "c46"], ["find", "--run", "18"],
                   ["find", "--text", "K49"], ["find", "--col", "a"], ["find", "--up", "score"], ["find", "--down", "make_base"],
                   ["find", "--group", "spec"], ["find", "--tag", "exploratory"],
                   ["show", "c49_00"], ["show", "make_base"], ["show", "alpha"], ["show", "split_hold"], ["show", "final"],
                   ["graph"]]
        rows = []
        for q in queries:
            t, rc, out = timed(q[0], "analysis.py", *q[1:])
            self.assertEqual(rc, 0, "%s: %s" % (" ".join(q), out[-1000:]))
            n = len(lines(out))
            rows.append((" ".join(q), n, t))
            self.assertLessEqual(n, SCREEN, "%s printed %d lines:\n%s" % (" ".join(q), n, out))
            self.assertLess(t - start, 1.0, "%s took %.2fs beyond a %.2fs startup" % (" ".join(q), t - start, start))
        g = json.loads(timed("graph", "analysis.py")[2])
        self.assertGreaterEqual(len(g["nodes"]), 1000)
        print("\nS38: startup %.2fs; query, lines, seconds:\n%s" % (start, "\n".join("  %-34s %3d  %.2f" % r for r in rows)))

    def test_S39_why_names_every_decision_and_failing_check_of_each_live_claim(self):
        nodes = self.st["nodes"]
        failing = {}  # subject key -> live checks failing on it
        for c in self.st["checks"]:
            if c.get("live") and not c["ok"]:
                failing.setdefault(c["on"][0], []).append(c["name"])
        claims = [c for c in self.st["claims"] if c.get("live")]
        self.assertGreaterEqual(len(claims), 5)
        for c in claims:
            lin = set()
            for k in c["evidence"]:
                lin |= {k} | set(nodes[k]["anc"])
            decs = {nodes[k]["name"] for k in lin if nodes[k]["kind"] == "decision"}
            fails = {f for k in lin for f in failing.get(k, [])}
            out = self.q(self.demo, "why", c["name"])
            self.assertLessEqual(len(lines(out)), SCREEN, out)
            self.assertIn("[%s" % c["tag"], lines(out)[0])
            for dname in decs:
                self.assertIn("  %s = " % dname, out, "%s: decision %s not named\n%s" % (c["name"], dname, out))
            for f in fails:
                self.assertRegex(out, r"\n  (FAIL|flag) %s " % f, "%s: failing check %s not named\n%s" % (c["name"], f, out))
        out = self.q(self.demo, "why", "naive_gap")  # a check on a cited result that is not the primary one counts too
        self.assertIn("flag groups_comparable (balance)", out)

    def test_S40_diff_names_the_cause_of_each_kind_of_edit(self):
        cases = [  # (what, edit, result to diff, the cause it must name)
            ("code", lambda s: s.replace('out["max_smd"] = max(abs(out["smd_log_hc"]), abs(out["smd_pre"]))',
                                         'out["max_smd"] = max(abs(out["smd_log_hc"]), abs(out["smd_pre"])) + 0.0'),
             "balance", "code of balance changed"),
            ("helper", lambda s: s.replace("beta = np.linalg.solve(XtX, X.T @ y)", "beta = np.linalg.solve(XtX, X.T @ y) * 1.0"),
             "confirm", "helper ols changed"),
            ("constant", lambda s: s.replace('BUS = ["Engineering", "Operations", "Risk", "Finance"]', 'BUS = ["Engineering", "Operations", "Finance", "Risk"]'),
             "confirm", "constant BUS changed, upstream in load_teams"),
            ("literal", lambda s: s.replace('step(split, panel, part="explore", name="explore")', 'step(split, panel, part="rest", name="explore")'),
             "est_ancova", 'parameter part of explore changed "explore" -> "rest"'),
            ("rewired", lambda s: s.replace("bal = step(balance, explore)", "bal = step(balance, panel)"),
             "balance", "input panel of balance rewired explore -> build_panel"),
        ]
        for what, fn, name, cause in cases:
            with self.subTest(edit=what):
                d = copy_demo()
                old = by_name(state(d), name)[0]["key"]
                edit(d, fn)
                rc, out = wf(d, "exec", "analysis.py")
                self.assertEqual(rc, 0, out)
                new = by_name(state(d), name)[0]["key"]
                self.assertNotEqual(old, new)
                out = self.q(d, "diff", old[:12], new[:12])
                cl = [l for l in lines(out) if l.startswith("cause: ")]
                self.assertEqual(len(cl), 1, out)
                self.assertIn(cause, cl[0], out)
                self.assertEqual(cl[0], "cause: " + cause, out)  # one edit, one root cause

    def test_S41_lessons_json_have_type_title_and_ids_that_resolve_and_export_once(self):
        ls = [json.loads(l) for l in lines(self.q(self.demo, "lessons", "--json"))]
        self.assertTrue({"lesson", "fix", "revision", "selection", "replication", "open flag"} <= {x["type"] for x in ls})
        ids = set()
        for x in ls:
            self.assertTrue(x["type"] and x["title"] and isinstance(x["lines"], list), x)
            self.assertTrue(x["ids"], x)
            ids |= set(x["ids"])
        self.assertTrue(ids <= set(self.st["nodes"]), ids - set(self.st["nodes"]))
        for k in ids:
            self.assertNotIn("nothing is named", self.q(self.demo, "show", k[:10]))
        # gap 22: a shared file gets each lesson once, with the script and ledger it came from
        shared = os.path.join(tmpdir("shared"), "lessons.jsonl")
        self.assertIn("%d lessons appended" % len(ls), self.q(self.demo, "lessons", "--export", shared))
        self.assertIn("0 lessons appended", self.q(self.demo, "lessons", "--export", shared))
        other = copy_demo()
        edit(other, lambda s: s.replace("bal = step(balance, explore)", "bal = step(balance, panel)"))
        self.assertEqual(wf(other, "exec", "analysis.py")[0], 0)
        self.q(other, "lessons", "--export", shared)
        with open(shared, encoding="utf-8") as f:
            got = [json.loads(l) for l in f]
        mine = [g for g in got if g["ledger"] == os.path.join(os.path.realpath(self.demo), ".wf", "ledger.jsonl")
                or g["ledger"] == os.path.join(self.demo, ".wf", "ledger.jsonl")]
        self.assertEqual(len(mine), len(ls))
        self.assertEqual(len({(g["ledger"], g["type"], g["title"], tuple(g["ids"])) for g in got}), len(got))
        self.assertTrue(all(g["script"].endswith("analysis.py") and g["ids"] for g in got))
        self.assertGreater(len(got), len(ls))

    def test_S42_a_column_is_named_only_as_a_quoted_name_or_an_attribute(self):
        out = self.q(self.prices, "trace", "price")
        self.assertTrue(lines(out)[0].startswith("column price  (matched by name"), out)
        self.assertIn("  named in the code of: load, total\n", out + "\n")
        self.assertIn("  named in cells: [0] load, [1] totals\n", out + "\n")
        self.assertFalse([l for l in lines(out) if "named in" in l and ("count_rows" in l or "unrelated" in l)], out)
        self.assertIn("  ends at count_rows (record: n)", out)  # where the table goes is not where the name is named

    def test_S43_graph_uses_ten_edge_types_and_every_endpoint_resolves(self):
        for d in (self.demo, self.prices):
            g = json.loads(self.q(d, "graph"))
            ids = {n["id"] for n in g["nodes"]}
            self.assertEqual(len(ids), len(g["nodes"]))
            types = {e["type"] for e in g["edges"]}
            self.assertTrue(types <= EDGE_TYPES, types - EDGE_TYPES)
            bad = [e for e in g["edges"] if e["from"] not in ids or e["to"] not in ids]
            self.assertEqual(bad, [])
            for kind in sorted({n["kind"] for n in g["nodes"]}):  # every kind of id is addressable by the next query
                n = next(n for n in g["nodes"] if n["kind"] == kind)
                self.assertNotIn("nothing is named", self.q(d, "show", n["id"]), kind)
        g = json.loads(self.q(self.demo, "graph"))
        self.assertEqual({e["type"] for e in g["edges"]}, EDGE_TYPES)
        self.assertIn("review", {n["kind"] for n in g["nodes"]})
        # a by-reference input takes part in every query like a result
        g = json.loads(self.q(self.prices, "graph"))
        refs = [n for n in g["nodes"] if n["kind"] == "ref"]
        self.assertEqual(len(refs), 2)
        self.assertTrue(any(e["type"] == "input" and e["from"] == refs[1]["id"] for e in g["edges"]))
        self.assertTrue(any(e["type"] == "supersedes" and e["from"] == refs[1]["id"] and e["to"] == refs[0]["id"] for e in g["edges"]))
        self.assertIn("data behind ref prices changed: fingerprint v1 -> v2", self.q(self.prices, "trace", "prices"))
        self.assertIn("cause: data behind ref prices changed: fingerprint v1 -> v2", self.q(self.prices, "diff", "load@1", "load@2"))
        self.assertIn("data path: prices > load > total", self.q(self.prices, "why", "revenue"))
        self.assertEqual(len(lines(self.q(self.prices, "find", "--kind", "ref"))), 2)
        self.assertIn("prices", self.q(self.prices, "find", "--up", "rev"))
        self.assertIn("fingerprint v2", self.q(self.prices, "show", "prices"))

    def test_hostile_names_fit_one_screen_on_every_query(self):
        d = tmpdir("hostile")

        def write(k):
            with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
                f.write(HOSTILE.replace("KVALUE", k).replace("RAWCTL", "\x1b[2J\x07"))

        write("0")
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 1)  # the last cell fails on purpose
        rc, out = wf(d, "review", "analysis.py", ESC + "plan", "--ok", "--by", "a\nb" + ESC, "--note", "n\n" * 30)
        self.assertEqual(rc, 0, out)
        write("1")
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 1)
        g = json.loads(self.q(d, "graph"))  # JSON keeps the text exact
        self.assertTrue({NL, ESC, LONG, NL + "dec"} <= {n["name"] for n in g["nodes"]})
        ls = [json.loads(l) for l in lines(self.q(d, "lessons", "--json"))]
        self.assertTrue(any(NL in x["title"] for x in ls) and any("D" * 20000 in x["title"] for x in ls))
        qs = [["lessons"], ["diff", NL + "@1", NL + "@2"], ["trace", NL + "@1"], ["find", "--col", NL]]
        for n in sorted({n["name"] for n in g["nodes"] if n["kind"] in ("result", "decision")}):
            qs += [["why", n], ["trace", n], ["show", n], ["find", "--up", n], ["find", "--down", n]]
        qs += [[v, n["id"]] for n in g["nodes"] if n["kind"] in ("claim", "check", "review") for v in ("why", "trace")]
        qs += [["find"] + f for f in ([], ["--status", "fail"], ["--status", "flag"], ["--status", "dead"], ["--status", "error"],
                                      ["--kind", "check"], ["--kind", "claim"], ["--kind", "decision"], ["--kind", "result"],
                                      ["--text", "evil"], ["--text", "RED"])]
        answers = {}
        for q in qs:
            rc, out = wf(d, q[0], "analysis.py", *q[1:])
            answers[tuple(q)] = out
            self.assertIn(rc, (0, 1), "%r: %s" % (q, out[-500:]))
            self.assertNotIn("Traceback", out, q)
            self.assertLessEqual(len(lines(out)), SCREEN, "%r printed %d lines:\n%s" % (q, len(lines(out)), out[:3000]))
            self.assertEqual(raw_controls(out), [], "%r printed raw control characters" % (q,))
        self.assertGreater(len(qs), 60)
        self.assertEqual(len(lines(answers[("find", "--status", "fail")])), 1)
        self.assertEqual(len(lines(answers[("find", "--kind", "check")])), 4)
        lessons = answers[("lessons",)]
        self.assertIn("open flag", lessons)
        self.assertIn("... (+4920 characters)", lessons)  # a name is cut at 80 characters and says how much was cut
        self.assertRegex(lessons, r"cause: review:\d+ of \\x1b\[31mRED\\x1b\[0m\\x1b\[2Jplan: ok by a\\nb\\x1b")
        self.assertTrue(lines(answers[("why", NL)])[0].startswith(r"evil\nname\nwith\nlines is a result and a claim"))
        rc, out = wf(d, "show", "analysis.py", NL, "--code")  # the source is not cut, but it is escaped
        self.assertEqual((rc, raw_controls(out)), (0, []))
        self.assertIn(r"# a raw escape in the code: \x1b[2J\x07", out)

    def test_why_fills_a_claim_again_from_the_ledger_and_names_the_run_that_recorded_it(self):
        d = os.path.join(tmpdir("why"), "w")
        shutil.copytree(self.prices, d)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)  # run 3 changes nothing: the claim is reused from cache
        out = self.q(d, "why", "revenue")
        self.assertEqual(lines(out)[:2], ["claim revenue  [exploratory]  run 2; reused from cache in run 3", "  Revenue is 13.50."])
        self.assertRegex(out, r"\nnumbers\n  13\.50  <- total@2 [0-9a-f]{8} \(result, exploratory\)\n")
        self.assertNotIn("differs", out)
        ledger = os.path.join(d, ".wf", "ledger.jsonl")
        with open(ledger, encoding="utf-8") as f:
            events = [json.loads(l) for l in f if l.strip()]
        for forge_part in (False, True):  # a claim event whose text was edited in the ledger, then its number too
            for e in events:
                if e.get("t") == "claim" and e.get("name") == "revenue":
                    e["text"] = "Revenue is 99.00."
                    if forge_part:
                        next(p for p in e["parts"] if "ref" in p)["t"] = "99.00"
            with open(ledger, "w", encoding="utf-8") as f:
                f.write("".join(json.dumps(e) + "\n" for e in events))
            L = lines(self.q(d, "why", "revenue"))
            self.assertEqual(L[1], "  Revenue is 99.00.")
            self.assertEqual(L[2], "  recorded text differs from the ledger's results: " +
                             ("{r.revenue} reads 99.00, the ledger gives 13.50" if forge_part else "they give: Revenue is 13.50."))

    def test_names_that_collide_or_hold_an_at_and_find_limits(self):
        d = tmpdir("names")
        with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
            f.write(NAMES)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        self.assertEqual(wf(d, "review", "analysis.py", "spec", "--ok", "--by", "lead", "--note", "checked")[0], 0)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        # a bare name that is a result and a claim answers for the result and says so; claim:NAME asks for the claim
        for cmd in ("why", "trace", "show"):
            L = lines(self.q(d, cmd, "est"))
            self.assertEqual(L[0], "est is a result and a claim: this answers for the result; for the claim, ask for claim:est")
            self.assertNotIn("claim est", L[1])
        self.assertTrue(lines(self.q(d, "why", "claim:est"))[0].startswith("claim est  [exploratory]  run 1; reused from cache in run 2"))
        # only a trailing @<digits> of a name with versions is a version; any other @ is part of the name
        self.assertTrue(self.q(d, "why", "est@2").startswith("est@2 = f(n=2)"))
        self.assertTrue(self.q(d, "why", "a@b").startswith("a@b = f(n=3)"))
        self.assertTrue(self.q(d, "why", "est@1").startswith("est = f(n=1)"))  # a version is not ambiguous
        # each number names its source kind and order tag; a decision has no order tag: its number is chosen (Y3)
        out = self.q(d, "why", "chosen")
        self.assertRegex(out, r"\n  ancova  <- decision spec \(chosen, run 1\)\n  1\.0  <- est [0-9a-f]{8} \(result, exploratory\)\n")
        # find --up follows a claim's cited results; nothing is downstream of a claim
        self.assertEqual([l.split()[1] for l in lines(self.q(d, "find", "--up", "claim:chosen"))], ["est", "spec"])
        rc, out = wf(d, "find", "analysis.py", "--down", "claim:chosen")
        self.assertEqual(rc, 1, out)
        self.assertIn("nothing is downstream of claim:chosen", out)
        self.assertIn(" exploratory  v is 2.0", self.q(d, "find", "--kind", "claim"))  # the whole order tag
        # a fix lesson for a review check names the review
        rv = [e for e in json.loads(self.q(d, "graph"))["nodes"] if e["kind"] == "review"]
        self.assertEqual(len(rv), 1)
        self.assertIn("cause: %s of spec: ok by lead: checked" % rv[0]["id"], self.q(d, "lessons"))
        self.assertNotIn("the check itself changed", self.q(d, "lessons"))
        # find: one screen by default, --limit N for fewer, --all for more; the help says so
        for args, n, last in ((["--name", "many"], 30, "or add --all to list every one"),
                              (["--name", "many", "--limit", "35"], 30, "or add --all to list the first 35"),
                              (["--name", "many", "--limit", "5"], 6, "or raise --limit (one screen holds 29; more with --all)"),
                              (["--name", "many", "--limit", "35", "--all"], 36, "or raise --limit"),
                              (["--name", "many", "--all"], 40, None)):
            L = lines(self.q(d, "find", *args))
            self.assertEqual(len(L), n, args)
            if last:
                self.assertTrue(L[-1].startswith("... ") and L[-1].endswith(last), L[-1])
        rc, out = wf(d, "find", "--help")
        self.assertIn("Without --all an answer stays one screen of 30 lines: when more hits match than fit, it lists 29 and a last line",
                      re.sub(r"\s+", " ", out))


# Work package Y: the shape of a real scoring analysis redone through wf. Four methods scored over one scope; the
# segment checks are renamed between the two runs (the first one failing and blocking, the second passing); a claim
# cites four results, one cites two decisions, one types a number by hand, and one cites eleven results.
TRIAL = '''# %% defs
def panel_rows(n_seg):
    return {"rows": 53 * 13 * n_seg, "segments": n_seg}


def scope_panel(panel, lo, hi):
    return {"rows": panel["rows"], "origins": hi - lo + 1, "segments": panel["segments"]}


def forecast(method, bias):
    return {"method": method, "bias": bias}


def complete(scope, fc):
    return {"rows": scope["rows"], "bias": fc["bias"]}


def score(comp, h_hi):
    return {"rows": comp["rows"] // 32, "ape": 0.04 + comp["bias"] / 100.0}


def metrics(scored):
    return {"mape": scored["ape"] * 100, "n_rows": scored["rows"]}


def oracle_path(lo, hi, mode):
    return {"rows": (hi - lo + 1) * 13 * 32, "bias": -2.7, "mode": mode}


def paired(a, b):
    return {"mean_diff": a["ape"] - b["ape"]}


# %% decisions
origin_lo = decide("origin_lo", 39, why="the first origin whose target weeks are all inside the data")
origin_hi = decide("origin_hi", 91, why="the last origin whose target weeks are all inside the data")
h_hi = decide("h_hi", 13, why="the forecast window of the question")
oracle_mode = decide("oracle_mode", "known", why="the oracle knows the plan")

# %% load and score
panel = step(panel_rows, 32, name="panel")
scope = step(scope_panel, panel, origin_lo, origin_hi, name="scope")
check("SCOPE_CHECK", scope, lambda d: (d["rows"] > 0, "%d rows" % d["rows"]))
check("SEG_CHECK", panel, lambda d: (d["segments"] == SEGS, "%d segments" % d["segments"]), blocking=True)
comp, scored, fm = {}, {}, {}
for m, b in (("mboost", 0.0), ("kumo", 0.4), ("naive", 1.4)):
    fc = step(forecast, m, b, name="fc_" + m)
    comp[m] = step(complete, scope, fc, name="complete_" + m)
    scored[m] = step(score, comp[m], h_hi, name="scored_" + m)
    fm[m] = step(metrics, scored[m], name="metrics_" + m)
orc = step(oracle_path, origin_lo, origin_hi, oracle_mode, name="oracle_path")
scored["oracle"] = step(score, orc, h_hi, name="scored_oracle")
check("scored_oracle_rows", scored["oracle"], lambda d: d["rows"] == 53 * 13)
fm["oracle"] = step(metrics, scored["oracle"], name="metrics_oracle")
pair = step(paired, scored["mboost"], scored["kumo"], name="paired")
check("interval_present", pair, lambda d: d["mean_diff"] < 1)

# %% claims
claim("firm_mape", "Firm MAPE: mboost {a.mape:.2f}%, Kumo {b.mape:.2f}%, naive {c.mape:.2f}%, oracle {d.mape:.2f}%",
      a=fm["mboost"], b=fm["kumo"], c=fm["naive"], d=fm["oracle"])
claim("window", "Origins {lo} to {hi}", lo=origin_lo, hi=origin_hi)
claim("typed", "mboost {a.mape:.2f}% over 13 weeks", a=fm["mboost"])
claim("everything", "All: {a.mape:.2f} {b.mape:.2f} {c.mape:.2f} {d.mape:.2f} {e.ape:.3f} {f.ape:.3f} {g.ape:.3f} {h.ape:.3f} {i.rows} {j.rows} {k.rows}",
      a=fm["mboost"], b=fm["kumo"], c=fm["naive"], d=fm["oracle"], e=scored["mboost"], f=scored["kumo"], g=scored["naive"],
      h=scored["oracle"], i=comp["mboost"], j=comp["kumo"], k=comp["naive"])
'''
TRIAL_RUNS = ({"SCOPE_CHECK": "scope_is_53_origins_x_34_segments", "SEG_CHECK": "segments_are_34", "SEGS": "34"},
              {"SCOPE_CHECK": "scope_rows_are_53_origins_x_32_segments", "SEG_CHECK": "segments_are_32", "SEGS": "32"})


class RealTrial(unittest.TestCase):
    """Y: what a real analysis redone through wf tripped on, end to end (one test per item Y1 to Y5)."""

    @classmethod
    def setUpClass(cls):
        cls.d, cls.exec_out, cls.status_out = tmpdir("trial"), [], []
        for subs in TRIAL_RUNS:
            text = TRIAL
            for k, v in subs.items():
                text = text.replace(k, v)
            with open(os.path.join(cls.d, "analysis.py"), "w", encoding="utf-8") as f:
                f.write(text)
            rc, out = wf(cls.d, "exec", "analysis.py")
            assert rc == 0, out
            cls.exec_out.append(out)
            cls.status_out.append(wf(cls.d, "status", "analysis.py")[1])

    def q(self, *args):
        rc, out = wf(self.d, args[0], "analysis.py", *args[1:])
        self.assertEqual(rc, 0, "%s: %s" % (" ".join(args), out))
        self.assertLessEqual(len(lines(out)), SCREEN, out)
        return out

    def test_y1_queries_list_only_checks_still_in_the_script(self):
        gone, live = ("scope_is_53_origins_x_34_segments", "segments_are_34"), ("scope_rows_are_53_origins_x_32_segments", "segments_are_32")
        for args in (("why", "firm_mape"), ("why", "scope"), ("why", "metrics_mboost"), ("show", "panel"), ("show", "scope"),
                     ("trace", "panel"), ("trace", "scope")):
            out = self.q(*args)
            for g in gone:
                self.assertNotIn(g, out, "%s lists the check %s, which is no longer in the script:\n%s" % (" ".join(args), g, out))
        out = self.q("why", "firm_mape")
        for c in live:
            self.assertIn(c, out)
        self.assertIn("no longer in the script", self.q("why", "check:segments_are_34"))  # asked by name, it still answers

    def test_y2_why_a_claim_covers_every_cited_result(self):
        L = lines(self.q("why", "firm_mape"))
        out = "\n".join(L)
        for m in ("mboost", "kumo", "naive", "oracle"):
            self.assertIn("\nmetrics_%s = metrics(scored=scored_%s)  [current]  run 1\n" % (m, m), out + "\n")
        paths = [l for l in L if l.startswith("  data path: ")]
        self.assertEqual(paths, ["  data path: panel > scope > complete_mboost > scored_mboost > metrics_mboost",
                                 "  data path: ... > scope > complete_kumo > scored_kumo > metrics_kumo",
                                 "  data path: ... > scope > complete_naive > scored_naive > metrics_naive",
                                 "  data path: oracle_path > scored_oracle > metrics_oracle"], out)
        for dname in ("origin_lo", "origin_hi", "h_hi", "oracle_mode"):  # the union of every cited result's decisions
            self.assertIn("\n  %s = " % dname, out)
        self.assertIn("scored_oracle_rows", out)  # a check on the path of one cited result only
        self.assertNotIn("interval_present", out)  # a check on a result that is not upstream of any cited result
        self.assertEqual(L[-1], "order: exploratory, because no protected data in its lineage, so it was found by looking")
        # eleven cited results do not fit as blocks: one line each, then the line that says what to ask next
        L = lines(self.q("why", "everything"))
        out = "\n".join(L)
        self.assertNotIn("data path: ", out)
        for n in ("metrics_mboost", "metrics_oracle", "scored_naive", "complete_mboost", "complete_naive"):
            self.assertIn("\n%s = " % n, out)
        for dname in ("origin_lo", "origin_hi", "h_hi", "oracle_mode"):
            self.assertIn("\n  %s = " % dname, out)
        self.assertEqual(L[-1], "the call, data path, decisions and checks of one cited result: wf why analysis.py metrics_mboost")

    def test_y3_a_claim_may_cite_a_decision_to_state_a_choice(self):
        run1 = self.exec_out[0]
        i = run1.index('claim window: Origins 39 to 91')
        self.assertFalse(run1[i:].split("\n")[1].strip().startswith("warning"), run1[i:])
        self.assertNotIn("someone chose", run1)
        ev = [e for e in ledger_events(self.d) if e["t"] == "claim" and e["name"] == "window"]
        self.assertTrue(ev and not ev[0].get("warnings"), ev)
        out = self.q("why", "window")
        self.assertIn("\nnumbers\n  39  <- decision origin_lo (chosen, run 1)\n  91  <- decision origin_hi (chosen, run 1)\n", out)
        # a number typed by hand still warns
        self.assertIn("warning: the template writes 13 by hand", run1)

    def test_y4_lessons_name_a_failing_check_that_left_the_script(self):
        line = "dropped     segments_are_34 failed in run 1 (32 segments) and is no longer in the script"
        self.assertIn(line, lines(self.q("lessons")))
        self.assertEqual(lines(self.q("lessons", "--type", "dropped")), ["lessons from analysis.py (2 runs), type dropped", line])
        js = [json.loads(l) for l in lines(self.q("lessons", "--json"))]
        drop = [x for x in js if x["type"] == "dropped"]
        self.assertEqual([x["title"] for x in drop], [line[12:]])
        self.assertTrue(drop[0]["ids"])
        self.assertNotIn("scope_is_53_origins_x_34_segments", self.q("lessons"))  # it passed when it left: nothing to learn
        self.assertIn("| checks 4 pass, 0 ", self.status_out[1])  # status does not count it

    def test_y5_status_counts_failing_blocking_checks(self):
        self.assertIn("| checks 3 pass, 1 failing, 0 flagged |", self.status_out[0])
        self.assertIn("| checks 4 pass, 0 failing, 0 flagged |", self.status_out[1])
        self.assertNotIn("blocking", self.status_out[0] + self.status_out[1])


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

### `tests/test_scenarios.py`

<!-- wf:file tests/test_scenarios.py -->
````python
"""S1 to S17 and Q1 to Q4: the proof of concept's acceptance scenarios (plan section 7), ported to unittest.

They are the floor (plan section 0, rule 2): whatever is built must keep them passing.
Run: python -m unittest tests.test_scenarios        (WF_CMD=poc|pkg|dist chooses the wf under test)
"""
import json, os, re, subprocess, sys, time, unittest

from tests.helpers import (build_demo, by_name, copy_demo, edit, fresh, run_notebook, state, tmpdir, wf, wf_command,
                           wf_env)


def _load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class POCScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = build_demo()
        cls.st = state(cls.work)

    def test_S01_unchanged_rerun_computes_nothing(self):
        d = copy_demo()
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("0 computed", out.splitlines()[0])
        self.assertIn("nothing new", out)
        self.assertLessEqual(len(out.strip().splitlines()), 3, out)

    def test_S02_blocking_check_stops_strict_and_submit(self):
        d = fresh(2)
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        rc2, out2 = wf(d, "submit", "analysis.py")
        self.assertEqual((rc, rc2), (2, 2), out + out2)
        self.assertIn("join_keeps_rows", out2)

    def test_S03_fix_passes_dead_end_kept(self):
        chk = [c for c in self.st["checks"] if c["name"] == "join_keeps_rows"][0]
        self.assertTrue(chk["ok"])
        self.assertEqual([h["ok"] for h in chk["history"]], [False, True])
        self.assertEqual(len(by_name(self.st, "join_vendor", False)), 1)

    def test_S04_revision_flagged_and_k_counts_dead_ends(self):
        dec = [x for x in self.st["decisions"] if x["name"] == "outliers"][0]
        grp = [g for g in self.st["counts"]["groups"] if g["group"] == "spec"][0]
        self.assertEqual(len(dec["history"]), 2)
        self.assertEqual(len(dec["history"][1]["after_results"]), 3)
        self.assertEqual((grp["k"], grp["current"]), (6, 3))

    def test_S05_confirmatory_vs_exploratory(self):
        self.assertEqual(by_name(self.st, "confirm")[0]["tag"], "confirmatory")
        self.assertEqual(by_name(self.st, "est_ancova")[0]["tag"], "exploratory")
        self.assertEqual({c["name"]: c["tag"] for c in self.st["claims"]}["effect"], "confirmatory")

    def _export_and_run(self, target):
        nb = os.path.join(tmpdir("nb"), "rerun.ipynb")
        rc, out = wf(self.work, "export", "analysis.py", "--target", target, "-o", nb)
        self.assertEqual(rc, 0, out)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out[-2000:])
        return nb, out

    def test_S06_cli_notebook_reproduces(self):
        _, out = self._export_and_run("effect")
        self.assertIn("15 of 15 results match", out)

    def test_S07_lineage_slice_is_smaller_and_runs(self):
        nb, _ = self._export_and_run("effect")
        nb2, out = self._export_and_run("est_naive")
        n_all, n_sl = (len(_load_json(x)["cells"]) for x in (nb, nb2))
        self.assertLess(n_sl, n_all)
        self.assertIn("13 of 13 results match", out)

    def test_S08_override_reruns_downstream_and_budget_gate_fires(self):
        d = copy_demo()
        rc, out = wf(d, "exec", "analysis.py", "--set", 'spec="adj_headcount"', "--strict")
        st = state(d)
        ck = {c["name"]: c for c in st["checks"]}
        self.assertEqual(rc, 2, out)
        self.assertIn("2 computed", out.splitlines()[0])
        self.assertFalse(ck["holdout_used_once"]["ok"])
        self.assertFalse(ck["effect_is_confirmatory"]["ok"])
        self.assertEqual(by_name(st, "confirm")[0]["tag"], "exploratory")

    def test_S09_peek_counts_against_budget(self):
        d = copy_demo()
        edit(d, lambda s: s.replace("# %% choices made before estimating",
                                    "# %% peek\nholdout.value.describe()\n\n# %% choices made before estimating"))
        rc, out = wf(d, "exec", "analysis.py")
        st = state(d)
        ck = {c["name"]: c for c in st["checks"]}
        self.assertFalse(ck["holdout_used_once"]["ok"])
        self.assertIn("peek", ck["holdout_used_once"]["detail"])
        self.assertEqual(by_name(st, "confirm")[0]["tag"], "exploratory")

    def test_S10_helper_edit_invalidates_dependents_only(self):
        d = copy_demo()
        edit(d, lambda s: s.replace("    XtX = X.T @ X\n", "    XtX = X.T @ X  # normal equations\n"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertIn("5 computed, 10 reused", out.splitlines()[0])

    def test_S11_cold_run_flags_nondeterminism(self):
        d = fresh(1)
        edit(d, lambda s: s + "\n# %% noise\ndef noisy(teams):\n    return {\"x\": float(np.random.default_rng().normal())}\n\nz = step(noisy, teams)\n")
        wf(d, "exec", "analysis.py")
        rc, out = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 2, out)
        self.assertIn("DIFFERS", out)
        self.assertIn("4 of 5", out.splitlines()[0])

    def test_S12_failing_step_recorded_then_recovered(self):
        d = fresh(1)
        edit(d, lambda s: s + "\n# %% broken\ndef broken(teams):\n    return teams[\"no_such_column\"]\n\nb = step(broken, teams)\n")
        rc, out = wf(d, "exec", "analysis.py")
        st = state(d)
        edit(d, lambda s: s.replace('teams["no_such_column"]', 'teams[["team_id"]]'))
        rc2, out2 = wf(d, "exec", "analysis.py")
        self.assertEqual((rc, rc2), (1, 0), out + out2)
        self.assertEqual(st["meta"]["status"], "error")
        self.assertEqual(by_name(st, "broken")[0]["status"], "error")
        self.assertIn("1 computed", out2.splitlines()[0])

    def test_S13_scratch_values_cannot_be_cited(self):
        d = fresh(1)
        edit(d, lambda s: s + '\n# %% bad claim\nn = len(teams.value)\nclaim("size", "There are {n} teams.", n=n)\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("scratch values cannot be cited", out)

    def test_S14_static_plan_before_any_run(self):
        d = fresh(10)
        rc, out = wf(d, "plan", "analysis.py")
        st = state(d)
        self.assertEqual(rc, 0, out)
        self.assertFalse(st["runs"])
        self.assertEqual(len(st["plan"]["nodes"]), 17)
        self.assertEqual(len(st["plan"]["checks"]), 10)
        self.assertIn("exit: join_keeps_rows [blocking]", out)

    def test_S15_live_mode_page_follows_open_run(self):
        d = fresh(1)
        edit(d, lambda s: s + "\n# %% slow\nimport time\ndef slow(teams):\n    time.sleep(2.5)\n    return {\"n\": len(teams)}\n\ns = step(slow, teams)\n")
        pr = subprocess.Popen(wf_command() + ["exec", "analysis.py", "--live"], cwd=d, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, env=wf_env())
        mid = None
        for _ in range(80):
            time.sleep(0.1)
            if os.path.exists(os.path.join(d, "monitor.html")):
                try:
                    mid = state(d)["meta"]
                except Exception:
                    mid = None
                if mid and mid["live"]:
                    break
        pr.communicate(timeout=120)
        end = state(d)["meta"]
        self.assertTrue(mid and mid["live"] and mid["status"] == "running", mid)
        self.assertEqual((end["live"], end["status"]), (False, "ok"))

    def test_S16_review_void_once_reviewed_thing_changes(self):
        d = copy_demo()
        wf(d, "exec", "analysis.py", "--set", 'spec="adj_headcount"')
        ck = {c["name"]: c for c in state(d)["checks"]}
        self.assertFalse(ck["spec_was_reviewed"]["ok"])
        self.assertIn("no review", ck["spec_was_reviewed"]["detail"])

    def test_S17_required_function_bypassed_receipt_fails(self):
        d = copy_demo()
        edit(d, lambda s: s.replace("joined = step(join_vendor, spend, vmap)", "joined = step(join_vendor, spend, vendor_map)"))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        ck = {c["name"]: c for c in state(d)["checks"]}
        self.assertEqual(rc, 2, out)
        self.assertFalse(ck["dedupe_ran_upstream"]["ok"])
        self.assertIn("dedupe_vendor_map", ck["dedupe_ran_upstream"]["detail"])
        self.assertFalse(ck["join_keeps_rows"]["ok"])

    def test_Q1_why_a_claim_says_what_it_says(self):
        rc, out = wf(self.work, "why", "analysis.py", "effect")
        for x in ["<- confirm", "data path: load_teams", "outliers =", "REVISED after results existed", "reviewed ok by owner",
                  "flag significant_at_alpha", "order: confirmatory"]:
            self.assertIn(x, out)
        self.assertLessEqual(len(out.strip().splitlines()), 25)

    def test_Q2_trace_result_and_column(self):
        rc, out = wf(self.work, "trace", "analysis.py", "join_vendor")
        rc2, out2 = wf(self.work, "trace", "analysis.py", "spend")
        for x in ["2 versions", "failed join_keeps_rows", "rewired load_vendor_map -> dedupe_vendor_map"]:
            self.assertIn(x, out)
        for x in ["born    load_spend", "new columns: pre, post", "claims downstream"]:
            self.assertIn(x, out2)

    def test_Q3_lessons_derived_with_cause_and_effect(self):
        rc, out = wf(self.work, "lessons", "analysis.py")
        kinds = {l.split()[0] for l in out.splitlines()[1:] if l and not l.startswith(" ")}
        self.assertTrue({"lesson", "fix", "revision", "selection", "replication", "open"} <= kinds, kinds)
        self.assertIn("cause: input vendor_map", out)
        self.assertIn("p 8.825e-06 -> 0.05626", out)
        self.assertLessEqual(len(out.strip().splitlines()), 30)

    def test_Q4_find_on_any_dimension_and_typed_graph(self):
        f = lambda *a: wf(self.work, "find", "analysis.py", *a)[1].strip().splitlines()
        g = json.loads(wf(self.work, "graph", "analysis.py")[1])
        self.assertEqual(len(f("--status", "dead")), 5)
        self.assertEqual(len(f("--down", "holdout")), 1)
        self.assertEqual(len(f("--col", "soft_share")), 3)
        self.assertEqual(len(f("--tag", "confirmatory")), 1)
        self.assertEqual(len(f("--kind", "result", "--group", "spec", "--status", "current")), 3)
        self.assertEqual({e["type"] for e in g["edges"]},
                         {"input", "decides", "evidence", "cites", "checks", "revises", "supersedes", "reviews", "counts", "replicates"})


if __name__ == "__main__":
    unittest.main()
````
<!-- wf:end -->

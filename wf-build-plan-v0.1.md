# wf: an analytical workflow kernel for Claude Code

**Build plan and handoff · v0.1 · 2026-12-06**

For the lead agent (Fable), its implementer subagents (Opus), and the owner.
Status: a proof of concept is built and verified (21 of 21 scenarios pass). The product is not built.

---

## 0. Read this first

This one file holds the plan, the contracts, and the full source of a working proof of concept (POC). It is meant to be handed to a lead agent as is.

| Sections | What they are | Status |
|---|---|---|
| 1 to 3 | What we are building, the invariants, the vocabulary | Read first |
| 4 | Contracts: API, ledger, hashing, execution, derived state, checks, monitor, export, CLI, and the query layer that reads the ledger as a knowledge graph | **Normative** |
| 5, 6 | The skill text and the optional hook layer | Normative for behavior, draft for wording |
| 7, 8 | What the POC proved, and what it does not do | Evidence |
| 9 to 12 | Build phases, orchestration for a lead plus subagents, acceptance scenarios, behavior experiment | The work |
| 13, 14 | Decisions for the owner, and the kickoff prompt | Start here when ready to build |
| Appendix A | POC source, embedded with file markers | Reference only |

Three rules for reading it:

1. Where the POC and section 4 disagree, section 4 wins. The POC shows intended behavior and user experience. It is not the implementation, and section 8 lists what it gets wrong or skips.
2. The POC's scenario suite is the floor. Whatever is built must keep those scenarios passing before anything new is added.
3. Nothing may be added that breaks an invariant in section 2, even if it makes a scenario easier to pass.

### Regenerate and run the POC

Save this as `split.py` next to the plan and run it. It writes the tree under `poc/`.

```python
import os, re, sys
text = open(sys.argv[1], encoding="utf-8").read()
pat = r"<!-- wf:file (\S+) -->\n````[a-z]*\n(.*?)\n````\n<!-- wf:end -->"
for path, body in re.findall(pat, text, re.S):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8").write(body + "\n")
    print("wrote", path)
```

```bash
python split.py wf-build-plan.md
python poc/demo/session.py        # replays an 11-run analysis; writes poc/demo/work/monitor.html
python poc/tools/scenarios.py     # 21 acceptance scenarios; expect "21 of 21 scenarios passed"
python poc/wf.py lessons poc/demo/work/analysis.py     # what the analysis taught, derived from the ledger
python poc/wf.py why poc/demo/work/analysis.py effect  # why the main claim says what it says
```

The session needs Python 3.10 or later with pandas and numpy. The kernel itself imports only the standard library. `tools/shot.py` needs Playwright and Chrome and is optional.

### Constraints assumed here

Correct any that are wrong before phase 1.

- **Python only.** The tool uses the standard library. pandas, numpy and DuckDB appear only when an analysis uses them.
- **The target environment is closed.** No network and no MCP servers at run time. That includes the monitor: it may not fetch fonts, scripts or data.
- **Skills library rules apply.** The skill lives in `skills/wf/`, must pass `check_skills.py`, keeps SKILL.md under the R9 body cap, and keeps its build-source bundle in `.specs/wf/`.
- **Hooks are optional.** Every guarantee has to hold without them. Hooks may only harden.
- **HTML is one file.** No build step, no dependencies, data embedded as a JSON island.

### A correction to an earlier estimate

Earlier in the design discussion the kernel was described as "one file, a few hundred lines". The POC kernel is 2,024 lines and the monitor template is 780. Roughly: 210 for the hashing and digest core shared with notebooks, 430 for the verbs, cache and ledger, 170 for cells and runs, 260 for derived state, 90 for the static plan, 200 for the notebook shim and export, 530 for the query layer, 140 for the command line. Plan for that size plus tests. It is still one file with no dependencies.

---

## 1. What we are building

Analysis done by an agent is hard to inspect while it runs, hard to gate, and hard to rerun without the agent. `wf` fixes that with one move borrowed from Code Mode: the agent writes the analysis as a program, a runner executes it and hands back only a short report, and the program is what you keep.

There are five parts.

| Part | What it is |
|---|---|
| Kernel, `wf.py` | Runs a `# %%` script, caches results by hash, writes an append-only ledger |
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

---

## 2. Invariants

Number these in commit messages and reviews. A change that breaks one is wrong even if tests pass.

| # | Invariant |
|---|---|
| I1 | The ledger is append-only and is the only source of truth. Every view (monitor, status, export) is a pure function of the ledger plus the current script text. |
| I2 | The runner writes the ledger. The agent never does. Recording is a side effect of running, so it costs the agent no extra steps. |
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

---

## 3. Vocabulary

| Term | Meaning |
|---|---|
| Cell | A block of the script that starts with `# %%`. Kinds: **record** (calls a verb), **defs** (binds names, no verbs), **look** (neither: scratch). |
| Handle | What a verb returns. `.value` loads a fresh copy of the result, `.d` is the small view that checks and claims see, `.key` is the node key. |
| Node key | Identity of a computation (I4). Changing code, inputs, parameters or seed gives a new key. |
| Content hash | Identity of a result's value. |
| Digest | A bounded description of a result: for a table, its shape, per-column summary and first rows; for a record, the record. The agent, the checks, the claims and the monitor all see digests. |
| Run | One `wf exec`. The script always executes from the top. |
| Current / dead end | A node touched by the latest run is current. A node that an edit left behind is a dead end. Dead ends stay in the ledger and count. |
| Protected | A result marked `protect=True` with a `budget`, such as a holdout. |
| Peek | Reading a protected result outside a step. It is recorded and spends budget. |
| Confirmatory / exploratory | A result is confirmatory when every input and choice behind it was fixed before its protected data was first used. Everything else is exploratory. |
| Group | A label on alternatives of the same thing (`group="spec"`). `trials(group)` counts every alternative ever tried. |
| Review | An approval or rejection bound to one node key. Any change to the thing reviewed gives it a new key, so the review no longer applies. |
| Version | Nodes that share a name, in order of first appearance. `name@2` is the second. The latest current one is what the bare name means. |
| Lesson | A contrast with a cause and an effect: a fix, a revision, a selection, a replication. Derived from the ledger, or written by the agent as a claim of kind `lesson`. |

---

## 4. Contracts (normative)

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
```

Rules:

- `inputs` and `params` may be handles or plain JSON-able literals. Handles become edges. Literals become part of the node key.
- `name` defaults to the function name. One name per logical result. In a loop, pass `name=`.
- `pred` receives the `.d` view of each handle in `on`. It returns a bool, or `(bool, detail_text)`.
- `must` in `check_lineage` accepts handles or function names. A function name is satisfied when a step that ran that function is upstream. This is how "a required function must have run" is expressed.
- `claim` raises if any keyword value is not a handle. Template fields look like `{alias.path:format}` and resolve against `.d`.
- `primary` names the result that decides whether the claim is confirmatory. It defaults to the first result the template cites.
- The verbs are injected into the script's namespace. `from wf import *` also works.

To add in the build (not in the POC): `register_digester(type, fn)`, `register_serializer(type, dump, load)`, and by-reference handles `ref(location, fingerprint)` for data too large to copy, such as a DuckDB table.

### 4.2 On-disk layout

```
analysis.py            the script (the deliverable)
monitor.html           rebuilt after every run
.wf/ledger.jsonl       append-only event log (I1)
.wf/cache/<key>.pkl    one file per computed node
.wf/overrides.json     optional decision overrides, same shape as --set
.wf/code/script.py     copy of the script as last run
```

### 4.3 Ledger events

One JSON object per line. Common fields: `seq` (strictly increasing integer), `t` (type), `run`, `ts`, and `cell` when inside a cell. Strict JSON: no NaN or Infinity.

| `t` | When | Fields |
|---|---|---|
| `run_start` | A run begins | `script`, `script_sha`, `n_cells`, `overrides?`, `cold?` |
| `run_end` | A run ends | `status` (`ok` or `error`), `blocked?` (names of failing blocking checks), `title?`, `note?` |
| `cell` | A cell finished or was skipped | `i`, `title`, `sha`, `kind`, `status`, `error?`, `stdout?`, `dur_ms?`, `binds?` (variable to node key), `lkey?`, `cached?` |
| `step` | A step was computed | `key`, `name`, `occ`, `fn`, `src`, `fp` (name to hash for the function, each helper and each constant it reads), `inputs[{key, arg}]`, `params`, `seed`, `dur_ms`, `stdout?`, `group?`, `protected?{budget}`, `status`, `error?`, `out`, `digest` |
| `step` | A step was reused | `key`, `name`, `occ`, `cached: true` |
| `verify` | A cold run recomputed a known step | `key`, `name`, `occ`, `ok`, `exact`, `out`, `expected`, `dur_ms` |
| `decide` | A decision got a new value | `key`, `name`, `value`, `why?`, `evidence?`, `revises?` (previous key), `overridden?`, `digest`, `out` |
| `decide` | Unchanged | `key`, `name`, `cached: true` |
| `count` | `trials(group)` | `key`, `name`, `group`, `value`, `keys`, `digest`, `out`; or the `cached` form |
| `check` | A check was evaluated | `name`, `on[]`, `ok`, `kind`, `blocking`, `src`, `detail?`, `note?`, `ident`, `cached?` (same outcome as its latest record) |
| `claim` | A claim was stated | `name`, `kind`, `template`, `text`, `parts[{t, ref?, path?, key?}]`, `primary`, `evidence[]`, `ident`, `cached?` |
| `review` | `wf review` | `key`, `name`, `verdict` (`ok` or `reject`), `by`, `note?` |
| `peek` | A protected result was read outside a step | `key`, `name` |

Sample lines from the POC ledger, trimmed:

```json
{"seq": 12, "t": "step", "run": 2, "ts": 1796615168.665, "cell": 1, "key": "e1da692e55e5", "name": "load_teams", "occ": 0, "cached": true}
{"seq": 18, "t": "step", "run": 2, "ts": 1796615168.674, "cell": 3, "status": "ok", "out": "daee3a977c2bad92", "digest": {"type": "table", "rows": 6211, "cols": 5, "nulls": 0, "columns": "...", "head": "..."}, "key": "cbbdabba3e03", "name": "join_vendor", "occ": 0, "fn": "join_vendor", "src": "def join_vendor(spend, vendor_map):     \"\"\"Attach the ven...", "inputs": [{"key": "e0f02a3700e1", "arg": "spend"}, {"key": "0440ac55454a", "arg": "vendor_map"}], "params": {}, "seed": 1778336526, "dur_ms": 2, "fp": {"join_vendor": "89ca2434"}}
{"seq": 19, "t": "check", "run": 2, "ts": 1796615168.675, "cell": 3, "name": "join_keeps_rows", "on": ["cbbdabba3e03", "e0f02a3700e1"], "ok": false, "kind": "contract", "blocking": true, "src": "rows(join_vendor) == rows(load_spend)", "detail": "6,211 rows out, 5,760 rows in", "ident": "2b0cd43a3cca"}
{"seq": 119, "t": "decide", "run": 7, "ts": 1796615170.674, "cell": 7, "key": "bba1c7f92573", "name": "outliers", "value": {"method": "winsorize", "q": 0.975}, "why": "Three teams made large one-off purchases after month 13. Clip harder so they do not drive the variance.", "revises": "1c4798e295bb", "digest": {"type": "record", "value": {"method": "winsorize", "q": 0.975}}, "out": "7bc4ae6190123376"}
{"seq": 163, "t": "review", "run": 8, "ts": 1796615171.309, "key": "1457b71bca27", "name": "spec", "verdict": "ok", "by": "owner", "note": "ANCOVA is fine. Report the interval, not only p."}
{"seq": 248, "t": "claim", "run": 10, "ts": 1796615172.178, "cell": 12, "name": "effect", "template": "On the untouched holdout the estimated effect of enrollme...", "text": "On the untouched holdout the estimated effect of enrollme...", "parts": [{"t": "On the untouched holdout the estimated effect of enrollment on post-period spend per team is "}, {"t": "-4.9%", "ref": "r", "path": "effect_pct", "key": "9fd3c5b98f3c"}, {"t": " (95% CI "}, "..."], "primary": "9fd3c5b98f3c", "kind": "finding", "evidence": ["9fd3c5b98f3c", "ed691c8f5351"], "ident": "3d0de8e1039b"}
```

### 4.4 Hashing, node keys, cache

**Content hash.** Tables hash by cell values, column names and dtypes. Arrays hash by bytes, dtype and shape. Plain data hashes by canonical JSON. Anything else hashes by its pickle bytes, which is weak and should be flagged.

**Node key.**

$$\text{key} = H\big(\text{name},\ \text{fingerprint}(fn),\ \text{input keys},\ \text{literal params},\ \text{seed}\big)$$

- `fingerprint(fn)` is the source of `fn`, of every script-defined function it references, transitively, and the value of every plain constant it reads from the script's globals. Editing a helper therefore invalidates exactly the results that depend on it.
- The seed is the explicit `seed=` or, by default, a value derived from the step name and its occurrence. Before a step runs, `random` and `numpy.random` are seeded with it, so unseeded randomness through those is still reproducible.

**Cache.** A step whose key has a successful record and a cache file is reused. Otherwise it runs. Inputs are deserialized fresh for every step (I5).

**Tolerance.** Two results match when their content hashes are equal, or when their digests agree to a relative tolerance of $10^{-9}$ on every numeric leaf. The second rule exists for floating-point noise across platforms.

### 4.5 Execution model

- The script is split at lines that match `^#\s*%%`. A cell's kind comes from static analysis: it calls a verb (record), or binds module-level names (defs), or neither (look).
- Every run executes all cells in order in one fresh namespace. There is no kernel state between runs and no pause or resume.
- A **look** cell echoes its last expression like a notebook. Its output is cached by its source and the keys of the handles it reads, and it is skipped while those are unchanged.
- A cell that raises stops the run. Exit code 1.
- `--strict`: exit 2 if any blocking check is failing at the end.
- `--cold`: ignore the cache, recompute every step, compare with the record, write `verify` events, exit 2 on any difference.
- `--set NAME=JSON` and `.wf/overrides.json`: replace decision values for this run.
- `--live`: rebuild the monitor after every cell. A page built during a run reloads itself every two seconds.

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

Everything below is recomputed from the ledger. The POC function `derive()` is the executable reference.

- **Nodes.** The first successful event for each key defines the node. `touch` lists every run that used it.
- **Current.** A node touched by the latest run. If the latest run failed, nodes touched by the run before it also count.
- **Lineage.** $\mathrm{anc}(N)$ is the transitive closure over step inputs. Evidence listed on a decision is shown as an edge but is not lineage.
- **Decisions.** History per name. A revision records which results had already been computed with the old value.
- **Checks.** Latest outcome per name, plus the history of changes.
- **Counts.** $k$ per group over every alternative ever computed. Uses and peeks per protected result.

**Order rule.** Let $P$ be a protected result with budget $b$. Let $t_0(N)$ be the ledger position where node $N$ first appears. Let $C(P)$ be the distinct steps that take $P$ directly as an input, ordered by $t_0$, and let $q$ be the number of peeks at $P$. Define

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

`wf plan script.py` reads the script without running it and reports, per declared result: its inputs (by variable), the first line of its function's docstring, and its exit conditions (the checks written against it). The monitor shows declared nodes with a dashed outline until they have run. A declaration inside a loop or comprehension is one "dynamic" node.

This is the prototype view: the agent writes cells with function stubs and verb calls, the human reads the graph and the exit conditions, and nothing has executed yet.

### 4.9 Monitor

One HTML file. The data island is `<script type="application/json" id="wf-data">` with these keys:

| Key | Content |
|---|---|
| `meta` | Title, note, script name, version, build time, status, `live` |
| `runs` | Per run: start and end positions, status, counts of computed, reused and verified |
| `nodes`, `order` | Derived nodes by key, and their order of first appearance |
| `cells` | The current script's cells with source, kind, dependencies, last status, output, and the steps each produced |
| `decisions`, `checks`, `claims`, `reviews`, `counts` | Derived state from 4.6 |
| `events` | The ledger without heavy fields, each with a one-line message |
| `plan` | The static plan from 4.8 |
| `frozen`, `export.shim` | What a notebook needs: recorded counts and ledger-only check outcomes, and the shim source |
| `ask` | A few query-layer answers, precomputed, for the Ask view |

Views and behavior, all present in the POC:

| View | Must do |
|---|---|
| Header | Status, and one strip of counts: results and dead ends, checks, decisions and revisions, $k$ per group, uses per protected result, claims by tag |
| Replay | A slider over ledger positions and a play button. The graph is redrawn from the events up to that position. Position 0 is the declared plan. |
| Graph | Layered top to bottom. Layers wrap to the box width, so there is no sideways scrolling at 100%. Shapes and marks, not only color: pill for a decision, double outline for confirmatory, dashed for declared or dead end, a stripe for protected data, a circle, diamond or square for a passed, flagged or blocking-failed check. Toggle for dead ends. Lineage tracing. |
| Detail | For the selected node: what the script declared (purpose, inputs, exit conditions), what went in, what came out (digest), checks and reviews on it, why it is confirmatory or exploratory, the function source |
| Script | Every cell with its kind, whether it ran or was reused, its output, and the results it produced |
| Claims | Each claim with its tag and reason. Every number links to the result it came from. |
| Decisions | History and revision flags. A JSON box to try another value, which produces the rerun command and feeds the export. |
| Checks | All checks by state, with family, subject, detail and source. A composer that writes a check line to paste into the script. |
| Ask | Ready answers from the query layer, shown word for word as the agent reads them |
| Ledger | Every event. Tapping one moves the graph to that moment. |
| Export | Target picker. Shows which cells are included. Builds the notebook in the page. |

Constraints: no network request of any kind; usable at 380 px wide with no sideways page scroll; light and dark themes from one token block; keyboard reachable; no `alert`, `confirm` or `prompt`; the page never writes to disk (I11).

### 4.10 Notebook export

A notebook for target $T$ (a claim or a result) contains, in order:

1. A markdown cell: what it is and where it came from.
2. The shim: the hashing and digest code shared with the kernel, plus plain implementations of the verbs. `step` calls the function, hashes the result and compares it with the recorded hash. `decide` returns its value, or an override.
3. One line that loads the expected hashes and digests, the recorded counts, the recorded outcomes of ledger-only checks, and any overrides.
4. The script's own cells, verbatim, limited to those $T$ depends on. Dependencies between cells come from the names each cell binds and reads.
5. `wf_report()`, which prints for each result `identical`, `equal within tolerance` or `differs`, then the checks and the claims.

Rules:

- Cells are copied, never rewritten. The only generated code is the shim and the data line.
- Order, lineage, count and review outcomes are facts about the ledger. A notebook carries them as recorded. When an override is active they are reported as not applicable, and the report says the run is a what-if whose downstream results are exploratory.
- The same notebook must come out of the CLI and out of the page.

### 4.11 CLI

| Command | Does | Exit codes |
|---|---|---|
| `wf exec script.py [--set N=JSON] [--cold] [--strict] [--live]` | Run; compute only what is new | 0, 1 a cell failed, 2 strict or cold failure |
| `wf plan script.py` | Print and draw what the script declares, without running | 0 |
| `wf view script.py` | Rebuild the monitor from the ledger | 0 |
| `wf status script.py` | One-screen summary | 0 |
| `wf submit script.py` | Gate: last run clean and no blocking check failing | 0 or 2 |
| `wf export script.py --target T -o out.ipynb [--set N=JSON]` | Standalone notebook | 0 |
| `wf review script.py NAME (--ok or --reject) --by WHO [--note TEXT]` | Record a review of the current version | 0 or 1 |
| `wf lessons script.py [--json]` | What the analysis taught, with cause and effect | 0 |
| `wf why script.py X` | Why a claim or result says what it says | 0 |
| `wf trace script.py X` | The story of a result, a decision or a column | 0 |
| `wf diff script.py A B` | Two versions: cause and effect | 0 |
| `wf find script.py [filters]` | One line per match | 0 |
| `wf show script.py X [--code]` | One result in full, bounded | 0 |
| `wf graph script.py` | Nodes and typed edges as JSON | 0 |

To add in the build: `wf apply patch.json` (append checks proposed in the monitor to the script, after validation), `wf gc` (drop cache files of dead ends), and `wf lessons --export FILE` (append lesson lines to a shared file).

### 4.12 Query layer: the ledger as a knowledge graph

The ledger already holds a graph. Nodes are results, decisions, counts, claims and checks. Edges are what the run recorded: this result took that one as input, this decision fed that step, this claim cites that field. So there is no second store and nothing to keep in sync (I13). The query layer derives nodes and edges on demand and answers in plain text. On the POC ledger a query takes under 0.1 s, and it never loads data: it reads only the ledger.

This is what keeps retrieval free of noise. No edge is extracted or guessed by a model. An edge exists because code ran.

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
| `wf why X` | Why does this claim or result say what it says? | Its numbers and the result each came from; the call; the data path; each decision with its reason, revisions and reviews; the checks on the path, failures first; why it is confirmatory or exploratory |
| `wf trace X` | What is the story of this over time? | Every version, why each was replaced, what that did to the output, what it feeds, which claims rest on it |
| `wf trace COLUMN` | Where does this variable go? | Where it is born, where it is carried and how its distribution changes, where it ends and what comes out instead, where it is named, which claims are downstream |
| `wf diff A B` | What differs? | Cause, followed to the root: a decision, code, a helper, a constant, a parameter or a rewired input. Effect: the fields that moved. |
| `wf find` | Which things match? | One line per hit. Filters combine: `--kind --name --status --tag --group --run --col --text --up --down` |
| `wf show X` | Everything about one result | Call, output fields or column summary, checks, order. `--code` adds the source. |
| `wf graph` | The whole graph, for another tool | JSON: nodes and typed edges |

**Addressing.** A name means its current version. `name@2` is its second version. A script variable works, and so does a key prefix of six or more characters, a claim name, or a column name. When a word is both a result and a column, `trace` answers both readings.

**Rules for every answer.**

1. One screen: 30 lines or fewer by default. If more would match, say how many and how to narrow.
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

**Beyond one analysis.** `wf lessons --json` prints one object per lesson: its type, title, lines, and the ledger ids it rests on. A project memory can file the sentence and keep the ids as pointers back into the ledger, so the memory stays small and the evidence stays exact. Patterns across analyses are then a group-by on type and cause over those lines. Nothing in the kernel depends on this.

---

## 5. The skill

The protocol lives in the tool. The skill is a decision table and seven rules. Draft:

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

Two modes, same tool:

- **Trace-first (default, for discovery).** No plan is required. The agent explores, the ledger records, and the graph is a map of what was tried.
- **Plan-first (for repeatable pipelines).** The agent writes stubs and verb calls, runs `wf plan`, and the human approves the graph and exit conditions before anything executes.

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

### Not tested

- **Agent behavior.** No model ran. Whether an agent follows the skill, how much it explores under it, and what it costs in tokens are open. Section 12 tests them.
- **Scale.** The largest table has 5,760 rows and the ledger has 303 events.
- **Other analysis types.** One example: feature engineering, a small specification search, a hypothesis-style confirmation. No model fitting library, no time series.
- **Concurrency, interruption, Windows.**
- **The hook layer.** Nothing in section 6 is built.
- **Whether an agent uses the query layer well.** The answers are exact and small. Whether a model reaches for `wf why` instead of rereading is a behavior question for section 12.
- **The hosted save button.** The published copy of the monitor offers to save the notebook through its host. That path could not be exercised from the build sandbox.

---

## 8. What the POC gets wrong or skips

The build must close 1 to 12, 16, 18, 19, 21 and 22. The others are limits to state plainly, not bugs to fix.

| # | Gap | What to build |
|---|---|---|
| 1 | "Current" is a heuristic: touched by the last run, or by the one before if the last run failed | Explicit membership per run, and a `superseded_by` link from a dead end to what replaced it |
| 2 | Pickle only. No size policy, no eviction, no data by reference | Serializer registry, parquet for tables when available, by-reference handles with fingerprints, `wf gc` |
| 3 | The fingerprint sees functions and plain constants defined in the script. It misses imported local modules, files read inside a step, and package versions | Record package versions per run. Fingerprint local modules. Warn on literal file reads inside a step (an undeclared input). |
| 4 | Hashes are 12 and 16 hex characters | 32 or more |
| 5 | Table hashing relies on pandas and is not stable across pandas versions | Keep the tolerance rule as the fallback. Store library versions. Say so in the report. |
| 6 | Replay logic exists twice: `derive()` in Python and a lighter version in the page | One written spec, and a test that the page's state at position $k$ equals `derive` on the first $k$ events |
| 7 | Several calls rescan the whole ledger (`trials`, `check_budget`, `check_confirmatory`) | Incremental indexes |
| 8 | No locking. Two runs at once would interleave. A killed run can leave a torn last line. | A lock file. Tolerate and repair a torn last line. |
| 9 | Cell dependencies come from names only. `import *`, `globals()` and attribute mutation are invisible. | Keep over-inclusion, which is safe. Add warnings for the invisible cases. |
| 10 | The static plan handles straight-line code and comprehensions. Declared and actual nodes are matched by variable name. | Handle `for` loops with literal iterables. Record the variable on the step event instead of inferring it. |
| 11 | In the monitor: the detail panel shows the latest state while the graph replays; no search; no collapsing for large graphs; the check composer only writes a line to paste | Detail follows the replay position. Search. Group collapse above about 60 nodes. `wf apply`. |
| 12 | The island escapes only `</` | Escape every `<` as `\u003c` |
| 13 | Loading a pickle runs code | Treat `.wf/cache` as trusted-only. Never load a cache from someone else. State it in the skill. |
| 14 | Numbers in a claim are bound to results. The words are not. A claim can say "significant" beside $p = 0.056$. | Optional: `claim(..., requires=[check names])`, so a sentence can only be stated when named checks pass |
| 15 | Without hooks, an agent can still learn about protected data through code that never goes through `wf` | Detect-only by design (I10). The hook layer is the prevention. |
| 16 | Default seeds depend on the order of same-named steps | Require unique names, or derive the seed from the node's inputs |
| 17 | A look cell with side effects is skipped when cached | Document it: look cells must not have side effects |
| 18 | Integers above $2^{53}$ lose precision in the page | Write them as strings in digests |
| 19 | A what-if notebook keeps the original claim wording | Print the what-if banner above the claims, as the POC does, and say so in the export view |
| 20 | A column trace matches by name. A renamed or derived column ends the trace, and the answer lists what comes out instead. | Keep it by name. Do not attempt column-level lineage. |
| 21 | Queries rebuild the whole derived state each time | Fine at POC size. Reuse the indexes from gap 7. |
| 22 | Lessons are per ledger | `wf lessons --export FILE` for a shared file. No automatic sync. |
| 23 | Replication pairs are found only when the function and every non-data argument are equal | State the rule in the answer. Do not loosen it: a looser match would add noise. |

---

## 9. Build phases

Each phase ends with commands whose output is pasted into the report. "Done" without output is not done.

### Phase 0: contracts and fixtures (lead)

- Write `contracts/ledger.schema.json` and `contracts/island.schema.json` from sections 4.3 and 4.9.
- Freeze fixtures: the POC ledger, the island it derives, and the three exported notebooks.
- Port `tools/scenarios.py` to the test runner chosen in section 13.

Pass: both schemas validate the fixtures. S1 to S17 and Q1 to Q4 are green against the POC code.

### Phase 1: kernel (work package A)

Rebuild the kernel to section 4 and close gaps 1 to 5, 7 to 10, 16.

Pass: S1 to S17 and S18 to S27 are green. An unchanged rerun prints at most three lines. `wf exec` on an unchanged 13-cell script takes under one second beyond interpreter startup.

### Phase 2: monitor (work package B, parallel with phase 1)

Works from the frozen fixtures only, so it does not wait for the kernel. Rebuild the page to 4.9 and close gaps 6, 11, 12, 18.

Pass: S28 to S33 are green. No console errors on the fixtures at 390 px and 1,320 px. Zero network requests. The replay equivalence test passes at 20 sampled positions.

### Phase 3: export (work package C, after phase 1)

Harden slicing, add a whole-script export, close gap 19.

Pass: S6, S7, S8 and S34 to S36 are green. Notebooks validate against nbformat and run in a Jupyter kernel.

### Phase 4: query layer (work package D, after phase 1, parallel with phase 3)

Rebuild section 4.12 on the kernel's derived state and close gaps 21 and 22.

Pass: Q1 to Q4 and S38 to S43 are green. Every default answer on the fixtures is 30 lines or fewer.

### Phase 5: skill packaging (work package E, after phases 1 to 4)

- `skills/wf/SKILL.md` from section 5, plus `reference/` files for the API, the check presets, the query commands and the troubleshooting list.
- Package `wf.py` with the monitor template inlined, so the tool is one file.
- Bundle source in `.specs/wf/`.

Pass: `check_skills.py` reports zero findings for `skills/wf/`. S37 is green.

### Phase 6: behavior experiment (work package F)

Section 12. This is the first time a model runs under the skill. Expect to revise the skill text, the run report and the query answers after it.

### Phase 7: hook layer (work package G, optional)

Only if phase 6 shows leaks that the hook-free design cannot close. Section 6.

---

## 10. Orchestration: one lead, several implementers

| Role | Model | Owns |
|---|---|---|
| Lead | Fable | Contracts, the fixtures, integration, final acceptance, all questions to the owner |
| Implementer, one per work package | Opus subagent | Only the files listed for its package |
| Verifier, one per phase | A fresh Opus subagent | Running the scenarios and trying to break the invariants |

Rules:

1. **Contracts first, and only the lead changes them.** An implementer that needs a contract change stops and reports. It does not work around it.
2. **One owner per file.** No two subagents edit the same file. Packages A and B meet only at the fixtures.
3. **The verifier has not seen the work being made.** It gets the contracts, the built tree and the scenario commands. It does not get the implementer's transcript. Its second job is adversarial: for each invariant in section 2, try one way to break it and report what happened.
4. **Evidence, not assertion.** Every report carries the commands run and their output. The lead reruns the acceptance commands itself before accepting a phase.
5. **No new dependencies, no hooks before phase 7, no network.** These are scope limits, not suggestions.
6. **Small reports.** Each subagent returns: what changed (files), the pass output, what it could not do, and open questions. Nothing else.

Template for an implementer's task:

```text
Work package <A to G>: <title>
Read: wf-build-plan.md sections 2, 4.<n>, 8 (gaps <list>), and contracts/*.json. Do not read other packages' code.
You own: <files>. Touch nothing else.
Build: <one paragraph>.
Done when these commands pass, with output pasted: <commands>.
Out of scope: <list>.
If a contract seems wrong, stop and report. Do not change it.
Report: files changed, pass output, what you could not do, open questions.
```

File ownership:

| Package | Files |
|---|---|
| A kernel | `wf/kernel.py`, `wf/ledger.py`, `wf/cells.py`, `wf/derive.py`, `tests/test_kernel_*.py` |
| B monitor | `wf/monitor.template.html`, `tests/browser/*` |
| C export | `wf/export.py`, `wf/shim.py`, `tests/test_export_*.py` |
| D query | `wf/query.py`, `tests/test_query_*.py` |
| E packaging | `skills/wf/**`, `.specs/wf/**`, `tools/package.py` |
| F experiment | `experiments/**` |
| G hooks | `skills/wf/hooks/**` |

---

## 11. Acceptance scenarios for the build

S1 to S17 and Q1 to Q4 are in the POC and listed in section 7. These are new.

| # | Scenario | Pass condition |
|---|---|---|
| S18 | A by-reference handle to a DuckDB table | The node key changes when the table's fingerprint changes, and not otherwise |
| S19 | A registered digester for a custom type | Its digest appears in the run report and in the monitor |
| S20 | A registered serializer | The result round-trips; the content hash is stable across two processes |
| S21 | Two `wf exec` at once on one script | The second waits or exits cleanly. The ledger has no interleaved or torn line. |
| S22 | A run killed in the middle of a step | The next run recovers. A torn last line is repaired and reported. |
| S23 | Editing a function in an imported local module | Dependents recompute, or a warning names the module |
| S24 | A step reads a file by literal path | A warning names it as an undeclared input |
| S25 | A ledger with 20,000 events and 1,000 nodes | `wf exec` on an unchanged script stays under 2 s beyond startup. `wf view` stays under 3 s. |
| S26 | `wf apply` with a valid and an invalid patch | The valid one appends a cell that runs. The invalid one changes nothing and says why. |
| S27 | A script with `for` loops over literal lists | The static plan shows the right number of declared nodes |
| S28 | Replay equivalence | At 20 sampled positions, the page's node states equal `derive` on that prefix |
| S29 | The monitor on the large fixture from S25 | Opens in under 3 s. The graph is usable with groups collapsed. |
| S30 | Offline | Zero network requests. Works from `file://`. |
| S31 | 390 px wide | No sideways page scroll in any view |
| S32 | Keyboard only | Every node and control is reachable and has a visible focus state |
| S33 | Hostile strings in names, notes and cell output | Nothing is interpreted as markup |
| S34 | Whole-script notebook | Running it gives the same hashes as `wf exec --cold` |
| S35 | A sliced notebook where a look cell defines a variable that a later cell uses | The cell is included, or the export refuses with a clear message |
| S36 | The CLI notebook and the page notebook for the same target | Equal after parsing |
| S37 | The packaged single-file `wf.py` | Runs the demo session with no other file present |
| S38 | Every query on the large fixture from S25 | Default answers are 30 lines or fewer and return in under 1 s beyond startup |
| S39 | `wf why` on every live claim | Names every decision in the claim's lineage and every failing check on its path, checked against the derived state |
| S40 | `wf diff` after a code edit, a helper edit, a constant edit, a literal edit and a rewired input | Names the right cause in each of the five cases |
| S41 | `wf lessons --json` | Every lesson has a type, a title and ids, and every id resolves |
| S42 | A column name that also appears in prose, in a comment and as a local variable | Reported as named only where it is a quoted name or an attribute |
| S43 | `wf graph` | Uses only the ten edge types, and every edge endpoint resolves |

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

**Decision rule.** Ship the skill when B recovers at least as many planted findings as A, reproduces every time, and costs no more than 1.25 times A in tokens. If B explores less than A, the friction is in the skill text or the run report: fix those and rerun the losing task before touching the kernel. For the recall test, B should answer at least as correctly as A on fewer tokens read. If it does not use the queries, shorten the skill rows that point to them before changing the tool.

---

## 13. Decisions for the owner

Defaults are what the plan assumes if nothing is said.

| # | Decision | Default |
|---|---|---|
| 1 | Name and location | `wf`. Ledger in `.wf/` beside the script. |
| 2 | Canonical form | The `# %%` script. Notebooks are exports, per claim and whole-script. |
| 3 | Serialization | Pickle for anything, parquet for tables when available, by-reference handles for DuckDB tables |
| 4 | Gate policy | Checks advisory unless marked blocking. `wf submit` is the gate. Holdout budget 1. |
| 5 | Detail panel during replay | Follows the replay position (the POC shows the latest state) |
| 6 | Visual style | Keep the POC's token block. Swap tokens for a house style if wanted. |
| 7 | Test runner | Standard library `unittest`, to stay dependency-free |
| 8 | Hook layer | Deferred until after the behavior experiment |
| 9 | Tolerance for "same result" | Relative $10^{-9}$ on digest numbers when hashes differ |
| 10 | Where the builders run | Wherever Fable and Opus are available. The closed environment is the target, not the workshop. |
| 11 | Lessons across analyses | `wf lessons --json` lines, appended to a shared file by hand at first. A project memory keeps the sentence and the ledger ids as pointers. |
| 12 | Column-level lineage | Not built. Column traces stay by name and say so. |

---

## 14. Kickoff prompt

```text
You are the lead for building `wf`, an analytical workflow kernel. The full plan, contracts and a working
proof of concept are in wf-build-plan.md. Read all of it before doing anything.

Step 1. Regenerate and run the proof of concept exactly as section 0 says. Paste the last lines of both
commands. If any scenario fails, stop and tell me.

Step 2. Open the generated poc/demo/work/monitor.html and read section 7 against it, so you know what
the product should feel like.

Step 3. Phase 0 from section 9: write the two schemas, freeze the fixtures, port the scenarios. Show me
the schemas before you go on.

Step 4. Run phases 1 and 2 in parallel with one Opus subagent each, using the task template and the file
ownership table in section 10. Then phases 3 and 4 in parallel, then phase 5. After each phase, send a
fresh Opus subagent as verifier with the contracts, the tree and the scenario commands only.

Rules. You alone change contracts. One owner per file. No new dependencies, no network, no hooks before
phase 7. Every "done" carries command output, and you rerun the acceptance commands yourself before you
accept a phase. Section 2's invariants outrank any scenario.

Ask me the questions in section 13 now if their defaults are not acceptable. Otherwise use the defaults.
Stop after phase 5 and report: what passed, what did not, and what you would change in the plan.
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

## Appendix A: POC source

Reference only. See the rules in section 0. Run `split.py` to write these files under `poc/`.

### `poc/wf.py`

<!-- wf:file poc/wf.py -->
````python
#!/usr/bin/env python3
"""wf: a small kernel for agent-run analytical workflows (proof of concept).

Four verbs record what any analysis does:

    step(fn, *inputs, **params)    compute something        -> Handle
    decide(name, value, why=...)   fix a choice              -> Handle
    check(name, on, predicate)     assert a condition        -> bool
    claim(name, template, **h)     state a conclusion; its numbers are filled in from results

Run a `# %%` script with `python wf.py exec analysis.py`. Every run re-executes the
script from the top; results are cached by hash, so only new work runs. The ledger
(.wf/ledger.jsonl, append-only) is the single source of truth for the HTML monitor
and for the notebook export.

Standard library only. pandas / numpy are used when the analysis itself uses them.
"""

# ==== WF-CORE-BEGIN ====  (this block is inlined verbatim into exported notebooks)
import copy, hashlib, json, math, random, string, zlib


def _np():
    try:
        import numpy
        return numpy
    except Exception:
        return None


def _pd():
    try:
        import pandas
        return pandas
    except Exception:
        return None


def _canon(o):
    """Canonical JSON-able form of plain data, used for hashing."""
    np = _np()
    if np is not None and isinstance(o, np.generic):
        o = o.item()
    if o is None or isinstance(o, (bool, int, float, str)):
        return o
    if isinstance(o, (list, tuple)):
        return [_canon(x) for x in o]
    if isinstance(o, dict):
        return {str(k): _canon(v) for k, v in o.items()}
    return {"__h__": chash(o)}


def chash(o):
    """Content hash of a result. Tables hash by cell values, not by pickle bytes."""
    pd, np = _pd(), _np()
    h = hashlib.sha256()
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
    elif o is None or isinstance(o, (bool, int, float, str, list, tuple, dict)):
        h.update(b"js")
        h.update(json.dumps(_canon(o), sort_keys=True).encode())
    else:
        import pickle
        h.update(b"pk")
        h.update(pickle.dumps(o, protocol=4))
    return h.hexdigest()[:16]


def _j(o, depth=0):
    """Bounded, strictly-JSON copy of a value (digests must never carry NaN or huge payloads)."""
    pd, np = _pd(), _np()
    if np is not None and isinstance(o, np.generic):
        o = o.item()
    if o is None or isinstance(o, (bool, int)):
        return o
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
    return repr(o)[:300]


def digest(o):
    """Small description of a result: what the model, the checks, the claims and the monitor see."""
    pd, np = _pd(), _np()
    if pd is not None and isinstance(o, pd.DataFrame):
        cols = []
        for c in list(o.columns)[:40]:
            s = o[c]
            d = {"name": str(c), "dtype": str(s.dtype), "nulls": int(s.isna().sum())}
            if pd.api.types.is_numeric_dtype(s):
                if len(s):
                    d.update(min=_j(float(s.min())), max=_j(float(s.max())), mean=_j(float(s.mean())))
            else:
                d["unique"] = int(s.nunique(dropna=True))
                d["top"] = [[_j(k if isinstance(k, (str, int, float, bool)) else str(k)), int(v)]
                            for k, v in s.value_counts(dropna=True).head(3).items()]
            cols.append(d)
        head = json.loads(o.head(5).to_json(orient="records", date_format="iso", default_handler=str))
        return {"type": "table", "rows": int(len(o)), "cols": int(o.shape[1]),
                "nulls": int(o.isna().sum().sum()), "columns": cols, "head": head}
    if np is not None and isinstance(o, np.ndarray):
        return {"type": "array", "shape": list(o.shape), "dtype": str(o.dtype)}
    if np is not None and isinstance(o, np.generic):
        o = o.item()
    if isinstance(o, dict):
        return {"type": "record", "value": _j(o)}
    if isinstance(o, (list, tuple)):
        return {"type": "list", "len": len(o), "value": _j(o)}
    if o is None or isinstance(o, (bool, int, float, str)):
        return {"type": "scalar", "value": _j(o)}
    return {"type": type(o).__name__, "repr": repr(o)[:300]}


def view_of(dg):
    """What predicates and claim templates receive: a record's dict, a table's summary, a scalar."""
    t = dg.get("type")
    if t in ("record", "list", "scalar"):
        return dg.get("value")
    if t == "table":
        return {"rows": dg["rows"], "cols": dg["cols"], "nulls": dg["nulls"],
                "columns": {c["name"]: c for c in dg["columns"]}}
    return dg


def seed_for(name, occurrence=0):
    """Deterministic default seed, so unseeded randomness inside a step is still reproducible."""
    return zlib.crc32(("%s#%d" % (name, occurrence)).encode()) & 0x7FFFFFFF


def seed_all(seed):
    random.seed(seed)
    np = _np()
    if np is not None:
        np.random.seed(seed % (2 ** 32 - 1))


def render_claim(template, views):
    """Fill {alias.path:format} from result views. Returns (text, parts)."""
    out, parts = [], []
    for lit, field, spec, _conv in string.Formatter().parse(template):
        if lit:
            out.append(lit)
            parts.append({"t": lit})
        if field is None:
            continue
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


def close_enough(d1, d2, rtol=1e-9):
    """True when two digests agree up to floating-point noise."""
    a, b = _leaves(d1), _leaves(d2)
    if a.keys() != b.keys():
        return False
    for k in a:
        x, y = a[k], b[k]
        if isinstance(x, float) and isinstance(y, float):
            if not (x == y or abs(x - y) <= rtol * max(1.0, abs(x), abs(y))):
                return False
        elif x != y:
            return False
    return True
# ==== WF-CORE-END ====

import argparse, ast, contextlib, inspect, io, linecache, os, pickle, re, sys, textwrap, time, traceback

VERSION = "0.1-poc"
VERBS = {"step", "decide", "check", "claim", "trials", "check_rows", "check_budget",
         "check_lineage", "check_confirmatory", "check_reviewed"}
CONTROL_KW = {"name", "seed", "protect", "budget", "group"}


class WfError(Exception):
    pass


class _State:
    def __init__(self):
        self.root = None
        self.run = 0
        self.seq = 0
        self.cell = None
        self.events = []
        self.idx = {}        # node key -> first successful full event
        self.inp = {}        # node key -> input keys
        self.dec_cur = {}    # decision name -> key of the latest decide event
        self.cnt_cur = {}    # group -> key of the latest count event
        self.seen = {}       # ident of a check / claim -> its latest recorded outcome
        self.look = {}       # look-cell key -> first event
        self.occ = {}
        self.overrides = {}
        self.cold = False
        self.in_step = False
        self.say = []


S = _State()


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _key(*parts):
    return hashlib.sha256(json.dumps(_canon(parts), sort_keys=True).encode()).hexdigest()[:12]


def _cpath(key):
    return os.path.join(S.root, "cache", key + ".pkl")


def _index(e):
    t = e["t"]
    if t in ("step", "decide", "count") and not e.get("cached"):
        k = e["key"]
        if k not in S.idx or (S.idx[k].get("status") == "error" and e.get("status") == "ok"):
            S.idx[k] = e
        if t == "step":
            S.inp[k] = [i["key"] for i in e.get("inputs", [])]
        else:
            S.inp.setdefault(k, [])
    if t == "decide":
        S.dec_cur[e["name"]] = e["key"]
    if t == "count":
        S.cnt_cur[e["group"]] = e["key"]
    if t in ("check", "claim"):
        S.seen[e["ident"]] = e.get("ok", "stated")
    if t == "cell" and e.get("lkey") and e.get("status") == "ok" and not e.get("cached"):
        S.look.setdefault(e["lkey"], e)


def _open(root):
    S.__init__()
    S.root = root
    os.makedirs(os.path.join(root, "cache"), exist_ok=True)
    p = os.path.join(root, "ledger.jsonl")
    if os.path.exists(p):
        with open(p) as f:
            for line in f:
                if line.strip():
                    e = json.loads(line)
                    S.events.append(e)
                    _index(e)
    S.seq = max([e["seq"] for e in S.events], default=0)
    S.run = max([e["run"] for e in S.events], default=0)


def _log(t, **kw):
    """Append one event to the ledger. The ledger is never rewritten."""
    S.seq += 1
    e = {"seq": S.seq, "t": t, "run": S.run, "ts": round(time.time(), 3)}
    if S.cell is not None:
        e["cell"] = S.cell
    e.update({k: v for k, v in kw.items() if v is not None})
    line = json.dumps(e, allow_nan=False, default=str)
    with open(os.path.join(S.root, "ledger.jsonl"), "a") as f:
        f.write(line + "\n")
    S.events.append(e)
    _index(e)
    return e


class Handle:
    """A recorded result. `.value` loads a fresh copy; `.d` is the small view checks and claims see."""

    def __init__(self, key, name, kind, out, dg, inputs=(), protected=None, group=None, val=None):
        self.key, self.name, self.kind, self.out, self.digest = key, name, kind, out, dg
        self.inputs, self.protected, self.group, self._val = list(inputs), protected, group, val

    @property
    def value(self):
        if self.kind != "step":
            return copy.deepcopy(self._val)
        if self.protected and not S.in_step:
            _log("peek", key=self.key, name=self.name)
        with open(_cpath(self.key), "rb") as f:
            return pickle.load(f)

    @property
    def d(self):
        return view_of(self.digest)

    def __repr__(self):
        return "<%s %s %s: %s>" % (self.kind, self.name, self.key, _summ(self.digest))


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
    return dg.get("repr", t or "?")[:80]


def _fn_src(fn):
    try:
        return textwrap.dedent(inspect.getsource(fn)).strip("\n")
    except Exception:
        c = getattr(fn, "__code__", None)
        return repr((c.co_code, c.co_consts)) if c is not None else repr(fn)


def _fingerprint(fn, seen=None):
    """Source of fn, of every script-defined function it calls, and of the plain constants it reads.

    This is what makes an edit to a helper invalidate the cached results that depend on it.
    """
    seen = {} if seen is None else seen
    code = getattr(fn, "__code__", None)
    if code is None or id(fn) in seen:
        return seen
    seen[id(fn)] = [getattr(fn, "__qualname__", "fn").split(".<locals>.")[-1], _fn_src(fn)]
    names, stack = set(), [code]
    while stack:
        c = stack.pop()
        names |= set(c.co_names)
        stack += [k for k in c.co_consts if hasattr(k, "co_names")]
    g = getattr(fn, "__globals__", {})
    for n in sorted(names):
        o = g.get(n)
        c2 = getattr(o, "__code__", None)
        if c2 is not None and str(c2.co_filename).startswith("<wf-cell"):
            _fingerprint(o, seen)
        elif n in g and not n.startswith("__") and isinstance(o, (bool, int, float, str, tuple, list, dict)):
            seen["const:" + n] = ["const:" + n, json.dumps(_canon(o), sort_keys=True)[:4000]]
    return seen


def _ancestors(key, memo=None):
    memo = {} if memo is None else memo
    if key in memo:
        return memo[key]
    memo[key] = set()
    out = set()
    for i in S.inp.get(key, []):
        out.add(i)
        out |= _ancestors(i, memo)
    memo[key] = out
    return out


# ---------------------------------------------------------------- the four verbs

def step(fn, *args, name=None, seed=None, protect=False, budget=1, group=None, **params):
    """Compute something. Reuses the cached result when the function, its inputs and its parameters are unchanged."""
    if not callable(fn):
        raise WfError("step(fn, ...): the first argument must be a function")
    name = name or getattr(fn, "__name__", "step")
    occ = S.occ.get(name, 0)
    S.occ[name] = occ + 1
    ins = []

    def spec(a, label):
        if isinstance(a, Handle):
            ins.append({"key": a.key, "arg": label})
            return ["h", a.key]
        return ["v", _canon(a)]

    try:
        pnames = [q.name for q in inspect.signature(fn).parameters.values()
                  if q.kind in (q.POSITIONAL_ONLY, q.POSITIONAL_OR_KEYWORD)]
    except (TypeError, ValueError):
        pnames = []
    label = lambda i: pnames[i] if i < len(pnames) else str(i)
    a_spec = [spec(a, label(i)) for i, a in enumerate(args)]
    k_spec = [[k, spec(v, k)] for k, v in sorted(params.items())]
    eff_seed = seed if seed is not None else seed_for(name, occ)
    fp = sorted(_fingerprint(fn).values())
    fp_map = {n: _sha(t)[:8] for n, t in fp}
    key = _key("step", name, fp, a_spec, k_spec, eff_seed)
    lits = {label(i): a for i, a in enumerate(args) if not isinstance(a, Handle)}
    lits.update({k: v for k, v in params.items() if not isinstance(v, Handle)})
    first = S.idx.get(key)
    have = first is not None and first.get("status") == "ok"

    if have and not S.cold and os.path.exists(_cpath(key)):
        _log("step", key=key, name=name, occ=occ, cached=True)
        return Handle(key, name, "step", first["out"], first["digest"], [i["key"] for i in ins],
                      first.get("protected"), first.get("group"))

    buf, t0, err, out = io.StringIO(), time.time(), None, None
    S.in_step = True
    try:
        # inputs are loaded fresh for every step, so a step can never mutate what another step sees
        vals = [a.value if isinstance(a, Handle) else copy.deepcopy(a) for a in args]
        kvals = {k: (v.value if isinstance(v, Handle) else copy.deepcopy(v)) for k, v in params.items()}
        seed_all(eff_seed)
        t0 = time.time()
        try:
            with contextlib.redirect_stdout(buf):
                out = fn(*vals, **kvals)
        except Exception as ex:
            err = "%s: %s" % (type(ex).__name__, ex)
    finally:
        S.in_step = False
    dur = int((time.time() - t0) * 1000)
    prot = {"budget": int(budget)} if protect else None
    base = dict(key=key, name=name, occ=occ, fn=getattr(fn, "__name__", "fn"), src=_fn_src(fn), inputs=ins,
                params=_j(lits), seed=eff_seed, dur_ms=dur, stdout=buf.getvalue()[-1500:] or None,
                group=group, protected=prot, fp=fp_map)
    if err:
        _log("step", status="error", error=err, **base)
        S.say.append("  x %-18s FAILED  %s" % (name, err))
        raise WfError("step '%s' failed: %s" % (name, err))
    oh, dg = chash(out), digest(out)
    if have and S.cold:  # cold verification: recompute and compare with the recorded result
        ok = oh == first["out"] or close_enough(dg, first["digest"])
        _log("verify", key=key, name=name, occ=occ, ok=ok, out=oh, expected=first["out"], dur_ms=dur,
             exact=(oh == first["out"]))
        S.say.append("  %s %-18s %s" % ("=" if ok else "!", name, "identical" if oh == first["out"] else
                                          "equal within tolerance" if ok else "DIFFERS from the recorded result"))
        return Handle(key, name, "step", first["out"], first["digest"], [i["key"] for i in ins],
                      first.get("protected"), first.get("group"))
    with open(_cpath(key), "wb") as f:
        pickle.dump(out, f, protocol=4)
    _log("step", status="ok", out=oh, digest=dg, **base)
    S.say.append("  + %-18s %s  (%.2fs)" % (name, _summ(dg), dur / 1000))
    return Handle(key, name, "step", oh, dg, [i["key"] for i in ins], prot, group)


def decide(name, value, why="", evidence=()):
    """Fix a choice. Pass the returned Handle to steps so the choice is a recorded input."""
    over = name in S.overrides
    if over:
        value = S.overrides[name]
    try:
        json.dumps(value, allow_nan=False)
    except Exception:
        raise WfError("decide('%s'): the value must be plain JSON" % name)
    key = _key("decision", name, value)
    ev = evidence if isinstance(evidence, (list, tuple)) else [evidence]
    ev = [h.key for h in ev if isinstance(h, Handle)]
    cur = S.dec_cur.get(name)
    if cur == key:
        _log("decide", key=key, name=name, cached=True)
    else:
        _log("decide", key=key, name=name, value=value, why=why or None, evidence=ev or None,
             revises=cur, overridden=True if over else None, digest=digest(value), out=chash(value))
        S.say.append("  %s decision %s = %s" % ("~" if cur else "+", name, json.dumps(value)[:70]) +
                     ("   (revised)" if cur else ""))
    return Handle(key, name, "decision", chash(value), digest(value), val=value)


def trials(group):
    """How many distinct alternatives were ever tried in a group, dead ends included."""
    keys = sorted({e["key"] for e in S.events if e["t"] == "step" and not e.get("cached")
                   and e.get("group") == group and e.get("status") == "ok"})
    val = {"k": len(keys), "group": group}
    key = _key("count", group, keys)
    if S.cnt_cur.get(group) == key:
        _log("count", key=key, name="trials:" + group, group=group, cached=True)
    else:
        _log("count", key=key, name="trials:" + group, group=group, value=val, keys=keys,
             digest=digest(val), out=chash(val))
    return Handle(key, "trials:" + group, "count", chash(val), digest(val), val=val)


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


def _check(name, hs, ok, detail, kind, blocking, src, note=None):
    ident = _key("check", name, [h.key for h in hs], src)
    cached = S.seen.get(ident, "never") == bool(ok)
    _log("check", name=name, on=[h.key for h in hs], ok=bool(ok), kind=kind, blocking=bool(blocking),
         src=src, detail=detail or None, note=note or None, ident=ident, cached=True if cached else None)
    if not cached:
        S.say.append("  %s check %s (%s%s)%s" % ("ok" if ok else "FAIL", name, kind,
                                                 ", blocking" if blocking else "", ": " + detail if detail else ""))
    return bool(ok)


def check(name, on, pred, *, blocking=False, kind="contract", note=""):
    """Assert a condition on one or more results. The predicate sees their small views, not raw data."""
    hs = list(on) if isinstance(on, (list, tuple)) else [on]
    if not all(isinstance(h, Handle) for h in hs):
        raise WfError("check('%s'): `on` must be recorded results" % name)
    try:
        r = pred(*[h.d for h in hs])
        ok, detail = (bool(r[0]), str(r[1])) if isinstance(r, tuple) else (bool(r), "")
    except Exception as ex:
        ok, detail = False, "predicate raised %s: %s" % (type(ex).__name__, ex)
    return _check(name, hs, ok, detail, kind, blocking, _lambda_src(pred), note)


def check_rows(name, child, parent, **kw):
    """Contract: child has exactly as many rows as parent (a join must not fan out or drop rows)."""
    c, p = child.d["rows"], parent.d["rows"]
    return _check(name, [child, parent], c == p, "%s rows out, %s rows in" % (format(c, ","), format(p, ",")),
                  "contract", kw.get("blocking", False), "rows(%s) == rows(%s)" % (child.name, parent.name), kw.get("note"))


def _uses(pkey):
    """Distinct steps that ever consumed a protected result directly, and peeks at it outside any step."""
    cons, peeks = [], 0
    for e in S.events:
        if e["t"] == "step" and not e.get("cached") and pkey in [i["key"] for i in e.get("inputs", [])]:
            if e["key"] not in cons:
                cons.append(e["key"])
        if e["t"] == "peek" and e["key"] == pkey:
            peeks += 1
    return cons, peeks


def check_budget(name, protected, **kw):
    """Count: a protected result (a holdout) is consumed by at most `budget` distinct steps, ever."""
    b = (protected.protected or {}).get("budget", 1)
    cons, peeks = _uses(protected.key)
    used = len(cons) + peeks
    return _check(name, [protected], used <= b, "%d of %d uses%s" % (used, b, ", %d peeks" % peeks if peeks else ""),
                  "count", kw.get("blocking", False), "uses(%s) <= %d" % (protected.name, b), kw.get("note"))


def check_lineage(name, target, must_not=(), must=(), **kw):
    """Lineage: target descends from every `must` and from none of `must_not`."""
    anc = _ancestors(target.key)
    bad = [h.name for h in must_not if h.key in anc]
    miss = []
    for m in must:
        if isinstance(m, Handle):
            hit = m.key in anc
        else:  # a function or step name that must appear upstream (a required-function receipt)
            hit = any(S.idx[k].get("fn") == m or S.idx[k].get("name") == m for k in anc if k in S.idx)
        if not hit:
            miss.append(m.name if isinstance(m, Handle) else str(m))
    detail = "; ".join((["descends from " + ", ".join(bad)] if bad else []) +
                       (["missing upstream: " + ", ".join(miss)] if miss else [])) or "lineage as required"
    src = "lineage(%s): not from [%s]; from [%s]" % (target.name, ", ".join(h.name for h in must_not),
                                                     ", ".join(m.name if isinstance(m, Handle) else str(m) for m in must))
    return _check(name, [target], not bad and not miss, detail, "lineage", kw.get("blocking", False), src, kw.get("note"))


def check_confirmatory(name, result, **kw):
    """Order: every input and choice behind this result was fixed before its protected data was first used."""
    st = derive(S.events)
    n = st["nodes"].get(result.key, {})
    return _check(name, [result], n.get("tag") == "confirmatory", n.get("tag_why", ""), "order",
                  kw.get("blocking", False), "confirmatory(%s)" % result.name, kw.get("note"))


def check_reviewed(name, result, **kw):
    """Review: someone approved exactly this result. Any change to it gives it a new key and voids the review."""
    rv = [e for e in S.events if e["t"] == "review" and e["key"] == result.key]
    ok = bool(rv) and rv[-1]["verdict"] == "ok"
    detail = ("approved by %s" % rv[-1].get("by", "?")) if ok else ("rejected" if rv else "no review recorded for this version")
    return _check(name, [result], ok, detail, "review", kw.get("blocking", False), "reviewed(%s)" % result.name, kw.get("note"))


def claim(name, template, primary=None, kind="finding", **results):
    """State a conclusion. Every number comes from a recorded result, never from the model.

    kind is "finding" by default. Use "lesson" or "caveat" for what was learned about the data or the process.
    """
    for a, h in results.items():
        if not isinstance(h, Handle):
            raise WfError("claim('%s'): '%s' is not a recorded result; scratch values cannot be cited" % (name, a))
    text, parts = render_claim(template, {a: h.d for a, h in results.items()})
    for p in parts:
        if "ref" in p:
            p["key"] = results[p["ref"]].key
    refs = [p["key"] for p in parts if "key" in p]
    prim = primary.key if isinstance(primary, Handle) else (refs[0] if refs else None)
    ident = _key("claim", name, template, sorted([a, h.key] for a, h in results.items()), prim, kind)
    cached = S.seen.get(ident, "never") == "stated"
    _log("claim", name=name, template=template, text=text, parts=parts, primary=prim, kind=kind,
         evidence=sorted({h.key for h in results.values()}), ident=ident, cached=True if cached else None)
    if not cached:
        S.say.append("  \" %s %s: %s" % ("claim" if kind == "finding" else kind, name, text))
    return text


# ---------------------------------------------------------------- cells and runs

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
        c["i"], c["sha"] = i, _sha(c["src"])[:10]
    return analyze_cells(out)


def _stores(node):
    """Names a statement binds at module level (comprehension and lambda targets are local, so they do not count)."""
    if isinstance(node, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp, ast.Lambda,
                         ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        yield node.id
    for ch in ast.iter_child_nodes(node):
        yield from _stores(ch)


def analyze_cells(cells):
    """Per cell: names it binds, names it reads, its kind, and which earlier cells it depends on."""
    binders = {}
    for c in cells:
        tree = ast.parse(c["src"])
        binds, loads, verbs = set(), set(), False
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                binds.add(node.name)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                binds |= {(a.asname or a.name).split(".")[0] for a in node.names}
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
        for n in binds:
            binders[n] = c["i"]
    return cells


def _handles_in(v):
    if isinstance(v, Handle):
        return v.key
    if isinstance(v, dict) and v and all(isinstance(x, Handle) for x in v.values()):
        return {str(k): x.key for k, x in v.items()}
    if isinstance(v, (list, tuple)) and v and all(isinstance(x, Handle) for x in v):
        return {str(i): x.key for i, x in enumerate(v)}
    return None


def _run_cell(c, ns):
    fname = "<wf-cell %d:%s>" % (c["i"], c["sha"])
    src = c["src"]
    linecache.cache[fname] = (len(src), None, src.splitlines(True), fname)
    refs = []
    for n in c["loads"]:
        hk = _handles_in(ns.get(n))
        refs += [hk] if isinstance(hk, str) else sorted(hk.values()) if hk else []
    lkey = _key("look", c["sha"], sorted(refs)) if c["kind"] == "look" else None
    if lkey and lkey in S.look and not S.cold:
        _log("cell", i=c["i"], title=c["title"], sha=c["sha"], kind=c["kind"], lkey=lkey, status="ok", cached=True)
        return True
    tree = ast.parse(src, fname)
    last = None
    if c["kind"] != "record" and tree.body and isinstance(tree.body[-1], ast.Expr):
        last = ast.Expression(tree.body.pop().value)
    buf, t0, err = io.StringIO(), time.time(), None
    n_say = len(S.say)
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(tree, fname, "exec"), ns)
            if last is not None:
                v = eval(compile(last, fname, "eval"), ns)
                if v is not None:
                    print(v)
    except Exception as ex:
        tb = traceback.format_exc(limit=-3)
        err = "%s: %s" % (type(ex).__name__, ex)
        buf.write("\n" + tb)
    out = buf.getvalue()
    binds = {}
    for n in c["binds"]:
        hk = _handles_in(ns.get(n))
        if hk:
            binds[n] = hk
    _log("cell", i=c["i"], title=c["title"], sha=c["sha"], kind=c["kind"], lkey=lkey,
         status="error" if err else "ok", error=err, stdout=out[-3000:] or None,
         dur_ms=int((time.time() - t0) * 1000), binds=binds or None)
    if len(S.say) > n_say or err or (c["kind"] == "look" and out.strip() and not S.cold):
        S.say.insert(n_say, "cell %d  %s  [%s]" % (c["i"], c["title"] or "(untitled)", c["kind"]))
        if c["kind"] == "look" and out.strip() and not S.cold:
            S.say.append(textwrap.indent(out.strip()[:1200], "  | "))
        if err:
            S.say.append("  x " + err)
    return not err


def exec_script(path, sets=None, cold=False, strict=False, quiet=False, live=False):
    path = os.path.abspath(path)
    here = os.path.dirname(path)
    _open(os.path.join(here, ".wf"))
    S.run += 1
    S.cold = cold
    ov_path = os.path.join(S.root, "overrides.json")
    if os.path.exists(ov_path):
        S.overrides.update(json.load(open(ov_path)))
    S.overrides.update(sets or {})
    text = open(path).read()
    cells = split_cells(text)
    os.makedirs(os.path.join(S.root, "code"), exist_ok=True)
    with open(os.path.join(S.root, "code", "script.py"), "w") as f:
        f.write(text)
    _log("run_start", script=os.path.basename(path), script_sha=_sha(text)[:12], n_cells=len(cells),
         overrides=S.overrides or None, cold=True if cold else None)
    ns = {"__name__": "__wf__", "Handle": Handle}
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
    mine = [e for e in S.events if e["run"] == S.run]
    latest = {}
    for e in mine:
        if e["t"] == "check":
            latest[e["name"]] = e
    blocked = sorted(n for n, e in latest.items() if e["blocking"] and not e["ok"])
    n_exec = sum(1 for e in mine if e["t"] == "step" and not e.get("cached"))
    n_hit = sum(1 for e in mine if e["t"] == "step" and e.get("cached"))
    n_ver = [e for e in mine if e["t"] == "verify"]
    _log("run_end", status=status, blocked=blocked or None, title=ns.get("WF_TITLE"), note=ns.get("WF_NOTE"))
    out = view(path)
    if not quiet:
        head = "wf run %d: %d cells, %d computed, %d reused" % (S.run, len(cells), n_exec, n_hit)
        if cold:
            head = "wf run %d (cold verification): %d of %d results reproduced" % (
                S.run, sum(1 for e in n_ver if e["ok"]), len(n_ver))
        print(head)
        print("\n".join(S.say) if S.say else "  nothing new")
        if blocked:
            print("blocking checks failing: " + ", ".join(blocked))
        print("monitor: " + os.path.relpath(out, os.getcwd()))
    if status != "ok":
        return 1
    if (strict and blocked) or (cold and not all(e["ok"] for e in n_ver)):
        return 2
    return 0


# ---------------------------------------------------------------- derived state (pure function of the ledger)

def derive(events, cells=None):
    runs, nodes, order = [], {}, []
    touched, last_cell, occ_last, cur = {}, {}, {}, None
    for e in events:
        t = e["t"]
        if t == "run_start":
            cur = {"run": e["run"], "start": e["seq"], "ts": e["ts"], "cold": bool(e.get("cold")), "status": "running",
                   "n_exec": 0, "n_cached": 0, "n_verified": 0, "overrides": e.get("overrides"), "end": e["seq"]}
            runs.append(cur)
        elif t == "run_end" and cur:
            cur.update(end=e["seq"], status=e["status"], blocked=e.get("blocked") or [],
                       title=e.get("title"), note=e.get("note"))
        elif cur:
            cur["end"] = max(cur["end"], e["seq"]) if e["run"] == cur["run"] else cur["end"]
        if t in ("step", "decide", "count", "verify"):
            k = e["key"]
            touched.setdefault(k, []).append([e["run"], e["seq"]])
            if "cell" in e:
                last_cell[k] = (e["run"], e["cell"])
            if "occ" in e:
                occ_last[k] = e["occ"]
            if t == "step":
                cur["n_cached" if e.get("cached") else "n_exec"] += 1
            if t == "verify":
                cur["n_verified"] += 1
                if k in nodes:
                    nodes[k].setdefault("verified", []).append({"run": e["run"], "seq": e["seq"], "ok": e["ok"], "exact": e.get("exact")})
            elif not e.get("cached"):
                n = nodes.get(k)
                if n is None or (n.get("status") == "error" and e.get("status") == "ok"):
                    new = n is None
                    n = {"key": k, "name": e["name"], "first_seq": e["seq"], "first_run": e["run"], "n_exec": 0,
                         "digest": e.get("digest"), "out": e.get("out"), "inputs": e.get("inputs", [])}
                    if t == "step":
                        n.update(kind="step", fn=e.get("fn"), src=e.get("src"), params=e.get("params") or {},
                                 seed=e.get("seed"), status=e.get("status"), error=e.get("error"),
                                 dur_ms=e.get("dur_ms"), stdout=e.get("stdout"), group=e.get("group"),
                                 protected=e.get("protected"), fp=e.get("fp") or {})
                    elif t == "decide":
                        n.update(kind="decision", value=e.get("value"), why=e.get("why"), status="ok",
                                 evidence=e.get("evidence") or [], revises=e.get("revises"), overridden=bool(e.get("overridden")))
                    else:
                        n.update(kind="count", value=e.get("value"), group=e.get("group"), status="ok", keys=e.get("keys") or [])
                    nodes[k] = n
                    if new:
                        order.append(k)
                nodes[k]["n_exec"] += 1
    if not runs:
        runs = []
    last = runs[-1] if runs else None
    live_runs = {last["run"]} if last else set()
    if last and last["status"] != "ok" and len(runs) > 1:
        live_runs.add(runs[-2]["run"])
    anc, memo = {}, {}

    def ancestors(k):
        if k in memo:
            return memo[k]
        memo[k] = set()
        out = set()
        for i in nodes.get(k, {}).get("inputs", []):
            if i["key"] in nodes:
                out.add(i["key"])
                out |= ancestors(i["key"])
        memo[k] = out
        return out

    for k, n in nodes.items():
        anc[k] = ancestors(k)
        n["touch"] = touched.get(k, [])
        n["current"] = any(r in live_runs for r, _ in n["touch"])
        n["cell"] = last_cell[k][1] if k in last_cell and last_cell[k][0] in live_runs else None
        n["occ"] = occ_last.get(k, 0)
        n["anc"] = sorted(anc[k], key=lambda x: nodes[x]["first_seq"])

    # order family: confirmatory vs exploratory
    prot = [k for k, n in nodes.items() if n.get("protected")]
    desc = {p: [k for k in nodes if p in anc[k]] for p in prot}
    peeks = {p: [e["seq"] for e in events if e["t"] == "peek" and e["key"] == p] for p in prot}
    touch = {p: min([nodes[k]["first_seq"] for k in desc[p]] + peeks[p] + [10 ** 12]) for p in prot}
    cons = {p: sorted([k for k in desc[p] if p in [i["key"] for i in nodes[k]["inputs"]]],
                      key=lambda k: nodes[k]["first_seq"]) for p in prot}
    within = {p: set(cons[p][:max(0, nodes[p]["protected"]["budget"] - len(peeks[p]))]) for p in prot}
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
                    if not (({m} | anc[m]) & set(cons[p])) <= within[p]:
                        why = "%s was used beyond its budget of %d" % (nodes[p]["name"], nodes[p]["protected"]["budget"])
                elif nodes[m]["first_seq"] > touch[p]:
                    why = "%s was fixed after %s had already been used" % (nodes[m]["name"], nodes[p]["name"])
        n["tag"] = "exploratory" if why else "confirmatory"
        n["tag_why"] = why or "every input and choice was fixed before %s was first used" % ", ".join(nodes[p]["name"] for p in ps)

    # decisions
    decisions, dmap = [], {}
    for e in events:
        if e["t"] != "decide":
            continue
        d = dmap.get(e["name"])
        if d is None:
            d = dmap[e["name"]] = {"name": e["name"], "history": [], "current": None, "live": False}
            decisions.append(d)
        if not e.get("cached"):
            item = {"key": e["key"], "value": e.get("value"), "why": e.get("why"), "evidence": e.get("evidence") or [],
                    "seq": e["seq"], "run": e["run"], "revises": e.get("revises"), "overridden": bool(e.get("overridden"))}
            if item["revises"]:
                item["after_results"] = sorted(
                    [nodes[k]["name"] for k in nodes if nodes[k]["kind"] == "step" and item["revises"] in anc[k]
                     and nodes[k]["first_seq"] < e["seq"]])
            d["history"].append(item)
        d["current"] = e["key"]
        d["live"] = e["run"] in live_runs

    # checks, claims, reviews
    checks, cmap = [], {}
    for e in events:
        if e["t"] != "check":
            continue
        c = cmap.get(e["name"])
        if c is None:
            c = cmap[e["name"]] = {"name": e["name"], "history": []}
            checks.append(c)
        if not e.get("cached"):
            c["history"].append({"run": e["run"], "seq": e["seq"], "ok": e["ok"], "detail": e.get("detail"), "on": e["on"]})
        c.update(kind=e["kind"], blocking=e["blocking"], on=e["on"], ok=e["ok"], detail=e.get("detail"), src=e.get("src"),
                 note=e.get("note"), seq=e["seq"], run=e["run"], live=e["run"] in live_runs, cell=e.get("cell"))
    claims, kmap = [], {}
    for e in events:
        if e["t"] != "claim":
            continue
        c = kmap.get(e["name"])
        if c is None:
            c = kmap[e["name"]] = {"name": e["name"], "versions": 0}
            claims.append(c)
        if not e.get("cached"):
            c["versions"] += 1
            c["first_seq"] = c.get("first_seq", e["seq"])
        pn = nodes.get(e.get("primary"), {})
        c.update(template=e["template"], text=e["text"], parts=e["parts"], primary=e.get("primary"), kind=e.get("kind", "finding"),
                 evidence=e["evidence"], seq=e["seq"], run=e["run"], live=e["run"] in live_runs, cell=e.get("cell"),
                 tag=pn.get("tag", "exploratory"), tag_why=pn.get("tag_why", ""))
    reviews = [{"key": e["key"], "name": e.get("name"), "verdict": e["verdict"], "by": e.get("by"), "note": e.get("note"),
                "seq": e["seq"], "valid": nodes.get(e["key"], {}).get("current", False)} for e in events if e["t"] == "review"]
    for n in nodes.values():
        n["checks"] = [c["name"] for c in checks if c.get("live") and n["key"] == c["on"][0]]
        n["reviews"] = [r for r in reviews if r["key"] == n["key"]]

    groups = {}
    for k, n in nodes.items():
        if n["kind"] == "step" and n.get("group") and n.get("status") == "ok":
            g = groups.setdefault(n["group"], {"group": n["group"], "k": 0, "current": 0, "keys": []})
            g["k"] += 1
            g["current"] += 1 if n["current"] else 0
            g["keys"].append(k)
    budgets = [{"key": p, "name": nodes[p]["name"], "budget": nodes[p]["protected"]["budget"], "peeks": len(peeks[p]),
                "consumers": cons[p], "used": len(cons[p]) + len(peeks[p])} for p in prot if nodes[p]["current"]]

    # the script as it stands, merged with what the latest run did in each cell
    cell_out = []
    if cells is not None:
        ev_by_cell, look_out = {}, {}
        for e in events:
            if e["t"] == "cell":
                if e.get("lkey") and not e.get("cached"):
                    look_out[e["lkey"]] = e
                if last and e["run"] == last["run"]:
                    ev_by_cell[e["i"]] = e
        for c in cells:
            e = ev_by_cell.get(c["i"], {})
            src_e = look_out.get(e.get("lkey"), e) if e.get("cached") else e
            touches = [x for x in events if last and x["run"] == last["run"] and x.get("cell") == c["i"]
                       and x["t"] in ("step", "verify")]
            item = {"i": c["i"], "title": c["title"], "kind": c["kind"], "src": c["src"], "deps": c["deps"],
                    "status": e.get("status", "not run"), "cached": bool(e.get("cached")), "error": e.get("error"),
                    "stdout": src_e.get("stdout"), "dur_ms": src_e.get("dur_ms"),
                    "steps": [{"name": x["name"], "occ": x.get("occ", 0), "key": x["key"]} for x in touches],
                    "nodes": []}
            for var, hk in (e.get("binds") or {}).items():
                for sub, key in ([(None, hk)] if isinstance(hk, str) else list(hk.items())):
                    if key in nodes:
                        nodes[key]["var"] = var if sub is None else "%s[%s]" % (var, sub)
            seen = []
            for x in events:
                if last and x["run"] == last["run"] and x.get("cell") == c["i"] and x.get("key") in nodes and x["key"] not in seen:
                    seen.append(x["key"])
            item["nodes"] = seen
            cell_out.append(item)

    light = []
    for e in events:
        le = {k: e[k] for k in ("seq", "t", "run", "ts", "cell", "key", "name", "cached", "status", "ok", "kind",
                                "verdict", "i", "title", "blocking") if k in e}
        if e["t"] == "check":
            le["on0"] = e["on"][0]
        le["msg"] = _msg(e)
        light.append(le)

    summ = {
        "results": sum(1 for n in nodes.values() if n["kind"] == "step" and n["current"]),
        "dead_ends": sum(1 for n in nodes.values() if n["kind"] == "step" and not n["current"]),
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
    return {"runs": runs, "nodes": nodes, "order": order, "decisions": decisions, "checks": checks, "claims": claims,
            "reviews": reviews, "counts": {"groups": list(groups.values()), "budgets": budgets}, "cells": cell_out,
            "events": light, "summary": summ, "frozen": frozen}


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
        return "%s recomputed: %s" % (n, "identical" if e.get("exact") else "equal within tolerance" if e["ok"] else "DIFFERS")
    if t == "decide":
        if e.get("cached"):
            return "decision %s unchanged" % n
        return "decision %s %s %s" % (n, "revised to" if e.get("revises") else "set to", json.dumps(e.get("value"))[:60])
    if t == "count":
        return "%s counted%s" % (n, "" if e.get("cached") else ": k = %s" % (e.get("value") or {}).get("k"))
    if t == "check":
        return "check %s %s%s" % (n, "passed" if e["ok"] else "FAILED", ": " + e["detail"] if e.get("detail") else "")
    if t == "claim":
        return "claim %s%s" % (n, " (unchanged)" if e.get("cached") else " stated")
    if t == "review":
        return "review of %s by %s: %s" % (n, e.get("by", "?"), e["verdict"])
    if t == "peek":
        return "%s was read outside a step (counts against its budget)" % n
    return t


# ---------------------------------------------------------------- static plan (no execution)

def static_plan(cells):
    """Read the script without running it: which results it declares, their inputs and their exit conditions."""
    docs, known = {}, {}
    nodes, checks, claims = [], [], []
    for c in cells:
        for n in ast.walk(ast.parse(c["src"])):
            if isinstance(n, ast.FunctionDef):
                docs[n.name] = (ast.get_docstring(n) or "").strip().split("\n")[0]

    def refs(node):
        out = []
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and n.id in known and known[n.id] not in out:
                out.append(known[n.id])
        return out

    def const(node, default=None):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.JoinedStr):
            return "".join(v.value if isinstance(v, ast.Constant) else "*" for v in node.values)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) and isinstance(node.left, ast.Constant):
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

    for c in cells:
        src = c["src"]
        for stmt in ast.parse(src).body:
            target, direct = None, False
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                tg = stmt.targets[0]
                if isinstance(tg, ast.Name):
                    target, direct = tg.id, isinstance(stmt.value, ast.Call)
                elif isinstance(tg, ast.Subscript) and isinstance(tg.value, ast.Name):
                    target = tg.value.id
            for call, dyn in calls(stmt):
                f, kw = call.func.id, {k.arg: k.value for k in call.keywords if k.arg}
                if f == "step" and call.args:
                    a0 = call.args[0]
                    fn = a0.id if isinstance(a0, ast.Name) else getattr(a0, "attr", "fn")
                    label = const(kw.get("name"), fn) or fn
                    nid = target if (target and direct and not dyn) else ("%s[*]" % target if target else label)
                    ins = []
                    for a in list(call.args[1:]) + [v for k, v in kw.items() if k not in CONTROL_KW]:
                        ins += [r for r in refs(a) if r not in ins]
                    nodes.append({"id": nid, "label": label, "kind": "step", "fn": fn, "doc": docs.get(fn, ""),
                                  "inputs": ins, "cell": c["i"], "dynamic": bool(dyn or not direct),
                                  "protect": bool(const(kw.get("protect"), False)), "group": const(kw.get("group"))})
                    if target:
                        known[target] = nid
                elif f == "decide" and call.args:
                    label = const(call.args[0], "decision")
                    nid = target or label
                    val = ast.get_source_segment(src, call.args[1]) if len(call.args) > 1 else ""
                    nodes.append({"id": nid, "label": label, "kind": "decision", "inputs": [], "cell": c["i"],
                                  "dynamic": False, "doc": (val or "")[:160]})
                    if target:
                        known[target] = nid
                elif f == "trials" and call.args:
                    nid = target or "trials"
                    nodes.append({"id": nid, "label": "trials:%s" % const(call.args[0], "?"), "kind": "count",
                                  "inputs": [], "cell": c["i"], "dynamic": False, "doc": ""})
                    if target:
                        known[target] = nid
                elif f.startswith("check") and len(call.args) > 1:
                    pred = call.args[2] if f == "check" and len(call.args) > 2 else None
                    checks.append({"name": const(call.args[0], "check"), "on": refs(call.args[1]), "cell": c["i"],
                                   "helper": f, "blocking": bool(const(kw.get("blocking"), False)),
                                   "src": (ast.get_source_segment(src, pred if pred is not None else call) or f)[:240]})
                elif f == "claim" and len(call.args) > 1:
                    ev = []
                    for v in kw.values():
                        ev += [r for r in refs(v) if r not in ev]
                    claims.append({"name": const(call.args[0], "claim"), "template": const(call.args[1], ""),
                                   "refs": ev, "cell": c["i"]})
    return {"nodes": nodes, "checks": checks, "claims": claims}


# ---------------------------------------------------------------- monitor and notebook export

def _core_src():
    src = open(os.path.abspath(__file__)).read()
    a, b = src.index("# ==== WF-CORE-BEGIN ===="), src.index("# ==== WF-CORE-END ====")
    return src[a:b].split("\n", 1)[1].rstrip() + "\n"


SHIM_TAIL = r'''
# ---- notebook shim: the four verbs as plain calls, each result compared with the recorded run ----
_WF = {"expected": {}, "frozen": {}, "overrides": {}, "n": {}, "log": [], "claims": [], "checks": []}


class Handle:
    def __init__(self, name, value, kind="step"):
        self.name, self.kind, self._v = name, kind, value
        self.digest, self.out, self.key, self.protected = digest(value), chash(value), None, None

    @property
    def value(self):
        return copy.deepcopy(self._v)

    @property
    def d(self):
        return view_of(self.digest)

    def __repr__(self):
        return "<%s %s>" % (self.kind, self.name)


def step(fn, *args, name=None, seed=None, protect=False, budget=1, group=None, **params):
    name = name or fn.__name__
    i = _WF["n"].get(name, 0)
    _WF["n"][name] = i + 1
    exp = _WF["expected"].get(name, [])
    e = exp[i] if i < len(exp) else None
    vals = [a.value if isinstance(a, Handle) else copy.deepcopy(a) for a in args]
    kv = {k: (v.value if isinstance(v, Handle) else copy.deepcopy(v)) for k, v in params.items()}
    seed_all(seed if seed is not None else seed_for(name, e["occ"] if e else i))
    h = Handle(name, fn(*vals, **kv))
    status = ("not in the recorded run" if e is None else "identical" if h.out == e["out"] else
              "equal within tolerance" if close_enough(h.digest, e["digest"]) else "differs")
    _WF["log"].append((name, status))
    return h


def decide(name, value, why="", evidence=()):
    if name in _WF["overrides"]:
        value = _WF["overrides"][name]
        print("decision %s overridden -> %r" % (name, value))
    return Handle(name, value, "decision")


def trials(group):
    return Handle("trials:" + group, _WF["frozen"].get("trials", {}).get(group, {"k": None, "group": group}), "count")


def check(name, on, pred, *, blocking=False, kind="contract", note=""):
    hs = list(on) if isinstance(on, (list, tuple)) else [on]
    try:
        r = pred(*[h.d for h in hs])
        ok, detail = (bool(r[0]), str(r[1])) if isinstance(r, tuple) else (bool(r), "")
    except Exception as ex:
        ok, detail = False, "predicate raised %s: %s" % (type(ex).__name__, ex)
    _WF["checks"].append((name, ok, detail, blocking))
    return ok


def check_rows(name, child, parent, blocking=False, **kw):
    c, p = child.d["rows"], parent.d["rows"]
    _WF["checks"].append((name, c == p, "%s rows out, %s rows in" % (format(c, ","), format(p, ",")), blocking))
    return c == p


def _recorded(name, *a, blocking=False, **kw):
    """Order, lineage, budget and review are facts about the ledger. A notebook can only carry them as recorded."""
    r = _WF["frozen"].get("checks", {}).get(name)
    if _WF["overrides"]:
        _WF["checks"].append((name, None, "recorded for the original decisions; it does not carry over to an override", blocking))
        return False
    _WF["checks"].append((name, bool(r and r["ok"]), "recorded in the ledger: " + str((r or {}).get("detail") or "no record"), blocking))
    return bool(r and r["ok"])


check_budget = check_lineage = check_confirmatory = check_reviewed = _recorded


def claim(name, template, primary=None, kind="finding", **results):
    text, _ = render_claim(template, {a: h.d for a, h in results.items()})
    _WF["claims"].append((name, text))
    return text


def wf_report():
    log = _WF["log"]
    same = sum(1 for _, s in log if s in ("identical", "equal within tolerance"))
    print("Reproduction report")
    for name, s in log:
        print("  %-22s %s" % (name, s))
    print("%d of %d results match the recorded run." % (same, len(log)))
    if _WF["overrides"]:
        print("What-if run: overrides are active (%s). Results downstream of them are expected to differ," % ", ".join(_WF["overrides"]))
        print("and everything downstream is exploratory: the choice was changed after the recorded results existed.")
    if _WF["checks"]:
        print("Checks")
        for name, ok, detail, blocking in _WF["checks"]:
            print("  %-4s %-28s %s" % ("n/a" if ok is None else "pass" if ok else "FAIL" if blocking else "flag", name, detail))
    if _WF["claims"]:
        print("Claims")
        for name, text in _WF["claims"]:
            print("  %s: %s" % (name, text))
    return {"results": len(log), "matching": same}
'''


def shim_source():
    return ("# wf notebook shim. It turns step / decide / check / claim into plain function calls,\n"
            "# so this notebook runs with no agent and without wf installed.\n" + _core_src() + SHIM_TAIL)


def build_island(script_path):
    here = os.path.dirname(os.path.abspath(script_path))
    if S.root != os.path.join(here, ".wf"):
        _open(os.path.join(here, ".wf"))
    text = open(script_path).read() if os.path.exists(script_path) else ""
    cells = split_cells(text)
    st = derive(S.events, cells)
    last = st["runs"][-1] if st["runs"] else None
    titled = [r for r in st["runs"] if r.get("title")]
    st["meta"] = {"title": (titled[-1]["title"] if titled else os.path.basename(script_path)),
                  "note": titled[-1].get("note") if titled else None,
                  "script": os.path.basename(script_path), "version": VERSION,
                  "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
                  "status": last["status"] if last else "planned", "live": False}
    st["plan"] = static_plan(cells)
    st["export"] = {"shim": shim_source()}
    st["ask"] = ask_samples(st)
    return st


def view(script_path, out=None, live=False):
    st = build_island(script_path)
    st["meta"]["live"] = bool(live)
    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "monitor.template.html")).read()
    data = json.dumps(st, allow_nan=False, default=str, separators=(",", ":")).replace("</", "<\\/")
    out = out or os.path.join(os.path.dirname(os.path.abspath(script_path)), "monitor.html")
    with open(out, "w") as f:
        f.write(tpl.replace("/*WF_DATA*/{}", data))
    return out


def cell_closure(cells, start):
    need = set(start)
    grew = True
    while grew:
        grew = False
        for i in list(need):
            for j in cells[i]["deps"]:
                if j not in need:
                    need.add(j)
                    grew = True
    return sorted(need)


def build_notebook(st, target, overrides=None):
    """Assemble a standalone notebook that recomputes `target` from the script's own cells."""
    overrides = overrides or {}
    cells, nodes = st["cells"], st["nodes"]
    start = None
    for c in st["claims"]:
        if c["name"] == target and c.get("live"):
            start = [c["cell"]]
    if start is None:
        hit = [n for n in nodes.values() if n["current"] and (n["name"] == target or n["key"] == target or n.get("var") == target)]
        if not hit or hit[0]["cell"] is None:
            raise WfError("export: no current result or claim named '%s'" % target)
        start = [hit[0]["cell"]]
    need = cell_closure(cells, start)
    expected = {}
    for i in need:
        for s in cells[i]["steps"]:
            n = nodes[s["key"]]
            expected.setdefault(s["name"], []).append({"occ": s["occ"], "out": n["out"], "digest": n["digest"]})
    last = st["runs"][-1]
    payload = {"expected": expected, "frozen": st["frozen"], "overrides": overrides}
    md = ["# Rerun: %s\n" % target, "\n",
          "Exported from the wf ledger of `%s` (run %d, %s).\n" % (st["meta"]["script"], last["run"], st["meta"]["generated"]), "\n",
          "This notebook holds %d of the script's %d cells: the ones `%s` depends on. " % (len(need), len(cells), target),
          "It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n"]
    if overrides:
        md += ["\n", "**Overrides in effect:** `%s`. Results downstream of them are expected to differ.\n" % json.dumps(overrides)]

    def code(src):
        return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": src.splitlines(True)}

    nb_cells = [{"cell_type": "markdown", "metadata": {}, "source": md}, code(st["export"]["shim"]),
                code("_WF.update(json.loads(%s))" % json.dumps(json.dumps(payload, ensure_ascii=False), ensure_ascii=False))]
    for i in need:
        c = cells[i]
        nb_cells.append(code("# %%%% %s\n%s" % (c["title"] or "cell %d" % i, c["src"])))
    nb_cells.append(code("wf_report()"))
    return {"cells": nb_cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                              "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}


# ---------------------------------------------------------------- query layer: the ledger read as a small knowledge graph
# Nothing here is stored. Nodes are results, decisions, counts, claims and checks; edges are what the run recorded.
# Every answer is a few lines of text, and every line carries a name or id that can go straight into the next query.

EDGE_TYPES = ("input", "decides", "evidence", "cites", "checks", "revises", "supersedes", "reviews", "counts", "replicates")


def _k8(k):
    return k[:8]


def _g(v):
    return ("%.4g" % v) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


def _heads(n, limit=3):
    """The few fields of a node worth a line: its floats first."""
    if n["kind"] == "decision":
        return json.dumps(n.get("value"))[:60]
    if n["kind"] == "count":
        return "k=%s" % (n.get("value") or {}).get("k")
    if n.get("status") == "error":
        return "FAILED: %s" % (n.get("error") or "")[:60]
    dg = n.get("digest") or {}
    if dg.get("type") == "table":
        return "table %s x %d" % (format(dg["rows"], ","), dg["cols"])
    if dg.get("type") == "record":
        fl = [(k, v) for k, v in dg["value"].items() if isinstance(v, float)]
        items = fl[:limit] or list(dg["value"].items())[:limit]
        return ", ".join("%s=%s" % (k, _g(v) if isinstance(v, float) else json.dumps(v)[:24]) for k, v in items)
    return _summ(dg)


def _versions(st, name):
    return sorted([n for n in st["nodes"].values() if n["name"] == name], key=lambda n: n["first_seq"])


def _columns(st):
    """Column name -> table results that carry it, in order of first appearance."""
    out = {}
    for k in st["order"]:
        n = st["nodes"][k]
        dg = n.get("digest") or {}
        if n["kind"] == "step" and dg.get("type") == "table":
            for c in dg["columns"]:
                out.setdefault(c["name"], []).append(n)
    return out


def _resolve(st, ref):
    """name, name@N (Nth version), variable, key prefix, claim name or column name -> (kind, object)."""
    nodes = st["nodes"]
    m = re.match(r"^(.*)@(\d+)$", ref)
    if m and _versions(st, m.group(1)):
        v, i = _versions(st, m.group(1)), int(m.group(2))
        if 1 <= i <= len(v):
            return "node", v[i - 1]
    for c in st["claims"]:
        if ref in (c["name"], "claim:" + c["name"]):
            return "claim", c
    v = _versions(st, ref)
    if v:
        return "node", ([n for n in v if n["current"]] or v)[-1]
    byvar = [n for n in nodes.values() if n["current"] and n.get("var") and (n["var"] == ref or n["var"].split("[")[0] == ref)]
    if byvar:
        return "node", byvar[-1]
    hit = [n for k, n in nodes.items() if len(ref) >= 6 and k.startswith(ref)]
    if len(hit) == 1:
        return "node", hit[0]
    if ref in _columns(st):
        return "column", ref
    return None, None


def _miss(ref):
    return ["nothing is named '%s'. Try: wf find --text %s" % (ref, ref)]


def _causes(st, a, b, depth=0, seen=None):
    """Why two versions differ: a decision value, code, a helper, a constant, a literal, or a rewired input. Follows changed inputs to the root."""
    nodes, out = st["nodes"], []
    seen = set() if seen is None else seen
    if (a["key"], b["key"]) in seen or depth > 6:
        return out
    seen.add((a["key"], b["key"]))
    if a["kind"] == "decision" and b["kind"] == "decision":
        return ["decision %s changed %s -> %s" % (b["name"], json.dumps(a.get("value"))[:50], json.dumps(b.get("value"))[:50])]
    if a["kind"] != "step" or b["kind"] != "step":
        return ["%s replaced by %s" % (a["name"], b["name"])]
    fa, fb = a.get("fp") or {}, b.get("fp") or {}
    for k in sorted(set(fa) | set(fb)):
        if fa.get(k) != fb.get(k):
            out.append(("constant %s changed" % k[6:]) if k.startswith("const:") else
                       ("code of %s changed" % k) if k == (b.get("fn") or "") else ("helper %s changed" % k))
    pa, pb = a.get("params") or {}, b.get("params") or {}
    for k in sorted(set(pa) | set(pb)):
        if pa.get(k) != pb.get(k):
            out.append("parameter %s of %s changed %s -> %s" % (k, b["name"], json.dumps(pa.get(k))[:30], json.dumps(pb.get(k))[:30]))
    ia, ib = {i["arg"]: i["key"] for i in a["inputs"]}, {i["arg"]: i["key"] for i in b["inputs"]}
    for arg in sorted(set(ia) | set(ib)):
        ka, kb = ia.get(arg), ib.get(arg)
        if ka == kb:
            continue
        na, nb = nodes.get(ka), nodes.get(kb)
        if na and nb and na["name"] == nb["name"]:
            out += _causes(st, na, nb, depth + 1, seen)
        else:
            out.append("input %s of %s rewired %s -> %s" % (arg, b["name"], na["name"] if na else "nothing", nb["name"] if nb else "nothing"))
    return list(dict.fromkeys(out)) or ["no visible difference (seed or call order)"]


def _effect(a, b, limit=4):
    """What moved in the output between two versions."""
    da, db = a.get("digest") or {}, b.get("digest") or {}
    if da.get("type") == "table" and db.get("type") == "table":
        bits = ["%s %s -> %s" % (k, format(da[k], ","), format(db[k], ",")) for k in ("rows", "cols", "nulls") if da[k] != db[k]]
        return bits or (["same shape, different values"] if a.get("out") != b.get("out") else ["identical"])
    if da.get("type") == "record" and db.get("type") == "record":
        fl, other = [], []
        for k, x in da["value"].items():
            y = db["value"].get(k)
            if x == y:
                continue
            (fl if isinstance(x, float) or isinstance(y, float) else other).append("%s %s -> %s" % (k, _g(x) if not isinstance(x, str) else x, _g(y) if not isinstance(y, str) else y))
        return (fl + other)[:limit] or ["identical"]
    return ["output changed"] if a.get("out") != b.get("out") else ["identical"]


def _path(st, key):
    """Longest chain of data inputs ending at this node. Decisions are listed separately."""
    nodes, memo = st["nodes"], {}

    def best(k):
        if k not in memo:
            memo[k] = [k]
            ins = [i["key"] for i in nodes[k]["inputs"] if i["key"] in nodes and nodes[i["key"]]["kind"] == "step"]
            memo[k] = max([best(i) for i in ins], key=len, default=[]) + [k]
        return memo[k]

    return best(key)


def _call(st, n):
    nodes = st["nodes"]
    args = ["%s=%s" % (i["arg"], nodes[i["key"]]["name"]) for i in n["inputs"] if i["key"] in nodes]
    args += ["%s=%s" % (k, json.dumps(v)[:30]) for k, v in (n.get("params") or {}).items()]
    return "%s = %s(%s)" % (n["name"], n.get("fn") or "fn", ", ".join(args))


def _checks_on(st, keys, final=True):
    """Latest outcome of every check whose subject is one of these nodes."""
    out = []
    for c in st["checks"]:
        hit = None
        for h in c["history"]:
            if h["on"][0] in keys:
                hit = h
        if c.get("live") and c["on"][0] in keys:
            hit = {"ok": c["ok"], "detail": c.get("detail"), "on": c["on"], "run": c["run"]}
        if hit:
            out.append(dict(hit, name=c["name"], blocking=c["blocking"], kind=c["kind"]))
    return out


def _why_node(st, n):
    nodes, L = st["nodes"], []
    if n["kind"] == "decision":
        d = next(x for x in st["decisions"] if x["name"] == n["name"])
        L.append("decision %s = %s  [%s]  run %d" % (n["name"], json.dumps(n["value"])[:70], "current" if n["current"] else "superseded", n["first_run"]))
        if n.get("why"):
            L.append("  why: " + n["why"])
        if n.get("evidence"):
            L.append("  evidence: " + "; ".join("%s (%s)" % (nodes[k]["name"], _heads(nodes[k], 2)) for k in n["evidence"] if k in nodes))
        for h in d["history"]:
            if h.get("after_results"):
                L.append("  revised in run %d after these already existed: %s" % (h["run"], ", ".join(h["after_results"])))
        for r in n.get("reviews", []):
            L.append("  reviewed %s by %s%s" % (r["verdict"], r["by"], ": " + r["note"] if r.get("note") else ""))
        used = [x["name"] for x in nodes.values() if x["current"] and any(i["key"] == n["key"] for i in x["inputs"])]
        if used:
            L.append("  goes into: " + ", ".join(used))
        return L
    if n["kind"] == "count":
        return ["%s = %s alternatives ever computed in group %s: %s" % (n["name"], n["value"]["k"], n["group"], ", ".join(
            "%s%s" % (nodes[k]["name"], "" if nodes[k]["current"] else " (dead end)") for k in n.get("keys", []) if k in nodes))]
    L.append("%s  [%s%s]  run %d" % (_call(st, n), "current" if n["current"] else "dead end",
                                    ", confirmatory" if n.get("tag") == "confirmatory" else "", n["first_run"]))
    L.append("  out: " + _heads(n, 6))
    L.append("data path: " + " > ".join(nodes[k]["name"] + (" (protected)" if nodes[k].get("protected") else "") for k in _path(st, n["key"])))
    decs = [nodes[k] for k in n["anc"] if nodes[k]["kind"] == "decision"]
    if decs:
        L.append("decisions behind it")
        for d in decs:
            hist = next((x for x in st["decisions"] if x["name"] == d["name"]), {"history": []})["history"]
            item = next((h for h in hist if h["key"] == d["key"]), {})
            flags = (["REVISED after results existed"] if item.get("after_results") else []) + \
                    ["reviewed %s by %s" % (r["verdict"], r["by"]) for r in d.get("reviews", [])]
            L.append("  %s = %s  run %d%s" % (d["name"], json.dumps(d["value"])[:48], d["first_run"], "  [%s]" % "; ".join(flags) if flags else ""))
            if d.get("why"):
                L.append("    why: " + d["why"][:120])
    cks = _checks_on(st, set(n["anc"]) | {n["key"]})
    if cks:
        L.append("checks on the path")
        for c in [c for c in cks if not c["ok"]]:
            L.append("  %s %s (%s): %s" % ("FAIL" if c["blocking"] else "flag", c["name"], nodes[c["on"][0]]["name"], c.get("detail") or ""))
        good = [c["name"] for c in cks if c["ok"]]
        if good:
            L.append("  pass: " + ", ".join(good))
    if n.get("tag"):
        L.append("order: %s, because %s" % (n["tag"], n["tag_why"]))
    return L


def q_why(st, ref):
    """Why a claim or a result says what it says: its numbers, the call, the data path, the choices, the checks."""
    what, o = _resolve(st, ref)
    nodes = st["nodes"]
    if what == "claim":
        kind = o.get("kind", "finding")
        L = ["claim %s  [%s%s]  run %d" % (o["name"], o["tag"], "" if kind == "finding" else ", " + kind, o["run"]), "  " + o["text"]]
        cites = {}
        for p in o["parts"]:
            if "key" in p:
                cites.setdefault(p["key"], []).append(p["t"])
        L.append("numbers")
        for k, vals in cites.items():
            L.append("  %s  <- %s %s" % (", ".join(vals), nodes[k]["name"], _k8(k)))
        prim = nodes.get(o.get("primary"))
        return L + (_why_node(st, prim) if prim and prim["kind"] == "step" else [])
    return _why_node(st, o) if what == "node" else _miss(ref)


def _trace_column(st, col):
    nodes = st["nodes"]
    carriers = [n for n in _columns(st).get(col, []) if n["current"]]
    L = ["column %s  (matched by name: wf records tables, not column-level lineage)" % col]

    def stat(n):
        c = next(c for c in n["digest"]["columns"] if c["name"] == col)
        s = "%s rows, %d nulls" % (format(n["digest"]["rows"], ","), c["nulls"])
        return s + (", min %s mean %s max %s" % (_g(c["min"]), _g(c["mean"]), _g(c["max"])) if "mean" in c else ", %d distinct" % c.get("unique", 0))

    for i, n in enumerate(carriers):
        L.append("  %-7s %-22s run %-2d %s" % ("born" if i == 0 else "carried", n["name"] + (" (protected)" if n.get("protected") else ""), n["first_run"], stat(n)))
    ck = {n["key"] for n in carriers}
    gone, ends = [x for x in nodes.values() if x["current"] and x["kind"] == "step" and x["key"] not in ck and any(i["key"] in ck for i in x["inputs"])], {}
    for x in gone:  # where the name stops, say what comes out instead, so the next hop is one query away
        dg = x.get("digest") or {}
        if dg.get("type") == "table":
            had = {c["name"] for i in x["inputs"] for c in ((nodes[i["key"]].get("digest") or {}).get("columns") or []) if i["key"] in nodes}
            what = "table; new columns: " + (", ".join(c["name"] for c in dg["columns"] if c["name"] not in had) or "none")
        elif dg.get("type") == "record":
            fl = [k for k, v in dg["value"].items() if isinstance(v, float)][:3] or list(dg["value"])[:3]
            what = "record: " + ", ".join(fl) + (", ..." if len(dg["value"]) > 3 else "")
        else:
            what = dg.get("type", "?")
        ends.setdefault(((x.get("fn") or x["name"]), what), []).append(x["name"])
    for (_fn, what), names in ends.items():
        L.append("  ends at %s (%s)" % (", ".join(names), what))
    # a column is "named" where it appears as a quoted name or an attribute, not wherever the word occurs in prose or as a local variable
    c0 = re.escape(col)
    word = re.compile(r"""(["']%s["']|\.%s(?![A-Za-z0-9_(]))""" % (c0, c0))
    used = list(dict.fromkeys(x.get("fn") or x["name"] for x in nodes.values() if x["current"] and x["kind"] == "step" and word.search(x.get("src") or "")))
    if used:
        L.append("  named in the code of: " + ", ".join(used))
    cells = ["[%d] %s" % (c["i"], c["title"]) for c in st.get("cells", []) if word.search(c["src"])]
    if cells:
        L.append("  named in cells: " + ", ".join(cells))
    decs = [d["name"] for d in nodes.values() if d["kind"] == "decision" and d["current"] and word.search(json.dumps(d.get("value")))]
    if decs:
        L.append("  named in decisions: " + ", ".join(decs))
    if carriers:
        first = carriers[0]["key"]
        cl = [c for c in st["claims"] if c.get("live") and any(k == first or first in nodes[k]["anc"] for k in c["evidence"] if k in nodes)]
        if cl:
            L.append("  claims downstream of where it is born: " + ", ".join("%s (%s)" % (c["name"], c["tag"]) for c in cl))
    dead = [n for n in _columns(st).get(col, []) if not n["current"]]
    if dead:
        L.append("  also in dead ends: " + ", ".join("%s@%d" % (n["name"], _versions(st, n["name"]).index(n) + 1) for n in dead))
    return L if carriers or dead else _miss(col)


def q_trace(st, ref):
    """The story of one thing over time: every version, why each was replaced, what it feeds, which claims rest on it."""
    what, o = _resolve(st, ref)
    nodes = st["nodes"]
    if what == "column":
        return _trace_column(st, ref)
    if what == "claim":
        return ["claim %s cites: %s" % (o["name"], ", ".join(sorted({nodes[k]["name"] for k in o["evidence"] if k in nodes}))), "next: wf why %s" % o["name"]]
    if what != "node":
        return _miss(ref)
    vs = _versions(st, o["name"])
    cl = [c for c in st["claims"] if c.get("live") and any(k == o["key"] or o["key"] in nodes[k]["anc"] for k in c["evidence"] if k in nodes)]
    L = ["%s: %d version%s" % (o["name"], len(vs), "" if len(vs) == 1 else "s")]
    for i, v in enumerate(vs, 1):
        L.append("  @%d %s  run %-2d %-8s %s" % (i, _k8(v["key"]), v["first_run"], "current" if v["current"] else "dead end", _heads(v, 3)))
        for c in _checks_on(st, {v["key"]}):
            if not c["ok"]:
                L.append("       %s %s: %s" % ("failed" if c["blocking"] else "flagged", c["name"], c.get("detail") or ""))
        if i < len(vs):
            L.append("       replaced because: " + "; ".join(_causes(st, v, vs[i])))
            if v["kind"] == "step":
                L.append("       effect: " + "; ".join(_effect(v, vs[i], 3)))
    cons = [x["name"] for x in nodes.values() if x["current"] and any(i["key"] == o["key"] for i in x["inputs"])]
    evd = [x["name"] for x in nodes.values() if x["current"] and x["kind"] == "decision" and o["key"] in (x.get("evidence") or [])]
    if o["kind"] == "step":
        L.append("data path: " + " > ".join(nodes[k]["name"] for k in _path(st, o["key"])))
    if cons:
        L.append("feeds: " + ", ".join(cons))
    if evd:
        L.append("evidence for: " + ", ".join(evd))
    if cl:
        L.append("claims that rest on it: " + ", ".join("%s (%s)" % (c["name"], c["tag"]) for c in cl))
    if ref in _columns(st):  # the same word is also a column: answer both readings
        L += [""] + _trace_column(st, ref)
    return L


def q_diff(st, ra, rb):
    """Two versions side by side: what caused the difference and what it did to the output."""
    (wa, a), (wb, b) = _resolve(st, ra), _resolve(st, rb)
    if wa != "node" or wb != "node":
        return _miss(ra if wa != "node" else rb)
    L = ["%s %s (run %d)  vs  %s %s (run %d)" % (a["name"], _k8(a["key"]), a["first_run"], b["name"], _k8(b["key"]), b["first_run"])]
    L.append("cause: " + "; ".join(_causes(st, a, b)))
    L.append("effect: " + "; ".join(_effect(a, b, 8)))
    return L


def _eff_args(st, n):
    """Arguments that are not data: literals, and the values of decisions. Two calls with equal ones are the same analysis."""
    nodes = st["nodes"]
    out = dict(n.get("params") or {})
    for i in n["inputs"]:
        d = nodes.get(i["key"])
        if d and d["kind"] == "decision":
            out[i["arg"]] = d.get("value")
    return json.dumps(out, sort_keys=True)


def lessons(st):
    """What this ledger has to teach, as contrasts with a cause and an effect. Computed, not written by a model."""
    nodes, out = st["nodes"], []
    for c in st["claims"]:
        if c.get("live") and c.get("kind", "finding") != "finding":
            out.append({"type": c["kind"], "title": "%s: %s" % (c["name"], c["text"]), "lines": [], "ids": c["evidence"]})
    for c in st["checks"]:
        h = c["history"]
        for i in range(1, len(h)):
            if not h[i - 1]["ok"] and h[i]["ok"]:
                a, b = nodes.get(h[i - 1]["on"][0]), nodes.get(h[i]["on"][0])
                if a and b:
                    out.append({"type": "fix", "title": "%s failed in run %d and passed in run %d" % (c["name"], h[i - 1]["run"], h[i]["run"]),
                                "lines": ["cause: " + "; ".join(_causes(st, a, b)), "effect: " + "; ".join(_effect(a, b, 3)),
                                          "before: %s  after: %s" % (h[i - 1].get("detail") or "-", h[i].get("detail") or "-")],
                                "ids": [a["key"], b["key"]]})
    for d in st["decisions"]:
        for item in d["history"]:
            old, new = nodes.get(item.get("revises")), nodes.get(item["key"])
            if not (old and new):
                continue
            pairs = []
            for x in nodes.values():
                if x["kind"] == "step" and old["key"] in x["anc"]:
                    y = next((y for y in _versions(st, x["name"]) if new["key"] in y["anc"]), None)
                    if y:
                        pairs.append("%s: %s" % (x["name"], "; ".join(_effect(x, y, 2))))
            out.append({"type": "revision", "title": "decision %s changed in run %d%s: %s -> %s" % (
                d["name"], item["run"], " after %d results existed" % len(item["after_results"]) if item.get("after_results") else "",
                json.dumps(old["value"])[:40], json.dumps(new["value"])[:40]),
                "lines": (["why: " + item["why"]] if item.get("why") else []) + ["effect on " + p for p in pairs[:4]], "ids": [old["key"], new["key"]]})
    for g in st["counts"]["groups"]:
        cur = [nodes[k] for k in g["keys"] if nodes[k]["current"]]
        pick = next((d for d in nodes.values() if d["kind"] == "decision" and d["current"] and set(d.get("evidence") or []) & set(g["keys"])), None)
        out.append({"type": "selection", "title": "%s: %d tried, %d in the script now%s" % (
            g["group"], g["k"], g["current"], "; chosen %s by decision %s" % (json.dumps(pick["value"])[:30], pick["name"]) if pick else ""),
            "lines": ["%s: %s" % (n["name"], _heads(n, 3)) for n in cur], "ids": g["keys"]})
    steps = [n for n in nodes.values() if n["kind"] == "step" and n["current"] and (n.get("digest") or {}).get("type") == "record"]
    for a in steps:
        for b in steps:
            if a["tag"] == "exploratory" and b["tag"] == "confirmatory" and a.get("fn") == b.get("fn") and _eff_args(st, a) == _eff_args(st, b):
                da = [nodes[i["key"]]["name"] for i in a["inputs"] if nodes[i["key"]]["kind"] == "step"]
                dbb = [nodes[i["key"]]["name"] for i in b["inputs"] if nodes[i["key"]]["kind"] == "step"]
                out.append({"type": "replication", "title": "%s on %s (exploratory) vs %s on %s (confirmatory): same analysis, different data" % (
                    a["name"], ", ".join(da), b["name"], ", ".join(dbb)), "lines": ["; ".join(_effect(a, b, 6))], "ids": [a["key"], b["key"]]})
    for c in st["checks"]:
        if c.get("live") and not c["ok"]:
            out.append({"type": "open " + ("failure" if c["blocking"] else "flag"), "title": "%s on %s: %s" % (
                c["name"], nodes[c["on"][0]]["name"] if c["on"][0] in nodes else "?", c.get("detail") or ""), "lines": [], "ids": c["on"]})
    for b in st["counts"]["budgets"]:
        if b["peeks"] or b["used"] > b["budget"]:
            out.append({"type": "budget", "title": "protected %s used %d times against a budget of %d (%d peeks)" % (b["name"], b["used"], b["budget"], b["peeks"]),
                        "lines": [], "ids": [b["key"]]})
    return out


def q_lessons(st):
    ls = lessons(st)
    L = ["lessons from %s (%d runs)" % (st["meta"]["script"], len(st["runs"]))]
    for x in ls:
        L.append("%-11s %s" % (x["type"], x["title"]))
        L += ["            " + l for l in x["lines"]]
    return L if ls else L + ["  nothing yet: no fix, revision, selection, replication or open flag in this ledger"]


def q_find(st, kind=None, name=None, status=None, tag=None, group=None, run=None, col=None, text=None, up=None, down=None, limit=40):
    """Filter on any mix of dimensions. One line per hit."""
    import fnmatch
    nodes, rows = st["nodes"], []
    anc_of = desc_of = None
    if up:
        w, o = _resolve(st, up)
        anc_of = set(o["anc"]) if w == "node" else set()
    if down:
        w, o = _resolve(st, down)
        desc_of = {k for k, n in nodes.items() if w == "node" and o["key"] in n["anc"]}
    cols = _columns(st).get(col, []) if col else None
    rx = re.compile(re.escape(text), re.I) if text else None
    kinds = {"step": "result", "decision": "decision", "count": "count"}
    for k in st["order"]:
        n = nodes[k]
        stt = "error" if n.get("status") == "error" else "current" if n["current"] else "dead"
        hay = " ".join(str(x) for x in (n["name"], n.get("fn"), n.get("src"), n.get("why"), json.dumps(n.get("value")) if n["kind"] != "step" else "", json.dumps(n.get("params") or {})))
        if ((kind and kinds[n["kind"]] != kind) or (name and not fnmatch.fnmatch(n["name"], name if any(c in name for c in "*?") else "*" + name + "*"))
                or (status and stt != status) or (tag and n.get("tag") != tag) or (group and n.get("group") != group) or (run and n["first_run"] != int(run))
                or (cols is not None and n not in cols) or (rx and not rx.search(hay)) or (anc_of is not None and k not in anc_of) or (desc_of is not None and k not in desc_of)):
            continue
        rows.append("%-8s %-20s %s  run %-2d %-7s %s%s" % (kinds[n["kind"]], n["name"], _k8(k), n["first_run"], stt, _heads(n, 2), "  [confirmatory]" if n.get("tag") == "confirmatory" else ""))
    if not (group or col or up or down or run or tag):
        for c in st["checks"]:
            stt = "pass" if c["ok"] else "fail" if c["blocking"] else "flag"
            hay = " ".join(str(x) for x in (c["name"], c.get("src"), c.get("detail"), c.get("note")))
            if c.get("live") and (kind in (None, "check")) and (not name or name in c["name"]) and (not status or status == stt) and (not rx or rx.search(hay)) and (kind == "check" or status in ("pass", "fail", "flag") or rx):
                rows.append("%-8s %-20s %-8s run %-2d %-7s %s" % ("check", c["name"], c["kind"], c["run"], stt, c.get("detail") or ""))
        for c in st["claims"]:
            hay = " ".join((c["name"], c["text"], c.get("kind", "")))
            if c.get("live") and (kind in (None, "claim")) and (not name or name in c["name"]) and (not status) and (not rx or rx.search(hay)) and (kind == "claim" or rx):
                rows.append("%-8s %-20s %-8s run %-2d %-7s %s" % ("claim", c["name"], c.get("kind", "finding"), c["run"], c["tag"][:7], c["text"][:90]))
    more = len(rows) - int(limit)
    return rows[:int(limit)] + (["... %d more; narrow the filter or raise --limit" % more] if more > 0 else []) or ["no match"]


def q_show(st, ref, code=False):
    """One thing in full, still bounded."""
    what, n = _resolve(st, ref)
    if what != "node":
        return q_why(st, ref)
    nodes = st["nodes"]
    L = ["%s %s %s  [%s]  run %d  cell %s" % ("result" if n["kind"] == "step" else n["kind"], n["name"], n["key"], "current" if n["current"] else "dead end", n["first_run"], n.get("cell"))]
    if n["kind"] != "step":
        return L + _why_node(st, n)[1:]
    L.append("call: " + _call(st, n))
    dg = n.get("digest") or {}
    if dg.get("type") == "table":
        L.append("out: table %s rows x %d columns, %d nulls" % (format(dg["rows"], ","), dg["cols"], dg["nulls"]))
        for c in dg["columns"][:14]:
            L.append("  %-16s %-9s nulls %-4d %s" % (c["name"], c["dtype"], c["nulls"], ("min %s mean %s max %s" % (_g(c["min"]), _g(c["mean"]), _g(c["max"]))) if "mean" in c else "%d distinct" % c.get("unique", 0)))
    elif dg.get("type") == "record":
        L.append("out: " + ", ".join("%s=%s" % (k, _g(v) if not isinstance(v, str) else v) for k, v in dg["value"].items()))
    for c in _checks_on(st, {n["key"]}):
        L.append("check %s: %s %s" % (c["name"], "pass" if c["ok"] else "FAIL" if c["blocking"] else "flag", c.get("detail") or ""))
    if n.get("tag"):
        L.append("order: %s, because %s" % (n["tag"], n["tag_why"]))
    if code:
        L += ["code:"] + ["  " + l for l in (n.get("src") or "").splitlines()]
    return L


def kg(st):
    """The whole graph as plain nodes and typed edges, for other tools. Derived on demand; never stored."""
    nodes, N, E = st["nodes"], [], []
    for k in st["order"]:
        n = nodes[k]
        N.append({"id": k, "kind": "result" if n["kind"] == "step" else n["kind"], "name": n["name"], "current": n["current"], "run": n["first_run"],
                  "tag": n.get("tag"), "summary": _heads(n, 3)})
        for i in n["inputs"]:
            if i["key"] in nodes:
                E.append({"type": "decides" if nodes[i["key"]]["kind"] == "decision" else "input", "from": i["key"], "to": k, "arg": i["arg"]})
        for e in n.get("evidence") or []:
            E.append({"type": "evidence", "from": e, "to": k})
        if n.get("revises"):
            E.append({"type": "revises", "from": k, "to": n["revises"]})
        for x in n.get("keys") or []:
            E.append({"type": "counts", "from": k, "to": x})
        for r in n.get("reviews") or []:
            E.append({"type": "reviews", "from": "review:%d" % r["seq"], "to": k, "verdict": r["verdict"], "by": r["by"]})
    for name in {n["name"] for n in nodes.values() if n["kind"] == "step"}:
        v = _versions(st, name)
        for a, b in zip(v, v[1:]):
            E.append({"type": "supersedes", "from": b["key"], "to": a["key"]})
    for c in st["claims"]:
        if c.get("live"):
            N.append({"id": "claim:" + c["name"], "kind": "claim", "name": c["name"], "current": True, "run": c["run"], "tag": c["tag"], "summary": c["text"][:120]})
            for p in c["parts"]:
                if "key" in p:
                    E.append({"type": "cites", "from": "claim:" + c["name"], "to": p["key"], "field": p["path"], "value": p["t"]})
    for c in st["checks"]:
        if c.get("live"):
            N.append({"id": "check:" + c["name"], "kind": "check", "name": c["name"], "current": True, "run": c["run"], "tag": c["kind"],
                      "summary": ("pass" if c["ok"] else "fail" if c["blocking"] else "flag") + (": " + c["detail"] if c.get("detail") else "")})
            for k in c["on"]:
                E.append({"type": "checks", "from": "check:" + c["name"], "to": k})
    for x in lessons(st):
        if x["type"] == "replication":
            E.append({"type": "replicates", "from": x["ids"][1], "to": x["ids"][0]})
    return {"edge_types": list(EDGE_TYPES), "nodes": N, "edges": E}


def ask_samples(st):
    """Ready answers for the monitor's Ask view: exactly the text an agent would read."""
    out = [("wf lessons", q_lessons(st))]
    for c in [c for c in st["claims"] if c.get("live")][:5]:
        out.append(("wf why " + c["name"], q_why(st, c["name"])))
    multi = [n for n in dict.fromkeys(st["nodes"][k]["name"] for k in st["order"]) if len(_versions(st, n)) > 1]
    for n in multi[:4]:
        out.append(("wf trace " + n, q_trace(st, n)))
    cols = sorted(_columns(st).items(), key=lambda kv: -len([n for n in kv[1] if n["current"]]))
    for c, _ in cols[:5]:
        out.append(("wf trace " + c, q_trace(st, c)))
    out += [("wf find --status dead", q_find(st, status="dead")), ("wf find --status flag", q_find(st, status="flag")),
            ("wf find --tag confirmatory", q_find(st, tag="confirmatory"))]
    if multi:
        out.append(("wf diff %s@1 %s@2" % (multi[0], multi[0]), q_diff(st, multi[0] + "@1", multi[0] + "@2")))
    return [{"q": q, "out": "\n".join(l)} for q, l in out if st["runs"]]


# ---------------------------------------------------------------- command line

def _parse_sets(items):
    out = {}
    for it in items or []:
        k, _, v = it.partition("=")
        try:
            out[k] = json.loads(v)
        except Exception:
            out[k] = v
    return out


def main(argv=None):
    sys.modules.setdefault("wf", sys.modules[__name__])
    ap = argparse.ArgumentParser(prog="wf", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("exec", help="run a script; only new work is computed")
    p.add_argument("script")
    p.add_argument("--set", action="append", metavar="NAME=JSON", help="override a decision for this run")
    p.add_argument("--cold", action="store_true", help="ignore the cache and compare every result with the record")
    p.add_argument("--strict", action="store_true", help="exit 2 when a blocking check fails")
    p.add_argument("--live", action="store_true", help="rebuild the monitor after every cell")
    p = sub.add_parser("plan", help="show what the script declares, without running it")
    p.add_argument("script")
    p = sub.add_parser("view", help="rebuild the HTML monitor from the ledger")
    p.add_argument("script")
    p = sub.add_parser("status", help="one-screen summary of the ledger")
    p.add_argument("script")
    p = sub.add_parser("submit", help="exit non-zero unless the last run is clean and no blocking check fails")
    p.add_argument("script")
    p = sub.add_parser("export", help="write a standalone notebook for one result or claim")
    p.add_argument("script")
    p.add_argument("--target", required=True)
    p.add_argument("-o", "--out", required=True)
    p.add_argument("--set", action="append", metavar="NAME=JSON")
    p = sub.add_parser("review", help="record a review of the current version of a result or decision")
    p.add_argument("script")
    p.add_argument("target")
    p.add_argument("--ok", action="store_true")
    p.add_argument("--reject", action="store_true")
    p.add_argument("--by", default="reviewer")
    p.add_argument("--note", default="")
    for cmd, hlp in [("why", "why a claim or result says what it says"), ("trace", "the story of a result, a decision or a column over time"),
                     ("show", "one result in full")]:
        p = sub.add_parser(cmd, help=hlp)
        p.add_argument("script")
        p.add_argument("ref")
        if cmd == "show":
            p.add_argument("--code", action="store_true")
    p = sub.add_parser("diff", help="two versions: what caused the difference and what it did")
    p.add_argument("script")
    p.add_argument("a")
    p.add_argument("b")
    p = sub.add_parser("lessons", help="fixes, revisions, selections, replications and open flags, with cause and effect")
    p.add_argument("script")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("find", help="filter results, decisions, checks and claims on any mix of dimensions")
    p.add_argument("script")
    for flag in ("kind", "name", "status", "tag", "group", "run", "col", "text", "up", "down"):
        p.add_argument("--" + flag)
    p.add_argument("--limit", default=40)
    p = sub.add_parser("graph", help="the whole graph as JSON nodes and typed edges")
    p.add_argument("script")
    a = ap.parse_args(argv)
    script = os.path.abspath(a.script)

    if a.cmd == "exec":
        return exec_script(script, _parse_sets(a.set), cold=a.cold, strict=a.strict, live=a.live)
    if a.cmd == "plan":
        pl = static_plan(split_cells(open(script).read()))
        for n in pl["nodes"]:
            exits = [c for c in pl["checks"] if c["on"] and c["on"][0] == n["id"]]
            print("%-9s %-22s <- %s" % (n["kind"], n["label"] + (" (dynamic)" if n["dynamic"] else ""),
                                       ", ".join(n["inputs"]) or "-"))
            if n.get("doc"):
                print("          %s" % n["doc"])
            for c in exits:
                print("          exit: %s%s  %s" % (c["name"], " [blocking]" if c["blocking"] else "", c["src"]))
        for c in pl["claims"]:
            print("claim     %-22s <- %s" % (c["name"], ", ".join(c["refs"])))
        print("monitor: " + os.path.relpath(view(script), os.getcwd()))
        return 0
    if a.cmd == "view":
        print(os.path.relpath(view(script), os.getcwd()))
        return 0
    st = build_island(script)
    if a.cmd in ("why", "trace", "show", "diff", "lessons", "find", "graph"):
        if a.cmd == "why":
            out = q_why(st, a.ref)
        elif a.cmd == "trace":
            out = q_trace(st, a.ref)
        elif a.cmd == "show":
            out = q_show(st, a.ref, a.code)
        elif a.cmd == "diff":
            out = q_diff(st, a.a, a.b)
        elif a.cmd == "lessons":
            out = [json.dumps(x) for x in lessons(st)] if a.json else q_lessons(st)
        elif a.cmd == "find":
            out = q_find(st, a.kind, a.name, a.status, a.tag, a.group, a.run, a.col, a.text, a.up, a.down, a.limit)
        else:
            out = [json.dumps(kg(st), separators=(",", ":"))]
        print("\n".join(out))
        return 0
    if a.cmd == "status":
        s = st["summary"]
        print("%s: %d runs, last %s" % (st["meta"]["script"], len(st["runs"]), st["meta"]["status"]))
        print("results %d (+%d dead ends) | checks %d pass, %d blocking, %d flagged | decisions %d (%d revised) | claims %d confirmatory, %d exploratory"
              % (s["results"], s["dead_ends"], s["checks_pass"], s["checks_block"], s["checks_flag"], s["decisions"],
                 s["revised"], s["claims_conf"], s["claims_expl"]))
        return 0
    if a.cmd == "submit":
        bad = [c["name"] for c in st["checks"] if c.get("live") and c["blocking"] and not c["ok"]]
        if st["meta"]["status"] != "ok" or bad:
            print("not submittable: " + ("last run %s; " % st["meta"]["status"] if st["meta"]["status"] != "ok" else "") +
                  ("blocking checks failing: " + ", ".join(bad) if bad else ""))
            return 2
        print("submittable: last run ok, no blocking check failing")
        return 0
    if a.cmd == "export":
        nb = build_notebook(st, a.target, _parse_sets(a.set))
        with open(a.out, "w") as f:
            json.dump(nb, f, indent=1, ensure_ascii=False)
        print("%s: %d cells" % (a.out, len(nb["cells"])))
        return 0
    if a.cmd == "review":
        hit = [n for n in st["nodes"].values() if n["current"] and (n["name"] == a.target or n["key"] == a.target)]
        if not hit:
            print("no current result or decision named '%s'" % a.target)
            return 1
        _log("review", key=hit[-1]["key"], name=hit[-1]["name"], verdict="reject" if a.reject else "ok", by=a.by, note=a.note or None)
        view(script)
        print("review recorded for %s %s" % (hit[-1]["name"], hit[-1]["key"]))
        return 0


if __name__ == "__main__":
    sys.exit(main())
````
<!-- wf:end -->

### `poc/monitor.template.html`

<!-- wf:file poc/monitor.template.html -->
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
body{background:var(--paper);color:var(--ink);font:15px/1.5 var(--sans);-webkit-text-size-adjust:100%}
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
.chip{display:inline-block;font:600 11px/1 var(--sans);padding:4px 7px;border-radius:4px;border:1px solid var(--line);color:var(--muted);background:var(--card);white-space:nowrap}
.chip.ok{color:var(--ok);background:var(--ok-soft);border-color:transparent} .chip.bad{color:var(--bad);background:var(--bad-soft);border-color:transparent}
.chip.warn{color:var(--warn);background:var(--warn-soft);border-color:transparent} .chip.acc{color:var(--accent);background:var(--accent-soft);border-color:transparent}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(138px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);margin:0}
.stats div{background:var(--card);padding:9px 12px;min-width:0}
.stats dt{font-size:12px;color:var(--muted)} .stats dd{margin:0;font:600 18px/1.3 var(--mono);font-variant-numeric:tabular-nums}
.stats small{display:block;font:12px/1.35 var(--sans);color:var(--muted);font-weight:400}
</style>
<header class="top wrap">
  <p class="eyebrow" id="m-eyebrow"></p>
  <h1><span id="m-title"></span> <span class="pill" id="m-status"></span></h1>
  <p class="note" id="m-note" hidden><span class="chip">Sample data</span> <span id="m-note-text"></span></p>
  <dl class="stats" id="stats"></dl>
</header>

<style>
.replay{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;margin-top:14px}
.replay input{flex:1 1 180px;min-width:0;accent-color:var(--accent)}
.replay p{flex:1 1 100%;margin:0;font:12px/1.45 var(--mono);color:var(--muted);min-height:2.9em}
button,.btn{font:600 13px/1.2 var(--sans);padding:7px 12px;border:1px solid var(--muted);background:var(--card);color:var(--ink);border-radius:6px;cursor:pointer;text-decoration:none;display:inline-block}
button:hover,.btn:hover{border-color:var(--ink)} button.pri,.btn.pri{background:var(--accent);border-color:var(--accent);color:var(--card)}
button[aria-pressed="true"]{background:var(--accent-soft);border-color:var(--accent);color:var(--accent)}
</style>
<section class="replay wrap" aria-label="Ledger replay">
  <button type="button" id="play">Replay</button>
  <input type="range" id="seq" min="0" max="0" step="1" value="0" aria-label="Position in the ledger">
  <button type="button" id="latest">Latest</button>
  <p id="cap" aria-live="polite"></p>
</section>

<style>
.views{display:flex;gap:2px;overflow-x:auto;border-bottom:1px solid var(--line);margin-top:6px}
.views a{flex:none;padding:9px 12px;font:600 14px/1 var(--sans);color:var(--muted);text-decoration:none;border-bottom:2px solid transparent}
.views a[aria-current="page"]{color:var(--ink);border-bottom-color:var(--accent)}
.views a span{font:12px var(--mono);color:var(--muted);margin-left:3px}
main{padding:14px 16px 56px}
h2{font:600 16px/1.3 var(--sans);margin:0 0 4px} h3{font:600 12px/1.3 var(--sans);color:var(--muted);margin:16px 0 5px}
.lead{margin:0 0 12px;color:var(--muted);font-size:13.5px;max-width:74ch}
.mono{font-family:var(--mono)} .k{font-size:12.5px;color:var(--muted);margin:4px 0}
pre.code{font:12px/1.5 var(--mono);background:var(--paper);border:1px solid var(--line);border-radius:4px;padding:9px 10px;overflow-x:auto;margin:6px 0;white-space:pre;tab-size:4}
.scroll{overflow-x:auto;max-width:100%}
table.t{border-collapse:collapse;font:12px/1.4 var(--mono)} .t th,.t td{padding:3px 9px 3px 0;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
.t th{font-weight:600;color:var(--muted)} .t td.r,.t th.r{text-align:right;font-variant-numeric:tabular-nums}
dl.kv{display:grid;grid-template-columns:max-content 1fr;gap:2px 14px;margin:4px 0;font:12.5px/1.5 var(--mono)} dl.kv dt{color:var(--muted)} dl.kv dd{margin:0;overflow-wrap:anywhere}
ul.plain{list-style:none;margin:4px 0;padding:0} ul.plain li{padding:6px 0;border-bottom:1px solid var(--line);font-size:13.5px;overflow-wrap:anywhere} ul.plain li:last-child{border-bottom:0} ul.plain.card{padding:4px 14px}
.row{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:baseline}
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
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:var(--muted);margin:8px 0 0} .legend svg{vertical-align:-3px;margin-right:4px}
.split{display:grid;grid-template-columns:minmax(0,1fr);gap:14px;align-items:start}
@media (min-width:1000px){.split{grid-template-columns:minmax(0,1fr) 420px} #detail{position:sticky;top:10px;max-height:calc(100vh - 20px);overflow-y:auto}}
#g{border:1px solid var(--line);background:var(--card);overflow-x:auto;overflow-y:hidden;border-radius:4px}
#g svg{display:block;margin:0 auto}
.n{cursor:pointer} .n:focus{outline:none}
.n .box{fill:var(--card);stroke:var(--muted);stroke-width:1} .n .ring{fill:none;stroke:var(--accent);stroke-width:1.4}
.n .seal{fill:var(--warn)} .n text{pointer-events:none}
.n text.nm{font:600 12px var(--mono);fill:var(--ink)} .n text.sb{font:11px var(--sans);fill:var(--muted)}
.n.k-claim .box{fill:var(--accent-soft)} .n.k-count .box{stroke-dasharray:1.5 2.5}
.n.planned .box{stroke-dasharray:5 3} .n.planned text.nm{fill:var(--muted)}
.n.dead,.n.stale{opacity:.48} .n.dead .box{stroke-dasharray:5 3}
.n.err .box{stroke:var(--bad);stroke-width:1.6}
.n.sel .box,.n:focus-visible .box{stroke:var(--accent);stroke-width:2.4} .n.active .box{stroke:var(--accent);stroke-width:2.4;fill:var(--accent-soft)}
.n.dim{opacity:.2}
.b{stroke:var(--card);stroke-width:1.5} .b.ok{fill:var(--ok)} .b.bad{fill:var(--bad)} .b.warn{fill:var(--warn)}
.e{fill:none;stroke:var(--muted);stroke-width:1.1;opacity:.7} .e.dec{stroke-dasharray:5 3} .e.ev,.e.cnt{stroke-dasharray:1.5 3.5}
.e.pl{opacity:.3} .e.hl{stroke:var(--accent);stroke-width:1.9;opacity:1} .e.dim{opacity:.1}
.ah{fill:var(--muted)} .ah2{fill:var(--accent)}
#detail{border:1px solid var(--line);background:var(--card);border-radius:4px;padding:14px 14px 16px;min-width:0}
#detail h2{font-family:var(--mono);overflow-wrap:anywhere} .chips{display:flex;flex-wrap:wrap;gap:5px;margin:6px 0 2px}
.acts{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px} details summary{cursor:pointer;font:600 12px var(--sans);color:var(--muted);margin-top:14px}
</style>
<section id="v-graph">
  <div class="tools">
    <label><input type="checkbox" id="dead"> Show dead ends <span class="mono" id="dead-n"></span></label>
    <span class="z"><button type="button" id="zout" aria-label="Zoom out">-</button> <button type="button" id="zin" aria-label="Zoom in">+</button> <button type="button" id="zfit">Fit width</button></span>
    <button type="button" id="lin" aria-pressed="false">Trace lineage of selection</button>
  </div>
  <div class="split">
    <div>
      <div id="g" tabindex="0" aria-label="Workflow graph, scrolls sideways"></div>
      <p class="legend" id="legend"></p>
    </div>
    <aside id="detail" aria-live="polite"></aside>
  </div>
</section>

<style>
.cell{border:1px solid var(--line);background:var(--card);border-radius:4px;margin-bottom:10px;min-width:0}
.cell header{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:baseline;padding:8px 12px;border-bottom:1px solid var(--line)}
.cell header b{font:600 13px var(--mono)} .cell pre.code{border:0;border-radius:0;margin:0;background:none;max-height:340px;overflow:auto}
.cell pre.out{border-top:1px dashed var(--line);background:var(--paper);color:var(--muted)}
</style>
<section id="v-script" hidden>
  <p class="lead">The script is the deliverable. Every run executes it from the top and reuses cached results, so a cell marked reused cost nothing. Look cells are scratch: free to write, logged, and not citable in a claim.</p>
  <div id="script"></div>
</section>

<style>
.card{border:1px solid var(--line);background:var(--card);border-radius:4px;padding:13px 14px;margin-bottom:10px;min-width:0}
.card.conf{border-left:4px solid var(--accent)} .card.expl{border-left:4px dashed var(--muted)}
.claim{font-size:15.5px;line-height:1.55;margin:8px 0 6px;max-width:70ch}
a.num{font:600 14px var(--mono);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px;white-space:nowrap}
textarea,select,input[type=text]{font:13px/1.45 var(--mono);color:var(--ink);background:var(--card);border:1px solid var(--muted);border-radius:4px;padding:6px 8px;max-width:100%}
textarea{width:100%;resize:vertical} select,input[type=text]{width:100%;min-width:0} .err{color:var(--bad);font-size:12.5px;margin:4px 0 0} .form{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;max-width:640px} .form label{display:grid;grid-template-columns:minmax(0,1fr);gap:3px;font-size:12.5px;color:var(--muted)}
</style>
<section id="v-claims" hidden>
  <p class="lead">A claim is a sentence whose numbers are filled in from recorded results. Tap a number to open the result it came from. A claim is confirmatory only when every choice behind it was fixed before its protected data was first used.</p>
  <div id="claims"></div>
</section>

<section id="v-decisions" hidden>
  <p class="lead">Decisions are judgment stored as data. Change a value here and export: downstream results recompute from the same code, with no agent, as long as the code already takes that choice as an input.</p>
  <div id="decisions"></div>
  <div class="card" id="ovbox" hidden>
    <h2>Overrides in effect</h2>
    <p class="k">Rerun the script with these values, or export a notebook from the Export view. Nothing on this page writes to disk.</p>
    <pre class="code" id="ovcmd"></pre>
    <button type="button" id="ovcopy">Copy command</button>
  </div>
</section>

<section id="v-checks" hidden>
  <p class="lead">Checks report while you explore and block only at submit. Four families come from the ledger itself: contract (a predicate on a result), order, lineage and count. Review is a fifth: an approval bound to one exact version.</p>
  <div id="checks"></div>
  <div class="card">
    <h2>Draft a check</h2>
    <p class="k">Pick a result and a condition. The page writes the line; you paste it into the cell that produces the result.</p>
    <form class="form" id="mk">
      <label>Result <select id="mk-on"></select></label>
      <label>Condition <select id="mk-tpl"></select></label>
      <label id="mk-val-l">Value <input type="text" id="mk-val" autocomplete="off"></label>
      <label id="mk-other-l">Other result <select id="mk-other"></select></label>
      <label>Name <input type="text" id="mk-name" autocomplete="off"></label>
      <label style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="mk-block" style="flex:none"> <span>Blocking: wf submit refuses while it fails</span></label>
    </form>
    <pre class="code" id="mk-out"></pre>
    <button type="button" id="mk-copy">Copy line</button>
  </div>
</section>

<style>
#ledger{border:1px solid var(--line);background:var(--card);border-radius:4px}
.ev{display:grid;grid-template-columns:44px 46px minmax(0,1fr);gap:8px;padding:5px 10px;border-bottom:1px solid var(--line);font:12px/1.45 var(--mono);cursor:pointer;color:var(--ink);text-decoration:none}
.ev:last-child{border-bottom:0} .ev span:first-child,.ev span:nth-child(2){color:var(--muted)} .ev.at{background:var(--accent-soft)} .ev.fail span:last-child{color:var(--bad)} .ev.runstart{background:var(--paper);font-weight:600}
.ev span:last-child{overflow-wrap:anywhere}
</style>
<section id="v-ledger" hidden>
  <p class="lead">The ledger is append-only and is the only thing this page reads. Tap an event to move the graph to that moment.</p>
  <div class="tools"><label><input type="checkbox" id="hidereuse" checked> Hide cache reuse and unchanged repeats</label></div>
  <div id="ledger"></div>
</section>

<section id="v-ask" hidden>
  <p class="lead">The ledger read as a small knowledge graph. These are the answers an agent gets from the command line, word for word. Nothing here was written by a model: each answer is derived from the recorded nodes and edges, fits one screen, and every name in it can go straight into the next question.</p>
  <div class="form"><label>Question <select id="ask-q"></select></label></div>
  <pre class="code" id="ask-out" style="margin-top:10px;white-space:pre-wrap;overflow-wrap:anywhere"></pre>
  <p class="k" id="ask-n"></p>
</section>

<section id="v-export" hidden>
  <p class="lead">Pick a claim or a result. The notebook holds only the script cells it depends on, plus a small shim that turns the four verbs into plain calls and compares every recomputed result with the recorded hash. It runs without an agent and without wf installed.</p>
  <div class="form">
    <label>Target <select id="ex-target"></select></label>
  </div>
  <div class="card" style="margin-top:10px">
    <div id="ex-info"></div>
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
var D = JSON.parse(document.getElementById('wf-data').textContent);
if (!D.nodes) D = {meta:{title:'No ledger yet',script:'',status:'planned',generated:''},nodes:{},order:[],claims:[],checks:[],decisions:[],events:[],runs:[],cells:[],
  plan:{nodes:[],checks:[],claims:[]},counts:{groups:[],budgets:[]},summary:{},reviews:[],frozen:{},export:{shim:''}};
const N = D.nodes, EV = D.events, maxSeq = EV.length ? EV[EV.length - 1].seq : 0;
const evBySeq = new Map(EV.map(e => [e.seq, e]));
const $ = (s, r) => (r || document).querySelector(s);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const st = {cur: maxSeq, sel: null, lineage: false, dead: window.matchMedia('(min-width: 760px)').matches, zoom: 1, ov: {}, timer: null, target: null};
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
  return typeof v === 'string' ? v : JSON.stringify(v);
}
const trunc = (s, n) => (s = String(s), s.length > n ? s.slice(0, n - 1) + '…' : s);
const chip = (t, c) => `<span class="chip ${c || ''}">${esc(t)}</span>`;
function shortVal(v) {
  if (v && typeof v === 'object' && !Array.isArray(v)) {
    const en = Object.entries(v).sort((a, b) => (typeof b[1] === 'number') - (typeof a[1] === 'number'));
    return en.map(([k, x]) => k + '=' + (typeof x === 'string' ? x : JSON.stringify(x))).join(', ');
  }
  return JSON.stringify(v);
}
function runAt(seq) { let r = {run: 0, start: 0}; for (const x of D.runs) { if (x.start <= seq) r = x; else break; } return r; }

/* ---------- graph model: recorded nodes, claims, and anything the script declares but has not run ---------- */
const base = v => v ? String(v).replace(/\[.*$/, '') : null;
const planFor = v => { const b = base(v); return b ? (D.plan.nodes.find(p => base(p.id) === b) || null) : null; };
const G = [], E = [];
D.order.forEach(k => { const n = N[k]; G.push({id: k, kind: n.kind, name: n.name, n, ord: n.first_seq, live: n.current}); });
D.claims.forEach(c => G.push({id: 'claim:' + c.name, kind: 'claim', name: c.name, c, ord: c.first_seq || c.seq, live: c.live}));
const liveBases = new Set(Object.values(N).filter(n => n.current && n.var).map(n => base(n.var)));
D.plan.nodes.forEach((p, i) => { if (!liveBases.has(base(p.id))) G.push({id: 'plan:' + p.id, kind: p.kind, name: p.label, p, planned: true, ord: 1e9 + i, live: true}); });
D.plan.claims.forEach((pc, i) => { if (!D.claims.some(c => c.name === pc.name && c.live)) G.push({id: 'pclaim:' + pc.name, kind: 'claim', name: pc.name, pc, planned: true, ord: 2e9 + i, live: true}); });
const gById = new Map(G.map(g => [g.id, g]));
const resolvePlan = id => gById.has('plan:' + id) ? ['plan:' + id] : Object.values(N).filter(n => n.current && base(n.var) === base(id)).map(n => n.key);
(function edges() {
  const seen = new Set();
  const add = (from, to, type) => { const k = from + '>' + to; if (gById.has(from) && !seen.has(k)) { seen.add(k); E.push({from, to, type}); } };
  const kindEdge = f => gById.get(f) && gById.get(f).kind === 'decision' ? 'dec' : 'data';
  G.forEach(g => {
    if (g.n) {
      g.n.inputs.forEach(i => add(i.key, g.id, kindEdge(i.key)));
      (g.n.kind === 'count' ? g.n.keys || [] : []).forEach(k => add(k, g.id, 'cnt'));
      (g.n.kind === 'decision' ? g.n.evidence || [] : []).forEach(k => add(k, g.id, 'ev'));   /* what the choice was based on */
    }
    else if (g.c) g.c.evidence.forEach(k => add(k, g.id, 'ev'));
    else if (g.p) g.p.inputs.forEach(id => resolvePlan(id).forEach(f => add(f, g.id, kindEdge(f))));
    else if (g.pc) g.pc.refs.forEach(id => resolvePlan(id).forEach(f => add(f, g.id, 'ev')));
  });
})();
function lineageSet(id) {
  const g = gById.get(id), s = new Set([id]);
  if (!g) return s;
  if (g.n) g.n.anc.forEach(k => s.add(k));
  if (g.c) g.c.evidence.forEach(k => { s.add(k); if (N[k]) N[k].anc.forEach(a => s.add(a)); });
  return s;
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
function getLayout() {
  /* layers by longest path; a layer wider than the box wraps onto sub-rows, dead ends last, so the graph never needs sideways scrolling at 100% */
  const bw = boxWidth();
  const w0 = bw < 2 * 152 + GX + 2 * PAD ? Math.max(118, Math.floor((bw - 2 * PAD - GX) / 2)) : 152;
  const per = Math.max(2, Math.min(8, Math.floor((bw - 2 * PAD + GX) / (w0 + GX))));
  const key = (st.dead ? 'all' : 'live') + ':' + per + ':' + w0;
  W = w0;
  if (layouts[key]) return layouts[key];
  const vis = G.filter(g => st.dead || g.live), ids = new Set(vis.map(g => g.id));
  const edges = E.filter(e => ids.has(e.from) && ids.has(e.to));
  const ins = new Map(vis.map(g => [g.id, []])), outs = new Map(vis.map(g => [g.id, []]));
  edges.forEach(e => { ins.get(e.to).push(e.from); outs.get(e.from).push(e.to); });
  const L = new Map();
  const depth = id => { if (L.has(id)) return L.get(id); L.set(id, 0); const p = ins.get(id); const d = p.length ? 1 + Math.max.apply(null, p.map(depth)) : 0; L.set(id, d); return d; };
  vis.forEach(g => depth(g.id));
  vis.forEach(g => { if (!ins.get(g.id).length && outs.get(g.id).length) L.set(g.id, Math.max(0, Math.min.apply(null, outs.get(g.id).map(c => L.get(c))) - 1)); });
  let rows = [];
  vis.forEach(g => { const l = L.get(g.id); (rows[l] = rows[l] || []).push(g); });
  for (let i = 0; i < rows.length; i++) rows[i] = (rows[i] || []).sort((a, b) => a.ord - b.ord);
  rows = rows.filter(r => r.length);
  const pos = new Map();
  const place = () => rows.forEach(r => r.forEach((g, i) => pos.set(g.id, i - (r.length - 1) / 2)));
  place();
  const bary = (g, nb) => { const xs = nb.get(g.id).map(id => pos.get(id)); return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : pos.get(g.id); };
  for (let it = 0; it < 4; it++) {
    for (let l = 1; l < rows.length; l++) { rows[l] = rows[l].map(g => [bary(g, ins), g]).sort((a, b) => a[0] - b[0]).map(x => x[1]); place(); }
    for (let l = rows.length - 2; l >= 0; l--) { rows[l] = rows[l].map(g => [bary(g, outs), g]).sort((a, b) => a[0] - b[0]).map(x => x[1]); place(); }
  }
  const vrows = [];
  rows.forEach(r => {
    const o = r.filter(g => g.live).concat(r.filter(g => !g.live)), parts = Math.ceil(o.length / per), size = Math.ceil(o.length / parts);
    for (let i = 0; i < parts; i++) vrows.push({nodes: o.slice(i * size, (i + 1) * size), first: i === 0});
  });
  const maxN = Math.max.apply(null, vrows.map(v => v.nodes.length).concat([1]));
  const w = PAD * 2 + maxN * W + (maxN - 1) * GX, xy = new Map();
  let y = PAD + 6;
  vrows.forEach((v, i) => {
    if (i) y += H + (v.first ? GY : GYS);
    const x0 = (w - (v.nodes.length * W + (v.nodes.length - 1) * GX)) / 2;
    v.nodes.forEach((g, j) => xy.set(g.id, {x: Math.round(x0 + j * (W + GX)), y}));
  });
  return (layouts[key] = {vis, edges, xy, w, h: y + H + PAD + 2});
}
function nodeState(g, cur) {
  if (g.planned) return {cls: 'planned', planned: true};
  if (g.kind === 'claim') {
    if ((g.c.first_seq || g.c.seq) > cur) return g.c.live ? {cls: 'planned', planned: true} : {gone: true};
    return {cls: g.c.live || cur < maxSeq ? '' : 'dead'};
  }
  const n = g.n;
  if (n.first_seq > cur) return n.current ? {cls: 'planned', planned: true} : {gone: true};
  let last = null;
  for (const t of n.touch) { if (t[1] <= cur) last = t; else break; }
  const cls = [n.status === 'error' ? 'err' : ''];
  if (cur >= maxSeq) { if (!n.current) cls.push('dead'); } else if (last && last[0] < runAt(cur).run) cls.push('stale');
  return {cls: cls.join(' ')};
}
function badgesFor(key, cur) {
  const out = [];
  D.checks.forEach(c => { let hit = null; c.history.forEach(h => { if (h.seq <= cur && h.on[0] === key) hit = h; }); if (hit) out.push({name: c.name, ok: hit.ok, blocking: c.blocking, detail: hit.detail, kind: c.kind, src: c.src, run: hit.run, note: c.note}); });
  return out;
}
function subLabel(g, s0) {
  if (g.kind === 'claim') return s0.planned ? 'claim, not stated yet' : g.c.tag + ' claim';
  if (g.planned) return g.p.dynamic ? 'declared, one per item' : 'declared';
  const n = g.n;
  if (s0.planned) return 'declared';
  if (n.kind === 'decision') return shortVal(n.value);
  if (n.kind === 'count') return 'k = ' + n.value.k + ' tried';
  if (n.status === 'error') return 'failed';
  const d = n.digest || {};
  let s = d.type || '';
  if (d.type === 'table') s = fmtInt(d.rows) + ' × ' + d.cols;
  else if (d.type === 'record') { const f = Object.entries(d.value).find(x => typeof x[1] === 'number' && !Number.isInteger(x[1])); s = f ? f[0] + ' ' + fmtVal(f[0], f[1]) : Object.keys(d.value).length + ' fields'; }
  return s + (n.protected ? ' · protected' : '');
}
function glyph(x, y, b) {
  const t = `<title>${esc(b.name)}: ${b.ok ? 'passed' : b.blocking ? 'failed, blocking' : 'flagged'}</title>`;
  if (b.ok) return `<circle class="b ok" cx="${x}" cy="${y}" r="5">${t}</circle>`;
  if (b.blocking) return `<rect class="b bad" x="${x - 5}" y="${y - 5}" width="10" height="10" rx="1.5">${t}</rect>`;
  return `<path class="b warn" d="M${x} ${y - 6.5}L${x + 6.5} ${y}L${x} ${y + 6.5}L${x - 6.5} ${y}Z">${t}</path>`;
}
const isConf = g => (g.n && g.n.kind === 'step' && g.n.tag === 'confirmatory') || (g.c && g.c.tag === 'confirmatory');
function renderGraph() {
  const lay = getLayout(), cur = st.cur, e = evBySeq.get(cur);
  const act = e && cur < maxSeq ? (e.t === 'claim' ? 'claim:' + e.name : (e.key || e.on0 || null)) : null;
  const lin = st.lineage && st.sel ? lineageSet(st.sel) : null;
  const S0 = new Map(lay.vis.map(g => [g.id, nodeState(g, cur)]));
  let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${lay.w} ${lay.h}" width="${Math.round(lay.w * st.zoom)}" height="${Math.round(lay.h * st.zoom)}" role="img" aria-label="Workflow graph with ${lay.vis.length} nodes">` +
    '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="ah" d="M0 1.5L10 5L0 8.5z"/></marker>' +
    '<marker id="ah2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="ah2" d="M0 1.5L10 5L0 8.5z"/></marker></defs>';
  lay.edges.forEach(ed => {
    const a = lay.xy.get(ed.from), b = lay.xy.get(ed.to), sa = S0.get(ed.from), sb = S0.get(ed.to);
    if (sa.gone || sb.gone) return;
    const x1 = a.x + W / 2, y1 = a.y + H, x2 = b.x + W / 2, y2 = b.y - 3, dy = (y2 - y1) * 0.45;
    const hl = lin && lin.has(ed.from) && lin.has(ed.to);
    const cls = ['e', ed.type, sa.planned || sb.planned ? 'pl' : '', hl ? 'hl' : '', lin && !hl ? 'dim' : ''].join(' ');
    s += `<path class="${cls}" d="M${x1} ${y1}C${x1} ${y1 + dy} ${x2} ${y2 - dy} ${x2} ${y2}" marker-end="url(#${hl ? 'ah2' : 'ah'})"/>`;
  });
  lay.vis.forEach(g => {
    const p = lay.xy.get(g.id), s0 = S0.get(g.id);
    if (s0.gone) return;
    const conf = isConf(g) && !s0.planned, rx = g.kind === 'decision' ? 23 : 5;
    const cls = ['n', 'k-' + g.kind, s0.cls, g.id === st.sel ? 'sel' : '', g.id === act ? 'active' : '', lin && !lin.has(g.id) ? 'dim' : ''].join(' ');
    const sub = subLabel(g, s0);
    s += `<g class="${cls}" data-id="${esc(g.id)}" tabindex="0" role="button" aria-label="${esc(g.kind + ' ' + g.name + ', ' + sub)}" transform="translate(${p.x},${p.y})">`;
    if (conf) s += `<rect class="ring" x="-3.5" y="-3.5" width="${W + 7}" height="${H + 7}" rx="${rx + 3}"/>`;
    s += `<rect class="box" width="${W}" height="${H}" rx="${rx}"/>`;
    if ((g.n && g.n.protected) || (g.p && g.p.protect)) s += `<rect class="seal" x="0.5" y="0.5" width="5" height="${H - 1}" rx="2"/>`;
    const tx = g.kind === 'decision' ? 16 : 12;
    s += `<text class="nm" x="${tx}" y="19">${esc(trunc(g.name, Math.floor((W - 22) / 7.3)))}</text><text class="sb" x="${tx}" y="35">${esc(trunc(sub, Math.floor((W - 20) / 5.7)))}</text>`;
    if (g.n && !s0.planned) badgesFor(g.id, cur).slice(0, 5).forEach((b, i) => { s += glyph(W - 9 - i * 13, 0, b); });
    s += '</g>';
  });
  $('#g').innerHTML = s + '</svg>';
}
function centerOn(id) {
  const lay = getLayout(), p = lay.xy.get(id), box = $('#g');
  if (p) box.scrollLeft = Math.max(0, (p.x + W / 2) * st.zoom - box.clientWidth / 2);
}

/* ---------- detail panel ---------- */
const nlink = k => { const g = gById.get(k); return g ? `<a class="nl" href="#graph" data-go="${esc(k)}">${esc(g.name)}</a>` : esc(k); };
function digestHTML(d) {
  if (!d) return '';
  if (d.type === 'table') {
    let h = `<p class="k">${fmtInt(d.rows)} rows × ${d.cols} columns, ${fmtInt(d.nulls)} nulls</p><div class="scroll"><table class="t"><thead><tr><th>column</th><th>type</th><th class="r">nulls</th><th class="r">min</th><th class="r">mean</th><th class="r">max</th></tr></thead><tbody>`;
    d.columns.forEach(c => { h += `<tr><td>${esc(c.name)}</td><td>${esc(c.dtype)}</td><td class="r">${c.nulls}</td>` + ('mean' in c ? `<td class="r">${esc(fmtVal('', c.min))}</td><td class="r">${esc(fmtVal('', c.mean))}</td><td class="r">${esc(fmtVal('', c.max))}</td>` : `<td colspan="3">${c.unique} distinct: ${esc((c.top || []).map(t => t[0] + ' (' + t[1] + ')').join(', '))}</td>`) + '</tr>'; });
    h += '</tbody></table></div>';
    if (d.head && d.head.length) {
      const cols = Object.keys(d.head[0]);
      h += `<p class="k">First rows</p><div class="scroll"><table class="t"><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>` +
        d.head.map(r => `<tr>${cols.map(c => `<td class="${typeof r[c] === 'number' ? 'r' : ''}">${esc(fmtVal('', r[c]))}</td>`).join('')}</tr>`).join('') + '</tbody></table></div>';
    }
    return h;
  }
  if (d.type === 'record') return '<dl class="kv">' + Object.entries(d.value).map(([k, v]) => `<dt>${esc(k)}</dt><dd title="${esc(JSON.stringify(v))}">${esc(fmtVal(k, v))}</dd>`).join('') + '</dl>';
  return `<pre class="code">${esc(JSON.stringify(d.value !== undefined ? d.value : d, null, 1))}</pre>`;
}
function checkLine(b) {
  return `<li><div class="row">${chip(b.ok ? 'pass' : b.blocking ? 'fail, blocking' : 'flag', b.ok ? 'ok' : b.blocking ? 'bad' : 'warn')} <b class="mono">${esc(b.name)}</b> ${chip(b.kind)}</div>` +
    `<div class="k">${esc(b.detail || '')}</div><div class="k mono">${esc(b.src || '')}</div>${b.note ? `<div class="k">${esc(b.note)}</div>` : ''}</li>`;
}
function declaredHTML(p) {
  if (!p) return '';
  const ex = D.plan.checks.filter(c => c.on.indexOf(p.id) === 0 || c.on[0] === p.id);
  let h = '<h3>Declared in the script</h3>';
  if (p.doc) h += `<p style="margin:2px 0">${esc(p.doc)}</p>`;
  h += `<p class="k">Goes in: <span class="mono">${esc(p.inputs.join(', ') || 'nothing')}</span></p>`;
  h += ex.length ? '<p class="k">Exit conditions:</p><ul class="plain">' + ex.map(c => `<li><b class="mono">${esc(c.name)}</b> ${c.blocking ? chip('blocking') : chip('advisory')}<div class="k mono">${esc(c.src)}</div></li>`).join('') + '</ul>' : '<p class="k">No exit condition declared.</p>';
  return h;
}
function claimText(c) { return c.parts.map(p => p.key ? `<a class="num" href="#graph" data-go="${esc(p.key)}" title="${esc((N[p.key] || {}).name + '.' + p.path)}">${esc(p.t)}</a>` : esc(p.t)).join(''); }
function renderDetail() {
  const g = gById.get(st.sel), el = $('#detail');
  if (!g) { el.innerHTML = '<p class="k">Select a node to see what it declared, what went in and what came out.</p>'; return; }
  let h = '';
  const note = st.cur < maxSeq ? '<p class="k" style="margin:0 0 8px">' + chip('graph at event ' + st.cur, 'warn') + ' This panel shows the latest state.</p>' : '';
  if (g.kind === 'claim') {
    const c = g.c;
    if (!c) { h = `<h2>${esc(g.name)}</h2><div class="chips">${chip('claim')}${chip('declared, not stated yet')}</div><h3>Template</h3><p class="k mono">${esc(g.pc.template)}</p><p class="k">Will cite: <span class="mono">${esc(g.pc.refs.join(', '))}</span></p>`; }
    else {
      h = `<h2>${esc(c.name)}</h2><div class="chips">${chip('claim')}${chip(c.tag, c.tag === 'confirmatory' ? 'acc' : '')}${c.live ? '' : chip('no longer in the script', 'warn')}</div>` +
        `<p class="claim">${claimText(c)}</p><p class="k">${esc(c.tag === 'confirmatory' ? 'Confirmatory: ' : 'Exploratory: ')}${esc(c.tag_why)}.</p>` +
        `<h3>Evidence</h3><ul class="plain">${c.evidence.map(k => `<li>${nlink(k)} <span class="k">${esc(subLabel(gById.get(k), {}))}</span></li>`).join('')}</ul>` +
        `<h3>Template</h3><p class="k mono">${esc(c.template)}</p><div class="acts"><a class="btn pri" href="#export" data-export="claim:${esc(c.name)}">Export notebook for this claim</a></div>`;
    }
    el.innerHTML = note + h; return;
  }
  if (g.planned) { el.innerHTML = `<h2>${esc(g.name)}</h2><div class="chips">${chip(g.kind)}${chip('declared, not run yet')}</div>` + declaredHTML(g.p); return; }
  const n = g.n, reused = Math.max(0, n.touch.length - n.n_exec - (n.verified || []).length), ver = (n.verified || []).slice(-1)[0];
  h = `<h2>${esc(n.name)}</h2><div class="chips">${chip(n.kind === 'count' ? 'count' : n.kind)}${n.current ? '' : chip('dead end, kept', 'warn')}` +
    (n.kind === 'step' ? chip(n.status === 'error' ? 'failed' : 'computed in run ' + n.first_run + (n.dur_ms != null ? ', ' + (n.dur_ms / 1000).toFixed(2) + ' s' : ''), n.status === 'error' ? 'bad' : '') + chip('reused ' + reused + (reused === 1 ? ' time' : ' times')) : '') +
    (ver ? chip(ver.ok ? 'recomputed in run ' + ver.run + ': identical' : 'recomputed: DIFFERS', ver.ok ? 'ok' : 'bad') : '') +
    (n.kind === 'step' && n.tag === 'confirmatory' ? chip('confirmatory', 'acc') : '') + (n.protected ? chip('protected, budget ' + n.protected.budget, 'warn') : '') + '</div>';
  if (n.var) h += `<p class="k">Variable in the script: <span class="mono">${esc(n.var)}</span>, cell ${n.cell}</p>`;
  if (n.kind === 'decision') {
    const d = D.decisions.find(x => x.name === n.name);
    h += `<h3>Value</h3><pre class="code">${esc(JSON.stringify(n.value, null, 1))}</pre>` + (n.why ? `<h3>Why</h3><p style="margin:2px 0">${esc(n.why)}</p>` : '') +
      (n.evidence.length ? `<h3>Decided on the evidence of</h3><p class="row">${n.evidence.map(nlink).join(' ')}</p>` : '');
    if (d) h += '<h3>History</h3><ul class="plain">' + d.history.map(x => `<li><span class="mono">run ${x.run}, event ${x.seq}</span>: ${esc(shortVal(x.value))}` +
      (x.after_results && x.after_results.length ? `<div>${chip('revised after results existed', 'warn')} <span class="k">${esc(x.after_results.join(', '))}</span></div>` : '') + '</li>').join('') + '</ul>';
  } else if (n.kind === 'count') {
    h += `<h3>Value</h3><p style="margin:2px 0"><b class="mono">k = ${n.value.k}</b> alternatives tried in group <span class="mono">${esc(n.group)}</span>, dead ends included.</p><ul class="plain">` +
      n.keys.map(k => `<li>${nlink(k)} ${N[k] && !N[k].current ? chip('dead end') : ''} <span class="k">${esc(N[k] ? subLabel(gById.get(k), {}) : '')}</span></li>`).join('') + '</ul>';
  } else {
    h += declaredHTML(planFor(n.var));
    h += '<h3>What went in</h3><ul class="plain">' + (n.inputs.length || Object.keys(n.params || {}).length ? '' : '<li class="k">Nothing.</li>') +
      n.inputs.map(i => `<li><span class="mono k">${esc(i.arg)}</span> ${nlink(i.key)} <span class="k">${esc(subLabel(gById.get(i.key), {}))}</span></li>`).join('') +
      Object.entries(n.params || {}).map(([k, v]) => `<li><span class="mono k">${esc(k)}</span> <span class="mono">${esc(JSON.stringify(v))}</span> <span class="k">literal</span></li>`).join('') + '</ul>';
    h += '<h3>What came out</h3>' + (n.status === 'error' ? `<p class="err">${esc(n.error)}</p>` : digestHTML(n.digest)) +
      `<p class="k mono">content ${esc(n.out || '-')} · node ${esc(n.key)} · seed ${esc(n.seed)}</p>` + (n.stdout ? `<pre class="code">${esc(n.stdout)}</pre>` : '');
    if (n.tag) h += `<h3>Order</h3><p class="k">${esc(n.tag === 'confirmatory' ? 'Confirmatory: ' : 'Exploratory: ')}${esc(n.tag_why)}.</p>`;
  }
  const bs = badgesFor(n.key, maxSeq);
  if (bs.length) h += '<h3>Checks on this result</h3><ul class="plain">' + bs.map(checkLine).join('') + '</ul>';
  if (n.reviews && n.reviews.length) h += '<h3>Reviews of this exact version</h3><ul class="plain">' + n.reviews.map(r => `<li>${chip(r.verdict === 'ok' ? 'approved' : 'rejected', r.verdict === 'ok' ? 'ok' : 'bad')} <b>${esc(r.by)}</b> <span class="k">${esc(r.note || '')}</span></li>`).join('') + '</ul>';
  if (n.src) h += `<details><summary>Function source</summary><pre class="code">${esc(n.src)}</pre></details>`;
  if (n.current && n.cell != null && n.kind === 'step') h += `<div class="acts"><a class="btn pri" href="#export" data-export="${esc(n.key)}">Export notebook for this result</a></div>`;
  el.innerHTML = note + h;
}
function select(id, opts) {
  if (!gById.has(id)) return;
  const g = gById.get(id);
  if (!g.live && !st.dead) { st.dead = true; $('#dead').checked = true; }
  st.sel = id;
  renderGraph(); renderDetail();
  if (!opts || opts.center !== false) centerOn(id);
}

/* ---------- header, replay ---------- */
function renderHeader() {
  const m = D.meta, s = D.summary, last = D.runs[D.runs.length - 1];
  document.title = 'wf workflow monitor';
  $('#m-eyebrow').textContent = [m.script, D.runs.length + (D.runs.length === 1 ? ' run' : ' runs'), 'built ' + m.generated, 'wf ' + (m.version || '')].filter(Boolean).join(' · ');
  $('#m-title').textContent = m.title || m.script;
  let pill = ['Declared, not run yet', 'warn'];
  if (last) {
    const ver = EV.filter(e => e.run === last.run && e.t === 'verify');
    if (m.status === 'running') pill = ['Running', 'warn'];
    else if (m.status !== 'ok') pill = ['Last run failed', 'bad'];
    else if (s.checks_block) pill = [s.checks_block + ' blocking check' + (s.checks_block > 1 ? 's' : '') + ' failing', 'bad'];
    else if (last.cold) pill = ['Recomputed cold: ' + ver.filter(e => e.ok).length + ' of ' + ver.length + ' identical', 'ok'];
    else pill = ['Last run clean', 'ok'];
  }
  $('#m-status').textContent = pill[0]; $('#m-status').className = 'pill ' + pill[1];
  if (m.note) { $('#m-note').hidden = false; $('#m-note-text').textContent = m.note; }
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
  $('#legend').innerHTML = '<span><svg width="26" height="14"><rect x="1" y="1" width="24" height="12" rx="6" fill="none" stroke="currentColor"/></svg>decision</span>' +
    '<span><svg width="26" height="14"><rect x="4" y="3" width="18" height="8" rx="2" fill="none" stroke="currentColor"/><rect x="1" y="0.7" width="24" height="12.6" rx="4" fill="none" stroke="var(--accent)"/></svg>confirmatory</span>' +
    '<span><svg width="26" height="14"><rect x="1" y="1" width="24" height="12" rx="2" fill="none" stroke="currentColor" stroke-dasharray="4 3"/></svg>declared or dead end</span>' +
    '<span><svg width="8" height="14"><rect x="1" y="1" width="5" height="12" rx="2" fill="var(--warn)"/></svg>protected data</span>' +
    '<span><svg width="14" height="14"><circle cx="7" cy="7" r="5" fill="var(--ok)"/></svg>check passed</span><span><svg width="14" height="14"><path d="M7 .5L13.5 7L7 13.5L.5 7Z" fill="var(--warn)"/></svg>flagged</span>' +
    '<span><svg width="14" height="14"><rect x="2" y="2" width="10" height="10" rx="1.5" fill="var(--bad)"/></svg>failed, blocking</span>';
}
function renderCap() {
  const e = evBySeq.get(st.cur), sl = $('#seq');
  sl.max = maxSeq; sl.value = st.cur;
  $('#cap').textContent = !EV.length ? 'Nothing has run. The graph shows what the script declares.' :
    st.cur >= maxSeq ? 'Latest state, event ' + maxSeq + ' of ' + maxSeq + '. Drag the slider or press Replay: the graph is redrawn from the ledger up to that event.' :
    st.cur <= 0 ? 'Before the first run: everything the script declares, nothing computed.' :
    'Event ' + st.cur + ' of ' + maxSeq + ', run ' + (e ? e.run : '') + ': ' + (e ? e.msg : '');
  document.querySelectorAll('#ledger .ev').forEach(a => a.classList.toggle('at', +a.dataset.seq === st.cur));
}
function setCur(v) { const was = st.cur >= maxSeq; st.cur = Math.max(0, Math.min(maxSeq, v)); renderGraph(); renderCap(); if (was !== (st.cur >= maxSeq)) renderDetail(); }
const interesting = e => !e.cached && ['step', 'decide', 'check', 'claim', 'review', 'verify', 'run_start', 'peek'].indexOf(e.t) >= 0 && !(e.t === 'check' && e.cached);
function stop() { if (st.timer) { clearInterval(st.timer); st.timer = null; } $('#play').textContent = 'Replay'; }
function play() {
  if (st.timer) return stop();
  if (st.cur >= maxSeq) setCur(0);
  $('#play').textContent = 'Pause';
  st.timer = setInterval(() => {
    let i = EV.findIndex(e => e.seq > st.cur && interesting(e));
    if (i < 0) { setCur(maxSeq); return stop(); }
    setCur(EV[i].seq);
  }, 320);
}

/* ---------- script, claims, decisions, checks, ledger ---------- */
function renderScript() {
  $('#script').innerHTML = D.cells.map(c => {
    const kind = c.kind === 'record' ? chip('recorded', 'acc') : c.kind === 'look' ? chip('look, scratch') : chip('definitions');
    const stt = c.status === 'error' ? chip('failed', 'bad') : c.status === 'not run' ? chip('not run') : c.cached ? chip('reused') : chip('ran', 'ok');
    return `<article class="cell"><header><b>[${c.i}] ${esc(c.title || 'untitled')}</b>${kind}${stt}<span class="grow"></span>${c.nodes.map(nlink).join(' ')}</header>` +
      `<pre class="code">${esc(c.src)}</pre>${c.stdout ? `<pre class="code out">${esc(c.stdout)}</pre>` : ''}</article>`;
  }).join('') || '<p class="k">No script cells.</p>';
}
function renderClaims() {
  const live = D.claims.filter(c => c.live), old = D.claims.filter(c => !c.live);
  const card = c => `<article class="card ${c.tag === 'confirmatory' ? 'conf' : 'expl'}"><div class="row">${chip(c.tag, c.tag === 'confirmatory' ? 'acc' : '')}${c.kind && c.kind !== 'finding' ? chip(c.kind, 'warn') : ''}<b class="mono">${esc(c.name)}</b></div>` +
    `<p class="claim">${claimText(c)}</p><p class="k">${esc(c.tag_why)}.</p><div class="acts"><a class="btn" href="#graph" data-go="claim:${esc(c.name)}">Show in graph</a><a class="btn" href="#export" data-export="claim:${esc(c.name)}">Export notebook</a></div></article>`;
  $('#claims').innerHTML = (live.map(card).join('') || '<p class="k">No claims stated yet.' + (D.plan.claims.length ? ' The script declares: ' + esc(D.plan.claims.map(c => c.name).join(', ')) + '.' : '') + '</p>') +
    (old.length ? '<h3>No longer in the script</h3>' + old.map(card).join('') : '');
}
function renderDecisions() {
  $('#decisions').innerHTML = D.decisions.filter(d => d.live).map(d => {
    const cur = d.history.filter(x => x.key === d.current).slice(-1)[0] || d.history[d.history.length - 1], id = 'ov-' + d.name;
    const has = Object.prototype.hasOwnProperty.call(st.ov, d.name);
    return `<article class="card"><div class="row"><b class="mono">${esc(d.name)}</b>${d.history.length > 1 ? chip(d.history.length - 1 + ' revision' + (d.history.length > 2 ? 's' : ''), 'warn') : ''}${has ? chip('override set', 'acc') : ''}` +
      `<span class="grow"></span><a class="nl" href="#graph" data-go="${esc(d.current)}">show in graph</a></div>` +
      (cur.why ? `<p style="margin:6px 0 2px">${esc(cur.why)}</p>` : '') +
      '<ul class="plain">' + d.history.map(x => `<li><span class="mono k">run ${x.run}, event ${x.seq}</span> <span class="mono">${esc(JSON.stringify(x.value))}</span>` +
        (x.after_results && x.after_results.length ? `<div>${chip('revised after results existed', 'warn')} <span class="k">${esc(x.after_results.join(', '))} had already been computed with the old value</span></div>` : '') + '</li>').join('') + '</ul>' +
      `<div class="form" style="margin-top:8px"><label for="${esc(id)}">Try another value (JSON)</label><textarea id="${esc(id)}" rows="2" data-ov="${esc(d.name)}">${esc(JSON.stringify(has ? st.ov[d.name] : cur.value))}</textarea>` +
      `<div class="row"><button type="button" data-ovset="${esc(d.name)}">Use in export</button>${has ? `<button type="button" data-ovclr="${esc(d.name)}">Clear</button>` : ''}</div><p class="err" id="${esc(id)}-err" hidden></p></div></article>`;
  }).join('') || '<p class="k">No decisions recorded.</p>';
  const keys = Object.keys(st.ov);
  $('#ovbox').hidden = !keys.length;
  $('#ovcmd').textContent = rerunCmd();
}
const shq = s => "'" + String(s).replace(/'/g, "'\\''") + "'";
function rerunCmd() { return 'python wf.py exec ' + (D.meta.script || 'analysis.py') + Object.keys(st.ov).map(k => ' --set ' + shq(k + '=' + JSON.stringify(st.ov[k]))).join(''); }
function renderChecks() {
  const live = D.checks.filter(c => c.live).sort((a, b) => (a.ok - b.ok) || (b.blocking - a.blocking));
  $('#checks').innerHTML = (live.length ? '<ul class="plain card">' + live.map(c => {
    const hist = c.history.map(x => 'run ' + x.run + (x.ok ? ' pass' : ' fail')).join(', then ');
    return `<li><div class="row">${chip(c.ok ? 'pass' : c.blocking ? 'fail, blocking' : 'flag', c.ok ? 'ok' : c.blocking ? 'bad' : 'warn')}<b class="mono">${esc(c.name)}</b>${chip(c.kind)}${c.blocking ? chip('blocking') : chip('advisory')}<span class="grow"></span>on ${nlink(c.on[0])}</div>` +
      `<div class="k">${esc(c.detail || '')}${c.history.length > 1 ? ' · history: ' + esc(hist) : ''}</div><div class="k mono">${esc(c.src || '')}</div>${c.note ? `<div class="k">${esc(c.note)}</div>` : ''}</li>`;
  }).join('') + '</ul>' : '<p class="k">No checks recorded yet.' + (D.plan.checks.length ? ' The script declares ' + D.plan.checks.length + '.' : '') + '</p>') +
    (D.reviews.length ? '<h3>Reviews</h3><ul class="plain card">' + D.reviews.map(r => `<li>${chip(r.verdict === 'ok' ? 'approved' : 'rejected', r.verdict === 'ok' ? 'ok' : 'bad')} ${nlink(r.key)} by <b>${esc(r.by)}</b> ${r.valid ? '' : chip('void: that version is gone', 'warn')}<div class="k">${esc(r.note || '')}</div></li>`).join('') + '</ul>' : '');
}
const pyRef = v => String(v).replace(/\[([^\]]+)\]/, (_, k) => '["' + k + '"]');
const TPL = {
  rows: {label: 'has at least N rows', val: 'N', make: (n, v, x) => `check("${n}", ${v}, lambda d: d["rows"] >= ${parseInt(x, 10) || 1})`},
  nulls: {label: 'has no nulls', make: (n, v) => `check("${n}", ${v}, lambda d: d["nulls"] == 0)`},
  keep: {label: 'keeps the row count of another result', other: true, make: (n, v, x, o) => `check_rows("${n}", ${v}, ${o})`},
  field: {label: 'a field meets a threshold', val: 'Condition, for example max_smd < 0.1', make: (n, v, x) => { const m = /^\s*([\w.]+)\s*(<=|>=|<|>|==)\s*(-?[\d.eE+-]+)\s*$/.exec(x || ''); return m ? `check("${n}", ${v}, lambda d: d["${m[1]}"] ${m[2]} ${m[3]})` : '# write the condition as: field < number'; }},
  budget: {label: 'is used within its budget (protected data)', make: (n, v) => `check_budget("${n}", ${v})`},
  notfrom: {label: 'does not descend from another result', other: true, make: (n, v, x, o) => `check_lineage("${n}", ${v}, must_not=[${o}])`},
  from: {label: 'descends from a required function', val: 'Function name, for example validate_model', make: (n, v, x) => `check_lineage("${n}", ${v}, must=["${(x || 'function_name').replace(/[^\w]/g, '')}"])`},
  reviewed: {label: 'was reviewed in this exact version', make: (n, v) => `check_reviewed("${n}", ${v})`},
  conf: {label: 'is confirmatory', make: (n, v) => `check_confirmatory("${n}", ${v})`}
};
function composer() {
  const vars = Object.values(N).filter(n => n.current && n.var && n.kind !== 'count').sort((a, b) => a.first_seq - b.first_seq).map(n => n.var)
    .concat(G.filter(g => g.planned && g.p).map(g => g.p.id.replace('[*]', '')));
  const opts = vars.map(v => `<option value="${esc(v)}">${esc(v)}</option>`).join('');
  $('#mk-on').innerHTML = opts; $('#mk-other').innerHTML = opts;
  $('#mk-tpl').innerHTML = Object.keys(TPL).map(k => `<option value="${k}">${esc(TPL[k].label)}</option>`).join('');
  const upd = () => {
    const t = TPL[$('#mk-tpl').value] || TPL.rows, v = $('#mk-on').value || 'result';
    $('#mk-val-l').hidden = !t.val; $('#mk-other-l').hidden = !t.other;
    if (t.val) $('#mk-val-l').firstChild.textContent = t.val + ' ';
    const name = ($('#mk-name').value || (base(v) + '_' + $('#mk-tpl').value)).replace(/[^\w]/g, '_');
    let line = t.make(name, pyRef(v), $('#mk-val').value, pyRef($('#mk-other').value || 'other'));
    if ($('#mk-block').checked && line[0] !== '#') line = line.replace(/\)$/, ', blocking=True)');
    $('#mk-out').textContent = line;
  };
  $('#mk').addEventListener('input', upd); $('#mk').addEventListener('change', upd); $('#mk').addEventListener('submit', e => e.preventDefault());
  upd();
}
function renderLedger() {
  const hide = $('#hidereuse').checked;
  $('#ledger').innerHTML = EV.filter(e => !hide || !(e.cached || (e.t === 'cell'))).map(e =>
    `<a class="ev ${e.t === 'run_start' ? 'runstart' : ''} ${(e.t === 'check' && e.ok === false) || e.status === 'error' || (e.t === 'verify' && e.ok === false) ? 'fail' : ''} ${e.seq === st.cur ? 'at' : ''}" href="#graph" data-seq="${e.seq}"><span>${e.seq}</span><span>run ${e.run}</span><span>${esc(e.msg)}</span></a>`).join('') || '<p class="k" style="padding:10px">The ledger is empty.</p>';
}

function renderAsk() {
  const qs = D.ask || [], sel = $('#ask-q');
  if (!sel.options.length) sel.innerHTML = qs.map((x, i) => `<option value="${i}">${esc(x.q)}</option>`).join('');
  const x = qs[+sel.value || 0];
  $('#ask-out').textContent = x ? '$ ' + x.q + '\n' + x.out : 'Run the script first: there is nothing to ask yet.';
  $('#ask-n').textContent = x ? x.out.split('\n').length + ' lines, ' + x.out.length + ' characters. Other questions: wf find with --kind, --status, --tag, --group, --run, --col, --text, --up, --down; wf show; wf diff; wf graph for the nodes and typed edges as JSON.' : '';
}

/* ---------- notebook export, built in the page from the ledger ---------- */
function closure(start) {
  const need = new Set(start); let grew = true;
  while (grew) { grew = false; Array.from(need).forEach(i => (D.cells[i] ? D.cells[i].deps : []).forEach(j => { if (!need.has(j)) { need.add(j); grew = true; } })); }
  return Array.from(need).sort((a, b) => a - b);
}
const lines = src => { const p = String(src).split('\n'); return p.map((l, i) => i < p.length - 1 ? l + '\n' : l).filter((l, i, a) => !(i === a.length - 1 && l === '')); };
function targetInfo(t) {
  if (!t) return null;
  if (t.indexOf('claim:') === 0) { const c = D.claims.find(x => 'claim:' + x.name === t && x.live); return c && c.cell != null ? {label: c.name, cell: c.cell, kind: 'claim'} : null; }
  const n = N[t]; return n && n.current && n.cell != null ? {label: n.name, cell: n.cell, kind: n.kind} : null;
}
function buildNotebook(t) {
  const ti = targetInfo(t); if (!ti) return null;
  const need = closure([ti.cell]), expected = {}, last = D.runs[D.runs.length - 1], ov = st.ov;
  need.forEach(i => D.cells[i].steps.forEach(s => { const n = N[s.key]; (expected[s.name] = expected[s.name] || []).push({occ: s.occ, out: n.out, digest: n.digest}); }));
  const md = ['# Rerun: ' + ti.label + '\n', '\n', 'Exported from the wf ledger of `' + D.meta.script + '` (run ' + last.run + ', ' + D.meta.generated + ').\n', '\n',
    'This notebook holds ' + need.length + ' of the script\'s ' + D.cells.length + ' cells: the ones `' + ti.label + '` depends on. ',
    'It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n'];
  if (Object.keys(ov).length) md.push('\n', '**Overrides in effect:** `' + JSON.stringify(ov) + '`. Results downstream of them are expected to differ.\n');
  const code = src => ({cell_type: 'code', execution_count: null, metadata: {}, outputs: [], source: lines(src)});
  const cells = [{cell_type: 'markdown', metadata: {}, source: md}, code(D.export.shim), code('_WF.update(json.loads(' + JSON.stringify(JSON.stringify({expected, frozen: D.frozen, overrides: ov})) + '))')]
    .concat(need.map(i => code('# %% ' + (D.cells[i].title || 'cell ' + i) + '\n' + D.cells[i].src)), [code('wf_report()')]);
  return {nb: {cells, metadata: {kernelspec: {display_name: 'Python 3', language: 'python', name: 'python3'}, language_info: {name: 'python'}}, nbformat: 4, nbformat_minor: 4}, need, expected, ti};
}
function renderExport() {
  const sel = $('#ex-target');
  if (!sel.options.length) {
    const o = D.claims.filter(c => c.live && c.cell != null).map(c => ['claim:' + c.name, 'claim: ' + c.name])
      .concat(Object.values(N).filter(n => n.current && n.cell != null && n.kind === 'step').sort((a, b) => a.first_seq - b.first_seq).map(n => [n.key, 'result: ' + n.name + (n.var ? '  (' + n.var + ')' : '')]));
    sel.innerHTML = o.map(x => `<option value="${esc(x[0])}">${esc(x[1])}</option>`).join('');
  }
  if (st.target && targetInfo(st.target)) sel.value = st.target;
  st.target = sel.value;
  const b = buildNotebook(st.target);
  if (!b) { $('#ex-info').innerHTML = '<p class="k">Nothing to export yet: run the script first.</p>'; $('#ex-text').value = ''; return; }
  const nres = Object.values(b.expected).reduce((a, x) => a + x.length, 0), ovk = Object.keys(st.ov);
  $('#ex-info').innerHTML = `<h2 class="mono">${esc(b.ti.label)}</h2><div class="chips">${chip(b.need.length + ' of ' + D.cells.length + ' cells', 'acc')}${chip(nres + ' results to recompute')}${chip(D.cells.length - b.need.length + ' cells left out')}${ovk.length ? chip('overrides: ' + ovk.join(', '), 'warn') : ''}</div>` +
    `<p class="k">Cells included: ${b.need.map(i => '[' + i + '] ' + esc(D.cells[i].title || '')).join(', ')}.</p>` +
    '<p class="k">Counts and ledger-derived checks (order, lineage, budget, review) travel as recorded facts, because a notebook has no ledger to recompute them from.</p>';
  $('#ex-text').value = JSON.stringify(b.nb, null, 1);
}
function copy(text, btn) {
  const old = btn.textContent, done = ok => { btn.textContent = ok ? 'Copied' : 'Copy blocked: select the text'; setTimeout(() => { btn.textContent = old; }, 1800); };
  const fallback = () => { try { const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'absolute'; ta.style.left = '-9999px'; document.body.appendChild(ta); ta.select(); const ok = document.execCommand('copy'); ta.remove(); done(ok); } catch (e) { done(false); } };
  try { navigator.clipboard.writeText(text).then(() => done(true), fallback); } catch (e) { fallback(); }
}

/* ---------- routing and events ---------- */
const VIEWS = ['graph', 'script', 'claims', 'decisions', 'checks', 'ask', 'ledger', 'export'];
function route() {
  const h = (location.hash || '').slice(1), v = VIEWS.indexOf(h) >= 0 ? h : 'graph';
  VIEWS.forEach(x => { $('#v-' + x).hidden = x !== v; });
  document.querySelectorAll('nav.views a').forEach(a => { if (a.getAttribute('href') === '#' + v) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  if (v === 'export') renderExport();
  if (v === 'decisions') renderDecisions();
  if (v === 'graph') { renderGraph(); if (st.sel) centerOn(st.sel); }
}
function go(hash) { if (location.hash === hash) route(); else location.hash = hash; }
document.addEventListener('click', ev => {
  const t = ev.target.closest ? ev.target : ev.target.parentNode;
  const node = t.closest('.n'), goEl = t.closest('[data-go]'), ex = t.closest('[data-export]'), sq = t.closest('[data-seq]');
  if (node) { select(node.dataset.id, {center: false}); if (window.matchMedia('(max-width: 999px)').matches) $('#detail').scrollIntoView({block: 'nearest', behavior: 'smooth'}); return; }
  if (goEl) { ev.preventDefault(); select(goEl.dataset.go); go('#graph'); return; }
  if (ex) { ev.preventDefault(); st.target = ex.dataset.export; go('#export'); return; }
  if (sq) { ev.preventDefault(); stop(); setCur(+sq.dataset.seq); go('#graph'); return; }
  const set = t.closest('[data-ovset]'), clr = t.closest('[data-ovclr]');
  if (set) {
    const name = set.dataset.ovset, ta = document.getElementById('ov-' + name), er = document.getElementById('ov-' + name + '-err');
    try { st.ov[name] = JSON.parse(ta.value); renderDecisions(); } catch (e) { er.hidden = false; er.textContent = 'That is not valid JSON. Strings need double quotes, for example "ancova".'; }
  }
  if (clr) { delete st.ov[clr.dataset.ovclr]; renderDecisions(); }
});
$('#g').addEventListener('keydown', ev => { const n = ev.target.closest && ev.target.closest('.n'); if (n && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); select(n.dataset.id, {center: false}); } });
$('#seq').addEventListener('input', ev => { stop(); setCur(+ev.target.value); });
$('#play').addEventListener('click', play);
$('#latest').addEventListener('click', () => { stop(); setCur(maxSeq); });
$('#dead').addEventListener('change', ev => { st.dead = ev.target.checked; renderGraph(); });
$('#zin').addEventListener('click', () => { st.zoom = Math.min(1.6, st.zoom * 1.2); renderGraph(); });
$('#zout').addEventListener('click', () => { st.zoom = Math.max(0.3, st.zoom / 1.2); renderGraph(); });
$('#zfit').addEventListener('click', () => { st.zoom = Math.max(0.3, Math.min(1, ($('#g').clientWidth - 2) / getLayout().w)); renderGraph(); });
$('#lin').addEventListener('click', ev => { st.lineage = !st.lineage; ev.currentTarget.setAttribute('aria-pressed', String(st.lineage)); renderGraph(); });
$('#hidereuse').addEventListener('change', renderLedger);
$('#ask-q').addEventListener('change', renderAsk);
$('#ex-target').addEventListener('change', ev => { st.target = ev.target.value; renderExport(); });
$('#ex-copy').addEventListener('click', ev => copy($('#ex-text').value, ev.currentTarget));
$('#ex-cmd').addEventListener('click', ev => copy(rerunCmd(), ev.currentTarget));
$('#ovcopy').addEventListener('click', ev => copy(rerunCmd(), ev.currentTarget));
$('#mk-copy').addEventListener('click', ev => copy($('#mk-out').textContent, ev.currentTarget));
const nbName = ext => 'rerun_' + String((targetInfo(st.target) || {}).label || 'result').replace(/[^\w]+/g, '_') + ext;
const flash = (btn, msg) => { const old = btn.textContent; btn.textContent = msg; setTimeout(() => { btn.textContent = old; }, 1800); };
if (location.protocol === 'file:') {
  /* opened from disk: a plain browser download works */
  $('#ex-dl').hidden = false;
  $('#ex-dl').addEventListener('click', () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([$('#ex-text').value], {type: 'application/x-ipynb+json'})); a.download = nbName('.ipynb'); document.body.appendChild(a); a.click(); a.remove(); });
} else if (window.claude && typeof window.claude.use === 'function') {
  /* hosted viewer: saving goes through the host, which does not accept .ipynb, so the notebook is offered as .json */
  window.claude.use('downloads').then(dl => {
    if (!dl) return;
    const b = $('#ex-dl');
    b.hidden = false; b.textContent = 'Save notebook (.json)';
    $('#ex-hint').textContent = 'The file is saved as .json here: rename it to .ipynb. If saving or copying is blocked, select the text below.';
    b.addEventListener('click', () => { dl.save({filename: nbName('.ipynb.json'), data: $('#ex-text').value}).then(() => flash(b, 'Saved'), e => flash(b, e && e.code === 'declined' ? 'Not saved' : 'Saving is unavailable here')); });
  }, () => {});
}
window.addEventListener('hashchange', route);
let rz = null;
window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(renderGraph, 120); });

$('#dead').checked = st.dead;
renderHeader(); renderScript(); renderClaims(); renderDecisions(); renderChecks(); renderLedger(); renderAsk(); composer();
const firstConf = D.claims.find(c => c.live && c.tag === 'confirmatory');
const liveSteps = G.filter(g => g.live && g.n && g.n.kind === 'step');
st.sel = firstConf ? firstConf.primary : liveSteps.length ? liveSteps[liveSteps.length - 1].id : (G[0] ? G[0].id : null);
renderGraph(); renderDetail(); renderCap(); route();
if (st.sel) centerOn(st.sel);
if (D.meta.live && D.meta.status === 'running') setTimeout(() => location.reload(), 2000);
window.__wf = {D, st, buildNotebook, select, setCur};
})();
</script>
</body>
</html>
````
<!-- wf:end -->

### `poc/demo/session.py`

<!-- wf:file poc/demo/session.py -->
````python
#!/usr/bin/env python3
"""Replays what an agent would do over eleven runs of one analysis script.

Each stage rewrites analysis.py the way an agent would (append a cell, or edit one),
then calls `wf exec`. Nothing here talks to a model; the point is to produce a real
ledger with a failed check, a fix, a revised decision, a review and a confirmatory result.
"""
import os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
WF = os.path.join(HERE, "..", "wf.py")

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
    r = subprocess.run([sys.executable, WF] + args, cwd=WORK, text=True, capture_output=True)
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

### `poc/tools/scenarios.py`

<!-- wf:file poc/tools/scenarios.py -->
````python
#!/usr/bin/env python3
"""Acceptance scenarios for the wf proof of concept. Each runs in its own copy of the demo ledger and prints PASS or FAIL."""
import json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WF = os.path.join(ROOT, "wf.py")
WORK = os.path.join(ROOT, "demo", "work")
results = []


def wf(cwd, *args):
    r = subprocess.run([sys.executable, WF] + list(args), cwd=cwd, text=True, capture_output=True)
    return r.returncode, r.stdout + r.stderr


def copy():
    d = tempfile.mkdtemp(prefix="wfsc_")
    shutil.copytree(WORK, os.path.join(d, "w"))
    return os.path.join(d, "w")


def fresh(stage):
    d = tempfile.mkdtemp(prefix="wfsc_")
    shutil.copy(os.path.join(WORK, "analysis.stage%d.py" % stage), os.path.join(d, "analysis.py"))
    return d


def state(d):
    html = open(os.path.join(d, "monitor.html")).read()
    m = re.search(r'<script type="application/json" id="wf-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


def edit(d, fn):
    p = os.path.join(d, "analysis.py")
    s = open(p).read()
    s2 = fn(s)
    assert s2 != s, "edit changed nothing"
    open(p, "w").write(s2)


def record(name, ok, note):
    results.append((name, ok, note))
    print("%s  %-44s %s" % ("PASS" if ok else "FAIL", name, note))


def by_name(st, name, current=True):
    return [n for n in st["nodes"].values() if n["name"] == name and n["current"] == current]


# S1 unchanged rerun computes nothing
d = copy(); rc, out = wf(d, "exec", "analysis.py")
record("S1 rerun of an unchanged script", rc == 0 and "0 computed" in out and "nothing new" in out, out.splitlines()[0])

# S2 failed blocking check stops a strict run and a submit
d = fresh(2); rc, out = wf(d, "exec", "analysis.py", "--strict"); rc2, out2 = wf(d, "submit", "analysis.py")
record("S2 blocking check fails: strict exec, submit", rc == 2 and rc2 == 2 and "join_keeps_rows" in out2, "exit %d and %d; %s" % (rc, rc2, out2.strip()))

# S3 the fix passes and the failed attempt is kept as a dead end
st = state(WORK); chk = [c for c in st["checks"] if c["name"] == "join_keeps_rows"][0]
record("S3 fix passes, dead end kept", chk["ok"] and [h["ok"] for h in chk["history"]] == [False, True] and len(by_name(st, "join_vendor", False)) == 1,
       "history %s, %d dead join" % ([h["ok"] for h in chk["history"]], len(by_name(st, "join_vendor", False))))

# S4 a decision revised after results existed is flagged, and the trial count includes the dead ends
dec = [x for x in st["decisions"] if x["name"] == "outliers"][0]; grp = st["counts"]["groups"][0]
record("S4 revision flagged, k counts dead ends", len(dec["history"]) == 2 and len(dec["history"][1]["after_results"]) == 3 and grp["k"] == 6 and grp["current"] == 3,
       "after_results=%s, k=%d (%d current)" % (dec["history"][1]["after_results"], grp["k"], grp["current"]))

# S5 order: confirm is confirmatory, exploration is not
record("S5 confirmatory vs exploratory tags", by_name(st, "confirm")[0]["tag"] == "confirmatory" and by_name(st, "est_ancova")[0]["tag"] == "exploratory"
       and {c["name"]: c["tag"] for c in st["claims"]}["effect"] == "confirmatory", "confirm=%s est_ancova=%s" % (by_name(st, "confirm")[0]["tag"], by_name(st, "est_ancova")[0]["tag"]))

# S6 exported notebook reproduces every result with no wf and no agent
nb = os.path.join(tempfile.mkdtemp(), "rerun.ipynb"); wf(WORK, "export", "analysis.py", "--target", "effect", "-o", nb)
r = subprocess.run([sys.executable, os.path.join(HERE, "run_ipynb.py"), nb], cwd=tempfile.gettempdir(), text=True, capture_output=True)
record("S6 CLI notebook reproduces (plain Python)", "15 of 15 results match" in r.stdout, (re.findall(r"\d+ of \d+ results match.*", r.stdout) or [r.stderr[-200:]])[0])

# S7 sliced notebook holds fewer cells
nb2 = os.path.join(tempfile.mkdtemp(), "rerun.ipynb"); wf(WORK, "export", "analysis.py", "--target", "est_naive", "-o", nb2)
n_all, n_sl = len(json.load(open(nb))["cells"]), len(json.load(open(nb2))["cells"])
r = subprocess.run([sys.executable, os.path.join(HERE, "run_ipynb.py"), nb2], cwd=tempfile.gettempdir(), text=True, capture_output=True)
record("S7 lineage slice is smaller and still runs", n_sl < n_all and "13 of 13 results match" in r.stdout, "%d cells vs %d; %s" % (n_sl, n_all, (re.findall(r"\d+ of \d+ results match.*", r.stdout) or ["?"])[0]))

# S8 agent-free what-if: overriding a decision recomputes downstream only, and the ledger notices the holdout was used again
d = copy(); rc, out = wf(d, "exec", "analysis.py", "--set", 'spec="adj_headcount"', "--strict"); st8 = state(d)
ck = {c["name"]: c for c in st8["checks"]}
record("S8 override reruns downstream; budget gate fires", rc == 2 and "2 computed" in out and not ck["holdout_used_once"]["ok"] and not ck["effect_is_confirmatory"]["ok"]
       and by_name(st8, "confirm")[0]["tag"] == "exploratory", "%s; holdout %s; confirm now %s" % (out.splitlines()[0], ck["holdout_used_once"]["detail"], by_name(st8, "confirm")[0]["tag"]))

# S9 reading protected data outside a step counts against its budget
d = copy(); edit(d, lambda s: s.replace("# %% choices made before estimating", "# %% peek\nholdout.value.describe()\n\n# %% choices made before estimating"))
rc, out = wf(d, "exec", "analysis.py"); st9 = state(d); ck = {c["name"]: c for c in st9["checks"]}
record("S9 a peek at the holdout is counted", not ck["holdout_used_once"]["ok"] and "peek" in ck["holdout_used_once"]["detail"] and by_name(st9, "confirm")[0]["tag"] == "exploratory",
       "%s; confirm now %s" % (ck["holdout_used_once"]["detail"], by_name(st9, "confirm")[0]["tag"]))

# S10 editing a helper invalidates exactly the results that depend on it
d = copy(); edit(d, lambda s: s.replace("    XtX = X.T @ X\n", "    XtX = X.T @ X  # normal equations\n"))
rc, out = wf(d, "exec", "analysis.py")
record("S10 helper edit invalidates dependents only", "5 computed, 10 reused" in out, out.splitlines()[0])

# S11 a nondeterministic step is caught by cold verification
d = fresh(1); edit(d, lambda s: s + "\n# %% noise\ndef noisy(teams):\n    return {\"x\": float(np.random.default_rng().normal())}\n\nz = step(noisy, teams)\n")
wf(d, "exec", "analysis.py"); rc, out = wf(d, "exec", "analysis.py", "--cold")
record("S11 cold run flags a nondeterministic step", rc == 2 and "DIFFERS" in out and "4 of 5" in out, out.splitlines()[0])

# S12 a failing step stops the run, is recorded, and the next run recovers
d = fresh(1); edit(d, lambda s: s + "\n# %% broken\ndef broken(teams):\n    return teams[\"no_such_column\"]\n\nb = step(broken, teams)\n")
rc, out = wf(d, "exec", "analysis.py"); st12 = state(d)
edit(d, lambda s: s.replace('teams["no_such_column"]', 'teams[["team_id"]]')); rc2, out2 = wf(d, "exec", "analysis.py")
record("S12 failing step: recorded, then recovered", rc == 1 and st12["meta"]["status"] == "error" and by_name(st12, "broken")[0]["status"] == "error" and rc2 == 0 and "1 computed" in out2,
       "exit %d then %d; %s" % (rc, rc2, out2.splitlines()[0]))

# S13 a claim cannot cite a scratch value
d = fresh(1); edit(d, lambda s: s + '\n# %% bad claim\nn = len(teams.value)\nclaim("size", "There are {n} teams.", n=n)\n')
rc, out = wf(d, "exec", "analysis.py")
record("S13 scratch values cannot be cited", rc == 1 and "scratch values cannot be cited" in out, "exit %d" % rc)

# S14 plan without running: the declared graph, inputs and exit conditions
d = fresh(10); rc, out = wf(d, "plan", "analysis.py"); st14 = state(d)
record("S14 static plan before any run", rc == 0 and not st14["runs"] and len(st14["plan"]["nodes"]) == 17 and len(st14["plan"]["checks"]) == 10 and "exit: join_keeps_rows [blocking]" in out,
       "%d declared nodes, %d exit conditions, %d claims, 0 runs" % (len(st14["plan"]["nodes"]), len(st14["plan"]["checks"]), len(st14["plan"]["claims"])))
shutil.copy(os.path.join(d, "monitor.html"), os.path.join(tempfile.gettempdir(), "wf_plan_only.html"))

# S16 a review is bound to one exact version: change the reviewed decision and the approval no longer counts
d = copy(); wf(d, "exec", "analysis.py", "--set", 'spec="adj_headcount"'); ck = {c["name"]: c for c in state(d)["checks"]}
record("S16 review is void once the reviewed thing changes", not ck["spec_was_reviewed"]["ok"] and "no review" in ck["spec_was_reviewed"]["detail"], ck["spec_was_reviewed"]["detail"])

# S17 receipt: a required function must be upstream; bypass it and the lineage check fails
d = copy(); edit(d, lambda s: s.replace("joined = step(join_vendor, spend, vmap)", "joined = step(join_vendor, spend, vendor_map)"))
rc, out = wf(d, "exec", "analysis.py", "--strict"); ck = {c["name"]: c for c in state(d)["checks"]}
record("S17 required function bypassed: receipt check fails", rc == 2 and not ck["dedupe_ran_upstream"]["ok"] and "dedupe_vendor_map" in ck["dedupe_ran_upstream"]["detail"] and not ck["join_keeps_rows"]["ok"],
       "%s; join: %s" % (ck["dedupe_ran_upstream"]["detail"], ck["join_keeps_rows"]["detail"]))

# Q1 to Q4: the ledger read as a knowledge graph. Answers must be exact and fit one screen.
rc, out = wf(WORK, "why", "analysis.py", "effect"); n = len(out.strip().splitlines())
record("Q1 why a claim says what it says", all(x in out for x in ["<- confirm", "data path: load_teams", "outliers =", "REVISED after results existed", "reviewed ok by owner",
       "flag significant_at_alpha", "order: confirmatory"]) and n <= 25, "%d lines, %d chars" % (n, len(out)))
rc, out = wf(WORK, "trace", "analysis.py", "join_vendor"); rc2, out2 = wf(WORK, "trace", "analysis.py", "spend")
record("Q2 trace a result and a column over time", "2 versions" in out and "failed join_keeps_rows" in out and "rewired load_vendor_map -> dedupe_vendor_map" in out
       and "born    load_spend" in out2 and "new columns: pre, post" in out2 and "claims downstream" in out2,
       "result: %d lines; column: %d lines" % (len(out.strip().splitlines()), len(out2.strip().splitlines())))
rc, out = wf(WORK, "lessons", "analysis.py"); kinds = [l.split()[0] for l in out.splitlines()[1:] if l and not l.startswith(" ")]
record("Q3 lessons are derived with cause and effect", {"lesson", "fix", "revision", "selection", "replication", "open"} <= set(kinds) and "cause: input vendor_map" in out
       and "p 8.825e-06 -> 0.05626" in out and len(out.strip().splitlines()) <= 30, "%s; %d lines" % (sorted(set(kinds)), len(out.strip().splitlines())))
f = lambda *a: wf(WORK, "find", "analysis.py", *a)[1].strip().splitlines()
g = json.loads(wf(WORK, "graph", "analysis.py")[1])
record("Q4 find on any dimension; graph has typed edges", len(f("--status", "dead")) == 5 and len(f("--down", "holdout")) == 1 and len(f("--col", "soft_share")) == 3
       and len(f("--tag", "confirmatory")) == 1 and len(f("--kind", "result", "--group", "spec", "--status", "current")) == 3 and {e["type"] for e in g["edges"]} <= set(g["edge_types"])
       and {"input", "decides", "evidence", "cites", "checks", "revises", "supersedes", "reviews", "counts", "replicates"} == {e["type"] for e in g["edges"]},
       "%d nodes, %d edges, %d edge types" % (len(g["nodes"]), len(g["edges"]), len({e["type"] for e in g["edges"]})))

# S15 live mode: while a run is open, the page on disk says it is running and asks to be refreshed
import time
d = fresh(1); edit(d, lambda s: s + "\n# %% slow\nimport time\ndef slow(teams):\n    time.sleep(2.5)\n    return {\"n\": len(teams)}\n\ns = step(slow, teams)\n")
pr = subprocess.Popen([sys.executable, WF, "exec", "analysis.py", "--live"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
mid = None
for _ in range(40):
    time.sleep(0.1)
    if os.path.exists(os.path.join(d, "monitor.html")):
        try:
            mid = state(d)["meta"]
        except Exception:
            mid = None
        if mid and mid["live"]:
            break
pr.wait(); end = state(d)["meta"]
record("S15 live mode: page follows an open run", bool(mid) and mid["live"] and mid["status"] == "running" and end["live"] is False and end["status"] == "ok",
       "mid-run: live=%s status=%s; after: live=%s status=%s" % (mid and mid["live"], mid and mid["status"], end["live"], end["status"]))

print("\n%d of %d scenarios passed" % (sum(1 for _, ok, _ in results if ok), len(results)))
json.dump([{"name": n, "ok": ok, "note": note} for n, ok, note in results], open(os.path.join(tempfile.gettempdir(), "wf_scenarios.json"), "w"), indent=1)
````
<!-- wf:end -->

### `poc/tools/run_ipynb.py`

<!-- wf:file poc/tools/run_ipynb.py -->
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

### `poc/tools/shot.py`

<!-- wf:file poc/tools/shot.py -->
````python
#!/usr/bin/env python3
"""Load the monitor in headless Chrome, collect console errors, exercise the views, save screenshots and a page-built notebook."""
import json, sys, os
from playwright.sync_api import sync_playwright
url = "file://" + os.path.abspath(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for name, vp in [("mobile", {"width": 390, "height": 844}), ("desktop", {"width": 1320, "height": 900})]:
        ctx = b.new_context(viewport=vp, device_scale_factor=2 if name == "mobile" else 1)
        pg = ctx.new_page()
        pg.on("console", lambda m: errs.append(name + " console: " + m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errs.append(name + " pageerror: " + str(e)))
        pg.goto(url); pg.wait_for_timeout(300)
        pg.screenshot(path=f"{out}/{name}_1_graph.png", full_page=True)
        if len(sys.argv) > 3 and sys.argv[3] == "quick":
            ctx.close(); continue
        info = pg.evaluate("""() => ({nodes: document.querySelectorAll('#g .n').length, edges: document.querySelectorAll('#g .e').length,
            bodyW: document.documentElement.scrollWidth, winW: window.innerWidth, sel: window.__wf.st.sel, title: document.title})""")
        print(name, info)
        # click a node (the failed dead-end join), then a decision
        pg.evaluate("() => { const d = document.getElementById('dead'); if (!d.checked) d.click(); }")
        pg.wait_for_timeout(100)
        for view in ["script", "claims", "decisions", "checks", "ledger", "export"]:
            pg.evaluate(f"() => {{ location.hash = '#{view}'; }}"); pg.wait_for_timeout(150)
            if view == "decisions":
                pg.fill("#ov-spec", '"adj_headcount"'); pg.click("[data-ovset=spec]"); pg.wait_for_timeout(100)
            pg.screenshot(path=f"{out}/{name}_2_{view}.png", full_page=True)
        ov_nb = pg.evaluate("() => JSON.stringify(window.__wf.buildNotebook('claim:effect').nb)")
        open(f"{out}/{name}_page_override.ipynb", "w").write(ov_nb)
        pg.evaluate("() => { window.__wf.st.ov = {}; }")
        nb = pg.evaluate("() => JSON.stringify(window.__wf.buildNotebook('claim:effect').nb)")
        open(f"{out}/{name}_page_effect.ipynb", "w").write(nb)
        # replay: jump to the failed check in run 2, then mid-way, then play a few ticks
        seq = pg.evaluate("() => window.__wf.D.events.find(e => e.t === 'check' && e.ok === false).seq")
        pg.evaluate("() => { location.hash = '#graph'; }"); pg.wait_for_timeout(100)
        pg.evaluate(f"() => window.__wf.setCur({seq})"); pg.wait_for_timeout(100)
        pg.screenshot(path=f"{out}/{name}_3_replay_failed_check.png", full_page=True)
        pg.evaluate("() => window.__wf.setCur(0)"); pg.wait_for_timeout(100)
        pg.screenshot(path=f"{out}/{name}_4_replay_start.png", full_page=True)
        pg.click("#play"); pg.wait_for_timeout(1500); pg.click("#play")
        print(name, "after 1.5s of replay, cursor =", pg.evaluate("() => window.__wf.st.cur"))
        pg.click("#latest")
        key = pg.evaluate("() => Object.values(window.__wf.D.nodes).find(n => n.name === 'join_vendor' && !n.current).key")
        pg.evaluate(f"() => window.__wf.select('{key}')"); pg.wait_for_timeout(100)
        pg.click("#lin"); pg.wait_for_timeout(100)
        pg.screenshot(path=f"{out}/{name}_5_dead_end_lineage.png", full_page=True)
        pg.click("#lin")
        pg.wait_for_timeout(250)
        pg.click("#g .n.k-decision"); pg.wait_for_timeout(150)
        print(name, "clicked decision ->", pg.evaluate("() => document.querySelector('#detail h2').textContent"))
        ctx.close()
    b.close()
print("ERRORS:", errs if errs else "none")
````
<!-- wf:end -->


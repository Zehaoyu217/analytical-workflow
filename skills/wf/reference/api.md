# wf API: verbs and commands

Every command takes the script path first. Run them from the script's folder, with the `wf.py` in this skill's folder (`python wf.py` below stands for that path).

## The script

- Cells start at lines matching `# %%`; the rest of that line is the cell's title. Every run executes all cells from the top in one fresh namespace.
- A cell's kind comes from reading it: **record** (calls a verb), **defs** (binds names, no verb), **look** (neither). A look cell echoes its last expression like a notebook and is skipped while its source and the results it reads are unchanged.
- The verbs and `Handle` are already defined in the script's namespace. `from wf import *` also works, but it draws a warning because name analysis cannot see what it binds; leave it out.
- `WF_TITLE = "..."` and `WF_NOTE = "..."` at module level set the monitor's title and note.
- A step function and the helpers it calls should live in defs cells. Their source is part of the step's key.

## Verbs

### `step(fn, *inputs, name=None, seed=None, protect=False, budget=1, group=None, **params) -> Handle`

Computes `fn(*inputs, **params)` and records it. `fn` receives fresh copies: a handle passed in arrives as its `.value`.

- Handles among `inputs` and `params` become edges. Other values must be plain JSON-able literals and become part of the key.
- `name` defaults to the function's name. One name per logical result; in a loop pass `name=`.
- The key is the name, the fingerprint of `fn` (its source, the source of every script function it reaches, the plain constants it reads, and the source of local modules it uses), the input keys, the literal parameters and the seed. Same key: the cached result is reused and nothing runs.
- `seed`: before the step runs, `random` and `numpy.random` are seeded with it. By default it is derived from the name, the input keys and the literal parameters.
- `protect=True, budget=N`: the result is protected data, such as a holdout. Each distinct step that takes it, and each peek (reading `.value` outside a step), spends one use. A step that returns it unchanged (a copy: the same content hash) is an alias of it: protected with the same budget, and the steps that take the alias, and its peeks, spend the original's uses. A step that changes the data at all (a slice, a renamed column) is one use.
- `group="g"`: marks alternatives of the same thing. `trials("g")` counts every alternative ever tried, dead ends included.
- Warnings on the step (shown in the run report): a file opened by a literal path inside the step (an undeclared input: its contents are not in the key); a local module whose source could not be read. A step that reads a result through a global, instead of taking it as an argument, gets that result recorded as an input, with a warning.
- If `fn` raises, the failure is recorded and the run stops (exit 1).

### `decide(name, value, why="", evidence=()) -> Handle`

Fixes a choice. `value` must be plain JSON. Pass the handle into the steps it affects, so changing it later recomputes exactly those. `evidence` takes handles: shown as edges, not lineage. A new value for an existing name is a revision; the ledger notes which results already existed under the old one. `--set NAME=JSON` or `.wf/overrides.json` replaces the value for one run.

### `trials(group) -> Handle`

`{"k": n, "group": group}`: how many distinct alternatives in `group` were ever computed. Citable: `claim("spec", "chosen from {t.k} tried", t=trials("spec"))`.

### `check(name, on, pred, *, blocking=False, kind="contract", note="") -> bool`

`on` is a handle or a list of handles; `pred` receives the `.d` view of each and returns a bool or `(bool, "detail")`. A predicate that raises counts as a failure. A failing check never stops a run; only `submit` and `exec --strict` refuse, and only for `blocking=True`. Presets and the other families: [checks.md](checks.md).

### `claim(name, template, primary=None, kind="finding", **results) -> str`

States a sentence whose numbers come from results. Every keyword value must be a handle; a scratch value raises. Template fields are `{alias.path:format}`, resolved against the alias's `.d`, for example `{r.effect:.1%}` or `{t.columns.spend.mean:,.0f}`. The path uses dots for dict keys and list indexes too (`{r.by_region.North:,.2f}`, `{r.top.0}`); brackets are not read. `kind` is `finding`, `lesson` or `caveat`. `primary` names the result whose tag (confirmatory or exploratory) the claim takes; by default the first result the template cites. A template that contains a literal number gets a warning: cite it from a result instead. A choice is stated by citing its decision, such as `claim("window", "origins {lo} to {hi}", lo=origin_lo, hi=origin_hi)`: that draws no warning, and `why` labels the number as chosen (`39  <- decision origin_lo (chosen, run 1)`).

A check or claim name used twice in one run is recorded as `name#2`, `name#3`, and so on. Give each its own name.

### `ref(location, fingerprint=None, name=None) -> Handle`

A by-reference input for data too large to copy. `fingerprint` is a string or a function `fingerprint(location) -> str`, evaluated every run; a step that takes the handle gets a new key exactly when the fingerprint changes. `.value` is the location string; the step opens the data itself. A file needs no fingerprint: `raw = step(pd.read_csv, ref("data.csv"), name="raw")` (wf hashes the file's bytes; beyond 64 MB it uses size and modification time); a path typed inside the step function instead draws the undeclared-input warning. For a DuckDB table, a fingerprint can be a query such as row count plus a checksum of the key columns.

### `register_digester(type, fn)` and `register_serializer(type, dump, load)`

- `fn(obj)` returns a small plain-JSON dict with a `"type"` field: how results of that type are described to checks, claims and the monitor.
- `dump(obj) -> bytes`, `load(bytes) -> obj`: how results of that type are cached (`.wf/cache/<key>.bin`) and hashed.

Call them in a cell before the steps that produce the type. Exported notebooks include those cells.

## Handles and the `.d` view

A handle has `.value` (a fresh copy of the result, loaded from the cache), `.d` (the small view that checks and claims see), `.key`, `.name` and `.digest`.

| Result | `.d` |
|---|---|
| pandas DataFrame | `{"rows", "cols", "nulls", "columns": {col: {"dtype", "nulls", "min", "max", "mean"}}}`; text columns carry `"unique"` and `"top"` instead of min, max and mean |
| dict, list, scalar | the value itself, bounded (60 items, depth 4, strings of 300 characters) |
| numpy array | `{"type": "array", "shape", "dtype"}` |
| anything else | `{"type", "repr"}`, unless a digester is registered |

To check or cite a number, return it: a step that ends in `return {"effect": e, "se": se, "n": n}` gives `.d["effect"]`.

## Commands

| Command | Does | Exit |
|---|---|---|
| `exec analysis.py [--set NAME=JSON] [--cold] [--strict] [--live]` | Run from the top; compute only what is new. `--set` overrides a decision for this run (repeatable). `--cold` ignores the cache, recomputes every step and compares it with the record. `--strict` fails on a blocking check. `--live` rebuilds the monitor after every cell. | 0; 1 a cell failed; 2 strict or cold failure; 3 locked |
| `plan analysis.py` | What the script declares, without running: per result its inputs, purpose and exit conditions | 0 |
| `view analysis.py` | Rebuild `monitor.html` from the ledger | 0 |
| `status analysis.py` | One-screen summary | 0 |
| `submit analysis.py` | The gate: the last run ended ok and no blocking check is failing | 0 or 2 |
| `review analysis.py NAME (--ok or --reject) --by WHO [--note TEXT]` | Record a review bound to the current version of a result or decision | 0; 1 no such current result; 3 locked |
| `export analysis.py --target T -o out.ipynb [--set NAME=JSON]` | A notebook that reruns `T` (a claim, a result's name, key or variable, or `'*'` for the whole script) with no agent and no wf | 0 or 1 |
| `apply analysis.py patch.json` | Append the checks proposed in the monitor's check composer, after validation. The patch is data (`wf_patch` 2): each check names one of nine forms and fills its slots, and wf writes the line itself, exactly as the composer previewed it. References must be current results. It does not run the checks. | 0; 1 invalid, nothing changed; 3 locked |
| `gc analysis.py` | Remove the cache files of results that are not current. The ledger is not touched. | 0; 3 locked |
| `lessons`, `why`, `trace`, `diff`, `find`, `show`, `graph` | The query layer: [queries.md](queries.md) | 0 |

A what-if notebook (`export --set`) reuses the recorded seeds, so a step with unseeded randomness downstream of an override can come out differently from `exec --set`.

## Files beside the script

| Path | What |
|---|---|
| `monitor.html` | The monitor, rebuilt after every run. One file, no network requests. |
| `.wf/ledger.jsonl` | The append-only event log: the only source of truth. Never edit it. |
| `.wf/cache/<key>.pkl`, `.parquet`, `.bin` | One cached result per computed step |
| `.wf/overrides.json` | Optional decision overrides, same shape as `--set` |
| `.wf/code/script.py` | The script as last run |
| `.wf/lock` | The writer lock |

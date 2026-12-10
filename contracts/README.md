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

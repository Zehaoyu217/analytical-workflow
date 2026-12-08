# Asking the ledger

The ledger already holds a graph: results, decisions, counts, claims and checks, joined by what the runs recorded. The query commands read it and answer in plain text. They never load data and never run the script, so they are fast and safe to run at any time, even while a run holds the lock.

Use them instead of rereading the script or earlier output. Every answer fits one screen (30 lines or fewer by default), says how to narrow when more would match, and every line carries a name or id you can pass to the next query.

## Addressing

A name means its current version; `name@2` is its second version. A script variable works, and so does a key prefix of six or more characters, a claim name, or a column name. When a word is both a result and a column, `trace` answers both readings.

## Commands

All take the script first: `python wf.py <command> analysis.py ...`.

| Command | Answers | Shape |
|---|---|---|
| `brief [PATH] [--guide]` (no script) | Where does this folder stand? | With a ledger, the audit sheet: status, the `submit` line, every claim, every result in the order it first ran with its size and what it was computed from (`*` marks protected data), results no longer current, decisions with their revisions, checks, the history as `lessons` gives it (less the lesson claims and open flags already shown, or one line saying that nothing happened), the files beside the script. Without one: the first look at the data files. `--guide` adds the guide that fits. |
| `verify analysis.py` | Does it still give what it recorded? | Reruns from scratch in a scratch copy (no stored value is loaded, the folder is not touched): `N of N results reproduced`, a line per result that differs with what moved, the claims that cite it, a line per file the rerun wrote that the folder does not hold as written, then `verified:` or `NOT verified:`. Exit 0 or 2. |
| `lessons analysis.py [--json] [--type TYPE]` | What did this analysis teach? | One block per lesson: fix, revision, selection, replication, budget, open flag or failure, dropped, and authored lessons and caveats, each with cause and effect. `dropped`: a check whose last outcome was a failure and that is no longer in the script (`dropped     <check> failed in run N (<detail>) and is no longer in the script`). `--json`: one object per line with `type`, `title`, `lines` and `ids`. `--type open` shows only open flags and failures; `--type dropped` only dropped checks |
| `lessons analysis.py --export FILE` | Keep the lessons beyond this ledger | Appends the lesson lines to a shared file; nothing syncs automatically |
| `why analysis.py X` | Why does this claim or result say what it says? | Its numbers and the result (or the decision that chose it) each came from; the call and the data path of each cited result; every decision behind them with reason, revisions and reviews; the checks on the path that are still in the script, failures first; why it is confirmatory or exploratory |
| `trace analysis.py X` | The story of a result or decision over time | Every version, why each was replaced and what that did to the output, what it feeds, which claims rest on it |
| `trace analysis.py COLUMN` | Where does this column go? | Where it is born, carried and ends, with its distribution at each hop; the new columns that come out where it ends; where it is named; claims downstream. Matched by name: there is no column-level lineage |
| `diff analysis.py A B` | What differs between two versions? | The cause, followed to the root (a decision, code, a helper, a constant, a parameter or a rewired input), then the fields that moved |
| `find analysis.py [filters]` | Which things match? | One line per hit. An answer stays one screen of 30 lines: when more match, it lists 29 and a last line saying how many more and how to narrow. `--all` lifts the cut; `--limit N` lists at most N |
| `show analysis.py X [--code]` | Everything about one result | The call, the output fields or column summary, its checks, its order tag. `--code` adds the function source |
| `graph analysis.py` | The whole graph, for another tool | JSON: nodes and edges of ten types (`input`, `decides`, `evidence`, `cites`, `checks`, `revises`, `supersedes`, `reviews`, `counts`, `replicates`) |
| `status analysis.py` | Where things stand | Runs, last status, counts of results, dead ends, failed results, checks, decisions and claims |
| `status analysis.py --at K`, `log analysis.py` | The ledger at a position | `--at K` gives the summary as of ledger position K; `log` lists the ledger's events with their positions |

### `find` filters

Filters combine. `--kind` result, decision, count, ref, check or claim. `--status` current, dead or error for results; pass, flag or fail for checks. `--name` (substring, or a glob with `*` or `?`), `--tag` confirmatory or exploratory, `--group G`, `--run N` (first appeared in run N), `--col COLUMN` (tables that carry it), `--text WORDS` (in names, code, reasons and values), `--up X` (what X is built from), `--down X` (what is built from X), `--limit N`, `--all`.

## Examples

```text
$ python wf.py diff analysis.py join_vendor@1 join_vendor@2
join_vendor@1 a574cbdb (run 2)  vs  join_vendor@2 81754ffb (run 4)
cause: input vendor_map of join_vendor rewired load_vendor_map -> dedupe_vendor_map
effect: rows 6,211 -> 5,760

$ python wf.py find analysis.py --status flag
check    groups_comparable    contract run 11 flag    max SMD 1.09
check    significant_at_alpha contract run 11 flag    p = 0.056 against alpha 0.05
```

## A good order when you come back

1. `lessons`: what was learned and what is still open.
2. `why <claim>` for each claim you will repeat.
3. `trace <result>` or `find --down <result>` before you change something, to see what it feeds.
4. `show <result> --code` only when you need the code itself.

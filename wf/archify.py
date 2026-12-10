"""Drafts for archify (contracts/README.md section 21): `wf archify script.py` writes, from the ledger alone, the
sources archify (https://archify.si, Apache-2.0, run with Node) turns into checked pages for people to read:

    lineage.dataflow.json   where one result came from: its inputs, settings and steps, at most five columns of five
    runs.timeline.json      the runs on a clock: each run, each check that failed or recovered, each decision, each claim
    answer.archify.md       a one-page answer: the conclusion first, then both diagrams, the checks, the decisions and
                            how to rerun it

wf draws nothing itself and needs no archify to write them; archify validates, lays out and checks each one in a
browser (`finalize`). The monitor page stays the whole graph; these are a chosen view of it. Every number in a draft
is read from the record, and an author's note (S103) becomes the explanation of its value. Nothing here reads the
cache: a draft can be written in a folder whose `.wf/` another person made.
"""
import datetime, json, os, re, sys, time

from .base import arg, command, tty
from .island import load_state
from .lite import lite_folder, lite_report

_AR_STAGES, _AR_ROWS, _AR_LABEL = 5, 5, 17  # archify: 2 to 5 stages, rows 0 to 4, about 17 text units on a flow label
_AR_PLACES = ("~/.claude/skills/archify", "~/.agents/skills/archify", "~/.codex/skills/archify", "~/.cursor/skills/archify")


def _ar_n(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def _ar_short(v, n=40):
    s = v if isinstance(v, str) else json.dumps(v, default=str, ensure_ascii=False)
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n - 1] + "…"


def _ar_prose(s, n=600):
    """Text for the answer page's Markdown: a token holding `<`, `>`, `*` or an inner `_` goes in backticks (archify
    refuses a bare one), a pipe is escaped for table cells, and the text stays on one line."""
    s = _ar_short(str(s), n).replace("`", "'")
    s = re.sub(r"\S*(?:[<>*]|\w_\w)\S*", lambda m: "`%s`" % m.group(0), s)
    return s.replace("|", "\\|")


def _ar_value(n):
    """A value in a few words, for a box's second line."""
    dg = n.get("digest") or {}
    t = dg.get("type")
    if n.get("kind") == "ref":
        return "input file"
    if (n.get("obs") or {}).get("how") == "wrote":
        return "written file"
    if t == "table":
        return "{:,} rows, {} cols".format(dg.get("rows") or 0, dg.get("cols") or 0)
    if t == "scalar":
        v = dg.get("value")
        return _ar_short("{:,}".format(v) if isinstance(v, int) and not isinstance(v, bool) else v, 22)
    if t == "list":
        return "{:,} items".format(dg.get("len") or 0)
    if t == "record" and isinstance(dg.get("value"), dict):
        return "%d fields" % len(dg["value"])
    return _ar_short(t or n.get("kind") or "", 22)


def _ar_sample(n):
    """A small, bounded sample of a value for a flow's payload, or None."""
    dg = n.get("digest") or {}
    if dg.get("type") == "table":
        cols = [("%s %s" % (c.get("name"), c.get("dtype") or "")).strip() for c in (dg.get("columns") or [])[:40]]
        return cols or None
    v = dg.get("value")
    if v is None or isinstance(v, (int, float, bool)):
        return None
    try:
        text = json.dumps(v, default=str, ensure_ascii=False)
    except (TypeError, ValueError):
        return None
    if len(text) > 1500:
        return None
    return v if isinstance(v, (dict, list, str)) else None


def _ar_target(st, name):
    """The node a lineage is drawn for: a claim's main result or a result by name, else the analysis's answer (its
    confirmatory claim, its first claim, the last file it wrote, its last result)."""
    N = st["nodes"]
    cur = [N[k] for k in st["order"] if N[k].get("current") and N[k].get("kind") != "count"]
    claims = [c for c in st["claims"] if c.get("live") and c.get("primary") in N]
    if name:
        for c in claims:
            if c["name"] == name:
                return N[c["primary"]], c
        hit = [n for n in cur if n["name"] == name or n["key"].startswith(name)]
        return (hit[-1], None) if hit else (None, None)
    for pick in ([c for c in claims if c.get("tag") == "confirmatory"], claims):
        if pick:
            return N[pick[0]["primary"]], pick[0]
    wrote = [n for n in cur if (n.get("obs") or {}).get("how") == "wrote"]
    return ((wrote or cur or [None])[-1]), None


def _ar_ids(names):
    """archify ids (a letter, then letters, digits, - and _), one per name, unique."""
    out, used = {}, set()
    for key, name in names:
        base = re.sub(r"[^A-Za-z0-9_-]+", "_", str(name)).strip("_") or "v"
        base = base if base[0].isalpha() else "v_" + base
        i, aid = 2, base[:40]
        while aid in used:
            aid, i = "%s_%d" % (base[:36], i), i + 1
        used.add(aid)
        out[key] = aid
    return out


def _ar_plumbing(n, rebound, home):
    """A value that a lineage for people draws through, not as a box: an earlier binding of a name bound again, a
    local inside a helper function, or a constant that only holds a path. Files, settings and held-out data stay.
    `home` is the scope the result is made in: a script that does its work inside main() keeps main's values."""
    if n.get("kind") != "step" or n.get("protected"):
        return False
    obs = n.get("obs") or {}
    if (obs.get("how") == "wrote") or not obs:
        return bool(rebound) and bool(obs)
    sc = str(obs.get("scope") or "<module>")
    if rebound or not (sc.startswith("<") or sc == home):  # bound inside a helper function: its local
        return True
    dg = n.get("digest") or {}
    v = dg.get("value")
    return dg.get("type") == "scalar" and isinstance(v, str) and len(v) < 300 and bool(re.match(r"^(\.{1,2}|~|/|[A-Za-z]:\\)?([^\s]*[\\/][^\s]*|\.)$", v))


def _ar_through(up, within, keep, k):
    """The nearest values in `keep` that `k` was made from, walking through the others of `within`. No recursion."""
    found, seen, stack = set(), set(), list(up.get(k, ()))
    while stack:
        a = stack.pop()
        if a in seen or a not in within:
            continue
        seen.add(a)
        if a in keep:
            found.add(a)
        else:
            stack.extend(up.get(a, ()))
    return found


def _ar_synthetic(st, NN, n, aid, stage):
    """A box that is no single value: the settings that the same values read, or one line that makes several values."""
    names = [NN[m]["name"] for m in n["members"]]
    if n["kind"] == "group":
        parts = []
        for m in n["members"]:
            d = NN[m]
            hist = next((x["history"] for x in st["decisions"] if x["name"] == d["name"]), [])
            why = (hist[-1].get("why") if hist else None) or d.get("doc")
            parts.append("%s = %s%s." % (d["name"], _ar_short(d.get("value"), 120), (" (%s)" % _ar_short(why, 160)) if why else ""))
        return {"id": aid, "type": "external", "icon": "flag", "label": "Settings", "sublabel": _ar_short(", ".join(names), 28), "stage": stage,
                "tag": "%d constants" % len(names), "explanation": ("Settings the script fixes, recorded as decisions: " + " ".join(parts))[:1200]}
    return {"id": aid, "type": "messagebus", "label": "One pass" if n["loop"] else _ar_short(n["name"].capitalize(), 24),
            "sublabel": "the loop on %s" % n["name"] if n["loop"] else _ar_short("makes " + ", ".join(names), 28), "stage": stage,
            "explanation": ("Not a value: %s of the script%s makes %s together, each from the same inputs."
                            % (n["name"], (" (%s)" % _ar_short(n["first"], 80)) if n["first"] else "", ", ".join(names)))[:1200]}


def _ar_lineage(st, target):
    """The data-flow draft for one result, and what was left out of it."""
    N = st["nodes"]
    up = {k: [i["key"] for i in (n.get("inputs") or []) if isinstance(i, dict) and i.get("key") in N and N[i["key"]].get("kind") != "count"]
          for k, n in N.items()}
    args = {(i["key"], k): i.get("arg") for k, n in N.items() for i in (n.get("inputs") or []) if isinstance(i, dict) and i.get("key")}
    A, todo = {target["key"]}, [target["key"]]
    while todo:
        for a in up[todo.pop()]:
            if a not in A:
                A.add(a)
                todo.append(a)
    rank = {k: i for i, k in enumerate(st["order"])}
    last = {}
    for k in A:
        if rank.get(k, 0) >= rank.get(last.get(N[k]["name"]), -1):
            last[N[k]["name"]] = k
    # plumbing a reader does not name: a local inside a helper function, a path held in a constant, and an earlier
    # binding of a name the script binds again; the arrows run through them
    home = (target.get("obs") or {}).get("scope")
    plumb = {k for k in A if k != target["key"] and _ar_plumbing(N[k], last.get(N[k]["name"]) != k, home)}
    C = A - plumb
    up = {k: _ar_through(up, A, C, k) for k in C}
    A = C
    NN = dict(N)
    # settings read by the same values are one box, and values one line makes from the same inputs hang off one box
    # for that line: a loop that sums three totals from five inputs draws eight arrows, not fifteen
    readers = {}
    for b_ in A:
        for a_ in up[b_]:
            if N[a_].get("kind") == "decision":
                readers.setdefault(a_, set()).add(b_)
    groups = {}
    for d, rs in readers.items():
        groups.setdefault(frozenset(rs), []).append(d)
    for gi, (rs, ds) in enumerate(sorted(groups.items(), key=lambda kv: min(rank.get(d, 0) for d in kv[1]))):
        if len(ds) < 2:
            continue
        ds = sorted(ds, key=lambda d: rank.get(d, 0))
        g = "group:%d" % gi
        NN[g] = {"key": g, "name": "Settings", "kind": "group", "members": ds}
        for b_ in rs:
            up[b_] = (up[b_] - set(ds)) | {g}
        up[g], A = set(), (A - set(ds)) | {g}
    lines = {}
    for k in A:
        o = N[k].get("obs") if k in N else None
        if o and o.get("line") and k != target["key"] and len(up[k]) >= 2:
            lines.setdefault((o.get("scope"), o["line"], frozenset(up[k])), []).append(k)
    for (scope, line, ins), ks in sorted(lines.items(), key=lambda kv: kv[0][1]):
        if len(ks) < 2:
            continue
        h = "line:%s:%d" % (scope, line)
        first = (N[ks[0]].get("src") or "").strip().split("\n")[0]
        NN[h] = {"key": h, "name": "line %d" % line, "kind": "hub", "members": sorted(ks, key=lambda k: rank.get(k, 0)),
                 "loop": first.startswith(("for ", "while ", "async for ")), "first": first}
        up[h] = set(ins)
        for k in ks:
            up[k] = {h}
        A = A | {h}
    for k in list(A):
        rank.setdefault(k, min([rank.get(m, 0) for m in NN[k].get("members", ())] or [0]) - 0.5)
    depth, wait = {}, {k: len(up[k]) for k in A}
    down = {}
    for b in A:
        for a in up[b]:
            down.setdefault(a, []).append(b)
    ready = sorted(k for k in A if not wait[k])
    while ready:  # longest path from a source, in topological order: no recursion, however long the chain
        k = ready.pop()
        depth[k] = 1 + max([depth[a] for a in up[k]] or [-1])
        if (NN[k].get("obs") or {}).get("how") == "wrote" and len(up[k]) == 1:
            depth[k] -= 1  # a written file sits beside the value it writes
        for b in down.get(k, ()):
            wait[b] -= 1
            if not wait[b]:
                ready.append(b)

    def dep(k):
        return depth.get(k, 0)

    D = max(dep(k) for k in A)
    main, walk = {target["key"]}, [target["key"]]
    while walk:  # the main path: back from the result, through the deepest input each time (ties: all of them)
        b = walk.pop()
        top = max([dep(a) for a in up[b]] or [0])
        for a in up[b]:
            if dep(a) == top and a not in main:
                main.add(a)
                walk.append(a)
    stage = {k: (dep(k) if D < _AR_STAGES else round(dep(k) * (_AR_STAGES - 1) / D)) for k in A}
    below = {k: len(down.get(k, ())) for k in A}

    def worth(k):
        n = NN[k]
        return (k == target["key"], k in main, n.get("kind") in ("ref", "decision", "group", "hub") or bool(n.get("protected")), below[k], rank.get(k, 0))

    keep = set()
    for s in sorted(set(stage.values())):
        keep |= set(sorted((k for k in A if stage[k] == s), key=worth, reverse=True)[:_AR_ROWS])
    dropped = sorted(A - keep, key=lambda k: rank.get(k, 0))

    def kept_up(k, _seen):
        return _ar_through(up, A, keep, k)

    E = {(a, b) for b in keep for a in kept_up(b, set())}
    succ = {}
    for a, b in E:
        succ.setdefault(a, set()).add(b)

    def implied(a, b):  # b is reached from a through another kept value: the direct arrow says nothing more
        stack, seen = [x for x in succ.get(a, ()) if x != b], set()
        while stack:
            x = stack.pop()
            if x == b:
                return True
            if x not in seen:
                seen.add(x)
                stack.extend(succ.get(x, ()))
        return False

    E = sorted((a, b) for a, b in E if not implied(a, b))
    order = sorted(keep, key=lambda k: (stage[k], rank.get(k, 0)))
    ids = _ar_ids([(k, NN[k]["name"]) for k in order])
    budgets = {k for b in st["counts"].get("budgets") or [] for k in [b.get("key")] if k}
    nodes = []
    for k in order:
        n = NN[k]
        held = k in budgets or bool(n.get("protected"))
        kind = n.get("kind")
        typ = ("frontend" if k == target["key"] else "database" if kind == "ref" or (n.get("obs") or {}).get("how") == "wrote"
               else "external" if kind == "decision" else "security" if held else "backend")
        if kind in ("group", "hub"):
            nodes.append(_ar_synthetic(st, NN, n, ids[k], stage[k]))
            continue
        why = []
        if n.get("doc"):
            why.append("The script says: %s" % _ar_short(n["doc"], 300))
        if kind == "decision":
            hist = next((d["history"] for d in st["decisions"] if d["name"] == n["name"]), [])
            why.append("A setting: %s." % _ar_short(n.get("value"), 200))
            if hist and hist[-1].get("why"):
                why.append("Why: %s" % _ar_short(hist[-1]["why"], 300))
            if len(hist) > 1:
                why.append("Revised %d times." % (len(hist) - 1))
        elif kind == "ref":
            why.append("An input file: %s, fingerprint %s; wf reads it again on every run and notices a change."
                       % (_ar_short(n.get("location") or n["name"], 200), _ar_short(n.get("fingerprint"), 30)))
        else:
            why.append("Recorded value: %s." % _ar_short(((n.get("digest") or {}).get("value") if (n.get("digest") or {}).get("type") != "table"
                                                           else _ar_value(n)), 300))
        line = (n.get("obs") or {}).get("line")
        how = ("made on line %d" % line) if line else ("made by %s" % n["fn"]) if n.get("fn") and kind == "step" else ""
        if how or n.get("first_run"):
            why.append(("%s, first in run %s." % (how, n.get("first_run"))).lstrip(", ").capitalize() if how else "First in run %s." % n.get("first_run"))
        if held:
            why.append("Held-out data: wf counts each use.")
        checks = [c["name"] for c in st["checks"] if k in (c.get("on") or [])]
        if checks:
            why.append("Checks on it: %s." % ", ".join(checks))
        node = {"id": ids[k], "type": typ, "label": _ar_short(n["name"], 24), "sublabel": _ar_value(n), "stage": stage[k],
                "explanation": " ".join(why)[:1200]}
        if kind == "decision":
            node["icon"] = "flag"
        if held:
            node["tag"] = "held out"
        if k == target["key"] or k in main and kind == "step" and stage[k] == max(stage.values()):
            node["emphasis"] = True
        nodes.append(node)
    flows = []
    for a, b in E:
        label = (NN[b]["name"] if NN[a].get("kind") == "hub" else ", ".join(NN[m]["name"] for m in NN[a]["members"]) if NN[a].get("kind") == "group"
                 else args.get((a, b)) or NN[a]["name"])
        f = {"id": "f-%s-%s" % (ids[a], ids[b]), "from": ids[a], "to": ids[b], "label": _ar_short(label, _AR_LABEL),
             "variant": "emphasis" if a in main and b in main else "dashed" if NN[a].get("kind") in ("decision", "group") else "default"}
        sample = _ar_sample(NN[a])
        if sample is not None:
            f["payload"] = {"summary": _ar_short("%s: %s" % (NN[a]["name"], _ar_value(NN[a])), 240), "sample": sample}
        flows.append(f)
    S = sorted(set(stage.values()))
    labels = {s: "Step %d" % (i + 1) for i, s in enumerate(S)}
    for s in S:
        kinds = {{"group": "decision"}.get(NN[k].get("kind"), NN[k].get("kind")) for k in keep if stage[k] == s}
        if s == S[0]:
            labels[s] = "Files and settings" if kinds <= {"ref", "decision"} and len(kinds) == 2 else "Files" if kinds == {"ref"} else "Settings" if kinds == {"decision"} else "Inputs"
    labels[S[-1]] = "Result"
    remap = {s: i for i, s in enumerate(S)}
    for node in nodes:
        node["stage"] = remap[node["stage"]]
    tv = _ar_short(((target.get("digest") or {}).get("value")), 200) if (target.get("digest") or {}).get("type") != "table" else _ar_value(target)
    cards = [{"dot": "emerald", "title": "The result", "items": ["%s: %s" % (_ar_short(target["name"], 40), tv)]}]
    chosen = [NN[m] for k in order for m in (NN[k]["members"] if NN[k].get("kind") == "group" else [k]) if NN[m].get("kind") == "decision"]
    if chosen:
        cards.append({"dot": "amber", "title": "What was chosen", "items": ["%s = %s" % (_ar_short(n["name"], 30), _ar_short(n.get("value"), 60)) for n in chosen[:5]]})
    runs = st["runs"]
    real = lambda ks: sum(len(NN[k]["members"]) if NN[k].get("kind") == "group" else 0 if NN[k].get("kind") == "hub" else 1 for k in ks)
    record = ["Drawn by wf from its ledger: %d of the %d values behind %s" % (real(keep), real(A), _ar_short(target["name"], 30)),
              "%s recorded; the last is run %s" % (_ar_n(len(runs), "run"), runs[-1]["run"] if runs else "-")]
    if dropped:
        record.append("Not drawn: %s" % _ar_short(", ".join(NN[k]["name"] for k in dropped), 200))
    cards.append({"dot": "slate", "title": "Where this came from", "items": record})
    meta = {"title": _ar_short("Where %s came from" % target["name"], 80), "locale": "en", "output": "lineage.html",
            "quality_profile": "showcase", "feedback_links": False,
            "legend": {"entries": {"default": {"label": "Value passed on"}, "emphasis": {"label": "Main path"},
                                   "dashed": {"label": "Setting read"}, "database": {"label": "File"}}}}
    path_ids = [ids[k] for k in order if k in main]
    if len(path_ids) >= 2:
        meta["views"] = [{"id": "main-path", "label": "Main path", "focus": path_ids, "note": "The longest chain of values that leads to the result."}]
    doc = {"schema_version": 1, "diagram_type": "dataflow", "meta": meta, "stages": [{"label": labels[s]} for s in S],
           "nodes": nodes, "flows": flows, "cards": cards}
    return doc, real(A), dropped


def _ar_timeline(st, title):
    """The runs on a clock, from the time stamps the ledger keeps."""
    ts = {e["seq"]: e["ts"] for e in st["events"] if e.get("ts") is not None and e.get("seq") is not None}
    if not ts:
        return None
    keys = sorted(ts)

    def at(seq):
        prior = [s for s in keys if s <= (seq or 0)]
        t = ts[prior[-1]] if prior else ts[keys[0]]
        return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % int((t % 1) * 1000)

    def eid(*parts):
        return re.sub(r"[^A-Za-z0-9_-]+", "_", "_".join(str(p) for p in parts))[:60]

    ev, runs = [], st["runs"][-30:]
    for r in runs:
        cold = bool(r.get("cold"))
        ev.append({"id": eid("run", r["run"]), "at": at(r.get("start")), "lane": "runs", "kind": "alert" if r.get("blocked") else "default",
                   "title": "Run %s%s" % (r["run"], ", cold" if cold else ""),
                   "detail": ("%s values recomputed and compared" % r.get("n_verified") if cold else "%s computed, %s reused" % (r.get("n_exec"), r.get("n_cached")))
                   + (". Blocked by %s" % ", ".join(map(str, r["blocked"])) if r.get("blocked") else "")})
    for c in st["checks"]:
        was = None
        for i, h in enumerate(c.get("history") or []):
            ok = bool(h.get("ok"))
            if (not ok and was is not False) or (ok and was is False):
                ev.append({"id": eid("chk", c["name"], i), "at": at(h.get("seq")), "lane": "checks", "kind": "recovery" if ok else "alert",
                           "title": _ar_short(c["name"], 22), "detail": _ar_short("%s: %s" % ("passes" if ok else "fails", h.get("detail") or ""), 140)})
            was = ok
    for d in st["decisions"]:
        for i, h in enumerate(d.get("history") or []):
            ev.append({"id": eid("dec", d["name"], i), "at": at(h.get("seq")), "lane": "decisions", "kind": "change",
                       "title": _ar_short(d["name"], 22), "detail": _ar_short("%s: %s" % ("revised" if h.get("revises") else "decided", h.get("why") or h.get("value")), 160)})
    for c in st["claims"]:
        if c.get("live"):
            ev.append({"id": eid("claim", c["name"]), "at": at(c.get("first_seq") or c.get("seq")), "lane": "claims", "kind": "action",
                       "title": _ar_short(c["name"], 22), "detail": _ar_short(c.get("text") or "", 200)})
    ev.sort(key=lambda e: e["at"])
    lanes = [l for l in (("runs", "Runs"), ("checks", "Checks"), ("decisions", "Decisions"), ("claims", "Claims")) if any(e["lane"] == l[0] for e in ev)]
    return {"schema_version": 1, "diagram_type": "timeline",
            "meta": {"title": _ar_short(title, 80), "locale": "en", "output": "runs.html", "quality_profile": "showcase",
                     "feedback_links": False, "evidence": "observed", "timezone": "UTC"},
            "lanes": [{"id": a, "label": b} for a, b in lanes], "events": ev}


def _ar_answer(st, script, target, claim, lineage, timeline):
    """The answer page's draft: archify's Markdown (references/explainer-authoring.md), conclusion first."""
    notes = st.get("notes") or {}
    question = notes.get("script") or st["meta"].get("title") or ""
    if not question or question == os.path.basename(script):
        question = "What does %s find?" % os.path.basename(script)
    claims = [c for c in st["claims"] if c.get("live")]
    first = claim or (claims[0] if claims else None)
    if first:
        conclusion = _ar_prose(first.get("text") or "")
    else:
        tv = (target.get("digest") or {})
        conclusion = "The result `%s` is %s." % (target["name"], _ar_prose(tv.get("value") if tv.get("type") != "table" else _ar_value(target), 300))
    runs = st["runs"]
    L = ["# %s {#answer}" % _ar_prose(question, 160).rstrip("."), "", conclusion, ""]
    reasons = [c for c in claims if c is not first][:4]
    for c in reasons:
        L.append("- %s" % _ar_prose(c.get("text") or "", 300))
    if reasons:
        L.append("")
    last = runs[-1] if runs else {}
    day = datetime.datetime.fromtimestamp(last.get("ts") or time.time(), datetime.timezone.utc).strftime("%Y-%m-%d")
    L += ['@answer scope="Recorded by wf · %s · last run %s"' % (_ar_n(len(runs), "run"), last.get("run", "-")), "@meta locale=en",
          '@source ledger title="wf ledger of %s: %d events in %d runs, %s"' % (os.path.basename(script).replace('"', "'"), len(st["events"]), len(runs), day), ""]
    if lineage:
        L += ["## How was `%s` made? {#lineage}" % target["name"], "",
              "Each box is a value the ledger holds, with the values it was made from.[](source:ledger)", "",
              '@diagram dataflow id=lineage-flow source=lineage.dataflow.json title="%s"' % lineage["meta"]["title"].replace('"', "'"), ""]
    if timeline:
        blocked = [r for r in runs if r.get("blocked")]
        L += ["## What happened on the way? {#history}", "",
              ("%d of the %d runs were stopped by a blocking check." % (len(blocked), len(runs))) if blocked else "Every run, check and decision, in the order the ledger timed them.", "",
              '@diagram timeline id=run-history source=runs.timeline.json title="%s"' % timeline["meta"]["title"].replace('"', "'"), ""]
    if st["checks"]:
        ok = [c for c in st["checks"] if c.get("ok")]
        L += ["## Which checks hold now? {#checks}", "", "%d of %d checks pass." % (len(ok), len(st["checks"])), "",
              "| Check | What the record says |", "| --- | --- |"]
        for c in sorted(st["checks"], key=lambda c: (bool(c.get("ok")), not c.get("blocking"))):
            L.append("| %s%s | %s%s |" % (_ar_prose(c["name"].replace("_", " "), 80), ", blocking" if c.get("blocking") else "",
                                         _ar_prose(c.get("detail") or ("passes" if c.get("ok") else "fails"), 200), "" if c.get("ok") else " {caution:Flag}"))
        L.append("")
    if st["decisions"]:
        L += ["## What was decided, and why? {#decisions}", "", "| Decision | Value | Reason given |", "| --- | --- | --- |"]
        for d in st["decisions"]:
            for h in (d.get("history") or [])[-3:]:
                L.append("| `%s`, run %s | %s%s | %s |" % (d["name"], h.get("run"), _ar_prose(h.get("value"), 120), " {caution:Revised}" if h.get("revises") else "",
                                                          _ar_prose(h.get("why") or "not given", 240)))
        L.append("")
    name = os.path.basename(script)
    L += ["## How can I check this page? {#verify}", "",
          "- [ ] Run `python wf.py verify %s`. It reruns the script in a scratch copy of the folder and compares every result with the record." % name,
          "- [ ] Run `python wf.py why %s %s` to see where the number came from." % (name, first["name"] if first else target["name"]),
          "- [ ] Open `monitor.html` for the whole graph of the analysis.", ""]
    return "\n".join(L)


def _ar_find():
    """archify's command line, where its own installer puts it, or None. ARCHIFY may name archify.mjs or its folder."""
    for p in [os.environ.get("ARCHIFY")] + [os.path.expanduser(x) for x in _AR_PLACES]:
        if not p:
            continue
        for f in (p, os.path.join(p, "bin", "archify.mjs")):
            if os.path.isfile(f) and f.endswith(".mjs"):
                return f
    return None


@command("archify", "write drafts for archify (https://archify.si): a lineage diagram of one result, a timeline of the "
                    "runs and a one-page answer, read from the ledger; archify turns them into checked pages",
         arg("script"), arg("--target", help="a claim or a result's name (default: the analysis's answer)"),
         arg("-o", "--out", help="the folder to write (default: .archify/wf-<script>-<time>/ beside the script)"),
         arg("--lite", action="store_true", help="also draw them as offline pages with wf's lite renderer (a fallback; archify is recommended)"))
def cmd_archify(a):
    path = os.path.abspath(a.script)
    if not os.path.exists(os.path.join(os.path.dirname(path), ".wf", "ledger.jsonl")):
        print("wf archify: no record beside %s; run it with wf first" % tty(a.script, 200), file=sys.stderr)
        return 1
    st = load_state(path)
    target, claim = _ar_target(st, a.target)
    if target is None:
        print("wf archify: no claim or current result named %s" % tty(a.target or "", 120), file=sys.stderr)
        return 1
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", os.path.splitext(os.path.basename(path))[0]) or "script"
    out = os.path.abspath(a.out) if a.out else os.path.join(os.path.dirname(path), ".archify",
                                                            "wf-%s-%s" % (stem, time.strftime("%Y%m%d-%H%M%S")))
    os.makedirs(out, exist_ok=True)
    lineage, total, dropped = _ar_lineage(st, target)
    if len(lineage["nodes"]) < 2:
        lineage = None
    q = (st.get("notes") or {}).get("script") or st["meta"].get("title") or os.path.basename(path)
    timeline = _ar_timeline(st, "%s of %s" % (_ar_n(len(st["runs"]), "run"), os.path.basename(path)) if q == os.path.basename(path) else q)
    wrote = []
    for name, doc in (("lineage.dataflow.json", lineage), ("runs.timeline.json", timeline)):
        if doc:
            with open(os.path.join(out, name), "w", encoding="utf-8", errors="backslashreplace") as f:
                json.dump(doc, f, indent=1, ensure_ascii=False)
            wrote.append(name)
    with open(os.path.join(out, "answer.archify.md"), "w", encoding="utf-8", errors="backslashreplace") as f:
        f.write(_ar_answer(st, path, target, claim, lineage, timeline))
    wrote.append("answer.archify.md")
    print("wf archify: %d drafts in %s" % (len(wrote), tty(os.path.relpath(out), 200)))
    if lineage:
        print("  lineage.dataflow.json  where %s came from: %d boxes for its %d values, %d stages%s"
              % (tty(target["name"], 60), len(lineage["nodes"]), total, len(lineage["stages"]), "; not drawn: %d" % len(dropped) if dropped else ""))
    else:
        print("  no lineage: %s has nothing recorded before it" % tty(target["name"], 60))
    if timeline:
        print("  runs.timeline.json     %s, %s" % (_ar_n(len(st["runs"][-30:]), "run"), _ar_n(len(timeline["events"]), "event")))
    print("  answer.archify.md      the answer page: its first paragraph is the conclusion; write it for the reader")
    exe = _ar_find()
    node = exe or "<archify>/bin/archify.mjs"
    print("finish them with archify, in that folder (its own skill says how to repair a draft it refuses):")
    for kind, src, page in (("dataflow", "lineage.dataflow.json", "lineage.html"), ("timeline", "runs.timeline.json", "runs.html"),
                            ("explainer", "answer.archify.md", "answer.html")):
        if src in wrote:
            print("  node %s finalize %s %s %s%s --json" % (tty(node, 200), kind, src, page, " --quality showcase" if kind != "explainer" else ""))
    if not exe:
        print("archify is not installed: npx -y skills@latest add https://archify.si --skill archify --agent claude-code --global --yes"
              " (or set ARCHIFY to its archify.mjs)%s" % ("" if a.lite else "; or --lite for wf's own offline fallback pages"))
    if a.lite:
        print("wf lite: drawn without archify, in the same folder:")
        return lite_report(lite_folder(out), out)
    return 0

"""Derived state: a pure function of the ledger events plus the current script's cells (I1).

derive() is the executable reference for section 4.6 of the plan and for contracts/README.md
(membership, lineage, the order rule, decisions, checks, claims, counts). It reads the events once;
membership (_Membership, _slot) is defined in ledger.py, where the kernel also keeps it incrementally.
"""
import json

from .base import tty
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
    elsewhere = getattr(events, "elsewhere", frozenset())  # seq numbers of other scripts' runs (events_of)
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
        elif ((prev is None and s != 1) or (prev is not None and s > prev + 1)) and \
                not (elsewhere and all(x in elsewhere for x in range((prev or 0) + 1, s))):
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


class _OwnEvents(list):
    """The events of one script's record (events_of), with the seq numbers that belong to other scripts' runs: they
    are elsewhere in the ledger, not missing from it."""
    elsewhere = frozenset()


def events_of(events, script):
    """The events that make the record of one script. A ledger belongs to its folder. A plain script is recorded from
    outside, so one folder can hold the runs of several, and each one's record is made of its own runs (S91): when
    the latest run of `script` is an observed one and the ledger holds runs of other scripts, their runs are left
    out. What is written between runs (a review, a repair) stays with every script. In every other case all events
    are returned: one ledger, one analysis."""
    starts = [e for e in events if isinstance(e, dict) and e.get("t") == "run_start"]
    mine = [e for e in starts if e.get("script") == script]
    if not mine or mine[-1].get("observed") is not True or len(mine) == len(starts):
        return events
    out, other, gone = _OwnEvents(), False, set()
    for e in events:
        t = e.get("t") if isinstance(e, dict) else None
        if t == "run_start":
            other = e.get("script") != script
        if not other or t in ("review", "repair"):
            out.append(e)
        elif isinstance(e.get("seq"), int):
            gone.add(e["seq"])
        if t == "run_end":
            other = False
    out.elsewhere = frozenset(gone)
    return out


def derive(events, cells=None):
    events, integrity, _refuse = _sane_events(events)
    runs, nodes, order = [], {}, []
    touched, last_cell, occ_last, var_last, cur = {}, {}, {}, {}, None
    decide_ev, check_ev, claim_ev, review_ev, peeks, look_out, light = [], [], [], [], {}, {}, []
    last_start = None
    said = {}  # the author's notes as the script last held them (S103): the latest run_end that carries any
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
            if e.get("observed"):  # a plain script, recorded from outside: its reruns compare every result
                cur.update(observed=True, n_differ=0, script_sha=e.get("script_sha"))
            runs.append(cur)
            last_start = pos
        elif t == "run_end" and cur:
            cur.update(end=e["seq"], status=e["status"], blocked=e.get("blocked") or [],
                       title=e.get("title"), note=e.get("note"))
            if isinstance(e.get("notes"), dict):
                said = e["notes"]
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
                    if not e["ok"] and "n_differ" in cur:
                        cur["n_differ"] += 1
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
                        if isinstance(e.get("obs"), dict):  # an observed result: how it came to be, and where
                            n["obs"] = e["obs"]
                    elif t == "decide":
                        n.update(kind="decision", value=_bigs(e.get("value")), why=e.get("why"), status="ok",
                                 evidence=e.get("evidence") or [], revises=e.get("revises"), overridden=bool(e.get("overridden")))
                    elif t == "ref":
                        n.update(kind="ref", status="ok", location=e.get("location", ""), fingerprint=e.get("fingerprint", ""))
                        if isinstance(e.get("obs"), dict):  # a file a call was handed and python did not open
                            n["obs"] = e["obs"]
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

    notes = {"script": said.get("script") if isinstance(said.get("script"), str) else "",
             "fns": {a: b for a, b in (said.get("fns") or {}).items() if isinstance(b, str)} if isinstance(said.get("fns"), dict) else {},
             "names": {a: b for a, b in (said.get("names") or {}).items() if isinstance(b, str)} if isinstance(said.get("names"), dict) else {}}
    for k, n in nodes.items():
        n["touch"] = touched.get(k, [])
        n["current"] = mem.current(k)
        if n["kind"] == "step":  # what the script says this value is: the comment on it, else its function's docstring
            o = n.get("obs") if isinstance(n.get("obs"), dict) else {}
            doc = notes["names"].get(n["name"]) or notes["fns"].get(n.get("fn")) or notes["fns"].get(o.get("scope"))
            if doc:
                n["doc"] = doc
        elif n["kind"] == "decision" and n["current"] and notes["names"].get(n["name"]):
            n["why"] = notes["names"][n["name"]]  # a setting's comment as it reads now, not as first recorded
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
        if notes["names"].get(e["name"]) and d["history"] and d["history"][-1]["key"] == e["key"]:
            d["history"][-1]["why"] = notes["names"][e["name"]]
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
            "events": light, "summary": summ, "frozen": frozen, "integrity": integrity, "notes": notes}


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


def submit_verdict(st, events):
    """What `wf submit` decides, as (ok, line, refused): the last run ended ok, no live blocking check fails, and
    recheck refuses nothing. One function, so the last line of `wf exec`, `wf submit` and `wf brief` cannot disagree
    (contracts section 19)."""
    bad = sorted(c["name"] for c in st["checks"] if c.get("live") and c["blocking"] and not c["ok"])
    refused = recheck(st, events)
    status = st["meta"]["status"]
    why = (["last run %s" % status] if status != "ok" else []) + \
        (["blocking checks failing: " + ", ".join(tty(b, 80) for b in bad)] if bad else []) + \
        (["the ledger disagrees with itself"] if refused and not bad else [])
    if why:
        return False, "not submittable: " + "; ".join(why), refused
    return True, "submittable: last run ok, no blocking check failing", refused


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

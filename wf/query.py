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
from .core import render_claim, typed_numbers, view_of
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
    if a.get("out") == b.get("out"):
        return ["identical"]
    x, y = (_summ(da) if da else ""), (_summ(db) if db else "")  # a number or a short list is said, not only flagged
    if da.get("type") in ("scalar", "list") and db.get("type") in ("scalar", "list") and x != y and len(x) + len(y) <= 120:
        return ["%s -> %s" % (_qs(x, 60), _qs(y, 60))]
    if da.get("type") == "file" and db.get("type") == "file":  # a written file: its first line that differs, if kept
        ha, hb = da.get("head") or [], db.get("head") or []
        for i in range(max(len(ha), len(hb))):
            u, w = ha[i] if i < len(ha) else "", hb[i] if i < len(hb) else ""
            if u != w:
                return ["line %d: %s -> %s" % (i + 1, _qs(u, 70), _qs(w, 70))]
        bits = ["%s %s -> %s" % (k, format(da[k], ","), format(db[k], ",")) for k in ("lines", "bytes")
                if isinstance(da.get(k), int) and isinstance(db.get(k), int) and da[k] != db[k]]
        return bits[:limit] or ["the same size, other content" + (" after line %d" % len(ha) if ha else "")]
    return ["output changed"]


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
    o = n.get("obs")
    if isinstance(o, dict):  # an observed result (contracts section 20): the statement that made it, where it stands
        src = " ".join(str(n.get("src") or "").split())
        at = " (line %d)" % o["line"] if isinstance(o.get("line"), int) else ""
        if o.get("how") == "wrote":
            return "%s, written by%s: %s" % (_qn(n["name"]), at, _qd(src[:160]) or "the script")
        if o.get("how") == "seen" or not src:
            return "%s, as the script found it%s" % (_qn(n["name"]), at)
        return "%s%s" % (_qd(src[:200]), at)
    args = ["%s=%s" % (_qn(i["arg"]), _qn(nodes[i["key"]]["name"])) for i in n.get("inputs") or [] if i["key"] in nodes]
    args += ["%s=%s" % (_qn(k), _q_val(v, 30)) for k, v in (n.get("params") or {}).items()]
    return "%s = %s(%s)" % (_qn(n["name"]), _qn(n.get("fn") or "fn"), ", ".join(args))


def _q_revision_pairs(ix, old, new):
    """Results computed with the old value of a decision, each beside its version computed with the new one."""
    nodes, pairs, last = ix.nodes, [], {}
    for k in sorted(ix.desc(old["key"]), key=lambda k: nodes[k]["first_seq"]):
        x = nodes[k]
        if x["kind"] == "step" and new["key"] not in ix.anc(k):
            last[(x["name"], x.get("occ", 0))] = x  # the version just before the revision: an earlier one of the
    for x in sorted(last.values(), key=lambda x: x["first_seq"]):  # same name changed for another reason (S90)
        ys = [y for y in ix.versions(x["name"]) if new["key"] in ix.anc(y["key"])]
        y = next((y for y in ys if y.get("occ", 0) == x.get("occ", 0)), ys[0] if ys else None)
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
    if isinstance(n.get("obs"), dict):  # a plain script protects nothing by a verb: the order rule has nothing to say
        return []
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
    try:  # what the author typed into the text: labelled for the reader, whatever the run printed (S73)
        typed = typed_numbers(o.get("template") or "")
    except ValueError:
        typed = []
    if typed:
        L.append("  %s  <- typed in the template, not filled from a result" % _qs(", ".join(typed), 120))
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
    if n.get("doc"):  # the script's own words about it (S103): a note, not a recorded fact
        L.append("note: " + _qs(n["doc"], 300))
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
    L += _q_order(n)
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

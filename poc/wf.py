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

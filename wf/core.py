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

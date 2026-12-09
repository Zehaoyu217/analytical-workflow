"""The kernel: the verbs, the cache, and the runner that executes a script cell by cell."""
import ast, contextlib, copy, functools, hashlib, inspect, io, itertools, json, linecache, os, pickle, platform, re, \
    shutil, string, sys, tempfile, textwrap, time, traceback, types, warnings

from .base import CONTROL_KW, VERBS, VERSION, WfError, _parse_sets, arg, command, tty
from .cells import call_targets, read_script, script_cells, script_is_plain, split_cells, static_plan
from .core import (_SERIALIZERS, _canon, _j, _key, _ser_for, _ser_label, _sha, chash, digest, file_fingerprint, override_like,
                   own_words, plain_values, register_digester, register_serializer, render_claim, restated_field, seed_all, seed_from,
                   pred_error, type_in, typed_numbers, wants_seed,
                   verdict, view_of)
from .derive import _anc_closure, _family, _summ, events_of, submit_verdict
from .island import js_json, load_state
from .ledger import (CHECK_KINDS, CLAIM_KINDS, EVENT_TYPES, NO_RESULT, S, LockBusy, _ledger_close, _cpath, _lock_take,
                     _log, _open, _lock_drop)
from .monitor import view
from .observe import observe_report, observe_run
from .query import _q_effect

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


@functools.lru_cache(maxsize=4096)
def _undoc(src):
    """A function's source without the docstrings in it, as its key holds it (S106): a docstring says what the code is
    for and changes nothing it computes, so rewording one recomputes nothing. Only whole lines are taken out, and only
    where code follows, so the text of a function that has no docstring is the text it always was. Cached by text: a
    long analysis calls a few functions many times, and each parse costs (S25)."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return src
    lines, drop = src.split("\n"), set()
    for n in ast.walk(tree):
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) or len(n.body) < 2:
            continue
        d = n.body[0]
        if isinstance(d, ast.Expr) and isinstance(d.value, ast.Constant) and isinstance(d.value.value, str) \
                and d.end_lineno is not None and d.end_lineno <= len(lines):
            a, b = d.lineno - 1, d.end_lineno - 1
            if not lines[a].encode("utf-8")[:d.col_offset].strip() and not lines[b].encode("utf-8")[d.end_col_offset:].strip():
                drop.update(range(a, b + 1))
    return "\n".join(l for i, l in enumerate(lines) if i not in drop) if drop else src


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
    """Add mod:<name> = hash of a module's source to a fingerprint, and the modules of that kind it reaches: a local
    module, and a module outside the script's folder that is neither standard library nor an installed package (a
    helper kept in a skill's folder). That one gets a warning only when its source cannot be read."""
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
            try:  # a helper kept elsewhere is the analysis's own code too: an edit to it recomputes what used it
                with open(f[:-1] if f.endswith(".pyc") else f, "rb") as fh:
                    hit = ("mod:" + name, hashlib.sha256(fh.read()).hexdigest()[:32])
            except OSError:
                hit = ("warn", "module %s (%s) is outside the script's folder and its source could not be read, so "
                               "edits to it are not seen" % (name, f))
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
    own = str(code.co_filename).startswith("<wf-cell") or _is_local_file(code.co_filename)
    seen[id(fn)] = [qual, _undoc(_fn_src(fn)) if own else _fn_src(fn)]
    if not own:
        return seen, warn, hs  # a library function: its source as it is; its package's version is recorded per run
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
    given = {} if name is None or name == "" else {"name": str(name)}
    name = given.get("name") or _fn_name(fn)
    seed = None if seed is None else _int_arg(seed, "seed", name)
    if seed is not None:
        given["seed"] = seed
    own = own_words(fn, len(args), given)  # a word the function itself takes reaches it too (S76), and is in the key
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
    k_spec = [[k, spec(v, k)] for k, v in sorted({**params, **own}.items())]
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
    lits.update(own)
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
        kvals.update(own)
        if wants_seed(fn, len(args), kvals):  # a required seed parameter gets the step's seed, given or derived (S83)
            kvals["seed"] = eff_seed
        seed_all(eff_seed)
        t0 = time.time()
        try:
            with warnings.catch_warnings(record=True) as caught, contextlib.redirect_stdout(buf):
                warnings.simplefilter("always")
                out = fn(*vals, **kvals)
        except BaseException as ex:  # KeyboardInterrupt and SystemExit too: the step failed, the run ends in error
            at = _user_frame(ex.__traceback__)
            err = "%s: %s" % (type(ex).__name__, ex) + (" (at %s)" % at if at else "")
            if isinstance(ex, TypeError):  # a parameter called like one of step()'s own words did not get its value
                try:
                    mine = sorted(p for p in inspect.signature(fn).parameters
                                  if p in CONTROL_KW and p not in own and "'%s'" % p in str(ex))
                except (TypeError, ValueError):
                    mine = []
                pas = [p for p in mine if p in ("name", "seed")]
                kept = [p for p in mine if p not in pas]
                if pas:
                    err += "; give %s to step() and the function receives it too" % " and ".join(p + "=" for p in pas)
                if kept:
                    err += "; step() keeps %s for itself, so the function's parameter of that name never gets a value: " \
                           "rename the parameter" % ", ".join(kept)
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
        if v != "identical":  # the head line counts the identical ones: a line each only for what needs a look
            moved = "; ".join(_q_effect({"kind": "step", "digest": first["digest"], "out": first["out"]},
                                        {"kind": "step", "digest": dg, "out": oh}, 3)) if v == "differs" else ""
            S.say.append("  %s %-18s %s" % ("=" if ok else "!", tty(name, 60), v if ok else
                                            "DIFFERS from the recorded result (recorded -> now: %s; %s)"
                                            % (moved, _pkg_diff(first["run"])) if v == "differs"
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
        views = [_hview(x) for x in recs]
        try:
            r = pred(*views)
            ok, detail = (bool(r[0]), str(r[1])) if isinstance(r, tuple) else (bool(r), "")
        except Exception as ex:
            ok, detail = False, pred_error(ex, [_hview(x) for x in recs])  # a fresh view: the predicate may have edited its own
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
    plain = plain_values(results)  # text and numbers beside the results: typed into the sentence by its author (S77)
    results = {a: h for a, h in results.items() if a not in plain}
    if not results:
        raise WfError("claim('%s'): it cites no recorded result%s; pass the results its numbers come from, as name=handle; "
                      "a number you chose yourself is a decision: x = decide('x', value, why=...), then cite x"
                      % (nm, " (%s: scratch values cannot be cited on their own)" % ", ".join(tty(a, 40) for a in sorted(plain))
                         if plain else ""))
    recs = {}
    for a, h in results.items():
        r = _hrec(h)
        if r is None:
            raise WfError("claim('%s'): '%s' is not a recorded result; scratch values cannot be cited: pass the handle "
                          "that step() or decide() returned (text or a number is taken as typed text, a %s is not)%s"
                          % (nm, a, type(h).__name__,
                             " (it is a Handle that wf did not issue in this run)" if isinstance(h, Handle) else ""))
        recs[a] = r
    if primary is not None:
        pr = _hrec(primary)
        if pr is None:
            raise WfError("claim('%s'): primary must be a result a verb returned, not %s" % (nm, _what(primary)))
        if pr["key"] not in {r["key"] for r in recs.values()}:  # A3: the claim takes its tag from a result it cites
            raise WfError("claim('%s'): primary must be one of the results the claim cites (%s), not %s"
                          % (nm, ", ".join(sorted(recs)), tty(pr["name"], 80)))
    views = {a: _hview(r) for a, r in recs.items()}
    try:
        if plain:  # the record keeps a plain value as typed text: `wf why` labels it, and a copy of a cited field warns
            template = type_in(template, plain)
        text, parts = render_claim(template, views)
        typed = typed_numbers(template)
    except Exception as ex:
        hint = ("; a field is a dotted path, with keys and list indexes as segments: {r.by_region.North}, "
                "{r.rows.0}, not {r.by_region[North]}" if "[" in template else "")
        raise WfError("claim('%s'): the template could not be filled: %s: %s%s" % (nm, type(ex).__name__, tty(ex, 300), hint))
    warns = []
    # a typed number that repeats a cited value is a copy that goes stale: say which field to cite. One that repeats
    # none is a label (a year, a level): no warning, and `wf why` shows it as typed (S73; it warned before 0.3.0)
    copies = [(t, f) for t, f in ((t, restated_field(t, views)) for t in typed) if f]
    if copies:
        warns.append("the template types %s%s; cite the field%s, so the text follows the result%s" % (
            ", ".join("%s (= {%s})" % (t, tty(f, 80)) for t, f in copies[:4]),
            " and %d more" % (len(copies) - 4) if len(copies) > 4 else "", *(("", "") if len(copies) == 1 else ("s", "s"))))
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
    # the claim takes its order tag from its primary: by default the first result it cites, and a decision cited
    # before it (to state the choice, Y3) is not a result (S75)
    steps = {r["key"] for r in recs.values() if r["kind"] == "step"}
    prim = _hrec(primary)["key"] if primary is not None else next((k for k in refs if k in steps), refs[0] if refs else None)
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
            if "Handle" in err and re.search(r"Object of type Handle|'Handle' object|and 'Handle'|'Handle' and|not 'Handle'|not Handle", err):
                err += "; a handle is not its data outside a step: use h.value there"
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


def _is_a_tool(script):
    """A plain script that has no record and is kept outside the folder the command runs in: a tool (a helper of
    another skill, a shared script) run on this folder's files. No record is started in a tool's folder: it would mix
    every analysis that uses the tool, in a folder that is not theirs. A record that is already beside a script goes
    on, wherever the script is run from."""
    d = os.path.realpath(os.path.dirname(os.path.abspath(script)))
    cwd = os.path.realpath(os.getcwd())
    return not os.path.isdir(_root_of(script)) and d != cwd and not d.startswith(cwd.rstrip(os.sep) + os.sep)


def exec_script(path, sets=None, cold=False, strict=False, quiet=False, live=False, args=(), argv0=None):
    path = os.path.abspath(path)
    try:
        tool = _is_a_tool(path) and script_is_plain(read_script(path))
    except Exception:
        tool = False
    if tool:
        print("wf: %s is kept outside this folder and has no record: it runs as plain python, not recorded. A record "
              "is started from the script's own folder or one above it" % tty(path), file=sys.stderr)
        return _python_as_is([argv0 or path] + list(args or ()))
    try:
        tok = _lock_take(_root_of(path), "exec " + os.path.basename(path))
    except LockBusy as ex:
        print(ex)
        return 3
    old_argv = sys.argv
    try:
        return _exec_locked(path, sets, cold, strict, quiet, live, list(args or ()), argv0 or path)
    finally:
        sys.argv = old_argv
        _ledger_close()
        _lock_drop(tok)


def _plain(text):
    """Is the script plain Python, to be observed, and not a script of verbs? One that does not parse is neither:
    the cell reader says why in one line."""
    try:
        return script_is_plain(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False


def _obs_notes(ob, script):
    """The author's notes of this run, when they are not the ones last recorded for this script (S103): the script's
    docstring, each function's, and the comment on each top-level assignment. A note that was taken out is recorded
    as taken out, so the readers never show words the script no longer holds."""
    if ob is None:
        return None
    now = {k: v for k, v in (ob.P.get("notes") or {}).items() if v}
    mine, last = set(), {}
    for e in S.events:
        if not isinstance(e, dict):
            continue
        if e.get("t") == "run_start" and e.get("script") == script:
            mine.add(e.get("run"))
        elif e.get("t") == "run_end" and e.get("run") in mine and isinstance(e.get("notes"), dict):
            last = e["notes"]
    return now if now != last else None


def _exec_observed(path, text, argv, cold, quiet, here, before, skip, i0, n_notes, passive=None):
    """A plain script (wf/observe.py): run as python runs it, then a line or two on what was recorded. No cache, no
    monitor page written beside the script, no verdict line: the script was not asked for anything. `passive` is
    given by `wf run`: it learns that the script started and what status it asked for, and nothing is printed unless
    something written differs from the record."""
    S.cell = 0
    t0 = time.time()
    own = _own_keys(os.path.basename(path))
    told = {e.get("key") for e in events_of(S.events, os.path.basename(path))
            if isinstance(e, dict) and e.get("t") == "verify" and e.get("ok") is False} if passive is not None else ()
    if passive is not None:
        passive["started"] = True
    ob, err, code, out = observe_run(path, text, argv, quiet=cold or quiet, own=own)
    if passive is not None:
        passive["status"] = code if code is not None else (1 if err else 0)
    after = _files_sig(here, skip)
    changed = [n for n in sorted(after) if before.get(n) != after[n]] if before is not None and after is not None else []
    if ob is not None:
        ob.finish(changed)
    _log("cell", i=0, title="", sha=_sha(text)[:32], kind="observed", status="error" if err else "ok", error=err,
         stdout=out or None, dur_ms=int((time.time() - t0) * 1000))
    S.cell = None
    S.say += ["  warning: override %s is not applied: a plain script's settings are changed in the script"
              % tty(k, 80) for k in sorted(S.overrides)]
    S.say += ["  warning: " + tty(x, 300) for x in S.notes[n_notes:]]
    n_bad = len(ob.unsettled()[0]) if ob is not None else 0  # differences in what the run leaves behind
    _log("run_end", status="error" if err else "ok", packages=_packages() or None, left=S.mem.leaving(not err) or None,
         notes=_obs_notes(ob, os.path.basename(path)))
    if passive is not None:
        said = observe_report(ob, S.run, cold, err, passive=True, told=told)
        if said:
            sys.stderr.write("\n".join(said) + "\n")
        return passive["status"]
    if not quiet:
        print("\n".join(observe_report(ob, S.run, cold, err) + S.say))
        for _n, x in _wrote(here, before, skip):
            print("  wrote " + x)
    if err:
        return 130 if code == 130 else 1
    return 2 if cold and n_bad else 0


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


def _files_sig(here, skip):
    """The top-level files of a script's folder -> what identifies each one's content: a hash up to 1 MB, size and time
    beyond. None for a folder with more than 200 entries: the run report then says nothing about files."""
    out = {}
    try:
        names = sorted(os.listdir(here))
    except OSError:
        return None
    if len(names) > 200:
        return None
    for n in names:
        p = os.path.join(here, n)
        if n.startswith(".") or n in skip or not os.path.isfile(p):
            continue
        try:
            st = os.stat(p)
            if st.st_size <= 1 << 20:
                with open(p, "rb") as f:
                    out[n] = hashlib.sha256(f.read()).hexdigest()
            else:
                out[n] = "%d:%d" % (st.st_size, st.st_mtime_ns)
        except OSError:
            continue
    return out


def _wrote(here, before, skip):
    """[(name, what to say of it)] for each file beside the script whose content is not what `before` holds: its size,
    and the content of a small text file, so that nobody has to print it to see it (S84). A file rewritten with the
    same content is not news. At most five are described; the rest are named."""
    after = _files_sig(here, skip)
    if before is None or after is None:
        return []
    new = [n for n in sorted(after) if before.get(n) != after[n]]
    out = []
    for n in new[:5]:
        p = os.path.join(here, n)
        size = os.path.getsize(p)
        text = "%s (%s byte%s)" % (tty(n, 80), format(size, ","), "" if size == 1 else "s")
        if size <= 600:
            try:
                with open(p, encoding="utf-8") as f:
                    text += ": " + tty(" ".join(f.read().split()), 600)
            except (OSError, UnicodeError):
                pass
        out.append((n, text))
    if len(new) > 5:
        out.append(("", "%d more files: %s" % (len(new) - 5, tty(", ".join(new[5:]), 200))))
    return out


def _exec_locked(path, sets, cold, strict, quiet, live, args=(), argv0=None, passive=None):
    here = os.path.dirname(path)
    skip = {os.path.basename(path), "monitor.html"}
    before = _files_sig(here, skip)
    text = read_script(path)
    plain = _plain(text)
    cells = [] if plain else script_cells(text)
    argv = [argv0 or path] + list(args)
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
    if plain:  # as `python script.py`: its folder first, unless the interpreter was told to leave it out (-I, -P)
        if not (sys.flags.isolated or getattr(sys.flags, "safe_path", False)) and sys.path[:1] != [here]:
            sys.path.insert(0, here)
    elif here not in sys.path:
        sys.path.insert(0, here)  # local modules import as they would with `python analysis.py`
    sys.dont_write_bytecode = True  # a local module edited within a second must not run from a stale .pyc
    i0 = len(S.events)
    _log("run_start", script=os.path.basename(path), script_sha=_sha(text)[:32], n_cells=len(cells) or 1,
         overrides=S.overrides or None, cold=True if cold else None, env=_run_env(), observed=True if plain else None)
    n_notes = len(S.notes)
    if prev and prev != os.path.basename(path) and not plain:  # a plain script's record is made of its own runs (S91)
        S.say.append("  warning: the previous run in this folder was %s; the ledger belongs to the folder, so the runs "
                     "of both scripts are mixed in it" % tty(prev, 80))
    if rep:
        S.say.append("  repaired the ledger: cut a torn last line of %d bytes left by a killed run" % rep["dropped_bytes"])
    if plain:
        return _exec_observed(path, text, argv, cold, quiet, here, before, skip, i0, n_notes, passive)
    sys.argv = argv  # the script's own arguments, as under `python analysis.py a b` (exec_script puts wf's back)
    mod = types.ModuleType("__wf__")  # a real module, so pickle can find classes the script defines (__wf__.Name)
    sys.modules["__wf__"] = mod
    ns = mod.__dict__
    ns["Handle"] = Handle
    ns["__file__"] = path  # as under `python analysis.py`: a script may place its outputs beside itself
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
    _ok, gate_line, refused = submit_verdict(load_state(path), events_of(S.events, os.path.basename(path)))  # (S72)
    if not quiet:
        head = "wf run %d: %d cells, %d computed, %d reused" % (S.run, len(cells), n_exec, n_hit)
        if cold:
            head = "wf run %d (cold verification): %d of %d results reproduced" % (
                S.run, sum(1 for e in n_ver if e["ok"]), len(n_ver))
        print(head)
        if S.say or not cold:  # a cold run that reproduced everything has said it in its first line
            empty = status == "ok" and not any(e["t"] in ("step", "decide", "check", "claim") for e in mine)
            print("\n".join(S.say) if S.say else "  nothing recorded: the script calls no step, decide, check or claim, so "
                  "there is nothing to cite, check or reproduce; route each computation through step(fn, inputs...)"
                  if empty else "  nothing new")
        for _n, x in _wrote(here, before, skip):
            print("  wrote " + x)
        for x in refused[:20]:
            print("refused: " + tty(x, 300))
        if len(refused) > 20:
            print("refused: ... and %d more" % (len(refused) - 20))
        print("monitor: " + tty(os.path.relpath(out, os.getcwd()), 300))
        caught = _caught_line(mine, path) if status == "ok" else None
        if caught:
            print(caught)
        print(gate_line)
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

def _own_keys(base):
    """For an observed run in a folder whose ledger holds runs of other scripts: the keys this script's own runs hold
    in full, so that its record stands without theirs (S91), and its own latest value of each setting. None when
    every run in the ledger is this script's."""
    mine = events_of(S.events, base)
    if mine is S.events:
        return None
    keys, S.dec_cur = set(), {}
    for e in mine:
        if isinstance(e, dict) and isinstance(e.get("key"), str):
            if e.get("t") == "decide" and isinstance(e.get("name"), str):
                S.dec_cur[e["name"]] = e["key"]
            if e.get("t") in ("step", "ref", "decide") and not e.get("cached"):
                keys.add(e["key"])
    return keys


def _python_as_is(argv):
    """The script under the interpreter itself, with the options this one was started with: what `wf run` does when
    the record cannot be kept. On POSIX the process becomes that interpreter, and this does not return."""
    import subprocess
    cmd = [sys.executable] + subprocess._args_from_interpreter_flags() + list(argv)
    for f in (sys.stdout, sys.stderr):
        try:
            f.flush()
        except Exception:
            pass
    if os.name == "posix":
        os.execv(sys.executable, cmd)
    return subprocess.call(cmd)


def run_script(path, args=(), argv0=None, own=False):
    """`wf run`: a script exactly as `python script.py args` runs it; a plain script is recorded as it runs
    (contracts section 20). Nothing is added to what it prints, unless a file it wrote is not what the same code wrote
    from the same inputs before: that goes to stderr. The exit status is the script's own. When the record cannot be
    kept (another run holds the folder, the ledger cannot be read or written), the script runs all the same. Anything
    that is not a plain script (a script of verbs, a file that is not Python, no file) is python's alone: the hook
    turns commands into this one, and a command must do what was typed. `own` starts a record beside a script kept
    outside the folder the command runs in: the hook's word for a script of the session's own folder."""
    argv = [argv0 or path] + list(args or ())
    path = os.path.abspath(path)
    try:
        plain = script_is_plain(read_script(path))
    except Exception:  # not a file, not text, not Python: the interpreter says so in its own words
        return _python_as_is(argv)
    if not plain or (_is_a_tool(path) and not own):
        return _python_as_is(argv)
    root = _root_of(path)
    fresh = not os.path.isdir(root)
    try:
        tok = _lock_take(root, "run " + os.path.basename(path), wait=0)
    except (WfError, OSError):
        return _python_as_is(argv)
    passive, old_argv, code = {"started": False, "status": None}, sys.argv, None
    try:
        if fresh:  # a record nobody asked for stays out of version control and out of searches until somebody wants it
            for name in (".gitignore", ".ignore"):
                with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                    f.write("*\n")
        code = _exec_locked(path, None, False, False, False, False, list(args or ()), argv0 or path, passive)
    except Exception:  # wf's own trouble is never the script's
        code = None
    finally:
        sys.argv = old_argv
        for undo in (_ledger_close, lambda: _lock_drop(tok)):
            try:
                undo()
            except Exception:
                pass
    if not passive["started"]:
        return _python_as_is(argv)
    return passive["status"] if passive["status"] is not None else (code or 0)


# ---------------------------------------------------------------- the hook: `python script.py` becomes `wf run`

_HOOK_PY = re.compile(
    r"(?:^|[;&|(`\n])\s*(?:(?:[A-Za-z_]\w*=\S*|if|then|else|elif|do|while|until|!|time|nohup|exec|uv\s+run|poetry\s+run"
    r"|timeout\s+\S+)\s+)*"
    r"(?P<py>(?:[\w.~+/-]*/)?python(?:3(?:\.\d+)?)?)(?P<opts>(?:\s+-[BEIOPSbdqsuv]+)*)\s+"
    r"(?P<script>\"[^\"\n$`\\]+\.py\"|'[^'\n]+\.py'|[\w.~+/-]+\.py)(?=$|[\s;&|)<>`])")
_HOOK_CD = re.compile(r"(?:^|[;&|(\n])\s*cd\s+(\"[^\"\n$`\\]*\"|'[^'\n]*'|[^\s;&|()<>`'\"$]+)")
_HOOK_HEREDOC = re.compile(r"<<-?\s*(?:'([^'\n]+)'|\"([^\"\n]+)\"|\\?([\w.+-]+))")


def _hook_mask(cmd):
    """For each character of a shell command: does it stand outside quotes, comments and here-document bodies? Rough,
    and enough to tell a command word from text that only mentions one."""
    n = len(cmd)
    ok, i, q, pending = [True] * n, 0, None, []
    while i < n:
        c = cmd[i]
        if q:
            ok[i] = False
            if c == "\\" and q == '"' and i + 1 < n:
                ok[i + 1] = False
                i += 1
            elif c == q:
                q = None
        elif c == "\\":
            i += 1
        elif c in "'\"":
            q, ok[i] = c, False
        elif c == "#" and (i == 0 or cmd[i - 1] in " \t\n;"):
            j = cmd.find("\n", i)
            j = n if j < 0 else j
            ok[i:j] = [False] * (j - i)
            i = j - 1
        elif cmd.startswith("<<", i) and not cmd.startswith("<<<", i):
            m = _HOOK_HEREDOC.match(cmd, i)
            if m:
                pending.append((m.group(1) or m.group(2) or m.group(3), cmd.startswith("<<-", i)))
                i = m.end() - 1
        elif c == "\n" and pending:
            j = i + 1
            for word, dash in pending:
                while j < n:
                    k = cmd.find("\n", j)
                    k = n if k < 0 else k
                    line = cmd[j:k]
                    ok[j:min(k + 1, n)] = [False] * (min(k + 1, n) - j)
                    j = k + 1
                    if (line.lstrip("\t") if dash else line) == word:
                        break
            pending, i = [], j - 1
        i += 1
    return ok


def _hook_word(w):
    return os.path.expanduser(w[1:-1] if w[:1] in "'\"" else w)


def _hook_named(cmd, m, base, path):
    """Whether a command names the script before it runs it: `cat > a.py <<EOF ... EOF` and then `python a.py`, or
    `cp draft.py a.py && python a.py`. What the hook can read of such a script is not what will run (it may not be
    there yet), so `wf run` judges it when it runs: it records a plain script, and anything else is python's."""
    for w in re.finditer(r"[\w.~+/-]*" + re.escape(os.path.basename(path)) + r"(?![\w+-])", cmd[:m.start("py")]):
        if os.path.normpath(os.path.join(base, os.path.expanduser(w.group(0)))) == path:
            return True
    return False


def _hook_below(d, top):
    d, top = os.path.normpath(d), os.path.normpath(top)
    return d == top or d.startswith(top.rstrip(os.sep) + os.sep)


def _hook_python_ok(py, base, memo):
    """Can this interpreter run wf (3.9 or later)? Asked of the interpreter itself, once for each word."""
    if py not in memo:
        import subprocess
        try:
            r = subprocess.run([_hook_word(py), "-c", "import sys; print(sys.version_info >= (3, 9))"], cwd=base,
                               capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
            memo[py] = r.returncode == 0 and r.stdout.strip() == "True"
        except Exception:
            memo[py] = False
    return memo[py]


def _wf_words():
    """How this wf was started, as the words of a command: the single file by its path, the package as -m wf."""
    a0 = os.path.abspath(sys.argv[0])
    return ["-m", "wf"] if os.path.basename(a0) == "__main__.py" else [a0]


def hook_rewrite(cmd, cwd):
    """A shell command with each `python [options] script.py` turned into `python [options] wf.py run script.py`, when
    the script is a plain Python file (or one the command itself names before it runs it, which `wf run` judges when
    it runs) and is not kept in a hidden folder; None when nothing changes.
    The interpreter, its options, the script's arguments and the rest of the command stay as typed."""
    import shlex
    if "python" not in cmd or len(cmd) > 100000:
        return None
    mask, memo, me = _hook_mask(cmd), {}, _wf_words()
    cds = [(m.start(1), m.group(1)) for m in _HOOK_CD.finditer(cmd) if mask[m.start()] or m.start() == 0]
    out, last = [], 0
    for m in _HOOK_PY.finditer(cmd):
        if not mask[m.start("py")]:
            continue
        base = cwd
        for pos, d in cds:  # the folder the shell stands in when it gets here, as far as the command says
            if pos < m.start("py"):
                base = os.path.normpath(os.path.join(base, _hook_word(d)))
        path = os.path.normpath(os.path.join(base, _hook_word(m.group("script"))))
        rel = os.path.relpath(path, base)
        if any(p.startswith(".") and p not in (".", "..") for p in (path if rel.startswith("..") else rel).split(os.sep)):
            continue  # a tool kept in a hidden folder (a skill, an environment) is not an analysis
        if os.path.basename(path) == "wf.py" or (len(me) == 1 and os.path.realpath(path) == os.path.realpath(me[0])):
            continue
        own = ""
        if (rel == ".." or rel.startswith(".." + os.sep)) and not os.path.isdir(os.path.join(os.path.dirname(path), ".wf")):
            # kept outside the folder the command runs in. A script of the session's own folder that the command left
            # that folder to run (`cd /tmp && python /work/analysis.py`) is still the session's, and `run` is told so;
            # any other is a tool, which `wf run` would run as python
            if not _hook_below(os.path.dirname(path), cwd) or _hook_below(base, cwd):
                continue
            own = "--own "
        if not _hook_named(cmd, m, base, path):  # the file as it is now is the one that will run
            try:
                if not script_is_plain(read_script(path)):
                    continue
            except Exception:  # not there, not text, not Python: python says so itself
                continue
        if not _hook_python_ok(m.group("py"), base, memo):
            continue
        out.append(cmd[last:m.start("script")] + " ".join(shlex.quote(w) for w in me) + " run " + own)
        last = m.start("script")
    return "".join(out) + cmd[last:] if out else None


def _hook_entry():
    import shlex
    return " ".join(shlex.quote(w) for w in [sys.executable] + _wf_words() + ["hook"])


def _hook_settings(folder, add):
    """Put the hook into (or take it out of) FOLDER/.claude/settings.local.json: the settings of one person in one
    project, which Claude Code does not share. Every other key of the file stays as it is."""
    path = os.path.join(os.path.abspath(folder), ".claude", "settings.local.json")
    d = {}
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError, RecursionError) as ex:
            raise WfError("wf hook: %s is not JSON (%s); it is left as it is" % (tty(path), tty(ex, 80)))
    hooks = d.get("hooks", {}) if isinstance(d, dict) else None
    pre = hooks.get("PreToolUse", []) if isinstance(hooks, dict) else None
    if not isinstance(pre, list):
        raise WfError("wf hook: %s does not hold settings as Claude Code writes them; it is left as it is" % tty(path))
    mine = lambda h: isinstance(h, dict) and re.search(r"\bwf(\.py)?['\"]? hook$", str(h.get("command", "")))
    kept = []
    for g in pre:  # ours, from any earlier install: out
        if isinstance(g, dict) and isinstance(g.get("hooks"), list):
            g = dict(g, hooks=[h for h in g["hooks"] if not mine(h)])
            if not g["hooks"]:
                continue
        kept.append(g)
    if add:
        kept.append({"matcher": "Bash", "hooks": [{"type": "command", "command": _hook_entry()}]})
    if kept == pre:
        return path, False
    d.setdefault("hooks", {})["PreToolUse"] = kept
    if not kept:
        del d["hooks"]["PreToolUse"]
        if not d["hooks"]:
            del d["hooks"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2)
        f.write("\n")
    return path, True


@command("hook", "for Claude Code: record every `python script.py` an agent runs, with nothing for the agent to do. "
                 "Alone it answers a PreToolUse event on stdin; --install adds it to a project",
         arg("--install", nargs="?", const=".", metavar="DIR", help="add the hook to DIR/.claude/settings.local.json (default: this folder)"),
         arg("--remove", nargs="?", const=".", metavar="DIR", help="take it out again"))
def cmd_hook(a):
    if a.install is not None or a.remove is not None:
        path, changed = _hook_settings(a.install if a.install is not None else a.remove, a.install is not None)
        if a.install is not None:
            print("wf hook: %s %s\n  From the next Claude Code session in this project, `python script.py` in a Bash command "
                  "runs as `python wf.py run script.py`: the same output and exit status, recorded in .wf/ beside the "
                  "script. `wf brief` shows a record; `wf hook --remove` takes the hook out.\n  The hook approves nothing: "
                  "the command it writes is checked against your permission rules like any other."
                  % ("added to" if changed else "is already in", tty(path)))
        else:
            print("wf hook: %s %s" % ("removed from" if changed else "was not in", tty(path)))
        return 0
    try:  # a hook never stands in the way: whatever goes wrong, the command runs as the agent wrote it
        ev = json.load(sys.stdin)
        ti = ev.get("tool_input") if isinstance(ev, dict) else None
        if ev.get("tool_name") == "Bash" and isinstance(ti, dict) and isinstance(ti.get("command"), str):
            cwd = ev.get("cwd") if isinstance(ev.get("cwd"), str) and os.path.isdir(ev["cwd"]) else os.getcwd()
            new = hook_rewrite(ti["command"], cwd)
            if new and new != ti["command"]:  # no permissionDecision: the rewritten command meets the user's rules
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": dict(ti, command=new)}}))
    except Exception:
        pass
    return 0


@command("run", "run a script exactly as python would; a plain script is recorded as it runs: nothing added to its "
                "output, its own exit status. What the hook turns `python script.py` into",
         arg("--own", action="store_true", help="start a record beside a script kept outside the folder the command "
                                                "runs in (otherwise such a script is a tool, and is not recorded)"),
         arg("script"), arg("args", nargs="...", help="arguments for the script itself"))  # "...": argparse.REMAINDER
def cmd_run(a):
    return run_script(a.script, a.args, argv0=a.script, own=bool(getattr(a, "own", False)))


@command("exec", "run a script; only new work is computed", arg("script"),
         arg("args", nargs="*", help="arguments for the script itself; put -- before one that starts with a dash"),
         arg("--set", action="append", metavar="NAME=JSON", help="override a decision for this run"),
         arg("--cold", action="store_true", help="ignore the cache and compare every result with the record"),
         arg("--strict", action="store_true", help="exit 2 when a blocking check fails"),
         arg("--live", action="store_true", help="rebuild the monitor after every cell"))
def cmd_exec(a):
    return exec_script(os.path.abspath(a.script), _parse_sets(a.set), cold=a.cold, strict=a.strict, live=a.live,
                       args=a.args, argv0=a.script)


def _verify_copy(src, dst):
    """A scratch copy of an analysis folder for `wf verify`: its files without any dot entry (so without `.wf/` and its
    cache) and without bytecode. A file over 64 MB is linked, not copied: ref() fingerprints it by size and time."""
    os.makedirs(dst)
    for name in sorted(os.listdir(src)):
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if name.startswith(".") or name == "__pycache__":
            continue
        if os.path.isdir(s):
            _verify_copy(s, d)
        elif os.path.isfile(s):
            if os.path.getsize(s) > 64 << 20:
                os.symlink(os.path.realpath(s), d)
            else:
                shutil.copy2(s, d)


@command("verify", "rerun the script from scratch in a scratch copy of its folder and compare every result, claim and "
                   "check with the record; this folder is not touched", arg("script"))
def cmd_verify(a):
    """The audit rerun (S78). The copy holds the ledger and none of the cache, so no stored value is loaded: every step
    is computed again, on the recomputed inputs, and compared with what the ledger recorded."""
    script = os.path.abspath(a.script)
    here, base = os.path.dirname(script), os.path.basename(script)
    if not os.path.exists(script) or not os.path.exists(os.path.join(_root_of(script), "ledger.jsonl")):
        print("wf verify: %s has no %s in this folder: there is nothing to compare a rerun with"
              % (tty(base, 80), "recorded run" if os.path.exists(script) else "script"))
        return 1
    old = load_state(script)
    _ledger_close()
    if not old["runs"]:
        print("wf verify: the ledger holds no run of %s: there is nothing to compare a rerun with" % tty(base, 80))
        return 1
    tmp, cwd, buf = tempfile.mkdtemp(prefix="wf-verify-"), os.getcwd(), io.StringIO()
    try:
        work = os.path.join(tmp, "copy")
        _verify_copy(here, work)
        os.makedirs(os.path.join(work, ".wf"))
        for f in ("ledger.jsonl", "overrides.json"):
            if os.path.exists(os.path.join(_root_of(script), f)):
                shutil.copy2(os.path.join(_root_of(script), f), os.path.join(work, ".wf", f))
        os.chdir(work)
        with contextlib.redirect_stdout(buf):
            rc = exec_script(os.path.join(work, base), dict(old["runs"][-1].get("overrides") or {}), cold=True)
        new = load_state(os.path.join(work, base))
        held = _files_sig(here, {base, "monitor.html"})
        files = _wrote(work, held, {base, "monitor.html"})  # what the rerun wrote that this folder does not hold as written
        mine = [e for e in S.events if isinstance(e, dict) and e.get("run") == S.run]
        _ledger_close()
    finally:
        os.chdir(cwd)
        shutil.rmtree(tmp, ignore_errors=True)
    said = [x for x in buf.getvalue().split("\n")[1:]
            if x.strip() and not x.startswith(("monitor: ", "submittable", "not submittable", "  wrote "))]
    ver = [e for e in mine if e.get("t") == "verify"]
    fresh = [e for e in mine if e.get("t") == "step" and e.get("status") == "ok" and not e.get("cached")]
    if old["runs"][-1].get("observed"):  # an observed rerun writes a value that differs in full: new is what was not there
        fresh = [e for e in fresh if e.get("key") not in old["nodes"]]
    n_ok = sum(1 for e in ver if e.get("ok"))
    print("wf verify: %s rerun from scratch in a scratch copy (no stored value was loaded): %d of %d results reproduced%s"
          % (tty(base, 80), n_ok, len(ver), "" if rc != 1 else "; the rerun FAILED"))
    for x in said[:40]:
        print(x)
    for n, x in files:  # said, not judged: a deliverable is not part of the record
        print("  the rerun wrote %s %s" % ("a different" if n in (held or {}) else "a file this folder does not hold:" if n else "", x))
    if fresh:  # steps the record does not hold: the script, its data or its packages changed after the last recorded run
        print("  not in the record (the script or its inputs changed since the last recorded run): %s"
              % tty(", ".join(dict.fromkeys(str(e.get("name")) for e in fresh)), 300))
    was = {c["name"]: c for c in old["claims"] if c.get("live")}
    now = {c["name"]: c for c in new["claims"] if c.get("live")}
    off = {e.get("key") for e in ver if not e.get("ok")}
    cite = [n for n, c in was.items() if off & set(c.get("evidence") or [])]
    if cite:
        print("  claims that cite a result that differs: %s" % tty(", ".join(cite), 300))
    moved = [n for n in was if n in now and now[n].get("text") != was[n].get("text")]
    for n in moved[:8]:
        print("  claim %s now reads: %s" % (tty(n, 80), tty(now[n].get("text", ""), 300)))
        print("    recorded: %s" % tty(was[n].get("text", ""), 300))
    gone = [n for n in was if n not in now]
    if gone:
        print("  claims the rerun did not state: %s" % tty(", ".join(gone), 300))
    cwas = {c["name"]: c for c in old["checks"] if c.get("live")}
    cnow = {c["name"]: c for c in new["checks"] if c.get("live")}
    flip = [n for n in cwas if n in cnow and bool(cnow[n].get("ok")) != bool(cwas[n].get("ok"))]
    for n in flip[:8]:
        print("  check %s: recorded %s, now %s%s" % (tty(n, 80), "pass" if cwas[n].get("ok") else "not passing",
                                                  "pass" if cnow[n].get("ok") else "NOT PASSING",
                                                  ": " + tty(cnow[n]["detail"], 160) if cnow[n].get("detail") else ""))
    # an observed rerun fails only for what it leaves behind (a file it wrote, or with none the last values): a value
    # that differed on the way and reached nothing is said above, and does not fail the verification
    part = bool(old["runs"][-1].get("observed")) and rc == 0 and n_ok != len(ver)
    good = rc == 0 and ver and (n_ok == len(ver) or part) and not (fresh or moved or gone or flip)
    print(("verified: what the run leaves behind came out the same (%d of %d values on the way did not: above)"
           % (len(ver) - n_ok, len(ver)) if part else
           "verified: every recorded result, claim (%d) and check (%d) came out the same" % (len(was), len(cwas)))
          if good else "NOT verified: the rerun does not give what the ledger records")
    return 0 if good else 2


@command("plan", "show what the script declares, without running it", arg("script"))
def cmd_plan(a):
    script = os.path.abspath(a.script)
    if _plain(read_script(script)):
        print("%s is a plain Python script: it declares nothing to wf. `wf exec` records it as it runs"
              % tty(os.path.basename(script), 80))
        return 0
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
    ok, gate_line, refused = submit_verdict(st, events_of(S.events, os.path.basename(a.script)))
    if not ok:
        print(gate_line)
        for x in refused[:20]:
            print("  refused: " + tty(x, 300))
        if len(refused) > 20:
            print("  refused: ... and %d more" % (len(refused) - 20))
        return 2
    for x in st["integrity"][:5]:
        print("ledger: " + tty(x, 300))
    print(gate_line)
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

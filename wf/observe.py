"""Observed runs: a plain Python script, run as python runs it and recorded from outside (contracts section 20).

`wf exec script.py` does not ask a script that calls no verb to change. The file is compiled once and run as the
module __main__, with its own sys.argv, its prints as they happen and its tracebacks as python prints them. Before
compiling, one call is added after each statement of the script's flow: the module body, and every function of the
script that is called from one place in that flow (main() under the __name__ guard, a stage called from main). The
call reads the names the statement bound or changed, and writes the events a script of verbs writes: a step for each
value with the values it was computed from, a decision for a constant, a ref for a file read, a check for an
assert, a step marked "wrote" for a file written. Nothing is cached and nothing is skipped: every run computes
everything, so every rerun compares each value with the record.

Observation never changes what the script computes and never makes it fail. Everything the observer does is inside
a try; a script it cannot instrument runs untouched, recorded as one unit.
"""
import ast, builtins, collections, copy, functools, glob, io, json, os, re, sys, tempfile, time, tokenize, traceback, types

from .base import tty
from .core import _key, _sha, chash, digest, file_fingerprint, verdict
from .ledger import NO_RESULT, S, _log
from .query import _q_effect

_O_HOOK, _O_RET, _O_HELD, _O_LOCALS = "__wf_o__", "__wf_r__", "__wf_a__", "__wf_l__"
_O_INNER = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp,
            ast.GeneratorExp)
_O_LOOPS = (ast.For, ast.AsyncFor, ast.While)
_O_MUTATORS = frozenset(("append", "extend", "insert", "remove", "pop", "clear", "sort", "reverse", "update", "add",
                         "discard", "setdefault", "popitem", "appendleft", "extendleft"))
_O_READER = re.compile(r"read|load|open|scan|parse|connect|sql|query|execute|from_|dataset", re.I)
_O_QUOTED = re.compile(r"'([^'\n]{1,300})'|\"([^\"\n]{1,300})\"")  # a pattern inside a query: 'parts/*.csv'
_O_GLOB = re.compile(r"[*?\[]")
_O_FILECLS = re.compile(r"(^|[a-z])File$|Store$")  # h5py.File, ParquetFile, HDFStore: a class that opens what it is given
_O_ORIGIN = []       # python's own folders and wf's own file, found once: where a module's file can be
_O_FILE_TOKEN = re.compile(r"[A-Za-z0-9_.~/\\:-]+\.[A-Za-z0-9]{2,8}")
_O_WRITES = re.compile(r"\b(copy|export|outfile|attach)\b", re.I)  # a query that writes the file it names
_O_ADDRESS = re.compile(r" at 0x[0-9a-fA-F]+")
_O_EMPTY = re.compile(r"(^|\.)empty(_like)?$")
# formats that keep a date, a counter or a random id: one script never writes the same bytes twice
_O_STAMPED = frozenset(("log", "svg", "html", "htm", "xml", "ipynb", "pdf", "ps", "eps", "db", "sqlite", "sqlite3", "h5",
                        "hdf5", "hdf", "nc"))
_O_CODE = (types.ModuleType, types.FunctionType, types.BuiltinFunctionType, types.MethodType, type,
           types.MethodDescriptorType, types.WrapperDescriptorType, types.MethodWrapperType,
           types.ClassMethodDescriptorType, types.GetSetDescriptorType, types.MemberDescriptorType, functools.partial)
_O_FIXED = (bool, int, float, complex, str, bytes, frozenset, type(None))
_O_MISSING = object()
_O_LIVE = [None]      # the observer of the running script, for the audit hook: a hook cannot be removed once added
_O_AUDIT = [False]


# ---------------------------------------------------------------- the static side: scopes, points, hooks

def _o_params(a):
    names = {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs}
    return names | ({a.vararg.arg} if a.vararg else set()) | ({a.kwarg.arg} if a.kwarg else set())


def _o_shallow(node, stop=_O_INNER):
    """The nodes under `node` that belong to its own scope: nothing inside a node of the `stop` types."""
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(c for c in ast.iter_child_nodes(n) if not isinstance(c, stop))


def _o_bound(body):
    """(names a list of statements binds in its own scope, names it declares global), nested scopes aside."""
    out, glob = set(), set()
    for s in body:
        for n in _o_shallow(s, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                out.add(n.name)
            elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                out.add(n.id)
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                out |= {(a.asname or a.name).split(".")[0] for a in n.names}
            elif isinstance(n, ast.ExceptHandler) and n.name:
                out.add(n.name)
            elif isinstance(n, (ast.Global, ast.Nonlocal)):
                glob |= set(n.names)
    return out, glob


def _o_own_scope(body):
    """Like _o_bound, but a def or class met on the way is a name and not a body to read."""
    out, glob = set(), set()
    stack = list(body)
    while stack:
        n = stack.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
            continue
        if isinstance(n, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            continue
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            out |= {(a.asname or a.name).split(".")[0] for a in n.names}
        elif isinstance(n, ast.ExceptHandler) and n.name:
            out.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            glob |= set(n.names)
        stack.extend(ast.iter_child_nodes(n))
    return out, glob


class _ONames(ast.NodeVisitor):
    """What one statement reads and binds in its own scope: the names it loads anywhere (a nested function or a
    comprehension reads the enclosing names), the names it binds outside a loop and inside one, the names whose
    object it writes into (x[i] = ..., x.a = ..., x += ...), and the names it calls a method on."""

    def __init__(self):
        self.loads, self.stores, self.loop, self.mut, self.meth = set(), set(), set(), set(), set()
        self.calls, self.texts, self.sites = set(), [], []
        self.whole, self._parts = set(), set()  # names read as they are, and not only through an item or an attribute
        self._in_loop, self._inner = 0, []

    def _own(self, name):
        return any(name in s for s in self._inner)

    def _bind(self, name):
        if not self._inner:
            (self.loop if self._in_loop else self.stores).add(name)

    def visit_Name(self, n):
        if self._own(n.id):
            return
        if isinstance(n.ctx, ast.Load):
            self.loads.add(n.id)
            if id(n) not in self._parts:
                self.whole.add(n.id)
        elif isinstance(n.ctx, ast.Store):
            self._bind(n.id)

    def visit_Constant(self, n):
        if isinstance(n.value, str) and 4 <= len(n.value) <= 4000:
            self.texts.append(n.value)

    def _scope(self, n, own):
        self._inner.append(own)
        self.generic_visit(n)
        self._inner.pop()

    def _comp(self, n):
        self._scope(n, {t.id for g in n.generators for t in ast.walk(g.target) if isinstance(t, ast.Name)})

    visit_ListComp = visit_SetComp = visit_DictComp = visit_GeneratorExp = _comp

    def visit_Lambda(self, n):
        self._scope(n, _o_params(n.args))

    def _def(self, n):
        self._bind(n.name)
        own = _o_own_scope(n.body)[0]
        self._scope(n, own | (_o_params(n.args) if hasattr(n, "args") else set()))

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _def

    def _base(self, t):
        while isinstance(t, (ast.Subscript, ast.Attribute, ast.Starred)):
            t = t.value
        return t.id if isinstance(t, ast.Name) and not self._own(t.id) else None

    def _written(self, n):
        if isinstance(n.value, ast.Name):
            self._parts.add(id(n.value))
        if isinstance(n.ctx, (ast.Store, ast.Del)):
            b = self._base(n)
            if b:
                self.mut.add(b)
                self.loads.add(b)
        self.generic_visit(n)

    visit_Subscript = visit_Attribute = _written

    def visit_AugAssign(self, n):
        if isinstance(n.target, ast.Name) and not self._own(n.target.id):
            self.loads.add(n.target.id)  # x += 1 reads x, and for a list it changes the object every name of it sees
            self.mut.add(n.target.id)
        self.generic_visit(n)

    def visit_Call(self, n):
        f = n.func
        if isinstance(f, ast.Attribute):
            self.calls.add(f.attr)
            b = self._base(f)
            if b:
                self.meth.add(b)
        elif isinstance(f, ast.Name):
            self.calls.add(f.id)
        if not self._inner and not self._in_loop and len(self.sites) < 40:
            self.sites.append(n)  # run once a statement, with arguments the names of the scope can answer for
        self.generic_visit(n)

    def _loop_stmt(self, n):
        for f, v in ast.iter_fields(n):
            inside = f not in ("iter", "test")
            self._in_loop += inside
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, ast.AST):
                    self.visit(x)
            self._in_loop -= inside

    visit_For = visit_AsyncFor = visit_While = _loop_stmt

    def visit_Import(self, n):
        for a in n.names:
            self._bind((a.asname or a.name).split(".")[0])

    visit_ImportFrom = visit_Import

    def visit_ExceptHandler(self, n):
        if n.name:
            self._bind(n.name)
        self.generic_visit(n)


def _o_origin(mod):
    """Where a module comes from, by its file: "std" for python's own library (or no file: built in), "pkg" for an
    installed package, "wf" for wf itself, and "own" for anything else, which is the analysis's own code wherever it
    is kept: a module beside the script, a helper in a skill's folder, a package installed for editing."""
    f = getattr(mod, "__file__", None)
    if not isinstance(f, str):
        return "std"
    p = os.path.realpath(f)
    if "site-packages" in p or "dist-packages" in p:
        return "pkg"
    if not _O_ORIGIN:
        me = os.path.realpath(chash.__code__.co_filename)
        d = os.path.dirname(me)
        _O_ORIGIN.extend([tuple({os.path.realpath(x) + os.sep for x in (sys.prefix, sys.base_prefix, sys.exec_prefix,
                                                                       sys.base_exec_prefix) if x}), me,
                          d + os.sep if os.path.basename(me) == "core.py" and os.path.exists(os.path.join(d, "kernel.py")) else None])
    if p == _O_ORIGIN[1] or (_O_ORIGIN[2] and p.startswith(_O_ORIGIN[2])):
        return "wf"
    return "std" if p.startswith(_O_ORIGIN[0]) else "own"


def _o_text(x):
    """A text, or a pathlib path as text; None for anything else."""
    if isinstance(x, str):
        return x
    if (type(x).__module__ or "").split(".")[0] == "pathlib":
        try:
            return str(x)
        except Exception:
            return None
    return None


def _o_sites(calls):
    """The calls of a statement that are given something, each as (the name called, as written last; what is called;
    its arguments): what a call is handed is where a native reader gets its file from."""
    out = []
    for n in calls:
        f = n.func
        last = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
        args = [a.value if isinstance(a, ast.Starred) else a for a in n.args] + [k.value for k in n.keywords]
        if args:
            out.append((last, f, args[:12]))
    return out


def _o_read(nodes):
    v = _ONames()
    for n in nodes:
        v.visit(n)
    return v


def _o_callee(s):
    """What a statement's value calls, as written: pd.read_csv, load_orders, sum. "expr" when it calls nothing."""
    v = getattr(s, "value", None)
    if isinstance(v, ast.Await):
        v = v.value
    if not isinstance(v, ast.Call):
        return "expr"
    f, parts = v.func, []
    while isinstance(f, ast.Attribute):
        parts.append(f.attr)
        f = f.value
    if isinstance(f, ast.Name):
        parts.append(f.id)
    return ".".join(reversed(parts))[:60] or "expr"


def _o_is_guard(t):
    return isinstance(t, ast.Compare) and isinstance(t.left, ast.Name) and t.left.id == "__name__"


def _o_comments(text):
    """line -> (the comment on it, whether the comment is all the line holds)"""
    out = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                out[tok.start[0]] = (tok.string.lstrip("#").strip(), not tok.line[:tok.start[1]].strip())
    except Exception:
        pass
    return out


_O_TOOL_COMMENT = re.compile(r"(noqa|type:|pylint|pragma|fmt:|isort:|nosec|flake8|mypy:|ruff:|!|-\*-)", re.I)


def _o_why(s, comments):
    """The reason a statement carries in the script: the comment on its line, or the comment lines right above it.
    A comment written for a tool (noqa, type: ignore, the #! line) is not a reason."""
    c = comments.get(getattr(s, "end_lineno", None) or s.lineno) or comments.get(s.lineno)
    if c and not c[1] and c[0] and not _O_TOOL_COMMENT.match(c[0]):
        return c[0][:300]
    above, ln = [], s.lineno - 1
    while len(above) < 3 and ln in comments and comments[ln][1]:
        above.append(comments[ln][0])
        ln -= 1
    text = " ".join(x for x in reversed(above) if re.search(r"[A-Za-z]{3}", x) and not x.startswith("%%")
                    and not _O_TOOL_COMMENT.match(x))
    return text[:300]


_O_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _o_dump(n):
    """ast.dump of a node without the docstrings in it (S103). A docstring says what code is for and changes nothing
    it computes, so it is no part of a code fingerprint: rewording one must not make a result look new."""
    if not any(isinstance(x, _O_DEFS) and ast.get_docstring(x, clean=False) is not None for x in ast.walk(n)):
        return ast.dump(n)
    n = copy.deepcopy(n)  # the tree that runs keeps its docstrings: a script may read __doc__
    for x in ast.walk(n):
        if isinstance(x, _O_DEFS) and ast.get_docstring(x, clean=False) is not None:
            x.body = x.body[1:]
    return ast.dump(n)


def _o_first(doc):
    """The first paragraph of a docstring on one line: the sentence or two that say what the code is for."""
    para = (doc or "").strip().split("\n\n")[0]
    return " ".join(para.split())[:300]


def _o_call(name, at, consts, env=True, extra=()):
    args = [ast.Constant(c) for c in consts] + list(extra)
    if env:
        args.append(ast.Call(ast.Name(_O_LOCALS, ast.Load()), [], []))
    return ast.Call(ast.Name(name, ast.Load()), args, [])


def _o_stmt(name, at, consts, env=True):
    return ast.fix_missing_locations(ast.copy_location(ast.Expr(_o_call(name, at, consts, env)), at))


def _o_bind(fn, call, seg):
    """Which argument expression each parameter of the one call gets: {parameter: its name, loads and source}."""
    a = fn.args
    pos = [x.arg for x in a.posonlyargs + a.args]
    named = set(pos) | {x.arg for x in a.kwonlyargs}
    if any(isinstance(x, ast.Starred) for x in call.args) or any(k.arg is None for k in call.keywords):
        return {}
    got = {pos[i]: x for i, x in enumerate(call.args) if i < len(pos)}
    got.update({k.arg: k.value for k in call.keywords if k.arg in named})
    return {p: {"name": x.id if isinstance(x, ast.Name) else None, "loads": _o_read([x]).loads, "src": seg(x)[:300],
                "sha": _sha("arg" + ast.dump(x))[:16], "line": x.lineno} for p, x in got.items()}


def _o_plan(tree, text):
    """Read the script and put the hooks in: returns what the observer needs to know about every hook, and changes
    `tree` in place. A scope is the module body or a function called from one place in an observed scope; a point is
    a statement of a scope with a hook after it."""
    seg = lambda n: ast.get_source_segment(text, n) or ""
    comments = _o_comments(text)
    P = {"scopes": [], "asserts": [], "assert_at": {}, "fnsha": {}, "fnfree": {}, "mutated": set(), "globals": set()}
    # The author's notes (S103): what the script says about itself, in its own words. Nothing here is checked and
    # nothing here is part of any key; the readers show it beside the recorded values, named as a note.
    notes = P["notes"] = {"script": _o_first(ast.get_docstring(tree)), "fns": {}, "names": {}}
    cands = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            again = n.name in P["fnsha"]
            P["fnsha"][n.name] = _sha(P["fnsha"].get(n.name, "") + _o_dump(n))[:16]
            if _o_first(ast.get_docstring(n)) and len(notes["fns"]) < 200:
                notes["fns"][n.name] = _o_first(ast.get_docstring(n))
            P["fnfree"][n.name] = P["fnfree"].get(n.name, set()) | _o_read([n]).loads
            plain = isinstance(n, ast.FunctionDef) and not n.decorator_list and not any(
                isinstance(x, (ast.Yield, ast.YieldFrom, ast.Await)) for x in _o_shallow(n))
            if plain and not again:
                cands[n.name] = n
            else:
                cands.pop(n.name, None)
    refnodes = collections.defaultdict(set)  # function -> the places that name it
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in cands:
            refnodes[n.id].add(id(n))

    def reaches(f, goal, seen):
        for g in P["fnfree"].get(f, ()):
            if g == goal or (g in P["fnsha"] and g not in seen and not seen.add(g) and reaches(g, goal, seen)):
                return True
        return False

    for f in list(cands):  # a function that can call itself may run a million times: never followed
        if reaches(f, f, set()):
            cands.pop(f)
    good, sitelist, scoped = collections.defaultdict(set), collections.defaultdict(list), {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Global):
            P["globals"] |= set(n.names)
        elif isinstance(n, (ast.Subscript, ast.Attribute)) and isinstance(n.ctx, (ast.Store, ast.Del)):
            b = n
            while isinstance(b, (ast.Subscript, ast.Attribute)):
                b = b.value
            if isinstance(b, ast.Name):
                P["mutated"].add(b.id)
        elif isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name):
            P["mutated"].add(n.target.id)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in _O_MUTATORS \
                and isinstance(n.func.value, ast.Name):
            P["mutated"].add(n.func.value.id)
    modnames, _g = _o_own_scope(tree.body)
    P["modnames"] = modnames
    pointed = set()

    def closure(loads):
        """The script's own functions a statement reaches, and the module names those read."""
        seen, todo = set(), [n for n in loads if n in P["fnsha"]]
        while todo:
            f = todo.pop()
            if f not in seen:
                seen.add(f)
                todo.extend(n for n in P["fnfree"][f] if n in P["fnsha"] and n not in seen)
        free = set()
        for f in seen:
            free |= {n for n in P["fnfree"][f] if n in modnames and n not in P["fnsha"]}
        return seen, free

    def new_scope(label, fn, site):
        if fn is None:
            loc, glob, body = set(), set(), tree.body
        else:
            own, glob = _o_own_scope(fn.body)
            loc, body = (own | _o_params(fn.args)) - glob, fn.body
        nstore = collections.Counter()
        for s in body:
            for n in _o_shallow(s):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                    nstore[n.id] += 1
        P["scopes"].append({"sid": len(P["scopes"]), "label": label, "fn": fn, "points": [], "rets": [], "site": site,
                            "locals": loc, "glob": glob, "nstore": nstore, "imported": set()})
        return len(P["scopes"]) - 1

    def point(sid, s, kind, ctl, nodes=None, src=None):
        v = _o_read(nodes if nodes is not None else [s])
        fns, free = closure(v.loads)
        sc = P["scopes"][sid]
        p = {"kind": kind, "line": s.lineno, "loads": v.loads | ctl, "stores": v.stores, "loop": v.loop,
             "mut": v.mut, "meth": v.meth, "src": (src if src is not None else seg(s))[:2000],
             "sha": _sha(kind + "".join(_o_dump(x) for x in (nodes if nodes is not None else [s])))[:16],
             "fn": _o_callee(s) if kind == "stmt" else kind, "calls": [], "live": frozenset(),
             "free": frozenset(free - (sc["locals"] if sid else set())), "fp": {f: P["fnsha"][f] for f in sorted(fns)},
             "texts": v.texts[:20], "reader": any(_O_READER.search(c) for c in v.calls), "has_call": bool(v.calls),
             "sites": _o_sites(v.sites), "whole": frozenset(v.whole)}
        sc["points"].append(p)
        return len(sc["points"]) - 1, p

    def sites(sid, k, exprs, s):
        """The calls a statement of the flow makes to the script's own functions, outside any loop of its own. A
        function whose every use is such a call is followed too (below)."""
        for e in exprs:
            for c in _o_shallow(e, _O_INNER + _O_LOOPS):
                if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in cands:
                    good[c.func.id].add(id(c.func))
                    sitelist[c.func.id].append({
                        "sid": sid, "k": k, "bind": _o_bind(cands[c.func.id], c, seg), "sha": _sha("site" + ast.dump(c))[:16],
                        "lines": (s.lineno, getattr(s, "end_lineno", None) or s.lineno)})

    def add_assert(s, sid, loads):
        base = "assert " + " ".join(seg(s.test).split())
        base = base if len(base) <= 80 else base[:77] + "..."
        n = sum(1 for a in P["asserts"] if a["base"] == base)
        P["asserts"].append({"base": base, "name": base if not n else "%s#%d" % (base, n + 1), "sid": sid,
                             "src": " ".join(seg(s).split())[:400], "line": s.lineno, "loads": loads})
        for ln in range(s.lineno, (getattr(s, "end_lineno", None) or s.lineno) + 1):
            P["assert_at"][ln] = len(P["asserts"]) - 1
        return len(P["asserts"]) - 1

    def setting(sid, s, p):
        """A name given a literal once and never changed is a setting of the analysis: recorded as a decision."""
        t = s.targets[0] if isinstance(s, ast.Assign) and len(s.targets) == 1 else getattr(s, "target", None)
        if not isinstance(s, (ast.Assign, ast.AnnAssign)) or not isinstance(t, ast.Name) or t.id.startswith("_"):
            return
        try:
            v = ast.literal_eval(s.value)
            json.dumps(v, allow_nan=False)
        except Exception:
            return
        if v is None or (not isinstance(v, (bool, int, float)) and not len(v)):
            return
        sc = P["scopes"][sid]
        if sc["nstore"][t.id] != 1 or t.id in P["mutated"] or t.id in P["globals"]:
            return
        p["setting"] = {"name": t.id, "why": _o_why(s, comments)}

    def walk(body, sid, ctl):
        out, sc = [], P["scopes"][sid]
        for s in body:
            out.append(s)
            if isinstance(s, (ast.Import, ast.ImportFrom)):
                sc["imported"] |= {(a.asname or a.name).split(".")[0] for a in s.names}
            elif isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                pass
            elif isinstance(s, ast.If):
                sites(sid, None, [s.test], s)
                c2 = ctl if _o_is_guard(s.test) else ctl | frozenset(_o_read([s.test]).loads)
                s.body, s.orelse = walk(s.body, sid, c2), walk(s.orelse, sid, c2)
            elif isinstance(s, (ast.With, ast.AsyncWith)):
                nodes = [x for it in s.items for x in (it.context_expr, it.optional_vars) if x is not None]
                head = "with %s:" % ", ".join(seg(it.context_expr) + (" as " + seg(it.optional_vars) if it.optional_vars is not None
                                                                 else "") for it in s.items)
                k, p = point(sid, s, "with", ctl, nodes, head)
                sites(sid, k, [it.context_expr for it in s.items], s)
                s.body = [_o_stmt(_O_HOOK, s, [sid, k])] + walk(s.body, sid, ctl)
            elif isinstance(s, ast.Try) or type(s).__name__ == "TryStar":
                s.body = walk(s.body, sid, ctl)
                for h in s.handlers:
                    h.body = walk(h.body, sid, ctl)
                s.orelse, s.finalbody = walk(s.orelse, sid, ctl), walk(s.finalbody, sid, ctl)
            elif type(s).__name__ == "Match":
                sites(sid, None, [s.subject], s)
                c2 = ctl | frozenset(_o_read([s.subject]).loads)
                for c in s.cases:
                    c.body = walk(c.body, sid, c2)
            elif isinstance(s, ast.Assert):
                pointed.add(id(s))
                k, p = point(sid, s, "assert", ctl)
                p["aid"] = add_assert(s, sid, p["loads"])
                sites(sid, k, [s], s)
                out.append(_o_stmt(_O_HOOK, s, [sid, k]))
            elif isinstance(s, (ast.Return, ast.Raise)):
                sites(sid, None, [s], s)
            elif isinstance(s, _O_LOOPS):
                k, p = point(sid, s, "loop", ctl)
                out.append(_o_stmt(_O_HOOK, s, [sid, k]))
            elif isinstance(s, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Expr)):
                if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant):
                    continue  # a docstring, or a literal that does nothing
                if isinstance(s, ast.AnnAssign) and s.value is None:
                    continue
                k, p = point(sid, s, "stmt", ctl)
                sites(sid, k, [s], s)
                setting(sid, s, p)
                if sid == 0 and not isinstance(s, ast.Expr) and len(notes["names"]) < 200:
                    why = _o_why(s, comments)  # a comment on a top-level assignment is a note on what it assigns
                    for name in sorted(p["stores"]) if why else ():
                        notes["names"][name] = why
                out.append(_o_stmt(_O_HOOK, s, [sid, k]))
        return out

    new_scope("<module>", None, None)
    tree.body = walk(tree.body, 0, frozenset())
    while True:  # to a fixed point: following one function can show that every use of another is in the flow
        name = next((f for f in cands if f not in scoped and refnodes[f] and good[f] == refnodes[f]), None)
        if name is None or len(P["scopes"]) >= 24:
            break
        sid = scoped[name] = new_scope(name, cands[name], None)
        sc = P["scopes"][sid]
        fn = sc["fn"]
        doc = fn.body[:1] if isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) \
            and isinstance(fn.body[0].value.value, str) else []
        rest = fn.body[len(doc):]
        at = rest[0] if rest else fn.body[0]
        fn.body = doc + [_o_stmt(_O_HOOK, at, [sid, -1])] + walk(rest, sid, frozenset())
        for n in _o_shallow(fn):
            if isinstance(n, ast.Return) and n.value is not None:
                v = _o_read([n.value])
                sc["rets"].append({"loads": v.loads, "name": n.value.id if isinstance(n.value, ast.Name) else None})
                n.value = ast.fix_missing_locations(ast.copy_location(
                    _o_call(_O_RET, n.value, [sid, len(sc["rets"]) - 1], extra=[n.value]), n.value))
    for name, sid in scoped.items():
        P["scopes"][sid]["sites"] = sitelist[name]
        for st in sitelist[name]:
            if st["k"] is not None:
                P["scopes"][st["sid"]]["points"][st["k"]]["calls"].append(sid)
    # what a loop's own names are read by afterwards: only then is a name first bound inside a loop worth a record
    everywhere = set().union(*P["fnfree"].values()) if P["fnfree"] else set()
    for sc in P["scopes"]:
        live = set(everywhere)
        for r in sc["rets"]:
            live |= r["loads"]
        for p in reversed(sc["points"]):
            if p["kind"] == "loop":
                p["live"] = frozenset(live)
            live |= p["loads"]
    # a name bound in two observed scopes is written with its function: main.total
    seen = collections.Counter()
    for sc in P["scopes"]:
        for n in (sc["locals"] if sc["sid"] else modnames):
            seen[n] += 1
    P["clash"] = {n for n, c in seen.items() if c > 1}

    def held(node):
        """An assert outside the observed flow (in a loop, in a helper) counts the times it held."""
        for f in ("body", "orelse", "finalbody"):
            b = getattr(node, f, None)
            if not isinstance(b, list) or not b or not isinstance(b[0], ast.stmt):
                continue
            new = []
            for s in b:
                new.append(s)
                if isinstance(s, ast.Assert) and id(s) not in pointed:
                    pointed.add(id(s))
                    aid = add_assert(s, None, _o_read([s]).loads)
                    new.append(_o_stmt(_O_HELD, s, [aid], env=False))
                held(s)
            setattr(node, f, new)
        for h in getattr(node, "handlers", None) or []:
            held(h)
        for c in getattr(node, "cases", None) or []:
            held(c)

    held(tree)
    return P


# ---------------------------------------------------------------- the running side

def _o_fixed(v):
    """A value that cannot change in place, so a statement that only reads it cannot have changed it."""
    if isinstance(v, _O_FIXED):
        return True
    return isinstance(v, tuple) and len(v) <= 64 and all(isinstance(x, _O_FIXED) for x in v)


def _o_audit(event, args):
    ob = _O_LIVE[0]
    if ob is None or ob.busy or (event != "open" and event != "sqlite3.connect"):
        return
    try:
        if len(ob.opened) < 20000 and isinstance(args[0], (str, bytes, os.PathLike)):
            ob.opened.append((args[0], "r+" if event != "open" else args[1], 0 if event != "open" else args[2]))
    except Exception:
        pass


class _OPort(functools.partial):
    """One of the names the script's code calls: the observer's hook, its return hook, its assert counter. A function
    of the script that is sent to another process by value takes the names it uses with it: cloudpickle does that, so
    joblib's workers do, and dill. Over there each of these is a function that does nothing, made from builtins alone:
    wf does not have to be installed there, and the observer, with its open files, never travels. It is a `partial`,
    so a call puts no frame between the script and the hook."""

    def __reduce__(self):
        return (eval, (self.away,))

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self


def _o_port(f, away):
    p = _OPort(f)
    p.away = away
    return p


def _o_payload(ap, size):
    """What identifies the content of a file whose bytes also hold the time it was written: the checksum and length a
    gzip file ends with; the checksums of a zip's members (a workbook, an npz), but for the member that is only dates.
    None for any other file: its bytes are its content."""
    try:
        with open(ap, "rb") as f:
            magic = f.read(4)
            if magic[:3] == b"\x1f\x8b\x08" and size >= 18:
                f.seek(-8, 2)
                return "gzip:" + f.read(8).hex()
        if magic == b"PK\x03\x04":
            import zipfile
            with zipfile.ZipFile(ap) as z:
                return "zip:" + _sha(json.dumps(sorted([i.filename, i.CRC, i.file_size] for i in z.infolist()
                                                        if i.filename != "docProps/core.xml")))[:32]
    except Exception:
        pass
    return None


class _OTee:
    """sys.stdout while an observed script runs: every character goes where it was going, and the tail is kept for
    the ledger. A quiet run (cold verification) keeps the tail and shows nothing."""

    def __init__(self, real, quiet):
        self._real, self._quiet = real, quiet
        self._tail, self._n, self._new, self._m = collections.deque(), 0, collections.deque(), 0

    def write(self, s):
        if not isinstance(s, str):
            return self._real.write(s)  # the stream's own TypeError
        self._tail.append(s)
        self._new.append(s)
        self._n += len(s)
        self._m += len(s)
        while self._n > 16384 and len(self._tail) > 1:
            self._n -= len(self._tail.popleft())
        while self._m > 4096 and len(self._new) > 1:
            self._m -= len(self._new.popleft())
        return len(s) if self._quiet else self._real.write(s)

    def flush(self):
        return self._real.flush()

    def __getattr__(self, name):
        return getattr(self._real, name)

    def tail(self, n):
        return "".join(self._tail)[-n:]

    def since(self):
        s = "".join(self._new)[-1500:]
        self._new.clear()
        self._m = 0
        return s


class _Observer:
    """The hooks of one observed run. `cur` holds, for each scope, the latest recorded version of each name as
    (node key, content hash): no value is kept, so the script's objects live and die as they would without wf."""

    def __init__(self, P, G, path, tee, own=None):
        self.P, self.G, self.tee = P, G, tee
        self.own = own        # keys this script's own runs hold in full; None: every run in the ledger is its own
        self.pid = os.getpid()  # a process the script forks computes on its own: it records nothing
        self.file, self.script, self.here = path, os.path.realpath(path), os.path.realpath(os.path.dirname(path))
        n = len(P["scopes"])
        self.cur, self.entered, self.ret_keys, self.ctx = [dict() for _ in range(n)], [0] * n, {}, [""] * n
        self.deep = [0] * n  # how many calls down from the script's top level a scope runs
        self.raw = os.path.dirname(path)
        self.off, self.faults, self.busy = False, [], False  # busy: in a hook, where the files opened are wf's own
        self.t0 = self.t_last = time.perf_counter()
        self.t_wall = time.time_ns()  # when the statement now running began, on the clock files are stamped with
        self.t_obs = 0.0
        self.cost, self.opened, self.refs, self.rh, self.wh, self.carry = {}, [], {}, {}, {}, []
        self.outs, self.named, self.held_n = {}, {}, {}
        self.mods, self.codes, self.origin, self.fseen = {}, {}, {}, {}
        self.n = collections.Counter()
        self.differs, self.failed_assert = [], None
        self._skip_roots = None

    # ---- hooks: never raise

    def hook(self, sid, k, env):
        if os.getpid() != self.pid:
            return
        t = time.perf_counter()
        self.busy = True
        try:
            if not self.off:
                sc = self.P["scopes"][sid]
                if k == -1:
                    fr = sys._getframe(1).f_back  # the frame that called the function this hook is in
                    self._enter(sc, env, fr.f_lineno if fr is not None else None, fr.f_code.co_name if fr is not None else None)
                elif sid == 0 or 1 <= self.entered[sid] <= 4:  # a function is followed through its first four calls
                    self._visit(sc, sc["points"][k], env, t)
        except Exception as ex:
            self._fault(ex, sid, k)
        finally:
            self.busy = False
            self.t_last = time.perf_counter()
            self.t_wall = time.time_ns()
            self.t_obs += self.t_last - t

    def ret(self, sid, r, value, env):
        try:
            if not self.off and 1 <= self.entered[sid] <= 4 and os.getpid() == self.pid:
                sc = self.P["scopes"][sid]
                rt = sc["rets"][r]
                names = [rt["name"]] if rt["name"] else sorted(rt["loads"])
                self.ret_keys[sid] = [c[0] for c in (self._cur(sc, n) for n in names) if c]
        except Exception as ex:
            self._fault(ex, sid, None)
        return value

    def held(self, aid):
        if os.getpid() == self.pid:
            self.held_n[aid] = self.held_n.get(aid, 0) + 1

    def _fault(self, ex, sid, k):
        line = None
        try:
            line = self.P["scopes"][sid]["points"][k]["line"] if k is not None and k >= 0 else None
        except Exception:
            pass
        self.faults.append("%s: %s%s" % (type(ex).__name__, tty(ex, 120), " (line %d)" % line if line else ""))
        if len(self.faults) >= 5:
            self.off = True

    # ---- names

    def _home(self, sc, n):
        return sc["sid"] if sc["sid"] and n in sc["locals"] else 0

    def _cur(self, sc, n):
        return self.cur[self._home(sc, n)].get(n)

    def _val(self, sc, n, env):
        return (env if self._home(sc, n) else self.G).get(n, _O_MISSING)

    def _qn(self, sc, n):
        h = self._home(sc, n)
        return "%s.%s" % (self.P["scopes"][h]["label"], n) if h and n in self.P["clash"] else n

    def _data(self, sc, n, v):
        """Is this name a value of the analysis: not code, not a file handle, not something an import bound."""
        if n.startswith("__") or isinstance(v, _O_CODE) or isinstance(v, io.IOBase):
            return False
        return n not in self.P["scopes"][self._home(sc, n)]["imported"]

    def _as_recorded(self, v):
        """The value as the record holds it: a path under the script's folder is written relative to the folder, alone
        or one level into a list or a dict, so the record says the same thing wherever the folder is."""
        def rel(x):
            if isinstance(x, (str, os.PathLike)) and not isinstance(x, type):
                s = x if isinstance(x, str) else os.fspath(x)
                if isinstance(s, str):
                    for h in (self.raw, self.here):
                        if s == h or s.startswith(h + os.sep):
                            return "." + s[len(h):].replace(os.sep, "/")
            return x
        if isinstance(v, (str, os.PathLike)):
            return rel(v)
        if type(v) in (list, tuple) and len(v) <= 64:
            new = [rel(x) for x in v]
            return type(v)(new) if any(a is not b for a, b in zip(new, v)) else v
        if type(v) is dict and len(v) <= 64:
            new = {k: rel(x) for k, x in v.items()}
            return new if any(new[k] is not v[k] for k in v) else v
        return v

    def _hash(self, home, n, v):
        t = time.perf_counter()
        try:
            oh = chash(v)
        except Exception:  # not picklable: a connection, a generator, a lock. Its identity is its type
            oh = "opaque:" + _sha(type(v).__module__ + "." + type(v).__qualname__)[:24]
        self.cost[(home, n)] = time.perf_counter() - t
        return oh

    def _afford(self, home, n):
        """Re-hash a value a statement only read? Always when it is cheap, otherwise while observing has cost less
        than a quarter second plus a tenth of the run."""
        c = self.cost.get((home, n), 0.0)
        return c < 0.002 or self.t_obs + c < 0.25 + 0.1 * (time.perf_counter() - self.t0)

    # ---- files

    def _roots(self):
        if self._skip_roots is None:
            roots = {sys.prefix, sys.base_prefix, sys.exec_prefix, tempfile.gettempdir(), os.path.dirname(os.__file__)}
            self._skip_roots = tuple(sorted({os.path.realpath(r) + os.sep for r in roots if r} | {
                "/dev/", "/proc/", "/sys/", "/etc/", "/usr/", "/System/", "/Library/", "/private/var/", "/var/"}))
        return self._skip_roots

    def _wanted(self, path):
        """The absolute path of a file that belongs to the analysis, or None: not Python's own files, not a temp
        file, not a hidden folder, not code."""
        try:
            ap = os.path.realpath(os.fsdecode(path))
        except Exception:
            return None
        if ap.endswith((".py", ".pyc", ".pyo", ".so", ".pyd", ".dylib", ".pyi", ".dll")) or ap == self.script:
            return None
        inside = ap.startswith(self.here + os.sep)
        rel = ap[len(self.here) + 1:] if inside else ap
        if any(part.startswith(".") or part == "__pycache__" for part in rel.split(os.sep)[:-1 if inside else None] if part):
            return None
        if not inside and ap.startswith(self._roots()):
            return None
        return ap

    def _rel(self, ap):
        if ap.startswith(self.here + os.sep):
            return ap[len(self.here) + 1:].replace(os.sep, "/")
        return ap

    def _files(self):
        """(files read, files written) since the last hook, as absolute paths, each once, in order."""
        got, self.opened = self.opened, []
        reads, writes = [], []
        for path, mode, flags in got:
            if isinstance(mode, str):
                w = any(c in mode for c in "wax+")
            else:
                w = bool((flags or 0) & (os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC))
            ap = self._wanted(path)
            if ap is not None and ap not in (writes if w else reads):
                (writes if w else reads).append(ap)
        return [r for r in reads if r not in writes], writes

    def _ref(self, ap, named=False):
        """A file the script read, as an input: (name, key). One ref a file a run; a file this run wrote is its
        own record. `named`: python did not open it; a call was handed its name (obs.how "named")."""
        if ap in self.outs:
            return (self._rel(ap), self._out_done(ap))
        k = self.refs.get(ap)
        if k is None:
            if len(self.refs) >= 200 or not os.path.isfile(ap):
                self.n["refs_skipped"] += 1
                return None
            name = self._rel(ap)
            fpv = file_fingerprint(ap)
            k = _key("ref", name, name, fpv)
            occ = S.rocc.get(name, 0)
            S.rocc[name] = occ + 1
            if S.mem.slot_of.get(("ref", name, occ)) == k and (self.own is None or k in self.own):
                _log("ref", key=k, name=name, occ=occ, cached=True)
            else:
                _log("ref", key=k, name=name, occ=occ, location=name, fingerprint=fpv,
                     digest={"type": "ref", "location": name, "fingerprint": fpv}, out=chash([name, fpv]),
                     obs={"how": "named"} if named else None)
                if self.own is not None:
                    self.own.add(k)
            self.refs[ap] = k
        return (self._rel(ap), k)

    def _peek(self, sc, node, env, depth=0):
        """What an argument holds, read from the names as they stand and without running anything of the script's: a
        constant, a name, an attribute or an item of a plain object, a path joined with / or os.path.join, an
        f-string of those, a list of them. _O_MISSING for anything else."""
        if depth > 8:
            return _O_MISSING
        go = lambda x: self._peek(sc, x, env, depth + 1)
        if isinstance(node, ast.Constant):
            return node.value if isinstance(node.value, (str, int)) and not isinstance(node.value, bool) else _O_MISSING
        if isinstance(node, ast.Name):
            return self._val(sc, node.id, env)
        if isinstance(node, ast.Attribute):
            b = go(node.value)
            if b is _O_MISSING:
                return b
            try:
                d = vars(b)
            except Exception:
                return _O_MISSING
            return d.get(node.attr, _O_MISSING) if isinstance(d, (dict, types.MappingProxyType)) else _O_MISSING
        if isinstance(node, ast.Subscript):
            k = node.slice
            b, k = go(node.value), go(k.value if type(k).__name__ == "Index" else k)
            if type(b) in (dict, list, tuple, collections.OrderedDict) and type(k) in (str, int):
                try:
                    return b[k]
                except Exception:
                    return _O_MISSING
            return _O_MISSING
        if isinstance(node, ast.BinOp):
            a, b = go(node.left), go(node.right)
            if isinstance(node.op, ast.Div) and not isinstance(a, str) and _o_text(a) is not None and _o_text(b) is not None:
                return os.path.join(_o_text(a), _o_text(b))
            if isinstance(node.op, ast.Add) and isinstance(a, str) and isinstance(b, str):
                return a + b
            return _O_MISSING
        if isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant):
                    parts.append(str(v.value))
                    continue
                x = go(v.value) if isinstance(v, ast.FormattedValue) and v.conversion == -1 and v.format_spec is None else None
                t = str(x) if type(x) is int else _o_text(x)
                if t is None:
                    return _O_MISSING
                parts.append(t)
            return "".join(parts)
        if isinstance(node, (ast.List, ast.Tuple)) and len(node.elts) <= 50:
            return [go(x) for x in node.elts]
        if isinstance(node, ast.Call) and not node.keywords and 1 <= len(node.args) <= 6:
            fn = go(node.func)
            parts = [_o_text(go(a)) for a in node.args]
            if all(t is not None for t in parts):
                if fn is os.path.join or (isinstance(fn, type) and (fn.__module__ or "").split(".")[0] == "pathlib"):
                    return os.path.join(*parts)
                if len(parts) == 1 and any(fn is g for g in (os.path.expanduser, os.path.abspath, os.path.normpath)):
                    return os.path.expanduser(parts[0])
        return _O_MISSING

    def _outside(self, sc, f, env):
        """Whether what a call names is code outside python's own library and outside the script: an installed
        package or a helper module. Such code can read a file it is handed without python opening it."""
        while isinstance(f, ast.Attribute):
            f = f.value
        v = self._val(sc, f.id, env) if isinstance(f, ast.Name) else _O_MISSING
        if v is _O_MISSING:
            return False
        name = v.__name__ if isinstance(v, types.ModuleType) else getattr(v, "__module__", None) \
            if isinstance(v, (types.FunctionType, types.BuiltinFunctionType, types.MethodType, type)) else type(v).__module__
        top = name.split(".")[0] if isinstance(name, str) else "builtins"
        if top not in self.origin:
            self.origin[top] = "std" if top in ("builtins", "__main__") or top not in sys.modules else _o_origin(sys.modules[top])
        return self.origin[top] in ("pkg", "own")

    def _under(self, d):
        """The files below a folder that was handed to a reader (a dataset kept as a folder of files): at most 200,
        four levels down, hidden ones aside."""
        out = []
        for at, dirs, names in os.walk(d):
            dirs[:] = [] if at[len(d):].count(os.sep) >= 4 else sorted(x for x in dirs if not x.startswith(".") and x != "__pycache__")
            for x in sorted(names):
                if not x.startswith("."):
                    out.append(os.path.join(at, x))
                    if len(out) >= 200:
                        return out
        return out

    def _named(self, sc, p, env):
        """Files a statement names without python opening them (a native reader such as pyarrow, polars or duckdb, or
        a helper that calls one), as (files a reader was given, files other outside code was handed, files it wrote).
        For a call whose name says it reads: the statement's text constants, the text or path values of the names it
        reads (a list of paths it uses whole too), the file names inside a query, and what each argument holds: a
        file, a pattern (the files it matches) or a folder (the files below it). For any other function of an
        installed package or a helper module: the files its arguments hold, and only those; a class built from file
        names holds them and reads nothing. A file whose time of writing moved while the
        statement ran was written by it, whatever the call is named."""
        wide, narrow = [], []
        if p["reader"]:
            for c in p["texts"]:
                wide.append((c, "t"))
            for n in p["loads"]:
                v = self._val(sc, n, env)
                if isinstance(v, (str, os.PathLike)) and not isinstance(v, type):
                    wide.append((os.fspath(v) if not isinstance(v, str) else v, "t"))
                elif type(v) in (list, tuple) and 0 < len(v) <= 200 and n in p["whole"]:  # the paths a loop reads one by one
                    ts = [_o_text(x) for x in v]
                    if all(t is not None for t in ts):
                        wide += [(t, "f") for t in ts]
        for last, f, args in p["sites"]:
            rd = bool(_O_READER.search(last) or _O_FILECLS.search(last))
            if not rd and (not self._outside(sc, f, env) or isinstance(self._peek(sc, f, env), type)):
                continue  # python's own library, the script's own code, or a class built from file names (a config)
            for a in args:
                v = self._peek(sc, a, env)
                for x in (v if isinstance(v, list) else [v])[:200]:
                    t = _o_text(x)
                    if t:
                        (wide if rd else narrow).append((t, "a" if rd else "f"))
        out = ([], [], [])
        seen = set()

        def take(full, where):
            ap = self._wanted(full)
            if ap is None or ap in seen:
                return
            seen.add(ap)
            try:
                at = os.stat(ap).st_mtime_ns
            except OSError:
                return
            # written while this statement ran, and not a file an earlier statement of this run is known to have written
            new = at >= self.t_wall - 10000000 and self.fseen.get(ap) != at and ap not in self.outs
            self.fseen[ap] = at
            out[2 if new else where].append(ap)

        for c, kind in wide + narrow:
            if not isinstance(c, str) or len(c) > 4000:
                continue
            where = 0 if (c, kind) in wide else 1
            toks = [(c, kind)] if len(c) < 300 and "\n" not in c else []
            if kind == "t" and (" " in c or "'" in c) and not _O_WRITES.search(c):  # a query: the files it names
                toks += [(t, "f") for t in _O_FILE_TOKEN.findall(c)]
                toks += [(a or b, "g") for a, b in _O_QUOTED.findall(c) if _O_GLOB.search(a or b)]
            for tok, k in toks:
                for base in (None, self.here):
                    full = tok if base is None else os.path.join(base, tok)
                    try:
                        if os.path.isfile(full):
                            hits = [full]
                        elif k in "ag" and _O_GLOB.search(tok):
                            hits = sorted(x for x in glob.glob(full, recursive=True) if os.path.isfile(x))[:200]
                        elif k == "a" and os.path.isdir(full):
                            hits = self._under(full)
                        else:
                            hits = []
                    except (OSError, ValueError):
                        hits = []
                    for h in hits:
                        take(h, where)
                    if hits:
                        break
        return out

    def _file_value(self, ap):
        """What a written file holds, as (content hash, digest): the parsed value of a small JSON file, so a number in
        it can be compared between runs; for anything else its size, lines and first lines."""
        size = os.path.getsize(ap)
        fpv = _o_payload(ap, size) or file_fingerprint(ap)
        if fpv.startswith("size:"):  # too large to read on every run: when it was written is not what it holds
            fpv = "size:%d" % size
        dg = {"type": "file", "bytes": size}
        if size <= 1 << 20:
            try:
                with io.open(ap, encoding="utf-8") as f:
                    text = f.read()
            except (OSError, UnicodeError):
                return chash(fpv), dg
            if ap.endswith(".json"):
                try:
                    v = json.loads(text)
                    return chash(v), digest(v)
                except (ValueError, RecursionError):
                    pass
            lines = text.splitlines()
            dg.update(lines=len(lines), head=[x[:200] for x in lines[:5]])
        return chash(fpv), dg

    # ---- records

    def _emit(self, qn, var, key, oh, dg, ins, p, how, scope, dur=None, printed=None, fp=None, extra=None):
        """One version of one name: a step event the first time the ledger sees this key; afterwards the short event
        and a verify event that says whether the value is the recorded one."""
        occ = S.occ.get(qn, 0)
        S.occ[qn] = occ + 1
        first = S.idx.get(key)
        have = first is not None and first.get("status") == "ok" and isinstance(first.get("digest"), dict)
        seen, inputs = set(), []
        for a, k in ins:
            if k not in seen and k != key:
                seen.add(k)
                inputs.append({"key": k, "arg": a})
        obs = {"how": how, "line": p.get("line"), "scope": scope}
        obs.update(extra or {})
        full = dict(key=key, name=qn, occ=occ, fn=p.get("fn") or "expr", src=p.get("src") or "", inputs=inputs, params={},
                    dur_ms=dur, stdout=printed or None, fp=fp or None, var=var, status="ok", out=oh, digest=dg, obs=obs)
        self.n["results"] += 1
        if not have:
            _log("step", **full)
            self.n["new"] += 1
            if self.own is not None:
                self.own.add(key)
            return key
        v = verdict(oh, dg, first["out"], first["digest"])
        ok = v in ("identical", "equal within tolerance")
        if ok and self.own is not None and key not in self.own:
            _log("step", **full)  # recorded by another script of this folder: this script's record holds it too (S91)
            self.own.add(key)
            self.n["same"] += 1
        elif ok:
            _log("step", key=key, name=qn, occ=occ, cached=True, var=var)
            self.n["same"] += 1
        else:
            self.differs.append({"name": qn, "key": key, "verdict": v, "was": {"kind": "step", "digest": first["digest"],
                                 "out": first["out"]}, "now": {"kind": "step", "digest": dg, "out": oh},
                                 "ins": [i["key"] for i in inputs], "run": first.get("run"), "how": how,
                                 "line": p.get("line")})
            _log("step", **full)
        _log("verify", key=key, name=qn, occ=occ, ok=ok, out=oh, expected=first["out"], dur_ms=dur or 0,
             exact=v == "identical", verdict=v)
        return key

    def _put(self, sc, n, v, p, how, ins, oh=None, dur=None, printed=None, fp=None):
        home = self._home(sc, n)
        v = self._as_recorded(v)
        if oh is None:
            oh = self._hash(home, n, v)
        if _O_EMPTY.search(p.get("fn") or ""):  # np.empty: memory nobody has written yet, different every run
            oh = "opaque:" + _sha("uninitialised")[:24]
        try:
            dg = digest(v)
        except Exception as ex:
            dg = {"type": type(v).__name__, "repr": "(could not be described: %s)" % type(ex).__name__}
        if isinstance(dg.get("repr"), str):
            dg["repr"] = _O_ADDRESS.sub("", dg["repr"])
        qn = self._qn(sc, n)
        if how == "seen":
            key = _key("obs", qn, "seen", oh)
        else:
            key = _key("obs", qn, self.ctx[sc["sid"]], p["sha"], sorted(set(ins)), sorted((fp or {}).items()))
        self._emit(qn, n, key, oh, dg, ins if how != "seen" else [], p if how != "seen" else {"line": p.get("line"), "fn": "seen"},
                   how, self.P["scopes"][home]["label"], dur, printed, fp if how != "seen" else None,
                   {"depth": self.deep[home]} if self.deep[home] else None)
        self.cur[home][n] = (key, oh)
        return (n, key)

    def _decide(self, sc, n, v, p):
        """A setting: the decide event a script of verbs writes. False when the value is not plain JSON after all."""
        try:
            value = json.loads(json.dumps(v, allow_nan=False))
        except Exception:
            return False
        qn = self._qn(sc, n)
        key = _key("decision", qn, value)
        cur = S.dec_cur.get(qn)
        oh = chash(value)
        if cur == key:
            _log("decide", key=key, name=qn, cached=True)
        else:
            _log("decide", key=key, name=qn, value=value, why=p["setting"]["why"] or None, revises=cur,
                 digest=digest(value), out=oh, obs={"how": "setting", "line": p["line"]})
            self.n["settings_new"] += 1
            S.dec_cur[qn] = key
        S.decided.add(qn)
        self.n["settings"] += 1
        self.cur[self._home(sc, n)][n] = (key, oh)
        return True

    def _check(self, a, ok, keys, detail):
        keys = list(dict.fromkeys(keys)) or [NO_RESULT]
        ident = _key("check", a["name"], keys, a["src"])
        same = S.seen.get(ident, "never") == bool(ok)
        _log("check", name=a["name"], on=keys, ok=bool(ok), kind="contract", blocking=False, src=a["src"],
             detail=detail or None, ident=ident, cached=True if same else None, obs={"line": a["line"]})
        self.n["checks_ok" if ok else "checks_bad"] += 1

    def _fp(self, sc, p, env):
        """The code a statement ran besides itself: the script's own functions it reaches, by the hash of their
        source, and the modules it reaches that are the analysis's own code, each by the hash of its file, with the
        modules of that kind it uses in turn. Own code is a module beside the script, and any module whose file is
        neither python's own library, nor an installed package, nor wf: a helper kept in a skill's folder is one."""
        fp = dict(p["fp"])
        for n in p["loads"]:
            v = self._val(sc, n, env)
            if v is _O_MISSING:
                continue
            name = v.__name__ if isinstance(v, types.ModuleType) else getattr(v, "__module__", None) \
                if isinstance(v, (types.FunctionType, type)) else type(v).__module__
            if isinstance(name, str) and name not in ("builtins", "__main__"):
                hit = self.codes.get(name)
                if hit is None:
                    try:
                        hit = self._code(name)
                    except Exception:
                        hit = {}
                    self.codes[name] = hit
                fp.update(hit)
        return fp

    def _code(self, name):
        """{"module:<name>": hash} for a module and the own-code modules it reaches; empty when it is not own code."""
        out, todo, seen = {}, [name], set()
        while todo and len(seen) < 200:
            m = todo.pop()
            if m in seen:
                continue
            seen.add(m)
            if m not in self.mods:
                self.mods[m] = self._mod(m)
            sha, reach = self.mods[m]
            if sha:
                out["module:" + m] = sha
                todo += reach
        return out

    def _mod(self, name):
        """(the hash of an own-code module's file or None, the modules its globals reach)."""
        m = sys.modules.get(name)
        f = getattr(m, "__file__", None) if m is not None and m is not sys.modules.get("__main__") else None
        if not isinstance(f, str) or not f.endswith(".py") or name.split(".")[0] in ("wf", "__wf__", "__main__"):
            return None, []
        rp, origin = os.path.realpath(f), _o_origin(m)
        beside = rp.startswith(self.here + os.sep) and origin != "pkg" and os.sep + ".wf" + os.sep not in rp
        if origin == "wf" or not (beside or origin == "own"):
            return None, []
        with io.open(rp, "rb") as fh:
            sha = _sha(fh.read().decode("utf-8", "replace"))[:16]
        reach = []
        for v in list(vars(m).values()):
            if isinstance(v, types.ModuleType):
                reach.append(v.__name__)
            elif isinstance(v, (types.FunctionType, type)) and isinstance(getattr(v, "__module__", None), str) and v.__module__ != name:
                reach.append(v.__module__)
        return sha, reach

    # ---- a call of an observed function

    def _enter(self, sc, env, line, where):
        sid = sc["sid"]
        self.entered[sid] += 1
        if self.entered[sid] > 4:
            return
        self.cur[sid] = {}
        sites = sc.get("sites") or []
        if len(sites) > 1:  # which of its calls is this: the one on the line the caller is at
            sites = [s for s in sites if s["lines"][0] <= (line or -1) <= s["lines"][1]
                     and self.P["scopes"][s["sid"]]["label"] == where]
        site = sites[0] if sites else {}
        bind = site.get("bind") or {} if len(sites) == 1 else {}
        caller = self.P["scopes"][site["sid"]] if site else None
        code = self.P["scopes"][site["sid"]]["points"][site["k"]]["fp"] if site and site["k"] is not None else {}
        # a value made in this call is keyed by the call: the call above it, the place, the arguments as written, and
        # the code the calling statement reaches (a function passed in is code the callee runs)
        self.deep[sid] = self.deep[site["sid"]] + 1 if site else 1
        self.ctx[sid] = _key("call", self.ctx[site["sid"]] if site else "", site.get("sha") or sc["label"],
                             sorted((p, b["src"]) for p, b in bind.items()), sorted(code.items()))
        for pn, b in sorted(bind.items()):
            v = env.get(pn, _O_MISSING)
            if v is _O_MISSING or not self._data(sc, pn, v):
                continue
            c = self._cur(caller, b["name"]) if b["name"] else None
            if c:
                self.cur[sid][pn] = c  # the caller's own value under the parameter's name
                continue
            ins = [(n, c[0]) for n in sorted(b["loads"]) for c in [self._cur(caller, n)] if c]
            self._put(sc, pn, v, {"sha": b["sha"], "src": b["src"], "line": b["line"], "fn": "argument"}, "argument", ins)

    # ---- a statement

    def _visit(self, sc, p, env, now):
        sid = sc["sid"]
        dur = max(0, int((now - self.t_last) * 1000))
        printed = self.tee.since() if self.tee is not None else ""
        reads, writes = self._files()
        loads = p["loads"] | p["free"]
        stored = set(p["stores"])
        for n in p["loop"] - stored:
            if self._cur(sc, n) is not None or n in p["live"]:
                stored.add(n)
        # 1. a value read here that no statement was seen to bind is recorded as it stands
        for n in sorted(loads - stored - p["loop"]):
            if self._cur(sc, n) is None:
                v = self._val(sc, n, env)
                if v is not _O_MISSING and self._data(sc, n, v):
                    self._put(sc, n, v, p, "seen", [])
        # 2. what the statement was computed from, as it stood before the statement
        ins = []
        for n in sorted(loads):
            c = self._cur(sc, n)
            if c is not None:
                ins.append((n, c[0]))
            ins += self.rh.get((self._home(sc, n), n), [])
        new_refs = [r for r in (self._ref(ap) for ap in reads) if r]
        soft = []  # files a call was only handed: they feed what this statement makes, and nothing later
        if p["reader"] or p["sites"]:
            given, handed, wrote = self._named(sc, p, env)
            for ap in wrote:  # a native writer: the file is this statement's own, not an input
                if ap not in writes and ap not in reads:
                    writes.append(ap)
            for ap in given + handed:
                if ap not in reads and ap not in writes and ap not in self.outs:
                    r = self._ref(ap, True)
                    if r and r not in new_refs:
                        new_refs.append(r)
                        if ap in handed:
                            soft.append(r)
        for sid2 in p["calls"]:
            ins += [(self.P["scopes"][sid2]["label"] + "()", k) for k in self.ret_keys.pop(sid2, [])]
        ins += new_refs + self.carry
        if p["kind"] == "assert":
            self._check(self.P["asserts"][p["aid"]], True, [k for _a, k in ins], None)
            return
        fp = self._fp(sc, p, env)
        # 3. the names it bound, and the objects it changed in place
        made, handle = [], False
        for n in sorted(stored) + sorted((p["mut"] | p["meth"] | loads) - stored):
            v = self._val(sc, n, env)
            if v is _O_MISSING:
                continue
            home = self._home(sc, n)
            if n in stored and isinstance(v, io.IOBase):  # a file handle: what is read or written through it
                if new_refs:
                    self.rh[(home, n)] = list(new_refs)
                for ap in writes:
                    self.wh[(home, n)] = ap
                handle = True
                continue
            if not self._data(sc, n, v):
                continue
            had = self.cur[home].get(n)
            if n in stored:
                if p.get("setting") and p["setting"]["name"] == n and self._decide(sc, n, v, p):
                    made.append((n, self.cur[home][n][0]))
                    continue
                made.append(self._put(sc, n, v, p, "bound", ins, None, dur, printed if not made else None, fp))
                continue
            if had is None or _o_fixed(v):
                continue
            if n not in p["mut"] and not self._afford(home, n):
                self.n["unchecked"] += 1
                continue
            oh = self._hash(home, n, self._as_recorded(v))
            if oh == had[1]:
                continue
            made.append(self._put(sc, n, v, p, "changed", ins, oh, dur, printed if not made else None, fp))
            ns = env if home else self.G
            for m, c in list(self.cur[home].items()):  # another name of the same object changed with it
                if m != n and c[1] == had[1] and ns.get(m, _O_MISSING) is v:
                    made.append(self._put(sc, m, v, p, "changed", ins, oh, dur, None, fp))
        if made:
            self.carry = []
        elif new_refs and not handle:
            kept = [r for r in new_refs if r not in soft]
            self.carry = [r for r in self.carry if r not in kept] + kept
        # 4. files it wrote, now or through a handle opened earlier
        if p["has_call"]:
            for c in p["texts"]:
                if len(c) < 300 and "\n" not in c:
                    self.named[os.path.realpath(os.path.join(self.here, c))] = (p, list(ins) + made, sc["label"])
        for ap in writes:
            o = self.outs.setdefault(ap, {"p": p, "ins": [], "scope": sc["label"]})
            o["ins"] += [i for i in ins + made if i not in o["ins"]]
        for n in loads:
            ap = self.wh.get((self._home(sc, n), n))
            if ap in self.outs:
                o = self.outs[ap]
                o["ins"] += [i for i in ins + made if i not in o["ins"]]

    def _out_done(self, ap):
        """Record a file the script wrote: its content, and the values the statements that wrote it read."""
        o = self.outs[ap]
        if o.get("key") or not os.path.isfile(ap):
            return o.get("key")
        oh, dg = self._file_value(ap)
        name, p = self._rel(ap), o["p"]
        ins = [i for i in o["ins"] if i[0] != name]
        o["key"] = key = _key("obs", "file", name, p["sha"], sorted(set(ins)))
        self._emit(name, None, key, oh, dg, ins, {"line": p["line"], "fn": "write", "src": p["src"]}, "wrote", o["scope"])
        return key

    # ---- the end of the run

    def unsettled(self):
        """(alarms, causes, notes) among the values that are not what the record holds for the same code and inputs.
        An alarm is a difference in something the run leaves behind: a file it wrote or, when it wrote none, the last
        value of a name. A file of a format that keeps a date, a counter or a random id (`_O_STAMPED`) never has the
        same bytes twice, so it counts only when a value that went into it differs too. `causes` gives, for an alarm's key, the differing values it follows that follow no other. A
        note is any other difference: a value that differed on the way while what was left behind did not."""
        by = {d["key"]: d for d in self.differs}
        wrote = any(o.get("key") for o in self.outs.values())
        last = {c[0] for cur in self.cur for c in cur.values()}

        def left(d):
            if not wrote:
                return d["key"] in last
            if d["how"] != "wrote":
                return False
            return os.path.splitext(d["name"])[1][1:].lower() not in _O_STAMPED or any(k in by for k in d["ins"])

        alarms = [d for d in self.differs if left(d)]
        causes, chain = {}, set()
        for a in alarms:
            seen, todo, first = {a["key"]}, [a], []
            while todo:
                d = todo.pop()
                up = [by[k] for k in d["ins"] if k in by and k not in seen]
                seen.update(u["key"] for u in up)
                todo += up
                if not up and d not in first:
                    first.append(d)
            causes[a["key"]] = first
            chain |= seen
        return alarms, causes, [d for d in self.differs if d["key"] not in chain]

    def failed(self, ex, tb):
        """The run ended in an exception: an assert that failed is a check that failed."""
        try:
            line = None
            while tb is not None:
                if tb.tb_frame.f_code.co_filename == self.file:
                    line = tb.tb_lineno
                tb = tb.tb_next
            aid = self.P["assert_at"].get(line) if isinstance(ex, AssertionError) else None
            if aid is not None:
                a = self.P["asserts"][aid]
                sc = self.P["scopes"][a["sid"] or 0]
                keys = [c[0] for c in (self._cur(sc, n) for n in sorted(a["loads"])) if c]
                self._check(a, False, keys, str(ex)[:300] or "the assertion is false")
                self.failed_assert = a["name"]
        except Exception as e2:
            self._fault(e2, 0, None)

    def finish(self, changed=()):
        """After the script: the asserts that held outside the observed flow, and the files it wrote. `changed` names
        the files beside the script whose content is new, for a writer python did not open the file for."""
        try:
            for aid, n in sorted(self.held_n.items()):
                a = self.P["asserts"][aid]
                keys = [c[0] for c in (self.cur[0].get(x) for x in sorted(a["loads"])) if c]
                self._check(a, True, keys, "held %d time%s" % (n, "" if n == 1 else "s"))
            for name in changed:
                ap = os.path.realpath(os.path.join(self.here, name))
                if ap not in self.outs and self._wanted(ap):
                    p, ins, scope = self.named.get(ap) or ({"line": None, "sha": "", "src": "", "fn": "write"}, [], "<module>")
                    self.outs[ap] = {"p": p, "ins": list(ins), "scope": scope}
            for ap in list(self.outs):
                self._out_done(ap)
        except Exception as ex:
            self._fault(ex, 0, None)


def observe_report(ob, run, cold, err, passive=False, told=()):
    """The lines an observed run adds after the script's own output: one line that counts what was recorded, and a
    line for each thing that needs a look. `ob` is None for a script that ran without hooks. A passive run
    (`wf run`) says nothing, unless what it wrote is not what the record holds for the same code and inputs."""
    if ob is None:
        return [] if passive else ["wf run %d: the script ran as it is; wf could not follow its statements, so only the "
                                   "run and the files it wrote are recorded" % run]
    n = ob.n
    alarms, causes, notes = ob.unsettled()
    if passive:  # said once: `told` holds what already differed in an earlier run of the same code and inputs
        alarms = [d for d in alarms if d["key"] not in told]
    if cold and not err:
        head = "wf run %d (cold verification): %d of %d results reproduced" % (run, n["same"], n["same"] + len(ob.differs))
        if n["new"]:
            head += "; %d new" % n["new"]
    else:
        bits = ["%d result%s" % (n["results"], "" if n["results"] == 1 else "s")]
        if n["same"] or ob.differs:
            bits[0] += " (%s)" % ", ".join(x for x in ("%d new" % n["new"] if n["new"] else "",
                                                      "%d as recorded" % n["same"] if n["same"] else "",
                                                      "%d not as recorded" % len(ob.differs) if ob.differs else "") if x)
        if ob.refs:
            bits.append("%d input file%s" % (len(ob.refs), "" if len(ob.refs) == 1 else "s"))
        if n["settings"]:
            bits.append("%d setting%s" % (n["settings"], "" if n["settings"] == 1 else "s"))
        if n["checks_ok"] or n["checks_bad"]:
            bits.append("%d assert%s held" % (n["checks_ok"], "" if n["checks_ok"] == 1 else "s") +
                        (", %d FAILED" % n["checks_bad"] if n["checks_bad"] else ""))
        head = "wf run %d: %s" % (run, ", ".join(bits)) + ("; stopped by %s" % tty(err, 160) if err else "")
    out = [head]
    at = lambda d: "%s%s" % (tty(d["name"], 60), " (line %d)" % d["line"] if d.get("line") and d["how"] != "wrote" else "")
    for d in alarms[:5]:
        moved = "; ".join(_q_effect(d["was"], d["now"], 3)) if d["verdict"] == "differs" else d["verdict"]
        out.append("  ! %s is not what run %s recorded for the same code and inputs (recorded -> now: %s)"
                   % (at(d), d.get("run") or "?", tty(moved, 200)))
        first = [c for c in causes.get(d["key"], []) if c is not d]
        if first:
            out.append("    it follows %s, which differed first" % ", ".join(at(c) for c in first[:3]))
    if len(alarms) > 5:
        out.append("  ! and %d more" % (len(alarms) - 5))
    if alarms:
        out.append("    Something the record does not see decides this: a random draw without a seed, the clock, the "
                   "order of a set, a database or the network. Fix the seed or the order, or say so in the answer")
    if passive:  # to a reader who has not heard of wf: who speaks, and where the record is
        return ["wf (it records this folder's python runs in .wf/): run %d did not write what the same code wrote from "
                "the same inputs before" % run] + out[1:] if alarms and not err else []
    stamped = [d for d in notes if d["how"] == "wrote"]
    notes = [d for d in notes if d["how"] != "wrote"]
    if stamped:
        one = len(stamped) == 1
        out.append("  note: %s %s not byte for byte what was written before, and everything that went into %s is as "
                   "recorded: the format keeps a date, a counter or a random id" % (
                       ", ".join(tty(d["name"], 60) for d in stamped[:4])
                       + (" and %d more" % (len(stamped) - 4) if len(stamped) > 4 else ""),
                       "is" if one else "are", "it" if one else "them"))
    if notes:
        out.append("  note: %s differed from the record on the way, and %s" % (
            ", ".join(at(d) for d in notes[:4]) + (" and %d more" % (len(notes) - 4) if len(notes) > 4 else ""),
            "nothing written did" if not alarms and not stamped
            else "none of the above follows from %s" % ("it" if len(notes) == 1 else "them")))
    if ob.faults:
        out.append("  note: wf could not record part of this run (%s)%s" % (
            tty(ob.faults[0], 200), "; it stopped observing after %d such errors" % len(ob.faults) if ob.off else ""))
    return out


def observe_run(path, text, argv, quiet=False, own=None):
    """Run a plain script under observation, as `python script.py args` would run it. Returns (observer or None,
    error line or None, exit status the script asked for or None, the tail of what it printed)."""
    plan = code = None
    try:
        tree = ast.parse(text, path)
        plan = _o_plan(tree, text)
        code = compile(tree, path, "exec", dont_inherit=True)
    except (SyntaxError, MemoryError):
        raise
    except Exception:  # anything the instrumenter did not foresee: the script runs as it is
        plan = None
    if plan is None:
        code = compile(text, path, "exec", dont_inherit=True)
    mod = types.ModuleType("__main__")
    mod.__file__ = path
    G = mod.__dict__
    G["__builtins__"] = builtins
    tee = _OTee(sys.stdout, quiet)
    ob = _Observer(plan, G, path, tee, own) if plan is not None else None
    if ob is not None:
        G.update({_O_HOOK: _o_port(ob.hook, "lambda *a: None"), _O_RET: _o_port(ob.ret, "lambda s, r, v, *a: v"),
                  _O_HELD: _o_port(ob.held, "lambda *a: None"), _O_LOCALS: builtins.locals})
        if not _O_AUDIT[0]:
            sys.addaudithook(_o_audit)
            _O_AUDIT[0] = True
    old_main, old_argv, old_out = sys.modules.get("__main__"), sys.argv, sys.stdout
    sys.modules["__main__"], sys.argv, sys.stdout = mod, list(argv), tee
    _O_LIVE[0] = ob
    err = status = None
    try:
        exec(code, G)
    except SystemExit as ex:
        c = ex.code
        if c not in (None, 0):
            if not isinstance(c, int):
                sys.stderr.write(str(c) + "\n")
            status = c if isinstance(c, int) else 1
            err = "exit status %d" % status
    except KeyboardInterrupt:
        err, status = "KeyboardInterrupt", 130
    except BaseException as ex:
        err = "%s: %s" % (type(ex).__name__, ex) if str(ex) else type(ex).__name__
        tb = ex.__traceback__.tb_next if ex.__traceback__ is not None else None  # without wf's own frame
        try:
            tee.flush()
        except Exception:
            pass
        traceback.print_exception(type(ex), ex, tb)
        if ob is not None:
            ob.failed(ex, tb)
    finally:
        _O_LIVE[0] = None
        sys.argv, sys.stdout = old_argv, old_out
        if old_main is not None:
            sys.modules["__main__"] = old_main
        else:
            sys.modules.pop("__main__", None)
        for k in (_O_HOOK, _O_RET, _O_HELD, _O_LOCALS):
            G.pop(k, None)
    return ob, err, status, tee.tail(3000)

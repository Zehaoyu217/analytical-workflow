"""Cells: split a `# %%` script, classify each cell (record, defs, look), and read the declared plan without running it."""
import ast, re

from .base import CONTROL_KW, VERBS, WfError, tty
from .core import _sha

# ---------------------------------------------------------------- cells and runs

def read_script(path):
    """The text of a script, or a WfError whose one line says why it is not a script wf can read (A3): a folder,
    bytes that are not UTF-8, a byte order mark, a NUL byte."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except IsADirectoryError:
        raise WfError("wf: %s is a folder, not a script" % tty(path))
    except OSError as ex:
        raise WfError("wf: the script cannot be read: %s" % tty(ex.strerror or ex))
    if data.startswith(b"\xef\xbb\xbf"):
        raise WfError("wf: the script starts with a byte order mark (U+FEFF); save it as UTF-8 without one")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as ex:
        raise WfError("wf: the script is not UTF-8 text (byte %d, line %d); save it as UTF-8"
                      % (ex.start, data[:ex.start].count(b"\n") + 1))
    if "\0" in text:
        raise WfError("wf: the script has a NUL byte on line %d" % (text[:text.index("\0")].count("\n") + 1))
    return text.replace("\r\n", "\n").replace("\r", "\n")  # as open() in text mode reads it (universal newlines)


def script_cells(text):
    """split_cells, with a script that does not parse as one WfError line instead of a SyntaxError."""
    try:
        return split_cells(text)
    except SyntaxError as ex:
        raise WfError("wf: the script does not parse: %s (line %s of a cell: %s)"
                      % (tty(ex.msg, 120), ex.lineno, tty((ex.text or "").strip(), 80)))
    except (ValueError, RecursionError, MemoryError) as ex:
        raise WfError("wf: the script does not parse: %s" % tty("%s: %s" % (type(ex).__name__, ex), 160))


def script_is_plain(text):
    """True when the script records nothing through wf: it calls no verb by a name it did not bind itself, and it
    does not import wf. Such a script is plain Python, and wf observes it instead of asking it to change (contracts
    section 20). A text that does not parse raises SyntaxError."""
    tree = ast.parse(text)
    own = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            own.add(n.name)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            own.add(n.id)
        elif isinstance(n, ast.arg):
            own.add(n.arg)
        elif isinstance(n, ast.ImportFrom):
            if (n.module or "").split(".")[0] == "wf":
                return False
            own |= {a.asname or a.name for a in n.names}
        elif isinstance(n, ast.Import):
            if any(a.name.split(".")[0] == "wf" for a in n.names):
                return False
            own |= {(a.asname or a.name).split(".")[0] for a in n.names}
    return not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in VERBS and n.func.id not in own
                   for n in ast.walk(tree))


def plain_cells(text):
    """A plain script as the one cell an observed run records: the whole file, whatever `# %%` lines it has."""
    return analyze_cells([{"title": "", "src": text, "i": 0, "sha": _sha(text)[:32]}])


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
        c["i"], c["sha"] = i, _sha(c["src"])[:32]
    return analyze_cells(out)


def _walrus_out(node):
    """Targets of := inside a comprehension: Python binds them in the enclosing scope, so at module level (A3)."""
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, (ast.Lambda, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(ch, ast.NamedExpr) and isinstance(ch.target, ast.Name):
            yield ch.target.id
        yield from _walrus_out(ch)


def _stores(node):
    """Names a statement binds at module level (comprehension and lambda targets are local, so they do not count;
    a := target inside a comprehension does)."""
    if isinstance(node, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
        yield from _walrus_out(node)
        return
    if isinstance(node, (ast.Lambda, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        yield node.id
    for ch in ast.iter_child_nodes(node):
        yield from _stores(ch)


def _top_stmts(body):
    """Statements that run at module level: the cell's own, and those inside its loops, ifs, withs and trys."""
    for st in body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        yield st
        for field in ("body", "orelse", "finalbody", "handlers"):
            sub = getattr(st, field, None)
            if isinstance(sub, list):
                yield from _top_stmts(sub)


def _base_name(t):
    while isinstance(t, (ast.Attribute, ast.Subscript, ast.Starred)):
        t = t.value
    return t.id if isinstance(t, ast.Name) else None


def _cell_warnings(tree, binds, binders, bi=frozenset()):
    """What name analysis cannot see in a cell (gap 9). Cell dependencies stay over-inclusive; these are warnings.
    bi: the names that refer to the builtins module (import builtins, import builtins as b; A3)."""
    out = []
    bi = set(bi) | {"__builtins__"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            bi |= {a.asname or a.name for a in n.names if a.name == "builtins"}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names):
            out.append("from %s import * binds names that name analysis cannot see" % (n.module or "."))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("globals", "locals", "vars", "exec", "eval"):
            if n.func.id != "vars" or not n.args:
                out.append("%s() can read or bind names that name analysis cannot see" % n.func.id)
        elif isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Delete)):
            for tg in (n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target]):
                for t in (tg.elts if isinstance(tg, (ast.Tuple, ast.List)) else [tg]):
                    if isinstance(t, (ast.Attribute, ast.Subscript)) and isinstance(t.value, ast.Name) and t.value.id in bi:
                        what = t.attr if isinstance(t, ast.Attribute) else "an item"
                        out.append("changes builtins (%s), which every cell reads without name analysis seeing it" % what)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("setattr", "delattr") and n.args \
                and isinstance(n.args[0], ast.Name) and n.args[0].id in bi:
            a = n.args[1] if len(n.args) > 1 else None
            what = a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else "a name"
            out.append("changes builtins (%s) with %s(), which every cell reads without name analysis seeing it"
                       % (what, n.func.id))
    for st in _top_stmts(tree.body):
        if isinstance(st, ast.Assign):
            targets = st.targets
        elif isinstance(st, (ast.AugAssign, ast.AnnAssign)):
            targets = [st.target]
        elif isinstance(st, ast.Delete):
            targets = st.targets
        else:
            targets = []
        for tg in targets:
            for t in ([tg] if not isinstance(tg, (ast.Tuple, ast.List)) else tg.elts):
                if isinstance(t, (ast.Attribute, ast.Subscript)):
                    b = _base_name(t)
                    if b and b in binders and b not in binds:
                        how = "attribute" if isinstance(t, ast.Attribute) else "item"
                        out.append("changes %s (bound in cell %d) by %s assignment" % (b, binders[b], how))
        if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and isinstance(st.value.func, ast.Name) \
                and st.value.func.id in ("setattr", "delattr") and st.value.args:
            b = _base_name(st.value.args[0])
            if b and b in binders and b not in binds:
                out.append("changes %s (bound in cell %d) with %s()" % (b, binders[b], st.value.func.id))
    return list(dict.fromkeys(out))


def analyze_cells(cells):
    """Per cell: names it binds, names it reads, its kind, which earlier cells it depends on, and warnings."""
    binders, bi = {}, set()
    for c in cells:
        tree = ast.parse(c["src"])
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                bi |= {a.asname or a.name for a in n.names if a.name == "builtins"}
        binds, loads, verbs = set(), set(), False
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                binds.add(node.name)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                binds |= {(a.asname or a.name).split(".")[0] for a in node.names if a.name != "*"}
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
        w = _cell_warnings(tree, binds, binders, bi)
        if w:
            c["warnings"] = w
        for n in binds:
            binders[n] = c["i"]
    return cells


def call_targets(tree):
    """Where each verb call's result is stored, read from the call site (gap 10): (line, col) of the call ->
    (form, variable, detail). form: name (x = step()), key (x[k] = step(), {k: step() for ...}), seq (a list
    comprehension or x.append(step())), const (a literal list or dict of calls)."""
    out = {}

    def is_verb(n):
        return isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in VERBS

    def mark(call, form, var, detail=None):
        if is_verb(call):
            out[(call.lineno, call.col_offset)] = (form, var, detail)

    for st in _top_stmts(tree.body):
        if isinstance(st, (ast.Assign, ast.AnnAssign)) and st.value is not None:
            tgs = st.targets if isinstance(st, ast.Assign) else [st.target]
            if len(tgs) != 1:
                continue
            tg, v = tgs[0], st.value
            if isinstance(tg, ast.Name):
                if isinstance(v, ast.Call):
                    mark(v, "name", tg.id)
                elif isinstance(v, ast.ListComp):
                    mark(v.elt, "seq", tg.id)
                elif isinstance(v, ast.DictComp):
                    mark(v.value, "key", tg.id, v.key)
                elif isinstance(v, (ast.List, ast.Tuple)):
                    for i, x in enumerate(v.elts):
                        mark(x, "const", tg.id, i)
                elif isinstance(v, ast.Dict):
                    for k, x in zip(v.keys, v.values):
                        if isinstance(k, ast.Constant):
                            mark(x, "const", tg.id, k.value)
            elif isinstance(tg, ast.Subscript) and isinstance(tg.value, ast.Name) and isinstance(v, ast.Call):
                mark(v, "key", tg.value.id, tg.slice)
            elif isinstance(tg, ast.Tuple) and isinstance(v, ast.Tuple) and len(tg.elts) == len(v.elts):
                for t, x in zip(tg.elts, v.elts):
                    if isinstance(t, ast.Name):
                        mark(x, "name", t.id)
        elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call):
            c = st.value
            if isinstance(c.func, ast.Attribute) and c.func.attr == "append" and isinstance(c.func.value, ast.Name) and c.args:
                mark(c.args[0], "seq", c.func.value.id, "append")
    return out


# ---------------------------------------------------------------- static plan (no execution)

_PLAN_NO = object()


def _plan_eval(node, env):
    """Value of a small expression built from literals and loop variables, or _PLAN_NO."""
    try:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return env[node.id] if node.id in env else _PLAN_NO
        if isinstance(node, (ast.Tuple, ast.List)):
            vals = [_plan_eval(x, env) for x in node.elts]
            return _PLAN_NO if any(v is _PLAN_NO for v in vals) else (tuple(vals) if isinstance(node, ast.Tuple) else vals)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod, ast.Mult)):
            a, b = _plan_eval(node.left, env), _plan_eval(node.right, env)
            if a is _PLAN_NO or b is _PLAN_NO:
                return _PLAN_NO
            return a + b if isinstance(node.op, ast.Add) else a % b if isinstance(node.op, ast.Mod) else a * b
        if isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant):
                    parts.append(str(v.value))
                    continue
                x = _plan_eval(v.value, env)
                spec = _plan_eval(v.format_spec, env) if v.format_spec is not None else ""
                if x is _PLAN_NO or spec is _PLAN_NO:
                    return _PLAN_NO
                x = repr(x) if v.conversion == ord("r") else str(x) if v.conversion == ord("s") else x
                parts.append(format(x, spec))
            return "".join(parts)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("str", "int") and len(node.args) == 1:
            x = _plan_eval(node.args[0], env)
            return _PLAN_NO if x is _PLAN_NO else (str(x) if node.func.id == "str" else int(x))
    except Exception:
        return _PLAN_NO
    return _PLAN_NO


def _literal_items(node, consts):
    """The items of a literal iterable (a literal list, tuple, set or dict, range of literals, or a name bound to
    one), or None."""
    try:
        if isinstance(node, ast.Name):
            v = consts.get(node.id, _PLAN_NO)
            if v is _PLAN_NO:
                return None
            return list(v) if isinstance(v, (list, tuple, dict, set, frozenset, str)) else None
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            args = [ast.literal_eval(a) for a in node.args]
            if node.func.id == "range":
                return list(range(*args))
            if node.func.id == "enumerate" and len(node.args) == 1:
                inner = _literal_items(node.args[0], consts)
                return None if inner is None else list(enumerate(inner))
            return None
        v = ast.literal_eval(node)
        return list(v) if isinstance(v, (list, tuple, dict, set, frozenset)) else None
    except Exception:
        return None


def _plan_bind(target, item, env):
    if isinstance(target, ast.Name):
        env[target.id] = item
        return True
    if isinstance(target, (ast.Tuple, ast.List)) and isinstance(item, (tuple, list)) and len(item) == len(target.elts):
        return all(_plan_bind(t, x, env) for t, x in zip(target.elts, item))
    return False


def static_plan(cells):
    """Read the script without running it: which results it declares, their inputs and their exit conditions.
    A `for` loop over a literal iterable declares one node per item (gap 10); other loops and comprehensions
    declare one dynamic node."""
    docs, known, consts = {}, {}, {}
    nodes, checks, claims = [], [], []
    for c in cells:
        for n in ast.walk(ast.parse(c["src"])):
            if isinstance(n, ast.FunctionDef):
                docs[n.name] = (ast.get_docstring(n) or "").strip().split("\n")[0]

    def ids():
        return {n["id"] for n in nodes}

    def refs(node, env):
        out, have, queue = [], ids(), [node]

        def add(x):
            for y in (x if isinstance(x, list) else [x]):
                if y not in out:
                    out.append(y)

        while queue:  # breadth first, like ast.walk
            n = queue.pop(0)
            if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
                sub = _plan_eval(n.slice, env)
                if sub is not _PLAN_NO and "%s[%s]" % (n.value.id, sub) in have:
                    add("%s[%s]" % (n.value.id, sub))
                    queue.append(n.slice)
                    continue
            if isinstance(n, ast.Name) and n.id in known:
                add(known[n.id])
            queue.extend(ast.iter_child_nodes(n))
        return out

    def const(node, env, default=None):
        if node is None:
            return default
        v = _plan_eval(node, env)
        if v is not _PLAN_NO:
            return v
        if isinstance(node, ast.JoinedStr):
            return "".join(v.value if isinstance(v, ast.Constant) else "*" for v in node.values)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)) and isinstance(node.left, ast.Constant):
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

    def declare(target, nid, in_loop):
        if not target:
            return
        if in_loop and isinstance(known.get(target), list):
            known[target].append(nid)
        elif in_loop and nid.startswith(target + "["):
            known[target] = [nid]
        else:
            known[target] = nid

    def do_stmt(stmt, c, src, env, loop):
        if isinstance(stmt, ast.For):
            items = _literal_items(stmt.iter, consts)
            if items is not None and all(_plan_bind(stmt.target, it, {}) for it in items):
                for idx, item in enumerate(items):
                    env2 = dict(env)
                    _plan_bind(stmt.target, item, env2)
                    env2["__i__"] = idx
                    for s in stmt.body:
                        do_stmt(s, c, src, env2, True)
                for s in stmt.orelse:
                    do_stmt(s, c, src, env, loop)
                return
        if not loop and isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            try:
                consts[stmt.targets[0].id] = ast.literal_eval(stmt.value)
            except Exception:
                consts.pop(stmt.targets[0].id, None)
        target, direct, sub = None, False, None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            tg = stmt.targets[0]
            if isinstance(tg, ast.Name):
                target, direct = tg.id, isinstance(stmt.value, ast.Call)
            elif isinstance(tg, ast.Subscript) and isinstance(tg.value, ast.Name):
                target = tg.value.id
                if loop and isinstance(stmt.value, ast.Call):
                    s = _plan_eval(tg.slice, env)
                    if s is not _PLAN_NO:
                        sub, direct = s, True
        elif loop and isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            f = stmt.value.func
            if isinstance(f, ast.Attribute) and f.attr == "append" and isinstance(f.value, ast.Name) \
                    and stmt.value.args and isinstance(stmt.value.args[0], ast.Call):
                target, direct, sub = f.value.id, True, env.get("__i__")
        for call, dyn in calls(stmt):
            f, kw = call.func.id, {k.arg: k.value for k in call.keywords if k.arg}
            if f == "step" and call.args:
                a0 = call.args[0]
                fn = a0.id if isinstance(a0, ast.Name) else getattr(a0, "attr", "fn")
                label = str(const(kw.get("name"), env, fn) or fn)
                if target and direct and not dyn:
                    nid = "%s[%s]" % (target, sub) if sub is not None else (label if loop else target)
                else:
                    nid = "%s[*]" % target if target else label
                ins = []
                for a in list(call.args[1:]) + [v for k, v in kw.items() if k not in CONTROL_KW]:
                    ins += [r for r in refs(a, env) if r not in ins]
                nodes.append({"id": nid, "label": label, "kind": "step", "fn": fn, "doc": docs.get(fn, ""),
                              "inputs": ins, "cell": c["i"], "dynamic": bool(dyn or not direct),
                              "protect": bool(const(kw.get("protect"), env, False)), "group": const(kw.get("group"), env)})
                declare(target, nid, loop and not dyn)
            elif f == "decide" and call.args:
                label = str(const(call.args[0], env, "decision"))
                nid = "%s[%s]" % (target, sub) if (target and sub is not None) else (target if target and not loop else label)
                val = ast.get_source_segment(src, call.args[1]) if len(call.args) > 1 else ""
                nodes.append({"id": nid, "label": label, "kind": "decision", "inputs": [], "cell": c["i"],
                              "dynamic": False, "doc": (val or "")[:160]})
                declare(target, nid, loop)
            elif f == "trials" and call.args:
                nid = target or "trials"
                nodes.append({"id": nid, "label": "trials:%s" % const(call.args[0], env, "?"), "kind": "count",
                              "inputs": [], "cell": c["i"], "dynamic": False, "doc": ""})
                declare(target, nid, False)
            elif f == "ref" and call.args:
                label = str(const(kw.get("name"), env, None) or const(call.args[0], env, "ref"))
                nid = target or label
                nodes.append({"id": nid, "label": label, "kind": "ref", "inputs": [], "cell": c["i"],
                              "dynamic": bool(dyn), "doc": str(const(call.args[0], env, ""))[:160]})
                declare(target, nid, False)
            elif f.startswith("check") and len(call.args) > 1:
                pred = call.args[2] if f == "check" and len(call.args) > 2 else None
                checks.append({"name": const(call.args[0], env, "check"), "on": refs(call.args[1], env), "cell": c["i"],
                               "helper": f, "blocking": bool(const(kw.get("blocking"), env, False)),
                               "src": (ast.get_source_segment(src, pred if pred is not None else call) or f)[:240]})
            elif f == "claim" and len(call.args) > 1:
                ev = []
                for v in kw.values():
                    ev += [r for r in refs(v, env) if r not in ev]
                claims.append({"name": const(call.args[0], env, "claim"), "template": const(call.args[1], env, ""),
                               "refs": ev, "cell": c["i"]})

    for c in cells:
        src = c["src"]
        for stmt in ast.parse(src).body:
            do_stmt(stmt, c, src, {}, False)
    return {"nodes": nodes, "checks": checks, "claims": claims}

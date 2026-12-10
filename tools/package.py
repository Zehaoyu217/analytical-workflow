#!/usr/bin/env python3
"""Build the single-file wf.py from the wf/ package (plan phase 5; contracts/README.md sections 1 and 2).

    python tools/package.py              write dist/wf.py and what follows from it (below)
    python tools/package.py --out PATH   write PATH only
    python tools/package.py --src DIR --out PATH   build from another copy of the package (for tests)

The modules are concatenated in the contract's import order (read from the "Import graph" line of
contracts/README.md), then wf/__init__.py (the exports) and wf/__main__.py (the entry point). Package-relative
imports are removed, and wf/monitor.template.html is inlined as _TEMPLATE_INLINE, so the result needs no other file.

A module that breaks a packaging rule stops the build before anything is written: exit 1, one line per problem,
naming the module and line. The rules: siblings are imported only at module top level, relatively, from a module
earlier in the order; no absolute import of wf; no two modules bind the same top-level name; module-level imports are
standard library only; no module reads its own file except monitor._template; no `if __name__ == "__main__"` block
outside __main__.py. The output depends only on the source files, so two builds give identical bytes.

After dist/wf.py the default build writes three more things, each only where it has a place, so it runs the same
in the repository and in a tree split from the build plan (plan section 0):

- skills/wf/wf.py, a copy of the single file, when skills/wf/SKILL.md exists (the skill is not part of the plan);
- the generated parts of wf-build-plan.md (tools/plan_appendix.py), when the plan is in the tree. In a tree split
  from the plan this rewrites nothing: the last line says the plan is unchanged;
- .specs/wf/MANIFEST.sha256: the sha256 of every build source that exists (the modules, the template, the plan, the
  contracts and this tool) and of dist/wf.py, in `shasum -a 256 -c` format, paths relative to the root.
"""
import argparse, ast, hashlib, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "wf")
TEMPLATE_NAME = "monitor.template.html"
CONTRACT = os.path.join(ROOT, "contracts", "README.md")
DIST = os.path.join(ROOT, "dist", "wf.py")
SKILL_COPY = os.path.join(ROOT, "skills", "wf", "wf.py")
MANIFEST = os.path.join(ROOT, ".specs", "wf", "MANIFEST.sha256")
BEGIN, END = "# ==== WF-CORE-BEGIN ====", "# ==== WF-CORE-END ===="
TAIL = ["__init__", "__main__"]          # after the import order: the package's exports, then the entry point
ORDER_FREE = {"__all__", "__version__"}  # may be bound by more than one module; the last one (__init__) wins
OWN_FILE_OK = {("monitor", "_template")}  # the only function allowed to read its own file through __file__
STD = set(sys.stdlib_module_names)


class Problems(list):
    def add(self, mod, node_or_line, msg):
        line = node_or_line if isinstance(node_or_line, int) else getattr(node_or_line, "lineno", 0)
        self.append("wf/%s.py:%d: %s" % (mod, line, msg))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def import_order(problems):
    """The module order from contracts/README.md: the backticked names after 'Import graph ...:'."""
    for line in read(CONTRACT).splitlines():
        if line.startswith("Import graph"):
            names = re.findall(r"`(\w+)`", line.split(":", 1)[1] if ":" in line else "")
            if names:
                return names
    problems.append("contracts/README.md: no 'Import graph ...: `a`, `b`, ...' line giving the module order")
    return []


def core_block(src):
    """What shim._core_src() returns for a file: the lines between the WF-CORE markers (first occurrences)."""
    a, b = src.index(BEGIN), src.index(END)
    return src[a:b].split("\n", 1)[1].rstrip() + "\n"


def walk_module_level(tree, into_classes=True):
    """Nodes that run when the module is imported: everything but the bodies of functions, lambdas and
    comprehensions (and of classes, when into_classes is false: names bound there are not module names)."""
    stack = list(tree.body)
    while stack:
        n = stack.pop(0)
        yield n
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp,
                          ast.GeneratorExp)) or (isinstance(n, ast.ClassDef) and not into_classes):
            continue
        stack[0:0] = list(ast.iter_child_nodes(n))


def bindings(tree):
    """Top-level names a module binds: {name: (source, line)}. Source is 'def' for a definition or assignment (a
    clash with any other module), or 'import:<what>' for an import (two modules may import the same thing)."""
    out = {}
    for n in walk_module_level(tree, into_classes=False):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.setdefault(n.name, ("def", n.lineno))
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.setdefault(n.id, ("def", n.lineno))
        elif isinstance(n, ast.Import):
            for a in n.names:
                top = a.name.split(".")[0]
                out.setdefault(a.asname or top, ("import:" + (a.name if a.asname else top), n.lineno))
        elif isinstance(n, ast.ImportFrom) and not n.level:
            for a in n.names:
                out.setdefault(a.asname or a.name, ("import:%s.%s" % (n.module, a.name), n.lineno))
    for n in ast.walk(tree):  # `global x` in a function creates a module name at run time
        if isinstance(n, ast.Global):
            for g in n.names:
                out.setdefault(g, ("def", n.lineno))
    return out


def is_main_guard(n):
    t = n.test if isinstance(n, ast.If) else None
    return isinstance(t, ast.Compare) and isinstance(t.left, ast.Name) and t.left.id == "__name__" and \
        any(isinstance(c, ast.Constant) and c.value == "__main__" for c in t.comparators)


def analyse(mod, src, earlier, exports, problems):
    """Check one module against the packaging rules, given the modules before it and the names each binds.
    Returns (line ranges to drop, {line: alias lines}, its top-level bindings, the names it imports from siblings)."""
    try:
        tree = ast.parse(src, "wf/%s.py" % mod)
    except SyntaxError as ex:
        problems.add(mod, ex.lineno or 0, "does not parse: %s" % ex.msg)
        return [], {}, {}, set()
    top = {id(n): i for i, n in enumerate(tree.body)}
    drop, alias, aliased, rel = [], {}, {}, set()
    used_names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.level:
            if id(n) not in top:
                problems.add(mod, n, "relative import inside a block: siblings are imported only at module top level (rule 1)")
                continue
            if n.level != 1:
                problems.add(mod, n, "relative import with level %d: only `from .module import names` (rule 1)" % n.level)
                continue
            i = top[id(n)]
            prev_end = tree.body[i - 1].end_lineno if i else 0
            next_start = tree.body[i + 1].lineno if i + 1 < len(tree.body) else 10 ** 9
            if n.col_offset != 0 or prev_end >= n.lineno or next_start <= n.end_lineno:
                problems.add(mod, n, "a relative import must be the only statement on its lines")
                continue
            drop.append((n.lineno, n.end_lineno))
            lines = []
            if n.module is None:  # from . import a, b: importing for side effects, or using a.attr
                for a in n.names:
                    if a.name not in earlier:
                        problems.add(mod, n, "imports module %s, which is not before %s in the contract's import order"
                                     % (a.name, mod))
                    nm = a.asname or a.name
                    if nm in used_names:  # `a.attr` must still work: a is this one file
                        lines.append('%s = __import__("sys").modules[__name__]  # was: from . import %s' % (nm, a.name))
                        aliased[nm] = n.lineno
            else:
                if n.module not in earlier:
                    problems.add(mod, n, "imports from %s, which is not before %s in the contract's import order"
                                 % (n.module, mod))
                for a in n.names:
                    if a.name == "*":
                        problems.add(mod, n, "`from .%s import *` cannot be packaged: name what is imported" % n.module)
                    elif n.module in earlier and a.name not in exports.get(n.module, ()):
                        problems.add(mod, n, "imports %s from %s, which does not bind it at top level" % (a.name, n.module))
                    elif a.asname and a.asname != a.name:
                        lines.append("%s = %s  # was: from .%s import %s as %s" % (a.asname, a.name, n.module, a.name, a.asname))
                        aliased[a.asname] = n.lineno
                    else:
                        rel.add(a.name)
            if lines:
                alias[n.lineno] = lines
        elif isinstance(n, ast.Import) and any(a.name == "wf" or a.name.startswith("wf.") for a in n.names):
            problems.add(mod, n, "imports wf by absolute name; use `from .module import names` (rule 1)")
        elif isinstance(n, ast.ImportFrom) and not n.level and (n.module or "").split(".")[0] == "wf":
            problems.add(mod, n, "imports from wf by absolute name; use `from .module import names` (rule 1)")
    for n in walk_module_level(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in STD | {"wf"}:
                    problems.add(mod, n, "imports %s at module level: not standard library (rule 3); import it inside "
                                 "the function that needs it" % a.name)
        elif isinstance(n, ast.ImportFrom) and not n.level and (n.module or "").split(".")[0] not in STD | {"wf"}:
            problems.add(mod, n, "imports from %s at module level: not standard library (rule 3); import it inside "
                         "the function that needs it" % n.module)
        elif isinstance(n, ast.If) and is_main_guard(n) and mod != "__main__":
            problems.add(mod, n, "an `if __name__ == \"__main__\"` block would run in the middle of the single file")
    allowed = {id(x) for f in tree.body if isinstance(f, ast.FunctionDef) and (mod, f.name) in OWN_FILE_OK
               for x in ast.walk(f)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id in ("__file__", "__package__", "__spec__", "__path__") and id(n) not in allowed:
            problems.add(mod, n, "uses %s: a module never reads its own file or package (rule 4)" % n.id)
    binds = bindings(tree)
    binds.update({nm: ("def", ln) for nm, ln in aliased.items()})
    return drop, alias, binds, rel


def template_literal(text):
    """A triple-quoted Python literal that evaluates to text exactly (checked by the caller)."""
    out, run = [], 0
    for ch in text:
        if ch == '"':
            if run == 2:
                out.append('\\"')
                run = 0
                continue
            run += 1
            out.append(ch)
            continue
        run = 0
        o = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch in "\n\t" or (o >= 32 and o != 127):
            out.append(ch)
        else:
            out.append("\\x%02x" % o)
    s = "".join(out)
    k = len(s) - len(s.rstrip('"'))  # quotes at the very end would merge with the closing delimiter
    if k:
        s = s[:-k] + '\\"' * k
    return '"""' + s + '"""'


def build(pkg=PKG):
    """Returns (text of the single file, problems). Writes nothing."""
    problems = Problems()
    order = import_order(problems)
    files = sorted(f[:-3] for f in os.listdir(pkg) if f.endswith(".py"))
    for f in files:
        if f not in order and f not in TAIL:
            problems.append("wf/%s.py: not in the contract's import order (contracts/README.md, 'Import graph')" % f)
    for m in order:
        if m not in files:
            problems.append("contracts/README.md: module %s is in the import order but wf/%s.py does not exist" % (m, m))
    if problems:
        return None, problems
    mods = order + [t for t in TAIL if t in files]
    srcs = {m: read(os.path.join(pkg, m + ".py")) for m in mods}
    template = read(os.path.join(pkg, TEMPLATE_NAME))
    defined, exports, chunks, future = {}, {}, [], []
    for k, m in enumerate(mods):
        if "\r" in srcs[m]:
            problems.add(m, 1, "has carriage returns; use \\n line endings")
        drop, alias, binds, rel = analyse(m, srcs[m], mods[:k], exports, problems)
        exports[m] = set(binds) | rel
        for name, (how, line) in sorted(binds.items(), key=lambda kv: kv[1][1]):
            if name in ORDER_FREE:
                continue
            for other, how2, line2 in defined.get(name, []):
                if how == "def" or how2 == "def" or how != how2:
                    problems.add(m, line, "binds %s at top level, already bound at wf/%s.py:%d; give it a module-specific "
                                 "name (rule 2)%s" % (name, other, line2, "" if how == how2 == "def" else
                                                      " (%s here, %s there)" % (how, how2)))
            defined.setdefault(name, []).append((m, how, line))
        lines = srcs[m].split("\n")
        dropped = set()
        for a, b in drop:
            dropped |= set(range(a, b + 1))
        keep = []
        for i, line in enumerate(lines, 1):
            if i in alias:
                keep += alias[i]
            if i in dropped:
                continue
            if line.startswith("from __future__ import"):
                future.append(line)
                continue
            if m == "monitor" and re.match(r"_TEMPLATE_INLINE\s*=\s*None\b", line):
                keep.append("_TEMPLATE_INLINE = " + template_literal(template) + "  # wf/monitor.template.html")
                continue
            keep.append(line)
        chunks.append("# " + "=" * 64 + " wf/%s.py\n" % m + "\n".join(keep).strip("\n") + "\n")
    if problems:
        return None, problems
    version = ast.literal_eval(next(n.value for n in ast.parse(srcs["base"]).body if isinstance(n, ast.Assign)
                                    and any(getattr(t, "id", "") == "VERSION" for t in n.targets)))
    h = hashlib.sha256()
    for m in mods:
        h.update(("wf/%s.py\0" % m).encode() + srcs[m].encode() + b"\0")
    h.update(b"wf/monitor.template.html\0" + template.encode())
    head = ('#!/usr/bin/env python3\n'
            '"""wf %s: run an analysis as a recorded, reproducible workflow. One file, standard library only.\n\n'
            '    python wf.py exec analysis.py      run a `# %%%%` script; only new work is computed\n'
            '    python wf.py --help                every command\n\n'
            'Generated by tools/package.py from the wf/ package and wf/monitor.template.html (sources sha256 %s).\n'
            'Do not edit this file: change the modules and rebuild.\n"""\n' % (version, h.hexdigest()[:32]))
    text = head + "".join(f + "\n" for f in sorted(set(future), key=future.index)) + "\n" + "\n\n".join(chunks)
    # the single file must parse, carry the template exactly, and keep the WF-CORE block that notebooks embed
    try:
        out_tree = ast.parse(text, "wf.py")
    except SyntaxError as ex:
        return None, ["dist/wf.py:%s: the concatenation does not parse: %s" % (ex.lineno, ex.msg)]
    lit = [n.value for n in out_tree.body if isinstance(n, ast.Assign)
           and any(getattr(t, "id", "") == "_TEMPLATE_INLINE" for t in n.targets)]
    if not lit:
        problems.append("wf/monitor.py: no top-level line `_TEMPLATE_INLINE = None` for the template to fill")
    elif len(lit) != 1 or ast.literal_eval(lit[0]) != template:
        problems.append("dist/wf.py: _TEMPLATE_INLINE does not equal wf/monitor.template.html")
    try:
        if core_block(text) != core_block(srcs["core"]):
            problems.append("dist/wf.py: the block between the WF-CORE markers differs from wf/core.py's")
    except ValueError:
        problems.append("dist/wf.py: the WF-CORE markers are missing")
    return (None if problems else text), problems


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def manifest(text):
    """sha256 lines for the build sources and for dist/wf.py (whose text is given), sorted by path."""
    srcs = ["wf/" + f for f in os.listdir(PKG) if f.endswith(".py") or f == TEMPLATE_NAME]
    srcs += ["contracts/" + f for f in os.listdir(os.path.join(ROOT, "contracts")) if f.endswith((".md", ".json"))]
    srcs += ["wf-build-plan.md", "tools/package.py"]
    lines = []
    for p in sorted(p for p in srcs if os.path.exists(os.path.join(ROOT, p))):
        with open(os.path.join(ROOT, p), "rb") as f:
            lines.append("%s  %s" % (hashlib.sha256(f.read()).hexdigest(), p))
    lines.append("%s  dist/wf.py" % hashlib.sha256(text.encode("utf-8")).hexdigest())
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="build the single-file wf.py from wf/")
    ap.add_argument("--out", help="write only this file (default: dist/wf.py, and what follows from it)")
    ap.add_argument("--src", default=PKG, help="the package folder to build from (default: wf/); needs --out")
    a = ap.parse_args(argv)
    if a.src != PKG and not a.out:
        ap.error("--src needs --out: only the repository's wf/ may write dist/wf.py")
    text, problems = build(os.path.abspath(a.src))
    if problems:
        print("package: %d problem%s; nothing written" % (len(problems), "" if len(problems) == 1 else "s"))
        for p in problems:
            print("  " + p)
        return 1
    has_skill = os.path.exists(os.path.join(os.path.dirname(SKILL_COPY), "SKILL.md"))
    outs = [os.path.abspath(a.out)] if a.out else [DIST] + [SKILL_COPY] * has_skill
    for p in outs:
        write(p, text)
    show = lambda p: p if os.path.relpath(p).startswith("..") else os.path.relpath(p)
    print("package: wrote %s (%s lines, %s bytes)" % (", ".join(show(p) for p in outs),
                                                      format(text.count("\n"), ","), format(len(text.encode()), ",")))
    if not a.out:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import plan_appendix  # the plan carries the tree this file is built from, and states what the build gives
        changed = plan_appendix.update(text)
        write(MANIFEST, manifest(text))
        print("package: sha256 %s" % hashlib.sha256(text.encode("utf-8")).hexdigest())
        print("package: wf-build-plan.md %s" % ("is not in this folder" if changed is None else "rewritten: its "
              "generated parts were not what this tree gives" if changed else "unchanged: it carries this tree"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

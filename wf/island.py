"""Opens the ledger beside a script and derives the state that every view reads: monitor, status, queries, export.

It also derives every notebook text that Python computes (contracts section 10): a cell's source without its wf
imports (cells[].nb_src) and the markdown lines of export.lines. The page copies them into its notebook and
`wf export` builds its own from the same strings, so the two cannot drift (S36)."""
import ast, json, math, os, re, time

from .base import VERSION
from .cells import plain_cells, read_script, script_cells, script_is_plain, static_plan
from .core import _sha
from .derive import derive, events_of
from .ledger import S, _open
from .shim import shim_source


def _js_number(x):
    """A number as ECMAScript's Number::toString writes it (and so JSON.stringify): 1.0 -> 1, 1e-07 -> 1e-7,
    1e-05 -> 0.00001, 1e21 -> 1e+21. An integer beyond 2^53 is the double the page would hold."""
    if isinstance(x, int) and -2 ** 53 <= x <= 2 ** 53:
        return str(x)
    x = float(x)
    if not math.isfinite(x):
        return "null"
    if x == 0:
        return "0"
    sign, x = ("-" if x < 0 else ""), abs(x)
    m = re.match(r"^(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?$", repr(x))  # repr is the shortest round trip, as in ECMAScript
    ip, fp, ex = m.group(1), m.group(2) or "", int(m.group(3) or 0)
    digits = (ip + fp).lstrip("0")
    n = ex + len(ip) - (len(ip + fp) - len((ip + fp).lstrip("0")))  # position of the decimal point after digits[0..]
    digits = digits.rstrip("0")
    k = len(digits)
    if k <= n <= 21:
        out = digits + "0" * (n - k)
    elif 0 < n <= 21:
        out = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        out = digits[0] + ("." + digits[1:] if k > 1 else "") + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return sign + out


def js_json(o):
    """JSON.stringify(o) for the plain JSON a --set or the page gives: no spaces, strings as json.dumps with
    ensure_ascii=False, numbers as _js_number (contracts/README.md section 10)."""
    if o is None or isinstance(o, bool):
        return json.dumps(o)
    if isinstance(o, (int, float)):
        return _js_number(o)
    if isinstance(o, str):
        return json.dumps(o, ensure_ascii=False)
    if isinstance(o, dict):
        return "{" + ",".join(json.dumps(str(k), ensure_ascii=False) + ":" + js_json(v) for k, v in o.items()) + "}"
    if isinstance(o, (list, tuple)):
        return "[" + ",".join(js_json(v) for v in o) + "]"
    return json.dumps(str(o), ensure_ascii=False)


_NB_NOWF = "  (not needed: this notebook defines the wf verbs itself, in the shim cell above)"
# The notebook's markdown lines that depend on the ledger or the script (contracts section 10). _NB_FILES has %s where
# the backticked, comma-separated file names go (export.local_files; the page joins them the same way).
_NB_RECORDED = "**Recorded with overrides:** `%s`. The notebook starts from them, as the recorded run did.\n"
_NB_FILES = ("**Files this notebook needs beside it:** %s. The script imports them from its folder, so copy them "
             "into the notebook's folder.\n")


def _col(line, b):
    """A column as a character index: ast gives UTF-8 byte offsets."""
    return len(line.encode("utf-8")[:b].decode("utf-8", "ignore"))


def strip_wf_imports(src):
    """A cell's source with every `from wf import ...` and `import wf` statement replaced by a comment saying the
    notebook defines the verbs (contracts section 10): an installed wf must not replace the shim's verbs. An indented
    one becomes `pass  # ...`; one that shares its line with another statement becomes `pass`; `import wf, numpy`
    keeps `import numpy`."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return src
    hits = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and not n.level and n.module and n.module.split(".")[0] == "wf":
            hits.append((n, None))
        elif isinstance(n, ast.Import) and any(a.name.split(".")[0] == "wf" for a in n.names):
            keep = [a for a in n.names if a.name.split(".")[0] != "wf"]
            hits.append((n, "import " + ", ".join(a.name + (" as " + a.asname if a.asname else "") for a in keep)
                         if keep else None))
    if not hits:
        return src
    lines = src.split("\n")
    for n, repl in sorted(hits, key=lambda h: (h[0].lineno, h[0].col_offset), reverse=True):
        a, b = n.lineno - 1, n.end_lineno - 1
        ca, cb = _col(lines[a], n.col_offset), _col(lines[b], n.end_col_offset)
        pre, post = lines[a][:ca], lines[b][cb:]
        orig = " ".join(x.strip() for x in lines[a:b + 1])[:100] if a != b else lines[a][ca:cb]
        alone = not pre.strip() and (not post.strip() or post.strip().startswith("#"))
        if not alone:
            new = pre + (repl or "pass") + post
        elif repl:
            new = pre + repl + "  # " + orig + _NB_NOWF
        else:
            new = pre + ("pass  # " if ca else "# ") + orig + _NB_NOWF
        lines[a:b + 1] = [new]
    return "\n".join(lines)


def _local_imports(src, here):
    """The local modules a cell imports (a .py file or a package folder beside the script), as file names: what an
    exported notebook needs beside it (contracts section 10). `wf` itself is not one."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            mods = [n.module]
        else:
            continue
        for m in mods:
            top = m.split(".")[0]
            if top == "wf":
                continue
            if os.path.isfile(os.path.join(here, top + ".py")):
                out.append(top + ".py")
            elif os.path.isfile(os.path.join(here, top, "__init__.py")):
                out.append(top + "/")
    return sorted(set(out))


def load_state(script_path, at=None):
    """Derived state of the ledger beside script_path, with the page metadata, the static plan and the notebook shim.
    With at=K, the state as derived from the events with seq <= K (what the page's replay shows at K, I11).

    A script that cannot be read or parsed is a WfError of one line (contracts section 12), for every command."""
    here = os.path.dirname(os.path.abspath(script_path))
    text = read_script(script_path) if os.path.exists(script_path) else ""
    try:
        plain = bool(text.strip()) and script_is_plain(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        plain = False  # script_cells says why in one line
    cells = plain_cells(text) if plain else script_cells(text)
    if S.root != os.path.join(here, ".wf"):
        _open(os.path.join(here, ".wf"))
    evs = S.events if at is None else [e for e in S.events if isinstance(e, dict) and isinstance(e.get("seq"), int)
                                       and e["seq"] <= at]
    evs = events_of(evs, os.path.basename(script_path))
    st = derive(evs, cells)
    for item in st["cells"]:  # the local modules each cell imports: export names them beside the notebook
        c = cells[item["i"]] if 0 <= item["i"] < len(cells) and cells[item["i"]]["i"] == item["i"] else None
        loc = _local_imports(c["src"], here) if c is not None else []
        if loc:
            item["local"] = loc
        nb = strip_wf_imports(item["src"])  # what the notebook holds for this cell, when it is not the source itself
        if nb != item["src"]:
            item["nb_src"] = nb
    last = st["runs"][-1] if st["runs"] else None
    titled = [r for r in st["runs"] if r.get("title")]
    st["meta"] = {"title": (titled[-1]["title"] if titled else os.path.basename(script_path)),
                  "note": titled[-1].get("note") if titled else None, "doc": (st.get("notes") or {}).get("script") or None,
                  "script": os.path.basename(script_path), "script_sha": _sha(text)[:32], "version": VERSION,
                  "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
                  "status": last["status"] if last else "planned", "live": False}
    env = {}
    for e in evs:  # python, platform and package versions of the latest run (gaps 3 and 5)
        if not isinstance(e, dict):
            continue
        if e.get("t") == "run_start":
            env = dict(e.get("env") or {})
        elif e.get("t") == "run_end" and e.get("packages"):
            env["packages"] = e["packages"]
    if env:
        st["meta"]["env"] = env
    st["plan"] = static_plan(cells)
    base = st["frozen"].get("overrides")
    st["export"] = {"shim": shim_source(),
                    "lines": {"recorded": _NB_RECORDED % js_json(base) if base else None, "files": _NB_FILES}}
    return st

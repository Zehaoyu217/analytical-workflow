"""Notebook export: a standalone notebook that recomputes a claim, a result or the whole script with no agent and
without wf (I12), and says for each result whether it matches the recorded run.

The layout is contracts/README.md section 10. The page builds the same notebook in JavaScript (buildNotebook,
sliceCells, nbLines and fmtUTC in monitor.template.html), so every rule here is written to match it exactly (S36).
The texts Python derives (a cell's source without its wf imports, the "Recorded with overrides" and "Files this
notebook needs beside it" lines) come from the island (island.load_state), which the page copies as they are.
js_json and strip_wf_imports live in island.py, which comes first in the import order; they are named here as well.
"""
import json, math, os, re, sys, time

from .base import WfError, _parse_sets, arg, command, tty
from .island import js_json, load_state, strip_wf_imports  # noqa: F401  export.js_json, export.strip_wf_imports

_NB_RUN = "It needs no agent and no wf install. Run all cells; the last one compares every result with the recorded run.\n"
# The page strips a comment with /#.*$/ and finds registrations with /(^|[^\w.])register_(digester|serializer)\s*\(/.
# These are the same patterns in Python terms: JavaScript's "." stops at \n \r    , its \w is ASCII, and
# its \s is the class spelled out below.
_EX_COMMENT = re.compile("#[^\n\r  ]*\\Z")
_EX_REGISTERS = re.compile("(^|[^A-Za-z0-9_.])register_(digester|serializer)"
                           "[\t\n\v\f\r    -     　﻿]*\\(")


def cell_closure(cells, start):
    """The cells in start and every cell they depend on, transitively, sorted."""
    need = set(start)
    grew = True
    while grew:
        grew = False
        for i in list(need):
            for j in cells[i].get("deps") or []:
                if j not in need:
                    need.add(j)
                    grew = True
    return sorted(need)


def _ex_registers(c):
    """A cell registers when a line of it, comment removed, calls register_digester or register_serializer."""
    return any(_EX_REGISTERS.search(_EX_COMMENT.sub("", line, count=1)) for line in str(c.get("src") or "").split("\n"))


def slice_cells(cells, start):
    """The cells a notebook for the result or claim in cell `start` holds (contracts/README.md section 10, step 4)."""
    need = set(cell_closure(cells, [start] + [c["i"] for c in cells if _ex_registers(c)]))
    grew = True
    while grew:  # a cell whose bindings name analysis cannot see may be needed by any later included cell
        grew = False
        last = max(need)
        for c in cells:
            if c.get("warnings") and c["i"] < last and c["i"] not in need:
                need.update(cell_closure(cells, [c["i"]]))
                grew = True
    return sorted(need)


def local_files(st, need):
    """The local module files the included cells import (island cells[].local), in first-use order."""
    out = []
    for i in need:
        for f in st["cells"][i].get("local") or []:
            if f not in out:
                out.append(f)
    return out


def nb_lines(src):
    """A notebook source list: split on \\n only, each piece but the last keeps its \\n, an empty last piece dropped."""
    p = str(src).split("\n")
    out = [x + "\n" for x in p[:-1]] + [p[-1]]
    return out[:-1] if out[-1] == "" else out


def fmt_utc(ts):
    """A ledger timestamp as YYYY-MM-DD HH:MM UTC, truncated to the millisecond first, as JavaScript's Date does."""
    try:
        return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(math.trunc(float(ts) * 1000) // 1000))
    except (TypeError, ValueError, OverflowError, OSError):
        return str(ts)


def export_target(st, target):
    """(label, cell) for a target: a live claim (or claim:<name>), a current result by key, name or variable, or '*'
    for the whole script (cell None). A bare name means the latest current result of that name."""
    t = str(target)
    if t == "*":
        if st["cells"] and st["runs"]:
            return "the whole script", None
        raise WfError("export: nothing to export yet: run the script first")
    name = t[len("claim:"):] if t.startswith("claim:") else t
    for c in st["claims"]:
        if c["name"] == name and c.get("live") and c.get("cell") is not None:
            return c["name"], c["cell"]
    if not t.startswith("claim:"):
        steps = [n for n in st["nodes"].values() if n.get("kind") == "step" and n.get("current") and n.get("cell") is not None]
        for hit in ([n for n in steps if n["key"] == t], [n for n in steps if n["name"] == t],
                    [n for n in steps if n.get("var") == t]):
            if hit:
                n = max(hit, key=lambda x: x["first_seq"])
                return n["name"], n["cell"]
    raise WfError("export: '%s' is not a live claim or a current result of the script. A target is a claim name, "
                  "a result's name, key or variable, or '*' for the whole script." % t)


def cells_gone(st):
    """True when a cell index the island records (a current node's or a live claim's cell, or a cell event of the
    last run) is beyond the script's current cells: cells were removed since the last run (the page's cellsGone)."""
    n = len(st["cells"])
    idx = [x.get("cell") for x in st["nodes"].values() if x.get("current")]
    idx += [c.get("cell") for c in st["claims"] if c.get("live")]
    last = st["runs"][-1]["run"] if st["runs"] else None
    idx += [e.get("i") for e in st.get("events") or () if e.get("t") == "cell" and e.get("run") == last]
    return any(type(i) is int and i >= n for i in idx)


def build_notebook(st, target, overrides=None):
    """The notebook for target, as a dict (contracts/README.md section 10). Raises WfError for an unknown target.

    The recorded run's own overrides (island.frozen.overrides) are the notebook's baseline, as that run used them;
    `overrides` are what-if additions on top of them."""
    overrides = dict(overrides or {})
    if st["runs"] and cells_gone(st):
        raise WfError("export: the script lost cells since the last run: rerun it before exporting")
    label, cell = export_target(st, target)
    cells, nodes = st["cells"], st["nodes"]
    need = [c["i"] for c in cells] if cell is None else slice_cells(cells, cell)
    lines = st["export"]["lines"]  # the island's texts: the page copies the same ones
    expected = {}
    for i in need:
        for s in cells[i].get("steps") or []:
            n = nodes.get(s["key"])
            if n is not None:
                expected.setdefault(s["name"], []).append(
                    {"occ": s["occ"], "out": n.get("out"), "digest": n.get("digest"), "seed": n.get("seed")})
    last = st["runs"][-1]
    md = ["# Rerun: %s\n" % label, "\n",
          "Exported from the wf ledger of `%s` (run %s, %s).\n" % (st["meta"]["script"], last["run"], fmt_utc(last["ts"])), "\n"]
    if cell is None:
        md.append("This notebook holds all %d of the script's cells. " % len(cells) + _NB_RUN)
    else:
        md += ["This notebook holds %d of the script's %d cells: the ones `%s` depends on. " % (len(need), len(cells), label),
               _NB_RUN]
    if lines["recorded"]:
        md += ["\n", lines["recorded"]]
    if overrides:
        md += ["\n", "**Overrides in effect:** `%s`. Results downstream of them are expected to differ, and the claims keep "
                     "their original wording.\n" % js_json(overrides)]
    local = local_files(st, need)
    if local:
        md += ["\n", lines["files"].replace("%s", ", ".join("`%s`" % f for f in local), 1)]
    payload = json.dumps({"expected": expected, "frozen": st["frozen"], "overrides": overrides}, separators=(",", ":"),
                         ensure_ascii=False)

    def code(src):
        return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": nb_lines(src)}

    nb_cells = [{"cell_type": "markdown", "metadata": {}, "source": md}, code(st["export"]["shim"]),
                code("_WF.update(json.loads(%s))" % json.dumps(payload, ensure_ascii=False))]
    nb_cells += [code("# %% " + (cells[i]["title"] or "cell %d" % i) + "\n" + cells[i].get("nb_src", cells[i]["src"]))
                 for i in need]
    nb_cells.append(code("wf_report()"))
    return {"cells": nb_cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                             "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}


@command("export", "write a standalone notebook for a claim, a result, or the whole script (--target '*')", arg("script"),
         arg("--target", required=True, help="a claim name, a result's name, key or variable, or '*' for the whole script"),
         arg("-o", "--out", required=True, help="the notebook file to write"),
         arg("--set", action="append", metavar="NAME=JSON", help="override a decision in the notebook, as exec --set does"))
def cmd_export(a):
    path = os.path.abspath(a.script)
    if not os.path.exists(path):
        print("wf export: no script at %s" % tty(a.script, 200), file=sys.stderr)
        return 1
    folder = os.path.dirname(os.path.abspath(a.out))
    if not os.path.isdir(folder):
        print("wf export: the folder %s does not exist" % tty(folder, 200), file=sys.stderr)
        return 1
    st = load_state(path)
    try:
        nb = build_notebook(st, a.target, _parse_sets(a.set))
    except WfError as ex:
        print("wf %s" % tty(ex, 300), file=sys.stderr)
        return 1
    try:  # a lone surrogate in a recorded name is written as its JSON escape, not refused
        with open(a.out, "w", encoding="utf-8", errors="backslashreplace") as f:
            json.dump(nb, f, indent=1, ensure_ascii=False)
    except OSError as ex:
        print("wf export: cannot write %s: %s" % (tty(a.out, 200), ex.strerror or ex), file=sys.stderr)
        return 1
    print("%s: %d cells, %d of the script's %d" % (tty(a.out, 200), len(nb["cells"]), len(nb["cells"]) - 4, len(st["cells"])))
    _label, cell = export_target(st, a.target)
    for f in local_files(st, [c["i"] for c in st["cells"]] if cell is None else slice_cells(st["cells"], cell)):
        print("  warning: the notebook imports %s from the script's folder; copy it beside the notebook" % tty(f, 120))
    return 0

"""Write the generated parts of the build plan from the tree, so the plan always carries the tool it describes.

    python tools/plan_appendix.py            rewrite wf-build-plan.md
    python tools/plan_appendix.py --check    exit 1 when the plan is not what the tree gives

tools/package.py calls update() after it writes dist/wf.py. Generated:

- the appendices: A the tool's sources (the wf/ package, the packager, the demo), B the contracts, C the tests. Each
  file is in a block that split.py (plan section 0) writes back out, byte for byte; the two schemas are printed as
  compact JSON instead.
- the regions of the body between `<!-- wf:gen NAME -->` and `<!-- wf:gen-end NAME -->`: `build` in section 0 (the
  numbers of the build and of the tests) and `cli` in 4.11 (every command and option, read from the registry that
  cli.main builds argparse from).

Everything written is a function of the files the plan carries, so the plan rewritten in a tree that split.py wrote
is the same plan (tests/test_package.py, S70).
"""
import ast
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, "wf-build-plan.md")
SCHEMAS = ("ledger.schema.json", "island.schema.json")
LANG = {".py": "python", ".html": "html", ".json": "json", ".md": "markdown", ".js": "javascript"}
TEST_SUPPORT = ("tests/browser/driver.js", "tests/fixtures/large/make_large.py")  # beside tests/*.py
BUILT = ("dist/wf.py", "wf-build-plan.md")  # not carried, but in a tree split from the plan once it is built
COVERS = {  # what a test file covers beyond the scenarios its test names carry
    "test_contracts.py": "the schemas; replay at every ledger position equals derive (4.6)",
    "test_hardening.py": "one test per hardening rule: S44 to S59 (round 1), then round 2 and the architecture review",
    "test_layout.py": "the packaging rules (4.13), on every module",
    "test_package.py": "the single file is current and the plan carries the tree it is built from; the block format; "
                       "the ownership tables; `WF_CMD` as a path; the skill folder passes its checker",
    "test_scenarios.py": "Q1 to Q4",
}


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as f:
        return f.read()


# ---------------------------------------------------------------- what the plan carries, and the block format

def carried():
    """[(appendix, path)] for every file the plan carries, in the plan's order. The package is listed in build order
    (the import order of contracts/README.md, then __init__ and __main__), so the list is the same in the repository
    and in a tree split from the plan."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import package
    problems = []
    order = package.import_order(problems)
    if problems:
        raise SystemExit("plan_appendix: " + problems[0])
    out = [("A", "wf/%s.py" % m) for m in order + package.TAIL]
    out += [("A", "wf/" + package.TEMPLATE_NAME), ("A", "tools/package.py"), ("A", "tools/plan_appendix.py"),
            ("A", "demo/session.py"), ("B", "contracts/README.md")]
    out += [("B", "contracts/" + n) for n in SCHEMAS]
    tests = sorted(f for f in os.listdir(os.path.join(ROOT, "tests")) if f.endswith(".py"))
    out += [("C", "tests/" + f) for f in tests if not f.startswith("test_")]
    out += [("C", p) for p in TEST_SUPPORT]
    out += [("C", "tests/" + f) for f in tests if f.startswith("test_")]
    return out


def block(path, text):
    """One file as split.py reads it back: a marker naming the path, a fence, the text, the same fence, an end marker.
    The fence is longer than any run of backticks in the text, so no line of the file can close its own block."""
    if re.search(r"\s", path) or (text and not text.endswith("\n")):
        raise SystemExit("plan_appendix: the plan cannot carry %s: it needs a path without spaces and text that ends "
                         "with a newline" % path)
    fence = "`" * max([3] + [len(r) for r in re.findall("`+", text)]) + "`"
    return "<!-- wf:file %s -->\n%s%s\n%s%s\n<!-- wf:end -->\n" % (
        path, fence, LANG.get(os.path.splitext(path)[1], ""), text, fence)


def compact(o, ind=0, lead=0, width=110):
    """JSON with every object or list that fits in `width` characters (with its indent and key) on one line, the
    rest one item per line, one more space of indent per level."""
    one = json.dumps(o, ensure_ascii=False)
    if not isinstance(o, (dict, list)) or not o or ind + lead + len(one) <= width:
        return one
    pad = " " * (ind + 1)
    if isinstance(o, dict):
        items = []
        for k, v in o.items():
            key = json.dumps(k, ensure_ascii=False) + ": "
            items.append(pad + key + compact(v, ind + 1, len(key), width))
        return "{\n" + ",\n".join(items) + "\n" + " " * ind + "}"
    return "[\n" + ",\n".join(pad + compact(v, ind + 1, 0, width) for v in o) + "\n" + " " * ind + "]"


def carried_text(path):
    """The text the plan carries for a file: the file itself, or compact JSON for the two schemas."""
    text = _read(path)
    if path.startswith("contracts/") and path.endswith(".json"):
        return compact(json.loads(text)) + "\n"
    return text


# ---------------------------------------------------------------- the tests: what each file covers, and what skips

def _needs(node):
    """The paths of a `@needs("path", ...)` mark (tests/helpers.py) on a test or a test class."""
    out = []
    for d in node.decorator_list:
        if isinstance(d, ast.Call) and getattr(d.func, "id", getattr(d.func, "attr", "")) == "needs":
            out += [a.value for a in d.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    return out


def test_map(paths):
    """(file, scenario numbers, tests, tests that skip without the repository, the paths those need) for every
    tests/test_*.py. A test skips when it or its class is marked @needs with a path the plan neither carries nor
    builds."""
    have = lambda p: p in paths or p in BUILT or any(q.startswith(p.rstrip("/") + "/") for q in paths)
    rows = []
    for path in paths:
        fn = os.path.basename(path)
        if not (path.startswith("tests/test_") and fn.endswith(".py")):
            continue
        names, skip, gone = [], 0, set()
        for cls in ast.parse(_read(path)).body:
            if not isinstance(cls, ast.ClassDef):
                continue
            for f in cls.body:
                if isinstance(f, ast.FunctionDef) and f.name.startswith("test_"):
                    names.append(f.name)
                    miss = [p for p in _needs(cls) + _needs(f) if not have(p)]
                    skip += bool(miss)
                    gone |= set(miss)
        sc = sorted({int(n) for n in re.findall(r"test_S(\d+)", " ".join(names))})
        rows.append((fn, sc, len(names), skip, sorted(gone)))
    return rows


def _ranges(ns):
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        out.append("S%d" % ns[i] if i == j else "S%d%sS%d" % (ns[i], ", " if j == i + 1 else " to ", ns[j]))
        i = j + 1
    return ", ".join(out)


# ---------------------------------------------------------------- 4.11: the commands, from the registry

def commands():
    """[(name, help, args)] in --help order, from the registry of the package in this tree (base.COMMANDS, which
    cli.main turns into argparse): each arg is (names, keywords) as given to add_argument."""
    sys.path.insert(0, ROOT)
    try:
        import wf.cli  # noqa: F401  importing cli registers every command
        from wf.base import COMMANDS
    finally:
        sys.path.remove(ROOT)
    return [(n, c["help"], c["args"]) for n, c in sorted(COMMANDS.items(), key=lambda kv: kv[1]["order"])]


def _md(s):
    return str(s).replace("|", "\\|").replace("*", "\\*")


def _arg(names, kw):
    """(how it shows in the command line, how it shows in the option table or None for a positional, its meaning)."""
    if not names[0].startswith("-"):
        return names[0], None, ""
    longs = [n for n in names if n.startswith("--")]
    takes = kw.get("action") not in ("store_true", "store_false", "count")
    value = " " + (kw.get("metavar") or (kw.get("dest") or (longs or names)[0].lstrip("-").replace("-", "_")).upper())
    use = names[0] + (value if takes else "")
    notes = [kw["help"]] if kw.get("help") else []
    if kw.get("required"):
        notes.append("required")
    if kw.get("action") == "append":
        notes.append("may be repeated")
    if kw.get("default") not in (None, False, "") and "default" not in (kw.get("help") or ""):
        notes.append("default `%s`" % kw["default"])
    return (use if kw.get("required") else "[%s]" % use), ", ".join(names) + (value if takes else ""), "; ".join(notes)


def cli_tables():
    cmds, opts = [], []
    for name, help, args in commands():
        shown = [_arg(names, kw) for names, kw in args]
        cmds.append("| `wf %s` | %s |" % (" ".join([name] + [s[0] for s in shown]), _md(help)))
        opts += ["| `%s` | `%s` | %s |" % (name, s[1], _md(s[2])) for s in shown if s[1]]
    return ("| Command, with every argument | Does (the parser's help) |\n|---|---|\n%s\n\n"
            "| Command | Option | Meaning (the parser's help; empty where it has none) |\n|---|---|---|\n%s\n"
            % ("\n".join(cmds), "\n".join(opts)))


# ---------------------------------------------------------------- the plan

def fill(body, name, text):
    a, b = "<!-- wf:gen %s -->\n" % name, "<!-- wf:gen-end %s -->" % name
    if a not in body or b not in body.split(a, 1)[1]:
        raise SystemExit("plan_appendix: wf-build-plan.md has no region %sto %s" % (a.replace("\n", " "), b))
    i = body.index(a) + len(a)
    return body[:i] + text + body[body.index(b, i):]


def build_note(wf_text, rows):
    ver = re.search(r'^VERSION = "([^"]+)"', wf_text, re.M)
    total, skip = sum(r[2] for r in rows), sum(r[3] for r in rows)
    gone = sorted({p for r in rows for p in r[4]})
    return ("The build is wf %s: `dist/wf.py` has %s lines and %s bytes, and its sha256 is `%s`. The suite has %d "
            "tests. In a tree split from this file %d of them run and %d skip, because they read files the plan does "
            "not carry (%s); in the repository none skip for that reason.\n"
            % (ver[1] if ver else "?", format(wf_text.count("\n"), ","), format(len(wf_text.encode("utf-8")), ","),
               hashlib.sha256(wf_text.encode("utf-8")).hexdigest(), total, total - skip, skip,
               ", ".join("`%s`" % p for p in gone) or "none"))


def appendices(files, rows):
    def blocks(letter, pick=lambda p: True):
        return "".join("\n### `%s`\n\n%s" % (p, block(p, carried_text(p))) for a, p in files if a == letter and pick(p))

    tbl = "\n".join("| `tests/%s` | %s | %d | %s |" % (
        fn, "; ".join(x for x in (_ranges(sc), COVERS.get(fn)) if x) or "-", k,
        "%d: %s" % (skip, ", ".join("`%s`" % p for p in gone)) if skip else "0") for fn, sc, k, skip, gone in rows)
    a = ("## Appendix A: the tool\n\n"
         "Normative: this is the tool the plan describes, as built. It is carried as the tree it is built from: the "
         "`wf/` package, the packager and the demo here, the contracts in Appendix B and the tests in Appendix C. "
         "`split.py` (section 0) writes every block to the path its marker names, byte for byte as the repository has "
         "it. `dist/wf.py`, the single file, is not printed: `python tools/package.py` builds it from the package by "
         "the rules of 4.13, and section 0 states its sha256. The appendices are generated from the tree by "
         "`tools/plan_appendix.py`, and a test splits this file into an empty folder, builds there, and checks that "
         "the single file and this plan come out the same (S70). A new build starts here: split, build, run the "
         "tests, then change what the new requirements change (section 9).\n\n"
         "### The package\n\n"
         "The modules of `wf/` in build order (4.13), then the monitor's page template, which the packager inlines.\n"
         + blocks("A", lambda p: p.startswith("wf/")) +
         "\n### The packager\n\n"
         "`tools/package.py` builds `dist/wf.py` and then calls `tools/plan_appendix.py`, which rewrites the generated "
         "parts of this plan. It copies the single file into `skills/wf/` only where that folder has a `SKILL.md`.\n"
         + blocks("A", lambda p: p.startswith("tools/")) +
         "\n### The demo\n\n"
         "`python demo/session.py work` replays an 11-run analysis into the folder `work`: it writes "
         "`work/analysis.py`, its ledger and `work/monitor.html` (needs pandas and numpy). It deletes that folder "
         "first, so name one that holds nothing else. `WF_CMD` chooses the wf it drives, as for the tests (4.13): the "
         "package by default, `WF_CMD=dist` for the single file.\n"
         + blocks("A", lambda p: p.startswith("demo/")))
    b = ("\n## Appendix B: the contracts\n\n"
         "Normative, with section 4. `contracts/README.md` is the lead's record: the ownership table, the packaging "
         "rules, and every decision the build took where section 4 was silent. Its first paragraph says which of the "
         "two wins where they differ. A new build continues it. The two schemas are printed compactly (an object or "
         "list that fits in 110 characters is on one line); the JSON is the same as in the repository's `contracts/`. "
         "`ledger.schema.json` describes one line of `.wf/ledger.jsonl` (4.3). `island.schema.json` describes the "
         "island, the JSON every view reads (4.6). Fields marked (build) are optional, so POC ledgers stay valid.\n"
         + blocks("B"))
    c = ("\n## Appendix C: the tests\n\n"
         "The acceptance tests as the repository has them. Section 11 states every scenario; this table says where "
         "each is tested, and which tests skip in a tree split from this file because they read a file the plan does "
         "not carry. Such a test is marked `@needs(path)` (`tests/helpers.py`) and names the file when it skips.\n\n"
         "| Test file | Covers | Tests | Skip without the repository |\n|---|---|---|---|\n%s\n\n"
         "Carried with them: `tests/__init__.py` (empty; `python -m unittest discover -s tests -t .` needs `tests` to "
         "be a package), the helpers, the browser driver, and the generator of the large fixture. Not carried: the "
         "frozen fixtures (`tests/fixtures/poc/`, the POC's ledger with the island and notebooks derived from it, and "
         "`tests/fixtures/large/island.json.gz`; 2.8 MB together, part of it binary), the skill folder (section 5 has "
         "the draft of its text), the POC (Appendix A of plan v0.1), and the repository's `tools/freeze_fixtures.py` and "
         "`tools/check_skills.py`. Tests also skip, on any machine, where Node and Playwright with Chromium, DuckDB or "
         "`jsonschema` are missing.\n" % tbl
         + blocks("C"))
    return a + b + c


def render(plan_text, wf_text):
    files = carried()
    rows = test_map([p for _, p in files])
    if "\n## Appendix A" not in plan_text:
        raise SystemExit("plan_appendix: wf-build-plan.md has no '## Appendix A' heading to write the appendices from")
    i = plan_text.index("\n## Appendix A")
    body = fill(plan_text[:i + 1], "build", build_note(wf_text, rows))
    return fill(body, "cli", cli_tables()) + appendices(files, rows)


def update(wf_text=None):
    """Rewrite the plan's generated parts. True when the file changed, False when it already carried this tree, None
    when there is no plan here."""
    if not os.path.exists(PLAN):
        return None
    old = _read("wf-build-plan.md")
    new = render(old, _read("dist/wf.py") if wf_text is None else wf_text)
    if new != old:
        with open(PLAN, "w", encoding="utf-8", newline="") as f:
            f.write(new)
    return new != old


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--check"]:
        old = _read("wf-build-plan.md")
        if render(old, _read("dist/wf.py")) != old:
            print("plan_appendix: wf-build-plan.md does not carry the current tree: run python tools/package.py")
            return 1
        print("plan_appendix: the plan carries the current tree")
        return 0
    did = update()
    print("plan_appendix: %s" % ("no wf-build-plan.md here" if did is None else
                                 "rewrote the generated parts of wf-build-plan.md" if did else "the plan is current"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

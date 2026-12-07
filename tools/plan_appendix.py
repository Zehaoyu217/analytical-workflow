"""Write the plan's appendices from the build, so the plan always carries the tool it describes.

    python tools/plan_appendix.py            rewrite wf-build-plan.md from dist/wf.py, demo/session.py and contracts/
    python tools/plan_appendix.py --check    exit 1 when the plan's appendices are not what the build gives

tools/package.py calls update() after it writes dist/wf.py. Appendix A holds wf.py and the demo verbatim; Appendix B
holds the two schemas as compact JSON (the same JSON as contracts/). split.py (plan section 0) writes them back out.
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, "wf-build-plan.md")
SCHEMAS = ("ledger.schema.json", "island.schema.json")
COVERS = {  # what a test file covers beyond the scenarios its test names carry
    "test_contracts.py": "the schemas; replay at every ledger position equals derive (4.6)",
    "test_hardening.py": "one test per hardening rule: S44 to S59 (round 1), then round 2 and the architecture review",
    "test_layout.py": "the packaging rules (4.13), on every module",
    "test_package.py": "the single file is current, the plan carries it, the skill folder passes its checker",
    "test_scenarios.py": "Q1 to Q4",
}
FILE_RE = r"<!-- wf:file (\S+) -->\n````[a-z]*\n(.*?)\n````\n<!-- wf:end -->"  # split.py's pattern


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


def block(path, lang, body):
    return "<!-- wf:file %s -->\n````%s\n%s\n````\n<!-- wf:end -->\n" % (path, lang, body.rstrip("\n"))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def test_map():
    """(file, scenarios, number of tests) for every tests/test_*.py."""
    rows = []
    for fn in sorted(os.listdir(os.path.join(ROOT, "tests"))):
        if fn.startswith("test_") and fn.endswith(".py"):
            src = _read("tests/" + fn)
            names = re.findall(r"^\s*def (test_\w+)", src, re.M)
            sc = sorted({int(n) for n in re.findall(r"test_S(\d+)", " ".join(names))})
            rows.append((fn, sc, len(names)))
    return rows


def _ranges(ns):
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        out.append("S%d" % ns[i] if i == j else "S%d to S%d" % (ns[i], ns[j]))
        i = j + 1
    return ", ".join(out)


def appendices(wf_text, demo_text, schemas, rows):
    ver = re.search(r'^VERSION = "([^"]+)"', wf_text, re.M)
    sha = hashlib.sha256(wf_text.encode("utf-8")).hexdigest()
    n = wf_text.count("\n")
    tbl = "\n".join("| `tests/%s` | %s | %d |" % (fn, "; ".join(x for x in (_ranges(sc), COVERS.get(fn)) if x) or "-", k)
                    for fn, sc, k in rows)
    a = ("## Appendix A: the built tool\n\n"
         "Normative: this is the tool the plan describes, as built (version %s, %d lines, sha256 `%s`). `split.py` "
         "(section 0) writes it to `wf.py`, with the demo analysis to `demo/session.py`. It is generated from the "
         "build by `tools/plan_appendix.py`, and a test checks that it equals `dist/wf.py`, so this file always "
         "carries the tool it describes. A new build starts here: regenerate, run the demo and the acceptance "
         "tests, then change what the new requirements change (section 9).\n\n"
         "The acceptance tests are in the repository, not here: several of them need fixtures that are not text "
         "(a frozen large ledger), Node and Playwright. Section 11 states every scenario; this table says where each "
         "is tested.\n\n"
         "| Test file | Covers | Tests |\n|---|---|---|\n%s\n\n"
         "### `wf.py`\n\n%s\n### `demo/session.py`\n\n"
         "Replays an 11-run analysis into a folder: `WF_CMD=\"$PWD/wf.py\" python demo/session.py work` writes "
         "`work/analysis.py`, its ledger and `work/monitor.html` (needs pandas and numpy; `WF_CMD` is the absolute "
         "path of the `wf.py` to drive).\n\n%s"
         % (ver[1] if ver else "?", n, sha, tbl, block("wf.py", "python", wf_text), block("demo/session.py", "python", demo_text)))
    b = ["## Appendix B: contract schemas\n\n"
         "Normative, with section 4. `split.py` writes both to `contracts/`. They are printed compactly here (an "
         "object or list that fits in 110 characters is on one line); the JSON is the same as in `contracts/`. "
         "`ledger.schema.json` describes one line of `.wf/ledger.jsonl` (4.3). `island.schema.json` describes the "
         "island, the JSON every view reads (4.6). Fields marked (build) are optional, so POC ledgers stay valid.\n"]
    for name, obj in schemas:
        b.append("\n### `contracts/%s`\n\n%s" % (name, block("contracts/" + name, "json", compact(obj))))
    return a + "\n" + "".join(b)


def render(plan_text, wf_text, demo_text, schemas, rows):
    i = plan_text.index("\n## Appendix A")
    return plan_text[:i + 1] + appendices(wf_text, demo_text, schemas, rows)


def build_inputs(wf_text=None):
    wf_text = _read("dist/wf.py") if wf_text is None else wf_text
    schemas = [(n, json.loads(_read("contracts/" + n))) for n in SCHEMAS]
    return wf_text, _read("demo/session.py"), schemas, test_map()


def update(wf_text=None):
    """Rewrite the plan's appendices; True when the file changed."""
    old = _read("wf-build-plan.md")
    new = render(old, *build_inputs(wf_text))
    if new != old:
        with open(PLAN, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
    return new != old


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--check"]:
        old = _read("wf-build-plan.md")
        if render(old, *build_inputs()) != old:
            print("plan_appendix: wf-build-plan.md does not carry the current build: run python tools/package.py")
            return 1
        print("plan_appendix: the plan carries the current build")
        return 0
    print("plan_appendix: %s" % ("rewrote the appendices of wf-build-plan.md" if update() else "the plan is current"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

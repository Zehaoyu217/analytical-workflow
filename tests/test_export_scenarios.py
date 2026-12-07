"""S34 to S36, and the notebook side of S6 to S8: exported notebooks (plan 4.10 and 11, contracts/README.md section 10).

An exported notebook runs with no agent and without wf, and says for each result whether it matches the recorded
run (I12). Every notebook these tests export is validated with nbformat; several run in a Jupyter kernel (nbclient),
the others in plain Python (tests/run_ipynb.py). S36 drives the monitor's Export view in headless Chromium through a
small Node + Playwright script written to a temp file, and compares the page's notebook with the CLI's.

Run: python -m unittest tests.test_export_scenarios
"""
import json, os, shutil, subprocess, unittest, warnings

from tests.helpers import build_demo, copy_demo, edit, ledger_events, run_notebook, state, tmpdir, wf

try:
    with warnings.catch_warnings():  # jupyter_core warns about its platformdirs migration on import
        warnings.simplefilter("ignore", DeprecationWarning)
        import nbformat
        from nbclient import NotebookClient
    NB_SKIP = None
except ImportError as _ex:
    NB_SKIP = "export tests need nbformat and nbclient (with ipykernel): %s" % _ex

DATA_LINE = "_WF.update(json.loads("
BANNER = "What-if run: overrides are active"

# A small script for S35: a scratch cell that binds a name a later cell uses, a cell that binds a name where name
# analysis cannot see it (globals()), a registering cell nothing depends on by name, a by-reference input, and an
# unrelated result that the claim's slice leaves out.
S35_SCRIPT = '''# %% setup
import json, os, random

class Box:
    def __init__(self, v):
        self.v = v

DATA = {data!r}

# %% registries
register_digester(Box, lambda b: {{"type": "box", "v": b.v}})
register_serializer(Box, lambda b: json.dumps(b.v).encode(), lambda s: Box(json.loads(s)))

# %% load
def count_rows(path):
    with open(path) as f:
        return {{"rows": sum(1 for _ in f)}}

src = ref(DATA, lambda p: str(os.path.getsize(p)), name="data")
rows = step(count_rows, src)

# %% a quick look, which also fixes the cut
print(rows.d)
cut = 3

# %% settings, bound where name analysis cannot see
SETTINGS = {{"scale": 10}}
globals().update(SETTINGS)

# %% unrelated
def noise():
    return {{"x": random.random()}}

other = step(noise)

# %% box it
def boxed(r, cut, scale):
    return Box((r["rows"] - cut) * scale)

b = step(boxed, rows, cut=cut, scale=scale)

# %% claim
claim("box_size", "The box holds {{b.v}}.", b=b)
'''

# S36's own project, run once with --set: every notebook of it starts from a recorded override; one slice holds a
# cell that imports wf itself, another a cell that imports a module from the script's folder.
S36_SCRIPT = '''# %% setup
k = decide("k", 3, why="the window")

# %% base
def base(n):
    return {"rows": n, "v": n}

b = step(base, k, name="base")
claim("plain", "base holds {r.v}", r=b)

# %% local module
import s36_helper

def twice(r):
    return {"rows": r["rows"], "v": s36_helper.twice(r["v"])}

t = step(twice, b, name="twice")
claim("local_module", "twice is {r.v}", r=t)

# %% with wf
from wf import *

def grow(r):
    return {"rows": r["rows"], "v": r["v"] + 1}

g = step(grow, b, name="grow")
claim("wf_import", "grow is {r.v}", r=g)
'''

# Appended to a copy of the demo for S34: unseeded randomness, reproducible only with the seed the run recorded.
JITTER_CELL = '''
# %% jitter
import random

def jitter(teams):
    return {"r": random.random(), "n": float(np.random.rand()), "teams": len(teams)}

jit = step(jitter, teams)
'''

# S36: open the page, optionally set an override in the Decisions view, read the Export view's notebook per target.
PAGE_JS = r"""'use strict';
const fs = require('fs');
const {chromium} = require(process.env.WF_PLAYWRIGHT);
(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const out = {pages: [], errors: []};
  const browser = await chromium.launch({headless: true});
  try {
    for (const pg of job.pages) {
      const page = await browser.newPage(), got = [];
      page.on('pageerror', e => out.errors.push(String(e)));
      page.on('console', m => { if (m.type() === 'error') out.errors.push(m.text()); });
      await page.goto(pg.url, {waitUntil: 'load'});
      await page.waitForFunction(() => window.__wfReady !== undefined, null, {timeout: 20000});
      const show = async v => {
        await page.evaluate(h => { location.hash = '#' + h; }, v);
        await page.waitForFunction(h => !document.getElementById('v-' + h).hidden, v);
      };
      for (const t of pg.targets) {
        if (t.override) {
          await show('decisions');
          await page.locator('#decisions-list textarea[data-ov="' + t.override.name + '"]').fill(t.override.json);
          await page.locator('#decisions-list [data-ovset="' + t.override.name + '"]').click();
        }
        await show('export');
        await page.selectOption('#ex-target', t.target);
        got.push({target: t.target, selected: await page.locator('#ex-target').inputValue(),
                  text: await page.locator('#ex-text').inputValue()});
      }
      out.pages.push(got);
      await page.close();
    }
  } catch (e) { out.error = String(e && e.stack || e); }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})();
"""


def _node():
    for c in (os.environ.get("WF_NODE"), shutil.which("node"), os.path.expanduser("~/.local/node/bin/node")):
        if c and os.path.exists(c):
            return c
    return None


def _playwright(node):
    cands = [os.environ.get("WF_PLAYWRIGHT")]
    if node:
        cands.append(os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(node))), "lib", "node_modules", "playwright"))
    for c in cands:
        if c and os.path.exists(os.path.join(c, "package.json")):
            return c
    return None


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _payload(src):
    """The data line's payload: json.loads of its string literal."""
    assert src.startswith(DATA_LINE) and src.endswith("))"), src[:80]
    return json.loads(json.loads(src[len(DATA_LINE):-2]))


def _jupyter(nb_json, extra=None):
    """Run a notebook in a Jupyter kernel (nbclient); return everything it printed to stdout."""
    nb = nbformat.reads(json.dumps(nb_json), as_version=4)
    if extra:
        nb.cells.append(nbformat.v4.new_code_cell(extra))
    NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": tmpdir("jk")}}).execute()
    return "".join(o.get("text", "") for c in nb.cells for o in c.get("outputs", [])
                   if o.get("output_type") == "stream" and o.get("name") == "stdout")


@unittest.skipIf(NB_SKIP, NB_SKIP)
class ExportScenarios(unittest.TestCase):
    _s35 = None

    @classmethod
    def s35(cls):
        """The S35 project after one run: (folder, exit code, run report). Built once; treat it as read-only."""
        if cls._s35 is None:
            d = tmpdir("s35")
            data = os.path.join(d, "rows.txt")
            with open(data, "w", encoding="utf-8") as f:
                f.write("".join("row %d\n" % i for i in range(10)))
            with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
                f.write(S35_SCRIPT.format(data=data))
            cls._s35 = (d,) + wf(d, "exec", "analysis.py")
        return cls._s35

    @staticmethod
    def s36_project():
        """S36_SCRIPT beside its helper module, run with --set k=5 (so the run records an override)."""
        d = tmpdir("s36p")
        with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
            f.write(S36_SCRIPT)
        with open(os.path.join(d, "s36_helper.py"), "w", encoding="utf-8") as f:
            f.write("def twice(x):\n    return 2 * x\n")
        return (d,) + wf(d, "exec", "analysis.py", "--set", "k=5")

    def export(self, d, target, *sets):
        """`wf export` one target; the notebook must validate with nbformat. Returns (path, notebook)."""
        p = os.path.join(tmpdir("nb"), "rerun.ipynb")
        args = ["export", "analysis.py", "--target", target, "-o", p]
        for s in sets:
            args += ["--set", s]
        rc, out = wf(d, *args)
        self.assertEqual(rc, 0, out)
        nbformat.validate(nbformat.read(p, as_version=4))
        return p, _load(p)

    def assertS36Equal(self, page, cli, what):
        """contracts/README.md section 10, S36: same cells and types; equal sources as joined strings, except the
        data line, whose payload is compared after parsing. The source lists themselves must agree as well."""
        self.assertEqual(len(page["cells"]), len(cli["cells"]), what)
        for i, (a, b) in enumerate(zip(page["cells"], cli["cells"])):
            self.assertEqual(a["cell_type"], b["cell_type"], "%s, cell %d" % (what, i))
            sa, sb = "".join(a["source"]), "".join(b["source"])
            if sa.startswith(DATA_LINE):
                self.assertEqual(i, 2, what)
                self.assertEqual(_payload(sa), _payload(sb), "%s: payload" % what)
            else:
                self.assertEqual(sa, sb, "%s, cell %d" % (what, i))
                self.assertEqual(a["source"], b["source"], "%s, cell %d: line split" % (what, i))
        self.assertEqual({k: v for k, v in page.items() if k != "cells"}, {k: v for k, v in cli.items() if k != "cells"}, what)

    def test_S06_S07_S08_notebooks_reproduce_slice_and_what_if(self):
        work = build_demo()
        p6, nb = self.export(work, "effect")
        rc, out = run_notebook(p6)
        self.assertEqual(rc, 0, out[-2000:])
        self.assertIn("15 of 15 results match the recorded run.", out)          # S6
        p7, nb7 = self.export(work, "est_naive")
        rc, out7 = run_notebook(p7)
        self.assertEqual(rc, 0, out7[-2000:])
        self.assertEqual((len(nb["cells"]), len(nb7["cells"])), (14, 11))        # S7: plan section 7
        self.assertIn("13 of 13 results match the recorded run.", out7)
        # S8 in the notebook: override spec; the two results downstream differ; the banner sits above checks and claims
        _, nb8 = self.export(work, "effect", 'spec="adj_headcount"')
        md = "".join(nb8["cells"][0]["source"])
        self.assertIn('**Overrides in effect:** `{"spec":"adj_headcount"}`. Results downstream of them are expected to differ, '
                      "and the claims keep their original wording.\n", md)
        self.assertEqual(_payload("".join(nb8["cells"][2]["source"]))["overrides"], {"spec": "adj_headcount"})
        lines = _jupyter(nb8).splitlines()
        self.assertIn("13 of 15 results match the recorded run.", lines)
        self.assertEqual({l.split()[0] for l in lines if l.endswith(" differs")}, {"placebo_test", "confirm"})
        for head in ("Checks", "Claims"):
            i = lines.index(head)
            self.assertTrue(lines[i - 2].startswith(BANNER), "no what-if banner directly above %s:\n%s" % (head, "\n".join(lines)))
        self.assertLess(lines.index("13 of 15 results match the recorded run."), lines.index("Checks"))
        self.assertIn("n/a  holdout_used_once", "\n".join(lines))

    def test_S34_whole_script_notebook_gives_the_cold_run_hashes(self):
        d = copy_demo()
        edit(d, lambda s: s + JITTER_CELL)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        _, nb = self.export(d, "*")
        cells = state(d)["cells"]
        self.assertEqual(len(nb["cells"]), len(cells) + 4)
        self.assertEqual(nb["cells"][0]["source"][4], "This notebook holds all %d of the script's cells. It needs no agent and "
                         "no wf install. Run all cells; the last one compares every result with the recorded run.\n" % len(cells))
        rc, out = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 0, out)
        evs = ledger_events(d)
        last = max(e["run"] for e in evs)
        cold = {(e["name"], e["occ"]): e["out"] for e in evs if e["t"] == "verify" and e["run"] == last}
        printed = _jupyter(nb, 'print("WF_LOG " + json.dumps(_WF["log"]))')
        log = json.loads([l for l in printed.splitlines() if l.startswith("WF_LOG ")][0][7:])
        self.assertEqual(len(cold), 16)
        self.assertEqual({(r["name"], r["occ"]): r["out"] for r in log}, cold)
        self.assertEqual({r["status"] for r in log}, {"identical"})
        self.assertIn("16 of 16 results match the recorded run.", printed)

    def test_S35_slice_includes_scratch_binders_warned_and_registering_cells(self):
        d, rc, out = self.s35()
        self.assertEqual(rc, 0, out)
        self.assertIn("globals() can read or bind names that name analysis cannot see", out)
        cells = state(d)["cells"]
        titles = [c["title"] for c in cells]
        p, nb = self.export(d, "box_size")
        got = [c["source"][0][len("# %% "):].rstrip("\n") for c in nb["cells"][3:-1]]
        self.assertEqual(got, [t for t in titles if t != "unrelated"])
        self.assertEqual(nb["cells"][0]["source"][4],
                         "This notebook holds 7 of the script's 8 cells: the ones `box_size` depends on. ")
        self.assertEqual([x["seed"] for x in _payload("".join(nb["cells"][2]["source"]))["expected"]["boxed"]],
                         [e["seed"] for e in ledger_events(d) if e["t"] == "step" and e["name"] == "boxed"])
        rc, out = run_notebook(p)
        self.assertEqual(rc, 0, out[-2000:])
        self.assertIn("2 of 2 results match the recorded run.", out)
        self.assertIn("box_size: The box holds 70.", out)
        printed = _jupyter(nb)
        self.assertIn("2 of 2 results match the recorded run.", printed)
        # the unrelated result's own notebook: the registering and the warned cell come along, the rest stays out
        _, nb2 = self.export(d, "other")
        self.assertEqual([c["source"][0][len("# %% "):].rstrip("\n") for c in nb2["cells"][3:-1]],
                         ["setup", "registries", "settings, bound where name analysis cannot see", "unrelated"])
        # export refuses only a target that is not a live claim or a current result
        rc, out = wf(d, "export", "analysis.py", "--target", "nosuch", "-o", os.path.join(tmpdir("nb"), "x.ipynb"))
        self.assertEqual(rc, 1, out)
        self.assertIn("'nosuch' is not a live claim or a current result", out)

    def test_S36_page_and_cli_notebooks_are_equal(self):
        node = _node()
        pw = _playwright(node)
        if not (node and pw):
            self.skipTest("S36 needs Node and Playwright (set WF_NODE and WF_PLAYWRIGHT)")
        demo = copy_demo()
        rc, out = wf(demo, "view", "analysis.py")
        self.assertEqual(rc, 0, out)
        s35, rc, out = self.s35()
        self.assertEqual(rc, 0, out)
        p36, rc, out = self.s36_project()
        self.assertEqual(rc, 0, out)
        key = lambda d, name: [n for n in state(d)["nodes"].values() if n["name"] == name and n["current"]][0]["key"]
        # (folder, page target, CLI target, CLI --set): a claim, a result, the whole script, an override set in the
        # Decisions view; on the S35 project, slices with a registering and a warned cell; on S36's own project
        # (recorded with --set), a slice with only the recorded override, one with a cell that imports wf, and one
        # with a cell that imports a module beside the script
        cases = [(demo, {"target": "*"}, "*", ()), (demo, {"target": "claim:effect"}, "effect", ()),
                 (demo, {"target": key(demo, "est_naive")}, "est_naive", ()),
                 (demo, {"target": "claim:effect", "override": {"name": "spec", "json": '"adj_headcount"'}}, "effect",
                  ('spec="adj_headcount"',)),
                 (s35, {"target": "claim:box_size"}, "box_size", ()), (s35, {"target": key(s35, "noise")}, "other", ()),
                 (p36, {"target": "claim:plain"}, "plain", ()), (p36, {"target": "claim:wf_import"}, "wf_import", ()),
                 (p36, {"target": "claim:local_module"}, "local_module", ())]
        folders = [demo, s35, p36]
        isl = state(p36)  # the island carries the texts Python derives, and the page copies them (section 10)
        self.assertEqual(isl["export"]["lines"]["recorded"],
                         "**Recorded with overrides:** `{\"k\":5}`. The notebook starts from them, as the recorded run did.\n")
        self.assertIn("%s", isl["export"]["lines"]["files"])
        self.assertEqual([("nb_src" in c, c.get("local")) for c in isl["cells"]],
                         [(False, None), (False, None), (False, ["s36_helper.py"]), (True, None)])
        job_dir = tmpdir("s36")
        js, job = os.path.join(job_dir, "page_notebooks.js"), os.path.join(job_dir, "job.json")
        with open(js, "w", encoding="utf-8") as f:
            f.write(PAGE_JS)
        with open(job, "w", encoding="utf-8") as f:
            json.dump({"pages": [{"url": "file://" + os.path.join(d, "monitor.html"), "targets": [c[1] for c in cases if c[0] == d]}
                                 for d in folders]}, f)
        r = subprocess.run([node, js, job], capture_output=True, text=True, timeout=300, env=dict(os.environ, WF_PLAYWRIGHT=pw))
        res = json.loads(r.stdout or "{}")
        self.assertNotIn("error", res, res.get("error") or r.stderr[-2000:])
        self.assertEqual(res["errors"], [])
        got = [g for pg in res["pages"] for g in pg]
        self.assertEqual(len(got), len(cases))
        for (d, t, ct, sets), g in zip(cases, got):
            what = "target %s%s" % (t["target"], " with an override" if sets else "")
            self.assertEqual(g["selected"], t["target"], what)
            nbformat.validate(nbformat.reads(g["text"], as_version=4))
            _, cli_nb = self.export(d, ct, *sets)
            self.assertS36Equal(json.loads(g["text"]), cli_nb, what)
        self.assertIn("**Overrides in effect:**", "".join(json.loads(got[3]["text"])["cells"][0]["source"]))
        md = lambda g: "".join(json.loads(g["text"])["cells"][0]["source"])
        code = lambda g: "".join("".join(c["source"]) for c in json.loads(g["text"])["cells"][3:])
        plain, wfi, loc = got[6:9]
        for g in (plain, wfi, loc):
            self.assertIn("**Recorded with overrides:** `{\"k\":5}`", md(g))
            self.assertNotIn("**Overrides in effect:**", md(g))
        self.assertNotIn("from wf import", code(plain) + code(loc))
        self.assertNotIn("needs beside it", md(plain) + md(wfi))
        self.assertIn("\n# from wf import *  (not needed: this notebook defines the wf verbs itself", code(wfi))
        self.assertNotIn("\nfrom wf import", code(wfi))
        self.assertIn("**Files this notebook needs beside it:** `s36_helper.py`. The script imports them", md(loc))


if __name__ == "__main__":
    unittest.main()

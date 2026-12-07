"""Phase 5: the single-file wf.py and the skill folder (plan sections 9 and 11, S37).

Run: python -m unittest tests.test_package
These tests always exercise dist/wf.py, whatever WF_CMD says.
"""
import importlib.util, json, os, shlex, shutil, subprocess, sys, unittest

from tests.helpers import ROOT, island, run_notebook, tmpdir

DIST = os.path.join(ROOT, "dist", "wf.py")
STALE = "dist/wf.py is not what wf/ builds now: run python tools/package.py"


def _package_module():
    spec = importlib.util.spec_from_file_location("wf_package_tool", os.path.join(ROOT, "tools", "package.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tool(*args):
    r = subprocess.run([sys.executable] + list(args), cwd=ROOT, text=True, capture_output=True, timeout=300)
    return r.returncode, r.stdout + r.stderr


class SingleFile(unittest.TestCase):
    def test_S37_single_file_runs_the_demo_alone(self):
        """dist/wf.py and the demo driver in an empty folder, run isolated (-I): no wf package, no template file."""
        d = tmpdir("s37")
        shutil.copy(DIST, os.path.join(d, "wf.py"))
        shutil.copy(os.path.join(ROOT, "demo", "session.py"), os.path.join(d, "session.py"))
        wf = os.path.join(d, "wf.py")
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["WF_CMD"] = "-I " + shlex.quote(wf)
        r = subprocess.run([sys.executable, "-I", "session.py", "work"], cwd=d, text=True, capture_output=True,
                           env=env, timeout=900)
        log = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, log[-3000:])
        self.assertEqual(sorted(os.listdir(d)), ["session.py", "wf.py", "work"])
        self.assertIn("wf run 11 (cold verification): 15 of 15 results reproduced", log)
        self.assertIn("submittable: last run ok", log)
        work = os.path.join(d, "work")
        with open(os.path.join(work, "monitor.html"), encoding="utf-8") as f:
            page = f.read()
        with open(os.path.join(ROOT, "wf", "monitor.template.html"), encoding="utf-8") as f:
            head = f.read().split("/*WF_DATA*/{}")[0]
        self.assertTrue(page.startswith(head), "the monitor is not the inlined template")
        self.assertEqual(island(os.path.join(work, "monitor.html"))["meta"]["status"], "ok")
        nb = os.path.join(d, "effect.ipynb")
        r = subprocess.run([sys.executable, "-I", wf, "export", "analysis.py", "--target", "effect", "-o", nb],
                           cwd=work, text=True, capture_output=True, env=env, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(nb, encoding="utf-8") as f:
            shim = "".join(json.load(f)["cells"][1]["source"])
        self.assertIn("def chash(", shim)  # the WF-CORE block, read from the single file itself
        code, out = run_notebook(nb)
        self.assertEqual(code, 0, out[-3000:])
        self.assertIn("15 of 15 results match the recorded run.", out)

    def test_package_is_deterministic_and_current(self):
        d = tmpdir("pkg")
        outs = []
        for name in ("a.py", "b.py"):
            code, out = _tool("tools/package.py", "--out", os.path.join(d, name))
            self.assertEqual(code, 0, out)
            with open(os.path.join(d, name), "rb") as f:
                outs.append(f.read())
        self.assertEqual(outs[0], outs[1], "two builds differ")
        for p in (DIST, os.path.join(ROOT, "skills", "wf", "wf.py")):
            with open(p, "rb") as f:
                self.assertEqual(f.read(), outs[0], STALE)
        with open(os.path.join(ROOT, ".specs", "wf", "MANIFEST.sha256"), encoding="utf-8") as f:
            self.assertEqual(f.read(), _package_module().manifest(outs[0].decode("utf-8")), STALE)

    def test_package_refuses_a_module_that_breaks_a_rule(self):
        src = os.path.join(tmpdir("bad"), "wf")
        shutil.copytree(os.path.join(ROOT, "wf"), src, ignore=shutil.ignore_patterns("__pycache__"))
        breaks = {"derive.py": "\nimport numpy\n", "query.py": "\n\ndef _sha(s):\n    return s\n",
                  "export.py": "\n\ndef _late():\n    from .core import chash\n    return chash\n"}
        for f, add in breaks.items():
            with open(os.path.join(src, f), "a", encoding="utf-8") as fh:
                fh.write(add)
        out_file = os.path.join(os.path.dirname(src), "wf.py")
        code, out = _tool("tools/package.py", "--src", src, "--out", out_file)
        self.assertEqual(code, 1, out)
        self.assertFalse(os.path.exists(out_file))
        for f, rule in (("derive", "rule 3"), ("query", "rule 2"), ("export", "rule 1")):
            self.assertRegex(out, r"wf/%s\.py:\d+: .*%s" % (f, rule))

    def test_the_plan_carries_the_built_tool(self):
        """Appendix A is dist/wf.py and the demo verbatim, Appendix B the contracts' JSON, as split.py reads them."""
        import re
        with open(os.path.join(ROOT, "wf-build-plan.md"), encoding="utf-8") as f:
            plan = f.read()
        files = dict(re.findall(r"<!-- wf:file (\S+) -->\n````[a-z]*\n(.*?)\n````\n<!-- wf:end -->", plan, re.S))
        self.assertEqual(sorted(files), ["contracts/island.schema.json", "contracts/ledger.schema.json", "demo/session.py",
                                         "wf.py"])
        for rel, there in (("wf.py", "dist/wf.py"), ("demo/session.py", "demo/session.py")):
            with open(os.path.join(ROOT, there), encoding="utf-8") as f:
                self.assertEqual(files[rel] + "\n", f.read(), "the plan's %s is stale: run python tools/package.py" % rel)
        for rel in ("contracts/island.schema.json", "contracts/ledger.schema.json"):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                self.assertEqual(json.loads(files[rel]), json.load(f), rel)
        code, out = _tool("tools/plan_appendix.py", "--check")
        self.assertEqual(code, 0, out)


class Skill(unittest.TestCase):
    def test_skill_folder_has_no_findings(self):
        code, out = _tool("tools/check_skills.py", "skills/wf")
        self.assertEqual(code, 0, out)
        self.assertIn("0 findings", out)


if __name__ == "__main__":
    unittest.main()

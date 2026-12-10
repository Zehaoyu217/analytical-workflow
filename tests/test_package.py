"""Phase 5: the single-file wf.py, the plan that carries the tree it is built from, and the skill folder (plan
sections 0, 9 and 11: S37, S70, S71).

Run: python -m unittest tests.test_package
These tests always exercise dist/wf.py, whatever WF_CMD says; S71 drives the package as well.
"""
import fnmatch, hashlib, importlib.util, json, os, re, shlex, shutil, subprocess, sys, unittest

from tests.helpers import ROOT, island, needs, run_notebook, tmpdir

DIST = os.path.join(ROOT, "dist", "wf.py")
PLAN = os.path.join(ROOT, "wf-build-plan.md")
STALE = "dist/wf.py is not what wf/ builds now: run python tools/package.py"
BLOCK = r"<!-- wf:file (\S+) -->\n(`{4,})[a-z]*\n(.*?)\2\n<!-- wf:end -->"  # a file block, as split.py reads it


def _tool_module(name):
    spec = importlib.util.spec_from_file_location("wf_tool_" + name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tool(*args, cwd=ROOT):
    r = subprocess.run([sys.executable] + list(args), cwd=cwd, text=True, capture_output=True, timeout=300)
    return r.returncode, r.stdout + r.stderr


def _bytes(*path):
    with open(os.path.join(*path), "rb") as f:
        return f.read()


def _plan():
    return _bytes(PLAN).decode("utf-8")


def _split_py(plan):
    """split.py as the reader of the plan saves it: the first Python block after section 0 names it."""
    return re.search(r"as `split\.py`.*?\n```python\n(.*?)```\n", plan, re.S)[1]


def _same(rel, text, there):
    """Whether a file split from the plan is the repository's: byte for byte, or the same JSON for the two schemas."""
    if rel.startswith("contracts/") and rel.endswith(".json"):
        return json.loads(text) == json.loads(there)
    return text == there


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
        self.assertEqual(_bytes(DIST), outs[0], STALE)
        if os.path.exists(os.path.join(ROOT, "skills", "wf", "SKILL.md")):  # the skill is not in a tree split from the plan
            self.assertEqual(_bytes(ROOT, "skills", "wf", "wf.py"), outs[0], STALE)
        with open(os.path.join(ROOT, ".specs", "wf", "MANIFEST.sha256"), encoding="utf-8") as f:
            self.assertEqual(f.read(), _tool_module("package").manifest(outs[0].decode("utf-8")), STALE)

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

    def test_wf_cmd_may_be_a_path_with_spaces(self):
        """WF_CMD is a path that exists, taken whole, or else a command line split as a shell would (S37's `-I path`)."""
        d = os.path.join(tmpdir("sp"), "two words")
        os.makedirs(d)
        shutil.copy(DIST, os.path.join(d, "wf.py"))
        probe = ("import importlib.util, subprocess, sys\n"
                 "spec = importlib.util.spec_from_file_location('probe', sys.argv.pop(1))\n"
                 "mod = importlib.util.module_from_spec(spec)\n"
                 "spec.loader.exec_module(mod)\n"
                 "sys.exit(subprocess.run(mod.wf_command() + ['--version']).returncode)\n")
        for helper in (os.path.join(ROOT, "tests", "helpers.py"), os.path.join(ROOT, "demo", "session.py")):
            for sel in (os.path.join(d, "wf.py"), "-I " + shlex.quote(os.path.join(d, "wf.py"))):
                r = subprocess.run([sys.executable, "-c", probe, helper], cwd=d, text=True, capture_output=True,
                                   env=dict(os.environ, WF_CMD=sel), timeout=60)
                self.assertEqual((r.returncode, r.stdout[:3]), (0, "wf "), "%s with WF_CMD=%s\n%s" % (helper, sel, r.stderr))


class Plan(unittest.TestCase):
    """The build plan carries the tree the single file is built from (plan section 0; contracts/README.md section 18)."""

    @needs("wf-build-plan.md")
    def test_the_plan_carries_the_tree(self):
        """Every block is the file it names, the blocks are every file the tool is built and tested from, and the
        generated parts are current."""
        plan = _plan()
        found = re.findall(BLOCK, plan, re.S)
        blocks = {path: body for path, _, body in found}
        self.assertEqual(len(blocks), len(found), "a path is carried twice")
        want = ["wf/" + f for f in os.listdir(os.path.join(ROOT, "wf")) if f.endswith(".py")]
        want += ["tests/" + f for f in os.listdir(os.path.join(ROOT, "tests")) if f.endswith(".py")]
        want += ["wf/monitor.template.html", "tools/package.py", "tools/plan_appendix.py", "demo/session.py",
                 "contracts/README.md", "contracts/ledger.schema.json", "contracts/island.schema.json",
                 "tests/browser/driver.js", "tests/fixtures/large/make_large.py"]
        self.assertEqual(sorted(blocks), sorted(want))
        for rel, text in blocks.items():
            self.assertTrue(_same(rel, text, _bytes(ROOT, rel).decode("utf-8")),
                            "the plan's %s is stale: run python tools/package.py" % rel)
        self.assertIn("its sha256 is `%s`" % hashlib.sha256(_bytes(DIST)).hexdigest(), plan[:plan.index("\n## 1. ")], STALE)
        if os.path.exists(os.path.join(ROOT, "tools", "split.py")):
            self.assertEqual(_bytes(ROOT, "tools", "split.py").decode("utf-8"), _split_py(plan))
        code, out = _tool("tools/plan_appendix.py", "--check")
        self.assertEqual(code, 0, out)

    @needs("wf-build-plan.md")
    def test_S70_a_tree_split_from_the_plan_builds_the_same_file_and_the_same_plan(self):
        """What plan section 0 tells a reader to do, in an empty folder: split, build, compare."""
        d, plan = tmpdir("s70"), _plan()
        shutil.copy(PLAN, os.path.join(d, "wf-build-plan.md"))
        with open(os.path.join(d, "split.py"), "w", encoding="utf-8") as f:
            f.write(_split_py(plan))
        code, out = _tool("split.py", "wf-build-plan.md", cwd=d)
        self.assertEqual(code, 0, out)
        wrote = [l.split(" ", 1)[1] for l in out.splitlines()]
        self.assertEqual(wrote, [path for path, _, _ in re.findall(BLOCK, plan, re.S)])
        self.assertGreater(len(wrote), 30)
        for rel in wrote:
            self.assertTrue(_same(rel, _bytes(d, rel).decode("utf-8"), _bytes(ROOT, rel).decode("utf-8")), rel)
        self.assertEqual(_bytes(d, "tests", "__init__.py"), b"")  # an empty file comes back empty
        code, out = _tool("tools/package.py", cwd=d)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[-2:], ["package: sha256 " + hashlib.sha256(_bytes(DIST)).hexdigest(),
                                                 "package: wf-build-plan.md unchanged: it carries this tree"], out)
        self.assertEqual(_bytes(d, "dist", "wf.py"), _bytes(DIST), "the tree split from the plan builds another file")
        self.assertEqual(_bytes(d, "wf-build-plan.md"), _bytes(PLAN), "the plan rebuilt from its own tree differs")
        self.assertFalse(os.path.exists(os.path.join(d, "skills")), "no skill folder may appear where there was none")
        self.assertTrue(os.path.exists(os.path.join(d, ".specs", "wf", "MANIFEST.sha256")))

    @needs("wf-build-plan.md")
    def test_S70_a_block_survives_fences_and_markers_in_the_file(self):
        """A file holding backtick fences and the plan's own markers comes back byte for byte."""
        tick = "`"
        files = {
            "a/empty.txt": "",
            "a/fences.md": "\n".join(["text", tick * 3 + "python", "x = 1", tick * 3, tick * 4, "<!-- wf:end -->", "more",
                                      tick * 5 + "json", "<!-- wf:file x/planted.py -->", tick * 4, "print(1)", tick * 4,
                                      "<!-- wf:end -->", ""]),
            "b.py": "s = %r\n" % (tick * 9 + "\n<!-- wf:end -->"),
            "c/ticks": tick * 4 + "\n" + tick * 6 + "\n",
            "d/blank-lines.txt": "\n\n\n",
        }
        block = _tool_module("plan_appendix").block
        d = tmpdir("s70b")
        with open(os.path.join(d, "plan.md"), "w", encoding="utf-8", newline="") as f:
            f.write("# a plan\n\n" + "".join("### `%s`\n\n%s\n" % (path, block(path, text)) for path, text in files.items()))
        with open(os.path.join(d, "split.py"), "w", encoding="utf-8") as f:
            f.write(_split_py(_plan()))
        code, out = _tool("split.py", "plan.md", cwd=d)
        self.assertEqual((code, out.splitlines()), (0, ["wrote " + path for path in files]), out)
        for path, text in files.items():
            self.assertEqual(_bytes(d, path), text.encode("utf-8"), path)
        self.assertFalse(os.path.exists(os.path.join(d, "x")), "a marker inside a file was read as a block")
        for bad in (("no-newline.txt", "abc"), ("two words.txt", "abc\n")):  # what the format cannot carry is refused
            with self.assertRaises(SystemExit, msg=bad[0]):
                block(*bad)

    @needs("wf-build-plan.md")
    def test_S71_the_cli_tables_are_what_the_parser_takes(self):
        """Plan 4.11 against --help, for the package and for the single file."""
        plan = _plan()
        sec = plan[plan.index("\n### 4.11 CLI"):plan.index("\n### 4.12 ")]
        gen = sec[sec.index("<!-- wf:gen cli -->"):sec.index("<!-- wf:gen-end cli -->")]
        usage = dict(re.findall(r"^\| `wf (\w+) ?([^`]*)` \|", gen, re.M))
        order = re.findall(r"^\| `wf (\w+)", gen, re.M)
        rows = re.findall(r"^\| `(\w+)` \| `([^`]+)` \| (.*) \|$", gen, re.M)
        self.assertEqual([r for r in rows if not r[2].strip()], [], "an option without help text")
        by_row = {c: [{x.split()[0] for x in o.split(", ")} for cmd, o, _ in rows if cmd == c] for c in order}
        opts = {c: set().union(*by_row[c]) for c in order}
        exits = re.findall(r"^\| `(\w+)` \| [^|]+ \| [^|]+ \|$", sec[sec.index("<!-- wf:gen-end cli -->"):], re.M)
        self.assertEqual(exits, order, "the exit-code table needs one row per command, in the order of the command table")
        env = dict(os.environ, PYTHONPATH=ROOT + os.pathsep + os.environ.get("PYTHONPATH", ""), COLUMNS="200")
        for what, cmd in (("package", [sys.executable, "-m", "wf"]), ("single file", [sys.executable, DIST])):
            def help_of(*args):
                r = subprocess.run(cmd + list(args) + ["--help"], cwd=ROOT, text=True, capture_output=True, env=env, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                return r.stdout
            listed = re.search(r"\{([\w,]+)\}", help_of())[1].split(",")
            self.assertEqual(sorted(listed), sorted(order), what)
            if what == "package":
                self.assertEqual(listed, order, "4.11 lists the commands in the package's --help order")
            for c in order:
                text = help_of(c)
                head, _, tail = text.partition("\noptions:\n")
                took = {x.split()[0] for l in re.findall(r"^  (-\S.*?)(?:  .*)?$", tail, re.M) for x in l.split(", ")}
                self.assertEqual(took - {"-h", "--help"}, opts[c], "%s: options of `wf %s`" % (what, c))
                pos = re.findall(r"^  (\w+)", head.partition("positional arguments:\n")[2], re.M)
                self.assertEqual(pos, [t for t in usage[c].split() if t[0] not in "-[" and t.islower()], "%s: wf %s" % (what, c))
                shown = set(re.findall(r"(?<![\w-])(--?[a-z][\w-]*)", usage[c]))  # the two tables agree with each other
                self.assertTrue(shown <= opts[c] and all(shown & names for names in by_row[c]), "wf %s: %s" % (c, usage[c]))

    @needs("wf-build-plan.md")
    def test_every_carried_file_has_one_owner(self):
        """The ownership tables (plan section 10, contracts/README.md section 1) against the files the plan carries."""
        plan = _plan()
        files = [path for path, _, _ in re.findall(BLOCK, plan, re.S)] + ["tools/split.py", "dist/wf.py"]
        body = plan[plan.index("\nFile ownership:\n"):plan.index("\n**Attack list per invariant.**")]
        readme = _bytes(ROOT, "contracts", "README.md").decode("utf-8")
        readme = readme[readme.index("\n## 1. "):readme.index("\n## 2. ")]
        for what, text in (("plan section 10", body), ("contracts/README.md", readme)):
            owners = {}
            for owner, cell in re.findall(r"^\| ([^|]+) \| (.*) \|$", text, re.M):
                globs = [g for g in re.findall(r"`([^`]+)`", cell) if re.fullmatch(r"[\w./*-]+", g) and ("/" in g or "." in g)]
                if globs:
                    owners[owner] = [g.replace("**", "*") for g in globs]
            self.assertGreaterEqual(len(owners), 6, what)
            for f in files:
                mine = [o for o, globs in owners.items() if any(fnmatch.fnmatchcase(f, g) for g in globs)]
                self.assertEqual(len(mine), 1, "%s: %s is owned by %s" % (what, f, mine or "nobody"))


class Skill(unittest.TestCase):
    @needs("skills/wf/SKILL.md", "tools/check_skills.py")
    def test_skill_folder_has_no_findings(self):
        code, out = _tool("tools/check_skills.py", "skills/wf")
        self.assertEqual(code, 0, out)
        self.assertIn("0 findings", out)


if __name__ == "__main__":
    unittest.main()

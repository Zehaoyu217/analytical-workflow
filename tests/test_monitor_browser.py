"""S28 to S33: the monitor page in a real browser (plan sections 4.9 and 11; contracts/README.md sections 5, 10 to 12).

The pages are rendered here with wf.monitor.render (or by `wf view` for S33) and opened from file:// in headless
Chromium through Playwright, driven from Node by tests/browser/driver.js. The driver reports what it saw; these
tests judge it. They skip with a message only when node or Playwright is missing.

Run: python -m unittest tests.test_monitor_browser
"""
import ast, gzip, json, os, random, re, shutil, subprocess, unittest

from tests.helpers import FIXTURES, HERE, ROOT, island, needs, run_notebook, tmpdir, wf

DRIVER = os.path.join(HERE, "browser", "driver.js")
TEMPLATE = os.path.join(ROOT, "wf", "monitor.template.html")
CHECK_VERBS = {"check", "check_rows", "check_budget", "check_lineage", "check_confirmatory", "check_reviewed"}


def _node():
    for c in (os.environ.get("WF_NODE"), shutil.which("node"), os.path.expanduser("~/.local/node/bin/node")):
        if c and os.path.exists(c):
            return c
    return None


def _playwright(node):
    cands = [os.environ.get("WF_PLAYWRIGHT")]
    if node:
        cands.append(os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(node))), "lib", "node_modules", "playwright"))
        try:
            r = subprocess.run([node, "-p", "require.resolve('playwright/package.json')"], capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                cands.append(os.path.dirname(r.stdout.strip()))
        except (OSError, subprocess.SubprocessError):
            pass
    for c in cands:
        if c and os.path.exists(os.path.join(c, "package.json")):
            return c
    return None


NODE = _node()
PLAYWRIGHT = _playwright(NODE)
SKIP = (None if NODE and PLAYWRIGHT else
        "browser tests need Node and Playwright: %s" % ("node not found (set WF_NODE)" if not NODE else
                                                          "playwright not found (set WF_PLAYWRIGHT to its package folder)"))


def drive(job, timeout=300):
    """Run one driver job; return its result, or fail with the driver's error."""
    d = tmpdir("job")
    p = os.path.join(d, "job.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(job, f)
    r = subprocess.run([NODE, DRIVER, p], capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, WF_PLAYWRIGHT=PLAYWRIGHT))
    try:
        out = json.loads(r.stdout)
    except ValueError:
        raise AssertionError("driver printed no JSON (exit %d):\n%s\n%s" % (r.returncode, r.stdout[-2000:], r.stderr[-2000:]))
    if "error" in out:
        raise AssertionError("driver failed: " + out["error"])
    return out["result"]


def url(path):
    return "file://" + os.path.abspath(path)


def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def derived_replay_state(events, k):
    """contracts/README.md section 5, from derive() on the ledger prefix: what the page must show at position k."""
    from wf.derive import derive
    pre = derive([e for e in events if e["seq"] <= k])
    nodes = {key: {"current": n["current"]} for key, n in pre["nodes"].items()}
    badges = {key: [] for key in nodes}
    for c in pre["checks"]:
        last = {}
        for h in c["history"]:
            if h["on"] and h["on"][0] in badges:
                last[h["on"][0]] = h
        for key, h in last.items():
            badges[key].append([c["name"], h["ok"]])
    return {"nodes": nodes, "claims": {c["name"]: {"live": c["live"]} for c in pre["claims"]},
            "badges": {key: sorted(v) for key, v in badges.items()}}


# contracts/README.md section 11: the slots of each form of a patch check, and the line wf apply writes for it
PATCH_SLOTS = {"rows": {"n"}, "nulls": set(), "field": {"field", "op", "value"}, "keep": {"other"}, "budget": set(),
               "notfrom": {"other"}, "from": {"fn"}, "reviewed": set(), "conf": set()}


def py_ref(ref):
    """A reference as Python: res[k] -> res["k"], x[0] -> x[0], clean -> clean; (V) an integer only when the key is
    a canonical integer (res[007] -> res["007"]), and a key may hold brackets (res[a]b] -> res["a]b"])."""
    m = re.fullmatch(r"(?s)([^\[\]]+)\[(.*)\]", ref)
    if not (m and m.group(1).isidentifier()):
        return ref
    return "%s[%s]" % (m.group(1), m.group(2) if re.fullmatch(r"0|-?[1-9][0-9]*", m.group(2))
                       else json.dumps(m.group(2), ensure_ascii=False))


def section11_line(c):
    n, r = json.dumps(c["name"]), py_ref(c["on"])
    line = {"rows": lambda: 'check(%s, %s, lambda d: d["rows"] >= %d)' % (n, r, c["n"]),
            "nulls": lambda: 'check(%s, %s, lambda d: d["nulls"] == 0)' % (n, r),
            "field": lambda: "check(%s, %s, lambda d: d[%s] %s %s)" % (n, r, json.dumps(c["field"]), c["op"], c["value"]),
            "keep": lambda: "check_rows(%s, %s, %s)" % (n, r, py_ref(c["other"])),
            "budget": lambda: "check_budget(%s, %s)" % (n, r),
            "notfrom": lambda: "check_lineage(%s, %s, must_not=[%s])" % (n, r, py_ref(c["other"])),
            "from": lambda: "check_lineage(%s, %s, must=[%s])" % (n, r, json.dumps(c["fn"])),
            "reviewed": lambda: "check_reviewed(%s, %s)" % (n, r),
            "conf": lambda: "check_confirmatory(%s, %s)" % (n, r)}[c["form"]]()
    return line[:-1] + ", blocking=True)" if c.get("blocking") else line


def patch_errors(c, refs, used):
    """What section 11 refuses in one check of a patch, given the island's references and the names already taken."""
    if c.get("form") not in PATCH_SLOTS:
        return ["unknown form %r" % c.get("form")]
    slots, out = PATCH_SLOTS[c["form"]], []
    if not ({"form", "name", "on"} | slots) <= set(c) <= {"form", "name", "on", "blocking"} | slots:
        out.append("keys %s" % sorted(c))
    if not (isinstance(c.get("name"), str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,119}", c["name"])) or c.get("name") in used:
        out.append("name %r" % c.get("name"))
    for k in ("on", "other"):
        if k in c and c[k] not in refs:
            out.append("%s %r is not a current result's var" % (k, c[k]))
    if "blocking" in c and not isinstance(c["blocking"], bool):
        out.append("blocking")
    if "n" in slots and not (type(c.get("n")) is int and c["n"] >= 1):
        out.append("n")
    if "field" in slots and not (isinstance(c.get("field"), str) and c.get("op") in ("<", "<=", ">", ">=", "==", "!=")
                                 and isinstance(c.get("value"), str)
                                 and re.fullmatch(r"-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?", c["value"])):
        out.append("field/op/value")
    if "fn" in slots and not (isinstance(c.get("fn"), str) and c["fn"].isidentifier()):
        out.append("fn")
    return out


def clean(log):
    """What a page must never do: console errors or warnings, uncaught errors, dialogs, network requests."""
    return {k: log[k] for k in ("console", "pageerrors", "dialogs", "requests") if log.get(k)}


HOSTILE = '</script><img src=x onerror="window.__pwned=1"><!-- <b>bold</b> -->'
HOSTILE_SCRIPT = r'''# %% setup </script><img src=x onerror="window.__pwned=1"> <!--
WF_TITLE = "Title </script><script>window.__pwned=1</script> <!-- end"
WF_NOTE = "Note </script><img src=x onerror=window.__pwned=1>"
H = HOSTILE_VALUE


def make(n):
    """Doc </script><img src=x onerror=window.__pwned=1>"""
    print("printed " + H)
    return {"v": n, "s": H, "big": 2 ** 60 + 1}


def grow(r):
    return {"v": r["v"] + 1, "s": r["s"] + "<i>x</i>"}


# %% look </script><svg onload=window.__pwned=1>
print("look output " + H)

# %% steps <img src=x onerror="window.__pwned=1">
a = step(make, 3, name="s" + H)
b = step(grow, a, name="g<svg onload=window.__pwned=1>")
d = decide("d" + H, {"k": H}, why="why " + H)
check("c" + H, a, lambda r: (r["v"] > 0, "detail " + H), note="note " + H)
check("f<b>flag</b>", b, lambda r: (r["v"] > 100, "flag " + H))
claim("cl" + H, "claim " + H + " {r.v} and {q.v}", r=a, q=b)
'''.replace("HOSTILE_VALUE", repr(HOSTILE))


@needs("tests/fixtures/poc/island.json", "tests/fixtures/poc/ledger.jsonl", "tests/fixtures/large/island.json.gz")
@unittest.skipIf(SKIP, SKIP)
class MonitorBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from wf.monitor import render
        d = tmpdir("monitor")
        with open(os.path.join(FIXTURES, "poc", "island.json"), encoding="utf-8") as f:
            cls.poc = json.load(f)
        with gzip.open(os.path.join(FIXTURES, "large", "island.json.gz"), "rt", encoding="utf-8") as f:
            cls.large = json.load(f)
        cls.poc_html, cls.large_html = os.path.join(d, "poc.html"), os.path.join(d, "large.html")
        for path, isl in ((cls.poc_html, cls.poc), (cls.large_html, cls.large)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(render(isl))
        cls._scans = {}

    def scan(self, name):
        if name not in self._scans:
            path = self.poc_html if name == "poc" else self.large_html
            self._scans[name] = drive({"kind": "scan", "url": url(path), "widths": [380, 390, 1320],
                                       "search": "join_vendor" if name == "poc" else "c49_03"})
        return self._scans[name]

    def test_S28_replay_equivalence(self):
        events = read_jsonl(os.path.join(FIXTURES, "poc", "ledger.jsonl"))
        seqs = [e["seq"] for e in events]
        positions = sorted({0, seqs[-1]} | set(random.Random(28).sample(seqs[:-1], 18)))
        self.assertEqual(len(positions), 20)
        r = drive({"kind": "replay", "url": url(self.poc_html), "positions": positions})
        self.assertEqual(clean(r["log"]), {})
        for k, page in zip(positions, r["states"]):
            page["badges"] = {key: sorted(v) for key, v in page["badges"].items()}
            self.assertEqual(page, derived_replay_state(events, k), "replay state at position %d" % k)
        self.assertEqual(r["states"][0], {"nodes": {}, "claims": {}, "badges": {}})
        self.assertTrue(all(x["nodes"] > 0 and x["detail"] > 0 for x in r["drawn"]), r["drawn"])

    def test_S29_large_fixture_opens_fast_with_groups_collapsed(self):
        self.assertGreaterEqual(len(self.large["nodes"]), 1000)
        r = drive({"kind": "large", "url": url(self.large_html), "search": "c49_03"})
        self.assertEqual(clean(r["log"]), {})
        self.assertLess(r["log"]["openMs"], 3000, "open to first render, wall clock")
        self.assertLessEqual(r["boxes"], 80, r)
        self.assertGreaterEqual(r["groups"], 10, r)
        self.assertGreater(r["boxesExpanded"], r["boxes"], "expanding a group draws its members")
        self.assertGreater(r["boxesExpandedByKeyboard"], r["boxesExpanded"], "Enter, Enter on a group draws its members")
        self.assertGreaterEqual(r["searchHits"], 1)
        self.assertEqual(r["searchSelected"], "c49_03")
        self.assertEqual(r["focusedAfterSearch"] is not None, True, "the found node takes the focus")
        self.assertLess(r["replayStepMs"], 1000)
        self.assertGreater(r["stateSize"], 100)
        self.assertLess(max(r["views"].values()), 2000, r["views"])

    def test_S30_offline_from_file(self):
        with open(TEMPLATE, encoding="utf-8") as f:
            tpl = f.read()
        for pat in (r"https?://", r"<link\b", r"@import", r"url\((?!#)",r"<img\b", r"<iframe\b", r"\bfetch\(", r"XMLHttpRequest",
                    r"WebSocket", r"EventSource", r"sendBeacon", r"\bimport\(", r"\balert\(", r"\bconfirm\(", r"\bprompt\(",
                    r"localStorage", r"indexedDB"):
            self.assertIsNone(re.search(pat, tpl), "template contains " + pat)
        for name in ("poc", "large"):
            for res in self.scan(name):
                self.assertEqual(res["protocol"], "file:")
                self.assertEqual(clean(res["log"]), {}, "%s at %d px" % (name, res["width"]))
        # in the page, from file:// and with no request: a patch for wf apply (section 11) and a notebook (section 10)
        res = self.scan("poc")[-1]
        patch = json.loads(res["patch"]["text"])
        self.assertEqual(res["patch"]["name"], "wf-patch.json")
        self.assertEqual(json.loads(res["patchShown"]), patch)
        self.assertEqual(set(patch), {"wf_patch", "script", "script_sha", "title", "checks"})
        self.assertEqual((patch["wf_patch"], patch["script"], patch["script_sha"], patch["title"]),
                         (2, "analysis.py", self.poc["meta"]["script_sha"], "checks added from the monitor"))
        self.assertEqual([c["form"] for c in patch["checks"]], ["nulls", "rows", "field", "keep", "from"])
        cur = [n["var"] for n in self.poc["nodes"].values() if n["current"] and n.get("var")]
        refs = {n["var"] for n in self.poc["nodes"].values() if n["current"] and n.get("var") and n["kind"] != "count"
                and cur.count(n["var"]) == 1}  # V: a var several current results share is refused
        used = {c["name"] for c in self.poc["checks"]} | {c["name"] for c in self.poc["plan"]["checks"]}
        lines = []
        for c, shown in zip(patch["checks"], res["previews"]):
            self.assertEqual(patch_errors(c, refs, used), [], c)
            used.add(c["name"])
            line = section11_line(c)
            self.assertEqual(shown, line, "the preview is the line wf apply writes")
            call = ast.parse(line).body[0].value
            self.assertIn(call.func.id, CHECK_VERBS)
            self.assertEqual(call.args[0].value, c["name"])
            lines.append(line)
        self.assertEqual(len(lines), 5)
        self.assertEqual(res["patchLines"], "# %% checks added from the monitor\n" + "\n".join(lines))
        self.assertEqual(patch["checks"][1], dict(patch["checks"][1], n=5, blocking=True))
        self.assertTrue(lines[1].endswith(", blocking=True)"))
        self.assertEqual((patch["checks"][2]["field"], patch["checks"][2]["op"], patch["checks"][2]["value"]), ("max_smd", "<=", "1e-3"))
        self.assertEqual((patch["checks"][4]["fn"], patch["checks"][4]["name"]), ("validate_model", "from_validate"))
        self.assertNotIn("blocking", patch["checks"][2])
        nb = json.loads(res["notebook"]["text"])
        self.assertTrue(res["notebook"]["name"].endswith(".ipynb"))
        md = "".join(nb["cells"][0]["source"])
        self.assertIn("**Overrides in effect:** `{", md)
        self.assertIn("the claims keep their original wording", md)
        self.assertIn("UTC).", md)
        self.assertIn("claims keep their original wording", res["whatif"])
        self.assertEqual("".join(nb["cells"][1]["source"]), self.poc["export"]["shim"])
        self.assertEqual(nb["cells"][-1]["source"], ["wf_report()"])
        self.assertEqual(res["exportTargets"][0], "*")
        # the downloaded notebook runs with no wf and no agent (I12); the override repeats the recorded value
        p = os.path.join(tmpdir("pagenb"), res["notebook"]["name"])
        with open(p, "w", encoding="utf-8") as f:
            f.write(res["notebook"]["text"])
        rc, out = run_notebook(p)
        self.assertEqual(rc, 0, out[-2000:])
        self.assertIn("15 of 15 results match the recorded run.", out)

    def test_S31_390px_no_sideways_scroll(self):
        for name in ("poc", "large"):
            for res in self.scan(name):
                for v, o in res["views"].items():
                    if res["width"] < 1000:
                        self.assertLessEqual(o["over"], 0, "%s at %d px, view %s: %s" % (name, res["width"], v, o["bad"]))
                self.assertEqual(clean(res["log"]), {}, "%s at %d px" % (name, res["width"]))
            self.assertEqual(len(self.scan(name)[0]["views"]) >= 8, True)

    def test_S32_keyboard_only(self):
        r = drive({"kind": "keyboard", "url": url(self.poc_html), "search": "confirm"})
        self.assertEqual(clean(r["log"]), {})
        for v, x in r["views"].items():
            self.assertGreater(x["expected"], 10, v)
            self.assertEqual(x["missing"], [], "view %s: not reachable with Tab" % v)
            self.assertEqual(x["invisible"], [], "view %s: focus not visible" % v)
        self.assertTrue(r["enterSelects"])
        self.assertEqual(r["enterAgain"], {"id": "detail", "vis": True})
        self.assertTrue(r["searchEnter"])
        self.assertEqual(r["slider"]["after"], 1, r["slider"])

    def assertInert(self, r, shown):
        """Nothing became markup or ran, and every hostile string is on the page as text."""
        self.assertEqual(clean(r["log"]), {})
        dom = r["dom"]
        self.assertIsNone(dom["pwned"])
        self.assertEqual((dom["img"], dom["iframe"], dom["scripts"], dom["bold"], dom["onAttrs"], dom["comments"]), (0, 0, 2, 0, [], 0), dom)
        text = r["text"] + "\n".join(r["details"])
        for s in shown:
            self.assertIn(s, text, "shown as text: " + s)

    def test_S33_hostile_strings_stay_text(self):
        # 1. a ledger written by `wf exec` from a script whose names, notes, titles and output are markup
        d = tmpdir("hostile")
        with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
            f.write(HOSTILE_SCRIPT)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        rc, out = wf(d, "view", "analysis.py")
        self.assertEqual(rc, 0, out)
        page = os.path.join(d, "monitor.html")
        with open(page, encoding="utf-8") as f:
            html = f.read()
        body = re.search(r'<script type="application/json" id="wf-data">(.*?)</script>', html, re.S).group(1)
        self.assertNotIn("<", body, "gap 12: every '<' in the island is written as \\u003c")
        self.assertIn("s" + HOSTILE, {n["name"] for n in island(page)["nodes"].values()})
        r = drive({"kind": "hostile", "url": url(page), "search": "s</script>"})
        self.assertInert(r, ("s" + HOSTILE, "why " + HOSTILE, "note " + HOSTILE, "detail " + HOSTILE, "printed " + HOSTILE,
                             "look output " + HOSTILE, "f<b>flag</b>", "steps <img src=x onerror=\"window.__pwned=1\">",
                             "Note </script><img src=x onerror=window.__pwned=1>"))
        self.assertEqual(r["dom"]["title"], "Title </script><script>window.__pwned=1</script> <!-- end")
        self.assertTrue(r["notebooks"])
        for nb in r["notebooks"]:
            self.assertIn(HOSTILE, "".join("".join(c["source"]) for c in json.loads(nb)["cells"]))
        # gap 18: an integer beyond 2^53 travels as a string and is shown as given
        self.assertEqual(r["detailBig"], {"island": str(2 ** 60 + 1), "shown": str(2 ** 60 + 1)})
        # 2. the island additions of contracts section 12 (environment, warnings, a by-reference node, serializer), same strings
        from tests.schemacheck import errors
        from wf.monitor import render
        isl = hostile_additions(self.poc)
        with open(os.path.join(ROOT, "contracts", "island.schema.json"), encoding="utf-8") as f:
            self.assertEqual(errors(isl, json.load(f)), [])
        page2 = os.path.join(d, "additions.html")
        with open(page2, "w", encoding="utf-8") as f:
            f.write(render(isl))
        r = drive({"kind": "hostile", "url": url(page2), "search": "ref<"})
        self.assertGreaterEqual(r["searchHits"], 1)
        self.assertInert(r, ("python 3.11 " + HOSTILE, "pandas" + HOSTILE, "literal path " + HOSTILE, "import * " + HOSTILE,
                             "warehouse.duckdb#" + HOSTILE, "fp " + HOSTILE, "custom:" + HOSTILE, "ref" + HOSTILE))

    def test_export_after_cells_were_removed_without_a_rerun(self):
        d = tmpdir("gone")
        script = os.path.join(d, "analysis.py")
        with open(script, "w", encoding="utf-8") as f:
            f.write(GONE_SCRIPT)
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        with open(script, "w", encoding="utf-8") as f:
            f.write(GONE_SCRIPT.split("# %% b")[0])  # cells b and c removed, and the script not run again
        rc, out = wf(d, "view", "analysis.py")
        self.assertEqual(rc, 0, out)
        js, job = os.path.join(d, "gone.js"), os.path.join(d, "job.json")
        with open(js, "w", encoding="utf-8") as f:
            f.write(GONE_JS)
        with open(job, "w", encoding="utf-8") as f:
            json.dump({"url": url(os.path.join(d, "monitor.html"))}, f)
        p = subprocess.run([NODE, js, job], capture_output=True, text=True, timeout=300, env=dict(os.environ, WF_PLAYWRIGHT=PLAYWRIGHT))
        r = json.loads(p.stdout or "{}")
        self.assertNotIn("error", r, r.get("error"))
        self.assertEqual(clean(r["log"]), {})  # no TypeError, no console error
        self.assertEqual(set(r["targets"]), {"*", "claim:c"} | {k for k in island(os.path.join(d, "monitor.html"))["nodes"]})
        self.assertEqual(r["built"], ["stale"] * len(r["targets"]))
        for seen in r["seen"] + [r["fromClaim"]]:
            self.assertIn("rerun the script before exporting", seen["info"], seen)
            self.assertEqual((seen["text"], seen["download"], seen["copy"]), ("", False, False), seen)
        self.assertEqual(r["fromClaim"]["target"], "claim:c")
        self.assertNotIn("downloads", r)


# Item 4 of the second hardening round: a script that loses cells after its last run, rebuilt with `wf view` and no rerun.
GONE_SCRIPT = '''# %% a
def f(n):
    return {"v": float(n)}


x = step(f, 1, name="x")

# %% b
y = step(f, 2, name="y")

# %% c
claim("c", "x is {r.v} and y is {q.v}", r=x, q=y)
'''

# Open the page, go to the Export view and pick every target; then the claim's own export button. Report what each showed.
GONE_JS = r"""'use strict';
const fs = require('fs');
const {chromium} = require(process.env.WF_PLAYWRIGHT);
(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const out = {log: {console: [], pageerrors: [], dialogs: [], requests: []}, seen: []};
  const browser = await chromium.launch({headless: true});
  try {
    const ctx = await browser.newContext({acceptDownloads: true});
    const page = await ctx.newPage();
    page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') out.log.console.push(m.type() + ': ' + m.text()); });
    page.on('pageerror', e => out.log.pageerrors.push(String(e && e.stack || e)));
    page.on('dialog', d => { out.log.dialogs.push(d.message()); d.dismiss().catch(() => {}); });
    page.on('request', r => { if (r.url() !== job.url && !/^(blob|data):/.test(r.url())) out.log.requests.push(r.url()); });
    page.on('download', d => { out.downloads = (out.downloads || 0) + 1; });
    await page.goto(job.url, {waitUntil: 'load'});
    await page.waitForFunction(() => window.__wfReady !== undefined, null, {timeout: 20000});
    const show = async v => {
      await page.evaluate(h => { location.hash = '#' + h; }, v);
      await page.waitForFunction(h => !document.getElementById('v-' + h).hidden, v);
    };
    const look = () => page.evaluate(() => ({target: document.getElementById('ex-target').value,
      info: document.getElementById('ex-info').textContent, text: document.getElementById('ex-text').value,
      download: !document.getElementById('ex-dl').hidden, copy: !document.getElementById('ex-copy').disabled}));
    await show('export');
    out.targets = await page.$$eval('#ex-target option', os => os.map(o => o.value));
    for (const t of out.targets) {
      await page.selectOption('#ex-target', t);
      out.seen.push(await look());
    }
    out.built = await page.evaluate(ts => ts.map(t => { const b = window.__wf.buildNotebook(t); return b ? (b.stale ? 'stale' : 'notebook') : null; }), out.targets);
    await show('claims');
    const btn = page.locator('#v-claims [data-export]').first();
    if (await btn.count()) {
      await btn.click();
      await page.waitForFunction(() => !document.getElementById('v-export').hidden);
      out.fromClaim = await look();
    }
    await ctx.close();
  } catch (e) { out.error = String(e && e.stack || e); }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})();
"""


def hostile_additions(poc):
    """The POC island with every build addition present, each carrying markup (contracts/README.md section 12)."""
    isl = json.loads(json.dumps(poc))
    isl["meta"]["env"] = {"python": "3.11 " + HOSTILE, "platform": "darwin", "wf": "0.2",
                          "packages": {"pandas" + HOSTILE: "2.2 " + HOSTILE, "numpy": "2.0"}}
    first = isl["nodes"][isl["order"][0]]
    first["warnings"] = ["reads a file by literal path " + HOSTILE]
    first["ser"] = "custom:" + HOSTILE
    isl["cells"][first["cell"]]["warnings"] = ["import * " + HOSTILE]
    rk = "ab" * 16
    isl["nodes"][rk] = {"key": rk, "name": "ref" + HOSTILE, "kind": "ref", "first_seq": 1, "first_run": 1, "n_exec": 1,
                        "inputs": [], "status": "ok", "touch": [[1, 1]], "current": True, "superseded_by": None,
                        "alive": [[1, None]], "cell": first["cell"], "occ": 0, "anc": [], "checks": [], "reviews": [],
                        "location": "warehouse.duckdb#" + HOSTILE, "fingerprint": "fp " + HOSTILE, "var": "src"}
    isl["order"].insert(0, rk)
    first["inputs"].append({"key": rk, "arg": "src"})
    return isl


if __name__ == "__main__":
    unittest.main()

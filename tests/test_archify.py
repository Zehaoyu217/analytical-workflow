"""S107 to S113: drafts for archify (contracts section 21), written from the ledger by `wf archify`, and the lite
renderer that draws them without archify (section 22).

Every test reads the drafts as archify would: the rules archify states for a data-flow diagram (2 to 5 stages, at most
5 boxes in each, ids it accepts, a label on every flow) are checked here without archify. S110 runs archify itself,
when ARCHIFY names its archify.mjs and Node is on the path; otherwise it is skipped.

Run: python -m unittest tests.test_archify        (WF_CMD chooses the wf under test, see tests/helpers.py)
"""
import json, os, re, shutil, subprocess, unittest

from tests.helpers import copy_demo, tmpdir, wf

ORDERS = "day,region,amount\n2026-07-01,N,10\n2026-07-02,S,5\n2026-06-30,N,99\n2026-07-03,N,2.5\n"
PLAIN = '''"""What did each region sell in the quarter?"""
import csv, json
from pathlib import Path

HERE = str(Path(__file__).parent)
START = "2026-07-01"  # the first day of the quarter
REGIONS = ["N", "S"]  # the regions reported


def load(path):
    """Reads the orders, one dict a row."""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    return rows


orders = load(HERE + "/orders.csv")
total = 0.0
by_region = {r: 0.0 for r in REGIONS}
for row in orders:
    if row["day"] >= START and row["region"] in REGIONS:
        total += float(row["amount"])
        by_region[row["region"]] += float(row["amount"])
answer = {"total": total, "by_region": by_region}
with open(HERE + "/answer.json", "w") as f:
    json.dump(answer, f)
'''
ID = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]*$")


def plain():
    d = tmpdir("arplain")
    with open(os.path.join(d, "orders.csv"), "w") as f:
        f.write(ORDERS)
    with open(os.path.join(d, "analysis.py"), "w") as f:
        f.write(PLAIN)
    rc, out = wf(d, "run", "analysis.py")
    assert rc == 0, out
    return d


def drafts(d, *extra):
    rc, out = wf(d, "archify", "analysis.py", "-o", "drafts", *extra)
    assert rc == 0, out
    o = os.path.join(d, "drafts")
    def read(n):
        with open(os.path.join(o, n), encoding="utf-8") as f:
            return f.read()

    return out, json.loads(read("lineage.dataflow.json")), json.loads(read("runs.timeline.json")), read("answer.archify.md")


class Drafts(unittest.TestCase):
    def shape(self, df):
        """The rules archify states for a data-flow diagram, checked without archify."""
        self.assertEqual((df["schema_version"], df["diagram_type"]), (1, "dataflow"))
        self.assertTrue(df["meta"]["output"].endswith(".html"))
        self.assertEqual(df["meta"]["quality_profile"], "showcase")
        self.assertNotIn("animation", df["meta"])  # archify: motion is on by default; omit it
        self.assertTrue(2 <= len(df["stages"]) <= 5, df["stages"])
        ids = [n["id"] for n in df["nodes"]]
        self.assertEqual(len(ids), len(set(ids)))
        for n in df["nodes"]:
            self.assertRegex(n["id"], ID)
            self.assertIn(n["type"], ("frontend", "backend", "database", "cloud", "security", "messagebus", "external"))
            self.assertTrue(0 <= n["stage"] < len(df["stages"]))
            self.assertLessEqual(len(n.get("explanation", "")), 1200)
        for s in range(len(df["stages"])):
            self.assertLessEqual(sum(1 for n in df["nodes"] if n["stage"] == s), 5)
        for f in df["flows"]:
            self.assertIn(f["from"], ids)
            self.assertIn(f["to"], ids)
            self.assertTrue(1 <= len(f["label"]) <= 17, f["label"])
        return {n["label"]: n for n in df["nodes"]}

    def test_S107_a_study_of_verbs_draws_the_claim_it_confirms(self):
        d = copy_demo()
        out, df, tl, md = drafts(d)
        boxes = self.shape(df)
        target = [n for n in df["nodes"] if n["type"] == "frontend"]
        self.assertEqual(len(target), 1)  # the confirmatory claim's result, drawn as the answer
        self.assertIn("finalize dataflow lineage.dataflow.json lineage.html", out)
        self.assertTrue(any(n.get("tag") == "held out" for n in boxes.values()), sorted(boxes))  # the held-out split, marked
        self.assertTrue(any(f.get("payload") for f in df["flows"]))  # a sample of what flows, from the record
        self.assertEqual([e["at"] for e in tl["events"]], sorted(e["at"] for e in tl["events"]))
        self.assertTrue(all(e["at"].endswith("Z") for e in tl["events"]))
        self.assertIn("runs", [l["id"] for l in tl["lanes"]])
        rc, again = wf(d, "archify", "analysis.py", "--target", "no_such_name", "-o", "x")
        self.assertEqual(rc, 1)
        self.assertIn("no claim or current result named", again)

    def test_S108_plumbing_is_drawn_through_and_a_loop_is_one_box(self):
        d = plain()
        _out, df, _tl, _md = drafts(d)
        boxes = self.shape(df)
        names = [n["label"] for n in df["nodes"]]
        self.assertNotIn("HERE", names)  # a constant that only holds a path
        self.assertNotIn("rows", names)  # a local inside a helper function
        self.assertEqual(names.count("total"), 1)  # `total = 0.0` and the total after the loop: one box
        self.assertTrue(any(n["type"] == "messagebus" for n in df["nodes"]), names)  # the loop that makes the totals
        self.assertIn("answer.json", boxes)
        self.assertEqual(boxes["answer.json"]["stage"], boxes["answer"]["stage"])  # a written file sits beside its value
        self.assertIn("START = 2026-07-01 (the first day of the quarter)", boxes["Settings"]["explanation"])  # settings read together: one box, notes kept
        self.assertIn("An input file: orders.csv, fingerprint sha256:", boxes["orders.csv"]["explanation"])
        ids = {n["label"]: n["id"] for n in df["nodes"]}
        main = {(f["from"], f["to"]) for f in df["flows"] if f["variant"] == "emphasis"}
        self.assertIn((ids["total"], ids["answer"]), main)  # the main path runs unbroken to the answer
        self.assertIn((ids["answer"], ids["answer.json"]), main)

    def test_S108_a_script_that_works_inside_main_keeps_its_steps(self):
        d = tmpdir("armain")
        with open(os.path.join(d, "orders.csv"), "w") as f:
            f.write(ORDERS)
        head, body = PLAIN.split('orders = load(HERE + "/orders.csv")\n')
        with open(os.path.join(d, "analysis.py"), "w") as f:
            f.write(head + "def main():\n" + "".join("    " + l if l.strip() else l for l in ('orders = load(HERE + "/orders.csv")\n' + body).splitlines(True))
                    + "\n\nmain()\n")
        rc, out = wf(d, "run", "analysis.py")
        self.assertEqual(rc, 0, out)
        _out, df, _tl, _md = drafts(d)
        names = [n["label"] for n in self.shape(df).values()]
        for name in ("orders", "total", "by_region", "answer", "answer.json"):
            self.assertIn(name, names)  # main's own values are the analysis, not plumbing
        self.assertNotIn("rows", names)  # the helper's local still is

    def test_S109_the_answer_page_leads_with_the_question_and_its_answer(self):
        d = plain()
        _out, _df, _tl, md = drafts(d)
        lines = md.splitlines()
        self.assertEqual(lines[0], "# What did each region sell in the quarter? {#answer}")  # the script's docstring, S103
        self.assertTrue(lines[2].startswith("The result `answer.json` is"), lines[2])
        self.assertIn("@diagram dataflow id=lineage-flow source=lineage.dataflow.json", md)
        self.assertIn("@diagram timeline id=run-history source=runs.timeline.json", md)
        self.assertIn("- [ ] Run `python wf.py verify analysis.py`", md)
        rc, out = wf(tmpdir("arnone"), "archify", "analysis.py")
        self.assertEqual(rc, 1)
        self.assertIn("no record beside", out)

    def lite_pages(self, d, out):
        """The three lite pages: offline, with the note that recommends archify, and the data their clicks read."""
        for page in ("lineage.lite.html", "runs.lite.html", "answer.lite.html"):
            with open(os.path.join(d, "drafts", page), encoding="utf-8") as f:
                h = f.read()
            self.assertIn("checked: 0 findings", out)
            self.assertIn("default-src 'none'", h)  # the page cannot fetch anything
            self.assertNotRegex(h, r"<script[^>]+src=|<link |<img |url\(http")
            self.assertIn('we recommend <a href="https://archify.si">archify</a>', h)
            self.assertIn("not affiliated with or endorsed by archify", h)
            for blob in re.findall(r'<script type="application/json" class="lt-data">(.*?)</script>', h, re.S):
                json.loads(blob)
        return h

    def test_S111_the_lite_pages_draw_the_drafts_without_archify(self):
        for d in (copy_demo(), plain()):
            rc, out = wf(d, "archify", "analysis.py", "-o", "drafts", "--lite")
            self.assertEqual(rc, 0, out)
            answer = self.lite_pages(d, out)
            with open(os.path.join(d, "drafts", "lineage.dataflow.json"), encoding="utf-8") as f:
                df = json.load(f)
            with open(os.path.join(d, "drafts", "lineage.lite.html"), encoding="utf-8") as f:
                page = f.read()
            for n in df["nodes"]:
                self.assertIn('data-id="n:%s"' % n["id"], page)
            for fl in df["flows"]:
                self.assertIn('data-id="f:%s"' % fl["id"], page)
            self.assertEqual(answer.count('class="lt-fig"'), 2)  # both diagrams, drawn inside the answer
            self.assertIn('<p class="lt-lead">', answer)
        rc, out = wf(d, "lite", os.path.join(d, "drafts"), os.path.join(d, "nothing_here"))
        self.assertEqual(rc, 1)  # a folder without drafts is an error; the other is still drawn
        self.assertIn("no drafts in", out)
        self.assertIn("wf lite: 3 pages", out)

    def test_S112_random_drafts_draw_with_no_line_through_a_box_and_none_on_another(self):
        import random
        rng, folders = random.Random(11), []
        for i in range(60):
            S = rng.randint(2, 5)
            nodes = [{"id": "n%d_%d" % (s, r), "type": rng.choice(["backend", "database", "external", "security", "frontend", "messagebus"]),
                      "label": "v%d_%d" % (s, r) + "x" * rng.randint(0, 14), "sublabel": "%d rows" % i, "stage": s}
                     for s in range(S) for r in range(rng.randint(1, 5))]
            ids = [n["id"] for n in nodes]
            flows = []
            for b in ids:
                for a in rng.sample(ids, min(len(ids), rng.randint(0, 3))):
                    if a != b and (a[1] < b[1] or (a[1] == b[1] and ids.index(a) < ids.index(b))) and not any(f["from"] == a and f["to"] == b for f in flows):
                        flows.append({"id": "f-%s-%s" % (a, b), "from": a, "to": b, "label": rng.choice(["x", "orders", "vendor_map_long"]),
                                      "variant": rng.choice(["default", "emphasis", "dashed"])})
            d = tmpdir("lt%d" % i)
            with open(os.path.join(d, "lineage.dataflow.json"), "w", encoding="utf-8") as f:
                json.dump({"stages": [{"label": "S%d" % s} for s in range(S)], "nodes": nodes, "flows": flows, "meta": {"title": "t"}}, f)
            folders.append(d)
        rc, out = wf(folders[0], "lite", *folders)
        self.assertEqual(rc, 0, "\n".join(l for l in out.splitlines() if "finding:" in l)[:3000])
        self.assertEqual(out.count("checked: 0 findings"), 60)

    def test_S113_the_answer_draft_is_text_never_markup(self):
        d = tmpdir("ltesc")
        with open(os.path.join(d, "answer.archify.md"), "w", encoding="utf-8") as f:
            f.write('# Is <b>this</b> safe? {#answer}\n\nIt says <script>alert(1)</script> and [a link](javascript:alert(1)) '
                    'and [the docs](https://example.org/x).\n\n| a | b |\n| --- | --- |\n| <i>x</i> | `y` {caution:Flag} |\n\n'
                    '@diagram dataflow id=gone source=missing.dataflow.json\n')
        rc, out = wf(d, "lite", d)
        self.assertEqual(rc, 1)  # the diagram it names is not there: said, and the page is still written
        self.assertIn("the diagram missing.dataflow.json is not drawn", out)
        with open(os.path.join(d, "answer.lite.html"), encoding="utf-8") as f:
            h = f.read()
        body = h.split("<main", 1)[1].split("<footer", 1)[0]
        self.assertNotIn("<script>alert", body)
        self.assertNotIn("<b>this", body)
        self.assertNotIn('href="javascript', body)
        self.assertIn('<a href="https://example.org/x">the docs</a>', body)
        self.assertIn('<span class="lt-badge">Flag</span>', body)

    @unittest.skipUnless(os.environ.get("ARCHIFY", "").endswith(".mjs") and shutil.which("node"), "set ARCHIFY to archify.mjs to run archify itself")
    def test_S110_archify_accepts_every_draft(self):
        for d in (copy_demo(), plain()):
            out, _df, _tl, _md = drafts(d)
            o = os.path.join(d, "drafts")
            for kind, src, page, q in (("dataflow", "lineage.dataflow.json", "lineage.html", ["--quality", "showcase"]),
                                       ("timeline", "runs.timeline.json", "runs.html", ["--quality", "showcase"]),
                                       ("explainer", "answer.archify.md", "answer.html", [])):
                r = subprocess.run(["node", os.environ["ARCHIFY"], "finalize", kind, src, page, "--json"] + q, cwd=o,
                                   capture_output=True, text=True, timeout=600)
                receipt = json.loads(r.stdout)
                self.assertEqual(receipt["status"], "pass", (kind, receipt.get("diagnostics")))


if __name__ == "__main__":
    unittest.main()

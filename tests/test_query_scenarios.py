"""S38 to S43: the query layer's acceptance scenarios (plan section 11), end to end through the CLI.

Run: python -m unittest tests.test_query_scenarios        (WF_CMD chooses the wf under test, see tests/helpers.py)
"""
import json, os, re, shutil, statistics, subprocess, sys, time, unicodedata, unittest

from tests.helpers import HERE, by_name, build_demo, copy_demo, edit, ledger_events, state, tmpdir, wf

SCREEN = 30
EDGE_TYPES = {"input", "decides", "evidence", "cites", "checks", "revises", "supersedes", "reviews", "counts", "replicates"}

# A small analysis for S42 and S43: a by-reference input, and a column named in prose, in a comment and as a local
# variable in one function, but as a quoted name or an attribute only in the others.
PRICES = '''# %% load
import pandas as pd


def load(src):
    """Read the price list. Every price is in dollars."""
    return pd.DataFrame({"price": [1.0, 2.5, 4.0], "qty": [3, 1, 2]})


prices = ref("prices.csv", "FINGERPRINT", name="prices")
t = step(load, prices)

# %% totals
def total(t):
    """Revenue: price times quantity."""
    return {"revenue": float((t.price * t.qty).sum())}


rev = step(total, t)
check("revenue_positive", rev, lambda d: d["revenue"] > 0)

# %% unrelated
def count_rows(t):
    """How many rows. The price is not used here."""
    # the price column is ignored on purpose
    price = len(t)
    return {"n": price}


n = step(count_rows, t)
claim("revenue", "Revenue is {r.revenue:.2f}.", r=rev)
'''


NL, ESC, LONG = "evil\nname\nwith\nlines", "\x1b[31mRED\x1b[0m\x1b[2J", "L" * 5000

# Rule 1 under attack: names, details, notes, reasons, cell titles, errors, a column, a code comment and claim texts with
# newlines, ANSI escapes, a bell and 5,000 characters. Run twice (K changes, RAWCTL is a raw ESC and BEL), with a
# review between the runs, so there are versions, a fix, a revision, a review, a failed step and open flags.
HOSTILE = r'''# %% setup RAWCTL title
import pandas as pd

NL = "evil\nname\nwith\nlines"
ESC = "\x1b[31mRED\x1b[0m\x1b[2J"
LONG = "L" * 5000
K = KVALUE


def f(n):
    # a raw escape in the code: RAWCTL
    return {"v": n + K, "msg": "line1\nline2\n" * 30, "esc": ESC, ESC + "\nfield": 1.5}


def tab(r):
    return pd.DataFrame({NL: [1.0, 2.0, r["v"]], "ok": [1, 2, 3]})


def use(t, d):
    return {"n": float(len(t)) + K, "k": d["k"]}


def boom(r):
    raise ValueError("boom\n" * 40 + ESC)


# %% steps
a = step(f, 1, name=NL)
b = step(f, 2, name=ESC)
c = step(f, 3, name=LONG)
t = step(tab, a, name="tab" + NL)
d = decide(NL + "dec", {"k": ESC + str(K)}, why="why\n" * 40)
plan = decide(ESC + "plan", {"plan": NL}, why=LONG)
u = step(use, t, d, name="use" + ESC)

# %% checks
check(NL, a, lambda x: (x["v"] > 1.5, "detail\n" * 50), blocking=True, note="note\n" * 30)
check(ESC, b, lambda x: (False, ESC * 3))
check(LONG, c, lambda x: (False, "D" * 20000))
check_reviewed(LONG + "reviewed", plan)

# %% claims
claim(NL + "claim", "value {r.v} and {r.msg}", r=a)
claim(ESC, "esc {r.esc}", r=b)
claim(LONG, "long {r.v}", r=c)
claim(NL, "same name as a result: {r.v}", r=a)
claim("lesson" + NL, "lesson\n" * 30 + "{r.n}", r=u, kind="lesson")

# %% fails
z = step(boom, a, name="boom" + NL)
'''

# Addressing: a claim and a result of one name, a name that ends like a version, an @ inside a name, a claim citing a
# decision, a review check that passes once the decision is reviewed, and more hits than one screen holds.
NAMES = '''# %% steps
def f(n):
    return {"v": float(n)}


a = step(f, 1, name="est")
b = step(f, 2, name="est@2")
c = step(f, 3, name="a@b")
d = decide("spec", "ancova", why="fixed in advance")
e = step(f, 4, name="final")
check_reviewed("spec_reviewed", d)
claim("est", "v is {r.v}", r=b)
claim("solo", "final is {r.v}", r=e)
claim("chosen", "spec is {s} and est is {r.v}", s=d, r=a)

# %% many
for i in range(40):
    step(f, i, name="many%d" % i)
'''


def lines(out):
    return out.rstrip("\n").splitlines()


def raw_controls(text):
    """Control characters (and line or paragraph separators) other than the newlines between lines."""
    return sorted({"U+%04X" % ord(ch) for ch in text if ch != "\n" and (unicodedata.category(ch)[0] == "C" or unicodedata.category(ch) in ("Zl", "Zp"))})


class QueryScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo = build_demo()
        cls.st = state(cls.demo)
        cls.prices = tmpdir("prices")
        for fp in ("v1", "v2"):  # two runs: the data behind the ref changes in between
            with open(os.path.join(cls.prices, "analysis.py"), "w", encoding="utf-8") as f:
                f.write(PRICES.replace("FINGERPRINT", fp))
            rc, out = wf(cls.prices, "exec", "analysis.py")
            assert rc == 0, out

    def q(self, d, *args):
        rc, out = wf(d, args[0], "analysis.py", *args[1:])
        self.assertEqual(rc, 0, "%s: %s" % (" ".join(args), out))
        return out

    def test_S38_every_query_on_the_large_fixture_fits_one_screen_fast(self):
        d = tmpdir("s38")
        r = subprocess.run([sys.executable, os.path.join(HERE, "fixtures", "large", "make_large.py"), d],
                           text=True, capture_output=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])

        def timed(*args):
            t0 = time.perf_counter()
            rc, out = wf(d, *args)
            return time.perf_counter() - t0, rc, out

        start = statistics.median(timed("--version")[0] for _ in range(3))
        queries = [["lessons"], ["lessons", "--json"],
                   ["why", "final"], ["why", "held"], ["why", "c49_00"], ["why", "split_hold"], ["why", "alpha"],
                   ["why", "trials:spec"], ["why", "check:hold_used_once"],
                   ["trace", "c49_00"], ["trace", "c49_00@7"], ["trace", "a"], ["trace", "id"], ["trace", "w3"], ["trace", "alpha"],
                   ["diff", "c49_00@1", "c49_00@19"], ["diff", "c49_00@18", "c49_00@19"], ["diff", "t_00", "t_01"],
                   ["find"], ["find", "--status", "dead"], ["find", "--status", "current"], ["find", "--kind", "result"],
                   ["find", "--kind", "check"], ["find", "--status", "flag"], ["find", "--name", "c46"], ["find", "--run", "18"],
                   ["find", "--text", "K49"], ["find", "--col", "a"], ["find", "--up", "score"], ["find", "--down", "make_base"],
                   ["find", "--group", "spec"], ["find", "--tag", "exploratory"],
                   ["show", "c49_00"], ["show", "make_base"], ["show", "alpha"], ["show", "split_hold"], ["show", "final"],
                   ["graph"]]
        rows = []
        for q in queries:
            t, rc, out = timed(q[0], "analysis.py", *q[1:])
            self.assertEqual(rc, 0, "%s: %s" % (" ".join(q), out[-1000:]))
            n = len(lines(out))
            rows.append((" ".join(q), n, t))
            self.assertLessEqual(n, SCREEN, "%s printed %d lines:\n%s" % (" ".join(q), n, out))
            self.assertLess(t - start, 1.0, "%s took %.2fs beyond a %.2fs startup" % (" ".join(q), t - start, start))
        g = json.loads(timed("graph", "analysis.py")[2])
        self.assertGreaterEqual(len(g["nodes"]), 1000)
        print("\nS38: startup %.2fs; query, lines, seconds:\n%s" % (start, "\n".join("  %-34s %3d  %.2f" % r for r in rows)))

    def test_S39_why_names_every_decision_and_failing_check_of_each_live_claim(self):
        nodes = self.st["nodes"]
        failing = {}  # subject key -> live checks failing on it
        for c in self.st["checks"]:
            if c.get("live") and not c["ok"]:
                failing.setdefault(c["on"][0], []).append(c["name"])
        claims = [c for c in self.st["claims"] if c.get("live")]
        self.assertGreaterEqual(len(claims), 5)
        for c in claims:
            lin = set()
            for k in c["evidence"]:
                lin |= {k} | set(nodes[k]["anc"])
            decs = {nodes[k]["name"] for k in lin if nodes[k]["kind"] == "decision"}
            fails = {f for k in lin for f in failing.get(k, [])}
            out = self.q(self.demo, "why", c["name"])
            self.assertLessEqual(len(lines(out)), SCREEN, out)
            self.assertIn("[%s" % c["tag"], lines(out)[0])
            for dname in decs:
                self.assertIn("  %s = " % dname, out, "%s: decision %s not named\n%s" % (c["name"], dname, out))
            for f in fails:
                self.assertRegex(out, r"\n  (FAIL|flag) %s " % f, "%s: failing check %s not named\n%s" % (c["name"], f, out))
        out = self.q(self.demo, "why", "naive_gap")  # a check on a cited result that is not the primary one counts too
        self.assertIn("flag groups_comparable (balance)", out)

    def test_S40_diff_names_the_cause_of_each_kind_of_edit(self):
        cases = [  # (what, edit, result to diff, the cause it must name)
            ("code", lambda s: s.replace('out["max_smd"] = max(abs(out["smd_log_hc"]), abs(out["smd_pre"]))',
                                         'out["max_smd"] = max(abs(out["smd_log_hc"]), abs(out["smd_pre"])) + 0.0'),
             "balance", "code of balance changed"),
            ("helper", lambda s: s.replace("beta = np.linalg.solve(XtX, X.T @ y)", "beta = np.linalg.solve(XtX, X.T @ y) * 1.0"),
             "confirm", "helper ols changed"),
            ("constant", lambda s: s.replace('BUS = ["Engineering", "Operations", "Risk", "Finance"]', 'BUS = ["Engineering", "Operations", "Finance", "Risk"]'),
             "confirm", "constant BUS changed, upstream in load_teams"),
            ("literal", lambda s: s.replace('step(split, panel, part="explore", name="explore")', 'step(split, panel, part="rest", name="explore")'),
             "est_ancova", 'parameter part of explore changed "explore" -> "rest"'),
            ("rewired", lambda s: s.replace("bal = step(balance, explore)", "bal = step(balance, panel)"),
             "balance", "input panel of balance rewired explore -> build_panel"),
        ]
        for what, fn, name, cause in cases:
            with self.subTest(edit=what):
                d = copy_demo()
                old = by_name(state(d), name)[0]["key"]
                edit(d, fn)
                rc, out = wf(d, "exec", "analysis.py")
                self.assertEqual(rc, 0, out)
                new = by_name(state(d), name)[0]["key"]
                self.assertNotEqual(old, new)
                out = self.q(d, "diff", old[:12], new[:12])
                cl = [l for l in lines(out) if l.startswith("cause: ")]
                self.assertEqual(len(cl), 1, out)
                self.assertIn(cause, cl[0], out)
                self.assertEqual(cl[0], "cause: " + cause, out)  # one edit, one root cause

    def test_S41_lessons_json_have_type_title_and_ids_that_resolve_and_export_once(self):
        ls = [json.loads(l) for l in lines(self.q(self.demo, "lessons", "--json"))]
        self.assertTrue({"lesson", "fix", "revision", "selection", "replication", "open flag"} <= {x["type"] for x in ls})
        ids = set()
        for x in ls:
            self.assertTrue(x["type"] and x["title"] and isinstance(x["lines"], list), x)
            self.assertTrue(x["ids"], x)
            ids |= set(x["ids"])
        self.assertTrue(ids <= set(self.st["nodes"]), ids - set(self.st["nodes"]))
        for k in ids:
            self.assertNotIn("nothing is named", self.q(self.demo, "show", k[:10]))
        # gap 22: a shared file gets each lesson once, with the script and ledger it came from
        shared = os.path.join(tmpdir("shared"), "lessons.jsonl")
        self.assertIn("%d lessons appended" % len(ls), self.q(self.demo, "lessons", "--export", shared))
        self.assertIn("0 lessons appended", self.q(self.demo, "lessons", "--export", shared))
        other = copy_demo()
        edit(other, lambda s: s.replace("bal = step(balance, explore)", "bal = step(balance, panel)"))
        self.assertEqual(wf(other, "exec", "analysis.py")[0], 0)
        self.q(other, "lessons", "--export", shared)
        with open(shared, encoding="utf-8") as f:
            got = [json.loads(l) for l in f]
        mine = [g for g in got if g["ledger"] == os.path.join(os.path.realpath(self.demo), ".wf", "ledger.jsonl")
                or g["ledger"] == os.path.join(self.demo, ".wf", "ledger.jsonl")]
        self.assertEqual(len(mine), len(ls))
        self.assertEqual(len({(g["ledger"], g["type"], g["title"], tuple(g["ids"])) for g in got}), len(got))
        self.assertTrue(all(g["script"].endswith("analysis.py") and g["ids"] for g in got))
        self.assertGreater(len(got), len(ls))

    def test_S42_a_column_is_named_only_as_a_quoted_name_or_an_attribute(self):
        out = self.q(self.prices, "trace", "price")
        self.assertTrue(lines(out)[0].startswith("column price  (matched by name"), out)
        self.assertIn("  named in the code of: load, total\n", out + "\n")
        self.assertIn("  named in cells: [0] load, [1] totals\n", out + "\n")
        self.assertFalse([l for l in lines(out) if "named in" in l and ("count_rows" in l or "unrelated" in l)], out)
        self.assertIn("  ends at count_rows (record: n)", out)  # where the table goes is not where the name is named

    def test_S43_graph_uses_ten_edge_types_and_every_endpoint_resolves(self):
        for d in (self.demo, self.prices):
            g = json.loads(self.q(d, "graph"))
            ids = {n["id"] for n in g["nodes"]}
            self.assertEqual(len(ids), len(g["nodes"]))
            types = {e["type"] for e in g["edges"]}
            self.assertTrue(types <= EDGE_TYPES, types - EDGE_TYPES)
            bad = [e for e in g["edges"] if e["from"] not in ids or e["to"] not in ids]
            self.assertEqual(bad, [])
            for kind in sorted({n["kind"] for n in g["nodes"]}):  # every kind of id is addressable by the next query
                n = next(n for n in g["nodes"] if n["kind"] == kind)
                self.assertNotIn("nothing is named", self.q(d, "show", n["id"]), kind)
        g = json.loads(self.q(self.demo, "graph"))
        self.assertEqual({e["type"] for e in g["edges"]}, EDGE_TYPES)
        self.assertIn("review", {n["kind"] for n in g["nodes"]})
        # a by-reference input takes part in every query like a result
        g = json.loads(self.q(self.prices, "graph"))
        refs = [n for n in g["nodes"] if n["kind"] == "ref"]
        self.assertEqual(len(refs), 2)
        self.assertTrue(any(e["type"] == "input" and e["from"] == refs[1]["id"] for e in g["edges"]))
        self.assertTrue(any(e["type"] == "supersedes" and e["from"] == refs[1]["id"] and e["to"] == refs[0]["id"] for e in g["edges"]))
        self.assertIn("data behind ref prices changed: fingerprint v1 -> v2", self.q(self.prices, "trace", "prices"))
        self.assertIn("cause: data behind ref prices changed: fingerprint v1 -> v2", self.q(self.prices, "diff", "load@1", "load@2"))
        self.assertIn("data path: prices > load > total", self.q(self.prices, "why", "revenue"))
        self.assertEqual(len(lines(self.q(self.prices, "find", "--kind", "ref"))), 2)
        self.assertIn("prices", self.q(self.prices, "find", "--up", "rev"))
        self.assertIn("fingerprint v2", self.q(self.prices, "show", "prices"))

    def test_hostile_names_fit_one_screen_on_every_query(self):
        d = tmpdir("hostile")

        def write(k):
            with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
                f.write(HOSTILE.replace("KVALUE", k).replace("RAWCTL", "\x1b[2J\x07"))

        write("0")
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 1)  # the last cell fails on purpose
        rc, out = wf(d, "review", "analysis.py", ESC + "plan", "--ok", "--by", "a\nb" + ESC, "--note", "n\n" * 30)
        self.assertEqual(rc, 0, out)
        write("1")
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 1)
        g = json.loads(self.q(d, "graph"))  # JSON keeps the text exact
        self.assertTrue({NL, ESC, LONG, NL + "dec"} <= {n["name"] for n in g["nodes"]})
        ls = [json.loads(l) for l in lines(self.q(d, "lessons", "--json"))]
        self.assertTrue(any(NL in x["title"] for x in ls) and any("D" * 20000 in x["title"] for x in ls))
        qs = [["lessons"], ["diff", NL + "@1", NL + "@2"], ["trace", NL + "@1"], ["find", "--col", NL]]
        for n in sorted({n["name"] for n in g["nodes"] if n["kind"] in ("result", "decision")}):
            qs += [["why", n], ["trace", n], ["show", n], ["find", "--up", n], ["find", "--down", n]]
        qs += [[v, n["id"]] for n in g["nodes"] if n["kind"] in ("claim", "check", "review") for v in ("why", "trace")]
        qs += [["find"] + f for f in ([], ["--status", "fail"], ["--status", "flag"], ["--status", "dead"], ["--status", "error"],
                                      ["--kind", "check"], ["--kind", "claim"], ["--kind", "decision"], ["--kind", "result"],
                                      ["--text", "evil"], ["--text", "RED"])]
        answers = {}
        for q in qs:
            rc, out = wf(d, q[0], "analysis.py", *q[1:])
            answers[tuple(q)] = out
            self.assertIn(rc, (0, 1), "%r: %s" % (q, out[-500:]))
            self.assertNotIn("Traceback", out, q)
            self.assertLessEqual(len(lines(out)), SCREEN, "%r printed %d lines:\n%s" % (q, len(lines(out)), out[:3000]))
            self.assertEqual(raw_controls(out), [], "%r printed raw control characters" % (q,))
        self.assertGreater(len(qs), 60)
        self.assertEqual(len(lines(answers[("find", "--status", "fail")])), 1)
        self.assertEqual(len(lines(answers[("find", "--kind", "check")])), 4)
        lessons = answers[("lessons",)]
        self.assertIn("open flag", lessons)
        self.assertIn("... (+4920 characters)", lessons)  # a name is cut at 80 characters and says how much was cut
        self.assertRegex(lessons, r"cause: review:\d+ of \\x1b\[31mRED\\x1b\[0m\\x1b\[2Jplan: ok by a\\nb\\x1b")
        self.assertTrue(lines(answers[("why", NL)])[0].startswith(r"evil\nname\nwith\nlines is a result and a claim"))
        rc, out = wf(d, "show", "analysis.py", NL, "--code")  # the source is not cut, but it is escaped
        self.assertEqual((rc, raw_controls(out)), (0, []))
        self.assertIn(r"# a raw escape in the code: \x1b[2J\x07", out)

    def test_why_fills_a_claim_again_from_the_ledger_and_names_the_run_that_recorded_it(self):
        d = os.path.join(tmpdir("why"), "w")
        shutil.copytree(self.prices, d)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)  # run 3 changes nothing: the claim is reused from cache
        out = self.q(d, "why", "revenue")
        self.assertEqual(lines(out)[:2], ["claim revenue  [exploratory]  run 2; reused from cache in run 3", "  Revenue is 13.50."])
        self.assertRegex(out, r"\nnumbers\n  13\.50  <- total@2 [0-9a-f]{8} \(result, exploratory\)\n")
        self.assertNotIn("differs", out)
        ledger = os.path.join(d, ".wf", "ledger.jsonl")
        with open(ledger, encoding="utf-8") as f:
            events = [json.loads(l) for l in f if l.strip()]
        for forge_part in (False, True):  # a claim event whose text was edited in the ledger, then its number too
            for e in events:
                if e.get("t") == "claim" and e.get("name") == "revenue":
                    e["text"] = "Revenue is 99.00."
                    if forge_part:
                        next(p for p in e["parts"] if "ref" in p)["t"] = "99.00"
            with open(ledger, "w", encoding="utf-8") as f:
                f.write("".join(json.dumps(e) + "\n" for e in events))
            L = lines(self.q(d, "why", "revenue"))
            self.assertEqual(L[1], "  Revenue is 99.00.")
            self.assertEqual(L[2], "  recorded text differs from the ledger's results: " +
                             ("{r.revenue} reads 99.00, the ledger gives 13.50" if forge_part else "they give: Revenue is 13.50."))

    def test_names_that_collide_or_hold_an_at_and_find_limits(self):
        d = tmpdir("names")
        with open(os.path.join(d, "analysis.py"), "w", encoding="utf-8") as f:
            f.write(NAMES)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        self.assertEqual(wf(d, "review", "analysis.py", "spec", "--ok", "--by", "lead", "--note", "checked")[0], 0)
        self.assertEqual(wf(d, "exec", "analysis.py")[0], 0)
        # a bare name that is a result and a claim answers for the result and says so; claim:NAME asks for the claim
        for cmd in ("why", "trace", "show"):
            L = lines(self.q(d, cmd, "est"))
            self.assertEqual(L[0], "est is a result and a claim: this answers for the result; for the claim, ask for claim:est")
            self.assertNotIn("claim est", L[1])
        self.assertTrue(lines(self.q(d, "why", "claim:est"))[0].startswith("claim est  [exploratory]  run 1; reused from cache in run 2"))
        # only a trailing @<digits> of a name with versions is a version; any other @ is part of the name
        self.assertTrue(self.q(d, "why", "est@2").startswith("est@2 = f(n=2)"))
        self.assertTrue(self.q(d, "why", "a@b").startswith("a@b = f(n=3)"))
        self.assertTrue(self.q(d, "why", "est@1").startswith("est = f(n=1)"))  # a version is not ambiguous
        # each number names its source kind and order tag; a decision has no order tag: its number is chosen (Y3)
        out = self.q(d, "why", "chosen")
        self.assertRegex(out, r"\n  ancova  <- decision spec \(chosen, run 1\)\n  1\.0  <- est [0-9a-f]{8} \(result, exploratory\)\n")
        # find --up follows a claim's cited results; nothing is downstream of a claim
        self.assertEqual([l.split()[1] for l in lines(self.q(d, "find", "--up", "claim:chosen"))], ["est", "spec"])
        rc, out = wf(d, "find", "analysis.py", "--down", "claim:chosen")
        self.assertEqual(rc, 1, out)
        self.assertIn("nothing is downstream of claim:chosen", out)
        self.assertIn(" exploratory  v is 2.0", self.q(d, "find", "--kind", "claim"))  # the whole order tag
        # a fix lesson for a review check names the review
        rv = [e for e in json.loads(self.q(d, "graph"))["nodes"] if e["kind"] == "review"]
        self.assertEqual(len(rv), 1)
        self.assertIn("cause: %s of spec: ok by lead: checked" % rv[0]["id"], self.q(d, "lessons"))
        self.assertNotIn("the check itself changed", self.q(d, "lessons"))
        # find: one screen by default, --limit N for fewer, --all for more; the help says so
        for args, n, last in ((["--name", "many"], 30, "or add --all to list every one"),
                              (["--name", "many", "--limit", "35"], 30, "or add --all to list the first 35"),
                              (["--name", "many", "--limit", "5"], 6, "or raise --limit (one screen holds 29; more with --all)"),
                              (["--name", "many", "--limit", "35", "--all"], 36, "or raise --limit"),
                              (["--name", "many", "--all"], 40, None)):
            L = lines(self.q(d, "find", *args))
            self.assertEqual(len(L), n, args)
            if last:
                self.assertTrue(L[-1].startswith("... ") and L[-1].endswith(last), L[-1])
        rc, out = wf(d, "find", "--help")
        self.assertIn("Without --all an answer stays one screen of 30 lines: when more hits match than fit, it lists 29 and a last line",
                      re.sub(r"\s+", " ", out))


# Work package Y: the shape of a real scoring analysis redone through wf. Four methods scored over one scope; the
# segment checks are renamed between the two runs (the first one failing and blocking, the second passing); a claim
# cites four results, one cites two decisions, one types a number by hand, and one cites eleven results.
TRIAL = '''# %% defs
def panel_rows(n_seg):
    return {"rows": 53 * 13 * n_seg, "segments": n_seg}


def scope_panel(panel, lo, hi):
    return {"rows": panel["rows"], "origins": hi - lo + 1, "segments": panel["segments"]}


def forecast(method, bias):
    return {"method": method, "bias": bias}


def complete(scope, fc):
    return {"rows": scope["rows"], "bias": fc["bias"]}


def score(comp, h_hi):
    return {"rows": comp["rows"] // 32, "ape": 0.04 + comp["bias"] / 100.0}


def metrics(scored):
    return {"mape": scored["ape"] * 100, "n_rows": scored["rows"]}


def oracle_path(lo, hi, mode):
    return {"rows": (hi - lo + 1) * 13 * 32, "bias": -2.7, "mode": mode}


def paired(a, b):
    return {"mean_diff": a["ape"] - b["ape"]}


# %% decisions
origin_lo = decide("origin_lo", 39, why="the first origin whose target weeks are all inside the data")
origin_hi = decide("origin_hi", 91, why="the last origin whose target weeks are all inside the data")
h_hi = decide("h_hi", 13, why="the forecast window of the question")
oracle_mode = decide("oracle_mode", "known", why="the oracle knows the plan")

# %% load and score
panel = step(panel_rows, 32, name="panel")
scope = step(scope_panel, panel, origin_lo, origin_hi, name="scope")
check("SCOPE_CHECK", scope, lambda d: (d["rows"] > 0, "%d rows" % d["rows"]))
check("SEG_CHECK", panel, lambda d: (d["segments"] == SEGS, "%d segments" % d["segments"]), blocking=True)
comp, scored, fm = {}, {}, {}
for m, b in (("mboost", 0.0), ("kumo", 0.4), ("naive", 1.4)):
    fc = step(forecast, m, b, name="fc_" + m)
    comp[m] = step(complete, scope, fc, name="complete_" + m)
    scored[m] = step(score, comp[m], h_hi, name="scored_" + m)
    fm[m] = step(metrics, scored[m], name="metrics_" + m)
orc = step(oracle_path, origin_lo, origin_hi, oracle_mode, name="oracle_path")
scored["oracle"] = step(score, orc, h_hi, name="scored_oracle")
check("scored_oracle_rows", scored["oracle"], lambda d: d["rows"] == 53 * 13)
fm["oracle"] = step(metrics, scored["oracle"], name="metrics_oracle")
pair = step(paired, scored["mboost"], scored["kumo"], name="paired")
check("interval_present", pair, lambda d: d["mean_diff"] < 1)

# %% claims
claim("firm_mape", "Firm MAPE: mboost {a.mape:.2f}%, Kumo {b.mape:.2f}%, naive {c.mape:.2f}%, oracle {d.mape:.2f}%",
      a=fm["mboost"], b=fm["kumo"], c=fm["naive"], d=fm["oracle"])
claim("window", "Origins {lo} to {hi}", lo=origin_lo, hi=origin_hi)
claim("typed", "mboost {a.mape:.2f}% over 13 weeks", a=fm["mboost"])
claim("everything", "All: {a.mape:.2f} {b.mape:.2f} {c.mape:.2f} {d.mape:.2f} {e.ape:.3f} {f.ape:.3f} {g.ape:.3f} {h.ape:.3f} {i.rows} {j.rows} {k.rows}",
      a=fm["mboost"], b=fm["kumo"], c=fm["naive"], d=fm["oracle"], e=scored["mboost"], f=scored["kumo"], g=scored["naive"],
      h=scored["oracle"], i=comp["mboost"], j=comp["kumo"], k=comp["naive"])
'''
TRIAL_RUNS = ({"SCOPE_CHECK": "scope_is_53_origins_x_34_segments", "SEG_CHECK": "segments_are_34", "SEGS": "34"},
              {"SCOPE_CHECK": "scope_rows_are_53_origins_x_32_segments", "SEG_CHECK": "segments_are_32", "SEGS": "32"})


class RealTrial(unittest.TestCase):
    """Y: what a real analysis redone through wf tripped on, end to end (one test per item Y1 to Y5)."""

    @classmethod
    def setUpClass(cls):
        cls.d, cls.exec_out, cls.status_out = tmpdir("trial"), [], []
        for subs in TRIAL_RUNS:
            text = TRIAL
            for k, v in subs.items():
                text = text.replace(k, v)
            with open(os.path.join(cls.d, "analysis.py"), "w", encoding="utf-8") as f:
                f.write(text)
            rc, out = wf(cls.d, "exec", "analysis.py")
            assert rc == 0, out
            cls.exec_out.append(out)
            cls.status_out.append(wf(cls.d, "status", "analysis.py")[1])

    def q(self, *args):
        rc, out = wf(self.d, args[0], "analysis.py", *args[1:])
        self.assertEqual(rc, 0, "%s: %s" % (" ".join(args), out))
        self.assertLessEqual(len(lines(out)), SCREEN, out)
        return out

    def test_y1_queries_list_only_checks_still_in_the_script(self):
        gone, live = ("scope_is_53_origins_x_34_segments", "segments_are_34"), ("scope_rows_are_53_origins_x_32_segments", "segments_are_32")
        for args in (("why", "firm_mape"), ("why", "scope"), ("why", "metrics_mboost"), ("show", "panel"), ("show", "scope"),
                     ("trace", "panel"), ("trace", "scope")):
            out = self.q(*args)
            for g in gone:
                self.assertNotIn(g, out, "%s lists the check %s, which is no longer in the script:\n%s" % (" ".join(args), g, out))
        out = self.q("why", "firm_mape")
        for c in live:
            self.assertIn(c, out)
        self.assertIn("no longer in the script", self.q("why", "check:segments_are_34"))  # asked by name, it still answers

    def test_y2_why_a_claim_covers_every_cited_result(self):
        L = lines(self.q("why", "firm_mape"))
        out = "\n".join(L)
        for m in ("mboost", "kumo", "naive", "oracle"):
            self.assertIn("\nmetrics_%s = metrics(scored=scored_%s)  [current]  run 1\n" % (m, m), out + "\n")
        paths = [l for l in L if l.startswith("  data path: ")]
        self.assertEqual(paths, ["  data path: panel > scope > complete_mboost > scored_mboost > metrics_mboost",
                                 "  data path: ... > scope > complete_kumo > scored_kumo > metrics_kumo",
                                 "  data path: ... > scope > complete_naive > scored_naive > metrics_naive",
                                 "  data path: oracle_path > scored_oracle > metrics_oracle"], out)
        for dname in ("origin_lo", "origin_hi", "h_hi", "oracle_mode"):  # the union of every cited result's decisions
            self.assertIn("\n  %s = " % dname, out)
        self.assertIn("scored_oracle_rows", out)  # a check on the path of one cited result only
        self.assertNotIn("interval_present", out)  # a check on a result that is not upstream of any cited result
        self.assertEqual(L[-1], "order: exploratory, because no protected data in its lineage, so it was found by looking")
        # eleven cited results do not fit as blocks: one line each, then the line that says what to ask next
        L = lines(self.q("why", "everything"))
        out = "\n".join(L)
        self.assertNotIn("data path: ", out)
        for n in ("metrics_mboost", "metrics_oracle", "scored_naive", "complete_mboost", "complete_naive"):
            self.assertIn("\n%s = " % n, out)
        for dname in ("origin_lo", "origin_hi", "h_hi", "oracle_mode"):
            self.assertIn("\n  %s = " % dname, out)
        self.assertEqual(L[-1], "the call, data path, decisions and checks of one cited result: wf why analysis.py metrics_mboost")

    def test_y3_a_claim_may_cite_a_decision_to_state_a_choice(self):
        run1 = self.exec_out[0]
        i = run1.index('claim window: Origins 39 to 91')
        self.assertFalse(run1[i:].split("\n")[1].strip().startswith("warning"), run1[i:])
        self.assertNotIn("someone chose", run1)
        ev = [e for e in ledger_events(self.d) if e["t"] == "claim" and e["name"] == "window"]
        self.assertTrue(ev and not ev[0].get("warnings"), ev)
        out = self.q("why", "window")
        self.assertIn("\nnumbers\n  39  <- decision origin_lo (chosen, run 1)\n  91  <- decision origin_hi (chosen, run 1)\n", out)
        # a typed number that repeats no cited value is a label: no warning, and `why` shows it as typed (S73)
        self.assertNotIn("warning: the template", run1)
        self.assertIn("\n  13  <- typed in the template, not filled from a result\n", self.q("why", "claim:typed"))

    def test_y4_lessons_name_a_failing_check_that_left_the_script(self):
        line = "dropped     segments_are_34 failed in run 1 (32 segments) and is no longer in the script"
        self.assertIn(line, lines(self.q("lessons")))
        self.assertEqual(lines(self.q("lessons", "--type", "dropped")), ["lessons from analysis.py (2 runs), type dropped", line])
        js = [json.loads(l) for l in lines(self.q("lessons", "--json"))]
        drop = [x for x in js if x["type"] == "dropped"]
        self.assertEqual([x["title"] for x in drop], [line[12:]])
        self.assertTrue(drop[0]["ids"])
        self.assertNotIn("scope_is_53_origins_x_34_segments", self.q("lessons"))  # it passed when it left: nothing to learn
        self.assertIn("| checks 4 pass, 0 ", self.status_out[1])  # status does not count it

    def test_y5_status_counts_failing_blocking_checks(self):
        self.assertIn("| checks 3 pass, 1 failing, 0 flagged |", self.status_out[0])
        self.assertIn("| checks 4 pass, 0 failing, 0 flagged |", self.status_out[1])
        self.assertNotIn("blocking", self.status_out[0] + self.status_out[1])


if __name__ == "__main__":
    unittest.main()

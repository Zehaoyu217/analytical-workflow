"""Phase 0 contracts: the schemas accept the fixtures and what the wf under test writes, and derived
membership agrees with itself at every position (the replay rule in contracts/README.md).

Run: python -m unittest tests.test_contracts
"""
import gzip, json, os, unittest

from tests.helpers import FIXTURES, ROOT, build_demo, ledger_events, needs, state
from tests.schemacheck import errors

LEDGER = json.load(open(os.path.join(ROOT, "contracts", "ledger.schema.json")))
ISLAND = json.load(open(os.path.join(ROOT, "contracts", "island.schema.json")))


def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def inside(intervals, k):
    return any(a <= k and (b is None or k <= b) for a, b in intervals)


class Schemas(unittest.TestCase):
    def assertValid(self, v, schema, label):
        e = errors(v, schema)
        self.assertEqual(e, [], "%s: %s" % (label, e[:5]))

    @needs("tests/fixtures/poc/ledger.jsonl")
    def test_fixture_poc_ledger(self):
        ev = read_jsonl(os.path.join(FIXTURES, "poc", "ledger.jsonl"))
        for e in ev:
            self.assertValid(e, LEDGER, "poc ledger seq %d" % e["seq"])
        self.assertEqual([e["seq"] for e in ev], sorted({e["seq"] for e in ev}))

    @needs("tests/fixtures/poc/island.json")
    def test_fixture_poc_island(self):
        with open(os.path.join(FIXTURES, "poc", "island.json"), encoding="utf-8") as f:
            self.assertValid(json.load(f), ISLAND, "poc island")

    @needs("tests/fixtures/large/island.json.gz")
    def test_fixture_large_island(self):
        with gzip.open(os.path.join(FIXTURES, "large", "island.json.gz"), "rt", encoding="utf-8") as f:
            st = json.load(f)
        self.assertValid(st, ISLAND, "large island")
        self.assertGreaterEqual(len(st["events"]), 20000)
        self.assertGreaterEqual(len(st["nodes"]), 1000)

    @needs("tests/fixtures/poc/notebooks")
    def test_fixture_notebooks_are_nbformat4(self):
        d = os.path.join(FIXTURES, "poc", "notebooks")
        for f in sorted(os.listdir(d)):
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                nb = json.load(fh)
            self.assertEqual(nb["nbformat"], 4, f)
            self.assertEqual(nb["cells"][-1]["source"], ["wf_report()"], f)

    def test_demo_written_by_wf_under_test(self):
        work = build_demo()
        for e in ledger_events(work):
            self.assertValid(e, LEDGER, "demo ledger seq %d" % e["seq"])
        self.assertValid(state(work), ISLAND, "demo island")

    def test_jsonschema_agrees_when_installed(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed; the stdlib checker is the reference")
        jsonschema.Draft202012Validator.check_schema(LEDGER)
        jsonschema.Draft202012Validator.check_schema(ISLAND)
        work = build_demo()
        for e in ledger_events(work):
            jsonschema.validate(e, LEDGER)
        jsonschema.validate(state(work), ISLAND)


class Membership(unittest.TestCase):
    """alive intervals of the full ledger == current in derive() of every prefix (the replay rule)."""

    def check_ledger(self, ev, step=1):
        try:
            from wf.derive import derive
        except ImportError:
            self.skipTest("needs the wf package importable (WF_CMD=pkg)")
        full = derive(ev)
        for i in range(1, len(ev) + 1, step):
            k = ev[i - 1]["seq"]
            pre = derive(ev[:i])
            for key, n in pre["nodes"].items():
                self.assertEqual(n["current"], inside(full["nodes"][key]["alive"], k), "node %s at seq %d" % (n["name"], k))
            for c in pre["claims"]:
                fc = next(x for x in full["claims"] if x["name"] == c["name"])
                self.assertEqual(c["live"], inside(fc["alive"], k), "claim %s at seq %d" % (c["name"], k))
        for n in full["nodes"].values():
            if n["superseded_by"]:
                self.assertFalse(n["current"])
                self.assertEqual(full["nodes"][n["superseded_by"]]["name"], n["name"])

    @needs("tests/fixtures/poc/ledger.jsonl")
    def test_poc_ledger_every_position(self):
        self.check_ledger(read_jsonl(os.path.join(FIXTURES, "poc", "ledger.jsonl")))

    def test_demo_ledger_sampled(self):
        self.check_ledger(ledger_events(build_demo()), step=7)


if __name__ == "__main__":
    unittest.main()

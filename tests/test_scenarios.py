"""S1 to S17 and Q1 to Q4: the proof of concept's acceptance scenarios (plan section 7), ported to unittest.

They are the floor (plan section 0, rule 2): whatever is built must keep them passing.
Run: python -m unittest tests.test_scenarios        (WF_CMD=poc|pkg|dist chooses the wf under test)
"""
import json, os, re, subprocess, sys, time, unittest

from tests.helpers import (build_demo, by_name, copy_demo, edit, fresh, run_notebook, state, tmpdir, wf, wf_command,
                           wf_env)


def _load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class POCScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = build_demo()
        cls.st = state(cls.work)

    def test_S01_unchanged_rerun_computes_nothing(self):
        d = copy_demo()
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 0, out)
        self.assertIn("0 computed", out.splitlines()[0])
        self.assertIn("nothing new", out)
        self.assertLessEqual(len(out.strip().splitlines()), 4, out)
        self.assertEqual(out.strip().splitlines()[-1], "submittable: last run ok, no blocking check failing")  # the line `wf submit` prints (S72)

    def test_S02_blocking_check_stops_strict_and_submit(self):
        d = fresh(2)
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        rc2, out2 = wf(d, "submit", "analysis.py")
        self.assertEqual((rc, rc2), (2, 2), out + out2)
        self.assertIn("join_keeps_rows", out2)

    def test_S03_fix_passes_dead_end_kept(self):
        chk = [c for c in self.st["checks"] if c["name"] == "join_keeps_rows"][0]
        self.assertTrue(chk["ok"])
        self.assertEqual([h["ok"] for h in chk["history"]], [False, True])
        self.assertEqual(len(by_name(self.st, "join_vendor", False)), 1)

    def test_S04_revision_flagged_and_k_counts_dead_ends(self):
        dec = [x for x in self.st["decisions"] if x["name"] == "outliers"][0]
        grp = [g for g in self.st["counts"]["groups"] if g["group"] == "spec"][0]
        self.assertEqual(len(dec["history"]), 2)
        self.assertEqual(len(dec["history"][1]["after_results"]), 3)
        self.assertEqual((grp["k"], grp["current"]), (6, 3))

    def test_S05_confirmatory_vs_exploratory(self):
        self.assertEqual(by_name(self.st, "confirm")[0]["tag"], "confirmatory")
        self.assertEqual(by_name(self.st, "est_ancova")[0]["tag"], "exploratory")
        self.assertEqual({c["name"]: c["tag"] for c in self.st["claims"]}["effect"], "confirmatory")

    def _export_and_run(self, target):
        nb = os.path.join(tmpdir("nb"), "rerun.ipynb")
        rc, out = wf(self.work, "export", "analysis.py", "--target", target, "-o", nb)
        self.assertEqual(rc, 0, out)
        rc, out = run_notebook(nb)
        self.assertEqual(rc, 0, out[-2000:])
        return nb, out

    def test_S06_cli_notebook_reproduces(self):
        _, out = self._export_and_run("effect")
        self.assertIn("15 of 15 results match", out)

    def test_S07_lineage_slice_is_smaller_and_runs(self):
        nb, _ = self._export_and_run("effect")
        nb2, out = self._export_and_run("est_naive")
        n_all, n_sl = (len(_load_json(x)["cells"]) for x in (nb, nb2))
        self.assertLess(n_sl, n_all)
        self.assertIn("13 of 13 results match", out)

    def test_S08_override_reruns_downstream_and_budget_gate_fires(self):
        d = copy_demo()
        rc, out = wf(d, "exec", "analysis.py", "--set", 'spec="adj_headcount"', "--strict")
        st = state(d)
        ck = {c["name"]: c for c in st["checks"]}
        self.assertEqual(rc, 2, out)
        self.assertIn("2 computed", out.splitlines()[0])
        self.assertFalse(ck["holdout_used_once"]["ok"])
        self.assertFalse(ck["effect_is_confirmatory"]["ok"])
        self.assertEqual(by_name(st, "confirm")[0]["tag"], "exploratory")

    def test_S09_peek_counts_against_budget(self):
        d = copy_demo()
        edit(d, lambda s: s.replace("# %% choices made before estimating",
                                    "# %% peek\nholdout.value.describe()\n\n# %% choices made before estimating"))
        rc, out = wf(d, "exec", "analysis.py")
        st = state(d)
        ck = {c["name"]: c for c in st["checks"]}
        self.assertFalse(ck["holdout_used_once"]["ok"])
        self.assertIn("peek", ck["holdout_used_once"]["detail"])
        self.assertEqual(by_name(st, "confirm")[0]["tag"], "exploratory")

    def test_S10_helper_edit_invalidates_dependents_only(self):
        d = copy_demo()
        edit(d, lambda s: s.replace("    XtX = X.T @ X\n", "    XtX = X.T @ X  # normal equations\n"))
        rc, out = wf(d, "exec", "analysis.py")
        self.assertIn("5 computed, 10 reused", out.splitlines()[0])

    def test_S11_cold_run_flags_nondeterminism(self):
        d = fresh(1)
        edit(d, lambda s: s + "\n# %% noise\ndef noisy(teams):\n    return {\"x\": float(np.random.default_rng().normal())}\n\nz = step(noisy, teams)\n")
        wf(d, "exec", "analysis.py")
        rc, out = wf(d, "exec", "analysis.py", "--cold")
        self.assertEqual(rc, 2, out)
        self.assertIn("DIFFERS", out)
        self.assertIn("4 of 5", out.splitlines()[0])

    def test_S12_failing_step_recorded_then_recovered(self):
        d = fresh(1)
        edit(d, lambda s: s + "\n# %% broken\ndef broken(teams):\n    return teams[\"no_such_column\"]\n\nb = step(broken, teams)\n")
        rc, out = wf(d, "exec", "analysis.py")
        st = state(d)
        edit(d, lambda s: s.replace('teams["no_such_column"]', 'teams[["team_id"]]'))
        rc2, out2 = wf(d, "exec", "analysis.py")
        self.assertEqual((rc, rc2), (1, 0), out + out2)
        self.assertEqual(st["meta"]["status"], "error")
        self.assertEqual(by_name(st, "broken")[0]["status"], "error")
        self.assertIn("1 computed", out2.splitlines()[0])

    def test_S13_scratch_values_cannot_be_cited(self):
        d = fresh(1)
        edit(d, lambda s: s + '\n# %% bad claim\nn = len(teams.value)\nclaim("size", "There are {n} teams.", n=n)\n')
        rc, out = wf(d, "exec", "analysis.py")
        self.assertEqual(rc, 1, out)
        self.assertIn("scratch values cannot be cited", out)

    def test_S14_static_plan_before_any_run(self):
        d = fresh(10)
        rc, out = wf(d, "plan", "analysis.py")
        st = state(d)
        self.assertEqual(rc, 0, out)
        self.assertFalse(st["runs"])
        self.assertEqual(len(st["plan"]["nodes"]), 17)
        self.assertEqual(len(st["plan"]["checks"]), 10)
        self.assertIn("exit: join_keeps_rows [blocking]", out)

    def test_S15_live_mode_page_follows_open_run(self):
        d = fresh(1)
        edit(d, lambda s: s + "\n# %% slow\nimport time\ndef slow(teams):\n    time.sleep(2.5)\n    return {\"n\": len(teams)}\n\ns = step(slow, teams)\n")
        pr = subprocess.Popen(wf_command() + ["exec", "analysis.py", "--live"], cwd=d, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, env=wf_env())
        mid = None
        for _ in range(80):
            time.sleep(0.1)
            if os.path.exists(os.path.join(d, "monitor.html")):
                try:
                    mid = state(d)["meta"]
                except Exception:
                    mid = None
                if mid and mid["live"]:
                    break
        pr.communicate(timeout=120)
        end = state(d)["meta"]
        self.assertTrue(mid and mid["live"] and mid["status"] == "running", mid)
        self.assertEqual((end["live"], end["status"]), (False, "ok"))

    def test_S16_review_void_once_reviewed_thing_changes(self):
        d = copy_demo()
        wf(d, "exec", "analysis.py", "--set", 'spec="adj_headcount"')
        ck = {c["name"]: c for c in state(d)["checks"]}
        self.assertFalse(ck["spec_was_reviewed"]["ok"])
        self.assertIn("no review", ck["spec_was_reviewed"]["detail"])

    def test_S17_required_function_bypassed_receipt_fails(self):
        d = copy_demo()
        edit(d, lambda s: s.replace("joined = step(join_vendor, spend, vmap)", "joined = step(join_vendor, spend, vendor_map)"))
        rc, out = wf(d, "exec", "analysis.py", "--strict")
        ck = {c["name"]: c for c in state(d)["checks"]}
        self.assertEqual(rc, 2, out)
        self.assertFalse(ck["dedupe_ran_upstream"]["ok"])
        self.assertIn("dedupe_vendor_map", ck["dedupe_ran_upstream"]["detail"])
        self.assertFalse(ck["join_keeps_rows"]["ok"])

    def test_Q1_why_a_claim_says_what_it_says(self):
        rc, out = wf(self.work, "why", "analysis.py", "effect")
        for x in ["<- confirm", "data path: load_teams", "outliers =", "REVISED after results existed", "reviewed ok by owner",
                  "flag significant_at_alpha", "order: confirmatory"]:
            self.assertIn(x, out)
        self.assertLessEqual(len(out.strip().splitlines()), 25)

    def test_Q2_trace_result_and_column(self):
        rc, out = wf(self.work, "trace", "analysis.py", "join_vendor")
        rc2, out2 = wf(self.work, "trace", "analysis.py", "spend")
        for x in ["2 versions", "failed join_keeps_rows", "rewired load_vendor_map -> dedupe_vendor_map"]:
            self.assertIn(x, out)
        for x in ["born    load_spend", "new columns: pre, post", "claims downstream"]:
            self.assertIn(x, out2)

    def test_Q3_lessons_derived_with_cause_and_effect(self):
        rc, out = wf(self.work, "lessons", "analysis.py")
        kinds = {l.split()[0] for l in out.splitlines()[1:] if l and not l.startswith(" ")}
        self.assertTrue({"lesson", "fix", "revision", "selection", "replication", "open"} <= kinds, kinds)
        self.assertIn("cause: input vendor_map", out)
        self.assertIn("p 8.825e-06 -> 0.05626", out)
        self.assertLessEqual(len(out.strip().splitlines()), 30)

    def test_Q4_find_on_any_dimension_and_typed_graph(self):
        f = lambda *a: wf(self.work, "find", "analysis.py", *a)[1].strip().splitlines()
        g = json.loads(wf(self.work, "graph", "analysis.py")[1])
        self.assertEqual(len(f("--status", "dead")), 5)
        self.assertEqual(len(f("--down", "holdout")), 1)
        self.assertEqual(len(f("--col", "soft_share")), 3)
        self.assertEqual(len(f("--tag", "confirmatory")), 1)
        self.assertEqual(len(f("--kind", "result", "--group", "spec", "--status", "current")), 3)
        self.assertEqual({e["type"] for e in g["edges"]},
                         {"input", "decides", "evidence", "cites", "checks", "revises", "supersedes", "reviews", "counts", "replicates"})


if __name__ == "__main__":
    unittest.main()

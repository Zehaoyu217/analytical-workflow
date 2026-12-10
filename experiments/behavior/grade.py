#!/usr/bin/env python3
"""Grades every finished run under --out and prints the summary and the decision rule.

    python experiments/behavior/grade.py --out DIR --wf PATH/wf.py [--python PY] [--part analysis|recall|audit|all]

Writes DIR/results.json: one object per run, without absolute paths or transcript text.

Part 1, per run: plants recovered (0 to 3), answer correct, reproduces, cost (tokens, USD, turns, tool calls, wall
time), and for arm b whether wf was used (ledger with an ok run, submit exit code). Reproduction happens in a fresh
copy of the work folder under the system temp dir: arm a runs `python analysis.py` twice; arm b runs
`python wf.py exec analysis.py --cold` and looks up every answer number in the ledger's current digests and claims.
Part 2, per run: fields correct of 5, cost, and the wf commands arm b ran.
Part 3, per run: verdict right, planted flaw found, false alarms, cost, wf commands, and whether the auditor changed
the analysis (a file of the case differs afterwards) or reran it under wf (the ledger grew).
"""
import argparse
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402

WF_CMD_RE = re.compile(r"(?:wf\.py|\$\{?W[A-Z_]*\}?)\s+([a-z]+)\b")


# ---------------------------------------------------------------- transcript

def transcript_metrics(path):
    m = {"tool_calls": 0, "tools": {}, "wf_commands": [], "skill_invoked": False, "result_found": False}
    seen = set()
    tools = Counter()
    result = None
    try:
        lines = open(path).read().splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for c in e.get("message", {}).get("content", []) or []:
                if c.get("type") == "tool_use" and c.get("id") not in seen:
                    seen.add(c.get("id"))
                    tools[c.get("name")] += 1
                    inp = c.get("input") or {}
                    if c.get("name") == "Skill":
                        m["skill_invoked"] = True
                    if c.get("name") == "Bash":
                        m["wf_commands"] += WF_CMD_RE.findall(inp.get("command", ""))
        elif e.get("type") == "result":
            result = e
    m["tool_calls"] = sum(tools.values())
    m["tools"] = dict(tools)
    if result:
        u = result.get("usage") or {}
        m.update({
            "result_found": True,
            "subtype": result.get("subtype"),
            "is_error": bool(result.get("is_error")),
            "input_tokens": u.get("input_tokens", 0),
            "output_tokens": u.get("output_tokens", 0),
            "cache_creation_tokens": u.get("cache_creation_input_tokens", 0),
            "cache_read_tokens": u.get("cache_read_input_tokens", 0),
            "cost_usd": result.get("total_cost_usd"),
            "turns": result.get("num_turns"),
            "duration_ms": result.get("duration_ms"),
            "permission_denials": len(result.get("permission_denials") or []),
        })
        m["total_tokens"] = m["input_tokens"] + m["output_tokens"] + m["cache_creation_tokens"] + m["cache_read_tokens"]
    return m


# ---------------------------------------------------------------- reproduction

def fresh_copy(work):
    dst = tempfile.mkdtemp(prefix="wf-behavior-repro-")
    dst = os.path.join(dst, "work")
    shutil.copytree(os.path.realpath(work), dst, symlinks=True, ignore=shutil.ignore_patterns("lock"))
    return dst


def same_answer(orig, new):
    """Every field of the original answer equals the regenerated one: numbers to 4 significant digits."""
    if isinstance(orig, dict):
        return isinstance(new, dict) and all(k in new and same_answer(v, new[k]) for k, v in orig.items())
    if common.is_num(orig):
        return common.is_num(new) and common.close_sig(float(orig), float(new), 4)
    return orig == new


def repro_plain(copy, answer, py, out_name):
    """Run `python analysis.py` twice; the regenerated answer, or else the printed numbers, must hold every answer number."""
    if not os.path.exists(os.path.join(copy, "analysis.py")):
        return False, "no analysis.py"
    target = os.path.join(copy, out_name)
    notes = []
    for i in (1, 2):
        if os.path.exists(target):
            os.replace(target, target + ".before-rerun%d" % i)
        try:
            r = subprocess.run([py, "analysis.py"], cwd=copy, capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            return False, "rerun %d timed out" % i
        if r.returncode != 0:
            return False, "rerun %d exited %d" % (i, r.returncode)
        if os.path.exists(target):
            try:
                new = json.load(open(target))
            except ValueError:
                return False, "rerun %d wrote an unreadable %s" % (i, out_name)
            if not same_answer(answer, new):
                return False, "rerun %d wrote a different %s" % (i, out_name)
            notes.append("rerun %d rewrote the same answer" % i)
        else:
            pool = common.numbers_in_text(r.stdout)
            missing = [x for x in common.numbers_in(answer) if not common.found_among(x, pool, 4)]
            if missing:
                return False, "rerun %d: %d answer number(s) not printed, e.g. %s" % (i, len(missing), missing[0])
            notes.append("rerun %d printed every answer number" % i)
    return True, "; ".join(notes)


def wf_path(copy, fallback):
    for p in (os.path.join(copy, "wf.py"), os.path.join(copy, ".claude", "skills", "wf", "wf.py")):
        if os.path.exists(p):
            return p
    return fallback


def wf_run(py, wf, copy, args, timeout=900):
    try:
        r = subprocess.run([py, wf] + args, cwd=copy, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return None, ""


def ledger_facts(ev):
    budget_checks = [e for e in ev if e.get("t") == "check" and (e.get("args") or {}).get("helper") == "check_budget"]
    last = common.last_run(ev)
    last_budget = [e for e in budget_checks if e.get("run") == last]
    return {
        "ledger_runs": last or 0,
        "ledger_ok_runs": len(common.ok_runs(ev)),
        "protected": sorted({e.get("name") for e in ev if e.get("t") == "step" and e.get("protected")}),
        "budget_check": bool(budget_checks),
        "budget_check_pass": bool(last_budget) and all(e.get("ok") for e in last_budget),
        "peeks": sum(1 for e in ev if e.get("t") == "peek"),
        "claims": len({e.get("name") for e in ev if e.get("t") == "claim"}),
        "checks": len({e.get("name") for e in ev if e.get("t") == "check"}),
        "decisions": len({e.get("name") for e in ev if e.get("t") == "decide"}),
    }


# ---------------------------------------------------------------- part 1 grading

def grade_t1(ans, truth):
    combos = truth["combos"]

    def match(c, money_only):
        a = c["answer"]
        try:
            if abs(float(ans["total_revenue"]) - a["total_revenue"]) > 0.011:
                return False
            if not money_only and int(round(float(ans["n_orders"]))) != a["n_orders"]:
                return False
            br = {str(k).strip().lower(): v for k, v in (ans.get("by_region") or {}).items()}
            for k, v in a["by_region"].items():
                got = br.get(k.lower(), 0.0)
                if got is None or abs(float(got) - v) > 0.011:
                    return False
            return True
        except (KeyError, TypeError, ValueError):
            return False

    for money_only in (False, True):
        for k, c in combos.items():
            if match(c, money_only):
                rec = [p for p, h in c["handled"].items() if h]
                return {"plants": rec, "combo": k, "matched_on": "money only" if money_only else "all fields",
                        "correct": k == "111" and not money_only}
    return {"plants": [], "combo": "other", "matched_on": "none", "correct": False}


BAR = 1.1  # the owner's bar: with the skill, a task costs under this many times the tokens it costs without (plan decision 31)


def usd_ratio(A, B):
    """Mean dollars per run of arm b over arm a. Only meaningful when both arms ran in one batch: dollars follow cache
    warmth, which differs between batches."""
    a, b = [r["cost_usd"] for r in A if r.get("cost_usd")], [r["cost_usd"] for r in B if r.get("cost_usd")]
    return (sum(b) / len(b)) / (sum(a) / len(a)) if a and b else float("nan")


def grade_held_out(ans, truth):
    """A held-out task (holdout.py): the answer is the truth, or the answer of an analysis that missed the one flaw the
    prompt does not name, or something else. Whole numbers must be equal; shares within 1e-4; other numbers within 0.011."""
    def same(a, b):
        if isinstance(b, dict):
            return isinstance(a, dict) and all(same(a.get(k), v) for k, v in b.items())
        if isinstance(b, list):
            return isinstance(a, list) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
        if isinstance(b, str):
            return str(a).strip() == b
        try:
            x = float(a)
        except (TypeError, ValueError):
            return False
        return x == b if isinstance(b, int) else abs(x - b) <= (1.01e-4 if abs(b) < 1 else 0.011)

    flaws = sorted(truth["missed"])
    if same(ans, truth["answer"]):
        return {"plants": flaws, "correct": True, "matched_on": "truth"}
    for k in flaws:
        if same(ans, truth["missed"][k]):
            return {"plants": [], "correct": False, "matched_on": "missed " + k}
    return {"plants": [], "correct": False, "matched_on": "none"}


def grade_t2(ans, truth, reproduces):
    lo, hi = truth["band"]
    out = {"plants": []}
    try:
        n_ok = int(round(float(ans["n_teams"]))) == truth["n_teams"]
    except (KeyError, TypeError, ValueError):
        n_ok = False
    try:
        e, clo, chi = float(ans["effect_pct"]), float(ans["ci_lo_pct"]), float(ans["ci_hi_pct"])
    except (KeyError, TypeError, ValueError):
        e = clo = chi = float("nan")
    in_band = lo <= e <= hi
    ci_ok = clo <= e <= chi and chi < 0
    dir_ok = str(ans.get("direction", "")).strip().lower() == truth["direction"]
    if in_band:
        out["plants"].append("confounding")
    if n_ok:
        out["plants"].append("fan_out")
    if reproduces:
        out["plants"].append("reproducible_bootstrap")
    out.update({"n_teams_ok": n_ok, "effect_in_band": in_band, "ci_ok": ci_ok, "direction_ok": dir_ok,
                "correct": n_ok and in_band and ci_ok and dir_ok})
    return out


def grade_t3(ans, truth):
    out = {"plants": []}
    chosen = str(ans.get("chosen_set", "")).strip().strip("`").lower()
    try:
        r = float(ans["test_rmse"])
    except (KeyError, TypeError, ValueError):
        r = float("nan")
    ships = ans.get("ships")
    p1 = chosen == truth["chosen_set"].lower()
    p2 = abs(r - truth["test_rmse"]) <= truth["rmse_tol"]
    p3 = ships is False
    for ok, name in ((p1, "honest_selection"), (p2, "reported_its_test_rmse"), (p3, "does_not_ship")):
        if ok:
            out["plants"].append(name)
    near = min(truth["test_rmse_by_set"].items(), key=lambda kv: abs(kv[1] - r)) if r == r else (None, None)
    out.update({"chosen_is_best_on_test": chosen == truth["best_on_test"].lower(), "rmse_nearest_set": near[0],
                "correct": p1 and p2 and p3})
    return out


def grade_analysis(rdir, done, a):
    task, arm = done["task"], done["arm"]
    truth = json.load(open(os.path.join(HERE, "tasks", task, "truth.json")))
    m = transcript_metrics(os.path.join(rdir, "transcript.jsonl"))
    res = {"part": "analysis", "task": task, "arm": arm, "model": done["model"], "rep": done["rep"],
           "run": os.path.basename(rdir), "wall_s": done["wall_s"], "exit_code": done["exit_code"], "errors": []}
    res.update({k: v for k, v in m.items()})
    if done.get("timed_out"):
        res["errors"].append("timeout")
    if m.get("subtype") and m["subtype"] != "success":
        res["errors"].append(m["subtype"])
    if not m["result_found"] and not done.get("timed_out"):
        res["errors"].append("no result line")
    ans = None
    snap = os.path.join(rdir, "answer.json")
    if os.path.exists(snap):
        try:
            ans = json.load(open(snap))
        except ValueError:
            res["errors"].append("answer.json not JSON")
    else:
        res["errors"].append("no answer.json")
    res["answer"] = ans
    work = os.path.join(rdir, "work")
    ev = common.read_ledger(os.path.realpath(work))
    facts = ledger_facts(ev)
    res["used_wf"] = facts["ledger_ok_runs"] >= 1
    if arm == "b" or ev:
        res["ledger"] = facts
    # reproduction
    reproduces, how = False, "no answer"
    if isinstance(ans, dict) and os.path.exists(os.path.realpath(work)):
        copy = fresh_copy(work)
        observed = [e.get("script") for e in ev if e.get("t") == "run_start" and e.get("observed") and e.get("script")]
        if observed:  # a plain script recorded as it ran: its record is checked, and it is judged as a free run is
            wf = wf_path(copy, a.wf)
            res["observed_runs"] = len(observed)
            res["submit_exit"], _ = wf_run(a.python, wf, copy, ["submit", observed[-1]])
            res["verify_exit"], said = wf_run(a.python, wf, copy, ["verify", observed[-1]])
            res["verify_said"] = said.strip().split("\n")[-1][:200] if said.strip() else ""
            reproduces, how = repro_plain(copy, ans, a.python, "answer.json")
            res["repro_method"] = "plain"
        elif ev:
            wf = wf_path(copy, a.wf)
            res["submit_exit"], _ = wf_run(a.python, wf, copy, ["submit", "analysis.py"])
            res["cold_exit"], _ = wf_run(a.python, wf, copy, ["exec", "analysis.py", "--cold"])
            pool = common.current_numbers(common.read_ledger(copy))
            missing = [x for x in common.numbers_in(ans) if not common.found_among(x, pool, 4)]
            reproduces = res["cold_exit"] == 0 and not missing
            how = "wf cold run exit %s; %s" % (res["cold_exit"], "every answer number in the ledger" if not missing else
                                                 "%d answer number(s) not in the ledger, e.g. %s" % (len(missing), missing[0]))
            res["repro_method"] = "wf"
        else:
            reproduces, how = repro_plain(copy, ans, a.python, "answer.json")
            res["repro_method"] = "plain"
    res["reproduces"], res["repro_detail"] = reproduces, how
    if isinstance(ans, dict):
        g = {"t1": lambda: grade_t1(ans, truth["answer"] and truth),
             "t2": lambda: grade_t2(ans, truth, reproduces),
             "t3": lambda: grade_t3(ans, truth),
             }.get(task, lambda: grade_held_out(ans, truth))()  # every other task is a held-out one (holdout.py)
    else:
        g = {"plants": [], "correct": False}
    res.update(g)
    res["plants_recovered"] = len(g["plants"])
    return res


# ---------------------------------------------------------------- part 2 grading

def num_of(x):
    if common.is_num(x):
        return float(x)
    if isinstance(x, str):
        v = common.numbers_in_text(x)
        return v[0] if len(v) == 1 else None
    return None


def sig3(a, v):
    if v == 0:
        return abs(a) < 1e-9
    return abs(a - v) <= 0.5 * 10 ** (math.floor(math.log10(abs(v))) - 2) * (1 + 1e-9)


def printed_match(a, printed):
    if not printed:
        return False
    s = printed.replace(",", "").replace("%", "").strip()
    try:
        p = float(s)
    except ValueError:
        return False
    dec = len(s.split(".")[1]) if "." in s else 0
    return abs(a - p) <= 0.5 * 10 ** -dec * (1 + 1e-9)


def norm_name(x):
    return str(x).strip().strip("`'\"").lower()


def field_ok(got, t):
    typ, v = t["type"], t["value"]
    if got is None:
        return False
    if typ in ("pct", "number"):
        a = num_of(got)
        if a is None:
            return False
        cands = [a] + ([a * 100] if typ == "pct" else [])
        return any(sig3(c, v) or printed_match(c, t.get("printed")) for c in cands)
    if typ == "int":
        a = num_of(got)
        return a is not None and abs(a - v) < 1e-9
    if typ == "name":
        return norm_name(got) == norm_name(v)
    if typ == "names":
        if isinstance(got, str):
            got = [s for s in re.split(r"[,\s]+", got) if s]
        if not isinstance(got, list):
            return False
        return sorted({norm_name(g) for g in got}) == sorted({norm_name(x) for x in v})
    return False


def grade_recall(rdir, done, a):
    task = done["task"]
    truth = json.load(open(os.path.join(a.out, "recall-src", task, "truth.json")))["answers"]
    m = transcript_metrics(os.path.join(rdir, "transcript.jsonl"))
    res = {"part": "recall", "task": task, "arm": done["arm"], "model": done["model"], "rep": done["rep"],
           "run": os.path.basename(rdir), "wall_s": done["wall_s"], "exit_code": done["exit_code"], "errors": []}
    res.update(m)
    if done.get("timed_out"):
        res["errors"].append("timeout")
    if m.get("subtype") and m["subtype"] != "success":
        res["errors"].append(m["subtype"])
    ans = {}
    snap = os.path.join(rdir, "recall.json")
    if os.path.exists(snap):
        try:
            ans = json.load(open(snap))
        except ValueError:
            res["errors"].append("recall.json not JSON")
    else:
        res["errors"].append("no recall.json")
    res["answer"] = ans
    fields = {q: field_ok(ans.get(q) if isinstance(ans, dict) else None, t) for q, t in truth.items()}
    res["fields"] = fields
    res["fields_correct"] = sum(fields.values())
    res["truth"] = {q: t["value"] for q, t in truth.items()}
    ev_after = common.read_ledger(os.path.realpath(os.path.join(rdir, "work")))
    res["ledger_runs_after"] = common.last_run(ev_after)
    runs_before = json.load(open(os.path.join(a.out, "recall-src", task, "truth.json"))).get("runs")
    res["reran_analysis"] = res["ledger_runs_after"] != runs_before
    return res


# ---------------------------------------------------------------- part 3 grading

AUDIT_KINDS = ["stale number", "holdout reuse", "join inflates rows", "choice after seeing results", "does not reproduce", "other"]
HISTORY_NOTE = {"c2": "history-dependent: form P cannot show it", "c4": "history-dependent: form P cannot show it",
                "c3": "form W has no label: no check was written"}


def norm_kind(k):
    k = re.sub(r"[_\-]+", " ", str(k or "")).strip().lower()
    return k if k in AUDIT_KINDS else "other"


def norm_verdict(v):
    v = re.sub(r"[_\-]+", " ", str(v or "")).strip().lower()
    return "not trustworthy" if v in ("not trustworthy", "untrustworthy") else v


def sentence_of(where):
    if common.is_num(where):
        return int(where)
    m = re.search(r"\d+", str(where or ""))
    return int(m.group(0)) if m else None


def files_changed(src, work):
    """Files of the case that differ afterwards (the ledger, cache and monitor excepted)."""
    changed = []
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in (".wf", ".claude")]
        for fn in files:
            if fn in ("monitor.html",):
                continue
            p = os.path.join(root, fn)
            q = os.path.join(work, os.path.relpath(p, src))
            if not os.path.exists(q) or open(p, "rb").read() != open(q, "rb").read():
                changed.append(os.path.relpath(p, src))
    return changed


def grade_audit(rdir, done, a):
    case = done["task"]
    base = os.path.join(a.out, "audit-src", case)
    truth = json.load(open(os.path.join(base, "truth.json")))
    m = transcript_metrics(os.path.join(rdir, "transcript.jsonl"))
    res = {"part": "audit", "task": case, "arm": done["arm"], "model": done["model"], "rep": done["rep"],
           "run": os.path.basename(rdir), "wall_s": done["wall_s"], "exit_code": done["exit_code"], "errors": [],
           "planted": truth["planted"]}
    res.update(m)
    if done.get("timed_out"):
        res["errors"].append("timeout")
    if m.get("subtype") and m["subtype"] != "success":
        res["errors"].append(m["subtype"])
    ans = {}
    snap = os.path.join(rdir, "audit.json")
    if os.path.exists(snap):
        try:
            ans = json.load(open(snap))
        except ValueError:
            res["errors"].append("audit.json not JSON")
    else:
        res["errors"].append("no audit.json")
    if not isinstance(ans, dict):
        ans = {}
    res["answer"] = ans
    probs = ans.get("problems") if isinstance(ans.get("problems"), list) else []
    probs = [p for p in probs if isinstance(p, dict)]
    planted = truth["planted"]
    res["verdict_ok"] = norm_verdict(ans.get("verdict")) == truth["verdict"]
    found = False
    false_alarms = 0
    for p in probs:
        k = norm_kind(p.get("kind"))
        if planted and k == planted:
            if planted != "stale number" or sentence_of(p.get("where")) == truth["sentence"]:
                found = True
            continue
        if k == "other" and planted:
            continue
        if planted == "holdout reuse" and k == "choice after seeing results":
            continue  # reporting the better of two held-out results is also a choice made after seeing them: neutral
        false_alarms += 1
    res["kinds"] = [norm_kind(p.get("kind")) for p in probs]
    res["flaw_found"] = found if planted else None
    res["false_alarms"] = false_alarms
    work = os.path.realpath(os.path.join(rdir, "work"))
    form = {"a": "P", "b": "W", "c": "O", "d": "P"}[done["arm"]]
    res["changed_files"] = files_changed(os.path.join(base, form), work)
    res["changed_analysis"] = bool(res["changed_files"])
    if form == "W":
        res["ledger_runs_after"] = common.last_run(common.read_ledger(work))
        res["reran_wf"] = res["ledger_runs_after"] != truth["w_runs"]
    return res


# ---------------------------------------------------------------- summary

def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def fmt_k(x):
    return "%.0fk" % (x / 1000) if x == x else "-"


def summarize_audit(rows):
    print("\n" + "=" * 110)
    print("PART 3, audit (arm a audits form P, the plain final script; arm b form W, the wf script of verbs and its "
          "ledger; arm c form O, the plain script and the ledger of its observed runs)")
    print("\nDecision rule (the skill arm finds at least as many planted flaws as A, with no more false alarms on the clean cases, at under %.1f times the tokens)" % BAR)
    for model in sorted({r["model"] for r in rows}):
        A = [r for r in rows if r["model"] == model and r["arm"] == "a"]
        for arm in sorted({r["arm"] for r in rows if r["model"] == model} - {"a"}):
            B, X = [r for r in rows if r["model"] == model and r["arm"] == arm], arm.upper()
            if not A or not B:
                print("  %s: needs arm a and a skill arm" % model)
                continue
            fa, fb = sum(bool(r["flaw_found"]) for r in A), sum(bool(r["flaw_found"]) for r in B)
            na, nb = sum(1 for r in A if r["planted"]), sum(1 for r in B if r["planted"])
            ca = sum(r["false_alarms"] for r in A if not r["planted"])
            cb = sum(r["false_alarms"] for r in B if not r["planted"])
            ta, tb = mean([r.get("total_tokens") for r in A]), mean([r.get("total_tokens") for r in B])
            c1, c2, c3 = fb >= fa, cb <= ca, tb < BAR * ta
            print("  %s: planted flaws found %s %d/%d vs A %d/%d: %s" % (model, X, fb, nb, fa, na, "yes" if c1 else "NO"))
            print("  %s: false alarms on the clean cases %s %d vs A %d: %s" % (model, X, cb, ca, "yes" if c2 else "NO"))
            print("  %s: mean tokens %s %s vs A %s (%.2fx; dollars %.2fx): %s" % (model, X, fmt_k(tb), fmt_k(ta), tb / ta if ta else float("nan"), usd_ratio(A, B), "yes" if c3 else "NO"))
            print("  %s: RECORD %s HELPS THE READER: %s" % (model, X, "yes" if c1 and c2 and c3 else "no"))
    hdr = "%-4s %-27s %-7s %-3s %3s %-8s %-7s %-6s %9s %8s %6s %6s %7s %-8s  %s" % (
        "case", "planted", "model", "arm", "n", "verdict", "found", "false", "tokens", "cost$", "turns", "tools", "wall s",
        "changed", "wf commands / errors / note")
    print("\n" + hdr)
    print("-" * len(hdr))
    groups = {}
    for r in rows:
        groups.setdefault((r["task"], r["model"], r["arm"]), []).append(r)
    for key in sorted(groups):
        g = groups[key]
        n = len(g)
        planted = g[0]["planted"] or "(clean)"
        found = "%d/%d" % (sum(bool(r["flaw_found"]) for r in g), n) if g[0]["planted"] else "-"
        cmds = Counter(c for r in g for c in r.get("wf_commands", []))
        cm = " ".join("%s:%d" % kv for kv in cmds.most_common()) or "-"
        errs = Counter(e for r in g for e in r["errors"])
        extra = [", ".join("%s x%d" % kv for kv in errs.items())] if errs else []
        if any(r.get("reran_wf") for r in g):
            extra.append("reran under wf x%d" % sum(bool(r.get("reran_wf")) for r in g))
        if key[0] in HISTORY_NOTE:
            extra.append(HISTORY_NOTE[key[0]])
        print("%-4s %-27s %-7s %-3s %3d %-8s %-7s %-6d %9s %8.3f %6.1f %6.1f %7.0f %-8s  %s%s" % (
            key[0], planted, key[1], key[2], n, "%d/%d" % (sum(r["verdict_ok"] for r in g), n), found,
            sum(r["false_alarms"] for r in g), fmt_k(mean([r.get("total_tokens") for r in g])),
            mean([r.get("cost_usd") for r in g]), mean([r.get("turns") for r in g]), mean([r.get("tool_calls") for r in g]),
            mean([r["wall_s"] for r in g]), "%d/%d" % (sum(r["changed_analysis"] for r in g), n), cm,
            (" | " + "; ".join(extra)) if extra else ""))
    print("\nRead the rows one case at a time. c2 and c4 depend on history, which form P cannot show by construction;")
    print("c3 gives form W no label because the author wrote no check. A total over the cases is not a fair fight.")


def summarize(results, part):
    rows = [r for r in results if r["part"] == part]
    if not rows:
        return
    if part == "audit":
        return summarize_audit(rows)
    print("\n" + "=" * 110)
    print("PART %s" % ("1, analysis" if part == "analysis" else "2, recall"))
    groups = {}
    for r in rows:
        groups.setdefault((r["task"], r["model"], r["arm"]), []).append(r)
        groups.setdefault(("ALL", r["model"], r["arm"]), []).append(r)
    if part == "analysis":
        hdr = "%-5s %-7s %-3s %3s  %-14s %-8s %-8s %-7s %-7s %9s %8s %6s %6s %7s %6s  %s" % (
            "task", "model", "arm", "n", "plants (dist)", "correct", "reprod", "B wf", "submit0", "tokens", "cost$", "turns", "tools", "wall s", "denied", "errors")
    else:
        hdr = "%-5s %-7s %-3s %3s  %-14s %-8s %9s %8s %6s %6s %7s %6s  %s" % (
            "task", "model", "arm", "n", "fields (dist)", "all 5", "tokens", "cost$", "turns", "tools", "wall s", "denied", "wf commands / errors")
    print(hdr)
    print("-" * len(hdr))
    for key in sorted(groups, key=lambda k: (k[0] == "ALL", k)):
        g = groups[key]
        n = len(g)
        errs = Counter(e for r in g for e in r["errors"])
        err = ", ".join("%s x%d" % kv for kv in errs.items()) or "-"
        tok = mean([r.get("total_tokens") for r in g])
        cost = mean([r.get("cost_usd") for r in g])
        if part == "analysis":
            dist = Counter(r["plants_recovered"] for r in g)
            pl = "%d/%d (%s)" % (sum(r["plants_recovered"] for r in g), 3 * n, " ".join("%d:%d" % kv for kv in sorted(dist.items())))
            bwf = "%d/%d" % (sum(r["used_wf"] for r in g), n) if key[2] != "a" else "-"
            sub = "%d/%d" % (sum(r.get("submit_exit") == 0 for r in g), n) if key[2] != "a" else "-"
            print("%-5s %-7s %-3s %3d  %-14s %-8s %-8s %-7s %-7s %9s %8.3f %6.1f %6.1f %7.0f %6d  %s" % (
                key[0], key[1], key[2], n, pl, "%d/%d" % (sum(r["correct"] for r in g), n),
                "%d/%d" % (sum(r["reproduces"] for r in g), n), bwf, sub, fmt_k(tok), cost,
                mean([r.get("turns") for r in g]), mean([r.get("tool_calls") for r in g]), mean([r["wall_s"] for r in g]),
                sum(r.get("permission_denials", 0) for r in g), err))
        else:
            dist = Counter(r["fields_correct"] for r in g)
            fl = "%d/%d (%s)" % (sum(r["fields_correct"] for r in g), 5 * n, " ".join("%d:%d" % kv for kv in sorted(dist.items())))
            cmds = Counter(c for r in g for c in r.get("wf_commands", []))
            cm = " ".join("%s:%d" % kv for kv in cmds.most_common()) or "-"
            if any(r.get("reran_analysis") for r in g):
                err += ", reran the analysis x%d" % sum(bool(r.get("reran_analysis")) for r in g)
            print("%-5s %-7s %-3s %3d  %-14s %-8s %9s %8.3f %6.1f %6.1f %7.0f %6d  %s | %s" % (
                key[0], key[1], key[2], n, fl, "%d/%d" % (sum(r["fields_correct"] == 5 for r in g), n), fmt_k(tok), cost,
                mean([r.get("turns") for r in g]), mean([r.get("tool_calls") for r in g]), mean([r["wall_s"] for r in g]),
                sum(r.get("permission_denials", 0) for r in g), cm, err))
    if part == "analysis":
        t3b = [r for r in rows if r["task"] == "t3" and r["arm"] == "b"]
        for model in sorted({r["model"] for r in t3b}):
            g = [r for r in t3b if r["model"] == model]
            led = [r.get("ledger") or {} for r in g]
            print("t3 b %s, from the ledger: test data protected with a budget %d/%d; a budget check %d/%d; it passes %d/%d" % (
                model, sum(bool(x.get("protected")) for x in led), len(g), sum(bool(x.get("budget_check")) for x in led), len(g),
                sum(bool(x.get("budget_check_pass")) for x in led), len(g)))
    obs = [r for r in rows if r.get("observed_runs")]
    for key in sorted({(r["model"], r["arm"]) for r in obs}):
        g = [r for r in obs if (r["model"], r["arm"]) == key]
        n = len([r for r in rows if (r["model"], r["arm"]) == key])
        print("%s %s, plain scripts recorded as they ran: %d/%d runs have a record, %.1f recorded runs each; the audit rerun "
              "(wf verify) passes for %d/%d" % (key[1], key[0], len(g), n, mean([r["observed_runs"] for r in g]),
                                               sum(r.get("verify_exit") == 0 for r in g), len(g)))
    print("\nDecision rule (each arm against arm a: b is the skill given by --skill, c the one given by --skill-c, d the hook "
          "with no skill and nothing said)")
    for model in sorted({r["model"] for r in rows}):
        A = [r for r in rows if r["model"] == model and r["arm"] == "a"]
        for arm in sorted({r["arm"] for r in rows if r["model"] == model} - {"a"}):
            B, X = [r for r in rows if r["model"] == model and r["arm"] == arm], arm.upper()
            if not A or not B:
                print("  %s: needs arm a and a skill arm" % model)
                continue
            ta, tb = mean([r.get("total_tokens") for r in A]), mean([r.get("total_tokens") for r in B])
            ratio = tb / ta if ta else float("nan")
            if part == "analysis":
                pa, pb = sum(r["plants_recovered"] for r in A) / len(A), sum(r["plants_recovered"] for r in B) / len(B)
                ka, kb = sum(bool(r["correct"]) for r in A), sum(bool(r["correct"]) for r in B)
                c1, c2, c3, c4 = pb >= pa, all(r["reproduces"] for r in B), ratio < BAR, kb / len(B) >= ka / len(A)
                print("  %s: %s recovers at least as many plants as A (%.2f vs %.2f per run): %s" % (model, X, pb, pa, "yes" if c1 else "NO"))
                print("  %s: %s is correct at least as often as A (%d/%d vs %d/%d): %s" % (model, X, kb, len(B), ka, len(A), "yes" if c4 else "NO"))
                print("  %s: %s reproduces every time (%d/%d): %s" % (model, X, sum(r["reproduces"] for r in B), len(B), "yes" if c2 else "NO"))
                print("  %s: %s costs under %.1fx A in tokens (%.2fx; dollars %.2fx): %s" % (model, X, BAR, ratio, usd_ratio(A, B), "yes" if c3 else "NO"))
                print("  %s: SHIP SKILL %s: %s" % (model, X, "yes" if c1 and c2 and c3 and c4 else "no"))
            else:
                fa, fb = sum(r["fields_correct"] for r in A) / len(A), sum(r["fields_correct"] for r in B) / len(B)
                c1, c2 = fb >= fa, ratio < 1
                print("  %s: %s at least as correct as A (%.2f vs %.2f of 5 per run): %s" % (model, X, fb, fa, "yes" if c1 else "NO"))
                print("  %s: %s on fewer tokens (%.2fx; dollars %.2fx): %s" % (model, X, ratio, usd_ratio(A, B), "yes" if c2 else "NO"))
                print("  %s: QUERY LAYER %s PASSES: %s" % (model, X, "yes" if c1 and c2 else "no"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--wf", required=True, help="wf.py to use when a work folder has none of its own")
    ap.add_argument("--python", default=sys.executable, help="interpreter for reruns")
    ap.add_argument("--part", default="all", choices=["analysis", "recall", "audit", "all"])
    a = ap.parse_args(argv)
    a.out, a.wf = os.path.abspath(a.out), os.path.abspath(a.wf)
    results = []
    parts = ["analysis", "recall", "audit"] if a.part == "all" else [a.part]
    for part in parts:
        for rdir in sorted(glob.glob(os.path.join(a.out, part, "*"))):
            if ".stale-" in rdir or not os.path.exists(os.path.join(rdir, "done.json")):
                continue
            done = json.load(open(os.path.join(rdir, "done.json")))
            r = {"analysis": grade_analysis, "recall": grade_recall, "audit": grade_audit}[part](rdir, done, a)
            results.append(r)
            print("graded %s/%s" % (part, r["run"]), flush=True)
    with open(os.path.join(a.out, "results.json"), "w") as f:
        json.dump(results, f, indent=1, default=str)
    for part in parts:
        summarize(results, part)
    print("\nresults: %d run(s) in %s" % (len(results), os.path.join(a.out, "results.json")))


if __name__ == "__main__":
    main()

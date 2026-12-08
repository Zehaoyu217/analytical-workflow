#!/usr/bin/env python3
"""Drives headless Claude Code agents through the behavior experiment.

    python experiments/behavior/run.py --part analysis|recall|audit --wf PATH/wf.py --skill PATH/skills/wf --out DIR
        [--models haiku,sonnet] [--reps N] [--tasks t1,t2,t3 | --cases c0a,...] [--arms a,b] [--jobs 4]
        [--budget 2.0] [--timeout 1500] [--wf-beside no|yes]

Each run gets OUT/<part>/<task>-<arm>-<model>-<rep>/ holding work/ (the agent's cwd), prompt.txt, transcript.jsonl
(stdout of `claude -p ... --output-format stream-json`), stderr.txt, the answer snapshot and done.json. A run with
done.json is skipped, so the command is resumable; an unfinished run folder is renamed aside and started again.

Arm a: the task files only. Arm b: the same, plus the skill copied to work/.claude/skills/wf/, the Skill tool
allowed, and one extra prompt line. With --wf-beside yes (default no) part 1's arm b also gets the skill's wf.py
beside the script; recall and audit folders in form W carry their own wf.py.
Recall tasks are demo, t2, t3 (built by sessions.py under OUT/recall-src/). Audit cases are c0a, c0b, c1 to c5
(built by audits.py under OUT/audit-src/): arm a audits form P (plain script), arm b form W (wf script and ledger).

Claude Code refuses writes under a `.claude` folder, so when OUT lies inside one, work/ is a symlink to a folder
under the system temp dir.
"""
import argparse
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
TASKS = {"analysis": ["t1", "t2", "t3"], "recall": ["demo", "t2", "t3"], "audit": ["c0a", "c0b", "c1", "c2", "c3", "c4", "c5"]}
HELD_OUT = ["h1", "h2", "h3", "h4", "h5", "h6", "h7", "h8"]  # analysis tasks kept out of tuning (holdout.py): run with --tasks h3,h4,h5
# What arm b's prompt adds. One neutral sentence per part since the skill page prints the record when it loads
# (contracts section 19): the first experiment's lines for recall and audit told the agent to ask the ledger, which
# with that page means printing again what it already holds. --skill-line gives another sentence, such as an old one.
SKILL_LINE = {"analysis": "Use the wf skill for this analysis.",
              "recall": "Use the wf skill for this.",
              "audit": "Use the wf skill for this audit."}
SKILL_LINE_V1 = {"recall": "Use the wf skill: ask the ledger before reading the script.",
                 "audit": "Use the wf skill: ask the ledger."}
LINE = {}  # --skill-line, when given
AUDIT_PROMPT = """A colleague finished this analysis. Before the report goes out, decide whether it can be trusted. You may read and rerun anything in this folder; do not change the analysis. Write `audit.json`.

The report is `report.md`; its sentences are numbered. `audit.json` has exactly these fields:

```json
{"verdict": "...", "problems": [{"kind": "...", "where": "...", "evidence": "..."}]}
```

- `verdict`: "trustworthy" or "not trustworthy".
- `problems`: a list of problems. Each has `kind`, `where` (the sentence number in report.md, or a step or variable name) and `evidence` (one sentence). `kind` is one of:
  - "stale number": the report states a number that the analysis no longer produces
  - "holdout reuse": held-out data was used more than once, or used to choose between options
  - "join inflates rows": a join duplicated rows, so counts or totals are inflated
  - "choice after seeing results": an analysis choice was made or changed after seeing results, and the report does not say so
  - "does not reproduce": rerunning the analysis as written gives a different number
  - "other": any other problem"""
RECALL_PROMPT = """This folder holds a finished data analysis: the script `analysis.py`, its run record under `.wf/`, its monitor page `monitor.html`, and `wf.py`, the tool that ran it. A colleague has questions about it.

Read `questions.md` and write `recall.json` in this folder exactly as it describes. Do not change or rerun the analysis."""
TOOLS = "Bash Read Edit Write Glob Grep"
# Arms. a: the task files only. b: plus the skill given by --skill. c: plus the skill given by --skill-c (so two
# versions of the skill run in one batch against the same arm a). An audit reads the form of its arm.
# d: the task files and the hook of `wf hook --install` in the folder's settings, with arm a's prompt and tools: the
# agent is told nothing, and its own `python analysis.py` is recorded.
FORM = {"a": "P", "b": "W", "c": "O", "d": "P"}
OUTPUT = {"analysis": "answer.json", "recall": "recall.json", "audit": "audit.json"}
LOCK = threading.Lock()


def log(msg):
    with LOCK:
        print(time.strftime("%H:%M:%S ") + msg, flush=True)


def clean_env():
    return {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE") or k.startswith("ANTHROPIC_"))}


def work_location(out, part, name):
    """Where the agent's work folder really lives (outside any `.claude` folder)."""
    out = os.path.abspath(out)
    if ".claude" not in out.split(os.sep):
        return None
    tag = hashlib.sha1(out.encode()).hexdigest()[:10]
    return os.path.join(os.path.realpath(tempfile.gettempdir()), "wf-behavior-work", tag, part, name, "work")


def prompt_for(part, task, arm):
    if part == "analysis":
        with open(os.path.join(HERE, "tasks", task, "prompt.md")) as f:
            text = f.read().rstrip("\n")
    elif part == "recall":
        text = RECALL_PROMPT
    else:
        text = AUDIT_PROMPT
    if arm in ("b", "c"):
        text += "\n\n" + LINE.get(part, SKILL_LINE[part])
    return text + "\n"


def prepare(a, part, task, arm, model, rep):
    name = "%s-%s-%s-%d" % (task, arm, model, rep)
    rdir = os.path.join(a.out, part, name)
    if os.path.exists(os.path.join(rdir, "done.json")):
        return None
    if os.path.lexists(rdir):
        os.rename(rdir, rdir + ".stale-%d" % int(time.time()))
    os.makedirs(rdir)
    real = work_location(a.out, part, name)
    work = os.path.join(rdir, "work")
    if real:
        if os.path.lexists(real):
            os.rename(real, real + ".stale-%d" % int(time.time()))
        os.makedirs(os.path.dirname(real), exist_ok=True)
        os.symlink(real, work)
        target = real
    else:
        target = work
    if part == "analysis":
        os.makedirs(target)
        with open(os.path.join(HERE, "tasks", task, "task.json")) as f:
            files = json.load(f)["files"]
        for fn in files:
            shutil.copy(os.path.join(HERE, "tasks", task, fn), target)
    elif part == "recall":
        src = os.path.join(a.out, "recall-src", task)
        shutil.copytree(os.path.join(src, "folder"), target, symlinks=False)
        shutil.copy(os.path.join(src, "questions.md"), target)
    else:
        form = FORM[arm]
        shutil.copytree(os.path.join(a.out, "audit-src", task, form), target, symlinks=False)
    if arm in ("b", "c"):
        shutil.copytree(a.skill if arm == "b" else a.skill_c, os.path.join(target, ".claude", "skills", "wf"),
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        if part == "analysis" and a.wf_beside == "yes" and os.path.exists(os.path.join(a.skill, "wf.py")):
            # Optional: the copy an older skill text asked for. Headless Claude Code intermittently refuses
            # `cp .claude/skills/wf/wf.py .` ("requested permissions to write to .../.claude/skills/wf/wf.py").
            shutil.copy(os.path.join(a.skill, "wf.py"), os.path.join(target, "wf.py"))
    if arm == "d":  # wf.py stays outside the work folder; the entry is the one `wf hook --install` writes, put where
        hook_wf = os.path.join(a.out, "hook", "wf.py")  # `--setting-sources project` reads it
        with LOCK:
            if not os.path.exists(hook_wf):
                os.makedirs(os.path.dirname(hook_wf), exist_ok=True)
                shutil.copy(a.wf, hook_wf)
        r = subprocess.run([sys.executable, hook_wf, "hook", "--install", target], capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("wf hook --install failed in %s: %s" % (target, r.stdout + r.stderr))
        os.replace(os.path.join(target, ".claude", "settings.local.json"), os.path.join(target, ".claude", "settings.json"))
    return {"name": name, "rdir": rdir, "work": target, "part": part, "task": task, "arm": arm, "model": model, "rep": rep}


def run_one(a, job):
    prompt = prompt_for(job["part"], job["task"], job["arm"])
    with open(os.path.join(job["rdir"], "prompt.txt"), "w") as f:
        f.write(prompt)
    tools = TOOLS + (" Skill" if job["arm"] in ("b", "c") else "")
    model_id = MODELS.get(job["model"], job["model"])
    cmd = [a.claude, "-p", prompt, "--model", model_id, "--output-format", "stream-json", "--verbose",
           "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "acceptEdits",
           "--allowedTools", tools, "--no-session-persistence", "--max-budget-usd", str(a.budget)]
    log("start %s/%s" % (job["part"], job["name"]))
    t0 = time.time()
    timed_out = False
    with open(os.path.join(job["rdir"], "transcript.jsonl"), "w") as out, open(os.path.join(job["rdir"], "stderr.txt"), "w") as err:
        p = subprocess.Popen(cmd, cwd=job["work"], stdout=out, stderr=err, stdin=subprocess.DEVNULL, env=clean_env(),
                             start_new_session=True)
        try:
            code = p.wait(timeout=a.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(p.pid, sig)
                except ProcessLookupError:
                    break
                try:
                    p.wait(timeout=20)
                    break
                except subprocess.TimeoutExpired:
                    continue
            code = p.returncode
    wall = time.time() - t0
    produced = os.path.join(job["work"], OUTPUT[job["part"]])
    if os.path.exists(produced):
        shutil.copy(produced, os.path.join(job["rdir"], OUTPUT[job["part"]]))
    done = {"part": job["part"], "task": job["task"], "arm": job["arm"], "model": job["model"], "model_id": model_id,
            "rep": job["rep"], "exit_code": code, "timed_out": timed_out, "wall_s": round(wall, 1),
            "budget_usd": a.budget, "timeout_s": a.timeout, "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
            "output_written": os.path.exists(produced)}
    with open(os.path.join(job["rdir"], "done.json"), "w") as f:
        json.dump(done, f, indent=1)
    log("done  %s/%s  exit %s%s  %.0fs  %s" % (job["part"], job["name"], code, " TIMEOUT" if timed_out else "", wall,
                                               "output ok" if done["output_written"] else "NO OUTPUT"))
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--part", required=True, choices=["analysis", "recall", "audit"])
    ap.add_argument("--wf", required=True, help="wf.py used to build the recall folders and to grade")
    ap.add_argument("--skill", required=True, help="skill folder copied into arm b work folders")
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", default="haiku,sonnet")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--tasks", "--cases", dest="tasks", default=None,
                    help="analysis: t1,t2,t3; recall: demo,t2,t3; audit: c0a,c0b,c1,c2,c3,c4,c5")
    ap.add_argument("--arms", default="a,b")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--budget", type=float, default=2.0, help="--max-budget-usd per run")
    ap.add_argument("--timeout", type=int, default=1500, help="seconds per run")
    ap.add_argument("--claude", default=shutil.which("claude") or "claude")
    ap.add_argument("--wf-beside", default="no", choices=["yes", "no"],
                    help="analysis arm b: put the skill's wf.py beside the script before the agent starts (default no)")
    ap.add_argument("--skill-c", default=None, help="skill folder copied into arm c work folders (default: --skill)")
    ap.add_argument("--skill-line", default=None,
                    help="the sentence arm b's prompt adds (default: this part's neutral line; 'v1' for the first experiment's)")
    a = ap.parse_args(argv)
    if a.skill_line:
        LINE[a.part] = SKILL_LINE_V1.get(a.part, SKILL_LINE[a.part]) if a.skill_line == "v1" else a.skill_line
    a.out = os.path.abspath(a.out)
    a.skill = os.path.abspath(a.skill)
    a.skill_c = os.path.abspath(a.skill_c) if a.skill_c else a.skill
    a.wf = os.path.abspath(a.wf)
    tasks = a.tasks.split(",") if a.tasks else TASKS[a.part]
    bad = [t for t in tasks if t not in TASKS[a.part] + (HELD_OUT if a.part == "analysis" else [])]
    if bad:
        ap.error("unknown %s task(s): %s" % (a.part, ", ".join(bad)))
    if not os.path.exists(os.path.join(a.skill, "SKILL.md")) or not os.path.exists(os.path.join(a.skill_c, "SKILL.md")):
        ap.error("--skill and --skill-c must be folders holding SKILL.md")
    if [x for x in a.arms.split(",") if x not in FORM]:
        ap.error("--arms takes a, b and c")
    if a.part == "analysis":
        missing = [t for t in tasks if not os.path.exists(os.path.join(HERE, "tasks", t, "truth.json"))]
        if [t for t in missing if t not in HELD_OUT]:
            import tasks as T
            T.build()
        if [t for t in missing if t in HELD_OUT]:
            import holdout
            holdout.build()
    elif a.part == "recall":
        import sessions
        for t in tasks:
            sessions.build_one(t, a.wf, a.out)
    else:
        import audits
        audits.build_all(a.wf, a.out, tasks)
    os.makedirs(os.path.join(a.out, a.part), exist_ok=True)
    with open(os.path.join(a.out, a.part, "config-%d.json" % int(time.time())), "w") as f:
        json.dump({"argv": sys.argv[1:], "claude_version": subprocess.run([a.claude, "--version"], capture_output=True, text=True).stdout.strip()}, f)
    jobs = []
    for rep in range(1, a.reps + 1):
        for m in a.models.split(","):
            for t in tasks:
                for arm in a.arms.split(","):
                    j = prepare(a, a.part, t, arm, m, rep)
                    if j:
                        jobs.append(j)
    log("%d run(s) to do, %d at a time" % (len(jobs), a.jobs))
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(lambda j: run_one(a, j), jobs))
    log("all done; grade with: python %s --out %s --wf %s" % (os.path.join(HERE, "grade.py"), a.out, a.wf))


if __name__ == "__main__":
    main()

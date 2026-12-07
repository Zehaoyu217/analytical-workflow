"""Shared test helpers: drive the wf command line, build the demo once per process, read a monitor's island.

Which wf is under test is chosen by WF_CMD: pkg (default, `python -m wf` from this repo), poc (poc/wf.py),
dist (the single-file dist/wf.py), or a path to any wf.py. Tests never import wf when they can drive the CLI.
"""
import json, os, re, shlex, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIXTURES = os.path.join(HERE, "fixtures")
SEL = os.environ.get("WF_CMD", "pkg")
_TMP = tempfile.mkdtemp(prefix="wftest_")
_DEMO = {}


def wf_command():
    if SEL == "pkg":
        return [sys.executable, "-m", "wf"]
    if SEL == "poc":
        return [sys.executable, os.path.join(ROOT, "poc", "wf.py")]
    if SEL == "dist":
        return [sys.executable, os.path.join(ROOT, "dist", "wf.py")]
    return [sys.executable] + shlex.split(SEL)


def wf_env():
    env = dict(os.environ)
    if SEL == "pkg":
        env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    return env


def wf(cwd, *args, timeout=900):
    """Run one wf command; return (exit code, stdout + stderr)."""
    r = subprocess.run(wf_command() + list(args), cwd=cwd, text=True, capture_output=True, env=wf_env(), timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def tmpdir(prefix="t"):
    return tempfile.mkdtemp(prefix=prefix + "_", dir=_TMP)


def build_demo():
    """The 11-run demo analysis, built once per test process with the wf under test. Treat it as read-only."""
    if "work" not in _DEMO:
        work = os.path.join(tmpdir("demo"), "work")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "demo", "session.py"), work], text=True,
                           capture_output=True, env=dict(wf_env(), WF_CMD=SEL), timeout=900)
        if r.returncode != 0 or not os.path.exists(os.path.join(work, "monitor.html")):
            raise RuntimeError("demo session failed:\n" + r.stdout[-3000:] + r.stderr[-3000:])
        _DEMO["work"], _DEMO["log"] = work, r.stdout
    return _DEMO["work"]


def copy_demo():
    d = os.path.join(tmpdir("copy"), "w")
    shutil.copytree(build_demo(), d)
    return d


def fresh(stage):
    """A new folder holding only the script of one demo stage, with no ledger."""
    d = tmpdir("fresh")
    shutil.copy(os.path.join(build_demo(), "analysis.stage%d.py" % stage), os.path.join(d, "analysis.py"))
    return d


def island(html_path):
    """The data island of a monitor page, parsed."""
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    m = re.search(r'<script type="application/json" id="wf-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


def state(d):
    return island(os.path.join(d, "monitor.html"))


def edit(d, fn, name="analysis.py"):
    p = os.path.join(d, name)
    with open(p, encoding="utf-8") as f:
        s = f.read()
    s2 = fn(s)
    assert s2 != s, "edit changed nothing"
    with open(p, "w", encoding="utf-8") as f:
        f.write(s2)


def by_name(st, name, current=True):
    return [n for n in st["nodes"].values() if n["name"] == name and n["current"] == current]


def run_notebook(path):
    """Run a notebook's code cells in plain Python, in a fresh process; return (exit code, output)."""
    r = subprocess.run([sys.executable, os.path.join(HERE, "run_ipynb.py"), path], cwd=tmpdir("nb"), text=True,
                       capture_output=True, timeout=900)
    return r.returncode, r.stdout + r.stderr


def ledger_events(d):
    with open(os.path.join(d, ".wf", "ledger.jsonl"), encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

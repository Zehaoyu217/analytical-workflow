#!/usr/bin/env python3
"""Phase 0: freeze the fixtures that packages build against (plan section 9, phase 0).

    tests/fixtures/poc/ledger.jsonl        the POC's own ledger of the 11-run demo (POC key lengths)
    tests/fixtures/poc/scripts/            the demo script at each stage, and the final analysis.py
    tests/fixtures/poc/island.json         the island the package derives from that ledger (contracts/island.schema.json)
    tests/fixtures/poc/notebooks/*.ipynb   three notebooks exported by the POC: the main claim, one exploratory
                                           result, and the main claim with spec overridden
    tests/fixtures/large/island.json.gz    the island of the large fixture (S25, S29, S38), built by the package

Run from the repo root: python tools/freeze_fixtures.py. It rebuilds everything from scratch.
"""
import gzip, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FX = os.path.join(ROOT, "tests", "fixtures")


def run(cmd, cwd, env=None):
    r = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, env=env)
    if r.returncode != 0:
        sys.exit("failed: %s\n%s%s" % (" ".join(cmd), r.stdout[-2000:], r.stderr[-2000:]))
    return r.stdout


def island_of(html):
    from tests.helpers import island
    return island(html)


def main():
    tmp = tempfile.mkdtemp(prefix="wffreeze_")
    pkg_env = dict(os.environ, PYTHONPATH=ROOT, WF_CMD="pkg")
    # 1. the POC demo, built by the POC
    work = os.path.join(tmp, "poc", "work")
    run([sys.executable, os.path.join(ROOT, "demo", "session.py"), work], ROOT, dict(os.environ, WF_CMD="poc"))
    out = os.path.join(FX, "poc")
    os.makedirs(os.path.join(out, "scripts"), exist_ok=True)
    os.makedirs(os.path.join(out, "notebooks"), exist_ok=True)
    shutil.copy(os.path.join(work, ".wf", "ledger.jsonl"), os.path.join(out, "ledger.jsonl"))
    for f in sorted(os.listdir(work)):
        if f.startswith("analysis") and f.endswith(".py"):
            shutil.copy(os.path.join(work, f), os.path.join(out, "scripts", f))
    poc = [sys.executable, os.path.join(ROOT, "poc", "wf.py")]
    for name, extra in (("effect", []), ("est_naive", []), ("effect_spec_adj_headcount", ["--set", 'spec="adj_headcount"'])):
        target = name.split("_spec_")[0]
        run(poc + ["export", "analysis.py", "--target", target, "-o", os.path.join(out, "notebooks", name + ".ipynb")] + extra, work)
    # 2. the island the package derives from the POC ledger
    view = os.path.join(tmp, "poc_view")
    os.makedirs(os.path.join(view, ".wf"))
    shutil.copy(os.path.join(out, "ledger.jsonl"), os.path.join(view, ".wf", "ledger.jsonl"))
    shutil.copy(os.path.join(out, "scripts", "analysis.py"), os.path.join(view, "analysis.py"))
    run([sys.executable, "-m", "wf", "view", "analysis.py"], view, pkg_env)
    with open(os.path.join(out, "island.json"), "w", encoding="utf-8") as f:
        json.dump(island_of(os.path.join(view, "monitor.html")), f, indent=0, ensure_ascii=False)
    # 3. the large fixture, built by the package
    large = os.path.join(tmp, "large")
    run([sys.executable, os.path.join(FX, "large", "make_large.py"), large], ROOT, pkg_env)
    with gzip.open(os.path.join(FX, "large", "island.json.gz"), "wt", encoding="utf-8") as f:
        json.dump(island_of(os.path.join(large, "monitor.html")), f, separators=(",", ":"), ensure_ascii=False)
    for root, _, files in os.walk(FX):
        for f in sorted(files):
            p = os.path.join(root, f)
            print("%9d  %s" % (os.path.getsize(p), os.path.relpath(p, ROOT)))


if __name__ == "__main__":
    main()

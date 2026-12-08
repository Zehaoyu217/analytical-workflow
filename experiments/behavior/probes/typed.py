"""What agents type to run Python, read from the transcripts of headless runs, and what of it the hook takes.
python typed.py REPO RUNS_DIR...     (each RUNS_DIR holds */transcript.jsonl; only arms a and d are read: no skill)

Nothing is run again. Each session is followed in a scratch folder: a file the session wrote with the Write tool, a
here-document or cp is put there with its content, and every Bash command is given to the hook's own rewrite
(wf.kernel.hook_rewrite) twice: as the hook was first built, when the script had to be there when the hook was asked
and the command had to stand in the script's folder or above it, and as it is now, when a script the command names
before it runs it is judged when it runs and the session's own script is taken from wherever the command stands. The
count is of `python script.py` at command position for a script in the working folder; code given to `python -c` or
on standard input is not a script and is counted apart."""
import glob
import json
import os
import re
import shlex
import shutil
import sys
import tempfile

repo, dirs = os.path.abspath(sys.argv[1]), sys.argv[2:]
sys.path.insert(0, repo)
from wf import kernel as K  # noqa: E402

PY = r"(?:^|[;&|(`\n])\s*(?:\w+=\S*\s+)*(?:[\w.~+/-]*/)?python(?:3(?:\.\d+)?)?(?:\s+-[BEIOPSbdqsuv]+)*\s+"
DASH_C, STDIN = re.compile(PY + r"-c\b"), re.compile(PY + r"(?:-\s*)?<<")
HERE = re.compile(r"(?:cat|tee)\s*(?:>\s*(?P<f1>[\w./~+-]+)\s*)?<<-?\s*['\"]?(?P<tag>\w+)['\"]?(?:\s*>\s*(?P<f2>[\w./~+-]+))?[^\n]*\n(?P<body>.*?)\n(?P=tag)\b", re.S)
COPY = re.compile(r"\b(?:cp|mv)\s+(?P<src>[\w./~+-]+)\s+(?P<dst>[\w./~+-]+\.py)\b")
ME = " ".join(shlex.quote(w) for w in K._wf_words()) + " run "
named, below = K._hook_named, K._hook_below


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def rewrites(cmd, cwd, late):
    if not late:  # as first built: neither a script the command names first, nor the session's own run from elsewhere
        K._hook_named, K._hook_below = (lambda *a: False), (lambda *a: False)
    try:
        new = K.hook_rewrite(cmd, cwd)
    finally:
        K._hook_named, K._hook_below = named, below
    return new.count(ME) if new else 0


tot = dict(sessions=0, runs=0, elsewhere=0, first=0, now=0, s_first=0, s_now=0, s_none=0, dash_c=0, stdin=0)
for d in dirs:
    for p in sorted(glob.glob(os.path.join(d, "*", "transcript.jsonl"))):
        run = os.path.dirname(p)
        if os.path.basename(run).split("-")[1:2] not in (["a"], ["d"]):
            continue
        work, tmp = os.path.join(os.path.abspath(run), "work"), tempfile.mkdtemp(prefix="wf_typed_")
        at = lambda w: os.path.normpath(os.path.join(tmp, os.path.expanduser(w.replace(work, tmp))))
        inside = lambda path: path.startswith(tmp + os.sep)
        n = dict(runs=0, first=0, now=0)
        tot["sessions"] += 1
        for line in open(p, encoding="utf-8"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            msg = e.get("message") if isinstance(e, dict) else None
            for c in (msg.get("content") if isinstance(msg, dict) and isinstance(msg.get("content"), list) else []):
                if not isinstance(c, dict) or c.get("type") != "tool_use":
                    continue
                inp = c.get("input") or {}
                if c.get("name") == "Write" and isinstance(inp.get("file_path"), str) and inside(at(inp["file_path"])):
                    put(at(inp["file_path"]), str(inp.get("content", "")))
                elif c.get("name") == "Edit" and isinstance(inp.get("file_path"), str) and os.path.isfile(at(inp["file_path"])) and inside(at(inp["file_path"])):
                    old = open(at(inp["file_path"]), encoding="utf-8").read()
                    put(at(inp["file_path"]), old.replace(str(inp.get("old_string", "")), str(inp.get("new_string", "")), -1 if inp.get("replace_all") else 1))
                elif c.get("name") == "Bash":
                    cmd = str(inp.get("command") or "").replace(work, tmp)
                    mask = K._hook_mask(cmd)
                    for m in K._HOOK_PY.finditer(cmd):
                        if mask[m.start("py")]:
                            where = "runs" if inside(at(K._hook_word(m.group("script")))) else "elsewhere"
                            tot[where] += 1
                            n["runs"] += where == "runs"
                    for key in ("first", "now"):
                        k = rewrites(cmd, tmp, key == "now")
                        tot[key] += k
                        n[key] += k
                    tot["dash_c"] += sum(1 for m in DASH_C.finditer(cmd) if mask[m.end() - 1])
                    tot["stdin"] += len(STDIN.findall(cmd))
                    for m in HERE.finditer(cmd):  # what the command leaves behind, for the commands after it
                        f = m.group("f1") or m.group("f2")
                        if f and inside(at(f)):
                            put(at(f), m.group("body") + "\n")
                    for m in COPY.finditer(cmd):
                        if inside(at(m.group("dst"))):
                            src = at(m.group("src"))
                            put(at(m.group("dst")), open(src, encoding="utf-8").read() if os.path.isfile(src) and inside(src) else "x = 1\n")
        tot["s_first"] += bool(n["first"])
        tot["s_now"] += bool(n["now"])
        tot["s_none"] += not n["runs"]
        shutil.rmtree(tmp, ignore_errors=True)
print("%d sessions without the skill" % tot["sessions"])
print("  python script.py at command position: %d runs of a script in the working folder (%d sessions ran none), %d of a script kept elsewhere"
      % (tot["runs"], tot["s_none"], tot["elsewhere"]))
print("  the hook as first built: %d of %d runs recorded, in %d of %d sessions"
      % (tot["first"], tot["runs"], tot["s_first"], tot["sessions"]))
print("  the hook now: %d of %d runs recorded, in %d of %d sessions"
      % (tot["now"], tot["runs"], tot["s_now"], tot["sessions"]))
print("  one-off code, not a script, never recorded: python -c %d, python on standard input %d" % (tot["dash_c"], tot["stdin"]))

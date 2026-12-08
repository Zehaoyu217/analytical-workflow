"""Replay a recorded session's own tool calls in a fresh folder, once as typed and once through the hook.
python replay.py WF_PY RUN_DIR OUT_DIR      (RUN_DIR holds transcript.jsonl and work/; OUT_DIR must not exist)

No agent runs. The session's Write and Edit calls are applied and its Bash commands are run by the shell, in order, in
two copies of the task's data: `typed` runs every command as the agent wrote it, `hooked` gives each command to
`wf hook` first, as Claude Code does, and runs what the hook answers. For each command: whether the hook changed it,
and whether exit status, stdout and stderr are the same in the two copies. Then the record the hooked copy holds.
Paths of the recorded folder and of /tmp are turned into paths under OUT_DIR, so nothing outside it is written."""
import json
import os
import re
import shutil
import subprocess
import sys

wf_py, run, out = (os.path.abspath(p) for p in sys.argv[1:4])
work = os.path.join(run, "work")
env = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE") or k.startswith("ANTHROPIC_"))}
calls = []
for line in open(os.path.join(run, "transcript.jsonl"), encoding="utf-8"):
    try:
        e = json.loads(line)
    except ValueError:
        continue
    msg = e.get("message") if isinstance(e, dict) else None
    for c in (msg.get("content") if isinstance(msg, dict) and isinstance(msg.get("content"), list) else []):
        if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in ("Bash", "Write", "Edit"):
            calls.append((c["name"], c.get("input") or {}))


def play(kind):
    top = os.path.join(out, kind)
    new, tmp = os.path.join(top, "work"), os.path.join(top, "tmp")
    os.makedirs(new)
    os.makedirs(tmp)
    for name in sorted(os.listdir(work)):  # the task's data: what the session did not write
        if name.endswith((".csv", ".tsv", ".parquet")):
            shutil.copy2(os.path.join(work, name), os.path.join(new, name))
    here = lambda s: re.sub(r"(?<![\w/.])/tmp/", tmp + "/", str(s).replace(work, new))
    got = []
    for name, inp in calls:
        if name == "Write":
            with open(here(inp["file_path"]), "w", encoding="utf-8") as f:
                f.write(str(inp.get("content", "")))
        elif name == "Edit":
            p = here(inp["file_path"])
            old = open(p, encoding="utf-8").read()
            with open(p, "w", encoding="utf-8") as f:
                f.write(old.replace(str(inp.get("old_string", "")), str(inp.get("new_string", "")), -1 if inp.get("replace_all") else 1))
        else:
            cmd, changed = here(inp.get("command", "")), False
            if kind == "hooked":
                ev = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": new, "tool_input": dict(inp, command=cmd)}
                h = subprocess.run([sys.executable, wf_py, "hook"], input=json.dumps(ev), cwd=new, env=env, text=True, capture_output=True, timeout=120)
                if h.stdout.strip():
                    cmd, changed = json.loads(h.stdout)["hookSpecificOutput"]["updatedInput"]["command"], True
            r = subprocess.run(["/bin/zsh", "-c", cmd], cwd=new, env=env, text=True, capture_output=True, timeout=900, stdin=subprocess.DEVNULL)
            got.append((str(inp.get("command", "")), changed, r.returncode, r.stdout.replace(top, "TOP"), r.stderr.replace(top, "TOP")))
    return new, got


(_, typed), (hooked_dir, hooked) = play("typed"), play("hooked")
print("== %s: %d Bash commands" % (os.path.basename(run.rstrip(os.sep)), len(typed)))
same = 0
for (cmd, _, rc1, o1, e1), (_, changed, rc2, o2, e2) in zip(typed, hooked):
    eq = (rc1, o1, e1) == (rc2, o2, e2)
    same += eq
    print("  %-9s exit %d  %-9s %s" % ("rewritten" if changed else "as typed", rc2, "same" if eq else "DIFFERS", cmd.replace("\n", " \\n ")[:110]))
    if not eq:
        for a, b in ((o1, o2), (e1, e2)):
            la, lb = a.splitlines(), b.splitlines()
            for x in [l for l in lb if l not in la][:4]:
                print("              only hooked: %s" % x[:150])
            for x in [l for l in la if l not in lb][:4]:
                print("              only typed:  %s" % x[:150])
print("  %d of %d commands gave the same exit status, stdout and stderr in both copies" % (same, len(typed)))
ledger = os.path.join(hooked_dir, ".wf", "ledger.jsonl")
runs = {}
if os.path.exists(ledger):
    for line in open(ledger, encoding="utf-8"):
        e = json.loads(line)
        if e.get("t") == "run_start":
            runs[e.get("script")] = runs.get(e.get("script"), 0) + 1
print("  record: %s" % (", ".join("%s %d runs" % kv for kv in sorted(runs.items())) or "none"))
if runs:
    b = subprocess.run([sys.executable, wf_py, "brief", sorted(runs)[0]], cwd=hooked_dir, env=env, text=True, capture_output=True, timeout=120)
    for line in b.stdout.splitlines()[1:7]:
        print("    | " + line[:170])

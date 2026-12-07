#!/usr/bin/env python3
"""Check a skill folder against the skills library rules: a local stand-in.

The skills library's own check_skills.py is not available in this repository, so this script checks the rules the
build plan relies on (plan section 0, "Constraints assumed here"). When the library's checker is at hand, it is the
authority; run it too.

    python tools/check_skills.py skills/wf [more skill folders] [--body-cap N]

Checks, one line per finding, exit 1 when there is any:

- SKILL.md exists and starts with YAML frontmatter holding `name` and `description`.
- `name` equals the folder name, is lowercase words joined by hyphens, and has at most 64 characters.
- `description` is non-empty, at most 1,024 characters, and says what the skill does and when to use it.
- The body (after the frontmatter) is under 500 lines, and under --body-cap when given. The plan names an R9 body
  cap without stating a number, so 500 is the default.
- Every relative link in a Markdown file, and every file under reference/ named in backticks, exists.
- No file holds an absolute home-directory path or an email address.
- No file is over 1 MB, except wf.py.

Standard library only.
"""
import argparse, os, re, sys

MAX_BODY = 500
MAX_BYTES = 1024 * 1024
BIG_OK = {"wf.py"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
HOME_RE = re.compile(r"(?<![\w.])(/(?:Users|home)/[^/\s`'\"]+|[A-Za-z]:\\(?:Users)\\[^\\\s`'\"]+)")
EMAIL_RE = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
TICK_REF_RE = re.compile(r"`(reference/[^`\s]+)`")
WHEN_RE = re.compile(r"\b(use (it )?(for|when|whenever|to)|when|whenever)\b", re.I)


def frontmatter(text):
    """(fields, body, error). A small YAML subset: `key: value` lines, quoted values, and indented continuations."""
    if not text.startswith("---\n"):
        return None, text, "SKILL.md does not start with YAML frontmatter (a line `---`)"
    end = text.find("\n---\n", 4)
    if end < 0:
        if text.endswith("\n---"):
            end = len(text) - 4
        else:
            return None, text, "the frontmatter is not closed by a line `---`"
    head, body = text[4:end], text[end + 5:]
    fields, key = {}, None
    for line in head.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m and not line[0].isspace():
            key, val = m.group(1), m.group(2).strip()
            if val in ("|", ">", "|-", ">-"):
                val = ""
            elif len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            fields[key] = val
        elif key is not None and line[:1].isspace():
            fields[key] = (fields[key] + " " + line.strip()).strip()
        else:
            return None, body, "frontmatter line does not parse: %s" % line[:80]
    return fields, body, None


def text_files(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x != "__pycache__")
        for f in sorted(files):
            yield os.path.join(d, f)


def check(folder, body_cap=None):
    """Findings for one skill folder, as `path: problem` strings."""
    out = []
    folder = os.path.normpath(folder)
    rel = lambda p: os.path.relpath(p, os.path.dirname(folder) or ".")
    skill = os.path.join(folder, "SKILL.md")
    if not os.path.isfile(skill):
        return ["%s: SKILL.md is missing" % folder]
    with open(skill, encoding="utf-8") as f:
        text = f.read()
    fields, body, err = frontmatter(text)
    if err:
        out.append("%s: %s" % (rel(skill), err))
    if fields is not None:
        name, desc = fields.get("name", ""), fields.get("description", "")
        want = os.path.basename(os.path.abspath(folder))
        if not name:
            out.append("%s: frontmatter has no name" % rel(skill))
        else:
            if name != want:
                out.append("%s: name %r is not the folder name %r" % (rel(skill), name, want))
            if not NAME_RE.match(name):
                out.append("%s: name %r is not lowercase words joined by hyphens" % (rel(skill), name))
            if len(name) > 64:
                out.append("%s: name has %d characters, more than 64" % (rel(skill), len(name)))
        if not desc:
            out.append("%s: frontmatter has no description" % rel(skill))
        else:
            if len(desc) > 1024:
                out.append("%s: description has %d characters, more than 1,024" % (rel(skill), len(desc)))
            if not WHEN_RE.search(desc):
                out.append("%s: description does not say when to use the skill (no 'Use for', 'Use when' or 'when')"
                           % rel(skill))
            if len(desc.split()) < 8:
                out.append("%s: description is too short to say what the skill does" % rel(skill))
        n = len(body.rstrip("\n").split("\n")) if body.strip() else 0
        for cap, why in ((MAX_BODY, "the library limit"), (body_cap, "--body-cap")):
            if cap and n >= cap:
                out.append("%s: body has %d lines; it must be under %d (%s)" % (rel(skill), n, cap, why))
    for p in text_files(folder):
        size = os.path.getsize(p)
        if size > MAX_BYTES and os.path.basename(p) not in BIG_OK:
            out.append("%s: %s bytes, over 1 MB" % (rel(p), format(size, ",")))
        try:
            with open(p, encoding="utf-8") as f:
                t = f.read()
        except (UnicodeDecodeError, OSError):
            continue
        for i, line in enumerate(t.split("\n"), 1):
            for m in HOME_RE.finditer(line):
                out.append("%s:%d: absolute home-directory path %s" % (rel(p), i, m.group(0)))
            for m in EMAIL_RE.finditer(line):
                out.append("%s:%d: email address %s" % (rel(p), i, m.group(0)))
        if not p.endswith(".md"):
            continue
        for i, line in enumerate(t.split("\n"), 1):
            for m in LINK_RE.finditer(line):
                target = m.group(1)
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
                    continue  # a URL, a mailto or an anchor in the same file
                path = target.split("#", 1)[0]
                if path.startswith("/"):
                    out.append("%s:%d: link %s is absolute; use a path relative to the file" % (rel(p), i, target))
                elif path and not os.path.exists(os.path.join(os.path.dirname(p), path)):
                    out.append("%s:%d: link %s points to a missing file" % (rel(p), i, target))
            for m in TICK_REF_RE.finditer(line):
                if not os.path.exists(os.path.join(folder, m.group(1).rstrip("/.,:;"))):
                    out.append("%s:%d: `%s` names a missing file" % (rel(p), i, m.group(1)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="check skill folders against the skills library rules (local stand-in)")
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--body-cap", type=int, default=None, help="a stricter limit on SKILL.md body lines")
    a = ap.parse_args(argv)
    findings = []
    for folder in a.folders:
        findings += check(folder, a.body_cap)
    for f in findings:
        print(f)
    print("check_skills: %d finding%s in %s" % (len(findings), "" if len(findings) == 1 else "s", ", ".join(a.folders)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

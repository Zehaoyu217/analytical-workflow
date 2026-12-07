"""Names every module shares: the version, the verbs, the error type, and the command registry.

Packaging contract (contracts/README.md): every module in wf/ imports its siblings only as
`from .module import a, b` (or `from . import module`) at the top level, and no two modules
define the same top-level name, so tools/package.py can concatenate them into one wf.py.
"""
import json

VERSION = "0.2.0.dev0"
VERBS = {"step", "decide", "check", "claim", "trials", "check_rows", "check_budget",
         "check_lineage", "check_confirmatory", "check_reviewed",
         "ref", "register_digester", "register_serializer"}   # build additions (contracts/README.md, API)
CONTROL_KW = {"name", "seed", "protect", "budget", "group"}


class WfError(Exception):
    pass


# ---------------------------------------------------------------- command registry
# A module adds a command with @command(name, help, arg(...), ...). The function takes the parsed
# arguments and returns an exit code. cli.main builds argparse from this table, in registration order.
COMMANDS = {}


def arg(*names, **kw):
    return (names, kw)


def command(name, help, *args):
    def deco(fn):
        COMMANDS[name] = {"help": help, "args": args, "fn": fn, "order": len(COMMANDS)}
        return fn
    return deco


def _parse_sets(items):
    """NAME=JSON pairs from --set into a dict. A value that is not JSON is taken as a string."""
    out = {}
    for it in items or []:
        k, _, v = it.partition("=")
        try:
            out[k] = json.loads(v)
        except Exception:
            out[k] = v
    return out


def tty(text, limit=200):
    """Untrusted text (names, details, error messages, cell titles) made safe for one terminal line.

    Every control character (Unicode category C: newline, carriage return, tab, ESC, format characters, lone
    surrogates) and every line or paragraph separator is written as a visible escape such as \\n or \\x1b, so no
    name can start a new line, forge a report line or move the cursor. Text longer than `limit` characters is
    cut and says how much was cut. Every command that prints a name or a detail goes through this."""
    import unicodedata
    s = text if isinstance(text, str) else str(text)
    out = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat[0] == "C" or cat in ("Zl", "Zp"):
            named = {"\n": "\\n", "\r": "\\r", "\t": "\\t"}.get(ch)
            out.append(named or ("\\x%02x" % ord(ch) if ord(ch) < 0x100 else "\\u%04x" % ord(ch)))
        else:
            out.append(ch)
    s = "".join(out)
    if limit and len(s) > limit:
        s = s[:limit] + "... (+%d characters)" % (len(s) - limit)
    return s

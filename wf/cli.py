"""Command line: `python -m wf <command> script.py ...`, or `python wf.py ...` for the single-file build."""
import argparse, os, sys, tempfile, time, traceback

from . import archify, brief, export, kernel, lite, monitor, query  # noqa: F401  importing a module registers its commands
from .base import COMMANDS, VERSION, WfError, tty


def _one_line(msg):
    """An error as one line on stderr (contracts section 12): no command prints a Python traceback."""
    try:
        sys.stdout.flush()
    except Exception:
        pass
    s = tty(msg, 400)
    sys.stderr.write((s if s.startswith("wf") else "wf: " + s) + "\n")


def main(argv=None):
    sys.modules.setdefault("wf", sys.modules[__name__])  # single-file build: `from wf import *` in a script finds this file
    for f in (sys.stdout, sys.stderr):  # a lone surrogate or an unencodable name prints escaped, never raises
        try:
            f.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(prog="wf", description="wf: run an analysis as a recorded, reproducible workflow")
    ap.add_argument("--version", action="version", version="wf " + VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, c in sorted(COMMANDS.items(), key=lambda kv: kv[1]["order"]):
        p = sub.add_parser(name, help=c["help"])
        for names, kw in c["args"]:
            p.add_argument(*names, **kw)
    argv, rest = sys.argv[1:] if argv is None else list(argv), []
    if argv[:1] == ["exec"] and "--" in argv:  # every word after `--` is the script's, wherever wf's own options stand
        i = argv.index("--")
        argv, rest = argv[:i], argv[i + 1:]
    own = argv[:2] == ["run", "--own"]
    if len(argv) >= 2 + own and argv[0] == "run" and not argv[1 + own].startswith("-"):
        a = argparse.Namespace(cmd="run", script=argv[1 + own], args=argv[2 + own:], own=own)  # every word after the script is the script's
    else:
        a = ap.parse_args(argv)
        if rest:
            a.args = list(a.args or []) + rest
    try:
        return COMMANDS[a.cmd]["fn"](a) or 0
    except WfError as ex:
        _one_line(str(ex))
        return 1
    except KeyboardInterrupt:
        _one_line("wf: interrupted")
        return 130
    except OSError as ex:
        _one_line("wf: %s%s" % (ex.strerror or ex, ": %s" % ex.filename if getattr(ex, "filename", None) else ""))
        return 1
    except (RecursionError, MemoryError) as ex:
        _one_line("wf: %s: the input nests too deeply or is too large" % type(ex).__name__)
        return 1
    except Exception as ex:  # a bug in wf: one line, and the traceback in a file beside the script
        return _crash(a, ex)


def _crash(a, ex):
    """An exception wf did not expect (contracts section 12): one line, and the traceback in .wf/crash-<UTC time>.txt
    beside the script, or in the temp directory when .wf cannot be written."""
    sc, tb, path = getattr(a, "script", None), traceback.format_exc(), "(nowhere: no folder could be written)"
    name = "crash-%s.txt" % time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    dirs = ([os.path.join(os.path.dirname(os.path.abspath(sc)), ".wf")] if isinstance(sc, str) else []) + [tempfile.gettempdir()]
    for d in dirs:
        try:
            with open(os.path.join(d, name), "w", encoding="utf-8", errors="backslashreplace") as f:
                f.write(tb)
            path = os.path.join(d, name)
            break
        except OSError:
            continue
    _one_line("wf: internal error (%s: %s); the traceback is in %s" % (type(ex).__name__, tty(ex, 160), path))
    return 1

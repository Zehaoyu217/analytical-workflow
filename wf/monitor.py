"""The monitor: one HTML file rebuilt from the ledger. The page reads the island and never writes to disk (I9, I11)."""
import json, os

from .base import arg, command
from .island import load_state
from .query import ask_samples

_TEMPLATE_INLINE = None  # the single-file build (tools/package.py) sets this to the template's text


def _template():
    if _TEMPLATE_INLINE is not None:
        return _TEMPLATE_INLINE
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "monitor.template.html"), encoding="utf-8") as f:
        return f.read()


def build_island(script_path):
    """The page's data island: the derived state plus ready query answers for the Ask view."""
    st = load_state(script_path)
    st["ask"] = ask_samples(st)
    return st


def render(island):
    """The monitor page for an island: the template with the island embedded as JSON.

    Every "<" in the JSON is written as \\u003c (gap 12). A "<" can only occur inside a JSON string, where the escape
    means the same character, so no name, note or output can close the script element or open a comment in it.
    """
    data = json.dumps(island, allow_nan=False, default=str, separators=(",", ":")).replace("<", "\\u003c")
    return _template().replace("/*WF_DATA*/{}", data, 1)


def view(script_path, out=None, live=False):
    """Rebuild monitor.html beside the script (or at out) from the ledger. Returns its path."""
    st = build_island(script_path)
    st["meta"]["live"] = bool(live)
    out = out or os.path.join(os.path.dirname(os.path.abspath(script_path)), "monitor.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(st))
    return out


@command("view", "rebuild the HTML monitor from the ledger", arg("script"))
def cmd_view(a):
    print(os.path.relpath(view(os.path.abspath(a.script)), os.getcwd()))
    return 0

"""Helpers shared by tasks.py, sessions.py, run.py and grade.py: number matching and ledger reading."""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TASK_DIR = os.path.join(HERE, "tasks")


# ---------------------------------------------------------------- numbers

def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def numbers_in(obj):
    """Every number among the leaves of a JSON value (bools excluded)."""
    out = []
    if is_num(obj):
        out.append(float(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            out += numbers_in(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            out += numbers_in(v)
    return out


NUM_RE = re.compile(r"(?<![A-Za-z_])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?")


def numbers_in_text(text):
    """Numbers printed in free text: 1,234.5 and -0.12 and 3e-05; a trailing % keeps the printed value."""
    out = []
    for m in NUM_RE.finditer(text or ""):
        s = m.group(0).replace(",", "")
        try:
            v = float(s)
        except ValueError:
            continue
        if math.isfinite(v):
            out.append(v)
    return out


def sig_digits(x):
    """Significant digits the value was written with (shortest repr; trailing zeros of an integer do not count)."""
    if x == 0:
        return 1
    s = repr(float(x)).lower()
    if "e" in s:
        mant = s.split("e")[0]
    else:
        mant = s
    mant = mant.lstrip("-+")
    if mant.endswith(".0"):
        mant = mant[:-2]
        digits = mant.lstrip("0").rstrip("0")
        return max(1, len(digits))
    digits = mant.replace(".", "").lstrip("0")
    return max(1, len(digits))


def close_sig(x, y, sig=4):
    """x (as written) and y agree to min(sig, digits x was written with) significant digits."""
    if x == 0 or y == 0:
        return abs(x - y) < 1e-9
    if float(x).is_integer():  # a whole number must match to the unit: 400 is not 412
        return abs(x - y) <= 0.5
    s = min(sig, sig_digits(x))
    tol = 0.5 * 10 ** (math.floor(math.log10(abs(x))) - s + 1)
    return abs(x - y) <= tol * (1 + 1e-9)


def found_among(x, pool, sig=4, scales=(1.0, 100.0, 0.01)):
    """x matches some number of the pool at `sig` significant digits, the pool value possibly scaled (fraction vs
    percent). A whole number only matches unscaled."""
    if float(x) == int(x):
        scales = (1.0,)
    for y in pool:
        for k in scales:
            if close_sig(x, y * k, sig):
                return True
    return False


# ---------------------------------------------------------------- ledger

def read_ledger(folder):
    p = os.path.join(folder, ".wf", "ledger.jsonl")
    if not os.path.exists(p):
        return []
    ev = []
    with open(p) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    ev.append(json.loads(line))
                except ValueError:
                    pass
    return ev


def digest_by_key(ev):
    """key -> digest of the event that computed it (steps, decisions, counts)."""
    out = {}
    for e in ev:
        if e.get("t") in ("step", "decide", "count") and "digest" in e and e.get("key"):
            out[e["key"]] = e["digest"]
    return out


def last_run(ev):
    runs = [e["run"] for e in ev if e.get("t") == "run_end"]
    return max(runs) if runs else None


def ok_runs(ev):
    return [e["run"] for e in ev if e.get("t") == "run_end" and e.get("status") == "ok"]


def current_keys(ev):
    """Keys of the steps, decisions and counts the latest run produced or reused."""
    r = last_run(ev)
    return [e["key"] for e in ev if e.get("run") == r and e.get("t") in ("step", "decide", "count", "verify") and e.get("key")]


def digest_values(d):
    """The numbers of a digest: a record's value, a table's column statistics and head rows."""
    if not isinstance(d, dict):
        return numbers_in(d)
    if d.get("type") == "record":
        return numbers_in(d.get("value"))
    if d.get("type") == "table":
        vals = [d.get("rows"), d.get("cols")]
        for c in d.get("columns", []):
            vals += [c.get(k) for k in ("min", "max", "mean")]
        vals = [v for v in vals if is_num(v)]
        return vals + numbers_in(d.get("head", []))
    return numbers_in(d)


def current_numbers(ev):
    """Numbers of the latest run's result digests plus the numbers printed in its claims."""
    dig = digest_by_key(ev)
    pool = []
    for k in set(current_keys(ev)):
        if k in dig:
            pool += digest_values(dig[k])
    claims = {}
    for e in ev:
        if e.get("t") == "claim":
            claims[e.get("name")] = e
    for c in claims.values():
        pool += numbers_in_text(c.get("text", ""))
    return pool


def path_get(obj, path):
    for part in str(path).split("."):
        if isinstance(obj, dict):
            obj = obj.get(part)
        elif isinstance(obj, list):
            try:
                obj = obj[int(part)]
            except (ValueError, IndexError):
                return None
        else:
            return None
    return obj


def claim_number(ev, claim, path):
    """The full-precision value behind one field a claim cites, and the text it was printed as."""
    dig = digest_by_key(ev)
    last = None
    for e in ev:
        if e.get("t") == "claim" and e.get("name") == claim:
            last = e
    if last is None:
        raise KeyError("no claim " + claim)
    for p in last.get("parts", []):
        if p.get("path") == path and p.get("key") in dig:
            d = dig[p["key"]]
            v = path_get(d.get("value") if d.get("type") == "record" else d, path)
            return v, p.get("t")
    raise KeyError("claim %s cites no %s" % (claim, path))


def decision_value(ev, name):
    v = None
    for e in ev:
        if e.get("t") == "decide" and e.get("name") == name and "value" in e:
            v = e["value"]
    return v


def count_value(ev, group):
    v = None
    for e in ev:
        if e.get("t") == "count" and e.get("group") == group and "value" in e:
            v = (e.get("value") or {}).get("k")
    return v


def fix_run(ev):
    """(check name, run of the first failure, first later run where it passed) for every blocking check that failed and was fixed."""
    out = []
    names = []
    for e in ev:
        if e.get("t") == "check" and e.get("blocking") and e.get("ok") is False and e["name"] not in names:
            names.append(e["name"])
    for n in names:
        first_fail = min(e["run"] for e in ev if e.get("t") == "check" and e["name"] == n and e.get("ok") is False)
        passes = [e["run"] for e in ev if e.get("t") == "check" and e["name"] == n and e.get("ok") is True and e["run"] > first_fail]
        out.append((n, first_fail, min(passes) if passes else None))
    return out


def flagged_checks(ev):
    """Names of the checks that fail in the latest run and do not block."""
    r = last_run(ev)
    return sorted({e["name"] for e in ev if e.get("t") == "check" and e.get("run") == r and e.get("ok") is False and not e.get("blocking")})


def failing_blocking(ev):
    r = last_run(ev)
    return sorted({e["name"] for e in ev if e.get("t") == "check" and e.get("run") == r and e.get("ok") is False and e.get("blocking")})

"""The notebook shim: the verbs as plain calls, so an exported notebook runs with no agent and without wf (I12).

It is the WF-CORE block of core.py (hashing, digests, seeds, claim rendering, and the digester and serializer
registries) followed by SHIM_TAIL. The island carries it as export.shim, so the page and the CLI paste the same text.
"""
from .core import chash


def _core_src():
    """The WF-CORE block, read from whichever file defines chash: wf/core.py, or the single-file wf.py."""
    with open(chash.__code__.co_filename, encoding="utf-8") as f:
        src = f.read()
    a, b = src.index("# ==== WF-CORE-BEGIN ===="), src.index("# ==== WF-CORE-END ====")
    return src[a:b].split("\n", 1)[1].rstrip() + "\n"


SHIM_TAIL = r'''
# ---- notebook shim: the verbs as plain calls, each result compared with the recorded run ----
# register_digester and register_serializer come with the shared code above, so results are hashed and described
# the way the recorded run did it.
globals().setdefault("__file__", os.path.join(os.getcwd(), "analysis.py"))  # wf gives a script its path: here, this folder
_WF = {"expected": {}, "frozen": {}, "overrides": {}, "n": {}, "log": [], "claims": [], "checks": [], "used": {},
       "taken": set()}


def _uniq(kind, name):
    # the name the kernel records a check or claim under: its own the first time, then name#2, name#3, ...
    name = str(name)
    if kind == "check" and not name.strip():
        name = "check"
    k = _WF["used"].get((kind, name), 0)
    while True:
        k += 1
        cand = name if k == 1 else "%s#%d" % (name, k)
        if (kind, cand) not in _WF["taken"]:
            break
    _WF["used"][(kind, name)] = k
    _WF["taken"].add((kind, cand))
    return cand


class Handle:
    def __init__(self, name, value, kind="step", dg=None, out=None):
        self.name, self.kind, self._v = name, kind, value
        self.digest = digest(value) if dg is None else dg
        self.out = chash(value) if out is None else out
        self.key, self.protected = None, None

    @property
    def value(self):
        return self._v if self.kind == "ref" else copy.deepcopy(self._v)

    @property
    def d(self):
        return view_of(self.digest)

    def __repr__(self):
        return "<%s %s>" % (self.kind, self.name)


def step(fn, /, *args, name=None, seed=None, protect=False, budget=1, group=None, **params):
    own = own_words(fn, len(args), {k: v for k, v in (("name", None if name in (None, "") else str(name)), ("seed", seed))
                                    if v is not None})
    name = name or getattr(fn, "__name__", "step")
    i = _WF["n"].get(name, 0)
    _WF["n"][name] = i + 1
    exp = _WF["expected"].get(name, [])
    e = exp[i] if i < len(exp) else None
    vals = [a.value if isinstance(a, Handle) else copy.deepcopy(a) for a in args]
    kv = {k: (v.value if isinstance(v, Handle) else copy.deepcopy(v)) for k, v in params.items()}
    kv.update(own)  # a word the function itself takes reaches it too, as in the kernel
    if seed is None:  # the seed the recorded run used; only a step it did not record falls back to name and position
        seed = e["seed"] if e and e.get("seed") is not None else seed_for(name, e["occ"] if e else i)
    if wants_seed(fn, len(args), kv):  # a required seed parameter gets the step's seed, as in the kernel
        kv["seed"] = seed
    seed_all(seed)
    h = Handle(name, fn(*vals, **kv))
    status = "not in the recorded run" if e is None else verdict(h.out, h.digest, e["out"], e["digest"])
    if status == "summary matches only":
        status += " (not a full check)"
    _WF["log"].append({"name": name, "occ": e["occ"] if e else i, "out": h.out, "status": status})
    return h


def ref(location, fingerprint=None, name=None):
    # data by reference: .value is the location, and the step opens the data itself
    loc = str(location)
    fpv = str(file_fingerprint(loc) if fingerprint is None else fingerprint(loc) if callable(fingerprint) else fingerprint)
    return Handle(name or loc, loc, "ref", {"type": "ref", "location": _j(loc), "fingerprint": _j(fpv)}, chash([loc, fpv]))


def decide(name, value, why="", evidence=()):
    value = json.loads(json.dumps(value))  # what the ledger records, as the kernel's decide passes it
    base = _WF["frozen"].get("overrides") or {}  # the recorded run's own overrides: the baseline
    if name in _WF["overrides"]:  # an integral number takes the type of the script's own value, as in the kernel
        value = override_like(value, _WF["overrides"][name])
        print("decision %s overridden -> %r" % (name, value))
    elif name in base:
        value = override_like(value, base[name])
        print("decision %s -> %r, as the recorded run overrode it" % (name, value))
    return Handle(name, value, "decision")


def trials(group):
    return Handle("trials:" + group, _WF["frozen"].get("trials", {}).get(group, {"k": None, "group": group}), "count")


def check(name, on, pred, *, blocking=False, kind="contract", note=""):
    name = _uniq("check", name)
    hs = list(on) if isinstance(on, (list, tuple)) else [on]
    try:
        r = pred(*[h.d for h in hs])
        ok, detail = (bool(r[0]), str(r[1])) if isinstance(r, tuple) else (bool(r), "")
    except Exception as ex:
        ok, detail = False, pred_error(ex, [h.d for h in hs])
    _WF["checks"].append((name, ok, detail, blocking))
    return ok


def check_rows(name, child, parent, blocking=False, **kw):
    # as in the kernel: two results without a row count are a failed check, not an error
    name = _uniq("check", name)
    try:
        c, p = child.d["rows"], parent.d["rows"]
        ok, detail = c == p, "%s rows out, %s rows in" % (format(c, ","), format(p, ","))
    except Exception:
        ok, detail = False, "check_rows compares two tables, and %s and %s do not both have a row count" % (
            getattr(child, "name", "?"), getattr(parent, "name", "?"))
    _WF["checks"].append((name, ok, detail, blocking))
    return ok


def _recorded(name, *a, blocking=False, **kw):
    """Order, lineage, budget and review are facts about the ledger. A notebook can only carry them as recorded."""
    name = _uniq("check", name)  # a repeated check is recorded as name#2, name#3, ... and looked up so
    r = _WF["frozen"].get("checks", {}).get(name)
    if _WF["overrides"]:
        _WF["checks"].append((name, None, "recorded for the original decisions; it does not carry over to an override", blocking))
        return False
    _WF["checks"].append((name, bool(r and r["ok"]), "recorded in the ledger: " + str((r or {}).get("detail") or "no record"), blocking))
    return bool(r and r["ok"])


check_budget = check_lineage = check_confirmatory = check_reviewed = _recorded


def claim(name, template, primary=None, kind="finding", **results):
    plain = plain_values(results)  # text and numbers are typed into the sentence, as in the kernel
    text, _ = render_claim(type_in(template, plain), {a: h.d for a, h in results.items() if a not in plain})
    _WF["claims"].append((_uniq("claim", name), text))
    return text


def _what_if():
    print("What-if run: overrides are active (%s). Results downstream of them are expected to differ," % ", ".join(_WF["overrides"]))
    print("and everything downstream is exploratory: the choice was changed after the recorded results existed.")


def wf_report():
    log = _WF["log"]
    same = sum(1 for r in log if r["status"] in ("identical", "equal within tolerance"))
    print("Reproduction report")
    for r in log:
        print("  %-22s %s" % (r["name"], r["status"]))
    print("%d of %d results match the recorded run." % (same, len(log)))
    if _WF["overrides"]:
        _what_if()
    if _WF["checks"]:
        print("Checks")
        for name, ok, detail, blocking in _WF["checks"]:
            print("  %-4s %-28s %s" % ("n/a" if ok is None else "pass" if ok else "FAIL" if blocking else "flag", name, detail))
    if _WF["claims"]:
        if _WF["overrides"] and _WF["checks"]:  # again, directly above the claims: their wording is the recorded run's
            _what_if()
        print("Claims")
        for name, text in _WF["claims"]:
            print("  %s: %s" % (name, text))
    return {"results": len(log), "matching": same}
'''


def shim_source():
    return ("# wf notebook shim. It turns step / decide / check / claim into plain function calls,\n"
            "# so this notebook runs with no agent and without wf installed.\n" + _core_src() + SHIM_TAIL)

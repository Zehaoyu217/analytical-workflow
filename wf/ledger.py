"""The ledger: the append-only event log .wf/ledger.jsonl, its in-memory indexes, and the writer lock (I1, I2).

The indexes are updated per event as the ledger is read or written, so no verb rescans the ledger (gap 7).
Membership (contracts/README.md section 5) lives here because the kernel keeps it incrementally to write
run_end.left; derive() runs the same class over the events it is given.
"""
import json, os, time

from .base import WfError


class _Membership:
    """Which recorded things are current, as the ledger is read in order (contracts/README.md, "Membership").

    Every step, decision, count, ref, check and claim fills a slot: (step, name, occurrence), (decision, name),
    (count, group), (ref, name, occurrence), (check, name), (claim, name). The latest thing recorded in a slot is
    in it. When a run ends ok, every slot that run did not touch is emptied: that part of the script is gone. A run
    that fails, or has not ended yet, empties nothing, so the parts of the script it never reached keep their value.
    A member is current. A node that leaves its last slot gets superseded_by = what took the slot, or None.
    alive lists the closed ledger intervals [from_seq, to_seq] (to_seq None: still current) where it is current.
    gone holds what left since the latest run_start (the kernel writes it as run_end.left). No slot is kept for a
    skipped look cell: a look cell whose last execution recorded anything is never skipped.
    """

    def __init__(self):
        self.slot_of, self.n, self.run_slots = {}, {}, set()
        self.alive, self.sup, self.gone = {}, {}, set()

    def _join(self, key, seq):
        self.n[key] = self.n.get(key, 0) + 1
        if self.n[key] == 1:
            self.alive.setdefault(key, []).append([seq, None])
            self.sup.pop(key, None)

    def _leave(self, key, seq, by):
        self.n[key] -= 1
        if self.n[key] == 0:
            self.alive[key][-1][1] = seq - 1
            self.sup[key] = by
            self.gone.add(key)

    def fill(self, slot, key, seq):
        self.run_slots.add(slot)
        old = self.slot_of.get(slot)
        if old == key:
            return
        self.slot_of[slot] = key
        self._join(key, seq)
        if old is not None:
            self._leave(old, seq, key)

    def run_start(self):
        self.run_slots = set()
        self.gone = set()

    def run_end(self, ok, seq):
        if ok:
            for slot in [s for s in self.slot_of if s not in self.run_slots]:
                self._leave(self.slot_of.pop(slot), seq, None)

    def current(self, key):
        return self.n.get(key, 0) > 0

    def leaving(self, ok):
        """What run_end(ok) would leave behind: node key -> what took its slot, or None (run_end.left)."""
        out = {k: self.sup.get(k) for k in self.gone if not self.current(k)}
        if ok:
            emptied = {}
            for slot, k in self.slot_of.items():
                if slot not in self.run_slots:
                    emptied[k] = emptied.get(k, 0) + 1
            out.update({k: None for k, c in emptied.items() if self.n.get(k, 0) == c})
        return {k: v for k, v in out.items() if not k.startswith(("check:", "claim:"))}


NO_RESULT = "0" * 32   # the key a check is recorded on when `on` holds no recorded result; no node has it
CHECK_KINDS = ("contract", "order", "lineage", "count", "review")
CLAIM_KINDS = ("finding", "lesson", "caveat")
_EV_REQ = {"run_end": ("status",), "cell": ("i", "sha", "status"), "step": ("key", "name"), "verify": ("key", "name", "ok"),
           "decide": ("key", "name"), "count": ("key", "name"), "ref": ("key", "name"), "check": ("name",),
           "claim": ("name",), "review": ("key", "verdict"), "peek": ("key",)}


# The type every field must have when present (A3): an event with a field of another type is skipped, listed in
# derive's integrity, and refused by submit and --strict. "strs" is a list of text, "left" run_end.left's
# {key: key or null}, "num" an int or float, "int" an int that is not a bool.
_EV_TYPES = {
    "run_start": {"script": str, "script_sha": str, "n_cells": "int", "overrides": dict, "cold": bool, "env": dict,
                  "observed": bool},
    "run_end": {"blocked": "strs", "left": "left", "packages": dict, "notes": dict},
    "cell": {"i": "int", "sha": str, "title": str, "kind": str, "status": str, "error": str, "stdout": str,
             "dur_ms": "num", "binds": dict, "lkey": str, "cached": bool, "warnings": "strs"},
    "step": {"occ": "int", "fn": str, "src": str, "fp": dict, "params": dict, "seed": "int", "dur_ms": "num",
             "stdout": str, "group": str, "protected": dict, "status": str, "out": str, "digest": dict, "error": str,
             "var": str, "ser": str, "warnings": "strs", "cached": bool, "obs": dict},
    "verify": {"occ": "int", "ok": bool, "exact": bool, "verdict": str, "out": str, "expected": str, "dur_ms": "num"},
    "decide": {"why": str, "evidence": "strs", "revises": str, "overridden": bool, "digest": dict, "out": str,
               "cached": bool},
    "count": {"group": str, "value": dict, "keys": "strs", "digest": dict, "out": str, "cached": bool},
    "ref": {"occ": "int", "location": str, "fingerprint": str, "digest": dict, "out": str, "cached": bool},
    "check": {"ok": bool, "blocking": bool, "src": str, "detail": str, "note": str, "args": dict, "cached": bool},
    "claim": {"warnings": "strs", "cached": bool},
    "review": {"verdict": str, "by": str, "note": str},
    "peek": {},
    "repair": {"dropped_bytes": "int", "dropped": str},
}
# Every event type, in the order of the table in plan 4.3. This is the one list: the keys of the table above, so a
# type cannot be added without saying what its fields hold. `wf log --kind` checks against it and prints it (S69).
EVENT_TYPES = tuple(_EV_TYPES)


def _typed(v, want):
    if want == "int":
        return isinstance(v, int) and not isinstance(v, bool)
    if want == "num":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if want == "strs":
        return isinstance(v, list) and all(isinstance(x, str) for x in v)
    if want == "left":
        return isinstance(v, dict) and all(isinstance(x, str) or x is None for x in v.values())
    return isinstance(v, want)


def _sane(e):
    """(event, problem): what the readers may rely on. A well-formed event comes back as it is. One that an older
    build or a bad call wrote (a name that is not text, a check on no result, an unknown kind) comes back normalised,
    with a note; one that cannot be read at all, or has a field of the wrong type (a check whose ok is not true or
    false, a step ok without a digest), comes back as None, with the reason. No reader ever sees the rest."""
    if not isinstance(e, dict) or not isinstance(e.get("seq"), int) or not isinstance(e.get("t"), str) \
            or not isinstance(e.get("run"), int) or isinstance(e.get("seq"), bool) or isinstance(e.get("run"), bool):
        return None, "a line that is not a ledger event (it needs integer seq and run, and a type t): %s" % str(e)[:80]
    t = e["t"]
    for f in _EV_REQ.get(t, ()):
        if f not in e:
            return None, "event %d (%s) has no %s, so it is skipped" % (e["seq"], t, f)
    if "key" in e and not isinstance(e["key"], str):
        return None, "event %d (%s) has a key that is not text, so it is skipped" % (e["seq"], t)
    bad = [f for f, want in _EV_TYPES.get(t, {}).items() if e.get(f) is not None and not _typed(e[f], want)]
    if t == "step" and e.get("status") == "ok" and not e.get("cached") and not all(
            isinstance(e.get(f), w) for f, w in (("digest", dict), ("out", str))):
        bad += [f for f, w in (("digest", dict), ("out", str)) if not isinstance(e.get(f), w) and f not in bad]
    if t in ("check", "verify") and not isinstance(e.get("ok"), bool) and "ok" not in bad:
        bad.append("ok")
    if bad:
        return None, "event %d (%s) has %s of the wrong type, so it is skipped" % (e["seq"], t, ", ".join(sorted(bad)))
    fix = {}
    if not isinstance(e.get("ts"), (int, float)):
        fix["ts"] = 0
    if "name" in e and not isinstance(e["name"], str):
        fix["name"] = str(e["name"])
    if t == "step" and not e.get("cached"):
        ins = e.get("inputs")
        if not isinstance(ins, list) or not all(isinstance(i, dict) and isinstance(i.get("key"), str) for i in ins):
            fix["inputs"] = [{"key": i["key"], "arg": str(i.get("arg", ""))} for i in (ins if isinstance(ins, list) else [])
                             if isinstance(i, dict) and isinstance(i.get("key"), str)]
    elif t == "check":
        on = e.get("on")
        if not isinstance(on, list) or not on or not all(isinstance(k, str) for k in on):
            fix["on"] = [k for k in (on if isinstance(on, list) else []) if isinstance(k, str)] or [NO_RESULT]
        if e.get("kind") not in CHECK_KINDS:
            fix["kind"] = "contract"
        if not isinstance(e.get("blocking"), bool):  # missing or null: not blocking
            fix["blocking"] = False
        if not isinstance(e.get("ident"), str):
            fix["ident"] = "check:" + str(e.get("name"))
    elif t == "claim":
        if e.get("kind", "finding") not in CLAIM_KINDS:
            fix["kind"] = "finding"
        for f in ("template", "text"):
            if not isinstance(e.get(f), str):
                fix[f] = str(e.get(f, ""))
        if not isinstance(e.get("parts"), list) or not all(isinstance(p, dict) for p in e["parts"]):
            fix["parts"] = [p for p in (e.get("parts") if isinstance(e.get("parts"), list) else []) if isinstance(p, dict)]
        if not isinstance(e.get("evidence"), list) or not all(isinstance(k, str) for k in e["evidence"]):
            fix["evidence"] = [k for k in (e.get("evidence") if isinstance(e.get("evidence"), list) else []) if isinstance(k, str)]
        if e.get("primary") is not None and not isinstance(e.get("primary"), str):
            fix["primary"] = None
        if not isinstance(e.get("ident"), str):
            fix["ident"] = "claim:" + str(e.get("name"))
    elif t == "run_end":
        if e.get("status") not in ("ok", "error"):
            fix["status"] = "error"
        for f in ("title", "note"):
            if e.get(f) is not None and not isinstance(e[f], str):
                fix[f] = str(e[f])
    elif t == "cell" and (not isinstance(e.get("i"), int) or not isinstance(e.get("sha"), str)):
        return None, "event %d (cell) has no cell index or sha, so it is skipped" % e["seq"]
    if not fix:
        return e, None
    what = ", ".join(sorted(k for k in fix if k != "ts")) or "ts"
    return dict(e, **fix), "event %d (%s %s) was written by an older or a bad call; read with %s normalised" % (
        e["seq"], t, fix.get("name", e.get("name", "")), what)


def _review_in_run(e, open_run, ended, live_run=None):
    """A review written between a run_start and its run_end, so by the running script and not by `wf review`, which
    waits for the lock. A run with no run_end (killed) only covers the reviews that carry a cell, or, in the process
    that is running it, every review."""
    return open_run is not None and (open_run in ended or open_run == live_run or "cell" in e)


def _slot(e):
    t = e["t"]
    if t in ("step", "verify"):
        return ("step", e["name"], e.get("occ", 0))
    if t == "decide":
        return ("decision", e["name"])
    if t == "count":
        return ("count", e.get("group") or e["name"])
    if t == "ref":
        return ("ref", e["name"], e.get("occ", 0))
    if t == "check":
        return ("check", e["name"])
    if t == "claim":
        return ("claim", e["name"])
    return None


class _State:
    def __init__(self):
        self.root = None
        self.here = None     # the script's folder
        self.run = 0
        self.seq = 0
        self.cell = None
        self.events = []
        self.fh = None       # the ledger, open for appending while this process writes
        self.idx = {}        # node key -> first successful full event (or the first error, until one succeeds), with
                             # out and digest of the latest successful one (V)
        self.first = {}      # node key -> position of its first full event, whatever its status (t0 in plan 4.6)
        self.inp = {}        # node key -> input keys
        self.ser = {}        # step key -> serializer of its cache file (latest computed event)
        self.dec_cur = {}    # decision name -> key of the latest decide event
        self.cnt_cur = {}    # group -> key of the latest count event
        self.seen = {}       # ident of a check / claim -> its latest recorded outcome
        self.look = {}       # look-cell key -> first event
        self.look_rec = set()  # look-cell keys whose execution recorded a verb event (through a helper, A3)
        self.rec_cells = set() # (run, cell index) of the cells that recorded a verb event
        self.grp = {}        # group -> keys of successful steps in it, ever
        self.cons = {}       # node key -> distinct steps that took it directly as an input, in ledger order
        self.peeks = {}      # protected key -> positions of peeks
        self.slot_keys = {}  # step slot (name, occ) -> {key: position of its first fill}, dead keys included (V)
        self.key_slots = {}  # step key -> {slot (name, occ): position of its first fill}
        self.alias = {}      # alias key -> the protected key it copies (W3, derive._alias_roots)
        self.aliases_of = {} # protected key -> {alias key: position of its first event}
        self.rev = {}        # node key -> review events
        self.prot = []       # protected node keys, in order of first appearance
        self.pdesc = {}      # protected key -> keys of nodes that descend from it
        self.panc = {}       # node key -> protected keys among its ancestors
        self.anc = {}        # memo: node key -> all ancestors (inputs never change for a key)
        self.pkgs = {}       # run -> package versions recorded at its end
        self.env = {}        # run -> env recorded at its start
        self.shas = set()    # cell shas that ran before
        self.mem = _Membership()
        self.occ = {}
        self.rocc = {}
        self.overrides = {}
        self.cold = False
        self.in_step = False
        self.say = []
        self.notes = []      # what reading the ledger found wrong: lines skipped or normalised, reviews ignored
        self.open_run = None # the run between its run_start and its run_end, as the ledger is read
        self.ended = set()   # runs that have a run_end in the ledger as it was opened
        self.live_run = None # the run this process is executing
        self.used = {}       # (check or claim, name) -> calls so far in this run (#2, #3 for the later ones)
        self.taken = set()   # (check or claim, recorded name) in this run
        self.run_keys = set()  # step keys computed or reused in this run
        self.decided = set()   # decision names made in this run


S = _State()

_CACHE_EXT = {"pickle": ".pkl", "parquet": ".parquet"}


def _cpath(key, ser=None):
    """Cache file of a node: .pkl for pickle, .parquet for tables, .bin for a registered serializer."""
    ser = ser or S.ser.get(key) or "pickle"
    return os.path.join(S.root, "cache", key + _CACHE_EXT.get(ser, ".bin"))


def _index(e):
    e, note = _sane(e)
    if note:
        S.notes.append(note)
    if e is None:
        return
    t = e["t"]
    sl = _slot(e)
    if sl is not None:
        S.mem.fill(sl, e["key"] if sl[0] not in ("check", "claim") else "%s:%s" % sl, e["seq"])
        if isinstance(e.get("cell"), int):
            S.rec_cells.add((e["run"], e["cell"]))
        if t == "step":
            S.slot_keys.setdefault(sl[1:], {}).setdefault(e["key"], e["seq"])
            S.key_slots.setdefault(e["key"], {}).setdefault(sl[1:], e["seq"])
    elif t == "cell":
        if not e.get("cached") and e.get("lkey") and (e["run"], e["i"]) in S.rec_cells:
            S.look_rec.add(e["lkey"])  # a look cell that recorded something: never reused from cache (A3)
    elif t == "run_start":
        S.mem.run_start()
        S.open_run = e["run"]
        if e.get("env"):
            S.env[e["run"]] = e["env"]
    elif t == "run_end":
        S.mem.run_end(e.get("status") == "ok", e["seq"])
        S.open_run = None
        if e.get("packages"):
            S.pkgs[e["run"]] = e["packages"]
    if t in ("step", "decide", "count", "ref") and not e.get("cached"):
        k = e["key"]
        new = k not in S.idx
        if new:
            S.first[k] = e["seq"]
        if new or (S.idx[k].get("status") == "error" and e.get("status") == "ok"):
            S.idx[k] = e
        elif t == "step" and e.get("status") == "ok":  # V: a key recomputed after gc: .d reads what the cache holds
            S.idx[k] = dict(S.idx[k], out=e.get("out"), digest=e.get("digest"))
        if t == "step":
            ins = [i["key"] for i in e.get("inputs", [])]
            S.inp[k] = ins
            if e.get("status") == "ok":
                S.ser[k] = e.get("ser") or "pickle"
                if e.get("group"):
                    S.grp.setdefault(e["group"], set()).add(k)
            for i in ins:
                c = S.cons.setdefault(i, [])
                if k not in c:
                    c.append(k)
            if e.get("status") == "ok" and k not in S.alias:  # W3: the same rule as derive._alias_roots
                for i in ins:
                    ie = S.idx.get(i) or {}
                    r = S.alias.get(i, i if ie.get("protected") else None)
                    if r is not None and ie.get("t") == "step" and ie.get("status") == "ok" and ie.get("out") == S.idx[k].get("out"):
                        S.alias[k] = r
                        S.aliases_of.setdefault(r, {})[k] = S.first[k]
                        break
        else:
            S.inp.setdefault(k, [])
        if new:
            if e.get("protected"):
                S.prot.append(k)
            pa = set()
            for i in S.inp[k]:
                pa |= S.panc.get(i, set())
                if i in S.idx and S.idx[i].get("protected"):
                    pa.add(i)
            S.panc[k] = pa
            for p in pa:
                S.pdesc.setdefault(p, []).append(k)
    if t == "decide":
        S.dec_cur[e["name"]] = e["key"]
    elif t == "count":
        S.cnt_cur[e["group"]] = e["key"]
    elif t in ("check", "claim"):
        S.seen[e["ident"]] = e.get("ok", "stated")
    elif t == "cell":
        S.shas.add(e["sha"])
        if e.get("lkey") and e.get("status") == "ok" and not e.get("cached"):
            S.look.setdefault(e["lkey"], e)
    elif t == "peek":
        S.peeks.setdefault(e["key"], []).append(e["seq"])
    elif t == "review":
        if _review_in_run(e, S.open_run, S.ended, S.live_run):
            S.notes.append("review of %s at event %d was written while run %d was running, not by wf review; it is ignored"
                           % (e.get("name"), e["seq"], S.open_run))
        else:
            S.rev.setdefault(e["key"], []).append(e)


def _read_ledger(path):
    """Complete events of the ledger, and the torn tail (bytes after the last complete line) with its offset."""
    with open(path, "rb") as f:
        data = f.read()
    cut = data.rfind(b"\n") + 1
    body, tail = data[:cut], data[cut:]
    lines = body.split(b"\n")[:-1]
    events = []
    for n, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            if n == len(lines) - 1:  # a last line that does not parse is torn too
                cut -= len(line) + 1
                tail = line + b"\n" + tail
                break
            raise WfError("ledger line %d does not parse; the ledger is damaged: %s"
                          % (n + 1, line[:120].decode("utf-8", "replace")))
    return events, cut, tail


def _mkdirs(path):
    """os.makedirs, or a WfError of one line when the folder cannot be made (.wf is a file, no permission)."""
    try:
        os.makedirs(path, exist_ok=True)
    except OSError as ex:
        raise WfError("wf: cannot make the folder %s: %s (is .wf a file?)" % (path, ex.strerror or ex))


def _open(root, repair=False):
    """Read the ledger into memory. A writer (holding the lock) passes repair=True: a torn last line, left by a
    killed run, is cut off and a repair event records it. Readers skip a torn tail and change nothing."""
    _ledger_close()
    S.__init__()
    S.root = root
    _mkdirs(os.path.join(root, "cache"))
    p = os.path.join(root, "ledger.jsonl")
    tail, cut = b"", 0
    if os.path.exists(p):
        try:
            S.events, cut, tail = _read_ledger(p)
        except WfError as ex:  # every command stops here with one line, not a traceback
            raise WfError("wf: %s (%s)" % (ex, p))
        except OSError as ex:
            raise WfError("wf: the ledger %s cannot be read: %s" % (p, ex.strerror or ex))
        S.ended = {e.get("run") for e in S.events if isinstance(e, dict) and e.get("t") == "run_end"}
        for e in S.events:
            _index(e)
    S.seq = max([e["seq"] for e in S.events if isinstance(e, dict) and isinstance(e.get("seq"), int)], default=0)
    S.run = max([e["run"] for e in S.events if isinstance(e, dict) and isinstance(e.get("run"), int)], default=0)
    if repair and tail:
        os.truncate(p, cut)
        return _log("repair", dropped_bytes=len(tail), dropped=tail.decode("utf-8", "replace")[:300])
    return None


def _log(t, **kw):
    """Append one event to the ledger. The ledger is never rewritten."""
    S.seq += 1
    e = {"seq": S.seq, "t": t, "run": S.run, "ts": round(time.time(), 3)}
    if S.cell is not None:
        e["cell"] = S.cell
    e.update({k: v for k, v in kw.items() if v is not None})
    line = json.dumps(e, allow_nan=False, default=str)
    if S.fh is None:
        S.fh = open(os.path.join(S.root, "ledger.jsonl"), "a", encoding="utf-8")
    S.fh.write(line + "\n")
    S.fh.flush()
    S.events.append(e)
    _index(e)
    return e


def _ledger_close():
    if S.fh is not None:
        S.fh.close()
        S.fh = None


# ---------------------------------------------------------------- the writer lock (contracts section 9)

class LockBusy(WfError):
    pass


def _lock_take(root, what, wait=None):
    """Take the exclusive writer lock on .wf/lock, waiting up to WF_LOCK_TIMEOUT seconds (default 30), or `wait`
    seconds when given. Returns a token for _lock_drop. Raises LockBusy, naming the holder, when the wait runs out."""
    _mkdirs(root)
    path = os.path.join(root, "lock")
    try:
        wait = float(os.environ.get("WF_LOCK_TIMEOUT", "30")) if wait is None else float(wait)
    except ValueError:
        wait = 30.0
    me = "pid %d: wf %s (since %s)" % (os.getpid(), what, time.strftime("%H:%M:%S"))
    end = time.time() + wait
    try:
        import fcntl
    except ImportError:
        fcntl = None
    if fcntl is not None:
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() >= end:
                    os.close(fd)
                    raise LockBusy("wf: another wf process holds the lock on %s (%s); waited %gs (WF_LOCK_TIMEOUT)"
                                   % (path, _lock_holder(path), wait))
                time.sleep(0.05)
        os.ftruncate(fd, 0)
        os.write(fd, me.encode())
        return ("flock", fd, path)
    while True:  # no fcntl: an O_EXCL lock file holding the owner's pid
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            os.write(fd, me.encode())
            os.close(fd)
            return ("excl", None, path)
        except FileExistsError:
            h = _lock_holder(path)
            try:
                os.kill(int(h.split()[1].rstrip(":")), 0)
            except (OSError, ValueError, IndexError):  # the holder is gone: a stale lock file
                try:
                    os.remove(path)
                except OSError:
                    pass
                continue
            if time.time() >= end:
                raise LockBusy("wf: another wf process holds the lock on %s (%s); waited %gs (WF_LOCK_TIMEOUT)"
                               % (path, h, wait))
            time.sleep(0.05)


def _lock_holder(path):
    try:
        with open(path) as f:
            return f.read().strip() or "holder unknown"
    except OSError:
        return "holder unknown"


def _lock_drop(tok):
    kind, fd, path = tok
    if kind == "flock":
        import fcntl
        os.ftruncate(fd, 0)
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    else:
        try:
            os.remove(path)
        except OSError:
            pass

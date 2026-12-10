"""The lite renderer: the drafts `wf archify` writes, drawn as offline pages without archify (contracts section 22).

We recommend archify (https://archify.si) for pages people rely on: it validates each page, lays it out with care and
checks it in a real browser. This is a small fallback for when archify is not installed: one module, the standard
library, no network and no Node. It is written from scratch and shares no code, template or styling with archify,
and it is not affiliated with or endorsed by archify. It reads the draft files wf writes for archify, in the subset
wf writes: a data-flow diagram, a timeline and an answer page.

Layout is computed here, in Python, so every coordinate is known before the page is written; the page itself only
adds clicks (what the record says about a box, an arrow or an event) and light and dark colours. Because every
coordinate is known, the same pass checks the drawing: no box over another, no line through a box, no two lines on
top of each other, no label over a box or another label. What it cannot place, it says.
"""
import html
import json
import os
import re
import sys

from .base import arg, command, tty

_LT_EM = 0.6  # a monospace glyph is 0.6 of the font size wide
_LT_H = 58  # a box's height
_LT_STEP = 11  # between parallel tracks
_LT_GAP = 150  # the narrowest gap between two stages
_LT_PAD = 26
_LT_HEAD = 46
_LT_NAME, _LT_SUB, _LT_LAB = 12.5, 10.5, 10.5
_LT_PAGES = (("lineage.dataflow.json", "lineage.lite.html"), ("runs.timeline.json", "runs.lite.html"), ("answer.archify.md", "answer.lite.html"))
_LT_NOTE = ("Drawn offline by wf's lite renderer, a small fallback. For pages people rely on we recommend "
            "<a href=\"https://archify.si\">archify</a>: it validates each page, lays it out with care and checks it in a "
            "real browser. The lite renderer is part of wf and written from scratch; it is not affiliated with or endorsed "
            "by archify.")


def _lt_e(s):
    return html.escape(str(s), quote=True)


def _lt_fit(text, px, room):
    text = str(text)
    n = max(1, int(room // (px * _LT_EM)))
    return text if len(text) <= n else text[:max(1, n - 1)] + "…"


def _lt_int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _lt_hit(r, q, m=0.0):
    """Two boxes (x0, y0, x1, y1) overlap, with margin m."""
    return r[0] - m < q[2] and q[0] < r[2] + m and r[1] - m < q[3] and q[1] < r[3] + m


def _lt_seg_box(p, q, r):
    """An axis-aligned segment p-q passes through the inside of box r."""
    x0, x1 = sorted((p[0], q[0]))
    y0, y1 = sorted((p[1], q[1]))
    return x0 < r[2] and r[0] < x1 + (1 if x0 == x1 else 0) and y0 < r[3] and r[1] < y1 + (1 if y0 == y1 else 0) and \
        (x0 > r[0] or x1 > r[0]) and (y0 > r[1] or y1 > r[1])


def _lt_simplify(pts):
    out = []
    for p in pts:
        p = (round(p[0], 1), round(p[1], 1))
        if out and abs(out[-1][0] - p[0]) < 0.05 and abs(out[-1][1] - p[1]) < 0.05:
            continue
        if len(out) >= 2 and ((abs(out[-2][0] - out[-1][0]) < 0.05 and abs(out[-1][0] - p[0]) < 0.05)
                              or (abs(out[-2][1] - out[-1][1]) < 0.05 and abs(out[-1][1] - p[1]) < 0.05)):
            out[-1] = p
            continue
        out.append(p)
    return out


def _lt_place(nodes, st, flows, S):
    """The order of boxes in each stage (fewer crossings), then a slot each, beside what it is made from."""
    preds = {k: [] for k in nodes}
    succs = {k: [] for k in nodes}
    for f in flows:
        preds[f["to"]].append(f["from"])
        succs[f["from"]].append(f["to"])
    col = [[k for k in nodes if st[k] == s] for s in range(S)]
    pos = {k: i for c in col for i, k in enumerate(c)}
    # boxes made one from another inside a stage stay together, in that order: a chain is drawn as a column
    inner = {k: [x for x in preds[k] if st[x] == st[k]] for k in nodes}
    depth, comp = {}, {}
    for k in nodes:
        stack, d = [(k, 0)], 0
        seen = set()
        while stack:
            x, n = stack.pop()
            d = max(d, n)
            for y in inner[x]:
                if y not in seen and n < len(nodes):
                    seen.add(y)
                    stack.append((y, n + 1))
        depth[k] = d
    for k in nodes:  # the chain a box belongs to: its connected part inside the stage
        if k in comp:
            continue
        comp[k], todo = k, [k]
        while todo:
            x = todo.pop()
            for y in inner[x] + [z for z in succs[x] if st[z] == st[x]]:
                if y not in comp:
                    comp[y] = k
                    todo.append(y)
    for sweep in range(6):
        fwd = sweep % 2 == 0
        nb = preds if fwd else succs
        for s in (range(1, S) if fwd else range(S - 2, -1, -1)):
            bary = {}
            for k in col[s]:
                ys = [pos[x] for x in nb[k] if st[x] != s]
                bary[k] = sum(ys) / len(ys) if ys else pos[k]
            cb = {}
            for k in col[s]:
                cb.setdefault(comp[k], []).append(bary[k])
            col[s].sort(key=lambda k: (sum(cb[comp[k]]) / len(cb[comp[k]]), comp[k], depth[k], pos[k]))
            for i, k in enumerate(col[s]):
                pos[k] = i
    R = max([len(c) for c in col] or [1]) + 1

    def fit(ks, want):
        cur, out = -1, {}
        for i, k in enumerate(ks):
            lo, hi = cur + 1, R - 1 - (len(ks) - 1 - i)
            w = want.get(k)
            out[k] = cur = min(max(lo, lo if w is None else w), hi)
        return out

    slot = {}
    for s in range(S):
        want = {}
        for k in col[s]:
            ys = [slot[x] for x in preds[k] if x in slot and st[x] != s]
            if inner[k]:
                want[k] = None  # right under the box it is made from
            elif ys:
                want[k] = int(sum(ys) / len(ys) + 0.5)
        slot.update(fit(col[s], want))
    for s in range(S - 1, -1, -1):  # a box nothing feeds sits beside what it feeds
        want = {}
        for k in col[s]:
            ys = [slot[x] for x in succs[k] if st[x] != s]
            want[k] = int(sum(ys) / len(ys) + 0.5) if (not preds[k] and ys and not any(st[z] == s for z in succs[k])) else slot[k]
        slot.update(fit(col[s], want))
    rows = {r: i for i, r in enumerate(sorted(set(slot.values())))}  # a row no box uses is dropped
    return {k: rows[r] for k, r in slot.items()}, max(1, len(rows))


def _lt_flow_layout(doc, forced=frozenset(), nudge=None):
    """Every box, line and label of a data-flow draft, in pixels. `forced`: flows to route through a row corridor;
    `nudge`: ports moved off a line they would share with another."""
    nudge = nudge or {}
    S = max(1, len(doc.get("stages") or []))
    nodes, notes = {}, []
    for n in doc.get("nodes") or []:
        if isinstance(n, dict) and n.get("id") and n["id"] not in nodes:
            nodes[n["id"]] = n
    st = {k: min(max(_lt_int(n.get("stage")), 0), S - 1) for k, n in nodes.items()}
    flows = []
    for f in doc.get("flows") or []:
        if isinstance(f, dict) and f.get("from") in nodes and f.get("to") in nodes and f["from"] != f["to"]:
            flows.append(f)
        else:
            notes.append("a flow that names no two boxes is not drawn: %s" % _lt_fit((f or {}).get("id") if isinstance(f, dict) else f, 10, 200))
    slot, R = _lt_place(nodes, st, flows, S)
    occ = {(st[k], slot[k]) for k in nodes}
    E = []
    for i, f in enumerate(flows):
        a, b = f["from"], f["to"]
        e = {"f": f, "a": a, "b": b, "s": st[a], "t": st[b], "ra": slot[a], "rb": slot[b]}
        s, t, ra, rb = e["s"], e["t"], e["ra"], e["rb"]
        if t > s:
            mids = range(s + 1, t)
            if not mids:
                e["kind"] = "adj"
            elif i in forced:
                e["kind"] = "C"
            elif all((m, rb) not in occ for m in mids):
                e["kind"] = "A"  # along the target's row: nothing in the way
            elif all((m, ra) not in occ for m in mids):
                e["kind"] = "B"  # along the source's row
            else:
                e["kind"] = "C"  # through the corridor between two rows
        elif t == s:
            lo, hi = sorted((ra, rb))
            clear = all((s, r) not in occ for r in range(lo + 1, hi))
            e["kind"] = ("down" if rb > ra else "up") if clear else "side"
        else:
            e["kind"] = "C"  # a flow back to an earlier stage: wf's drafts have none, but it is drawn
        e["ss"], e["ts"] = {"down": ("B", "T"), "up": ("T", "B"), "side": ("R", "R")}.get(e["kind"], ("R", "L"))
        E.append(e)
    # the corridor of each routed-round flow, and its lane there
    lanes, maxl = {}, 1
    for i, e in enumerate(E):
        if e["kind"] == "C":
            e["k"] = min(range(R + 1), key=lambda k: (abs(k - (e["ra"] + e["rb"] + 1) / 2.0), k))
            lanes.setdefault(e["k"], []).append(i)
    for k, ids in lanes.items():
        used = []
        for i in sorted(ids, key=lambda i: (min(E[i]["s"], E[i]["t"] - 1), i)):
            lo, hi = sorted((E[i]["s"], E[i]["t"] - 1))
            j = 0
            while j < len(used) and any(not (hi < a or b < lo) for a, b in used[j]):
                j += 1
            if j == len(used):
                used.append([])
            used[j].append((lo, hi))
            E[i]["lane"] = j
        for i in ids:
            E[i]["nl"] = len(used)
        maxl = max(maxl, len(used))
    RG = max(36, 20 + 10 * maxl)

    def top(r):
        return _LT_HEAD + RG + r * (_LT_H + RG)

    for e in E:
        if e["kind"] == "C":
            e["yc"] = _LT_HEAD + RG / 2.0 + e["k"] * (_LT_H + RG) + (e["lane"] - (e["nl"] - 1) / 2.0) * 10
    # flows that leave one box into the same gap share one port and one track
    grp, by = {}, {}
    for i, e in enumerate(E):
        if e["kind"] in ("adj", "A", "C") and e["s"] < e["t"]:
            by.setdefault(e["a"], []).append(i)
    for a, ids in by.items():
        if len(ids) > 1:
            for i in ids:
                grp[i] = "g:" + a

    def src_owner(i):
        return grp.get(i, "e%d" % i)

    def ykey(e, end):  # where the other end is, to order the ports on a side
        if e["kind"] == "C":
            return e["k"] - 0.5
        return e["rb"] if end == "a" else e["ra"]

    ports = {}
    for i, e in enumerate(E):
        ports.setdefault((e["a"], e["ss"]), {}).setdefault(src_owner(i), []).append(ykey(e, "a"))
        ports.setdefault((e["b"], e["ts"]), {}).setdefault("t%d" % i, []).append(ykey(e, "b"))
    off = {}
    for (k, side), owners in ports.items():
        order = sorted(owners, key=lambda o: (sum(owners[o]) / len(owners[o]), o))
        n = len(order)
        if side in ("L", "R"):
            sp = min(10.0, (_LT_H - 16.0) / (n - 1)) if n > 1 else 0
        else:
            sp = 14.0
        for j, o in enumerate(order):
            off[(k, side, o)] = (j - (n - 1) / 2.0) * sp
    for i, e in enumerate(E):
        e["so"] = src_owner(i)
        e["ka"], e["kb"] = (e["a"], e["ss"], e["so"]), (e["b"], e["ts"], "t%d" % i)
        e["oa"] = off[e["ka"]] + nudge.get(e["ka"], 0)
        e["ob"] = off[e["kb"]] + nudge.get(e["kb"], 0)
        e["ye"] = top(e["ra"]) + _LT_H / 2.0 + (e["oa"] if e["ss"] in ("L", "R") else 0)
        e["yi"] = top(e["rb"]) + _LT_H / 2.0 + (e["ob"] if e["ts"] in ("L", "R") else 0)
    # vertical runs in each gap (gap g lies right of stage g; -1 is the left margin), then a track each
    vit = {}

    def vadd(g, o, y0, y1):
        if abs(y0 - y1) < 0.5:
            return
        it = vit.setdefault(g, {}).get(o)
        if it:
            it[1], it[2] = min(it[1], y0, y1), max(it[2], y0, y1)
        else:
            vit[g][o] = [y0, min(y0, y1), max(y0, y1), y1 > y0]

    for i, e in enumerate(E):
        kd = e["kind"]
        if kd in ("adj", "A"):
            vadd(e["s"], src_owner(i), e["ye"], e["yi"])
        elif kd == "B":
            vadd(e["t"] - 1, "e%d" % i, e["ye"], e["yi"])
        elif kd == "C":
            vadd(e["s"], src_owner(i), e["ye"], e["yc"])
            vadd(e["t"] - 1, "e%d:2" % i, e["yc"], e["yi"])
        elif kd == "side":
            vadd(e["s"], "e%d" % i, e["ye"], e["yi"])
    track, ntr = {}, {}
    for g, items in vit.items():
        lst = sorted(items.items(), key=lambda kv: (0, kv[1][0]) if kv[1][3] else (1, -kv[1][0]))
        used = []
        for o, (y0, lo, hi, _down) in lst:
            j = 0
            while j < len(used) and any(not (hi + 8 < a or b + 8 < lo) for a, b in used[j]):
                j += 1
            if j == len(used):
                used.append([])
            used[j].append((lo, hi))
            track[(g, o)] = j
        ntr[g] = len(used)
    longest = max([len(str(n.get("label") or n["id"])) for n in nodes.values()] or [8])
    W = min(220.0, max(150.0, min(longest, 24) * _LT_NAME * _LT_EM + 30))
    gw = {}
    for g in range(-1, S):
        n = ntr.get(g, 0)
        if 0 <= g < S - 1:
            gw[g] = max(_LT_GAP, 2 * _LT_PAD + (n - 1) * _LT_STEP + 40)
        else:
            gw[g] = (2 * _LT_PAD + max(0, n - 1) * _LT_STEP) if n else 0
    xs = {0: 28 + gw[-1]}
    for s in range(1, S):
        xs[s] = xs[s - 1] + W + gw[s - 1]

    def gleft(g):
        return 28 if g < 0 else xs[g] + W

    def tx(g, o):
        n = ntr.get(g, 1)
        return gleft(g) + gw[g] / 2.0 + ((n - 1) / 2.0 - track[(g, o)]) * _LT_STEP

    rects = {k: (xs[st[k]], top(slot[k]), xs[st[k]] + W, top(slot[k]) + _LT_H) for k in nodes}
    for i, e in enumerate(E):
        a, b, kd = rects[e["a"]], rects[e["b"]], e["kind"]
        P0, P3 = (a[2], e["ye"]), (b[0], e["yi"])
        if kd in ("adj", "A"):
            x = tx(e["s"], src_owner(i)) if (e["s"], src_owner(i)) in track else None
            pts = [P0, P3] if x is None else [P0, (x, e["ye"]), (x, e["yi"]), P3]
        elif kd == "B":
            x = tx(e["t"] - 1, "e%d" % i) if (e["t"] - 1, "e%d" % i) in track else None
            pts = [P0, P3] if x is None else [P0, (x, e["ye"]), (x, e["yi"]), P3]
        elif kd == "C":
            x1, x2 = tx(e["s"], src_owner(i)), tx(e["t"] - 1, "e%d:2" % i)
            pts = [P0, (x1, e["ye"]), (x1, e["yc"]), (x2, e["yc"]), (x2, e["yi"]), P3]
        elif kd == "side":
            x = tx(e["s"], "e%d" % i)
            pts = [P0, (x, e["ye"]), (x, e["yi"]), (b[2], e["yi"])]
        else:
            down = kd == "down"
            pa = ((a[0] + a[2]) / 2.0 + e["oa"], a[3] if down else a[1])
            pb = ((b[0] + b[2]) / 2.0 + e["ob"], b[1] if down else b[3])
            mid = (pa[1] + pb[1]) / 2.0 if down else (pa[1] + pb[1]) / 2.0
            pts = [pa, pb] if abs(pa[0] - pb[0]) < 0.5 else [pa, (pa[0], mid), (pb[0], mid), pb]
        e["pts"] = _lt_simplify(pts)
        e["grp"] = grp.get(i)
    width = xs[S - 1] + W + gw[S - 1] + 28
    height = top(R - 1) + _LT_H + RG + 12
    return {"S": S, "nodes": nodes, "st": st, "slot": slot, "E": E, "rects": rects, "W": W, "xs": xs, "RG": RG,
            "width": width, "height": height, "notes": notes, "gw": gw}


def _lt_segs(L):
    """Every segment, with whose it is: a group's shared trunk belongs to the group."""
    out = []
    for i, e in enumerate(L["E"]):
        p = e["pts"]
        for j in range(len(p) - 1):
            own = e["grp"] if (e["grp"] and j < 2) else "e%d" % i
            out.append((i, own, p[j], p[j + 1], j))
    return out


def _lt_overlaps(L):
    """Pairs of different lines that run on top of each other: the flows to route round, the ports to move, the pairs."""
    segs, move, found, bump = _lt_segs(L), set(), [], []
    for x in range(len(segs)):
        i, oi, p, q, si = segs[x]
        for y in range(x + 1, len(segs)):
            j, oj, r, s, sj = segs[y]
            if oi == oj or i == j:
                continue
            if abs(p[1] - q[1]) < 0.5 and abs(r[1] - s[1]) < 0.5 and abs(p[1] - r[1]) < 1.5:
                lo, hi = max(min(p[0], q[0]), min(r[0], s[0])), min(max(p[0], q[0]), max(r[0], s[0]))
            elif abs(p[0] - q[0]) < 0.5 and abs(r[0] - s[0]) < 0.5 and abs(p[0] - r[0]) < 1.5:
                lo, hi = max(min(p[1], q[1]), min(r[1], s[1])), min(max(p[1], q[1]), max(r[1], s[1]))
            else:
                continue
            if hi - lo > 3:
                pick = j if L["E"][j]["kind"] in ("A", "B") else i if L["E"][i]["kind"] in ("A", "B") else None
                if pick is not None:
                    move.add(pick)
                else:  # move a port: the one where a line enters its box, else where it leaves
                    for k, sk in ((j, sj), (i, si)):
                        e = L["E"][k]
                        if sk == len(e["pts"]) - 2 and e["ts"] in ("L", "R"):
                            bump.append(e["kb"])
                            break
                        if sk == 0 and e["ss"] in ("L", "R"):
                            bump.append(e["ka"])
                            break
                found.append((i, j))
    return move, found, bump


def _lt_labels(L):
    """A place for each flow's label: on its own line, over no box and no other label, crossing as few lines as can be."""
    rects = list(L["rects"].values())
    segs = _lt_segs(L)
    cands = {}
    for i, e in enumerate(L["E"]):
        text = _lt_fit(e["f"].get("label") or "", _LT_LAB, 17 * _LT_LAB * _LT_EM + 1)
        if not text:
            continue
        w, h = len(text) * _LT_LAB * _LT_EM + 8, 15.0
        p = e["pts"]
        first = 2 if e["grp"] else 0
        out = []
        for j in range(first, len(p) - 1):
            (x0, y0), (x1, y1) = p[j], p[j + 1]
            horiz = abs(y0 - y1) < 0.5
            length = abs(x1 - x0) + abs(y1 - y0)
            if length < 14:
                continue
            for fr in (0.5, 0.3, 0.7, 0.15, 0.85):
                cx, cy = x0 + (x1 - x0) * fr, y0 + (y1 - y0) * fr
                for dy in ((0, -10, 10) if horiz else (0, -9, 9)):
                    box = (cx - w / 2, cy + dy - h / 2, cx + w / 2, cy + dy + h / 2)
                    if box[0] < 4 or box[2] > L["width"] - 4 or box[1] < _LT_HEAD - 6 or box[3] > L["height"] - 4:
                        continue
                    if any(_lt_hit(box, r, 3) for r in rects):
                        continue
                    cross = sum(1 for (k, own, a, b, _j) in segs if k != i and own != e["grp"] and _lt_seg_box(a, b, box))
                    score = cross * 5 + abs(fr - 0.5) * 2 + (0 if horiz else 1) + 0.3 * (len(p) - 2 - j) + (0.4 if dy else 0) + (2 if (dy and not horiz) else 0)
                    out.append((score, box, text))
        cands[i] = sorted(out, key=lambda c: c[0])
    placed, where, hidden = [], {}, []
    for i in sorted(cands, key=lambda i: (len(cands[i]), i)):
        for score, box, text in cands[i]:
            if not any(_lt_hit(box, q, 2) for q in placed):
                placed.append(box)
                where[i] = (box, text)
                break
        else:
            hidden.append(i)
    return where, hidden


def _lt_flow_check(L, where):
    """What the drawing gets wrong, from its own coordinates."""
    found = []
    ks = list(L["rects"])
    for x in range(len(ks)):
        for y in range(x + 1, len(ks)):
            if _lt_hit(L["rects"][ks[x]], L["rects"][ks[y]]):
                found.append("boxes %s and %s overlap" % (ks[x], ks[y]))
    for i, e in enumerate(L["E"]):
        p = e["pts"]
        for j in range(len(p) - 1):
            for k, r in L["rects"].items():
                inner = (r[0] + 1, r[1] + 1, r[2] - 1, r[3] - 1)
                if _lt_seg_box(p[j], p[j + 1], inner):
                    found.append("the line %s passes through the box %s" % (e["f"].get("id"), k))
    _m, pairs, _b = _lt_overlaps(L)
    for i, j in pairs:
        found.append("the lines %s and %s run on top of each other" % (L["E"][i]["f"].get("id"), L["E"][j]["f"].get("id")))
    boxes = [b for b, _t in where.values()]
    for x in range(len(boxes)):
        if any(_lt_hit(boxes[x], r, 1) for r in L["rects"].values()):
            found.append("a label covers a box")
        for y in range(x + 1, len(boxes)):
            if _lt_hit(boxes[x], boxes[y]):
                found.append("two labels overlap")
    return found


_LT_TYPES = {"frontend": "Result", "database": "File", "external": "Setting", "security": "Held-out data",
             "messagebus": "One line of the script", "backend": "Value", "cloud": "Value"}


def lite_dataflow(doc, fid="lineage"):
    """A data-flow draft as a figure: (html, findings, notes)."""
    forced, nudge = set(), {}
    for _ in range(16):  # one change a pass: two ports moved together would still meet
        L = _lt_flow_layout(doc, frozenset(forced), nudge)
        move, _pairs, bump = _lt_overlaps(L)
        if move - forced:
            forced.add(min(move - forced))
        elif bump:
            key = bump[0]
            base = next(e["ob"] if e["kb"] == key else e["oa"] for e in L["E"] if key in (e["ka"], e["kb"]))
            nudge[key] = nudge.get(key, 0) + (7 if base <= 14 else -7)
        else:
            break
    where, hidden = _lt_labels(L)
    findings = _lt_flow_check(L, where)
    notes = list(L["notes"])
    if hidden:
        notes.append("%d arrow labels did not fit; click the arrow to read them" % len(hidden))
    S, W = L["S"], L["W"]
    stages = doc.get("stages") or [{}]
    out = ['<svg class="lt-svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
           % (L["width"], L["height"], L["width"], L["height"], _lt_e((doc.get("meta") or {}).get("title") or "Data flow"))]
    out.append("<defs>%s</defs>" % "".join(
        '<marker id="%s-m-%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M0,1 L9,5 L0,9 z" class="lt-head lt-v-%s"/></marker>' % (fid, v, v) for v in ("default", "emphasis", "dashed")))
    for s in range(S):
        x = L["xs"][s]
        lab = (stages[s] or {}).get("label") if s < len(stages) and isinstance(stages[s], dict) else None
        out.append('<rect class="lt-band" x="%.1f" y="%d" width="%.1f" height="%.1f" rx="10"/>' % (x - 12, _LT_HEAD - 8, W + 24, L["height"] - _LT_HEAD))
        out.append('<text class="lt-stage" x="%.1f" y="%d">%02d · %s</text>' % (x + W / 2, _LT_HEAD - 18, s + 1, _lt_e(_lt_fit(lab or "Stage %d" % (s + 1), 11, W + 10))))
    for i, e in enumerate(L["E"]):
        f = e["f"]
        v = f.get("variant") if f.get("variant") in ("emphasis", "dashed") else "default"
        d = "M" + " L".join("%.1f,%.1f" % p for p in e["pts"])
        out.append('<g class="lt-edge lt-v-%s" data-id="f:%s" data-kind="flow"><title>%s</title><path class="lt-hit" d="%s"/>'
                   '<path class="lt-line" d="%s" marker-end="url(#%s-m-%s)"/></g>'
                   % (v, _lt_e(f.get("id") or i), _lt_e("%s → %s: %s" % (L["nodes"][e["a"]].get("label"), L["nodes"][e["b"]].get("label"), f.get("label") or "")),
                      d, d, fid, v))
    for k, n in L["nodes"].items():
        r = L["rects"][k]
        t = n.get("type") if n.get("type") in _LT_TYPES else "backend"
        name = _lt_fit(n.get("label") or k, _LT_NAME, W - 22)
        sub = _lt_fit(n.get("sublabel") or "", _LT_SUB, W - 22)
        tag = ('<text class="lt-tagt" x="%.1f" y="%.1f">%s</text>' % (r[2] - 8, r[1] + 12, _lt_e(_lt_fit(n["tag"], 9, 80)))) if n.get("tag") else ""
        cls = "lt-node lt-t-%s%s" % (t, " lt-em" if n.get("emphasis") else "")
        out.append('<g class="%s" data-id="n:%s" data-kind="node" tabindex="0" role="button" aria-label="%s"><title>%s</title>'
                   '<rect class="lt-box" x="%.1f" y="%.1f" width="%.1f" height="%d" rx="7"/><rect class="lt-bar" x="%.1f" y="%.1f" width="4" height="%d" rx="2"/>'
                   '<text class="lt-name" x="%.1f" y="%.1f">%s</text><text class="lt-subt" x="%.1f" y="%.1f">%s</text>%s</g>'
                   % (cls, _lt_e(k), _lt_e("%s, %s" % (n.get("label") or k, n.get("sublabel") or "")), _lt_e(n.get("label") or k),
                      r[0], r[1], W, _LT_H, r[0], r[1] + 8, _LT_H - 16, (r[0] + r[2]) / 2, r[1] + 26, _lt_e(name),
                      (r[0] + r[2]) / 2, r[1] + 43, _lt_e(sub), tag))
    for i, (box, text) in sorted(where.items()):
        f = L["E"][i]["f"]
        v = f.get("variant") if f.get("variant") in ("emphasis", "dashed") else "default"
        out.append('<g class="lt-label lt-v-%s" data-id="f:%s" data-kind="flow"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3"/>'
                   '<text x="%.1f" y="%.1f">%s</text></g>' % (v, _lt_e(f.get("id") or i), box[0], box[1], box[2] - box[0], box[3] - box[1],
                                                               (box[0] + box[2]) / 2, box[1] + 11, _lt_e(text)))
    out.append("</svg>")
    data = {"nodes": {k: {"label": n.get("label") or k, "sub": n.get("sublabel") or "", "text": n.get("explanation") or "",
                          "tag": n.get("tag") or "", "type": _LT_TYPES.get(n.get("type"), "Value")} for k, n in L["nodes"].items()},
            "flows": [{"id": e["f"].get("id") or str(i), "from": e["a"], "to": e["b"], "label": e["f"].get("label") or "",
                       "payload": e["f"].get("payload") if isinstance(e["f"].get("payload"), dict) else None} for i, e in enumerate(L["E"])],
            "views": [{"label": vw.get("label") or vw.get("id"), "focus": [x for x in vw.get("focus") or [] if x in L["nodes"]], "note": vw.get("note") or ""}
                      for vw in (doc.get("meta") or {}).get("views") or [] if isinstance(vw, dict)]}
    types = sorted({n.get("type") if n.get("type") in _LT_TYPES else "backend" for n in L["nodes"].values()}, key=list(_LT_TYPES).index)
    variants = [v for v in ("emphasis", "default", "dashed") if any((e["f"].get("variant") or "default") == v for e in L["E"])]
    names = ((doc.get("meta") or {}).get("legend") or {}).get("entries") or {}
    vname = {"emphasis": "Main path", "default": "Value passed on", "dashed": "Setting read"}
    legend = "".join('<span class="lt-key"><svg width="28" height="10"><path class="lt-line lt-v-%s" d="M1,5 L27,5"/></svg>%s</span>'
                     % (v, _lt_e((names.get(v) or {}).get("label") or vname[v])) for v in variants)
    legend += "".join('<span class="lt-key"><i class="lt-sw lt-t-%s"></i>%s</span>' % (t, _lt_e((names.get(t) or {}).get("label") or _LT_TYPES[t])) for t in types)
    fig = _lt_figure(fid, (doc.get("meta") or {}).get("title") or "", "".join(out), legend, data,
                     "Click a box or an arrow for what the record says about it.")
    cards = ""
    for c in doc.get("cards") or []:
        if isinstance(c, dict) and c.get("items"):
            cards += '<section class="lt-card lt-dot-%s"><h3>%s</h3><ul>%s</ul></section>' % (
                _lt_e(re.sub(r"[^a-z]", "", str(c.get("dot") or "slate"))), _lt_e(c.get("title") or ""),
                "".join("<li>%s</li>" % _lt_e(x) for x in c["items"] if isinstance(x, str)))
    return fig + ('<div class="lt-cards">%s</div>' % cards if cards else ""), findings, notes


def _lt_figure(fid, title, svg, legend, data, hint):
    views = "".join('<button type="button" class="lt-view" aria-pressed="false" data-view="%d" title="%s">%s</button>'
                    % (i, _lt_e(v.get("note") or ""), _lt_e(v["label"])) for i, v in enumerate(data.get("views") or []) if v.get("focus"))
    return ('<figure class="lt-fig" id="%s"><figcaption>%s</figcaption>%s<div class="lt-scroll">%s</div>'
            '<div class="lt-legend">%s</div><div class="lt-panel" aria-live="polite">%s</div>'
            '<script type="application/json" class="lt-data">%s</script></figure>'
            % (_lt_e(fid), _lt_e(title), ('<div class="lt-tools">%s</div>' % views) if views else "", svg, legend, _lt_e(hint),
               json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))


_LT_EVK = {"default": "Run", "alert": "Failed or blocked", "recovery": "Passes again", "change": "Decided or revised", "action": "Claim stated"}


def lite_timeline(doc, fid="history"):
    """A timeline draft as a figure: (html, findings, notes). Events are spaced in order, not to scale."""
    lanes = [l for l in doc.get("lanes") or [] if isinstance(l, dict) and l.get("id")]
    ids = [l["id"] for l in lanes]
    evs = [e for e in doc.get("events") or [] if isinstance(e, dict) and e.get("lane") in ids]
    evs = [e for _i, e in sorted(enumerate(evs), key=lambda p: (str(p[1].get("at") or ""), p[0]))]
    notes = []
    LW = max(90, max([len(str(l.get("label") or l["id"])) for l in lanes] or [4]) * 7.2 + 28)
    STEP, LANE = 30, 104
    width = int(LW + 48 + max(1, len(evs)) * STEP + 80)
    height = 30 + len(lanes) * LANE + 44
    out = ['<svg class="lt-svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
           % (width, height, width, height, _lt_e((doc.get("meta") or {}).get("title") or "Timeline"))]
    placed = {l: [] for l in ids}
    hidden = 0
    for li, l in enumerate(lanes):
        y = 30 + li * LANE + 58
        out.append('<rect class="lt-band" x="8" y="%d" width="%d" height="%d" rx="10"/>' % (30 + li * LANE + 6, width - 16, LANE - 12))
        out.append('<text class="lt-lane" x="22" y="%d">%s</text>' % (y + 4, _lt_e(_lt_fit(l.get("label") or l["id"], 12, LW - 20))))
        out.append('<path class="lt-rule" d="M%.1f,%d L%d,%d"/>' % (LW, y, width - 24, y))
    for i, e in enumerate(evs):
        li = ids.index(e["lane"])
        x, y = LW + 24 + i * STEP, 30 + li * LANE + 58
        kind = e.get("kind") if e.get("kind") in _LT_EVK else "default"
        title = _lt_fit(e.get("title") or e.get("id") or "", _LT_LAB, 150)
        w = len(title) * _LT_LAB * _LT_EM + 6
        spot = None
        for dy in (-15, 23, -29, 37, -43):
            box = (x - w / 2, y + dy - 6.5, x + w / 2, y + dy + 6.5)
            if box[0] >= LW - 4 and box[2] <= width - 6 and not any(_lt_hit(box, q, 1) for q in placed[e["lane"]]):
                spot = (dy, box)
                break
        mark = {"default": '<circle cx="%.1f" cy="%d" r="5"/>', "alert": '<circle cx="%.1f" cy="%d" r="5.5"/>',
                "recovery": '<circle cx="%.1f" cy="%d" r="5"/>', "change": '<path d="M%.1f,%d m0,-6 l6,6 l-6,6 l-6,-6 z"/>',
                "action": '<rect x="%.1f" y="%d" width="10" height="10" rx="2" transform="translate(-5,-5)"/>'}[kind] % (x, y)
        lab = ""
        if spot:
            placed[e["lane"]].append(spot[1])
            dy = spot[0]
            lab = ('<path class="lt-tick" d="M%.1f,%.1f L%.1f,%.1f"/><text class="lt-evt" x="%.1f" y="%.1f">%s</text>'
                   % (x, y + (6 if dy > 0 else -6), x, y + dy + (-6.5 if dy > 0 else 6.5), x, y + dy + 3.5, _lt_e(title)))
        else:
            hidden += 1
        out.append('<g class="lt-ev lt-k-%s" data-id="e:%s" data-kind="event" tabindex="0" role="button" aria-label="%s"><title>%s</title>%s%s</g>'
                   % (kind, _lt_e(e.get("id") or i), _lt_e(e.get("title") or ""), _lt_e("%s, %s" % (e.get("title") or "", e.get("at") or "")), mark, lab))
    last = None
    for i, e in enumerate(evs):
        t = str(e.get("at") or "")
        m = re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)", t)
        if not m:
            continue
        x = LW + 24 + i * STEP
        text = "%s-%s %s:%s" % m.group(2, 3, 4, 5)
        if last is None or (text != last[1] and x - last[0] >= 110):
            out.append('<path class="lt-tick" d="M%.1f,%d L%.1f,%d"/><text class="lt-axis" x="%.1f" y="%d">%s</text>'
                       % (x, height - 38, x, height - 32, x, height - 18, _lt_e(text)))
            last = (x, text)
    out.append('<text class="lt-axis lt-axis-note" x="%d" y="%d">UTC; events in order, not to scale</text></svg>' % (width - 24, height - 4))
    if hidden:
        notes.append("%d event titles did not fit; click the event to read them" % hidden)
    kinds = [k for k in _LT_EVK if any((e.get("kind") if e.get("kind") in _LT_EVK else "default") == k for e in evs)]
    legend = "".join('<span class="lt-key lt-ev lt-k-%s"><svg width="14" height="14">%s</svg>%s</span>' % (
        k, {"change": '<path d="M7,1 l6,6 l-6,6 l-6,-6 z"/>', "action": '<rect x="2" y="2" width="10" height="10" rx="2"/>'}.get(k, '<circle cx="7" cy="7" r="5"/>'),
        _lt_e(_LT_EVK[k])) for k in kinds)
    data = {"events": {str(e.get("id") or i): {"title": e.get("title") or "", "at": e.get("at") or "", "detail": e.get("detail") or "",
                                               "lane": next((l.get("label") or l["id"] for l in lanes if l["id"] == e["lane"]), "")} for i, e in enumerate(evs)}}
    return _lt_figure(fid, (doc.get("meta") or {}).get("title") or "", "".join(out), legend, data,
                      "Click an event for what the record says about it."), [], notes


def _lt_args(s):
    return {m.group(1): m.group(3) if m.group(3) is not None else m.group(4) for m in re.finditer(r'(\w+)=("([^"]*)"|(\S+))', s)}


def _lt_inline(s, sources):
    out, i = [], 0
    pat = re.compile(r"`([^`]+)`|\*\*([^*]+)\*\*|\[([^\]]*)\]\(([^)\s]+)\)|\{caution:([^}]*)\}")
    for m in pat.finditer(s):
        out.append(_lt_e(s[i:m.start()]))
        if m.group(1) is not None:
            out.append("<code>%s</code>" % _lt_e(m.group(1)))
        elif m.group(2) is not None:
            out.append("<strong>%s</strong>" % _lt_e(m.group(2)))
        elif m.group(4) is not None:
            text, url = m.group(3), m.group(4)
            if url.startswith("source:"):
                out.append('<sup class="lt-src" title="%s">source</sup>' % _lt_e(sources.get(url[7:], url[7:])))
            elif re.match(r"^(https?://|#|[\w./-]+$)", url) and not url.lower().startswith(("javascript:", "data:")):
                out.append('<a href="%s">%s</a>' % (_lt_e(url), _lt_e(text or url)))
            else:
                out.append(_lt_e(text))
        else:
            out.append('<span class="lt-badge">%s</span>' % _lt_e(m.group(5)))
        i = m.end()
    out.append(_lt_e(s[i:]))
    return "".join(out)


def lite_answer(text, folder):
    """An answer draft (the Markdown wf writes for archify) as a page body: (html, title, findings, notes)."""
    lines = text.splitlines()
    sources = {}
    for ln in lines:
        m = re.match(r"@source\s+(\S+)(.*)$", ln.strip())
        if m:
            sources[m.group(1)] = _lt_args(m.group(2)).get("title") or m.group(1)
    body, findings, notes = [], [], []
    title, scope, in_head, para, lst, n_fig = "", "", True, [], None, 0

    def flush():
        nonlocal para, lst
        if para:
            text_ = " ".join(para)
            if in_head and not any(b.startswith('<p class="lt-lead">') for b in body):
                body.append('<p class="lt-lead">%s</p>' % _lt_inline(text_, sources))
            else:
                body.append("<p>%s</p>" % _lt_inline(text_, sources))
            para = []
        if lst:
            kind, items = lst
            if kind == "check":
                body.append('<ul class="lt-check">%s</ul>' % "".join(
                    '<li><label><input type="checkbox"%s> %s</label></li>' % (" checked" if done else "", _lt_inline(t, sources)) for done, t in items))
            else:
                tag = "ol" if kind == "ol" or (in_head and kind == "ul") else "ul"
                body.append('<%s class="%s">%s</%s>' % (tag, "lt-reasons" if in_head else "lt-list", "".join("<li>%s</li>" % _lt_inline(t, sources) for t in items), tag))
            lst = None

    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        s = ln.strip()
        if not s:
            flush()
            i += 1
            continue
        m = re.match(r"^(#{1,3})\s+(.*?)\s*(\{#([\w-]+)\})?$", s)
        if m:
            flush()
            level, head, hid = len(m.group(1)), m.group(2), m.group(4)
            if level == 1 and not title:
                title = head
            else:
                if in_head and scope:
                    body.append('<p class="lt-scope">%s</p>' % _lt_e(scope))
                    scope = ""
                in_head = False
                body.append("<h%d%s>%s</h%d>" % (min(level, 3), (' id="%s"' % _lt_e(hid)) if hid else "", _lt_inline(head, sources), min(level, 3)))
            i += 1
            continue
        if s.startswith("@"):
            flush()
            m = re.match(r"@(\w+)\s*(.*)$", s)
            word, rest = (m.group(1), m.group(2)) if m else ("", "")
            if word == "answer":
                scope = _lt_args(rest).get("scope") or ""
            elif word == "diagram":
                parts = rest.split(None, 1)
                kind, a = (parts[0] if parts else ""), _lt_args(parts[1] if len(parts) > 1 else "")
                src = a.get("source") or ""
                path = os.path.join(folder, os.path.basename(src))
                n_fig += 1
                if kind in ("dataflow", "timeline") and src and os.path.isfile(path):
                    try:
                        with open(path, encoding="utf-8") as f:
                            doc = json.load(f)
                        fn = lite_dataflow if kind == "dataflow" else lite_timeline
                        fig, fd, nt = fn(doc, re.sub(r"[^\w-]", "", a.get("id") or "fig%d" % n_fig) or "fig%d" % n_fig)
                        if a.get("title"):
                            fig = re.sub(r"<figcaption>.*?</figcaption>", "<figcaption>%s</figcaption>" % _lt_e(a["title"]), fig, count=1)
                        page = dict(_LT_PAGES).get(os.path.basename(src))
                        body.append(fig + ('<p class="lt-open"><a href="%s">Open this diagram on its own page</a></p>' % _lt_e(page) if page else ""))
                        findings += fd
                        notes += nt
                    except (OSError, ValueError) as ex:
                        findings.append("the diagram %s could not be read: %s" % (src, type(ex).__name__))
                else:
                    findings.append("the diagram %s is not drawn: %s" % (src or "?", "no such file beside the draft" if src else "no source"))
            elif word not in ("meta", "source"):
                notes.append("@%s is not drawn by the lite renderer" % word)
            i += 1
            continue
        if s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head_row, data_rows = rows[0], [r for r in rows[1:] if not all(re.match(r"^:?-{3,}:?$", c) for c in r if c)]
            body.append('<div class="lt-tablewrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
                "".join("<th>%s</th>" % _lt_inline(c, sources) for c in head_row),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % _lt_inline(c, sources) for c in r) for r in data_rows)))
            continue
        m = re.match(r"^[-*]\s+\[( |x|X)\]\s+(.*)$", s)
        if m:
            if para or (lst and lst[0] != "check"):
                flush()
            lst = lst or ("check", [])
            lst[1].append((m.group(1) != " ", m.group(2)))
            i += 1
            continue
        m = re.match(r"^([-*]|\d+[.)])\s+(.*)$", s)
        if m:
            kind = "ul" if m.group(1) in "-*" else "ol"
            if para or (lst and lst[0] != kind):
                flush()
            lst = lst or (kind, [])
            lst[1].append(m.group(2))
            i += 1
            continue
        if lst:
            flush()
        para.append(s)
        i += 1
    flush()
    if scope:
        body.append('<p class="lt-scope">%s</p>' % _lt_e(scope))
    return "".join(body), title, findings, notes


_LT_CSS = """
:root{--bg:#ffffff;--ink:#1c2230;--muted:#667080;--band:#f5f6f8;--node:#ffffff;--stroke:#cdd3da;--line:#97a0ab;--accent:#1f5fbf;
--accent-t:#eaf1fb;--warm:#bf5a36;--warm-t:#fbefe9;--amber:#9a6d17;--amber-t:#f8f1e1;--rose:#ad4256;--rose-t:#fbecef;--green:#3a8660;
--file:#5f6f82;--file-t:#eef2f6;--soft:#f7f8fa}
@media (prefers-color-scheme:dark){:root{--bg:#13161b;--ink:#e5e8ec;--muted:#9aa3ae;--band:#1a1e25;--node:#1d222a;--stroke:#3a424e;
--line:#6f7a87;--accent:#77a5ee;--accent-t:#1b2a42;--warm:#e0825f;--warm-t:#35221b;--amber:#d4a64c;--amber-t:#302816;--rose:#e0798c;
--rose-t:#36202a;--green:#6cbf93;--file:#9db0c5;--file-t:#1f2732;--soft:#1a1e25}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.lt-main{max-width:1320px;margin:0 auto;padding:36px 28px 56px}
h1{font-size:28px;line-height:1.25;margin:0 0 18px;font-weight:650;letter-spacing:-.01em}
h2{font-size:20px;margin:44px 0 10px;font-weight:620}h3{font-size:16px;margin:0 0 6px}
code,.lt-svg text,.lt-panel pre{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
code{font-size:.92em;background:var(--soft);padding:1px 5px;border-radius:4px}
a{color:var(--accent)}.lt-sub,.lt-scope,.lt-open,.lt-sublead{color:var(--muted);font-size:13px}
.lt-lead{font-size:18px;line-height:1.55;background:var(--accent-t);padding:18px 22px;border-radius:10px;margin:0 0 16px;font-weight:520}
.lt-reasons{padding-left:22px;margin:0 0 10px}.lt-reasons li{margin:4px 0}
.lt-fig{margin:18px 0 8px}.lt-fig figcaption{font-weight:600;margin:0 0 8px}
.lt-scroll{overflow:auto;border-radius:12px;background:var(--bg);-webkit-overflow-scrolling:touch}
.lt-svg{display:block;max-width:100%;height:auto}.lt-band{fill:var(--band)}.lt-stage{font-size:11px;fill:var(--muted);text-anchor:middle;letter-spacing:.04em}
.lt-box{fill:var(--node);stroke:var(--stroke);stroke-width:1.2}.lt-bar{fill:transparent}
.lt-name{font-size:12.5px;font-weight:650;fill:var(--ink);text-anchor:middle}.lt-subt{font-size:10.5px;fill:var(--muted);text-anchor:middle}
.lt-tagt{font-size:9px;fill:var(--rose);text-anchor:end;letter-spacing:.05em;text-transform:uppercase}
.lt-t-frontend .lt-box{fill:var(--accent-t);stroke:var(--accent);stroke-width:1.8}
.lt-t-database .lt-box{fill:var(--file-t)}.lt-t-database .lt-bar{fill:var(--file)}
.lt-t-external .lt-box{fill:var(--amber-t)}.lt-t-external .lt-bar{fill:var(--amber)}
.lt-t-security .lt-box{fill:var(--rose-t)}.lt-t-security .lt-bar{fill:var(--rose)}
.lt-t-messagebus .lt-box{fill:var(--soft);stroke-dasharray:4 3}
.lt-em .lt-box{stroke:var(--accent);stroke-width:1.8}
.lt-line{fill:none;stroke:var(--line);stroke-width:1.3}.lt-hit{fill:none;stroke:transparent;stroke-width:12}
.lt-v-emphasis .lt-line,.lt-line.lt-v-emphasis{stroke:var(--accent);stroke-width:2}
.lt-v-dashed .lt-line,.lt-line.lt-v-dashed{stroke-dasharray:5 4}
.lt-head{fill:var(--line)}.lt-head.lt-v-emphasis{fill:var(--accent)}
.lt-label rect{fill:var(--bg);opacity:.92}.lt-label text{font-size:10.5px;fill:var(--muted);text-anchor:middle}
.lt-v-emphasis.lt-label text{fill:var(--accent)}
.lt-node,.lt-edge,.lt-label,.lt-ev{cursor:pointer}.lt-node:focus,.lt-ev:focus{outline:none}.lt-node:focus .lt-box{stroke:var(--accent);stroke-width:2.4}
.lt-svg.lt-focus [data-id]:not(.lt-on){opacity:.16}.lt-svg [data-id]{transition:opacity .15s}
@media (prefers-reduced-motion:reduce){.lt-svg [data-id]{transition:none}}
.lt-lane{font-size:12px;fill:var(--ink);font-weight:600}.lt-rule{stroke:var(--stroke);stroke-width:1}
.lt-evt{font-size:10.5px;fill:var(--ink);text-anchor:middle}.lt-tick{stroke:var(--stroke);stroke-width:1}
.lt-axis{font-size:10px;fill:var(--muted);text-anchor:middle}.lt-axis-note{text-anchor:end}
.lt-ev circle,.lt-ev rect,.lt-ev path:not(.lt-tick){fill:var(--line)}.lt-k-alert circle{fill:var(--warm)}.lt-k-recovery circle{fill:var(--green)}
.lt-k-change path:not(.lt-tick){fill:var(--amber)}.lt-k-action rect{fill:var(--accent)}
.lt-legend{display:flex;flex-wrap:wrap;gap:6px 18px;margin:10px 2px 0;font-size:12.5px;color:var(--muted)}
.lt-key{display:inline-flex;align-items:center;gap:7px}.lt-key svg{overflow:visible}
.lt-sw{display:inline-block;width:14px;height:12px;border-radius:3px;background:var(--node);border:1px solid var(--stroke)}
.lt-sw.lt-t-frontend{background:var(--accent-t);border-color:var(--accent)}.lt-sw.lt-t-database{background:var(--file-t);border-left:3px solid var(--file)}
.lt-sw.lt-t-external{background:var(--amber-t);border-left:3px solid var(--amber)}.lt-sw.lt-t-security{background:var(--rose-t);border-left:3px solid var(--rose)}
.lt-sw.lt-t-messagebus{background:var(--soft);border-style:dashed}
.lt-tools{margin:0 0 8px}.lt-view{font:inherit;font-size:13px;border:1px solid var(--stroke);background:var(--bg);color:var(--ink);border-radius:999px;padding:3px 12px;cursor:pointer}
.lt-view[aria-pressed=true]{background:var(--accent-t);border-color:var(--accent);color:var(--accent)}
.lt-panel{margin:12px 0 0;padding:14px 18px;background:var(--soft);border-radius:10px;font-size:14px;color:var(--muted);min-height:52px}
.lt-panel h3{color:var(--ink)}.lt-panel h4{margin:10px 0 2px;font-size:13px;color:var(--ink)}.lt-panel p{margin:4px 0;color:var(--ink)}
.lt-panel ul{margin:2px 0;padding-left:18px;color:var(--ink)}.lt-panel pre{font-size:12px;white-space:pre-wrap;word-break:break-word;margin:6px 0 0;color:var(--ink)}
.lt-panel .lt-tag{color:var(--rose);font-size:12px;text-transform:uppercase;letter-spacing:.05em}
.lt-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin:18px 0 0}
.lt-card{background:var(--soft);border-radius:10px;padding:14px 18px;font-size:13.5px}.lt-card ul{margin:0;padding-left:18px}
.lt-card h3::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px;background:var(--muted);vertical-align:1px}
.lt-dot-emerald h3::before{background:var(--green)}.lt-dot-amber h3::before{background:var(--amber)}.lt-dot-blue h3::before{background:var(--accent)}
.lt-card li{word-break:break-word}
.lt-tablewrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0}
th{text-align:left;font-weight:600;color:var(--muted);font-size:12.5px;padding:6px 12px}td{padding:8px 12px;vertical-align:top}
tbody tr:nth-child(odd){background:var(--soft)}
.lt-badge{display:inline-block;font-size:11.5px;padding:0 8px;border-radius:999px;background:var(--warm-t);color:var(--warm);margin-left:4px}
.lt-check{list-style:none;padding:0}.lt-check li{margin:6px 0}.lt-src{color:var(--muted);font-size:10px;margin-left:2px}
.lt-foot{margin-top:56px;font-size:12.5px;color:var(--muted);max-width:760px}
"""

_LT_JS = r"""
(function () {
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  document.querySelectorAll("figure.lt-fig").forEach(function (fig) {
    var data = JSON.parse(fig.querySelector("script.lt-data").textContent);
    var svg = fig.querySelector("svg.lt-svg"), panel = fig.querySelector(".lt-panel"), hint = panel.textContent;
    function marks(ids) {
      svg.classList.toggle("lt-focus", !!ids);
      svg.querySelectorAll("[data-id]").forEach(function (g) { g.classList.toggle("lt-on", !!ids && ids.indexOf(g.getAttribute("data-id")) >= 0); });
    }
    function show(parts, ids) { panel.textContent = ""; parts.forEach(function (p) { panel.appendChild(p); }); marks(ids); }
    function reset() {
      panel.textContent = hint; marks(null);
      fig.querySelectorAll(".lt-view").forEach(function (b) { b.setAttribute("aria-pressed", "false"); });
    }
    function name(k) { return (data.nodes && data.nodes[k]) ? data.nodes[k].label : k; }
    function node(id) {
      var n = data.nodes[id]; if (!n) return;
      var parts = [el("h3", null, n.label)], ids = ["n:" + id];
      parts.push(el("p", "lt-sub", n.type + (n.sub ? " · " + n.sub : "")));
      if (n.tag) parts.push(el("p", "lt-tag", n.tag));
      if (n.text) parts.push(el("p", null, n.text));
      var ins = [], outs = [];
      data.flows.forEach(function (f) {
        if (f.to === id) { ins.push(f); ids.push("f:" + f.id, "n:" + f.from); }
        if (f.from === id) { outs.push(f); ids.push("f:" + f.id, "n:" + f.to); }
      });
      [["Made from", ins, "from"], ["Used by", outs, "to"]].forEach(function (s) {
        if (!s[1].length) return;
        parts.push(el("h4", null, s[0]));
        var ul = el("ul");
        s[1].forEach(function (f) { var o = name(f[s[2]]); ul.appendChild(el("li", null, o + (f.label && f.label !== o ? " (as " + f.label + ")" : ""))); });
        parts.push(ul);
      });
      show(parts, ids);
    }
    function flow(id) {
      var f = null; data.flows.forEach(function (x) { if (x.id === id) f = x; }); if (!f) return;
      var parts = [el("h3", null, name(f.from) + " → " + name(f.to))];
      if (f.label) parts.push(el("p", "lt-sub", "passed on as " + f.label));
      if (f.payload) {
        if (f.payload.summary) parts.push(el("p", null, f.payload.summary));
        if (f.payload.sample != null) { var s = JSON.stringify(f.payload.sample, null, 1); parts.push(el("pre", null, s.length > 1600 ? s.slice(0, 1600) + "…" : s)); }
      }
      show(parts, ["f:" + id, "n:" + f.from, "n:" + f.to]);
    }
    function event(id) {
      var e = data.events[id]; if (!e) return;
      var parts = [el("h3", null, e.title), el("p", "lt-sub", e.lane + " · " + e.at)];
      if (e.detail) parts.push(el("p", null, e.detail));
      show(parts, ["e:" + id]);
    }
    function open(g) {
      var raw = g.getAttribute("data-id"), id = raw.slice(2), k = g.getAttribute("data-kind");
      if (k === "node") node(id); else if (k === "flow") flow(id); else if (k === "event") event(id);
    }
    svg.addEventListener("click", function (ev) { var g = ev.target.closest("[data-id]"); if (g) open(g); else reset(); });
    svg.addEventListener("keydown", function (ev) {
      var g = ev.target.closest && ev.target.closest("[data-id]");
      if (g && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); open(g); }
      if (ev.key === "Escape") reset();
    });
    fig.querySelectorAll(".lt-view").forEach(function (b) {
      b.addEventListener("click", function () {
        var on = b.getAttribute("aria-pressed") !== "true", v = data.views[+b.getAttribute("data-view")];
        reset();
        if (!on || !v) return;
        b.setAttribute("aria-pressed", "true");
        var ids = v.focus.map(function (k) { return "n:" + k; });
        data.flows.forEach(function (f) { if (v.focus.indexOf(f.from) >= 0 && v.focus.indexOf(f.to) >= 0) ids.push("f:" + f.id); });
        marks(ids);
        if (v.note) { panel.textContent = v.note; }
      });
    });
  });
})();
"""


def _lt_page(title, body, sub=""):
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; img-src data:">'
            '<meta name="generator" content="wf lite renderer"><title>%s</title><style>%s</style></head><body><main class="lt-main">'
            '<h1>%s</h1>%s%s<footer class="lt-foot">%s</footer></main><script>%s</script></body></html>\n'
            % (_lt_e(title), _LT_CSS, _lt_e(title), ('<p class="lt-sublead">%s</p>' % _lt_e(sub)) if sub else "", body, _LT_NOTE, _LT_JS))


def lite_folder(folder):
    """Draw every draft in `folder` as a page beside it. Returns [(page, findings, notes)] for the pages written."""
    done = []
    for src, page in _LT_PAGES:
        path = os.path.join(folder, src)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        if src.endswith(".md"):
            body, title, findings, notes = lite_answer(raw, folder)
            sub = ""
        else:
            try:
                doc = json.loads(raw)
            except ValueError as ex:
                done.append((page, ["%s is not JSON: %s" % (src, ex)], []))
                continue
            fn = lite_dataflow if src.startswith("lineage") else lite_timeline
            body, findings, notes = fn(doc, "lineage" if src.startswith("lineage") else "history")
            title = (doc.get("meta") or {}).get("title") or src
            sub = "Drawn from the record by wf"
            body = re.sub(r"<figcaption>.*?</figcaption>", "", body, count=1)
        with open(os.path.join(folder, page), "w", encoding="utf-8") as f:
            f.write(_lt_page(title or page, body, sub))
        done.append((page, findings, notes))
    return done


def lite_report(done, folder):
    """What `wf lite` and `wf archify --lite` print about the pages they wrote."""
    for page, findings, notes in done:
        print("  %-22s %s" % (page, "checked: %d %s" % (len(findings), "finding" if len(findings) == 1 else "findings")))
        for x in findings[:8]:
            print("    finding: %s" % tty(x, 200))
        for x in notes[:4]:
            print("    note: %s" % tty(x, 200))
    print("lite pages are a fallback; for pages people rely on, archify (https://archify.si) is recommended")
    return 1 if any(f for _p, f, _n in done) else 0


@command("lite", "draw the drafts `wf archify` wrote as offline pages, without archify (a fallback; archify is recommended)",
         arg("folder", nargs="+", help="a folder of drafts: lineage.dataflow.json, runs.timeline.json, answer.archify.md"))
def cmd_lite(a):
    rc = 0
    for one in a.folder:
        folder = os.path.abspath(one)
        done = lite_folder(folder) if os.path.isdir(folder) else []
        if not done:
            print("wf lite: no drafts in %s; write them with wf archify" % tty(one, 200), file=sys.stderr)
            rc = 1
            continue
        print("wf lite: %d pages in %s" % (len(done), tty(os.path.relpath(folder), 200)))
        rc = max(rc, lite_report(done, folder))
    return rc

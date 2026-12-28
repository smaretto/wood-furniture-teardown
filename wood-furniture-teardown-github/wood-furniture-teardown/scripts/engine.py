"""Geometry engine: turns a furniture spec into solids with real joinery.

Units mm. Z up, X width (left to right seen from the front), Y depth, front faces -Y.
Every number in the dashboard, cut list and CAD file is derived from the solids made here.
"""
import math
import cadquery as cq
import numpy as np

AX = "xyz"
EPS = 0.6            # contact tolerance, mm
HOUSED = {"mortise_tenon", "bridle", "dado", "groove", "rabbet", "tongue_groove"}
KEYED = {"dowel", "loose_tenon", "biscuit"}
CORNER = {"dovetail", "box_joint", "miter", "half_lap", "notch"}
SURFACE = {"glue", "butt", "screw", "pocket_screw", "button", "bracket", "bolt", "hinge", "slide", "rest"}
ALL_TYPES = HOUSED | KEYED | CORNER | SURFACE


class SpecError(Exception):
    pass


# ---------- small helpers ----------
def box(lo, hi):
    d = [hi[i] - lo[i] for i in range(3)]
    if min(d) <= 1e-6:
        raise SpecError(f"zero or negative size box {lo} {hi}")
    return cq.Solid.makeBox(*d, cq.Vector(*lo))


def bb(s):
    b = s.BoundingBox(1e-3)
    return [b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]


def vol(s):
    try:
        return s.Volume()
    except Exception:
        return 0.0


def inter(a, b):
    r = a.intersect(b)
    return r if r is not None and vol(r) > 1e-3 else None


def parse_dir(d):
    if not d or len(d) != 2 or d[0] not in "+-" or d[1] not in AX:
        raise SpecError(f"dir must look like '+x' or '-z', got {d!r}")
    return AX.index(d[1]), 1 if d[0] == "+" else -1


def rot(shape, r, inverse=False):
    if not r:
        return shape
    ang, piv = r["deg"], cq.Vector(*r["pivot"])
    seq = [(0, ang[0]), (1, ang[1]), (2, ang[2])]
    if inverse:
        seq = [(i, -a) for i, a in reversed(seq)]
    for i, a in seq:
        if a:
            e = [0, 0, 0]
            e[i] = 1
            shape = shape.rotate(piv, piv + cq.Vector(*e), a)
    return shape


def rot_vec(v, r, inverse=False):
    if not r:
        return list(v)
    v = np.array(v, float)
    seq = [(0, r["deg"][0]), (1, r["deg"][1]), (2, r["deg"][2])]
    if inverse:
        seq = [(i, -a) for i, a in reversed(seq)]
    for i, a in seq:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        j, k = (i + 1) % 3, (i + 2) % 3
        v[j], v[k] = c * v[j] - s * v[k], s * v[j] + c * v[k]
    return v.tolist()


def prism(points, axis, lo, hi):
    """Extrude an outline given in the two axes other than `axis` (xyz order).
    A point is [u, v] for a straight line to it, or [u, v, mu, mv] for an arc to it through (mu, mv)."""
    o = [i for i in range(3) if i != axis]

    def at(u, v):
        p = [0, 0, 0]
        p[o[0]], p[o[1]], p[axis] = u, v, lo
        return cq.Vector(*p)
    edges, prev = [], at(*points[-1][:2])
    for q in points:
        cur = at(*q[:2])
        if (cur - prev).Length > 1e-6:
            edges.append(cq.Edge.makeThreePointArc(prev, at(*q[2:4]), cur) if len(q) == 4 else cq.Edge.makeLine(prev, cur))
        prev = cur
    w = cq.Wire.assembleEdges(edges)
    n = [0, 0, 0]
    n[axis] = hi - lo
    return cq.Solid.extrudeLinear(w, [], cq.Vector(*n))


# ---------- part bodies ----------
def make_part(p):
    kind = p.get("shape", "box")
    if kind == "profile":
        pr = p["profile"]
        axis = ({0, 1, 2} - {AX.index(c) for c in pr["plane"]}).pop()
        s = prism(pr["points"], axis, pr["from"], pr["to"])
        if pr["plane"] != "".join(sorted(pr["plane"])):
            raise SpecError(f"{p['id']}: profile plane must be xy, xz or yz")
    else:
        at, size = p["at"], p["size"]
        hi = [at[i] + size[i] for i in range(3)]
        if kind == "box":
            s = box(at, hi)
        elif kind == "taper":
            t = p["taper"]
            ax, sg = parse_dir(t["toward"])
            o = [i for i in range(3) if i != ax]
            start = t.get("start", 0)     # length left square before the taper begins
            al = t.get("align", ["center", "center"])
            def rect(lo2, hi2, h):
                pts = []
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    q = [0, 0, 0]
                    q[o[0]], q[o[1]], q[ax] = (lo2[0], hi2[0])[u], (lo2[1], hi2[1])[v], h
                    pts.append(cq.Vector(*q))
                return cq.Wire.makePolygon(pts, close=True)
            lo2, hi2 = [at[o[0]], at[o[1]]], [hi[o[0]], hi[o[1]]]
            e_lo, e_hi = [], []
            for k in range(2):
                e = t["end"][k]
                if al[k] == "min":
                    a = lo2[k]
                elif al[k] == "max":
                    a = hi2[k] - e
                else:
                    a = (lo2[k] + hi2[k] - e) / 2
                e_lo.append(a); e_hi.append(a + e)
            h0 = at[ax] if sg > 0 else hi[ax]
            h1 = hi[ax] if sg > 0 else at[ax]
            hs = h0 + sg * start
            s = cq.Solid.makeLoft([rect(lo2, hi2, hs), rect(e_lo, e_hi, h1)], True)
            if start:
                a, b = list(at), list(hi)
                a[ax], b[ax] = min(h0, hs), max(h0, hs)
                s = s.fuse(box(a, b)).clean()
        elif kind == "turned":
            t = p["turned"]
            ax, sg = parse_dir(t.get("toward", "-z"))
            o = [i for i in range(3) if i != ax]
            c = [0, 0, 0]
            c[o[0]], c[o[1]] = (at[o[0]] + hi[o[0]]) / 2, (at[o[1]] + hi[o[1]]) / 2
            c[ax] = at[ax] if sg > 0 else hi[ax]
            n = [0, 0, 0]
            n[ax] = sg
            r1, r2 = t["d1"] / 2, t["d2"] / 2
            V, N = cq.Vector(*c), cq.Vector(*n)
            if abs(r1 - r2) < 1e-6:
                s = cq.Solid.makeCylinder(r1, size[ax], V, N)
            else:
                s = cq.Solid.makeCone(r1, r2, size[ax], V, N)
        else:
            raise SpecError(f"{p['id']}: unknown shape {kind}")
    for c in p.get("cutouts", []):
        if "box" in c:
            b = c["box"]
            s = s.cut(box(b[:3], b[3:]))
        elif "cyl" in c:
            k = c["cyl"]
            ax = AX.index(k["axis"])
            o = [i for i in range(3) if i != ax]
            q, n = [0, 0, 0], [0, 0, 0]
            q[o[0]], q[o[1]], q[ax] = k["center"][0], k["center"][1], k["from"]
            n[ax] = 1
            s = s.cut(cq.Solid.makeCylinder(k["d"] / 2, k["to"] - k["from"], cq.Vector(*q), cq.Vector(*n)))
    if p.get("round"):
        lo, hi = bb(s)
        L = max(range(3), key=lambda i: hi[i] - lo[i])
        try:
            w = cq.Workplane(obj=s)
            s = (w.edges() if p.get("round_all") else w.edges("|" + AX[L].upper())).fillet(p["round"]).val()
        except Exception:
            p.setdefault("_warn", []).append("edge rounding could not be modelled, shown square")
    return s


# ---------- contact detection ----------
def detect(A, B, j):
    """How A enters B. Returns dict(axis, sign, rect lo/hi, entry, region)."""
    I = inter(A, B)
    alo, ahi = bb(A)
    blo, bhi = bb(B)
    if I is not None and vol(I) > 5:
        lo, hi = bb(I)
        if j.get("dir"):
            ax, sg = parse_dir(j["dir"])
        else:
            c = []
            for i in range(3):
                if alo[i] < blo[i] - EPS and ahi[i] <= bhi[i] + EPS:
                    c.append((ahi[i] - alo[i], i, 1))
                if ahi[i] > bhi[i] + EPS and alo[i] >= blo[i] - EPS:
                    c.append((ahi[i] - alo[i], i, -1))
            if not c:
                c = [(ahi[i] - alo[i], i, 1) for i in range(3)]
            _, ax, sg = max(c)
        return dict(axis=ax, sign=sg, lo=lo, hi=hi, entry=lo[ax] if sg > 0 else hi[ax], pen=True)
    best, gaps = None, []
    for i in range(3):
        o = [k for k in range(3) if k != i]
        for sg, g in ((1, blo[i] - ahi[i]), (-1, alo[i] - bhi[i])):
            ov = [min(ahi[k], bhi[k]) - max(alo[k], blo[k]) for k in o]
            gaps.append((g, AX[i], min(ov)))
            if abs(g) <= EPS and min(ov) > 0.5:
                if j.get("dir") and parse_dir(j["dir"]) != (i, sg):
                    continue
                area = ov[0] * ov[1]
                if best is None or area > best[0]:
                    best = (area, i, sg)
    if best is None and A.distance(B) <= EPS:
        # curved faces: they touch although neither has a flat contact plane
        if j.get("dir"):
            ax, sg = parse_dir(j["dir"])
        else:
            ca, cb = A.Center().toTuple(), B.Center().toTuple()
            ov = [min(ahi[k], bhi[k]) - max(alo[k], blo[k]) for k in range(3)]
            ax = min(range(3), key=lambda k: ov[k])
            sg = 1 if cb[ax] >= ca[ax] else -1
        lo = [max(alo[k], blo[k]) for k in range(3)]; hi = [min(ahi[k], bhi[k]) for k in range(3)]
        return dict(axis=ax, sign=sg, lo=lo, hi=hi, entry=(lo[ax] + hi[ax]) / 2, pen=False, curved=True)
    if best is None:
        sep = max(gaps)
        raise SpecError(f"joint {j['id']}: {j['a']} and {j['b']} do not touch "
                        f"(largest gap {sep[0]:.1f} mm along {sep[1]})")
    _, ax, sg = best
    plane = ahi[ax] if sg > 0 else alo[ax]
    # refine the contact rectangle on thin slabs, so tapered and shaped parts are right
    def slab(S, lo, hi, side):
        a = [v - 1 for v in lo]; b = [v + 1 for v in hi]
        a[ax], b[ax] = (plane - 0.4, plane + 0.01) if side < 0 else (plane - 0.01, plane + 0.4)
        r = inter(S, box(a, b))
        return bb(r) if r is not None else (lo, hi)
    sa, sb = slab(A, alo, ahi, -sg), slab(B, blo, bhi, sg)
    lo = [max(sa[0][k], sb[0][k]) for k in range(3)]
    hi = [min(sa[1][k], sb[1][k]) for k in range(3)]
    lo[ax] = hi[ax] = plane
    return dict(axis=ax, sign=sg, lo=lo, hi=hi, entry=plane, pen=False)


def b_extent(B, c):
    """Thickness of B behind the contact rectangle."""
    ax, sg = c["axis"], c["sign"]
    lo, hi = list(c["lo"]), list(c["hi"])
    for k in range(3):
        if k != ax:
            m, h = (lo[k] + hi[k]) / 2, max((hi[k] - lo[k]) / 2 * 0.9, 0.3)
            lo[k], hi[k] = m - h, m + h
    lo[ax], hi[ax] = (c["entry"], c["entry"] + 1e4) if sg > 0 else (c["entry"] - 1e4, c["entry"])
    r = inter(B, box(lo, hi))
    if r is None:
        return 0
    a, b = bb(r)
    return (b[ax] - c["entry"]) if sg > 0 else (c["entry"] - a[ax])


def spread(lo, hi, n, w):
    """n centres evenly placed in lo..hi with half-pitch margins."""
    L = hi - lo
    if n == 1:
        return [(lo + hi) / 2]
    m = max(w / 2 + min(12, L * 0.08), L / (2 * n) * 0.8)
    return [lo + m + i * (L - 2 * m) / (n - 1) for i in range(n)]


def tongue_box(c, minor, major, tl, th, wl, wh, d0, d1):
    ax, sg = c["axis"], c["sign"]
    lo, hi = [0] * 3, [0] * 3
    lo[minor], hi[minor], lo[major], hi[major] = tl, th, wl, wh
    a, b = c["entry"] + sg * d0, c["entry"] + sg * d1
    lo[ax], hi[ax] = min(a, b), max(a, b)
    return box(lo, hi), (lo, hi)


def r1(x):
    return round(x * 2) / 2


def build(spec, log):
    """Returns (parts, joints, connectors). `log(level, code, text)` collects findings."""
    parts = {}
    for p in spec["parts"]:
        if p["id"] in parts:
            raise SpecError(f"duplicate part id {p['id']}")
        base = make_part(p)
        r = p.get("rotate")
        world = rot(base, r)
        if p.get("trim"):                       # cut level, for splayed legs: {"z": [0, 700]}
            lo, hi = [-1e5] * 3, [1e5] * 3
            for ax, (u, v) in p["trim"].items():
                lo[AX.index(ax)], hi[AX.index(ax)] = u, v
            world = world.intersect(box(lo, hi))
            base = rot(world, r, True)
        parts[p["id"]] = dict(spec=p, local=base, base=world, rot=r, adds=[], subs=[], copes=[], feats=[])
        for w in p.pop("_warn", []):
            log("info", "shape", f"{p['name']}: {w}")
    joints, connectors = [], []
    for n, j in enumerate(spec.get("joints", [])):
        j.setdefault("id", f"J{n + 1}")
        t = j["type"]
        if t not in ALL_TYPES:
            raise SpecError(f"joint {j['id']}: unknown type {t}. Known: {', '.join(sorted(ALL_TYPES))}")
        for k in "ab":
            if j[k] not in parts:
                raise SpecError(f"joint {j['id']}: no part called {j[k]}")
        PA, PB = parts[j["a"]], parts[j["b"]]
        # work in A's own frame if A is rotated, so a tenon follows a splayed leg
        fr = PA["rot"] if j.get("frame", "a") == "a" else None
        A, B = rot(PA["base"], fr, True), rot(PB["base"], fr, True)
        J = dict(id=j["id"], type=t, a=j["a"], b=j["b"], spec=j, dims={}, tongues=[])
        if t in ("slide", "hinge", "rest", "bracket") and j.get("dir"):
            ax, sg = parse_dir(j["dir"])
            la, ha = bb(A); lb, hb = bb(B)
            gap = max(max(la[i] - hb[i], lb[i] - ha[i]) for i in range(3))
            if gap > 30:
                raise SpecError(f"joint {j['id']}: {j['a']} and {j['b']} are {gap:.0f} mm apart")
            c = dict(axis=ax, sign=sg, lo=[max(la[i], lb[i]) for i in range(3)], hi=[min(ha[i], hb[i]) for i in range(3)],
                     entry=0, pen=False)
        else:
            c = detect(A, B, j)
        ax, sg = c["axis"], c["sign"]
        o = [k for k in range(3) if k != ax]
        ext = [c["hi"][k] - c["lo"][k] for k in range(3)]
        minor, major = sorted(o, key=lambda k: ext[k])
        dirv = [0, 0, 0]
        dirv[ax] = sg
        depth = 0
        back = lambda s: rot(s, fr)

        if c.get("curved") and t in HOUSED | KEYED:
            raise SpecError(f"joint {j['id']}: {t} on a curved contact: let {j['a']} run into {j['b']} by 5 to 15 mm so the engine can fit it to the curve")
        if t in HOUSED:
            thick = b_extent(B, c)
            through = j.get("through", t == "bridle")
            if thick < 1:
                raise SpecError(f"joint {j['id']}: no wood of {j['b']} behind the contact")
            dflt = thick if through else (r1(thick * 2 / 3) if t == "mortise_tenon" else r1(min(thick / 3, 10)))
            depth = thick if through else j.get("depth", dflt)
            left = thick - depth
            if depth > thick + EPS:
                log("error", "depth", f"{j['id']}: {t} is {depth:.0f} mm deep but {PB['spec']['name']} is only {thick:.0f} mm there")
            elif not through and left < 4:
                log("warn", "thin", f"{j['id']}: only {left:.1f} mm of {PB['spec']['name']} left behind the {t.replace('_', ' ')}")
            if t in ("mortise_tenon", "bridle"):
                th = j.get("thickness", max(6, round(ext[minor] / 3)))
                sh = j.get("shoulder", 0 if t == "bridle" else min(10, r1(ext[major] * 0.15)))
            else:
                th = j.get("thickness", ext[minor])
                sh = j.get("shoulder", 0)
            sh = sh if isinstance(sh, list) else [sh, sh]
            off = j.get("offset", 0)
            m = (c["lo"][minor] + c["hi"][minor]) / 2 + off
            wl, wh = c["lo"][major] + sh[0], c["hi"][major] - sh[1]
            if wh - wl < 3 or th > ext[minor] + 0.1:
                raise SpecError(f"joint {j['id']}: tongue does not fit a {ext[minor]:.0f} x {ext[major]:.0f} mm contact")
            cnt = j.get("count", 1)
            cells = [(wl, wh)]
            if cnt > 1:
                g = (wh - wl) / (2 * cnt - 1)
                cells = [(wl + 2 * i * g, wl + (2 * i + 1) * g) for i in range(cnt)]
            root = -min(8, (max(bb(A)[1][ax] - bb(A)[0][ax], 2)) / 3)
            for a0, a1 in cells:
                sock, dims = tongue_box(c, minor, major, m - th / 2, m + th / 2, a0, a1, 0, depth)
                # overlap a little into A so the solids merge, but never refill grooves already cut in A
                foot = inter(tongue_box(c, minor, major, m - th / 2, m + th / 2, a0, a1, root, 0)[0], A)
                s = sock.fuse(foot) if foot is not None else sock
                PA["adds"].append((J["id"], back(s)))
                PB["subs"].append((J["id"], back(sock)))
                J["tongues"].append(back(sock))
            if c["pen"]:
                PA["copes"].append(PB["base"])
            J["dims"] = dict(thickness=round(th, 1), width=round(cells[0][1] - cells[0][0], 1), depth=round(depth, 1), count=cnt, through=bool(through))
            nice = {"mortise_tenon": ("tenon", "mortise"), "bridle": ("tenon", "open mortise")}.get(t, ("tongue", t.replace("_", " ")))
            for q, s in zip(cells, J["tongues"][-len(cells):]):
                PA["feats"].append(dict(joint=J["id"], kind=nice[0], other=j["b"], solid=s))
                PB["feats"].append(dict(joint=J["id"], kind=nice[1], other=j["a"], solid=s))

        elif t in KEYED:
            cnt = j.get("count", 2 if t != "dowel" else max(2, round(ext[major] / 60)))
            thB = b_extent(B, c)
            dB = j.get("depth", r1(min(thB * 0.66, 25 if t != "biscuit" else 10)))
            dA = j.get("depth_a", j.get("depth", 25 if t != "biscuit" else 10))
            if thB - dB < 3:
                log("warn", "thin", f"{j['id']}: only {thB - dB:.1f} mm of {PB['spec']['name']} left behind the {t.replace('_', ' ')} holes")
            if t == "dowel":
                w = th = j.get("diameter", min([6, 8, 10, 12], key=lambda d: abs(d - ext[minor] / 2.5)))
            else:
                th = j.get("thickness", min([4, 5, 6, 8, 10], key=lambda d: abs(d - ext[minor] / 3)))
                w = j.get("width", min(40, ext[major] * 0.6 / cnt))
            m = (c["lo"][minor] + c["hi"][minor]) / 2 + j.get("offset", 0)
            for i, x in enumerate(spread(c["lo"][major], c["hi"][major], cnt, w)):
                # follow curved or tapered edges: centre each one on the wood actually there
                l2, h2 = [v - 1 for v in c["lo"]], [v + 1 for v in c["hi"]]
                l2[major], h2[major] = x - w / 2, x + w / 2
                e1, e2 = c["entry"] - sg * 3, c["entry"]
                l2[ax], h2[ax] = min(e1, e2), max(e1, e2)
                here = [inter(A, box(l2, h2))]
                l2[ax], h2[ax] = min(e2, e2 + sg * 3), max(e2, e2 + sg * 3)
                here.append(inter(B, box(l2, h2)))
                if None in here:
                    raise SpecError(f"joint {j['id']}: {t} {i + 1} of {cnt} would land where there is no wood. Change count or split the joint.")
                m = (max(bb(q)[0][minor] for q in here) + min(bb(q)[1][minor] for q in here)) / 2 + j.get("offset", 0)
                if t == "dowel":
                    q, nn = [0, 0, 0], [0, 0, 0]
                    q[minor], q[major], q[ax] = m, x, c["entry"] - sg * dA
                    nn[ax] = sg
                    s = cq.Solid.makeCylinder(w / 2, dA + dB, cq.Vector(*q), cq.Vector(*nn))
                else:
                    s, _ = tongue_box(c, minor, major, m - th / 2, m + th / 2, x - w / 2, x + w / 2, -dA, dB)
                s = back(s)
                PA["subs"].append((J["id"], s)); PB["subs"].append((J["id"], s))
                J["tongues"].append(s)
                connectors.append(dict(joint=J["id"], a=j["a"], b=j["b"], solid=s, kind=t))
                hole = {"dowel": "dowel hole", "loose_tenon": "loose tenon mortise", "biscuit": "biscuit slot"}[t]
                for P, other, d in ((PA, j["b"], dA), (PB, j["a"], dB)):
                    P["feats"].append(dict(joint=J["id"], kind=hole, other=other, solid=s, clip=True))
            if c["pen"]:
                PA["copes"].append(PB["base"])
            depth = dA
            J["dims"] = dict(count=cnt, thickness=th, depth_a=dA, depth_b=dB)
            if t == "dowel":
                J["dims"]["diameter"] = w
            else:
                J["dims"]["width"] = round(w, 1)

        elif t in CORNER:
            I = inter(A, B)
            if I is None:
                raise SpecError(f"joint {j['id']}: a {t} needs both parts drawn full length so they overlap at the corner; {j['a']} and {j['b']} do not")
            lo, hi = bb(I)
            R = box(lo, hi)
            la, ha = bb(A); lb, hb = bb(B)
            beyond = lambda l, h, k: (l[k] < lo[k] - EPS, h[k] > hi[k] + EPS)
            if t == "notch":
                if not j.get("dir"):
                    raise SpecError(f"joint {j['id']}: notch needs dir, the way {j['a']} travels onto {j['b']}")
                k, sg2 = parse_dir(j["dir"])
                PA["subs"].append((J["id"], PB["base"]))
                PA["feats"].append(dict(joint=J["id"], kind="notch", other=j["b"], solid=back(R)))
                dirv = [0, 0, 0]
                dirv[k] = sg2
                depth = hi[k] - lo[k]
                o2 = [i for i in range(3) if i != k]
                J["dims"] = dict(depth=round(depth, 1), width=round(min(hi[i] - lo[i] for i in o2), 1))
            elif t == "half_lap":
                cand = [k for k in range(3) if not any(beyond(la, ha, k)) and not any(beyond(lb, hb, k))]
                k = AX.index(j["lap_axis"]) if j.get("lap_axis") else (min(cand, key=lambda i: hi[i] - lo[i]) if cand else None)
                if k is None:
                    raise SpecError(f"joint {j['id']}: cannot tell the lap axis, set lap_axis")
                mid = (lo[k] + hi[k]) / 2
                up = j.get("a_keeps", "+") == "+"
                h2, l2 = list(hi), list(lo)
                h2[k] = mid; l2[k] = mid
                low, high = box(lo, h2), box(l2, hi)
                PA["subs"].append((J["id"], back(low if up else high)))
                PB["subs"].append((J["id"], back(high if up else low)))
                PA["feats"].append(dict(joint=J["id"], kind="half lap", other=j["b"], solid=back(low if up else high)))
                PB["feats"].append(dict(joint=J["id"], kind="half lap", other=j["a"], solid=back(high if up else low)))
                dirv = [0, 0, 0]
                dirv[k] = -1 if up else 1
                depth = (hi[k] - lo[k]) / 2
                J["dims"] = dict(depth=round(depth, 1))
            else:
                def body_axis(l, h, ol, oh):
                    best = None
                    for k in range(3):
                        d0, d1 = lo[k] - l[k], h[k] - hi[k]
                        other = max(lo[k] - ol[k], oh[k] - hi[k])
                        if max(d0, d1) > 8 and min(d0, d1) <= 6 and other <= 6 and (best is None or max(d0, d1) > best[0]):
                            best = (max(d0, d1), k, -1 if d0 > d1 else 1)
                    if best is None:
                        raise SpecError(f"joint {j['id']}: {t} needs an L corner where {j['a']} and {j['b']} each end at the other")
                    return best[1:]
                q, sq = body_axis(la, ha, lb, hb)       # A's length axis, side its body leaves by
                pax, sp = body_axis(lb, hb, la, ha)     # B's length axis
                w = ({0, 1, 2} - {q, pax}).pop()
                if t == "miter":
                    oo = [i for i in range(3) if i != w]
                    nearA, farA = (hi[q], lo[q]) if sq > 0 else (lo[q], hi[q])
                    nearB, farB = (hi[pax], lo[pax]) if sp > 0 else (lo[pax], hi[pax])
                    mk = lambda Q, P: (Q, P) if oo[0] == q else (P, Q)
                    triA = prism([mk(nearA, nearB), mk(farA, farB), mk(nearA, farB)], w, lo[w], hi[w])
                    triB = prism([mk(nearA, nearB), mk(farA, farB), mk(farA, nearB)], w, lo[w], hi[w])
                    PA["subs"].append((J["id"], back(triB))); PB["subs"].append((J["id"], back(triA)))
                    dirv = [0, 0, 0]
                    dirv[q] = -sq * 0.7; dirv[pax] = sp * 0.7
                    J["dims"] = dict(angle=45, thickness=round(hi[pax] - lo[pax], 1))
                    PA["feats"].append(dict(joint=J["id"], kind="mitre", other=j["b"], solid=back(triB)))
                    PB["feats"].append(dict(joint=J["id"], kind="mitre", other=j["a"], solid=back(triA)))
                else:
                    W = hi[w] - lo[w]
                    lap = j.get("lap", 0)
                    ln = hi[q] - lo[q] - lap
                    root = hi[q] if sq > 0 else lo[q]
                    end = root - sq * ln
                    cnt = j.get("count", max(2, round(W / 40)) if t == "dovetail" else max(3, round(W / 20) // 2 * 2 + 1))
                    T = []
                    oo = [i for i in range(3) if i != pax]
                    if t == "dovetail":
                        flare = ln / j.get("slope", 7)
                        pin = j.get("pin", max(6, W / cnt * 0.25))
                        tail = (W - pin * (cnt + 1)) / cnt     # width at the root
                        if tail < 6:
                            raise SpecError(f"joint {j['id']}: {cnt} dovetails do not fit in {W:.0f} mm")
                        for i in range(cnt):
                            a0 = lo[w] + pin + i * (tail + pin)
                            a1 = a0 + tail
                            pts = [(root, a0), (root, a1), (end, a1 + flare), (end, a0 - flare)]
                            T.append(prism([(x, y) if oo[0] == q else (y, x) for x, y in pts], pax, lo[pax], hi[pax]))
                    else:
                        f = W / cnt
                        for i in range(0, cnt, 2):
                            l3, h3 = list(lo), list(hi)
                            l3[w], h3[w] = lo[w] + i * f, lo[w] + (i + 1) * f
                            l3[q], h3[q] = min(root, end), max(root, end)
                            T.append(box(l3, h3))
                    keep = T[0]
                    for x in T[1:]:
                        keep = keep.fuse(x)
                    PA["subs"].append((J["id"], back(R.cut(keep))))
                    PB["subs"].append((J["id"], back(keep)))
                    dirv = [0, 0, 0]
                    dirv[pax] = sp          # the tail board travels along the pin board's length
                    depth = hi[pax] - lo[pax]
                    J["dims"] = dict(count=cnt, depth=round(ln, 1), slope=j.get("slope", 7)) if t == "dovetail" else dict(count=cnt, finger=round(f, 1), depth=round(ln, 1))
                    n1, n2 = ("tails", "pins") if t == "dovetail" else ("fingers", "fingers")
                    PA["feats"].append(dict(joint=J["id"], kind=n1, other=j["b"], solid=back(R)))
                    PB["feats"].append(dict(joint=J["id"], kind=n2, other=j["a"], solid=back(R)))
        else:
            if t != "slide" and c["pen"]:
                raise SpecError(f"joint {j['id']}: {t} parts must only touch, but {j['a']} and {j['b']} overlap")
            if t not in ("slide", "rest", "hinge", "bracket"):
                # how much of the faces really meet: nudge A into B and measure the slice
                v = [0, 0, 0]
                v[ax] = sg * 0.3
                I = inter(A.translate(cq.Vector(*v)), B)
                got = (vol(I) / 0.3) if I else 0
                area = max(ext[o[0]] * ext[o[1]], 1)
                if got < 0.2 * area:
                    log("warn", "contact", f"{j['id']}: {PA['spec']['name']} ({j['a']}) meets {PB['spec']['name']} ({j['b']}) on only {100 * got / area:.0f} percent of its face. Shape it to fit or add a packer.")
            J["dims"] = dict(count=j["count"]) if j.get("count") else {}
            depth = (bb(A)[1][ax] - bb(A)[0][ax]) if t == "slide" else 0
        J["dir"] = rot_vec(dirv, fr)
        J["depth"] = depth
        lo, hi = c["lo"], c["hi"]
        J["center"] = rot_point([(lo[k] + hi[k]) / 2 for k in range(3)], fr)
        joints.append(J)

    # apply: base minus copes, plus tongues, minus sockets
    for pid, P in parts.items():
        s = P["base"]
        for c in P["copes"]:
            s = s.cut(c)
        if P["adds"]:
            s = s.fuse(*[x for _, x in P["adds"]])
        P["blank"] = rot(s, P["rot"], True)       # what is sawn to size before the joints are cut
        for _, x in P["subs"]:
            s = s.cut(x)
        try:
            s = s.clean()
        except Exception:
            pass
        sol = s.Solids()
        if not sol or vol(s) < 1:
            raise SpecError(f"{pid}: nothing left after cutting the joints")
        if len(sol) > 1:
            big = sorted(sol, key=vol, reverse=True)
            if vol(big[1]) > 20:
                log("error", "split", f"{P['spec']['name']} ({pid}) is cut into {len(sol)} pieces by its joints")
            s = big[0]
        P["final"] = s
        P["local_final"] = rot(s, P["rot"], True)
    check(spec, parts, joints, connectors, log)
    return parts, joints, connectors


def rot_point(p, r):
    if not r:
        return p
    d = [p[i] - r["pivot"][i] for i in range(3)]
    d = rot_vec(d, r)
    return [d[i] + r["pivot"][i] for i in range(3)]


def boxes_hit(a, b, tol=0.05):
    return all(a[0][k] < b[1][k] - tol and b[0][k] < a[1][k] - tol for k in range(3))


def check(spec, parts, joints, connectors, log):
    ids = list(parts)
    B = {i: bb(parts[i]["final"]) for i in ids}
    name = lambda i: f"{parts[i]['spec']['name']} ({i})"
    for n, a in enumerate(ids):
        for b in ids[n + 1:]:
            if boxes_hit(B[a], B[b]):
                I = inter(parts[a]["final"], parts[b]["final"])
                if I is not None and vol(I) > 30:
                    lo, hi = bb(I)
                    log("error", "overlap", f"{name(a)} and {name(b)} occupy the same space: "
                        f"{' x '.join(f'{hi[k] - lo[k]:.0f}' for k in range(3))} mm around "
                        f"({', '.join(f'{(lo[k] + hi[k]) / 2:.0f}' for k in range(3))}). Move one or declare the joint.")
    for c in connectors:
        out = c["solid"].cut(parts[c["a"]]["base"]).cut(parts[c["b"]]["base"])
        if vol(out) > 0.03 * vol(c["solid"]):
            log("error", "pokes_out", f"{c['joint']}: a {c['kind'].replace('_', ' ')} between {name(c['a'])} and {name(c['b'])} comes out through the surface")
    T = [(J["id"], J["a"], J["b"], s) for J in joints for s in J["tongues"]]
    TB = [bb(s) for *_, s in T]
    seen = set()
    for i in range(len(T)):
        for k in range(i + 1, len(T)):
            if T[i][0] == T[k][0] or T[i][1] == T[k][1] or (T[i][0], T[k][0]) in seen or not boxes_hit(TB[i], TB[k]):
                continue
            I = inter(T[i][3], T[k][3])
            if I is not None and vol(I) > 5:
                seen.add((T[i][0], T[k][0]))
                log("error", "tenons_meet", f"{T[i][0]} and {T[k][0]} run into each other inside a shared part "
                    f"({name(T[i][2])}). Shorten them, offset one, or set different heights.")
    # connectivity
    adj = {i: set() for i in ids}
    for J in joints:
        adj[J["a"]].add(J["b"]); adj[J["b"]].add(J["a"])
    seen, st = set(), [ids[0]]
    while st:
        x = st.pop()
        if x not in seen:
            seen.add(x); st += adj[x]
    for i in ids:
        if i not in seen:
            log("error", "floating", f"{name(i)} is not joined to the rest")
    # size and floor
    lo = [min(B[i][0][k] for i in ids) for k in range(3)]
    hi = [max(B[i][1][k] for i in ids) for k in range(3)]
    want = spec["meta"].get("overall")
    got = [hi[k] - lo[k] for k in range(3)]
    if want:
        for k, lab in enumerate(("width", "depth", "height")):
            if want[k] and abs(got[k] - want[k]) > 2:
                log("error", "overall", f"overall {lab} is {got[k]:.0f} mm, the spec says {want[k]:.0f}")
    if abs(lo[2]) > 0.5 and not spec["meta"].get("wall_mounted"):
        log("warn", "floor", f"lowest point is at z={lo[2]:.1f}, not on the floor")
    feet = [B[i] for i in ids if B[i][0][2] < lo[2] + 1]
    if feet and not spec["meta"].get("wall_mounted"):
        fy = max(f[1][1] for f in feet) - min(f[0][1] for f in feet)
        roles = {h.get("role") for h in spec.get("hardware", [])}
        drawers = any(J["type"] == "slide" for J in joints)
        if "anti_tip" not in roles and (got[2] > 3 * max(fy, 1) or (drawers and got[2] > 760)):
            log("warn", "tipping", f"{got[2]:.0f} mm tall on a {fy:.0f} mm deep footprint{' with drawers' if drawers else ''}: add a wall fixing (hardware role anti_tip)")
    mats = {m["id"]: m for m in spec["materials"]}
    for i, P in parts.items():
        s = P["spec"]
        m = mats.get(s["material"])
        if m is None:
            raise SpecError(f"{i}: unknown material {s['material']}")
        P["dims"] = dims_of(P, m)
        L, W, Th = P["dims"]["L"], P["dims"]["W"], P["dims"]["T"]
        if m["kind"] == "solid" and L > 40 and (W > L * 2.5 or (W > L * 1.3 and Th < 16)):
            log("warn", "short_grain", f"{name(i)}: grain runs across the short way ({L:.0f} mm), it will snap. Turn the grain.")
        if s.get("load_kg"):
            span = s.get("span", L)
            E = m.get("E", {"solid": 10000, "sheet": 7000}[m["kind"]])
            sag = 1.5 * 5 * s["load_kg"] * 9.81 * span ** 3 / (384 * E * W * Th ** 3 / 12)
            P["sag"] = dict(mm=round(sag, 1), load=s["load_kg"], span=round(span))
            if sag > span / 300:
                log("warn", "sag", f"{name(i)}: about {sag:.1f} mm long-term sag over {span:.0f} mm with {s['load_kg']} kg. Thicker board, front lipping or a centre support.")
    # wood movement: wide solid panel fixed rigidly across the grain
    for J in joints:
        if J["type"] in ("glue", "dowel", "mortise_tenon", "loose_tenon", "screw", "pocket_screw", "butt", "biscuit"):
            for x, y in ((J["a"], J["b"]), (J["b"], J["a"])):
                X, Y = parts[x], parts[y]
                if mats[X["spec"]["material"]]["kind"] != "solid" or mats[Y["spec"]["material"]]["kind"] != "solid":
                    continue
                w = X["dims"]["W"]
                if w < 200 or X["rot"] or Y["rot"] or J["spec"].get("allows_movement"):
                    continue
                wa, ya = X["dims"]["axes"][1], Y["dims"]["axes"][0]
                if wa == ya and Y["dims"]["L"] > 200 and X["dims"]["axes"][2] == next((k for k in range(3) if abs(J["dir"][k]) > .5), None):
                    log("warn", "movement", f"{J['id']}: {name(x)} is {w:.0f} mm wide across the grain and fixed rigidly to {name(y)}. "
                        "Solid wood moves 1 to 2 percent across the grain: use buttons, slotted screws or figure-8s, then set allows_movement.")


def dims_of(P, m):
    lo, hi = bb(P["blank"])
    d = [hi[k] - lo[k] for k in range(3)]
    g = P["spec"].get("grain")
    g = AX.index(g) if g else max(range(3), key=lambda k: d[k])
    o = sorted([k for k in range(3) if k != g], key=lambda k: -d[k])
    return dict(L=d[g], W=d[o[0]], T=d[o[1]], axes=[g, o[0], o[1]], lo=lo, hi=hi)


def features(P):
    """Joint features in the part's own length/width/thickness coordinates, from its min corner."""
    out, D, body = [], P["dims"], P["blank"]
    for f in P["feats"]:
        s = rot(f["solid"], P["rot"], True)
        if f.get("clip"):
            s = inter(s, body) or s
        lo, hi = bb(s)
        q = [(round(lo[k] - D["lo"][k], 1), round(hi[k] - lo[k], 1)) for k in D["axes"]]
        out.append(dict(joint=f["joint"], kind=f["kind"], other=f["other"], pos=[a for a, _ in q], size=[b for _, b in q]))
    return out


def explode(spec, parts, joints, S):
    """Least-squares offsets so every joint opens along its real assembly direction."""
    ids = list(parts)
    ix = {i: n for n, i in enumerate(ids)}
    N = len(ids)
    off = np.zeros((N, 3))
    if joints:
        rows = []
        for J in joints:
            gap = J["spec"].get("explode_gap") or (J["depth"] * 1.05 + 0.05 * S if J["type"] == "slide" else J["depth"] + 0.085 * S)
            d = np.array(J["dir"], float)
            for e in range(3):
                w = 1.0 if abs(d[e]) > 0.3 else 0.04
                rows.append((ix[J["a"]], ix[J["b"]], e, w, -d[e] * gap))
        for e in range(3):
            rr = [r for r in rows if r[2] == e]
            M = np.zeros((len(rr) + N, N))
            y = np.zeros(len(rr) + N)
            for n, (a, b, _, w, g) in enumerate(rr):
                M[n, a], M[n, b], y[n] = w, -w, w * g
            for n in range(N):
                M[len(rr) + n, n] = 1e-3
            off[:, e] = np.linalg.lstsq(M, y, rcond=None)[0]
        k = 1.0
        for J in joints:
            d = np.array(J["dir"], float)
            if J["depth"] and J["type"] != "slide":
                g = float(np.dot(off[ix[J["b"]]] - off[ix[J["a"]]], d) / np.dot(d, d))
                if 0.5 < g < J["depth"] + 12:
                    k = max(k, (J["depth"] + 12) / g)
        off *= min(k, 2.5)
    for i in ids:
        if parts[i]["spec"].get("explode"):
            off[ix[i]] = parts[i]["spec"]["explode"]
    groups = {}
    for i in ids:
        groups.setdefault(parts[i]["spec"].get("group", "-"), []).append(ix[i])
    res = {}
    for g, mem in groups.items():
        m = off[mem].mean(axis=0) if len(groups) > 1 else np.zeros(3)
        for n in mem:
            res[ids[n]] = (m, off[n] - m)
    return res

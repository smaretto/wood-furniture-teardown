"""Cut list grouping and buying quantities: which boards or sheets, how many, and how to cut them."""
import math

KERF = 4


def letters(n):
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def group_parts(parts):
    """Identical parts share one letter. Returns list of groups, each with ids."""
    out, idx = [], {}
    for pid, P in parts.items():
        d, sp = P["dims"], P["spec"]
        key = (sp["material"], sp.get("shape", "box"), *(round(d[k] * 2) / 2 for k in "LWT"), round(P["final"].Volume() / 50))
        if key not in idx:
            idx[key] = len(out)
            out.append(dict(ids=[], names=[], material=sp["material"], L=d["L"], W=d["W"], T=d["T"], shape=sp.get("shape", "box"),
                            flat=sp.get("flat"), bent_layers=sp.get("layers")))
            if sp.get("flat") and not sp.get("layers"):      # a leaning part: list the board it is cut from
                out[-1].update(L=sp["flat"][0], W=sp["flat"][1], T=sp["flat"][2])
        g = out[idx[key]]
        g["ids"].append(pid)
        if sp["name"] not in g["names"]:
            g["names"].append(sp["name"])
    for n, g in enumerate(out):
        g["letter"], g["qty"], g["name"] = letters(n), len(g["ids"]), " / ".join(g["names"])
        com = set()
        for i in g["ids"]:
            P = parts[i]
            c, lo, a = P["local_final"].Center(), P["dims"]["lo"], P["dims"]["axes"]
            c = (c.x, c.y, c.z)
            com.add(tuple(round(c[k] - lo[k], 0) for k in a))
        g["variants"] = len(com) > 1      # same size, joints cut on different faces or ends
    return out


def pack(items, bl, bw, rotate):
    """Guillotine packing, best short side fit. items: (l, w, label)."""
    boards = []
    for l, w, lab in sorted(items, key=lambda i: (-max(i[0], i[1]) if rotate else -i[0], -i[0] * i[1])):
        best = None
        for bi, b in enumerate(boards):
            for fi, (x, y, fl, fw) in enumerate(b["free"]):
                for L, W in ((l, w), (w, l)) if rotate else ((l, w),):
                    if L <= fl + 1e-6 and W <= fw + 1e-6:
                        sc = min(fl - L, fw - W)
                        if best is None or sc < best[0]:
                            best = (sc, bi, fi, L, W)
        if best is None:
            opts = [(L, W) for L, W in (((l, w), (w, l)) if rotate else ((l, w),)) if L <= bl and W <= bw]
            if not opts:
                return None, (l, w, lab)
            boards.append(dict(free=[(0, 0, bl, bw)], cuts=[]))
            best = (0, len(boards) - 1, 0, *opts[0])
        _, bi, fi, L, W = best
        b = boards[bi]
        x, y, fl, fw = b["free"].pop(fi)
        b["cuts"].append(dict(x=round(x), y=round(y), l=round(L), w=round(W), label=lab))
        rl, rw = fl - L - KERF, fw - W - KERF
        if rl < rw:
            new = [(x + L + KERF, y, rl, W), (x, y + W + KERF, fl, rw)]
        else:
            new = [(x + L + KERF, y, rl, fw), (x, y + W + KERF, L, rw)]
        b["free"] += [f for f in new if f[2] > 20 and f[3] > 10]
    return boards, None


def plan(spec, groups, log):
    """Board plan per material and stock thickness."""
    out = []
    for m in spec["materials"]:
        gs = [g for g in groups if g["material"] == m["id"]]
        if not gs:
            continue
        solid = m["kind"] == "solid"
        stock = m.get("stock") or []
        if not stock:
            log("error", "stock", f"material {m['id']} has no stock sizes, so buying quantities cannot be worked out")
            continue
        by = {}
        for g in gs:
            L, W, T = g["flat"] or (g["L"], g["W"], g["T"])      # bent parts are bought flat, layer by layer
            usable = lambda s: s["thickness"] if (not solid or s.get("surfaced")) else s["thickness"] - m.get("planing", 5)
            if solid:
                fit = sorted([s for s in stock if usable(s) >= T - 0.6], key=lambda s: s["thickness"])
            else:
                fit = [s for s in stock if abs(s["thickness"] - T) < 0.6]
            layers = 1
            if fit:
                th = fit[0]["thickness"]
                cand = [s for s in fit if s["thickness"] == th]
            elif solid:
                best = min(stock, key=lambda s: (math.ceil(T / usable(s)), s["thickness"]))
                layers, cand = math.ceil((T - 0.6) / usable(best)), [best]
                log("info", "laminate", f"{g['letter']} {g['name']} is {T:.0f} mm thick: glue up {layers} layers of {best['thickness']} mm stock, or buy thicker")
            else:
                log("error", "stock", f"{g['letter']} {g['name']} is {T:.1f} mm thick but {m['name']} is only listed at {', '.join(str(s['thickness']) for s in stock)} mm")
                continue
            layers *= g["bent_layers"] or 1
            s = max(cand, key=lambda s: (s["length"] >= L + 20, s["width"]))
            aL, aW = (20, 6) if solid else (0, 0)
            g["rough"] = [round(L + aL), round(W + aW), s["thickness"]]
            staves = 1
            if solid:
                uw = s["width"] - 10          # lose the sapwood or bark edge
                staves = max(1, math.ceil((W + 6) / uw))
                g["rough"][1] = round(W / staves + 6)
            g["staves"], g["layers"] = staves, layers
            k = (s["thickness"], s["length"], s["width"])
            e = by.setdefault(k, dict(stock=s, items=[], net=0))
            for n in range(g["qty"] * staves * layers):
                e["items"].append((g["rough"][0], g["rough"][1], g["letter"]))
            e["net"] += g["qty"] * L * W * layers
        for k, e in sorted(by.items(), key=lambda x: x[0]):
            s = e["stock"]
            boards, bad = pack(e["items"], s["length"], s["width"], rotate=not solid and not m.get("directional", False))
            if boards is None:
                log("error", "stock", f"part {bad[2]} needs {bad[0]} x {bad[1]} mm, larger than the {s['length']} x {s['width']} mm {m['name']} listed")
                continue
            n = len(boards)
            area = n * s["length"] * s["width"] / 1e6
            unit = s.get("price_unit", "piece")
            buy = n if unit == "piece" else area
            vol = area * s["thickness"] / 1000
            cost = None
            if s.get("price") is not None:
                cost = s["price"] * {"piece": n, "m2": area, "m3": vol}[unit]
            for b in boards:
                b.pop("free")
            out.append(dict(material=m["id"], name=m["name"], kind=m["kind"], thickness=s["thickness"], length=s["length"], width=s["width"],
                            count=n, area=round(area, 2), volume=round(vol, 4), used=round(100 * e["net"] / 1e6 / area), boards=boards,
                            cost=None if cost is None else round(cost, 2), price=s.get("price"), price_unit=unit,
                            url=s.get("url"), supplier=s.get("supplier"), checked=s.get("checked"), surfaced=bool(s.get("surfaced"))))
    return out

#!/usr/bin/env python3
"""spec.json -> dashboard.html, model.step, model.glb, cutlist.csv, previews, report.json

  python build.py spec.json --out out/ [--photo a.jpg b.jpg] [--view az,el[,fov]] [--check-only]

--view renders the model from the photo's angle beside the first photo (compare.png).
az 0 = straight at the front, positive = camera to the right. el = degrees above horizontal.
Exit code 1 means there are errors: fix the spec, do not hand the result over.
"""
import argparse, base64, csv, datetime, io, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def need(mod, pkg):
    try:
        __import__(mod)
    except ImportError:
        print(f"installing {pkg} ...", flush=True)
        base = [sys.executable, "-m", "pip", "install", "-q", pkg]
        if subprocess.call(base) and subprocess.call(base + ["--break-system-packages"]):
            sys.exit(f"Could not install {pkg}. This skill needs Python 3.10+ and access to PyPI for {pkg}.")


for m, p in (("numpy", "numpy"), ("PIL", "pillow"), ("cadquery", "cadquery")):
    need(m, p)

import numpy as np
import cadquery as cq
sys.path.insert(0, HERE)
import engine, stock, render


def mesh(s, tol=0.4, ang=0.25):
    v, t = s.tessellate(tol, ang)
    return np.array([(p.x, p.y, p.z) for p in v], float), np.array(t, int)


def b64(a, ty):
    return base64.b64encode(np.asarray(a, ty).tobytes()).decode()


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def photo_uri(path, w=900):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.thumbnail((w, w))
    f = io.BytesIO()
    im.save(f, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(f.getvalue()).decode()


def cross_check(spec, parts, joints, log):
    types = {J["type"] for J in joints} - {"slide", "rest", "glue", "butt"}
    cov = {c for t in spec.get("tools", []) for c in t.get("covers", [])}
    for t in sorted(types - cov):
        log("warn", "tools", f"no tool in the list covers the {t} joints")
    hw = spec.get("hardware", [])
    hc = {c for h in hw for c in h.get("covers", [])}
    for t in sorted(types & {"dowel", "biscuit", "screw", "pocket_screw", "button", "bracket", "bolt", "hinge"}):
        if t not in hc:
            log("warn", "hardware", f"{t} joints need hardware, but no hardware line covers them")
    for h in hw:
        if not h.get("url"):
            log("info", "source", f"{h['name']}: no buying link")
        elif not h.get("checked"):
            log("warn", "source", f"{h['name']}: link given without the date it was checked")
    placed = {p for s in spec.get("steps", []) for p in s.get("parts", [])}
    ids = set(parts)
    if spec.get("steps"):
        if placed - ids:
            log("error", "steps", f"steps name unknown parts: {', '.join(sorted(placed - ids))}")
        if ids - placed:
            log("error", "steps", f"parts never assembled in any step: {', '.join(sorted(ids - placed))}")
    else:
        log("warn", "steps", "no assembly steps")
    for p in parts.values():
        if p["spec"].get("evidence") not in ("measured", "scaled", "inferred", "assumed"):
            log("warn", "evidence", f"{p['spec']['name']}: evidence should be measured, scaled, inferred or assumed")


def count_fasteners(spec, joints):
    """Fill hardware lines that say qty "auto" with what the joints really use."""
    tot = {}
    for J in joints:
        n = J["dims"].get("count") or 0
        if n and J["type"] in ("dowel", "loose_tenon", "biscuit", "screw", "pocket_screw", "button", "bracket", "bolt", "hinge"):
            tot[J["type"]] = tot.get(J["type"], 0) + n
    for h in spec.get("hardware", []):
        if h.get("qty") == "auto":
            h["qty"] = str(sum(tot.get(c, 0) for c in h.get("covers", [])))
    if tot:
        print("  fasteners in the model:", ", ".join(f"{v} {k}" for k, v in sorted(tot.items())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("--out", default="out")
    ap.add_argument("--photo", nargs="*", default=[]); ap.add_argument("--view", default="32,18,35")
    ap.add_argument("--check-only", action="store_true")
    argv = sys.argv[1:]
    for i in range(len(argv) - 1, 0, -1):          # accept "--view -28,17,24"
        if argv[i - 1] == "--view" and argv[i].startswith("-"):
            argv[i - 1:i + 1] = ["--view=" + argv[i]]
    a = ap.parse_args(argv)
    spec = json.load(open(a.spec, encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    found = []

    def log(level, code, text):
        found.append(dict(level=level, code=code, text=text))

    try:
        parts, joints, conn = engine.build(spec, log)
    except engine.SpecError as e:
        print("SPEC ERROR:", e)
        sys.exit(1)
    groups = stock.group_parts(parts)
    plan = stock.plan(spec, groups, log)
    cross_check(spec, parts, joints, log)
    order = {"error": 0, "warn": 1, "info": 2}
    found.sort(key=lambda f: order[f["level"]])
    for f in found:
        print(f"{f['level'].upper():5} {f['code']}: {f['text']}")
    lo = [min(engine.bb(P["final"])[0][k] for P in parts.values()) for k in range(3)]
    hi = [max(engine.bb(P["final"])[1][k] for P in parts.values()) for k in range(3)]
    size = [hi[k] - lo[k] for k in range(3)]
    print(f"\n{len(parts)} parts, {len(joints)} joints, overall {size[0]:.0f} W x {size[1]:.0f} D x {size[2]:.0f} H mm")
    for g in groups:
        print(f"  {g['letter']:>2} {g['qty']}x {g['name'][:38]:38} {g['L']:7.1f} x {g['W']:6.1f} x {g['T']:5.1f}  {g['material']}")
    for b in plan:
        print(f"  buy {b['count']} x {b['name']} {b['thickness']} mm, {b['length']} x {b['width']} ({b['area']} m2, {b['used']}% used)")
    count_fasteners(spec, joints)
    json.dump(dict(findings=found, overall=size, groups=groups, buy=plan), open(f"{a.out}/report.json", "w"), indent=1, default=str)
    bad = any(f["level"] == "error" for f in found)

    off = engine.explode(spec, parts, joints, max(size))
    let = {i: g["letter"] for g in groups for i in g["ids"]}
    mats = {m["id"]: m for m in spec["materials"]}

    # previews
    M = {i: mesh(P["final"]) for i, P in parts.items()}
    C = [mesh(c["solid"]) for c in conn]
    v = [float(x) for x in a.view.split(",")] + [35]
    cols = [hexrgb(mats[parts[i]["spec"]["material"]].get("color", "#c49a6c")) for i in parts]
    W, H = 1200, 860
    if a.photo:
        from PIL import Image
        ph = Image.open(a.photo[0]); H = 860; W = max(500, min(1500, round(H * ph.width / ph.height)))
    im = render.render(list(M.values()), cols, render.camera(v[0], v[1], v[2], lo, hi, W, H), W, H)
    im.save(f"{a.out}/preview_assembled.png")
    if a.photo:
        render.side_by_side(a.photo[0], im, f"{a.out}/compare.png")
    ex = {i: sum(off[i]) for i in parts}
    em = [(M[i][0] + ex[i], M[i][1]) for i in parts] + [(m[0] + (ex[c["a"]] + ex[c["b"]]) / 2, m[1]) for c, m in zip(conn, C)]
    elo = np.min([m[0].min(axis=0) for m in em], axis=0); ehi = np.max([m[0].max(axis=0) for m in em], axis=0)
    render.render(em, cols + [(214, 190, 150)] * len(C), render.camera(v[0], v[1], v[2], elo, ehi, 1200, 900), 1200, 900).save(f"{a.out}/preview_exploded.png")
    if a.check_only:
        print("\nchecked;", "ERRORS to fix" if bad else "no errors", f"- look at {a.out}/preview_*.png")
        sys.exit(1 if bad else 0)

    # pictures and facts for the library
    tv = [float(x) for x in spec["meta"].get("thumb_view", [32, 22, 26])]
    render.thumbnail(list(M.values()), cols, tv, lo, hi, f"{a.out}/thumb.png")
    render.thumbnail(em, cols + [(214, 190, 150)] * len(C), tv, elo, ehi, f"{a.out}/thumb_exploded.png")
    json.dump(dict(title=spec["meta"]["title"], summary=spec["meta"].get("summary", ""), source=spec["meta"].get("source"), level=spec["meta"].get("level"),
                   units=spec["meta"].get("units", "mm"), overall=[round(x) for x in size], pieces=len(parts), lang=spec["meta"].get("lang", "en"),
                   joints=sorted({J["type"] for J in joints} - {"slide", "rest", "glue", "butt", "screw", "hinge"}),
                   woods=[m["name"] for m in spec["materials"] if m["kind"] == "solid"], made=datetime.date.today().isoformat()),
              open(f"{a.out}/blueprint.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # CAD
    asm = cq.Assembly(name=re.sub(r"\W+", "_", spec["meta"]["title"]))
    for i, P in parts.items():
        r, g, b = hexrgb(mats[P["spec"]["material"]].get("color", "#c49a6c"))
        asm.add(cq.Workplane(obj=P["final"]), name=f"{let[i]}_{re.sub(chr(92) + 'W+', '_', P['spec']['name'])}_{i}", color=cq.Color(r / 255, g / 255, b / 255))
    for n, c in enumerate(conn):
        asm.add(cq.Workplane(obj=c["solid"]), name=f"{c['kind']}_{c['joint']}_{n + 1}", color=cq.Color(.84, .75, .59))
    asm.export(f"{a.out}/model.step")
    try:
        asm.export(f"{a.out}/model.glb")
    except Exception as e:
        print("glb skipped:", e)

    with open(f"{a.out}/cutlist.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Part", "Name", "Qty", "Length mm", "Width mm", "Thickness mm", "Material", "Rough length", "Rough width", "Stock thickness", "Strips per part", "Layers"] + (["Length in", "Width in", "Thickness in"] if spec["meta"].get("units") == "in" else []))
        for g in groups:
            r = g.get("rough", ["", "", ""])
            w.writerow([g["letter"], g["name"], g["qty"], round(g["L"], 1), round(g["W"], 1), round(g["T"], 1), mats[g["material"]]["name"], *r, g.get("staves", 1), g.get("layers", 1)] + ([round(g[k] / 25.4, 3) for k in "LWT"] if spec["meta"].get("units") == "in" else []))

    # dashboard
    D = dict(meta=spec["meta"], generated=datetime.date.today().isoformat(), overall=[round(s) for s in size], ui=spec.get("ui", {}),
             materials=[dict(id=m["id"], name=m["name"], kind=m["kind"], color=m.get("color", "#c49a6c"), why=m.get("why")) for m in spec["materials"]],
             groups=groups, buy=plan, hardware=spec.get("hardware", []), tools=spec.get("tools", []), steps=spec.get("steps", []),
             assumptions=spec.get("assumptions", []), findings=[f for f in found if f["code"] in ("sag", "movement", "thin", "tipping", "short_grain", "laminate", "shape", "contact")],
             photos=[photo_uri(p) for p in a.photo[:4]], parts=[], joints=[], connectors=[])
    for i, P in parts.items():
        s = P["spec"]
        ev, et = M[i]
        D["parts"].append(dict(id=i, name=s["name"], letter=let[i], material=s["material"], group=s.get("group"), evidence=s.get("evidence", "assumed"),
                               note=s.get("note"), L=round(P["dims"]["L"], 1), W=round(P["dims"]["W"], 1), T=round(P["dims"]["T"], 1),
                               axes=P["dims"]["axes"], rot=P["rot"], sag=P.get("sag"), feats=engine.features(P),
                               o1=[round(float(x), 2) for x in off[i][0]], o2=[round(float(x), 2) for x in off[i][1]],
                               v=b64(np.round(ev, 2), "<f4"), t=b64(et.ravel(), "<u4")))
    for J in joints:
        s = J["spec"]
        D["joints"].append(dict(id=J["id"], type=J["type"], a=J["a"], b=J["b"], dims=J["dims"], label=s.get("label"), note=s.get("note"), why=s.get("why"),
                                evidence=s.get("evidence", "inferred"), dir=[round(x, 3) for x in J["dir"]], center=[round(x, 1) for x in J["center"]]))
    for c, (cv, ct) in zip(conn, C):
        D["connectors"].append(dict(joint=c["joint"], a=c["a"], b=c["b"], kind=c["kind"], v=b64(np.round(cv, 2), "<f4"), t=b64(ct.ravel(), "<u4")))
    A = os.path.join(HERE, "..", "assets")
    ui = json.load(open(f"{A}/ui_en.json", encoding="utf-8"))
    missing = [k for k in ui if D["ui"] and k not in D["ui"]]
    if missing:
        print("untranslated interface labels:", ", ".join(missing))
    D["ui"] = {**ui, **D["ui"]}
    html = open(f"{A}/dashboard.html", encoding="utf-8").read()
    js = lambda s: s.replace("</", "<\\/")
    html = html.replace("__LANG__", spec["meta"].get("lang", "en")).replace("__TITLE__", spec["meta"]["title"].replace("<", "&lt;").replace("&", "&amp;"))
    html = html.replace("/*__THREE__*/", open(f"{A}/three.bundle.js", encoding="utf-8").read().replace("</script", "<\\/script"))
    html = html.replace("/*__DATA__*/", "const D=" + js(json.dumps(D, ensure_ascii=False, separators=(",", ":"), default=str)) + ";")
    open(f"{a.out}/dashboard.html", "w", encoding="utf-8").write(html)
    print(f"\nwrote {a.out}/dashboard.html ({len(html) // 1024} KB), model.step, model.glb, cutlist.csv")
    if bad:
        print("THERE ARE ERRORS ABOVE. Fix them before delivering.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

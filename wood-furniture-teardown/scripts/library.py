#!/usr/bin/env python3
"""Keep finished blueprints together in one library page.

  python library.py add out/ --library library/ [--slug oak-bookcase]     add, or replace the one with that slug
  python library.py remove oak-bookcase --library library/
  python library.py list --library library/
  Options for any command: --title "My furniture"  --ui labels.json (translated labels)

The library is a folder: index.html, library.json and blueprints/<slug>.html, .png, -exploded.png.
Open index.html, zip the folder, or publish its files as one artifact. library.json is the list to read
back when adding to a library made in an earlier session: only it and the new files are needed.
"""
import argparse, json, os, re, shutil, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
UI = dict(intro="Pick a piece to take it apart, see how it is joined and what it takes to build it. Simplest first.", library="Library", previous="Previous", next="Next",
          pieces="pieces", levels=["Beginner", "Some experience", "Experienced", "Advanced"], **{"from": "Scanned from"}, original="Original design, not a scan",
          joints=dict(mortise_tenon="mortise and tenon", bridle="bridle", dado="housings", groove="grooves", rabbet="rebates", tongue_groove="tongue and groove", dowel="dowels",
                      loose_tenon="loose tenons", biscuit="biscuits", dovetail="dovetails", box_joint="box joints", miter="mitres", half_lap="half laps", notch="notches",
                      pocket_screw="pocket screws", button="buttons", bracket="brackets", bolt="bolts"))

ap = argparse.ArgumentParser()
ap.add_argument("cmd", choices=["add", "remove", "list"]); ap.add_argument("what", nargs="?")
ap.add_argument("--library", default="library"); ap.add_argument("--slug"); ap.add_argument("--title"); ap.add_argument("--ui")
a = ap.parse_args()
lib, bp = a.library, os.path.join(a.library, "blueprints")
os.makedirs(bp, exist_ok=True)
jf = os.path.join(lib, "library.json")
L = json.load(open(jf, encoding="utf-8")) if os.path.exists(jf) else dict(title="Furniture blueprints", items=[])
if a.title:
    L["title"] = a.title
if a.ui:
    L["ui"] = json.load(open(a.ui, encoding="utf-8"))
touched = []
if a.cmd == "add":
    if not a.what:
        raise SystemExit("add needs the build's output folder")
    b = json.load(open(os.path.join(a.what, "blueprint.json"), encoding="utf-8"))
    if any(f["level"] == "error" for f in json.load(open(os.path.join(a.what, "report.json"), encoding="utf-8"))["findings"]):
        raise SystemExit("this blueprint still has errors, fix them before adding it")
    s = a.slug or b["title"]
    s = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-") or "piece"
    b["slug"] = s
    for src, dst in (("dashboard.html", f"{s}.html"), ("thumb.png", f"{s}.png"), ("thumb_exploded.png", f"{s}-exploded.png")):
        shutil.copyfile(os.path.join(a.what, src), os.path.join(bp, dst))
        touched.append(f"blueprints/{dst}")
    L["items"] = [i for i in L["items"] if i["slug"] != s] + [b]
elif a.cmd == "remove":
    if a.what not in [i["slug"] for i in L["items"]]:
        raise SystemExit(f"no blueprint called {a.what}")
    L["items"] = [i for i in L["items"] if i["slug"] != a.what]
    for e in (".html", ".png", "-exploded.png"):
        if os.path.exists(os.path.join(bp, a.what + e)):
            os.remove(os.path.join(bp, a.what + e))
        print("removed", f"blueprints/{a.what}{e}")
L["items"].sort(key=lambda i: (i.get("level") or 9, i["pieces"]))
if a.cmd != "list" or a.title or a.ui:
    json.dump(L, open(jf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ui = {**UI, **L.get("ui", {})}
    h = open(os.path.join(HERE, "..", "assets", "library.html"), encoding="utf-8").read()
    h = h.replace("__TITLE__", L["title"].replace("&", "&amp;").replace("<", "&lt;")).replace("__LANG__", L["items"][0].get("lang", "en") if L["items"] else "en")
    h = h.replace("/*__DATA__*/", "const L=" + json.dumps(dict(L, ui=ui), ensure_ascii=False).replace("</", "<\\/") + ";")
    open(os.path.join(lib, "index.html"), "w", encoding="utf-8").write(h)
    print("changed files:", ", ".join(["index.html", "library.json"] + touched))
for i in L["items"]:
    print(f"  {i['slug']:32} {i['pieces']:3} pieces  level {i.get('level') or '-'}  {i['title']}")

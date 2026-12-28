"""Small oak bookcase: the pattern for a spec script. An invented piece, not taken from a photo. Sizes at the top, repeated pieces in loops.
Run:  python bookcase.py && python ../scripts/build.py bookcase.json --out out
"""
import json

W, D, H = 800, 280, 1100      # overall
T = 20                        # sides, shelves, top
SHELVES = 3                   # fixed shelves between bottom and top
FOOT = 80                     # underside of the bottom shelf
BACK = 6
parts, joints = [], []


def part(id, name, at, size, group="case", material="oak", evidence="assumed", **k):
    parts.append(dict(id=id, name=name, group=group, material=material, at=at, size=size, evidence=evidence, **k))


def joint(type, a, b, **k):
    joints.append(dict(type=type, a=a, b=b, **k))


part("top", "Top", [0, 0, H - T], [W, D, T], grain="x")
for n, x in (("l", 0), ("r", W - T)):
    # sides run up to the underside of the top; housed joints are drawn shoulder to shoulder
    part(f"side_{n}", "Side", [x, 0, 0], [T, D, H - T], grain="z")
    joint("dowel", f"side_{n}", "top", count=4, diameter=8, depth=13, depth_a=28)
step = (H - T - FOOT) / (SHELVES + 1)
for i in range(SHELVES + 1):
    part(f"shelf_{i}", "Shelf", [T, 0, FOOT + i * step], [W - 2 * T, D - BACK - 1, T], grain="x", load_kg=20)
    for n in "lr":
        joint("dado", f"shelf_{i}", f"side_{n}", depth=7, why="Carries the load on wood instead of glue.")
part("kick", "Kick board", [T, 25, 0], [W - 2 * T, T, FOOT], grain="x")
for n in "lr":
    joint("dowel", "kick", f"side_{n}", count=2, diameter=8, depth=13, depth_a=28)
joint("glue", "kick", "shelf_0", dir="+z")
part("back", "Back", [T, D - BACK, FOOT], [W - 2 * T, BACK, H - T - FOOT], material="ply", evidence="inferred", grain="z")
for n in "lr":
    joint("groove", "back", f"side_{n}", depth=7)

spec = dict(
    meta=dict(title="Oak bookcase", summary="A worked example, not taken from a photo.", level=2, source=dict(original=True), lang="en", country="US",
              currency="USD", units="in", overall=[W, D, H]),
    materials=[
        dict(id="oak", name="White oak", kind="solid", color="#c9a272", stock=[dict(thickness=25.4, width=200, length=2440)]),
        dict(id="ply", name="Birch plywood", kind="sheet", color="#dfc8a0", stock=[dict(thickness=6, width=1220, length=2440)])],
    parts=parts, joints=joints,
    hardware=[dict(name="Dowels 8 x 40 mm", qty="auto", spec="Fluted hardwood", covers=["dowel"]),
              dict(name="Wall strap", qty="2", spec="Screw into a stud", role="anti_tip", why="Tall and shallow: it can be pulled over.")],
    tools=[dict(name="Hand saw or circular saw with guide", why="Cutting to size"),
           dict(name="Router with straight bit and fence", why="Housings and back grooves", covers=["dado", "groove"], alt="Saw and chisel"),
           dict(name="Drill, 8 mm bit, dowel centres", why="Dowels", covers=["dowel"]),
           dict(name="6 clamps, 900 mm", why="Glue-up")],
    steps=[dict(title="Glue up the boards", parts=["side_l", "side_r"], text="Join strips to full width, plane, cut to size, then cut housings and grooves in both sides together."),
           dict(title="Assemble the case", parts=[f"shelf_{i}" for i in range(SHELVES + 1)] + ["kick", "back"], text="Glue shelves and kick board into one side, slide in the back, add the other side.", tip="The back must go in before the second side."),
           dict(title="Fit the top", parts=["top"], text="Dowel and glue, then fix the wall straps.")],
    assumptions=[dict(what="Shelf thickness", used="20 mm. In a real scan, say here what was guessed.", confirm="what the user should measure")])
if __name__ == "__main__":
    json.dump(spec, open("bookcase.json", "w"), indent=1, ensure_ascii=False)

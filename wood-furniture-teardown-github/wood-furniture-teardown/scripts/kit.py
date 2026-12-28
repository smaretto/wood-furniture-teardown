"""Shortcuts for spec scripts: parts, joints and whole drawers with few lines.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from kit import Spec
    s = Spec()
    s.part("top", "Top", "carcass", "oak", [0, 0, 700], [1200, 600, 20], "measured", grain="x")
    s.joint("dowel", "side", "top", count=4)
    s.drawer(1, x=(20, 420), z=(500, 600), depth=400, walls=("side_l", "part"), front="oak", box="beech", bottom="ply6")
    s.save("spec.json", meta=..., materials=..., hardware=..., tools=..., steps=..., assumptions=...)
"""
import json


class Spec:
    def __init__(self):
        self.parts, self.joints = [], []

    def part(self, id, name, group, material, at=None, size=None, evidence="scaled", **k):
        d = dict(id=id, name=name, group=group, material=material, evidence=evidence, **k)
        if at is not None:
            d["at"], d["size"] = list(at), list(size)
        self.parts.append(d)
        return id

    def joint(self, type, a, b, **k):
        self.joints.append(dict(type=type, a=a, b=b, **k))

    def ids(self, *prefixes):
        return [p["id"] for p in self.parts if any(p["id"].startswith(x) for x in prefixes)]

    def drawer(self, n, x, z, depth, walls, front, box, bottom, y=0, front_t=18, side_t=12, bottom_t=6, gap=1.5,
               corner="dovetail", runner="wood", grain="x", name="Drawer front", evidence="scaled", cutouts=None, tails=None):
        """An inset drawer filling the opening x=(x0, x1), z=(z0, z1), front face at y, `depth` including the front.
        walls: ids of the parts left and right of the opening (flat, facing the drawer).
        runner "wood": waxed strips in a grooved side. "metal": 12.7 mm slides, listed as hardware by you.
        corner "dovetail" (side lapped into the front) or "dado" (side housed in the back of the front)."""
        g, d = f"drawer {n}", f"d{n}_"
        x0, x1 = x
        z0, z1 = z
        fr = self.part(d + "front", name, g, front, [x0 + gap, y, z0 + gap], [x1 - x0 - 2 * gap, front_t, z1 - z0 - 2 * gap],
                       evidence, grain=grain, **({"cutouts": cutouts} if cutouts else {}))
        clear = 12.7 if runner == "metal" else 3
        a, b, yb = x0 + clear, x1 - clear, y + depth
        zb, zt = z0 + max(6, gap + 5), z1 - 7
        lapped = corner == "dovetail"
        ys = y + 6 if lapped else y + front_t
        h = zt - zb
        gz, gh = zb + h * 0.42, 12.5                       # runner groove
        for s, xs in (("l", a), ("r", b - side_t)):
            cut = []
            if runner == "wood":
                lo, hi = (xs - 1, xs + 5) if s == "l" else (xs + side_t - 5, xs + side_t + 1)
                cut = [dict(box=[lo, y + front_t + 2, gz, hi, yb + 5, gz + gh])]
            self.part(d + s, "Drawer side", g, box, [xs, ys, zb], [side_t, yb - ys, h], evidence, grain="y", **({"cutouts": cut} if cut else {}))
        up = bottom_t + 6                                   # the back sits on the bottom, which slides in under it
        bx0, bx1 = (a, b) if lapped else (a + side_t, b - side_t)
        self.part(d + "back", "Drawer back", g, box, [bx0, yb - side_t, zb + up], [bx1 - bx0, side_t, h - up - 4], "inferred", grain="x")
        self.part(d + "bot", "Drawer bottom", g, bottom, [a + side_t, y + front_t, zb + 6], [b - a - 2 * side_t, yb - y - front_t, bottom_t], "inferred", grain="x")
        for s in "lr":
            if lapped:
                k = tails or (2 if h < 85 else 3)
                self.joint("dovetail", d + s, fr, count=k, label="Half-blind dovetail")
                self.joint("dovetail", d + s, d + "back", count=2)
            else:
                self.joint("dado", d + s, fr, depth=8)
                self.joint("dado", d + "back", d + s, depth=4)
            self.joint("groove", d + "bot", d + s, depth=6)
        self.joint("groove", d + "bot", fr, depth=6)
        if runner == "wood":
            for s, w, xs in (("l", walls[0], x0), ("r", walls[1], x1 - clear - 4.5)):
                self.part(d + "run" + s, "Drawer runner", "carcass", box, [xs, y + front_t + 22, gz + .5], [clear + 4.5, depth - front_t - 42, gh - 1],
                          "inferred", grain="y", note="Waxed. Runs in the groove of the drawer side.")
                self.joint("screw", d + "run" + s, w, count=3, dir="-x" if s == "l" else "+x", allows_movement=True,
                           note="Round hole in front, slotted holes behind, so a solid side can move.")
            self.joint("slide", d + "l", d + "runl", dir="+y")
        else:
            self.joint("slide", d + "l", walls[0], dir="+y")
        return fr

    def save(self, path, **rest):
        for k in ("hardware", "tools", "steps", "assumptions"):
            rest.setdefault(k, [])
        json.dump(dict(parts=self.parts, joints=self.joints, **rest), open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

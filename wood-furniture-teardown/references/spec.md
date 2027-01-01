# The spec

One JSON file, mm, Z up. X runs left to right seen from the front, Y runs away from the viewer (front faces -Y), floor is z = 0.

```
{ "meta": {...}, "materials": [...], "parts": [...], "joints": [...],
  "hardware": [...], "tools": [...], "steps": [...], "assumptions": [...], "ui": {} }
```

## Contents
1. meta, 2. materials, 3. parts, 4. joints and how to draw parts for them, 5. hardware, tools, steps, assumptions, 6. messages from the checker

## 1. meta

`title`, `summary` (one or two sentences, including where the scale came from), `lang`, `country`, `currency` (ISO), `units` ("mm" default, "in"), `overall` [w, d, h] known from the user or listing (the build fails if the model differs by over 2 mm; use null for an unknown), `wall_mounted`, `level` 1 to 4 (beginner to advanced), `source` {`label`, `url`} or {`original`: true}, `photo_links` [{`label`, `url`}], `thumb_view` [azimuth, elevation, field of view] for the library picture.

## 2. materials

`id`, `name` (without the thickness, the page adds it), `kind` "solid" or "sheet", `color` hex as the finished wood looks, `why`, `stock` [ {`thickness`, `width`, `length`, `surfaced`, `price`, `price_unit` "piece" | "m2" | "m3", `supplier`, `url`, `checked`} ], `planing` (default 5, taken off unsurfaced boards), `directional: true` for sheets with visible grain (parts are not rotated on the sheet), `E` in MPa if you know it.

The planner picks the thinnest board that finishes to the part, splits wide solid parts into strips, stacks layers when nothing is thick enough, and packs the cuts. Sheet thickness must match the part exactly.

## 3. parts

Every part: `id` (unique), `name` (same for identical pieces), `group`, `material`, `evidence` (measured, scaled, inferred, assumed), `grain` "x" | "y" | "z" (default the longest side), optional `note`, `load_kg` with `span`, `explode` [dx, dy, dz] to override the exploded position.

`group` is a sub-assembly ("base", "carcass", "drawer 1"). Groups move apart first, then come apart.

Shapes:

- **box** (default): `at` [x, y, z] lowest corner, `size` [dx, dy, dz].
- **taper**: box plus `taper` {`toward` "-z", `end` [a, b] size at the narrow end in the other two axes, `start` length that stays full size, `align` ["min" | "center" | "max", same]}.
- **turned**: box as bounding size plus `turned` {`d1`, `d2`, `toward`}, round, d1 at the start.
- **profile**: `profile` {`plane` "xy" | "xz" | "yz", `points` [[u, v], ...], `from`, `to`} an outline pushed along the third axis. A point [u, v, mu, mv] makes an arc to (u, v) passing through (mu, mv). Use for curved sides, U-shaped panels, shaped rails.

Extras on any shape:

- `rotate` {`deg` [rx, ry, rz], `pivot` [x, y, z]} for splayed legs. Applied about the world axes x, then y, then z.
- `cutouts` [ {`box` [x0, y0, z0, x1, y1, z1]} or {`cyl` {`axis`, `center` [u, v], `d`, `from`, `to`}} ] for grips, cable holes, grooves.
- `round` radius on the long edges, `round_all: true` for every edge.
- `flat` [L, W, T]: the board it is sawn from, when the bounding box misleads (a leaning leg drawn as a profile). With `layers`, a bent lamination: what to cut flat, per layer.
- `trim` {"z": [0, 712]} cuts the part level after rotating. Draw splayed legs too long and trim them.

## 4. joints

`{ "type", "a", "b", ... }`. **a is the piece that goes in, b the piece that receives it.** Optional everywhere: `id`, `label`, `note`, `why`, `evidence` ("visible" or "inferred"), `dir` the way a travels into b ("+x"), found automatically when a simply ends at b.

How to draw the parts decides whether a joint works:

| Types | Draw the parts | Options |
|---|---|---|
| `mortise_tenon`, `dado`, `groove`, `rabbet`, `tongue_groove`, `bridle` | **shoulder to shoulder**: a stops at b's face. The engine adds the tongue and cuts b. | `depth`, `thickness`, `shoulder` (or [low, high]), `offset`, `count`, `through` |
| `dowel`, `loose_tenon`, `biscuit` | touching | `count`, `diameter` or `thickness` and `width`, `depth` into b, `depth_a` into a, `offset` |
| `dovetail`, `box_joint`, `miter` | **both full length, overlapping at the corner** | `count`, `slope`, `pin`, `lap`. a gets the tails |
| `half_lap` | crossing in the same space | `a_keeps` "+" or "-", `lap_axis` |
| `notch` | crossing in the same space; a is cut around b | `dir` required |
| `glue`, `butt`, `screw`, `pocket_screw`, `button`, `bracket`, `bolt`, `hinge`, `rest` | touching | `count`, `allows_movement` |
| `slide` | touching or up to 30 mm apart | `dir` required, "+y" for a drawer going in from the front. For doors use `hinge` with `dir` "+y" so they open forward in the exploded view |

- **Angled or round contact** (rail into a splayed or turned leg, panel into a curved side): let a run 5 to 15 mm into b instead of stopping at a face. The engine trims a to b's surface, then adds the tongue from there. Give `dir`.
- **Splayed leg into a seat**: a is the leg, rotated. The tenon follows the leg.
- **Half-blind dovetail**: start the drawer side a few mm behind the front's face, and leave `lap` at 0.
- **Drawers**: side to front and back `dovetail`, bottom `groove` into sides and front, one `slide` from a side to its runner or the carcass.
- A joint needs only one entry. Every part must connect to the rest through at least one.

`kit.Spec.drawer()` writes all of this for you: see the top of `scripts/kit.py`.

## 5. The rest

- **hardware**: `name`, `qty` (text, or "auto" to count dowels, screws, hinges and the like from the joints named in `covers`), `spec`, `covers` [joint types], `role` "anti_tip", `why`, `supplier`, `product`, `url`, `price`, `packs`, `checked`.
- **tools**: `name`, `why`, `covers` [joint types], `alt` (what to do without it), `essential: false` for time savers. Minimum means minimum: if a hand saw does it, a table saw is not essential.
- **steps**: `title`, `text`, `tip`, `parts` [ids first added in this step]. Every part appears once. The dashboard flies them in.
- **assumptions**: `what`, `used`, `confirm` (what to measure or look at). Order by how much damage a wrong guess does.
- **ui**: translations of `assets/ui_en.json`. Keep the {placeholders}.

## 6. What the checker says

| Message | Usual cause |
|---|---|
| do not touch (gap) | a stops short of b, or a wrong thickness was added up |
| occupy the same space | two parts drawn through each other without a joint |
| tenons_meet | two rails in one leg at the same height: shorten, offset or stagger |
| pokes_out | dowel near a curved or thin edge |
| cut into pieces | joints remove a whole section of the part |
| only touches on n percent | a straight part against a curved one |
| overall | positions do not add up to the known size |
| movement, short_grain, sag, tipping, thin | see joints.md. Fix, or explain in `assumptions` |

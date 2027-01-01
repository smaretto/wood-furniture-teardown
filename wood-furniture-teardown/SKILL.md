---
name: wood-furniture-teardown
description: Turn one or more photos of a piece of wooden furniture into a build plan. Works out the pieces, proportions and joints, then outputs an interactive dashboard, filed in a growing library of blueprints, with a 3D model (assembled, exploded and the transition between them), cut list, joint guide, build steps, wood quantities with cutting layouts, hardware with buying links for the user's country, minimum tools, and a STEP file for CAD. Use whenever someone shares a picture, screenshot or shop listing of a desk, table, shelf, bookcase, sideboard, cabinet, bed frame, bench, stool, chair or similar and wants to know how it is made, how to build or copy it, what wood or joints it needs, what it would take to make, or wants plans, a cut list, an exploded view or a 3D/CAD model of it, even if they never say "teardown". Also use to change or rescale a plan made this way. Not for upholstery, houses, decks, or repairing or valuing furniture.
---

# Wood furniture teardown

Photo in, buildable plan out. You supply judgement (what the pieces are, how big, how they join) as one spec. The scripts turn that spec into solids with the joints really cut, and derive everything else from them: 3D views, cut list, boards to buy, STEP. Never hand-write a cut list or quantity, since it would drift from the model.

A photo shows surfaces only. The value of the result depends on saying plainly what was measured, what was scaled and what is a guess.

## 1. Look and ask

Look at every photo at full size before anything else. Use `scripts/rectify.py --crop` to enlarge corners, undersides, drawer edges and leg joints. If only a shop link is given, get its pictures and published dimensions.

Then ask once, in one message, only for what is missing:

- **One real dimension**, ideally overall width. Without it, everything is a guess at scale. If none is available, use the standards in `references/measuring.md` and say so.
- **Country**, for suppliers, stock sizes and units. Infer it from the conversation if it is evident, and state it.
- **Tools or experience**, which decide the joints. Default: hand tools plus drill, jigsaw and router.
- **Wood**, if they want something other than the original.

If they are not there or say to go ahead, choose defaults and list them under `assumptions`.

Scope: solid wood and panel furniture. For a piece with upholstery, plan the wooden frame and name the rest as not covered. If the piece is attributed to a named designer or maker, or is a recognisable design, do not model a replica: say so in a sentence and offer an original piece of the same type and function, with its own layout, proportions and details. Set `source.original` so nobody mistakes it for a scan. Unattributed and generic pieces are fine.

If a shop page cannot be read, ask for screenshots of the photos and the size chart.

## 2. Measure

Read `references/measuring.md`. In short: rectify each flat face with a known size, read positions off the millimetre grid, then snap to sizes that wood is sold in (18 mm, not 17.3). Check that heights and widths add up before modelling.

## 3. Decide the construction

Read `references/joints.md`. For each connection use what the photo shows; where it is hidden, use what that period and type of furniture normally has, adapted to the user's tools. Mark which is which. Think about wood movement, how it is assembled in order, and whether a real person can clamp it.

## 4. Write the spec

Read `references/spec.md`, and look at `examples/bookcase.py` for the pattern. Write a Python script that puts the main sizes in variables at the top and writes `spec.json`. `scripts/kit.py` has the shortcuts, including `drawer()`, which makes a complete drawer with its joints and runners in one call. A script, because when the user corrects one size you change one number, and repeated pieces such as drawers become a loop.

Build the skeleton first (no hardware, tools or steps) and check it:

```bash
python scripts/build.py spec.json --out out --photo photo.jpg --view 30,10,35 --check-only
```

First run installs CadQuery from PyPI if needed. Fix every ERROR. Each one is something that could not be built: parts in the same space, tenons colliding inside a leg, a floating part, a dowel through the surface. Take each WARN seriously: fix it, or be able to say why it is acceptable.

## 5. Compare with the photo

Open `out/compare.png` (photo beside the model). Adjust `--view azimuth,elevation,field-of-view` until the angle matches, then compare silhouette, leg positions, gaps, drawer proportions, overhangs. Fix differences in the spec and repeat, usually two or three rounds. Look at `preview_exploded.png` too: every part should be visible and every joint open.

This is the step that separates a plan of *this* piece from a plan of a generic one. Do not skip it because the checks passed.

## 6. Source it

Read `references/sourcing.md`. Set each material's `stock` to sizes sold in the user's country. Search for each hardware item and link only pages you found and that match the size. No link is better than a wrong one.

Add hardware, tools (minimum set; nice-to-have marked `essential: false`), steps and assumptions. Write everything the user reads in their language, and translate the interface labels through the spec's `ui` (keys in `assets/ui_en.json`).

## 7. Build and check

```bash
python scripts/build.py spec.json --out out --photo photo1.jpg photo2.jpg
```

Writes `dashboard.html` (one self-contained file, works offline in a workshop), `model.step`, `model.glb`, `cutlist.csv`. If a browser is available, open the dashboard and try the slider, one joint, one part and one step.

Reference photos: people want them beside the plan. `--photo` embeds pictures in the page: use it for photos the user took or has the rights to. For a shop's or anyone else's photos, list them under `meta.photo_links` with short labels instead, and give the page in `meta.source`. The dashboard then links to each original. (`--photo` with `--check-only` is always fine, it only makes the comparison picture.)

Set `meta.level`, 1 to 4: 1 is dowels, screws and straight cuts, 2 adds housings, veneer or mitres, 3 adds dovetails or turned parts, 4 is many hand-cut joints, bent parts or sliding doors.

## 8. File it in the library

```bash
python scripts/library.py add out/ --library library/ --slug oak-bookcase
```

Every finished blueprint goes into one library page, sorted by level. `library/index.html` shows the cards and opens each blueprint, and the command prints which files changed.

- **Artifacts available:** look first for the user's existing library (an artifact titled "Furniture blueprints", or the one they name). If there is one, download only its `library.json` into `library/`, run `add`, then publish just the changed files to that artifact as a patch, so the other blueprints stay. If not, publish the whole folder as a new artifact with `index.html` as the entry.
- **Wood cost button:** every blueprint has a "Wood cost near you" section. It shows only where the library runs as an artifact that may use Claude. The button makes Claude search current prices for the person's town, and keeps the last result per person. The artifact must declare `{"sample": {"webSearch": true}, "db": {}, "user": {}}`: for an existing library declare first and then publish, for a new one publish first and then declare. Say if this session cannot declare capabilities, because the section then stays hidden or cannot search. Blueprints made before this section existed need rebuilding from their spec to get it.
- **Cost already worked out in the chat:** store it so the section opens with it: a document `data/users/<id>/cost-<slug>` with `v: 1, place, date, currency, note` and `items` of `key` ("name|thickness" of the material in `report.json`), `low`, `high` per unit (m3 for rough solid wood, m2 for panels and sheets), `estimated`, `basis`, `sources`. Only prices seen on a page.
- **No artifacts:** send the folder as a zip. It opens from `index.html` without a server. Ask for the zip back next time to add to it.
- The same slug replaces a blueprint, which is how corrections go in. `remove <slug>` takes one out.
- Other languages: `--title` and `--ui labels.json` with the keys of `UI` in the script.

## 9. Deliver

Give the library page and name the new entry. If the session can publish neither, send `dashboard.html`. Always send `model.step` and `cutlist.csv` as files too.

In the message, say: overall size and where the scale came from, the two or three assumptions most likely to be wrong and how to check them, and anything the plan does not cover. Do not repeat the cut list.

Then offer one thing: to correct sizes. They measure, you change the variables and rebuild.

## Safety

Include a wall fixing (`role: "anti_tip"`) for anything tall and shallow or a chest of drawers, whatever the original had. Do not claim a load rating: the sag figure is an estimate, and joint strength is not calculated. For beds, chairs, cots, loft beds and anything a person sits, sleeps or climbs on, say that the plan has not been load tested; for cots and children's bunks, point to the national safety standard and do not present the plan as compliant.

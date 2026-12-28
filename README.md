# Wood furniture teardown

A Claude skill that turns photos of a piece of wooden furniture into a build plan.

It produces:

- a 3D model with an assembled view, an exploded view and a slider between them, with the joints really cut
- a cut list, part drawings, joints, build order, minimum tools
- wood quantities with cutting layouts, and hardware with shop links for your country
- a STEP file for CAD
- a library page that collects every blueprint you make

## Install

**Claude app:** download `wood-furniture-teardown.skill` from Releases and add it where you manage your skills.

**Claude Code:** copy the `wood-furniture-teardown` folder into `~/.claude/skills/`.

It needs Python 3.10 or later. The first run installs CadQuery from PyPI, so it needs internet access.

## Use

Attach one or more photos and ask how to build the piece. Give one real dimension, ideally the overall width. Photos of the front, side, back, underside and an open drawer help most.

## Limits

- A photo shows surfaces. Hidden joints are inferred, and each plan lists what to check before cutting.
- Expect 1 to 2 percent error on a face with one known size, 3 to 5 percent elsewhere.
- Strength is not calculated, apart from a rough estimate of shelf sag. The plans have not been built or load tested.
- Wooden furniture only, no upholstery.
- Designs by a named maker are not replicated. You get an original piece of the same type instead.

## Examples

`docs/` holds a library of five example blueprints. Open `docs/index.html`.

## Third-party code

`assets/three.bundle.js` contains three.js, MIT licence, see `assets/three.LICENSE.txt`.

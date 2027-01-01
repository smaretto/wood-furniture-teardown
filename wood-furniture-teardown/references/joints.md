# Choosing joints

## Contents
1. Reading the photo
2. What to use where
3. By tools available
4. Period habits
5. Wood movement
6. Proportions
7. Order of assembly

## 1. Reading the photo

- End grain showing in a side face near the front: dovetail, box joint or a lapped drawer front.
- A line across a leg at rail height with grain changing direction: shoulder of a mortise and tenon.
- A contrasting small rectangle or circle in a face: through tenon, wedge, peg or plugged screw.
- Shelf end visible on the outside of a side panel: through housing. Not visible: stopped housing, dowels, cams or pins.
- Row of small holes inside: adjustable shelf pins (5 mm, 32 mm apart).
- Grain that runs across a corner without a break, thin dark line at the edge: veneered panel with a mitre or edge lipping.
- Same grain figure repeating: veneer. Growth rings on the end matching the face: solid wood.
- No visible screws on a modern flat-pack piece: cam and dowel. Prefer dowels or loose tenons for the rebuild.

## 2. What to use where

| Connection | First choice | Alternatives | Spec type |
|---|---|---|---|
| Leg to rail | mortise and tenon | loose tenon, two or more dowels | `mortise_tenon`, `loose_tenon`, `dowel` |
| Round leg to stretcher | round or flat tenon into the leg, let the stretcher run into the leg | dowel | `mortise_tenon` |
| Leg straddling a rail or bearer | open slot | half lap | `notch`, `half_lap` |
| Fixed shelf to side | housing 1/3 of the thickness | dowels, loose tenons | `dado` |
| Carcass corner, solid | dovetail, box joint | mitre with loose tenon | `dovetail`, `box_joint`, `miter` |
| Carcass corner, sheet | dowels, loose tenons | rebate and glue, pocket screws | `dowel`, `loose_tenon`, `rabbet` |
| Drawer front to side | half-blind dovetail | rebate with pins, false front screwed on | `dovetail`, `rabbet` |
| Drawer bottom | groove, 6 mm sheet, slid in from behind | screwed rebate | `groove` |
| Back panel | rebate or groove | screwed flush | `rabbet`, `groove` |
| Frame and panel | groove, panel loose with 2 to 3 mm to spare | | `groove` |
| Crossing rails, grid shelves | half lap | | `half_lap` |
| Solid top to rails | wooden buttons, slotted screws, figure-8 plates | | `button`, `screw` |
| Sheet top to carcass | dowels, screws from below | | `dowel`, `screw` |
| Wide board from strips | plain glue joint | | nothing: the board planner adds strips |
| Drawer on wooden runners or metal slides | | | `slide` |

## 3. By tools available

- **Screwdriver, drill, saw:** dowels with a jig, screws, pocket screws, shelves on cleats. Have sheets cut at the shop.
- **Plus router or chisels:** housings, grooves, rebates, mortise and tenon, half laps.
- **Full workshop:** anything, including dovetails and bent lamination.

Replace a joint freely if the user cannot cut it, but say what changed and keep the look.

## 4. Period habits

- **Danish and Scandinavian, 1950 to 1970:** teak or rosewood veneer on blockboard or chipboard with solid lippings; solid tapered legs, often turned; carcass doweled; drawers dovetailed in beech, oak or birch with a grooved side running on a wooden strip; carved solid pulls glued and screwed; separate leg frame screwed on from below.
- **Arts and Crafts, Mission:** solid oak, through tenons, pegs, frame and panel.
- **Shaker:** solid cherry, maple or pine, tapered square legs, dovetails, turned knobs.
- **Modern flat-pack:** chipboard 16 to 18 mm, cams and dowels, 3 mm back.
- **Factory solid pine:** edge-glued boards 18 to 28 mm, dowels, screwed back.

## 5. Wood movement

Solid wood changes 1 to 2 percent in width between a dry winter and a humid summer, and almost nothing in length. A 600 mm solid top moves 6 to 12 mm.

- Never glue or screw a wide solid panel rigidly across its grain. Use buttons or slots and set `allows_movement: true` on the joint.
- Panels in frames float.
- Boards in a carcass all run the same way around the corner, so they move together.
- Sheet material does not move. When in doubt for wide parts, use veneered ply.

## 6. Proportions

- Tenon thickness one third of the rail, length at least 25 mm or two thirds of the leg. Two rails meeting in one leg: shorten them so they stop short of each other, or set one higher. The checker reports collisions.
- Keep 4 mm or more of wood behind any blind mortise, 6 mm in softwood.
- Housing depth one third of the side.
- Dovetail slope 1:6 in softwood, 1:8 in hardwood.
- Dowel diameter one third to half of the thickness, two or more per joint, 25 mm into end grain. In 18 mm sheet go 12 to 13 mm into the face.
- Shelves 18 mm thick sag visibly beyond about 700 mm with books (25 to 35 kg per metre). Put `load_kg` on shelves and tops so the build estimates it.

## 7. Order of assembly

Walk through it before writing steps. Common traps: a back panel that must go in before the last side; a drawer runner that cannot be screwed once the top is on; four sides that all need to slide in different directions at once. If the exploded view shows a part leaving through another, the joint direction (`dir`) is probably wrong.

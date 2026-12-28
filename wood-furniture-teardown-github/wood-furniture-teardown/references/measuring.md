# Measuring from photos

## Order of work

1. `python scripts/rectify.py photo.jpg --grid --out grid.png` and read pixel coordinates of corners.
2. Pick the largest flat face with a known size. Give its four corners:
   `python scripts/rectify.py photo.jpg "x,y x,y x,y x,y" --w 1200 --out front.png`
   Corners go top-left, top-right, bottom-right, bottom-left, and must be a true rectangle on one plane.
3. Read positions off the grid. Repeat for the side, using the height you now know (`--h`).
4. Write the numbers down in one table before modelling: overall, then positions along each axis, then thicknesses.

## What goes wrong

- **Depth.** Only points on the rectified plane are true. Legs set back 80 mm on a piece photographed from 2.5 m read about 3 percent small. Correct with (distance + setback) / distance, or measure them against something in their own plane.
- **Overall width is often not the front face.** Tops overhang and sides bow. A published width is the widest point, usually the top. Work inwards from there.
- **Cut-out product shots** may be cropped or stretched. If the ratio the script estimates differs more than 5 percent from the published sizes, trust a room photo instead.
- **Phone photos at close range** bend straight lines near the edges. Use points in the middle two thirds.
- **Straight-on photos** give good width and height and no depth at all. Take depth from another photo or a standard, and mark it.

Expect 1 to 2 percent on a rectified face with a known size, 3 to 5 percent elsewhere, and worse for thicknesses under 25 mm. Thickness is better decided than measured: snap to stock.

## Setting `evidence`

- `measured`: the user or a listing gave it, or it was read off a rectified face with a known size on the same plane.
- `scaled`: read from proportions in a photo.
- `inferred`: not visible, follows from the construction (drawer bottoms, the back rail).
- `assumed`: could easily be otherwise.

## Typical sizes, for when there is no scale (mm)

| Piece | Height | Depth | Other |
|---|---|---|---|
| Desk | 720 to 760 | 600 to 800 | knee space at least 600 wide, 620 high |
| Dining table | 730 to 760 | 800 to 1000 | 600 per seat |
| Coffee table | 350 to 450 | 500 to 700 | |
| Dining chair seat | 430 to 460 | 400 to 450 | back 800 to 950 overall |
| Bar stool seat | 650 or 750 | 350 to 400 | |
| Bedside table | 450 to 600 | 350 to 450 | |
| Sideboard | 700 to 850 | 400 to 500 | |
| Bookcase | up to 2200 | 250 to 350 | shelves 600 to 900 wide |
| Bed | mattress plus 20 to 40 | | rail top 300 to 450 |
| Kitchen worktop | 850 to 950 | 600 | |

Other rulers inside a photo: A4 paper 210 x 297, vinyl record sleeve 315, paperback about 178 to 198 high, standard brick course 75 (UK, incl. joint), light switch plate about 80 to 86 (Europe), EU socket the same. Two rulers that agree are worth more than one.

## Stock thicknesses to snap to

Solid, finished: 12, 15, 18, 20, 22, 24, 27, 30, 35, 40, 45, 60. Sheet: 3, 4, 6, 9, 12, 15, 18 (19), 21, 24, 25. In North America: 1/4, 1/2, 3/4, 1, 1 1/4, 1 1/2, 1 3/4 in, and sheets that are slightly under nominal.

#!/usr/bin/env python3
"""Turn a flat face in a photo into a straight-on view with a millimetre grid.

  python rectify.py photo.jpg "x,y x,y x,y x,y" --w 1200 [--h 350] --out face.png [--margin 0.3]
  python rectify.py photo.jpg --crop x0,y0,x1,y1 --out crop.png        (enlarge a detail)
  python rectify.py photo.jpg --grid --out grid.png                    (pixel grid, to read corner coordinates)

Corners go top-left, top-right, bottom-right, bottom-left of a true rectangle on the piece.
Give the one size you know (--w or --h). The other is estimated from the perspective, and the
estimate is unreliable when the photo is nearly straight-on; the script says so.
Only points ON that plane read true. Anything in front of or behind it is off by its distance.
"""
import argparse, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


def homography(src, dst):
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    return np.linalg.svd(np.array(A, float))[2][-1].reshape(3, 3)


def aspect(q, W, H):
    """Width/height of the real rectangle, assuming the picture was not cropped off-centre."""
    c = np.array([W / 2, H / 2])
    m1, m2, m4, m3 = [np.append(np.array(p) - c, 1.0) for p in q]      # tl tr br bl -> m1 m2 m4 m3
    k2 = np.dot(np.cross(m1, m4), m3) / np.dot(np.cross(m2, m4), m3)
    k3 = np.dot(np.cross(m1, m4), m2) / np.dot(np.cross(m3, m4), m2)
    n2, n3 = k2 * m2 - m1, k3 * m3 - m1
    f2 = None
    if abs(n2[2] * n3[2]) > 1e-9:
        f2 = -(n2[0] * n3[0] + n2[1] * n3[1]) / (n2[2] * n3[2])
    plain = math.hypot(n2[0], n2[1]) / math.hypot(n3[0], n3[1])
    lo, hi = (0.5 * max(W, H)) ** 2, (4 * max(W, H)) ** 2
    if f2 is None or not lo < f2 < hi:
        return plain, None
    s = lambda n: math.sqrt((n[0] ** 2 + n[1] ** 2) / f2 + n[2] ** 2)
    return s(n2) / s(n3), math.sqrt(f2)


def grid(im, step, sx=1.0, ox=0, oy=0, flip=None):
    d = ImageDraw.Draw(im)
    try:
        ft = ImageFont.load_default(size=15)
    except TypeError:
        ft = ImageFont.load_default()
    n = 0
    a = math.ceil(-ox / sx / step) * step
    while a * sx + ox < im.width:
        x = a * sx + ox
        d.line([(x, 0), (x, im.height)], fill=(255, 0, 80) if a % (step * 5) == 0 else (255, 190, 200), width=1)
        if a % (step * 2) == 0:
            d.text((x + 2, 2), f"{a:g}", fill=(255, 0, 80), font=ft, stroke_width=2, stroke_fill="white")
        a += step
    a = math.ceil(-oy / sx / step) * step
    while a * sx + oy < im.height:
        y = a * sx + oy
        d.line([(0, y), (im.width, y)], fill=(0, 90, 255) if a % (step * 5) == 0 else (180, 205, 255), width=1)
        if a % (step * 2) == 0:
            d.text((2, y + 1), f"{a if flip is None else flip - a:g}", fill=(0, 90, 255), font=ft, stroke_width=2, stroke_fill="white")
        a += step
    return im


ap = argparse.ArgumentParser()
ap.add_argument("photo"); ap.add_argument("corners", nargs="?")
ap.add_argument("--w", type=float); ap.add_argument("--h", type=float)
ap.add_argument("--margin", type=float, default=0.3); ap.add_argument("--out", default="face.png")
ap.add_argument("--crop"); ap.add_argument("--grid", action="store_true"); ap.add_argument("--step", type=float, default=0)
a = ap.parse_args()
im = ImageOps.exif_transpose(Image.open(a.photo)).convert("RGB")
if a.crop:
    x0, y0, x1, y1 = map(int, a.crop.split(","))
    c = im.crop((x0, y0, x1, y1))
    k = min(6, 1400 / max(c.size))
    c = c.resize((round(c.width * k), round(c.height * k)), Image.LANCZOS)
    st = a.step or max(5, round((x1 - x0) / 20 / 10) * 10)
    grid(c, st, k, -(x0 % st) * k if False else 0, 0).save(a.out)
    print(f"crop {a.crop}, grid every {st:g} px measured from the crop's corner, enlarged {k:.2f}x -> {a.out}")
    sys.exit()
if a.grid:
    st = a.step or round(max(im.size) / 20 / 10) * 10
    grid(im, st).save(a.out)
    print(f"{im.width} x {im.height} px, grid every {st:g} px -> {a.out}")
    sys.exit()
if not a.corners or not (a.w or a.h):
    sys.exit("need 4 corners and --w or --h")
q = [tuple(map(float, p.split(","))) for p in a.corners.split()]
asp, f = aspect(q, *im.size)
print(f"width/height estimated from perspective: {asp:.3f}" + (f" (focal length {f:.0f} px)" if f else " (photo too straight-on or cropped for a real estimate: treat as rough, about 5 percent)"))
W = a.w or a.h * asp
H = a.h or a.w / asp
print(f"face taken as {W:.0f} x {H:.0f} mm")
if a.w and a.h and abs(W / H / asp - 1) > 0.05:
    print(f"NOTE the sizes given have ratio {W / H:.3f}, the photo suggests {asp:.3f}: check the corners or the sizes")
s = 1100 / max(W, H)
m = a.margin * min(W, H) * s
dst = [(m, m), (m + W * s, m), (m + W * s, m + H * s), (m, m + H * s)]
Hm = homography(dst, q)
Hm /= Hm[2, 2]
out = im.transform((round(W * s + 2 * m), round(H * s + 2 * m)), Image.PERSPECTIVE, Hm.ravel()[:8].tolist(), Image.BICUBIC)
st = a.step or (50 if max(W, H) > 600 else 20)
grid(out, st, s, m, m).save(a.out)
print(f"{a.out}: grid every {st:g} mm, origin at the top-left corner given")

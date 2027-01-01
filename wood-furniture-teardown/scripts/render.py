"""Small z-buffer renderer, so previews work without a browser or GPU."""
import math
import numpy as np
from PIL import Image, ImageDraw


def camera(az, el, fov, lo, hi, W, H, dist=None):
    c = (np.array(lo) + np.array(hi)) / 2
    a, e = math.radians(az), math.radians(el)
    # az 0 looks at the front (from -Y); positive az moves the camera to the viewer's right
    d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    f = -d
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    k = (min(W, H) / 2) / math.tan(math.radians(fov) / 2)
    if dist is None:
        cs = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - c
        dist = 0
        for q in cs:
            zz = -q @ f
            dist = max(dist, abs(q @ r) * k / (W * 0.46) + zz, abs(q @ u) * k / (H * 0.46) + zz)
    return c + d * dist, r, u, f, k


def render(meshes, colors, cam, W=1100, H=800, bg=(238, 239, 237), alpha=False):
    eye, r, u, f, k = cam
    zb = np.full((H, W), np.inf)
    nb = np.zeros((H, W, 3))
    ib = np.full((H, W), -1, int)
    img = np.zeros((H, W, 3)) + np.array(bg)
    light = np.array([-0.45, -0.7, 0.85]); light /= np.linalg.norm(light)
    for n, ((v, t), col) in enumerate(zip(meshes, colors)):
        p = v - eye
        z = p @ f
        x = W / 2 + k * (p @ r) / z
        y = H / 2 - k * (p @ u) / z
        tri = v[t]
        nn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(nn, axis=1)
        for i in range(len(t)):
            if ln[i] < 1e-9:
                continue
            N = nn[i] / ln[i]
            a, b, c = t[i]
            if N @ (tri[i, 0] - eye) > 0 or min(z[a], z[b], z[c]) < 1:
                continue
            X, Y, Z = x[[a, b, c]], y[[a, b, c]], z[[a, b, c]]
            x0, x1 = max(int(X.min()), 0), min(int(X.max()) + 1, W - 1)
            y0, y1 = max(int(Y.min()), 0), min(int(Y.max()) + 1, H - 1)
            if x0 > x1 or y0 > y1:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
            if abs(den) < 1e-9:
                continue
            w0 = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / den
            w1 = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / den
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            iz = w0 / Z[0] + w1 / Z[1] + w2 / Z[2]
            zz = np.where(m, 1 / np.where(m, iz, 1), np.inf)
            S = (slice(y0, y1 + 1), slice(x0, x1 + 1))
            hit = m & (zz < zb[S])
            zb[S][hit] = zz[hit]
            ib[S][hit] = n
            nb[S][hit] = N
            img[S][hit] = np.array(col) * (0.5 + 0.55 * max(0, N @ light))
    e = np.zeros((H, W), bool)
    for ax in (0, 1):
        di = np.diff(ib, axis=ax) != 0
        dn = np.abs(np.diff(nb, axis=ax)).sum(axis=2) > 0.5
        g = di | dn
        if ax == 0:
            e[1:] |= g
        else:
            e[:, 1:] |= g
    img[e & (ib >= 0)] *= 0.35
    if alpha:
        img = np.dstack([img, np.where(ib >= 0, 255, 0)])
    return Image.fromarray(np.clip(img, 0, 255).astype("uint8"))


def thumbnail(meshes, colors, view, lo, hi, path, W=900, H=640):
    """Smooth picture on a transparent ground for the library cards."""
    im = render(meshes, colors, camera(*view, lo, hi, W * 2, H * 2), W * 2, H * 2, bg=(0, 0, 0), alpha=True)
    a = np.asarray(im, float)
    k = a[..., 3:] / 255
    a = np.dstack([a[..., :3] * k, a[..., 3:]]).reshape(H, 2, W, 2, 4).mean(axis=(1, 3))      # average with premultiplied colour
    a[..., :3] /= np.maximum(a[..., 3:] / 255, 1e-6)
    Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "RGBA").quantize(128, method=Image.Quantize.FASTOCTREE).save(path)


def side_by_side(photo, img, path):
    p = Image.open(photo).convert("RGB")
    p = p.resize((round(p.width * img.height / p.height), img.height))
    out = Image.new("RGB", (p.width + img.width + 12, img.height), "white")
    out.paste(p, (0, 0)); out.paste(img, (p.width + 12, 0))
    out.save(path)

"""Low-level drawing helpers for the thriller look: float canvases (H x W x 3, 0..1), soft light, masks, silhouettes, fog, bloom, grain, glitch."""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

BASE = Path(__file__).parent
W, H = 720, 1280
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

PALS = {  # top, bottom, light, accent, fog
    "ice": dict(top=(.015, .03, .055), bot=(.04, .09, .125), light=(.62, .83, 1.0), accent=(.45, .85, 1.0), fog=(.35, .5, .62)),
    "blood": dict(top=(.035, .008, .012), bot=(.11, .02, .03), light=(1.0, .5, .38), accent=(.95, .16, .2), fog=(.5, .18, .2)),
    "sick": dict(top=(.02, .03, .012), bot=(.06, .1, .04), light=(.82, 1.0, .55), accent=(.72, .95, .3), fog=(.35, .5, .22)),
    "violet": dict(top=(.025, .012, .05), bot=(.09, .04, .15), light=(.76, .6, 1.0), accent=(.82, .45, 1.0), fog=(.4, .28, .58)),
    "amber": dict(top=(.03, .02, .01), bot=(.13, .075, .025), light=(1.0, .76, .42), accent=(1.0, .66, .2), fog=(.55, .38, .2)),
}


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pr(t, a, b):
    return ease((t - a) / max(1e-6, b - a))


@lru_cache(maxsize=None)
def font(kind, size):
    p = {"anton": "Anton-Regular.ttf", "pb": "Poppins-Bold.ttf", "pm": "Poppins-Medium.ttf", "card": "Cardo-Italic.ttf", "cardb": "Cardo-Bold.ttf", "mono": "AnonymousPro-Bold.ttf"}[kind]
    return ImageFont.truetype(str(BASE / "fonts" / p), int(size))


def grad(top, bot, h=H, w=W):
    k = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    return (np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k) * np.ones((1, w, 1), np.float32)


def glow(img, cx, cy, r, color, k=1.0, sy=1.0):
    """additive radial light (soft falloff). sy < 1 squashes it vertically"""
    k = max(0.0, float(k))
    if k <= 0:
        return
    x0, x1 = int(max(0, cx - r * 3)), int(min(W, cx + r * 3))
    y0, y1 = int(max(0, cy - r * 3 * max(sy, .3))), int(min(H, cy + r * 3 * max(sy, .3)))
    if x1 <= x0 or y1 <= y0:
        return
    d2 = ((XX[y0:y1, x0:x1] - cx) ** 2 + ((YY[y0:y1, x0:x1] - cy) / sy) ** 2) / (r * r)
    a = (k / (1 + d2 * 2.2)) ** 1.35
    img[y0:y1, x0:x1] += a[..., None] * np.array(color, np.float32)


def mask_poly(polys, ss=2, blur=0.0):
    """polys: list of point lists -> float mask H x W (anti-aliased)"""
    im = Image.new("L", (W * ss, H * ss), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon([(x * ss, y * ss) for x, y in p], fill=255)
    m = np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255
    return gaussian_filter(m, blur) if blur else m


def mask_draw(fn, ss=2, blur=0.0):
    """fn(draw, s) draws white on a black L canvas at scale s"""
    im = Image.new("L", (W * ss, H * ss), 0)
    fn(ImageDraw.Draw(im), ss)
    m = np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255
    return gaussian_filter(m, blur) if blur else m


def paint(img, m, color, a=1.0):
    mm = (m * a)[..., None]
    img *= (1 - mm)
    img += mm * np.array(color, np.float32)


def blur_img(img, s):
    return np.stack([gaussian_filter(img[..., c], s) for c in range(3)], -1)


# ------------------------------------------------------------------ people
def person_polys(cx, foot, h, pose="stand", sway=0.0):
    """returns (polygons, lines[(pts,width)]) for a simple standing silhouette; h = full height in px"""
    u = h / 100.0
    top = foot - h
    hx = cx + sway * u * .6
    polys = []
    lines = []
    polys.append([(hx - 6.5 * u * math.cos(a), top + 7.5 * u - 7.5 * u * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24)])           # head
    polys.append([(cx - 2.2 * u, top + 14 * u), (cx + 2.2 * u, top + 14 * u), (cx + 2.5 * u, top + 18 * u), (cx - 2.5 * u, top + 18 * u)])  # neck
    polys.append([(cx - 15 * u, top + 19 * u), (cx + 15 * u, top + 19 * u), (cx + 13 * u, top + 52 * u), (cx - 13 * u, top + 52 * u)])      # torso / coat
    polys.append([(cx - 13 * u, top + 48 * u), (cx + 13 * u, top + 48 * u), (cx + 16 * u, top + 74 * u), (cx - 16 * u, top + 74 * u)])      # coat flare
    polys.append([(cx - 11 * u, top + 70 * u), (cx - 1 * u, top + 70 * u), (cx - 3 * u, foot), (cx - 11.5 * u, foot)])                     # legs
    polys.append([(cx + 1 * u, top + 70 * u), (cx + 11 * u, top + 70 * u), (cx + 11.5 * u, foot), (cx + 3 * u, foot)])
    if pose == "wave":
        lines.append(([(cx + 14 * u, top + 22 * u), (cx + 22 * u, top + 10 * u), (cx + 20 * u, top - 4 * u)], 5 * u))
        lines.append(([(cx - 14 * u, top + 22 * u), (cx - 18 * u, top + 48 * u), (cx - 17 * u, top + 62 * u)], 5 * u))
    elif pose == "armface":
        lines.append(([(cx + 14 * u, top + 22 * u), (cx + 24 * u, top + 8 * u), (cx + 22 * u, top - 6 * u)], 5 * u))
        lines.append(([(cx - 14 * u, top + 22 * u), (cx - 12 * u, top + 8 * u), (cx - 3 * u, top + 6 * u)], 5 * u))
    else:
        lines.append(([(cx + 14 * u, top + 22 * u), (cx + 18 * u, top + 48 * u), (cx + 17 * u, top + 62 * u)], 5 * u))
        lines.append(([(cx - 14 * u, top + 22 * u), (cx - 18 * u, top + 48 * u), (cx - 17 * u, top + 62 * u)], 5 * u))
    return polys, lines


def person_mask(cx, foot, h, pose="stand", sway=0.0, ss=2, blur=0.6):
    polys, lines = person_polys(cx, foot, h, pose, sway)

    def fn(d, s):
        for p in polys:
            d.polygon([(x * s, y * s) for x, y in p], fill=255)
        for pts, w in lines:
            d.line([(x * s, y * s) for x, y in pts], fill=255, width=int(w * s), joint="curve")
            for x, y in (pts[0], pts[-1]):
                d.ellipse(((x - w / 2) * s, (y - w / 2) * s, (x + w / 2) * s, (y + w / 2) * s), fill=255)
    return mask_draw(fn, ss, blur)


# ------------------------------------------------------------------ atmosphere
_FOG = {}


def fog_tex(seed, scale=(120, 200), sigma=(14, 26)):
    k = (seed, scale)
    if k not in _FOG:
        rg = np.random.default_rng(seed)
        a = gaussian_filter(rg.random((H // 4, W // 2), dtype=np.float32), (sigma[0] / 4, sigma[1] / 4), mode="wrap")
        a = (a - a.min()) / (a.max() - a.min() + 1e-6)
        im = Image.fromarray((a * 255).astype(np.uint8)).resize((W * 2, H), Image.BILINEAR)
        _FOG[k] = np.asarray(im, np.float32) / 255
    return _FOG[k]


def fog_layer(img, t, seed, color, strength=.4, speed=14, ybias=None):
    f = fog_tex(seed)
    off = int(t * speed) % W
    layer = f[:, off:off + W]
    if ybias is not None:
        layer = layer * ybias
    img += (layer ** 1.6 * strength)[..., None] * np.array(color, np.float32)


_VIG = None


def vignette(power=1.0):
    global _VIG
    if _VIG is None:
        d = np.sqrt(((XX - W / 2) / (W * .62)) ** 2 + ((YY - H * .46) / (H * .62)) ** 2)
        _VIG = np.clip(1.08 - d ** 2.1, .06, 1).astype(np.float32)[..., None]
    return _VIG ** power


def bloom(img, k=.55, thr=.55):
    small = img[::4, ::4]
    b = np.clip(small - thr, 0, 1)
    b = np.stack([gaussian_filter(b[..., c], 5) for c in range(3)], -1)
    im = Image.fromarray(np.clip(b * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return img + np.asarray(im, np.float32) / 255 * k


def glitch(img, rg, amt):
    """RGB split + horizontal slice tearing, amt 0..1"""
    out = img.copy()
    s = int(2 + 12 * amt)
    out[..., 0] = np.roll(img[..., 0], s, axis=1)
    out[..., 2] = np.roll(img[..., 2], -s, axis=1)
    for _ in range(int(2 + 6 * amt)):
        y = int(rg.integers(0, H - 60))
        h = int(rg.integers(8, 60))
        out[y:y + h] = np.roll(out[y:y + h], int(rg.integers(-40, 40) * (.4 + amt)), axis=1)
    return out


def grade(img, rg, flick=0.0, grain=.045, vig=1.0, do_bloom=True, bloom_k=.5):
    img = img * (1 + flick)
    if do_bloom:
        img = bloom(img, bloom_k)
    img = img * vignette(vig)
    img = img + (rg.random((H, W), dtype=np.float32) - .5)[..., None] * grain
    return np.clip(img, 0, 1)


def to_u8(img):
    return (np.clip(np.nan_to_num(img, nan=0.0, posinf=1.0, neginf=0.0), 0, 1) * 255).astype(np.uint8)

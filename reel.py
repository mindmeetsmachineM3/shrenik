"""Render one Reel (one part of a 3-part story): scenes + subtitles + kinetic text + generated sound + voice."""
import math
import re
import subprocess
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import gfx
import noir
import story as S
from ff import FFMPEG
import sound
import voice
from gfx import H, W, font, pr, ease

FPS = 24
STRONG = {"hit", "sting", "stamp", "glass", "knock"}
_SHADE = None


def _shade():
    global _SHADE
    if _SHADE is None:
        y = np.linspace(0, 1, H, dtype=np.float32)
        _SHADE = (1 - .72 * np.clip((y - .66) / .26, 0, 1) ** 1.4 - .35 * np.clip((.1 - y) / .1, 0, 1))[:, None, None]
    return _SHADE


def _words(text, maxw, f, d):
    lines, cur = [], []
    for w in text.split():
        t = " ".join(cur + [w])
        if cur and d.textlength(t, font=f) > maxw:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def overlay(img, story, part, scene, t, dur, gt, total, acc):
    """text layers on a uint8 frame"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ac = tuple(int(c * 255) for c in acc)
    # top bar
    d.rectangle((40, 66, 46, 100), fill=ac + (255,))
    d.text((58, 83), f"PART {part}/{story.get('total', 3)}", font=font("anton", 30), fill=(245, 245, 248, 245), anchor="lm")
    d.text((W - 40, 83), story["title"][:26].upper(), font=font("pm", 17), fill=(200, 205, 215, 170), anchor="rm")
    # tag line
    ta = min(pr(t, 0, .5), 1 - pr(t, 2.4, 3.0)) if scene is not None and gt < 3.2 else 0
    if ta > 0:
        d.text((W / 2, 142), story["tag"], font=font("pb", 17), fill=ac + (int(255 * ta),), anchor="mm")
        d.line((W / 2 - 150, 164, W / 2 + 150, 164), fill=ac + (int(150 * ta),), width=1)
    # kinetic text
    if scene["text"] and scene["motif"] not in ("card", "file", "phone", "followcard"):
        a = min(pr(t, .35, .7), 1 - pr(t, dur - .35, dur - .05))
        if a > 0:
            txt = scene["text"]
            size = 66 if len(txt) <= 14 else 50
            f = font("anton", size * (1.18 - .18 * a))
            lines = [txt] if len(txt) <= 16 or " " not in txt else [" ".join(txt.split()[:len(txt.split()) // 2 + 1]), " ".join(txt.split()[len(txt.split()) // 2 + 1:])]
            y = 232 if len(lines) == 1 else 212
            for i, ln in enumerate(filter(None, lines)):
                jx = int((np.random.default_rng(int(t * 24)).random() - .5) * 6 * (1 - a))
                for ox, oy in ((-3, 3), (3, 3), (-3, -3), (3, -3), (0, 4)):
                    d.text((W / 2 + ox + jx, y + oy + i * (size + 8)), ln, font=f, fill=(0, 0, 0, int(220 * a)), anchor="mm")
                d.text((W / 2 + jx, y + i * (size + 8)), ln, font=f, fill=(250, 250, 252, int(255 * a)), anchor="mm")
            d.line((W / 2 - 60 * a, y + len(lines) * (size + 8) - 18, W / 2 + 60 * a, y + len(lines) * (size + 8) - 18), fill=ac + (int(255 * a),), width=4)
    # subtitles: words appear as they are spoken
    say = scene["say"]
    f = font("pb", 38)
    lines = _words(say, 610, f, d)
    n = sum(len(x) for x in lines)
    start, end = .15, max(1.2, dur - .7)
    wts = [len(w) + 2 for ln in lines for w in ln]
    tot, acc_t, marks = sum(wts), 0.0, []
    for w in wts:
        marks.append(start + (end - start) * acc_t / tot)
        acc_t += w
    cur = max([i for i, m in enumerate(marks) if t >= m] or [-1])
    y = 975 - (len(lines) - 1) * 28
    k = 0
    for ln in lines:
        full = d.textlength(" ".join(ln), font=f)
        x = W / 2 - full / 2
        for w in ln:
            if k <= cur:
                col = (255, 255, 255, 255) if k < cur else ac + (255,)
                a_ = ease((t - marks[k]) / .18)
                for ox, oy in ((-2, 2), (2, 2), (0, 3), (-2, -1), (2, -1)):
                    d.text((x + ox, y + oy + (1 - a_) * 6), w, font=f, fill=(0, 0, 0, int(230 * a_)))
                d.text((x, y + (1 - a_) * 6), w, font=f, fill=col[:3] + (int(255 * a_),))
            x += d.textlength(w + " ", font=f)
            k += 1
        y += 56
    # end hint + progress
    if gt > total - 3.0:
        a = pr(gt, total - 3.0, total - 2.4)
        hint = f"NEXT: PART {part + 1}  ·  FOLLOW  >" if part < story.get("total", 3) else "KAL EK NAYI KAHANI  >"
        d.text((W / 2, 1148), hint, font=font("pb", 22), fill=ac + (int(255 * a),), anchor="mm")
    d.rectangle((40, 1236, W - 40, 1239), fill=(255, 255, 255, 40))
    d.rectangle((40, 1236, 40 + (W - 80) * gt / max(total, 1), 1239), fill=ac + (255,))
    base = Image.fromarray(img).convert("RGBA")
    return np.asarray(Image.alpha_composite(base, ov).convert("RGB"))


def render(story, part, out, fake=False, tmp="/tmp/thr_tmp"):
    """story: story dict; part 1..3 -> mp4 path"""
    tmp = Path(tmp) / f"{story['id']}_p{part}"
    tmp.mkdir(parents=True, exist_ok=True)
    S.ensure_part(story, part)                                  # writes the script now if only the outline exists
    scenes_ = S.scenes_for(story, part)
    seed = zlib.crc32(story["id"].encode()) % 100000
    durs, vwav, vname = voice.build([s["say"] for s in scenes_], tmp, fake)
    total = sum(durs)
    music, sfxw = sound.compose(durs, [s["sfx"] for s in scenes_], total, seed + part * 11, "cliff" if part < story.get("total", 3) else "resolve", tmp)
    mix = tmp / "mix.wav"
    sound.mix(vwav, music, sfxw, mix)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(mix),
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "4500k", "-bufsize", "9000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", str(out)], stdin=subprocess.PIPE)
    pal = story["palette"]
    acc = gfx.PALS[pal]["accent"]
    rg = np.random.default_rng(seed)
    shade = _shade()
    gt0 = 0.0
    for k, s in enumerate(scenes_):
        d = durs[k]
        sc = noir.Scene(s["motif"], pal, seed + part * 3, s["text"], s["intensity"], s["say"], idx=k)
        strong = s["sfx"] in STRONG
        n = int(d * FPS)
        for f in range(n):
            t = f / FPS
            gt = gt0 + t
            img = sc.frame(t, d)
            g = max(0.0, 1 - t / (.38 if strong else .22))
            if g > 0:
                img = gfx.glitch(img, rg, g * (1.0 if strong else .5))
                img = img + g * (.32 if strong else .08)
            img = img * shade
            fl = sc.flicker(t, .05 + .06 * s["intensity"])
            img = gfx.grade(img, rg, fl, grain=.038, vig=1.0 + .25 * s["intensity"])
            u8 = gfx.to_u8(img)
            zoom = 1.0 + .07 * (t / max(d, 1)) + (.015 if strong and t < .25 else 0)
            if zoom > 1.001:
                cw, ch = W / zoom, H / zoom
                sx = min(W - cw, max(0.0, (W - cw) / 2 + (rg.random() - .5) * 3.0 * s["intensity"]))
                sy = min(H - ch, max(0.0, (H - ch) / 2 + (rg.random() - .5) * 3.0 * s["intensity"]))
                u8 = np.asarray(Image.fromarray(u8).resize((W, H), Image.BICUBIC, box=(sx, sy, sx + cw, sy + ch)))
            u8 = overlay(u8, story, part, s, t, d, gt, total, acc)
            p.stdin.write(u8.tobytes())
        gt0 += d
    p.stdin.close()
    p.wait()
    return str(out), vname, total

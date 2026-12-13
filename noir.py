"""Thriller scenes: every motif builds a dark, lit still (static) once per scene and animates cheap dynamic parts per frame.
Scene(motif, pal, seed, text, intensity, say).frame(t, dur) -> float image H x W x 3 (before text overlays)."""
import math

import numpy as np
from PIL import Image, ImageDraw

import gfx
from gfx import (H, W, PALS, YY, XX, ease, fog_layer, glow, grad, mask_draw, mask_poly, paint, person_mask, pr, font)

CROWD_WORDS = ("log ", "logon", "sainkadon", "darjano", "bheed", "crowd")


class Scene:
    def __init__(self, motif, pal, seed, text="", intensity=.5, say="", idx=0):
        self.m, self.pal, self.seed, self.text, self.k, self.say, self.idx = motif, PALS[pal], int(seed), text, float(intensity), say, idx
        self.rg = np.random.default_rng(self.seed + 7919 * idx)
        self.light = np.array(self.pal["light"], np.float32)
        self.acc = np.array(self.pal["accent"], np.float32)
        self.base = grad(self.pal["top"], self.pal["bot"]).copy()
        self.flash_times = sorted(self.rg.uniform(.6, 4.5, 2).tolist())
        getattr(self, "build_" + motif)()

    # ----- shared dynamic helpers
    def flicker(self, t, amp=.12):
        return amp * (np.sin(t * 31 + self.seed) * np.sin(t * 17.3) * (.5 + self.k) + (self.rg.random() - .5) * .08 * self.k)

    def frame(self, t, dur):
        img = getattr(self, "dyn_" + self.m)(t, dur)
        return img

    # =================================================================== corridor
    def build_corridor(self):
        img = self.base
        vp = (W / 2, 520)
        fw, fh = 70, 105
        far = (vp[0] - fw, vp[1] - fh, vp[0] + fw, vp[1] + fh * .8)
        near = (-260, -80, W + 260, 1180)
        self.far = far
        L = lambda s: (near[0] + (far[0] - near[0]) * s, near[1] + (far[1] - near[1]) * s, near[3] + (far[3] - near[3]) * s)
        R = lambda s: (near[2] + (far[2] - near[2]) * s, near[1] + (far[1] - near[1]) * s, near[3] + (far[3] - near[3]) * s)
        wall = np.array(self.pal["bot"], np.float32) * 1.2
        floor = np.array(self.pal["bot"], np.float32) * 1.7
        ceil = np.array(self.pal["top"], np.float32) * .8
        paint(img, mask_poly([[(near[0], near[1]), (far[0], far[1]), (far[0], far[3]), (near[0], near[3])]]), wall)
        paint(img, mask_poly([[(near[2], near[1]), (far[2], far[1]), (far[2], far[3]), (near[2], near[3])]]), wall * .85)
        paint(img, mask_poly([[(near[0], near[1]), (near[2], near[1]), (far[2], far[1]), (far[0], far[1])]]), ceil)
        paint(img, mask_poly([[(near[0], near[3]), (near[2], near[3]), (far[2], far[3]), (far[0], far[3])]]), floor)
        for s0, s1, side in ((.18, .3, 0), (.42, .52, 0), (.62, .7, 0), (.26, .38, 1), (.5, .6, 1), (.72, .8, 1)):      # doors in the walls
            f = L if side == 0 else R
            xa, ta, ba = f(s0)
            xb, tb, bb = f(s1)
            top_a, top_b = ba - (ba - ta) * .72, bb - (bb - tb) * .72
            paint(img, mask_poly([[(xa, top_a), (xb, top_b), (xb, bb), (xa, ba)]], blur=.6), np.array(self.pal["top"], np.float32) * .5)
            paint(img, mask_poly([[(xa, top_a - 8), (xb, top_b - 4), (xb, top_b), (xa, top_a)]]), floor * 1.6, .7)       # lintel
        # floor sheen: a lighter lane toward the light
        paint(img, mask_poly([[(vp[0] - 160, near[3]), (vp[0] + 160, near[3]), (vp[0] + 12, far[3]), (vp[0] - 12, far[3])]], blur=18), self.light * .22, .9)
        self.ceil_lights = [(vp[0], near[1] + (far[1] - near[1]) * s, 56 * (1 - s) + 8) for s in (.2, .45, .66, .8)]
        # the far door
        paint(img, mask_poly([[(far[0] + 14, far[1] + 30), (far[2] - 14, far[1] + 30), (far[2] - 14, far[3]), (far[0] + 14, far[3])]]), self.light * .55)
        self.fig = person_mask(vp[0], far[3], 118, "stand", blur=.8)
        self.img0 = img

    def dyn_corridor(self, t, dur):
        img = self.img0.copy()
        vp = (W / 2, 520)
        pulse = .75 + .25 * math.sin(t * 2.3)
        glow(img, vp[0], vp[1] + 20, 130, self.light, .75 * pulse + self.flicker(t) * 2, .8)
        for i, (x, y, r) in enumerate(self.ceil_lights):
            on = 1.0 if math.sin(t * 40 + i * 5) > -.85 + .3 * (1 - self.k) else .15
            glow(img, x, y, r * 1.4, self.light, .5 * on, .5)
        appear = pr(t, dur * .35, dur * .7) * (1 if self.k > .55 else 0)
        if appear:
            paint(img, self.fig * min(1, appear), (0.0, 0.0, 0.0), .96)
        fog_layer(img, t, self.seed, self.pal["fog"], .14 + .12 * self.k, 9)
        return img

    # =================================================================== window
    def build_window(self):
        img = self.base
        x0, y0, x1, y1 = 150, 250, 570, 830
        sky = grad((.02, .04, .09), (.07, .1, .17), H, W)
        paint(img, mask_poly([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]), sky[0, 0], 1)
        glass = np.zeros_like(img)
        glass += sky
        # distant roofs and a street lamp bokeh
        roofs = [[(x0, y1), (x0, 740), (x0 + 60, 740), (x0 + 60, 700), (x0 + 130, 700), (x0 + 130, 760), (x0 + 230, 760), (x0 + 230, 720), (x0 + 330, 720), (x0 + 330, 770),
                  (x1, 770), (x1, y1)]]
        glass_m = mask_poly([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])
        paint(glass, mask_poly(roofs), (.015, .02, .03), 1)
        for bx, by, br in ((330, 745, 26), (250, 780, 14), (470, 790, 18)):
            glow(glass, bx, by, br, self.light, .5, 1)
        img = img * (1 - glass_m[..., None]) + glass * glass_m[..., None]
        # frame + panes
        fr = (np.array(self.pal["bot"], np.float32) * 2.2).clip(0, .5)
        paint(img, mask_draw(lambda d, s: [d.rectangle((a * s, b * s, c * s, e * s), outline=255, width=int(14 * s)) for a, b, c, e in ((x0, y0, x1, y1),)] or None), fr)
        paint(img, mask_poly([[(360 - 7, y0), (360 + 7, y0), (360 + 7, y1), (360 - 7, y1)], [(x0, 540 - 7), (x1, 540 - 7), (x1, 540 + 7), (x0, 540 + 7)]]), fr)
        paint(img, mask_poly([[(x0 - 30, y1 + 14), (x1 + 30, y1 + 14), (x1 + 30, y1 + 36), (x0 - 30, y1 + 36)]]), fr * 1.2)               # sill
        # curtains
        paint(img, mask_poly([[(0, 180), (x0 + 36, 200), (x0 + 6, 640), (x0 + 46, 1000), (0, 1000)], [(W, 180), (x1 - 36, 200), (x1 - 6, 640), (x1 - 46, 1000), (W, 1000)]], blur=1.5), np.array(self.pal["top"], np.float32) * .35)
        self.win = (x0, y0, x1, y1)
        self.glass_m = glass_m
        self.stranger = person_mask(300, 770, 150, "stand", blur=1.0) * glass_m
        self.img0 = img
        self.drops = [(float(self.rg.uniform(x0 + 20, x1 - 20)), float(self.rg.uniform(y0, y1)), float(self.rg.uniform(.6, 1.6))) for _ in range(14)]

    def dyn_window(self, t, dur):
        img = self.img0.copy()
        x0, y0, x1, y1 = self.win
        fl = 0.0
        for ft in self.flash_times:
            fl = max(fl, math.exp(-abs(t - ft) * 11) if abs(t - ft) < .5 else 0)
        glass_m = self.glass_m[..., None]
        img += glass_m * fl * .55 * self.light * (.4 + self.k)
        if self.k > .5:
            paint(img, self.stranger, (0, 0, 0), min(1, .25 + fl * 1.6) * pr(t, .3, 1))
        # rain streaks on the glass
        ov = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(ov)
        rr = np.random.default_rng(self.seed)
        for i in range(70):
            x = rr.uniform(x0 + 10, x1 - 10)
            sp = rr.uniform(500, 900)
            y = (rr.uniform(0, y1 - y0) + t * sp) % (y1 - y0) + y0
            d.line((x, y, x - 3, y + rr.uniform(18, 40)), fill=int(rr.uniform(70, 140)), width=1)
        for (x, y, sp) in self.drops:
            yy = (y - y0 + t * 55 * sp) % (y1 - y0) + y0
            d.ellipse((x - 3, yy - 5, x + 3, yy + 5), fill=170)
        rain = np.asarray(ov, np.float32)[..., None] / 255
        img += rain * glass_m * np.array(self.pal["light"], np.float32) * .35
        glow(img, 700, 100, 200, self.light, .12 + fl * .2, 1)
        fog_layer(img, t, self.seed + 3, self.pal["fog"], .08, 6)
        return img

    # =================================================================== clock
    def build_clock(self):
        img = self.base
        cx, cy, R = 360, 520, 255
        wall = np.array(self.pal["bot"], np.float32) * 1.4
        img += wall * .6
        self.c = (cx, cy, R)
        ring = mask_draw(lambda d, s: d.ellipse(((cx - R) * s, (cy - R) * s, (cx + R) * s, (cy + R) * s), fill=255), 2, .5)
        face = mask_draw(lambda d, s: d.ellipse(((cx - R + 22) * s, (cy - R + 22) * s, (cx + R - 22) * s, (cy + R - 22) * s), fill=255), 2, .5)
        paint(img, ring, np.array(self.pal["bot"], np.float32) * 3.0 + .05)
        paint(img, face, (.78, .72, .6) * np.array([1, 1, 1], np.float32) * (np.array(self.pal["light"], np.float32) * .35 + .45) * .55)
        # ticks + numerals
        def ticks(d, s):
            for i in range(60):
                a = math.radians(i * 6 - 90)
                r1, r2 = R - 34, R - (62 if i % 5 == 0 else 46)
                d.line(((cx + r1 * math.cos(a)) * s, (cy + r1 * math.sin(a)) * s, (cx + r2 * math.cos(a)) * s, (cy + r2 * math.sin(a)) * s), fill=255, width=int((5 if i % 5 == 0 else 2) * s))
        paint(img, mask_draw(ticks, 2, .4), (.04, .035, .03))
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        f = font("anton", 58)
        for n in (12, 3, 6, 9):
            a = math.radians(n * 30 - 90)
            d.text((cx + (R - 100) * math.cos(a), cy + (R - 100) * math.sin(a)), str(n), font=f, fill=255, anchor="mm")
        paint(img, np.asarray(im, np.float32) / 255, (.05, .04, .035), .95)
        crackm = mask_draw(lambda d, s: [d.line([(x * s, y * s) for x, y in pts], fill=255, width=int(2 * s)) for pts in (
            [(cx + 40, cy - 190), (cx + 70, cy - 120), (cx + 40, cy - 60), (cx + 90, cy + 10), (cx + 60, cy + 70)], [(cx + 70, cy - 120), (cx + 130, cy - 110)], [(cx + 90, cy + 10), (cx + 150, cy + 30)])], 2, .4)
        self.crack = crackm
        self.img0 = img

    def dyn_clock(self, t, dur):
        img = self.img0.copy()
        cx, cy, R = self.c
        glow(img, 130, 120, 260, self.light, .35 + self.flicker(t, .3) * .5, 1)
        paint(img, self.crack, self.light, .55 * pr(t, dur * .4, dur * .5) if self.k > .6 else 0)
        sp = 1 + 22 * self.k * pr(t, .3, 1.6) * (1 - pr(t, dur * .72, dur * .86))
        ang_m = (t * 6 * sp * 4) % 360
        ang_h = (t * .5 * sp * 4 + 90) % 360
        ang_s = (math.floor(t * 1) * 6 + (1 - math.exp(-((t % 1) * 22))) * 6) % 360 if self.k < .65 else (t * 270) % 360
        if t > dur * .86 and self.k >= .65:
            ang_m, ang_h, ang_s = 0.0, 90.0, 0.0                                            # stops dead at 3:00... then the second hand trembles
        im = Image.new("L", (W * 2, H * 2), 0)
        d = ImageDraw.Draw(im)

        def hand(a, L, w):
            r = math.radians(a - 90)
            d.line(((cx - 40 * math.cos(r)) * 2, (cy - 40 * math.sin(r)) * 2, (cx + L * math.cos(r)) * 2, (cy + L * math.sin(r)) * 2), fill=255, width=int(w * 2))
        hand(ang_h, 120, 16)
        hand(ang_m, 180, 10)
        m = np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255
        paint(img, m, (.03, .025, .02), .96)
        im2 = Image.new("L", (W * 2, H * 2), 0)
        d2 = ImageDraw.Draw(im2)
        r = math.radians(ang_s - 90 + (2 * math.sin(t * 60) if t > dur * .86 and self.k >= .65 else 0))
        d2.line((cx * 2, cy * 2, (cx + 205 * math.cos(r)) * 2, (cy + 205 * math.sin(r)) * 2), fill=255, width=6)
        paint(img, np.asarray(im2.resize((W, H), Image.BILINEAR), np.float32) / 255, self.acc, .95)
        glow(img, cx, cy, 20, self.acc, .6, 1)
        fog_layer(img, t, self.seed + 1, self.pal["fog"], .06, 8)
        return img

    # =================================================================== mirror
    def build_mirror(self):
        img = self.base
        cx, top, bot, hw = 360, 190, 940, 190
        def arch(s, grow=0):
            pts = [(cx - hw - grow, bot + grow), (cx - hw - grow, top + hw), ]
            for a in np.linspace(math.pi, 2 * math.pi, 30):
                pts.append((cx + (hw + grow) * math.cos(a), top + hw + (hw + grow) * math.sin(a)))
            pts += [(cx + hw + grow, bot + grow)]
            return pts
        self.mir = mask_poly([arch(1)])
        frame = mask_poly([arch(1, 24)]) - self.mir
        paint(img, np.clip(frame, 0, 1), np.array(self.pal["light"], np.float32) * .28 + .05)
        inner = grad(np.array(self.pal["bot"], np.float32) * 1.8, np.array(self.pal["light"], np.float32) * .12)
        img = img * (1 - self.mir[..., None]) + inner * self.mir[..., None]
        self.person = person_mask(cx, bot - 22, 520, "stand", blur=1.2) * self.mir
        self.person2 = person_mask(cx + 42, bot - 22, 520, "stand", sway=.0, blur=1.2) * self.mir
        self.cr = []
        rg = np.random.default_rng(self.seed)
        o = (cx + 40, top + 330)
        for _ in range(7):
            ang = rg.uniform(0, 2 * math.pi)
            pts = [o]
            x, y = o
            for _ in range(int(rg.integers(4, 8))):
                ang += rg.uniform(-.7, .7)
                L = rg.uniform(40, 95)
                x, y = x + L * math.cos(ang), y + L * math.sin(ang)
                pts.append((x, y))
            self.cr.append(pts)
        self.img0 = img

    def dyn_mirror(self, t, dur):
        img = self.img0.copy()
        glow(img, 360, 420, 330, self.light, .35 + self.flicker(t, .25), 1.1)
        img = img * (1 - self.mir[..., None] * .0)
        paint(img, self.person, (0, 0, 0), .93)
        lag = pr(t, dur * .3, dur * .7)
        if self.k > .55 and lag > 0:
            paint(img, self.person2, (0, 0, 0), .55 * lag)
            eyes = mask_draw(lambda d, s: [d.ellipse(((x - 5) * s, (y - 3) * s, (x + 5) * s, (y + 3) * s), fill=255) for x, y in ((395, 330), (421, 330))], 2, 1.0)
            paint(img, eyes, self.acc, .95 * lag)
            glow(img, 408, 330, 18, self.acc, .55 * lag, 1)
        cp = pr(t, dur * .45, dur * .8) if self.k > .5 else 0
        if cp > 0:
            n = max(1, int(cp * sum(len(c) - 1 for c in self.cr)))
            cnt = [0]
            def fn(d, s):
                for c in self.cr:
                    for a, b in zip(c, c[1:]):
                        if cnt[0] >= n:
                            return
                        d.line((a[0] * s, a[1] * s, b[0] * s, b[1] * s), fill=255, width=int(2 * s))
                        cnt[0] += 1
            paint(img, mask_draw(fn, 2, .3) * self.mir, (.9, .95, 1.0), .75)
        fog_layer(img, t, self.seed + 5, self.pal["fog"], .1, 7)
        return img

    # =================================================================== peephole
    def build_peephole(self):
        img = self.base
        door = np.array(self.pal["bot"], np.float32) * 1.5
        rg = np.random.default_rng(self.seed)
        planks = np.zeros((H, W, 3), np.float32)
        for i in range(0, W, 90):
            shade = rg.uniform(.7, 1.15)
            planks[:, i:i + 90] = door * shade
            planks[:, i:i + 3] *= .25
        grain_ = gfx.gaussian_filter(rg.random((H, W), dtype=np.float32), (30, 1.2))
        planks *= (.75 + .5 * grain_)[..., None]
        img = planks
        cx, cy, r = 360, 520, 78
        ring = mask_draw(lambda d, s: d.ellipse(((cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s), fill=255), 2, .6)
        hole = mask_draw(lambda d, s: d.ellipse(((cx - r + 16) * s, (cy - r + 16) * s, (cx + r - 16) * s, (cy + r - 16) * s), fill=255), 2, .6)
        paint(img, ring, (.5, .4, .22) * (np.array(self.pal["light"], np.float32) * .6 + .4))
        paint(img, hole, (.01, .01, .012))
        paint(img, mask_poly([[(60, 380), (180, 380), (180, 408), (60, 408)]], blur=.6), (.45, .4, .3), .9)                     # chain bar
        paint(img, mask_draw(lambda d, s: d.ellipse((560 * s, 700 * s, 620 * s, 760 * s), fill=255), 2, .6), (.5, .4, .22))     # knob
        self.pc = (cx, cy, r)
        self.hole = hole
        self.img0 = img

    def dyn_peephole(self, t, dur):
        img = self.img0.copy()
        cx, cy, r = self.pc
        glow(img, cx, cy - 260, 220, self.light, .25 + self.flicker(t, .25), .9)
        img *= .7
        ap = pr(t, .5, 1.2)
        if ap > 0:
            blink = 1.0 if (t * .9 + self.seed % 3) % 3 > .18 else 0.1
            ew = 50 * ap
            eh = 28 * ap * blink + 1
            dil = .5 + .5 * math.sin(t * 2.0) * .3
            im = Image.new("L", (W * 2, H * 2), 0)
            d = ImageDraw.Draw(im)
            d.ellipse(((cx - ew) * 2, (cy - eh) * 2, (cx + ew) * 2, (cy + eh) * 2), fill=255)
            e = np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255 * self.hole
            paint(img, e, (.68, .64, .58), .9)
            im = Image.new("L", (W * 2, H * 2), 0)
            d = ImageDraw.Draw(im)
            ir = 24 * ap
            d.ellipse(((cx - ir) * 2, (cy - ir * min(1, eh / 18)) * 2, (cx + ir) * 2, (cy + ir * min(1, eh / 18)) * 2), fill=255)
            paint(img, np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255 * self.hole, self.acc, .95)
            im = Image.new("L", (W * 2, H * 2), 0)
            d = ImageDraw.Draw(im)
            pr_ = ir * (.35 + .25 * dil)
            d.ellipse(((cx - pr_) * 2, (cy - pr_ * min(1, eh / 18)) * 2, (cx + pr_) * 2, (cy + pr_ * min(1, eh / 18)) * 2), fill=255)
            paint(img, np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255 * self.hole, (0, 0, 0), 1)
            glow(img, cx, cy, 90, self.acc, .12 * ap, 1)
        fog_layer(img, t, self.seed + 2, self.pal["fog"], .05, 5)
        return img

    # =================================================================== street
    def build_street(self):
        img = self.base
        hz = 600
        ground = grad(np.array(self.pal["bot"], np.float32) * 1.2, np.array(self.pal["top"], np.float32) * .6, H - hz, W)
        img[hz:] = ground
        rg = np.random.default_rng(self.seed)
        # buildings
        for side in (0, 1):
            x = 0 if side == 0 else W
            wd = 130
            for k in range(3):
                bw = wd - k * 25
                bh = 520 + k * -90 + rg.integers(-40, 40)
                xa = x if side == 0 else x - bw
                paint(img, mask_poly([[(xa + (0 if side == 0 else 0), hz - bh), (xa + bw, hz - bh), (xa + bw, hz), (xa, hz)]]), np.array(self.pal["top"], np.float32) * (.6 + .2 * k))
                x += bw * .62 if side == 0 else -bw * .62
        # lit windows
        for _ in range(10):
            wx, wy = rg.uniform(10, 110) if rg.random() < .5 else rg.uniform(W - 110, W - 10), rg.uniform(160, 560)
            paint(img, mask_poly([[(wx, wy), (wx + 14, wy), (wx + 14, wy + 20), (wx, wy + 20)]]), self.light * rg.uniform(.15, .5))
        # lamp post
        lx = 190
        paint(img, mask_poly([[(lx - 5, 250), (lx + 5, 250), (lx + 8, hz + 80), (lx - 8, hz + 80)], [(lx - 4, 250), (lx + 46, 232), (lx + 46, 240), (lx - 4, 262)]]), (.02, .02, .025))
        self.lamp = (lx + 44, 252)
        self.cone = mask_poly([[(lx + 40, 258), (lx + 52, 258), (lx + 270, hz + 260), (lx - 150, hz + 260)]], blur=22)
        self.sh = mask_poly([[(450, hz + 120), (470, hz + 120), (560, 1000), (400, 1000)]], blur=10)
        self.hz = hz
        self.crowd = any(w in (" " + self.say.lower() + " ") for w in CROWD_WORDS) and self.k > .55
        self.img0 = img

    def dyn_street(self, t, dur):
        img = self.img0.copy()
        hz = self.hz
        on = 1.0 if math.sin(t * 36 + self.seed) > -.8 + .35 * (1 - self.k) else .25
        img += self.cone[..., None] * self.light * .42 * on
        glow(img, self.lamp[0], self.lamp[1], 70, self.light, .85 * on, 1)
        fl = self.light * .12 * on
        refl = mask_poly([[(self.lamp[0] - 6, hz + 40), (self.lamp[0] + 6, hz + 40), (self.lamp[0] + 40, 1100), (self.lamp[0] - 40, 1100)]], blur=14)
        img += refl[..., None] * fl * 3
        if self.crowd:
            n = 9
            for i in range(n):
                z = (i % 3) / 2
                px = 120 + (i * 83 + self.seed * 7) % 520
                h = 220 + 120 * z
                foot = hz + 60 + z * 260 + (i % 2) * 20
                sw = math.sin(t * 2.4 + i) * 3.2
                m = person_mask(px, foot, h, "wave" if i % 2 else "stand", sway=sw, ss=1, blur=.8)
                paint(img, m, (0, 0, 0), .92)
        else:
            a = ease(t / max(dur * .9, 1)) * (.55 + .45 * self.k)
            foot = hz + 70 + 180 * a
            h = 190 + 260 * a
            px = 470 - 60 * a
            pose = "armface" if "CHEHRE" in self.text or "HAATH" in self.text else ("wave" if self.k > .85 else "stand")
            m = person_mask(px, foot, h, pose, ss=1, blur=1.1)
            paint(img, m, (0, 0, 0), .97)
            fade = pr(t, 0, .5)
            img *= 1.0
        fog_layer(img, t, self.seed + 9, self.pal["fog"], .22 + .12 * self.k, 12, ybias=np.linspace(.4, 1.3, H, dtype=np.float32)[:, None])
        return img

    # =================================================================== house
    def build_house(self):
        img = self.base
        mx, my = 520, 250
        paint(img, mask_draw(lambda d, s: d.ellipse(((mx - 90) * s, (my - 90) * s, (mx + 90) * s, (my + 90) * s), fill=255), 2, .8), np.array(self.pal["light"], np.float32) * .85)
        glow(img, mx, my, 150, self.light, .5, 1)
        hill = [(0, 960), (0, 760), (120, 720), (300, 690), (480, 720), (720, 780), (720, 960)]
        paint(img, mask_poly([hill], blur=.6), (.005, .006, .008))
        hx, hy = 330, 690
        house = [(hx - 130, hy), (hx - 130, hy - 130), (hx - 80, hy - 130), (hx - 80, hy - 230), (hx - 20, hy - 290), (hx + 40, hy - 230), (hx + 40, hy - 150), (hx + 110, hy - 150), (hx + 110, hy)]
        paint(img, mask_poly([house], blur=.5), (.004, .005, .007))
        paint(img, mask_poly([[(hx - 60, hy - 330), (hx - 50, hy - 330), (hx - 50, hy - 250), (hx - 60, hy - 250)]]), (.004, .005, .007))                   # chimney
        win = mask_poly([[(hx - 50, hy - 210), (hx - 10, hy - 210), (hx - 10, hy - 160), (hx - 50, hy - 160)]])
        self.win = win
        paint(img, win, self.light * .9)
        # bare tree
        rg = np.random.default_rng(self.seed)
        def tree(d, s):
            def br(x, y, a, L, w, dep):
                if dep == 0 or L < 8:
                    return
                x2, y2 = x + L * math.cos(a), y - L * math.sin(a)
                d.line((x * s, y * s, x2 * s, y2 * s), fill=255, width=max(1, int(w * s)))
                br(x2, y2, a + rg.uniform(.25, .6), L * rg.uniform(.68, .8), w * .7, dep - 1)
                br(x2, y2, a - rg.uniform(.25, .6), L * rg.uniform(.68, .8), w * .7, dep - 1)
            br(620, 790, math.pi / 2 + .1, 120, 14, 7)
        paint(img, mask_draw(tree, 2, .4), (.004, .005, .007))
        fence = mask_draw(lambda d, s: [d.rectangle(((x) * s, 860 * s, (x + 6) * s, 940 * s), fill=255) for x in range(0, W, 34)] + [d.rectangle((0, 880 * s, W * s, 888 * s), fill=255)], 2, .4)
        paint(img, fence, (.003, .004, .005))
        self.shadow = person_mask(hx - 30, hy - 160, 46, "stand", ss=2, blur=.6) * win
        self.img0 = img

    def dyn_house(self, t, dur):
        img = self.img0.copy()
        fl = .75 + .25 * math.sin(t * 9 + self.seed) + self.flicker(t, .3)
        glow(img, 300, 505, 70, self.light, .3 * fl, 1)
        img += self.win[..., None] * self.light * (fl - 1) * .5
        if self.k > .5:
            paint(img, self.shadow, (0, 0, 0), .9 * pr(t, dur * .4, dur * .55) * (1 - pr(t, dur * .75, dur * .9)))
        fog_layer(img, t, self.seed + 4, self.pal["fog"], .24, 8, ybias=np.linspace(.2, 1.4, H, dtype=np.float32)[:, None])
        return img

    # =================================================================== phone
    def build_phone(self):
        img = self.base
        x0, y0, x1, y1 = 170, 200, 550, 900
        body = mask_draw(lambda d, s: d.rounded_rectangle((x0 * s, y0 * s, x1 * s, y1 * s), radius=int(44 * s), fill=255), 2, .5)
        scr = mask_draw(lambda d, s: d.rounded_rectangle(((x0 + 14) * s, (y0 + 14) * s, (x1 - 14) * s, (y1 - 14) * s), radius=int(32 * s), fill=255), 2, .5)
        paint(img, body, (.03, .03, .035))
        paint(img, scr, (.04, .06, .08) + np.array(self.pal["light"], np.float32) * .05)
        self.scr = scr
        self.sbox = (x0 + 14, y0 + 14, x1 - 14, y1 - 14)
        self.video = "VIDEO" in self.text.upper() or "AM" in self.text.upper().split()
        self.img0 = img

    def dyn_phone(self, t, dur):
        img = self.img0.copy()
        x0, y0, x1, y1 = self.sbox
        glow(img, 360, 540, 330, self.light, .35 + self.flicker(t, .15), 1.1)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        lt = tuple(int(c * 255) for c in self.pal["light"])
        d.rectangle((x0, y0, x1, y0 + 64), fill=(255, 255, 255, 18))
        d.text((360, y0 + 32), "Unknown number" if not self.video else "Camera 1  ● REC", font=font("pb", 20), fill=(235, 240, 245, 230), anchor="mm")
        if self.video:
            d.rectangle((x0 + 18, y0 + 90, x1 - 18, y1 - 110), fill=(10, 12, 16, 255))
            for i in range(0, 200, 4):
                d.line((x0 + 18, y0 + 90 + i * 2.5, x1 - 18, y0 + 90 + i * 2.5), fill=(255, 255, 255, 10))
            d.ellipse((330, 520, 390, 580), outline=(255, 255, 255, 200), width=3)
            d.polygon([(351, 535), (351, 565), (375, 550)], fill=(255, 255, 255, 220))
            d.text((x0 + 36, y1 - 150), self.text or "06:14 AM", font=font("mono", 30), fill=(255, 80, 80, 240), anchor="ls")
        else:
            msgs = [("Are you awake?", 0, .3), ("I can see your light.", 0, 1.3), ("Don't look behind you.", 0, 2.4)]
            y = y0 + 110
            for s, me, t0 in msgs:
                a = pr(t, t0, t0 + .3)
                if a <= 0:
                    continue
                w = d.textlength(s, font=font("pm", 22)) + 40
                d.rounded_rectangle((x0 + 22, y, x0 + 22 + w, y + 54), 26, fill=(70, 78, 92, int(255 * a)))
                d.text((x0 + 42, y + 27), s, font=font("pm", 22), fill=(240, 244, 250, int(255 * a)), anchor="lm")
                y += 74
            tp = pr(t, 3.3, 3.6)
            if tp > 0:
                d.rounded_rectangle((x0 + 22, y, x0 + 110, y + 54), 26, fill=(70, 78, 92, 255))
                for i in range(3):
                    r = 5 + 2 * abs(math.sin(t * 6 + i))
                    d.ellipse((x0 + 44 + i * 22 - r, y + 27 - r, x0 + 44 + i * 22 + r, y + 27 + r), fill=(230, 235, 245, 255))
        a = np.asarray(ov, np.float32) / 255
        img = img * (1 - a[..., 3:4] * self.scr[..., None]) + a[..., :3] * a[..., 3:4] * self.scr[..., None]
        fog_layer(img, t, self.seed + 6, self.pal["fog"], .06, 5)
        return img

    # =================================================================== file (case file with redactions)
    def build_file(self):
        img = self.base
        img += np.array(self.pal["bot"], np.float32) * .5
        self.paper = mask_poly([[(90, 250), (610, 232), (630, 880), (104, 900)]], blur=.5)
        words = self.say.split()
        rg = np.random.default_rng(self.seed + self.idx)
        self.red = [bool(rg.random() < .28 and len(w) > 3) for w in words]
        self.words = words
        self.img0 = img

    def dyn_file(self, t, dur):
        img = self.img0.copy()
        glow(img, 360, 120, 330, self.light, .45 + self.flicker(t, .2), .8)
        pap = (.82, .76, .62)
        pm = self.paper[..., None]
        img = img * (1 - pm) + (np.array(pap, np.float32) * (np.array(self.pal["light"], np.float32) * .35 + .55)) * pm * (.8 + .2 * gfx.vignette(2.0))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.text((130, 290), "CASE FILE No. %03d-%02d" % (self.seed % 900, self.idx + 1), font=font("mono", 26), fill=(40, 30, 20, 230))
        d.line((130, 330, 580, 328), fill=(40, 30, 20, 200), width=2)
        x, y = 130, 372
        shown = int(len(self.words) * pr(t, .3, max(1.0, dur * .7)))
        fnt = font("mono", 30)
        for i, w in enumerate(self.words[:shown]):
            wd = d.textlength(w + " ", font=fnt)
            if x + wd > 580:
                x, y = 130, y + 50
            if self.red[i]:
                d.rectangle((x - 2, y - 2, x + wd - 12, y + 34), fill=(12, 10, 8, 255))
            else:
                d.text((x, y), w, font=fnt, fill=(45, 34, 24, 240))
            x += wd
        a = np.asarray(ov, np.float32) / 255
        img = img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
        st = pr(t, dur * .45, dur * .5)
        if self.text and st > 0:
            sc = 1.7 - .7 * st
            im = Image.new("L", (W * 2, H * 2), 0)
            dd = ImageDraw.Draw(im)
            f = font("anton", int(64 * sc))
            tw = dd.textlength(self.text, font=f)
            dd.rectangle((360 * 2 - tw - 40, 720 * 2 - 60 * sc * 2, 360 * 2 + tw + 40, 720 * 2 + 60 * sc * 2), outline=255, width=8)
            dd.text((360 * 2, 720 * 2), self.text, font=f, fill=255, anchor="mm")
            m = np.asarray(im.resize((W, H), Image.BILINEAR).rotate(-8, resample=Image.BILINEAR, center=(360, 720)), np.float32) / 255
            paint(img, m, (.75, .1, .12), .85 * st)
        fog_layer(img, t, self.seed + 8, self.pal["fog"], .05, 5)
        return img

    # =================================================================== door
    def build_door(self):
        img = self.base
        rg = np.random.default_rng(self.seed)
        wall = np.array(self.pal["bot"], np.float32) * 1.3
        img += wall * .5
        dx0, dy0, dx1, dy1 = 190, 170, 530, 930
        paint(img, mask_poly([[(dx0 - 26, dy0 - 26), (dx1 + 26, dy0 - 26), (dx1 + 26, dy1), (dx0 - 26, dy1)]]), np.array(self.pal["top"], np.float32) * 1.4)
        paint(img, mask_poly([[(dx0, dy0), (dx1, dy0), (dx1, dy1), (dx0, dy1)]]), np.array(self.pal["bot"], np.float32) * .9)
        for (a, b, c, e) in ((dx0 + 34, dy0 + 40, dx1 - 34, dy0 + 330), (dx0 + 34, dy0 + 370, dx1 - 34, dy1 - 50)):
            paint(img, mask_poly([[(a, b), (c, b), (c, e), (a, e)]]), np.array(self.pal["top"], np.float32) * 1.2, .5)
        self.d = (dx0, dy0, dx1, dy1)
        self.gap = mask_poly([[(dx0 + 4, dy1 - 7), (dx1 - 4, dy1 - 7), (dx1 - 4, dy1), (dx0 + 4, dy1)]])
        self.feet = person_mask(360, dy1 + 90, 440, "stand", blur=2.5) * mask_poly([[(dx0, dy1 - 16), (dx1, dy1 - 16), (dx1, dy1 + 90), (dx0, dy1 + 90)]])
        self.floorm = mask_poly([[(0, dy1), (W, dy1), (W, H), (0, H)]])
        self.img0 = img

    def dyn_door(self, t, dur):
        img = self.img0.copy()
        dx0, dy0, dx1, dy1 = self.d
        paint(img, self.floorm, np.array(self.pal["bot"], np.float32) * .6)
        on = 1.0 if math.sin(t * 24 + self.seed) > -.9 else .5
        img += self.floorm[..., None] * mask_poly([[(dx0 + 20, dy1), (dx1 - 20, dy1), (dx1 + 160, H), (dx0 - 160, H)]], blur=18)[..., None] * self.light * .5 * on
        glow(img, 360, dy1 + 4, 190, self.light, .55 * on, .25)
        # feet shadows in the light under the door
        step = pr(t, dur * .35, dur * .5) if self.k > .35 else 0
        if step:
            sh = np.zeros((H, W), np.float32)
            for fx in (318, 402):
                sh += mask_poly([[(fx - 24, dy1 + 6), (fx + 24, dy1 + 6), (fx + 20, dy1 + 70 + 10 * math.sin(t * 3)), (fx - 20, dy1 + 70 + 10 * math.sin(t * 3))]], blur=3) * .9
            sh *= mask_poly([[(dx0, dy1 - 8), (dx1, dy1 - 8), (dx1, dy1 + 90), (dx0, dy1 + 90)]])
            paint(img, np.clip(sh, 0, 1), (0, 0, 0), step)
        kx, ky = dx1 - 50, 560
        ang = math.radians(35 * math.sin(max(0, t - dur * .5) * 3.0) * pr(t, dur * .5, dur * .6)) if self.k > .5 else 0
        im = Image.new("L", (W * 2, H * 2), 0)
        d = ImageDraw.Draw(im)
        d.ellipse(((kx - 16) * 2, (ky - 16) * 2, (kx + 16) * 2, (ky + 16) * 2), fill=255)
        d.line((kx * 2, ky * 2, (kx - 54 * math.cos(ang)) * 2, (ky + 54 * math.sin(ang)) * 2), fill=255, width=14)
        paint(img, np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255, (.5, .42, .28) * (np.array(self.pal["light"], np.float32) * .5 + .5))
        fog_layer(img, t, self.seed + 10, self.pal["fog"], .06, 6)
        return img

    # =================================================================== maze
    def build_maze(self):
        img = self.base
        cw = 40
        cols, rows = W // cw, 22
        rg = np.random.default_rng(self.seed)
        walls = {(x, y): [True, True, True, True] for x in range(cols) for y in range(rows)}     # N E S W
        stack, seen = [(0, 0)], {(0, 0)}
        while stack:
            x, y = stack[-1]
            nb = [(x + dx, y + dy, i, j) for i, (dx, dy, j) in enumerate(((0, -1, 2), (1, 0, 3), (0, 1, 0), (-1, 0, 1))) if (x + dx, y + dy) in walls and (x + dx, y + dy) not in seen]
            if not nb:
                stack.pop()
                continue
            nx, ny, i, j = nb[rg.integers(0, len(nb))]
            walls[(x, y)][i] = False
            walls[(nx, ny)][j] = False
            seen.add((nx, ny))
            stack.append((nx, ny))
        oy = 190
        ox = (W - cols * cw) // 2
        def draw(d, s):
            for (x, y), w in walls.items():
                px, py = ox + x * cw, oy + y * cw
                if w[0]: d.line((px * s, py * s, (px + cw) * s, py * s), fill=255, width=int(3 * s))
                if w[1]: d.line(((px + cw) * s, py * s, (px + cw) * s, (py + cw) * s), fill=255, width=int(3 * s))
                if w[2]: d.line((px * s, (py + cw) * s, (px + cw) * s, (py + cw) * s), fill=255, width=int(3 * s))
                if w[3]: d.line((px * s, py * s, px * s, (py + cw) * s), fill=255, width=int(3 * s))
        self.mz = mask_draw(draw, 2, .3)
        # solution path (BFS) from top-left to bottom-right
        prev = {(0, 0): None}
        q = [(0, 0)]
        while q:
            c = q.pop(0)
            if c == (cols - 1, rows - 1):
                break
            x, y = c
            for i, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                n = (x + dx, y + dy)
                if n in walls and not walls[c][i] and n not in prev:
                    prev[n] = c
                    q.append(n)
        path, c = [], (cols - 1, rows - 1)
        while c:
            path.append((ox + c[0] * cw + cw / 2, oy + c[1] * cw + cw / 2))
            c = prev[c]
        self.path = path[::-1]
        self.img0 = img

    def dyn_maze(self, t, dur):
        img = self.img0.copy()
        glow(img, 360, 560, 340, self.acc, .18 + self.flicker(t, .1), 1.2)
        paint(img, self.mz, np.array(self.pal["light"], np.float32) * .75, .55)
        glow(img, 360, 560, 60, self.acc, .0, 1)
        n = max(2, int(len(self.path) * pr(t, .2, dur * .95)))
        seg = self.path[:n]
        im = Image.new("L", (W, H), 0)
        ImageDraw.Draw(im).line(seg, fill=255, width=5)
        pm = gfx.gaussian_filter(np.asarray(im, np.float32) / 255, 1.2)
        paint(img, pm, self.acc, .95)
        img += gfx.gaussian_filter(pm, 7)[..., None] * self.acc * .8
        hx, hy = seg[-1]
        glow(img, hx, hy, 22, (1, 1, 1), .8, 1)
        fog_layer(img, t, self.seed + 11, self.pal["fog"], .12, 6)
        return img

    # =================================================================== stairs
    def build_stairs(self):
        self.img0 = self.base

    def dyn_stairs(self, t, dur):
        img = self.img0.copy()
        im = Image.new("L", (W * 2, 900 * 2), 0)
        d = ImageDraw.Draw(im)
        cx, cy = W, 440 * 2 + 60
        n = 26
        rot = t * (8 + 14 * self.k)
        zoom = (t * .35) % 1
        for i in range(n):
            s = ((i + zoom) / n)
            size = (1 - s) ** 1.6 * 1150 + 6
            a = math.radians(rot + (i + zoom) * 5.5)
            pts = [(cx + size * math.cos(a + k * math.pi / 2 + math.pi / 4), cy + size * math.sin(a + k * math.pi / 2 + math.pi / 4)) for k in range(4)]
            d.polygon(pts, fill=int(20 + 150 * (1 - s) ** 0.6) if i % 2 == 0 else int(6 + 30 * (1 - s)), outline=int(200 * (1 - s) ** .8), width=3)
        a = np.asarray(im.resize((W, 900), Image.BILINEAR), np.float32) / 255
        m = np.zeros((H, W), np.float32)
        m[100:1000] = a
        paint(img, m * 0 + 1, np.array(self.pal["top"], np.float32) * 1.2, 1)
        img += m[..., None] * np.array(self.pal["fog"], np.float32) * .55
        glow(img, 360, 560, 90, self.light, .55 + .2 * math.sin(t * 3), 1)
        fog_layer(img, t, self.seed + 12, self.pal["fog"], .1, 5)
        return img

    # =================================================================== card (title / twist card)
    def build_card(self):
        img = self.base
        self.img0 = img
        self.lines = self.text.split(" ", 2) if len(self.text) > 14 else [self.text or ""]
        if len(self.text) > 14:
            w = self.text.split()
            mid = (len(w) + 1) // 2
            self.lines = [" ".join(w[:mid]), " ".join(w[mid:])]

    def dyn_card(self, t, dur):
        img = self.img0.copy()
        glow(img, 360, 540, 300, self.acc, .22 + self.flicker(t, .25), 1.2)
        fog_layer(img, t, self.seed + 13, self.pal["fog"], .2, 9)
        ov = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(ov)
        for i, ln in enumerate(self.lines):
            a = pr(t, .1 + i * .25, .5 + i * .25)
            if a <= 0:
                continue
            size = 120 if len(ln) <= 7 else (92 if len(ln) <= 11 else 70)
            f = font("anton", size * (1.25 - .25 * a))
            jx = (self.rg.random() - .5) * 8 * (1 - a) if t < dur - .3 else 0
            d.text((360 + jx, 500 + i * (size + 20) - (len(self.lines) - 1) * (size + 20) / 2), ln, font=f, fill=int(255 * a), anchor="mm")
        m = np.asarray(ov, np.float32) / 255
        paint(img, gfx.gaussian_filter(m, 6) * 1.0, self.acc, .6)
        paint(img, m, (.96, .96, .98), 1)
        line = pr(t, .4, 1.1)
        img += mask_poly([[(360 - 220 * line, 330), (360 + 220 * line, 330), (360 + 220 * line, 333), (360 - 220 * line, 333)]])[..., None] * self.acc * .8
        img += mask_poly([[(360 - 220 * line, 700), (360 + 220 * line, 700), (360 + 220 * line, 703), (360 - 220 * line, 703)]])[..., None] * self.acc * .8
        return img

    # =================================================================== static (TV noise with a figure)
    def build_static(self):
        self.img0 = self.base
        self.fig = person_mask(360, 840, 520, "stand", ss=1, blur=1.5)

    def dyn_static(self, t, dur):
        rg = np.random.default_rng(int(t * 24) + self.seed)
        n = rg.random((H // 2, W // 2), dtype=np.float32)
        im = Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.NEAREST)
        n = np.asarray(im, np.float32) / 255
        img = np.stack([n * .55, n * .6, n * .65], -1) * (.5 + .5 * self.k) + self.img0 * .6
        for _ in range(4):
            y = int(rg.integers(100, 1000))
            h = int(rg.integers(10, 80))
            img[y:y + h] = np.roll(img[y:y + h], int(rg.integers(-120, 120)), axis=1) * 1.25
        img[::4] *= .75
        fg = self.fig * (.25 + .5 * (math.sin(t * 7) > -.3))
        paint(img, gfx.gaussian_filter(fg, 2), (0, 0, 0), .7)
        return img

    # =================================================================== forest
    def build_forest(self):
        img = self.base
        mx, my = 380, 300
        paint(img, mask_draw(lambda d, s: d.ellipse(((mx - 70) * s, (my - 70) * s, (mx + 70) * s, (my + 70) * s), fill=255), 2, .8), self.light * .8)
        glow(img, mx, my, 160, self.light, .35, 1)
        rg = np.random.default_rng(self.seed)
        self.layers = []
        for li, (base_y, h0, col, n) in enumerate(((760, 380, .35, 9), (860, 520, .15, 7), (980, 700, .03, 5))):
            def trees(d, s, base_y=base_y, h0=h0, n=n):
                for k in range(n):
                    x = (k + rg.uniform(.1, .9)) * W / n
                    w = rg.uniform(14, 30) * (1 + li * .6)
                    top = base_y - h0 * rg.uniform(.8, 1.15)
                    d.polygon([((x - w) * s, base_y * s), ((x + w) * s, base_y * s), ((x + w * .35) * s, top * s), ((x - w * .35) * s, top * s)], fill=255)
                    for b in range(5):
                        by = base_y - (b + 1) * h0 / 6
                        dx = rg.choice([-1, 1]) * rg.uniform(40, 110) * (1 + li * .5)
                        d.line((x * s, by * s, (x + dx) * s, (by - rg.uniform(40, 90)) * s), fill=255, width=int(max(2, w * .3) * s))
            self.layers.append((mask_draw(trees, 2, .5), col))
        self.path = mask_poly([[(300, 1010), (440, 1010), (385, 760), (365, 760)]], blur=8)
        self.img0 = img

    def dyn_forest(self, t, dur):
        img = self.img0.copy()
        for li, (m, c) in enumerate(self.layers):
            dx = int(math.sin(t * .3 + li) * 4 * (li + 1))
            mm = np.roll(m, dx, axis=1)
            paint(img, mm, tuple(np.array(self.pal["top"], np.float32) * (.4 + c)), .97)
            fog_layer(img, t + li * 3, self.seed + li, self.pal["fog"], .1, 9 + li * 3)
        img += self.path[..., None] * self.light * .12
        if self.k > .6:
            a = pr(t, dur * .35, dur * .5) * (1 if (t * 1.3) % 4 > .3 else 0)
            for ex in (330, 372):
                glow(img, ex, 840, 8, self.acc, .9 * a, 1)
        return img

    # =================================================================== tracks (railway tunnel)
    def build_tracks(self):
        img = self.base
        vp = (360, 520)
        self.vp = vp
        paint(img, mask_poly([[(0, 1280), (0, 640), (330, 540), (390, 540), (720, 640), (720, 1280)]]), np.array(self.pal["bot"], np.float32) * 1.1)
        # tunnel arch at the horizon
        def arch(d, s):
            d.pieslice(((vp[0] - 120) * s, (vp[1] - 170) * s, (vp[0] + 120) * s, (vp[1] + 70) * s), 180, 360, fill=255)
            d.rectangle(((vp[0] - 120) * s, (vp[1] - 50) * s, (vp[0] + 120) * s, (vp[1] + 60) * s), fill=255)
        paint(img, mask_draw(arch, 2, .6), (.0, .0, .0))
        rim = mask_draw(lambda d, s: (d.arc(((vp[0] - 130) * s, (vp[1] - 180) * s, (vp[0] + 130) * s, (vp[1] + 80) * s), 180, 360, fill=255, width=int(12 * s)), d.line(((vp[0] - 130) * s, (vp[1] - 50) * s, (vp[0] - 130) * s, (vp[1] + 60) * s), fill=255, width=int(12 * s)), d.line(((vp[0] + 130) * s, (vp[1] - 50) * s, (vp[0] + 130) * s, (vp[1] + 60) * s), fill=255, width=int(12 * s))), 2, .5)
        paint(img, rim, np.array(self.pal["light"], np.float32) * .22 + .04)
        paint(img, mask_poly([[(vp[0] - 175, vp[1] + 60), (vp[0] - 125, vp[1] - 10), (vp[0] - 125, vp[1] + 60)], [(vp[0] + 125, vp[1] + 60), (vp[0] + 125, vp[1] - 10), (vp[0] + 175, vp[1] + 60)]]), np.array(self.pal["top"], np.float32) * .6)
        # rock walls on both sides
        paint(img, mask_poly([[(0, 0), (vp[0] - 80, 0), (vp[0] - 200, vp[1] - 50), (vp[0] - 175, vp[1] + 60), (0, 700)], [(W, 0), (vp[0] + 80, 0), (vp[0] + 200, vp[1] - 50), (vp[0] + 175, vp[1] + 60), (W, 700)]], blur=1.2), np.array(self.pal["top"], np.float32) * .7)
        self.img0 = img

    def dyn_tracks(self, t, dur):
        img = self.img0.copy()
        vp = self.vp
        sw = math.sin(t * 1.6) * 4
        # sleepers moving toward the camera
        im = Image.new("L", (W * 2, H * 2), 0)
        d = ImageDraw.Draw(im)
        n = 16
        for i in range(n + 1):
            s = ((i + (t * .55) % 1) / n)
            y = vp[1] + 55 + (1280 - vp[1] - 55) * s ** 2.1
            hw = 18 + 330 * s ** 2.1
            h = 4 + 34 * s ** 2.1
            d.rectangle(((vp[0] - hw) * 2, (y - h / 2) * 2, (vp[0] + hw) * 2, (y + h / 2) * 2), fill=int(60 + 120 * s))
        for side in (-1, 1):
            d.polygon([((vp[0] + side * 7) * 2, (vp[1] + 55) * 2), ((vp[0] + side * 11) * 2, (vp[1] + 55) * 2), ((vp[0] + side * 150) * 2, 1280 * 2), ((vp[0] + side * 105) * 2, 1280 * 2)], fill=255)
        m = np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255
        img += m[..., None] * self.light * .22
        # signal lamp + a train light far inside when it gets scary
        lamp = 1.0 if math.sin(t * 5) > -.2 else .6
        glow(img, vp[0] + 105 + sw, vp[1] + 5, 18, (1.0, .1, .1), .95 * lamp, 1)
        glow(img, vp[0] + 105 + sw, vp[1] + 5, 80, (1.0, .15, .1), .25 * lamp, 1)
        if self.k > .7:
            g = pr(t, dur * .25, dur * .95)
            glow(img, vp[0], vp[1] - 40, 20 + 260 * g ** 2, (1, .95, .8), .25 + .75 * g ** 2, .8)
        fog_layer(img, t, self.seed + 14, self.pal["fog"], .2, 10, ybias=np.linspace(.3, 1.3, H, dtype=np.float32)[:, None])
        return img

    # =================================================================== followcard (the closing "follow for the next part" card)
    def build_followcard(self):
        self.img0 = self.base
        t = self.text or "NEXT · PART 2"
        if "·" in t:
            a, b = [x.strip() for x in t.split("·", 1)]
        else:
            a, b = "", t
        self.small, self.big = a, b

    def dyn_followcard(self, t, dur):
        img = self.img0.copy()
        glow(img, 360, 520, 360, self.acc, .22 + .06 * math.sin(t * 3), 1.2)
        fog_layer(img, t, self.seed + 15, self.pal["fog"], .16, 9)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        ac = tuple(int(c * 255) for c in self.acc)
        # bell that swings
        a0 = pr(t, .1, .6)
        swing = math.radians(14 * math.sin(t * 5.5) * a0)
        bx, by = 360, 235
        # (bell drawn as a rotated polygon around its top)
        def rot(x, y):
            c, s_ = math.cos(swing), math.sin(swing)
            y2 = y + 50
            return bx + x * c - y2 * s_, by - 50 + x * s_ + y2 * c
        shape = [(-48, 40), (-38, 22)] + [(34 * math.cos(q), -8 - 38 * math.sin(q)) for q in np.linspace(math.pi, 0, 14)] + [(38, 22), (48, 40)]
        bell = [rot(px, py) for (px, py) in shape]
        d.polygon(bell, fill=ac + (int(255 * a0),), outline=(255, 255, 255, int(220 * a0)))
        cx_, cy_ = rot(0, 56)
        d.ellipse((cx_ - 11, cy_ - 11, cx_ + 11, cy_ + 11), fill=(255, 255, 255, int(230 * a0)))
        rx, ry = rot(0, -52)
        d.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), fill=(255, 255, 255, int(230 * a0)))
        # small line + the big words
        a1 = pr(t, .25, .75)
        if self.small:
            d.text((W / 2, 372), self.small, font=font("pb", 30), fill=(215, 220, 232, int(255 * a1)), anchor="mm")
        size = 132 if len(self.big) <= 8 else (96 if len(self.big) <= 12 else 72)
        lines = [self.big] if len(self.big) <= 14 else [" ".join(self.big.split()[:len(self.big.split()) // 2 + 1]), " ".join(self.big.split()[len(self.big.split()) // 2 + 1:])]
        for i, ln in enumerate(lines):
            f = font("anton", size * (1.2 - .2 * a1))
            for ox, oy in ((-4, 4), (4, 4), (0, 6)):
                d.text((W / 2 + ox, 470 + i * (size + 10) + oy), ln, font=f, fill=(0, 0, 0, int(200 * a1)), anchor="mm")
            d.text((W / 2, 470 + i * (size + 10)), ln, font=f, fill=(250, 250, 252, int(255 * a1)), anchor="mm")
        # the big pulsing FOLLOW button
        a2 = pr(t, .6, 1.1)
        by2 = 630 + (len(lines) - 1) * (size + 10) * .6
        ph = (t * 1.2) % 1.0
        if a2 > .9:
            g = int(6 + 26 * ph)
            d.rounded_rectangle((90 - g, by2 - g, 630 + g, by2 + 118 + g), 59 + g, outline=ac + (int(150 * (1 - ph)),), width=4)
        pad = int(4 * abs(math.sin(t * 3.4))) if a2 > .9 else 0
        d.rounded_rectangle((90 - pad, by2 - pad, 630 + pad, by2 + 118 + pad), 59 + pad, fill=ac + (int(255 * a2),))
        fb = font("anton", 70)
        wl = d.textlength("FOLLOW", font=fb)
        x0 = 360 - (wl + 70) / 2
        d.ellipse((x0, by2 + 30, x0 + 58, by2 + 88), fill=(14, 14, 20, int(255 * a2)))
        d.line((x0 + 29, by2 + 42, x0 + 29, by2 + 76), fill=ac + (int(255 * a2),), width=7)
        d.line((x0 + 12, by2 + 59, x0 + 46, by2 + 59), fill=ac + (int(255 * a2),), width=7)
        d.text((x0 + 70, by2 + 59), "FOLLOW", font=fb, fill=(14, 14, 20, int(255 * a2)), anchor="lm")
        a3 = pr(t, 1.0, 1.5)
        d.text((W / 2, by2 + 175), "taaki miss na ho", font=font("pm", 30), fill=(220, 225, 236, int(235 * a3)), anchor="mm")
        a = np.asarray(ov, np.float32) / 255
        img = img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
        return img

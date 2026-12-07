"""Generated dark audio (no copyrighted music): ambient drone, heartbeat, risers and scene sound effects, all synthesised with numpy.
compose(durs, sfx, total, seed, ending) -> (music_wav, sfx_wav);  mix(voice, music, sfx, out)"""
import subprocess
import wave
from pathlib import Path

import numpy as np
from ff import FFMPEG
from scipy.signal import butter, lfilter

SR = 44100


def _rng(seed):
    return np.random.default_rng(int(seed) & 0xFFFFFFFF)


def _f(x, kind, fc, order=2):
    b, a = butter(order, np.array(fc) / (SR / 2), btype=kind)
    return lfilter(b, a, x)


def _env(n, a=.01, d=.5, curve=3.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-3) * curve / 3)
    return e


def _norm(x, peak=.9):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def _pad(x, n):
    return np.pad(x, (0, max(0, n - len(x))))[:n]


# ------------------------------------------------------------------ beds
def drone(total, seed, root=73.42):
    """dark pad, not a rumble: partials between 150 and 1200 Hz, slow swells, nothing below ~80 Hz"""
    rg = _rng(seed)
    n = int(total * SR)
    t = np.arange(n) / SR
    lift = 1 + .06 * np.clip((t - total * .55) / (total * .45), 0, 1) ** 2        # the tension climbs a little near the end
    out = np.zeros(n)
    for mult, amp, det in ((1, .25, 0.0), (2.0, 1.0, 0.0), (3.0, .6, 0.0), (4.0, .35, 0.0)):
        ph = rg.uniform(0, 6.28)
        swell = .25 + .75 * (.5 + .5 * np.sin(2 * np.pi * (.045 + .03 * rg.random()) * t + rg.uniform(0, 6.28)))
        out += amp * swell * np.sin(2 * np.pi * root * mult * (1 + det) * np.cumsum(lift) / SR + ph)
    air = _f(rg.standard_normal(n), "bandpass", [300, 1500], 2) * .035 * (.4 + .6 * np.sin(2 * np.pi * .06 * t + 1.3) ** 2)
    out = _f(out + air, "bandpass", [110, 1500], 2)
    return _norm(out, .5)


def heartbeat(total, seed, start=.6, bpm0=54, bpm1=84):
    n = int(total * SR)
    out = np.zeros(n)
    t0 = total * start
    pos = t0
    while pos < total - .3:
        k = (pos - t0) / max(total - t0, 1e-3)
        bpm = bpm0 + (bpm1 - bpm0) * k
        for off, amp in ((0, 1.0), (.17, .7)):
            i = int((pos + off) * SR)
            m = int(.22 * SR)
            if i + m >= n:
                break
            tt = np.arange(m) / SR
            thump = np.sin(2 * np.pi * (96 - 40 * tt / .22) * tt) * np.exp(-tt * 24) * amp * (.35 + .5 * k)
            out[i:i + m] += thump
        pos += 60.0 / bpm
    return out


# ------------------------------------------------------------------ one-shot effects
def sfx(name, seed=0, length=2.0):
    rg = _rng(seed)
    n = int(max(length, .3) * SR)
    t = np.arange(n) / SR
    if name == "hit":
        m = int(1.3 * SR); tt = np.arange(m) / SR
        a = _f(rg.standard_normal(m), "lowpass", 380) * np.exp(-tt * 5)
        b = np.sin(2 * np.pi * (120 * np.exp(-tt * 2.6) + 52) * tt) * np.exp(-tt * 3.6)
        return _norm(_f(a * .7 + b * 1.2, "highpass", 55), .8)
    if name == "tick":
        m = int(.18 * SR); tt = np.arange(m) / SR
        c = _f(rg.standard_normal(m), "bandpass", [1800, 5200], 2) * np.exp(-tt * 140) + np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 90) * .4
        return _norm(c, .8)
    if name == "tock":
        m = int(.2 * SR); tt = np.arange(m) / SR
        return _norm(_f(rg.standard_normal(m), "bandpass", [700, 2400], 2) * np.exp(-tt * 100) + np.sin(2 * np.pi * 520 * tt) * np.exp(-tt * 70) * .5, .8)
    if name == "creak":
        m = int(1.6 * SR); tt = np.arange(m) / SR
        f0 = 95 + 55 * np.sin(2 * np.pi * .9 * tt) + 40 * tt
        saw = 2 * ((np.cumsum(f0) / SR) % 1) - 1
        c = _f(saw + .3 * rg.standard_normal(m), "bandpass", [500, 1500], 2)
        c *= np.sin(np.pi * np.clip(tt / 1.6, 0, 1)) ** 1.4 * (.6 + .4 * np.sin(2 * np.pi * 13 * tt))
        return _norm(c, .7)
    if name == "rain":
        c = _f(rg.standard_normal(n), "bandpass", [1500, 6500], 2)
        c *= .7 + .3 * np.sin(2 * np.pi * .3 * t)
        k = np.minimum(1, np.minimum(t / .4, (length - t) / .6).clip(0))
        return _norm(c * k, .22)
    if name == "whisper":
        m = int(2.0 * SR); tt = np.arange(m) / SR
        fc = 1800 + 900 * np.sin(2 * np.pi * 1.7 * tt)
        c = _f(rg.standard_normal(m), "bandpass", [1200, 4200], 2)
        gate = (np.sin(2 * np.pi * 3.3 * tt + rg.uniform(0, 6)) > -.1).astype(float)
        gate = _f(gate, "lowpass", 30, 1)
        return _norm(c * gate * np.sin(np.pi * tt / 2.0) ** 2, .35)
    if name == "knock":
        m = int(1.3 * SR); out = np.zeros(m)
        for off in (0, .34, .62):
            i = int(off * SR); k = int(.2 * SR); tt = np.arange(k) / SR
            out[i:i + k] += np.sin(2 * np.pi * (140 - 400 * tt) * tt) * np.exp(-tt * 28) + _f(rg.standard_normal(k), "lowpass", 900) * np.exp(-tt * 60) * .5
        return _norm(out, .9)
    if name == "static":
        m = int(.7 * SR); tt = np.arange(m) / SR
        c = rg.standard_normal(m) * np.exp(-tt * 3) * (rg.random(m) > .3)
        return _norm(_f(c, "bandpass", [1200, 6000], 2), .3)
    if name == "riser":
        tt = t
        sweep = np.sin(2 * np.pi * np.cumsum(160 + 700 * (tt / max(length, 1)) ** 2) / SR)
        nz = _f(rg.standard_normal(n), "bandpass", [500, 4500], 2)
        e = (tt / length) ** 2.6
        return _norm((sweep * .35 + nz * .5) * e, .45)
    if name == "sting":
        m = int(1.8 * SR); tt = np.arange(m) / SR
        c = sum(np.sin(2 * np.pi * f * tt * (1 + .003 * np.sin(2 * np.pi * 5 * tt))) for f in (698, 740, 932)) * np.exp(-tt * 3.0)
        return _norm(_f(c, "lowpass", 2500), .4)
    if name == "breath":
        m = int(1.5 * SR); tt = np.arange(m) / SR
        c = _f(rg.standard_normal(m), "bandpass", [300, 2200], 2) * np.sin(np.pi * tt / 1.5) ** 2
        return _norm(c, .45)
    if name == "ping":
        m = int(.7 * SR); tt = np.arange(m) / SR
        c = (np.sin(2 * np.pi * 988 * tt) + .7 * np.sin(2 * np.pi * 1480 * tt)) * np.exp(-tt * 6)
        return _norm(c, .5)
    if name == "stamp":
        m = int(.9 * SR); tt = np.arange(m) / SR
        c = np.sin(2 * np.pi * (95 - 40 * tt) * tt) * np.exp(-tt * 14) + _f(rg.standard_normal(m), "bandpass", [600, 3000], 2) * np.exp(-tt * 45) * .7
        return _norm(c, .9)
    if name == "glass":
        m = int(1.2 * SR); out = np.zeros(m)
        for k in range(14):
            i = int(rg.uniform(0, .5) * SR); L = int(.05 * SR); tt = np.arange(L) / SR
            out[i:i + L] += _f(rg.standard_normal(L), "bandpass", [2500, 9500], 2) * np.exp(-tt * 70) * rg.uniform(.3, 1)
        return _norm(out, .5)
    if name == "whoosh":
        m = int(1.0 * SR); tt = np.arange(m) / SR
        c = _f(rg.standard_normal(m), "bandpass", [400, 5000], 2) * np.sin(np.pi * tt) ** 2
        return _norm(c, .5)
    if name == "door":
        a = sfx("creak", seed, 1.6)
        latch = np.zeros(int(.3 * SR)); k = int(.02 * SR)
        latch[:k] = _f(rg.standard_normal(k), "bandpass", [1000, 4000], 2) * np.exp(-np.arange(k) / SR * 200)
        return _norm(np.concatenate([a, _pad(latch, int(.3 * SR))]), .75)
    return np.zeros(int(.1 * SR))


# ------------------------------------------------------------------ compose + mix
def _write(x, path):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def compose(durs, sfx_names, total, seed, ending="cliff", out_dir="."):
    """durs: per-scene seconds; sfx_names: per-scene sfx name or 'none'. ending: 'cliff' (riser, sudden silence, sting) | 'resolve' (long fade + deep hit)"""
    out_dir = Path(out_dir)
    n = int((total + .6) * SR)
    music = _pad(drone(total + .6, seed, root=float(np.random.default_rng(int(seed)).choice([73.42, 82.41, 87.31, 92.5]))), n)
    music = music + .3 * _pad(heartbeat(total + .6, seed + 1), n)
    fx = np.zeros(n)
    pos = 0.0
    for d, name in zip(durs, sfx_names):
        if name and name != "none":
            if name == "rain":
                w = sfx("rain", seed + 5, d)
            elif name == "riser":
                w = sfx("riser", seed + 6, min(d, 4.0))
            else:
                w = sfx(name, seed + int(pos * 10), 1.5)
            i = int((pos + .05) * SR)
            seg = w[: max(0, n - i)]
            fx[i:i + len(seg)] += seg * .8
        pos += d
    if ending == "cliff":
        r = sfx("riser", seed + 9, 2.2)
        i = int((total - 2.4) * SR)
        fx[i:i + len(r)] += r[: max(0, n - i)] * .8
        cut = int((total - .35) * SR)
        music[cut:] *= np.linspace(1, 0, n - cut) ** 2
        s = sfx("sting", seed + 10)
        j = int((total - .25) * SR)
        fx[j:j + len(s)] += s[: max(0, n - j)] * .8
    else:
        h = sfx("hit", seed + 11)
        j = int((total - 1.8) * SR)
        fx[j:j + len(h)] += h[: max(0, n - j)] * .9
        music *= np.concatenate([np.ones(int((total - 1.0) * SR)), np.linspace(1, 0, n - int((total - 1.0) * SR))])
    mpath, spath = out_dir / "music.wav", out_dir / "sfx.wav"
    _write(_norm(music, .6), mpath)
    _write(np.tanh(fx * 1.2) * .9, spath)
    return mpath, spath


def mix(voice, music, sfxw, out):
    """voice on top; music is low and ducks under the voice; effects are accents. Final loudness about -16 LUFS.
    THRILL_MUSIC (default 0.18) and THRILL_SFX (default 0.40) scale the music and the effects; 0 turns them off."""
    import os
    mg = float(os.getenv("THRILL_MUSIC") or .18)
    sg = float(os.getenv("THRILL_SFX") or .40)
    fc = (f"[0:a]asplit=2[v][sc];[1:a]highpass=f=70,volume={mg}[m0];[m0][sc]sidechaincompress=threshold=0.015:ratio=10:attack=15:release=600[m];"
          f"[2:a]highpass=f=90,volume={sg}[s];[v][m][s]amix=inputs=3:duration=first:normalize=0,"
          "loudnorm=I=-16:TP=-1.5:LRA=9,alimiter=limit=0.95[o]")
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(voice), "-i", str(music), "-i", str(sfxw), "-filter_complex", fc, "-map", "[o]", "-ar", "44100", str(out)], check=True)

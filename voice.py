"""Narration for the thriller page: a calm, natural storyteller with quiet tension (no whispering, no theatrical tricks).
Gemini TTS (one request per Reel, cut at the pauses) with edge-tts fallback, then a light clean-up: low-cut, a little less mud, a little more clarity.
Env: GEMINI_TTS_VOICE (default Orus; try Charon, Algenib, Fenrir), GEMINI_TTS_STYLE, EDGE_VOICE, THRILL_TTS=edge,
VOICE_PITCH (1.0 = untouched; below 1.0 = deeper, 0.97 at most), THRILL_SPEED (0.98 default)."""
import asyncio
import base64
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

from ff import FFMPEG, dur

API = "https://generativelanguage.googleapis.com/v1beta"
VOICE = os.getenv("GEMINI_TTS_VOICE") or "Orus"
MODELS = [m for m in dict.fromkeys([os.getenv("GEMINI_TTS_MODEL") or "", "gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]) if m]
LEGACY = ["gemini-2.5-flash-preview-tts"]
STYLE = os.getenv("GEMINI_TTS_STYLE") or (
    "a calm, natural, slightly low-pitched storyteller speaking everyday Hinglish (Hindi with English words) at an easy conversational pace; "
    "quiet tension, small natural pauses, clear and warm, no whispering, no exaggerated drama, no robotic or announcer tone")
EDGE_VOICE = os.getenv("EDGE_VOICE") or "en-IN-PrabhatNeural"
PITCH = float(os.getenv("VOICE_PITCH") or 1.0)
SPEED = float(os.getenv("THRILL_SPEED") or 0.98)


def run(cmd):
    subprocess.run(cmd, check=True)


def _find(o):
    if isinstance(o, dict):
        if o.get("type") == "audio" and isinstance(o.get("data"), str):
            return o["data"]
        for k in ("inlineData", "inline_data"):
            if isinstance(o.get(k), dict) and isinstance(o[k].get("data"), str):
                return o[k]["data"]
        for v in o.values():
            r = _find(v)
            if r:
                return r
    elif isinstance(o, list):
        for v in reversed(o):
            r = _find(v)
            if r:
                return r


def _save(b64, out):
    raw = base64.b64decode(b64)
    if raw[:4] == b"RIFF":
        Path(out).write_bytes(raw)
    else:
        with wave.open(str(out), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(raw)


def gemini(text, out):
    import requests
    hdr = {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"}
    errs, end = [], time.time() + 300
    for model in MODELS + LEGACY:
        legacy = "2.5" in model
        t = text.replace("<long pause>", "...") if legacy else text
        for att in range(4):
            if time.time() > end:
                raise RuntimeError("Gemini TTS out of time " + " | ".join(errs[-3:]))
            try:
                if legacy:
                    r = requests.post(f"{API}/models/{model}:generateContent", headers=hdr, timeout=180, json={
                        "contents": [{"parts": [{"text": f"Say in a {STYLE} tone: {t}"}]}],
                        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}}}})
                else:
                    r = requests.post(f"{API}/interactions", headers=hdr, timeout=120, json={
                        "model": model,
                        "input": [{"type": "user_input", "content": [{"type": "text", "text": t, "annotations": [{"type": "speech_metadata", "style": STYLE}]}]}],
                        "response_format": {"type": "audio"},
                        "generation_config": {"speech_config": [{"voice": VOICE}]}})
            except requests.RequestException as ex:
                errs.append(f"{model}: net {str(ex)[:60]}"); time.sleep(5); continue
            if r.ok:
                d = None
                try:
                    d = _find(r.json())
                except Exception:
                    pass
                if d:
                    _save(d, out)
                    return f"gemini:{model}:{VOICE}"
                errs.append(f"{model}: no audio"); break
            errs.append(f"{model}: {r.status_code} {r.text[:100]}")
            if r.status_code == 429:
                if re.search(r"PerDay|per day|daily|limit: 0", r.text, re.I):
                    break
                time.sleep(min(60, 20 * (att + 1))); continue
            if r.status_code in (500, 502, 503, 504):
                time.sleep(8); continue
            break
    raise RuntimeError("Gemini TTS failed: " + " | ".join(errs[-4:]))


def silences(path, noise, d):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path), "-af", f"silencedetect=noise={noise}dB:d={d}", "-f", "null", "-"], capture_output=True, text=True)
    out, st = [], None
    for ln in r.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", ln)
        if m:
            st = float(m.group(1))
        m = re.search(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", ln)
        if m and st is not None:
            out.append((st, float(m.group(1)), float(m.group(2)))); st = None
    return out


def cuts_for(path, says, total):
    n = len(says)
    w = [len(s.split()) + 3 for s in says]
    est, acc = [], 0
    for x in w[:-1]:
        acc += x
        est.append(acc / sum(w) * total)
    for noise, d in ((-38, .30), (-34, .22), (-30, .15)):
        sil = silences(path, noise, d)
        if len(sil) < n - 1:
            continue
        top = sorted(sorted(sil, key=lambda x: -x[2])[:n - 1])
        cuts = [(a + b) / 2 for a, b, _ in top]
        e = [0.0] + cuts + [total]
        if all(.4 * (w[i] / sum(w) * total) <= e[i + 1] - e[i] <= 2.5 * (w[i] / sum(w) * total) + 1 for i in range(n)):
            return cuts
    return est


def edge_clip(text, out):
    import edge_tts
    async def go():
        await edge_tts.Communicate(text, EDGE_VOICE, rate="-6%", pitch="-2Hz").save(str(out))
    asyncio.run(go())


def clean(s):
    return re.sub(r"\s+", " ", s.replace("**", "")).strip()


def _end_punct(t):
    t = clean(t)
    return t if re.search(r"[.?!…।]$", t) else t + "."


def cuts_flow(raw, says, lead, end):
    """scene boundaries = the pauses between sentences that best match each scene's share of the words (longer pauses preferred); None if unsure"""
    n = len(says)
    sil = [x for x in silences(raw, -38, 0.12) if x[0] > lead + 0.3 and x[1] < end - 0.3]
    words = [len(x.split()) + 2 for x in says]
    span = max(end - lead, 1.0)
    cum, acc = [], 0
    for w in words[:-1]:
        acc += w
        cum.append(lead + acc / sum(words) * span)
    chosen, last = [], lead
    for c in cum:
        cands = [(abs((a + b) / 2 - c) - 2.0 * d, (a + b) / 2) for a, b, d in sil if (a + b) / 2 > last + 1.0]
        if not cands:
            return None
        pick = min(cands)[1]
        if abs(pick - c) > 0.5 * span / n + 1.0:
            return None
        chosen.append(pick)
        last = pick
    return chosen


def build(says, tmp, fake=False):
    """-> (scene durations, voice wav, voice name).
    The whole narration is ONE continuous take (Gemini), filtered once, and each scene is cut at the natural pause between two sentences,
    so the voice never stops for a caption change. The Edge fallback pads each line by only a fraction of a second."""
    tmp = Path(tmp); tmp.mkdir(parents=True, exist_ok=True)
    says = [clean(s) for s in says]
    shift = f"asetrate=44100*{PITCH:.3f},aresample=44100,atempo={SPEED / PITCH:.4f}" if abs(PITCH - 1) > .005 else f"atempo={SPEED:.4f}"
    tone = "highpass=f=85,equalizer=f=240:t=q:w=1.0:g=-2.5,equalizer=f=2800:t=q:w=1.0:g=2.0,acompressor=threshold=-22dB:ratio=2.5:attack=10:release=160"
    tail = 0.9
    if fake:
        durs = [max(1.8, len(x.split()) / 2.3 + .25) for x in says]
        durs[-1] += tail
        full = tmp / "voice.wav"
        run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{sum(durs):.2f}", str(full)])
        return durs, full, "silent-preview"
    if (os.getenv("THRILL_TTS") or "gemini").lower() != "edge":
        try:
            sep = {"none": " ", "short": " ... ", "long": " <long pause> "}.get((os.getenv("THRILL_PAUSE") or "none").lower(), " ")
            raw = tmp / "g.wav"
            name = gemini(sep.join(_end_punct(x) for x in says), raw)
            total = dur(raw)
            sil = silences(raw, -42, 0.05)
            lead = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
            end = sil[-1][0] if sil and sil[-1][1] > total - 0.08 else total
            cuts = cuts_flow(raw, says, lead, end) or cuts_for(raw, says, total)
            filt = tmp / "g_f.wav"
            run([FFMPEG, "-v", "error", "-y", "-i", str(raw), "-af", shift + "," + tone, "-ar", "44100", "-ac", "1", str(filt)])
            r = dur(filt) / total
            e0 = max(lead - 0.12, 0.0)
            edges = [e0] + [min(max(c, 0.0), total) for c in cuts] + [total]
            for i in range(1, len(edges)):
                edges[i] = max(edges[i], edges[i - 1] + 0.8)
            durs = [(edges[i + 1] - edges[i]) * r for i in range(len(says))]
            durs[-1] += tail
            full = tmp / "voice.wav"
            run([FFMPEG, "-v", "error", "-y", "-i", str(filt), "-ss", f"{e0 * r:.3f}", "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur={tail}", "-ar", "44100", "-ac", "1", str(full)])
            return durs, full, name
        except Exception as ex:
            print("gemini voice failed, edge fallback:", str(ex)[:200], file=sys.stderr)
    trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.04,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.04,areverse"
    durs, wavs = [], []
    for i, x in enumerate(says):
        p = tmp / f"e{i}.mp3"
        edge_clip(_end_punct(x), p)
        a, b = tmp / f"t{i}.wav", tmp / f"s{i}.wav"
        run([FFMPEG, "-v", "error", "-y", "-i", str(p), "-af", trim + "," + shift + "," + tone, "-ar", "44100", "-ac", "1", str(a)])
        d = max(1.6, dur(a) + .06 + .22)
        run([FFMPEG, "-v", "error", "-y", "-i", str(a), "-af", "adelay=60|60,apad", "-t", f"{d:.3f}", "-ar", "44100", "-ac", "1", str(b)])
        durs.append(d); wavs.append(b)
    durs[-1] += tail
    lst = tmp / "l.txt"
    lst.write_text("".join(f"file '{w}'\n" for w in wavs))
    full = tmp / "voice.wav"
    run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur={tail}", "-ar", "44100", str(full)])
    return durs, full, "edge:" + EDGE_VOICE

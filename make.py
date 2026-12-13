"""python make.py [--fake] [--story signalman|dancing1518|wrongwife] [--part N] [--ai]
Makes one part (or all parts) of a story into output/<story>_partN.mp4 + caption text for review before posting."""
import argparse
import json
import random
from pathlib import Path

import reel
import story as S

OUT = Path(__file__).parent / "output"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", action="store_true", help="no voice (silent preview, fast)")
    ap.add_argument("--story")
    ap.add_argument("--part", type=int)
    ap.add_argument("--ai", action="store_true", help="research and plan a NEW serial with Gemini (parts are written one by one)")
    a = ap.parse_args()
    if a.ai:
        st, how = S.make_story({}, random.Random(), True)
    else:
        st = S._library([x["id"] for x in S.LIBRARY if x["id"] != (a.story or "signalman")])
        how = "built-in"
    print("STORY:", st["title"], "|", how, "|", st["total"], "parts")
    for n in range(1, st["total"] + 1):
        if a.part and n != a.part:
            continue
        mp4, vn, total = reel.render(st, n, OUT / f"{st['id']}_part{n}.mp4", a.fake)
        (OUT / f"{st['id']}_part{n}.txt").write_text(S.caption(st, n) + "\n\nFIRST COMMENT:\n" + S.first_comment(st, n), encoding="utf-8")
        print(f"part {n}: {total:.1f}s voice={vn} -> {mp4}")

"""python make.py [--fake] [--story signalman|dancing1518|wrongwife] [--part 1|2|3] [--ai]
Makes the Reels of one story into output/<story>_partN.mp4 (+ caption text) for review before posting."""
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
    ap.add_argument("--ai", action="store_true", help="research and write a NEW story with Gemini")
    a = ap.parse_args()
    if a.ai:
        st, how = S.make_story({}, random.Random(), True)
    else:
        st = next((x for x in S.LIBRARY if x["id"] == (a.story or "signalman")), S.LIBRARY[0])
        how = "built-in"
        st = json.loads(json.dumps(st))
        S.validate(st)
    print("STORY:", st["title"], "|", how)
    for part in (1, 2, 3):
        if a.part and part != a.part:
            continue
        mp4, vn, total = reel.render(st, part, OUT / f"{st['id']}_part{part}.mp4", a.fake)
        (OUT / f"{st['id']}_part{part}.txt").write_text(S.caption(st, part) + "\n\nFIRST COMMENT:\n" + S.first_comment(st, part), encoding="utf-8")
        print(f"part {part}: {total:.1f}s voice={vn} -> {mp4}")

""""Daily auto-poster: ONE story per day, posted as 3 Reels (Part 1/3, 2/3, 3/3) at random times.
Run by GitHub Actions every ~20 minutes; it posts the next part when its time has come.
  python post.py                    normal run
  python post.py --dry-run          build today's due part, do not post, do not save state
  python post.py --now              post the NEXT unposted part right now, whatever the time (manual use)
  python post.py --force N          post part N now (uses today's story)
  python post.py --plan             show today's story and times
  python post.py --diagnose         check tokens, quota, Cloudinary, Gemini key
  python post.py --reset            forget everything (new story next run)
  --fake                            silent preview (no TTS), fast"""
import argparse
import json
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import ig
import reel
import story as S

ROOT = Path(__file__).parent
STATE = ROOT / "state.json"
OUT = ROOT / "output"
IST = timezone(timedelta(hours=5, minutes=30))
WINDOWS = {
    1: (11.5, 14.0),
    2: (16.5, 19.0),
    3: (20.5, 22.5),
}  # IST hours for part 1, 2, 3
MAX_LATE = 5 * 3600


def load():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save(st):
    st.pop("_dirty", None)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def _hm_to_minutes(hm: str) -> int:
    h, m = map(int, hm.split(":", 1))
    return h * 60 + m


def _slots_for(parts, rng):
    """Random times for the given part numbers using each part's matching window."""
    out = []
    for p in parts:
        if p not in WINDOWS:
            raise ValueError(f"Unknown part number {p!r}; expected one of {sorted(WINDOWS)}")
        a0, a1 = WINDOWS[p]
        m = int(rng.uniform(a0, a1) * 60)
        out.append({"part": p, "t": f"{m // 60:02d}:{m % 60:02d}", "done": False, "missed": False})
    return out


def new_day(st, today, use_ai):
    rng = random.Random(today)
    prev = st.get("story")
    left = [s["part"] for s in st.get("slots", []) if not s.get("done")] if prev else []
    if prev and left and st.get("carried", 0) < 2:
        # GitHub sometimes skips scheduled runs. The unfinished story is NOT thrown away: its missing parts go out today, in order.
        st["carried"] = st.get("carried", 0) + 1
        st["day"], st["slots"], st["how"] = today, _slots_for(left, rng), f"carried over from the last day (parts {left} were still to be posted)"
        print(f"NEW DAY {today}: continuing '{prev['title']}', parts {left}")
        print("Times:", [(x["part"], x["t"]) for x in st["slots"]])
        return
    story, how = S.make_story(st, rng, use_ai)
    story.setdefault("id", today + "_story")
    st["day"], st["story"], st["slots"], st["how"], st["carried"] = today, story, _slots_for([1, 2, 3], rng), how, 0
    st["count"] = st.get("count", 0) + 1
    st.setdefault("used", []).append(story.get("source_title") or story.get("title"))
    st["used"].append(story["id"])
    print(f"NEW DAY {today}: {story['title']} ({how})")
    print("Times:", [(x["part"], x["t"]) for x in st["slots"]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", type=int, choices=[1, 2, 3])
    ap.add_argument("--now", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--no-ai", action="store_true")
    a = ap.parse_args()
    if a.diagnose:
        ig.diagnose()
        return
    if a.reset:
        STATE.write_text("{}", encoding="utf-8")
        print("state reset")
        return
    st = load()
    now = datetime.now(IST)
    today, hm = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
    now_mins = _hm_to_minutes(hm)
    if st.get("day") != today or not st.get("story"):
        new_day(st, today, not a.no_ai)
        if not a.dry_run:
            save(st)                                   # keep the story even if posting fails, so the 3 parts stay one story
    story = st["story"]
    if a.plan:
        print(json.dumps({"story": story["title"], "how": st.get("how"), "slots": st.get("slots", [])}, ensure_ascii=False, indent=1))
        return
    slot = None
    if a.force is not None:
        slots = st.get("slots", [])
        slot = next((s for s in slots if s.get("part") == a.force), None)
        if slot is None:
            available = [s.get("part") for s in slots]
            print(
                f"ERROR: Part {a.force} is not in today's slots ({available}). "
                f"Use --now to post the next unposted part.",
                file=sys.stderr,
            )
            sys.exit(1)
        slot["missed"] = False
    elif a.now:
        slot = next((s for s in st.get("slots", []) if not s.get("done")), None)
        if not slot:
            print("All 3 parts of today's story are already posted. A new story starts tomorrow.")
            return
        slot["missed"] = False
    else:
        for s in st.get("slots", []):
            if s.get("done") or s.get("missed"):
                continue
            slot_mins = _hm_to_minutes(s["t"])
            if slot_mins > now_mins:
                break                                    # not yet; parts go in order
            late = (now_mins - slot_mins) * 60
            if late > MAX_LATE:
                s["missed"] = True
                print("part", s["part"], "missed (too late), skipping")
                continue
            slot = s
            break
    if not slot:
        print("Nothing due now.", hm, [(s["part"], s["t"], "done" if s["done"] else ("missed" if s["missed"] else "wait")) for s in st.get("slots", [])])
        if not a.dry_run:
            save(st)
        return
    part = slot["part"]
    print(f"Part {part}/3 of '{story['title']}'")
    mp4, vname, total = reel.render(story, part, OUT / f"{story['id']}_part{part}.mp4", a.fake)
    cap = S.caption(story, part)
    (OUT / f"{story['id']}_part{part}.txt").write_text(cap + "\n\nFIRST COMMENT:\n" + S.first_comment(story, part), encoding="utf-8")
    print(f"rendered {total:.1f}s, voice={vname}")
    if a.dry_run:
        print("DRY RUN: not posted.\n" + cap)
        return
    mid = ig.reel(mp4, cap)
    print("POSTED", mid)
    ig.comment(mid, S.first_comment(story, part))
    slot["done"] = True
    save(st)


if __name__ == "__main__":
    try:
        main()
    except ig.TokenError as ex:
        print("TOKEN PROBLEM:", ex, file=sys.stderr)
        sys.exit(1)

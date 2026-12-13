"""Thriller serial auto-poster. ONE story = many Parts (6-10); 4 Reels a day at random times; the story simply continues the next day until it ends,
then the next story starts (even in the middle of a day). Every Reel closes with a spoken + on-screen "next part is more interesting, follow now".
GitHub often skips scheduled runs, so a run POSTS EVERY OVERDUE SLOT of the day one after another (catch-up): even one run a day gets 4 Reels out.
  python post.py                 normal run (posts what is due)
  python post.py --now [N]       post N Reels right now (default 1), whatever the time
  python post.py --dry-run       build, do not post, do not save
  python post.py --plan          today's times and the story state
  python post.py --diagnose      tokens, quota, Cloudinary, Gemini key
  python post.py --reset         forget everything
  --fake / --no-ai               silent preview / no Gemini (built-in stories)"""
import argparse
import json
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import ig
import reel
import slots
import story as S

ROOT = Path(__file__).parent
STATE = ROOT / "state.json"
OUT = ROOT / "output"
IST = timezone(timedelta(hours=5, minutes=30))
MAX_PER_RUN = int(os.getenv("THRILL_MAX_PER_RUN") or 4)


def load():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save(st):
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def migrate(st):
    """older state files (a story of exactly 3 parts with fixed slots) are converted"""
    sty = st.get("story")
    if sty and "total" not in sty:
        sty["total"] = len(sty["parts"])
        sty["next_part"] = 1 + len([x for x in st.get("slots", []) if x.get("done")])
        for i, p in enumerate(sty["parts"]):
            p["n"] = i + 1
            p.setdefault("summary", p["scenes"][-1]["say"] if p.get("scenes") else "")
        if sty["next_part"] > sty["total"]:
            st["story"] = None
    st.pop("slots", None)
    st.pop("carried", None)
    return st


def ensure_story(st, use_ai):
    sty = st.get("story")
    if sty and sty["next_part"] <= sty["total"]:
        return sty
    sty, how = S.make_story(st, random.Random(str(datetime.now(IST))), use_ai)
    sty.setdefault("id", datetime.now(IST).strftime("%Y%m%d") + "_story")
    st["story"], st["how"] = sty, how
    st["count"] = st.get("count", 0) + 1
    st.setdefault("used", []).extend([sty.get("source_title") or sty["title"], sty["id"]])
    print(f"NEW STORY: {sty['title']} ({how}); {sty['total']} parts")
    return sty


def post_part(st, a):
    """renders and posts the next part of the current story. returns the part number"""
    sty = ensure_story(st, not a.no_ai)
    n = sty["next_part"]
    print(f"Part {n}/{sty['total']} of '{sty['title']}'")
    mp4, vname, total = reel.render(sty, n, OUT / f"{sty['id']}_part{n}.mp4", a.fake)
    cap = S.caption(sty, n)
    (OUT / f"{sty['id']}_part{n}.txt").write_text(cap + "\n\nFIRST COMMENT:\n" + S.first_comment(sty, n), encoding="utf-8")
    print(f"rendered {total:.1f}s, voice={vname}")
    if a.dry_run:
        print("DRY RUN: not posted.\n" + cap)
        return n
    mid = ig.reel(mp4, cap)
    print("POSTED", mid)
    ig.comment(mid, S.first_comment(sty, n))
    sty["parts"][n - 1]["posted"] = True
    sty["next_part"] = n + 1
    if n >= sty["total"]:
        print(f"The story '{sty['title']}' has ended. The next Reel starts a new story.")
        st["story"] = None
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--now", nargs="?", const=1, type=int)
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
        STATE.write_text("{}")
        print("state reset")
        return
    st = migrate(load())
    now = datetime.now(IST)
    today = now.strftime("%Y-%m-%d")
    if st.get("day") != today:
        st["day"], st["done"] = today, []
    st.setdefault("done", [])                                   # an older state file of today has no "done" list yet
    times = slots.times(today)
    if a.plan:
        sty = st.get("story")
        print(json.dumps({"today": today, "times": times, "done_slots": st["done"], "story": sty and {"title": sty["title"], "next_part": sty["next_part"], "total": sty["total"]}}, ensure_ascii=False, indent=1))
        return
    limit = a.now if a.now else MAX_PER_RUN
    posted, failed = 0, False
    while posted < limit:
        hm = datetime.now(IST).strftime("%H:%M")
        if a.now:
            idx = next((i for i in range(len(times)) if i not in st["done"]), None)
        else:
            idx = next((i for i, t in enumerate(times) if i not in st["done"] and t <= hm), None)
            if idx is None:
                break
        try:
            post_part(st, a)
        except ig.TokenError:
            if not a.dry_run:
                save(st)
            raise
        except Exception as ex:
            print("FAILED:", str(ex)[:400], file=sys.stderr)
            failed = True
            break
        if a.dry_run:
            return
        if idx is not None:
            st["done"].append(idx)
        save(st)
        posted += 1
    if not a.dry_run:
        save(st)
    if posted == 0 and not failed:
        print("Nothing due now.", datetime.now(IST).strftime("%H:%M"), "times:", times, "done:", st["done"])
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except ig.TokenError as ex:
        print("TOKEN PROBLEM:", ex, file=sys.stderr)
        sys.exit(1)

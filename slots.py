"""Posting times (stdlib only, shared by post.py and due.py): 4 Reels a day at random times inside 4 windows (IST hours).
The times depend only on the date, so every run of the day computes the same plan and nothing needs saving."""
import random

WINDOWS = [(10.0, 11.5), (13.5, 15.0), (17.5, 19.0), (20.5, 22.5)]


def times(today):
    rng = random.Random("thriller-" + today)
    out = []
    for a0, a1 in WINDOWS:
        m = int(rng.uniform(a0, a1) * 60)
        out.append(f"{m // 60:02d}:{m % 60:02d}")
    return out

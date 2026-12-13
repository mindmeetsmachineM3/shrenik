"""Tiny stdlib-only check run BEFORE installing anything: prints run=true when a Reel is due (a slot time has passed and is not posted yet), else run=false.
This keeps the frequent schedule almost free (about 10 seconds a run)."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import slots

IST = timezone(timedelta(hours=5, minutes=30))
now = datetime.now(IST)
today, hm = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
try:
    st = json.loads((Path(__file__).parent / "state.json").read_text(encoding="utf-8"))
except Exception:
    st = {}
done = set(st.get("done", [])) if st.get("day") == today else set()
run = any(i not in done and t <= hm for i, t in enumerate(slots.times(today)))
print("run=" + ("true" if run else "false"))

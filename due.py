"""Tiny stdlib-only check run BEFORE installing anything: prints run=true when the job has work (new day or a part is due), else run=false.
This keeps the every-20-minutes schedule almost free."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
MAX_LATE = 5 * 3600
now = datetime.now(IST)
today, hm = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
try:
    st = json.loads((Path(__file__).parent / "state.json").read_text(encoding="utf-8"))
except Exception:
    st = {}
run = False
if st.get("day") != today or not st.get("story"):
    run = True
else:
    for s in st.get("slots", []):
        if s.get("done") or s.get("missed"):
            continue
        if s["t"] <= hm:
            run = True
        break
print("run=" + ("true" if run else "false"))

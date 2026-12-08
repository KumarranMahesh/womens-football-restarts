"""Download StatsBomb open data for the five women's leagues. Usage: python scripts/download.py raw"""

import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
OUT = Path(sys.argv[1])
COMPS = [(37, 281), (182, 281), (135, 281), (131, 281), (49, 107)]


def fetch(url, dest, tries=5):
    if dest.exists() and dest.stat().st_size > 0:
        return
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                dest.write_bytes(r.read())
            return
        except Exception:
            time.sleep(2 * (i + 1))
    print("FAILED", url, flush=True)


for d in ("matches", "events", "lineups"):
    (OUT / d).mkdir(parents=True, exist_ok=True)

ids = []
for c, s in COMPS:
    dest = OUT / "matches" / f"{c}_{s}.json"
    fetch(f"{BASE}/matches/{c}/{s}.json", dest)
    ms = json.loads(dest.read_text())
    print(c, s, len(ms), flush=True)
    ids += [m["match_id"] for m in ms]

jobs = []
for mid in ids:
    jobs.append((f"{BASE}/events/{mid}.json", OUT / "events" / f"{mid}.json"))
    jobs.append((f"{BASE}/lineups/{mid}.json", OUT / "lineups" / f"{mid}.json"))

with ThreadPoolExecutor(16) as ex:
    list(ex.map(lambda j: fetch(*j), jobs))
print("done", len(ids), flush=True)

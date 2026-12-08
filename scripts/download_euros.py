"""Download StatsBomb open data for Men's Euro 2024 and Women's Euro 2025.

Usage: python scripts/download_euros.py raw_euros
"""

import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
OUT = Path(sys.argv[1])
for d in ("matches", "events"):
    (OUT / d).mkdir(parents=True, exist_ok=True)


def fetch(url, dest):
    if dest.exists() and dest.stat().st_size:
        return
    for i in range(5):
        try:
            dest.write_bytes(urllib.request.urlopen(url, timeout=60).read())
            return
        except Exception:
            time.sleep(2 * (i + 1))
    print("FAILED", url, flush=True)


ids = []
for c, s in [(55, 282), (53, 315)]:
    dest = OUT / "matches" / f"{c}_{s}.json"
    fetch(f"{BASE}/matches/{c}/{s}.json", dest)
    ids += [m["match_id"] for m in json.loads(dest.read_text())]
with ThreadPoolExecutor(12) as ex:
    list(ex.map(lambda i: fetch(f"{BASE}/events/{i}.json", OUT / "events" / f"{i}.json"), ids))
print("done", len(ids), flush=True)

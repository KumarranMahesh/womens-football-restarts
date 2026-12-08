# Restarts

Notes on goal kicks and corners in women's football. 771 matches from the 2023/24 WSL, Liga F, Frauen-Bundesliga and Serie A, plus the 2023 NWSL, using StatsBomb's free event data.

**Read them:** https://kumarranmahesh.github.io/womens-football-restarts/

**No. 1, goal kicks: Play it short.** 53% of long goal kicks were lost before a teammate touched the ball. Going short got 51 of 62 teams into the final third more often, and they didn't concede more shots for it.

**No. 2, corners: Aim for the spot.** Corners first touched around the penalty spot were worth 5.6 expected goals per 100. Near-post ones were worth 3.3. Where a team's corners land stays steady through a season. The chances they make don't.

Every team's numbers are in `out/goal_kicks_by_team.csv` and `out/corners_by_team.csv`.

## Run it yourself

Python 3.12, about 2.5 GB of disk for the raw data. Windows PowerShell, from this folder:

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\download.py raw
python scripts\download_euros.py raw_euros
python scripts\build_tables.py raw data
python scripts\build_restarts.py data raw_euros
python scripts\export_page_data.py
python scripts\verify.py raw
python scripts\build_pages.py
```

macOS or Linux: `source .venv/bin/activate` and forward slashes.

`verify.py` recounts the headline numbers straight from the raw files with separate code. It should print 771 matches, 2,367 goals and 0 mismatched matches.

Social images (optional): `playwright install chromium`, then `python scripts\social.py social`.

## What's where

- `scripts/download*.py` fetch the open data
- `scripts/build_tables.py` turns raw JSON into parquet tables
- `scripts/goalkicks.py`, `setpieces.py`, `metrics.py` do the counting; `build_restarts.py` runs them
- `scripts/export_page_data.py` writes every number the pages show to `out/`
- `scripts/build_pages.py` fills `templates/` and writes the site to `docs/`
- `scripts/social.py` makes the LinkedIn carousels, X cards and one-page PDFs

## How things were counted

- Long goal kick: 32 m or more.
- Final third reached: the kicking team did anything in the attacking third before losing the ball.
- A corner's value: the attacking team's shots in the same attack within 20 seconds, as StatsBomb expected goals. Penalties counted on their own.
- First touch: where the delivery ended, by either team. Where it arrived, not where it was aimed.
- Team comparisons are within-team: each team's short kicks against its own long ones, its spot corners against its own near-post ones.
- No player-position data in the free release, so marking and blocks aren't visible. One season per league.

## Credit

Data: [StatsBomb Open Data](https://github.com/statsbomb/open-data). Fonts: see `assets/fonts/LICENSES.md`.

Kumarran Mahesh · kumarranatwork@gmail.com · [LinkedIn](https://linkedin.com/in/kumarranmahesh) · [X](https://x.com/kumarranmahesh)

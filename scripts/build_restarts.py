"""Build every derived table the two pieces use: team-match stats, goal kicks, set pieces, Euro goal kicks.

Usage: python scripts/build_restarts.py <data_dir> <raw_euros_dir>
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import goalkicks
import metrics
import setpieces

EUROS = {(55, 282): "Men's Euro 2024", (53, 315): "Women's Euro 2025"}


def euro_goal_kicks(raw):
    rows = []
    for (comp, season), name in EUROS.items():
        for m in json.loads((raw / "matches" / f"{comp}_{season}.json").read_text()):
            for e in json.loads((raw / "events" / f"{m['match_id']}.json").read_text()):
                p = e.get("pass", {})
                if p.get("type", {}).get("name") == "Goal Kick":
                    rows.append(
                        {
                            "tournament": name,
                            "match_id": m["match_id"],
                            "length": p["length"],
                            "end_x": p["end_location"][0],
                            "complete": "outcome" not in p,
                            "height": p.get("height", {}).get("name"),
                        }
                    )
    d = pd.DataFrame(rows)
    d["long"] = d.length >= goalkicks.LONG
    return d


def main(data, raw_euros):
    data, raw_euros = Path(data), Path(raw_euros)
    metrics.DATA = str(data)
    m, ev, teams = metrics.load()
    tm = metrics.team_match_metrics(ev, teams)
    tm.to_parquet(data / "team_match.parquet")
    season = (
        tm[tm.stage == "Regular Season"].groupby(["league", "team"]).agg(mp=("match_id", "size"), ppg=("pts", "mean"))
    )
    season.to_parquet(data / "team_season.parquet")

    keep = [
        "match_id",
        "index",
        "id",
        "period",
        "timestamp",
        "possession",
        "possession_team",
        "team",
        "type",
        "x",
        "pass_type",
        "pass_length",
        "pass_outcome",
        "shot_xg",
        "league",
        "play_pattern",
    ]
    gk = goalkicks.build(ev[keep])
    press = tm.assign(opp_press=tm.pressures_high / tm.pressures)[["match_id", "team", "opp_press"]]
    opp = tm[["match_id", "team", "opponent"]]
    gk = gk.merge(opp, on=["match_id", "team"]).merge(
        press.rename(columns={"team": "opponent"}), on=["match_id", "opponent"]
    )
    gk.to_parquet(data / "goalkicks_ctx.parquet")

    sp = setpieces.prepare(ev)
    setpieces.corners(sp).to_parquet(data / "corners.parquet")
    setpieces.free_kicks(sp).to_parquet(data / "free_kicks.parquet")
    setpieces.penalties(sp).to_parquet(data / "penalties.parquet")

    euro_goal_kicks(raw_euros).to_parquet(data / "euro_goalkicks.parquet")
    print(len(gk), "goal kicks,", len(sp[sp.pass_type == "Corner"]), "corners")


if __name__ == "__main__":
    main(*sys.argv[1:])

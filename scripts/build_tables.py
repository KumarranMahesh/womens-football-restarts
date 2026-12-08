"""Flatten StatsBomb open data for the five women's leagues into parquet tables.

Usage: python scripts/build_tables.py <raw_dir> <out_dir>
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

LEAGUES = {
    (37, 281): "WSL",
    (182, 281): "Liga F",
    (135, 281): "Frauen-Bundesliga",
    (131, 281): "Serie A",
    (49, 107): "NWSL",
}


def name(d, *keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def xy(loc, i):
    return loc[i] if isinstance(loc, list) and len(loc) > i else None


def flatten(path):
    match_id = int(path.stem)
    rows = []
    for e in json.loads(path.read_text()):
        t = e["type"]["name"]
        p, s, c, d = e.get("pass", {}), e.get("shot", {}), e.get("carry", {}), e.get("duel", {})
        rows.append(
            {
                "match_id": match_id,
                "id": e["id"],
                "index": e["index"],
                "period": e["period"],
                "minute": e["minute"],
                "second": e["second"],
                "timestamp": e["timestamp"],
                "possession": e["possession"],
                "possession_team": name(e, "possession_team", "name"),
                "team": name(e, "team", "name"),
                "player_id": name(e, "player", "id"),
                "player": name(e, "player", "name"),
                "position": name(e, "position", "name"),
                "type": t,
                "play_pattern": name(e, "play_pattern", "name"),
                "x": xy(e.get("location"), 0),
                "y": xy(e.get("location"), 1),
                "duration": e.get("duration"),
                "under_pressure": bool(e.get("under_pressure", False)),
                "counterpress": bool(e.get("counterpress", False)),
                "related": e.get("related_events", []),
                "pass_end_x": xy(p.get("end_location"), 0),
                "pass_end_y": xy(p.get("end_location"), 1),
                "pass_length": p.get("length"),
                "pass_height": name(p, "height", "name"),
                "pass_type": name(p, "type", "name"),
                "pass_outcome": name(p, "outcome", "name"),
                "pass_technique": name(p, "technique", "name"),
                "pass_body_part": name(p, "body_part", "name"),
                "pass_cross": bool(p.get("cross", False)),
                "pass_switch": bool(p.get("switch", False)),
                "pass_shot_assist": bool(p.get("shot_assist", False)),
                "pass_goal_assist": bool(p.get("goal_assist", False)),
                "pass_recipient": name(p, "recipient", "name"),
                "carry_end_x": xy(c.get("end_location"), 0),
                "carry_end_y": xy(c.get("end_location"), 1),
                "shot_xg": s.get("statsbomb_xg"),
                "shot_outcome": name(s, "outcome", "name"),
                "shot_type": name(s, "type", "name"),
                "shot_body_part": name(s, "body_part", "name"),
                "shot_first_time": bool(s.get("first_time", False)),
                "shot_key_pass_id": s.get("key_pass_id"),
                "duel_type": name(d, "type", "name"),
                "duel_outcome": name(d, "outcome", "name"),
                "interception_outcome": name(e, "interception", "outcome", "name"),
                "dribble_outcome": name(e, "dribble", "outcome", "name"),
                "clearance_aerial": bool(name(e, "clearance", "aerial_won") or False),
                "gk_type": name(e, "goalkeeper", "type", "name"),
                "gk_outcome": name(e, "goalkeeper", "outcome", "name"),
                "foul_card": name(e, "foul_committed", "card", "name") or name(e, "bad_behaviour", "card", "name"),
                "out": bool(e.get("out", False)),
            }
        )
    return pd.DataFrame(rows)


def minutes(path):
    """Minutes on pitch per player per match from lineup position spells."""
    match_id = int(path.stem)
    out = []
    for team in json.loads(path.read_text()):
        for pl in team["lineup"]:
            spells = pl.get("positions", [])
            if not spells:
                continue
            out.append(
                {
                    "match_id": match_id,
                    "team": team["team_name"],
                    "player_id": pl["player_id"],
                    "player": pl["player_name"],
                    "nickname": pl.get("player_nickname"),
                    "country": name(pl, "country", "name"),
                    "spells": json.dumps(spells),
                }
            )
    return pd.DataFrame(out)


def main(raw, out):
    raw, out = Path(raw), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    matches = []
    for (comp, season), league in LEAGUES.items():
        for m in json.loads((raw / "matches" / f"{comp}_{season}.json").read_text()):
            matches.append(
                {
                    "match_id": m["match_id"],
                    "league": league,
                    "date": m["match_date"],
                    "kick_off": m.get("kick_off"),
                    "home": m["home_team"]["home_team_name"],
                    "away": m["away_team"]["away_team_name"],
                    "home_score": m["home_score"],
                    "away_score": m["away_score"],
                    "match_week": m.get("match_week"),
                    "stage": name(m, "competition_stage", "name"),
                }
            )
    matches = pd.DataFrame(matches)
    matches.to_parquet(out / "matches.parquet")

    ids = matches["match_id"].tolist()
    with ProcessPoolExecutor() as ex:
        events = pd.concat(ex.map(flatten, [raw / "events" / f"{i}.json" for i in ids], chunksize=8))
        lineups = pd.concat(ex.map(minutes, [raw / "lineups" / f"{i}.json" for i in ids], chunksize=8))
    events = events.merge(matches[["match_id", "league"]], on="match_id")
    events.to_parquet(out / "events.parquet")
    lineups.to_parquet(out / "lineups.parquet")
    print(len(matches), "matches", len(events), "events", len(lineups), "player-matches")


if __name__ == "__main__":
    main(*sys.argv[1:])

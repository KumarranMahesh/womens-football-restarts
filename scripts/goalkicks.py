"""Goal kick outcomes: short vs long, per possession."""

import pandas as pd

LONG = 35  # yards (~32 m)


def ts(df):
    t = pd.to_timedelta(df.timestamp).dt.total_seconds()
    return t + (df.period - 1) * 10_000


def build(ev):
    ev = ev.sort_values(["match_id", "index"]).copy()
    ev["t"] = ts(ev)
    gk = ev[(ev.type == "Pass") & (ev.pass_type == "Goal Kick")].copy()
    gk["long"] = gk.pass_length >= LONG
    gk["completed"] = gk.pass_outcome.isna()

    key = ["match_id", "possession"]
    poss = ev.groupby(key)
    own = ev[ev.team == ev.possession_team]
    p_own = own.groupby(key)
    stats = pd.DataFrame(
        {
            "max_x": p_own.x.max(),
            "end_t": poss.t.max(),
            "shot": own[own.type == "Shot"].groupby(key).size(),
            "xg": own[own.type == "Shot"].groupby(key).shot_xg.sum(),
        }
    ).fillna({"shot": 0, "xg": 0})
    gk = gk.merge(stats, left_on=key, right_index=True, how="left")
    gk["reached_half"] = gk.max_x >= 60
    gk["reached_final_third"] = gk.max_x >= 80
    gk["shot"] = gk.shot > 0
    gk["poss_seconds"] = gk.end_t - gk.t

    # danger against: opponent shots within 30 s of the goal kick
    shots = ev[ev.type == "Shot"][["match_id", "t", "team", "shot_xg"]]
    m = gk[["id", "match_id", "t", "team"]].merge(shots, on="match_id", suffixes=("", "_s"))
    m = m[(m.team_s != m.team) & (m.t_s > m.t) & (m.t_s <= m.t + 30)]
    against = m.groupby("id").agg(shot_against=("shot_xg", "size"), xg_against=("shot_xg", "sum"))
    gk = gk.merge(against, left_on="id", right_index=True, how="left").fillna({"shot_against": 0, "xg_against": 0})
    gk["shot_against"] = gk.shot_against > 0
    return gk

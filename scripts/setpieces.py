"""Set-piece sequences: corners, attacking free kicks, penalties, long throws.

A sequence's value is the non-penalty xG (and goals) of the attacking team's
shots in the same possession within WINDOW seconds of the restart.
"""

import numpy as np
import pandas as pd

WINDOW = 20.0
SHORT_CORNER = 15.0  # yards


def prepare(ev):
    ev = ev[ev.period <= 4].sort_values(["match_id", "index"]).copy()
    ev["t"] = pd.to_timedelta(ev.timestamp).dt.total_seconds() + (ev.period - 1) * 10_000
    return ev


def attach_outcomes(restarts, ev):
    shots = ev[ev.type == "Shot"][["match_id", "possession", "team", "t", "shot_xg", "shot_outcome", "shot_type"]]
    own_goals = ev[ev.type == "Own Goal For"][["match_id", "possession", "team", "t"]].assign(
        shot_xg=0.0, shot_outcome="Goal", shot_type="Own Goal"
    )
    s = pd.concat([shots, own_goals])
    j = restarts[["id", "match_id", "possession", "team", "t"]].merge(
        s, on=["match_id", "possession"], suffixes=("", "_s")
    )
    j = j[(j.team_s == j.team) & (j.t_s >= j.t) & (j.t_s - j.t <= WINDOW)]
    np_j = j[j.shot_type != "Penalty"]
    agg = pd.DataFrame(
        {
            "shots": np_j[np_j.shot_type != "Own Goal"].groupby("id").size(),
            "xg": np_j.groupby("id").shot_xg.sum(),
            "goals": j[j.shot_outcome == "Goal"].groupby("id").size(),
        }
    )
    out = restarts.merge(agg, left_on="id", right_index=True, how="left")
    return out.fillna({"shots": 0, "xg": 0.0, "goals": 0})


def corners(ev):
    c = ev[(ev.type == "Pass") & (ev.pass_type == "Corner")].copy()
    # mirror so every corner is taken from the y = 0 side
    flip = c.y > 40
    c["ey"] = np.where(flip, 80 - c.pass_end_y, c.pass_end_y)
    c["ex"] = c.pass_end_x
    c["delivery"] = np.select(
        [c.pass_length < SHORT_CORNER, c.pass_technique == "Inswinging", c.pass_technique == "Outswinging"],
        ["Short", "Inswinging", "Outswinging"],
        "Straight / other",
    )
    in_box = (c.ex >= 102) & (c.ey >= 18) & (c.ey <= 62)
    c["zone"] = np.select(
        [
            c.delivery == "Short",
            ~in_box,
            (c.ex >= 114) & (c.ey < 36),
            (c.ex >= 114) & (c.ey <= 44),
            (c.ex >= 114),
            c.ey < 36,
            c.ey <= 44,
        ],
        [
            "Short",
            "Outside the box",
            "Near post",
            "Six-yard box, central",
            "Far post",
            "Near side, edge of six-yard box",
            "Penalty spot area",
        ],
        "Far side of the box",
    )
    c["first_contact_won"] = c.pass_outcome.isna()
    return attach_outcomes(c, ev)


def free_kicks(ev):
    fk_pass = ev[(ev.type == "Pass") & (ev.pass_type == "Free Kick") & (ev.x >= 80)]
    fk_shot = ev[(ev.type == "Shot") & (ev.shot_type == "Free Kick")]
    fk = pd.concat([fk_pass.assign(kind="Delivered"), fk_shot.assign(kind="Direct shot")])
    out = attach_outcomes(fk, ev)
    direct = out.kind == "Direct shot"
    out.loc[direct, "xg"] = out.loc[direct, "shot_xg"]
    return out


def penalties(ev):
    return ev[(ev.type == "Shot") & (ev.shot_type == "Penalty")].assign(
        goals=lambda d: (d.shot_outcome == "Goal").astype(int)
    )


def long_throws(ev):
    lt = ev[(ev.type == "Pass") & (ev.pass_type == "Throw-in") & (ev.pass_end_x >= 102)]
    return attach_outcomes(lt, ev)

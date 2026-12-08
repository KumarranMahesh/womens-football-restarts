"""Team-match style metrics for the five women's leagues."""

import numpy as np
import pandas as pd

DATA = "data"
SET_PIECE_PATTERNS = {"From Corner", "From Free Kick"}
LONG_PASS_YARDS = 35
DEF_ACTIONS = {"Interception", "Foul Committed", "Dribbled Past"}


def load():
    m = pd.read_parquet(f"{DATA}/matches.parquet")
    ev = pd.read_parquet(f"{DATA}/events.parquet")
    ev = ev[ev.period <= 4]
    teams = pd.concat(
        [
            m[["match_id", "league", "home", "away", "home_score", "away_score", "stage"]].rename(
                columns={"home": "team", "away": "opponent", "home_score": "gf", "away_score": "ga"}
            ),
            m[["match_id", "league", "away", "home", "away_score", "home_score", "stage"]].rename(
                columns={"away": "team", "home": "opponent", "away_score": "gf", "home_score": "ga"}
            ),
        ]
    )
    teams["pts"] = np.select([teams.gf > teams.ga, teams.gf == teams.ga], [3, 1], 0)
    return m, ev, teams


def team_match_metrics(ev, teams):
    k = ["match_id", "team"]
    passes = ev[ev.type == "Pass"]
    op = passes[passes.pass_type.isna()]  # open-play passes (no restart type)
    shots = ev[(ev.type == "Shot")]
    np_shots = shots[shots.shot_type != "Penalty"]

    out = teams.set_index(k)

    def per(series, name):
        out[name] = series.reindex(out.index).fillna(0)

    per(passes.groupby(k).size(), "passes")
    per(op.groupby(k).size(), "op_passes")
    per(op[op.pass_length >= LONG_PASS_YARDS].groupby(k).size(), "op_long")
    per(op[op.pass_outcome.isna()].groupby(k).size(), "op_complete")
    per(passes[passes.pass_cross].groupby(k).size(), "crosses")
    per(np_shots.groupby(k).size(), "shots")
    per(np_shots.groupby(k).shot_xg.sum(), "npxg")
    per(shots.groupby(k).shot_xg.sum(), "xg")
    per(np_shots[np_shots.x >= 102].groupby(k).size(), "box_shots")

    sp = np_shots[np_shots.play_pattern.isin(SET_PIECE_PATTERNS)]
    per(sp.groupby(k).shot_xg.sum(), "sp_xg")
    per(np_shots[np_shots.play_pattern == "From Counter"].groupby(k).shot_xg.sum(), "counter_xg")

    gk = passes[passes.pass_type == "Goal Kick"]
    per(gk.groupby(k).size(), "goal_kicks")
    per(gk[gk.pass_length >= LONG_PASS_YARDS].groupby(k).size(), "goal_kicks_long")

    press = ev[ev.type == "Pressure"]
    per(press.groupby(k).size(), "pressures")
    per(press[press.x >= 80].groupby(k).size(), "pressures_high")

    tackles = ev[(ev.type == "Duel") & (ev.duel_type == "Tackle")]
    defa = pd.concat([tackles, ev[ev.type.isin(DEF_ACTIONS)]])
    per(defa[defa.x >= 48].groupby(k).size(), "def_actions_ppda_zone")
    per(defa.groupby(k).x.mean(), "def_action_height")
    per(ev[ev.type == "Foul Committed"].groupby(k).size(), "fouls")

    # possession share by event duration
    dur = ev.groupby(["match_id", "possession_team"]).duration.sum()
    dur.index.names = k
    per(dur, "poss_time")

    # possessions and passes per possession
    poss = ev.groupby(["match_id", "possession_team", "possession"]).size()
    nposs = poss.groupby(level=[0, 1]).size()
    nposs.index.names = k
    per(nposs, "possessions")

    out = out.reset_index()
    opp = out[k + ["op_passes", "poss_time"]].rename(
        columns={"team": "opponent", "op_passes": "opp_op_passes_all", "poss_time": "opp_poss_time"}
    )
    out = out.merge(opp, on=["match_id", "opponent"])
    # opponent open-play passes in their own 60% (x <= 72 in their frame)
    own60 = op[op.x <= 72].groupby(k).size().rename("opp_passes_own60").reset_index()
    own60 = own60.rename(columns={"team": "opponent"})
    out = out.merge(own60, on=["match_id", "opponent"], how="left").fillna({"opp_passes_own60": 0})
    out["possession_pct"] = out.poss_time / (out.poss_time + out.opp_poss_time)
    return out


def league_summary(tm):
    reg = tm
    g = reg.groupby("league")
    s = pd.DataFrame(
        {
            "matches": g.match_id.nunique(),
            "goals_pm": g.gf.sum() / g.match_id.nunique(),
            "npxg_pm": g.npxg.sum() / g.match_id.nunique(),
            "shots_pm": g.shots.sum() / g.match_id.nunique(),
            "xg_per_shot": g.npxg.sum() / g.shots.sum(),
            "box_shot_share": g.box_shots.sum() / g.shots.sum(),
            "long_share": g.op_long.sum() / g.op_passes.sum(),
            "pass_completion": g.op_complete.sum() / g.op_passes.sum(),
            "passes_per_team_match": g.passes.mean(),
            "crosses_per_team_match": g.crosses.mean(),
            "gk_long_share": g.goal_kicks_long.sum() / g.goal_kicks.sum(),
            "ppda": g.opp_passes_own60.sum() / g.def_actions_ppda_zone.sum(),
            "pressures_ptm": g.pressures.mean(),
            "high_press_share": g.pressures_high.sum() / g.pressures.sum(),
            "def_height": g.def_action_height.mean(),
            "fouls_ptm": g.fouls.mean(),
            "sp_xg_share": g.sp_xg.sum() / g.npxg.sum(),
            "counter_xg_share": g.counter_xg.sum() / g.npxg.sum(),
        }
    )
    return s

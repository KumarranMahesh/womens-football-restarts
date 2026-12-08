"""Export every number the two portfolio pages show, so the pages compute nothing themselves."""

import json

import numpy as np
import pandas as pd
from scipy.stats import binomtest, ttest_1samp

YD = 0.9144


def tiers():
    T = pd.read_parquet("data/team_season.parquet").reset_index()
    r = T.groupby("league").ppg.rank(pct=True)
    T["tier"] = pd.cut(r, [0, 1 / 3, 2 / 3, 1], labels=["bottom", "middle", "top"]).astype(str)
    return dict(zip(T.team, T.tier))


def within(d, group, a, b, outcome, min_n):
    t = d.groupby(["team", group])[outcome].mean().unstack()
    n = d.groupby(["team", group]).size().unstack()
    keep = (n[a] >= min_n) & (n[b] >= min_n)
    diff = (t[a] - t[b])[keep].dropna()
    return {
        "teams": int(len(diff)),
        "better": int((diff > 0).sum()),
        "mean_diff": float(diff.mean()),
        "rate_a": float(t[a][keep].mean()),
        "rate_b": float(t[b][keep].mean()),
        "p_sign": float(binomtest(int((diff > 0).sum()), len(diff)).pvalue),
        "p_t": float(ttest_1samp(diff, 0).pvalue),
    }


def goal_kicks(tier):
    gk = pd.read_parquet("data/goalkicks_ctx.parquet")
    gk["tier"] = gk.team.map(tier)
    m = pd.read_parquet("data/matches.parquet")
    mp = pd.concat([m.home, m.away]).value_counts()
    by = gk.groupby("long")
    out = {
        "matches": int(m.match_id.nunique()),
        "teams": int(gk.team.nunique()),
        "kicks": int(len(gk)),
        "kicks_per_team_match": float(len(gk) / (2 * m.match_id.nunique())),
        "long_share": float(gk.long.mean()),
        "long_threshold_m": round(35 * YD),
        "by_type": {
            k: {
                "n": int(len(g)),
                "reach_teammate": float(g.completed.mean()),
                "final_third": float(g.reached_final_third.mean()),
                "shot": float(g.shot.mean()),
                "shot_against_30s": float(g.shot_against.mean()),
            }
            for k, g in (("short", by.get_group(False)), ("long", by.get_group(True)))
        },
        "long_lost_per_team_match": float((gk.long & ~gk.completed).sum() / (2 * m.match_id.nunique())),
        "median_long_length_m": float(gk[gk.long].pass_length.median() * YD),
        "within_team": {
            "final_third": within(gk, "long", False, True, "reached_final_third", 15),
            "shot": within(gk, "long", False, True, "shot", 15),
            "shot_against_30s": within(gk, "long", False, True, "shot_against", 15),
        },
        "tiers": {
            t: {
                "long_share": float(gk[gk.tier == t].long.mean()),
                **within(gk[gk.tier == t], "long", False, True, "reached_final_third", 15),
                "against": within(gk[gk.tier == t], "long", False, True, "shot_against", 15),
            }
            for t in ("top", "middle", "bottom")
        },
        "press": {
            label: within(d, "long", False, True, "reached_final_third", 15)
            for label, d in (
                ("high", gk[gk.opp_press >= gk.opp_press.median()]),
                ("low", gk[gk.opp_press < gk.opp_press.median()]),
            )
        },
        "leagues": [
            {"league": lg, "long_share": float(g.long.mean()), "kicks": int(len(g))} for lg, g in gk.groupby("league")
        ],
    }
    eu = pd.read_parquet("data/euro_goalkicks.parquet")
    out["euros"] = [
        {
            "tournament": t,
            "matches": int(g.match_id.nunique()),
            "long_share": float(g.long.mean()),
            "median_landing_m": float(g[g.long].end_x.median() * YD),
            "won_first": float(g[g.long].complete.mean()),
            "long_kicks": int(g.long.sum()),
        }
        for t, g in eu.groupby("tournament")
    ]
    out["domestic_median_landing_m"] = float(
        gk[gk.long]
        .merge(pd.read_parquet("data/events.parquet", columns=["id", "pass_end_x"]), on="id")
        .pass_end_x.median()
        * YD
    )

    t = gk.groupby(["league", "team"]).agg(kicks=("id", "size"), long_share=("long", "mean"))
    t = t.join(
        gk[gk.long]
        .groupby(["league", "team"])
        .agg(long_won=("completed", "mean"), long_f3=("reached_final_third", "mean"))
    )
    t = t.join(gk[~gk.long].groupby(["league", "team"]).agg(short_f3=("reached_final_third", "mean")))
    t = t.reset_index()
    t["per_match"] = t.kicks / t.team.map(mp)
    t["tier"] = t.team.map(tier)
    out["table"] = t.round(4).to_dict("records")
    return out


def corners(tier):
    c = pd.read_parquet("data/corners.parquet")
    fk = pd.read_parquet("data/free_kicks.parquet")
    pen = pd.read_parquet("data/penalties.parquet")
    m = pd.read_parquet("data/matches.parquet")
    mp = pd.concat([m.home, m.away]).value_counts()
    goals = (m.home_score + m.away_score).groupby(m.league).sum()

    leagues = []
    for lg in sorted(m.league.unique()):
        cg, fg, pg = c[c.league == lg].goals.sum(), fk[fk.league == lg].goals.sum(), pen[pen.league == lg].goals.sum()
        leagues.append(
            {"league": lg, "goals": int(goals[lg]), "corners": int(cg), "free_kicks": int(fg), "penalties": int(pg)}
        )

    crowded = ["Six-yard box, central", "Near post"]
    c["crowded"] = c.zone.isin(crowded)
    c["short"] = c.delivery == "Short"

    zones = []
    for z, g in c.groupby("zone"):
        zones.append(
            {
                "zone": z,
                "n": int(len(g)),
                "share": float(len(g) / len(c)),
                "xg100": float(100 * g.xg.mean()),
                "goals100": float(100 * g.goals.mean()),
                "shot_rate": float((g.shots > 0).mean()),
                "att_first": float(g.first_contact_won.mean()),
            }
        )

    # how often the goalkeeper deals with it first, for six-yard-box corners
    ev = pd.read_parquet("data/events.parquet", columns=["match_id", "index", "type", "team"])
    nxt = (
        ev[~ev.type.isin(["Ball Receipt*", "Pressure", "Duel", "Carry"])]
        .sort_values(["match_id", "index"])
        .reset_index(drop=True)
    )
    key = nxt.match_id.astype(np.int64) * 100000 + nxt["index"]
    ck = c.match_id.astype(np.int64) * 100000 + c["index"]
    n = nxt.iloc[np.searchsorted(key.values, ck.values, side="right")].reset_index(drop=True)
    cr = c.reset_index(drop=True)
    gk_claim = (
        (n.match_id.values == cr.match_id.values) & (n.type.values == "Goal Keeper") & (n.team.values != cr.team.values)
    )
    six = (cr.zone == "Six-yard box, central").values

    rng = np.random.default_rng(11)
    rel_pattern, rel_result, split_example = [], [], None
    eligible = c.groupby("team").size()
    eligible = eligible[eligible >= 60].index
    for i in range(300):
        s = c[c.team.isin(eligible)].copy()
        s["half"] = rng.integers(0, 2, len(s))
        h = s.groupby(["team", "half"]).agg(crowded=("crowded", "mean"), xg=("xg", "mean")).unstack()
        rel_pattern.append(h.crowded[0].corr(h.crowded[1]))
        rel_result.append(h.xg[0].corr(h.xg[1]))
        if i == 0:
            split_example = [
                {
                    "team": t,
                    "crowded_a": float(h.crowded.loc[t, 0]),
                    "crowded_b": float(h.crowded.loc[t, 1]),
                    "xg_a": float(100 * h.xg.loc[t, 0]),
                    "xg_b": float(100 * h.xg.loc[t, 1]),
                }
                for t in h.index
            ]

    c["is_short"] = np.where(c.short, "short", "direct")
    tm = (
        c.groupby(["league", "team"])
        .agg(corners=("id", "size"), short=("short", "mean"), crowded=("crowded", "mean"), goals=("goals", "sum"))
        .reset_index()
    )
    opp = pd.concat(
        [
            m[["match_id", "home", "away"]].rename(columns={"home": "team", "away": "opponent"}),
            m[["match_id", "away", "home"]].rename(columns={"away": "team", "home": "opponent"}),
        ]
    )
    d = (
        c.merge(opp, on=["match_id", "team"])
        .groupby("opponent")
        .agg(against=("id", "size"), goals_against=("goals", "sum"))
    )
    tm = tm.merge(d, left_on="team", right_index=True)
    tm["per_match"] = tm.corners / tm.team.map(mp)
    tm["against_per_match"] = tm.against / tm.team.map(mp)
    tm["tier"] = tm.team.map(tier)

    sp_goals = int(c.goals.sum() + fk.goals.sum() + pen.goals.sum())
    return {
        "matches": int(m.match_id.nunique()),
        "goals": int(goals.sum()),
        "set_piece_goals": sp_goals,
        "corner_goals": int(c.goals.sum()),
        "free_kick_goals": int(fk.goals.sum()),
        "penalty_goals": int(pen.goals.sum()),
        "corners": int(len(c)),
        "corners_per_match": float(len(c) / m.match_id.nunique()),
        "corners_per_goal": float(len(c) / c.goals.sum()),
        "xg100": float(100 * c.xg.mean()),
        "shot_rate": float((c.shots > 0).mean()),
        "crowded_share": float(c.crowded.mean()),
        "six_yard_gk_first": float(gk_claim[six].mean()),
        "six_yard_att_xg100": float(100 * c[(c.zone == "Six-yard box, central") & c.first_contact_won].xg.mean()),
        "six_yard_def_first": float(1 - c[c.zone == "Six-yard box, central"].first_contact_won.mean()),
        "short_share": float(c.short.mean()),
        "leagues": leagues,
        "zones": zones,
        "within_zone": {
            "spot_vs_near": within(c, "zone", "Penalty spot area", "Near post", "xg", 10),
            "spot_vs_six": within(c, "zone", "Penalty spot area", "Six-yard box, central", "xg", 10),
        },
        "within_short": within(c, "is_short", "direct", "short", "xg", 8),
        "xg100_short": float(100 * c[c.short].xg.mean()),
        "xg100_direct": float(100 * c[~c.short].xg.mean()),
        "reliability": {
            "teams": int(len(eligible)),
            "splits": 300,
            "pattern_r": float(np.mean(rel_pattern)),
            "result_r": float(np.mean(rel_result)),
            "example": split_example,
        },
        "table": tm.round(4).to_dict("records"),
    }


if __name__ == "__main__":
    tier = tiers()
    g = goal_kicks(tier)
    c = corners(tier)
    json.dump(g, open("out/goalkicks.json", "w"), indent=1)
    json.dump(c, open("out/corners.json", "w"), indent=1)
    gcols = ["league", "team", "tier", "kicks", "per_match", "long_share", "long_won", "short_f3", "long_f3"]
    ccols = [
        "league",
        "team",
        "tier",
        "corners",
        "per_match",
        "against",
        "against_per_match",
        "short",
        "crowded",
        "goals",
        "goals_against",
    ]
    pd.DataFrame(g["table"])[gcols].to_csv("out/goal_kicks_by_team.csv", index=False)
    pd.DataFrame(c["table"])[ccols].astype({"goals": int, "goals_against": int}).to_csv(
        "out/corners_by_team.csv", index=False
    )
    show = {k: v for k, v in g.items() if k != "table"}
    print(json.dumps(show, indent=1)[:6000])
    show = {k: v for k, v in c.items() if k not in ("table",)}
    show["reliability"] = {k: v for k, v in c["reliability"].items() if k != "example"}
    print(json.dumps(show, indent=1)[:7000])

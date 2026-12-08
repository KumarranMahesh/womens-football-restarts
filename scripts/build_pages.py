"""Fill the page templates with numbers from out/*.json and write self-contained pages to docs/ (for GitHub Pages)."""

import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = [
    ("Anybody", "anybody.woff2", "100 900", "font-stretch:50% 150%;"),
    ("Schibsted", "schibsted.woff2", "400 900", ""),
    ("Permanent Marker", "permanent-marker.woff2", "400", ""),
]


def pct(v):
    return f"{round(v * 100)}%"


def fonts_css():
    out = []
    for fam, file, weight, extra in FONTS:
        b64 = base64.b64encode((ROOT / "assets/fonts" / file).read_bytes()).decode()
        out.append(
            f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b64}) format('woff2');"
            f"font-weight:{weight};{extra}font-display:swap}}"
        )
    return "\n".join(out)


def sb_logo():
    return "data:image/svg+xml;base64," + base64.b64encode((ROOT / "assets/statsbomb-logo.svg").read_bytes()).decode()


def fill(template, values):
    html = (ROOT / "templates" / template).read_text()
    missing = set(re.findall(r"{{(\w+)}}", html)) - set(values)
    if missing:
        raise SystemExit(f"{template}: no value for {sorted(missing)}")
    return re.sub(r"{{(\w+)}}", lambda m: str(values[m.group(1)]), html)


def diff1(a, b):
    return f"{(round(a * 1000) - round(b * 1000)) / 10:.1f}"


def goalkick_values(g):
    S, L, W, T, P = g["by_type"]["short"], g["by_type"]["long"], g["within_team"]["final_third"], g["tiers"], g["press"]
    eu = {e["tournament"]: e for e in g["euros"]}
    team = {r["team"]: r for r in g["table"]}
    for t in ("top", "middle", "bottom"):
        assert T[t]["against"]["rate_a"] < T[t]["against"]["rate_b"], (
            "copy says no tier conceded more after short kicks"
        )
    return {
        "kicks": f"{g['kicks']:,}",
        "matches": g["matches"],
        "wt_better": W["better"],
        "wt_teams": W["teams"],
        "short_reach": round(S["reach_teammate"] * 100),
        "long_won": round(L["reach_teammate"] * 100),
        "long_lost": round((1 - L["reach_teammate"]) * 100),
        "against_short": f"{S['shot_against_30s'] * 100:.1f}",
        "against_long": f"{L['shot_against_30s'] * 100:.1f}",
        "t_top_better": T["top"]["better"],
        "t_top_teams": T["top"]["teams"],
        "t_bot_long": pct(T["bottom"]["long_share"]),
        "t_top_long": pct(T["top"]["long_share"]),
        "pr_high_diff": diff1(P["high"]["rate_a"], P["high"]["rate_b"]),
        "pr_low_diff": diff1(P["low"]["rate_a"], P["low"]["rate_b"]),
        "pr_high_better": P["high"]["better"],
        "pr_high_teams": P["high"]["teams"],
        "men_won": round(eu["Men's Euro 2024"]["won_first"] * 100),
        "dom_land": round(g["domestic_median_landing_m"]),
        "land_gap": round(eu["Men's Euro 2024"]["median_landing_m"]) - round(g["domestic_median_landing_m"]),
        "huelva_long": pct(team["CD Sporting de Huelva"]["long_share"]),
        "wolfsburg_long": pct(team["VfL Wolfsburg WFC"]["long_share"]),
        "long_threshold": g["long_threshold_m"],
        "median_len": round(g["median_long_length_m"]),
        "data_json": json.dumps(g, separators=(",", ":")),
    }


def corner_values(c):
    z = {r["zone"]: r for r in c["zones"]}
    team = {r["team"]: r for r in c["table"]}
    rel, wz = c["reliability"], c["within_zone"]
    spot, near = z["Penalty spot area"], z["Near post"]
    assert 0.6 < spot["xg100"] / near["xg100"] - 1 < 0.72, "copy says two-thirds more"
    return {
        "matches": c["matches"],
        "goals": f"{c['goals']:,}",
        "sp_goals": c["set_piece_goals"],
        "sp_share": pct(c["set_piece_goals"] / c["goals"]),
        "corner_goals": c["corner_goals"],
        "fk_goals": c["free_kick_goals"],
        "pen_goals": c["penalty_goals"],
        "corners": f"{c['corners']:,}",
        "corners_per_goal": round(c["corners_per_goal"]),
        "spot_xg": f"{spot['xg100']:.1f}",
        "near_xg": f"{near['xg100']:.1f}",
        "far_xg": f"{z['Far post']['xg100']:.1f}",
        "six_xg": f"{z['Six-yard box, central']['xg100']:.1f}",
        "near_att": pct(near["att_first"]),
        "spot_att": pct(spot["att_first"]),
        "six_att": pct(z["Six-yard box, central"]["att_first"]),
        "six_gk": pct(c["six_yard_gk_first"]),
        "six_att_xg": f"{c['six_yard_att_xg100']:.1f}",
        "spot_shot": pct(spot["shot_rate"]),
        "near_shot": pct(near["shot_rate"]),
        "sn_better": wz["spot_vs_near"]["better"],
        "sn_teams": wz["spot_vs_near"]["teams"],
        "short_share": pct(c["short_share"]),
        "sh_better": c["within_short"]["better"],
        "sh_teams": c["within_short"]["teams"],
        "barca_short": pct(team["Barcelona WFC"]["short"]),
        "city_short": pct(team["Manchester City WFC"]["short"]),
        "rel_teams": rel["teams"],
        "rel_pattern": f"{rel['pattern_r']:.2f}",
        "rel_result": f"{rel['result_r']:.2f}",
        "data_json": json.dumps(c, separators=(",", ":")),
    }


if __name__ == "__main__":
    g = json.loads((ROOT / "out/goalkicks.json").read_text())
    c = json.loads((ROOT / "out/corners.json").read_text())
    shared = {"fonts_css": fonts_css(), "base_css": (ROOT / "templates/base.css").read_text(), "sb_logo": sb_logo()}
    gv, cv = goalkick_values(g), corner_values(c)
    out = ROOT / "docs"
    out.mkdir(exist_ok=True)
    (out / "goal-kicks.html").write_text(fill("goalkicks.html", {**shared, **gv}))
    (out / "corners.html").write_text(fill("corners.html", {**shared, **cv}))
    index = {
        **shared,
        **{k: gv[k] for k in ("matches", "long_lost", "wt_better", "wt_teams")},
        "spot_xg": cv["spot_xg"],
    }
    (out / "index.html").write_text(fill("index.html", index))
    print("built", sorted(p.name for p in out.glob("*.html")))

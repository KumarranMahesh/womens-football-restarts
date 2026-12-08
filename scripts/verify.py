"""Recompute the headline numbers straight from the raw StatsBomb JSON, without the parquet pipeline."""

import json
import statistics as st
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

RAW = Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
LEAGUES = {(37, 281), (182, 281), (135, 281), (131, 281), (49, 107)}


def t(e):
    h, m, s = e["timestamp"].split(":")
    return e["period"] * 10_000 + int(h) * 3600 + int(m) * 60 + float(s)


def nm(e, *path):
    for p in path:
        e = e.get(p) if isinstance(e, dict) else None
    return e


def match(path):
    ev = [e for e in json.loads(path.read_text()) if e["period"] <= 4]
    for e in ev:
        e["t"] = t(e)
    out = {"goals": [], "corners": [], "gks": [], "ev_goals": Counter()}
    shots = [e for e in ev if e["type"]["name"] == "Shot"]
    by_poss = {}
    for e in ev:
        by_poss.setdefault(e["possession"], []).append(e)

    def window(e0, secs):
        return [e for e in by_poss[e0["possession"]] if e["team"] == e0["team"] and 0 <= e["t"] - e0["t"] <= secs]

    corners = [e for e in ev if nm(e, "pass", "type", "name") == "Corner"]
    fks = [
        e
        for e in ev
        if (nm(e, "pass", "type", "name") == "Free Kick" and e["location"][0] >= 80)
        or nm(e, "shot", "type", "name") == "Free Kick"
    ]
    for g in ev:
        own = g["type"]["name"] == "Own Goal For"
        if not (own or nm(g, "shot", "outcome", "name") == "Goal"):
            continue
        out["ev_goals"][g["team"]["name"]] += 1
        pen = nm(g, "shot", "type", "name") == "Penalty"
        near = lambda rs: any(
            r["team"] == g["team"] and r["possession"] == g["possession"] and 0 <= g["t"] - r["t"] <= 20 for r in rs
        )
        out["goals"].append({"pen": pen, "corner": near(corners), "fk": near(fks)})

    idx = {e["id"]: i for i, e in enumerate(ev)}
    for c in corners:
        x, y = c["pass"]["end_location"][:2]
        y = 80 - y if c["location"][1] > 40 else y
        short = c["pass"]["length"] < 15
        box = x >= 102 and 18 <= y <= 62
        zone = (
            "Short"
            if short
            else "Outside"
            if not box
            else ("Near post" if y < 36 else "Six-yard" if y <= 44 else "Far post")
            if x >= 114
            else ("Near side" if y < 36 else "Spot" if y <= 44 else "Far side")
        )
        w = [e for e in window(c, 20) if e["type"]["name"] == "Shot" and nm(e, "shot", "type", "name") != "Penalty"]
        nxt = next((e for e in ev[idx[c["id"]] + 1 :] if e["type"]["name"] not in ("Ball Receipt*", "Pressure")), None)
        out["corners"].append(
            {
                "team": c["team"]["name"],
                "zone": zone,
                "outcome": nm(c, "pass", "outcome", "name"),
                "xg": sum(s["shot"]["statsbomb_xg"] for s in w),
                "shot": bool(w),
                "gk_next": bool(nxt and nxt["type"]["name"] == "Goal Keeper" and nxt["team"] != c["team"]),
            }
        )

    for k in ev:
        if nm(k, "pass", "type", "name") != "Goal Kick":
            continue
        poss = [e for e in by_poss[k["possession"]] if e["team"] == k["team"] and "location" in e]
        against = [s for s in shots if s["team"] != k["team"] and 0 < s["t"] - k["t"] <= 30]
        out["gks"].append(
            {
                "team": k["team"]["name"],
                "long": k["pass"]["length"] >= 35,
                "ok": nm(k, "pass", "outcome", "name") is None,
                "end_x": k["pass"]["end_location"][0],
                "f3": max(e["location"][0] for e in poss) >= 80,
                "against": bool(against),
            }
        )
    return path.stem, out


def main():
    ms = {}
    for f in (RAW / "matches").glob("*.json"):
        for m in json.loads(f.read_text()):
            if (m["competition"]["competition_id"], m["season"]["season_id"]) in LEAGUES:
                ms[str(m["match_id"])] = m
    with Pool() as p:
        res = dict(p.map(match, [RAW / "events" / f"{k}.json" for k in ms]))

    print("matches", len(ms))
    official = sum(m["home_score"] + m["away_score"] for m in ms.values())
    bad = [
        k
        for k, m in ms.items()
        if res[k]["ev_goals"][m["home_team"]["home_team_name"]] != m["home_score"]
        or res[k]["ev_goals"][m["away_team"]["away_team_name"]] != m["away_score"]
    ]
    print(
        "official goals",
        official,
        "event goals",
        sum(sum(r["ev_goals"].values()) for r in res.values()),
        "mismatched matches",
        len(bad),
    )

    goals = [g for r in res.values() for g in r["goals"]]
    pen = sum(g["pen"] for g in goals)
    cor = sum(g["corner"] and not g["pen"] for g in goals)
    fk = sum(g["fk"] and not g["pen"] for g in goals)
    both = sum(g["fk"] and g["corner"] and not g["pen"] for g in goals)
    pen_after = sum(g["pen"] and (g["corner"] or g["fk"]) for g in goals)
    print(
        f"penalty goals {pen}, corner goals {cor}, free-kick goals {fk}, "
        f"counted as both {both}, penalties inside a restart window {pen_after}"
    )
    print("unique set-piece goals", sum(g["pen"] or g["corner"] or g["fk"] for g in goals))

    cs = [c for r in res.values() for c in r["corners"]]
    print("corners", len(cs), "short share", round(sum(c["zone"] == "Short" for c in cs) / len(cs), 4))
    for z in ["Spot", "Near post", "Far post", "Six-yard", "Near side", "Far side", "Short", "Outside"]:
        g = [c for c in cs if c["zone"] == z]
        print(
            f"  {z:10s} n={len(g):5d} share={len(g) / len(cs):.3f} xg100={100 * st.mean(c['xg'] for c in g):.2f} "
            f"shot={st.mean(c['shot'] for c in g):.3f} att_first={st.mean(c['outcome'] is None for c in g):.3f} "
            f"gk_next={st.mean(c['gk_next'] for c in g):.3f} outcomes={Counter(c['outcome'] for c in g).most_common(4)}"
        )
    direct = [c for c in cs if c["zone"] != "Short"]
    print("direct xg100", round(100 * st.mean(c["xg"] for c in direct), 2))

    ks = [k for r in res.values() for k in r["gks"]]
    print("goal kicks", len(ks), "long share", round(st.mean(k["long"] for k in ks), 4))
    for lab, g in [("short", [k for k in ks if not k["long"]]), ("long", [k for k in ks if k["long"]])]:
        print(
            f"  {lab}: completed {st.mean(k['ok'] for k in g):.3f} final third {st.mean(k['f3'] for k in g):.3f} "
            f"shot against 30s per 100 {100 * st.mean(k['against'] for k in g):.2f}"
        )
    print("  long median landing m", round(st.median(k["end_x"] for k in ks if k["long"]) * 0.9144, 1))


if __name__ == "__main__":
    main()

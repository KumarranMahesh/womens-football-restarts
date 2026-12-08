"""LinkedIn carousels, X cards and A4 one-pagers in the Restarts look, rendered with Playwright.

Usage: python scripts/social.py <out_dir> [site_url]
"""

import json
import math
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from build_pages import ROOT, fonts_css, sb_logo

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "social")
SITE = sys.argv[2] if len(sys.argv) > 2 else "kumarran.dev/womens-football-restarts"
G = json.loads((ROOT / "out/goalkicks.json").read_text())
C = json.loads((ROOT / "out/corners.json").read_text())
Z = {z["zone"]: z for z in C["zones"]}

PAPER, INK, MUTE, BLUE, PINK, YELLOW = "#f4f2ec", "#1b1b1f", "#5b5a61", "#0b6fb8", "#ff4fa3", "#ffe14a"
LOGO = sb_logo()
pct = lambda v: f"{round(v * 100)}%"
one = lambda v: f"{v * 100:.1f}"
gain = lambda a, b: f"+{(round(a * 1000) - round(b * 1000)) / 10:.1f}"

CSS = (
    fonts_css()
    + f"""
*{{box-sizing:border-box;margin:0}}
body{{background:#777;font-family:Schibsted,sans-serif;color:{INK}}}
section{{position:relative;overflow:hidden;background:{PAPER};break-after:page;display:flex;flex-direction:column}}
section::after{{content:"";position:absolute;inset:0;pointer-events:none;opacity:.35;mix-blend-mode:multiply;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 .1  0 0 0 0 .1  0 0 0 0 .12  0 0 0 .22 0'/></filter><rect width='180' height='180' filter='url(%23n)'/></svg>")}}
.s{{width:1080px;height:1350px;padding:64px 84px 0}}
.mast{{display:flex;justify-content:space-between;align-items:baseline;border-bottom:4px double {INK};padding-bottom:12px;font-size:26px}}
.logo{{font:900 34px/1 Anybody;font-stretch:150%}}.logo i{{font-style:normal;color:{PINK}}}
h1{{font:900 150px/.9 Anybody;font-stretch:118%;letter-spacing:-.035em;color:{BLUE};text-shadow:.045em .03em 0 {PINK};margin:56px 0 26px}}
h2{{font:900 92px/.92 Anybody;font-stretch:72%;text-transform:uppercase;margin:52px 0 22px}}
.deck{{font-size:38px;line-height:1.35;max-width:24em}}
.body{{font-size:34px;line-height:1.4;color:{INK};max-width:26em}}
.fig{{flex:1;display:flex;flex-direction:column;justify-content:center;padding:24px 0}}
.sb{{display:flex;align-items:center;gap:14px}}
.foot{{height:96px;border-top:2px solid {INK};display:flex;align-items:center;justify-content:space-between;font-size:24px;color:{MUTE}}}
.marker{{font-family:"Permanent Marker";color:{BLUE}}}
.stk{{display:flex;flex-wrap:wrap;gap:26px}}
.sticker{{background:{YELLOW};border-radius:22px;padding:22px 28px 26px;box-shadow:0 14px 30px -14px rgba(0,0,0,.4);transform:rotate(-2.5deg);max-width:440px}}
.sticker.w{{background:#fff;transform:rotate(2deg)}}
.sticker b{{display:block;font:900 150px/.95 Anybody;font-stretch:62%}}
.pair .sticker{{max-width:470px;padding:30px 36px 34px}}.pair .sticker b{{font-size:220px}}.pair .sticker span{{font-size:36px}}
.sticker span{{display:block;font-size:30px;line-height:1.3;margin-top:8px}}
.tips{{display:grid;gap:30px}}.tips div{{border-top:5px solid {BLUE};padding-top:16px}}
.tips b{{display:block;font:900 46px/1.02 Anybody;font-stretch:80%;margin-bottom:8px}}.tips span{{font-size:30px;line-height:1.35}}
.cta{{background:{INK};color:{PAPER};margin:auto -84px 0;padding:44px 84px 40px}}
.cta h3{{font:900 76px/1 Anybody;letter-spacing:-.02em}}.cta h3 span{{color:{PINK}}}
.cta p{{font-size:28px;margin-top:14px;line-height:1.45}}
.key{{display:flex;gap:34px;font-size:28px;color:{MUTE};margin-bottom:16px}}.key i{{display:inline-block;width:24px;height:24px;border-radius:50%;margin-right:12px;vertical-align:-3px}}
"""
)


def svg(w, h, body):
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" font-family="Schibsted">{body}</svg>'


def text(x, y, s, size, fill=INK, anchor="start", weight=400, family="Schibsted", halo=PAPER):
    st = (
        f' style="paint-order:stroke;stroke:{halo};stroke-width:{max(5, size / 4):.0f}px;stroke-linejoin:round"'
        if halo
        else ""
    )
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" font-family="{family}"{st}>{s}</text>'


def pitch(w, labels=True):
    """Kicking team's goal on the left. Short pass in blue, long ball in pink."""
    h = round(w * 68 / 105)
    m = w / 105

    def rect(x0, y0, x1, y1, extra=""):
        return f'<rect x="{x0 * m:.1f}" y="{y0 * m:.1f}" width="{(x1 - x0) * m:.1f}" height="{(y1 - y0) * m:.1f}" {extra}/>'

    s = (
        f'<defs><pattern id="ht" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r="2" fill="{BLUE}" opacity=".55"/></pattern>'
        f'<pattern id="hp" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="4" cy="4" r="2.8" fill="{PINK}"/></pattern>'
        f'<marker id="ab" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="{BLUE}"/></marker>'
        f'<marker id="ap" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="{PINK}"/></marker></defs>'
    )
    s += rect(70, 0, 105, 68, 'fill="url(#ht)"')
    s += (
        f'<g fill="none" stroke="{BLUE}" stroke-width="2.5">'
        + rect(0, 0, 105, 68)
        + rect(0, 13.84, 16.5, 54.16)
        + rect(0, 24.84, 5.5, 43.16)
    )
    s += rect(88.5, 13.84, 105, 54.16) + rect(99.5, 24.84, 105, 43.16)
    s += f'<line x1="{52.5 * m}" x2="{52.5 * m}" y1="0" y2="{h}"/><circle cx="{52.5 * m}" cy="{34 * m}" r="{9.15 * m}"/></g>'
    K, S, L = (5.5, 30), (15, 51), (50, 24)
    s += f'<circle cx="{L[0] * m}" cy="{L[1] * m}" r="{7 * m}" fill="url(#hp)" style="mix-blend-mode:multiply"/>'
    s += (
        f'<path d="M{K[0] * m} {K[1] * m} Q{24 * m} {2 * m} {(L[0] - 2.5) * m} {(L[1] - 1) * m}" fill="none" stroke="{PINK}" stroke-width="{max(3, m * 0.55):.1f}" '
        f'stroke-dasharray="1 {m * 1.6:.1f}" stroke-linecap="round" marker-end="url(#ap)"/>'
    )
    s += f'<path d="M{K[0] * m} {K[1] * m} L{(S[0] - 0.9) * m} {(S[1] - 1.5) * m}" stroke="{BLUE}" stroke-width="{max(4, m * 0.7):.1f}" stroke-linecap="round" marker-end="url(#ab)"/>'
    s += f'<circle cx="{K[0] * m}" cy="{K[1] * m}" r="{max(6, m * 0.9):.1f}" fill="{INK}"/>'
    if labels:
        f = round(m * 2.6)
        sh, lg = G["by_type"]["short"], G["by_type"]["long"]
        mk = lambda x, y, lines, a="start": "".join(
            text(x * m, y * m + i * f * 1.15, t, f, INK, a, family="Permanent Marker") for i, t in enumerate(lines)
        )
        s += mk(17.5, 57, [f"short: {pct(sh['reach_teammate'])}", "find a teammate"])
        s += mk(
            58, 33, ["long: lands", f"~{round(G['domestic_median_landing_m'])} m out, won {pct(lg['reach_teammate'])}"]
        )
        s += mk(87.5, 7, ["final third"], "middle")
    return svg(w, h, s)


BOX = [
    ("Near post", 18, 36, 0, 6, "Near post"),
    ("Six-yard box, central", 36, 44, 0, 6, "Six-yard box"),
    ("Far post", 44, 62, 0, 6, "Far post"),
    ("Near side, edge of six-yard box", 18, 36, 6, 18, "Near side"),
    ("Penalty spot area", 36, 44, 6, 18, "Penalty spot"),
    ("Far side of the box", 44, 62, 6, 18, "Far side"),
]


def box(w, notes=True):
    """Penalty area from above, goal at the top; halftone dot size = expected goals per 100 corners."""
    y0, y1, top = (-2, 82, 22) if notes else (6, 74, 22)
    h = round(w * 30 / 64)
    X = lambda y: (y - y0) / (y1 - y0) * w
    Y = lambda d: (
        top
        + (h - top) * (d / 6 * 0.34 if d <= 6 else 0.34 + (d - 6) / 12 * 0.46 if d <= 18 else 0.8 + (d - 18) / 10 * 0.2)
    )
    vals = [Z[z[0]]["xg100"] for z in BOX]
    lo, hi = min(vals), max(vals)
    k = w / 900
    big, fs = round(58 * k), round(19 * k)
    s = "<defs>" + "".join(
        f'<pattern id="z{i}" width="{10 * k:.1f}" height="{10 * k:.1f}" patternUnits="userSpaceOnUse"><circle cx="{5 * k:.1f}" cy="{5 * k:.1f}" r="{(1.4 + 3.6 * (Z[z[0]]["xg100"] - lo) / (hi - lo)) * k:.2f}" fill="{PINK}"/></pattern>'
        for i, z in enumerate(BOX)
    )
    s += f'<marker id="ar" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="{BLUE}"/></marker></defs>'
    for i, (z, a, b, d1, d2, _) in enumerate(BOX):
        s += f'<rect x="{X(a) + 3:.1f}" y="{Y(d1) + 3:.1f}" width="{X(b) - X(a) - 6:.1f}" height="{Y(d2) - Y(d1) - 6:.1f}" rx="8" fill="url(#z{i})" style="mix-blend-mode:multiply"/>'
    s += f'<g fill="none" stroke="{BLUE}" stroke-width="{2.5 * k:.1f}"><path d="M0 {top} H{w}"/><rect x="{X(18):.1f}" y="{top}" width="{X(62) - X(18):.1f}" height="{Y(18) - top:.1f}"/>'
    s += f'<rect x="{X(30):.1f}" y="{top}" width="{X(50) - X(30):.1f}" height="{Y(6) - top:.1f}"/>'
    arc = " ".join(
        f"{X(40 + 10 * math.sin(math.radians(a))):.1f},{Y(12 + 10 * math.cos(math.radians(a))):.1f}"
        for a in range(-53, 54, 3)
    )
    s += f'<polyline points="{arc}"/></g><rect x="{X(36.34):.1f}" y="3" width="{X(43.66) - X(36.34):.1f}" height="{top - 3}" fill="none" stroke="{INK}" stroke-width="{4 * k:.1f}"/>'
    s += f'<path d="M3 {top + 3} Q{X(26):.1f} {Y(1):.1f} {X(39):.1f} {Y(10):.1f}" fill="none" stroke="{PINK}" stroke-width="{4 * k:.1f}" stroke-dasharray="1 {11 * k:.1f}" stroke-linecap="round"/>'
    for z, a, b, d1, d2, name in BOX:
        mx = (X(a) + X(b)) / 2
        s += text(mx, Y(d1) + fs + 10 * k, name, fs, weight=700, anchor="middle")
        s += text(
            mx,
            (Y(d1) + Y(d2)) / 2 + big * 0.38 + 4 * k,
            f"{Z[z]['xg100']:.1f}",
            big,
            weight=900,
            family="Anybody",
            anchor="middle",
        )
        s += text(mx, Y(d2) - 11 * k, pct(Z[z]["share"]), fs - 1, anchor="middle")
    if notes:
        mk = lambda x, y, t, a="start": (
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" font-family="Permanent Marker" font-size="{round(26 * k)}" fill="{BLUE}" transform="rotate(-3 {x:.1f} {y:.1f})">{t}</text>'
        )
        arrow = lambda d: (
            f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-width="{2.5 * k:.1f}" marker-end="url(#ar)"/>'
        )
        s += mk(X(64.5), Y(4), "keeper's zone") + arrow(
            f"M{X(64.2):.1f} {Y(3.2):.1f} Q{X(56):.1f} {Y(-2):.1f} {X(42.6):.1f} {Y(2.2):.1f}"
        )
        s += mk(X(64.5), Y(14), "sweet spot") + arrow(
            f"M{X(64.2):.1f} {Y(13.4):.1f} Q{X(55):.1f} {Y(17.5):.1f} {X(44.6):.1f} {Y(13):.1f}"
        )
        s += mk(X(8.5), Y(10), "traffic jam", "middle") + arrow(
            f"M{X(10):.1f} {Y(7.6):.1f} Q{X(13):.1f} {Y(3):.1f} {X(19.5):.1f} {Y(3):.1f}"
        )
    return svg(w, h, s)


def dumbbells(rows, w=912, lo=0.15, hi=0.45):
    """rows: (label, sub, long_rate, short_rate, note)."""
    lw, rw, R = 250, 250, 170
    x = lambda v: lw + (v - lo) / (hi - lo) * (w - lw - rw)
    s = "".join(
        f'<line x1="{x(t / 100):.1f}" x2="{x(t / 100):.1f}" y1="44" y2="{50 + R * len(rows) - 50}" stroke="{INK}" stroke-opacity=".12"/>'
        + text(x(t / 100), 32, t, 24, MUTE, "middle", halo=None)
        for t in range(round(lo * 100), round(hi * 100) + 1, 5)
    )
    for i, (lab, sub, b, a, note) in enumerate(rows):
        cy = 110 + i * R
        s += text(0, cy, lab, 36, weight=700, halo=None) + text(0, cy + 38, sub, 26, MUTE, halo=None)
        s += f'<line x1="{x(b):.1f}" x2="{x(a):.1f}" y1="{cy - 12}" y2="{cy - 12}" stroke="{INK}" stroke-opacity=".35" stroke-width="6" stroke-linecap="round"/>'
        s += f'<circle cx="{x(b):.1f}" cy="{cy - 12}" r="17" fill="{PINK}"/><circle cx="{x(a):.1f}" cy="{cy - 12}" r="17" fill="{BLUE}" style="mix-blend-mode:multiply"/>'
        s += text(x(b) - 8, cy + 36, one(b), 28, anchor="end", halo=None) + text(
            x(a) + 8, cy + 36, one(a), 28, halo=None
        )
        s += text(w, cy, gain(a, b), 60, anchor="end", weight=900, family="Anybody", halo=None) + text(
            w, cy + 38, note, 24, MUTE, "end", halo=None
        )
    return svg(w, 60 + R * len(rows), s)


def hbar(rows, w=912, mx=1.0, label_w=300, h=60):
    """rows: (label, [(value, colour)...], total_label)."""
    s, y = "", 0
    for lab, parts, tot in rows:
        s += text(0, y + h * 0.65, lab, 32, halo=None)
        x0 = label_w
        for v, c in parts:
            bw = v / mx * (w - label_w - 130)
            s += f'<rect x="{x0:.1f}" y="{y}" width="{max(bw - 3, 1):.1f}" height="{h}" rx="6" fill="{c}"/>'
            x0 += bw
        s += text(x0 + 14, y + h * 0.72, tot, 44, weight=900, family="Anybody", halo=None)
        y += h + 26
    return svg(w, y, s)


def scatter(w, h, ka, kb, lo, hi, step, fmt, r, every=1):
    m = dict(l=78, r=16, t=16, b=56)
    X = lambda v: m["l"] + (min(max(v, lo), hi) - lo) / (hi - lo) * (w - m["l"] - m["r"])
    Y = lambda v: h - m["b"] - (min(max(v, lo), hi) - lo) / (hi - lo) * (h - m["t"] - m["b"])
    s, v, i = "", lo, 0
    while v <= hi + 1e-9:
        s += f'<line x1="{m["l"]}" x2="{w - m["r"]}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{INK}" stroke-opacity=".12"/>'
        if i % every == 0:
            s += text(m["l"] - 10, Y(v) + 8, fmt(v), 22, MUTE, "end", halo=None) + text(
                X(v), h - m["b"] + 34, fmt(v), 22, MUTE, "middle", halo=None
            )
        v, i = v + step, i + 1
    s += f'<line x1="{X(lo):.1f}" y1="{Y(lo):.1f}" x2="{X(hi):.1f}" y2="{Y(hi):.1f}" stroke="{INK}" stroke-opacity=".4" stroke-dasharray="6 6" stroke-width="2"/>'
    s += "".join(
        f'<circle cx="{X(p[ka]):.1f}" cy="{Y(p[kb]):.1f}" r="9" fill="{BLUE}" fill-opacity=".8"/>'
        for p in C["reliability"]["example"]
    )
    s += text(m["l"] + 14, m["t"] + 50, f"{r:.2f}", 54, weight=900, family="Anybody", halo=None)
    return svg(w, h, s)


def mast(issue):
    return f'<div class="mast"><span class="logo">RESTARTS<i>.</i></span><span>{issue} · Kumarran Mahesh</span></div>'


def foot(i, n):
    return f'<div class="foot"><span class="sb"><img src="{LOGO}" width="44" height="51" alt="">StatsBomb free data · 771 matches · 2023/24</span><span>{i}/{n}</span></div>'


def slide(issue, i, n, title, body, fig):
    return f'<section class="s">{mast(issue)}<h2>{title}</h2>{f"<p class=body>{body}</p>" if body else ""}<div class="fig">{fig}</div>{foot(i, n)}</section>'


def cover(issue, title, deck, fig, n):
    return f'<section class="s">{mast(issue)}<h1>{title}</h1><p class="deck">{deck}</p><div class="fig">{fig}</div>{foot(1, n)}</section>'


def ending(issue, n, tips, link_line):
    t = "".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in tips)
    return (
        f'<section class="s">{mast(issue)}<h2>If I were the coach</h2><div class="tips">{t}</div>'
        f'<div class="cta"><h3>Want this for <span>your</span> team?</h3><p>{link_line}<br>kumarranatwork@gmail.com · linkedin.com/in/kumarranmahesh</p></div></section>'
    )


def big_pair(a, b):
    return (
        f'<div class="stk pair"><div class="sticker"><b>{a[0]}</b><span>{a[1]}</span></div>'
        f'<div class="sticker w" style="margin-top:60px"><b>{b[0]}</b><span>{b[1]}</span></div></div>'
    )


def key(items):
    return '<div class="key">' + "".join(f'<span><i style="background:{c}"></i>{n}</span>' for n, c in items) + "</div>"


def gk_slides():
    sh, lg, W, T, Pr = (
        G["by_type"]["short"],
        G["by_type"]["long"],
        G["within_team"]["final_third"],
        G["tiers"],
        G["press"],
    )
    n, iss = 8, "no. 1, goal kicks"
    lanes = [("Five women's leagues", G["domestic_median_landing_m"], lg["reach_teammate"])] + [
        (e["tournament"], e["median_landing_m"], e["won_first"])
        for e in sorted(G["euros"], key=lambda e: e["median_landing_m"])
    ]
    strips = "".join(
        f'<div style="margin:22px 0"><div style="display:flex;justify-content:space-between;font-size:30px"><b>{name}</b><span style="color:{MUTE}">won {pct(won)}</span></div>'
        f'<div style="position:relative;height:70px;margin-top:10px;border:3px solid {BLUE};border-radius:6px"><i style="position:absolute;left:50%;top:0;bottom:0;border-left:3px solid {BLUE}"></i>'
        f'<i style="position:absolute;left:calc({m / 105 * 100}% - 22px);top:10px;width:44px;height:44px;border-radius:50%;background:{PINK};box-shadow:0 0 0 10px rgba(255,79,163,.25)"></i>'
        f'<b style="position:absolute;left:calc({m / 105 * 100}% + 36px);top:12px;font:900 40px/1 Anybody;font-stretch:75%">{m:.0f} m</b></div></div>'
        for name, m, won in lanes
    )
    strips += f'<div style="display:flex;justify-content:space-between;font-size:24px;color:{MUTE}"><span>own goal line</span><span>halfway</span><span>105 m</span></div>'
    tier_rows = [
        ("All teams", f"{W['teams']} teams", W["rate_b"], W["rate_a"], f"{W['better']} of {W['teams']} better short")
    ] + [
        (
            f"{k.title()} third",
            "of the table",
            T[k]["rate_b"],
            T[k]["rate_a"],
            f"{T[k]['better']} of {T[k]['teams']} better short",
        )
        for k in ("top", "middle", "bottom")
    ]
    press_rows = [
        (
            "High press",
            "half of matches",
            Pr["high"]["rate_b"],
            Pr["high"]["rate_a"],
            f"{Pr['high']['better']} of {Pr['high']['teams']} better short",
        ),
        (
            "Lower press",
            "the other half",
            Pr["low"]["rate_b"],
            Pr["low"]["rate_a"],
            f"{Pr['low']['better']} of {Pr['low']['teams']} better short",
        ),
    ]
    lk = key([("after long kicks", PINK), ("after short kicks", BLUE)])
    sa, la = sh["shot_against_30s"] * 100, lg["shot_against_30s"] * 100
    danger = hbar([("After short", [(sa, BLUE)], f"{sa:.1f}"), ("After long", [(la, PINK)], f"{la:.1f}")], mx=7, h=90)
    return [
        cover(
            iss,
            "Play it short.",
            f"{G['kicks']:,} goal kicks from five women's leagues. Here's what happened next.",
            pitch(912),
            n,
        ),
        slide(
            iss,
            2,
            n,
            "Long kicks were mostly lost",
            "Lost: the other team, or the touchline, got it before a teammate did.",
            big_pair(
                (f"{round((1 - lg['reach_teammate']) * 100)}%", "of long goal kicks"),
                (f"{round((1 - sh['reach_teammate']) * 100)}%", "of short ones"),
            ),
        ),
        slide(
            iss,
            3,
            n,
            "Long is a coin toss at halfway",
            f"Same coin toss at the men's Euro. It just lands {round(next(e for e in G['euros'] if e['tournament'].startswith('Men'))['median_landing_m']) - round(G['domestic_median_landing_m'])} m further up.",
            strips,
        ),
        slide(
            iss,
            4,
            n,
            f"Short got {W['better']} of {W['teams']} teams further",
            "Final third reached per 100 kicks, each team compared with itself.",
            lk + dumbbells(tier_rows),
        ),
        slide(iss, 5, n, "And didn't cost them", "Shots conceded within 30 seconds, per 100 goal kicks.", danger),
        slide(
            iss,
            6,
            n,
            "A high press shrinks the gain",
            f"Still ahead for {Pr['high']['better']} of {Pr['high']['teams']} teams.",
            lk + dumbbells(press_rows),
        ),
        f'<section class="s">{mast(iss)}<h2>Who goes long</h2><p class="body">Huelva went long {pct(next(r for r in G["table"] if "Huelva" in r["team"])["long_share"])} of the time. Wolfsburg, {pct(next(r for r in G["table"] if "Wolfsburg" in r["team"])["long_share"])}.</p>'
        f'<div class="fig">{hbar([(r["league"], [(r["long_share"], PINK)], pct(r["long_share"])) for r in sorted(G["leagues"], key=lambda r: -r["long_share"])], mx=0.65)}</div>{foot(7, n)}</section>',
        ending(
            iss,
            n,
            [
                ("Treat a long kick as a 50/50 at halfway.", "Put bodies where it lands."),
                ("Playing short is safer than it feels.", f"{sa:.1f} v {la:.1f} shots conceded per 100."),
                ("Keep one long kick for the press.", "That's where short gains least."),
            ],
            f"All 62 teams' numbers: {SITE}",
        ),
    ]


def corner_slides():
    n, iss = 8, "no. 2, corners"
    spot, near, six = Z["Penalty spot area"], Z["Near post"], Z["Six-yard box, central"]
    wz, ws, rel = C["within_zone"]["spot_vs_near"], C["within_short"], C["reliability"]
    lg = sorted(C["leagues"], key=lambda r: -(r["corners"] + r["free_kicks"] + r["penalties"]) / r["goals"])
    leagues = hbar(
        [
            (
                r["league"],
                [
                    (r["corners"] / r["goals"], BLUE),
                    (r["free_kicks"] / r["goals"], PINK),
                    (r["penalties"] / r["goals"], INK),
                ],
                pct((r["corners"] + r["free_kicks"] + r["penalties"]) / r["goals"]),
            )
            for r in lg
        ],
        mx=0.32,
    )
    short = hbar(
        [
            ("Direct", [(C["xg100_direct"], BLUE)], f"{C['xg100_direct']:.1f}"),
            ("Short", [(C["xg100_short"], PINK)], f"{C['xg100_short']:.1f}"),
        ],
        mx=5,
        h=90,
    )
    sc = (
        f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:40px"><div><b style="font:900 44px Anybody;font-stretch:80%">Habits repeat</b>'
        f'<p style="font-size:24px;color:{MUTE};margin:6px 0 10px">Share to near post or six-yard box</p>{scatter(436, 436, "crowded_a", "crowded_b", 0.1, 0.8, 0.1, lambda v: f"{round(v * 100)}%", rel["pattern_r"], every=2)}</div>'
        f'<div><b style="font:900 44px Anybody;font-stretch:80%">Results don\'t</b><p style="font-size:24px;color:{MUTE};margin:6px 0 10px">Expected goals per 100 corners</p>'
        f"{scatter(436, 436, 'xg_a', 'xg_b', 0, 10, 2, lambda v: f'{v:.0f}', rel['result_r'])}</div></div>"
        f'<p style="font-size:24px;color:{MUTE};margin-top:18px">Each dot is a team: one random half of its corners against the other half. 1 = perfect match, 0 = no link.</p>'
    )
    return [
        cover(
            iss,
            "Aim for the spot.",
            f"{C['corners']:,} corners from five women's leagues, sorted by where the first touch landed.",
            box(912)
            + '<div class="stk" style="margin-top:26px">'
            + "".join(
                f'<div class="sticker{" w" if i == 1 else ""}" style="flex:1;padding:14px 20px 16px"><b style="font-size:80px">{a}</b><span style="font-size:24px">{b}</span></div>'
                for i, (a, b) in enumerate(
                    [
                        (pct(C["set_piece_goals"] / C["goals"]), "of all goals came from set pieces"),
                        (f"1 in {round(C['corners_per_goal'])}", "corners ended in a goal"),
                        (pct(six["att_first"]), "of six-yard-box first touches went to an attacker"),
                    ]
                )
            )
            + "</div>",
            n,
        ),
        slide(
            iss,
            2,
            n,
            "A quarter of all goals",
            f"{C['set_piece_goals']} of {C['goals']:,} came from set pieces. Corners gave {C['corner_goals']}.",
            key([("corners", BLUE), ("free kicks", PINK), ("penalties", INK)]) + leagues,
        ),
        slide(
            iss,
            3,
            n,
            "Where it lands decides it",
            f"Expected goals per 100 corners. {spot['xg100']:.1f} means five or six goals from 100 corners like that.",
            box(912, notes=False),
        ),
        slide(
            iss,
            4,
            n,
            "The near post is a traffic jam",
            f"Share of first touches won by the attackers. Spot corners beat near-post ones for {wz['better']} of {wz['teams']} teams.",
            big_pair((pct(near["att_first"]), "at the near post"), (pct(spot["att_first"]), "around the penalty spot")),
        ),
        slide(
            iss,
            5,
            n,
            "The six-yard box is the keeper's",
            f"But when an attacker did win it: {C['six_yard_att_xg100']:.1f} expected goals per 100, the best of any zone.",
            big_pair(
                (pct(six["att_first"]), "of first touches won by an attacker"),
                (pct(C["six_yard_gk_first"]), "the keeper got there first"),
            ),
        ),
        slide(
            iss,
            6,
            n,
            "Short corners gave less",
            f"Expected goals per 100 corners. {ws['better']} of {ws['teams']} teams got more from their direct ones.",
            short,
        ),
        slide(
            iss,
            7,
            n,
            "Judge the delivery, not the goals",
            "Where corners land is a habit. One season of corner goals is mostly luck.",
            sc,
        ),
        ending(
            iss,
            n,
            [
                (
                    "Beat the first defender.",
                    f"Spot corners led to a shot {pct(spot['shot_rate'])} of the time. Near post, {pct(near['shot_rate'])}.",
                ),
                (
                    "Six-yard box? Plan for the keeper.",
                    f"Attackers won {pct(six['att_first'])} of first touches there.",
                ),
                ("Track deliveries, not goals.", "Goals come too slowly to judge a season by."),
            ],
            f"Every team's corner numbers: {SITE}",
        ),
    ]


def x_card(issue, title, stickers, graphic):
    st = "".join(
        f'<div class="sticker{" w" if i else ""}" style="max-width:300px;padding:16px 22px 18px"><b style="font-size:84px">{a}</b><span style="font-size:22px">{b}</span></div>'
        for i, (a, b) in enumerate(stickers)
    )
    return (
        f'<section style="width:1600px;height:900px;padding:48px 64px 40px">{mast(issue)}'
        f'<div style="display:grid;grid-template-columns:600px 1fr;gap:48px;align-items:center;flex:1">'
        f'<div><h1 style="font-size:112px;margin:0 0 30px">{title}</h1><div class="stk" style="gap:20px">{st}</div><p class="sb" style="margin-top:34px;font-size:22px;color:{MUTE}"><img src="{LOGO}" width="38" height="44" alt="">StatsBomb free data · {SITE}</p></div><div>{graphic}</div></div></section>'
    )


def one_pager(issue, title, deck, graphic, stickers, tips, method):
    st = "".join(
        f'<div class="sticker{" w" if i == 1 else ""}" style="padding:12px 16px 14px;border-radius:14px;flex:1"><b style="font-size:56px">{a}</b><span style="font-size:13px">{b}</span></div>'
        for i, (a, b) in enumerate(stickers)
    )
    t = "".join(
        f'<div style="border-top:3px solid {BLUE};padding-top:8px"><b style="display:block;font:900 19px/1.05 Anybody;font-stretch:80%;margin-bottom:4px">{a}</b><span style="font-size:13px;line-height:1.4">{b}</span></div>'
        for a, b in tips
    )
    return (
        f'<section style="width:794px;height:1123px;padding:40px 52px 34px;font-size:14px">'
        f'<div class="mast" style="font-size:13px;border-bottom-width:3px"><span class="logo" style="font-size:18px">RESTARTS<i>.</i></span><span>{issue} · Kumarran Mahesh</span></div>'
        f'<h1 style="font-size:76px;margin:26px 0 12px">{title}</h1><p style="font-size:17px;line-height:1.45;max-width:40em">{deck}</p>'
        f'<div style="margin:20px 0 4px">{graphic}</div><div class="stk" style="gap:14px;margin:6px 0 22px">{st}</div>'
        f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px">{t}</div>'
        f'<p style="font-size:11px;line-height:1.45;color:{MUTE};margin-top:18px">{method}</p>'
        f'<div style="margin-top:auto;border-top:2px solid {INK};padding-top:10px;display:flex;justify-content:space-between;font-size:12px">'
        f'<span class="sb" style="gap:8px"><img src="{LOGO}" width="22" height="25" alt="">kumarranatwork@gmail.com · linkedin.com/in/kumarranmahesh</span><b>{SITE}</b></div></section>'
    )


def render(name, sections, w, h, pdf=True, png=True):
    path = OUT / f"_{name}.html"
    path.write_text(
        f"<!DOCTYPE html><html><head><meta charset=utf-8><style>{CSS}@page{{size:{w}px {h}px;margin:0}}</style></head><body>{''.join(sections)}</body></html>"
    )
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME"))
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.goto(path.resolve().as_uri())
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(400)
        if png:
            for i, el in enumerate(pg.locator("body > section").all(), 1):
                el.screenshot(path=str(OUT / (f"{name}-{i:02d}.png" if len(sections) > 1 else f"{name}.png")))
        if pdf:
            pg.pdf(path=str(OUT / f"{name}.pdf"), width=f"{w}px", height=f"{h}px", print_background=True)
        b.close()
    path.unlink()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    sh, lg, W = G["by_type"]["short"], G["by_type"]["long"], G["within_team"]["final_third"]
    spot, near = Z["Penalty spot area"], Z["Near post"]
    lost = f"{round((1 - lg['reach_teammate']) * 100)}%"
    render("goal-kicks-carousel", gk_slides(), 1080, 1350)
    render("corners-carousel", corner_slides(), 1080, 1350)
    render(
        "goal-kicks-x",
        [
            x_card(
                "no. 1, goal kicks",
                "Play it short.",
                [
                    (lost, "of long goal kicks were lost"),
                    (f"{W['better']}/{W['teams']}", "teams got further going short"),
                ],
                pitch(830),
            )
        ],
        1600,
        900,
        pdf=False,
    )
    render(
        "corners-x",
        [
            x_card(
                "no. 2, corners",
                "Aim for the spot.",
                [
                    (f"{spot['xg100']:.1f}", "expected goals per 100 spot corners"),
                    (f"{near['xg100']:.1f}", "at the near post"),
                ],
                box(830),
            )
        ],
        1600,
        900,
        pdf=False,
    )
    render(
        "goal-kicks-one-pager",
        [
            one_pager(
                "no. 1, goal kicks",
                "Play it short.",
                f"I followed all {G['kicks']:,} goal kicks from the 2023/24 WSL, Liga F, Frauen-Bundesliga, Serie A and NWSL. Long ones were mostly lost. Short ones got teams up the pitch more often, and didn't cost them at the back.",
                pitch(690),
                [
                    (lost, "of long goal kicks were lost before a teammate touched the ball"),
                    (f"{W['better']} of {W['teams']}", "teams reached the final third more often going short"),
                    (
                        f"{sh['shot_against_30s'] * 100:.1f} v {lg['shot_against_30s'] * 100:.1f}",
                        "shots conceded per 100 kicks, short v long",
                    ),
                ],
                [
                    (
                        "Long is a 50/50 at halfway.",
                        f"Won {pct(lg['reach_teammate'])} of the time, about {round(G['domestic_median_landing_m'])} m out. Plan for the second ball.",
                    ),
                    ("Short is safer than it feels.", "On average no tier of team conceded more after playing short."),
                    (
                        "Keep a long kick for the press.",
                        "Against high-pressing teams the gain from short more than halved.",
                    ),
                ],
                "Long = 32 m or more. Final third = the kicking team did anything in the attacking third before losing the ball. Teams compared with themselves. Data: StatsBomb free event data, 771 matches.",
            )
        ],
        794,
        1123,
        png=False,
    )
    render(
        "corners-one-pager",
        [
            one_pager(
                "no. 2, corners",
                "Aim for the spot.",
                f"{C['corners']:,} corners from the same five leagues, sorted by where the first touch landed. Get it to the penalty spot and a corner was worth two-thirds more than one met at the near post.",
                box(690),
                [
                    (pct(C["set_piece_goals"] / C["goals"]), "of all goals came from set pieces"),
                    (f"1 in {round(C['corners_per_goal'])}", "corners ended in a goal"),
                    (pct(Z["Six-yard box, central"]["att_first"]), "of six-yard-box first touches went to an attacker"),
                ],
                [
                    (
                        "Beat the first defender.",
                        f"{C['within_zone']['spot_vs_near']['better']} of {C['within_zone']['spot_vs_near']['teams']} teams got more from their own spot corners.",
                    ),
                    (
                        "Short corners gave less.",
                        f"{C['xg100_short']:.1f} expected goals per 100 against {C['xg100_direct']:.1f} direct.",
                    ),
                    (
                        "Judge delivery, not goals.",
                        f"Where corners land repeats ({C['reliability']['pattern_r']:.2f}); chances made barely do ({C['reliability']['result_r']:.2f}).",
                    ),
                ],
                "Big number = expected goals per 100 corners first touched there (5.6 = five or six goals from 100 such corners); small = share of corners. A corner's value counts the attacking team's shots in the same attack within 20 s. Data: StatsBomb free event data, 771 matches.",
            )
        ],
        794,
        1123,
        png=False,
    )
    print(sorted(p.name for p in OUT.iterdir()))

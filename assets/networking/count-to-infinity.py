#!/usr/bin/env python3
"""count-to-infinity — three RIP routers, one lost link, and the loop that lasts fourteen rounds.

Used in Networking/Routing & the Network Layer/Interior Gateway Protocols.md
("Distance Vector: Routing by Rumour"). Writes, next to this file:
    count-to-infinity.svg              animated (embedded in the note)
    count-to-infinity.interactive.svg  interactive (the website)
    count-to-infinity.yaml             sidecar

The rounds are not typed in: the generator simulates RIP on the line
A — B — C with VLAN 30 behind C (synchronous rounds, no split horizon, an update
from the current next hop is always accepted, another neighbour only if
strictly better, infinity = 16) and asserts the rows of the note's table,
including the loop A->B, B->A that opens in round 1 and the 16s of round 14.
The chart is drawn to scale: one column per round, one unit per hop.

    python3 assets/networking/count-to-infinity.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "count-to-infinity"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
INF = 16
NBR = {"A": ["B"], "B": ["C", "A"], "C": ["B"]}


def simulate():
    dist = {"A": 3, "B": 2, "C": 1}
    nh = {"A": "B", "B": "C", "C": "direct"}
    states = [("before", dict(dist), dict(nh))]
    dist["C"], nh["C"] = INF, None                       # C loses its link to VLAN 30
    states.append(("link down", dict(dist), dict(nh)))
    r = 0
    while True:
        r += 1
        prev = dict(dist)
        for x in "ABC":
            if nh[x] == "direct":
                continue
            order = sorted(NBR[x], key=lambda n: n != nh[x])     # hear the current next hop first
            for n in order:
                cand = min(INF, prev[n] + 1)
                if n == nh[x]:
                    dist[x] = cand
                elif cand < dist[x]:
                    dist[x], nh[x] = cand, n
            if dist[x] >= INF:
                dist[x], nh[x] = INF, None
        states.append((f"round {r}", dict(dist), dict(nh)))
        if all(v == INF for v in dist.values()):
            return states


STATES = simulate()
ROW = {s[0]: (tuple(s[1][x] for x in "ABC"), tuple(s[2][x] for x in "ABC")) for s in STATES}
assert ROW["round 1"] == ((3, 4, 3), ("B", "A", "B"))
assert ROW["round 2"][0] == (5, 4, 5) and ROW["round 3"][0] == (5, 6, 5)
assert ROW["round 13"] == ((15, 16, 15), ("B", None, "B"))
assert ROW["round 14"][0] == (16, 16, 16) and STATES[-1][0] == "round 14"
LOOP = [s[0] for s in STATES if s[2]["A"] == "B" and s[2]["B"] == "A"]
assert LOOP[0] == "round 1" and LOOP[-1] == "round 12"          # the loop, rounds 1 to 12
MINUTES = 14 * 30 / 60                                           # RIP updates every 30 s

# ---- geometry ------------------------------------------------------------------------
RX = {"A": 120, "B": 290, "C": 460}
VX = 620
TY0, TY1 = 92, 150
CX0, CX1 = 96, 660
CY0, CY1 = 250, 410                   # chart: y for 16 at CY0, 0 at CY1
N = len(STATES)


def sx(i):
    return CX0 + (CX1 - CX0) * i / (N - 1)


def sy(v):
    return CY1 - (CY1 - CY0) * v / INF


CSS = """
    .rtr     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .net     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .link    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .loop    { stroke: $ACC; stroke-width: 1.75; fill: none; }
    .loop-h  { fill: $ACC; }
    .x-mark  { stroke: $ACC; stroke-width: 2.25; stroke-linecap: round; fill: none; }
    .r-n     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 600; }
    .dist    { fill: var(--c2r-text, #E6E8EE); font-size: 20px; font-weight: 600; }
    .dist-a  { fill: $ACC; font-size: 20px; font-weight: 600; }
    .via     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .state   { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .grid    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .inf     { stroke: $ACC; stroke-width: 1; stroke-dasharray: 4 3; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ax-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .lA      { stroke: var(--c2r-text, #E6E8EE); stroke-width: 1.75; fill: none; }
    .lB      { stroke: $ACC; stroke-width: 2; fill: none; }
    .lC      { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.5; stroke-dasharray: 4 3; fill: none; }
    .mark    { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1; }
    .loopband{ fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.07; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .stv     { opacity: 0; }
    .stv-rest{ opacity: 1; }"""

TITLE = "Count-to-infinity: three RIP routers, one lost link, and a loop that lasts fourteen rounds"
DESC = ("Three RIP routers in a line, A, B and C, with VLAN 30 attached to C. Before the failure A is 3 hops from "
        "VLAN 30, B is 2 and C is 1. C loses its link and marks the network 16, unreachable. In round 1, B's old "
        "advertisement of 2 reaches C, which believes it and installs 3 via B, while B, hearing 16 from C and 3 from "
        "A, installs 4 via A: A and B now point at each other, a routing loop. Every round the numbers climb, two at "
        "a time: 5, 4, 5; 5, 6, 5; and so on. In round 13 B reaches 16; in round 14 all three reach 16 and the "
        "network is finally declared unreachable — fourteen rounds, about seven minutes at RIP's 30-second update "
        "timer, during which packets for VLAN 30 loop between A and B until their TTL expires.")

T = 20.0
PH = [(0.4, 2.4), (2.4, 4.4), (4.4, 7.4), (7.4, 16.0), (16.0, 19.6)]
# state windows: before, link down, round 1, rounds 2-13 (evenly), round 14
_starts = [0.0, 2.4, 4.4] + [7.4 + i * (8.6 / 12) for i in range(12)] + [16.0]
WIN = [(_starts[i], _starts[i + 1] if i + 1 < N else T - 0.35) for i in range(N)]
REST = 2                              # the resting frame shows round 1: the loop has just formed


def stv(tl, i):
    """Classes for something shown only while state i is current (and at rest if i == REST)."""
    rest = " stv-rest" if i == REST else ""
    if tl is None:
        return "" if i == REST else None
    t0, t1 = WIN[i]
    name = f"s{i}"
    if name not in tl._kf_done:
        eps = 0.01
        frames = [(0, "opacity: 0"), (max(t0 - eps, 0), "opacity: 0" if t0 > 0 else "opacity: 1"),
                  (t0, "opacity: 1"), (t1 - eps, "opacity: 1"), (t1, "opacity: 0"), (T, "opacity: 0")]
        if t0 == 0:
            frames = [(0, "opacity: 1"), (t1 - eps, "opacity: 1"), (t1, "opacity: 0"), (T - 0.36, "opacity: 0"), (T, "opacity: 1")]
        tl.keyframes(name, frames, ease="step-end")
        tl._kf_done.add(name)
    return f" stv{rest} anim {name}"


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    if tl is not None and not hasattr(tl, "_kf_done"):
        tl._kf_done = set()
    d.add('<text class="title" x="40" y="42">Count-to-infinity '
          '<tspan class="sub" dx="8">RIP, three routers in a line, one link lost</tspan></text>')
    # topology
    cy = (TY0 + TY1) / 2
    for a, b in (("A", "B"), ("B", "C")):
        d.add(f'<line class="link" x1="{RX[a] + 50}" y1="{cy}" x2="{RX[b] - 50}" y2="{cy}"/>')
    d.add(f'<line class="link" x1="{RX["C"] + 50}" y1="{cy}" x2="{VX - 56}" y2="{cy}"/>')
    d.add(f'<path class="x-mark" d="{x_mark((RX["C"] + 50 + VX - 56) / 2, cy, 7)}"/>')
    d.add(f'<rect class="net" x="{VX - 55.5}" y="{TY0 + 8.5}" width="111" height="{TY1 - TY0 - 17}" rx="6"/>')
    d.text(VX, cy - 2, "VLAN 30", "r-n", "middle")
    d.text(VX, cy + 13, "10.10.30.0/24", "via mono", "middle")
    for x in "ABC":
        d.add(f'<g id="{d.p}r-{x}">')
        d.add(f'<rect class="rtr hl" x="{RX[x] - 49.5}" y="{TY0 + .5}" width="99" height="{TY1 - TY0 - 1}" rx="6"/>', 4)
        d.add(f'<text class="r-n" x="{RX[x] - 38}" y="{TY0 + 17}">{x}</text>', 4)
        d.add('</g>')
    # per-state numbers and next hops
    for i, (name, dist, nh) in enumerate(STATES):
        k = stv(tl, i)
        if k is None:
            continue
        d.add(f'<g class="{k.strip()}">' if k.strip() else "<g>")
        for x in "ABC":
            v = dist[x]
            d.add(f'<text class="{"dist-a" if v >= INF else "dist"} mono" x="{RX[x] + 6}" y="{TY0 + 36}" '
                  f'text-anchor="middle">{v}</text>', 4)
            via = {"direct": "direct", None: "unreachable"}.get(nh[x], f"via {nh[x]}")
            d.add(f'<text class="via" x="{RX[x]}" y="{TY0 + 51}" text-anchor="middle">{via}</text>', 4)
        d.add(f'<text class="state" x="40" y="{TY1 + 30}">{name}</text>', 4)
        if nh["A"] == "B" and nh["B"] == "A":
            y = TY1 + 16
            d.add(f'<path class="loop" d="M{RX["A"] + 20} {TY1 + 2} C{RX["A"] + 40} {y + 12} {RX["B"] - 40} {y + 12} {RX["B"] - 20} {TY1 + 4}"/>', 4)
            d.add(f'<path class="loop-h" d="M{RX["B"] - 20} {TY1 + 2} l-8 5 l7 3 z"/>', 4)
            d.add(f'<path class="loop" d="M{RX["B"] - 12} {TY1 + 2} C{RX["B"] - 30} {y + 24} {RX["A"] + 30} {y + 24} {RX["A"] + 12} {TY1 + 4}"/>', 4)
            d.add(f'<path class="loop-h" d="M{RX["A"] + 12} {TY1 + 2} l8 5 l-7 3 z"/>', 4)
            d.add(f'<text class="ax-a" x="{(RX["A"] + RX["B"]) / 2}" y="{TY1 + 50}" text-anchor="middle">'
                  f'loop: A → B → A</text>', 4)
        # the marker on the chart
        d.add(f'<line class="mark" x1="{sx(i):.1f}" y1="{CY0 - 8}" x2="{sx(i):.1f}" y2="{CY1}"/>', 4)
        d.add('</g>')
    # the chart, to scale
    loop_i = [i for i, s in enumerate(STATES) if s[0] in LOOP]
    d.add(f'<rect class="loopband" x="{sx(loop_i[0]):.1f}" y="{CY0}" width="{sx(loop_i[-1]) - sx(loop_i[0]):.1f}" '
          f'height="{CY1 - CY0}"/>')
    for v in (0, 4, 8, 12):
        d.add(f'<line class="grid" x1="{CX0}" y1="{sy(v):.1f}" x2="{CX1}" y2="{sy(v):.1f}"/>')
        d.text(CX0 - 8, sy(v) + 4, str(v), "ax mono", "end")
    d.add(f'<line class="inf" x1="{CX0}" y1="{sy(INF):.1f}" x2="{CX1}" y2="{sy(INF):.1f}"/>')
    d.text(CX0 - 8, sy(INF) + 4, "16", "ax-a mono", "end")
    d.text(CX1, sy(INF) - 6, "16 = unreachable", "ax-a", "end")
    for key, cls in (("A", "lA"), ("B", "lB"), ("C", "lC")):
        pts = []
        for i, (_, dist, _) in enumerate(STATES):
            x, y = sx(i), sy(dist[key])
            if pts:
                pts.append(f"H{x:.1f}")
            pts.append(("M" if not pts else "V") + (f"{x:.1f} {y:.1f}" if not pts else f"{y:.1f}"))
        d.add(f'<path class="{cls}" d="{" ".join(pts)}"/>')
    for i, (name, *_ ) in enumerate(STATES):
        if name == "link down":
            d.text(sx(i) - 5, sy(INF) + 14, "C: link down", "ax", "end")
            continue
        lab = "before" if name == "before" else name.split()[1]
        if lab.isdigit() and int(lab) not in (1, 2, 4, 6, 8, 10, 12, 14):
            continue
        d.text(sx(i), CY1 + 16, lab, "ax mono", "end" if name == "before" else "middle")
    d.text(CX0 + 4, CY1 + 34, f"round · RIP updates every 30 s · 14 rounds ≈ {MINUTES:g} minutes", "ax")
    # legend
    lx = CX1 - 170
    for j, (key, cls) in enumerate((("A", "lA"), ("B", "lB"), ("C", "lC"))):
        x = lx + j * 60
        d.add(f'<line class="{cls}" x1="{x}" y1="{CY1 + 30}" x2="{x + 20}" y2="{CY1 + 30}"/>')
        d.text(x + 26, CY1 + 34, key, "ax")
    d.text(sx(loop_i[0]) + 6, CY0 + 30, "A and B point at each other", "ax-a")
    ry = CY1 + 64
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Nothing works it out; a ceiling stops it. </tspan>'
          f'For rounds 1 to 12 packets for VLAN 30</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">circle between A and B until their TTL expires, while the '
          f'numbers climb two at a time to 16.</text>')
    return ry + 20


def animated():
    tl = Timeline("cti-a-", T, PH)
    tl._kf_done = set()
    d = Doc(SLUG, "cti-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Before.", "A 3, B 2, C 1: every route points towards C."),
            2: ("Link down.", "C marks VLAN 30 unreachable: 16."),
            3: ("Round 1.", "C believes B's stale 2; B turns to A. A loop."),
            4: ("Rounds 2–13.", "The loop holds while the numbers climb by two."),
            5: ("Round 14.", "Everyone reaches 16. About seven minutes, gone.")},
           '<tspan class="st-b">round 1</tspan> the loop forms · <tspan class="st-b">round 14</tspan> '
           'the cap ends it, ≈ 7 minutes later')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "A": ("Router A", "3 hops before the failure", [
        ("learns", "only from B", "a distance, never a map", False),
        ("round 1", "3 via B", "B's number has not changed yet", False),
        ("then", "B + 1, every round", "trusts its next hop's number", True)]),
    "B": ("Router B", "2 hops before the failure", [
        ("round 1", "hears 16 from C", "and 3 from A", False),
        ("so", "4 via A", "A's 3 was learned from B itself", True),
        ("round 13", "16: unreachable", "the first to give up", False)]),
    "C": ("Router C", "attached to VLAN 30", [
        ("link down", "16", "it knows the truth", False),
        ("round 1", "3 via B", "B's stale advertisement arrives first", True),
        ("the fix", "split horizon, poisoning", "blunt it; neither removes it everywhere", False)]),
}


def interactive():
    p = "cti-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a router, or Tab to it, to see what it believed and why.")
    drawer(d, ct, ch, CARDS, RX)
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Routing & the Network Layer/Interior Gateway Protocols.md",
                 emphasis="the A-B loop and the band of rounds it lasts",
                 resting="round 1, the moment the loop forms, over the full to-scale chart",
                 a11y={"animated": {"title_id": "cti-a-title", "desc_id": "cti-a-desc"},
                       "interactive": {"title_id": "cti-i-title", "desc_id": "cti-i-desc",
                                       "fields": "the three routers, keyboard focusable"}},
                 facts={"source": "the note's three-router count-to-infinity table",
                        "model": ("synchronous RIP rounds, no split horizon; an update from the current next hop is "
                                  "always accepted, from another neighbour only if strictly better; infinity 16"),
                        "verified": ("The generator simulates the rounds and asserts the note's rows (rounds 1, 2, 3, "
                                     "13, 14), the next hops, and that the loop lasts from round 1 to round 12.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

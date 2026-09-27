#!/usr/bin/env python3
"""cwnd-phases — the congestion window over thirty-four round trips, and the two prices of loss.

Used in Networking/Transport Layer & Sockets/TCP Reliability & Congestion Control.md
("How the Congestion Window Moves"). Writes, next to this file:
    cwnd-phases.svg              animated (embedded in the note)
    cwnd-phases.interactive.svg  interactive (the website)
    cwnd-phases.yaml             sidecar

The trace is not drawn by hand: the generator runs the note's four rules on a
simplified Reno sender, one step per round trip, in segments — slow start
doubles the window up to ssthresh; congestion avoidance adds one; three
duplicate ACKs halve it (ssthresh = cwnd / 2, cwnd = ssthresh); a timeout sets
ssthresh = cwnd / 2 and collapses cwnd to one, so slow start begins again. It
asserts the doubling, the halving (40 -> 20), the collapse (28 -> 1) and the
restart capping at the new threshold (8 -> 14, not 16). Drawn to scale: one
column per round trip, one unit per segment.

    python3 assets/networking/cwnd-phases.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "cwnd-phases"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

N_RTT = 34
SSTHRESH0 = 32
EVENTS = {13: "dupack", 21: "timeout"}


def simulate():
    cwnd, ss = 1, SSTHRESH0
    pts, thr, log = [], [], []
    for r in range(N_RTT):
        pts.append((r, cwnd))
        thr.append((r, ss))
        if r in EVENTS:
            before = cwnd
            ss = cwnd // 2
            cwnd = ss if EVENTS[r] == "dupack" else 1
            pts.append((r, cwnd))
            thr.append((r, ss))
            log.append((r, EVENTS[r], before, cwnd, ss))
        cwnd = min(cwnd * 2, ss) if cwnd < ss else cwnd + 1
    return pts, thr, log


PTS, THR, LOG = simulate()
V = [v for _, v in PTS]
assert V[:6] == [1, 2, 4, 8, 16, 32]                           # slow start: doubles each round trip
assert LOG[0] == (13, "dupack", 40, 20, 20)                     # three duplicate ACKs: halved
assert LOG[1] == (21, "timeout", 28, 1, 14)                     # timeout: collapsed to one
AFTER = [v for r, v in PTS if 22 <= r <= 26]
assert AFTER == [2, 4, 8, 14, 15]                               # slow start again, capped at the new ssthresh
COST_DUP = 1 - LOG[0][3] / LOG[0][2]
COST_TO = 1 - LOG[1][3] / LOG[1][2]
assert round(COST_DUP * 100) == 50 and round(COST_TO * 100) == 96

# ---- geometry ------------------------------------------------------------------------
CX0, CX1 = 92, 668
CY0, CY1 = 104, 344                  # y for YMAX at CY0, 0 at CY1
YMAX = 44


def sx(r):
    return CX0 + (CX1 - CX0) * r / (N_RTT - 1)


def sy(v):
    return CY1 - (CY1 - CY0) * v / YMAX


PHASE_RTT = [(0, 5), (5, 13), (13, 21), (21, 33)]    # the four animated phases, in round trips

CSS = """
    .grid    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .axl     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .thr     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; stroke-dasharray: 4 3; fill: none; }
    .cw      { stroke: $ACC; stroke-width: 2.25; fill: none; stroke-linejoin: round; }
    .drop    { stroke: $ACC; stroke-width: 2.25; }
    .ev      { fill: var(--c2r-ground, #13171B); stroke: $ACC; stroke-width: 1.75; }
    .band    { fill: var(--c2r-surface, #1B2026); }
    .ph      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .ph-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ev-t    { fill: $ACC; font-size: 11px; font-weight: 600;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .ev-q    { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .thr-t   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The congestion window: slow start, avoidance, and the two ways loss is detected"
DESC = ("The congestion window of a simplified Reno sender, in segments, over 34 round trips, drawn to scale. Slow "
        "start doubles it each round trip — 1, 2, 4, 8, 16, 32 — until it reaches the slow-start threshold of 32. "
        "Congestion avoidance then adds one segment per round trip, to 40. Three duplicate acknowledgments signal a "
        "single lost segment: the threshold and the window are halved to 20, and growth continues linearly. At 28 a "
        "timeout occurs: no acknowledgment at all. The threshold becomes 14 and the window collapses to 1, so slow "
        "start begins again — 2, 4, 8, then 14, capped at the new threshold — before linear growth resumes. Loss "
        "found by duplicate ACKs cost half the window; loss found by timeout cost 96 percent of it.")

T = 18.0
PH = [(0.4, 3.6), (3.6, 7.6), (7.6, 11.6), (11.6, 17.4)]


def path_d(pts):
    out = []
    for i, (r, v) in enumerate(pts):
        out.append(("M" if i == 0 else "L") + f"{sx(r):.1f} {sy(v):.1f}")
    return " ".join(out)



def _cum(pts):
    """Cumulative drawn length (px) at each vertex of a polyline given in (round trip, value)."""
    out, acc = [0.0], 0.0
    for (r0, v0), (r1, v1) in zip(pts, pts[1:]):
        acc += ((sx(r1) - sx(r0)) ** 2 + (sy(v1) - sy(v0)) ** 2) ** 0.5
        out.append(acc)
    return out


def reveal(tl, name, pts):
    """Animated treatment only: draw the line in phase by phase with a stroke-dash reveal.
    At rest (reduced motion, print, the interactive treatment) the whole line is shown."""
    if tl is None:
        return ""
    cum = _cum(pts)
    L = cum[-1] + 2

    def at(b):                       # drawn length up to round trip b, before any drop at b
        return next(cum[i] for i, (r, _) in enumerate(pts) if r >= b) if b < N_RTT - 1 else L

    frames = [(0, f"stroke-dashoffset: {L:.1f}")]
    for k, (a, b) in enumerate(PHASE_RTT):
        t_in, t_out = PH[k]
        frames.append((t_in, f"stroke-dashoffset: {L - at(a):.1f}"))
        frames.append((t_out - 0.4, f"stroke-dashoffset: {L - at(b):.1f}"))
    frames += [(T - 0.36, "stroke-dashoffset: 0"), (T - 0.35, f"stroke-dashoffset: {L:.1f}"),
               (T, f"stroke-dashoffset: {L:.1f}")]
    k = tl.keyframes(name, frames, ease="linear")
    tl.extra.append(f"      .{name} {{ stroke-dasharray: {L:.1f} {L:.1f}; }}")
    return " " + k


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">The congestion window '
          '<tspan class="sub" dx="8">a simplified Reno sender, one step per round trip</tspan></text>')
    # phase bands (alternate shading for readability)
    for k, (a, b) in enumerate(PHASE_RTT):
        if k % 2 == 1:
            d.add(f'<rect class="band" x="{sx(a):.1f}" y="{CY0}" width="{sx(b) - sx(a):.1f}" height="{CY1 - CY0}"/>')
    for v in (0, 10, 20, 30, 40):
        d.add(f'<line class="grid" x1="{CX0}" y1="{sy(v):.1f}" x2="{CX1}" y2="{sy(v):.1f}"/>')
        d.text(CX0 - 8, sy(v) + 4, str(v), "ax mono", "end")
    d.add(f'<line class="axl" x1="{CX0}" y1="{CY1}" x2="{CX1}" y2="{CY1}"/>')
    for r in range(0, N_RTT, 5):
        d.text(sx(r), CY1 + 16, str(r), "ax mono", "middle")
    d.text(CX0, CY1 + 34, "round trips", "ax")
    d.text(CX0 - 8, CY0 - 10, "cwnd, segments", "ax")
    # ssthresh: one dashed level per regime, each appearing with its phase
    levels = [(0, 13, SSTHRESH0, 1, sx(1.2), sy(SSTHRESH0) - 6),
              (13, 21, LOG[0][4], 3, sx(14.2), sy(LOG[0][4]) + 16),
              (21, N_RTT - 1, LOG[1][4], 4, sx(26.4), sy(LOG[1][4]) + 16)]
    assert [lv for _, _, lv, *_ in levels] == [32, 20, 14] == [THR[0][1], LOG[0][4], LOG[1][4]]
    for a, b, lv, k, lx, ly in levels:
        if g_open(d, c("hold", k)):
            d.add(f'<path class="thr" d="M{sx(a):.1f} {sy(lv):.1f} H{sx(b):.1f}"/>', 4)
            d.add(f'<text class="thr-t" x="{lx:.1f}" y="{ly:.1f}">ssthresh {lv}</text>', 4)
            d.add('</g>')
    # the window itself
    d.add(f'<path class="cw{reveal(tl, "cwr", PTS)}" d="{path_d(PTS)}"/>')
    for k, (r, kind, before, after, _) in zip((3, 4), LOG):
        if g_open(d, c("hold", k)):
            d.add(f'<circle class="ev" cx="{sx(r):.1f}" cy="{sy(before):.1f}" r="4"/>', 4)
            d.add('</g>')
    # phase labels
    lab = [
        (1, sx(0.3), sy(41), "slow start", "×2 per round trip"),
        (2, sx(6.0), sy(27), "congestion avoidance", "+1 segment per round trip"),
    ]
    for k, x, y, a, b in lab:
        if g_open(d, c("hold", k)):
            d.add(f'<text class="ph" x="{x:.1f}" y="{y:.1f}">{esc(a)}</text>', 4)
            d.add(f'<text class="ph-q" x="{x:.1f}" y="{y + 14:.1f}">{esc(b)}</text>', 4)
            d.add('</g>')
    r, _, before, after, _ = LOG[0]
    if g_open(d, c("hold", 3)):
        d.add(f'<g id="{d.p}n-dup">', 4) if tl is None else None
        d.add(f'<text class="ev-t" x="{sx(r) + 8:.1f}" y="{sy(before) - 2:.1f}">3 duplicate ACKs</text>', 4)
        d.add(f'<text class="ev-q" x="{sx(r) + 8:.1f}" y="{sy(before) + 12:.1f}">'
              f'{before} → {after}: half the window</text>', 4)
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    r, _, before, after, _ = LOG[1]
    if g_open(d, c("hold", 4)):
        d.add(f'<g id="{d.p}n-to">', 4) if tl is None else None
        d.add(f'<text class="ev-t" x="{sx(r) + 8:.1f}" y="{sy(before) - 16:.1f}">timeout</text>', 4)
        d.add(f'<text class="ev-q" x="{sx(r) + 8:.1f}" y="{sy(before) - 2:.1f}">'
              f'{before} → {after}: {round(COST_TO * 100)}% of the window</text>', 4)
        d.add(f'<text class="ev-q" x="{sx(r) + 8:.1f}" y="{sy(before) + 12:.1f}">slow start begins again</text>', 4)
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    # interactive anchors for the two growth phases
    if tl is None:
        d.add(f'<g id="{d.p}n-ss"><rect class="hit" x="{sx(0):.1f}" y="{CY0}" width="{sx(5) - sx(0):.1f}" height="{CY1 - CY0}"/></g>')
        d.add(f'<g id="{d.p}n-ca"><rect class="hit" x="{sx(5):.1f}" y="{CY0}" width="{sx(13) - sx(5) - 4:.1f}" height="{CY1 - CY0}"/></g>')
    ry = CY1 + 70
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The same lost segment, priced twice. </tspan>'
          f'Duplicate ACKs cost half the window;</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">a timeout costs almost all of it, and the climb starts again from one segment.</text>')
    return ry + 20


def animated():
    tl = Timeline("cw-a-", T, PH)
    d = Doc(SLUG, "cw-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Slow start.", "1, 2, 4, 8, 16, 32: doubling to the threshold."),
            2: ("Congestion avoidance.", "One more segment per round trip, to 40."),
            3: ("Three duplicate ACKs.", "One segment lost: window halved to 20."),
            4: ("Timeout.", "No ACK at all: window to 1, slow start again, capped at 14.")},
           '<tspan class="st-b">duplicate ACKs</tspan> cost half · '
           f'a <tspan class="st-b">timeout</tspan> costs {round(COST_TO * 100)}%')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "ss": ("Slow start", "round trips 0–5", [
        ("grows", "×2 per round trip", "one more segment per ACK", False),
        ("until", f"ssthresh {SSTHRESH0}", "or a loss", False),
        ("despite the name", "the fastest phase", "slow only next to full rate at once", True)]),
    "ca": ("Congestion avoidance", "round trips 5–13", [
        ("grows", "+1 per round trip", "probing cautiously for capacity", False),
        ("reaches", "40 segments", "when a segment is lost", False)]),
    "dup": ("Three duplicate ACKs", f"round trip {LOG[0][0]}", [
        ("means", "one segment lost", "later ones still arriving", False),
        ("response", f"{LOG[0][2]} → {LOG[0][3]}", "halved; retransmit at once", True),
        ("CUBIC", "cuts to 70%", "the Linux default is gentler", False)]),
    "to": ("Timeout", f"round trip {LOG[1][0]}", [
        ("means", "no ACK at all", "treated as severe", False),
        ("response", f"{LOG[1][2]} → {LOG[1][3]}", f"ssthresh {LOG[1][4]}, slow start again", True),
        ("so", "bursty loss hurts most", "it defeats fast retransmit", True)]),
}


def interactive():
    p = "cw-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}n-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a phase or an event, or Tab to it, to see the rule behind it.")
    drawer(d, ct, ch, CARDS, {"ss": round(sx(2.5)), "ca": round(sx(9)), "dup": round(sx(13)), "to": round(sx(21))})
    d.css = interactive_css(p, list(CARDS), "\n    .hit { fill: transparent; }", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Transport Layer & Sockets/TCP Reliability & Congestion Control.md",
                 emphasis="the two drops: halved at the duplicate ACKs, collapsed at the timeout",
                 resting="the whole 34-round-trip trace with both events labelled",
                 a11y={"animated": {"title_id": "cw-a-title", "desc_id": "cw-a-desc"},
                       "interactive": {"title_id": "cw-i-title", "desc_id": "cw-i-desc",
                                       "fields": "the two growth phases and the two loss events, keyboard focusable"}},
                 facts={"source": "the note's four congestion-control phases",
                        "model": ("simplified Reno, in segments, one step per round trip: initial window 1, initial "
                                  "ssthresh 32; fast recovery's temporary inflation is omitted"),
                        "events": "three duplicate ACKs at round trip 13; a timeout at round trip 21 (illustrative)",
                        "verified": ("The generator runs the rules and asserts the doubling, 40 -> 20 at the duplicate "
                                     "ACKs, 28 -> 1 with ssthresh 14 at the timeout, and the restart capped at 14.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

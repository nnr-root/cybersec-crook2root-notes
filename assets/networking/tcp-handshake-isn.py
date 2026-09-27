#!/usr/bin/env python3
"""tcp-handshake-isn — three segments, two initial sequence numbers, each confirmed once.

Used in Networking/Transport Layer & Sockets/TCP Connections & State.md ("The Three-Way
Handshake"), where it replaces the Mermaid sequence. Writes, next to this file:
    tcp-handshake-isn.svg              animated (embedded in the note)
    tcp-handshake-isn.interactive.svg  interactive (the website)
    tcp-handshake-isn.yaml             sidecar

The numbers are the note's `tcpdump -S` capture of WS-014 (10.10.10.14:52630)
opening a connection to APP01 (10.10.20.30:443). The generator derives each
acknowledgment from the rule — acknowledge the peer's sequence number plus one,
because a SYN consumes one sequence number — asserts them against the capture,
derives the relative numbers tcpdump prints by default, and asserts that at the
end both ends hold mirror-image state: what one will send next is what the
other expects next.

    python3 assets/networking/tcp-handshake-isn.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "tcp-handshake-isn"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

X_ISN, Y_ISN = 2419087713, 3872140556          # the note's -S capture: client x, server y
SEGS = [  # key, sender, flags, seq, ack   (ack derived: the peer's ISN + 1, a SYN consumes one number)
    ("syn", "c", "SYN", X_ISN, None),
    ("synack", "s", "SYN, ACK", Y_ISN, X_ISN + 1),
    ("ack", "c", "ACK", None, Y_ISN + 1),
]
assert SEGS[1][4] == 2419087714 and SEGS[2][4] == 3872140557    # the capture's "ack" fields
REL = {"synack": SEGS[1][4] - X_ISN, "ack": SEGS[2][4] - Y_ISN}  # what tcpdump prints without -S
assert REL == {"synack": 1, "ack": 1}
CLIENT = {"next_send": X_ISN + 1, "expects": Y_ISN + 1}
SERVER = {"next_send": Y_ISN + 1, "expects": X_ISN + 1}
assert CLIENT["next_send"] == SERVER["expects"] and SERVER["next_send"] == CLIENT["expects"]   # matching state

# ---- geometry ------------------------------------------------------------------------
LX, RX = 170, 550                    # the two lanes
LY0, LY1 = 108, 392                  # lane extent
SY = {"syn": (150, 196), "synack": (236, 282), "ack": (322, 368)}   # (depart y, arrive y)
TB_Y = 418                           # the matching-state table

CSS = """
    .lane    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .end     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .seg     { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.5; }
    .seg-h   { fill: var(--c2r-text-soft, #C9CED6); }
    .e-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .e-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .flg     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .num     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .num-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .rule    { fill: $ACC; font-size: 10.5px; }
    .stt     { fill: var(--c2r-text, #E6E8EE); font-size: 10.5px; font-weight: 600; }
    .stt-a   { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .stt-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .dot     { fill: var(--c2r-text-soft, #C9CED6); }
    .dot-a   { fill: $ACC; }
    .tbl     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .t-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .t-v     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .t-va    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The TCP three-way handshake: two initial sequence numbers, each confirmed once"
DESC = (f"WS-014, 10.10.10.14 port 52630, opens a TCP connection to APP01, 10.10.20.30 port 443. Segment 1, SYN: "
        f"WS-014 proposes its initial sequence number x = {X_ISN} and enters SYN-SENT. Segment 2, SYN+ACK: APP01, "
        f"which was in LISTEN, allocates half-open state and enters SYN-RECEIVED; it acknowledges {X_ISN + 1}, which "
        f"is x plus 1, and proposes its own unrelated y = {Y_ISN}. Segment 3, ACK: WS-014 acknowledges {Y_ISN + 1}, y "
        f"plus 1, and enters ESTABLISHED; APP01 enters ESTABLISHED when it arrives. tcpdump by default prints these as "
        f"seq 0 and ack 1, subtracting each side's initial number. At the end each side will next send exactly what "
        f"the other next expects: {X_ISN + 1} from WS-014 and {Y_ISN + 1} from APP01.")

T = 16.0
PH = [(0.4, 4.0), (4.0, 7.6), (7.6, 11.2), (11.2, 15.6)]


def seg_arrow(d, key, x0, y0, x1, y1):
    d.add(f'<line class="seg" x1="{x0}" y1="{y0}" x2="{x1 - (8 if x1 > x0 else -8)}" y2="{y1 - 1}"/>', 4)
    sgn = 1 if x1 > x0 else -1
    d.add(f'<path class="seg-h" d="M{x1} {y1} l{-10 * sgn} -7 l{1 * sgn} 9 z"/>', 4)


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">The three-way handshake '
          '<tspan class="sub" dx="8">real numbers from tcpdump -S</tspan></text>')
    # endpoints and lanes
    for key, x, name, addr in (("c", LX, "WS-014", "10.10.10.14:52630"), ("s", RX, "APP01", "10.10.20.30:443")):
        d.add(f'<g id="{d.p}e-{key}">')
        d.add(f'<rect class="end hl" x="{x - 72.5}" y="{LY0 - 44.5}" width="145" height="40" rx="6"/>', 4)
        d.add(f'<text class="e-n" x="{x}" y="{LY0 - 27}" text-anchor="middle">{name}</text>', 4)
        d.add(f'<text class="e-a mono" x="{x}" y="{LY0 - 12}" text-anchor="middle">{addr}</text>', 4)
        d.add('</g>')
        d.add(f'<line class="lane" x1="{x}" y1="{LY0 - 4}" x2="{x}" y2="{LY1}"/>')
    # the starting states, always shown
    d.text(LX - 12, LY0 + 12, "CLOSED", "stt-q mono", "end")
    d.text(RX + 12, LY0 + 12, "LISTEN", "stt-q mono", "start")
    # segment 1: SYN
    y0, y1 = SY["syn"]
    if g_open(d, c("hold", 1)):
        d.add(f'<g id="{d.p}s-syn">', 4) if tl is None else None
        seg_arrow(d, "syn", LX, y0, RX, y1)
        d.add(f'<text class="flg" x="{(LX + RX) / 2}" y="{min(y0, y1) - 10}" text-anchor="middle">SYN '
              f'<tspan class="num mono" dx="6">seq</tspan><tspan class="num-a mono" dx="4">{X_ISN}</tspan></text>', 4)
        d.add(f'<text class="rule" x="{(LX + RX) / 2}" y="{(y0 + y1) / 2 + 20}" text-anchor="middle">x: WS-014 picks it</text>', 4)
        d.add(f'<circle class="dot" cx="{LX}" cy="{y0}" r="3.5"/>', 4)
        d.text(LX - 12, y0 + 4, "SYN-SENT", "stt mono", "end")
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    # segment 2: SYN+ACK
    y0, y1 = SY["synack"]
    if g_open(d, c("hold", 2)):
        d.add(f'<g id="{d.p}s-synack">', 4) if tl is None else None
        seg_arrow(d, "synack", RX, y0, LX, y1)
        d.add(f'<text class="flg" x="{(LX + RX) / 2}" y="{min(y0, y1) - 10}" text-anchor="middle">SYN, ACK '
              f'<tspan class="num mono" dx="6">seq</tspan><tspan class="num-a mono" dx="4">{Y_ISN}</tspan>'
              f'<tspan class="num mono" dx="8">ack</tspan><tspan class="num-a mono" dx="4">{X_ISN + 1}</tspan></text>', 4)
        d.add(f'<text class="rule" x="{(LX + RX) / 2}" y="{(y0 + y1) / 2 + 20}" text-anchor="middle">y: APP01 picks its own · ack = x + 1</text>', 4)
        d.add(f'<circle class="dot-a" cx="{RX}" cy="{SY["syn"][1]}" r="3.5"/>', 4)
        d.text(RX + 12, SY["syn"][1] + 4, "SYN-RECEIVED", "stt-a mono", "start")
        d.text(RX + 12, SY["syn"][1] + 18, "half-open: state held", "stt-q", "start")
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    # segment 3: ACK
    y0, y1 = SY["ack"]
    if g_open(d, c("hold", 3)):
        d.add(f'<g id="{d.p}s-ack">', 4) if tl is None else None
        seg_arrow(d, "ack", LX, y0, RX, y1)
        d.add(f'<text class="flg" x="{(LX + RX) / 2}" y="{min(y0, y1) - 10}" text-anchor="middle">ACK '
              f'<tspan class="num mono" dx="6">ack</tspan><tspan class="num-a mono" dx="4">{Y_ISN + 1}</tspan></text>', 4)
        d.add(f'<text class="rule" x="{(LX + RX) / 2}" y="{(y0 + y1) / 2 + 20}" text-anchor="middle">ack = y + 1</text>', 4)
        d.add(f'<circle class="dot" cx="{LX}" cy="{SY["synack"][1]}" r="3.5"/>', 4)
        d.text(LX - 12, SY["synack"][1] + 4, "ESTABLISHED", "stt mono", "end")
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    if g_open(d, c("hold", 4)):
        d.add(f'<circle class="dot" cx="{RX}" cy="{SY["ack"][1]}" r="3.5"/>', 4)
        d.text(RX + 12, SY["ack"][1] + 4, "ESTABLISHED", "stt mono", "start")
        d.add('</g>')
    if tl:
        for k, (key, sender, *_ ) in enumerate(SEGS):
            y0, y1 = SY[key]
            x0 = LX if sender == "c" else RX
            dx = (RX - LX) if sender == "c" else (LX - RX)
            t0 = PH[k][0] + 0.3
            d.add(f'<circle class="{tl.move(f"t{k + 1}", t0, t0 + 1.8, dx, y1 - y0)}" cx="{x0}" cy="{y0}" r="5"/>')
    # the matching state at both ends
    if g_open(d, c("hold", 4)):
        d.add(f'<rect class="tbl" x="40.5" y="{TB_Y + .5}" width="639" height="78" rx="6"/>', 4)
        d.add(f'<text class="t-h" x="200" y="{TB_Y + 20}" text-anchor="middle">will send next</text>', 4)
        d.add(f'<text class="t-h" x="360" y="{TB_Y + 20}" text-anchor="middle">expects next</text>', 4)
        d.add(f'<text class="t-h" x="548" y="{TB_Y + 20}" text-anchor="middle">tcpdump default</text>', 4)
        for r, (name, st, rel) in enumerate((("WS-014", CLIENT, "seq 0 · ack 1"), ("APP01", SERVER, "seq 0 · ack 1"))):
            y = TB_Y + 42 + r * 22
            d.add(f'<text class="t-h" x="56" y="{y}">{name}</text>', 4)
            d.add(f'<text class="t-v mono" x="200" y="{y}" text-anchor="middle">{st["next_send"]}</text>', 4)
            d.add(f'<text class="t-va mono" x="360" y="{y}" text-anchor="middle">{st["expects"]}</text>', 4)
            d.add(f'<text class="t-h mono" x="548" y="{y}" text-anchor="middle">{rel}</text>', 4)
        d.add('</g>')
    ry = TB_Y + 110
    if g_open(d, c("hold", 4)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The connection is these numbers, held at both ends. </tspan>'
              f'Each side will send</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">exactly what the other expects — and tcpdump hides them unless you pass -S.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("hs-a-", T, PH)
    d = Doc(SLUG, "hs-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("SYN.", f"WS-014 proposes x = {X_ISN}."),
            2: ("SYN, ACK.", "APP01 confirms x + 1, proposes its own y, holds half-open state."),
            3: ("ACK.", "WS-014 confirms y + 1 and is ESTABLISHED."),
            4: ("Both ESTABLISHED.", "Matching numbers at both ends: that is the connection.")},
           '<tspan class="st-b">x</tspan> and <tspan class="st-b">y</tspan>, chosen independently · '
           'each confirmed with <tspan class="st-b">+ 1</tspan>')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "c": ("WS-014", "10.10.10.14:52630 · the client", [
        ("picks", f"x = {X_ISN}", "unpredictable, by design", True),
        ("states", "CLOSED → SYN-SENT → ESTABLISHED", "an active open", False),
        ("expects next", f"{Y_ISN + 1}", "y + 1", False)]),
    "syn": ("Segment 1 · SYN", "WS-014 → APP01", [
        ("seq", f"{X_ISN}", "the client's initial number", True),
        ("ack", "none", "there is nothing to acknowledge yet", False),
        ("costs", "one sequence number", "which is why the reply says x + 1", False)]),
    "synack": ("Segment 2 · SYN, ACK", "APP01 → WS-014", [
        ("ack", f"{X_ISN + 1}", "x + 1: confirms the client's start", True),
        ("seq", f"{Y_ISN}", "the server's own, unrelated", False),
        ("server", "holds half-open state", "a finite table: see SYN cookies", True)]),
    "ack": ("Segment 3 · ACK", "WS-014 → APP01", [
        ("ack", f"{Y_ISN + 1}", "y + 1: confirms the server's start", True),
        ("then", "both ESTABLISHED", "data may flow", False)]),
    "s": ("APP01", "10.10.20.30:443 · the server", [
        ("picks", f"y = {Y_ISN}", "independently of x", True),
        ("states", "LISTEN → SYN-RECEIVED → ESTABLISHED", "a passive open", False),
        ("expects next", f"{X_ISN + 1}", "x + 1", False)]),
}


def interactive():
    p = "hs-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    mid = (LX + RX) / 2
    hits = {"syn": (mid - 175, SY["syn"][0] - 18, 350, 70), "synack": (mid - 175, SY["synack"][0] - 18, 350, 70),
            "ack": (mid - 175, SY["ack"][0] - 18, 350, 70)}
    nodeify(d, [(f"{p}e-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in ("c", "s")]
            + [(f"{p}s-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", hits[k]) for k in ("syn", "synack", "ack")])
    idle(d, ct + ch / 2 + 4, "Hover a segment or an endpoint, or Tab to it, to read its numbers.")
    drawer(d, ct, ch, CARDS, {"c": LX, "s": RX, "syn": round(mid), "synack": round(mid), "ack": round(mid)})
    d.css = interactive_css(p, list(CARDS), "\n    .hit { fill: transparent; }", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="C", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Transport Layer & Sockets/TCP Connections & State.md",
                 replaces="the Mermaid sequence diagram in \"The Three-Way Handshake\"",
                 emphasis="the two initial sequence numbers and their + 1 confirmations",
                 resting="all three segments, both ends ESTABLISHED, the matching-state table",
                 a11y={"animated": {"title_id": "hs-a-title", "desc_id": "hs-a-desc"},
                       "interactive": {"title_id": "hs-i-title", "desc_id": "hs-i-desc",
                                       "fields": "the two endpoints and the three segments, keyboard focusable"}},
                 facts={"source": "the note's tcpdump -S capture, WS-014 10.10.10.14:52630 to APP01 10.10.20.30:443",
                        "rule": "each side acknowledges the peer's initial sequence number + 1 (a SYN consumes one number)",
                        "verified": ("The generator derives both acknowledgments from the initial numbers, asserts them "
                                     "against the capture, derives tcpdump's relative ack 1, and asserts that each "
                                     "side's next sequence number is what the other expects.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

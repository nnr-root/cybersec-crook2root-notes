#!/usr/bin/env python3
"""quic-hol-blocking — one lost packet: every stream waits on TCP, one stream waits on QUIC.

Used in Networking/Transport Layer & Sockets/QUIC & Modern Transport.md ("What QUIC
Changes"), where it replaces the Mermaid flowchart. Writes, next to this file:
    quic-hol-blocking.svg              animated (embedded in the note)
    quic-hol-blocking.interactive.svg  interactive (the website)
    quic-hol-blocking.yaml             sidecar

Three request streams, A, B and C, interleaved over nine packets; the fourth
packet (A2) is lost. The generator computes what each receiver may hand to the
application before the retransmission arrives. TCP delivers one ordered byte
stream, so nothing past the gap is released; QUIC orders each stream on its own,
so only frames of the stream with the gap wait. It asserts the note's answer to
its opening question: on TCP all three streams stall; on QUIC only stream A.

    python3 assets/networking/quic-hol-blocking.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "quic-hol-blocking"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

STREAMS = "ABC"
SEQ = [f"{s}{n}" for n in (1, 2, 3) for s in STREAMS]          # A1 B1 C1 A2 B2 C2 A3 B3 C3
LOST = "A2"
GAP = SEQ.index(LOST)


def tcp_released():
    """One ordered byte stream: everything before the gap, nothing after it."""
    return set(SEQ[:GAP])


def quic_released():
    """Each stream ordered on its own: a stream stops only at its own gap."""
    out = set()
    for s in STREAMS:
        for n in (1, 2, 3):
            f = f"{s}{n}"
            if f == LOST:
                break
            out.add(f)
    return out


def held(released):
    return [p for p in SEQ if p != LOST and p not in released]


def stalled(released):
    return {p[0] for p in SEQ if p not in released}


TCP_R, QUIC_R = tcp_released(), quic_released()
assert GAP == 3 and SEQ[:4] == ["A1", "B1", "C1", "A2"]
assert stalled(TCP_R) == {"A", "B", "C"} and len(held(TCP_R)) == 5       # every stream waits
assert stalled(QUIC_R) == {"A"} and held(QUIC_R) == ["A3"]               # only stream A waits

# ---- geometry ------------------------------------------------------------------------
PX0, PP, PW, PHT = 60, 38, 32, 26    # wire packets: first x, pitch, width, height
RTX = PX0 + 9 * PP + 14              # the retransmitted A2
LX = 506                             # lane label
SX0, SP, SW = 526, 40, 34            # receiver slots
PANEL = {"tcp": 88, "quic": 268}     # panel tops
PANEL_H = 164

CSS = """
    .panel   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .pk      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .pk-lost { fill: none; stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 3 3; }
    .pk-rt   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .ok      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1; }
    .wait    { fill: none; stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 3 3; }
    .gap     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 3; }
    .arr     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; }
    .arr-h   { fill: var(--c2r-muted, #9BA3AF); }
    .x-mark  { stroke: $ACC; stroke-width: 2; stroke-linecap: round; fill: none; }
    .p-t     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .p-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .p-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .h-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .h-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .lane    { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .vd      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .vd-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Head-of-line blocking: one lost packet stalls every HTTP/2 stream, but only one QUIC stream"
DESC = ("Three request streams, A, B and C, share one connection; their data is interleaved over nine packets: A1, "
        "B1, C1, A2, B2, C2, A3, B3, C3. The fourth packet, A2, is lost. Over TCP, with HTTP/2 on top, the receiver "
        "has one ordered byte stream: it can release A1, B1 and C1, but must hold the five packets after the gap — "
        "including all of stream B and C's later data — until A2 is retransmitted, so all three streams stall. Over "
        "QUIC each stream is ordered independently: B and C are delivered in full, and only A3 waits for A2, so only "
        "stream A stalls. When the retransmitted A2 arrives, the waiting data is released in both cases.")

T = 16.0
PH = [(0.4, 3.6), (3.6, 6.4), (6.4, 11.2), (11.2, 15.6)]


def packet(d, i, name, y, lost_k):
    x = PX0 + i * PP
    if name == LOST:
        d.add(f'<rect class="pk-lost" x="{x + .5}" y="{y + .5}" width="{PW - 1}" height="{PHT - 1}" rx="3"/>', 4)
        d.add(f'<text class="p-a mono" x="{x + PW / 2}" y="{y + 17}" text-anchor="middle">{name}</text>', 4)
        if g_open(d, lost_k, 4):
            d.add(f'<path class="x-mark" d="{x_mark(x + PW / 2, y + PHT + 10, 5)}"/>', 6)
            d.add(f'<text class="p-a" x="{x + PW / 2}" y="{y + PHT + 30}" text-anchor="middle">lost</text>', 6)
            d.add('</g>', 4)
    else:
        d.add(f'<rect class="pk" x="{x + .5}" y="{y + .5}" width="{PW - 1}" height="{PHT - 1}" rx="3"/>', 4)
        d.add(f'<text class="p-t mono" x="{x + PW / 2}" y="{y + 17}" text-anchor="middle">{name}</text>', 4)


def panel(d, key, tl):
    c = lambda *a: when(tl, *a)
    y0 = PANEL[key]
    released = TCP_R if key == "tcp" else QUIC_R
    d.add(f'<rect class="panel" x="40.5" y="{y0 + .5}" width="639" height="{PANEL_H - 1}" rx="8"/>')
    name, sub = (("TCP + TLS + HTTP/2", "the streams share one ordered byte stream") if key == "tcp"
                 else ("QUIC + HTTP/3", "each stream is ordered on its own"))
    d.add(f'<text class="h-n" x="56" y="{y0 + 24}">{name}<tspan class="h-q" dx="8">{sub}</tspan></text>')
    wy = y0 + 58
    d.text(PX0, wy - 8, "on the wire, in order sent", "ax")
    if g_open(d, c("hold", 1)):
        for i, p in enumerate(SEQ):
            packet(d, i, p, wy, c("hold", 2))
        d.add('</g>')
    # the retransmission
    if g_open(d, c("cur", 4)):
        d.add(f'<rect class="pk-rt" x="{RTX + .5}" y="{wy + .5}" width="{PW - 1}" height="{PHT - 1}" rx="3"/>', 4)
        d.add(f'<text class="p-a mono" x="{RTX + PW / 2}" y="{wy + 17}" text-anchor="middle">{LOST}</text>', 4)
        d.add(f'<text class="p-a" x="{RTX + PW / 2}" y="{wy - 8}" text-anchor="middle">again</text>', 4)
        d.add('</g>')
    # arrow into the receiver
    d.add(f'<line class="arr" x1="{RTX + PW + 8}" y1="{wy + PHT / 2}" x2="{LX - 26}" y2="{wy + PHT / 2}"/>')
    d.add(f'<path class="arr-h" d="M{LX - 20} {wy + PHT / 2} l-7 -4 v8 z"/>')
    # receiver lanes
    d.add(f'<g id="{d.p}n-{key}">')
    d.text(LX, y0 + 24, "handed to the application", "ax", "start")
    for r, s in enumerate(STREAMS):
        ly = y0 + 40 + r * 32
        d.add(f'<text class="lane" x="{LX}" y="{ly + 17}">{s}</text>', 4)
        for j, n in enumerate((1, 2, 3)):
            f = f"{s}{n}"
            x = SX0 + j * SP
            d.add(f'<rect class="gap" x="{x + .5}" y="{ly + .5}" width="{SW - 1}" height="{PHT - 1}" rx="3"/>', 4)
            if f in released:
                k = c("hold", 3)
            elif f == LOST:
                k = c("cur", 4)
            else:
                k = None
            if f in released or f == LOST:
                if g_open(d, k, 4):
                    d.add(f'<rect class="ok" x="{x + .5}" y="{ly + .5}" width="{SW - 1}" height="{PHT - 1}" rx="3"/>', 6)
                    d.add(f'<text class="p-t mono" x="{x + SW / 2}" y="{ly + 17}" text-anchor="middle">{f}</text>', 6)
                    d.add('</g>', 4)
            else:                                          # held: waits for A2
                if g_open(d, c("only", 3), 4):
                    d.add(f'<rect class="wait" x="{x + .5}" y="{ly + .5}" width="{SW - 1}" height="{PHT - 1}" rx="3"/>', 6)
                    d.add(f'<text class="p-a mono" x="{x + SW / 2}" y="{ly + 17}" text-anchor="middle">{f}</text>', 6)
                    d.add('</g>', 4)
                if g_open(d, c("cur", 4), 4):
                    d.add(f'<rect class="ok" x="{x + .5}" y="{ly + .5}" width="{SW - 1}" height="{PHT - 1}" rx="3"/>', 6)
                    d.add(f'<text class="p-t mono" x="{x + SW / 2}" y="{ly + 17}" text-anchor="middle">{f}</text>', 6)
                    d.add('</g>', 4)
    d.add('</g>')
    # verdict
    st = sorted(stalled(released))
    h = held(released)
    vy = y0 + PANEL_H - 14
    if g_open(d, c("only", 3)):
        if key == "tcp":
            d.add(f'<text class="vd" x="56" y="{vy}"><tspan class="vd-a">All three streams stall. </tspan>'
                  f'{len(h)} packets that arrived safely wait behind {LOST}.</text>', 4)
        else:
            d.add(f'<text class="vd" x="56" y="{vy}"><tspan class="vd-a">Only stream A stalls. </tspan>'
                  f'B and C are delivered in full; {h[0]} alone waits for {LOST}.</text>', 4)
        d.add('</g>')
    return st


def drawing(d, tl=None):
    d.add('<text class="title" x="40" y="42">One lost packet, three streams '
          '<tspan class="sub" dx="8">what each receiver may hand over before the retransmission</tspan></text>')
    panel(d, "tcp", tl)
    panel(d, "quic", tl)
    ry = PANEL["quic"] + PANEL_H + 34
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Multiplexing above an ordered stream cannot escape it. </tspan>'
          f'QUIC moves the ordering</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">inside the transport, per stream — so independence is real.</text>')
    return ry + 20


def animated():
    tl = Timeline("hol-a-", T, PH)
    d = Doc(SLUG, "hol-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Nine packets.", "Streams A, B and C, interleaved on the wire."),
            2: ("One packet lost.", "A2 never arrives."),
            3: ("The stall.", "TCP holds everything past the gap; QUIC holds only A3."),
            4: ("Retransmission.", "A2 arrives again and the waiting data is released.")},
           '<tspan class="st-b">TCP</tspan> stalls three streams · <tspan class="st-b">QUIC</tspan> stalls one')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "tcp": ("TCP + TLS + HTTP/2", "one ordered byte stream", [
        ("released", "A1, B1, C1", "everything before the gap", False),
        ("held", ", ".join(held(TCP_R)), "arrived intact, still waiting", True),
        ("stalled", "streams A, B and C", "loss in one stalls all", True)]),
    "quic": ("QUIC + HTTP/3", "independent streams", [
        ("released", "all of B and C, and A1", "each stream stops at its own gap", False),
        ("held", "A3", "only stream A's own data", True),
        ("stalled", "stream A", "B and C never notice", True)]),
}


def interactive():
    p = "hol-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}n-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a receiver, or Tab to it, to see what it released and what waits.")
    drawer(d, ct, ch, CARDS, {k: SX0 + SP + SW // 2 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="C", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Transport Layer & Sockets/QUIC & Modern Transport.md",
                 replaces="the Mermaid flowchart in \"What QUIC Changes\"",
                 emphasis="the held data: five packets on TCP, one frame on QUIC",
                 resting="the stall, before the retransmission arrives",
                 a11y={"animated": {"title_id": "hol-a-title", "desc_id": "hol-a-desc"},
                       "interactive": {"title_id": "hol-i-title", "desc_id": "hol-i-desc",
                                       "fields": "the two receivers, keyboard focusable"}},
                 facts={"source": "the note's opening question and its TCP/QUIC comparison",
                        "model": "three streams interleaved over nine packets; the fourth packet (A2) is lost",
                        "verified": ("The generator computes what each receiver releases before the retransmission: "
                                     "TCP stops at the first gap (all three streams stall, five packets held); QUIC "
                                     "stops each stream at its own gap (only A stalls, A3 held).")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

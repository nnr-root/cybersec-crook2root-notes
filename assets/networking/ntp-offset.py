#!/usr/bin/env python3
"""ntp-offset — four timestamps, one round trip, and the offset that removes the network delay.

Used in Networking/Core Network Services/Network Time Synchronization.md ("How
Synchronization Actually Works"), where it replaces the Mermaid sequence. Writes, next
to this file:
    ntp-offset.svg              animated (embedded in the note)
    ntp-offset.interactive.svg  interactive (the website)
    ntp-offset.yaml             sidecar

WS-014 (a stratum-3 client) exchanges four timestamps with DC01 (10.10.20.10, stratum 2).
The generator sets a true client offset and a slightly asymmetric path, produces T1..T4
from them, then runs NTP's own formulas — offset = ((T2-T1)+(T3-T4))/2, delay =
(T4-T1)-(T3-T2) — and asserts that the recovered offset matches the truth to within the
path asymmetry, which is exactly the error the note says an attacker manipulating delay
can exploit. Times are in milliseconds past a shared second.

    python3 assets/networking/ntp-offset.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "ntp-offset"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

# Ground truth (ms): the client clock is 8.0 ms behind the server; the path is slightly asymmetric.
TRUE_OFFSET = 8.0
D_OUT, D_BACK = 3.4, 2.6              # one-way delays client->server and server->client

T1 = 12.0                                    # client send, on the client clock
T2 = round(T1 + D_OUT + TRUE_OFFSET, 3)      # server receive, on the server clock
T3 = round(T2 + 5.0, 3)                      # server send (after processing), server clock
T4 = round(T3 - TRUE_OFFSET + D_BACK, 3)     # client receive, client clock

OFFSET = round(((T2 - T1) + (T3 - T4)) / 2, 3)
DELAY = round((T4 - T1) - (T3 - T2), 3)
ERROR = round(OFFSET - TRUE_OFFSET, 3)
assert round(DELAY, 6) == round(D_OUT + D_BACK, 6)               # delay = both one-way legs
assert round(ERROR, 6) == round((D_OUT - D_BACK) / 2, 6)         # error is exactly half the asymmetry
assert abs(ERROR) < 0.5 and round(OFFSET, 1) == 8.4              # recovered offset, with the small path bias
TS = {"T1": T1, "T2": T2, "T3": T3, "T4": T4}

# ---- geometry ------------------------------------------------------------------------
CX, SXX = 150, 500                   # client lane, server lane
LY0, LY1 = 120, 300
MY = {"T1": 150, "T2": 196, "T3": 250, "T4": 296}    # y of each timestamp event
CALC_Y = 340                          # the two formulas

CSS = """
    .hd      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .lane    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 4; }
    .msg     { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.5; }
    .msg-h   { fill: var(--c2r-text-soft, #C9CED6); }
    .dot     { fill: $ACC; }
    .h-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .h-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .ts-k    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .ts-v    { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .ts-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .mlab    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .card    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .c-lab   { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .c-eq    { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .c-res   { fill: $ACC; font-size: 14px; font-weight: 600; }
    .c-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "NTP's four timestamps: measuring the offset while removing the network delay"
DESC = (f"WS-014, a stratum-3 client, synchronises to DC01, 10.10.20.10, stratum 2. Four timestamps are taken: T1 when "
        f"the client sends the request ({T1:g} ms), T2 when the server receives it ({T2:g} ms on the server clock), "
        f"T3 when the server replies ({T3:g} ms), and T4 when the client receives the reply ({T4:g} ms). The client "
        f"computes the offset as ((T2 - T1) + (T3 - T4)) / 2 = {OFFSET:g} ms and the round-trip delay as "
        f"(T4 - T1) - (T3 - T2) = {DELAY:g} ms. The client clock is truly {TRUE_OFFSET:g} ms behind; the formula "
        f"recovers {OFFSET:g} ms, off by {ERROR:g} ms — exactly half the path's asymmetry, the one error an attacker "
        f"who delays packets in one direction can introduce without forging anything.")

T = 15.0
PH = [(0.4, 3.8), (3.8, 7.2), (7.2, 10.6), (10.6, 14.6)]


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Four timestamps, one round trip '
          '<tspan class="sub" dx="8">the offset survives the network delay</tspan></text>')
    for key, x, name, sub in (("c", CX, "WS-014", "client · stratum 3"), ("s", SXX, "DC01", "server · stratum 2")):
        d.add(f'<g id="{d.p}e-{key}">')
        d.add(f'<rect class="hd hl" x="{x - 74.5}" y="{LY0 - 44.5}" width="149" height="40" rx="6"/>', 4)
        d.add(f'<text class="h-n" x="{x}" y="{LY0 - 27}" text-anchor="middle">{name}</text>', 4)
        d.add(f'<text class="h-a mono" x="{x}" y="{LY0 - 12}" text-anchor="middle">{sub}</text>', 4)
        d.add('</g>')
        d.add(f'<line class="lane" x1="{x}" y1="{LY0 - 4}" x2="{x}" y2="{LY1 + 20}"/>')
    # the request T1->T2 and reply T3->T4
    def stamp(k, x, side, phase):
        if not g_open(d, c("hold", phase)):
            return
        y = MY[k]
        d.add(f'<circle class="dot" cx="{x}" cy="{y}" r="4"/>', 4)
        ax = x - 12 if side == "left" else x + 12
        an = "end" if side == "left" else "start"
        d.add(f'<text class="ts-k mono" x="{ax}" y="{y - 4}" text-anchor="{an}">{k}</text>', 4)
        d.add(f'<text class="ts-v mono" x="{ax}" y="{y + 11}" text-anchor="{an}">{TS[k]:g} ms</text>', 4)
        d.add('</g>')
    # request arrow
    if g_open(d, c("hold", 1)):
        d.add(f'<line class="msg" x1="{CX + 10}" y1="{MY["T1"]}" x2="{SXX - 16}" y2="{MY["T2"]}"/>', 4)
        d.add(f'<path class="msg-h" d="M{SXX - 10} {MY["T2"]} l-8 -3 l1 8 z"/>', 4)
        d.add(f'<text class="mlab" x="{(CX + SXX) / 2}" y="{(MY["T1"] + MY["T2"]) / 2 - 6}" text-anchor="middle">request</text>', 4)
        d.add('</g>')
    stamp("T1", CX, "left", 1)
    stamp("T2", SXX, "right", 2)
    stamp("T3", SXX, "right", 3)
    if g_open(d, c("hold", 3)):
        d.add(f'<text class="ts-q" x="{SXX + 12}" y="{MY["T3"] + 24}" text-anchor="start">+5 ms to process</text>', 4)
        d.add('</g>')
    # reply arrow
    if g_open(d, c("hold", 3)):
        d.add(f'<line class="msg" x1="{SXX - 10}" y1="{MY["T3"]}" x2="{CX + 16}" y2="{MY["T4"]}"/>', 4)
        d.add(f'<path class="msg-h" d="M{CX + 10} {MY["T4"]} l8 -3 l-1 8 z"/>', 4)
        d.add(f'<text class="mlab" x="{(CX + SXX) / 2}" y="{(MY["T3"] + MY["T4"]) / 2 + 28}" text-anchor="middle">reply · carries T1, T2, T3</text>', 4)
        d.add('</g>')
    stamp("T4", CX, "left", 4)
    if tl:
        d.add(f'<circle class="{tl.move("m1", 0.8, 3.2, SXX - CX, MY["T2"] - MY["T1"])}" cx="{CX}" cy="{MY["T1"]}" r="5"/>')
        d.add(f'<circle class="{tl.move("m2", 7.6, 10.0, CX - SXX, MY["T4"] - MY["T3"])}" cx="{SXX}" cy="{MY["T3"]}" r="5"/>')
    # the two formulas
    if g_open(d, c("hold", 4)):
        for i, (lab, eq, res, q) in enumerate((
                ("offset", "((T2 − T1) + (T3 − T4)) / 2", f"{OFFSET:g} ms", "how far the client clock is off"),
                ("delay", "(T4 − T1) − (T3 − T2)", f"{DELAY:g} ms", "the round trip, server time removed"))):
            x0 = 40 + i * 330
            d.add(f'<rect class="card" x="{x0 + .5}" y="{CALC_Y + .5}" width="308" height="58" rx="6"/>', 4)
            d.add(f'<text class="c-lab" x="{x0 + 16}" y="{CALC_Y + 22}">{lab}</text>', 4)
            d.add(f'<text class="c-eq mono" x="{x0 + 74}" y="{CALC_Y + 22}">{esc(eq)}</text>', 4)
            d.add(f'<text class="c-res mono" x="{x0 + 16}" y="{CALC_Y + 46}">= {res}</text>', 4)
            d.add(f'<text class="c-q" x="{x0 + 92}" y="{CALC_Y + 46}">{q}</text>', 4)
        d.add('</g>')
    ry = CALC_Y + 92
    if g_open(d, c("hold", 4)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The offset is right to within half the path asymmetry. </tspan>'
              f'True offset {TRUE_OFFSET:g} ms,</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">recovered {OFFSET:g} ms — the {ERROR:g} ms error is half the {D_OUT - D_BACK:.1f} ms asymmetry the formula cannot see.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("ntp-a-", T, PH)
    d = Doc(SLUG, "ntp-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("T1.", f"The client sends at {T1:g} ms and records T1."),
            2: ("T2.", "The server stamps arrival on its own clock."),
            3: ("T3, T4.", "The server replies; the client stamps T4 on arrival."),
            4: ("The maths.", f"offset {OFFSET:g} ms, delay {DELAY:g} ms — delay removed from the offset.")},
           '<tspan class="st-b">offset</tspan> and <tspan class="st-b">delay</tspan> from four timestamps · '
           'the path cancels out')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "c": ("WS-014", "the client · stratum 3", [
        ("records", "T1 and T4", "its own send and receive times", False),
        ("computes", f"offset {OFFSET:g} ms", "then steps or slews its clock", True),
        ("assumes", "a symmetric path", "the one thing it cannot verify", True)]),
    "s": ("DC01", "the server · stratum 2", [
        ("records", "T2 and T3", "receive and send, its clock", False),
        ("returns", "T1, T2, T3", "the client does all the arithmetic", False),
        ("role", "one hop from stratum 1", "closer to the reference clock", False)]),
}


def interactive():
    p = "ntp-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}e-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover an endpoint, or Tab to it, to see which timestamps it takes.")
    drawer(d, ct, ch, CARDS, {"c": CX, "s": SXX})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="C", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Core Network Services/Network Time Synchronization.md",
                 replaces="the Mermaid sequence diagram in \"How Synchronization Actually Works\"",
                 emphasis="the two formulas and the small error left by path asymmetry",
                 resting="the full exchange with both formulas evaluated",
                 a11y={"animated": {"title_id": "ntp-a-title", "desc_id": "ntp-a-desc"},
                       "interactive": {"title_id": "ntp-i-title", "desc_id": "ntp-i-desc",
                                       "fields": "the client and server, keyboard focusable"}},
                 facts={"source": "the note's four-timestamp offset and delay formulas; The Thread (WS-014, DC01)",
                        "model": (f"true offset {TRUE_OFFSET:g} ms, one-way delays {D_OUT:g}/{D_BACK:g} ms "
                                  "(illustrative); times in ms past a shared second"),
                        "verified": ("The generator builds T1..T4 from a known offset and asymmetric path, runs NTP's "
                                     "offset and delay formulas, and asserts delay = both legs and the offset error = "
                                     "half the asymmetry.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))
    print(f"T1={T1:g} T2={T2:g} T3={T3:g} T4={T4:g} · offset {OFFSET:g} ms · delay {DELAY:g} ms · err {ERROR:g} ms")


if __name__ == "__main__":
    main()

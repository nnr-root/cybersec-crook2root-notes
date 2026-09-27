#!/usr/bin/env python3
"""static-dead-nexthop — a static route outlives its next hop: the route resolves, the packet vanishes.

Used in Networking/Routing & the Network Layer/Static Routing & Default Gateways.md
("The Failure Modes Unique to Static"). Writes, next to this file:
    static-dead-nexthop.svg              animated (embedded in the note)
    static-dead-nexthop.interactive.svg  interactive (the website)
    static-dead-nexthop.yaml             sidecar

WS-014's table is the note's (default via 10.10.10.1; 10.20.0.0/24 via
10.10.10.254, proto static), and the three answers are the note's diagnosis of
a dead next hop. The route lookup is computed with longest-prefix match, so
the drawing shows the packet going where the table actually sends it.

    python3 assets/networking/static-dead-nexthop.py
"""
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "static-dead-nexthop"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

TABLE = [(ipaddress.ip_network("0.0.0.0/0"), "10.10.10.1", "dhcp"),
         (ipaddress.ip_network("10.20.0.0/24"), "10.10.10.254", "static")]
DST = ipaddress.ip_address("10.20.0.5")
NEXT = max((r for r in TABLE if DST in r[0]), key=lambda r: r[0].prefixlen)
assert NEXT[1] == "10.10.10.254" and NEXT[2] == "static"
ALIVE = {"10.10.10.1": True, "10.10.10.254": False}          # the note's scenario: .254 is down
DIAG = [("ip route get 10.20.0.5", f"10.20.0.5 via {NEXT[1]}", "a route exists", False),
        (f"ip neigh show {NEXT[1]}", f"{NEXT[1]} FAILED", "nobody answers ARP", True),
        (f"ping -c 2 {NEXT[1]}", "2 sent, 0 received · 100% loss", "the next hop is gone", True)]

# ---- geometry ------------------------------------------------------------------------
SEG_Y = 196
WX, GX, SX = 100, 330, 548
HY0, HY1 = 110, 162
RY0, RY1 = 226, 276
NETY = 316
DG_Y = 392

CSS = """
    .host    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .dead    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .seg     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 3; stroke-linecap: round; }
    .drop    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .drop-d  { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; stroke-dasharray: 3 3; }
    .path-a  { stroke: $ACC; stroke-width: 2; fill: none; }
    .x-mark  { stroke: $ACC; stroke-width: 2.25; stroke-linecap: round; fill: none; }
    .tbl     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-hl  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; }
    .d-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .d-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .t-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .t-v     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .t-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .seg-l   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .cmd     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .out     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .out-a   { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .gl      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .gl-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .drow    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "A static route outlives its next hop: the route resolves, the packet vanishes"
DESC = ("WS-014's routing table has a default route via 10.10.10.1 and a static route for 10.20.0.0/24 via "
        "10.10.10.254. The router at 10.10.10.254 has failed. A packet for 10.20.0.5 matches the static route and is "
        "sent towards 10.10.10.254 anyway, and disappears. The three checks from the note, in order: ip route get "
        "10.20.0.5 answers via 10.10.10.254, so the route is intact; ip neigh show 10.10.10.254 answers FAILED, so "
        "nothing answers ARP at that address; ping 10.10.10.254 loses every packet. The route's health and the next "
        "hop's health are different facts, and a static route never checks the second.")

T = 15.0
PH = [(0.4, 3.4), (3.4, 6.2), (6.2, 8.8), (8.8, 11.4), (11.4, 14.6)]


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">A route is a claim, not a measurement '
          '<tspan class="sub" dx="8">the next hop died; the table did not notice</tspan></text>')
    # the segment
    d.add(f'<line class="seg" x1="60" y1="{SEG_Y}" x2="660" y2="{SEG_Y}"/>')
    d.text(660, SEG_Y - 8, "VLAN 10", "seg-l", "end")
    # WS-014 and its table
    d.add(f'<g id="{d.p}n-ws">')
    d.add(f'<line class="drop" x1="{WX}" y1="{HY1}" x2="{WX}" y2="{SEG_Y}"/>', 4)
    d.add(f'<rect class="host hl" x="{WX - 50.5}" y="{HY0 + .5}" width="101" height="{HY1 - HY0 - 1}" rx="6"/>', 4)
    d.add(f'<text class="d-n" x="{WX}" y="{HY0 + 22}" text-anchor="middle">WS-014</text>', 4)
    d.add(f'<text class="d-a mono" x="{WX}" y="{HY0 + 38}" text-anchor="middle">10.10.10.14</text>', 4)
    d.add('</g>')
    tx0, tw = 176, 336
    d.add(f'<rect class="tbl" x="{tx0 + .5}" y="{HY0 - 18.5}" width="{tw}" height="70" rx="6"/>')
    d.add(f'<text class="t-h" x="{tx0 + 12}" y="{HY0 - 2}">WS-014 · ip route</text>')
    for i, (net, nh, proto) in enumerate(TABLE):
        y = HY0 + 18 + i * 22
        mine = (net, nh, proto) == NEXT
        if mine:
            d.add(f'<rect class="row-hl" x="{tx0 + 1}" y="{y - 14}" width="{tw - 1}" height="20"/>')
        name = "default" if net.prefixlen == 0 else str(net)
        d.add(f'<text class="{"t-v" if mine else "t-q"} mono" x="{tx0 + 12}" y="{y}">{name} via {nh}  proto {proto}</text>')
    # the two routers
    for key, x, name, sub, alive in (("gw", GX, "gateway", "10.10.10.1", True), ("r254", SX, "next hop", "10.10.10.254", False)):
        d.add(f'<g id="{d.p}n-{key}">')
        d.add(f'<line class="{"drop" if alive else "drop-d"}" x1="{x}" y1="{SEG_Y}" x2="{x}" y2="{RY0}"/>', 4)
        d.add(f'<rect class="{"host" if alive else "dead"} hl" x="{x - 55.5}" y="{RY0 + .5}" width="111" height="{RY1 - RY0 - 1}" rx="6"/>', 4)
        d.add(f'<text class="d-n" x="{x}" y="{RY0 + 21}" text-anchor="middle">{name}</text>', 4)
        d.add(f'<text class="d-a mono" x="{x}" y="{RY0 + 37}" text-anchor="middle">{sub}</text>', 4)
        d.add('</g>')
    d.add(f'<path class="x-mark" d="{x_mark(SX + 44, RY0 + 12, 6)}"/>')
    # the network beyond .254
    d.add(f'<line class="drop-d" x1="{SX}" y1="{RY1}" x2="{SX}" y2="{NETY}"/>')
    d.add(f'<rect class="dead" x="{SX - 55.5}" y="{NETY + .5}" width="111" height="34" rx="6"/>')
    d.text(SX, NETY + 22, "10.20.0.0/24", "d-a mono", "middle")
    # the packet's path, drawn once it has been sent
    if g_open(d, c("hold", 2)):
        d.add(f'<path class="path-a" d="M{WX} {HY1} V{SEG_Y - 4} H{SX} V{RY0 - 2}"/>', 4)
        d.add(f'<text class="gl-a" x="{(WX + SX) / 2}" y="{SEG_Y - 10}" text-anchor="middle">to 10.20.0.5, via .254 — and gone</text>', 4)
        d.add('</g>')
    if tl:
        d.add(f'<circle class="{tl.move("p1", 0.8, 2.6, SX - WX)}" cx="{WX}" cy="{SEG_Y}" r="5"/>')
        d.add(f'<circle class="{tl.move("p2", 3.6, 4.4, 0, RY0 - SEG_Y - 4)}" cx="{SX}" cy="{SEG_Y}" r="5"/>')
    # the three checks
    d.text(40, DG_Y - 12, "three questions, asked separately", "t-h")
    for i, (cmd, out, gloss, bad) in enumerate(DIAG):
        y = DG_Y + i * 36
        if not g_open(d, c("hold", 3 + i)):
            continue
        d.add(f'<g id="{d.p}q-{i}">', 4)
        d.add(f'<rect class="drow hl" x="40.5" y="{y + .5}" width="639" height="29" rx="5"/>', 6)
        d.add(f'<text class="cmd mono" x="54" y="{y + 19}">{esc(cmd)}</text>', 6)
        d.add(f'<text class="{"out-a" if bad else "out"} mono" x="262" y="{y + 19}">{esc(out)}</text>', 6)
        d.add(f'<text class="{"gl-a" if bad else "gl"}" x="666" y="{y + 19}" text-anchor="end">{esc(gloss)}</text>', 6)
        d.add('</g>', 4)
        d.add('</g>', 2)
    ry = DG_Y + 3 * 36 + 22
    if g_open(d, c("hold", 5)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The route is intact; its next hop is not. </tspan>'
              f'Only the neighbour table records the second fact.</text>', 4)
        d.add('</g>')
    return ry


def animated():
    tl = Timeline("sd-a-", T, PH)
    d = Doc(SLUG, "sd-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Match.", "10.20.0.5 matches the static /24: send to 10.10.10.254."),
            2: ("Vanish.", "The next hop is dead. The packet goes nowhere, silently."),
            3: ("Route?", "ip route get: a route exists. The configuration is intact."),
            4: ("Neighbour?", "ip neigh: FAILED. Nothing answers at 10.10.10.254."),
            5: ("Ping?", "100% loss confirms it. Static routing never asked.")},
           '<tspan class="st-b">route</tspan>: present · <tspan class="st-b">neighbour</tspan>: FAILED · '
           '<tspan class="st-b">ping</tspan>: 100% loss')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "ws": ("WS-014", "10.10.10.14", [
        ("route used", "10.20.0.0/24 via .254", "proto static: written by hand", True),
        ("checks", "nothing", "a static route never tests its next hop", True),
        ("sees", "no error", "packets leave; nothing comes back", False)]),
    "gw": ("gateway", "10.10.10.1", [
        ("status", "alive", "the default route still works", False),
        ("carries", "everything else", "not 10.20.0.0/24", False),
        ("so", "partial outage", "some destinations work, one does not", True)]),
    "r254": ("next hop", "10.10.10.254", [
        ("status", "dead", "neighbour entry FAILED", True),
        ("still in", "WS-014's table", "until a human removes it", True),
        ("a protocol", "would withdraw it", "a static route waits", False)]),
}


def interactive():
    p = "sd-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}n-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a device, or Tab to it, to see what it knows.")
    drawer(d, ct, ch, CARDS, {"ws": WX, "gw": GX, "r254": SX})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="D", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Routing & the Network Layer/Static Routing & Default Gateways.md",
                 emphasis="the path into the dead next hop, and FAILED in the neighbour check",
                 resting="the path, the three checks and the reading",
                 a11y={"animated": {"title_id": "sd-a-title", "desc_id": "sd-a-desc"},
                       "interactive": {"title_id": "sd-i-title", "desc_id": "sd-i-desc",
                                       "fields": "the three devices, keyboard focusable"}},
                 facts={"source": "the note's routes and its three-command diagnosis of a dead next hop",
                        "verified": "The generator runs the route lookup for 10.20.0.5 and asserts it selects the static route via 10.10.10.254."})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

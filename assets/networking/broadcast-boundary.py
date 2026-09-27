#!/usr/bin/env python3
"""broadcast-boundary — two pings from WS-014, and the neighbour table they leave behind.

Used in Networking/Network Foundations/Network Types & Topologies.md
("Watching the boundary appear"). Writes, next to this file:
    broadcast-boundary.svg              animated (embedded in the note)
    broadcast-boundary.interactive.svg  interactive (the website)
    broadcast-boundary.yaml             sidecar

The note's experiment, drawn: WS-014 (10.10.10.14/24) pings WS-030 on its own
VLAN and DC01 on VLAN 20. Which destination WS-014 resolves on the segment is
not drawn by hand: it is decided by the same test the kernel makes — is the
destination inside WS-014's own prefix? If so, ask the segment for it; if not,
ask for the gateway. The resulting table is asserted to be the note's
`ip neigh` output: WS-030 and the gateway, and no entry for DC01.

    python3 assets/networking/broadcast-boundary.py
"""
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, TOPO_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, up_head, down_head, esc)

SLUG = "broadcast-boundary"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

# The Thread (docs/Crook2Root Lab Topology.md)
ME = ("WS-014", ipaddress.ip_interface("10.10.10.14/24"), "00:00:5e:00:53:0e")
GW = ("gateway", ipaddress.ip_address("10.10.10.1"), "00:00:5e:00:53:01")
PEERS = [("WS-030", ipaddress.ip_address("10.10.10.30"), "00:00:5e:00:53:1e"),
         ("DC01", ipaddress.ip_address("10.10.20.10"), None)]


def resolve(dst):
    """Which address WS-014 asks its own segment for, to send to dst."""
    return dst if dst in ME[1].network else GW[1]


ASKED = [resolve(ip) for _, ip, _ in PEERS]
NEIGH = {PEERS[0][1]: PEERS[0][2], GW[1]: GW[2]}
assert ASKED == [PEERS[0][1], GW[1]], ASKED             # WS-030 asked for by name; DC01 via the gateway
assert set(ASKED) == set(NEIGH) and PEERS[1][1] not in NEIGH   # the note's `ip neigh`: two rows, no DC01

# ---- geometry ----------------------------------------------------------------------
SEG_Y = 206                       # the two segments, drawn as the shared wire they are
Z10 = (40, 452)                   # VLAN 10 zone x-range
Z20 = (508, 680)                  # VLAN 20 zone x-range
ZY0, ZY1 = 76, 238
RX = 480                          # the gateway, straddling both zones
HX = {"WS-014": 112, "WS-030": 330, "DC01": 594}
HY0, HY1 = 108, 160
TY0 = 268                         # the neighbour table
ROW = 26

CSS = TOPO_CSS + """
    .zone    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 4; }
    .zone-l  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .zone-la { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; font-weight: 600; }
    .seg     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 3; stroke-linecap: round; }
    .seg-a   { stroke: $ACC; stroke-width: 3; stroke-linecap: round; }
    .drop    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .rtr     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ask     { fill: $ACC; font-size: 11px; font-weight: 500;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .tbl     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-hl  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; }
    .ghost   { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .t-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .t-cmd   { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .t-v     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .t-g     { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .side    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .side-a  { fill: $ACC; font-size: 12px; font-weight: 600; }"""

TITLE = "Where the broadcast domain ends: two pings from WS-014 and the neighbour table they leave"
DESC = ("WS-014 (10.10.10.14/24) and WS-030 (10.10.10.30) share VLAN 10, one broadcast domain. DC01 "
        "(10.10.20.10) is on VLAN 20. The gateway, 10.10.10.1, joins the two. Step 1: to ping WS-030, WS-014 "
        "asks everyone on VLAN 10 who has 10.10.10.30; WS-030 answers, and its hardware address "
        "00:00:5e:00:53:1e enters WS-014's neighbour table. Step 2: the ping goes straight to WS-030. "
        "Step 3: DC01 is outside 10.10.10.0/24, so WS-014 never asks for it; it asks who has 10.10.10.1, "
        "the gateway answers with 00:00:5e:00:53:01, and the ping to DC01 is handed to the gateway, which "
        "forwards it into VLAN 20. Step 4: the neighbour table holds two rows, WS-030 and the gateway. "
        "Both pings succeeded, but there is no row for DC01 and never will be: that missing row is the "
        "edge of the broadcast domain, and the gateway is where a control can sit.")

# phase timing (seconds)
T = 16.0
PH = [(0.4, 4.2), (4.2, 7.8), (7.8, 12.6), (12.6, 15.6)]


def host(d, gid, x, name, ip, mac):
    d.add(f'<g id="{gid}">')
    d.add(f'<line class="drop" x1="{x}" y1="{HY1}" x2="{x}" y2="{SEG_Y}"/>', 4)
    d.add(f'<rect class="host hl" x="{x - 50.5}" y="{HY0 + .5}" width="101" height="{HY1 - HY0 - 1}" rx="6"/>', 4)
    d.add(f'<text class="h-n" x="{x}" y="{HY0 + 20}" text-anchor="middle">{esc(name)}</text>', 4)
    d.add(f'<text class="h-a mono" x="{x}" y="{HY0 + 36}" text-anchor="middle">{esc(ip)}</text>', 4)
    if mac:
        d.add(f'<text class="h-a mono" x="{x}" y="{HY0 + 49}" text-anchor="middle">{esc("…" + mac[-5:])}</text>', 4)
    d.add('</g>')


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Where the broadcast domain ends '
          '<tspan class="sub" dx="8">two pings, one neighbour table</tspan></text>')
    # zones
    for (x0, x1), lab, net in ((Z10, "VLAN 10", "10.10.10.0/24 · one broadcast domain"),
                               (Z20, "VLAN 20", "10.10.20.0/24")):
        d.add(f'<rect class="zone" x="{x0 + .5}" y="{ZY0 + .5}" width="{x1 - x0 - 1}" height="{ZY1 - ZY0 - 1}" rx="8"/>')
        d.add(f'<text class="sans" x="{x0 + 14}" y="{ZY0 + 20}"><tspan class="zone-la">{lab}</tspan>'
              f'<tspan class="zone-l mono" dx="8">{net}</tspan></text>')
    # the two segments
    d.add(f'<line class="seg" x1="{Z10[0] + 22}" y1="{SEG_Y}" x2="{RX - 38}" y2="{SEG_Y}"/>')
    d.add(f'<line class="seg" x1="{RX + 38}" y1="{SEG_Y}" x2="{Z20[1] - 22}" y2="{SEG_Y}"/>')
    # hosts
    host(d, f"{d.p}h-ws014", HX["WS-014"], ME[0], str(ME[1].ip), ME[2])
    host(d, f"{d.p}h-ws030", HX["WS-030"], PEERS[0][0], str(PEERS[0][1]), PEERS[0][2])
    host(d, f"{d.p}h-dc01", HX["DC01"], PEERS[1][0], str(PEERS[1][1]), None)
    # the gateway
    d.add(f'<g id="{d.p}h-gw">')
    d.add(f'<rect class="rtr hl" x="{RX - 37.5}" y="{SEG_Y - 25.5}" width="75" height="51" rx="6"/>', 4)
    d.add(f'<text class="h-n" x="{RX}" y="{SEG_Y - 6}" text-anchor="middle">gateway</text>', 4)
    d.add(f'<text class="h-a mono" x="{RX}" y="{SEG_Y + 10}" text-anchor="middle">{GW[1]}</text>', 4)
    d.add('</g>')

    seg_l, seg_r = Z10[0] + 22, RX - 38
    # step 1: ask the segment for WS-030
    if g_open(d, c("cur", 1)):
        d.add(f'<line class="seg-a" x1="{seg_l}" y1="{SEG_Y}" x2="{seg_r}" y2="{SEG_Y}"/>', 4)
        d.add(f'<text class="ask mono" x="{(seg_l + seg_r) / 2}" y="{SEG_Y - 12}" text-anchor="middle">'
              f'who has {PEERS[0][1]}? · to all of VLAN 10</text>', 4)
        d.add('</g>')
    # step 3: ask the segment for the gateway
    if g_open(d, c("cur", 3)):
        d.add(f'<line class="seg-a" x1="{seg_l}" y1="{SEG_Y}" x2="{seg_r}" y2="{SEG_Y}"/>', 4)
        d.add(f'<text class="ask mono" x="{(seg_l + seg_r) / 2}" y="{SEG_Y - 12}" text-anchor="middle">'
              f'who has {GW[1]}? · DC01 is off-segment</text>', 4)
        d.add('</g>')
    if tl:
        x14, x30 = HX["WS-014"], HX["WS-030"]
        tok = lambda cls, x, y: d.add(f'<circle class="{cls}" cx="{x}" cy="{y}" r="5"/>')
        tok(tl.move("ans1", 2.2, 3.2, x14 - x30), x30, SEG_Y)                  # WS-030 answers
        tok(tl.move("png1", 4.6, 5.6, x30 - x14), x14, SEG_Y)                  # echo request
        tok(tl.move("rep1", 6.0, 7.0, x14 - x30), x30, SEG_Y)                  # echo reply
        tok(tl.move("ans2", 9.4, 10.4, x14 - (RX - 38)), RX - 38, SEG_Y)       # the gateway answers
        tok(tl.move("png2", 10.6, 11.4, RX - 38 - x14), x14, SEG_Y)            # echo to the gateway
        tok(tl.move("fwd2", 11.5, 12.2, HX["DC01"] - (RX + 38)), RX + 38, SEG_Y)  # forwarded into VLAN 20

    # outcomes under the hosts
    for who, text, k in (("WS-030", "reached directly", ("hold", 2)),
                         ("DC01", f"reached via {GW[1]}", ("hold", 3))):
        if g_open(d, c(*k)):
            d.add(f'<text class="verdict-a" x="{HX[who]}" y="{SEG_Y + 24}" text-anchor="middle">{text}</text>', 4)
            d.add('</g>')
    # the neighbour table
    tw = Z10[1] - Z10[0]
    d.add(f'<rect class="tbl" x="{Z10[0] + .5}" y="{TY0 + .5}" width="{tw - 1}" height="{36 + 3 * ROW + 8}" rx="6"/>')
    d.add(f'<text class="t-cmd mono" x="{Z10[0] + 14}" y="{TY0 + 22}">WS-014$ ip neigh</text>')
    rows = [(PEERS[0][1], PEERS[0][2], ("hold", 1)), (GW[1], GW[2], ("hold", 3))]
    for i, (ip, mac, wh) in enumerate(rows):
        y = TY0 + 40 + i * ROW
        if g_open(d, c(*wh)):
            d.add(f'<rect class="row-hl" x="{Z10[0] + 1}" y="{y}" width="{tw - 2}" height="{ROW - 2}"/>', 4)
            d.add(f'<text class="t-v mono" x="{Z10[0] + 14}" y="{y + 17}" xml:space="preserve">'
                  f'{str(ip):<13}lladdr {mac}  REACHABLE</text>', 4)
            d.add('</g>')
    y = TY0 + 40 + 2 * ROW
    if g_open(d, c("hold", 4)):
        d.add(f'<rect class="ghost" x="{Z10[0] + 6.5}" y="{y + 2.5}" width="{tw - 13}" height="{ROW - 5}" rx="3"/>', 4)
        d.add(f'<text class="t-g mono" x="{Z10[0] + 14}" y="{y + 17}" xml:space="preserve">'
              f'{str(PEERS[1][1]):<13}no entry · never on this segment</text>', 4)
        d.add('</g>')
    # the reading, beside the table
    sx = Z20[0]
    lines = [("side-a", "Both pings succeeded."), ("side", "Only one destination was"),
             ("side", "asked for on the segment."), ("side", ""), ("side", "DC01 is reached through"),
             ("side", "the gateway: the one place"), ("side", "a rule can sit.")]
    if g_open(d, c("hold", 4)):
        for i, (cl, t) in enumerate(lines):
            if t:
                d.add(f'<text class="{cl}" x="{sx}" y="{TY0 + 20 + i * 17}">{esc(t)}</text>', 4)
        d.add('</g>')


def animated():
    tl = Timeline("bb-a-", T, PH)
    H = TY0 + 36 + 3 * ROW + 8 + 76
    d = Doc(SLUG, "bb-a-", W, H, TITLE, DESC, "")
    drawing(d, tl)
    tl.bar(d, 40, H - 56,
           {1: ("Ask the segment.", "WS-030 is inside 10.10.10.0/24: who has 10.10.10.30?"),
            2: ("Deliver directly.", "The ping goes straight to WS-030 and back."),
            3: ("Ask for the gateway.", "DC01 is outside the /24; only the gateway is asked for."),
            4: ("Read the table.", "Two rows. DC01 has none, and never will.")},
           '<tspan class="st-b">1</tspan> ask the segment · <tspan class="st-b">2</tspan> direct · '
           '<tspan class="st-b">3</tspan> via the gateway · <tspan class="st-b">4</tspan> two rows, not three')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "ws014": ("WS-014", f"{ME[1]}", [
        ("MAC", ME[2], "", False),
        ("its segment", str(ME[1].network), "254 hosts reachable with no router", False),
        ("asks for", "anything inside the /24", "by name, on the shared wire", True),
        ("everything else", f"via {GW[1]}", "one question, for the gateway", True)]),
    "ws030": ("WS-030", str(PEERS[0][1]), [
        ("MAC", PEERS[0][2], "", False),
        ("segment", "the same as WS-014", "one broadcast domain", True),
        ("reached", "directly", "no routing decision in between", False),
        ("in the table", "yes", "WS-014 asked for it out loud", True)]),
    "gw": ("gateway", str(GW[1]), [
        ("MAC", GW[2], "", False),
        ("role", "the only exit", "from VLAN 10 to anywhere else", True),
        ("in the table", "yes", "asked for when DC01 was pinged", False),
        ("security", "a control point", "where policy between VLANs lives", True)]),
    "dc01": ("DC01", str(PEERS[1][1]), [
        ("segment", "VLAN 20", "10.10.20.0/24", False),
        ("reached", "via the gateway", "the ping succeeded all the same", False),
        ("in the table", "never", "WS-014 has no reason to ask", True),
        ("so", "no false answer", "can be offered for it on VLAN 10", True)]),
}


def interactive():
    p = "bb-i-"
    ct, ch = TY0 + 36 + 3 * ROW + 8 + 34, 176
    H = ct + ch + 20
    d = Doc(SLUG, p, W, H, TITLE, DESC, "", role="group")
    drawing(d)
    nodeify(d, [(f"{p}h-ws014", "ws014", "WS-014, 10.10.10.14", None),
                (f"{p}h-ws030", "ws030", "WS-030, 10.10.10.30", None),
                (f"{p}h-gw", "gw", "gateway, 10.10.10.1", None),
                (f"{p}h-dc01", "dc01", "DC01, 10.10.20.10", None)])
    idle(d, ct + ch / 2 + 4, "Hover a host, or Tab to it, to see what WS-014 knows about it.")
    drawer(d, ct, ch, CARDS, {"ws014": HX["WS-014"], "ws030": HX["WS-030"], "gw": RX, "dc01": HX["DC01"]})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="D", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Network Foundations/Network Types & Topologies.md",
                 emphasis="the lit VLAN 10 wire when WS-014 asks, and the missing row for DC01",
                 resting="the finished table: two rows and the empty one, with the reading beside it",
                 a11y={"animated": {"title_id": "bb-a-title", "desc_id": "bb-a-desc"},
                       "interactive": {"title_id": "bb-i-title", "desc_id": "bb-i-desc",
                                       "fields": "the four hosts, keyboard focusable, each with a detail card"}},
                 facts={"source": "the note's two pings and `ip neigh` output; addresses from The Thread",
                        "rule": "a destination inside the host's own prefix is resolved on the segment; "
                                "anything else is sent to the gateway, and only the gateway is resolved",
                        "verified": ("The generator applies that rule to WS-030 and DC01 and asserts the "
                                     "result equals the note's table: WS-030 and 10.10.10.1, no DC01.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

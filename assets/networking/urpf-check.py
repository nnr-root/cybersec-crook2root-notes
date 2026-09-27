#!/usr/bin/env python3
"""urpf-check — reverse-path filtering: would I send the reply back out the way this packet came in?

Used in Networking/Routing & the Network Layer/Routing Security & Path Validation.md
("Source Validation: Ingress Filtering"). Writes, next to this file:
    urpf-check.svg              animated (embedded in the note)
    urpf-check.interactive.svg  interactive (the website)
    urpf-check.yaml             sidecar

A router with VLAN 10 on eth0, VLAN 20 on eth2 and its default route out eth1
receives three packets on eth0. Each verdict is computed from the router's own
table, exactly as the note defines the two modes: strict — the route back to the
source must leave by the arrival interface; loose (Linux rp_filter=2) — the
source must be reachable by some route, and a default route counts. The last
line computes the note's Linux rule: the effective setting is the larger of
conf.all and the interface's own value.

    python3 assets/networking/urpf-check.py
"""
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "urpf-check"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

TABLE = [(ipaddress.ip_network("10.10.10.0/24"), "eth0"),
         (ipaddress.ip_network("10.10.20.0/24"), "eth2"),
         (ipaddress.ip_network("0.0.0.0/0"), "eth1")]
ARRIVES = "eth0"
PACKETS = [("p1", "10.10.10.14", "WS-014, its real address"),
           ("p2", "10.10.20.10", "DC01's address, sent from VLAN 10"),
           ("p3", "192.0.2.66", "an outside address, sent from VLAN 10")]


def reverse_iface(src):
    a = ipaddress.ip_address(src)
    return max((r for r in TABLE if a in r[0]), key=lambda r: r[0].prefixlen)


def strict(src):
    return reverse_iface(src)[1] == ARRIVES


def loose(src):
    return any(ipaddress.ip_address(src) in n for n, _ in TABLE)


VERDICT = {k: (reverse_iface(s), strict(s), loose(s)) for k, s, _ in PACKETS}
assert [(v[1], v[2]) for v in VERDICT.values()] == [(True, True), (False, True), (False, True)]
ALL, IFACE = 1, 0                                            # the note's sysctl output
EFFECTIVE = max(ALL, IFACE)
assert EFFECTIVE == 1                                        # eth1 is strict despite reading 0

# ---- geometry ------------------------------------------------------------------------
RX, RY = 360, 136
IF = {"eth0": (RX - 70, RY), "eth1": (RX + 70, RY), "eth2": (RX, RY + 38)}
NETS = {"eth0": (100, RY, "VLAN 10", "10.10.10.0/24"), "eth1": (620, RY, "upstream", "default route"),
        "eth2": (RX, RY + 110, "VLAN 20", "10.10.20.0/24")}
TB_Y = 318
COLS = {"src": 54, "why": 180, "rev": 420, "strict": 560, "loose": 636}

CSS = """
    .rtr     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .net     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .wire    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .in      { stroke: $ACC; stroke-width: 2; }
    .back    { stroke: $ACC; stroke-width: 1.5; stroke-dasharray: 4 3; fill: none; }
    .head    { fill: $ACC; }
    .d-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .d-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .if      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .lab-a   { fill: $ACC; font-size: 11px; font-weight: 600;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .c       { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .c-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .ok      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .drop    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Reverse-path filtering: three packets arrive on eth0, strict and loose decide differently"
DESC = ("A router with VLAN 10 on eth0, VLAN 20 on eth2, and its default route out eth1 towards the upstream. Three "
        "packets arrive on eth0. The router asks, for each source address: would my route back to it leave by eth0? "
        "10.10.10.14, WS-014's real address: the route back is eth0, so strict and loose both pass it. 10.10.20.10, "
        "DC01's address arriving from VLAN 10: the route back is eth2, so strict drops it; loose passes it, because a "
        "route exists. 192.0.2.66, an outside address arriving from VLAN 10: the route back is the default via eth1, so "
        "strict drops it, and loose passes it, because on Linux the default route counts. On Linux the effective "
        "setting for an interface is the larger of conf.all and its own value, so all=1 with eth1=0 is still strict.")

T = 15.0
PH = [(0.4, 4.0), (4.0, 7.6), (7.6, 11.2), (11.2, 14.6)]


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Reverse-path filtering '
          '<tspan class="sub" dx="8">would the reply leave by the interface this packet came in on?</tspan></text>')
    # topology
    for key, (nx, ny, name, sub) in NETS.items():
        ix, iy = IF[key]
        if key == "eth2":
            d.add(f'<line class="wire" x1="{ix}" y1="{iy}" x2="{nx}" y2="{ny - 22}"/>')
        else:
            d.add(f'<line class="wire" x1="{ix}" y1="{iy}" x2="{nx + (55 if nx < RX else -55)}" y2="{ny}"/>')
        d.add(f'<rect class="net" x="{nx - 54.5}" y="{ny - 21.5}" width="109" height="43" rx="6"/>')
        d.text(nx, ny - 3, name, "d-n", "middle")
        d.text(nx, ny + 13, sub, "d-a mono", "middle")
    d.add(f'<g id="{d.p}n-rtr">')
    d.add(f'<rect class="rtr hl" x="{RX - 70.5}" y="{RY - 37.5}" width="141" height="75" rx="8"/>', 4)
    d.add(f'<text class="d-n" x="{RX}" y="{RY - 10}" text-anchor="middle">router</text>', 4)
    d.add(f'<text class="d-a" x="{RX}" y="{RY + 7}" text-anchor="middle">rp_filter on eth0</text>', 4)
    d.add('</g>')
    for key, (ix, iy) in IF.items():
        dx = {"eth0": 20, "eth1": -20, "eth2": 0}[key]
        dy = {"eth0": 24, "eth1": 24, "eth2": -8}[key]
        d.text(ix + dx, iy + dy, key, "if mono", "middle")
    # per packet: the arrival, and the route back
    for n, (key, src, why) in enumerate(PACKETS, start=1):
        rev, st, lo = VERDICT[key]
        k = ("only", 1) if n == 1 else ("cur", n)
        if not g_open(d, c(*k)):
            continue
        ex, ey = IF["eth0"]
        d.add(f'<line class="in" x1="{NETS["eth0"][0] + 55}" y1="{ey - 6}" x2="{ex - 8}" y2="{ey - 6}"/>', 4)
        d.add(f'<path class="head" d="M{ex} {ey - 6} l-9 -4.5 v9 z"/>', 4)
        d.add(f'<text class="lab-a mono" x="{(NETS["eth0"][0] + 55 + ex) / 2}" y="{ey - 14}" text-anchor="middle">src {src}</text>', 4)
        # the route back: the wire the reply would leave by, drawn outward from the router
        if rev[1] == "eth0":
            x0, x1, y = IF["eth0"][0] - 4, NETS["eth0"][0] + 62, RY + 8
            d.add(f'<line class="back" x1="{x0}" y1="{y}" x2="{x1 + 6}" y2="{y}"/>', 4)
            d.add(f'<path class="head" d="M{x1} {y} l9 -4.5 v9 z"/>', 4)
            lx, ly, anc = x0 - 14, y + 18, "end"
        elif rev[1] == "eth2":
            x, y0, y1 = RX + 8, IF["eth2"][1] + 2, NETS["eth2"][1] - 24
            d.add(f'<line class="back" x1="{x}" y1="{y0}" x2="{x}" y2="{y1 - 6}"/>', 4)
            d.add(f'<path class="head" d="M{x} {y1} l-4.5 -9 h9 z"/>', 4)
            lx, ly, anc = x + 10, (y0 + y1) / 2 + 4, "start"
        else:
            x0, x1, y = IF["eth1"][0] + 4, NETS["eth1"][0] - 62, RY + 8
            d.add(f'<line class="back" x1="{x0}" y1="{y}" x2="{x1 - 6}" y2="{y}"/>', 4)
            d.add(f'<path class="head" d="M{x1} {y} l-9 -4.5 v9 z"/>', 4)
            lx, ly, anc = (x0 + x1) / 2, y + 18, "middle"
        d.add(f'<text class="lab-a" x="{lx}" y="{ly}" text-anchor="{anc}">reply would leave by {rev[1]}</text>', 4)
        d.add('</g>')
    # the verdict table
    d.text(COLS["src"], TB_Y - 10, "source on eth0", "col-h")
    d.text(COLS["rev"], TB_Y - 10, "route back", "col-h")
    d.text(COLS["strict"], TB_Y - 10, "strict (1)", "col-h", "middle")
    d.text(COLS["loose"], TB_Y - 10, "loose (2)", "col-h", "middle")
    for n, (key, src, why) in enumerate(PACKETS, start=1):
        rev, st, lo = VERDICT[key]
        y = TB_Y + (n - 1) * 34
        if not g_open(d, c("hold", n)):
            continue
        d.add(f'<g id="{d.p}row-{key}">', 4)
        d.add(f'<rect class="row hl" x="40.5" y="{y + .5}" width="639" height="28" rx="5"/>', 6)
        d.add(f'<text class="c mono" x="{COLS["src"]}" y="{y + 19}">{src}</text>', 6)
        d.add(f'<text class="c-q" x="{COLS["why"]}" y="{y + 19}">{esc(why)}</text>', 6)
        d.add(f'<text class="c mono" x="{COLS["rev"]}" y="{y + 19}">{rev[1]}</text>', 6)
        d.add(f'<text class="{"ok" if st else "drop"}" x="{COLS["strict"]}" y="{y + 19}" text-anchor="middle">{"pass" if st else "drop"}</text>', 6)
        d.add(f'<text class="{"ok" if lo else "drop"}" x="{COLS["loose"]}" y="{y + 19}" text-anchor="middle">{"pass" if lo else "drop"}</text>', 6)
        d.add('</g>', 4)
        d.add('</g>', 2)
    ry = TB_Y + 3 * 34 + 26
    if g_open(d, c("hold", 4)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Loose passed every spoof here, </tspan>'
              f'because a default route can reach anything. On Linux,</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">the effective value is max(conf.all, conf.eth1) = '
              f'max({ALL}, {IFACE}) = {EFFECTIVE}: setting one interface to 0 changes nothing.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("urpf-a-", T, PH)
    d = Doc(SLUG, "urpf-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("10.10.10.14.", "The route back leaves by eth0. Both modes pass it."),
            2: ("10.10.20.10.", "The route back is eth2. Strict drops; loose passes."),
            3: ("192.0.2.66.", "Back via the default, eth1. Strict drops; loose passes."),
            4: ("The rule.", "Linux uses max(all, interface): all=1 wins.")},
           '<tspan class="st-b">strict</tspan> catches both spoofs · <tspan class="st-b">loose</tspan> catches neither here')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "rtr": ("router", "reverse-path filtering", [
        ("asks", "the route back to the source", "does it leave by eth0?", True),
        ("strict (1)", "same interface", "breaks under asymmetric routing", False),
        ("loose (2)", "any route at all", "a default route passes nearly anything", True)]),
    "p1": ("10.10.10.14", "WS-014", [
        ("route back", "10.10.10.0/24 via eth0", "the interface it arrived on", False),
        ("strict", "pass", "", False), ("loose", "pass", "", False)]),
    "p2": ("10.10.20.10", "DC01's address, from VLAN 10", [
        ("route back", "10.10.20.0/24 via eth2", "not where it arrived", True),
        ("strict", "drop", "a spoof, caught", True), ("loose", "pass", "the route exists", False)]),
    "p3": ("192.0.2.66", "an outside address, from VLAN 10", [
        ("route back", "default via eth1", "not where it arrived", True),
        ("strict", "drop", "a spoof, caught", True), ("loose", "pass", "the default route counts", False)]),
}


def interactive():
    p = "urpf-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}n-rtr", "rtr", "router", None)] +
               [(f"{p}row-{k}", k, f"packet from {CARDS[k][0]}", None) for k in ("p1", "p2", "p3")])
    idle(d, ct + ch / 2 + 4, "Hover the router or a packet, or Tab to it, to read the decision.")
    drawer(d, ct, ch, CARDS, {"rtr": RX, "p1": 90, "p2": 90, "p3": 90})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="D", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Routing & the Network Layer/Routing Security & Path Validation.md",
                 emphasis="the route back for each source, and the column where strict and loose part",
                 resting="the first packet's check and the full verdict table",
                 a11y={"animated": {"title_id": "urpf-a-title", "desc_id": "urpf-a-desc"},
                       "interactive": {"title_id": "urpf-i-title", "desc_id": "urpf-i-desc",
                                       "fields": "the router and the three packets, keyboard focusable"}},
                 facts={"source": "the note's definitions of strict and loose uRPF and its rp_filter sysctl output",
                        "linux": "rp_filter 1 = strict, 2 = loose, 0 = off; effective value = max(conf.all, conf.<iface>)",
                        "verified": ("The generator computes each packet's reverse route and both verdicts, and the "
                                     "effective rp_filter value, and asserts them.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

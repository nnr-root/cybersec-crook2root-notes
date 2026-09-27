#!/usr/bin/env python3
"""lpm-lookup — longest-prefix match, bit by bit, for the four destinations the note traces.

Used in Networking/Routing & the Network Layer/IP Forwarding & the Routing Table.md
("Longest-Prefix Match: The One Rule"), where it replaces the Mermaid flowchart.
Writes, next to this file:
    lpm-lookup.svg              animated (embedded in the note)
    lpm-lookup.interactive.svg  interactive (the website)
    lpm-lookup.yaml             sidecar

The table and the four destinations are the note's. Each decision is computed:
a route matches when the destination's first N bits equal the route's first N
bits (N = prefix length); of the matches, the longest prefix wins. The
generator asserts the note's four `ip route get` answers.

    python3 assets/networking/lpm-lookup.py
"""
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "lpm-lookup"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

ROUTES = [("default", ipaddress.ip_network("0.0.0.0/0"), "10.10.10.1"),
          ("r16", ipaddress.ip_network("10.10.0.0/16"), "10.10.10.253"),
          ("r24", ipaddress.ip_network("10.10.20.0/24"), "10.10.10.254"),
          ("r32", ipaddress.ip_network("10.10.20.50/32"), "10.10.10.252")]
DESTS = [ipaddress.ip_address(a) for a in ("10.10.20.50", "10.10.20.77", "10.10.99.5", "192.0.2.10")]


def bits(x):
    return f"{int(x):032b}"


def first_mismatch(dst, net):
    """Index of the first prefix bit where dst differs from the route, or None if it matches."""
    a, b = bits(dst), bits(net.network_address)
    for i in range(net.prefixlen):
        if a[i] != b[i]:
            return i
    return None


def lookup(dst):
    matches = [r for r in ROUTES if dst in r[1]]
    return max(matches, key=lambda r: r[1].prefixlen)


WIN = {d: lookup(d) for d in DESTS}
assert [WIN[d][2].rsplit(".", 1)[1] for d in DESTS] == ["252", "254", "253", "1"]    # the note's trace
assert all((first_mismatch(d, n) is None) == (d in n) for d in DESTS for _, n, _ in ROUTES)

# ---- geometry ------------------------------------------------------------------------
BW, OG = 10, 7
BX0 = 214
LX = 40
NHX = 566
DY = 104
R0, RH = 150, 40


def bx(i):
    return BX0 + i * BW + (i // 8) * OG


CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-m   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.07; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-w   { fill: none; stroke: $ACC; stroke-width: 1.75; }
    .dst     { fill: var(--c2r-cover, #161A1F); stroke: $ACC; stroke-width: 1; }
    .bit     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .bit-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .bit-d   { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .miss    { fill: none; stroke: $ACC; stroke-width: 1.25; }
    .plen    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.10; }
    .n       { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .n-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .nh      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .nh-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .verd    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .verd-a  { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .res     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .res-a   { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }"""

TITLE = "Longest-prefix match: four routes, four destinations, and which route wins each"
DESC = ("A routing table with four routes: the default route 0.0.0.0/0 via 10.10.10.1, 10.10.0.0/16 via "
        "10.10.10.253, 10.10.20.0/24 via 10.10.10.254, and the host route 10.10.20.50/32 via 10.10.10.252. For "
        "each destination, the destination's bits are compared with each route's network bits, up to that route's "
        "prefix length. 10.10.20.50 matches all four; the /32 is longest and wins: via .252. 10.10.20.77 fails the "
        "/32 in the last octet and wins on the /24: via .254. 10.10.99.5 fails the /24 in the third octet and wins "
        "on the /16: via .253. 192.0.2.10 fails every route except the default: via .1.")

T = 16.0
PH = [(0.4, 4.2), (4.2, 8.0), (8.0, 11.8), (11.8, 15.6)]


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Longest-prefix match '
          '<tspan class="sub" dx="8">every match is valid; the most specific one wins</tspan></text>')
    d.text(NHX, DY - 12, "next hop", "col-h")
    # the route rows (static): network bits up to the prefix, host bits blank
    for r, (key, net, nh) in enumerate(ROUTES):
        y = R0 + r * RH
        d.add(f'<g id="{d.p}route-{key}">')
        d.add(f'<rect class="row hl" x="{LX + .5}" y="{y - 3.5}" width="{680 - LX - 1}" height="{RH - 7}" rx="6"/>', 4)
        d.add(f'<text class="n mono" x="{LX + 12}" y="{y + 14}">{net}</text>', 4)
        d.add(f'<text class="n-q" x="{LX + 12}" y="{y + 27}">prefix length {net.prefixlen}</text>', 4)
        if net.prefixlen:
            d.add(f'<rect class="plen" x="{bx(0) - 3}" y="{y}" width="{bx(net.prefixlen - 1) + BW - bx(0) + 6}" '
                  f'height="{RH - 14}" rx="3"/>', 4)
        b = bits(net.network_address)
        for i in range(net.prefixlen):
            d.add(f'<text class="bit mono" x="{bx(i) + BW / 2}" y="{y + 17}" text-anchor="middle">{b[i]}</text>', 4)
        if net.prefixlen == 0:
            d.add(f'<text class="bit-q" x="{bx(0)}" y="{y + 17}">no bits to compare: matches everything</text>', 4)
        d.add(f'<text class="nh mono" x="{NHX}" y="{y + 17}">via .{nh.rsplit(".", 1)[1]}</text>', 4)
        d.add('</g>')
    # per destination: its bits, the mismatches, the winner
    for k, dst in enumerate(DESTS, start=1):
        kk = ("only", 1) if k == 1 else ("cur", k)
        if not g_open(d, c(*kk)):
            continue
        d.add(f'<rect class="dst" x="{LX + .5}" y="{DY - 3.5}" width="{680 - LX - 1}" height="{RH - 7}" rx="6"/>', 4)
        d.add(f'<text class="n mono" x="{LX + 12}" y="{DY + 14}">{dst}</text>', 4)
        d.add(f'<text class="n-q" x="{LX + 12}" y="{DY + 27}">destination</text>', 4)
        b = bits(dst)
        for i in range(32):
            d.add(f'<text class="bit-d mono" x="{bx(i) + BW / 2}" y="{DY + 17}" text-anchor="middle">{b[i]}</text>', 4)
        win = WIN[dst]
        for r, (key, net, nh) in enumerate(ROUTES):
            y = R0 + r * RH
            m = first_mismatch(dst, net)
            if m is None:
                d.add(f'<rect class="row-m" x="{LX + .5}" y="{y - 3.5}" width="{680 - LX - 1}" height="{RH - 7}" rx="6"/>', 4)
                if (key, net, nh) == win:
                    d.add(f'<rect class="row-w" x="{LX + .5}" y="{y - 3.5}" width="{680 - LX - 1}" height="{RH - 7}" rx="6"/>', 4)
                    d.add(f'<text class="verd-a" x="{NHX + 62}" y="{y + 17}">wins</text>', 4)
                else:
                    d.add(f'<text class="verd" x="{NHX + 62}" y="{y + 17}">match</text>', 4)
            else:
                d.add(f'<rect class="miss" x="{bx(m) - .5}" y="{y + 3.5}" width="{BW + 1}" height="18" rx="2"/>', 4)
                d.add(f'<text class="verd" x="{NHX + 62}" y="{y + 17}">bit {m + 1}</text>', 4)
        d.add('</g>')
    # the four answers, accumulating
    ry = R0 + len(ROUTES) * RH + 20
    d.text(LX, ry, "ip route get", "col-h")
    for k, dst in enumerate(DESTS, start=1):
        if not g_open(d, c("hold", k)):
            continue
        key, net, nh = WIN[dst]
        x = LX + (k - 1) * 160
        d.add(f'<text class="res mono" x="{x}" y="{ry + 22}">{dst}</text>', 4)
        d.add(f'<text class="res-a mono" x="{x}" y="{ry + 40}">→ via .{nh.rsplit(".", 1)[1]} (/{net.prefixlen})</text>', 4)
        d.add('</g>')
    return ry + 40


def animated():
    tl = Timeline("lpm-a-", T, PH)
    d = Doc(SLUG, "lpm-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("10.10.20.50.", "All four routes match. The /32 is longest: via .252."),
            2: ("10.10.20.77.", "The /32 fails at bit 26. The /24 wins: via .254."),
            3: ("10.10.99.5.", "The /24 fails in the third octet. The /16 wins: via .253."),
            4: ("192.0.2.10.", "Only the default matches: via .1.")},
           '<tspan class="st-b">longest match wins</tspan> · metric only breaks a tie')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


def _card(key, net, nh):
    wins = [str(dd) for dd in DESTS if WIN[dd][1] == net]
    matches = [str(dd) for dd in DESTS if dd in net]
    return (f"{net}", f"via {nh}", [
        ("compares", f"{net.prefixlen} bits", "the rest are free" if net.prefixlen < 32 else "every bit: one host", False),
        ("matches", f"{len(matches)} of 4", ", ".join(matches) if len(matches) < 3 else "almost everything", False),
        ("wins for", wins[0] if wins else "none", "the longest matching prefix" if wins else "a longer route always matched", True)])


CARDS = {key: _card(key, net, nh) for key, net, nh in ROUTES}
assert _card("r16", ROUTES[1][1], ROUTES[1][2])[2][2][1] == "10.10.99.5"


def interactive():
    p = "lpm-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}route-{k}", k, f"route {CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a route, or Tab to it, to see what it matches and when it wins.")
    drawer(d, ct, ch, CARDS, {k: 120 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Routing & the Network Layer/IP Forwarding & the Routing Table.md",
                 emphasis="the first mismatching bit on each losing route, and the winning row",
                 resting="10.10.20.50 against all four routes, with all four answers listed",
                 a11y={"animated": {"title_id": "lpm-a-title", "desc_id": "lpm-a-desc"},
                       "interactive": {"title_id": "lpm-i-title", "desc_id": "lpm-i-desc",
                                       "fields": "the four routes, keyboard focusable"}},
                 facts={"source": "the note's four-route table and its ip route get trace",
                        "rule": "a route matches when the first N bits agree (N = prefix length); longest match wins",
                        "verified": "The generator computes every match and winner and asserts the note's four next hops."})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

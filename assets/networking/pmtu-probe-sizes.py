#!/usr/bin/env python3
"""pmtu-probe-sizes — a PMTU black hole measured in bytes: which packets fit, and where the limit hides.

Used in Networking/Network Analysis & Troubleshooting/Structured Network Troubleshooting.md
("One fault, worked divide-and-conquer"). Writes, next to this file:
    pmtu-probe-sizes.svg              static (embedded in the note)
    pmtu-probe-sizes.interactive.svg  interactive (the website)
    pmtu-probe-sizes.yaml             sidecar

The two Don't-Fragment probes and their results are parsed from the note. The generator
builds every packet from its headers — IPv4 20 bytes, ICMP 8, TCP 20 — and draws each on
one size axis against the 1,500-byte Ethernet MTU: the default ping (56 bytes of data),
the 1,400-byte probe that gets through, the 1,472-byte probe that vanishes, and a
full-size TCP segment of the large response (MSS 1,460 on a 1,500-byte link). It asserts
the note's arithmetic (1400 + 28 = 1,428, 1472 + 28 = 1,500) and derives the bracket the
evidence allows: the path's limit is at least 1,428 and below 1,500.

    python3 assets/networking/pmtu-probe-sizes.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "pmtu-probe-sizes"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Network Analysis & Troubleshooting/Structured Network Troubleshooting.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

IP, ICMP, TCP = 20, 8, 20
LINK_MTU = 1500
MSS = LINK_MTU - IP - TCP

probe = re.search(r"ping -M do -s (\d+) -c 2 (\S+)\nping -M do -s (\d+) -c 2 \S+\n```\n\n```text\n"
                  r"2 packets transmitted, (\d+) received.*\n2 packets transmitted, (\d+) received", TEXT)
BIG, HOST, SMALL, BIG_RX, SMALL_RX = int(probe[1]), probe[2], int(probe[3]), int(probe[4]), int(probe[5])
assert (BIG, SMALL, BIG_RX, SMALL_RX) == (1472, 1400, 0, 2)
assert HOST == "203.0.113.20" and "a 64-byte ping proves reachability" in TEXT
assert BIG + IP + ICMP == LINK_MTU and SMALL + IP + ICMP == 1428
assert MSS == 1460
LO, HI = SMALL + IP + ICMP, BIG + IP + ICMP          # the limit L satisfies LO <= L < HI

ROWS = [  # key, label, command-ish, parts [(name, bytes)], passes
    ("ping", "default ping", "ping", [("IP", IP), ("ICMP", ICMP), ("data", 56)], True),
    ("p1400", "DF probe, -s 1400", f"ping -M do -s {SMALL}", [("IP", IP), ("ICMP", ICMP), ("data", SMALL)], True),
    ("p1472", "DF probe, -s 1472", f"ping -M do -s {BIG}", [("IP", IP), ("ICMP", ICMP), ("data", BIG)], False),
    ("seg", "large response segment", "GET /orders", [("IP", IP), ("TCP", TCP), ("data", MSS)], False),
]
for _, _, _, parts, ok in ROWS:
    total = sum(b for _, b in parts)
    assert ok == (total <= LO)                                   # arrives exactly when at or under the proven bound
assert [sum(b for _, b in r[3]) for r in ROWS] == [84, 1428, 1500, 1500]

# ---- geometry ------------------------------------------------------------------------
TOP = 104
RH = 48
X0, X1 = 208, 556
SZX, RX = 606, 618                    # size and result columns
MAXB = 1600
BH = 18


def bx(b):
    return X0 + (X1 - X0) * b / MAXB


CSS = """
    .grid    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .mtu     { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.25; stroke-dasharray: 4 3; }
    .band    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1; stroke-dasharray: 2 3; }
    .hdr     { fill: var(--c2r-muted, #9BA3AF); fill-opacity: 0.35; stroke: none; }
    .dat     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .dat-x   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .hit     { fill: transparent; }
    .lab     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .cmd     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .sz      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .ok      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .bad     { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ann     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .ann-a   { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "A PMTU black hole in bytes: packets up to 1,428 bytes arrive, 1,500-byte packets vanish, and the limit lies between"
DESC = ("Four packets drawn to scale on one size axis, each split into its headers and its data, against the "
        "1,500-byte MTU of the local Ethernet link. The default ping is 84 bytes: 20 of IP, 8 of ICMP and 56 of data. "
        "It arrives. The Don't-Fragment probe with 1,400 bytes of data is 1,428 bytes and arrives. The probe with "
        "1,472 bytes of data is exactly 1,500 bytes and vanishes, with no ICMP message coming back. A full-size TCP "
        "segment of the large response is also 1,500 bytes — 20 of IP, 20 of TCP and 1,460 of data — and vanishes "
        "the same way. So somewhere on the path the limit is at least 1,428 bytes and less than 1,500, and every "
        "packet above it is dropped silently.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Which packets fit '
          '<tspan class="sub" dx="8">four packets to scale · headers shaded · Don\'t Fragment set</tspan></text>')
    bot = TOP + len(ROWS) * RH
    for b in range(0, MAXB + 1, 400):
        d.add(f'<line class="grid" x1="{bx(b):.1f}" y1="{TOP - 8}" x2="{bx(b):.1f}" y2="{bot}"/>')
        d.text(bx(b), bot + 14, f"{b:,}", "ax mono", "middle")
    d.text(X1, bot + 30, "bytes on the wire (IP packet)", "ax", "end")
    # the band the evidence allows
    d.add(f'<rect class="band" x="{bx(LO):.1f}" y="{TOP - 8}" width="{bx(HI) - bx(LO):.1f}" height="{bot - TOP + 8}"/>')
    d.add(f'<line class="mtu" x1="{bx(LINK_MTU):.1f}" y1="{TOP - 24}" x2="{bx(LINK_MTU):.1f}" y2="{bot}"/>')
    d.text(bx(LINK_MTU) + 4, TOP - 28, f"link MTU {LINK_MTU:,}", "ann")
    d.text(bx(LO) - 4, TOP - 28, "path limit: somewhere in here", "ann-a", "end")
    for r, (key, lab, cmd, parts, ok) in enumerate(ROWS):
        y = TOP + r * RH
        cy = y + 12
        total = sum(b for _, b in parts)
        d.add(f'<g id="{d.p}r-{key}">')
        d.add(f'<rect class="hit" x="40" y="{y - 4}" width="640" height="{RH - 4}"/>', 4)
        d.add(f'<text class="lab" x="40" y="{cy + 2}">{esc(lab)}</text>', 4)
        d.add(f'<text class="cmd mono" x="40" y="{cy + 17}">{esc(cmd)}</text>', 4)
        x = bx(0)
        for name, b in parts:
            w = bx(b) - bx(0)
            cls = "hdr" if name != "data" else ("dat" if ok else "dat-x")
            d.add(f'<rect class="{cls} hl" x="{x:.1f}" y="{cy - BH / 2 + 3}" width="{w:.1f}" height="{BH}" rx="1.5"/>', 4)
            x += w
        d.add(f'<text class="sz mono" x="{SZX}" y="{cy + 7}" text-anchor="end">{total:,}</text>', 4)
        d.add(f'<text class="{"ok" if ok else "bad"}" x="{RX}" y="{cy + 7}">{"arrives" if ok else "dropped"}</text>', 4)
        d.add('</g>')
    ry = bot + 62
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The small ping passing proved nothing about size. </tspan>'
          f'Two probes bracket the limit between</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">{LO:,} and {HI - 1:,} bytes, and every full-size segment of the large response sits above it.</text>')
    return ry + 20


CARDS = {
    "ping": ("The default ping", "84 bytes", [
        ("makeup", "20 IP + 8 ICMP + 56", "what \"64 bytes from\" counts, plus IP", False),
        ("result", "arrives", "reachability, nothing about size", False)]),
    "p1400": ("DF probe, -s 1400", f"{LO:,} bytes", [
        ("makeup", "20 IP + 8 ICMP + 1,400", "Don't Fragment set", False),
        ("result", "arrives", "so the limit is at least this", True)]),
    "p1472": ("DF probe, -s 1472", f"{HI:,} bytes", [
        ("makeup", "20 IP + 8 ICMP + 1,472", "exactly the link MTU", False),
        ("result", "vanishes", "no \"fragmentation needed\" returns", True),
        ("so", f"limit < {HI:,}", "somewhere on the path, silently", True)]),
    "seg": ("A full-size response segment", f"{LINK_MTU:,} bytes", [
        ("makeup", f"20 IP + 20 TCP + {MSS:,}", "MSS for a 1,500-byte link", False),
        ("result", "dropped", "every one: the page never arrives", True),
        ("the fix", "let ICMP 3/4 through", "or clamp the MSS below the limit", False)]),
}


def static():
    d = Doc(SLUG, "pms-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "pms-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a packet, or Tab to it, to see what it is made of.")
    drawer(d, ct, ch, CARDS, {k: 110 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the band between 1,428 and 1,500 bytes where the path's limit must lie",
                 resting="all four packets (static asset)",
                 a11y={"static": {"title_id": "pms-s-title", "desc_id": "pms-s-desc"},
                       "interactive": {"title_id": "pms-i-title", "desc_id": "pms-i-desc",
                                       "fields": "the four packets, keyboard focusable"}},
                 facts={"source": "the note's two Don't-Fragment probes and their results, parsed from the note",
                        "sizes": "IPv4 20, ICMP 8, TCP 20; Ethernet MTU 1,500 so MSS 1,460",
                        "verified": ("The generator asserts 1400 + 28 = 1,428 arrives, 1472 + 28 = 1,500 is lost, "
                                     "and derives the bound 1,428 <= limit < 1,500 from those two results.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

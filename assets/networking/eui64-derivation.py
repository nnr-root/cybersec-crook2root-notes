#!/usr/bin/env python3
"""eui64-derivation — how WS-014's MAC becomes its IPv6 interface identifier, and back.

Used in Networking/Addressing & Subnetting/IPv6 Addressing.md ("Reading the
Configuration"). Writes, next to this file:
    eui64-derivation.svg              animated (embedded in the note)
    eui64-derivation.interactive.svg  interactive (the website)
    eui64-derivation.yaml             sidecar

Modified EUI-64 (RFC 4291 appendix A), computed from WS-014's MAC on The Thread:
split the 48-bit MAC in half, insert ff:fe, invert the universal/local bit
(0x02 of the first byte). The generator asserts the result is the stable
address in the note's `ip -6 addr` output, and that running the steps
backwards recovers the MAC — the note's privacy point.

    python3 assets/networking/eui64-derivation.py
"""
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "eui64-derivation"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

MAC = bytes.fromhex("00005e00530e")                       # WS-014
PREFIX = ipaddress.ip_network("2001:db8:acad:10::/64")    # the note's advertised prefix
EUI = MAC[:3] + b"\xff\xfe" + MAC[3:]
IID = bytes([EUI[0] ^ 0x02]) + EUI[1:]
ADDR = ipaddress.ip_address(int(PREFIX.network_address) | int.from_bytes(IID, "big"))
assert str(ADDR) == "2001:db8:acad:10:200:5eff:fe00:530e"           # the note's stable address


def mac_from_iid(iid):
    b = bytes([iid[0] ^ 0x02]) + iid[1:]
    assert b[3:5] == b"\xff\xfe"
    return b[:3] + b[5:]


assert mac_from_iid(IID) == MAC                                     # one line of arithmetic, backwards
UL_BEFORE, UL_AFTER = MAC[0] >> 1 & 1, IID[0] >> 1 & 1
assert (UL_BEFORE, UL_AFTER) == (0, 1)

# ---- geometry ------------------------------------------------------------------------
LX = 40
CW, CG = 56, 6                 # byte cell, gap
CX0 = 180
RH = 50
TOP = 100


def cx(slot):
    return CX0 + slot * (CW + CG)


CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .slot    { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .hx      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; }
    .hx-a    { fill: $ACC; font-size: 13px; font-weight: 600; }
    .n       { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .n-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .bits    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .bits-a  { fill: $ACC; font-size: 12px; font-weight: 600; }
    .note    { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .note-a  { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .addr    { fill: var(--c2r-text, #E6E8EE); font-size: 14px; }
    .addr-q  { fill: var(--c2r-muted, #9BA3AF); font-size: 14px; }
    .addr-a  { fill: $ACC; font-size: 14px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Modified EUI-64: from WS-014's MAC to its IPv6 address, and back again"
DESC = ("WS-014's MAC address, 00:00:5e:00:53:0e, is split into two halves, 00:00:5e and 00:53:0e. Step 2: ff:fe is "
        "inserted between them, making eight bytes. Step 3: the universal/local bit of the first byte is inverted, "
        "so 00 becomes 02. The result, 0200:5eff:fe00:530e, is the interface identifier. Step 4: joined to the "
        "advertised prefix 2001:db8:acad:10::/64 it gives 2001:db8:acad:10:200:5eff:fe00:530e, the stable address "
        "in the note's output. Step 5: reversing the three steps recovers 00:00:5e:00:53:0e from any packet that "
        "carries the address, which is why EUI-64 makes a host trackable.")

T = 16.0
PH = [(0.4, 3.0), (3.0, 5.6), (5.6, 8.6), (8.6, 11.8), (11.8, 15.6)]

# row: key, label, sub, slots {slot: (byte, accent)}, phase
ROWS = [("mac", "MAC", "WS-014", {0: (MAC[0], 0), 1: (MAC[1], 0), 2: (MAC[2], 0), 5: (MAC[3], 0), 6: (MAC[4], 0), 7: (MAC[5], 0)}, 1),
        ("fffe", "insert ff:fe", "in the middle", {i: (EUI[i], i in (3, 4)) for i in range(8)}, 2),
        ("flip", "flip U/L", "bit 0x02 of byte 1", {i: (IID[i], i == 0) for i in range(8)}, 3)]


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Modified EUI-64 '
          '<tspan class="sub" dx="8">a MAC address, rebuilt as the last 64 bits of an IPv6 address</tspan></text>')
    for r, (key, lab, sub, slots, ph) in enumerate(ROWS):
        y = TOP + r * RH
        if not g_open(d, c("hold", ph)):
            continue
        d.add(f'<g id="{d.p}row-{key}">', 4)
        d.add(f'<text class="n" x="{LX}" y="{y + 16}">{esc(lab)}</text>', 6)
        d.add(f'<text class="n-q" x="{LX}" y="{y + 31}">{esc(sub)}</text>', 6)
        for s in range(8):
            if s in slots:
                b, acc = slots[s]
                d.add(f'<rect class="{"cell-a" if acc else "cell"} hl" x="{cx(s) + .5}" y="{y + .5}" width="{CW - 1}" '
                      f'height="35" rx="4"/>', 6)
                d.add(f'<text class="{"hx-a" if acc else "hx"} mono" x="{cx(s) + CW / 2}" y="{y + 23}" '
                      f'text-anchor="middle">{b:02x}</text>', 6)
            else:
                d.add(f'<rect class="slot" x="{cx(s) + .5}" y="{y + .5}" width="{CW - 1}" height="35" rx="4"/>', 6)
        d.add('</g>', 4)
        d.add('</g>', 2)
    # the bit that flips, under the flip row
    yb = TOP + 3 * RH - 4
    if g_open(d, c("hold", 3)):
        d.add(f'<text class="bits mono" x="{cx(0)}" y="{yb + 10}" xml:space="preserve">{MAC[0]:08b} → '
              f'{IID[0]:06b}<tspan class="bits-a">{IID[0] >> 1 & 1}</tspan>{IID[0] & 1}</text>', 4)
        d.add(f'<text class="note" x="{cx(3) - 20}" y="{yb + 10}">the universal/local bit: 0 on a vendor MAC, '
              f'<tspan class="note-a">inverted to 1</tspan></text>', 4)
        d.add('</g>')
    # the address
    ya = yb + 50
    if g_open(d, c("hold", 4)):
        d.add(f'<g id="{d.p}row-addr">', 4)
        d.add(f'<text class="n" x="{LX}" y="{ya}">address</text>', 6)
        d.add(f'<text class="n-q" x="{LX}" y="{ya + 15}">prefix + identifier</text>', 6)
        pre = str(PREFIX.network_address).rstrip(":")
        iid = str(ADDR)[len(pre):]
        d.add(f'<text class="mono" x="{cx(0)}" y="{ya + 4}"><tspan class="addr-q">{pre}</tspan>'
              f'<tspan class="addr-a">{iid}</tspan></text>', 6)
        d.add(f'<text class="n-q" x="{cx(0)}" y="{ya + 24}">/64 from the router advertisement · '
              f'the last 64 bits from the MAC</text>', 6)
        d.add('</g>', 4)
        d.add('</g>', 2)
    ry = ya + 58
    if g_open(d, c("hold", 5)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Run it backwards: </tspan>'
              f'drop ff:fe, flip the bit, and any packet from this address names 00:00:5e:00:53:0e.</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">The same card, on every network the host joins — '
              f'which is what privacy extensions exist to prevent.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("eui-a-", T, PH)
    d = Doc(SLUG, "eui-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Split.", "WS-014's MAC in two halves: 00:00:5e | 00:53:0e."),
            2: ("Insert.", "ff:fe goes in the middle: eight bytes."),
            3: ("Flip.", "The universal/local bit of the first byte: 00 → 02."),
            4: ("Join.", "Prefix from the router, identifier from the MAC."),
            5: ("Reverse.", "One line of arithmetic recovers the MAC.")},
           '<tspan class="st-b">split</tspan> · insert <tspan class="st-b">ff:fe</tspan> · '
           'flip <tspan class="st-b">0x02</tspan> · join the /64 · and it runs backwards')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "mac": ("MAC address", "00:00:5e:00:53:0e", [
        ("belongs to", "WS-014", "its network card", False),
        ("first half", "00:00:5e", "the vendor block (OUI)", False),
        ("U/L bit", "0", "universally administered", True)]),
    "fffe": ("insert ff:fe", "48 → 64 bits", [
        ("why", "the identifier is 64 bits", "a MAC has only 48", False),
        ("where", "between the halves", "00:00:5e:ff:fe:00:53:0e", True),
        ("tell-tale", "ff:fe in the middle", "how you spot EUI-64 in an address", True)]),
    "flip": ("flip the U/L bit", "0x02 of the first byte", [
        ("before", "00000000", "the MAC's first byte", False),
        ("after", "00000010", "so 00 becomes 02", True),
        ("written", "0200:5eff:fe00:530e", "leading zero dropped: 200:…", False)]),
    "addr": ("the address", "2001:db8:acad:10:200:5eff:fe00:530e", [
        ("prefix", "2001:db8:acad:10::/64", "from the router advertisement", False),
        ("identifier", "200:5eff:fe00:530e", "from the MAC", True),
        ("so", "trackable everywhere", "the identifier travels with the card", True)]),
}


def interactive():
    p = "eui-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}row-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a step, or Tab to it, to read what it does.")
    drawer(d, ct, ch, CARDS, {k: 90 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Addressing & Subnetting/IPv6 Addressing.md",
                 emphasis="the inserted ff:fe and the flipped bit",
                 resting="all steps, the address, and the reverse reading",
                 a11y={"animated": {"title_id": "eui-a-title", "desc_id": "eui-a-desc"},
                       "interactive": {"title_id": "eui-i-title", "desc_id": "eui-i-desc",
                                       "fields": "the four steps, keyboard focusable"}},
                 facts={"source": "RFC 4291 appendix A (modified EUI-64); WS-014's MAC from The Thread; the note's prefix",
                        "verified": ("The generator derives the address from the MAC, asserts it equals the note's "
                                     "stable address, and asserts that reversing the steps recovers the MAC.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

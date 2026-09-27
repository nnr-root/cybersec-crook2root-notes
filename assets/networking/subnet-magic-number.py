#!/usr/bin/env python3
"""subnet-magic-number — which subnet holds 10.10.203.77/20, worked in bits and on the octet's number line.

Used in Networking/Addressing & Subnetting/Subnetting & CIDR.md ("The Magic
Number Method"). Writes, next to this file:
    subnet-magic-number.svg              animated (embedded in the note)
    subnet-magic-number.interactive.svg  interactive (the website)
    subnet-magic-number.yaml             sidecar

The note's second worked example, computed rather than drawn: the mask, the
block size (256 minus the mask's interesting octet), the network with every
host bit cleared, and the broadcast with every host bit set. The generator
asserts the note's answers and its ipcalc output (10.10.192.0, 10.10.207.255,
4094 hosts), and draws the third octet to scale, so the /24 a classful reflex
would scan shows up as the sliver it is.

    python3 assets/networking/subnet-magic-number.py
"""
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "subnet-magic-number"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

ADDR = ipaddress.ip_interface("10.10.203.77/20")
NET = ADDR.network
PLEN = NET.prefixlen
MASK = NET.netmask
OCT = PLEN // 8                               # the interesting octet (0-based): where the mask changes
BLOCK = 256 - int(str(MASK).split(".")[OCT])
LO = int(str(NET.network_address).split(".")[OCT])
HI = LO + BLOCK - 1
VAL = int(str(ADDR.ip).split(".")[OCT])
assert (str(NET.network_address), str(NET.broadcast_address), NET.num_addresses - 2) == ("10.10.192.0", "10.10.207.255", 4094)
assert (OCT, BLOCK, LO, HI) == (2, 16, 192, 207) and LO <= VAL <= HI
GUESS = ipaddress.ip_network("10.10.203.0/24")        # the classful reflex the note warns about
assert GUESS.num_addresses * BLOCK == NET.num_addresses   # the guess is one sixteenth of the real subnet

ROWS = [("addr", "address", ADDR.ip, None),
        ("mask", "mask /20", MASK, None),
        ("net", "network", NET.network_address, "host bits → 0"),
        ("bcast", "broadcast", NET.broadcast_address, "host bits → 1")]

# ---- geometry ------------------------------------------------------------------------
BW, OG = 10, 8
BX0 = 180
LX = 40
VX = 548
TOP = 112
RH = 40
NL_X0, NL_X1 = 40, 680
NL_Y = TOP + len(ROWS) * RH + 86
PX = (NL_X1 - NL_X0) / 256


def bx(i):
    return BX0 + i * BW + (i // 8) * OG


def nlx(v):
    return NL_X0 + v * PX


CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .net     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.08; }
    .bnd     { stroke: $ACC; stroke-width: 1.25; }
    .bit     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .bit-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .bit-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .n       { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .n-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .val     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .val-a   { fill: $ACC; font-size: 12px; font-weight: 600; }
    .lab     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .lab-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .axis    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .tick    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .blk     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .blk-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.18; stroke: $ACC; stroke-width: 1.25; }
    .guess   { fill: var(--c2r-text, #E6E8EE); }
    .mark    { stroke: var(--c2r-text, #E6E8EE); stroke-width: 1.5; }
    .calc    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .calc-a  { fill: $ACC; font-size: 12px; font-weight: 600; }"""

TITLE = "Which subnet holds 10.10.203.77/20: the magic-number method, in bits and to scale"
DESC = ("10.10.203.77 with a /20 mask, 255.255.240.0. The mask changes from ones to zeros inside the third octet, so "
        "that octet is the interesting one: block size is 256 minus 240, which is 16. Clearing every host bit gives "
        "the network, 10.10.192.0; setting every host bit gives the broadcast, 10.10.207.255, for 4,094 usable hosts. "
        "On a number line of the third octet, drawn to scale in blocks of 16, 203 falls in the block from 192 to "
        "207. The /24 a classful reflex would scan, 10.10.203.0/24, is one sixteenth of the real subnet.")

T = 16.0
PH = [(0.4, 3.0), (3.0, 5.8), (5.8, 8.6), (8.6, 11.4), (11.4, 15.6)]
WHEN = {"addr": ("hold", 1), "mask": ("hold", 2), "net": ("hold", 3), "bcast": ("hold", 4)}


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">The magic number '
          '<tspan class="sub" dx="8">10.10.203.77/20 · which subnet is it in?</tspan></text>')
    y_end = TOP + len(ROWS) * RH
    xb = bx(PLEN) - OG / 2 if PLEN % 8 == 0 else bx(PLEN) - 1
    d.add(f'<rect class="net" x="{bx(0) - 4}" y="{TOP - 6}" width="{xb - bx(0) + 4}" height="{y_end - TOP}" rx="4"/>')
    d.add(f'<line class="bnd" x1="{xb}" y1="{TOP - 24}" x2="{xb}" y2="{y_end - 4}"/>')
    d.text(xb + 6, TOP - 14, f"/{PLEN}: network bits | host bits", "lab-a")
    for r, (key, name, ip, note) in enumerate(ROWS):
        y = TOP + r * RH
        k = c(*WHEN[key])
        if not g_open(d, k):
            continue
        d.add(f'<g id="{d.p}row-{key}">', 4)
        d.add(f'<rect class="row hl" x="{LX + .5}" y="{y - 1.5}" width="{680 - LX - 1}" height="{RH - 7}" rx="6"/>', 6)
        d.add(f'<text class="n" x="{LX + 12}" y="{y + 15}">{esc(name)}</text>', 6)
        if note:
            d.add(f'<text class="n-q" x="{LX + 12}" y="{y + 28}">{esc(note)}</text>', 6)
        b = f"{int(ip):032b}"
        for i, ch in enumerate(b):
            host = i >= PLEN
            cls = ("bit-a" if key in ("net", "bcast") else "bit-h") if host else "bit"
            d.add(f'<text class="{cls} mono" x="{bx(i) + BW / 2}" y="{y + 20}" text-anchor="middle">{ch}</text>', 6)
        d.add(f'<text class="{"val-a" if key in ("net", "bcast") else "val"} mono" x="{VX}" y="{y + 20}">{ip}</text>', 6)
        d.add('</g>', 4)
        d.add('</g>', 2)
    # the block-size sum, beside the mask
    if g_open(d, c("hold", 2)):
        d.add(f'<text class="calc" x="40" y="{y_end + 22}">interesting octet: the {["first", "second", "third", "fourth"][OCT]} · '
              f'<tspan class="calc-a">block = 256 − {256 - BLOCK} = {BLOCK}</tspan> · the /20 spans third-octet values '
              f'{LO}–{HI}</text>', 4)
        d.add('</g>')
    # the third octet, to scale
    if g_open(d, c("hold", 5)):
        d.text(NL_X0, NL_Y - 30, "third octet, 0–255, to scale · blocks of 16", "lab")
        for v in range(0, 256, BLOCK):
            cls = "blk-a" if v == LO else "blk"
            d.add(f'<rect class="{cls}" x="{nlx(v) + .5:.1f}" y="{NL_Y - 12.5}" width="{BLOCK * PX - 1:.1f}" height="24" rx="2"/>', 4)
        for v in (0, 64, 128, 256):
            d.add(f'<text class="lab mono" x="{nlx(v):.1f}" y="{NL_Y + 30}" text-anchor="middle">{v}</text>', 4)
        d.add(f'<text class="lab-a mono" x="{nlx(LO):.1f}" y="{NL_Y + 30}" text-anchor="middle">{LO}</text>', 4)
        d.add(f'<text class="lab-a mono" x="{nlx(HI + 1):.1f}" y="{NL_Y + 30}" text-anchor="middle">{HI + 1}</text>', 4)
        # 203 and the /24 guess: one value wide
        d.add(f'<rect class="guess" x="{nlx(VAL):.1f}" y="{NL_Y - 12}" width="{PX:.2f}" height="24"/>', 4)
        d.add(f'<line class="mark" x1="{nlx(VAL) + PX / 2:.1f}" y1="{NL_Y - 22}" x2="{nlx(VAL) + PX / 2:.1f}" y2="{NL_Y - 13}"/>', 4)
        d.add(f'<text class="lab mono" x="{nlx(VAL) + PX / 2:.1f}" y="{NL_Y - 26}" text-anchor="middle">{VAL}</text>', 4)
        ry = NL_Y + 58
        d.add(f'<text class="calc" x="40" y="{ry}"><tspan class="calc-a">{NET} holds {NET.num_addresses:,} addresses. </tspan>'
              f'Scanning {GUESS} because “the third octet is {VAL}”</text>', 4)
        d.add(f'<text class="calc" x="40" y="{ry + 20}">covers the one white sliver at {VAL}: '
              f'{GUESS.num_addresses} of them, one sixteenth.</text>', 4)
        d.add('</g>')
    return NL_Y + 78


def animated():
    tl = Timeline("smn-a-", T, PH)
    d = Doc(SLUG, "smn-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("The address.", "10.10.203.77, and a /20: the boundary falls inside the third octet."),
            2: ("The mask.", "255.255.240.0. Block size: 256 − 240 = 16."),
            3: ("Network.", "Clear every host bit: 10.10.192.0."),
            4: ("Broadcast.", "Set every host bit: 10.10.207.255."),
            5: ("To scale.", "203 sits in 192–207. The /24 guess is one sixteenth.")},
           '<tspan class="st-b">block 16</tspan> · network <tspan class="st-b">10.10.192.0</tspan> · '
           'broadcast <tspan class="st-b">10.10.207.255</tspan>')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "addr": ("address", "10.10.203.77", [
        ("prefix", "/20", "20 network bits, 12 host bits", False),
        ("boundary", "inside the third octet", "4 bits in: 1100 | 1011", True),
        ("so", "203 is not the network", "the network starts lower", True)]),
    "mask": ("mask", "255.255.240.0", [
        ("interesting octet", "240", "the one that is not 255 or 0", True),
        ("block size", "256 − 240 = 16", "subnets start at multiples of 16", True),
        ("third octet", "…, 176, 192, 208, …", "203 falls after 192", False)]),
    "net": ("network", "10.10.192.0", [
        ("rule", "host bits → 0", "keep the network bits", False),
        ("names", "the subnet itself", "not assignable to a host", True),
        ("first host", "10.10.192.1", "ipcalc: HostMin", False)]),
    "bcast": ("broadcast", "10.10.207.255", [
        ("rule", "host bits → 1", "keep the network bits", False),
        ("addresses", "every host on it", "not assignable either", True),
        ("last host", "10.10.207.254", "4,094 usable in between", False)]),
}


def interactive():
    p = "smn-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 30, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}row-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a row, or Tab to it, to read how it is derived.")
    drawer(d, ct, ch, CARDS, {k: 100 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Addressing & Subnetting/Subnetting & CIDR.md",
                 emphasis="the /20 boundary inside the third octet, and the 192–207 block",
                 resting="all four rows and the to-scale number line",
                 a11y={"animated": {"title_id": "smn-a-title", "desc_id": "smn-a-desc"},
                       "interactive": {"title_id": "smn-i-title", "desc_id": "smn-i-desc",
                                       "fields": "the four rows, keyboard focusable"}},
                 facts={"source": "the note's worked example and its ipcalc output",
                        "to_scale": f"{PX:.2f} px per third-octet value",
                        "verified": ("The generator computes the block size, network and broadcast with ipaddress "
                                     "and asserts the note's values, and that the /24 guess is one sixteenth.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

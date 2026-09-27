#!/usr/bin/env python3
"""router-rewrite — the same SYN captured on both sides of the gateway.

Used in Networking/Network Foundations/Network Devices & Traffic Paths.md
("The same packet, captured on both sides of a router"). Writes, next to this file:
    router-rewrite.svg              animated (embedded in the note)
    router-rewrite.interactive.svg  interactive (the website)
    router-rewrite.yaml             sidecar

The two frames are the note's two captures of WS-014's SYN to edge
(203.0.113.10:443): on VLAN 10, 00:00:5e:00:53:0e > 00:00:5e:00:53:01, ttl 64;
on the DMZ side, 00:00:5e:00:53:02 > 00:00:5e:00:53:50, ttl 63; the same id,
addresses, ports and sequence number in both. The IPv4 header checksum is not
in the note's output, so the generator computes it (RFC 791 one's-complement
sum over the 20-byte header) for both TTLs: that is the second field a router
changes, and the only one the captures do not print.

    python3 assets/networking/router-rewrite.py
"""
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "router-rewrite"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

SRC_IP, DST_IP = (10, 10, 10, 14), (203, 0, 113, 10)
IP_ID, IP_LEN, PROTO = 41207, 60, 6


def ip_checksum(ttl):
    """RFC 791 header checksum of the SYN's 20-byte IPv4 header (DF set, no options)."""
    hdr = struct.pack("!BBHHHBBH4B4B", 0x45, 0, IP_LEN, IP_ID, 0x4000, ttl, PROTO, 0, *SRC_IP, *DST_IP)
    s = sum(struct.unpack("!10H", hdr))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return ~s & 0xFFFF


def verify(ttl, ck):
    hdr = struct.pack("!BBHHHBBH4B4B", 0x45, 0, IP_LEN, IP_ID, 0x4000, ttl, PROTO, ck, *SRC_IP, *DST_IP)
    s = sum(struct.unpack("!10H", hdr))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return s == 0xFFFF


CK = {64: ip_checksum(64), 63: ip_checksum(63)}
assert all(verify(t, c) for t, c in CK.items())
_inc = CK[64] + 0x0100
assert CK[63] == (_inc & 0xFFFF) + (_inc >> 16)       # TTL -1 → checksum +0x0100, end-around carry (RFC 1624)

IPS = "10.10.10.14 → 203.0.113.10"
# (key, header, value on VLAN 10, value on the DMZ side, group)
FIELDS = [("dmac", "dst MAC", "…53:01", "…53:50", "link"),
          ("smac", "src MAC", "…53:0e", "…53:02", "link"),
          ("ttl", "TTL", "64", "63", "moved"),
          ("ck", "checksum", f"{CK[64]:04x}", f"{CK[63]:04x}", "moved"),
          ("ips", "src → dst IP", IPS, IPS, "kept"),
          ("ports", "ports", "52418 → 443", "52418 → 443", "kept"),
          ("seq", "seq", "2419087713", "2419087713", "kept")]
CHANGED = [k for k, _, a, b, _ in FIELDS if a != b]
assert CHANGED == ["dmac", "smac", "ttl", "ck"]      # both MACs, and exactly two IP fields

# ---- geometry ------------------------------------------------------------------------
DEV = [("ws014", "WS-014", "10.10.10.14", 100), ("sw01", "SW-01", "access switch", 262),
       ("r1", "gateway", "R1 · 10.10.10.1", 452), ("edge", "edge", "203.0.113.10", 620)]
DX = {k: x for k, _, _, x in DEV}
DY0, DY1 = 84, 136
CW = {"dmac": 80, "smac": 80, "ttl": 40, "ck": 60, "ips": 196, "ports": 100, "seq": 84}
FX0 = 40
FXS = {}
_x = FX0
for k, *_ in FIELDS:
    FXS[k] = (_x, _x + CW[k])
    _x += CW[k]
assert _x == 680, _x
ROW_A, ROW_B, RH = 214, 304, 36

CSS = """
    .dev     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .wire    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .wire-a  { stroke: $ACC; stroke-width: 2; }
    .cap     { fill: var(--c2r-ground, #13171B); stroke: $ACC; stroke-width: 1.5; }
    .cap-l   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .d-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .d-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .d-r     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell-c  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.10; stroke: $ACC; stroke-width: 1.25; }
    .f-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .f-v     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .f-va    { fill: $ACC; font-size: 11.5px; font-weight: 500; }
    .row-l   { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .grp     { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .grp-a   { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .rule    { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.55; stroke-width: 1; fill: none; }
    .rule-a  { stroke: $ACC; stroke-width: 1; fill: none; }"""

TITLE = "The same SYN on both sides of the gateway: what a router rewrites"
DESC = ("WS-014 sends a SYN to edge, 203.0.113.10 port 443, through the access switch SW-01 and the gateway R1. "
        "Captured on VLAN 10 the frame reads: destination MAC 00:00:5e:00:53:01, source 00:00:5e:00:53:0e, TTL 64, "
        f"header checksum {CK[64]:04x}. Captured on the DMZ side of the gateway it reads: destination MAC "
        f"00:00:5e:00:53:50, source 00:00:5e:00:53:02, TTL 63, header checksum {CK[63]:04x}. The switch rewrote "
        "nothing. The router built a new frame, so both hardware addresses changed, and moved exactly two IP "
        "fields, the TTL and the checksum. The IP addresses 10.10.10.14 to 203.0.113.10, the ports 52418 to 443 "
        "and the sequence number 2419087713 are identical in both captures.")

T = 15.0
PH = [(0.4, 3.4), (3.4, 6.4), (6.4, 10.4), (10.4, 14.6)]


def frame_row(d, y, label, side, tl, k):
    if not g_open(d, k):
        return
    d.add(f'<text class="row-l" x="{FX0}" y="{y - 8}">{esc(label)}</text>', 4)
    for key, head, a, b, grp in FIELDS:
        x0, x1 = FXS[key]
        v = a if side == "a" else b
        changed = side == "b" and key in CHANGED
        d.add(f'<rect class="{"cell-c" if changed else "cell"}" x="{x0 + .5}" y="{y + .5}" width="{x1 - x0 - 1}" '
              f'height="{RH - 1}" rx="3"/>', 4)
        d.add(f'<text class="{"f-va" if changed else "f-v"} mono" x="{(x0 + x1) / 2}" y="{y + 22}" '
              f'text-anchor="middle">{esc(v)}</text>', 4)
    d.add('</g>', 2)


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">One SYN, two captures '
          '<tspan class="sub" dx="8">the router builds a new frame; the packet inside barely moves</tspan></text>')
    # the path
    for (a, *_), (b, *_) in zip(DEV, DEV[1:]):
        d.add(f'<line class="wire" x1="{DX[a] + 56}" y1="{(DY0 + DY1) / 2}" x2="{DX[b] - 56}" y2="{(DY0 + DY1) / 2}"/>')
    reads = {"ws014": "builds the frame", "sw01": "reads dst MAC · rewrites nothing",
             "r1": "reads dst IP · new frame, TTL −1", "edge": "the destination"}
    for key, name, sub, x in DEV:
        d.add(f'<g id="{d.p}dev-{key}">')
        d.add(f'<rect class="dev hl" x="{x - 55.5}" y="{DY0 + .5}" width="111" height="{DY1 - DY0 - 1}" rx="6"/>', 4)
        d.text(x, DY0 + 21, name, "d-n", "middle")
        d.text(x, DY0 + 37, sub, "d-a mono", "middle")
        d.add('</g>')
    # capture points
    cy = (DY0 + DY1) / 2
    for lab, x in (("A", (DX["ws014"] + DX["sw01"]) / 2), ("B", (DX["r1"] + DX["edge"]) / 2)):
        d.add(f'<circle class="cap" cx="{x}" cy="{cy}" r="9"/>')
        d.text(x, cy + 4, lab, "cap-l", "middle")
    # what each device does, under the path, as the frame reaches it
    for key, k in (("sw01", c("hold", 2)), ("r1", c("hold", 3))):
        if g_open(d, k):
            d.add(f'<text class="d-r" x="{DX[key]}" y="{DY1 + 20}" text-anchor="middle">{reads[key]}</text>', 4)
            d.add('</g>')
    # the two captured frames
    frame_row(d, ROW_A, "A · captured on WS-014, VLAN 10", "a", tl, c("hold", 1))
    frame_row(d, ROW_B, "B · captured on the DMZ side of the gateway", "b", tl, c("hold", 3))
    # column heads between the rows
    for key, head, *_ in FIELDS:
        x0, x1 = FXS[key]
        d.text((x0 + x1) / 2, ROW_A + RH + 17, head, "f-h", "middle")
    # the three groups, under row B
    gy = ROW_B + RH + 14
    groups = [("link", "both rebuilt", True), ("moved", "the two that move", True), ("kept", "untouched end to end", False)]
    if g_open(d, c("hold", 4)):
        for grp, text, acc in groups:
            keys = [k for k, *_, g in FIELDS if g == grp]
            x0, x1 = FXS[keys[0]][0], FXS[keys[-1]][1]
            d.add(f'<path class="{"rule-a" if acc else "rule"}" d="M{x0 + 3.5} {gy} v6 H{x1 - 3.5} v-6"/>', 4)
            d.add(f'<text class="{"grp-a" if acc else "grp"}" x="{(x0 + x1) / 2}" y="{gy + 22}" '
                  f'text-anchor="middle">{text}</text>', 4)
        d.add('</g>')
    if tl:
        y = cy
        d.add(f'<circle class="{tl.move("m1", 0.8, 2.2, DX["sw01"] - 56 - (DX["ws014"] + 56))}" cx="{DX["ws014"] + 56}" cy="{y}" r="5"/>')
        d.add(f'<circle class="{tl.move("m2", 3.8, 5.4, DX["r1"] - 56 - (DX["sw01"] + 56))}" cx="{DX["sw01"] + 56}" cy="{y}" r="5"/>')
        d.add(f'<circle class="{tl.move("m3", 7.4, 9.0, DX["edge"] - 56 - (DX["r1"] + 56))}" cx="{DX["r1"] + 56}" cy="{y}" r="5"/>')
    return gy + 22


def animated():
    tl = Timeline("rr-a-", T, PH)
    d = Doc(SLUG, "rr-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Capture A.", "WS-014 addresses the frame to its gateway, ttl 64."),
            2: ("The switch.", "It reads the destination MAC and forwards. Nothing changes."),
            3: ("The router.", "New frame, new MACs; ttl 63 and a new checksum. Capture B."),
            4: ("Compare.", "Addresses, ports and sequence survive untouched.")},
           '<tspan class="st-b">A → B</tspan>: both MACs rebuilt · <tspan class="st-b">2</tspan> IP fields move · '
           'the rest arrive as sent')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "ws014": ("WS-014", "the sender · 10.10.10.14", [
        ("builds", "the frame to the gateway", "dst 00:00:5e:00:53:01, not edge", True),
        ("knows", "edge is off-segment", "so only the gateway is resolved", False),
        ("sets", "ttl 64", "the Linux default", False)]),
    "sw01": ("SW-01", "switch · reads the link layer", [
        ("reads", "destination MAC", "which port leads to it?", False),
        ("rewrites", "nothing", "capture A is what leaves it", True),
        ("trusts", "unauthenticated fields", "why L2 controls exist", False)]),
    "r1": ("gateway · R1", "router · reads the IP header", [
        ("reads", "destination IP", "longest-prefix match", False),
        ("rewrites", "the whole frame", "src :02, dst :50 (edge)", True),
        ("moves", "ttl and checksum", f"64 → 63 · {CK[64]:04x} → {CK[63]:04x}, nothing else", True),
        ("answers to", "ttl reaching 0", "with ICMP Time Exceeded", False)]),
    "edge": ("edge", "203.0.113.10 · reverse proxy", [
        ("receives", "src 10.10.10.14", "an address not routable here", False),
        ("so", "a forged source", "would arrive just the same", True),
        ("next", "terminates the flow", "and opens its own to the backend", False)]),
}


def interactive():
    p = "rr-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 40, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}dev-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a device, or Tab to it, to see which header it reads and what it rewrites.")
    drawer(d, ct, ch, CARDS, DX)
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="D + A", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Network Foundations/Network Devices & Traffic Paths.md",
                 emphasis="the four fields that differ between capture A and capture B",
                 resting="both captures, with the three field groups named",
                 a11y={"animated": {"title_id": "rr-a-title", "desc_id": "rr-a-desc"},
                       "interactive": {"title_id": "rr-i-title", "desc_id": "rr-i-desc",
                                       "fields": "the four devices on the path, keyboard focusable"}},
                 facts={"source": "the note's two tcpdump captures of the same SYN; addresses from The Thread",
                        "checksum": (f"computed (RFC 791) over the 20-byte header: {CK[64]:04x} at ttl 64, "
                                     f"{CK[63]:04x} at ttl 63; a TTL decrement adds 0x0100 (RFC 1624)"),
                        "verified": ("The generator verifies both checksums, and asserts that the fields differing "
                                     "between the captures are exactly both MACs, the TTL and the checksum.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

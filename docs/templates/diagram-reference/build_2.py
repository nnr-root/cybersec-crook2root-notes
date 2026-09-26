#!/usr/bin/env python3
"""build_2.py — reference implementation of the Crook2Root diagram library.

Archetype A (structure & buffer format), one topic, all three treatments:

    asset-1-static-reference.svg    Static       baseline reference, no motion, no interaction
    asset-2-interactive-ready.svg   Interactive  field grid + detail drawer (hover, focus, click, data-active)
    asset-3-css-animated.svg        Animated     ambient infinite loop (hover or data-paused freezes it)
    compare.html                    all three side by side, with host-page controls

The rules these follow are in docs/templates/diagram-library-guide.md.

Every value drawn is computed here from one real frame: the ARP request who-has
10.99.0.1 tell 10.99.0.2 from "Ethernet & Frame Structure", padded to the 64-byte
minimum. The FCS is a real CRC-32 and is checked against the Ethernet residue.

    python3 docs/templates/diagram-reference/build_2.py
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parent

# --- the frame ---------------------------------------------------------------------
PREAMBLE, SFD = bytes([0x55] * 7), bytes([0xD5])
DST = bytes.fromhex("ffffffffffff")
SRC = bytes.fromhex("6e9a0b1c2d3e")
ETYPE = bytes.fromhex("0806")
ARP = (bytes.fromhex("0001" "0800" "06" "04" "0001") + SRC + bytes([10, 99, 0, 2])
       + bytes(6) + bytes([10, 99, 0, 1]))
PAD = bytes(46 - len(ARP))
BODY = DST + SRC + ETYPE + ARP + PAD
FCS = struct.pack("<I", zlib.crc32(BODY))
assert len(ARP) == 28 and len(PAD) == 18 and len(BODY) == 60
assert zlib.crc32(BODY + FCS) == 0x2144DF1C          # Ethernet CRC residue: the FCS is correct


def hx(b, sep=" "):
    return sep.join(f"{x:02x}" for x in b)


ARP_LINE = " ".join(g.hex() for g in (ARP[0:2], ARP[2:4], ARP[4:5], ARP[5:6], ARP[6:8],
                                        ARP[8:14], ARP[14:18], ARP[18:24], ARP[24:28]))

# --- shared style ------------------------------------------------------------------
# Every colour and font reads a --c2r-* token; the value after the comma is the
# fallback used when the SVG is opened on its own or loaded as an <img>.
BASE_CSS = """
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parent

# --- the frame ---------------------------------------------------------------------
PREAMBLE, SFD = bytes([0x55] * 7), bytes([0xD5])
DST = bytes.fromhex("ffffffffffff")
SRC = bytes.fromhex("6e9a0b1c2d3e")
ETYPE = bytes.fromhex("0806")
ARP = (bytes.fromhex("0001" "0800" "06" "04" "0001") + SRC + bytes([10, 99, 0, 2])
       + bytes(6) + bytes([10, 99, 0, 1]))
PAD = bytes(46 - len(ARP))
BODY = DST + SRC + ETYPE + ARP + PAD
FCS = struct.pack("<I", zlib.crc32(BODY))
assert len(ARP) == 28 and len(PAD) == 18 and len(BODY) == 60
assert zlib.crc32(BODY + FCS) == 0x2144DF1C          # Ethernet CRC residue: the FCS is correct


def hx(b, sep=" "):
    return sep.join(f"{x:02x}" for x in b)


ARP_LINE = " ".join(g.hex() for g in (ARP[0:2], ARP[2:4], ARP[4:5], ARP[5:6], ARP[6:8],
                                        ARP[8:14], ARP[14:18], ARP[18:24], ARP[24:28]))

# --- shared style ------------------------------------------------------------------
# Every colour and font reads a --c2r-* token; the value after the comma is the
# fallback used when the SVG is opened on its own or loaded as an <img>.
BASE_CSS = """
    .bg     { fill: var(--c2r-ground, #13171B); }
    .cell   { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ghost  { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .hdr    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.08; }
    .fcsbg  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; }
    .sep    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .tick   { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .edge   { stroke: var(--c2r-accent, #E8B04C); stroke-width: 2; fill: none; }
    .acc    { stroke: var(--c2r-accent, #E8B04C); stroke-width: 1.25; fill: none; }
    .acc-f  { fill: var(--c2r-accent, #E8B04C); }
    .rule   { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.55; stroke-width: 1; fill: none; }
    .brk    { fill: var(--c2r-surface, #1B2026); }
    .brk-ln { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; fill: none; }
    .hatch  { stroke: var(--c2r-line-strong, #4A5160); stroke-opacity: 0.45; stroke-width: 1; }
    text    { font-family: var(--c2r-font-sans, "IBM Plex Sans", system-ui, -apple-system, sans-serif); }
    .mono   { font-family: var(--c2r-font-mono, "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, monospace); }
    .title  { fill: var(--c2r-text, #E6E8EE); font-size: 16px; font-weight: 600; }
    .sub    { fill: var(--c2r-muted, #9BA3AF); font-size: 13px; font-weight: 400; }
    .grp    { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .grp-a  { fill: var(--c2r-accent, #E8B04C); font-size: 12px; font-weight: 600; }
    .size   { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .name   { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .name-q { fill: var(--c2r-muted, #9BA3AF); font-size: 12.5px; font-weight: 500; }
    .label  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .val    { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .val-q  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .val-s  { fill: var(--c2r-text-soft, #C9CED6); font-size: 10px; }
    .dim    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .note   { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .note-h { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .mk     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; }
    .mk-n   { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .lead   { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.7; stroke-width: 1; }"""


def svg_open(w, h, slug, title, desc, css):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"\n'
            f'     role="img" aria-labelledby="{slug}-title {slug}-desc" data-c2r-asset="{slug}">\n'
            f'  <title id="{slug}-title">{title}</title>\n'
            f'  <desc id="{slug}-desc">{desc}</desc>\n'
            f'  <style><![CDATA[{BASE_CSS}{css}\n  ]]></style>\n')


def hatch_def(pid):
    return (f'    <pattern id="{pid}" width="6" height="6" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(45)"><line class="hatch" x1="0" y1="0" x2="0" y2="6"/></pattern>\n')


def bracket(xa, xb, y, text, text_cls, line_cls, indent="  "):
    return (f'{indent}<text class="{text_cls}" x="{(xa + xb) / 2:g}" y="{y - 8}" text-anchor="middle">{text}</text>\n'
            f'{indent}<path class="{line_cls}" d="M{xa + .5:g} {y + 4.5:g} V{y + .5:g} H{xb - .5:g} V{y + 4.5:g}"/>\n')


def ticks(start, n, b, y_bottom, indent="    "):
    return "".join(f'{indent}<line class="tick" x1="{start + k * b + .5:g}" y1="{y_bottom - 1}" '
                   f'x2="{start + k * b + .5:g}" y2="{y_bottom - 5}"/>\n' for k in range(1, n))


def break_marks(x, y_top, y_bot, indent="  "):
    out = ""
    for yy in (y_top, y_bot):
        out += (f'{indent}<rect class="brk" x="{x - 5}" y="{yy - 2}" width="12" height="4"/>\n'
                f'{indent}<path class="brk-ln" d="M{x - 6} {yy + 3} L{x} {yy - 3} M{x + 2} {yy + 3} L{x + 8} {yy - 3}"/>\n')
    return out


DESC_COMMON = ("An Ethernet II frame carrying the ARP request who-has 10.99.0.1 tell 10.99.0.2. "
               "A 7-byte preamble and 1-byte start frame delimiter precede it on the wire and are "
               "stripped by the NIC. The frame is a 14-byte MAC header (destination ff:ff:ff:ff:ff:ff, "
               "source 6e:9a:0b:1c:2d:3e, EtherType 08 06 for ARP), a payload of the 28-byte ARP request "
               "plus 18 bytes of zero padding to reach the 46-byte minimum, and a 4-byte FCS, "
               f"{hx(FCS)}, which is a CRC-32 of the 60 bytes before it. 64 bytes in all.")


# =====================================================================================
# Asset 1 — Static reference: structure only
# =====================================================================================
def asset1():
    W, H, x0, b = 1000, 262, 48, 20
    pre0, sfd0, lead1 = x0, x0 + 7 * b, x0 + 8 * b
    f0 = lead1 + 12
    dst0, src0, et0, arp0 = f0, f0 + 6 * b, f0 + 12 * b, f0 + 14 * b
    pad0, fcs0 = arp0 + 260, arp0 + 360
    f1 = fcs0 + 4 * b
    y0, h = 132, 52
    yb, ym = y0 + h, y0 + h / 2 + 4.5
    m = lambda a, c: (a + c) / 2
    o = svg_open(W, H, "eth-ref", "Ethernet II frame carrying an ARP request: structure and sizes",
                 DESC_COMMON, "")
    o += "  <defs>\n" + hatch_def("eth-ref-hatch") + "  </defs>\n"
    o += f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>\n\n'
    o += (f'  <text class="title" x="{x0}" y="44">Ethernet II frame '
          f'<tspan class="sub" dx="8">ARP request · sizes in bytes</tspan></text>\n\n')

    o += '  <g id="eth-ref-boundaries">\n'
    o += bracket(pre0, lead1, 94, "physical layer", "grp", "rule", "    ")
    o += bracket(dst0, arp0, 94, "MAC header · 14", "grp-a", "edge", "    ")
    o += bracket(arp0, fcs0, 94, "payload · 46–1500", "grp", "rule", "    ")
    o += bracket(fcs0, f1, 94, "trailer", "grp", "rule", "    ")
    for a, c, n in ((pre0, sfd0, 7), (sfd0, lead1, 1), (dst0, src0, 6), (src0, et0, 6), (et0, arp0, 2),
                    (arp0, pad0, 28), (pad0, fcs0, 18), (fcs0, f1, 4)):
        o += f'    <text class="size mono" x="{m(a, c):g}" y="120" text-anchor="middle">{n}</text>\n'
    o += '  </g>\n\n'

    o += '  <g id="eth-ref-frame">\n'
    o += f'    <rect class="ghost" x="{pre0 + .5}" y="{y0 + .5}" width="{lead1 - pre0 - 1}" height="{h - 1}" rx="6"/>\n'
    o += f'    <rect class="cell" x="{f0 + .5}" y="{y0 + .5}" width="{f1 - f0 - 1}" height="{h - 1}" rx="6"/>\n'
    o += f'    <rect class="hdr" x="{dst0 + 1}" y="{y0 + 1}" width="{arp0 - dst0 - 1}" height="{h - 2}"/>\n'
    o += f'    <rect x="{pad0 + 1}" y="{y0 + 1}" width="{fcs0 - pad0 - 1}" height="{h - 2}" fill="url(#eth-ref-hatch)"/>\n'
    o += f'    <rect class="fcsbg" x="{fcs0 + 1}" y="{y0 + 1}" width="{f1 - fcs0 - 2}" height="{h - 2}" rx="5"/>\n'
    o += f'    <path class="edge" d="M{dst0 + 6} {y0 + 1} H{arp0}"/>\n'
    for x in (sfd0, src0, et0, arp0, pad0, fcs0):
        o += f'    <line class="sep" x1="{x + .5}" y1="{y0 + 1}" x2="{x + .5}" y2="{yb - 1}"/>\n'
    for st, n in ((pre0, 7), (dst0, 6), (src0, 6), (et0, 2), (fcs0, 4)):
        o += ticks(st, n, b, yb)
    o += break_marks(arp0 + 130, y0, yb, "    ")
    for a, c, n, cls in ((pre0, sfd0, "preamble", "name-q"), (sfd0, lead1, "SFD", "name-q"),
                         (dst0, src0, "destination", "name"), (src0, et0, "source", "name"),
                         (et0, arp0, "type", "name"), (arp0, pad0, "ARP request", "name"),
                         (pad0, fcs0, "padding", "name"), (fcs0, f1, "FCS", "name")):
        o += f'    <text class="{cls}" x="{m(a, c):g}" y="{ym:g}" text-anchor="middle">{n}</text>\n'
    o += '  </g>\n\n'

    # dimension lines: how long the frame is, and what the wire adds
    dy = yb + 32
    o += '  <g id="eth-ref-dimensions">\n'
    for a, c, label, cls, line in ((dst0, f1, "64 bytes · the smallest Ethernet frame", "dim", "acc"),
                                   (pre0, lead1, "+ 8 on the wire", "grp", "rule")):
        o += (f'    <path class="{line}" d="M{a + .5} {dy - 5} V{dy + 5} M{a + .5} {dy} H{c - .5} '
              f'M{c - .5} {dy - 5} V{dy + 5}"/>\n')
        o += f'    <text class="{cls}" x="{m(a, c):g}" y="{dy + 22}" text-anchor="middle">{label}</text>\n'
    o += '  </g>\n</svg>\n'
    return o


# =====================================================================================
# Asset 2 — Interactive-ready
#   Default: only the frame, field names and values.
#   Hover, focus (Tab) or click a field: its detail card appears under the frame.
#   Host pages can also drive it: <svg data-active="arp"> shows the ARP card.
# =====================================================================================
def ip(b):
    return ".".join(str(x) for x in b)


CRC_INT = zlib.crc32(BODY)

# ARP payload parsed field by field (RFC 826): key, bytes, how to print, meaning, highlight
ARP_ROWS = [
    ("hardware type", hx(ARP[0:2]), "Ethernet", False),
    ("protocol type", hx(ARP[2:4]), "IPv4", False),
    ("address sizes", hx(ARP[4:6]), "MAC 6 · IP 4", False),
    ("opcode", hx(ARP[6:8]), "request (a reply is 2)", False),
    ("sender MAC", hx(ARP[8:14], ":"), "the asker", False),
    ("sender IP", hx(ARP[14:18]), ip(ARP[14:18]), False),
    ("target MAC", hx(ARP[18:24], ":"), "unknown: the question", True),
    ("target IP", hx(ARP[24:28]), ip(ARP[24:28]), False),
]
assert ARP[6:8] == b"\x00\x01" and ip(ARP[14:18]) == "10.99.0.2" and ip(ARP[24:28]) == "10.99.0.1"
assert DST[0] & 1 == 1 and SRC[0] & 1 == 0 and SRC[0] & 2 == 2   # I/G and U/L bits as the cards state

# Every other field: title, where it sits, then key | value | meaning | highlight rows
CARDS = {
    "preamble": ("Preamble", "on the wire, before byte 0 · 7 bytes", [
        ("value", hx(PREAMBLE), "", False),
        ("bits on the wire", "10101010 × 7", "alternating: the receiver's clock locks on to it", False),
        ("seen by", "the NIC only", "stripped before software ever sees the frame", True)]),
    "sfd": ("Start frame delimiter", "on the wire · 1 byte", [
        ("value", hx(SFD), "", False),
        ("bits on the wire", "10101011", "the closing 11 says: the frame starts with the next bit", True),
        ("seen by", "the NIC only", "stripped together with the preamble", False)]),
    "dst": ("Destination MAC", "bytes 0–5 · 6 bytes", [
        ("value", hx(DST, ":"), "broadcast", True),
        ("I/G bit", "1", "a group address: many receivers", False),
        ("accepted by", "every station", "which is how ARP can ask before it knows whom to ask", False)]),
    "src": ("Source MAC", "bytes 6–11 · 6 bytes", [
        ("value", hx(SRC, ":"), "the sender, 10.99.0.2", False),
        ("I/G bit", "0", "an individual address: one station", False),
        ("U/L bit", "1", "locally administered, not assigned by a vendor", False),
        ("checked by", "nobody", "any host can write any source address here", True)]),
    "type": ("EtherType", "bytes 12–13 · 2 bytes", [
        ("value", hx(ETYPE), "ARP", True),
        ("rule", "≥ 06 00", "a protocol type; 1500 or less would be a length (802.3)", False),
        ("common", "08 00 · 86 dd", "IPv4 · IPv6", False),
        ("effect", "→ ARP", "the receiver hands the payload to its ARP code", False)]),
    "pad": ("Padding", "bytes 42–59 · 18 bytes", [
        ("value", "00 × 18", "zeros", False),
        ("why", "28 + 18 = 46", "a payload may not be shorter than 46 bytes", True),
        ("added by", "the sender", "the NIC or driver, not ARP", False),
        ("ignored by", "ARP", "it knows its own message is 28 bytes", False)]),
    "fcs": ("Frame check sequence", "bytes 60–63 · 4 bytes", [
        ("value", hx(FCS), f"CRC-32 0x{CRC_INT:08x}, low byte first", False),
        ("covers", "bytes 0–59", "destination through padding", True),
        ("on mismatch", "dropped", "silently, and counted as a receive error", False),
        ("total", "60 + 4 = 64", "the smallest frame Ethernet allows", False)]),
}
FIELD_IDS = ["preamble", "sfd", "dst", "src", "type", "arp", "pad", "fcs"]


DIM = 0.55                                           # other fields while one is inspected (≥ 0.35 floor)
P = "eth-int-"                                        # every id in Asset 2 starts with its slug


def interaction_css():
    ids = FIELD_IDS
    show = ",\n    ".join(
        f"svg:has(#{P}field-{i}:hover) #{P}detail-{i},\n    svg:not(:has(.field:hover)):has(#{P}field-{i}:focus) #{P}detail-{i},\n"
        f"    svg[data-active=\"{i}\"] #{P}detail-{i}" for i in ids)
    lit = ",\n    ".join(f"svg[data-active=\"{i}\"] #{P}field-{i} :is(.cell, .ghost)" for i in ids)
    return f"""
    /* ---- interaction ------------------------------------------------------------
       One detail card per field, stacked in the same place and hidden. A card shows
       when its field is hovered; when nothing is hovered, the focused field's card
       shows (Tab to it, or click it to pin it). A host page can set
       data-active="arp" (etc.) on the <svg> to drive it from its own controls.
       Needs the SVG inline in the page; as an <img> it is a static frame. */
    .field      {{ cursor: pointer; outline: none; transition: opacity 160ms ease; }}
    .field :is(.cell, .ghost) {{ transition: stroke 160ms ease; }}
    /* :is(.cell, .ghost) so the dashed on-the-wire fields (preamble, SFD) light up too. */
    .field:hover :is(.cell, .ghost),
    svg:not(:has(.field:hover)) .field:focus :is(.cell, .ghost),
    {lit} {{ stroke: var(--c2r-accent, #E8B04C); }}
    svg:has(.field:hover) .field:not(:hover),
    svg:not(:has(.field:hover)):has(.field:focus) .field:not(:focus),
    svg[data-active] .field {{ opacity: {DIM}; }}
    {", ".join(f'svg[data-active="{i}"] #{P}field-{i}' for i in ids)} {{ opacity: 1; }}
    .detail-card {{ opacity: 0; pointer-events: none; transition: opacity 160ms ease; }}
    {show} {{ opacity: 1; }}
    #{P}detail-idle {{ transition: opacity 160ms ease; }}
    svg:has(.field:hover) #{P}detail-idle,
    svg:has(.field:focus) #{P}detail-idle,
    svg[data-active] #{P}detail-idle {{ opacity: 0; }}
    .card   {{ fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-accent, #E8B04C); stroke-opacity: 0.45; stroke-width: 1; }}
    .notch  {{ fill: var(--c2r-surface, #1B2026); }}
    .k      {{ fill: var(--c2r-muted, #9BA3AF); font-size: 12.5px; }}
    .v      {{ fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; }}
    .g      {{ fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }}
    .g-hl   {{ fill: var(--c2r-accent, #E8B04C); font-size: 12.5px; font-weight: 500; }}
    .c-t    {{ fill: var(--c2r-text, #E6E8EE); font-size: 14px; font-weight: 600; }}
    .c-m    {{ fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }}
    .rule-l {{ stroke: var(--c2r-line, #2F3440); stroke-width: 1; }}
    .idle   {{ fill: var(--c2r-muted, #9BA3AF); font-size: 13px; }}
    @media (prefers-reduced-motion: reduce) {{ .field, .field :is(.cell, .ghost), .detail-card, #{P}detail-idle {{ transition: none; }} }}"""


def asset2():
    W, x0, b = 1042, 40, 20
    pre0, sfd0, lead1 = x0, x0 + 7 * b, x0 + 8 * b
    f0 = lead1 + 12
    dst0, src0, et0, arp0 = f0, f0 + 6 * b, f0 + 12 * b, f0 + 14 * b
    pad0 = arp0 + 300                        # ARP drawn compressed (28 bytes would be 560 px)
    fcs0 = pad0 + 130                        # padding compressed too (18 bytes would be 360 px)
    f1 = fcs0 + 4 * b
    y0, h = 80, 64
    yb = y0 + h
    ct, ch = yb + 22, 180                    # detail card top and height
    H = ct + ch + 24
    m = lambda a, c: (a + c) / 2
    arp_short = f"{hx(ARP[:4])} … {hx(ARP[-4:])}"
    fields = [  # id, x0, x1, name, value, value class, name class, bytes, layer
        ("preamble", pre0, sfd0, "preamble", hx(PREAMBLE), "val-q", "label", 7, "ghost"),
        ("sfd", sfd0, lead1, "SFD", hx(SFD), "val-q", "label", 1, "ghost"),
        ("dst", dst0, src0, "destination", hx(DST, ":"), "val", "label", 6, "hdr"),
        ("src", src0, et0, "source", hx(SRC, ":"), "val", "label", 6, "hdr"),
        ("type", et0, arp0, "type", hx(ETYPE), "val", "label", 2, "hdr"),
        ("arp", arp0, pad0, "payload · ARP request", arp_short, "val", "label", 28, None),
        ("pad", pad0, fcs0, "padding", "00 × 18", "val-q", "label", 18, "hatch"),
        ("fcs", fcs0, f1, "FCS", hx(FCS), "val", "label", 4, "fcsbg"),
    ]
    o = svg_open(W, H, "eth-int", "Ethernet II frame carrying an ARP request, field by field",
                 DESC_COMMON, interaction_css()).replace('role="img"', 'role="group"', 1)
    o += "  <defs>\n" + hatch_def("eth-int-hatch") + "  </defs>\n"
    o += f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>\n\n'
    o += (f'  <text class="title" x="{x0}" y="44">Ethernet II frame '
          f'<tspan class="sub" dx="8">ARP request · Src 10.99.0.2 → Dst broadcast</tspan></text>\n\n')

    # --- the frame: one focusable group per field --------------------------------
    o += f'  <g id="{P}fields">\n'
    for fid, a, c, name, val, vcls, ncls, n, layer in fields:
        o += (f'    <g id="{P}field-{fid}" class="field" tabindex="0" data-bytes="{n}" '
              f'aria-label="{CARDS[fid][0] if fid in CARDS else "ARP request"}, {n} bytes" '
              f'aria-describedby="{P}detail-{fid}">\n')
        cls = "ghost" if layer == "ghost" else "cell"
        o += f'      <rect class="{cls}" x="{a + .5}" y="{y0 + .5}" width="{c - a - 1}" height="{h - 1}"/>\n'
        if layer in ("hdr", "fcsbg"):
            o += f'      <rect class="{layer}" x="{a + 1}" y="{y0 + 1}" width="{c - a - 2}" height="{h - 2}"/>\n'
        if layer == "hatch":
            o += f'      <rect x="{a + 1}" y="{y0 + 1}" width="{c - a - 2}" height="{h - 2}" fill="url(#eth-int-hatch)"/>\n'
        if fid in ("dst", "src", "type"):
            o += f'      <path class="edge" d="M{a} {y0 + 1} H{c}"/>\n'
        if fid in ("preamble", "dst", "src", "type", "fcs"):
            o += ticks(a, n, b, yb, "      ")
        o += f'      <text class="{ncls}" x="{m(a, c):g}" y="{y0 + 24}" text-anchor="middle">{name}</text>\n'
        o += f'      <text class="{vcls} mono" x="{m(a, c):g}" y="{y0 + 46}" text-anchor="middle">{val}</text>\n'
        o += '    </g>\n'
    o += break_marks(arp0 + 20, y0, yb, "    ")
    o += break_marks(pad0 + 20, y0, yb, "    ")
    o += '  </g>\n\n'

    # --- detail cards: all in one place, hidden until their field is active ------
    cx0, cx1 = x0, W - x0
    o += f'  <g id="{P}details">\n'
    o += (f'    <text id="{P}detail-idle" class="idle" x="{m(cx0, cx1):g}" y="{ct + ch / 2 + 4:g}" text-anchor="middle">'
          f'Hover a field, or Tab to it, to read what it holds.</text>\n')

    def card_open(fid, fx, title, meta):
        s = f'    <g id="{P}detail-{fid}" class="detail-card">\n'
        s += f'      <rect class="card" x="{cx0 + .5}" y="{ct + .5}" width="{cx1 - cx0 - 1}" height="{ch - 1}" rx="8"/>\n'
        s += f'      <path class="notch" d="M{fx - 9:g} {ct + 1.5} L{fx:g} {ct - 8.5} L{fx + 9:g} {ct + 1.5} Z"/>\n'
        s += f'      <path class="card" d="M{fx - 9:g} {ct + .5} L{fx:g} {ct - 8.5} L{fx + 9:g} {ct + .5}" fill="none"/>\n'
        s += f'      <text class="c-t" x="{cx0 + 22}" y="{ct + 32}">{title}</text>\n'
        s += f'      <text class="c-m mono" x="{cx1 - 22}" y="{ct + 32}" text-anchor="end">{meta}</text>\n'
        s += f'      <line class="rule-l" x1="{cx0 + 22}" y1="{ct + 48.5}" x2="{cx1 - 22}" y2="{ct + 48.5}"/>\n'
        return s

    def row(x, y, k, v, g, hl, kw, vw):
        s = f'      <text class="k" x="{x}" y="{y}">{k}</text>\n'
        s += f'      <text class="v mono" x="{x + kw}" y="{y}">{v}</text>\n'
        if g:
            s += f'      <text class="{"g-hl" if hl else "g"}" x="{x + kw + vw}" y="{y}">{g}</text>\n'
        return s

    centres = {fid: m(a, c) for fid, a, c, *_ in fields}
    for fid in FIELD_IDS:
        if fid == "arp":
            o += card_open("arp", centres["arp"], "ARP request, parsed",
                           "bytes 14–41 · 28 bytes · RFC 826")
            colw = (cx1 - cx0) / 2
            for i, (k, v, g, hl) in enumerate(ARP_ROWS):
                col, r = divmod(i, 4)
                o += row(cx0 + 22 + col * colw, ct + 76 + r * 26, k, v, g, hl, 112, 146)
        else:
            title, meta, rows = CARDS[fid]
            o += card_open(fid, centres[fid], title, meta)
            for r, (k, v, g, hl) in enumerate(rows):
                o += row(cx0 + 22, ct + 76 + r * 26, k, v, g, hl, 150, 200)
        o += '    </g>\n'
    o += '  </g>\n</svg>\n'
    return o


# =====================================================================================
# Asset 3 — CSS-animated, ambient
#   A continuous loop (10 s): the frame arrives on the wire, the NIC strips it, the
#   kernel receives 60 bytes; the picture rests complete, fades, and starts again.
#   No controls. Hover pauses; a host page can pause it with data-paused (its global
#   motion toggle, WCAG 2.2.2). Reduced motion: the complete end state, still.
# =====================================================================================
GHOST = 0.55                                         # stripped parts: dim but readable (≥ 0.35 floor)


def asset3():
    W, x0, u = 1080, 40, 8
    top, g = 70, 80                                  # lane top, lane height
    lanes = [("kernel", "socket · tcpdump"), ("data link", "NIC + driver"), ("physical", "the wire")]
    phys_c = top + 2 * g + g / 2
    bh = 34
    sx0, sx1 = 232, W - x0                           # scene area, clipped
    fw = 72 * u
    fx = sx0 + (sx1 - sx0 - fw) / 2 - 40             # frame x at step 1
    off = fx - sx0 + fw + 12                         # step 0: fully off to the left
    by = phys_c - bh / 2
    seg, x = {}, fx
    for key, n in (("pre", 7), ("sfd", 1), ("hdr", 14), ("arp", 28), ("pad", 18), ("fcs", 4)):
        seg[key] = (x, x + n * u)
        x += n * u
    bar_y = top + 3 * g + 18
    H = bar_y + 40 + 22
    pips = [x0 + 22 + i * 28 for i in range(3)]
    tr = lambda dx, dy: f"translate({dx:g}px, {dy:g}px)"

    Q = "eth-anim-"                                  # every id in Asset 3 starts with its slug
    s1, s2, s3 = tr(0, 0), tr(0, -g), tr(0, -2 * g)
    s0 = tr(-off, 0)
    T = 10.0
    pct = lambda t: f"{100 * t / T:.2f}%"

    # --- one timeline, three kinds of keyframes ---------------------------------------
    # Motion: one keyframe per moving part (they travel different paths).
    MOTION = {
        "mv-body": [(0, s0, 1), (0.3, s0, 1), (1.8, s1, 1), (3.2, s1, 1), (4.0, s2, 1), (5.8, s2, 1),
                    (6.6, s3, 1), (9.2, s3, 1), (9.6, s3, 0), (9.61, s0, 0), (T, s0, 1)],
        "mv-lead": [(0, s0, 1), (0.3, s0, 1), (1.8, s1, 1), (3.2, s1, 1), (3.6, s1, GHOST), (9.2, s1, GHOST),
                    (9.6, s1, 0), (9.61, s0, 0), (T, s0, 1)],
        "mv-fcs":  [(0, s0, 1), (0.3, s0, 1), (1.8, s1, 1), (3.2, s1, 1), (4.0, s2, 1), (4.6, s2, 1),
                    (5.0, s2, GHOST), (9.2, s2, GHOST), (9.6, s2, 0), (9.61, s0, 0), (T, s0, 1)],
    }
    # Phase keyframes: shared by every element that belongs to a phase (status line,
    # active pip, completion ring, the marks in the scene). Five in all.
    PHASES = {
        "phase-1-fade": [(0, 0), (0.3, 0), (0.5, 1), (3.0, 1), (3.2, 0), (T, 0)],   # visible during phase 1
        "phase-2-fade": [(0, 0), (3.2, 0), (3.4, 1), (6.0, 1), (6.2, 0), (T, 0)],   # visible during phase 2
        "phase-3-fade": [(0, 0), (6.2, 0), (6.4, 1), (9.2, 1), (9.6, 0), (T, 0)],   # phase 3, then rest
        "phase-2-hold": [(0, 0), (3.2, 0), (3.4, 1), (9.2, 1), (9.6, 0), (T, 0)],   # from phase 2 on
        "phase-2-mark": [(0, 0), (4.1, 0), (4.4, 1), (9.2, 1), (9.6, 0), (T, 0)],   # once the CRC is checked
    }
    # Resting frame (reduced motion, print, static renderers, and the state between loops
    # is never shown): the complete story. Every mark carries its phase number, all three
    # pips read complete, and the status line summarises all three phases, so no mark is
    # ever shown without the step it belongs to.
    REST_MOVE = {f"#{Q}part-body": (s3, 1), f"#{Q}part-lead": (s1, GHOST), f"#{Q}part-fcs": (s2, GHOST)}

    css = [f"""
    .lane-ln {{ stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 5; }}
    .lane-n  {{ fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 500; }}
    .lane-s  {{ fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }}
    .wire    {{ stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }}
    .base    {{ fill: var(--c2r-ground, #13171B); }}
    .seg     {{ stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }}
    .s-lead  {{ fill: var(--c2r-cover, #161A1F); stroke-dasharray: 3 2; }}
    .s-hdr   {{ fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.22; }}
    .s-arp   {{ fill: var(--c2r-surface, #1B2026); }}
    .s-fcs   {{ fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; }}
    /* Segment labels use full text colour so a stripped part at {GHOST} opacity still
       reads at about 5:1 against the ground. */
    .seg-t   {{ fill: var(--c2r-text, #E6E8EE); font-size: 11px; }}
    .seg-ts  {{ fill: var(--c2r-text, #E6E8EE); font-size: 9.5px; }}
    .bar     {{ fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }}
    .pip     {{ fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; }}
    .pip-n   {{ fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 600; }}
    .pip-ring {{ fill: none; stroke: var(--c2r-accent, #E8B04C); stroke-width: 1.25; }}
    .pip-fill {{ fill: var(--c2r-accent, #E8B04C); }}
    .pip-nd  {{ fill: var(--c2r-ground, #13171B); font-size: 11px; font-weight: 600; }}
    .badge   {{ fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-accent, #E8B04C); stroke-width: 1; }}
    .badge-n {{ fill: var(--c2r-accent, #E8B04C); font-size: 9.5px; font-weight: 600; }}
    .st      {{ fill: var(--c2r-text-soft, #C9CED6); font-size: 13px; }}
    .st-b    {{ fill: var(--c2r-text, #E6E8EE); font-weight: 600; }}
    .mk-t    {{ fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }}
    .mk-a    {{ fill: var(--c2r-accent, #E8B04C); font-size: 12px; font-weight: 500; }}

    /* Resting frame: the complete story. */
    .status, .pip-on {{ opacity: 0; }}
    .pip-done, .mark, .summary {{ opacity: 1; }}"""]
    for sel, (t, op) in REST_MOVE.items():
        css.append(f"    {sel} {{ transform: {t}; opacity: {op}; }}")

    css.append("\n    /* Ambient loop: infinite, no controls. The summary gives way to the live status. */")
    css.append("    @media (prefers-reduced-motion: no-preference) {")
    css.append(f"      .summary, #{Q}pip-3 .pip-done {{ opacity: 0; }}")
    for name, pts in MOTION.items():
        frames = " ".join(f"{pct(t)} {{ transform: {tv}; opacity: {op}; }}" for t, tv, op in pts)
        css.append(f"      @keyframes {Q}{name} {{ {frames} }}")
        css.append(f"      .{name} {{ animation: {Q}{name} {T:g}s ease-in-out infinite; }}")
    for name, pts in PHASES.items():
        frames = " ".join(f"{pct(t)} {{ opacity: {v}; }}" for t, v in pts)
        css.append(f"      @keyframes {Q}{name} {{ {frames} }}")
        css.append(f"      .{name} {{ animation: {Q}{name} {T:g}s ease-in-out infinite; }}")
    css.append("    }")
    css.append("    /* Freeze to read: hover, or the host page's motion toggle sets data-paused. */")
    css.append("    svg:hover .anim, svg[data-paused] .anim { animation-play-state: paused; }")

    o = svg_open(W, H, "eth-anim", "An ARP request climbing the stack: wire, NIC, kernel",
                 DESC_COMMON + " In three steps: the frame arrives on the wire as 72 bytes; the NIC strips "
                 "the preamble and SFD, recomputes the CRC-32, finds it matches and drops the FCS; the "
                 "kernel receives the remaining 60 bytes, which is the length tcpdump reports.",
                 "\n".join(css))
    o += "  <defs>\n" + hatch_def("eth-anim-hatch")
    o += f'    <clipPath id="eth-anim-clip"><rect x="{sx0}" y="{top}" width="{sx1 - sx0}" height="{3 * g}"/></clipPath>\n'
    o += "  </defs>\n"
    o += f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>\n\n'
    o += (f'  <text class="title" x="{x0}" y="42">An ARP request, up the stack '
          f'<tspan class="sub" dx="8">72 bytes arrive · 60 reach the kernel · {u} px per byte</tspan></text>\n\n')

    # --- stack boundaries -----------------------------------------------------------
    o += f'  <g id="{Q}layers">\n'
    for i, (name, sub) in enumerate(lanes):
        cy = top + i * g + g / 2
        o += f'    <text class="lane-n" x="{x0}" y="{cy - 2:g}">{name}</text>\n'
        o += f'    <text class="lane-s" x="{x0}" y="{cy + 15:g}">{sub}</text>\n'
    for yy in (top, top + g, top + 2 * g, top + 3 * g):
        o += f'    <line class="lane-ln" x1="{x0}" y1="{yy + .5}" x2="{W - x0}" y2="{yy + .5}"/>\n'
    o += f'    <line class="wire" x1="{sx0}" y1="{phys_c}" x2="{sx1}" y2="{phys_c}"/>\n'
    o += '  </g>\n\n'

    # --- the frame, drawn at its step-1 position -----------------------------------
    def seg_rect(key, cls, label=None, extra="", lcls="seg-t"):
        a, c = seg[key]
        s = f'      <rect class="base" x="{a:g}" y="{by:g}" width="{c - a:g}" height="{bh}"/>\n'
        s += f'      <rect class="seg {cls}" x="{a + .5:g}" y="{by + .5:g}" width="{c - a - 1:g}" height="{bh - 1}"{extra}/>\n'
        if label:
            s += f'      <text class="{lcls}" x="{(a + c) / 2:g}" y="{by + bh / 2 + 4:g}" text-anchor="middle">{label}</text>\n'
        return s

    o += f'  <g id="{Q}frame" clip-path="url(#eth-anim-clip)">\n'
    o += f'    <g id="{Q}part-lead" class="anim mv-lead">\n'
    o += seg_rect("pre", "s-lead", "preamble", lcls="seg-ts") + seg_rect("sfd", "s-lead")
    o += '    </g>\n'
    o += f'    <g id="{Q}part-body" class="anim mv-body">\n'
    o += seg_rect("hdr", "s-hdr", "header") + seg_rect("arp", "s-arp", "ARP request")
    o += seg_rect("pad", "", "padding", ' fill="url(#eth-anim-hatch)"')
    o += '    </g>\n'
    o += f'    <g id="{Q}part-fcs" class="anim mv-fcs">\n' + seg_rect("fcs", "s-fcs", "FCS") + '    </g>\n'
    o += '  </g>\n\n'

    # --- status bar: passive phase indicator (no controls) --------------------------
    o += f'  <g id="{Q}status">\n'
    o += f'    <rect class="bar" x="{x0 + .5}" y="{bar_y + .5}" width="{W - 2 * x0 - 1}" height="39" rx="8"/>\n'
    for i, px in enumerate(pips, start=1):
        cy = bar_y + 20
        o += f'    <g id="{Q}pip-{i}">\n'
        o += f'      <circle class="pip" cx="{px}" cy="{cy}" r="9"/>\n'
        o += f'      <text class="pip-n" x="{px}" y="{cy + 4}" text-anchor="middle">{i}</text>\n'
        done = {1: " phase-2-hold", 2: " phase-3-fade", 3: ""}[i]
        o += f'      <circle class="pip-ring pip-done anim{done}" cx="{px}" cy="{cy}" r="9"/>\n'
        o += (f'      <g class="pip-on anim phase-{i}-fade"><circle class="pip-fill" cx="{px}" cy="{cy}" r="9"/>'
              f'<text class="pip-nd" x="{px}" y="{cy + 4}" text-anchor="middle">{i}</text></g>\n')
        o += '    </g>\n'
    o += '  </g>\n\n'
    # --- phases: each owns its status line and its marks in the scene ---------------
    lead_c = (seg["pre"][0] + seg["sfd"][1]) / 2
    fcs_x1 = seg["fcs"][1]
    body_x1 = seg["pad"][1]
    dl_c = phys_c - g
    k_c = phys_c - 2 * g
    status = {
        1: ("Physical.", " 72 bytes arrive as bits. The preamble and SFD are a clock and a start signal, not data."),
        2: ("Data link.", f" The NIC strips preamble and SFD, recomputes the CRC-32, finds {hx(FCS)} matches, drops the FCS."),
        3: ("Kernel.", " 60 bytes reach the socket: header, ARP request, padding. That is the length tcpdump reports."),
    }
    sx = pips[-1] + 26

    def badge(cx, cy, k):
        """The phase number, as on the pips, so every mark names the step it belongs to."""
        return (f'      <circle class="badge" cx="{cx:g}" cy="{cy:g}" r="7"/>'
                f'<text class="badge-n" x="{cx:g}" y="{cy + 3.3:g}" text-anchor="middle">{k}</text>\n')

    # Resting-frame summary: all three phases in one line (hidden while the loop runs).
    o += (f'  <text class="summary st" x="{sx}" y="{bar_y + 25}"><tspan class="st-b">1</tspan> 72 bytes arrive · '
          f'<tspan class="st-b">2</tspan> the NIC strips preamble + SFD, checks the CRC, drops the FCS · '
          f'<tspan class="st-b">3</tspan> 60 bytes reach the kernel</text>\n\n')
    for k in (1, 2, 3):
        o += f'  <g id="{Q}phase-{k}">\n'
        o += (f'    <text class="status st anim phase-{k}-fade" x="{sx}" y="{bar_y + 25}">'
              f'<tspan class="st-b">{status[k][0]}</tspan>{status[k][1]}</text>\n')
        if k == 2:
            o += '    <g class="mark anim phase-2-mark">\n'
            o += badge(lead_c - 34, by + bh + 16, 2)
            o += f'      <text class="mk-t" x="{lead_c - 22:g}" y="{by + bh + 20:g}">stripped</text>\n'
            o += badge(fcs_x1 + 17, dl_c - 6, 2)
            o += (f'      <text class="mk-a" x="{fcs_x1 + 30:g}" y="{dl_c - 2:g}">CRC ok</text>\n'
                  f'      <text class="mk-t" x="{fcs_x1 + 30:g}" y="{dl_c + 14:g}">FCS dropped</text>\n')
            o += '    </g>\n'
        if k == 3:
            o += '    <g class="mark anim phase-3-fade">\n'
            o += badge(body_x1 + 19, k_c, 3)
            o += f'      <text class="mk-t" x="{body_x1 + 32:g}" y="{k_c + 4:g}">60 bytes delivered</text>\n'
            o += '    </g>\n'
        o += '  </g>\n'
    o += '\n'

    o += '</svg>\n'
    return o


def _cmp_section(idx, arch):
    """One archetype block: static, interactive (with its own field controls), animated."""
    slug = arch["slug"]
    ctl = "".join(f'<button data-v="{v}">{l}</button>' for v, l in arch["controls"] + [("", "clear")])
    return f"""<article>
<h1>Archetype {arch['letter']} · {arch['name']}</h1>
<section><h2>Static</h2><p>Baseline reference. No motion, no interaction.</p>{arch['static']}</section>
<section><h2>Interactive</h2><p>Hover a field, Tab to it, or click to pin it. These buttons are the
lesson page's own controls; they set <code>data-active</code> on the SVG.</p>
<div class="controls" data-svg="#w-{slug} svg">{ctl}</div><div id="w-{slug}">{arch['interactive']}</div></section>
<section><h2>Animated</h2><p>An ambient loop with no controls of its own. Hover freezes it; the page-level
toggle at the top sets <code>data-paused</code>, which is how a lesson page meets WCAG 2.2.2.</p>
{arch['animated']}</section>
</article>"""


def compare_page(a_svgs, arches):
    """compare.html: all five archetypes, each in its three treatments, with the controls a
    lesson page would own. Archetype A is passed through unchanged from asset1/2/3."""
    tokens = (OUT.parent / "c2r-tokens.css").read_text(encoding="utf-8")
    a1, a2, a3 = a_svgs
    a_controls = [("preamble", "preamble"), ("sfd", "SFD"), ("dst", "destination"), ("src", "source"),
                  ("type", "type"), ("arp", "ARP"), ("pad", "padding"), ("fcs", "FCS")]
    arch_a = {"letter": "A", "slug": "eth-int", "name": "Ethernet II frame &amp; ARP request",
              "static": a1, "interactive": a2, "animated": a3, "controls": a_controls}
    sections = "\n".join(_cmp_section(i, a) for i, a in enumerate([arch_a] + arches))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Diagram library reference · five archetypes</title>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>{tokens}
body{{margin:0;background:var(--c2r-surface);color:var(--c2r-text);font:16px/1.6 var(--c2r-font-sans);padding:32px 16px}}
main{{max-width:1120px;margin:0 auto;display:flex;flex-direction:column;gap:16px}}
article{{display:flex;flex-direction:column;gap:20px;padding:0 0 40px;border-bottom:1px solid var(--c2r-line)}}
article:last-child{{border-bottom:0}}
h1{{font-size:22px;margin:24px 0 0}} h2{{font-size:16px;margin:0 0 2px}}
p{{margin:0 0 12px;color:var(--c2r-muted);font-size:14px;max-width:72ch}}
section{{overflow-x:auto}} svg{{display:block;max-width:100%;height:auto}}
.controls{{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 12px}}
.bar{{position:sticky;top:0;z-index:2;background:var(--c2r-surface);padding:12px 0;margin:0 0 8px;
  border-bottom:1px solid var(--c2r-line);display:flex;align-items:center;gap:14px}}
.bar strong{{font-size:15px;font-weight:600}} .bar span{{color:var(--c2r-muted);font-size:13px}}
button{{font:500 14px var(--c2r-font-sans);color:var(--c2r-text);background:var(--c2r-ground);
  border:1px solid var(--c2r-line-strong);border-radius:8px;min-height:44px;padding:0 14px;cursor:pointer}}
button[aria-pressed="true"]{{border-color:var(--c2r-accent);color:var(--c2r-accent)}}
code{{font-family:var(--c2r-font-mono);font-size:13px;color:var(--c2r-text-soft)}}
</style></head><body><main>
<div class="bar"><strong>Crook2Root diagram library</strong><span>five archetypes · three treatments each</span>
<button id="motion" aria-pressed="false" style="margin-left:auto">Pause all motion</button></div>
{sections}
</main>
<script>
document.querySelectorAll('.controls[data-svg]').forEach(group => {{
  const svg = document.querySelector(group.dataset.svg);
  group.addEventListener('click', e => {{
    const b = e.target.closest('button'); if (!b) return;
    const v = b.dataset.v;
    v ? svg.setAttribute('data-active', v) : svg.removeAttribute('data-active');
    group.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b && !!v)));
  }});
}});
const m = document.getElementById('motion');
m.addEventListener('click', () => {{
  const on = m.getAttribute('aria-pressed') !== 'true';
  m.setAttribute('aria-pressed', String(on)); m.textContent = on ? 'Resume motion' : 'Pause all motion';
  document.querySelectorAll('svg[data-c2r-asset]').forEach(s => on ? s.setAttribute('data-paused', '') : s.removeAttribute('data-paused'));
}});
</script></body></html>
"""


if __name__ == "__main__":
    import archetypes
    svgs = []
    for name, fn in (("asset-1-static-reference.svg", asset1),
                     ("asset-2-interactive-ready.svg", asset2),
                     ("asset-3-css-animated.svg", asset3)):
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        svgs.append(text)
        print("wrote", name)

    # Archetypes B–E live in archetypes.py (A stays locked in this file).
    plan = [
        ("B", "tcp", "TCP three-way handshake", archetypes.arch_b,
         [("1", "SYN"), ("2", "SYN-ACK"), ("3", "ACK")]),
        ("C", "mem", "Stack frame &amp; buffer overflow", archetypes.arch_c,
         [("buf", "buf"), ("rbp", "saved RBP"), ("rip", "return addr")]),
        ("D", "net", "Pivoting to an internal target", archetypes.arch_d,
         [("attacker", "attacker"), ("pivot", "pivot"), ("target", "target")]),
        ("E", "xor", "Four-byte XOR cipher", archetypes.arch_e,
         [("0", "byte 1"), ("1", "byte 2"), ("2", "byte 3"), ("3", "byte 4")]),
    ]
    arches = []
    for letter, slug, name, fn, controls in plan:
        s, i, a = fn()
        arches.append({"letter": letter, "slug": f"{slug}-int", "name": name,
                       "static": s, "interactive": i, "animated": a, "controls": controls})
        print("built archetype", letter)

    (OUT / "compare.html").write_text(compare_page(svgs, arches), encoding="utf-8")
    print("wrote compare.html · FCS", hx(FCS))

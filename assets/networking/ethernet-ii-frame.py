#!/usr/bin/env python3
"""Generate assets/networking/ethernet-ii-frame.svg and assets/networking/ethernet-ii-frame.narrow.svg.

The diagram shows one real frame, byte for byte: the ARP request captured in
"Ethernet & Frame Structure" (who-has 10.99.0.1 tell 10.99.0.2), padded as a
physical NIC would send it. Every value drawn
is computed here, including the FCS, so the picture can never drift from the facts.

    python3 assets/networking/ethernet-ii-frame.py          # writes both SVGs, prints the frame
    python3 docs/scripts/svg-lint.py assets/networking/ethernet-ii-frame*.svg
"""
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent

# --- The frame -----------------------------------------------------------------
PREAMBLE = bytes([0x55] * 7)
SFD = bytes([0xD5])
DST = bytes.fromhex("ffffffffffff")            # broadcast: ARP asks everyone
SRC = bytes.fromhex("6e9a0b1c2d3e")            # the note's veth host (locally administered)
ETHERTYPE = bytes.fromhex("0806")              # ARP
ARP = (bytes.fromhex("0001" "0800" "06" "04" "0001")   # Ethernet/IPv4, request
       + SRC + bytes([10, 99, 0, 2])                     # sender MAC, sender IP
       + bytes(6) + bytes([10, 99, 0, 1]))               # target MAC (unknown), target IP
PAD = bytes(46 - len(ARP))                     # pad the payload up to the 46-byte minimum
COVERED = DST + SRC + ETHERTYPE + ARP + PAD
FCS = struct.pack("<I", zlib.crc32(COVERED))   # CRC-32, least significant byte first

assert len(ARP) == 28 and len(PAD) == 18 and len(COVERED) == 60
assert zlib.crc32(COVERED + FCS) == 0x2144DF1C  # the Ethernet CRC residue: FCS checks out


HATCH = ('    <pattern id="{p}-hatch" width="6" height="6" patternUnits="userSpaceOnUse" '
         'patternTransform="rotate(45)"><line class="hatch-ln" x1="0" y1="0" x2="0" y2="6"/></pattern>')


def hx(b, sep=" "):
    return sep.join(f"{x:02x}" for x in b)


# --- Shared style (token-driven; fallbacks are c2r-tokens.css values) -------------
def style(extra=""):
    return f"""  <style><![CDATA[
    .bg      {{ fill: var(--c2r-svg-bg, var(--c2r-ground, #13171B)); }}
    .strip   {{ fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); }}
    .lead    {{ fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-dasharray: 3 3; }}
    .sep     {{ stroke: var(--c2r-line, #2F3440); }}
    .tick    {{ stroke: var(--c2r-line-strong, #4A5160); }}
    .tint    {{ fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.09; }}
    .head    {{ fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.28; opacity: 0; }}
    .acc     {{ stroke: var(--c2r-accent, #E8B04C); fill: none; }}
    .acc-dot {{ fill: var(--c2r-accent, #E8B04C); }}
    .rule    {{ stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.5; fill: none; }}
    .brk     {{ fill: var(--c2r-surface, #1B2026); }}
    .brk-ln  {{ stroke: var(--c2r-line-strong, #4A5160); }}
    .hatch-ln {{ stroke: var(--c2r-line-strong, #4A5160); stroke-opacity: 0.4; }}
    .knock   {{ paint-order: stroke; stroke: var(--c2r-surface, #1B2026); stroke-width: 6px; stroke-linejoin: round; }}
    .sans    {{ font-family: var(--c2r-font-sans, "IBM Plex Sans", system-ui, -apple-system, sans-serif); }}
    .mono    {{ font-family: var(--c2r-font-mono, "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, monospace); }}
    .t-title {{ fill: var(--c2r-text, #E6E8EE); font-size: 16px; font-weight: 600; }}
    .t-sub   {{ fill: var(--c2r-muted, #9BA3AF); font-size: 13px; font-weight: 400; }}
    .t-name  {{ fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 500; }}
    .t-quiet {{ fill: var(--c2r-muted, #9BA3AF); font-size: 13px; font-weight: 500; }}
    .t-group {{ fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }}
    .t-gacc  {{ fill: var(--c2r-accent, #E8B04C); font-size: 12px; font-weight: 600; }}
    .t-hex   {{ fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }}
    .t-hexq  {{ fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }}
    .t-desc  {{ fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }}
    .t-num   {{ fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }}
    .t-note  {{ fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }}
    svg[data-territory="offensive"] {{ --c2r-accent: #F96040; }}
    svg[data-territory="deep"]      {{ --c2r-accent: #9B8CFF; }}{extra}
  ]]></style>"""


DESC = (
    "An Ethernet II frame carrying the ARP request who-has 10.99.0.1 tell 10.99.0.2, byte for "
    "byte, padded as a physical NIC sends it. On the wire it is "
    f"preceded by a 7-byte preamble ({hx(PREAMBLE)}) and a 1-byte start frame delimiter (d5). "
    "The frame itself starts with the 14-byte MAC header: destination MAC ff:ff:ff:ff:ff:ff "
    "(broadcast), source MAC 6e:9a:0b:1c:2d:3e, and EtherType 08 06 (ARP). The payload, which "
    "must be 46 to 1500 bytes, holds the 28-byte ARP request plus 18 bytes of padding to reach "
    f"the minimum. The 4-byte frame check sequence, {hx(FCS)}, is a CRC-32 of the 60 bytes "
    "from the destination MAC to the end of the padding, making 64 bytes: the smallest frame "
    "Ethernet allows."
)


# --- Motion ----------------------------------------------------------------------
# One 12-second cycle, the mechanism in order: the frame is clocked onto the wire
# left to right (a byte-wide head sweeps across and each field lights as it
# passes), then the CRC is drawn over the 60 covered bytes and its result appears
# in the FCS. The picture then rests, complete, before the cycle repeats. Without
# motion (reduced-motion users, print) every element simply shows its final state.
CYCLE = 12
SWEEP = (3, 40)          # % of the cycle the head takes to cross the frame
CRC = (43, 52, 57)       # range drawn, curve drawn, FCS revealed
REST = 94                # everything fades back just before the loop restarts


def VALUE_SPANS(x0, s, lead_end, dst0, src0, et0, pay0, pad0, fcs0, f1):
    return [(x0, x0 + 7 * s), (x0 + 7 * s, lead_end), (dst0, src0), (src0, et0),
            (et0, pay0), (pay0, pad0), (pad0, fcs0), (fcs0, f1)]


def wide_motion(x0, f1, s, centres):
    a, b = SWEEP
    at = lambda x: round(a + (b - a) * (x - x0) / (f1 - x0), 2)
    dist = f1 - x0 - s
    css = [f"""
    @media (prefers-reduced-motion: no-preference) {{
      .head {{ animation: eth2-head {CYCLE}s linear infinite; }}
      @keyframes eth2-head {{
        0% {{ opacity: 0; transform: translateX(0px); }}
        {a}% {{ opacity: 1; transform: translateX(0px); }}
        {b}% {{ opacity: 1; transform: translateX({dist}px); }}
        {b + 3}%, 100% {{ opacity: 0; transform: translateX({dist}px); }}
      }}
      .crc-a, .crc-b {{ stroke-dasharray: 1; }}
      .crc-a {{ animation: eth2-crc-a {CYCLE}s ease-in-out infinite; }}
      .crc-b {{ animation: eth2-crc-b {CYCLE}s ease-in-out infinite; }}
      .crc-c {{ animation: eth2-crc-c {CYCLE}s ease-in-out infinite; }}
      @keyframes eth2-crc-a {{ 0%, {CRC[0] - 6}% {{ stroke-dashoffset: 1; }} {CRC[0]}%, {REST}% {{ stroke-dashoffset: 0; }} 100% {{ stroke-dashoffset: 1; }} }}
      @keyframes eth2-crc-b {{ 0%, {CRC[0]}% {{ stroke-dashoffset: 1; }} {CRC[1]}%, {REST}% {{ stroke-dashoffset: 0; }} 100% {{ stroke-dashoffset: 1; }} }}
      @keyframes eth2-crc-c {{ 0%, {CRC[1]}% {{ opacity: 0; }} {CRC[2]}%, {REST}% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}"""]
    for i, c in enumerate(centres):
        t = at(c) if i < len(centres) - 1 else CRC[2]      # the FCS only exists once the CRC is done
        css.append(f"""      .lit{i} {{ animation: eth2-lit{i} {CYCLE}s ease-out infinite; }}
      @keyframes eth2-lit{i} {{ 0%, {t}% {{ opacity: 0.4; }} {round(t + 1.5, 2)}%, {REST}% {{ opacity: 1; }} 100% {{ opacity: 0.4; }} }}""")
    css.append("    }")
    # Pause hooks (WCAG 2.2.2): hover to read a frame, or the page's data-paused toggle.
    css.append("    svg:hover *, svg[data-paused] * { animation-play-state: paused !important; }")
    return "\n".join(css)


def wide():
    s = 22                      # px per byte, drawn to scale except the payload
    x0, y0, h = 48, 128, 56     # left edge, strip top, strip height
    yb = y0 + h
    lead_end = x0 + 8 * s                    # preamble + SFD
    f0 = lead_end + 12                        # frame starts after a small gap
    dst0, src0, et0 = f0, f0 + 6 * s, f0 + 12 * s
    pay0 = f0 + 14 * s
    arp_w, pad_w = 190, 130                   # payload compressed; break marks show it
    pad0 = pay0 + arp_w
    fcs0 = pad0 + pad_w
    f1 = fcs0 + 4 * s
    W, H = f1 + x0, 276
    mid = lambda a, b: (a + b) / 2
    o = []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      'role="img" aria-labelledby="eth2-title eth2-desc" data-c2r-asset="ethernet-ii-frame">')
    a('  <title id="eth2-title">Ethernet II frame: an ARP request padded to the 64-byte minimum</title>')
    a(f'  <desc id="eth2-desc">{DESC}</desc>')
    motion = wide_motion(x0, f1, s, [mid(a_, b_) for a_, b_ in VALUE_SPANS(x0, s, lead_end, dst0, src0, et0, pay0, pad0, fcs0, f1)])
    a(style(motion))
    a('  <defs>')
    a(f'    <clipPath id="eth2-frame"><rect x="{f0}" y="{y0}" width="{f1 - f0}" height="{h}" rx="6"/></clipPath>')
    a(HATCH.format(p='eth2'))
    a('  </defs>')
    a(f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>')

    # Caption
    a(f'  <text class="sans t-title" x="{x0}" y="46">Ethernet II frame'
      '<tspan class="t-sub" dx="10">the ARP request above, as a physical NIC sends it · sizes in bytes</tspan></text>')

    # Group rules
    def group(xa, xb, label, cls, rule_cls):
        a(f'  <text class="sans {cls}" x="{mid(xa, xb)}" y="86" text-anchor="middle">{label}</text>')
        a(f'  <path class="{rule_cls}" d="M{xa + .5} 99 V94.5 H{xb - .5} V99"/>')
    group(x0, lead_end, "stripped by the NIC", "t-group", "rule")
    group(dst0, pay0, "MAC header · 14 bytes", "t-group", "rule")
    group(pay0, fcs0, "padded to the 46-byte minimum", "t-gacc", "acc")

    # Field names
    names = [(x0, x0 + 7 * s, "preamble", "t-quiet"), (x0 + 7 * s, lead_end, "SFD", "t-quiet"),
             (dst0, src0, "destination", "t-name"), (src0, et0, "source", "t-name"),
             (et0, pay0, "type", "t-name"), (pay0, fcs0, "payload · 46–1500", "t-name"),
             (fcs0, f1, "FCS", "t-name")]
    for xa, xb, n, cls in names:
        a(f'  <text class="sans {cls}" x="{mid(xa, xb)}" y="118" text-anchor="middle">{n}</text>')

    # Lead-in (preamble + SFD): dashed, it never reaches software
    a(f'  <rect class="lead" x="{x0 + .5}" y="{y0 + .5}" width="{lead_end - x0 - 1}" height="{h - 1}" rx="6"/>')
    a(f'  <line class="sep" x1="{x0 + 7 * s + .5}" y1="{y0 + 1}" x2="{x0 + 7 * s + .5}" y2="{yb - 1}"/>')

    # Frame strip
    a(f'  <rect class="strip" x="{f0 + .5}" y="{y0 + .5}" width="{f1 - f0 - 1}" height="{h - 1}" rx="6"/>')
    a(f'  <rect class="tint" x="{pay0}" y="{y0}" width="{fcs0 - pay0}" height="{h}"/>')
    a(f'  <rect fill="url(#eth2-hatch)" x="{pad0 + 1}" y="{y0 + 1}" width="{fcs0 - pad0 - 1}" height="{h - 2}"/>')
    a(f'  <path class="acc" stroke-width="2" d="M{pay0} {y0 + 1} H{fcs0}"/>')
    for x in (src0, et0, pay0, fcs0):
        a(f'  <line class="sep" x1="{x + .5}" y1="{y0 + 1}" x2="{x + .5}" y2="{yb - 1}"/>')
    a(f'  <line class="sep" x1="{pad0 + .5}" y1="{y0 + 8}" x2="{pad0 + .5}" y2="{yb - 8}" stroke-dasharray="2 3"/>')

    # Byte ticks: every byte boundary inside the to-scale fields
    for start, n in ((x0, 7), (dst0, 6), (src0, 6), (et0, 2), (fcs0, 4)):
        for k in range(1, n):
            x = start + k * s + .5
            a(f'  <line class="tick" x1="{x}" y1="{yb - 1}" x2="{x}" y2="{yb - 6}"/>')

    # Break marks: the payload is drawn compressed
    bx = pay0 + 150
    for yy in (y0, yb):
        a(f'  <rect class="brk" x="{bx - 5}" y="{yy - 2}" width="12" height="4"/>')
        a(f'  <path class="brk-ln" fill="none" d="M{bx - 6} {yy + 3} L{bx} {yy - 3} M{bx + 2} {yy + 3} L{bx + 8} {yy - 3}"/>')

    # The clocking head (hidden unless motion is allowed)
    a(f'  <rect class="head" x="{x0}" y="{y0 + 3}" width="{s}" height="{h - 6}" rx="4"/>')

    # Values
    vy = y0 + h / 2 + 4
    vals = [(x0, x0 + 7 * s, hx(PREAMBLE), "mono t-hexq"), (x0 + 7 * s, lead_end, hx(SFD), "mono t-hexq"),
            (dst0, src0, hx(DST, ":"), "mono t-hex"), (src0, et0, hx(SRC, ":"), "mono t-hex"),
            (et0, pay0, hx(ETHERTYPE), "mono t-hex"), (pay0, pad0, "ARP request", "sans t-desc"),
            (pad0, fcs0, "padding", "sans t-desc"), (fcs0, f1, hx(FCS), "mono t-hex")]
    for i, (xa, xb, v, cls) in enumerate(vals):
        a(f'  <text class="{cls} lit{i}" x="{mid(xa, xb)}" y="{vy}" text-anchor="middle">{v}</text>')

    # Byte counts
    counts = [(x0, x0 + 7 * s, "7"), (x0 + 7 * s, lead_end, "1"), (dst0, src0, "6"), (src0, et0, "6"),
              (et0, pay0, "2"), (pay0, pad0, str(len(ARP))), (pad0, fcs0, str(len(PAD))), (fcs0, f1, "4")]
    for xa, xb, c in counts:
        a(f'  <text class="mono t-num" x="{mid(xa, xb)}" y="206" text-anchor="middle">{c}</text>')

    # What the FCS covers, and where the result goes
    ry = 228
    fc = mid(fcs0, f1) + 22
    a(f'  <path class="acc crc-a" pathLength="1" stroke-width="1.25" d="M{dst0 + .5} {ry - 5} V{ry} H{fcs0 - 8}"/>')
    a(f'  <path class="acc crc-b" pathLength="1" stroke-width="1.25" d="M{fcs0 - 8} {ry} C{fcs0 + 40} {ry}, {fc} {ry - 4}, {fc} {yb + 8}"/>')
    a(f'  <path class="acc-dot crc-c" d="M{fc} {yb + 3} l-4 8 h8 z"/>')
    a(f'  <text class="sans t-note crc-c" x="{mid(dst0, fcs0)}" y="250" text-anchor="middle">'
      f'the FCS is a CRC-32 of these {len(COVERED)} bytes · {len(COVERED)} + 4 = {len(COVERED) + 4}, the smallest frame allowed</text>')
    a('</svg>')
    return "\n".join(o) + "\n"


def narrow():
    W, x0, x1 = 420, 20, 388
    row = 40
    name_x, val_x, num_x = x0 + 14, x0 + 112, x1 - 14
    o = []
    a = o.append
    a('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      'role="img" aria-labelledby="eth2n-title eth2n-desc" data-c2r-asset="ethernet-ii-frame" '
      'data-c2r-variant="narrow">')
    a('  <title id="eth2n-title">Ethernet II frame: an ARP request padded to the 64-byte minimum</title>')
    a(f'  <desc id="eth2n-desc">{DESC}</desc>')
    a(style())

    body = []
    b = body.append

    def rows(top, items, kind):
        for i, (name, val, vcls, num, ncls) in enumerate(items):
            y = top + i * row
            if i:
                b(f'  <line class="sep" x1="{x0 + 1}" y1="{y + .5}" x2="{x1 - 1}" y2="{y + .5}"/>')
            cy = y + row / 2 + 4.5
            if name:
                b(f'  <text class="sans {ncls}" x="{name_x}" y="{cy}">{name}</text>')
            b(f'  <text class="{vcls}" x="{val_x}" y="{cy}">{val}</text>')
            b(f'  <text class="mono t-num" x="{num_x}" y="{cy}" text-anchor="end">{num}</text>')

    b(f'  <text class="sans t-title" x="{x0}" y="38">Ethernet II frame</text>')
    b(f'  <text class="sans t-sub" x="{x0}" y="58">the ARP request above, as a NIC sends it</text>')

    b(f'  <text class="sans t-group" x="{x0}" y="92">stripped by the NIC</text>')
    lt = 102
    b(f'  <rect class="lead" x="{x0 + .5}" y="{lt + .5}" width="{x1 - x0 - 1}" height="{2 * row - 1}" rx="6"/>')
    rows(lt, [("preamble", hx(PREAMBLE), "mono t-hexq", "7", "t-quiet"),
              ("SFD", hx(SFD), "mono t-hexq", "1", "t-quiet")], "lead")

    b(f'  <text class="sans t-group" x="{x0}" y="{lt + 2 * row + 30}">the frame · sizes in bytes</text>')
    ft = lt + 2 * row + 40
    n = 6
    fb = ft + n * row
    b('  <defs>' + HATCH.format(p='eth2n').strip() + '</defs>')
    b(f'  <rect class="strip" x="{x0 + .5}" y="{ft + .5}" width="{x1 - x0 - 1}" height="{n * row - 1}" rx="6"/>')
    b(f'  <rect class="tint" x="{x0 + 1}" y="{ft + 3 * row}" width="{x1 - x0 - 2}" height="{2 * row}"/>')
    b(f'  <rect fill="url(#eth2n-hatch)" x="{val_x - 12}" y="{ft + 4 * row + 1}" width="{x1 - val_x + 11}" height="{row - 1}"/>')
    b(f'  <path class="acc" stroke-width="2" d="M{x0 + 1} {ft + 3 * row + 1} H{x1 - 1}"/>')
    rows(ft, [("destination", hx(DST, ":"), "mono t-hex", "6", "t-name"),
              ("source", hx(SRC, ":"), "mono t-hex", "6", "t-name"),
              ("type", hx(ETHERTYPE), "mono t-hex", "2", "t-name"),
              ("payload", "ARP request", "sans t-desc", str(len(ARP)), "t-gacc"),
              ("", "padding", "sans t-desc", str(len(PAD)), "t-name"),
              ("FCS", hx(FCS), "mono t-hex", "4", "t-name")], "frame")
    b(f'  <text class="mono t-num" x="{name_x}" y="{ft + 4 * row + row / 2 + 4.5}">46–1500</text>')

    # Coverage bracket on the right: destination → padding, arrow into FCS
    bx = x1 + 12
    top, bot = ft + 6, ft + 5 * row - 6
    fy = ft + 5 * row + row / 2
    b(f'  <path class="acc" stroke-width="1.25" d="M{bx - 5} {top + .5} H{bx} V{bot} C{bx} {fy - 4}, {bx} {fy}, {x1 + 7} {fy}"/>')
    b(f'  <path class="acc-dot" d="M{x1 + 2} {fy} l8 -4 v8 z"/>')
    b(f'  <text class="sans t-note" x="{x0}" y="{fb + 34}">the FCS is a CRC-32 of the {len(COVERED)} bytes</text>')
    b(f'  <text class="sans t-note" x="{x0}" y="{fb + 52}">from destination to the end of the padding</text>')
    b(f'  <text class="sans t-note" x="{x0}" y="{fb + 70}">{len(COVERED)} + 4 = {len(COVERED) + 4}, the smallest frame allowed</text>')
    H = fb + 92
    a(f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>')
    o[0] = o[0].format(W=W, H=H)
    o.extend(body)
    o.append('</svg>')
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    (HERE / "ethernet-ii-frame.svg").write_text(wide(), encoding="utf-8")
    (HERE / "ethernet-ii-frame.narrow.svg").write_text(narrow(), encoding="utf-8")
    print("frame (dst → fcs):", hx(COVERED + FCS))
    print("fcs:", hx(FCS), "· covered bytes:", len(COVERED))

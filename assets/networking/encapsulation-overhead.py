#!/usr/bin/env python3
"""encapsulation-overhead — 100 bytes of payload become 178 bytes of time on the wire.

Used in Networking/Network Foundations/Encapsulation & Protocol Data Units.md
("Headers All the Way Down"). Writes, next to this file:
    encapsulation-overhead.svg              animated (embedded in the note)
    encapsulation-overhead.interactive.svg  interactive (the website)
    encapsulation-overhead.yaml             sidecar

Drawn to scale: one byte is the same width in every row, and the payload
stays in place while each layer adds its header. The sizes are the note's sum
(100 + 20 TCP + 20 IPv4 + 14 Ethernet + 4 FCS = 158; + 8 preamble/SFD + 12
interframe gap = 178); the generator adds them up and asserts the note's totals
and its 58 per cent overhead figure. Field values in the detail cards come from
the note's capture of WS-014 opening a connection to port 443.

    python3 assets/networking/encapsulation-overhead.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "encapsulation-overhead"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

# block: key, label, bytes, side (-1 before the payload, +1 after), row it is added in
BLOCKS = [("pre", "preamble + SFD", 8, -1, 5), ("eth", "Ethernet", 14, -1, 4), ("ip", "IPv4", 20, -1, 3),
          ("tcp", "TCP", 20, -1, 2), ("data", "payload", 100, 0, 1), ("fcs", "FCS", 4, +1, 4),
          ("ifg", "gap", 12, +1, 5)]
ROWS = [(1, "data", "the program's bytes"), (2, "segment", "+ TCP header"), (3, "packet", "+ IPv4 header"),
        (4, "frame", "+ Ethernet header and FCS"), (5, "on the wire", "+ preamble, SFD and gap")]
SIZE = {k: n for k, _, n, _, _ in BLOCKS}


def total(row):
    return sum(n for _, _, n, _, r in BLOCKS if r <= row)


assert [total(r) for r in range(1, 6)] == [100, 120, 140, 158, 178]
OVERHEAD = (total(4) - SIZE["data"]) / SIZE["data"]
assert round(OVERHEAD * 100) == 58                       # "Fifty-eight per cent overhead"

# ---- geometry: to scale, payload fixed in place ---------------------------------------
LX = 40                        # row labels
BX0, BX1 = 152, 680            # the byte scale
S = (BX1 - BX0) / total(5)     # px per byte
PX0 = BX0 + S * sum(n for _, _, n, side, _ in BLOCKS if side < 0)   # payload start, the same in every row
RH, GAP, TOP = 34, 14, 100


def row_y(r):
    return TOP + (r - 1) * (RH + GAP)


def extent(key):
    """x0, x1 of a block, from the payload outwards."""
    order = [b for b in BLOCKS]
    i = [b[0] for b in order].index(key)
    side = order[i][3]
    if side == 0:
        return PX0, PX0 + S * SIZE["data"]
    if side < 0:
        x1 = PX0 - S * sum(b[2] for b in order[i + 1:] if b[3] < 0)
        return x1 - S * order[i][2], x1
    x0 = PX0 + S * SIZE["data"] + S * sum(b[2] for b in order[:i] if b[3] > 0)
    return x0, x0 + S * order[i][2]


CSS = """
    .blk     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .blk-h   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.08; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .blk-w   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .new     { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .b-l     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 500; }
    .b-n     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .r-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .r-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .r-t     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .guide   { stroke: var(--c2r-line, #2F3440); stroke-width: 1; stroke-dasharray: 2 4; }
    .lead    { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.7; stroke-width: 1; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Encapsulation to scale: 100 bytes of payload, 158 in the frame, 178 on the wire"
DESC = ("Five rows, drawn to scale, with the 100-byte payload in the same place in each. Row 1, data: the "
        "payload alone, 100 bytes. Row 2, segment: a 20-byte TCP header in front, 120 bytes. Row 3, packet: a "
        "20-byte IPv4 header in front of that, 140 bytes. Row 4, frame: a 14-byte Ethernet header in front and a "
        "4-byte frame check sequence behind, 158 bytes. Row 5, on the wire: 8 bytes of preamble and start-of-frame "
        "delimiter before, and 12 bytes of interframe gap after, 178 bytes of time on the medium. 58 bytes of "
        "headers and trailer carry 100 bytes of data: 58 per cent overhead, in the lean case.")

T = 15.0
PH = [(0.4, 2.8), (2.8, 5.2), (5.2, 7.6), (7.6, 10.4), (10.4, 14.6)]


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Encapsulation, to scale '
          '<tspan class="sub" dx="8">one byte is the same width in every row</tspan></text>')
    # guides at the payload edges
    for r, name, note in ROWS:
        y = row_y(r)
        if not g_open(d, c("hold", r)):
            continue
        d.add(f'<text class="r-n" x="{LX}" y="{y + 15}">{esc(name)}</text>', 4)
        d.add(f'<text class="r-t mono" x="{LX}" y="{y + 29}">{total(r)} B</text>', 4)
        gid = f' id="{d.p}row5"' if r == 5 else ""
        d.add(f'<g{gid}>', 4)
        for key, label, n, side, added in BLOCKS:
            if added > r:
                continue
            x0, x1 = extent(key)
            cls = "blk" if key == "data" else ("blk-w" if key in ("pre", "ifg") else "blk-h")
            d.add(f'<g id="{d.p}b{r}-{key}">', 6)
            d.add(f'<rect class="{cls} hl" x="{x0 + .5:.1f}" y="{y + .5}" width="{x1 - x0 - 1:.1f}" '
                  f'height="{RH - 1}" rx="3"/>', 8)
            short = {"eth": "Eth"}.get(key, label)
            name = label if len(label) * 7 + 8 <= x1 - x0 else short
            if len(name) * 7 + 8 <= x1 - x0:
                d.add(f'<text class="b-l" x="{(x0 + x1) / 2:.1f}" y="{y + 15}" text-anchor="middle">{esc(name)}</text>', 8)
                d.add(f'<text class="b-n mono" x="{(x0 + x1) / 2:.1f}" y="{y + 28}" text-anchor="middle">{n}</text>', 8)
            else:
                d.add(f'<text class="b-n mono" x="{(x0 + x1) / 2:.1f}" y="{y + 22}" text-anchor="middle">{n}</text>', 8)
            if added == r and key != "data":
                d.add(f'<rect class="new" x="{x0 + .75:.1f}" y="{y + .75}" width="{x1 - x0 - 1.5:.1f}" '
                      f'height="{RH - 1.5}" rx="3"/>', 8)
            d.add('</g>', 6)
        d.add('</g>', 4)
        d.add(f'<text class="r-q" x="{BX1}" y="{y - 4}" text-anchor="end">{esc(note)}</text>', 4)
        d.add('</g>')
    # labels for the narrow blocks of the last rows, under row 5
    yb = row_y(5) + RH
    ry = yb + 34
    if g_open(d, c("hold", 5)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">58 per cent overhead: </tspan>'
              f'58 bytes of headers and trailer to carry 100, in the lean case.</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">Timestamps make a real TCP header 32 bytes; a VLAN tag adds '
              f'4 more. Small messages pay the most.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("eo-a-", T, PH)
    d = Doc(SLUG, "eo-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 28 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Data.", "The program hands 100 bytes to its socket."),
            2: ("Segment.", "TCP adds 20 bytes: ports, sequence, flags."),
            3: ("Packet.", "IPv4 adds 20 bytes: addresses, TTL, protocol."),
            4: ("Frame.", "Ethernet adds 14 in front and a 4-byte FCS behind."),
            5: ("On the wire.", "Preamble, SFD and gap: 178 bytes of time.")},
           '<tspan class="st-b">100</tspan> → 120 → 140 → <tspan class="st-b">158</tspan> in the frame → '
           '<tspan class="st-b">178</tspan> on the medium')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "pre": ("Preamble + SFD", "8 bytes · physical", [
        ("carries", "a fixed bit pattern", "clock sync, then “a frame starts”", False),
        ("seen by", "no capture tool", "the NIC strips it", False),
        ("with the gap", "20 bytes per frame", "time on the medium, not data", True)]),
    "eth": ("Ethernet header", "14 bytes · link", [
        ("carries", "dst, src, ethertype", "00:00:5e:00:53:01 ← :0e", False),
        ("demux key", "ethertype 0x0800", "“an IPv4 header follows”", True),
        ("lifetime", "one link", "rebuilt at every hop", True)]),
    "ip": ("IPv4 header", "20 bytes · internet", [
        ("carries", "addresses, TTL", "10.10.10.14 → 203.0.113.20, ttl 64", False),
        ("demux key", "protocol 6", "“a TCP header follows”", True),
        ("lifetime", "end to end", "TTL and checksum change per hop", False)]),
    "tcp": ("TCP header", "20 bytes · transport", [
        ("carries", "ports, seq, flags", "52418 → 443", False),
        ("demux key", "destination port 443", "which program receives it", True),
        ("lifetime", "end to end", "routers never touch it", False)]),
    "data": ("Payload", "100 bytes · application", [
        ("carries", "the program's bytes", "the only part anyone wanted", True),
        ("share", "56% of the wire time", "100 of 178 bytes", False),
        ("if smaller", "the overhead stays", "headers do not shrink with it", False)]),
    "fcs": ("Frame check sequence", "4 bytes · link", [
        ("carries", "a CRC-32", "over header and payload", False),
        ("on mismatch", "silent discard", "detects, never corrects", True),
        ("seen by", "no capture tool", "checked, then dropped by the NIC", False)]),
    "ifg": ("Interframe gap", "12 bytes of idle", [
        ("carries", "nothing", "enforced silence between frames", False),
        ("costs", "time on the medium", "the same for every frame", True),
        ("so", "tiny frames are expensive", "the gap does not shrink either", False)]),
}


def interactive():
    p = "eo-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}b5-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a block in the last row, or Tab to it, to read what it carries and how long it lives.")
    drawer(d, ct, ch, CARDS, {k: sum(extent(k)) / 2 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Network Foundations/Encapsulation & Protocol Data Units.md",
                 emphasis="the header each layer adds, outlined in the row where it appears",
                 resting="all five rows, with the overhead reading",
                 a11y={"animated": {"title_id": "eo-a-title", "desc_id": "eo-a-desc"},
                       "interactive": {"title_id": "eo-i-title", "desc_id": "eo-i-desc",
                                       "fields": "the seven blocks of the last row, keyboard focusable"}},
                 facts={"source": "the note's byte sum and its SYN capture from WS-014",
                        "to_scale": f"{S:.3f} px per byte in every row; the payload never moves",
                        "verified": ("The generator sums each row and asserts 100, 120, 140, 158 and 178 bytes, "
                                     "and 58 per cent overhead for the frame.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""udp-header — the whole of UDP: eight bytes, four fields, and nothing that builds a connection.

Used in Networking/Transport Layer & Sockets/UDP & Connectionless Transport.md
("Eight Bytes and No Promises"). Writes, next to this file:
    udp-header.svg              static (embedded in the note)
    udp-header.interactive.svg  interactive (the website)
    udp-header.yaml             sidecar

One real datagram, drawn in the RFC 768 word layout: WS-014 (10.10.10.14)
asking DC01 (10.10.20.10) for app01.meridian.test over DNS. The DNS query is
built byte by byte, and the length and checksum are computed from it — the
checksum over the IPv4 pseudo-header, exactly as a sending stack does — so the
picture can never drift from the facts. The generator asserts the note's table:
four 2-byte fields, an 8-byte header, and TCP's 20-byte minimum beside it.

    python3 assets/networking/udp-header.py
"""
import ipaddress
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "udp-header"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

# ---- the datagram --------------------------------------------------------------------
SRC_IP, DST_IP = ipaddress.ip_address("10.10.10.14"), ipaddress.ip_address("10.10.20.10")   # WS-014 -> DC01
SPORT, DPORT = 51284, 53
QNAME = "app01.meridian.test"


def dns_query(name, qid=0x2a7c):
    hdr = struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0)          # RD set, one question
    q = b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\x00"
    return hdr + q + struct.pack("!HH", 1, 1)                        # QTYPE A, QCLASS IN


def csum16(data):
    if len(data) % 2:
        data += b"\x00"
    s = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


PAYLOAD = dns_query(QNAME)
LENGTH = 8 + len(PAYLOAD)
PSEUDO = SRC_IP.packed + DST_IP.packed + struct.pack("!BBH", 0, 17, LENGTH)
CHECKSUM = csum16(PSEUDO + struct.pack("!HHHH", SPORT, DPORT, LENGTH, 0) + PAYLOAD) or 0xFFFF
HEADER = struct.pack("!HHHH", SPORT, DPORT, LENGTH, CHECKSUM)

assert len(HEADER) == 8                                    # the note: "Its entire header is eight bytes"
assert len(PAYLOAD) == 37 and LENGTH == 45                 # 12 DNS header + 21 name + 4 type/class
assert csum16(PSEUDO + HEADER + PAYLOAD) == 0              # the receiver's check: the sum folds to zero
TCP_MIN = 20                                               # the note: "TCP's twenty-byte minimum header"


def hx(b):
    return " ".join(f"{x:02x}" for x in b)


FIELDS = [  # key, name, bytes, value shown, what it is for (from the note's table)
    ("sport", "source port", HEADER[0:2], str(SPORT), "where a reply should go"),
    ("dport", "destination port", HEADER[2:4], str(DPORT), "which program receives this"),
    ("len", "length", HEADER[4:6], str(LENGTH), "header plus payload, in bytes"),
    ("sum", "checksum", HEADER[6:8], f"0x{CHECKSUM:04x}", "optional in IPv4, mandatory in IPv6"),
]

# ---- geometry ------------------------------------------------------------------------
GX0, GX1 = 72, 648                   # the 32-bit word, 18 px per bit
BITW = (GX1 - GX0) / 32
WY0, WH = 100, 62                    # first word's top, word height
PY0 = WY0 + 2 * WH + 14              # payload strip
PH = 40
TY0 = PY0 + PH + 58                  # the TCP comparison bar
BYTE = (GX1 - GX0) / 20              # 20 bytes (TCP's minimum) span the full word width

CSS = """
    .fld     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .pay     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .bitt    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .f-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .f-v     { fill: $ACC; font-size: 15px; font-weight: 600; }
    .f-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .f-w     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .p-t     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .udpbar  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .tcpbar  { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .b-l     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .b-la    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .b-m     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The UDP header: eight bytes, four fields, and no connection"
DESC = (f"A real UDP datagram: WS-014, 10.10.10.14, sending a DNS query for {QNAME} to DC01, 10.10.20.10, drawn in "
        f"32-bit words. The first word holds the source port, {SPORT}, and the destination port, {DPORT}, two bytes "
        f"each. The second word holds the length, {LENGTH} — the 8-byte header plus the {len(PAYLOAD)}-byte DNS "
        f"query — and the checksum, 0x{CHECKSUM:04x}, computed over an IPv4 pseudo-header, the UDP header and the "
        f"payload. That is the whole header: 8 bytes, with no sequence number, acknowledgment, flags or window. "
        f"Beneath it, the same 8 bytes set against TCP's 20-byte minimum header.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">The whole of UDP '
          '<tspan class="sub" dx="8">one DNS query from WS-014 to DC01, in 32-bit words</tspan></text>')
    # bit ruler
    for b in (0, 8, 16, 24, 31):
        x = GX0 + (b + .5) * BITW
        d.text(x, WY0 - 12, str(b), "ax mono", "middle")
    d.text(GX0 - 12, WY0 - 12, "bit", "ax", "end")
    for i in range(33):
        x = GX0 + i * BITW
        d.add(f'<line class="bitt" x1="{x:.1f}" y1="{WY0 - 6}" x2="{x:.1f}" y2="{WY0 - 1}"/>')
    # the two words
    for i, (key, name, raw, val, _) in enumerate(FIELDS):
        row, col = divmod(i, 2)
        x0 = GX0 + col * 16 * BITW
        y0 = WY0 + row * WH
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="fld hl" x="{x0 + .5:.1f}" y="{y0 + .5}" width="{16 * BITW - 1:.1f}" height="{WH - 1}" rx="4"/>', 4)
        cx = x0 + 8 * BITW
        d.add(f'<text class="f-n" x="{cx:.1f}" y="{y0 + 19}" text-anchor="middle">{esc(name)}</text>', 4)
        d.add(f'<text class="f-v mono" x="{cx:.1f}" y="{y0 + 39}" text-anchor="middle">{esc(val)}</text>', 4)
        d.add(f'<text class="f-h mono" x="{cx:.1f}" y="{y0 + 54}" text-anchor="middle">{hx(raw)} · 2 bytes</text>', 4)
        d.add('</g>')
    for row in range(2):
        y = WY0 + row * WH + WH / 2 + 4
        d.text(GX1 + 12, y, f"word {row}", "f-w")
        d.text(GX0 - 12, y, f"bytes {row * 4}–{row * 4 + 3}", "f-w", "end")
    # payload
    d.add(f'<g id="{d.p}f-pay">')
    d.add(f'<rect class="pay hl" x="{GX0 + .5}" y="{PY0 + .5}" width="{GX1 - GX0 - 1}" height="{PH - 1}" rx="4"/>', 4)
    d.add(f'<text class="p-t" x="{(GX0 + GX1) / 2}" y="{PY0 + 25}" text-anchor="middle">'
          f'payload · the DNS query for {esc(QNAME)} · {len(PAYLOAD)} bytes</text>', 4)
    d.add('</g>')
    # the comparison: 8 bytes against TCP's 20, to scale
    d.text(GX0, TY0 - 12, "header size, to scale", "b-m")
    ux1 = GX0 + 8 * BYTE
    d.add(f'<rect class="udpbar" x="{GX0 + .5}" y="{TY0 + .5}" width="{ux1 - GX0 - 1:.1f}" height="21" rx="3"/>')
    d.text(GX0 + 10, TY0 + 15, "UDP · 8 bytes", "b-la")
    d.add(f'<rect class="tcpbar" x="{GX0 + .5}" y="{TY0 + 30.5}" width="{GX1 - GX0 - 1}" height="21" rx="3"/>')
    d.text(GX0 + 10, TY0 + 45, "TCP · 20 bytes minimum", "b-l")
    d.text(GX1 - 10, TY0 + 45, "sequence · acknowledgment · flags · window", "b-m", "end")
    ry = TY0 + 84
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Ports, a length, a checksum — and nothing else. </tspan>'
          f'No field here could hold a sequence</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">number or a handshake, so the receiver cannot check who really sent it.</text>')
    return ry + 20


CARDS = {
    "sport": ("Source port", f"{SPORT} · bytes 0–1", [
        ("chosen by", "WS-014's kernel", "an ephemeral port", False),
        ("used for", "the reply", "DC01 answers to this port", False),
        ("may be", "zero", "when no reply is expected", False)]),
    "dport": ("Destination port", f"{DPORT} · bytes 2–3", [
        ("names", "the program", "the DNS server on DC01", False),
        ("the only", "demultiplexing key", "the one service UDP adds to IP", True),
        ("but", "a convention", "nothing forces DNS onto 53", False)]),
    "len": ("Length", f"{LENGTH} · bytes 4–5", [
        ("counts", "header + payload", f"8 + {len(PAYLOAD)} = {LENGTH}", True),
        ("so", "no partial delivery", "the datagram arrives whole or not at all", False)]),
    "sum": ("Checksum", f"0x{CHECKSUM:04x} · bytes 6–7", [
        ("covers", "pseudo-header + UDP", "source and destination IP included", True),
        ("IPv4", "optional", "zero means not computed", False),
        ("IPv6", "mandatory", "there is no IP header checksum", False),
        ("checks", "corruption", "not who sent it", True)]),
    "pay": ("Payload", f"{len(PAYLOAD)} bytes", [
        ("here", "a DNS query", f"for {QNAME}", False),
        ("one", "self-contained datagram", "no relation to the next one", True)]),
}


def static():
    d = Doc(SLUG, "udp-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "udp-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see what it carries.")
    cx = {"sport": GX0 + 8 * BITW, "dport": GX0 + 24 * BITW, "len": GX0 + 8 * BITW,
          "sum": GX0 + 24 * BITW, "pay": (GX0 + GX1) / 2}
    drawer(d, ct, ch, CARDS, {k: round(v) for k, v in cx.items()})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Transport Layer & Sockets/UDP & Connectionless Transport.md",
                 emphasis="the four 2-byte fields, and the 8-byte bar against TCP's 20",
                 resting="the whole header (static asset)",
                 a11y={"static": {"title_id": "udp-s-title", "desc_id": "udp-s-desc"},
                       "interactive": {"title_id": "udp-i-title", "desc_id": "udp-i-desc",
                                       "fields": "the four header fields and the payload, keyboard focusable"}},
                 facts={"source": "the note's UDP header table; addresses from The Thread (WS-014, DC01)",
                        "datagram": f"DNS A query for {QNAME}, {SRC_IP}:{SPORT} -> {DST_IP}:{DPORT}",
                        "header_hex": hx(HEADER),
                        "verified": ("The generator builds the DNS query, computes the length and the checksum over "
                                     "the IPv4 pseudo-header, asserts the header is 8 bytes and that the receiver's "
                                     "checksum test folds to zero.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))
    print("header:", hx(HEADER), "· payload", len(PAYLOAD), "· length", LENGTH, f"· checksum 0x{CHECKSUM:04x}")


if __name__ == "__main__":
    main()

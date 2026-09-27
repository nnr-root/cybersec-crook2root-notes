#!/usr/bin/env python3
"""wireguard-overhead — what a tunnel costs in bytes, and where WireGuard's 1420 comes from.

Used in Networking/Network Security Architecture/VPNs & Encrypted Tunnels.md
("A Private Network Over a Public One"). Writes, next to this file:
    wireguard-overhead.svg              static (embedded in the note)
    wireguard-overhead.interactive.svg  interactive (the website)
    wireguard-overhead.yaml             sidecar

A WireGuard data packet wraps the inner IP packet in: an outer IP header, a UDP header,
WireGuard's 16-byte data-message header (type, reserved, receiver index, counter) and a
16-byte Poly1305 authentication tag after the encrypted payload. The generator sums the
wrapping for an IPv4 and an IPv6 outer path, derives the largest inner packet a 1,500-byte
link can carry, and asserts that 1,500 minus the IPv6 overhead is WireGuard's default
interface MTU of 1,420 — the value chosen so one setting works on either outer family.
Header fields are drawn to scale; the encrypted payload is drawn compressed.

    python3 assets/networking/wireguard-overhead.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "wireguard-overhead"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

LINK_MTU = 1500
WG_HDR = [("type", 1), ("reserved", 3), ("receiver", 4), ("counter", 8)]      # the data-message header
TAG = 16                                                                       # Poly1305 tag
UDP = 8
OUTER = {"IPv4": 20, "IPv6": 40}
WG_HDR_LEN = sum(n for _, n in WG_HDR)
OVERHEAD = {fam: ip + UDP + WG_HDR_LEN + TAG for fam, ip in OUTER.items()}
INNER_MAX = {fam: LINK_MTU - o for fam, o in OVERHEAD.items()}
assert WG_HDR_LEN == 16
assert OVERHEAD == {"IPv4": 60, "IPv6": 80}
assert INNER_MAX == {"IPv4": 1440, "IPv6": 1420}
WG_DEFAULT_MTU = min(INNER_MAX.values())
assert WG_DEFAULT_MTU == 1420                                                  # wg-quick's default: safe on either family

# ---- geometry ------------------------------------------------------------------------
X0 = 56
S = 3.6                               # px per byte for the headers, to scale
PAY_W = 170                           # the encrypted inner packet, compressed
ROW_H = 44
TOP = 120

CSS = """
    .f       { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .f-wg    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .f-pay   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .brk     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; fill: none; }
    .fn      { fill: var(--c2r-text, #E6E8EE); font-size: 10.5px; font-weight: 600; }
    .fn-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .fb      { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .fam     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .sum     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .sum-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "WireGuard encapsulation: what the tunnel costs in bytes, and where the 1,420 MTU comes from"
DESC = ("A WireGuard data packet, field by field. The inner IP packet is encrypted and carried after a 16-byte "
        "WireGuard header — type, reserved, receiver index and counter — and followed by a 16-byte authentication "
        "tag, all inside a UDP header of 8 bytes and an outer IP header. Over IPv4 the outer header is 20 bytes, so "
        "the wrapping costs 60 bytes and a 1,500-byte link carries an inner packet of at most 1,440. Over IPv6 the "
        "outer header is 40 bytes, the wrapping costs 80, and the inner packet can be at most 1,420 — which is why "
        "WireGuard defaults its interface MTU to 1,420: one value that fits on either outer path.")


def row(d, fam, y):
    parts = [(f"outer {fam}", OUTER[fam], "f"), ("UDP", UDP, "f"), ("WG header", WG_HDR_LEN, "f-wg"),
             ("encrypted inner packet", None, "f-pay"), ("tag", TAG, "f-wg")]
    x = X0 + 64
    d.add(f'<g id="{d.p}r-{fam.lower()}">')
    d.add(f'<text class="fam" x="{X0}" y="{y + ROW_H / 2 + 4}">{fam}</text>', 4)
    for name, b, cls in parts:
        w = PAY_W if b is None else b * S
        d.add(f'<rect class="{cls} hl" x="{x + .5:.1f}" y="{y + .5}" width="{w - 1:.1f}" height="{ROW_H - 1}" rx="3"/>', 4)
        if b is None:
            d.add(f'<text class="fn" x="{x + w / 2:.1f}" y="{y + 19}" text-anchor="middle">{esc(name)}</text>', 4)
            d.add(f'<text class="fb" x="{x + w / 2:.1f}" y="{y + 33}" text-anchor="middle">up to {INNER_MAX[fam]:,} bytes</text>', 4)
            bx = x + w / 2 + 70
            for yy in (y, y + ROW_H):
                d.add(f'<path class="brk" d="M{bx - 4} {yy + 3} l6 -6 m2 6 l6 -6"/>', 4)
        else:
            if w >= 20:
                cls_t = "fn-a" if cls == "f-wg" else "fn"
                label = name if w >= 70 else name.split()[0]
                d.add(f'<text class="{cls_t}" x="{x + w / 2:.1f}" y="{y + 19}" text-anchor="middle">{esc(label)}</text>', 4)
            d.add(f'<text class="fb mono" x="{x + w / 2:.1f}" y="{y + 33}" text-anchor="middle">{b}</text>', 4)
        x += w
    d.add(f'<text class="sum" x="{x + 12:.1f}" y="{y + 19}">wrapping <tspan class="sum-a">{OVERHEAD[fam]}</tspan></text>', 4)
    d.add(f'<text class="sum" x="{x + 12:.1f}" y="{y + 34}">inner ≤ {INNER_MAX[fam]:,}</text>', 4)
    d.add('</g>')
    return x


def drawing(d):
    d.add('<text class="title" x="40" y="42">What a tunnel costs '
          '<tspan class="sub" dx="8">a WireGuard data packet · header fields to scale, sizes in bytes</tspan></text>')
    d.text(X0 + 64, TOP - 34, "outer headers", "col-h")
    d.text(X0 + 64 + (20 + UDP) * S + 4, TOP - 34, "WireGuard: 16-byte header, then the payload, then a 16-byte tag", "col-h")
    row(d, "IPv4", TOP)
    row(d, "IPv6", TOP + ROW_H + 30)
    wx = X0 + 64 + (20 + UDP) * S
    fy = TOP + 2 * ROW_H + 30 + 22
    d.text(wx, fy, "WG header = " + " + ".join(f"{n} {b}" for n, b in WG_HDR) + f" = {WG_HDR_LEN} bytes", "fb")
    ry = fy + 40
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">1,500 − 80 = 1,420. </tspan>'
          f'WireGuard defaults its MTU to the IPv6 figure so one setting fits</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">either outer path — and every tunnel shrinks the packet it carries, which is where VPN MTU trouble starts.</text>')
    return ry + 20


CARDS = {
    "ipv4": ("Over an IPv4 path", f"{OVERHEAD['IPv4']} bytes of wrapping", [
        ("outer IP", "20", "IPv4 header, no options", False),
        ("UDP", "8", "WireGuard rides UDP", False),
        ("WireGuard", "16 + 16", "header and authentication tag", True),
        ("inner packet", f"≤ {INNER_MAX['IPv4']:,}", "on a 1,500-byte link", False)]),
    "ipv6": ("Over an IPv6 path", f"{OVERHEAD['IPv6']} bytes of wrapping", [
        ("outer IP", "40", "the fixed IPv6 header", False),
        ("inner packet", f"≤ {INNER_MAX['IPv6']:,}", "the smaller of the two", True),
        ("so", "default MTU 1,420", "fits either outer family", True)]),
}


def static():
    d = Doc(SLUG, "wgo-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "wgo-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a row, or Tab to it, to see where each byte of overhead goes.")
    drawer(d, ct, ch, CARDS, {"ipv4": 200, "ipv6": 200})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Network Security Architecture/VPNs & Encrypted Tunnels.md",
                 emphasis="the WireGuard header and tag, and the two overhead totals",
                 resting="both outer families (static asset)",
                 a11y={"static": {"title_id": "wgo-s-title", "desc_id": "wgo-s-desc"},
                       "interactive": {"title_id": "wgo-i-title", "desc_id": "wgo-i-desc",
                                       "fields": "the IPv4 and IPv6 rows, keyboard focusable"}},
                 facts={"source": "the WireGuard data-message format; the note's encapsulation and MTU remarks",
                        "sizes": "WireGuard header 16 (1+3+4+8), tag 16, UDP 8, IPv4 20, IPv6 40",
                        "verified": ("The generator sums the wrapping for both outer families, asserts 60 and 80 "
                                     "bytes, inner maxima of 1,440 and 1,420, and that 1,420 is the default MTU.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

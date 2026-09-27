#!/usr/bin/env python3
"""tcpip-hourglass — OSI's seven layers, the four TCP/IP ships, and IP as the narrow waist.

Used in Networking/Network Foundations/The TCP-IP Model.md ("The Hourglass: Why IP
Is the Waist"), where it replaces the Mermaid hourglass. Writes, next to this file:
    tcpip-hourglass.svg              static (embedded in the note)
    tcpip-hourglass.interactive.svg  interactive (the website)
    tcpip-hourglass.yaml             sidecar

The mapping is the note's RFC 1122 table; the protocols in each band are the
note's hourglass. The shape is computed from them: each band is as wide as the
number of protocols it holds, so the waist is narrow because IP is alone there,
not because it was drawn that way.

    python3 assets/networking/tcpip-hourglass.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "tcpip-hourglass"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

OSI = {7: "Application", 6: "Presentation", 5: "Session", 4: "Transport", 3: "Network", 2: "Data Link", 1: "Physical"}
# TCP/IP layer: (OSI layers it covers, protocols in the note's hourglass)
TCPIP = [("Application", (7, 6, 5), ["HTTP", "DNS", "SSH", "SMTP"]),
         ("Transport", (4,), ["TCP", "UDP"]),
         ("Internet", (3,), ["IP"]),
         ("Link", (2, 1), ["Ethernet", "802.11", "PPP", "Cellular"])]
assert sorted(l for _, ls, _ in TCPIP for l in ls) == list(range(1, 8))   # every OSI layer mapped once
WAIST = min(TCPIP, key=lambda t: len(t[2]))
assert WAIST[0] == "Internet" and WAIST[2] == ["IP"]                        # the waist is IP, alone

# ---- geometry ------------------------------------------------------------------------
RH, GAP = 34, 5
TOP = 100
OX0, OX1 = 40, 196          # OSI column
MX0, MX1 = 218, 502         # the hourglass
TX0, TX1 = 524, 680         # TCP/IP column
ROWY = {l: TOP + (7 - l) * (RH + GAP) for l in range(1, 8)}
CHIP_W, CHIP_H, CHIP_GAP = 62, 24, 8


def band(layers):
    y0 = min(ROWY[l] for l in layers)
    y1 = max(ROWY[l] for l in layers) + RH
    return y0, y1


CSS = """
    .osi     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .tcp     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .glass   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.06; stroke: $ACC; stroke-opacity: 0.45; stroke-width: 1; }
    .chip    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .chip-a  { fill: var(--c2r-cover, #161A1F); stroke: $ACC; stroke-width: 1.5; }
    .map     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; fill: none; }
    .n       { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 600; }
    .l       { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .l-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 12.5px; }
    .tl      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .tl-a    { fill: $ACC; font-size: 13px; font-weight: 600; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .chip-t  { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .chip-ta { fill: $ACC; font-size: 12px; font-weight: 600; }
    .waist   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "OSI and TCP/IP side by side, with IP as the narrow waist"
DESC = ("Left, the seven OSI layers. Right, the four TCP/IP layers of RFC 1122 and the OSI layers each covers: "
        "Application covers OSI 7, 6 and 5; Transport covers 4; Internet covers 3; Link covers 2 and 1. Between "
        "them, the protocols of each TCP/IP layer, drawn as an hourglass: HTTP, DNS, SSH and SMTP at the top; TCP "
        "and UDP below them; IP alone in the middle; Ethernet, 802.11, PPP and cellular at the bottom. IP is the "
        "narrow waist: everything above depends on it, and nothing below needs to know what rides on it.")


def chips_row(n, cy):
    total = n * CHIP_W + (n - 1) * CHIP_GAP
    x = (MX0 + MX1) / 2 - total / 2
    return [(x + i * (CHIP_W + CHIP_GAP), cy) for i in range(n)]


def drawing(d):
    d.add('<text class="title" x="40" y="42">Two models, one stack '
          '<tspan class="sub" dx="8">seven layers named, four shipped, one waist</tspan></text>')
    d.text(OX0, TOP - 14, "OSI · the vocabulary", "col-h")
    d.text(TX0, TOP - 14, "TCP/IP · what runs", "col-h")
    # OSI rows
    for l in range(7, 0, -1):
        y = ROWY[l]
        d.add(f'<rect class="osi" x="{OX0 + .5}" y="{y + .5}" width="{OX1 - OX0 - 1}" height="{RH - 1}" rx="5"/>')
        d.text(OX0 + 16, y + RH / 2 + 4, str(l), "n", "middle")
        d.text(OX0 + 32, y + RH / 2 + 4.5, OSI[l], "l" if l not in (5, 6) else "l-q")
    # the hourglass silhouette, from each band's protocol count
    pts_l, pts_r = [], []
    for name, layers, protos in TCPIP:
        y0, y1 = band(layers)
        n = len(protos)
        half = (n * CHIP_W + (n - 1) * CHIP_GAP) / 2 + 12
        cx = (MX0 + MX1) / 2
        pts_l += [(cx - half, y0 + 3), (cx - half, y1 - 3)]
        pts_r += [(cx + half, y0 + 3), (cx + half, y1 - 3)]
    poly = pts_l + pts_r[::-1]
    d.add('<path class="glass" d="M' + " L".join(f"{x:g} {y:g}" for x, y in poly) + ' Z"/>')
    # TCP/IP bands, mapping brackets, chips
    for name, layers, protos in TCPIP:
        y0, y1 = band(layers)
        key = name.lower()
        waist = name == WAIST[0]
        d.add(f'<g id="{d.p}band-{key}">')
        d.add(f'<rect class="tcp hl" x="{TX0 + .5}" y="{y0 + .5}" width="{TX1 - TX0 - 1}" height="{y1 - y0 - 1}" rx="6"/>', 4)
        osi = "OSI " + " + ".join(str(l) for l in layers)
        mid = (y0 + y1) / 2
        if len(layers) > 1:        # tall band: the mapping sits under the name
            d.add(f'<text class="{"tl-a" if waist else "tl"}" x="{TX0 + 16}" y="{mid - 3}">{name}</text>', 4)
            d.add(f'<text class="n" x="{TX0 + 16}" y="{mid + 15}">{osi}</text>', 4)
        else:
            d.add(f'<text class="{"tl-a" if waist else "tl"}" x="{TX0 + 16}" y="{mid + 4.5}">{name}</text>', 4)
            d.add(f'<text class="n" x="{TX1 - 14}" y="{mid + 4}" text-anchor="end">{osi}</text>', 4)
        cy = (y0 + y1) / 2
        for (x, _), p in zip(chips_row(len(protos), cy), protos):
            d.add(f'<rect class="{"chip-a" if waist else "chip"}" x="{x + .5}" y="{cy - CHIP_H / 2 + .5}" '
                  f'width="{CHIP_W - 1}" height="{CHIP_H - 1}" rx="4"/>', 4)
            d.add(f'<text class="{"chip-ta" if waist else "chip-t"}" x="{x + CHIP_W / 2}" y="{cy + 4}" '
                  f'text-anchor="middle">{esc(p)}</text>', 4)
        d.add('</g>')
        # bracket from the OSI rows it covers
        d.add(f'<path class="map" d="M{OX1 + 6} {y0 + 4} h6 V{y1 - 4} h-6"/>')
    # waist label
    y0, y1 = band(WAIST[1])
    cx = (MX0 + MX1) / 2
    d.text(cx + CHIP_W / 2 + 22, (y0 + y1) / 2 + 4, "the narrow waist", "waist")
    # the reading
    ry = ROWY[1] + RH + 34
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Wide at both ends, one protocol in the middle. </tspan>'
          f'A new application or link only has to speak IP,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">which is why the Internet scaled, and why a change at the waist, '
          f'like IPv6, takes decades.</text>')
    return ry + 20


CARDS = {
    "application": ("Application", "OSI 7 + 6 + 5", [
        ("job", "what the program cares about", "dialogue and encoding included", False),
        ("protocols", "HTTP, DNS, SSH, SMTP, TLS", "", False),
        ("to forge here", "be able to connect", "anyone on the Internet", True)]),
    "transport": ("Transport", "OSI 4", [
        ("job", "the right program", "with or without reliability", False),
        ("protocols", "TCP, UDP", "", False),
        ("to forge here", "be on-path", "or guess connection state", True)]),
    "internet": ("Internet", "OSI 3 · the waist", [
        ("job", "address and route", "between networks", False),
        ("protocols", "IP, ICMP, IPsec", "IP alone at the waist", True),
        ("to forge here", "send a chosen source", "from any network that permits it", True)]),
    "link": ("Link", "OSI 2 + 1", [
        ("job", "one frame, one link", "copper, fibre or radio", False),
        ("protocols", "Ethernet, 802.11, ARP, PPP", "", False),
        ("to forge here", "be on the segment", "an insider, or one foothold", True)]),
}


def static():
    d = Doc(SLUG, "thg-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    end = drawing(d)
    d.h = end + 26
    return d


def interactive():
    p = "thg-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}band-{k}", k, f"{CARDS[k][0]} layer, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a TCP/IP layer, or Tab to it, to see what an attacker needs to forge there.")
    drawer(d, ct, ch, CARDS, {k: (TX0 + TX1) / 2 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="stack", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Network Foundations/The TCP-IP Model.md",
                 emphasis="IP alone at the waist",
                 resting="the whole diagram (static asset)",
                 a11y={"static": {"title_id": "thg-s-title", "desc_id": "thg-s-desc"},
                       "interactive": {"title_id": "thg-i-title", "desc_id": "thg-i-desc",
                                       "fields": "the four TCP/IP layers, keyboard focusable"}},
                 facts={"source": "the note's RFC 1122 mapping table, its hourglass, and its 'who can lie where' table",
                        "shape": "each band's width is computed from the number of protocols in it",
                        "verified": ("The generator asserts every OSI layer is mapped exactly once and that the "
                                     "narrowest band is the Internet layer, holding IP alone.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

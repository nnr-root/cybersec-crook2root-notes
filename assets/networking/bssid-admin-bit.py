#!/usr/bin/env python3
"""bssid-admin-bit — two access points named MERIDIAN-CORP, and what each field of the scan is worth.

Used in Networking/Wireless Networking/Wireless Reconnaissance & Defense.md (the rogue-AP
survey). Writes, next to this file:
    bssid-admin-bit.svg              static (embedded in the note)
    bssid-admin-bit.interactive.svg  interactive (the website)
    bssid-admin-bit.yaml             sidecar

The two scan entries are parsed from the note's iw excerpt, and the inventory verdict from
the note's own sentence. The generator lays the evidence out as a defender weighs it: the
SSID is identical and proves nothing; membership of the authorized-AP inventory decides;
bit 1 of the BSSID's first octet (universal/local) is a free hint; security and signal
are corroboration. It asserts the bit values the note's octet expansion states: 0x6a has
bit 1 set (locally administered) and bit 0 clear (unicast); 0x00 has both clear.

    python3 assets/networking/bssid-admin-bit.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "bssid-admin-bit"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Wireless Networking/Wireless Reconnaissance & Defense.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

ENTRY = re.compile(r"^BSS ([0-9a-f:]{17})\n\tfreq: (\d+)\n\tsignal: (-\d+)\.00 dBm\n\tSSID: (\S+).*\n\t(RSN|Privacy):\s*(.*?)(?:\s+<--.*)?$", re.M)
SCAN = ENTRY.findall(TEXT)
assert len(SCAN) == 2
(REAL, RF, RS, RSSID, _, RSEC), (ROGUE, GF, GS, GSSID, _, GSEC) = SCAN
assert RSSID == GSSID == "MERIDIAN-CORP"                                   # the name proves nothing
assert f"`{REAL}` is on the authorized inventory and `{ROGUE}` is not" in TEXT
INV = {REAL: True, ROGUE: False}


def octet_bits(mac):
    o = int(mac[:2], 16)
    return o, (o >> 1) & 1, o & 1


assert octet_bits(ROGUE) == (0x6a, 1, 0) and "0x6a = 0110 1010" in TEXT    # locally administered, unicast
assert octet_bits(REAL) == (0x00, 0, 0) and "0x00 = 0000 0000" in TEXT     # globally unique, unicast
assert "CCMP" in RSEC and "no RSN/WPA" in GSEC and int(RS) > int(GS)

# ---- geometry ------------------------------------------------------------------------
LX = 40
CA, CB = 172, 378                      # the two AP columns (left edges)
CWID = 190
VX = 574                               # the verdict column
TOP = 76
HH = 52                                # header row
ROWS = [("ssid", 36), ("inv", 36), ("ul", 64), ("sec", 36)]

CSS = """
    .col     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .col-a   { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .rule    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .row     { fill: transparent; stroke: none; }
    .hit     { fill: transparent; }
    .bit     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .bit-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .h       { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .h-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .mac     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .rl      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .v       { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .v-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .b       { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .b-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .w       { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .w-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Two access points both named MERIDIAN-CORP, and what each field of the scan is worth to a defender"
DESC = (f"The two scan entries from the note side by side. Both advertise the SSID MERIDIAN-CORP, which proves "
        f"nothing, because anyone can type any name into an access point. The deciding row is the inventory: "
        f"{REAL} is on Meridian's authorized-AP list and {ROGUE} is not. The first octet of each BSSID is a free "
        f"hint: 0x00 has bit 1 clear, a globally unique vendor-assigned address, while 0x6a, 0110 1010, has bit 1 "
        f"set, a locally administered address such as a software access point uses. Bit 0 is clear in both, so "
        f"both are unicast. Security and signal, CCMP at {RS} dBm against open at {GS} dBm, only corroborate: "
        f"a careful impostor would copy both.")


def bits_cell(d, x, y, mac):
    o, b1, b0 = octet_bits(mac)
    s = f"{o:08b}"
    d.add(f'<text class="mac mono" x="{x}" y="{y + 15}">0x{o:02x}</text>', 4)
    for k, ch in enumerate(s):
        bx = x + 36 + k * 14 + (6 if k >= 4 else 0)
        hot = k == 6
        d.add(f'<rect class="{"bit-a" if hot and b1 else "bit"}" x="{bx + .5}" y="{y + 2.5}" width="12" height="18" rx="2"/>', 4)
        d.add(f'<text class="{"b-a" if hot and b1 else "b"} mono" x="{bx + 6.5}" y="{y + 15}" text-anchor="middle">{ch}</text>', 4)
    txt = "locally administered" if b1 else "vendor-assigned (OUI)"
    d.add(f'<text class="{"v-a" if b1 else "v"}" x="{x}" y="{y + 38}">{txt}</text>', 4)
    d.add(f'<text class="h-q" x="{x}" y="{y + 52}">bit 1 = {b1} · bit 0 = {b0}: unicast</text>', 4)


def drawing(d):
    d.add('<text class="title" x="40" y="42">Which MERIDIAN-CORP is ours? '
          '<tspan class="sub" dx="8">one scan, two access points, four kinds of evidence</tspan></text>')
    total = HH + sum(h for _, h in ROWS)
    for x, mac, rogue in ((CA, REAL, False), (CB, ROGUE, True)):
        d.add(f'<rect class="{"col-a" if rogue else "col"}" x="{x - 12 + .5}" y="{TOP + .5}" width="{CWID - 1}" height="{total - 1}" rx="6"/>')
        d.text(x, TOP + 22, "an unknown AP" if rogue else "the AP we own", "h")
        d.text(x, TOP + 39, mac, "mac mono")
    d.text(VX, TOP + 22, "its weight", "h")
    y = TOP + HH
    for key, h in ROWS:
        d.add(f'<line class="rule" x1="{LX}" y1="{y}" x2="{W - 40}" y2="{y}"/>')
        d.add(f'<g id="{d.p}r-{key}">')
        d.add(f'<rect class="hit" x="{LX}" y="{y}" width="{W - 80}" height="{h}"/>', 4)
        ty = y + h / 2 + 4 if key != "ul" else y + 19
        if key == "ssid":
            d.add(f'<text class="rl" x="{LX}" y="{ty}">SSID</text>', 4)
            for x in (CA, CB):
                d.add(f'<text class="v mono" x="{x}" y="{ty}">{RSSID}</text>', 4)
            d.add(f'<text class="w" x="{VX}" y="{ty}">proves nothing</text>', 4)
        elif key == "inv":
            d.add(f'<text class="rl" x="{LX}" y="{ty}">inventory</text>', 4)
            d.add(f'<text class="v" x="{CA}" y="{ty}">✓ on the authorized list</text>', 4)
            d.add(f'<text class="v-a" x="{CB}" y="{ty}">✗ not on the list</text>', 4)
            d.add(f'<text class="w-a" x="{VX}" y="{ty}">decides it</text>', 4)
        elif key == "ul":
            d.add(f'<text class="rl" x="{LX}" y="{ty}">first octet</text>', 4)
            d.add(f'<text class="h-q" x="{LX}" y="{ty + 15}">of the BSSID</text>', 4)
            bits_cell(d, CA, y + 4, REAL)
            bits_cell(d, CB, y + 4, ROGUE)
            d.add(f'<text class="w" x="{VX}" y="{ty}">a free hint</text>', 4)
        else:
            d.add(f'<text class="rl" x="{LX}" y="{ty}">security, signal</text>', 4)
            d.add(f'<text class="v" x="{CA}" y="{ty}">CCMP · {RS} dBm</text>', 4)
            d.add(f'<text class="v" x="{CB}" y="{ty}">open · {GS} dBm</text>', 4)
            d.add(f'<text class="w" x="{VX}" y="{ty}">corroboration</text>', 4)
        d.add('</g>')
        y += h
    ry = y + 36
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Every field can be copied except a list you keep. </tspan>'
          f'The inventory decides; the address bit</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">narrows the search for free; open and weak only agree with a verdict already reached.</text>')
    return ry + 20


CARDS = {
    "ssid": ("The SSID", "identical on both", [
        ("what it is", "a name typed into the AP", "any device can advertise any name", False),
        ("worth", "nothing", "sameness here is expected, not suspicious", True)]),
    "inv": ("The inventory", "a list you maintain", [
        ("ours", REAL, "recorded when the AP was installed", False),
        ("unknown", ROGUE, "on no list: investigate it", True),
        ("worth", "the verdict", "the only field an outsider cannot copy", True)]),
    "ul": ("The first octet", "bit 1 = universal / local", [
        ("0x00", "bit 1 clear", "allocated from a vendor's OUI", False),
        ("0x6a", "bit 1 set", "made up locally: a software AP, say", True),
        ("worth", "a hint", "privacy features set it too", False)]),
    "sec": ("Security and signal", "the fields people look at first", [
        ("ours", f"CCMP · {RS} dBm", "", False),
        ("unknown", f"open · {GS} dBm", "consistent with a rogue", False),
        ("worth", "corroboration", "a careful impostor copies both", True)]),
}


def static():
    d = Doc(SLUG, "bsa-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "bsa-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a row, or Tab to it, to see why it counts for what it does.")
    drawer(d, ct, ch, CARDS, {k: VX + 40 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the inventory row, and bit 1 of the unknown AP's first octet",
                 resting="both access points and all four rows (static asset)",
                 a11y={"static": {"title_id": "bsa-s-title", "desc_id": "bsa-s-desc"},
                       "interactive": {"title_id": "bsa-i-title", "desc_id": "bsa-i-desc",
                                       "fields": "the four evidence rows, keyboard focusable"}},
                 facts={"source": "the note's iw scan and inventory sentence, parsed from the note",
                        "rule": "bit 1 of a MAC's first octet: 0 universally administered, 1 locally administered",
                        "verified": ("The generator parses both scan entries, asserts identical SSIDs, the note's "
                                     "inventory verdict, and the octet bits the note states (0x6a: bit 1 = 1, "
                                     "bit 0 = 0; 0x00: both 0).")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

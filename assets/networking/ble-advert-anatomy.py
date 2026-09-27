#!/usr/bin/env python3
"""ble-advert-anatomy — what a BLE advertisement says before any pairing, byte by byte.

Used in Networking/Wireless Networking/Bluetooth & Personal-Area Networks.md
("Worked Example: What a Device Broadcasts Before You Connect"). Writes, next to this file:
    ble-advert-anatomy.svg              static (embedded in the note)
    ble-advert-anatomy.interactive.svg  interactive (the website)
    ble-advert-anatomy.yaml             sidecar

The advertising report is parsed from the note's btmon excerpt. The generator rebuilds
the advertising payload as the Core Specification lays it out — a run of AD structures,
each one length byte, one type byte and a value — and asserts that it adds up to the
note's `Data length`, that the HCI event's `plen` matches (12 bytes of report fields
plus the payload), that `4b` is 75 %, and that the address's top two bits (11) make it
a static random address, matching btmon's `(Static)` label.

    python3 assets/networking/ble-advert-anatomy.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "ble-advert-anatomy"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Wireless Networking/Bluetooth & Personal-Area Networks.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

blk = TEXT[TEXT.index("analyst@lab:~$ sudo btmon"):]
blk = blk[:blk.index("```")]
PLEN = int(re.search(r"plen (\d+)", blk)[1])
ADDR, KIND = re.search(r"Address: ([0-9A-F:]{17}) \((\w+)\)", blk).groups()
DLEN = int(re.search(r"Data length: (\d+)", blk)[1])
FLAGS = int(re.search(r"Flags: 0x([0-9a-f]{2})", blk)[1], 16)
NAME = re.search(r"Complete Local Name: (.+)", blk)[1].strip()
UUID, SVC = re.search(r"Service Data \(UUID 0x([0-9a-f]{4})\): ([0-9a-f]{2})", blk).groups()
RSSI, RSSI_HEX = re.search(r"RSSI: (-\d+) dBm \(0x([0-9a-f]{2})\)", blk).groups()

# the AD structures: (key, name, type byte, value bytes)
AD = [("flags", "Flags", 0x01, [FLAGS]),
      ("name", "Complete Local Name", 0x09, list(NAME.encode("ascii"))),
      ("svc", f"Service Data · UUID 0x{UUID}", 0x16, [int(UUID[2:], 16), int(UUID[:2], 16), int(SVC, 16)])]
PAYLOAD = []
for key, _, typ, val in AD:
    PAYLOAD += [(key, "len", 1 + len(val)), (key, "type", typ)] + [(key, "val", b) for b in val]
assert len(PAYLOAD) == DLEN == 24                                   # the note's Data length
assert PLEN == 1 + 1 + 1 + 1 + 6 + 1 + DLEN + 1                    # subevent, count, type, addr type, addr, len, data, rssi
assert FLAGS == 0x06                                                # LE General Discoverable + BR/EDR not supported
assert int(SVC, 16) == 75 and UUID == "180f"                        # Battery Service: 75 %
assert int(RSSI_HEX, 16) - 256 == int(RSSI)                         # 0xbd as a signed byte
TOP = int(ADDR[:2], 16) >> 6
KINDS = {0b11: "static", 0b01: "resolvable private", 0b00: "non-resolvable private"}
assert KIND == "Static" and KINDS[TOP] == "static"                  # the bits agree with btmon's label

# ---- geometry ------------------------------------------------------------------------
AY = 86                              # the address row
CW = 24                               # payload cell width
PX = (W - CW * DLEN) // 2             # payload row, centred
PY = 234

CSS = """
    .byte    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .byte-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .meta    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .bit     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .bit-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .brk     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; fill: none; }
    .lead    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 3; fill: none; }
    .hx      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .hx-s    { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .hx-m    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .hx-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .ch      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .b       { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .b-a     { fill: $ACC; font-size: 12px; font-weight: 600; }
    .lab     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .lab-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .lab-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .key     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .hit     { fill: transparent; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "A BLE advertisement, byte by byte: a fixed address, a name and a battery level, sent to anyone in range"
DESC = (f"The advertising report from the note, laid out as it travels. The device's address, {ADDR}, begins with "
        f"the byte F6, whose top two bits are 1 1: by the Bluetooth rules that marks a static random address, one "
        f"that never rotates, which is why btmon labels it Static. A resolvable private address would begin 0 1, a "
        f"non-resolvable one 0 0. The 24-byte payload is three structures, each a length byte, a type byte and a "
        f"value: Flags, 3 bytes, value 06; the Complete Local Name, 16 bytes, spelling {NAME}; and Service Data for "
        f"the Battery Service 0x180F, 5 bytes, ending in 4b, which is 75 percent. All of it is broadcast before any "
        f"pairing.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">What a wearable broadcasts '
          '<tspan class="sub" dx="8">one BLE advertising report · before any pairing</tspan></text>')
    # --- the address
    bx = 150
    d.add(f'<g id="{d.p}g-addr">')
    d.add(f'<rect class="hit" x="40" y="{AY - 8}" width="640" height="92"/>', 4)
    d.add(f'<text class="lab" x="40" y="{AY + 18}">address</text>', 4)
    d.add(f'<text class="lab-q" x="40" y="{AY + 33}">random, 6 bytes</text>', 4)
    octs = ADDR.split(":")
    for k, o in enumerate(octs):
        x = bx + k * 44
        d.add(f'<rect class="{"byte-a" if k == 0 else "byte"} hl" x="{x + .5}" y="{AY + .5}" width="39" height="27" rx="3"/>', 4)
        d.add(f'<text class="hx mono" x="{x + 20}" y="{AY + 18}" text-anchor="middle">{o}</text>', 4)
    bits = f"{int(octs[0], 16):08b}"
    kx, ky = bx, AY + 50
    d.add(f'<path class="lead" d="M{bx + 1} {AY + 28} L{kx + 1} {ky} M{bx + 39} {AY + 28} L{kx + 8 * 22 - 3} {ky}"/>', 4)
    for k, b in enumerate(bits):
        x = kx + k * 22
        d.add(f'<rect class="{"bit-a" if k < 2 else "bit"}" x="{x + .5}" y="{ky + .5}" width="19" height="23" rx="3"/>', 4)
        d.add(f'<text class="{"b-a" if k < 2 else "b"} mono" x="{x + 10}" y="{ky + 16}" text-anchor="middle">{b}</text>', 4)
    tx = kx + 8 * 22 + 16
    d.add(f'<text class="lab-a" x="{tx}" y="{ky + 2}">top bits 11 → static random, never rotates</text>', 4)
    d.add(f'<text class="key mono" x="{tx}" y="{ky + 18}">01 resolvable private (rotates)</text>', 4)
    d.add(f'<text class="key mono" x="{tx}" y="{ky + 32}">00 non-resolvable private</text>', 4)
    d.add('</g>')
    # --- the payload
    d.add(f'<text class="lab" x="{PX}" y="{PY - 38}">advertising data · {DLEN} bytes</text>')
    d.add(f'<text class="lab-q" x="{PX}" y="{PY - 22}">each structure: length · type · value</text>')
    i = 0
    for key, name, typ, val in AD:
        n = 2 + len(val)
        x0 = PX + i * CW
        d.add(f'<g id="{d.p}g-{key}">')
        d.add(f'<rect class="hit" x="{x0}" y="{PY - 4}" width="{n * CW}" height="92"/>', 4)
        for j in range(n):
            kind, b = PAYLOAD[i + j][1], PAYLOAD[i + j][2]
            x = x0 + j * CW
            hot = key == "svc" and j == n - 1
            cls = "byte-a" if hot else ("meta" if kind != "val" else "byte")
            d.add(f'<rect class="{cls} hl" x="{x + .5}" y="{PY + .5}" width="{CW - 1}" height="27" rx="2"/>', 4)
            tcls = "hx-a" if hot else ("hx-m" if kind != "val" else "hx-s")
            d.add(f'<text class="{tcls} mono" x="{x + CW / 2}" y="{PY + 18}" text-anchor="middle">{b:02x}</text>', 4)
            if key == "name" and kind == "val":
                c = chr(b)
                d.add(f'<text class="ch mono" x="{x + CW / 2}" y="{PY + 42}" text-anchor="middle">{esc(c) if c != " " else "␣"}</text>', 4)
        x1 = x0 + n * CW
        by = PY + 52
        d.add(f'<path class="brk" d="M{x0 + 2} {by} v5 H{x1 - 2} v-5"/>', 4)
        label = {"flags": "Flags", "name": f"Name: “{NAME}”", "svc": "Battery 0x180F"}[key]
        d.text((x0 + x1) / 2, by + 20, label, "lab-a" if key == "svc" else "lab", "middle")
        sub = {"flags": "06", "name": f"{n} bytes", "svc": f"4b = {int(SVC, 16)} %"}[key]
        d.text((x0 + x1) / 2, by + 34, sub, "lab-q", "middle")
        d.add('</g>')
        i += n
    ry = PY + 126
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Nothing here is secret, and that is the point. </tspan>'
          f'A name, a battery level and an</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">address that never changes are enough to recognise one wearable wherever it goes.</text>')
    return ry + 20


CARDS = {
    "addr": ("The address", ADDR, [
        ("first byte", f"{ADDR[:2]} = {int(ADDR[:2], 16) >> 4:04b} {int(ADDR[:2], 16) & 15:04b}", "the top two bits pick the type", False),
        ("11", "static random", "never rotates: a durable identifier", True),
        ("the fix", "resolvable private (01)", "rotates, about every 15 minutes", False)]),
    "flags": ("Flags", "3 bytes: 02 01 06", [
        ("02", "length", "type byte + one value byte", False),
        ("01", "type: Flags", "", False),
        ("06", "discoverable, LE only", "BR/EDR not supported", False)]),
    "name": ("Complete Local Name", f"{2 + len(NAME)} bytes", [
        ("0f", "length", "type byte + 14 characters", False),
        ("09", "type: complete name", "", False),
        ("value", NAME, "often names the product or its owner", True)]),
    "svc": ("Service Data", "5 bytes: 04 16 0f 18 4b", [
        ("16", "type: service data", "16-bit service UUID follows", False),
        ("0f 18", "UUID 0x180F", "Battery Service, little-endian", False),
        ("4b", f"{int(SVC, 16)} %", "told to the whole room", True)]),
}


def static():
    d = Doc(SLUG, "bla-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "bla-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}g-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover the address or a structure, or Tab to it, to decode it.")
    xs, i = {"addr": 172}, 0
    for key, _, _, val in AD:
        n = 2 + len(val)
        xs[key] = round(PX + (i + n / 2) * CW)
        i += n
    drawer(d, ct, ch, CARDS, xs)
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the static-address bits and the battery byte",
                 resting="the address and all three AD structures (static asset)",
                 a11y={"static": {"title_id": "bla-s-title", "desc_id": "bla-s-desc"},
                       "interactive": {"title_id": "bla-i-title", "desc_id": "bla-i-desc",
                                       "fields": "the address and the three AD structures, keyboard focusable"}},
                 facts={"source": "the note's btmon advertising report, parsed from the note",
                        "layout": "AD structure = length, type, value (Core Specification, Vol 3 Part C §11)",
                        "verified": ("The generator rebuilds the payload and asserts it is the note's 24 bytes, that "
                                     "plen 36 = 12 report bytes + 24, that 0x4b is 75 %, that 0xbd is -67 as a signed "
                                     "byte, and that the address's top bits 11 mean static, matching btmon.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

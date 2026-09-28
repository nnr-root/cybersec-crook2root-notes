#!/usr/bin/env python3
"""endianness-byte-order — one 32-bit value laid into memory big-endian and little-endian.

Used in Cryptography/Encoding & Obfuscation/Hexadecimal and Binary.md ("Endianness: The
Byte-Order Trap"). Writes, next to this file:
    endianness-byte-order.svg              static (embedded in the note)
    endianness-byte-order.interactive.svg  interactive (the website)
    endianness-byte-order.yaml             sidecar

The value, both byte orders printed by the note's struct.pack session, and the address
example from the deliberate break are parsed from the note. The generator packs the value
itself with struct in both orders and asserts they equal the note's output, that the
little-endian bytes read as ASCII give the text column the note describes (DCBA), and
that 0x08048ab0 packs little-endian to exactly the dump bytes the note quotes.

    python3 assets/cryptography/endianness-byte-order.py
"""
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "endianness-byte-order"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Encoding & Obfuscation/Hexadecimal and Binary.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

VALUE = int(re.search(r"v=0x([0-9a-f]{8})", TEXT)[1], 16)
BE_OUT = re.search(r"\nBE ([0-9a-f]{8})\n", TEXT)[1]
LE_OUT = re.search(r"\nLE ([0-9a-f]{8})\n", TEXT)[1]
m = re.search(r"The address `0x([0-9a-f]{8})` sits in a dump as `((?:[0-9a-f]{2} ?){4})`", TEXT)
ADDR, ADDR_DUMP = int(m[1], 16), m[2].split()

BE, LE = struct.pack(">I", VALUE), struct.pack("<I", VALUE)
assert BE.hex() == BE_OUT and LE.hex() == LE_OUT
assert LE == BE[::-1]
assert BE.decode() == "ABCD" and LE.decode() == "DCBA" and "reads `DCBA`" in TEXT
assert struct.pack("<I", ADDR).hex(" ").split() == ADDR_DUMP

# ---- geometry ------------------------------------------------------------------------
BW, BH = 58, 36
VY = 112                       # value row
MY = 236                       # memory rows
VX0 = W / 2 - 2 * BW
BEX0, LEX0 = 60, 428
SIG = ["most significant", "", "", "least significant"]

CSS = """
    .byte    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .byte-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .wire    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .wire-a  { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .hit     { fill: transparent; }
    .bv      { fill: var(--c2r-text, #E6E8EE); font-size: 15px; }
    .bv-a    { fill: $ACC; font-size: 15px; font-weight: 600; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .rt      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .dump    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .asc     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .asc-a   { fill: $ACC; font-size: 12px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"0x{VALUE:08X} in memory: big-endian 41 42 43 44, little-endian 44 43 42 41"
DESC = (f"The 32-bit value 0x{VALUE:08x} at the top, its four bytes ordered from the most significant, 41, to the least "
        f"significant, 44. Lines carry each byte down into two four-byte memory layouts at offsets +0 to +3. Big-endian "
        f"stores them in written order, {BE.hex(' ')}, and xxd's text column shows ABCD. Little-endian, used by x86 and "
        f"by ARM as mainstream systems run it, stores them reversed, {LE.hex(' ')}; the lines cross, and the same text "
        f"column now reads DCBA — a reversal that looks like data. Beneath, the address 0x{ADDR:08x} from the note sits "
        f"in a little-endian dump as {' '.join(ADDR_DUMP)}.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">One number, two byte orders '
          f'<tspan class="sub" dx="8">0x{VALUE:08x} · 4 bytes · big- vs little-endian</tspan></text>')
    # the value
    d.add(f'<g id="{d.p}f-value">')
    d.add(f'<rect class="hit" x="{VX0 - 10:.1f}" y="{VY - 44}" width="{4 * BW + 20}" height="{BH + 56}"/>', 4)
    d.text(W / 2, VY - 26, f"the value 0x{VALUE:08x}", "rt", "middle")
    for i, b in enumerate(BE):
        x = VX0 + i * BW
        d.add(f'<rect class="{"byte-a" if i == 3 else "byte"}" x="{x + 2.5:.1f}" y="{VY + .5}" width="{BW - 5}" height="{BH}" rx="4"/>', 4)
        d.add(f'<text class="{"bv-a" if i == 3 else "bv"} mono" x="{x + BW / 2:.1f}" y="{VY + 24}" text-anchor="middle">{b:02x}</text>', 4)
        if SIG[i]:
            d.add(f'<text class="rq" x="{x + BW / 2:.1f}" y="{VY - 7}" text-anchor="middle">{SIG[i]}</text>', 4)
    d.add('</g>')
    # wires, value byte i -> memory offset
    for i in range(4):
        vx = VX0 + i * BW + BW / 2
        for x0, pos, cls in [(BEX0, i, "wire"), (LEX0, 3 - i, "wire-a" if i == 3 else "wire")]:
            mx = x0 + pos * BW + BW / 2
            d.add(f'<path class="{cls}" d="M{vx:.1f} {VY + BH + 4} C{vx:.1f} {VY + BH + 50} {mx:.1f} {MY - 58} {mx:.1f} {MY - 18}"/>')
    for key, x0, data, name, sub in [("be", BEX0, BE, "big-endian", "network byte order"),
                                     ("le", LEX0, LE, "little-endian", "x86, ARM as run")]:
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="{x0 - 8}" y="{MY - 18}" width="{4 * BW + 16}" height="{BH + 84}"/>', 4)
        for pos, b in enumerate(data):
            x = x0 + pos * BW
            d.add(f'<text class="off mono" x="{x + BW / 2:.1f}" y="{MY - 6}" text-anchor="middle">+{pos}</text>', 4)
            hot = b == BE[3]
            d.add(f'<rect class="{"byte-a" if hot else "byte"}" x="{x + 2.5:.1f}" y="{MY + .5}" width="{BW - 5}" height="{BH}" rx="4"/>', 4)
            d.add(f'<text class="{"bv-a" if hot else "bv"} mono" x="{x + BW / 2:.1f}" y="{MY + 24}" text-anchor="middle">{b:02x}</text>', 4)
        d.text(x0, MY + BH + 22, name, "rt")
        d.text(x0 + 4 * BW, MY + BH + 22, sub, "rq", "end")
        hexcol = data[:2].hex() + " " + data[2:].hex()
        d.add(f'<text class="dump mono" x="{x0}" y="{MY + BH + 44}">xxd: {hexcol}  <tspan class="{"asc-a" if key == "le" else "asc"}">'
              f'{data.decode()}</tspan></text>', 4)
        d.add('</g>')
    ay = MY + BH + 86
    d.add(f'<g id="{d.p}f-addr">')
    d.add(f'<rect class="hit" x="40" y="{ay - 16}" width="{W - 80}" height="24"/>', 4)
    d.add(f'<text class="dump" x="{W / 2}" y="{ay}" text-anchor="middle">an address works the same way: '
          f'<tspan class="asc mono">0x{ADDR:08x}</tspan> sits in a little-endian dump as '
          f'<tspan class="asc-a mono">{" ".join(ADDR_DUMP)}</tspan></text>', 4)
    d.add('</g>')
    ry = ay + 40
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Numbers reverse; byte strings do not. </tspan>'
          'Addresses and lengths flip in a little-endian dump,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">while strings, magic numbers and hash digests read in the order they were written.</text>')
    return ry + 20


CARDS = {
    "value": ("the value", f"0x{VALUE:08x}", [
        ("bytes", "41 42 43 44", "written most significant first", False),
        ("least significant", "44", "the byte that moves", True)]),
    "be": ("big-endian", BE.hex(" "), [
        ("offset +0", "41", "the most significant byte", False),
        ("reads as", "written order", "how humans write numbers", False),
        ("used by", "network protocols", "\"network byte order\"", True)]),
    "le": ("little-endian", LE.hex(" "), [
        ("offset +0", "44", "the least significant byte", True),
        ("text column", "DCBA", "a reversal that looks like data", True),
        ("used by", "x86, ARM as run", "almost every dump you read", False)]),
    "addr": ("an address in a dump", f"0x{ADDR:08x}", [
        ("stored", " ".join(ADDR_DUMP), "least significant byte first", True),
        ("misread", f"0x{int(''.join(ADDR_DUMP), 16):08x}", "plausible, and wrong", True)]),
}


def notch(k):
    return {"value": round(W / 2), "be": round(BEX0 + 2 * BW), "le": round(LEX0 + 2 * BW), "addr": round(W / 2)}[k]


def static():
    d = Doc(SLUG, "ebo-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "ebo-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a row, or Tab to it, to see where each byte lands.")
    drawer(d, ct, ch, CARDS, {k: notch(k) for k in CARDS})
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
                 emphasis="the crossing wires into the little-endian row and its DCBA text column",
                 resting="the value, both memory layouts and the address example (static asset)",
                 a11y={"static": {"title_id": "ebo-s-title", "desc_id": "ebo-s-desc"},
                       "interactive": {"title_id": "ebo-i-title", "desc_id": "ebo-i-desc",
                                       "fields": "the value, both byte orders and the address example, keyboard focusable"}},
                 facts={"source": "the note's struct.pack session and the deliberate break's address example",
                        "model": "big-endian stores the most significant byte first; little-endian the least",
                        "verified": (f"The generator packs 0x{VALUE:08x} both ways and asserts the note's BE/LE output, "
                                     f"that the little-endian bytes read DCBA, and that 0x{ADDR:08x} packs to "
                                     f"{' '.join(ADDR_DUMP)}.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

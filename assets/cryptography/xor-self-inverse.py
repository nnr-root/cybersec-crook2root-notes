#!/usr/bin/env python3
"""xor-self-inverse — why one XOR both encrypts and decrypts: SECRET with key 0x2a, byte table and bit zoom.

Used in Cryptography/Encoding & Obfuscation/XOR and Classical Ciphers.md ("XOR: The
Operation Underneath Everything", the cold open). Writes, next to this file:
    xor-self-inverse.svg              static (embedded in the note)
    xor-self-inverse.interactive.svg  interactive (the website)
    xor-self-inverse.yaml             sidecar

The plaintext, key byte and printed ciphertext are parsed from the note's Python session.
The generator XORs the plaintext itself and asserts the result equals the note's
ciphertext hex, that XORing again returns the plaintext the note prints, and — for the bit
zoom — that the positions flipped are exactly the key's one-bits, three of them, both on
the way in and on the way out.

    python3 assets/cryptography/xor-self-inverse.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "xor-self-inverse"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Encoding & Obfuscation/XOR and Classical Ciphers.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

m = re.search(r"p=b'(\w+)'; k=0x([0-9a-f]{2})\n", TEXT)
PLAIN, KEY = m[1].encode(), int(m[2], 16)
CIPHER_OUT = re.search(r"cipher: ([0-9a-f]+)\n", TEXT)[1]
BACK_OUT = re.search(r"back  : (\w+)\n", TEXT)[1]

CIPHER = bytes(b ^ KEY for b in PLAIN)
BACK = bytes(b ^ KEY for b in CIPHER)
assert CIPHER.hex() == CIPHER_OUT and BACK.decode() == BACK_OUT == PLAIN.decode()
P0, C0 = PLAIN[0], CIPHER[0]
FLIPS = [i for i in range(8) if (P0 ^ C0) >> (7 - i) & 1]
assert FLIPS == [i for i in range(8) if KEY >> (7 - i) & 1] and len(FLIPS) == bin(KEY).count("1") == 3
assert "flips exactly the same three bits back" in TEXT

# ---- geometry ------------------------------------------------------------------------
TX0 = 150                  # table first column
CWID = 80
TY = 96                    # table first row baseline area
RH = 34
ZX0 = 150                  # bit zoom
BW = 30
ZY = TY + 5 * RH + 58

CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .cell-c  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1; }
    .col     { fill: none; stroke: $ACC; stroke-width: 1.5; stroke-dasharray: 4 3; }
    .bit     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .bit-k   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.2; stroke: $ACC; stroke-width: 1; }
    .band    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.1; stroke: $ACC; stroke-width: 1; stroke-dasharray: 3 3; }
    .hit     { fill: transparent; }
    .rl      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; font-weight: 600; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .hx      { fill: var(--c2r-text, #E6E8EE); font-size: 13.5px; }
    .hx-c    { fill: $ACC; font-size: 13.5px; font-weight: 600; }
    .as      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .b1      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; }
    .b0      { fill: var(--c2r-muted, #9BA3AF); font-size: 13px; }
    .bk      { fill: $ACC; font-size: 13px; font-weight: 600; }
    .zt      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"XOR is its own inverse: {PLAIN.decode()} ⊕ 0x{KEY:02x} = {CIPHER.hex()}, and ⊕ 0x{KEY:02x} again gives {PLAIN.decode()}"
DESC = (f"The word {PLAIN.decode()} encrypted and decrypted with the single key byte 0x{KEY:02x}. Top, a table of five "
        f"rows: the plaintext bytes {PLAIN.hex(' ')}; the key byte {KEY:02x} under every one; the ciphertext "
        f"{CIPHER.hex(' ')}; the key byte again; and the plaintext {PLAIN.decode()} recovered. Below, the first column "
        f"at bit level: S is {P0:08b}; XOR {KEY:08b} gives {C0:08b}, the byte 0x{C0:02x}; XOR {KEY:08b} again gives "
        f"{P0:08b}, S. The three one-bits of the key mark exactly the positions that flip, and the same three flip "
        f"back — flipping a bit twice leaves it unchanged, which is why one operation and one key both encrypt and "
        f"decrypt.")

ROWS = [("p", "plaintext", PLAIN, "", False), ("k1", "⊕ key", bytes([KEY]) * len(PLAIN), "", False),
        ("c", "= ciphertext", CIPHER, "", True), ("k2", "⊕ key", bytes([KEY]) * len(PLAIN), "", False),
        ("back", "= plaintext", BACK, "", False)]


def asc(b):
    return chr(b) if 0x21 <= b < 0x7F else "·"


def drawing(d):
    d.add('<text class="title" x="40" y="42">The same key, twice, is no key at all '
          f'<tspan class="sub" dx="8">single-byte XOR · key 0x{KEY:02x}</tspan></text>')
    cx0 = TX0 - 4
    d.add(f'<rect class="col" x="{cx0 + .5}" y="{TY - 6.5}" width="{CWID - 2}" height="{5 * RH + 4}" rx="5"/>')
    for r, (key, label, data, _, hot) in enumerate(ROWS):
        y = TY + r * RH
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="40" y="{y - 4}" width="{TX0 + len(data) * CWID - 40}" height="{RH}"/>', 4)
        d.text(40, y + 17, label, "rl")
        for i, b in enumerate(data):
            x = TX0 + i * CWID
            d.add(f'<rect class="{"cell-c" if hot else "cell"}" x="{x + .5}" y="{y + .5}" width="{CWID - 10}" height="{RH - 8}" rx="3"/>', 4)
            d.add(f'<text class="{"hx-c" if hot else "hx"} mono" x="{x + 22}" y="{y + 18}" text-anchor="middle">{b:02x}</text>', 4)
            if key != "k1" and key != "k2":
                d.add(f'<text class="as mono" x="{x + 50}" y="{y + 18}" text-anchor="middle">{esc(asc(b))}</text>', 4)
        d.add('</g>')
    # bit zoom of column 0
    d.text(40, ZY - 20, f"the first column, bit by bit", "zt")
    zrows = [("p", "S", P0), ("k1", f"⊕ 0x{KEY:02x}", KEY), ("c", f"= 0x{C0:02x}", C0),
             ("k2", f"⊕ 0x{KEY:02x}", KEY), ("back", "= S", P0)]
    for i in FLIPS:
        d.add(f'<rect class="band" x="{ZX0 + i * BW + 1}" y="{ZY - 2}" width="{BW - 2}" height="{5 * 30 + 2}" rx="4"/>')
    for r, (key, label, val) in enumerate(zrows):
        y = ZY + r * 30
        d.add(f'<g id="{d.p}z-{key}">')
        d.text(40, y + 17, label, "rl mono")
        for i in range(8):
            bit = val >> (7 - i) & 1
            kbit = KEY >> (7 - i) & 1
            is_key = key in ("k1", "k2")
            x = ZX0 + i * BW
            d.add(f'<rect class="{"bit-k" if is_key and bit else "bit"}" x="{x + 2.5}" y="{y + 2.5}" width="{BW - 5}" height="22" rx="2"/>', 4)
            d.add(f'<text class="{"bk" if is_key and bit else ("b1" if bit else "b0")} mono" x="{x + BW / 2}" y="{y + 18}" '
                  f'text-anchor="middle">{bit}</text>', 4)
        d.add('</g>')
    nx = ZX0 + 8 * BW + 26
    d.text(nx, ZY + 40, "The key's 1-bits — positions", "rq")
    d.text(nx, ZY + 56, f"{', '.join(str(7 - i) for i in FLIPS)} — flip on the way in", "rq")
    d.text(nx, ZY + 72, "and flip back on the way out.", "rq")
    d.text(nx, ZY + 100, "Every 0 in the key leaves its bit alone.", "rq")
    ry = ZY + 5 * 30 + 34
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">XOR is neither strong nor weak; the key is everything. </tspan>'
          'One byte of key over a</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">whole message is 256 guesses — the next section tries all of them.</text>')
    return ry + 20


CARDS = {
    "p": ("plaintext", PLAIN.decode(), [
        ("bytes", PLAIN.hex(" "), "ASCII letters", False),
        ("first", f"S = {P0:08b}", "the column zoomed below", True)]),
    "k1": ("key", f"0x{KEY:02x} = {KEY:08b}", [
        ("length", "one byte", "repeated under every plaintext byte", True),
        ("1-bits", "3", "each marks a bit that will flip", False),
        ("keyspace", "256", "why this falls to enumeration", True)]),
    "c": ("ciphertext", CIPHER.hex(), [
        ("as text", "".join(asc(b) for b in CIPHER), "unreadable, not secret", False),
        ("first", f"0x{C0:02x} = {C0:08b}", "S with three bits flipped", True)]),
    "k2": ("the same key", f"0x{KEY:02x}", [
        ("same", "operation and key", "decryption is encryption again", True),
        ("because", "x ⊕ k ⊕ k = x", "k ⊕ k is all zeros", False)]),
    "back": ("recovered", BACK.decode(), [
        ("equals", "the plaintext", "byte for byte", True),
        ("needed", "only the key", "no inverse operation exists or is needed", False)]),
}


def static():
    d = Doc(SLUG, "xsi-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "xsi-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a row, or Tab to it, to see what it holds.")
    drawer(d, ct, ch, CARDS, {k: 90 for k in CARDS})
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
                 emphasis="the three key bits flipping in and flipping back in the zoomed column",
                 resting="the byte table and the first column's bits (static asset)",
                 a11y={"static": {"title_id": "xsi-s-title", "desc_id": "xsi-s-desc"},
                       "interactive": {"title_id": "xsi-i-title", "desc_id": "xsi-i-desc",
                                       "fields": "the five table rows, keyboard focusable"}},
                 facts={"source": "the note's Python XOR session (plaintext, key, printed ciphertext and result)",
                        "model": "c = p ⊕ k and c ⊕ k = p; bits flip exactly where the key is 1",
                        "verified": (f"The generator XORs {PLAIN.decode()} with 0x{KEY:02x}, asserts it gives the note's "
                                     f"{CIPHER.hex()} and back, and that the flipped positions equal the key's three "
                                     "one-bits.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

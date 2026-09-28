#!/usr/bin/env python3
"""base64-regroup — Base64 at bit level: three bytes re-cut into four sixes, and how padding marks a short block.

Used in Cryptography/Encoding & Obfuscation/Base64 and the Base Family.md ("Padding and the
Length Tell"). Writes, next to this file:
    base64-regroup.svg              static (embedded in the note)
    base64-regroup.interactive.svg  interactive (the website)
    base64-regroup.yaml             sidecar

The padding table (A, AB, ABC and their encodings) is parsed from the note. The generator
implements the regrouping itself — bytes to a bit string, zero-filled to a multiple of six,
cut into sixes, each six indexing the standard alphabet, '=' for each group with no input —
and asserts its output equals both the note's table and Python's base64 module for every
row before drawing the two blocks it shows: ABC, a full block, and A, the shortest.

    python3 assets/cryptography/base64-regroup.py
"""
import base64
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "base64-regroup"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Encoding & Obfuscation/Base64 and the Base Family.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

TABLE = dict(re.findall(r"^(A|AB|ABC) +-> (\S+)$", TEXT, re.M))
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def regroup(data):
    bits = "".join(f"{b:08b}" for b in data)
    fill = (-len(bits)) % 6
    groups = [bits + "0" * fill][0]
    sixes = [groups[i:i + 6] for i in range(0, len(groups), 6)]
    chars = "".join(ALPHABET[int(s, 2)] for s in sixes)
    return bits, fill, sixes, chars + "=" * ((-len(chars)) % 4)


assert set(TABLE) == {"A", "AB", "ABC"}
for plain, enc in TABLE.items():
    assert regroup(plain.encode())[3] == enc == base64.b64encode(plain.encode()).decode()

FULL = regroup(b"ABC")
SHORT = regroup(b"A")
assert [int(s, 2) for s in FULL[2]] == [16, 20, 9, 3] and FULL[3] == "QUJD"
assert SHORT[1] == 4 and [int(s, 2) for s in SHORT[2]] == [16, 16] and SHORT[3] == "QQ=="

# ---- geometry ------------------------------------------------------------------------
X0 = 72
CW = 24                      # one bit
BY = [132, 330]              # bit rows of the two panels

CSS = """
    .bit     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .fill    { fill: none; stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; stroke-dasharray: 3 2; }
    .byte    { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .six     { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .pad     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; stroke-dasharray: 4 3; }
    .hit     { fill: transparent; }
    .b1      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; }
    .b0      { fill: var(--c2r-muted, #9BA3AF); font-size: 12.5px; }
    .bf      { fill: var(--c2r-muted, #9BA3AF); font-size: 12.5px; font-style: italic; }
    .bl      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .blh     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .ix      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .ch      { fill: $ACC; font-size: 20px; font-weight: 600; }
    .chp     { fill: var(--c2r-muted, #9BA3AF); font-size: 20px; }
    .pt      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .pq      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Base64 at bit level: ABC becomes QUJD, and A becomes QQ== with two padding characters"
DESC = ("Two worked Base64 blocks at bit level. Top, the three bytes of ABC — 0x41, 0x42, 0x43 — laid end to end as 24 "
        "bits and re-cut into four groups of six: 010000, 010100, 001001, 000011, the values 16, 20, 9 and 3, which "
        "index the alphabet as Q, U, J and D. Byte boundaries and six-bit boundaries only line up at the ends of the "
        "block. Bottom, the single byte A: its eight bits plus four zero bits of fill make two groups of six, 16 and 16, "
        "giving QQ; the two groups that received no input are written as padding, so the block is QQ==. The padding "
        "tells the decoder that only one real byte was in the block.")


def panel(d, key, y, plain, res, title, sub):
    bits, fill, sixes, enc = res
    nbits = len(bits)
    d.text(40, y - 40, title, "pt")
    d.text(W - 40, y - 40, sub, "pq", "end")
    # bytes
    d.add(f'<g id="{d.p}f-{key}-bytes">')
    for i, ch in enumerate(plain):
        bx = X0 + i * 8 * CW
        d.add(f'<rect class="hit" x="{bx}" y="{y - 26}" width="{8 * CW}" height="{26 + 28}"/>', 4)
        d.add(f'<text class="blh" x="{bx + 4 * CW}" y="{y - 10}" text-anchor="middle">{ch} · 0x{ord(ch):02x}</text>', 4)
        d.add(f'<rect class="byte" x="{bx + .5}" y="{y + .5}" width="{8 * CW - 1}" height="26" rx="3"/>', 4)
    d.add('</g>')
    for i in range(nbits + fill):
        x = X0 + i * CW
        real = i < nbits
        b = bits[i] if real else "0"
        d.add(f'<rect class="{"bit" if real else "fill"}" x="{x + 2.5}" y="{y + 3.5}" width="{CW - 5}" height="20" rx="2"/>')
        d.add(f'<text class="{("b1" if b == "1" else "b0") if real else "bf"} mono" x="{x + CW / 2}" y="{y + 18}" '
              f'text-anchor="middle">{b}</text>')
    # sixes and characters
    d.add(f'<g id="{d.p}f-{key}-sixes">')
    for g, s in enumerate(sixes):
        x = X0 + g * 6 * CW
        d.add(f'<rect class="hit" x="{x}" y="{y + 30}" width="{6 * CW}" height="84"/>', 4)
        d.add(f'<path class="six" d="M{x + 3} {y + 34} v6 H{x + 6 * CW - 3} v-6 M{x + 3 * CW} {y + 40} v8"/>', 4)
        d.add(f'<text class="ix mono" x="{x + 3 * CW}" y="{y + 62}" text-anchor="middle">{s} = {int(s, 2)}</text>', 4)
        d.add(f'<text class="ch mono" x="{x + 3 * CW}" y="{y + 90}" text-anchor="middle">{enc[g]}</text>', 4)
    d.add('</g>')
    if "=" in enc:
        d.add(f'<g id="{d.p}f-{key}-pad">')
        for g in range(len(sixes), 4):
            x = X0 + g * 6 * CW
            d.add(f'<rect class="hit" x="{x}" y="{y}" width="{6 * CW}" height="114"/>', 4)
            d.add(f'<rect class="pad" x="{x + 3.5}" y="{y + 3.5}" width="{6 * CW - 7}" height="20" rx="3"/>', 4)
            d.add(f'<text class="pq" x="{x + 3 * CW}" y="{y + 18}" text-anchor="middle">no input</text>', 4)
            d.add(f'<text class="chp mono" x="{x + 3 * CW}" y="{y + 90}" text-anchor="middle">=</text>', 4)
        d.add('</g>')
    return y + 90


def drawing(d):
    d.add('<text class="title" x="40" y="42">Three bytes in, four characters out '
          '<tspan class="sub" dx="8">Base64 re-cuts the bits into sixes</tspan></text>')
    panel(d, "full", BY[0], "ABC", FULL, "ABC  →  QUJD", "24 bits = 4 × 6 · no padding")
    end = panel(d, "short", BY[1], "A", SHORT, "A  →  QQ==", f"8 bits + {SHORT[1]} zero bits = 2 × 6 · two '=' for the missing groups")
    ry = end + 44
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Encoding is regrouping, not secrecy: </tspan>'
          'every step above is fixed and public, and it runs</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">backwards just as mechanically. The = signs are bookkeeping about length, not data.</text>')
    return ry + 20


CARDS = {
    "full-bytes": ("ABC", "3 bytes · 24 bits", [
        ("A · B · C", "41 · 42 · 43", "01000001 01000010 01000011", False),
        ("block", "3 bytes", "the unit Base64 consumes", True)]),
    "full-sixes": ("the four sixes", "16 · 20 · 9 · 3", [
        ("cut", "every 6 bits", "ignores the byte boundaries", True),
        ("index", "0–63", "A–Z, a–z, 0–9, + and /", False),
        ("output", "QUJD", "4 characters for 3 bytes: +33%", True)]),
    "short-bytes": ("A", "1 byte · 8 bits", [
        ("bits", "01000001", "0x41", False),
        ("fill", f"+ {SHORT[1]} zero bits", "to reach a multiple of six", True)]),
    "short-sixes": ("two sixes", "16 · 16", [
        ("first", "010000", "the top six bits of A", False),
        ("second", "01 + 0000", "the last two bits, zero-filled", True),
        ("output", "QQ", "the real characters", False)]),
    "short-pad": ("padding", "==", [
        ("means", "2 groups had no input", "so the block held 1 byte", True),
        ("AB", "one =", "16 bits needed three sixes", False),
        ("decoder", "drops the fill", "and returns exactly A", False)]),
}


def notch(k):
    return {"full-bytes": X0 + 36 * CW // 2, "full-sixes": X0 + 12 * CW, "short-bytes": X0 + 4 * CW,
            "short-sixes": X0 + 6 * CW, "short-pad": X0 + 18 * CW}[k]


def static():
    d = Doc(SLUG, "brg-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "brg-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover the bytes, the sixes or the padding, or Tab to them.")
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
                 emphasis="the six-bit cuts crossing byte boundaries, and the padding for the missing groups",
                 resting="both worked blocks, bits to characters (static asset)",
                 a11y={"static": {"title_id": "brg-s-title", "desc_id": "brg-s-desc"},
                       "interactive": {"title_id": "brg-i-title", "desc_id": "brg-i-desc",
                                       "fields": "the bytes, six-bit groups and padding of both blocks, keyboard focusable"}},
                 facts={"source": "the note's padding table (A, AB, ABC)",
                        "model": "RFC 4648 Base64: 24-bit blocks cut into 6-bit alphabet indexes; '=' per missing group",
                        "verified": ("The generator implements the regrouping and asserts it matches the note's table "
                                     "and Python's base64 module for A, AB and ABC, with ABC → 16, 20, 9, 3 → QUJD "
                                     "and A → 16, 16 → QQ==.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

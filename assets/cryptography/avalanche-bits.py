#!/usr/bin/env python3
"""avalanche-bits — one input bit flipped, 134 of 256 SHA-256 output bits changed: the avalanche effect as bit grids.

Used in Cryptography/Hashing & Passwords/Hash Functions and Integrity.md ("Determinism and
the Avalanche Effect", the cold open's answer). Writes, next to this file:
    avalanche-bits.svg              static (embedded in the note)
    avalanche-bits.interactive.svg  interactive (the website)
    avalanche-bits.yaml             sidecar

Both inputs and both printed digests are parsed from the note's sha256sum session. The
generator hashes the inputs itself with hashlib and asserts they equal the printed
digests, that the inputs differ in exactly one bit (f 0x66 against F 0x46), and that the
digests differ in exactly the number of bits the note states. It then draws each 256-bit
digest as a 16 × 16 grid, most significant bit first, and a third grid marking every
position where they disagree.

    python3 assets/cryptography/avalanche-bits.py
"""
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "avalanche-bits"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Hashing & Passwords/Hash Functions and Integrity.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

PAIRS = re.findall(r"printf '([^']+)' \| sha256sum\n([0-9a-f]{64})  -", TEXT)
assert len(PAIRS) == 2
(IN_A, HEX_A), (IN_B, HEX_B) = PAIRS
A, B = IN_A.encode(), IN_B.encode()
assert hashlib.sha256(A).hexdigest() == HEX_A and hashlib.sha256(B).hexdigest() == HEX_B
assert len(A) == len(B)
IN_DIFF = [(i, A[i] ^ B[i]) for i in range(len(A)) if A[i] != B[i]]
assert len(IN_DIFF) == 1 and bin(IN_DIFF[0][1]).count("1") == 1 and IN_DIFF[0][1] == 0x20
POS, _ = IN_DIFF[0]
DA, DB = int(HEX_A, 16), int(HEX_B, 16)
BITS_A = f"{DA:0256b}"
BITS_B = f"{DB:0256b}"
DIFF = [i for i in range(256) if BITS_A[i] != BITS_B[i]]
ND = len(DIFF)
assert f"differ in {ND} of their 256 bits" in TEXT and ND == 134

# ---- geometry ------------------------------------------------------------------------
CS = 12                   # cell size
GW = 16 * CS
GAP = 36
GX = [40, 40 + GW + GAP, 40 + 2 * (GW + GAP)]
GY = 118

CSS = """
    .one     { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.75; }
    .zero    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 0.5; }
    .dif     { fill: var(--c2r-accent, #E8B04C); }
    .same    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 0.5; }
    .frame   { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .frame-a { fill: none; stroke: $ACC; stroke-width: 1.25; }
    .ib      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .ib-a    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.2; stroke: $ACC; stroke-width: 1.25; }
    .hit     { fill: transparent; }
    .gl      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .gl-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .gq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .bt      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .bt-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"One input bit flipped, {ND} of 256 SHA-256 output bits changed"
DESC = (f"The two SHA-256 digests from the note, each drawn as a 16 by 16 grid of its 256 bits, most significant bit "
        f"first; filled cells are ones. The inputs, '{IN_A}' and '{IN_B}', differ in a single bit: lowercase f is 0x66 "
        f"and uppercase F is 0x46, apart only in the 0x20 case bit. The third grid marks every bit position where the "
        f"two digests disagree: {ND} of the 256, about half, spread across the whole digest with no region untouched "
        f"and no pattern that points back to the one input bit that changed.")


def grid(d, key, gx, bits_fn, title, sub, hot=False):
    d.add(f'<g id="{d.p}f-{key}">')
    d.add(f'<rect class="hit" x="{gx - 4}" y="{GY - 40}" width="{GW + 8}" height="{GW + 48}"/>', 4)
    d.add(f'<text class="{"gl-a" if hot else "gl"}" x="{gx + GW / 2}" y="{GY - 22}" text-anchor="middle">{esc(title)}</text>', 4)
    d.add(f'<text class="gq" x="{gx + GW / 2}" y="{GY - 8}" text-anchor="middle">{esc(sub)}</text>', 4)
    for i in range(256):
        r, c = divmod(i, 16)
        cls = bits_fn(i)
        d.add(f'<rect class="{cls}" x="{gx + c * CS + 1}" y="{GY + r * CS + 1}" width="{CS - 2}" height="{CS - 2}" rx="1"/>', 4)
    d.add(f'<rect class="{"frame-a" if hot else "frame"}" x="{gx - .5}" y="{GY - .5}" width="{GW + 1}" height="{GW + 1}" rx="2"/>', 4)
    d.add('</g>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">One bit in, half the bits out '
          '<tspan class="sub" dx="8">SHA-256 · the avalanche effect</tspan></text>')
    grid(d, "a", GX[0], lambda i: "one" if BITS_A[i] == "1" else "zero",
         f"SHA-256 · …brown {IN_A.split()[-1]}", HEX_A[:8] + "…")
    grid(d, "b", GX[1], lambda i: "one" if BITS_B[i] == "1" else "zero",
         f"SHA-256 · …brown {IN_B.split()[-1]}", HEX_B[:8] + "…")
    dset = set(DIFF)
    grid(d, "diff", GX[2], lambda i: "dif" if i in dset else "same",
         f"{ND} of 256 bits differ", "the XOR of the two digests", hot=True)
    # the input difference
    iy = GY + GW + 40
    d.add(f'<g id="{d.p}f-input">')
    d.add(f'<rect class="hit" x="40" y="{iy - 18}" width="{W - 80}" height="62"/>', 4)
    d.text(40, iy - 4, f"the only input difference, byte {POS}:", "gq")
    for r, (ch, byte) in enumerate([(chr(A[POS]), A[POS]), (chr(B[POS]), B[POS])]):
        y = iy + 4 + r * 22
        d.text(40, y + 14, f"'{ch}'  0x{byte:02x}", "bt mono")
        for k in range(8):
            bit = (byte >> (7 - k)) & 1
            hot = k == 2
            x = 136 + k * 22
            d.add(f'<rect class="{"ib-a" if hot else "ib"}" x="{x}" y="{y}" width="20" height="18" rx="2"/>', 4)
            d.add(f'<text class="{"bt-a" if hot else "bt"} mono" x="{x + 10}" y="{y + 14}" text-anchor="middle">{bit}</text>', 4)
    d.text(330, iy + 30, "one bit: 0x20, the case bit", "gq")
    d.add('</g>')
    ry = iy + 78
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A hash says that something changed — never what, where or how much. </tspan></text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">{ND} scattered output bits carry no trace of the single input bit behind them.</text>')
    return ry + 20


ONES_A, ONES_B = BITS_A.count("1"), BITS_B.count("1")
CARDS = {
    "a": (f"digest of '{IN_A}'", HEX_A[:16] + "…", [
        ("bits", "256", "16 × 16, most significant first", False),
        ("ones", f"{ONES_A}", "about half, as random data has", False)]),
    "b": (f"digest of '{IN_B}'", HEX_B[:16] + "…", [
        ("input", "one bit different", "f → F", True),
        ("ones", f"{ONES_B}", "no visible relation to the other grid", False)]),
    "diff": ("differing bits", f"{ND} / 256", [
        ("share", f"{ND / 256:.0%}", "an unrelated pair would differ in about half", True),
        ("where", "everywhere", "no region points back to the input change", True),
        ("so", "no 'closeness'", "you cannot work towards a target digest", False)]),
    "input": ("the input change", f"byte {POS} · 0x{A[POS]:02x} → 0x{B[POS]:02x}", [
        ("bits changed", "1", "the 0x20 case bit", True),
        ("output bits changed", f"{ND}", "the avalanche", True)]),
}


def notch(k):
    return round({"a": GX[0] + GW / 2, "b": GX[1] + GW / 2, "diff": GX[2] + GW / 2, "input": 200}[k])


def static():
    d = Doc(SLUG, "avb-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "avb-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a grid or the input bits, or Tab to them.")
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
                 emphasis="the difference grid: 134 changed bits scattered across all 256",
                 resting="both digest grids, the difference grid and the one-bit input change (static asset)",
                 a11y={"static": {"title_id": "avb-s-title", "desc_id": "avb-s-desc"},
                       "interactive": {"title_id": "avb-i-title", "desc_id": "avb-i-desc",
                                       "fields": "both digest grids, the difference grid and the input change, keyboard focusable"}},
                 facts={"source": "the note's two sha256sum commands and their printed digests",
                        "model": "SHA-256: 256-bit digest; avalanche — a one-bit input change flips about half the output bits",
                        "verified": (f"The generator recomputes both digests with hashlib, asserts the inputs differ in "
                                     f"one bit (0x20) and that the digests differ in {ND} of 256 bits, as the note states.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

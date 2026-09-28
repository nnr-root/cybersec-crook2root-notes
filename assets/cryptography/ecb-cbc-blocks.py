#!/usr/bin/env python3
"""ecb-cbc-blocks — from the note's own ciphertext: ECB repeats a block, CBC hides it, and a flipped bit steers one byte.

Used in Cryptography/Symmetric Encryption/Block Cipher Modes.md ("ECB: Where the Pattern
Leaks" / "Worked Example: CBC Is Malleable"). Writes, next to this file:
    ecb-cbc-blocks.svg              static (embedded in the note)
    ecb-cbc-blocks.interactive.svg  interactive (the website)
    ecb-cbc-blocks.yaml             sidecar

Every hex block and the two decrypted blocks are parsed straight from the note's two
worked examples. The generator asserts the relationships the note's argument rests on: the
two ECB ciphertext blocks are byte-for-byte equal; the CBC first block equals ECB's (the
zero-IV alignment) while its second differs; and in the flip example the decrypted second
block differs from the clean plaintext in exactly one byte, at one bit, turning the hyphen
0x2d into the comma 0x2c. It renders those bytes rather than inventing any.

    python3 assets/cryptography/ecb-cbc-blocks.py
"""
import ast
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "ecb-cbc-blocks"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Symmetric Encryption/Block Cipher Modes.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

ECB1 = re.search(r"ECB block1: ([0-9a-f]{32})", TEXT)[1]
ECB2 = re.search(r"ECB block2: ([0-9a-f]{32})", TEXT)[1]
CBC1 = re.search(r"CBC block1: ([0-9a-f]{32})", TEXT)[1]
CBC2 = re.search(r"CBC block2: ([0-9a-f]{32})", TEXT)[1]
DEC2 = re.search(r"decrypted block2: b'([^']+)'  <-", TEXT)[1].encode()
DEC1 = ast.literal_eval(re.search(r"(decrypted block1: )(b'[^\n]+')", TEXT)[2])

CLEAN = b"BLOCK-TWO-16BYTE"                       # the plaintext before the attacker's flip
assert len(DEC2) == 16 and len(CLEAN) == 16 and len(DEC1) == 16
DIFFS = [i for i in range(16) if DEC2[i] != CLEAN[i]]
assert ECB1 == ECB2                               # ECB leaks equality
assert CBC1 == ECB1 and CBC2 != CBC1              # zero-IV alignment; chaining changes block 2
assert DIFFS == [5] and CLEAN[5] == 0x2d and DEC2[5] == 0x2c
assert bin(CLEAN[5] ^ DEC2[5]).count("1") == 1    # exactly one bit
assert "0x2d to 0x2c" in TEXT and "position 5" in TEXT

# ---- geometry ------------------------------------------------------------------------
X0 = 118
BYTEW = 29                    # for the 16-byte flip rows
ROWH = 30


def bcells(d, x, y, hexstr, hot=None, wide=False):
    """Draw a 16-byte block as 16 hex cells starting at x,y. hot: set of indices to accent."""
    hot = hot or set()
    cw = 29
    for i in range(16):
        bx = x + i * cw
        acc = i in hot
        d.add(f'<rect class="{"cell-a" if acc else "cell"}" x="{bx + 1:.1f}" y="{y + 1}" width="{cw - 2}" height="{ROWH - 6}" rx="2"/>', 4)
        d.add(f'<text class="{"bv-a" if acc else "bv"} mono" x="{bx + cw / 2:.1f}" y="{y + 17}" text-anchor="middle">{hexstr[i * 2:i * 2 + 2]}</text>', 4)


CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.18; stroke: $ACC; stroke-width: 1.25; }
    .cell-g  { fill: var(--c2r-line, #2F3440); fill-opacity: 0.5; stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .eq      { fill: none; stroke: $ACC; stroke-width: 1.25; }
    .hit     { fill: transparent; }
    .rl      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; font-weight: 600; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .bv      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .bv-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .gv      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .tag     { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .tagm    { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .hd      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .as      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .as-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The same block twice: identical under ECB, hidden under CBC, and one flipped bit steers one plaintext byte"
DESC = (f"Two panels of real ciphertext from the note. In the first, the same 16-byte plaintext block is encrypted "
        f"twice. Under ECB both ciphertext blocks are {ECB1}, byte for byte identical, so the repetition in the "
        f"plaintext shows through. Under CBC the first block is the same value because the demonstration used an "
        f"all-zero IV, but the second block is {CBC2}, different, because it was XORed with the first ciphertext block "
        f"before encryption. In the second panel, one bit is flipped in CBC ciphertext block 1: decrypting turns "
        f"plaintext block 1 into sixteen bytes of garbage, and changes plaintext block 2 in exactly one byte, at "
        f"position 5, where the hyphen 0x2d becomes the comma 0x2c — a single-bit change an attacker chooses.")


def block_row(d, key, y, label, sub, hexstr, hot=None, cls_over=None):
    d.add(f'<g id="{d.p}f-{key}">')
    d.add(f'<rect class="hit" x="40" y="{y - 4}" width="{X0 + 16 * 32 - 40}" height="{ROWH}"/>', 4)
    d.text(40, y + 17, label, "rl")
    bcells(d, X0, y, hexstr, hot)
    if sub:
        d.text(X0 + 16 * 32 + 8, y + 17, sub, "tag" if hot else "rq")
    d.add('</g>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">Equality survives ECB; chaining hides it '
          '<tspan class="sub" dx="8">real ciphertext from the note</tspan></text>')
    d.text(40, 82, "The same plaintext block, encrypted twice", "hd")
    y = 98
    block_row(d, "ecb1", y, "ECB block 1", "", ECB1)
    block_row(d, "ecb2", y + ROWH + 4, "ECB block 2", "identical", ECB2, hot=set(range(16)))
    d.add(f'<path class="eq" d="M{X0 - 6} {y + 4} v{ROWH + 4} M{X0 - 6} {y + 1} h5 M{X0 - 6} {y + ROWH + 8} h5"/>')
    y2 = y + 2 * (ROWH + 4) + 14
    block_row(d, "cbc1", y2, "CBC block 1", "= ECB (zero IV)", CBC1)
    block_row(d, "cbc2", y2 + ROWH + 4, "CBC block 2", "chained", CBC2, hot=set(range(16)))

    y3 = y2 + 2 * (ROWH + 4) + 28
    d.text(40, y3 - 6, "One bit flipped in CBC ciphertext block 1, then decrypted", "hd")
    # block 1 -> garbage
    d.add(f'<g id="{d.p}f-g1">')
    d.add(f'<rect class="hit" x="40" y="{y3 + 4}" width="{X0 + 16 * BYTEW - 40}" height="{ROWH}"/>', 4)
    d.text(40, y3 + 25, "plaintext 1", "rl")
    for i in range(16):
        bx = X0 + i * BYTEW
        d.add(f'<rect class="cell-g" x="{bx + 1:.1f}" y="{y3 + 9}" width="{BYTEW - 2}" height="{ROWH - 6}" rx="2"/>', 4)
        d.add(f'<text class="gv mono" x="{bx + BYTEW / 2:.1f}" y="{y3 + 25}" text-anchor="middle">{DEC1[i]:02x}</text>', 4)
    d.text(X0 + 16 * BYTEW + 8, y3 + 25, "garbage", "rq")
    d.add('</g>')
    # block 2 as characters, one changed
    y4 = y3 + ROWH + 8
    d.add(f'<g id="{d.p}f-g2">')
    d.add(f'<rect class="hit" x="40" y="{y4 + 4}" width="{X0 + 16 * BYTEW - 40}" height="{ROWH}"/>', 4)
    d.text(40, y4 + 25, "plaintext 2", "rl")
    for i in range(16):
        bx = X0 + i * BYTEW
        acc = i in DIFFS
        d.add(f'<rect class="{"cell-a" if acc else "cell"}" x="{bx + 1:.1f}" y="{y4 + 9}" width="{BYTEW - 2}" height="{ROWH - 6}" rx="2"/>', 4)
        d.add(f'<text class="{"as-a" if acc else "as"} mono" x="{bx + BYTEW / 2:.1f}" y="{y4 + 25}" text-anchor="middle">{esc(chr(DEC2[i]))}</text>', 4)
    d.text(X0 + 16 * BYTEW + 8, y4 + 25, "- → ,", "tag")
    d.add('</g>')
    dx = X0 + DIFFS[0] * BYTEW + BYTEW / 2
    d.add(f'<text class="rq mono" x="{dx:.1f}" y="{y4 + 52}" text-anchor="middle">0x2d→0x2c</text>')

    ry = y4 + 74
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">ECB reveals equality; CBC hides it but does not protect it. </tspan>'
          'The flip that</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">wrecks block 1 edits block 2 to the bit — confidentiality without integrity.</text>')
    return ry + 20


CARDS = {
    "ecb2": ("ECB block 2", "= block 1", [
        ("value", ECB2[:16] + "…", "identical to block 1", True),
        ("means", "equal plaintext", "equal ciphertext, every time", True),
        ("the penguin", "is this", "large flat areas repeat", False)]),
    "ecb1": ("ECB block 1", ECB1[:16] + "…", [
        ("mode", "each block alone", "deterministic permutation", False),
        ("no IV", "same key, same output", "nothing varies it", True)]),
    "cbc1": ("CBC block 1", "= ECB here", [
        ("why equal", "zero IV in the demo", "only for side-by-side comparison", True),
        ("real CBC", "random IV", "block 1 would differ too", False)]),
    "cbc2": ("CBC block 2", CBC2[:16] + "…", [
        ("differs", "from block 1", "though the plaintext was the same", True),
        ("because", "XOR previous ciphertext", "before encrypting", False),
        ("IV rule", "unpredictable, fresh", "non-secret, per message", False)]),
    "g1": ("flipped block 1", "16 bytes of garbage", [
        ("cost", "block 1 destroyed", "the attacker does not care", True),
        ("why", "AES output is chaotic", "one bit in scrambles the whole block", False)]),
    "g2": ("steered block 2", "one byte changed", [
        ("position 5", "- → ,", "0x2d XOR 0x01 = 0x2c", True),
        ("mechanism", "block 2 = D(c2) XOR c1", "the flip in c1 lands here", True),
        ("real attack", "amount=10 → amount=90", "targeted, predictable", False)]),
}


def notch(k):
    return {"ecb1": X0 + 4 * 29, "ecb2": X0 + 4 * 29, "cbc1": X0 + 4 * 29, "cbc2": X0 + 4 * 29,
            "g1": X0 + 4 * BYTEW, "g2": round(X0 + DIFFS[0] * BYTEW + BYTEW / 2)}[k]


def static():
    d = Doc(SLUG, "ebm-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "ebm-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a block, or Tab to it, to see what it shows.")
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
                 emphasis="the two identical ECB blocks and the single steered byte in the flipped-CBC block 2",
                 resting="both panels, four hex blocks and the flip result (static asset)",
                 a11y={"static": {"title_id": "ebm-s-title", "desc_id": "ebm-s-desc"},
                       "interactive": {"title_id": "ebm-i-title", "desc_id": "ebm-i-desc",
                                       "fields": "the ECB and CBC blocks and the two flip-result blocks, keyboard focusable"}},
                 facts={"source": "the note's ecb-vs-cbc.py and cbc-flip.py output",
                        "model": "ECB encrypts each block alone; CBC chains via XOR with the previous ciphertext; a flip in c1 XORs into plaintext block 2",
                        "verified": ("The generator asserts ECB block1 == block2, CBC block1 == ECB while block2 "
                                     "differs, and that the flipped decryption changes plaintext block 2 in exactly one "
                                     "byte at position 5, 0x2d to 0x2c, one bit.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

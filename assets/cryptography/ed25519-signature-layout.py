#!/usr/bin/env python3
"""ed25519-signature-layout — the note's real 64-byte Ed25519 signature split into R and S, beside the 32-byte public key.

Used in Cryptography/Asymmetric Encryption/Digital Signatures.md ("Worked Example: Sign and
Verify"). Writes, next to this file:
    ed25519-signature-layout.svg              static (embedded in the note)
    ed25519-signature-layout.interactive.svg  interactive (the website)
    ed25519-signature-layout.yaml             sidecar

The signature bytes are parsed from the note's `xxd doc.sig` dump and the public key from
its `openssl pkey -text` output. The generator re-renders the signature in xxd's format and
asserts it matches the dump line for line, asserts the sizes the note states (64-byte
signature, 32-byte key, `wc -c` printing 64), and checks that S, read as the little-endian
scalar RFC 8032 defines, is below the group order ℓ = 2^252 + 27742317777372353535851937790883648493
— a property every valid Ed25519 signature must have. When the `cryptography` package is
installed it also verifies the signature over the note's message with the note's key; the
drawing never depends on it.

    python3 assets/cryptography/ed25519-signature-layout.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "ed25519-signature-layout"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Asymmetric Encryption/Digital Signatures.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

DUMP = re.findall(r"^(000000[0-3]0: [0-9a-f ]{39}  .{16})$", TEXT, re.M)
SIG = b"".join(bytes.fromhex(line[10:49].replace(" ", "")) for line in DUMP)
PUB = bytes.fromhex("".join(re.search(r"pub:\n((?:    [0-9a-f:]+\n)+)", TEXT)[1].split()).replace(":", ""))
MSG = re.search(r'echo -n "([^"]+)" > doc\.txt', TEXT)[1].encode()
ELL = 2**252 + 27742317777372353535851937790883648493


def xxd_line(off, chunk):
    groups = " ".join(chunk[i:i + 2].hex() for i in range(0, 16, 2))
    text = "".join(chr(c) if 0x20 <= c < 0x7F else "." for c in chunk)
    return f"{off:08x}: {groups}  {text}"


assert len(DUMP) == 4 and len(SIG) == 64 and len(PUB) == 32
assert DUMP == [xxd_line(o, SIG[o:o + 16]) for o in range(0, 64, 16)]
assert re.search(r"wc -c < doc\.sig\n64\n", TEXT)
R, S = SIG[:32], SIG[32:]
assert int.from_bytes(S, "little") < ELL
assert "exactly 64 bytes" in TEXT and "every public key is 32" in TEXT
try:                                                  # optional, never changes the output
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    Ed25519PublicKey.from_public_bytes(PUB).verify(SIG, MSG)
except ImportError:
    pass

# ---- geometry ------------------------------------------------------------------------
X0 = 118
CW = 30
RY = 104
RH = 30

CSS = """
    .cr      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cs      { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1; }
    .ck      { fill: var(--c2r-line, #2F3440); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .brk     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; fill: none; }
    .brk-a   { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .hit     { fill: transparent; }
    .bv      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .bv-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .fl      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .fl-a    { fill: $ACC; font-size: 13px; font-weight: 600; }
    .fq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .eq      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; }
    .eqq     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "A real Ed25519 signature: 64 bytes, R then S, verified against a 32-byte public key"
DESC = ("The 64-byte Ed25519 signature from the note's xxd dump, drawn as four rows of sixteen bytes. The first two rows, "
        "32 bytes, are R, the encoding of a curve point that commits to a per-message nonce the algorithm derives from "
        "the private key and the message. The last two rows are S, a 32-byte little-endian scalar that must be smaller "
        "than the group order. Beneath, the 32-byte public key A from the note's openssl output, and the single "
        "equation verification checks: S times the base point B equals R plus SHA-512 of R, A and the message, times "
        "A. The signature is the same 64 bytes whether the message is eleven bytes or a gigabyte.")


def rows(d, key, data, y0, cls, hot, label, sub, off0):
    d.add(f'<g id="{d.p}f-{key}">')
    n = len(data) // 16
    d.add(f'<rect class="hit" x="40" y="{y0 - 4}" width="{W - 80}" height="{n * RH + 8}"/>', 4)
    for r in range(n):
        y = y0 + r * RH
        d.add(f'<text class="off mono" x="{X0 - 10}" y="{y + 18}" text-anchor="end">{off0 + r * 16:08x}</text>', 4)
        for c in range(16):
            x = X0 + c * CW
            d.add(f'<rect class="{cls}" x="{x + 1}" y="{y + 1}" width="{CW - 2}" height="{RH - 6}" rx="2"/>', 4)
            d.add(f'<text class="{"bv-a" if hot else "bv"} mono" x="{x + CW / 2}" y="{y + 17}" text-anchor="middle">{data[r * 16 + c]:02x}</text>', 4)
    bx = X0 + 16 * CW + 10
    d.add(f'<path class="{"brk-a" if hot else "brk"}" d="M{bx} {y0 + 2} h5 V{y0 + n * RH - 6} h-5"/>', 4)
    d.text(bx + 12, y0 + n * RH / 2 - 2, label, "fl-a" if hot else "fl")
    d.text(bx + 12, y0 + n * RH / 2 + 13, sub, "fq")
    d.add('</g>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">What a signature file holds '
          '<tspan class="sub" dx="8">Ed25519 · doc.sig · RFC 8032</tspan></text>')
    d.text(40, RY - 14, "xxd doc.sig  — 64 bytes", "fq mono")
    rows(d, "r", R, RY, "cr", False, "R", "curve point", 0)
    rows(d, "s", S, RY + 2 * RH + 6, "cs", True, "S", "scalar < ℓ", 32)
    ky = RY + 4 * RH + 44
    d.text(40, ky - 14, "the public key A  — 32 bytes", "fq mono")
    rows(d, "a", PUB, ky, "ck", False, "A", "public key", 0)
    ey = ky + 2 * RH + 40
    d.add(f'<g id="{d.p}f-eq">')
    d.add(f'<rect class="hit" x="40" y="{ey - 20}" width="{W - 80}" height="44"/>', 4)
    d.add(f'<text class="eq mono" x="{W / 2}" y="{ey}" text-anchor="middle">S·B  =  R  +  SHA-512(R ‖ A ‖ M)·A</text>', 4)
    d.add(f'<text class="eqq" x="{W / 2}" y="{ey + 18}" text-anchor="middle">B: the curve\'s base point · M: the message, "{esc(MSG.decode())}"</text>', 4)
    d.add('</g>')
    ry = ey + 56
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A signature is not the message encrypted. </tspan>'
          'It is a point and a scalar that satisfy one equation —</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">only for this message and this key. Change one byte of M and the equation fails.</text>')
    return ry + 20


CARDS = {
    "r": ("R", "first 32 bytes", [
        ("is", "an encoded curve point", "R = r·B", False),
        ("r", "the per-message nonce", "derived from the key and M, not random", True),
        ("why", "deterministic nonce", "removes ECDSA's reuse trap", False)]),
    "s": ("S", "last 32 bytes", [
        ("is", "a scalar, little-endian", "S = r + H(R‖A‖M)·a mod ℓ", True),
        ("bound", "S < ℓ", "the generator checks it", False),
        ("ties", "R, A and M together", "through the hash", False)]),
    "a": ("public key A", "32 bytes", [
        ("is", "a·B, encoded", "a from the private key", False),
        ("shareable", "with anyone", "verifies, cannot sign", True)]),
    "eq": ("verification", "one equation", [
        ("checks", "S·B = R + H(R‖A‖M)·A", "no secret needed", True),
        ("tamper", "900 instead of 100", "H changes, equation fails", True),
        ("hash", "SHA-512, internal", "why openssl needs -rawin", False)]),
}


def notch(k):
    return {"r": X0 + 8 * CW, "s": X0 + 8 * CW, "a": X0 + 8 * CW, "eq": round(W / 2)}[k]


def static():
    d = Doc(SLUG, "esl-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "esl-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover R, S, the key or the equation, or Tab to them.")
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
                 emphasis="the R/S split of the 64 signature bytes and the one verification equation",
                 resting="the signature as xxd prints it, the public key and the equation (static asset)",
                 a11y={"static": {"title_id": "esl-s-title", "desc_id": "esl-s-desc"},
                       "interactive": {"title_id": "esl-i-title", "desc_id": "esl-i-desc",
                                       "fields": "R, S, the public key and the verification equation, keyboard focusable"}},
                 facts={"source": "the note's xxd doc.sig dump and openssl pkey -text public key",
                        "model": "RFC 8032 Ed25519: signature = R (32) ‖ S (32); verify S·B = R + SHA-512(R‖A‖M)·A",
                        "verified": ("The generator re-renders the dump and asserts it matches, asserts 64- and 32-byte "
                                     "sizes and S < ℓ, and with the cryptography package installed verifies the "
                                     "signature over the note's message.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

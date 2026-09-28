#!/usr/bin/env python3
"""aes-padding-layout — why 27 bytes become 32: AES blocks, PKCS#7 padding, and openssl's salted file layout.

Used in Cryptography/Symmetric Encryption/AES and Block Ciphers.md ("Worked Example:
Encrypt and Decrypt", the cold open's answer). Writes, next to this file:
    aes-padding-layout.svg              static (embedded in the note)
    aes-padding-layout.interactive.svg  interactive (the website)
    aes-padding-layout.yaml             sidecar

The message, the salt and the first ciphertext block are parsed from the note's openssl
session and xxd dump. The generator applies PKCS#7 itself and asserts the arithmetic the
note states: 27 bytes pad with five bytes of 0x05 to 32, two 16-byte blocks; the file
begins with the ASCII bytes Salted__ exactly as the dump shows; and the file is 16 + 32
= 48 bytes, the ciphertext proper starting at offset 16.

    python3 assets/cryptography/aes-padding-layout.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "aes-padding-layout"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Symmetric Encryption/AES and Block Ciphers.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

MSG = re.search(r'echo -n "([^"]+)" > msg\.txt', TEXT)[1].encode()
L0 = bytes.fromhex(re.search(r"\n00000000: ((?:[0-9a-f]{4} ){8})", TEXT)[1].replace(" ", ""))
L1 = bytes.fromhex(re.search(r"\n00000010: ((?:[0-9a-f]{4} ){8})", TEXT)[1].replace(" ", ""))
BLOCK = 16

PAD = BLOCK - len(MSG) % BLOCK
PADDED = MSG + bytes([PAD]) * PAD
HEADER, SALT, C1 = L0[:8], L0[8:], L1
assert len(MSG) == 27 and PAD == 5 and len(PADDED) == 32 and len(PADDED) // BLOCK == 2
assert HEADER == b"Salted__" and len(SALT) == 8
FILE_LEN = len(HEADER) + len(SALT) + len(PADDED)
assert FILE_LEN == 48
assert "five bytes of value `0x05`" in TEXT and "48-byte file" in TEXT

# ---- geometry ------------------------------------------------------------------------
X0 = 84
PW = 17.5                  # px per byte, plaintext row
PY = 112
FY = 272

CSS = """
    .ch      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .pad     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1; }
    .blk     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .seg     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .seg-h   { fill: var(--c2r-line, #2F3440); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .seg-c   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.1; stroke: $ACC; stroke-width: 1.25; }
    .link    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; stroke-dasharray: 3 3; fill: none; }
    .hit     { fill: transparent; }
    .cv      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .cv-p    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .rl      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .sl      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .sv      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"{len(MSG)} bytes in, {len(PADDED)} bytes of ciphertext out, in a {FILE_LEN}-byte file"
DESC = (f"The {len(MSG)}-byte message '{MSG.decode()}' split into AES's 16-byte blocks. The first block holds "
        f"'{MSG[:16].decode()}' exactly. The second holds the remaining {len(MSG) - 16} bytes followed by {PAD} PKCS#7 "
        f"padding bytes of value 0x{PAD:02x}, which tell the decryptor how many bytes to strip. Below, the "
        f"{FILE_LEN}-byte msg.enc that openssl writes, to scale: the eight ASCII bytes Salted__ at offset 0, the "
        f"eight-byte salt {SALT.hex(' ')} at offset 8, then two sixteen-byte ciphertext blocks at offsets 0x10 and "
        f"0x20, one per plaintext block. The ciphertext proper starts at offset 16.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Why 27 bytes become 32 '
          '<tspan class="sub" dx="8">AES-256-CBC · 16-byte blocks · PKCS#7 · openssl enc</tspan></text>')
    # plaintext blocks
    d.text(40, PY - 30, f"the plaintext, padded to two blocks", "rl")
    d.text(W - 40, PY - 30, f"{len(MSG)} bytes + {PAD} × 0x{PAD:02x}", "rq", "end")
    for bi in range(2):
        key = f"p{bi + 1}"
        d.add(f'<g id="{d.p}f-{key}">')
        x0 = X0 + bi * 16 * PW + bi * 12
        d.add(f'<rect class="hit" x="{x0}" y="{PY - 16}" width="{16 * PW}" height="64"/>', 4)
        for j in range(16):
            i = bi * 16 + j
            x = x0 + j * PW
            is_pad = i >= len(MSG)
            d.add(f'<rect class="{"pad" if is_pad else "ch"}" x="{x + 1:.1f}" y="{PY + 1}" width="{PW - 2:.1f}" height="24" rx="2"/>', 4)
            label = f"{PADDED[i]:02x}" if is_pad else ("·" if PADDED[i] == 0x20 else chr(PADDED[i]))
            d.add(f'<text class="{"cv-p" if is_pad else "cv"} mono" x="{x + PW / 2:.1f}" y="{PY + 17}" text-anchor="middle">{esc(label)}</text>', 4)
        d.add(f'<rect class="blk" x="{x0 + .5:.1f}" y="{PY - 2.5}" width="{16 * PW - 1:.1f}" height="30" rx="4"/>', 4)
        d.text(x0 + 8 * PW, PY + 44, f"block {bi + 1} · 16 bytes" + (f" · {PAD} padding" if bi else ""), "rq", "middle")
        d.add('</g>')
    # file row, to scale: 48 bytes across the same span
    span = 32 * PW + 12
    bpx = span / FILE_LEN
    segs = [("hdr", 0, 8, "Salted__", "magic", "seg-h"),
            ("salt", 8, 16, "salt", SALT[:4].hex() + "…", "seg"),
            ("c1", 16, 32, "ciphertext block 1", C1[:4].hex(" ") + " …", "seg-c"),
            ("c2", 32, 48, "ciphertext block 2", "bytes 0x20–0x2f", "seg-c")]
    d.text(40, FY - 30, f"msg.enc on disk", "rl")
    d.text(W - 40, FY - 30, f"{FILE_LEN} bytes · to scale", "rq", "end")
    for key, a, b, name, val, cls in segs:
        x0, x1 = X0 + a * bpx, X0 + b * bpx
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="{x0:.1f}" y="{FY - 16}" width="{x1 - x0:.1f}" height="88"/>', 4)
        d.add(f'<rect class="{cls}" x="{x0 + 1:.1f}" y="{FY + .5}" width="{x1 - x0 - 2:.1f}" height="40" rx="3"/>', 4)
        d.add(f'<text class="sl" x="{(x0 + x1) / 2:.1f}" y="{FY + 17}" text-anchor="middle">{esc(name)}</text>', 4)
        d.add(f'<text class="sv mono" x="{(x0 + x1) / 2:.1f}" y="{FY + 32}" text-anchor="middle">{esc(val)}</text>', 4)
        d.add(f'<text class="off mono" x="{x0 + 2:.1f}" y="{FY + 56}">0x{a:02x}</text>', 4)
        d.add('</g>')
    d.text(X0 + FILE_LEN * bpx, FY + 56, "0x30", "off mono", "end")
    # plaintext block -> ciphertext block
    for bi in range(2):
        px = X0 + bi * 16 * PW + bi * 12 + 8 * PW
        cx = X0 + (16 + bi * 16 + 8) * bpx
        d.add(f'<path class="link" d="M{px:.1f} {PY + 52} C{px:.1f} {PY + 100} {cx:.1f} {FY - 70} {cx:.1f} {FY - 4}"/>')
    ry = FY + 96
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A block cipher cannot emit a partial block. </tspan>'
          'The last byte of the decrypted data says how many</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">bytes to strip — here 0x{PAD:02x} — and the salt header puts the ciphertext at offset 16.</text>')
    return ry + 20


CARDS = {
    "p1": ("block 1", MSG[:16].decode(), [
        ("bytes", "16", "exactly one AES block", False),
        ("encrypts to", "ciphertext block 1", "at file offset 0x10", True)]),
    "p2": ("block 2", "11 bytes + padding", [
        ("data", MSG[16:].decode(), "the remaining 11 bytes", False),
        ("PKCS#7", f"{PAD} × 0x{PAD:02x}", "each pad byte states the pad length", True),
        ("if exact", "a full block of 0x10", "padding is always present", False)]),
    "hdr": ("Salted__", "8 bytes", [
        ("ascii", "53 61 6c 74 65 64 5f 5f", "openssl enc's file magic", False),
        ("tells you", "openssl produced this", "and a salt follows", True)]),
    "salt": ("salt", SALT.hex(" "), [
        ("length", "8 bytes, random", "fresh on every encryption", False),
        ("role", "input to PBKDF2", "same password, different key", True)]),
    "c1": ("ciphertext block 1", "offset 0x10", [
        ("starts", C1[:8].hex(" "), "the dump's second line", False),
        ("from", "plaintext block 1", "chained through CBC", True)]),
    "c2": ("ciphertext block 2", "offset 0x20", [
        ("holds", "the padded final block", "11 data + 5 padding bytes", True),
        ("ends", "at 0x2f", f"file size {FILE_LEN} bytes", False)]),
}


def notch(k):
    span = 32 * PW + 12
    bpx = span / FILE_LEN
    return round({"p1": X0 + 8 * PW, "p2": X0 + 24 * PW + 12, "hdr": X0 + 4 * bpx, "salt": X0 + 12 * bpx,
                  "c1": X0 + 24 * bpx, "c2": X0 + 40 * bpx}[k])


def static():
    d = Doc(SLUG, "apl-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "apl-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a block or a file segment, or Tab to it.")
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
                 emphasis="the five 0x05 padding bytes and the 16-byte salt header in front of the ciphertext",
                 resting="both padded blocks and the file layout to scale (static asset)",
                 a11y={"static": {"title_id": "apl-s-title", "desc_id": "apl-s-desc"},
                       "interactive": {"title_id": "apl-i-title", "desc_id": "apl-i-desc",
                                       "fields": "both plaintext blocks and the four file segments, keyboard focusable"}},
                 facts={"source": "the note's openssl enc session and xxd dump of msg.enc",
                        "model": "AES 16-byte blocks; PKCS#7 appends N bytes of value N; openssl enc prepends Salted__ + 8-byte salt",
                        "verified": (f"The generator pads the {len(MSG)}-byte message with PKCS#7 and asserts {PAD} bytes "
                                     f"of 0x{PAD:02x}, two blocks, the Salted__ magic from the dump, and a "
                                     f"{FILE_LEN}-byte file.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

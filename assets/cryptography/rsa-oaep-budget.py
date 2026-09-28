#!/usr/bin/env python3
"""rsa-oaep-budget — one 2048-bit RSA block, 256 bytes, and how much of it a message may use under OAEP and PKCS#1 v1.5.

Used in Cryptography/Asymmetric Encryption/RSA.md ("The Trapdoor Idea", the deliberate
break). Writes, next to this file:
    rsa-oaep-budget.svg              static (embedded in the note)
    rsa-oaep-budget.interactive.svg  interactive (the website)
    rsa-oaep-budget.yaml             sidecar

The key size and both message limits are parsed from the note. The generator derives the
two layouts from their definitions in RFC 8017 rather than drawing remembered sizes. OAEP
(section 7.1.1): EM = 0x00 || maskedSeed (hLen) || maskedDB (k − hLen − 1), where
DB = lHash (hLen) || PS || 0x01 || M, so mLen ≤ k − 2·hLen − 2. PKCS#1 v1.5 (section
7.2.1): EM = 0x00 || 0x02 || PS (≥ 8 non-zero bytes) || 0x00 || M, so mLen ≤ k − 11. It
asserts both limits equal the note's 190 and 245 for k = 256 and hLen = 32, and draws the
two blocks to scale.

    python3 assets/cryptography/rsa-oaep-budget.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "rsa-oaep-budget"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Asymmetric Encryption/RSA.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

BITS = int(re.search(r"a (\d+)-bit key is (\d+) bytes wide", TEXT)[1])
K = BITS // 8
OAEP_MAX = int(re.search(r"\*\*(\d+) bytes\*\* \(OAEP-SHA-256\)", TEXT)[1])
V15_MAX = int(re.search(r"or (\d+) with the legacy PKCS#1 v1\.5 padding", TEXT)[1])
HLEN = 32                                             # SHA-256

OAEP = [("zero", "00", 1, "a leading zero byte"),
        ("seed", "seed", HLEN, f"{HLEN} random bytes, masked"),
        ("lhash", "lHash", HLEN, "hash of the (empty) label"),
        ("ps", "PS", K - 2 * HLEN - 2 - OAEP_MAX, "zero padding (empty at maximum)"),
        ("sep", "01", 1, "separator"),
        ("msg", "message", OAEP_MAX, f"at most {OAEP_MAX} bytes")]
V15 = [("hdr", "00 02", 2, "block type 2: encryption"),
       ("ps", "PS", 8, "≥ 8 random non-zero bytes"),
       ("sep", "00", 1, "separator"),
       ("msg", "message", V15_MAX, f"at most {V15_MAX} bytes")]

assert BITS == 2048 and K == 256
assert OAEP_MAX == K - 2 * HLEN - 2 == 190 and V15_MAX == K - 11 == 245
assert sum(n for _, _, n, _ in OAEP) == K
assert sum(n for _, _, n, _ in V15) == K
assert "padding claims 66 of them" in TEXT and K - OAEP_MAX == 66

# ---- geometry ------------------------------------------------------------------------
X0, X1 = 40, 680
BPX = (X1 - X0) / K
ROWY = [120, 262]
BH = 40

CSS = """
    .ovh     { fill: var(--c2r-line, #2F3440); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ovh2    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .msg     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .db      { fill: none; stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; stroke-dasharray: 4 3; }
    .hit     { fill: transparent; }
    .rl      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .sl      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .sl-a    { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .sv      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .lead    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"A {BITS}-bit RSA block is {K} bytes; a message may use {OAEP_MAX} of them with OAEP, {V15_MAX} with PKCS#1 v1.5"
DESC = (f"A {BITS}-bit RSA block, {K} bytes, drawn twice to scale. With OAEP and SHA-256 it holds a zero byte, a "
        f"{HLEN}-byte masked seed, then a masked data block of {K - HLEN - 1} bytes containing the {HLEN}-byte hash of "
        f"the label, padding, a 01 separator and the message — at most {OAEP_MAX} bytes, so {K - OAEP_MAX} bytes of every "
        f"block go to padding. With the legacy PKCS#1 v1.5 padding it holds the bytes 00 02, at least eight random "
        f"non-zero padding bytes, a 00 separator and at most {V15_MAX} bytes of message. Either way RSA moves one "
        f"{K}-byte block per operation, far too little for data, which is why it carries keys and signatures instead.")


def bar(d, key, y, fields, title, sub, dbspan=None):
    d.text(X0, y - 30, title, "rl")
    d.text(X1, y - 30, sub, "rq", "end")
    off = 0
    for fk, label, n, why in fields:
        if n == 0:
            continue
        x0, x1 = X0 + off * BPX, X0 + (off + n) * BPX
        cls = "msg" if fk == "msg" else ("ovh" if fk in ("zero", "hdr", "sep") else "ovh2")
        d.add(f'<g id="{d.p}f-{key}-{fk}">')
        d.add(f'<rect class="hit" x="{x0:.1f}" y="{y - 12}" width="{max(x1 - x0, 8):.1f}" height="{BH + 60}"/>', 4)
        d.add(f'<rect class="{cls}" x="{x0 + .5:.1f}" y="{y + .5}" width="{max(x1 - x0 - 1, 1.5):.1f}" height="{BH}" rx="2"/>', 4)
        cx = (x0 + x1) / 2
        if fk == "msg":
            d.add(f'<text class="sl-a" x="{cx:.1f}" y="{y + 18}" text-anchor="middle">message</text>', 4)
            d.add(f'<text class="sv mono" x="{cx:.1f}" y="{y + 33}" text-anchor="middle">≤ {n} bytes</text>', 4)
        elif x1 - x0 > 50:
            d.add(f'<text class="sl" x="{cx:.1f}" y="{y + 18}" text-anchor="middle">{esc(label)}</text>', 4)
            d.add(f'<text class="sv mono" x="{cx:.1f}" y="{y + 33}" text-anchor="middle">{n} B</text>', 4)
        d.add('</g>')
        off += n
    if dbspan:
        a, b = dbspan
        d.add(f'<rect class="db" x="{X0 + a * BPX:.1f}" y="{y - 6}" width="{(b - a) * BPX:.1f}" height="{BH + 12}" rx="4"/>')
        d.text(X0 + a * BPX + 4, y - 10, f"maskedDB · {b - a} bytes", "rq")


def drawing(d):
    d.add('<text class="title" x="40" y="42">One RSA operation, one 256-byte block '
          f'<tspan class="sub" dx="8">{BITS}-bit key · to scale · RFC 8017</tspan></text>')
    bar(d, "oaep", ROWY[0], OAEP, "OAEP with SHA-256", f"{K - OAEP_MAX} bytes of overhead", dbspan=(1 + HLEN, K))
    # small-field labels under the OAEP bar
    y = ROWY[0] + BH
    for fk, label, x in [("zero", "00", X0 + 0.5 * BPX), ("sep", "01", X0 + (K - OAEP_MAX - 0.5) * BPX)]:
        d.add(f'<path class="lead" d="M{x:.1f} {y} V{y + 14}"/>')
        d.text(x, y + 26, label, "sv mono", "middle")
    bar(d, "v15", ROWY[1], V15, "PKCS#1 v1.5 (legacy)", f"{K - V15_MAX} bytes of overhead")
    y = ROWY[1] + BH
    d.add(f'<path class="lead" d="M{X0 + 5.5 * BPX:.1f} {y} V{y + 14}"/>')
    d.text(X0 + 5.5 * BPX, y + 26, "00 02 · PS ≥ 8 · 00 = 11 bytes", "sv mono", "start")
    ry = ROWY[1] + BH + 70
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">{OAEP_MAX} bytes is a key, not a document. </tspan>'
          'RSA wraps a random AES key or signs a hash,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">and the ciphertext is always the full {K} bytes however short the message was.</text>')
    return ry + 20


CARDS = {
    "oaep-seed": ("maskedSeed", f"{HLEN} bytes", [
        ("is", "a fresh random seed", "masked by MGF1 of the data block", False),
        ("gives", "randomised ciphertext", "same message, different output", True)]),
    "oaep-lhash": ("lHash", f"{HLEN} bytes", [
        ("is", "SHA-256 of the label", "usually of the empty string", False),
        ("checked", "on decryption", "a mismatch rejects the block", True)]),
    "oaep-msg": ("message (OAEP)", f"≤ {OAEP_MAX} bytes", [
        ("limit", f"{K} − 2·{HLEN} − 2", f"= {OAEP_MAX}", True),
        ("fits", "a 32-byte AES key", "with room to spare", False),
        ("not", "a file or a paragraph", "use hybrid encryption", False)]),
    "v15-ps": ("PS (v1.5)", "≥ 8 bytes", [
        ("is", "random non-zero bytes", "ended by a 00 separator", False),
        ("history", "Bleichenbacher (1998)", "padding checks leaked as an oracle", True)]),
    "v15-msg": ("message (v1.5)", f"≤ {V15_MAX} bytes", [
        ("limit", f"{K} − 11", f"= {V15_MAX}", False),
        ("status", "legacy", "OAEP replaced it for encryption", True)]),
}


def notch(k):
    return {"oaep-seed": round(X0 + 17 * BPX), "oaep-lhash": round(X0 + 49 * BPX),
            "oaep-msg": round(X0 + (K - OAEP_MAX / 2) * BPX), "v15-ps": round(X0 + 6 * BPX + 10),
            "v15-msg": round(X0 + (K - V15_MAX / 2) * BPX)}[k]


def static():
    d = Doc(SLUG, "rob-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "rob-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see what it costs.")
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
                 emphasis="the message field inside a 256-byte block: 190 bytes under OAEP-SHA-256",
                 resting="both padded blocks to scale (static asset)",
                 a11y={"static": {"title_id": "rob-s-title", "desc_id": "rob-s-desc"},
                       "interactive": {"title_id": "rob-i-title", "desc_id": "rob-i-desc",
                                       "fields": "the OAEP seed, label hash and message, and the v1.5 padding and message, keyboard focusable"}},
                 facts={"source": "the note's 2048-bit key size and the 190/245-byte limits",
                        "model": "RFC 8017: OAEP mLen ≤ k − 2hLen − 2; PKCS#1 v1.5 mLen ≤ k − 11",
                        "verified": (f"The generator derives both layouts from RFC 8017 and asserts k = {K}, "
                                     f"{K} − 64 − 2 = {OAEP_MAX} and {K} − 11 = {V15_MAX}, each summing to {K} bytes.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

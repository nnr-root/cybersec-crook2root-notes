#!/usr/bin/env python3
"""layered-decode-sizes — peeling the note's Base64-over-hex blob, each layer drawn to scale by its length.

Used in Cryptography/Applied Trust & Tooling/CyberChef and the Crypto Toolkit.md ("Worked
Example: Peeling a Layered Blob"). Writes, next to this file:
    layered-decode-sizes.svg              static (embedded in the note)
    layered-decode-sizes.interactive.svg  interactive (the website)
    layered-decode-sizes.yaml             sidecar

The blob and both decoded lines are parsed from the note's shell session. The generator
performs the two decodes itself with the standard library — base64.b64decode, then
bytes.fromhex — and asserts each equals the line the note prints. It asserts the two
fingerprints the note teaches: the outer layer uses the Base64 alphabet at a length that is a
multiple of four, the middle layer only 0-9a-f at an even length; and the size ratios, 48 →
36 (three-quarters, Base64's 4/3 undone) → 18 (half, hex's doubling undone). Every character
is drawn in its own cell at one width, so the rows are to scale.

    python3 assets/cryptography/layered-decode-sizes.py
"""
import base64
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "layered-decode-sizes"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Applied Trust & Tooling/CyberChef and the Crypto Toolkit.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

BLOB = re.search(r"\nthe blob: ([A-Za-z0-9+/=]+)\n", TEXT)[1]
HEX = re.search(r'echo "\$BLOB" \| base64 -d\n([0-9a-f]+)\n', TEXT)[1]
PLAIN = re.search(r'base64 -d \| xxd -r -p\n(.+)\n', TEXT)[1]

assert base64.b64decode(BLOB).decode() == HEX
assert bytes.fromhex(HEX).decode() == PLAIN
assert re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", BLOB) and len(BLOB) % 4 == 0
assert re.fullmatch(r"[0-9a-f]+", HEX) and len(HEX) % 2 == 0
assert (len(BLOB), len(HEX), len(PLAIN)) == (48, 36, 18)
assert len(HEX) * 4 == len(BLOB) * 3 and len(PLAIN) * 2 == len(HEX)
assert "48 → 36 → 18" in TEXT

LAYERS = [("b64", "Base64", BLOB, "A–Z a–z 0–9 + /  ·  length a multiple of 4", False),
          ("hex", "hex", HEX, "only 0–9 a–f  ·  even length", False),
          ("plain", "plain text", PLAIN, "readable — nothing left to peel", True)]
STEPS = ["base64 -d  ·  × 3/4", "xxd -r -p  ·  × 1/2"]

# ---- geometry ------------------------------------------------------------------------
X0 = 40
CW = 13
RY = [112, 222, 332]
RH = 26

CSS = """
    .c       { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 0.75; }
    .c-a     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 0.75; }
    .frame   { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .frame-a { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .arw     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; fill: none; }
    .arh     { fill: var(--c2r-muted, #9BA3AF); }
    .hit     { fill: transparent; }
    .ch      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .ch-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .ln      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .ln-a    { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .lq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .st      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"Peeling the blob: {len(BLOB)} Base64 characters to {len(HEX)} hex to {len(PLAIN)} bytes of text"
DESC = (f"The blob from the note peeled in two steps, each layer drawn to scale, one cell per character. The outer "
        f"layer is {len(BLOB)} characters of Base64 — mixed case and digits, a multiple of four long. Decoding it gives "
        f"{len(HEX)} characters of hex, three quarters of the length and only 0 to 9 and a to f. Reversing the hex gives "
        f"{len(PLAIN)} bytes of plain text, half again: '{PLAIN}'. Base64 grows data by four-thirds and hex by exactly "
        f"two, so each layer's alphabet and length together say which decode comes next.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Two layers, two fingerprints '
          '<tspan class="sub" dx="8">alphabet and length · to scale</tspan></text>')
    for i, (key, name, s, tell, hot) in enumerate(LAYERS):
        y = RY[i]
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="{X0}" y="{y - 26}" width="{W - 80}" height="{RH + 30}"/>', 4)
        d.add(f'<text class="{"ln-a" if hot else "ln"}" x="{X0}" y="{y - 10}">{name} · {len(s)} {"bytes" if hot else "characters"}</text>', 4)
        d.add(f'<text class="lq" x="{W - 40}" y="{y - 10}" text-anchor="end">{esc(tell)}</text>', 4)
        for j, ch in enumerate(s):
            x = X0 + j * CW
            shown = "·" if ch == " " else ch
            d.add(f'<rect class="{"c-a" if hot else "c"}" x="{x + .5}" y="{y + .5}" width="{CW - 1}" height="{RH}" rx="1.5"/>', 4)
            d.add(f'<text class="{"ch-a" if hot else "ch"} mono" x="{x + CW / 2}" y="{y + 17}" text-anchor="middle">{esc(shown)}</text>', 4)
        d.add(f'<rect class="{"frame-a" if hot else "frame"}" x="{X0 - .5}" y="{y - .5}" width="{len(s) * CW + 1}" height="{RH + 1}" rx="3"/>', 4)
        d.add('</g>')
        if i < 2:
            ay0, ay1 = y + RH + 8, RY[i + 1] - 30
            ax = X0 + 20
            d.add(f'<path class="arw" d="M{ax} {ay0} V{ay1 - 6}"/>')
            d.add(f'<path class="arh" d="M{ax - 4} {ay1 - 7} L{ax + 4} {ay1 - 7} L{ax} {ay1} Z"/>')
            d.text(ax + 12, (ay0 + ay1) / 2 + 4, STEPS[i], "st mono")
    ry = RY[2] + RH + 46
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Read the layer before you decode it. </tspan>'
          'The alphabet names the encoding; the length ratio confirms it.</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">A decode that yields another recognisable alphabet means there is another layer.</text>')
    return ry + 20


CARDS = {
    "b64": ("outer layer", f"Base64 · {len(BLOB)} chars", [
        ("alphabet", "A–Z a–z 0–9 + /", "mixed case is the fast tell", True),
        ("length", f"{len(BLOB)} = 4 × {len(BLOB) // 4}", "no = padding needed", False),
        ("decode", "base64 -d", f"→ {len(HEX)} characters", False)]),
    "hex": ("middle layer", f"hex · {len(HEX)} chars", [
        ("alphabet", "0–9 a–f only", "no uppercase: read it as hex", True),
        ("length", f"{len(HEX)}, even", "two characters per byte", False),
        ("decode", "xxd -r -p", f"→ {len(PLAIN)} bytes", False)]),
    "plain": ("the payload", PLAIN, [
        ("bytes", f"{len(PLAIN)}", "readable ASCII", True),
        ("CyberChef", "From Base64 → From Hex", "or one click of Magic", False)]),
}


def static():
    d = Doc(SLUG, "lds-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "lds-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a layer, or Tab to it, to see how it gives itself away.")
    drawer(d, ct, ch, CARDS, {"b64": 200, "hex": 160, "plain": 110})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the shrinking rows — 48, 36, 18 — and each layer's alphabet tell",
                 resting="all three layers to scale with the decode steps between them (static asset)",
                 a11y={"static": {"title_id": "lds-s-title", "desc_id": "lds-s-desc"},
                       "interactive": {"title_id": "lds-i-title", "desc_id": "lds-i-desc",
                                       "fields": "the Base64, hex and plain-text layers, keyboard focusable"}},
                 facts={"source": "the note's layered-blob shell session",
                        "model": "Base64 expands by 4/3, hex by 2; each alphabet identifies its layer",
                        "verified": ("The generator decodes both layers with the standard library and asserts each "
                                     "matches the note's output, the alphabets, and the 48 → 36 → 18 lengths.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

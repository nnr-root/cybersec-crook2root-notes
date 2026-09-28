#!/usr/bin/env python3
"""dh-toy-group — the note's toy Diffie-Hellman on the ring of powers of 5 mod 23.

Used in Cryptography/Asymmetric Encryption/Diffie Hellman and ECC.md ("Worked Example:
Agreeing a Secret in the Open"). Writes, next to this file:
    dh-toy-group.svg              static (embedded in the note)
    dh-toy-group.interactive.svg  interactive (the website)
    dh-toy-group.yaml             sidecar

The prime, generator, both private exponents and all three printed results are parsed from
the note's Python session. The generator computes every power g^k mod p for k = 0 … p−2,
asserts g is a generator (the powers hit all p−1 non-zero residues exactly once), recomputes
A, B and both sides' shared value and asserts they equal the printed 8, 19 and 2, and
asserts the wrap the note explains: 6 · 15 = 90 ≡ 2 (mod 22), so the secret is g² mod p.
The ring places exponent k at angle k/(p−1) of a turn and labels each position with its
value, so the scrambled order of the values is drawn exactly as it is.

    python3 assets/cryptography/dh-toy-group.py
"""
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "dh-toy-group"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Asymmetric Encryption/Diffie Hellman and ECC.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

m = re.search(r"p, g = (\d+), (\d+) ", TEXT)
P, G = int(m[1]), int(m[2])
m = re.search(r"a, b = (\d+), (\d+) ", TEXT)
A_PRIV, B_PRIV = int(m[1]), int(m[2])
m = re.search(r"Alice sends A = (\d+)   Bob sends B = (\d+)\n", TEXT)
A_PUB, B_PUB = int(m[1]), int(m[2])
S_ALICE = int(re.search(r"Alice computes B\^a mod p = (\d+)\n", TEXT)[1])
S_BOB = int(re.search(r"Bob   computes A\^b mod p = (\d+)\n", TEXT)[1])

N = P - 1
POW = [pow(G, k, P) for k in range(N)]
assert sorted(POW) == list(range(1, P))              # g generates every non-zero residue
assert pow(G, A_PRIV, P) == A_PUB and pow(G, B_PRIV, P) == B_PUB
assert pow(B_PUB, A_PRIV, P) == S_ALICE == pow(A_PUB, B_PRIV, P) == S_BOB
K_SHARED = (A_PRIV * B_PRIV) % N
assert A_PRIV * B_PRIV == 90 and K_SHARED == 2 and POW[K_SHARED] == S_ALICE == 2
assert "90 mod 22 is 2" in TEXT

HOT = {A_PRIV: ("alice", "a"), B_PRIV: ("bob", "b"), K_SHARED: ("shared", "ab")}

# ---- geometry ------------------------------------------------------------------------
CX, CY, R = 214, 262, 146
NR = 17

CSS = """
    .ring    { fill: none; stroke: var(--c2r-line, #2F3440); stroke-width: 1.25; }
    .dot     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .dot-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.2; stroke: $ACC; stroke-width: 1.5; }
    .dot-s   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.45; stroke: $ACC; stroke-width: 2; }
    .hit     { fill: transparent; }
    .nv      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .nv-a    { fill: $ACC; font-size: 12.5px; font-weight: 700; }
    .ke      { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .ke-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .ctr     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .ctr-b   { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .pl      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .pv      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .pv-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .pq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"Diffie-Hellman on the powers of {G} mod {P}: A = {A_PUB}, B = {B_PUB}, shared secret {S_ALICE}"
DESC = (f"The {N} powers of the generator {G} modulo {P} arranged around a ring, exponent 0 through {N - 1}, each "
        f"labelled with its value. The values jump around the ring with no order: {G} to the 1 is {POW[1]}, to the 2 is "
        f"{POW[2]}, to the 3 is {POW[3]}. Alice's private exponent {A_PRIV} lands on {A_PUB}, her public value; Bob's "
        f"exponent {B_PRIV} lands on {B_PUB}, his. The shared exponent {A_PRIV} times {B_PRIV} is "
        f"{A_PRIV * B_PRIV}, which wraps to {K_SHARED} because the powers repeat every {N}, and exponent {K_SHARED} "
        f"lands on {S_ALICE}, the secret both compute. Reading the ring from exponent to value is one step; finding "
        f"the exponent behind a value means searching the ring, which with a 2048-bit prime is infeasible.")


def pos(k):
    ang = -math.pi / 2 + 2 * math.pi * k / N
    return CX + R * math.cos(ang), CY + R * math.sin(ang), ang


def drawing(d):
    d.add('<text class="title" x="40" y="42">Easy forward, a search backward '
          f'<tspan class="sub" dx="8">Diffie-Hellman · p = {P}, g = {G} · the note\'s numbers</tspan></text>')
    d.add(f'<circle class="ring" cx="{CX}" cy="{CY}" r="{R}"/>')
    for k in range(N):
        x, y, ang = pos(k)
        hot = k in HOT
        key = HOT[k][0] if hot else None
        if hot:
            d.add(f'<g id="{d.p}f-{key}">')
            d.add(f'<rect class="hit" x="{x - 26:.1f}" y="{y - 26:.1f}" width="52" height="52"/>', 4)
        cls = ("dot-s hl" if key == "shared" else "dot-a hl") if hot else "dot"
        d.add(f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="{NR}"/>', 4 if hot else 0)
        d.add(f'<text class="{"nv-a" if hot else "nv"} mono" x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle">{POW[k]}</text>', 4 if hot else 0)
        lr = R + (44 if hot else 30)
        lx, ly = CX + lr * math.cos(ang), CY + lr * math.sin(ang)
        lab = f"k={k}" if not hot else f"{HOT[k][1]} = {k}"
        d.add(f'<text class="{"ke-a" if hot else "ke"} mono" x="{lx:.1f}" y="{ly + 3:.1f}" text-anchor="middle">{lab}</text>', 4 if hot else 0)
        if hot:
            d.add('</g>')
    d.text(CX, CY - 8, f"{G}^k mod {P}", "ctr-b mono", "middle")
    d.text(CX, CY + 10, "value in the circle,", "ctr", "middle")
    d.text(CX, CY + 24, "exponent k outside", "ctr", "middle")
    # the exchange, right panel
    x0 = 440
    rows = [("public", f"p = {P},  g = {G}", "everyone sees these", False),
            ("Alice", f"a = {A_PRIV}  →  A = {G}^{A_PRIV} mod {P} = {A_PUB}", "sends A, keeps a", True),
            ("Bob", f"b = {B_PRIV}  →  B = {G}^{B_PRIV} mod {P} = {B_PUB}", "sends B, keeps b", True),
            ("shared", f"k = {A_PRIV}·{B_PRIV} = {A_PRIV * B_PRIV} ≡ {K_SHARED} (mod {N})", f"secret = {G}^{K_SHARED} mod {P} = {S_ALICE}", True),
            ("eavesdropper", f"sees {P}, {G}, {A_PUB}, {B_PUB}", f"needs a: which k gives {A_PUB}?", False)]
    for i, (lbl, val, sub, hot) in enumerate(rows):
        y = 116 + i * 58
        d.text(x0, y, lbl, "pl")
        d.text(x0, y + 18, val, "pv-a mono" if hot else "pv mono")
        d.text(x0, y + 33, sub, "pq")
    ry = CY + R + 64
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The ring is scrambled on purpose. </tspan>'
          f'Exponent to value is quick to compute; value to exponent</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">means walking the ring — trivial for {N} positions, infeasible for a 2048-bit prime.</text>')
    return ry + 20


CARDS = {
    "alice": ("Alice", f"a = {A_PRIV} → A = {A_PUB}", [
        ("private", f"a = {A_PRIV}", "never leaves Alice", True),
        ("public", f"A = {G}^{A_PRIV} mod {P} = {A_PUB}", "sent in the clear", False),
        ("computes", f"B^a = {B_PUB}^{A_PRIV} mod {P} = {S_ALICE}", "with Bob's public value", False)]),
    "bob": ("Bob", f"b = {B_PRIV} → B = {B_PUB}", [
        ("private", f"b = {B_PRIV}", "never leaves Bob", True),
        ("public", f"B = {G}^{B_PRIV} mod {P} = {B_PUB}", "sent in the clear", False),
        ("computes", f"A^b = {A_PUB}^{B_PRIV} mod {P} = {S_BOB}", "with Alice's public value", False)]),
    "shared": ("the shared secret", f"{S_ALICE}", [
        ("exponent", f"{A_PRIV}·{B_PRIV} = {A_PRIV * B_PRIV}", f"wraps mod {N} to {K_SHARED}", True),
        ("value", f"{G}^{K_SHARED} mod {P} = {S_ALICE}", "both sides land here", True),
        ("never sent", "by anyone", "derived, not transmitted", False)]),
}


def notch(k):
    kk = {"alice": A_PRIV, "bob": B_PRIV, "shared": K_SHARED}[k]
    return round(pos(kk)[0])


def static():
    d = Doc(SLUG, "dhg-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "dhg-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a highlighted position, or Tab to it.")
    drawer(d, ct, ch, CARDS, {k: notch(k) for k in CARDS})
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
                 emphasis="the three highlighted ring positions — a, b and the wrapped shared exponent — and the scrambled values around them",
                 resting="the full ring and the exchange panel (static asset)",
                 a11y={"static": {"title_id": "dhg-s-title", "desc_id": "dhg-s-desc"},
                       "interactive": {"title_id": "dhg-i-title", "desc_id": "dhg-i-desc",
                                       "fields": "Alice's, Bob's and the shared positions, keyboard focusable"}},
                 facts={"source": "the note's toy Diffie-Hellman session (p = 23, g = 5, a = 6, b = 15)",
                        "model": "A = g^a mod p, B = g^b mod p, secret = g^(ab) mod p; exponents wrap mod p − 1",
                        "verified": (f"The generator asserts {G} generates all {N} non-zero residues mod {P}, that "
                                     f"A = {A_PUB}, B = {B_PUB} and both sides compute {S_ALICE}, and that "
                                     f"{A_PRIV * B_PRIV} ≡ {K_SHARED} (mod {N}).")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

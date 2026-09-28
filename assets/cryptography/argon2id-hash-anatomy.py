#!/usr/bin/env python3
"""argon2id-hash-anatomy — a stored Argon2id string split at its $ signs: algorithm, cost, salt and hash in one value.

Used in Cryptography/Hashing & Passwords/Salting and KDFs.md ("KDFs: Turning Slowness Into
Defence"). Writes, next to this file:
    argon2id-hash-anatomy.svg              static (embedded in the note)
    argon2id-hash-anatomy.interactive.svg  interactive (the website)
    argon2id-hash-anatomy.yaml             sidecar

The encoded string is parsed from the note's worked output. The generator splits it the
way the PHC string format defines — $id$v=…$params$salt$hash — decodes the unpadded Base64
salt and hash, and asserts what the note says about each field: variant argon2id, version
19 (0x13), m=65536 KiB = 64 MiB, t=3, p=4, a 22-character salt that decodes to 16 bytes
and a 43-character hash that decodes to 32. When the argon2-cffi library is installed it
also verifies the string against the note's password; the drawing never depends on it.

    python3 assets/cryptography/argon2id-hash-anatomy.py
"""
import base64
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "argon2id-hash-anatomy"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Hashing & Passwords/Salting and KDFs.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

ENCODED = re.search(r"\n(\$argon2id\$v=\d+\$m=\d+,t=\d+,p=\d+\$[A-Za-z0-9+/]+\$[A-Za-z0-9+/]+)\n", TEXT)[1]
PASSWORD = re.search(r"PasswordHasher\(\)\.hash\('([^']+)'\)", TEXT)[1]
_, VARIANT, VER, PARAMS, SALT_B64, HASH_B64 = ENCODED.split("$")
PARAM = dict(kv.split("=") for kv in PARAMS.split(","))
M, T, P = int(PARAM["m"]), int(PARAM["t"]), int(PARAM["p"])
VERSION = int(VER.split("=")[1])


def b64(s):
    return base64.b64decode(s + "=" * (-len(s) % 4))


SALT, HASH = b64(SALT_B64), b64(HASH_B64)
assert VARIANT == "argon2id" and VERSION == 19 == 0x13
assert (M, T, P) == (65536, 3, 4) and M * 1024 == 64 * 2**20
assert len(SALT_B64) == 22 and len(SALT) == 16 and len(HASH_B64) == 43 and len(HASH) == 32
assert "64 MiB" in TEXT and "22 and 43 characters" in TEXT
try:                                              # optional, never changes the output
    from argon2 import PasswordHasher
    assert PasswordHasher().verify(ENCODED, PASSWORD)
except ImportError:
    pass

# key, text, decode lines, hot
ROW1 = [("variant", VARIANT, ["the algorithm", "Argon2 hybrid"], False),
        ("version", VER, ["version 0x13", "Argon2 1.3"], False),
        ("m", f"m={M}", ["KiB of memory", "64 MiB per guess"], True),
        ("t", f"t={T}", ["passes over", "that memory"], True),
        ("p", f"p={P}", ["parallel", "lanes"], True)]
ROW2 = [("salt", SALT_B64, [f"salt · {len(SALT)} bytes", "Base64, no = padding"], False),
        ("hash", HASH_B64, [f"hash · {len(HASH)} bytes", "Base64, no = padding"], True)]

# ---- geometry ------------------------------------------------------------------------
CH = 8.1
PAD = 10
MINW = 76
SEP = 18
RY = [112, 232]
RH = 32


def layout(fields):
    x, out = 40.0, {}
    for i, (key, txt, _, _) in enumerate(fields):
        w = max(len(txt) * CH + 2 * PAD, MINW)
        out[key] = (x, w)
        x += w + SEP
    return out, x - SEP


L1, END1 = layout(ROW1)
L2, END2 = layout(ROW2)
assert END1 <= W - 40 and END2 <= W - 40

CSS = """
    .fbox    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .fbox-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1.25; }
    .hit     { fill: transparent; }
    .fv      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; }
    .fv-a    { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .sep     { fill: var(--c2r-muted, #9BA3AF); font-size: 15px; }
    .fq      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .fq2     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .rl      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "One stored Argon2id string: algorithm, cost parameters, salt and hash, split at the $ signs"
DESC = (f"The Argon2id string from the note, split at its dollar signs. The fields are the variant, {VARIANT}; the "
        f"version, {VER}, which is 0x13; the cost parameters m={M}, t={T} and p={P}, meaning {M} KiB — 64 MiB — of "
        f"memory for every hash, {T} passes over it and {P} parallel lanes; the salt {SALT_B64}, 22 Base64 characters "
        f"without padding that decode to 16 random bytes; and the hash, 43 characters that decode to 32 bytes. "
        f"Everything a verifier needs apart from the password is in the one string, which is why the cost can be "
        f"raised later without knowing anyone's password.")


def row(d, fields, lay, y, seps):
    for i, (key, txt, lines, hot) in enumerate(fields):
        x, w = lay[key]
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="{x:.1f}" y="{y - 4}" width="{w:.1f}" height="{RH + 44}"/>', 4)
        d.add(f'<rect class="{"fbox-a" if hot else "fbox"} hl" x="{x + .5:.1f}" y="{y + .5}" width="{w - 1:.1f}" height="{RH}" rx="4"/>', 4)
        d.add(f'<text class="{"fv-a" if hot else "fv"} mono" x="{x + w / 2:.1f}" y="{y + 21}" text-anchor="middle">{esc(txt)}</text>', 4)
        for j, ln in enumerate(lines):
            d.add(f'<text class="{"fq" if j == 0 else "fq2"}" x="{x + w / 2:.1f}" y="{y + RH + 17 + 13 * j}" text-anchor="middle">{esc(ln)}</text>', 4)
        d.add('</g>')
        if i < len(fields) - 1:
            d.text(x + w + SEP / 2, y + 22, seps[i], "sep mono", "middle")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Everything but the password, in one string '
          '<tspan class="sub" dx="8">Argon2id · PHC string format</tspan></text>')
    d.text(40, RY[0] - 14, "$argon2id$v=19$m=65536,t=3,p=4$ … — who, which version, and how expensive", "rl mono")
    row(d, ROW1, L1, RY[0], ["$", "$", ",", ","])
    d.text(40, RY[1] - 14, "… $salt$hash — what was mixed in, and what came out", "rl mono")
    row(d, ROW2, L2, RY[1], ["$"])
    ry = RY[1] + RH + 70
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The cost travels with the hash. </tspan>'
          'Verification reads m, t and p back out of the string,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">so old hashes keep working and new ones can be made slower as hardware gets faster.</text>')
    return ry + 20


CARDS = {
    "variant": ("variant", VARIANT, [
        ("is", "Argon2 hybrid", "Argon2i-style, then Argon2d-style addressing", False),
        ("choice", "the recommended default", "for password storage", True)]),
    "version": ("version", VER, [
        ("value", "19 = 0x13", "Argon2 version 1.3", False),
        ("why stored", "so verifiers pick the right rules", "", False)]),
    "m": ("memory cost", f"m={M}", [
        ("unit", "KiB", f"{M} KiB = 64 MiB", True),
        ("per guess", "64 MiB of RAM", "what starves GPU and ASIC cores", True)]),
    "t": ("time cost", f"t={T}", [
        ("means", f"{T} passes", "over the whole memory block", True),
        ("tune", "raise t", "to make each hash slower", False)]),
    "p": ("parallelism", f"p={P}", [
        ("means", f"{P} lanes", "computed in parallel", False),
        ("note", "part of the result", "change it and the hash changes", True)]),
    "salt": ("salt", SALT_B64, [
        ("decodes to", f"{len(SALT)} random bytes", "new for every hash", True),
        ("encoding", "Base64, 22 chars", "trailing = stripped", False),
        ("secret?", "no", "it only has to be unique", False)]),
    "hash": ("hash", HASH_B64[:12] + "…", [
        ("decodes to", f"{len(HASH)} bytes", "the actual output", True),
        ("encoding", "Base64, 43 chars", "trailing = stripped", False),
        ("verify", "recompute and compare", "with m, t, p and salt from this string", False)]),
}


def notch(k):
    lay = L1 if k in L1 else L2
    x, w = lay[k]
    return round(x + w / 2)


def static():
    d = Doc(SLUG, "a2h-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "a2h-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see what it records.")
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
                 emphasis="the m, t and p cost fields and the hash, all carried in the stored value",
                 resting="every field of the string with its decode (static asset)",
                 a11y={"static": {"title_id": "a2h-s-title", "desc_id": "a2h-s-desc"},
                       "interactive": {"title_id": "a2h-i-title", "desc_id": "a2h-i-desc",
                                       "fields": "the variant, version, three cost parameters, salt and hash, keyboard focusable"}},
                 facts={"source": "the note's argon2-cffi PasswordHasher().hash output",
                        "model": "PHC string format: $id$v=version$m=,t=,p=$salt$hash, salt and hash in unpadded Base64",
                        "verified": ("The generator splits and decodes the string and asserts argon2id, v=19 (0x13), "
                                     "m=65536 KiB = 64 MiB, t=3, p=4, a 16-byte salt from 22 characters and a 32-byte "
                                     "hash from 43; with argon2-cffi installed it also verifies the note's password.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""chmod-bit-word — a Unix mode is twelve bits: three special bits and three rwx triads.

Used in OS Internals/Linux/Linux Permissions and Processes.md ("The special bits").
Writes, next to this file:
    chmod-bit-word.svg              static (embedded in the note)
    chmod-bit-word.interactive.svg  interactive (the website)
    chmod-bit-word.yaml             sidecar

The octal values and their ls -l display are parsed from the note's own tables. The
generator decodes 4755 into its twelve bits — setuid, setgid, sticky, then owner, group
and other rwx triads — reconstructs the ten-character `ls -l` string the kernel would
print, and asserts the note's facts: 4+7+5+5, r=4/w=2/x=1 per triad, the setuid bit
showing as `s` in the owner-execute column, and that a SUID root binary reads -rwsr-xr-x.

    python3 assets/os-internals/chmod-bit-word.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "chmod-bit-word"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Linux/Linux Permissions and Processes.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

MODE = 0o4755                          # a setuid root binary: the note's -rwsr-xr-x example
assert "**SUID** | `4000`" in TEXT and "-rwsr-xr-x" in TEXT
assert "**r=4, w=2, x=1**" in TEXT
SPECIAL = [("setuid", 0o4000, "run as the file's owner"),
           ("setgid", 0o2000, "run as the file's group"),
           ("sticky", 0o1000, "only the owner may delete")]
TRIADS = [("owner", 6), ("group", 3), ("other", 0)]
DIGITS = [(MODE >> 9) & 7, (MODE >> 6) & 7, (MODE >> 3) & 7, MODE & 7]
assert DIGITS == [4, 7, 5, 5]


def rwx(v):
    return ("r" if v & 4 else "-") + ("w" if v & 2 else "-") + ("x" if v & 1 else "-")


def ls_string(mode):
    s = list("-" + rwx((mode >> 6) & 7) + rwx((mode >> 3) & 7) + rwx(mode & 7))
    for bit, idx, lo, up in ((0o4000, 3, "s", "S"), (0o2000, 6, "s", "S"), (0o1000, 9, "t", "T")):
        if mode & bit:
            s[idx] = lo if s[idx] == "x" else up
    return "".join(s)


LS = ls_string(MODE)
assert LS == "-rwsr-xr-x"              # the note's SUID example
assert ls_string(0o2755) == "-rwxr-sr-x" and ls_string(0o1777) == "-rwxrwxrwt"

# ---- geometry ------------------------------------------------------------------------
X0 = 44
GW = 116                              # width of a 3-bit group column
GAP = 18
TOP = 158
BITY = TOP
LSY = 272

CSS = """
    .grp     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .grp-a   { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .bit     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .bit-1   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .bit-s   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .ch      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ch-a    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.5; }
    .hit     { fill: transparent; }
    .gh      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .gh-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .oct     { fill: $ACC; font-size: 15px; font-weight: 600; }
    .b1      { fill: $ACC; font-size: 13px; font-weight: 600; }
    .b0      { fill: var(--c2r-muted, #9BA3AF); font-size: 13px; }
    .wt      { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .lc      { fill: var(--c2r-text, #E6E8EE); font-size: 20px; font-weight: 600; }
    .lc-a    { fill: $ACC; font-size: 20px; font-weight: 600; }
    .cap     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The mode 4755 as twelve bits: a setuid bit and three rwx triads, and the -rwsr-xr-x it prints"
DESC = ("The Unix permission mode 4755 drawn as four octal digits of three bits each. The first digit, 4, is the "
        "special group: the setuid bit is set, the setgid and sticky bits are clear. The next three digits are the "
        "owner, group and other triads, each a read bit worth 4, a write bit worth 2 and an execute bit worth 1, so "
        "7 is rwx and 5 is r-x. Underneath is the ten-character string ls -l prints. Because the setuid bit is set "
        "and the owner has execute, the owner-execute column shows s instead of x, giving -rwsr-xr-x. That single s "
        "is the whole of a setuid binary's danger: it runs as its owner, often root, whoever launches it.")


def gx(i):
    return X0 + i * (GW + GAP)


def bit_group(d, i, key, label, bits):
    x = gx(i)
    d.add(f'<g id="{d.p}g-{key}">')
    d.add(f'<rect class="hit" x="{x - 2}" y="{TOP - 44}" width="{GW + 4}" height="230"/>', 4)
    d.add(f'<text class="{"gh-a" if key == "special" else "gh"}" x="{x + GW / 2}" y="{TOP - 28}" text-anchor="middle">{esc(label)}</text>', 4)
    d.add(f'<text class="oct mono" x="{x + GW / 2}" y="{TOP - 8}" text-anchor="middle">{DIGITS[i]}</text>', 4)
    bw = (GW - 8) / 3
    for j, (bl, on) in enumerate(zip(bits, [b == "1" for b in f"{DIGITS[i]:03b}"])):
        bxx = x + j * (bw + 4)
        special = key == "special"
        cls = ("bit-1" if on else ("bit-s" if special and not on else "bit")) if not (special and on) else "bit-1"
        d.add(f'<rect class="{cls} hl" x="{bxx + .5}" y="{BITY + .5}" width="{bw - 1:.1f}" height="30" rx="3"/>', 4)
        d.add(f'<text class="{"b1" if on else "b0"} mono" x="{bxx + bw / 2:.1f}" y="{BITY + 20}" text-anchor="middle">{"1" if on else "0"}</text>', 4)
        d.add(f'<text class="wt mono" x="{bxx + bw / 2:.1f}" y="{BITY + 44}" text-anchor="middle">{bl}</text>', 4)
    d.add(f'<rect class="{"grp-a" if key == "special" else "grp"}" x="{x - 2.5}" y="{BITY - 4.5}" width="{GW + 1}" height="59" rx="4"/>', 4)
    d.add('</g>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">One mode word, four octal digits '
          '<tspan class="sub" dx="8">chmod 4755 · special bits, then owner / group / other</tspan></text>')
    bit_group(d, 0, "special", "special", ["su", "sg", "st"])
    for i, (name, _) in enumerate(TRIADS, start=1):
        bit_group(d, i, name, name, ["r4", "w2", "x1"])
    # the ls -l string
    d.add(f'<text class="gh" x="{X0}" y="{LSY - 14}">what ls -l prints</text>')
    cx = X0
    cw = 30
    for k, c in enumerate(LS):
        hot = (k == 3)                 # the setuid 's'
        d.add(f'<rect class="{"ch-a" if hot else "ch"}" x="{cx + .5}" y="{LSY + .5}" width="{cw - 3}" height="34" rx="3"/>')
        d.add(f'<text class="{"lc-a" if hot else "lc"} mono" x="{cx + (cw - 3) / 2:.1f}" y="{LSY + 25}" text-anchor="middle">{c}</text>')
        cx += cw
    d.add(f'<text class="cap" x="{X0 + 1.5 * cw}" y="{LSY + 52}" text-anchor="middle">type</text>')
    for lab, centre in (("owner", 3), ("group", 6), ("other", 9)):
        d.add(f'<text class="cap" x="{X0 + (centre + 1.5) * cw:.0f}" y="{LSY + 52}" text-anchor="middle">{lab}</text>')
    d.add(f'<text class="b1" x="{X0 + 3.5 * cw:.0f}" y="{LSY + 68}" text-anchor="middle">s ← setuid replaced x here</text>')
    ry = LSY + 96
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The s is not a permission; it is a change of identity. </tspan>'
          f'Read and execute are ordinary,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">but the set-user-ID bit runs the program as its owner, which is why a SUID-root binary gets such scrutiny.</text>')
    return ry + 20


CARDS = {
    "special": ("The special digit", "4 = setuid", [
        ("setuid (4)", "set", "execute as the file's owner", True),
        ("setgid (2)", "clear", "would execute as the file's group", False),
        ("sticky (1)", "clear", "on a dir, restricts deletion", False)]),
    "owner": ("Owner triad", "7 = rwx", [
        ("r (4)", "read", "", False),
        ("w (2)", "write", "", False),
        ("x (1)", "execute", "with setuid set, prints as s", True)]),
    "group": ("Group triad", "5 = r-x", [
        ("r (4)", "read", "", False),
        ("w (2)", "clear", "the group may not write", False),
        ("x (1)", "execute", "", False)]),
    "other": ("Other triad", "5 = r-x", [
        ("r (4)", "read", "everyone may read", False),
        ("w (2)", "clear", "world-writable would be a finding", True),
        ("x (1)", "execute", "everyone may run it", False)]),
}


def static():
    d = Doc(SLUG, "cbw-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "cbw-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}g-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a digit, or Tab to it, to see what its three bits mean.")
    drawer(d, ct, ch, CARDS, {k: round(gx(i) + GW / 2) for i, k in enumerate(["special", "owner", "group", "other"])})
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
                 emphasis="the setuid bit and the s it produces in the owner-execute column",
                 resting="the whole mode word and its ls -l string (static asset)",
                 a11y={"static": {"title_id": "cbw-s-title", "desc_id": "cbw-s-desc"},
                       "interactive": {"title_id": "cbw-i-title", "desc_id": "cbw-i-desc",
                                       "fields": "the four octal digits, keyboard focusable"}},
                 facts={"source": "the note's permission tables (r=4/w=2/x=1, SUID 4000, -rwsr-xr-x)",
                        "layout": "12-bit mode: setuid/setgid/sticky, then owner/group/other rwx triads",
                        "verified": ("The generator decodes 4755 to 4,7,5,5, reconstructs the ls -l string and "
                                     "asserts it is -rwsr-xr-x, with 2755 -> -rwxr-sr-x and 1777 -> -rwxrwxrwt.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

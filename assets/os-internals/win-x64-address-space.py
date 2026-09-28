#!/usr/bin/env python3
"""win-x64-address-space — where Windows x64 addresses live: 128 TiB user, a vast non-canonical hole, 128 TiB kernel.

Used in OS Internals/Windows/Windows Memory Internals & Exploit Mitigations.md ("Address
Spaces From Zero"). Writes, next to this file:
    win-x64-address-space.svg              static (embedded in the note)
    win-x64-address-space.interactive.svg  interactive (the website)
    win-x64-address-space.yaml             sidecar

Three real addresses are parsed from the Windows notes: the image-range pointer the Memory
note opens with, the PEB and the EPROCESS address from the Architecture note's debugger
session. The generator applies the 48-bit canonical rule — bits 63..48 must copy bit 47 —
to classify each one, places the two user addresses proportionally inside the 128 TiB
user half and the EPROCESS inside the 128 TiB kernel half, and draws the non-canonical
gap between them with a break, because at true scale the two usable halves would be
invisible slivers of a 16 EiB range.

    python3 assets/os-internals/win-x64-address-space.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "win-x64-address-space"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Windows/Windows Memory Internals & Exploit Mitigations.md"
ARCH = "OS Internals/Windows/Windows Architecture and Kernel.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
ATEXT = (HERE.parents[1] / ARCH).read_text(encoding="utf-8")

_m = re.search(r"pointer to address `0x([0-9A-F]{8})_([0-9A-F]{8})`", TEXT)
IMG = int(_m[1] + _m[2], 16)
PEB = int(re.search(r"Peb: ([0-9a-f]{16})", ATEXT)[1], 16)
EPROC = int(re.search(r"PROCESS ([0-9a-f]{16})\n", ATEXT)[1], 16)
assert "128 TB user on x64" in ATEXT

TiB = 1 << 40
USER_TOP = (1 << 47) - 1                       # 0x00007FFF_FFFFFFFF
KERN_BASE = 0xFFFF800000000000


def canonical(a):
    hi = a >> 47                               # bits 63..47 must be all 0 or all 1
    return hi == 0 or hi == (1 << 17) - 1


for a in (IMG, PEB, EPROC):
    assert canonical(a)
assert IMG <= USER_TOP and PEB <= USER_TOP and EPROC >= KERN_BASE
assert (USER_TOP + 1) // TiB == 128 and (2 ** 64 - KERN_BASE) // TiB == 128
assert not canonical(0x0000800000000000) and not canonical(0xFFFF7FFFFFFFFFFF)   # the gap's edges


def fmt(a):
    h = f"{a:016X}"
    return f"0x{h[:8]}`{h[8:]}"


MARKS = [  # key, label, address, half
    ("peb", "PEB of notepad.exe", PEB, "user"),
    ("img", "image-range pointer", IMG, "user"),
    ("eproc", "EPROCESS of notepad.exe", EPROC, "kernel"),
]

# ---- geometry ------------------------------------------------------------------------
BY = 150
BH = 50
UX0, UX1 = 44, 290                   # user half
GX0, GX1 = 290, 430                  # the non-canonical gap (not to scale)
KX0, KX1 = 430, 676                  # kernel half


def px(a):
    if a <= USER_TOP:
        return UX0 + (UX1 - UX0) * a / (USER_TOP + 1)
    return KX0 + (KX1 - KX0) * (a - KERN_BASE) / (2 ** 64 - KERN_BASE)


CSS = """
    .user    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .kern    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .gap     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; stroke-dasharray: 3 4; }
    .brk     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; fill: none; }
    .pin     { stroke: var(--c2r-text, #E6E8EE); stroke-width: 1.25; }
    .pin-a   { stroke: $ACC; stroke-width: 1.5; }
    .dot     { fill: var(--c2r-text, #E6E8EE); }
    .dot-a   { fill: $ACC; }
    .hit     { fill: transparent; }
    .hn      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .hn-a    { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .hq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .adr     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10px; }
    .ml      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .ml-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .ma      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Windows x64 address space: 128 TiB of user addresses, a non-canonical gap, and 128 TiB of kernel addresses"
DESC = (f"The 64-bit address range as Windows x64 uses it, with three real addresses from the Windows notes placed on "
        f"it. The lower half, 0 to {fmt(USER_TOP)}, is 128 TiB of user-mode addresses; the notepad PEB at {fmt(PEB)} "
        f"sits near its bottom and the image-range pointer {fmt(IMG)} near its top. The upper half, from "
        f"{fmt(KERN_BASE)}, is 128 TiB of kernel addresses, where notepad's EPROCESS object lives at {fmt(EPROC)}. "
        f"Between them lies the non-canonical gap: addresses whose bits 63 to 48 do not copy bit 47 are rejected by "
        f"the processor outright. At true scale the gap is about sixteen exbibytes and the two usable halves would "
        f"be invisible slivers, so it is drawn broken.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Two halves and a gap '
          '<tspan class="sub" dx="8">x64 canonical addresses · bits 63–48 copy bit 47</tspan></text>')
    # user half
    d.add(f'<g id="{d.p}h-user">')
    d.add(f'<rect class="hit" x="{UX0}" y="{BY - 50}" width="{UX1 - UX0}" height="{BH + 150}"/>', 4)
    d.add(f'<rect class="user hl" x="{UX0 + .5}" y="{BY + .5}" width="{UX1 - UX0 - 1}" height="{BH}" rx="3"/>', 4)
    d.add(f'<text class="hn" x="{(UX0 + UX1) / 2}" y="{BY - 26}" text-anchor="middle">user mode · 128 TiB</text>', 4)
    d.add(f'<text class="adr mono" x="{(UX0 + UX1) / 2}" y="{BY - 12}" text-anchor="middle">up to {fmt(USER_TOP)}</text>', 4)
    d.add('</g>')
    # the gap
    d.add(f'<g id="{d.p}h-gap">')
    d.add(f'<rect class="hit" x="{GX0}" y="{BY - 50}" width="{GX1 - GX0}" height="{BH + 150}"/>', 4)
    d.add(f'<rect class="gap hl" x="{GX0 + 6.5}" y="{BY + .5}" width="{GX1 - GX0 - 13}" height="{BH}" rx="3"/>', 4)
    for x in (GX0 + 2, GX1 - 2):
        d.add(f'<path class="brk" d="M{x - 5} {BY + BH + 6} l5 -{BH + 12} m5 0 l-5 {BH + 12}"/>', 4)
    d.add(f'<text class="hn" x="{(GX0 + GX1) / 2}" y="{BY - 26}" text-anchor="middle">non-canonical</text>', 4)
    d.add(f'<text class="hq" x="{(GX0 + GX1) / 2}" y="{BY - 12}" text-anchor="middle">≈ 16 EiB, not to scale</text>', 4)
    d.add(f'<text class="ma" x="{(GX0 + GX1) / 2}" y="{BY + BH / 2 + 4}" text-anchor="middle">faults on use</text>', 4)
    d.add('</g>')
    # kernel half
    d.add(f'<g id="{d.p}h-kernel">')
    d.add(f'<rect class="hit" x="{KX0}" y="{BY - 50}" width="{KX1 - KX0}" height="{BH + 150}"/>', 4)
    d.add(f'<rect class="kern hl" x="{KX0 + .5}" y="{BY + .5}" width="{KX1 - KX0 - 1}" height="{BH}" rx="3"/>', 4)
    d.add(f'<text class="hn-a" x="{(KX0 + KX1) / 2}" y="{BY - 26}" text-anchor="middle">kernel mode · 128 TiB</text>', 4)
    d.add(f'<text class="adr mono" x="{(KX0 + KX1) / 2}" y="{BY - 12}" text-anchor="middle">from {fmt(KERN_BASE)}</text>', 4)
    d.add('</g>')
    # the three addresses
    rows = {"peb": 0, "img": 1, "eproc": 0}
    for key, lab, a, half in MARKS:
        x = px(a)
        ly = BY + BH + 44 + rows[key] * 34
        hot = half == "kernel"
        d.add(f'<line class="{"pin-a" if hot else "pin"}" x1="{x:.1f}" y1="{BY + 6}" x2="{x:.1f}" y2="{ly - 14}"/>')
        d.add(f'<circle class="{"dot-a" if hot else "dot"}" cx="{x:.1f}" cy="{BY + 6}" r="3.5"/>')
        anchor = "start" if x < W / 2 else "end"
        tx = x + (4 if anchor == "start" else -4)
        if key == "img":
            anchor, tx = "end", x + 4
        d.add(f'<text class="{"ml-a" if hot else "ml"}" x="{tx:.1f}" y="{ly}" text-anchor="{anchor}">{esc(lab)}</text>')
        d.add(f'<text class="adr mono" x="{tx:.1f}" y="{ly + 14}" text-anchor="{anchor}">{fmt(a)}</text>')
    ry = BY + BH + 136
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A pointer\'s top bits say which half it belongs to. </tspan>'
          f'User code can hold a kernel address,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">but the page tables deny it the access — and anything in the gap faults before any table is read.</text>')
    return ry + 20


CARDS = {
    "user": ("User half", "0 to 0x00007FFF`FFFFFFFF", [
        ("holds", "images, heaps, stacks", "different in every process", False),
        ("bits 63–47", "all 0", "the canonical rule for this half", False),
        ("example", fmt(IMG), "an image range: means nothing in another process", True)]),
    "gap": ("Non-canonical gap", "bits 63–48 ≠ bit 47", [
        ("size", "≈ 16 EiB", "the vast majority of 64-bit values", False),
        ("on use", "general-protection fault", "the CPU rejects it before translation", True),
        ("why", "48-bit virtual addressing", "four-level page tables cover 256 TiB", False)]),
    "kernel": ("Kernel half", "from 0xFFFF8000`00000000", [
        ("holds", "kernel, drivers, pools", "EPROCESS lives here too", False),
        ("bits 63–47", "all 1", "the canonical rule for this half", False),
        ("example", fmt(EPROC), "user mode can hold it, not read it", True)]),
}


def static():
    d = Doc(SLUG, "wxa-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "wxa-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}h-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a range, or Tab to it, to see what lives there.")
    drawer(d, ct, ch, CARDS, {"user": round((UX0 + UX1) / 2), "gap": round((GX0 + GX1) / 2),
                              "kernel": round((KX0 + KX1) / 2)})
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
                 emphasis="the kernel half and the EPROCESS address inside it",
                 resting="both halves, the gap and all three addresses (static asset)",
                 a11y={"static": {"title_id": "wxa-s-title", "desc_id": "wxa-s-desc"},
                       "interactive": {"title_id": "wxa-i-title", "desc_id": "wxa-i-desc",
                                       "fields": "the user half, the gap and the kernel half, keyboard focusable"}},
                 facts={"source": "the Memory note's example pointer and the Architecture note's PEB and EPROCESS",
                        "layout": "x64, 48-bit canonical: user 0..0x00007FFF`FFFFFFFF, kernel 0xFFFF8000`00000000..top",
                        "verified": ("The generator asserts all three addresses are canonical, the two user ones fall "
                                     "below 0x0000800000000000 and the EPROCESS at or above 0xFFFF800000000000, "
                                     "and that each half is 128 TiB.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

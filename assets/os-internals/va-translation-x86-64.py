#!/usr/bin/env python3
"""va-translation-x86-64 — one user address, bit by bit: four 9-bit table indexes and a 12-bit offset.

Used in OS Internals/OS Theory and Architecture/Memory Management and Paging.md
("Prerequisites & First Mental Model", where the example address is introduced). Writes:
    va-translation-x86-64.svg              static (embedded in the note)
    va-translation-x86-64.interactive.svg  interactive (the website)
    va-translation-x86-64.yaml             sidecar

The address and its offset are parsed from the note. The generator splits the address
the way 4-level x86-64 paging does with 4 KiB pages — bits 47-39, 38-30, 29-21 and 20-12
index the four tables, bits 11-0 are the byte offset, and bits 63-48 must copy bit 47 —
and draws the 64 bits under their 16 hex digits, so it is visible that the 9-bit indexes
do not line up with hex digits. It asserts the address is canonical, that the offset is
the note's 0x234, and that each index lies within a 512-entry table, then draws the walk
from CR3 through the four selected entries to the frame.

    python3 assets/os-internals/va-translation-x86-64.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "va-translation-x86-64"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/OS Theory and Architecture/Memory Management and Paging.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

m = re.search(r"Consider virtual address `0x([0-9a-f]{16})` in a system using 4 KiB pages\. The low 12 bits \(`0x([0-9a-f]+)`\)", TEXT)
VA, NOTE_OFF = int(m[1], 16), int(m[2], 16)
assert "four 9-bit indexes plus a 12-bit offset" in TEXT
FIELDS = [  # key, name, linux name, hi bit, lo bit
    ("sext", "sign extension", "must copy bit 47", 63, 48),
    ("l4", "PML4 index", "Linux: PGD", 47, 39),
    ("l3", "PDPT index", "Linux: PUD", 38, 30),
    ("l2", "PD index", "Linux: PMD", 29, 21),
    ("l1", "PT index", "Linux: PTE table", 20, 12),
    ("off", "offset", "byte within the 4 KiB page", 11, 0),
]


def field(hi, lo):
    return (VA >> lo) & ((1 << (hi - lo + 1)) - 1)


VAL = {k: field(hi, lo) for k, _, _, hi, lo in FIELDS}
BIT47 = (VA >> 47) & 1
assert VAL["sext"] == (0xFFFF if BIT47 else 0)                 # canonical
assert VAL["off"] == NOTE_OFF == 0x234                         # the note's offset
assert all(0 <= VAL[k] < 512 for k in ("l4", "l3", "l2", "l1"))
assert sum(hi - lo + 1 for _, _, _, hi, lo in FIELDS) == 64
assert (VAL["l4"], VAL["l3"], VAL["l2"], VAL["l1"]) == (254, 66, 350, 209)
BITS = f"{VA:064b}"

# ---- geometry ------------------------------------------------------------------------
X0 = 40
BW = 10                               # px per bit
HEXY = 96                             # hex digit row
BY = 124                              # bit row
TY = 238                              # the walk: table tops
TH = 96


def bx(bit):                          # left edge of a bit (63 is leftmost)
    return X0 + (63 - bit) * BW


CSS = """
    .nib     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .bit     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 0.75; }
    .bit-s   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 0.75; }
    .fld     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .fld-a   { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .tbl     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ent     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.35; stroke: $ACC; stroke-width: 1.25; }
    .frm     { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .arw     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; fill: none; }
    .arh     { fill: var(--c2r-muted, #9BA3AF); }
    .hit     { fill: transparent; }
    .hx      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .b       { fill: var(--c2r-text, #E6E8EE); font-size: 8.5px; }
    .b-s     { fill: var(--c2r-muted, #9BA3AF); font-size: 8.5px; }
    .fn      { fill: var(--c2r-text, #E6E8EE); font-size: 10.5px; font-weight: 600; }
    .fn-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .fv      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .fv-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .bn      { fill: var(--c2r-muted, #9BA3AF); font-size: 9px; }
    .tn      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .tq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

HEX = f"{VA:016x}"
TITLE = f"Translating 0x{HEX}: four 9-bit table indexes and a 12-bit offset, walked from CR3 to the frame"
DESC = (f"The 64-bit virtual address 0x{HEX} drawn bit by bit under its sixteen hex digits. Bits 63 to 48 are all "
        f"zero, copying bit 47, which makes the address canonical. Bits 47 to 39 select entry {VAL['l4']} of the "
        f"top-level PML4 table; bits 38 to 30 select entry {VAL['l3']} of a page-directory-pointer table; bits 29 to "
        f"21 select entry {VAL['l2']} of a page directory; bits 20 to 12 select entry {VAL['l1']} of a page table, "
        f"which holds the physical frame number. Bits 11 to 0 are the offset 0x{VAL['off']:03x}, copied unchanged into "
        f"the physical address. The nine-bit fields do not line up with hex digits, so the indexes cannot be read "
        f"off the hex at a glance. Each table has 512 entries, and the walk begins at the table whose address is in "
        f"the CR3 register.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">One address, four table lookups '
          '<tspan class="sub" dx="8">x86-64, 4-level paging, 4 KiB pages</tspan></text>')
    # hex digits, one per four bits
    for n, h in enumerate(HEX):
        x = X0 + n * 4 * BW
        d.add(f'<rect class="nib" x="{x + .5}" y="{HEXY - 16.5}" width="{4 * BW - 1}" height="20" rx="2"/>')
        d.add(f'<text class="hx mono" x="{x + 2 * BW}" y="{HEXY - 2}" text-anchor="middle">{h}</text>')
    # bits, grouped into fields
    for key, name, sub, hi, lo in FIELDS:
        idx = key in ("l4", "l3", "l2", "l1", "off")
        d.add(f'<g id="{d.p}f-{key}">')
        x0, x1 = bx(hi), bx(lo) + BW
        d.add(f'<rect class="hit" x="{x0}" y="{BY - 4}" width="{x1 - x0}" height="96"/>', 4)
        for bit in range(hi, lo - 1, -1):
            v = BITS[63 - bit]
            d.add(f'<rect class="{"bit" if idx else "bit-s"}" x="{bx(bit) + .5}" y="{BY + .5}" width="{BW - 1}" height="16"/>', 4)
            d.add(f'<text class="{"b" if idx else "b-s"} mono" x="{bx(bit) + BW / 2}" y="{BY + 12}" text-anchor="middle">{v}</text>', 4)
        hot = key == "off"
        d.add(f'<rect class="{"fld-a" if hot else "fld"} hl" x="{x0 + .5}" y="{BY - 2.5}" width="{x1 - x0 - 1}" height="21" rx="2"/>', 4)
        if hi == 63:
            d.add(f'<text class="bn mono" x="{x0 + 1}" y="{BY + 30}">{hi}</text>', 4)
        d.add(f'<text class="bn mono" x="{x1 - 1}" y="{BY + 30}" text-anchor="end">{lo}</text>', 4)
        cx = (x0 + x1) / 2
        d.add(f'<text class="{"fn-a" if hot else "fn"}" x="{cx}" y="{BY + 48}" text-anchor="middle">{esc(name)}</text>', 4)
        val = (f"0x{VAL[key]:03x}" if key == "off" else (f"0x{VAL[key]:04x}" if key == "sext" else f"{VAL[key]}"))
        d.add(f'<text class="{"fv-a" if hot else "fv"} mono" x="{cx}" y="{BY + 63}" text-anchor="middle">{val}</text>', 4)
        d.add('</g>')
    # the walk
    names = [("CR3", None), ("PML4", "l4"), ("PDPT", "l3"), ("PD", "l2"), ("PT", "l1"), ("frame", "off")]
    xs = [40, 142, 244, 346, 448, 568]
    for i, ((nm, key), x) in enumerate(zip(names, xs)):
        if nm == "CR3":
            d.add(f'<rect class="tbl" x="{x + .5}" y="{TY + TH / 2 - 14.5}" width="56" height="28" rx="4"/>')
            d.text(x + 28, TY + TH / 2 + 4, "CR3", "tn mono", "middle")
            d.text(x + 28, TY + TH / 2 + 30, "root of", "tq", "middle")
            d.text(x + 28, TY + TH / 2 + 43, "the walk", "tq", "middle")
            sx, sy = x + 56, TY + TH / 2
            continue
        wbox = 112 if nm == "frame" else 60
        d.add(f'<rect class="{"frm" if nm == "frame" else "tbl"}" x="{x + .5}" y="{TY + .5}" width="{wbox - 1}" height="{TH - 1}" rx="3"/>')
        ey = TY + 4 + (TH - 14) * VAL[key] / (4096 if key == "off" else 512)
        d.add(f'<rect class="ent" x="{x + 3.5}" y="{ey:.1f}" width="{wbox - 7}" height="6" rx="1"/>')
        # arrow into this table: from the previous entry (or CR3) to the table's top-left
        d.add(f'<path class="arw" d="M{sx + 2:.1f} {sy:.1f} C{sx + 22:.1f} {sy:.1f} {x - 20:.1f} {TY + 8} {x - 5:.1f} {TY + 8}"/>')
        d.add(f'<path class="arh" d="M{x - 1} {TY + 8} l-6 -3.5 v7 z"/>')
        d.text(x + wbox / 2, TY - 8, nm, "tn", "middle")
        lab = f"+ 0x{VAL['off']:03x}" if nm == "frame" else f"[{VAL[key]}]"
        d.text(x + wbox / 2, TY + TH + 16, lab, "fv-a mono" if nm == "frame" else "fv mono", "middle")
        d.text(x + wbox / 2, TY + TH + 30, "4 KiB page" if nm == "frame" else "512 entries", "tq", "middle")
        sx, sy = x + wbox - 3, ey + 3
    ry = TY + TH + 70
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Four dependent memory reads before the data itself. </tspan>'
          f'That is the cost the TLB hides:</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">a hit skips the whole walk, and only the 12-bit offset ever passes through translation unchanged.</text>')
    return ry + 20


CARDS = {
    "sext": ("Bits 63–48", "sign extension", [
        ("value", f"0x{VAL['sext']:04x}", f"copies bit 47, which is {BIT47}", False),
        ("rule", "canonical form", "anything else faults before any walk", True)]),
    "l4": ("Bits 47–39", f"PML4 index {VAL['l4']}", [
        ("binary", f"{VAL['l4']:09b}", "nine bits: 0 to 511", False),
        ("reads", f"PML4[{VAL['l4']}]", "the table CR3 points to", True)]),
    "l3": ("Bits 38–30", f"PDPT index {VAL['l3']}", [
        ("binary", f"{VAL['l3']:09b}", "nine bits: 0 to 511", False),
        ("reads", f"PDPT[{VAL['l3']}]", "a 1 GiB page can stop here", False)]),
    "l2": ("Bits 29–21", f"PD index {VAL['l2']}", [
        ("binary", f"{VAL['l2']:09b}", "nine bits: 0 to 511", False),
        ("reads", f"PD[{VAL['l2']}]", "a 2 MiB page can stop here", False)]),
    "l1": ("Bits 20–12", f"PT index {VAL['l1']}", [
        ("binary", f"{VAL['l1']:09b}", "nine bits: 0 to 511", False),
        ("reads", f"PT[{VAL['l1']}]", "the PTE: frame number and permission bits", True)]),
    "off": ("Bits 11–0", f"offset 0x{VAL['off']:03x}", [
        ("binary", f"{VAL['off']:012b}", "twelve bits: 4,096 bytes", False),
        ("translation", "none", "copied unchanged into the physical address", True)]),
}


def static():
    d = Doc(SLUG, "vat-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "vat-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see which table entry it selects.")
    drawer(d, ct, ch, CARDS, {k: round((bx(hi) + bx(lo) + BW) / 2) for k, _, _, hi, lo in FIELDS})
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
                 emphasis="the 12-bit offset that passes through unchanged, and the entry each index selects",
                 resting="the whole address and the whole walk (static asset)",
                 a11y={"static": {"title_id": "vat-s-title", "desc_id": "vat-s-desc"},
                       "interactive": {"title_id": "vat-i-title", "desc_id": "vat-i-desc",
                                       "fields": "the six bit fields, keyboard focusable"}},
                 facts={"source": "the note's example address 0x00007f10abcd1234 and its offset, parsed from the note",
                        "layout": "x86-64 4-level paging: 47-39, 38-30, 29-21, 20-12 index; 11-0 offset; 63-48 sign-extend",
                        "verified": ("The generator splits the address, asserts it is canonical, the offset is 0x234, "
                                     "and the indexes are 254, 66, 350 and 209, each within a 512-entry table.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""arm64-16k-address-split — how the page size splits a virtual address: 4 KiB versus Apple Silicon's 16 KiB.

Used in OS Internals/macOS/macOS Darwin and XNU Kernel.md ("Mach Tasks, Threads, VM &
IPC", after the vm_stat output). Writes, next to this file:
    arm64-16k-address-split.svg              static (embedded in the note)
    arm64-16k-address-split.interactive.svg  interactive (the website)
    arm64-16k-address-split.yaml             sidecar

The page size is parsed from the note's vm_stat header ("page size of 16384 bytes"). The
generator derives both splits from first principles rather than drawing remembered bit
ranges: the offset is log2(page size) bits; a page-table page holds page_size / 8
eight-byte descriptors, so each level resolves log2 of that many bits; levels are added
until the address width is covered. It asserts the note's figures — a 14-bit offset,
2,048 entries and 11 bits per level, three levels for 47 bits, against 12 + 4 × 9 = 48
for 4 KiB — and the vm_stat arithmetic the note quotes (18,421 pages is 301,809,664
bytes, about 288 MiB, or 72 MiB if misread as 4 KiB pages).

    python3 assets/os-internals/arm64-16k-address-split.py
"""
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "arm64-16k-address-split"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/macOS/macOS Darwin and XNU Kernel.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

PAGE = int(re.search(r"page size of (\d+) bytes", TEXT)[1])
FREE_PAGES = int(re.search(r"Pages free:\s+(\d+)\.", TEXT)[1])
assert PAGE == 16384
assert FREE_PAGES * PAGE == 301_809_664 and round(FREE_PAGES * PAGE / 2**20) == 288
assert round(FREE_PAGES * 4096 / 2**20) == 72
assert "18,421 free pages of 16,384 bytes is 301,809,664 bytes, about 288 MiB" in TEXT


def split(page, va):
    off = int(math.log2(page))
    entries = page // 8
    idx = int(math.log2(entries))
    levels, bits = [], off
    while bits + idx <= va:
        levels.append(idx)
        bits += idx
    return off, entries, idx, levels, va - bits          # leftover top bits


OFF4, ENT4, IDX4, LV4, TOP4 = split(4096, 48)
OFF16, ENT16, IDX16, LV16, TOP16 = split(PAGE, 48)
assert (OFF4, ENT4, IDX4, len(LV4), TOP4) == (12, 512, 9, 4, 0)
assert (OFF16, ENT16, IDX16, len(LV16), TOP16) == (14, 2048, 11, 3, 1)
assert OFF16 + len(LV16) * IDX16 == 47 and OFF4 + len(LV4) * IDX4 == 48
assert "2,048 eight-byte entries" in TEXT and "three levels plus the offset cover a 47-bit address" in TEXT


def fields(off, idx, nlev, top):
    """(key, label, hi, lo, kind) from bit 47 down to bit 0."""
    out, hi = [], 47
    if top:
        out.append(("top", "L0", hi, hi - top + 1, "top"))
        hi -= top
    first = 4 - nlev
    for i in range(nlev):
        out.append((f"l{first + i}", f"L{first + i}", hi, hi - idx + 1, "idx"))
        hi -= idx
    out.append(("off", "offset", hi, 0, "off"))
    assert hi == off - 1
    return out


ROWS = [("k4", "4 KiB pages", fields(OFF4, IDX4, len(LV4), TOP4), f"{len(LV4)} levels × {ENT4} entries"),
        ("k16", "16 KiB pages · Apple Silicon", fields(OFF16, IDX16, len(LV16), TOP16),
         f"{len(LV16)} levels × {ENT16} entries")]
assert [(f[2], f[3]) for f in ROWS[1][2]] == [(47, 47), (46, 36), (35, 25), (24, 14), (13, 0)]

# ---- geometry ------------------------------------------------------------------------
X0, X1 = 52, 676
BW = (X1 - X0) / 48
ROWY = [110, 232]
RH = 28


def bx(bit):                      # left edge of a bit's cell; bit 47 is leftmost
    return X0 + (47 - bit) * BW


CSS = """
    .idx     { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.18; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .idx2    { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.32; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .off     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .top     { fill: none; stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; stroke-dasharray: 3 2; }
    .bitl    { stroke: var(--c2r-line, #2F3440); stroke-width: 0.75; }
    .hit     { fill: transparent; }
    .rt      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .fl      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .fl-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .fb      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .bn      { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "How the page size splits a virtual address: four 9-bit levels at 4 KiB, three 11-bit levels at 16 KiB"
DESC = (f"A 48-bit virtual address drawn twice, bit 47 on the left and bit 0 on the right. With 4 KiB pages the offset "
        f"is {OFF4} bits, each page-table page holds {ENT4} eight-byte entries, so each level resolves {IDX4} bits, and "
        f"four levels — bits 47 to 39, 38 to 30, 29 to 21 and 20 to 12 — sit above the offset for 48 bits. With the "
        f"{PAGE}-byte pages the note's vm_stat reports, the offset is {OFF16} bits and each table holds {ENT16} entries, "
        f"so each level resolves {IDX16} bits: three levels, bits 46 to 36, 35 to 25 and 24 to 14, cover a 47-bit "
        f"address, and bit 47 is a one-bit level 0 that a 47-bit address space leaves unused. The walk takes one step "
        f"fewer, and every page-aligned address ends in fourteen zero bits instead of twelve.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">The page size decides the split '
          f'<tspan class="sub" dx="8">48-bit virtual address · vm_stat: page size of {PAGE} bytes</tspan></text>')
    for r, (rk, rname, flds, rsum) in enumerate(ROWS):
        y = ROWY[r]
        d.text(X0, y - 26, rname, "rt")
        d.text(X1, y - 26, rsum, "rq", "end")
        order = []
        for key, *_ in flds:
            if GROUP[rk][key] not in order:
                order.append(GROUP[rk][key])
        for card in order:
            d.add(f'<g id="{d.p}f-{card}">')
            for key, label, hi, lo, kind in flds:
                if GROUP[rk][key] != card:
                    continue
                x0, x1 = bx(hi), bx(lo) + BW
                n = hi - lo + 1
                cls = {"idx": "idx" if int(label[1:]) % 2 == 0 else "idx2", "off": "off", "top": "top"}[kind] \
                    if kind == "idx" else kind
                d.add(f'<rect class="hit" x="{x0:.1f}" y="{y - 14}" width="{x1 - x0:.1f}" height="{RH + 52}"/>', 4)
                d.add(f'<rect class="{cls} hl" x="{x0 + .5:.1f}" y="{y + .5}" width="{x1 - x0 - 1:.1f}" height="{RH}"/>', 4)
                for b in range(lo + 1, hi + 1):
                    d.add(f'<line class="bitl" x1="{bx(b) + BW:.1f}" y1="{y + 5}" x2="{bx(b) + BW:.1f}" y2="{y + RH - 5}"/>', 4)
                cx = (x0 + x1) / 2
                if kind != "top":
                    d.add(f'<text class="{"fl-a" if kind == "off" else "fl"}" x="{cx:.1f}" y="{y + RH + 17}" '
                          f'text-anchor="middle">{label} · {n} bits</text>', 4)
                    d.add(f'<text class="fb mono" x="{cx:.1f}" y="{y + RH + 31}" text-anchor="middle">{hi}–{lo}</text>', 4)
                else:
                    d.add(f'<text class="fb" x="{bx(46) + 2:.1f}" y="{y - 6}">← bit 47: a 1-bit L0, unused in a 47-bit space</text>', 4)
            d.add('</g>')
        d.text(bx(47) + BW / 2, y - 6, "47", "bn mono", "middle")
        d.text(bx(0) + BW / 2, y - 6, "0", "bn mono", "middle")
    ry = ROWY[1] + RH + 72
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A bigger page moves bits from the table walk into the offset: </tspan>'
          'one step fewer per</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">TLB miss, and every mapping and guard page comes in 16 KiB units.</text>')
    return ry + 20


def card_rows(rk):
    flds = dict(ROWS)[rk] if False else [r for r in ROWS if r[0] == rk][0][2]
    return flds


CARDS = {
    "k4-idx": ("4 KiB: table indexes", f"{len(LV4)} × {IDX4} bits", [
        ("entries", f"{ENT4} per table", f"4096 B ÷ 8 B = 2^{IDX4}", False),
        ("walk", f"{len(LV4)} levels", "L0 → L1 → L2 → L3", False),
        ("covers", f"{len(LV4) * IDX4 + OFF4} bits", "with the 12-bit offset", False)]),
    "k4-off": ("4 KiB: page offset", f"{OFF4} bits", [
        ("because", "4096 = 2^12", "one bit per doubling of page size", False),
        ("aligned", "ends in 000", "the last three hex digits are zero", True)]),
    "k16-top": ("16 KiB: bit 47", "a 1-bit level 0", [
        ("entries", "2", "enough to reach 48 bits", False),
        ("47-bit space", "unused", "the walk starts at L1", True)]),
    "k16-idx": ("16 KiB: table indexes", f"{len(LV16)} × {IDX16} bits", [
        ("entries", f"{ENT16} per table", f"{PAGE} B ÷ 8 B = 2^{IDX16}", True),
        ("walk", f"{len(LV16)} levels", "L1 → L2 → L3: one step fewer", True),
        ("covers", f"{len(LV16) * IDX16 + OFF16} bits", "with the 14-bit offset", False)]),
    "k16-off": ("16 KiB: page offset", f"{OFF16} bits", [
        ("because", f"{PAGE} = 2^{OFF16}", "two more bits than 4 KiB", False),
        ("aligned", "ends in 0x0000, 0x4000 …", "fourteen zero bits", True),
        ("granule", "16 KiB", "mappings, guard pages, protections", False)]),
}
GROUP = {"k4": {"l0": "k4-idx", "l1": "k4-idx", "l2": "k4-idx", "l3": "k4-idx", "off": "k4-off"},
         "k16": {"top": "k16-top", "l1": "k16-idx", "l2": "k16-idx", "l3": "k16-idx", "off": "k16-off"}}


def notch(card):
    rk = card.split("-")[0]
    flds = card_rows(rk)
    xs = [(bx(hi) + bx(lo) + BW) / 2 for key, _, hi, lo, _ in flds if GROUP[rk][key] == card]
    return round(sum(xs) / len(xs))


def static():
    d = Doc(SLUG, "pgs-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "pgs-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    groups = [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS]
    nodeify(d, groups)
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see where its width comes from.")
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
                 emphasis="the page offset widening from 12 to 14 bits and the walk shrinking from four levels to three",
                 resting="both 48-bit splits with every field labelled (static asset)",
                 a11y={"static": {"title_id": "pgs-s-title", "desc_id": "pgs-s-desc"},
                       "interactive": {"title_id": "pgs-i-title", "desc_id": "pgs-i-desc",
                                       "fields": "every index and offset field of both splits, keyboard focusable"}},
                 facts={"source": "the note's vm_stat page size and page counts",
                        "model": "offset = log2(page); entries per table = page / 8; levels added until the width is covered",
                        "verified": ("The generator derives both splits from the page size, asserts 12 + 4 × 9 = 48 "
                                     "and 14 + 3 × 11 = 47 with bit 47 left as a one-bit level 0, and checks the "
                                     "note's vm_stat conversion of 18,421 pages to 288 MiB (72 MiB if misread).")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

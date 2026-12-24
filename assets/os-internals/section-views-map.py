#!/usr/bin/env python3
"""section-views-map — two processes' address spaces and the sections and physical page behind them.

Used in OS Internals/Windows/Windows Sections & Shared Memory.md ("Proving the Pages Are
Shared"). Writes, next to this file:
    section-views-map.svg              static (embedded in the note)
    section-views-map.interactive.svg  interactive (the website)
    section-views-map.yaml             sidecar

Every value drawn is parsed from the note's own debugger output. The generator recomputes
the `!address -summary` megabytes and percentages from the hexadecimal sizes; derives the
page-table self-map index from the printed PXE address and recomputes all four entry
addresses for the VA, asserting both processes print the same ones; decodes every
`contains` value into its pfn and WinDbg attribute string, asserting the printed ones, that
the upper three levels differ between processes and that the final pfn is the same; checks
the named section's header offset and its counts against the handles note's batch model;
checks the two MEM_MAPPED views and the copy-on-write page (its VA from the image base and
the threads note's _tls_index); and checks the EPROCESS and ntdll range against the loader
and native API notes.

    python3 assets/os-internals/section-views-map.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "section-views-map"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
WIN = "OS Internals/Windows/"
NOTE = WIN + "Windows Sections & Shared Memory.md"
TEXT = (ROOT / NOTE).read_text(encoding="utf-8")
LOADER = (ROOT / (WIN + "Windows Loader & Process Creation Flow.md")).read_text(encoding="utf-8")
NATIVE = (ROOT / (WIN + "Windows Native API & System Calls.md")).read_text(encoding="utf-8")
THREADS = (ROOT / (WIN + "Windows Threads APCs & TLS.md")).read_text(encoding="utf-8")


def addr(s):
    return int(s.replace("`", ""), 16)


# ---- !address -summary ------------------------------------------------------------------------
rows = re.findall(r"^(MEM_\w+)\s+(\d+)\s+0`([0-9a-f]+) \(\s*([\d.]+) MB\)\s+([\d.]+)%", TEXT, re.M)
SIZES = {t: int(h, 16) for t, _, h, _, _ in rows}
TOTAL = sum(SIZES.values())
for t, _, h, mb, pct in rows:
    assert f"{int(h, 16) / 1048576:.3f}" == mb and f"{100 * int(h, 16) / TOTAL:.2f}" == pct, t
PRIVATE_PCT = 100 * SIZES["MEM_PRIVATE"] / TOTAL
assert PRIVATE_PCT < 6

# ---- the page-table walk ---------------------------------------------------------------------------
PTE_BLOCKS = re.findall(r"\.process /p /r (\w+)\n(?:.*\n){3}0: kd> !pte (\S+)\n\s+VA (\w+)\n"
                        r"PXE at (\w+)\s+PPE at (\w+)\s+PDE at (\w+)\s+PTE at (\w+)\n"
                        r"contains (\w+)\s+contains (\w+)\s+contains (\w+)\s+contains (\w+)\n"
                        r"pfn (\w+)\s+(\S+)\s+pfn (\w+)\s+(\S+)\s+pfn (\w+)\s+(\S+)\s+pfn (\w+)\s+(\S+)", TEXT)
assert len(PTE_BLOCKS) == 2
VA = addr(PTE_BLOCKS[0][1])
assert int(PTE_BLOCKS[0][2], 16) == VA


def walk(va, pxe_at):
    idx = (pxe_at >> 39) & 0x1FF
    pte_base = 0xFFFF000000000000 | idx << 39
    pde_base = pte_base | idx << 30
    ppe_base = pde_base | idx << 21
    pxe_base = ppe_base | idx << 12
    v = va & 0xFFFFFFFFFFFF
    return (pxe_base + ((v >> 39) & 0x1FF) * 8, ppe_base + ((v >> 30) & 0x3FFFF) * 8,
            pde_base + ((v >> 21) & 0x7FFFFFF) * 8, pte_base + ((v >> 12) & 0xFFFFFFFFF) * 8), idx


def attrs(c):
    s = list("-" * 11)
    if c & 0x40:
        s[3] = "D"
    if c & 0x20:
        s[4] = "A"
    if c & 0x4:
        s[7] = "U"
    s[8] = "W" if c & 0x2 else "R"
    s[9] = "-" if c >> 63 else "E"
    if c & 1:
        s[10] = "V"
    return "".join(s)


PROCS = []
for b in PTE_BLOCKS:
    at = [int(x, 16) for x in b[3:7]]
    exp, IDX = walk(VA, at[0])
    assert tuple(at) == exp
    contains = [int(x, 16) for x in b[7:11]]
    printed = list(zip(b[11::2], b[12::2]))
    for c, (pfn, a) in zip(contains, printed):
        assert f"{(c >> 12) & 0xFFFFFFFFF:x}" == pfn and attrs(c) == a
    PROCS.append((int(b[0], 16), [(c >> 12) & 0xFFFFFFFFF for c in contains], printed[3][1]))
assert PTE_BLOCKS[0][3:7] == PTE_BLOCKS[1][3:7]                          # same self-map addresses
(EP1, PF1, A1), (EP2, PF2, A2) = PROCS
assert all(a != b for a, b in zip(PF1[:3], PF2[:3])) and PF1[3] == PF2[3]  # own tables, one frame
SHARED_PFN = PF1[3]
assert A1 == "----A--UREV"
assert all(p >> 8 == PF[0] >> 8 for PF in (PF1, PF2) for p in PF[:3])   # suffix abbreviation is exact
m2 = re.search(r"^PROCESS ([0-9a-f]+)\n.*Cid: 1e9c", LOADER, re.M)
assert int(m2[1], 16) == EP1
nt_lo, nt_hi = (addr(x) for x in re.search(r"^(\S+) (\S+)\s+ntdll\s", NATIVE, re.M).groups())
assert nt_lo <= VA < nt_hi

# ---- the named section and its views -------------------------------------------------------------
sec = TEXT[TEXT.index(r"!object \Sessions"):]
obj = int(re.search(r"Object: ([0-9a-f]+)", sec)[1], 16)
assert int(re.search(r"ObjectHeader: ([0-9a-f]+)", sec)[1], 16) == obj - 0x30
HC, PC = (int(x) for x in re.search(r"HandleCount: (\d+)\s+PointerCount: (\d+)", sec).groups())
assert HC == 2 and PC == HC * 32768 + 2

ADDR = re.findall(r"!address (\S+)\n\nUsage:\s+(.*)\nBase Address:\s+(\S+)\nEnd Address:\s+(\S+)\nRegion Size:\s+(\S+).*\n"
                  r"State:.*\nProtect:\s+(\w+)\s+(\w+)\nType:\s+(\w+)\s+(\w+)\nAllocation Base:\s+(\S+)\n"
                  r"Allocation Protect:\s+(\w+)\s+(\w+)", TEXT)
assert len(ADDR) == 4
(mv1, mv2, cw1, cw2) = ADDR
for v in (mv1, mv2):
    assert v[7:9] == ("00040000", "MEM_MAPPED") and addr(v[4]) == 0x10000 and v[5:7] == ("00000004", "PAGE_READWRITE")
    assert addr(v[3]) - addr(v[2]) == 0x10000
VIEW1, VIEW2 = addr(mv1[2]), addr(mv2[2])
assert VIEW1 != VIEW2

BASE = addr(re.search(r"^\s+([0-9a-f]{12}) [0-9a-f]{8} .*ledgerview\.exe$", LOADER, re.M)[1])
DATA = BASE + 0x2C000
tls_index = addr(re.search(r"(\S+) ledgerview!_tls_index", THREADS)[1])
assert DATA <= tls_index < DATA + 0x1000
for v in (cw1, cw2):
    assert addr(v[2]) == DATA and v[7:9] == ("01000000", "MEM_IMAGE") and addr(v[9]) == BASE
    assert v[10:12] == ("00000080", "PAGE_EXECUTE_WRITECOPY")
assert cw1[6] == "PAGE_READWRITE" and cw2[6] == "PAGE_WRITECOPY"
assert "0xC0000243" in TEXT and "(1224)" in TEXT

# ---- geometry ------------------------------------------------------------------------
LX, CX, RX = 40, 285, 480
BW, CW_, BH = 200, 150, 66
ROWS = [150, 270, 390]


def tick(a):
    s = f"{a:x}"
    return s[:-8] + "`" + s[-8:] if len(s) > 8 else s


CSS = """
    .box     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .box-q   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .box-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.10; stroke: $ACC; stroke-width: 1.25; }
    .hit     { fill: transparent; }
    .col     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .colq    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .rowl    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .t1      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .t1-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .t2      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .t3      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .ln      { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.8; stroke-width: 1; fill: none; }
    .ln-a    { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .arw     { fill: var(--c2r-muted, #9BA3AF); }
    .arw-a   { fill: $ACC; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Two ledgerview.exe processes, one physical code page, one section object, and a copy-on-write split"
DESC = ("Two ledgerview.exe processes on WS-014, PID 0x1e9c and PID 0x2310, side by side, with what backs each region "
        f"between them. The ntdll code page at 0x{VA:x} is at the same address in both. Each process's own page tables "
        f"have different frames at every upper level, {PF1[0]:x}, {PF1[1]:x} and {PF1[2]:x} in the first and {PF2[0]:x}, "
        f"{PF2[1]:x} and {PF2[2]:x} in the second, and both end at physical frame pfn {SHARED_PFN:x}, read-only and "
        f"executable. The 64 KB view of the named section LedgerViewRecent is at 0x{VIEW1:x} in the first process and "
        f"0x{VIEW2:x} in the second; both lead to one pagefile-backed section object with handle count {HC}. The "
        f"ledgerview.exe .data page at 0x{DATA:x} is PAGE_WRITECOPY in the second process, still sharing the image "
        "section's page, and PAGE_READWRITE in the first, which wrote to it and received its own private copy.")


def box(d, x, y, w, cls, lines, key=None):
    y0 = y - BH / 2
    if key:
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="{x}" y="{y0}" width="{w}" height="{BH}"/>', 4)
    d.add(f'<rect class="{cls}" x="{x + .5}" y="{y0 + .5}" width="{w - 1}" height="{BH}" rx="3"/>', 4)
    for i, (txt, tcls, mono) in enumerate(lines):
        d.add(f'<text class="{tcls}{" mono" if mono else ""}" x="{x + 10}" y="{y0 + 20 + 16 * i}">{esc(txt)}</text>', 4)
    if key:
        d.add('</g>')


def link(d, x0, y0, x1, y1, hot):
    cls = "ln-a" if hot else "ln"
    mx = (x0 + x1) / 2
    d.add(f'<path class="{cls}" d="M{x0} {y0} C{mx} {y0}, {mx} {y1}, {x1 + (6 if x1 < x0 else -6)} {y1}"/>')
    tip = -6 if x1 > x0 else 6
    d.add(f'<path class="{"arw-a" if hot else "arw"}" d="M{x1} {y1} l{tip} -3.5 v7 z"/>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">One page, two windows '
          '<tspan class="sub" dx="8">two ledgerview.exe processes on WS-014</tspan></text>')
    d.add(f'<text class="col" x="{LX}" y="{ROWS[0] - BH / 2 - 26}">ledgerview.exe · PID 1e9c</text>')
    d.add(f'<text class="col" x="{CX}" y="{ROWS[0] - BH / 2 - 26}">what backs it</text>')
    d.add(f'<text class="col" x="{RX}" y="{ROWS[0] - BH / 2 - 26}">ledgerview.exe · PID 2310</text>')

    # row 1: ntdll code page -> one physical frame
    y = ROWS[0]
    box(d, LX, y, BW, "box", [(tick(VA), "t1", True), ("ntdll code · MEM_IMAGE", "t2", False),
                              (f"tables {PF1[0]:x} → {PF1[1] & 0xff:x} → {PF1[2] & 0xff:x}", "t3", True)])
    box(d, RX, y, BW, "box", [(tick(VA), "t1", True), ("same address, own tables", "t2", False),
                              (f"tables {PF2[0]:x} → {PF2[1] & 0xff:x} → {PF2[2] & 0xff:x}", "t3", True)])
    box(d, CX, y, CW_, "box-a", [(f"pfn {SHARED_PFN:x}", "t1-a", True), ("one physical page", "t2", False),
                                 (A1 + "  r-x", "t3", True)], key="pfn")
    link(d, LX + BW, y, CX, y, True)
    link(d, RX, y, CX + CW_, y, True)

    # row 2: named section views -> one section object
    y = ROWS[1]
    box(d, LX, y, BW, "box", [(tick(VIEW1), "t1", True), ("MEM_MAPPED · rw · 64 KB", "t2", False),
                              ("view of LedgerViewRecent", "t3", False)])
    box(d, RX, y, BW, "box", [(tick(VIEW2), "t1", True), ("MEM_MAPPED · rw · 64 KB", "t2", False),
                              ("different address, same memory", "t3", False)])
    box(d, CX, y, CW_, "box", [("Section object", "t1", False), ("LedgerViewRecent", "t2", True),
                               (f"pagefile · {HC} handles", "t3", False)], key="sec")
    link(d, LX + BW, y, CX, y, False)
    link(d, RX, y, CX + CW_, y, False)

    # row 3: copy-on-write split
    y = ROWS[2]
    box(d, LX, y, BW, "box", [(tick(DATA), "t1", True), (".data · PAGE_READWRITE", "t2", False),
                              ("wrote: now a private copy", "t3", False)])
    box(d, RX, y, BW, "box", [(tick(DATA), "t1", True), (".data · PAGE_WRITECOPY", "t2", False),
                              ("untouched: still shared", "t3", False)])
    box(d, CX, y, CW_, "box", [("Image section page", "t1", False), ("ledgerview.exe .data", "t2", False),
                               ("shared until written", "t3", False)], key="img")
    py = y + BH + 14
    box(d, CX, py, CW_, "box-q", [("Private page", "t1", False), ("copied on first write", "t2", False),
                                  ("PID 1e9c only", "t3", False)], key="cow")
    link(d, RX, y, CX + CW_, y, False)
    link(d, LX + BW, y, CX, py, False)

    ry = py + BH / 2 + 46
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Two sets of page tables, one physical page. </tspan>'
          'Sharing holds until a write: then copy-on-write</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">gives the writer a private page, and only that process\'s page table moves.</text>')
    return ry + 20


CARDS = {
    "pfn": (f"pfn {SHARED_PFN:x}", "ntdll code page", [
        ("reached from", "both processes' PTEs", f"at VA 0x{VA:x}", True),
        ("upper levels", "differ per process", "each has its own page tables", False),
        ("attributes", A1, "user, read-only, executable", False)]),
    "sec": ("Section object", "LedgerViewRecent", [
        ("backed by", "the pagefile", "SEC_COMMIT", False),
        ("handles", f"{HC}", f"pointer count {PC}", False),
        ("views", "two addresses", "store offsets, not pointers", True)]),
    "img": ("Image section page", f".data at 0x{DATA:x}", [
        ("PID 2310", "PAGE_WRITECOPY", "still the shared page", True),
        ("allocated as", "PAGE_EXECUTE_WRITECOPY", "the whole image view", False),
        ("holds", "_tls_index", "from the threads note", False)]),
    "cow": ("Private copy", "PID 1e9c", [
        ("made by", "the memory manager", "on the first write fault", True),
        ("now", "PAGE_READWRITE", "still MEM_IMAGE in !address", False),
        ("also why", "a debugger's int 3", "affects one process only", False)]),
}
NOTCH = {"pfn": CX + CW_ / 2, "sec": CX + CW_ / 2 - 30, "img": CX + CW_ / 2 + 30, "cow": CX + CW_ / 2 - 60}


def static():
    d = Doc(SLUG, "svm-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "svm-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a box in the middle column, or Tab to it, to see what it is.")
    drawer(d, ct, ch, CARDS, {k: round(v) for k, v in NOTCH.items()})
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
                 emphasis="the single physical frame both processes' page tables reach",
                 resting="three rows: shared code page, shared section, copy-on-write split (static asset)",
                 a11y={"static": {"title_id": "svm-s-title", "desc_id": "svm-s-desc"},
                       "interactive": {"title_id": "svm-i-title", "desc_id": "svm-i-desc",
                                       "fields": "the physical page, the section, the image page and the private copy"}},
                 facts={"source": "the note's !address -summary, !pte, !object and !address output; the loader, native API "
                                  "and threads notes for the EPROCESS, image base, ntdll range and _tls_index",
                        "model": "x64 4-level paging with a per-boot self-map index; section objects and views; copy-on-write",
                        "omitted": "address-space geometry (regions are not drawn to address scale); other mapped regions",
                        "verified": ("The generator recomputes the summary sizes and percentages, rebuilds all four page-table "
                                     "entry addresses from the self-map index, decodes every PTE into pfn and attributes, "
                                     "asserts differing upper levels and one shared final pfn, and checks the section counts, "
                                     "both views and the copy-on-write page against the other notes.")})
    for f in out:
        print("wrote", f.relative_to(ROOT))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""pe-import-binding — one import descriptor, its name table, and its IAT before and after loading.

Used in OS Internals/Windows/Windows Imports IAT & API Sets.md ("The Import Directory on
Disk"). Writes, next to this file:
    pe-import-binding.svg              static (embedded in the note)
    pe-import-binding.interactive.svg  interactive (the website)
    pe-import-binding.yaml             sidecar

Every value drawn is parsed from the note's own dumpbin and WinDbg output. The generator
asserts that the descriptor's OriginalFirstThunk and FirstThunk equal dumpbin's Import
Name Table and Import Address Table addresses minus the preferred base; that the Import
Directory size is 20 bytes per DLL plus a terminator and the IAT directory size is 8 bytes
per slot including each block's terminator; that each block's tables start where the
previous block's end; that every IMAGE_IMPORT_BY_NAME record starts where the DLL name or
previous record (2-byte hint + name + NUL, padded to even) ends; that every resolved IAT
pointer lies inside the module its symbol names in the `lm` listing; that the KERNEL32
block's HeapAlloc slot lands in ntdll as dumpbin's forwarder line says; and that the module
bases match the !peb list in Windows Loader & Process Creation Flow.

    python3 assets/os-internals/pe-import-binding.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "pe-import-binding"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Windows/Windows Imports IAT & API Sets.md"
NOTE2 = "OS Internals/Windows/Windows Loader & Process Creation Flow.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
TEXT2 = (HERE.parents[1] / NOTE2).read_text(encoding="utf-8")
PREFERRED = 0x140000000


def addr(s):
    return int(s.replace("`", ""), 16)


def align2(x):
    return x + (x & 1)


# ---- data directories ------------------------------------------------------------------
DIRS = {name: (int(rva, 16), int(size, 16)) for rva, size, name in
        re.findall(r"^\s+([0-9A-F]+) \[\s+([0-9A-F]+)\] RVA \[size\] of (.+)$", TEXT, re.M | re.I)}
IMP_DIR, IMP_SZ = DIRS["Import Directory"]
IAT_DIR, IAT_SZ = DIRS["Import Address Table Directory"]
assert DIRS["Bound Import Directory"] == (0, 0)
assert DIRS["Delay Import Directory"][1] == 32 * 2          # one IMAGE_DELAYLOAD_DESCRIPTOR + terminator

# ---- dumpbin /imports ------------------------------------------------------------------
imp = TEXT[TEXT.index("Section contains the following imports:"):TEXT.index("```", TEXT.index("Section contains the following imports:"))]
BLOCKS = []
for m in re.finditer(r"^    (\S+\.dll)\n\s+([0-9A-F]+) Import Address Table\n\s+([0-9A-F]+) Import Name Table\n"
                     r"(?:.*\n){2}\n((?:\s+[0-9A-F]+ \w+\n?)+)", imp, re.M):
    names = re.findall(r"^\s+([0-9A-F]+) (\w+)$", m[4], re.M)
    BLOCKS.append((m[1], int(m[2], 16) - PREFERRED, int(m[3], 16) - PREFERRED, names))
assert [b[0] for b in BLOCKS] == ["KERNEL32.dll", "api-ms-win-core-synch-l1-2-0.dll", "VERSION.dll"]
assert [len(b[3]) for b in BLOCKS] == [3, 2, 3]
assert IMP_SZ == 20 * (len(BLOCKS) + 1)
assert IAT_SZ == 8 * sum(len(b[3]) + 1 for b in BLOCKS)
assert BLOCKS[0][1] == IAT_DIR
for prev, cur in zip(BLOCKS, BLOCKS[1:]):
    assert cur[1] == prev[1] + 8 * (len(prev[3]) + 1)      # IAT blocks are contiguous
    assert cur[2] == prev[2] + 8 * (len(prev[3]) + 1)      # so are the INT blocks
K32 = BLOCKS[0]
NAMES = [n for _, n in K32[3]]

# ---- the descriptor in memory ------------------------------------------------------------
dd = re.search(r"dd ledgerview\+0x([0-9a-f]+) L5\n([0-9a-f]{8}`[0-9a-f]{8})\s+((?:[0-9a-f]{8} ?){5})", TEXT)
assert int(dd[1], 16) == IMP_DIR
DESC = [int(x, 16) for x in dd[3].split()]
OFT, TDS, FWD, NAME_RVA, FT = DESC
assert (OFT, FT) == (K32[2], K32[1]) and TDS == 0 and FWD == 0
da = re.search(r"da ledgerview\+0x([0-9a-f]+)\n\S+\s+\"([^\"]+)\"", TEXT)
assert int(da[1], 16) == NAME_RVA and da[2] == "KERNEL32.dll"

# ---- the import name table ---------------------------------------------------------------
dq = re.search(r"dq ledgerview\+0x([0-9a-f]+) L4\n\S+\s+(\S+) (\S+)\n\S+\s+(\S+) (\S+)", TEXT)
assert int(dq[1], 16) == OFT
INT = [addr(x) for x in dq.groups()[1:]]
assert INT[3] == 0
nxt = align2(NAME_RVA + len("KERNEL32.dll") + 1)
for rva, name in zip(INT, NAMES):
    assert rva == nxt, (hex(rva), hex(nxt))
    nxt = align2(rva + 2 + len(name) + 1)

# ---- the bound IAT -------------------------------------------------------------------------
dps = re.search(r"dps ledgerview\+0x22000 L0n11\n((?:.*\n){11})", TEXT)[1]
SLOTS = [(addr(a), addr(v), (s or "").strip()) for a, v, s in
         re.findall(r"^([0-9a-f]{8}`[0-9a-f]{8})\s+([0-9a-f]{8}`[0-9a-f]{8})(.*)$", dps, re.M)]
assert len(SLOTS) == 11
LM = {name: (addr(s), addr(e)) for s, e, name in
      re.findall(r"^([0-9a-f]{8}`[0-9a-f]{8}) ([0-9a-f]{8}`[0-9a-f]{8})\s+(\w+)", TEXT, re.M)}
BASE = LM["ledgerview"][0]
assert SLOTS[0][0] == BASE + IAT_DIR
for a, v, s in SLOTS:
    if v == 0:
        continue
    mod = s.split("!")[0]
    lo, hi = LM[{"KERNEL32": "KERNEL32", "KERNELBASE": "KERNELBASE", "VERSION": "VERSION", "ntdll": "ntdll"}[mod]]
    assert lo <= v < hi, s
assert [v == 0 for _, v, _ in SLOTS] == [False] * 3 + [True] + [False] * 2 + [True] + [False] * 3 + [True]
assert SLOTS[2][2] == "ntdll!RtlAllocateHeap" and "HeapAlloc (forwarded to NTDLL.RtlAllocateHeap)" in TEXT
assert all(s.startswith("KERNELBASE!") for _, _, s in SLOTS[4:6])
assert re.search(r"35C HeapAlloc", TEXT) and re.search(r"\b364\s+HeapAlloc", TEXT)

# ---- agreement with the loader note's !peb list -------------------------------------------
peb_mods = dict((p.rsplit("\\", 1)[1].lower(), int(b, 16)) for b, p in
                re.findall(r"^\s+([0-9a-f]{12}) [0-9a-f]{8} \w{3} \d{2} [\d:]{8} \d{4} (.+)$", TEXT2, re.M))
for name, key in [("ledgerview", "ledgerview.exe"), ("ntdll", "ntdll.dll"), ("KERNEL32", "kernel32.dll"),
                  ("KERNELBASE", "kernelbase.dll"), ("VERSION", "version.dll")]:
    assert LM[name][0] == peb_mods[key], name

# ---- the hook example and the delay-load code ----------------------------------------------
hooked = addr(re.search(r"dps ledgerview\+0x22000 L3\n\S+\s+(\S+)\n", TEXT)[1])
ab, ae = (addr(x) for x in re.search(r"Base Address:\s+(\S+)\nEnd Address:\s+(\S+)", TEXT).groups())
assert ab <= hooked < ae and all(not (lo <= hooked < hi) for lo, hi in LM.values())
assert 0xC06D007E & 0xFFFF == 126 and 0xC06D007F & 0xFFFF == 127 and (0xC06D007E >> 16) & 0xFF == ord("m")

# ---- geometry ------------------------------------------------------------------------
CW, RH = 30, 30
X0 = 60
DY = 104
FIELDS = [("oft", "OriginalFirstThunk", f"0x{OFT:x}", "the INT"),
          ("tds", "TimeDateStamp", f"{TDS}", "not bound"),
          ("fwd", "ForwarderChain", f"{FWD}", "not bound"),
          ("name", "Name", f"0x{NAME_RVA:x}", '"KERNEL32.dll"'),
          ("ft", "FirstThunk", f"0x{FT:x}", "the IAT")]
DESC_BYTES = b"".join(v.to_bytes(4, "little") for v in DESC)
TY = 226                      # table headers
RT = 270                      # first table row
TR = 26
IX, IW = 40, 170              # import name table
DX, DW = 250, 80              # IAT on disk
MX, MW = 370, 310             # IAT after loading

CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-q   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .fld     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .top-a   { stroke: $ACC; stroke-width: 2; }
    .hit     { fill: transparent; }
    .bx      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .bx-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .fn      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; font-weight: 600; }
    .fn-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .fv      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .fv-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .fq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .sn      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .sq      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .cap     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .tv      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .tv-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .tn      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .ln      { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.8; stroke-width: 1; fill: none; }
    .ln-a    { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .arw     { fill: var(--c2r-muted, #9BA3AF); }
    .arw-a   { fill: $ACC; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "One import descriptor, its Import Name Table, and its IAT on disk and after loading"
DESC_TEXT = ("The KERNEL32.dll import descriptor of ledgerview.exe at RVA 0x29590, drawn as its 20 bytes: five "
             f"little-endian 32-bit fields. OriginalFirstThunk 0x{OFT:x} leads to the Import Name Table; TimeDateStamp "
             f"and ForwarderChain are 0 because the image is not bound; Name 0x{NAME_RVA:x} points at the string "
             f"KERNEL32.dll; FirstThunk 0x{FT:x} leads to the Import Address Table. The Import Name Table holds "
             f"0x{INT[0]:x}, 0x{INT[1]:x} and 0x{INT[2]:x}, the records naming CreateFileW, GetModuleHandleW and "
             "HeapAlloc, then a zero. On disk the IAT holds the same three values. After the loader binds it, the "
             f"IAT holds 0x{SLOTS[0][1]:x} KERNEL32!CreateFileW, 0x{SLOTS[1][1]:x} KERNEL32!GetModuleHandleW and "
             f"0x{SLOTS[2][1]:x} ntdll!RtlAllocateHeap. The third slot is in ntdll because KERNEL32 forwards HeapAlloc "
             "to NTDLL.RtlAllocateHeap. The Import Name Table is never overwritten, so the names survive.")


def tick(a):
    s = f"{a:x}"
    return s[:-8] + "`" + s[-8:] if len(s) > 8 else s


def drawing(d):
    d.add('<text class="title" x="40" y="42">Names on disk, addresses in memory '
          '<tspan class="sub" dx="8">ledgerview.exe · the KERNEL32.dll import</tspan></text>')
    d.add(f'<text class="sn" x="{X0}" y="{DY - 34}">IMAGE_IMPORT_DESCRIPTOR, 20 bytes</text>')
    d.add(f'<text class="sq mono" x="{X0 + 20 * CW}" y="{DY - 34}" text-anchor="end">RVA 0x{IMP_DIR:x}</text>')
    for f, (key, name, val, sub) in enumerate(FIELDS):
        fx = X0 + f * 4 * CW
        hot = key == "ft"
        if key in ("oft", "ft"):
            d.add(f'<g id="{d.p}f-{key}">')
            d.add(f'<rect class="hit" x="{fx}" y="{DY - 20}" width="{4 * CW}" height="{RH + 74}"/>', 4)
        d.add(f'<text class="off mono" x="{fx + 2}" y="{DY - 8}">+{f * 4:02x}</text>', 4)
        for b in range(4):
            bx = fx + b * CW
            d.add(f'<rect class="{"cell-a" if hot else "cell"}" x="{bx + .5}" y="{DY + .5}" width="{CW - 1}" height="{RH}"/>', 4)
            d.add(f'<text class="{"bx-a" if hot else "bx"} mono" x="{bx + CW / 2}" y="{DY + 20}" '
                  f'text-anchor="middle">{DESC_BYTES[f * 4 + b]:02x}</text>', 4)
        d.add(f'<rect class="fld" x="{fx + .5}" y="{DY + .5}" width="{4 * CW - 1}" height="{RH}"/>', 4)
        if hot:
            d.add(f'<line class="top-a" x1="{fx + .5}" y1="{DY + 1}" x2="{fx + 4 * CW - .5}" y2="{DY + 1}"/>', 4)
        cx = fx + 2 * CW
        d.add(f'<text class="{"fn-a" if hot else "fn"}" x="{cx}" y="{DY + RH + 18}" text-anchor="middle">{esc(name)}</text>', 4)
        d.add(f'<text class="{"fv-a" if hot else "fv"} mono" x="{cx}" y="{DY + RH + 33}" text-anchor="middle">{esc(val)}</text>', 4)
        d.add(f'<text class="fq" x="{cx}" y="{DY + RH + 47}" text-anchor="middle">{esc(sub)}</text>', 4)
        if key in ("oft", "ft"):
            d.add('</g>')

    # descriptor fields -> the two tables
    oft_x, ft_x = X0 + 2 * CW, X0 + 4 * 4 * CW + 2 * CW
    y0, y1 = DY + RH + 56, TY - 18
    d.add(f'<line class="ln" x1="{oft_x}" y1="{y0}" x2="{oft_x}" y2="{y1 - 5}"/>')
    d.add(f'<path class="arw" d="M{oft_x} {y1} l-3.5 -6 h7 z"/>')
    d.add(f'<line class="ln-a" x1="{ft_x}" y1="{y0}" x2="{ft_x}" y2="{y1 - 5}"/>')
    d.add(f'<path class="arw-a" d="M{ft_x} {y1} l-3.5 -6 h7 z"/>')

    # import name table
    d.add(f'<g id="{d.p}f-int">')
    d.add(f'<rect class="hit" x="{IX}" y="{TY - 14}" width="{IW}" height="{RT - TY + 4 * TR + 20}"/>', 4)
    d.add(f'<text class="sn" x="{IX}" y="{TY}">Import Name Table</text>', 4)
    d.add(f'<text class="sq mono" x="{IX}" y="{TY + 15}">RVA 0x{OFT:x}</text>', 4)
    d.add(f'<text class="cap" x="{IX + 8}" y="{RT - 8}">record RVA · name</text>', 4)
    for i in range(4):
        y = RT + i * TR
        d.add(f'<rect class="row" x="{IX + .5}" y="{y + .5}" width="{IW - 1}" height="{TR}"/>', 4)
        if INT[i]:
            d.add(f'<text class="tv mono" x="{IX + 8}" y="{y + 17}">{INT[i]:x}</text>', 4)
            d.add(f'<text class="tn" x="{IX + 60}" y="{y + 17}">{esc(NAMES[i])}</text>', 4)
        else:
            d.add(f'<text class="tv-q mono" x="{IX + 8}" y="{y + 17}">0</text>', 4)
    d.add('</g>')

    # IAT: on disk, and after loading
    d.add(f'<g id="{d.p}f-iat">')
    d.add(f'<rect class="hit" x="{DX}" y="{TY - 14}" width="{MX + MW - DX}" height="{RT - TY + 4 * TR + 20}"/>', 4)
    d.add(f'<text class="sn" x="{DX}" y="{TY}">Import Address Table</text>', 4)
    d.add(f'<text class="sq mono" x="{DX}" y="{TY + 15}">RVA 0x{FT:x} · in memory 0x{SLOTS[0][0]:x}</text>', 4)
    d.add(f'<text class="cap" x="{DX + 8}" y="{RT - 8}">on disk</text>', 4)
    d.add(f'<text class="cap" x="{MX + 8}" y="{RT - 8}">after the loader writes it</text>', 4)
    d.add(f'<line class="top-a" x1="{MX + .5}" y1="{RT + 1}" x2="{MX + MW - .5}" y2="{RT + 1}"/>', 4)
    for i in range(4):
        y = RT + i * TR
        d.add(f'<rect class="row-q" x="{DX + .5}" y="{y + .5}" width="{DW - 1}" height="{TR}"/>', 4)
        d.add(f'<text class="tv-q mono" x="{DX + 8}" y="{y + 17}">{INT[i]:x}</text>', 4)
        d.add(f'<rect class="row" x="{MX + .5}" y="{y + .5}" width="{MW - 1}" height="{TR}"/>', 4)
        v, s = SLOTS[i][1], SLOTS[i][2]
        d.add(f'<text class="{"tv" if v else "tv-q"} mono" x="{MX + 8}" y="{y + 17}">'
              f'{esc(tick(v) + "  " + s) if v else "0"}</text>', 4)
        if v:
            ax0, ax1 = DX + DW + 4, MX - 4
            d.add(f'<line class="ln-a" x1="{ax0}" y1="{y + TR / 2}" x2="{ax1 - 5}" y2="{y + TR / 2}"/>', 4)
            d.add(f'<path class="arw-a" d="M{ax1} {y + TR / 2} l-6 -3.5 v7 z"/>', 4)
    d.add('</g>')

    ry = RT + 4 * TR + 40
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Same values on disk; the loader rewrites only the IAT. </tspan>'
          'Slot three lands in ntdll,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">not KERNEL32, because KERNEL32 forwards HeapAlloc to NTDLL.RtlAllocateHeap.</text>')
    return ry + 20


CARDS = {
    "oft": ("OriginalFirstThunk", f"0x{OFT:x}", [
        ("points to", "Import Name Table", "one 64-bit entry per function", True),
        ("entries", "RVA of hint + name", "top bit set would mean by ordinal", False),
        ("after load", "unchanged", "keeps the names", False)]),
    "ft": ("FirstThunk", f"0x{FT:x}", [
        ("points to", "Import Address Table", "the slots calls go through", True),
        ("on disk", "same values as the INT", "names, not addresses", False),
        ("protection", "read-only .rdata", "unprotected only while binding", False)]),
    "int": ("Import Name Table", f"RVA 0x{OFT:x}", [
        ("record", "2-byte hint + name + NUL", "padded to an even address", False),
        ("hint", "35C for HeapAlloc", "KERNEL32 says 364: still resolves", True),
        ("ends", "with a zero entry", "one table per imported DLL", False)]),
    "iat": ("Import Address Table", f"0x{SLOTS[0][0]:x}", [
        ("slot 1", tick(SLOTS[0][1]), "KERNEL32!CreateFileW", False),
        ("slot 3", tick(SLOTS[2][1]), "ntdll!RtlAllocateHeap: a forwarder", True),
        ("whole IAT", f"0x{IAT_SZ:x} bytes", "11 slots across 3 DLLs", False)]),
}
NOTCH = {"oft": X0 + 2 * CW, "ft": X0 + 18 * CW, "int": IX + IW / 2, "iat": (DX + MX + MW) / 2}


def static():
    d = Doc(SLUG, "pib-s-", W, 10, TITLE, DESC_TEXT, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "pib-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC_TEXT, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field or a table, or Tab to it, to see what it holds.")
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
                 emphasis="FirstThunk and the IAT the loader rewrites, against the untouched name table",
                 resting="the 20-byte descriptor, the name table and both states of the IAT (static asset)",
                 a11y={"static": {"title_id": "pib-s-title", "desc_id": "pib-s-desc"},
                       "interactive": {"title_id": "pib-i-title", "desc_id": "pib-i-desc",
                                       "fields": "OriginalFirstThunk, FirstThunk, the INT and the IAT, keyboard focusable"}},
                 facts={"source": "the note's dumpbin /headers, dumpbin /imports, dumpbin /exports, dd, da, dq, dps, lm and "
                                  "!address output, and the !peb module list of Windows Loader & Process Creation Flow",
                        "model": "IMAGE_IMPORT_DESCRIPTOR (5 x uint32), 64-bit thunks, IMAGE_IMPORT_BY_NAME (hint + name)",
                        "omitted": "the api-ms-win-core-synch and VERSION blocks (in the note's dps output); hint values",
                        "verified": ("The generator asserts the descriptor matches dumpbin's INT/IAT addresses, the directory "
                                     "sizes match the DLL and slot counts, the blocks are contiguous, each name record starts "
                                     "where the previous string ends, every bound pointer lies in its module's lm range, the "
                                     "HeapAlloc slot lands in ntdll per the forwarder line, and the module bases equal the "
                                     "loader note's !peb list.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

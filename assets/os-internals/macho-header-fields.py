#!/usr/bin/env python3
"""macho-header-fields — the 32-byte mach_header_64 as xxd prints it, each field bracketed and decoded.

Used in OS Internals/macOS/macOS Binaries and Logging.md ("Read the Mach-O Map"). Writes,
next to this file:
    macho-header-fields.svg              static (embedded in the note)
    macho-header-fields.interactive.svg  interactive (the website)
    macho-header-fields.yaml             sidecar

The otool header row and the xxd dump are both parsed from the note. The generator packs
the otool values into the on-disk structure itself — eight little-endian 32-bit fields,
with otool's `caps` column restored to the top byte of cpusubtype — re-renders that
structure in xxd's exact format, and asserts it matches the dump the note prints byte for
byte. It then decodes each field from the constants in <mach-o/loader.h> and
<mach/machine.h>: MH_MAGIC_64, CPU_ARCH_ABI64 | CPU_TYPE_ARM, CPU_SUBTYPE_ARM64E with the
pointer-authentication ABI bit, MH_EXECUTE, and flags 0x00200085 as exactly the four bits
NOUNDEFS, DYLDLINK, TWOLEVEL and PIE.

    python3 assets/os-internals/macho-header-fields.py
"""
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "macho-header-fields"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/macOS/macOS Binaries and Logging.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

m = re.search(r"\n 0x([0-9a-f]{8})\s+(\d+)\s+(\d+)\s+0x([0-9a-f]{2})\s+(\d+)\s+(\d+)\s+(\d+)\s+0x([0-9a-f]{8})\n", TEXT)
MAGIC, CPUTYPE, SUBTYPE, CAPS = int(m[1], 16), int(m[2]), int(m[3]), int(m[4], 16)
FILETYPE, NCMDS, SIZEOFCMDS, FLAGS = int(m[5]), int(m[6]), int(m[7]), int(m[8], 16)
DUMP = re.findall(r"^(000000[01]0: .{39}  .{16})$", TEXT, re.M)

# <mach-o/loader.h> and <mach/machine.h>
MH_MAGIC_64 = 0xFEEDFACF
CPU_ARCH_ABI64, CPU_TYPE_ARM = 0x01000000, 12
CPU_SUBTYPE_ARM64E, CPU_SUBTYPE_PTRAUTH_ABI = 2, 0x80000000
MH_EXECUTE = 2
FLAG_NAMES = {0x1: "NOUNDEFS", 0x2: "INCRLINK", 0x4: "DYLDLINK", 0x8: "BINDATLOAD", 0x80: "TWOLEVEL",
              0x200000: "PIE"}

assert MAGIC == MH_MAGIC_64
assert CPUTYPE == CPU_ARCH_ABI64 | CPU_TYPE_ARM == 0x0100000C
assert SUBTYPE == CPU_SUBTYPE_ARM64E and CAPS << 24 == CPU_SUBTYPE_PTRAUTH_ABI
assert FILETYPE == MH_EXECUTE
SET = [b for b in FLAG_NAMES if FLAGS & b]
assert sum(SET) == FLAGS and [FLAG_NAMES[b] for b in SET] == ["NOUNDEFS", "DYLDLINK", "TWOLEVEL", "PIE"]

RAW = struct.pack("<8I", MAGIC, CPUTYPE, SUBTYPE | CAPS << 24, FILETYPE, NCMDS, SIZEOFCMDS, FLAGS, 0)
assert len(RAW) == 32


def xxd_line(off, chunk):
    groups = " ".join(chunk[i:i + 2].hex() for i in range(0, 16, 2))
    text = "".join(chr(c) if 0x20 <= c < 0x7F else "." for c in chunk)
    return f"{off:08x}: {groups}  {text}"


assert DUMP == [xxd_line(0, RAW[:16]), xxd_line(16, RAW[16:])]    # the note's dump is these bytes exactly
assert "0x00200085" in TEXT and "`cffa edfe`" in TEXT

# key, name, value, meaning lines, hot
FIELDS = [
    ("magic", "magic", f"0x{MAGIC:08x}", ["MH_MAGIC_64"], True),
    ("cputype", "cputype", f"0x{CPUTYPE:08X}", ["ABI64 | ARM = ARM64"], False),
    ("subtype", "cpusubtype", f"0x{SUBTYPE | CAPS << 24:08X}", ["ARM64E + PAC ABI"], True),
    ("filetype", "filetype", f"{FILETYPE}", ["MH_EXECUTE"], False),
    ("ncmds", "ncmds", f"{NCMDS}", ["load commands"], False),
    ("sizeofcmds", "sizeofcmds", f"{SIZEOFCMDS}", ["bytes of commands"], False),
    ("flags", "flags", f"0x{FLAGS:08X}", ["NOUNDEFS DYLDLINK", "TWOLEVEL PIE"], True),
    ("reserved", "reserved", "0", ["padding to 32 bytes"], False),
]

# ---- geometry ------------------------------------------------------------------------
X0 = 84
CW = 34.5
ROWY = [96, 226]
RH = 30

CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1; }
    .fld     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .fld-a   { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .hit     { fill: transparent; }
    .bx      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; }
    .bx-a    { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .brk     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; fill: none; }
    .brk-a   { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .fn      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; font-weight: 600; }
    .fv      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .fv-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .fq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The 32-byte Mach-O header of /bin/ls (arm64e), byte by byte and field by field"
DESC = ("The mach_header_64 of the arm64e slice of /bin/ls, drawn as two rows of sixteen bytes exactly as xxd prints "
        "them. Each four-byte field is little-endian, so its bytes read right to left. cf fa ed fe is the magic "
        "0xfeedfacf, MH_MAGIC_64. 0c 00 00 01 is cputype 0x0100000C, the 64-bit ABI bit on CPU_TYPE_ARM. 02 00 00 80 is "
        "cpusubtype ARM64E, with the pointer-authentication ABI bit in the field's top byte, which otool prints "
        "separately as caps 0x80. 02 00 00 00 is filetype 2, MH_EXECUTE. 15 00 00 00 is 21 load commands and "
        "d8 07 00 00 is the 2008 bytes they occupy. 85 00 20 00 is flags 0x00200085, the four bits NOUNDEFS, "
        "DYLDLINK, TWOLEVEL and PIE. The final four bytes are reserved zeros.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">32 bytes that say what the file is '
          '<tspan class="sub" dx="8">mach_header_64 · /bin/ls arm64e · little-endian</tspan></text>')
    for r in range(2):
        y = ROWY[r]
        d.text(40, y + 20, f"{r * 16:08x}"[-4:], "off mono")
        for f in range(4):
            key, name, val, lines, hot = FIELDS[r * 4 + f]
            fx = X0 + f * 4 * CW
            d.add(f'<g id="{d.p}f-{key}">')
            d.add(f'<rect class="hit" x="{fx:.1f}" y="{y - 4}" width="{4 * CW:.1f}" height="{RH + 96}"/>', 4)
            for b in range(4):
                byte = RAW[r * 16 + f * 4 + b]
                bx = fx + b * CW
                accent = hot and (key != "subtype" or b == 3)
                d.add(f'<rect class="{"cell-a" if accent else "cell"}" x="{bx + .5:.1f}" y="{y + .5}" '
                      f'width="{CW - 1:.1f}" height="{RH}"/>', 4)
                d.add(f'<text class="{"bx-a" if accent else "bx"} mono" x="{bx + CW / 2:.1f}" y="{y + 20}" '
                      f'text-anchor="middle">{byte:02x}</text>', 4)
            d.add(f'<rect class="{"fld-a" if hot else "fld"} hl" x="{fx + .5:.1f}" y="{y + .5}" '
                  f'width="{4 * CW - 1:.1f}" height="{RH}"/>', 4)
            by = y + RH + 8
            d.add(f'<path class="{"brk-a" if hot else "brk"}" d="M{fx + 4:.1f} {by} v5 H{fx + 4 * CW - 4:.1f} v-5 '
                  f'M{fx + 2 * CW:.1f} {by + 5} v5"/>', 4)
            cx = fx + 2 * CW
            d.add(f'<text class="fn" x="{cx:.1f}" y="{by + 24}" text-anchor="middle">{esc(name)}</text>', 4)
            d.add(f'<text class="{"fv-a" if hot else "fv"} mono" x="{cx:.1f}" y="{by + 40}" '
                  f'text-anchor="middle">{esc(val)}</text>', 4)
            for i, ln in enumerate(lines):
                d.add(f'<text class="fq" x="{cx:.1f}" y="{by + 55 + 13 * i}" text-anchor="middle">{esc(ln)}</text>', 4)
            d.add('</g>')
    ry = ROWY[1] + RH + 118
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Read each field right to left: </tspan>'
          'cf fa ed fe is 0xfeedfacf, and cpusubtype\'s PAC bit</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">lands in the last byte, 80. Parse it big-endian and the file stops being Mach-O.</text>')
    return ry + 20


CARDS = {
    "magic": ("magic", f"0x{MAGIC:08x}", [
        ("on disk", "cf fa ed fe", "least-significant byte first", True),
        ("means", "MH_MAGIC_64", "a 64-bit Mach-O image", False),
        ("fat file", "starts ca fe ba be", "big-endian, before any slice", False)]),
    "cputype": ("cputype", f"{CPUTYPE} = 0x{CPUTYPE:08X}", [
        ("high bits", "0x01000000", "CPU_ARCH_ABI64", False),
        ("low bits", "12", "CPU_TYPE_ARM", False),
        ("together", "CPU_TYPE_ARM64", "what lipo calls the slice's arch", True)]),
    "subtype": ("cpusubtype", f"0x{SUBTYPE | CAPS << 24:08X}", [
        ("low bits", f"{SUBTYPE}", "CPU_SUBTYPE_ARM64E", False),
        ("top byte", f"0x{CAPS:02x}", "pointer-authentication ABI (otool: caps)", True),
        ("so", "arm64e, not arm64", "signed pointers throughout", False)]),
    "filetype": ("filetype", f"{FILETYPE}", [
        ("means", "MH_EXECUTE", "a main program, not a dylib (6) or bundle (8)", True),
        ("on disk", "02 00 00 00", "little-endian 2", False)]),
    "ncmds": ("ncmds", f"{NCMDS}", [
        ("means", f"{NCMDS} load commands", "follow the header immediately", True),
        ("on disk", "15 00 00 00", "0x15 = 21", False)]),
    "sizeofcmds": ("sizeofcmds", f"{SIZEOFCMDS} bytes", [
        ("means", "the commands' total size", f"they end at offset 32 + {SIZEOFCMDS}", True),
        ("on disk", "d8 07 00 00", f"0x07d8 = {SIZEOFCMDS}", False)]),
    "flags": ("flags", f"0x{FLAGS:08X}", [
        ("0x1 · 0x4", "NOUNDEFS · DYLDLINK", "fully resolved; dyld links it", False),
        ("0x80", "TWOLEVEL", "imports name their library", False),
        ("0x200000", "PIE", "loads at an ASLR slide", True)]),
    "reserved": ("reserved", "0", [
        ("purpose", "pads the header to 32 bytes", "load commands start 8-byte aligned", False),
        ("expect", "00 00 00 00", "non-zero is worth a second look", True)]),
}


def notch(key):
    i = [f[0] for f in FIELDS].index(key) % 4
    return round(X0 + i * 4 * CW + 2 * CW)


def static():
    d = Doc(SLUG, "mhf-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "mhf-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to decode its bytes.")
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
                 emphasis="the little-endian magic, the PAC bit in cpusubtype's top byte, and the flag bits",
                 resting="both byte rows with every field decoded (static asset)",
                 a11y={"static": {"title_id": "mhf-s-title", "desc_id": "mhf-s-desc"},
                       "interactive": {"title_id": "mhf-i-title", "desc_id": "mhf-i-desc",
                                       "fields": "the eight header fields, keyboard focusable"}},
                 facts={"source": "the note's otool -arch arm64e -h row and xxd -l 32 dump",
                        "model": "mach_header_64: eight little-endian uint32 fields (<mach-o/loader.h>)",
                        "verified": ("The generator packs the otool values into the header structure, re-renders it "
                                     "in xxd format and asserts it equals the note's dump; it asserts cputype = "
                                     "CPU_ARCH_ABI64 | CPU_TYPE_ARM, caps << 24 = CPU_SUBTYPE_PTRAUTH_ABI, and that "
                                     "flags 0x00200085 is exactly NOUNDEFS, DYLDLINK, TWOLEVEL and PIE.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

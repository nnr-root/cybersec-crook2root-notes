#!/usr/bin/env python3
"""handle-to-object — handle 0x1a4 to its table entry, the entry's packed bits, and the object header, to scale.

Used in OS Internals/Windows/Windows Handles & Object Manager.md ("From a Handle Value to
the Object"). Writes, next to this file:
    handle-to-object.svg              static (embedded in the note)
    handle-to-object.interactive.svg  interactive (the website)
    handle-to-object.yaml             sidecar

Every value drawn is parsed from the note's own debugger output. The generator asserts that
the handle index is the value shifted right two bits and the entry sits at index x 16 within
its table page; that ObjectPointerBits shifted left four and sign-extended is the object
header; that the header is 0x30 bytes before the object body; that the granted mask is
exactly the five rights GENERIC_READ maps to for a file, without FILE_WRITE_DATA; that the
header's field offsets and counts match `dt` and `!handle`; that symbolic link and
\\KnownDlls headers also sit 0x30 before their bodies; that the !handle 0 0 type counts sum
to the 134 entries `!handle` reports; and, against the other notes, that the EPROCESS,
ObjectTable and PEB are the loader note's and that the Sysmon call trace's ntdll offset is
NtOpenProcess+0x14 in the native API note's stub layout.

    python3 assets/os-internals/handle-to-object.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "handle-to-object"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
WIN = "OS Internals/Windows/"
NOTE = WIN + "Windows Handles & Object Manager.md"
TEXT = (ROOT / NOTE).read_text(encoding="utf-8")
LOADER = (ROOT / (WIN + "Windows Loader & Process Creation Flow.md")).read_text(encoding="utf-8")
NATIVE = (ROOT / (WIN + "Windows Native API & System Calls.md")).read_text(encoding="utf-8")


def addr(s):
    return int(s.replace("`", ""), 16)


def block(cmd):
    i = TEXT.index(cmd)
    return TEXT[i:TEXT.index("```", i)]


# ---- the handle and its entry -------------------------------------------------------------
summary = block("!handle 0 0")
TOTAL = int(re.search(r"^(\d+) Handles$", summary, re.M)[1])
assert TOTAL == sum(int(n) for n in re.findall(r"^\S[^\n]*?\t(\d+)$", summary, re.M)) == 134

kd = block("!handle 1a4 3 1e9c")
EPROC = int(re.search(r"PROCESS ([0-9a-f]+)", kd)[1], 16)
OBJTAB = int(re.search(r"ObjectTable: ([0-9a-f]+)", kd)[1], 16)
assert re.search(r"Cid: 1e9c\s+Peb: a3c95f6000", kd) and f"with {TOTAL} entries in use" in kd
m2 = re.search(r"PROCESS ([0-9a-f]+)\n.*Cid: 1e9c\s+Peb: (a3c95f6000).*\n.*ObjectTable: ([0-9a-f]+)\s+HandleCount:\s+(\d+)", LOADER)
assert int(m2[1], 16) == EPROC and int(m2[3], 16) == OBJTAB and int(m2[4]) == 27

h = re.search(r"^(\w{4}): Object: ([0-9a-f]+)\s+GrantedAccess: ([0-9a-f]+) Entry: ([0-9a-f]+)", kd, re.M)
HANDLE, OBJ, GRANTED, ENTRY = (int(x, 16) for x in h.groups())
assert HANDLE == 0x1A4
INDEX = HANDLE >> 2
assert INDEX == 0x69 and HANDLE & 3 == 0
assert ENTRY & 0xFFF == INDEX * 16                          # 16-byte entries within one table page
HDR = int(re.search(r"ObjectHeader: ([0-9a-f]+)", kd)[1], 16)
assert HDR == OBJ - 0x30
HC, PC = (int(x) for x in re.search(r"HandleCount: (\d+)\s+PointerCount: (\d+)", kd).groups())
assert (HC, PC) == (1, 32768 + 1)
assert "{HarddiskVolume3}" in kd

dte = block("dt nt!_HANDLE_TABLE_ENTRY")
OPB = int(re.search(r"ObjectPointerBits : 0y([01]+)", dte)[1], 2)
GAB = int(re.search(r"GrantedAccessBits : 0y([01]+)", dte)[1], 2)
ATTR = int(re.search(r"Attributes\s+: 0y([01]+)", dte)[1], 2)
assert len(re.search(r"ObjectPointerBits : 0y([01]+)", dte)[1]) == 44
assert len(re.search(r"GrantedAccessBits : 0y([01]+)", dte)[1]) == 25
assert OPB == (HDR >> 4) & ((1 << 44) - 1) and ((OPB << 4) | 0xFFFF000000000000) == HDR
assert GAB == GRANTED == 0x120089 and ATTR == 0

READ_CONTROL, SYNCHRONIZE = 0x20000, 0x100000
FILE_READ_DATA, FILE_WRITE_DATA, FILE_READ_EA, FILE_READ_ATTRIBUTES = 0x1, 0x2, 0x8, 0x80
RIGHTS = [("READ_CONTROL", READ_CONTROL), ("SYNCHRONIZE", SYNCHRONIZE), ("FILE_READ_DATA", FILE_READ_DATA),
          ("FILE_READ_EA", FILE_READ_EA), ("FILE_READ_ATTRIBUTES", FILE_READ_ATTRIBUTES)]
assert sum(v for _, v in RIGHTS) == GRANTED and not GRANTED & FILE_WRITE_DATA

# ---- the object header --------------------------------------------------------------------------
oh = block("dt nt!_OBJECT_HEADER")
F = {n: (int(o, 16), v.strip()) for o, n, v in re.findall(r"\+0x([0-9a-f]+) (\w+)\s+: (.*)$", oh, re.M)}
for name, off in {"PointerCount": 0x0, "HandleCount": 0x8, "Lock": 0x10, "TypeIndex": 0x18, "TraceFlags": 0x19,
                  "InfoMask": 0x1A, "Flags": 0x1B, "Reserved": 0x1C, "ObjectCreateInfo": 0x20,
                  "SecurityDescriptor": 0x28, "Body": 0x30}.items():
    assert F[name][0] == off, name
assert F["PointerCount"][1] == f"0n{PC}" and F["HandleCount"][1] == f"0n{HC}" and F["SecurityDescriptor"][1] == "(null)"
assert re.search(rf"dt nt!_OBJECT_HEADER {HDR:x}", TEXT)

# ---- namespace outputs ------------------------------------------------------------------------
for cmd in (r"!object \GLOBAL??\C:", r"!object \KnownDlls"):
    b = block(cmd)
    o = int(re.search(r"Object: ([0-9a-f]+)", b)[1], 16)
    assert int(re.search(r"ObjectHeader: ([0-9a-f]+)", b)[1], 16) == o - 0x30, cmd
assert "Target String is '\\Device\\HarddiskVolume3'" in TEXT
assert re.search(r"Section\s+kernel32\.dll", TEXT) and "KnownDLLs" in LOADER

# ---- telemetry against the native API note ------------------------------------------------------
nt_create = addr(re.search(r"^(\S+) 4c8bd1\s+mov\s+r10,rcx\n\S+ b855000000", NATIVE, re.M)[1])
nt_open = nt_create - (0x55 - 0x26) * 0x20
ntdll_base = addr(re.search(r"^(\S+) \S+\s+ntdll\s", NATIVE, re.M)[1])
call0 = int(re.search(r"ntdll\.dll\+([0-9a-f]+)\|", TEXT)[1], 16)
assert call0 == nt_open + 0x14 - ntdll_base == 0x9D2D4
assert "GrantedAccess:  0x1010" in TEXT and 0x1010 == 0x1000 | 0x10
assert re.search(r"^ 7836\s+2914$", TEXT, re.M) and 7836 == 0x1E9C

# ---- geometry ------------------------------------------------------------------------
X0, XW = 40, 640
BITPX = XW / 64
R1, R2, R3, R4 = 92, 206, 296, 444
SH = 28
HBYTE = 12                                    # pixels per header byte, to scale

CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .cell-q  { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .seg     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .seg-q   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .seg-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .top-a   { stroke: $ACC; stroke-width: 2; }
    .hit     { fill: transparent; }
    .bt      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .bt-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .rl      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .in      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .in-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .in-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .lb      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .tk      { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .note    { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .note-a  { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .ln      { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.8; stroke-width: 1; fill: none; }
    .ln-a    { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .arw     { fill: var(--c2r-muted, #9BA3AF); }
    .arw-a   { fill: $ACC; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "From handle 0x1a4 to its object: the table entry's packed bits and the 0x30-byte object header, to scale"
DESC = (f"Handle 0x{HANDLE:x} in ledgerview.exe, followed to its object. The handle value shifted right two bits is index "
        f"0x{INDEX:x}; at 16 bytes per entry, the entry is at offset 0x{INDEX * 16:x} of its table page, address 0x{ENTRY:x}. "
        "The entry's first 64-bit word, drawn bit to scale, packs Unlocked in bit 0, RefCnt in bits 1 to 16, Attributes in "
        f"bits 17 to 19, here 0, and ObjectPointerBits in bits 20 to 63, holding 0x{OPB:x}. Shifted left four bits and "
        f"sign-extended that is 0x{HDR:x}, the object header. The second word holds GrantedAccessBits 0x{GAB:x} in bits 0 to "
        "24: READ_CONTROL, SYNCHRONIZE, FILE_READ_DATA, FILE_READ_EA and FILE_READ_ATTRIBUTES, the rights GENERIC_READ maps "
        "to for a file; FILE_WRITE_DATA is absent, so a write through this handle is refused. The object header, drawn byte "
        f"to scale, is 0x30 bytes: PointerCount {PC} at offset 0, HandleCount {HC} at 0x8, Lock at 0x10, TypeIndex, "
        "TraceFlags, InfoMask and Flags at 0x18 to 0x1b, Reserved at 0x1c, ObjectCreateInfo at 0x20 and SecurityDescriptor "
        f"at 0x28, null for a file object. The file object body starts at offset 0x30, address 0x{OBJ:x}.")


def bitx(bit):
    """x of the LEFT edge of a bit, with bit 63 on the left."""
    return X0 + (63 - bit) * BITPX


def seg(d, hi, lo, y, cls, inner=None, icls="in", key=None):
    x0, x1 = bitx(hi), bitx(lo) + BITPX
    if key:
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="{x0:.1f}" y="{y - 14}" width="{x1 - x0:.1f}" height="{SH + 50}"/>', 4)
    d.add(f'<rect class="{cls}" x="{x0 + .5:.1f}" y="{y + .5}" width="{x1 - x0 - 1:.1f}" height="{SH}"/>', 4)
    if cls == "seg-a":
        d.add(f'<line class="top-a" x1="{x0 + .5:.1f}" y1="{y + 1}" x2="{x1 - .5:.1f}" y2="{y + 1}"/>', 4)
    if inner:
        d.add(f'<text class="{icls}{" mono" if icls != "in-q" else ""}" x="{(x0 + x1) / 2:.1f}" y="{y + 18}" '
              f'text-anchor="middle">{esc(inner)}</text>', 4)
    if key:
        d.add('</g>')
    return x0, x1


def ticks(d, y, bits):
    for b in bits:
        x = bitx(b) + BITPX / 2
        d.add(f'<text class="tk mono" x="{x:.1f}" y="{y - 4}" text-anchor="middle">{b}</text>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">From a handle value to the object '
          '<tspan class="sub" dx="8">ledgerview.exe · handle 0x1a4</tspan></text>')
    # row 1: the handle value, 12 bits
    d.add(f'<text class="rl" x="{X0}" y="{R1 - 12}">Handle value</text>')
    bits = format(HANDLE, "012b")
    for i, ch in enumerate(bits):
        x = X0 + i * 26
        tag = i >= 10
        d.add(f'<rect class="{"cell-q" if tag else "cell"}" x="{x + .5}" y="{R1 + .5}" width="25" height="{SH}"/>')
        d.add(f'<text class="{"bt-q" if tag else "bt"} mono" x="{x + 13}" y="{R1 + 19}" text-anchor="middle">{ch}</text>')
    d.add(f'<text class="lb" x="{X0 + 5 * 26}" y="{R1 + SH + 16}" text-anchor="middle">bits 11–2: index 0x{INDEX:x}</text>')
    d.add(f'<text class="lb" x="{X0 + 11 * 26}" y="{R1 + SH + 16}" text-anchor="middle">tag</text>')
    tx = X0 + 12 * 26 + 30
    d.add(f'<text class="note mono" x="{tx}" y="{R1 + 12}">0x{INDEX:x} × 16 bytes = offset 0x{INDEX * 16:x}</text>')
    d.add(f'<text class="note mono" x="{tx}" y="{R1 + 30}">entry 0x{ENTRY:x}</text>')

    # row 2: entry word 0, to bit scale
    d.add(f'<text class="rl" x="{X0}" y="{R2 - 26}">HANDLE_TABLE_ENTRY, word 0</text>')
    d.add(f'<text class="rq" x="{X0 + XW}" y="{R2 - 26}" text-anchor="end">64 bits, to scale</text>')
    ticks(d, R2, [63, 0])
    opx0, opx1 = seg(d, 63, 20, R2, "seg-a", f"ObjectPointerBits · bits 63–20 · 0x{OPB:x}", "in-a", key="ptr")
    seg(d, 19, 17, R2, "seg", "")
    seg(d, 16, 1, R2, "seg-q", "RefCnt · 16–1", "in-q")
    seg(d, 0, 0, R2, "seg-q", "")
    d.add(f'<text class="lb" x="{bitx(18) + BITPX / 2:.1f}" y="{R2 + SH + 15}" text-anchor="middle">attr 19–17 = 000</text>')
    d.add(f'<text class="lb" x="{bitx(0) + BITPX / 2:.1f}" y="{R2 + SH + 15}" text-anchor="end">unlocked · bit 0</text>')

    # row 3: entry word 1
    d.add(f'<text class="rl" x="{X0}" y="{R3 - 26}">word 1</text>')
    ticks(d, R3, [63, 0])
    seg(d, 63, 26, R3, "seg-q", "spare · 63–26", "in-q")
    seg(d, 25, 25, R3, "seg-q", "")
    gx0, gx1 = seg(d, 24, 0, R3, "seg-a", f"GrantedAccessBits 0x{GAB:x}", "in-a", key="access")
    d.add(f'<text class="lb" x="{gx1:.1f}" y="{R3 + SH + 15}" text-anchor="end">bits 24–0</text>')
    d.add(f'<text class="lb" x="{bitx(25) + BITPX / 2:.1f}" y="{R3 + SH + 15}" text-anchor="end">no-upgrade · bit 25</text>')
    d.add(f'<text class="note" x="{gx1}" y="{R3 + SH + 32}" text-anchor="end">READ_CONTROL · SYNCHRONIZE · '
          'FILE_READ_DATA · FILE_READ_EA · FILE_READ_ATTRIBUTES</text>')
    d.add(f'<text class="note-a" x="{gx1}" y="{R3 + SH + 50}" text-anchor="end">no FILE_WRITE_DATA (0x2): '
          'a write through this handle is refused</text>')

    # pointer route: ObjectPointerBits << 4 -> header, along the left margin
    y0 = R2 + SH / 2
    hy = R4 + SH / 2
    d.add(f'<path class="ln-a" d="M{X0} {y0} H32 Q22 {y0} 22 {y0 + 10} V{hy - 10} Q22 {hy} 32 {hy} H{X0 - 5}"/>')
    d.add(f'<path class="arw-a" d="M{X0} {hy} l-6 -3.5 v7 z"/>')

    # row 4: object header, to byte scale, then the body
    d.add(f'<text class="rl" x="{X0}" y="{R4 - 26}">OBJECT_HEADER</text>')
    d.add(f'<text class="rq mono" x="{X0 + 110}" y="{R4 - 26}">0x{HDR:x} = ObjectPointerBits &lt;&lt; 4</text>')
    fields = [(0x00, 8, "32769", "PointerCount", "seg"), (0x08, 8, "1", "HandleCount", "seg"),
              (0x10, 8, "", "Lock", "seg-q"), (0x18, 4, "", "type/info", "seg"),
              (0x1C, 4, "", "rsvd", "seg-q"), (0x20, 8, "", "QuotaBlock", "seg-q"),
              (0x28, 8, "null", "SecurityDesc.", "seg")]
    d.add(f'<g id="{d.p}f-hdr">')
    d.add(f'<rect class="hit" x="{X0}" y="{R4 - 14}" width="{0x30 * HBYTE}" height="{SH + 50}"/>', 4)
    for off, n, val, name, cls in fields:
        x0 = X0 + off * HBYTE
        wdt = n * HBYTE
        d.add(f'<rect class="{cls}" x="{x0 + .5}" y="{R4 + .5}" width="{wdt - 1}" height="{SH}"/>', 4)
        if val:
            d.add(f'<text class="in mono" x="{x0 + wdt / 2}" y="{R4 + 18}" text-anchor="middle">{val}</text>', 4)
        d.add(f'<text class="tk mono" x="{x0 + 2}" y="{R4 - 4}">{off:x}</text>', 4)
        d.add(f'<text class="lb" x="{x0 + wdt / 2}" y="{R4 + SH + 15}" text-anchor="middle">{esc(name)}</text>', 4)
    d.add('</g>')
    bx0 = X0 + 0x30 * HBYTE
    d.add(f'<g id="{d.p}f-body">')
    d.add(f'<rect class="hit" x="{bx0}" y="{R4 - 14}" width="{X0 + XW - bx0}" height="{SH + 50}"/>', 4)
    d.add(f'<rect class="seg" x="{bx0 + .5}" y="{R4 + .5}" width="{X0 + XW - bx0 - 1}" height="{SH}"/>', 4)
    d.add(f'<text class="in" x="{(bx0 + X0 + XW) / 2}" y="{R4 + 18}" text-anchor="middle">body</text>', 4)
    d.add(f'<text class="tk mono" x="{bx0 + 2}" y="{R4 - 4}">30</text>', 4)
    d.add(f'<text class="lb" x="{(bx0 + X0 + XW) / 2}" y="{R4 + SH + 15}" text-anchor="middle">FILE_OBJECT</text>', 4)
    d.add('</g>')
    d.add(f'<text class="rq mono" x="{X0 + XW}" y="{R4 + SH + 32}" text-anchor="end">body 0x{OBJ:x} = header + 0x30</text>')

    ry = R4 + SH + 72
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">What you may do lives in the entry; </tspan>'
          'what the object is lives in the header,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">once, shared by every handle to it.</text>')
    return ry + 20


CARDS = {
    "ptr": ("ObjectPointerBits", f"0x{OPB:x}", [
        ("bits", "20–63 of word 0", "44 bits", False),
        ("decode", "<< 4, sign-extend", f"0x{HDR:x}", True),
        ("points to", "the object header", "not the body", False)]),
    "access": ("GrantedAccessBits", f"0x{GAB:x}", [
        ("set at", "open time", "after the one access check", True),
        ("contains", "GENERIC_READ for a file", "five specific rights", False),
        ("missing", "FILE_WRITE_DATA 0x2", "so WriteFile is refused", False)]),
    "hdr": ("OBJECT_HEADER", "0x30 bytes", [
        ("counts", f"handles {HC}, pointers {PC}", "a 32768 batch per handle", False),
        ("type", "encoded TypeIndex", "cookie + address byte", False),
        ("security", "null for a file", "checked on the volume at open", True)]),
    "body": ("Object body", f"0x{OBJ:x}", [
        ("is", "a FILE_OBJECT", "type-specific layout", True),
        ("address", "header + 0x30", "what !handle calls Object", False),
        ("name", "\\Users\\r.okonkwo\\...", "relative to HarddiskVolume3", False)]),
}
NOTCH = {"ptr": (X0 + bitx(20)) / 2 + 100, "access": bitx(12), "hdr": X0 + 0x18 * HBYTE, "body": X0 + XW - 32}


def static():
    d = Doc(SLUG, "hto-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "hto-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to decode it.")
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
                 emphasis="ObjectPointerBits leading to the header, and the granted-access bits stored per handle",
                 resting="the handle value, both entry words to bit scale and the header to byte scale (static asset)",
                 a11y={"static": {"title_id": "hto-s-title", "desc_id": "hto-s-desc"},
                       "interactive": {"title_id": "hto-i-title", "desc_id": "hto-i-desc",
                                       "fields": "ObjectPointerBits, GrantedAccessBits, the header and the body, keyboard focusable"}},
                 facts={"source": "the note's !handle, dt _HANDLE_TABLE_ENTRY, dt _OBJECT_HEADER, !object and Sysmon output; "
                                  "the loader note's !process; the native API note's stub layout and lm",
                        "model": "x64 _HANDLE_TABLE_ENTRY (Windows 10/11 bitfields) and 0x30-byte _OBJECT_HEADER",
                        "omitted": "RefCnt and lock-bit values; optional headers before the object header; FILE_OBJECT fields",
                        "verified": ("The generator asserts index and entry-offset arithmetic, ObjectPointerBits << 4 = header, "
                                     "header + 0x30 = body, the granted mask's five rights and missing FILE_WRITE_DATA, the "
                                     "header offsets and counts, the namespace headers, the 134-handle total, and the "
                                     "EPROCESS/ObjectTable and NtOpenProcess+0x14 values against the other notes.")})
    for f in out:
        print("wrote", f.relative_to(ROOT))


if __name__ == "__main__":
    main()

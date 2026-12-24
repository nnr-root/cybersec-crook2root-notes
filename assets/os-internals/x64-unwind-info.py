#!/usr/bin/env python3
"""x64-unwind-info — one function's RUNTIME_FUNCTION, UNWIND_INFO and scope table, byte by byte.

Used in OS Internals/Windows/Windows Exception Dispatch & Unwinding.md ("Handlers on x64 Live
in Tables, Not on the Stack"). Writes, next to this file:
    x64-unwind-info.svg              static (embedded in the note)
    x64-unwind-info.interactive.svg  interactive (the website)
    x64-unwind-info.yaml             sidecar

Every byte drawn is parsed from the note's own output (`dumpbin /headers`, `.fnent`, `dd`,
`db`, `u`, `k`, `.exr`, the Event ID 1000 text). The generator decodes the UNWIND_INFO
header (version in the low 3 bits, flags in the high 5), both unwind codes (op in the low
nibble, info in the high nibble) and the C scope table, and asserts that they agree with
`.fnent`; that each unwind code reproduces the prologue instruction `u` shows and ends at
the offset it records; that the protected range contains the call site in `k`; that
undoing the prologue (alloc + push + return address) is exactly the distance between two
Child-SP values; and that the crash event's offset, timestamp and PID match the exception
record, the loader note's !peb and the threads note's `~*`, whose `!teb` shows a zero
ExceptionList.

    python3 assets/os-internals/x64-unwind-info.py
"""
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "x64-unwind-info"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
WIN = "OS Internals/Windows/"
NOTE = WIN + "Windows Exception Dispatch & Unwinding.md"
TEXT = (ROOT / NOTE).read_text(encoding="utf-8")
LOADER = (ROOT / (WIN + "Windows Loader & Process Creation Flow.md")).read_text(encoding="utf-8")
THREADS = (ROOT / (WIN + "Windows Threads APCs & TLS.md")).read_text(encoding="utf-8")


def addr(s):
    return int(s.replace("`", ""), 16)


def block(cmd):
    i = TEXT.index(cmd)
    return TEXT[i:TEXT.index("```", i)]


m = re.search(r"^\s+([0-9a-f]{12}) ([0-9a-f]{8}) .*ledgerview\.exe$", LOADER, re.M)
BASE, STAMP = int(m[1], 16), int(m[2], 16)

# ---- .pdata ------------------------------------------------------------------------------
ed = re.search(r"^\s+([0-9A-F]+) \[\s+([0-9A-F]+)\] RVA \[size\] of Exception Directory", TEXT, re.M)
PDATA, PSIZE = int(ed[1], 16), int(ed[2], 16)
assert PSIZE % 12 == 0 and PSIZE // 12 == 80
dd = re.search(r"dd ledgerview\+0x([0-9a-f]+) L3\n(\S+)\s+([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8})", TEXT)
RF_RVA = int(dd[1], 16)
assert addr(dd[2]) == BASE + RF_RVA and PDATA <= RF_RVA < PDATA + PSIZE and (RF_RVA - PDATA) % 12 == 0
BEGIN, END, UI = (int(x, 16) for x in dd.groups()[2:])
fn = block(".fnent ledgerview!LvImportFile")
assert int(re.search(r"BeginAddress\s+= (\S+)", fn)[1].replace("`", ""), 16) == BEGIN
assert int(re.search(r"EndAddress\s+= (\S+)", fn)[1].replace("`", ""), 16) == END
assert int(re.search(r"UnwindInfoAddress = (\S+)", fn)[1].replace("`", ""), 16) == UI
own, nxt = (addr(x) for x in re.findall(r"\((\S+)\)\s+ledgerview!", fn)[:2])
assert own == BASE + BEGIN and nxt >= BASE + END

# ---- UNWIND_INFO bytes ------------------------------------------------------------------------
rows = re.findall(r"^(\S+)  ((?:[0-9a-f]{2}[ -]){15}[0-9a-f]{2})", block("db ledgerview+0x2b4f0 L20"), re.M)
assert addr(rows[0][0]) == BASE + UI
RAW = bytes.fromhex("".join(r[1].replace("-", " ").replace(" ", "") for r in rows))
assert len(RAW) == 32
VERSION, FLAGS = RAW[0] & 7, RAW[0] >> 3
PROLOG, NCODES, FRAME = RAW[1], RAW[2], RAW[3]
assert (VERSION, FLAGS) == (1, 1) and "version 1, flags 1, prolog 6, codes 2" in fn   # 1 = UNW_FLAG_EHANDLER
assert (PROLOG, NCODES, FRAME) == (6, 2, 0)
CODES = [(RAW[4 + 2 * i], RAW[5 + 2 * i] & 0xF, RAW[5 + 2 * i] >> 4) for i in range(NCODES)]
(off0, op0, info0), (off1, op1, info1) = CODES
assert (op0, op1) == (2, 0)                    # UWOP_ALLOC_SMALL, UWOP_PUSH_NONVOL
ALLOC = info0 * 8 + 8
assert ALLOC == 0x60 and info1 == 3            # register 3 = rbx
assert f"offs {off0}, unwind op {op0}, op info {info0:x}" in fn and f"offs {off1}, unwind op {op1}, op info {info1:x}" in fn
prolog = re.findall(r"^(\S+) ([0-9a-f]+)\s+(.+)$", block("u ledgerview!LvImportFile L2"), re.M)
(pa, pb, pm), (sa, sb, sm) = prolog
assert pm.split() == ["push", "rbx"] and addr(pa) == BASE + BEGIN
assert addr(sa) + len(bytes.fromhex(sb)) - (BASE + BEGIN) == off0 and sm.replace(" ", "") == f"subrsp,{ALLOC:x}h"
assert addr(pa) + len(bytes.fromhex(pb)) - (BASE + BEGIN) == off1
HANDLER = struct.unpack("<I", RAW[8:12])[0]
hs = re.search(r"handler routine: ledgerview!(\S+) \((\S+)\)", fn)
assert hs[1] == "__C_specific_handler" and addr(hs[2]) == BASE + HANDLER
COUNT, S_BEGIN, S_END, S_FILTER, S_TARGET = struct.unpack("<5I", RAW[12:32])
assert COUNT == 1 and BEGIN <= S_BEGIN < S_END <= END and S_FILTER == 1 and S_TARGET == S_END

# ---- the stack, the walk arithmetic -------------------------------------------------------------
FR = [(addr(sp), addr(ra), cs) for sp, ra, cs in re.findall(r"^\d\d (\S+) (\S+)\s+(\S+)$", block("k L3"), re.M)]
CALL = FR[0][1] - BASE
assert FR[1][2] == f"ledgerview!LvImportFile+0x{CALL - BEGIN:x}"
assert S_BEGIN <= CALL < S_END                                       # the call site is protected
assert FR[1][0] + ALLOC + 8 + 8 == FR[2][0]                          # unwinding LvImportFile's frame

# ---- the fault, the crash event, the other notes ------------------------------------------------
exr = block(".exr -1")
FAULT = int(re.search(r"ExceptionAddress: ([0-9a-f]+)", exr)[1], 16) - BASE
assert FR[0][2] == "ledgerview!LvParseRecord+0x37" and int(re.search(r"Parameter\[1\]: (\S+)", exr)[1], 16) == 8
assert int(re.search(r"Parameter\[0\]: (\S+)", exr)[1], 16) == 0 and "[rax+8]" in TEXT
assert int(re.search(r"Fault offset: 0x([0-9a-f]+)", TEXT)[1], 16) == FAULT == 0x5C47
assert int(re.search(r"time stamp: 0x([0-9a-f]+)", TEXT)[1], 16) == STAMP
assert "Faulting process id: 0x1e9c" in TEXT and "1e9c.0e70" in THREADS and "1e9c.2a40" in THREADS
assert re.search(r"ExceptionList:\s+0000000000000000", THREADS)

# ---- geometry ------------------------------------------------------------------------
CW, RH = 30, 30
X0 = 120
RA, RB, RC = 98, 222, 316
BY = 446
SCALE = 16 * CW / (END - BEGIN)
RF_BYTES = struct.pack("<3I", BEGIN, END, UI)

CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .fld     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .top-a   { stroke: $ACC; stroke-width: 2; }
    .hit     { fill: transparent; }
    .bx      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .bx-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .rl      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .brk     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; fill: none; }
    .brk-a   { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .fn      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .fn-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .fq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .bar     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .try     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1; }
    .tick    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; }
    .pin-a   { stroke: $ACC; stroke-width: 1.5; }
    .dot-a   { fill: $ACC; }
    .ln      { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.8; stroke-width: 1; fill: none; }
    .arw     { fill: var(--c2r-muted, #9BA3AF); }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Where an x64 exception handler lives: one function's .pdata entry, UNWIND_INFO and scope table"
DESC = (f"The exception tables for ledgerview!LvImportFile, byte by byte. Its 12-byte RUNTIME_FUNCTION in .pdata holds three "
        f"little-endian RVAs: BeginAddress 0x{BEGIN:x}, EndAddress 0x{END:x} and UnwindInfoAddress 0x{UI:x}. The UNWIND_INFO "
        f"there starts with byte 0x{RAW[0]:02x}: version 1 in the low three bits and flags 1, UNW_FLAG_EHANDLER, in the high "
        f"five. Then prolog size {PROLOG}, {NCODES} unwind codes and no frame register. Unwind code 06 b2: at offset 6, "
        f"UWOP_ALLOC_SMALL with info 0xb, an allocation of 0x{ALLOC:x} bytes, the sub rsp,60h. Unwind code 02 30: at offset "
        f"2, UWOP_PUSH_NONVOL of register 3, the push rbx. Then the handler RVA 0x{HANDLER:x}, __C_specific_handler, and its "
        f"scope table: one scope from 0x{S_BEGIN:x} to 0x{S_END:x}, filter value 1 meaning always execute the handler, and "
        f"jump target 0x{S_TARGET:x}, the __except block. Below, the function's 0x{END - BEGIN:x} bytes are drawn to scale "
        f"with the protected range marked; the return address 0x{CALL:x}, where LvParseRecord was called, falls inside it, "
        "which is why the access violation inside LvParseRecord is handled.")


def strip(d, y, data, hot_bytes=()):
    for i, b in enumerate(data):
        x = X0 + i * CW
        hot = i in hot_bytes
        d.add(f'<rect class="{"cell-a" if hot else "cell"}" x="{x + .5}" y="{y + .5}" width="{CW - 1}" height="{RH}"/>', 4)
        d.add(f'<text class="{"bx-a" if hot else "bx"} mono" x="{x + CW / 2}" y="{y + 20}" text-anchor="middle">{b:02x}</text>', 4)


def group(d, y, b0, n, lines, hot=False, key=None):
    x0, x1 = X0 + b0 * CW, X0 + (b0 + n) * CW
    if key:
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="{x0}" y="{y - 4}" width="{x1 - x0}" height="{RH + 62}"/>', 4)
    d.add(f'<rect class="fld" x="{x0 + .5}" y="{y + .5}" width="{x1 - x0 - 1}" height="{RH}"/>', 4)
    if hot:
        d.add(f'<line class="top-a" x1="{x0 + .5}" y1="{y + 1}" x2="{x1 - .5}" y2="{y + 1}"/>', 4)
    by = y + RH + 7
    cx = (x0 + x1) / 2
    d.add(f'<path class="{"brk-a" if hot else "brk"}" d="M{x0 + 3} {by} v5 H{x1 - 3} v-5 M{cx} {by + 5} v5"/>', 4)
    for i, ln in enumerate(lines):
        cls = ("fn-a" if hot else "fn") if i == 0 else "fq"
        d.add(f'<text class="{cls}{" mono" if i == 0 else ""}" x="{cx}" y="{by + 24 + 13 * i}" text-anchor="middle">{esc(ln)}</text>', 4)
    if key:
        d.add('</g>')


def bar_x(rva):
    return X0 + (rva - BEGIN) * SCALE


def drawing(d):
    d.add('<text class="title" x="40" y="42">Where an x64 handler lives '
          '<tspan class="sub" dx="8">ledgerview!LvImportFile · .pdata → UNWIND_INFO</tspan></text>')
    # RUNTIME_FUNCTION
    d.add(f'<text class="rl" x="{X0}" y="{RA - 14}">RUNTIME_FUNCTION</text>')
    d.add(f'<text class="rq mono" x="{X0 + 16 * CW}" y="{RA - 14}" text-anchor="end">.pdata RVA 0x{RF_RVA:x}</text>')
    d.add(f'<g id="{d.p}f-rf">')
    d.add(f'<rect class="hit" x="{X0}" y="{RA - 4}" width="{12 * CW}" height="{RH + 62}"/>', 4)
    strip(d, RA, RF_BYTES)
    d.add('</g>')
    group(d, RA, 0, 4, [f"0x{BEGIN:x}", "BeginAddress"])
    group(d, RA, 4, 4, [f"0x{END:x}", "EndAddress"])
    group(d, RA, 8, 4, [f"0x{UI:x}", "UnwindInfoAddress"])
    # pointer to UNWIND_INFO
    sx, sy = X0 + 10 * CW, RA + RH + 66
    d.add(f'<path class="ln" d="M{sx} {sy} C{sx} {sy + 24}, {X0 + 15} {RB - 40}, {X0 + 15} {RB - 8}"/>')
    d.add(f'<path class="arw" d="M{X0 + 15} {RB - 3} l-3.5 -6 h7 z"/>')
    # UNWIND_INFO, first 16 bytes
    d.add(f'<text class="rl" x="{X0 + 16 * CW}" y="{RB - 14}" text-anchor="end">UNWIND_INFO · RVA 0x{UI:x}</text>')
    d.add(f'<text class="off mono" x="{X0 - 10}" y="{RB + 20}" text-anchor="end">+00</text>')
    strip(d, RB, RAW[:16])
    group(d, RB, 0, 4, ["v1 · EHANDLER", f"prolog {PROLOG} · {NCODES} codes"], key="hdr")
    d.add(f'<g id="{d.p}f-codes">')
    d.add(f'<rect class="hit" x="{X0 + 4 * CW}" y="{RB - 4}" width="{4 * CW}" height="{RH + 62}"/>', 4)
    d.add('</g>')
    group(d, RB, 4, 2, ["alloc", f"0x{ALLOC:x} · at +{off0}"])
    group(d, RB, 6, 2, ["push", f"rbx · at +{off1}"])
    group(d, RB, 8, 4, [f"0x{HANDLER:x}", "__C_specific_handler"], key="handler")
    group(d, RB, 12, 4, [f"{COUNT} scope", "scope table follows"])
    # scope record
    d.add(f'<text class="off mono" x="{X0 - 10}" y="{RC + 20}" text-anchor="end">+10</text>')
    d.add(f'<g id="{d.p}f-scope">')
    d.add(f'<rect class="hit" x="{X0}" y="{RC - 4}" width="{16 * CW}" height="{RH + 62}"/>', 4)
    strip(d, RC, RAW[16:], hot_bytes=range(0, 8))
    d.add('</g>')
    group(d, RC, 0, 4, [f"0x{S_BEGIN:x}", "try begins"], hot=True)
    group(d, RC, 4, 4, [f"0x{S_END:x}", "try ends"], hot=True)
    group(d, RC, 8, 4, [f"{S_FILTER}", "filter: always handle"])
    group(d, RC, 12, 4, [f"0x{S_TARGET:x}", "__except block"])

    # the function to scale
    d.add(f'<text class="rl" x="{X0}" y="{BY - 12}">LvImportFile, 0x{END - BEGIN:x} bytes</text>')
    d.add(f'<text class="rq" x="{X0 + 16 * CW}" y="{BY - 12}" text-anchor="end">to scale</text>')
    d.add(f'<rect class="bar" x="{X0 + .5}" y="{BY + .5}" width="{16 * CW - 1}" height="22"/>')
    d.add(f'<rect class="try" x="{bar_x(S_BEGIN):.1f}" y="{BY + .5}" width="{(S_END - S_BEGIN) * SCALE:.1f}" height="22"/>')
    for rva in (BEGIN, S_BEGIN, S_END, END):
        x = bar_x(rva)
        d.add(f'<line class="tick" x1="{x:.1f}" y1="{BY + 22}" x2="{x:.1f}" y2="{BY + 28}"/>')
        d.add(f'<text class="off mono" x="{x:.1f}" y="{BY + 40}" text-anchor="middle">{rva:x}</text>')
    cx = bar_x(CALL)
    d.add(f'<line class="pin-a" x1="{cx:.1f}" y1="{BY - 4}" x2="{cx:.1f}" y2="{BY + 26}"/>')
    d.add(f'<circle class="dot-a" cx="{cx:.1f}" cy="{BY + 11}" r="3.5"/>')
    d.add(f'<text class="fn-a mono" x="{cx:.1f}" y="{BY + 58}" text-anchor="middle">{CALL:x}</text>')
    d.add(f'<text class="fq" x="{cx:.1f}" y="{BY + 71}" text-anchor="middle">return address of the call to LvParseRecord</text>')

    ry = BY + 104
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The call site is inside the protected range, </tspan>'
          'so the fault in LvParseRecord is handled.</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">Nothing here is on the stack: the dispatcher finds all of it from the instruction pointer.</text>')
    return ry + 20


CARDS = {
    "rf": ("RUNTIME_FUNCTION", f".pdata RVA 0x{RF_RVA:x}", [
        ("covers", f"0x{BEGIN:x} to 0x{END:x}", "end is exclusive", False),
        ("found by", "binary search on RIP", "entries sorted by start", True),
        ("table", f"{PSIZE // 12} entries", f"0x{PSIZE:x} bytes, 12 each", False)]),
    "hdr": ("UNWIND_INFO header", f"0x{RAW[0]:02x} 0x{PROLOG:02x} 0x{NCODES:02x} 0x{FRAME:02x}", [
        ("byte 0", "version 1 | flags << 3", "flags 1 = UNW_FLAG_EHANDLER", True),
        ("prolog", f"{PROLOG} bytes", "push rbx, sub rsp,60h", False),
        ("frame reg", "none", "rsp-based frame", False)]),
    "codes": ("Unwind codes", "06 b2 · 02 30", [
        ("06 b2", f"alloc 0x{ALLOC:x} at +6", "info 0xb × 8 + 8", True),
        ("02 30", "push rbx at +2", "register 3 = rbx", False),
        ("undo", f"0x{ALLOC + 16:x} bytes per frame", "alloc + push + return address", False)]),
    "handler": ("Handler RVA", f"0x{HANDLER:x}", [
        ("routine", "__C_specific_handler", "implements __try / __except", True),
        ("data", "a C scope table", "one entry here", False),
        ("C++", "__CxxFrameHandler4", "same tables, different routine", False)]),
    "scope": ("Scope record", f"0x{S_BEGIN:x}–0x{S_END:x}", [
        ("range", f"0x{S_BEGIN:x} to 0x{S_END:x}", f"call site 0x{CALL:x} is inside", True),
        ("filter", "1", "EXCEPTION_EXECUTE_HANDLER, no filter code", False),
        ("target", f"0x{S_TARGET:x}", "the __except block", False)]),
}
NOTCH = {"rf": X0 + 6 * CW, "hdr": X0 + 2 * CW, "codes": X0 + 6 * CW, "handler": X0 + 10 * CW, "scope": X0 + 4 * CW}


def static():
    d = Doc(SLUG, "xui-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "xui-i-"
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
                 emphasis="the protected scope range and the call site inside it",
                 resting="the .pdata entry, all 32 bytes of UNWIND_INFO and scope table, and the function to scale (static asset)",
                 a11y={"static": {"title_id": "xui-s-title", "desc_id": "xui-s-desc"},
                       "interactive": {"title_id": "xui-i-title", "desc_id": "xui-i-desc",
                                       "fields": "RUNTIME_FUNCTION, header, unwind codes, handler and scope record, keyboard focusable"}},
                 facts={"source": "the note's dumpbin /headers, .fnent, dd, db, u, k, .exr and Event ID 1000 output; the loader "
                                  "note's !peb (base, timestamp) and the threads note's ~* and !teb",
                        "model": "x64 RUNTIME_FUNCTION (3 x uint32), UNWIND_INFO v1, UNWIND_CODE (offset, op:4 | info:4), "
                                 "C_SCOPE_TABLE (count + 4 x uint32 per scope)",
                        "omitted": "the other 79 .pdata entries; the bytes of LvImportFile itself",
                        "verified": ("The generator decodes the header and both unwind codes and asserts them against .fnent "
                                     "and the u prologue (instruction, size and end offset), asserts the scope range holds "
                                     "the k call site, that alloc + push + return address equals the Child-SP gap, and that "
                                     "the crash event's offset, timestamp and PID match .exr, !peb and ~*.")})
    for f in out:
        print("wrote", f.relative_to(ROOT))


if __name__ == "__main__":
    main()

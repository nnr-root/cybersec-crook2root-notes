#!/usr/bin/env python3
"""teb-stack-map — a thread's TEB fields and the stack region they describe, committed part to scale.

Used in OS Internals/Windows/Windows Threads APCs & TLS.md ("The TEB: Each Thread's Own
Page"). Writes, next to this file:
    teb-stack-map.svg              static (embedded in the note)
    teb-stack-map.interactive.svg  interactive (the website)
    teb-stack-map.yaml             sidecar

Every value drawn is parsed from the note's own WinDbg output (`~*`, `~3k`, `!teb`,
`dt ntdll!_TEB`, `!thread`, `dqs` of the TLS directory and callback array, the breakpoint
hit). The generator asserts the x64 TEB offsets; that `!teb` and `dt` agree; that Self is
thread 3's TEB from `~*` and ClientId its PID.TID; that the four TEBs sit 0x2000 apart
starting one page after the PEB of Windows Loader & Process Creation Flow; that the
reservation is 1 MB, 16 KB of it committed, with every Child-SP of the `~3k` stack inside
the committed part; that the call stack's return addresses lie in the module ranges of
Windows Imports IAT & API Sets and agree with `~*` and `gu`; that the wait stub returns at
+0x14 as Windows Native API & System Calls shows; and that the TLS directory, its callback
array and the breakpoint hit all agree with the image base.

    python3 assets/os-internals/teb-stack-map.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "teb-stack-map"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
WIN = "OS Internals/Windows/"
NOTE = WIN + "Windows Threads APCs & TLS.md"
TEXT = (ROOT / NOTE).read_text(encoding="utf-8")
LOADER = (ROOT / (WIN + "Windows Loader & Process Creation Flow.md")).read_text(encoding="utf-8")
NATIVE = (ROOT / (WIN + "Windows Native API & System Calls.md")).read_text(encoding="utf-8")
IMPORTS = (ROOT / (WIN + "Windows Imports IAT & API Sets.md")).read_text(encoding="utf-8")


def addr(s):
    return int(s.replace("`", ""), 16)


def block(cmd):
    i = TEXT.index(cmd)
    return TEXT[i:TEXT.index("```", i)]


# ---- threads ---------------------------------------------------------------------------
THREADS = [(int(i), int(p, 16), int(t, 16), addr(teb), sym, addr(sa)) for i, p, t, teb, sym, sa in
           re.findall(r"^[. ] +(\d)  Id: ([0-9a-f]+)\.([0-9a-f]+) Suspend: 1 Teb: (\S+) Unfrozen\n\s+Start: (\S+) \((\S+)\)",
                      block("~*"), re.M)]
assert [t[0] for t in THREADS] == [0, 1, 2, 3] and all(t[1] == 0x1E9C for t in THREADS)
PEB = int(re.search(r"Peb: ([0-9a-f]+)", LOADER)[1], 16)
assert [t[3] for t in THREADS] == [PEB + 0x1000 + 0x2000 * i for i in range(4)]
T3 = THREADS[3]
assert T3[2] == 0x0E70 and T3[4] == "ledgerview!AutosaveThread"
assert "(1e9c.2a40)" in IMPORTS and THREADS[0][2] == 0x2A40      # the thread that raised the delay-load exception

# ---- the TEB -------------------------------------------------------------------------------
TEB = dict((k.strip(), v) for k, v in re.findall(r"^    ([A-Za-z ]+):\s+(.+)$", block("!teb"), re.M))
DT = {name: (int(off, 16), val.strip()) for off, name, val in
      re.findall(r"\+0x([0-9a-f]+) (\w+)\s*: ?(.*)$", block("dt ntdll!_TEB @$teb"), re.M)}
OFFS = {"StackBase": 0x008, "StackLimit": 0x010, "Self": 0x030, "ClientId": 0x040,
        "ThreadLocalStoragePointer": 0x058, "ProcessEnvironmentBlock": 0x060, "LastErrorValue": 0x068,
        "DeallocationStack": 0x1478, "TlsSlots": 0x1480}
for k, o in OFFS.items():
    assert DT[k][0] == o, k


def dtv(k):
    return addr(re.search(r"0x(\S+)", DT[k][1])[1])


SB, SL, SELF = int(TEB["StackBase"], 16), int(TEB["StackLimit"], 16), int(TEB["Self"], 16)
assert (SB, SL, SELF) == (dtv("StackBase"), dtv("StackLimit"), dtv("Self")) and SELF == T3[3]
assert int(TEB["PEB Address"], 16) == dtv("ProcessEnvironmentBlock") == PEB
assert int(TEB["Tls Storage"], 16) == dtv("ThreadLocalStoragePointer")
pid, tid = (int(x, 16) for x in TEB["ClientId"].split(" . "))
assert (pid, tid) == (0x1E9C, 0x0E70) and DT["LastErrorValue"][1] == "0" == TEB["LastErrorValue"]
DEALLOC = dtv("DeallocationStack")
RESERVE, COMMIT, PAGE = SB - DEALLOC, SB - SL, 0x1000
assert RESERVE == 0x100000 and COMMIT == 0x4000
assert int(TEB["FiberData"], 16) == 0x1E00

# ---- the call stack ---------------------------------------------------------------------
FRAMES = [(addr(sp), addr(ra), cs) for sp, ra, cs in
          re.findall(r"^\d\d (\S+) (\S+)\s+(\S+)$", block("~3k"), re.M)]
assert len(FRAMES) == 5 and all(SL <= sp < SB for sp, _, _ in FRAMES)
assert [sp for sp, _, _ in FRAMES] == sorted(sp for sp, _, _ in FRAMES)       # outer frames sit higher
RSP = FRAMES[0][0]
assert FRAMES[0][2] == "ntdll!NtWaitForSingleObject+0x14"
assert re.search(r"8f46d8b4 c3\s+ret", NATIVE) and re.search(r"8f46d8a0 4c8bd1", NATIVE)   # ret at +0x14
LM = {n: (addr(s), addr(e)) for s, e, n in re.findall(r"^([0-9a-f]{8}`[0-9a-f]{8}) ([0-9a-f]{8}`[0-9a-f]{8})\s+(\w+)\s+\(", IMPORTS, re.M)}
for (_, ra, _), (_, _, callee) in zip(FRAMES, FRAMES[1:]):
    mod = callee.split("!")[0]
    lo, hi = LM[mod]
    assert lo <= ra < hi, callee
assert FRAMES[1][1] == T3[5] + 0x5C and FRAMES[2][2] == "ledgerview!AutosaveThread+0x5c"
assert FRAMES[4][2].startswith("ntdll!RtlUserThreadStart") and FRAMES[4][1] == 0
assert re.search(r"KERNELBASE!WaitForSingleObjectEx\+0x8e:\n00007ffc`8cb3b2ce", TEXT) and FRAMES[0][1] == 0x7FFC8CB3B2CE

# ---- wait states, APC status and the access failure -------------------------------------
waits = dict(re.findall(r"Cid 1e9c\.([0-9a-f]+)\s+Teb: \S+ .*WAIT: \(\w+\) UserMode (\S+)", TEXT))
assert waits == {"0e70": "Alertable", "2a40": "Non-Alertable"}
assert re.search(r"eax=c0\b", TEXT) and 0xC0 == 192
assert "0x5 (5) - Access is denied." in TEXT and "0xc0000022" in TEXT

# ---- TLS directory, callbacks, breakpoint --------------------------------------------------
BASE = addr(re.search(r"^\s+([0-9a-f]{12}) [0-9a-f]{8} .*ledgerview\.exe$", LOADER, re.M)[1])
tsd = re.search(r"^\s+([0-9A-F]+) \[\s+([0-9A-F]+)\] RVA \[size\] of Thread Storage Directory", TEXT, re.M)
TSD, TSZ = int(tsd[1], 16), int(tsd[2], 16)
assert TSZ == 0x28 == 5 * 8
dir_lines = re.findall(r"^(\S+)  (\S+) ledgerview!(\S+)", block("dqs ledgerview+0x2a1e0 L5"), re.M)
assert addr(dir_lines[0][0]) == BASE + TSD
vals = {name: addr(v) for _, v, name in dir_lines}
assert vals["_tls_end"] - vals["_tls_start"] == 0x10
cb_array = vals["__xl_a+0x8"]
cbs = re.findall(r"^(\S+)  (\S+) ledgerview!(\S+)", block("dqs ledgerview+0x22128 L3"), re.M)
assert addr(cbs[0][0]) == cb_array == BASE + 0x22128 and [c[2] for c in cbs] == ["__dyn_tls_init", "LvTlsInit"]
assert re.search(rf"ledgerview!LvTlsInit:\n{re.escape(cbs[1][1])}", TEXT)
assert all(LM["ledgerview"][0] <= v < LM["ledgerview"][1] for v in vals.values())

# ---- geometry ------------------------------------------------------------------------
TX, TW, RH = 40, 330, 26
TT = 104
GAP = 16                              # the break between +0x068 and +0x1478
ROWS = [("base", 0x008, "StackBase", f"{SB:x}"),
        ("limit", 0x010, "StackLimit", f"{SL:x}"),
        ("self", 0x030, "Self", f"{SELF:x}"),
        ("cid", 0x040, "ClientId", f"{pid:x} . {tid:04x}"),
        ("tlsp", 0x058, "ThreadLocalStoragePointer", f"{dtv('ThreadLocalStoragePointer'):x}"),
        ("peb", 0x060, "ProcessEnvironmentBlock", f"{PEB:x}"),
        ("err", 0x068, "LastErrorValue", "0"),
        ("dealloc", 0x1478, "DeallocationStack", f"{DEALLOC:x}"),
        ("slots", 0x1480, "TlsSlots[64]", "dynamic TLS")]
FOCUS = {"base", "limit", "peb", "tlsp", "dealloc"}
SX, SW = 440, 100                     # the stack column
ST = TT                               # StackBase at the top
PX = 30                               # pixels per 4 KB page, to scale for the committed part and guard
SC = ST + PX * COMMIT // PAGE         # StackLimit
SG = SC + PX                          # bottom of the guard page
SD = SG + 72                          # DeallocationStack (compressed reservation)
LBX = SX + SW + 12


def row_y(i):
    return TT + i * RH + (GAP if i >= 7 else 0)


def fmt(v):
    """WinDbg-style backtick split of a 64-bit value."""
    s = v if isinstance(v, str) else f"{v:x}"
    return s if len(s) <= 8 or not all(c in "0123456789abcdef" for c in s) else s[:-8] + "`" + s[-8:]


CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.10; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .top-a   { stroke: $ACC; stroke-width: 2; }
    .hit     { fill: transparent; }
    .fo      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .fn      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .fn-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .fv      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .fv-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .fv-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .sn      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .sq      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .com     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .grd     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .res     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .pg      { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .brk     { fill: var(--c2r-ground, #13171B); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .sp      { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.25; }
    .lb      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .lb-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .lq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .ln      { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.8; stroke-width: 1; fill: none; }
    .ln-a    { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .arw     { fill: var(--c2r-muted, #9BA3AF); }
    .arw-a   { fill: $ACC; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "A thread's TEB and the stack it describes: 1 MB reserved, 16 KB committed, one guard page"
DESC = (f"The TEB of ledgerview.exe thread 3, TID 0x0e70, at 0x{SELF:x}, beside the stack region it describes. TEB fields: "
        f"StackBase at offset 0x008 is 0x{SB:x}; StackLimit at 0x010 is 0x{SL:x}; Self at 0x030 is the TEB's own "
        f"address; ClientId at 0x040 is process 0x1e9c, thread 0x0e70; ThreadLocalStoragePointer at 0x058 is "
        f"0x{dtv('ThreadLocalStoragePointer'):x}; ProcessEnvironmentBlock at 0x060 is 0x{PEB:x}; LastErrorValue at 0x068 "
        f"is 0; DeallocationStack at 0x1478 is 0x{DEALLOC:x}; TlsSlots, 64 entries, begin at 0x1480. The stack runs from "
        "StackBase down to DeallocationStack, 1 MB in all. The top 16 KB, four pages down to StackLimit, is committed; the "
        "4 KB page below StackLimit is the guard page; the rest of the megabyte is reserved but not committed and is drawn "
        f"compressed. The thread's stack pointer, 0x{RSP:x} in NtWaitForSingleObject, is 0x{SB - RSP:x} bytes below "
        "StackBase. When the stack touches the guard page, the memory manager commits it, moves the guard page one page "
        "down and lowers StackLimit.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">A thread\'s own page, and the stack it describes '
          '<tspan class="sub" dx="8">ledgerview.exe · thread 3 · TID 0e70</tspan></text>')
    d.add(f'<text class="sn" x="{TX}" y="{TT - 22}">TEB</text>')
    d.add(f'<text class="sq mono" x="{TX + 34}" y="{TT - 22}">{fmt(SELF)} · gs:[0x30]</text>')
    for i, (key, off, name, val) in enumerate(ROWS):
        y = row_y(i)
        hot = key == "limit"
        if key in FOCUS:
            d.add(f'<g id="{d.p}f-{key}">')
            d.add(f'<rect class="hit" x="{TX}" y="{y}" width="{TW}" height="{RH}"/>', 4)
        d.add(f'<rect class="{"row-a" if hot else "row"}" x="{TX + .5}" y="{y + .5}" width="{TW - 1}" height="{RH}"/>', 4)
        if hot:
            d.add(f'<line class="top-a" x1="{TX + .5}" y1="{y + 1}" x2="{TX + TW - .5}" y2="{y + 1}"/>', 4)
        d.add(f'<text class="fo mono" x="{TX + 8}" y="{y + 17}">+0x{off:03x}</text>', 4)
        d.add(f'<text class="{"fn-a" if hot else "fn"}" x="{TX + 68}" y="{y + 17}">{esc(name)}</text>', 4)
        vcls = "fv-a" if hot else ("fv-q" if key == "slots" else "fv")
        d.add(f'<text class="{vcls} {"" if key == "slots" else "mono"}" x="{TX + TW - 8}" y="{y + 17}" '
              f'text-anchor="end">{esc(fmt(val) if key not in ("cid", "err", "slots") else val)}</text>', 4)
        if key in FOCUS:
            d.add('</g>')
    # the offset break between +0x068 and +0x1478
    by = row_y(7) - GAP / 2
    d.add(f'<path class="ln" d="M{TX + 20} {by - 4} l8 8 M{TX + 30} {by - 4} l8 8"/>')

    # the stack region
    d.add(f'<text class="sn" x="{SX}" y="{TT - 22}">Stack</text>')
    d.add(f'<text class="sq" x="{SX + 42}" y="{TT - 22}">grows down from StackBase</text>')
    d.add(f'<rect class="com" x="{SX + .5}" y="{ST + .5}" width="{SW - 1}" height="{SC - ST}"/>')
    for k in range(1, COMMIT // PAGE):
        d.add(f'<line class="pg" x1="{SX + 1}" y1="{ST + k * PX}" x2="{SX + SW - 1}" y2="{ST + k * PX}"/>')
    d.add(f'<rect class="grd" x="{SX + .5}" y="{SC + .5}" width="{SW - 1}" height="{PX}"/>')
    d.add(f'<rect class="res" x="{SX + .5}" y="{SG + .5}" width="{SW - 1}" height="{SD - SG}"/>')
    my = (SG + SD) / 2
    for dx in (-8, 4):
        d.add(f'<path class="brk" d="M{SX - 6} {my + dx} L{SX + SW + 6} {my + dx - 8} v4 L{SX - 6} {my + dx + 4} z"/>')
    # rsp inside the committed part
    ry = ST + (SB - RSP) / PAGE * PX
    d.add(f'<line class="sp" x1="{SX - 4}" y1="{ry:.1f}" x2="{SX + SW + 4}" y2="{ry:.1f}"/>')
    d.add(f'<text class="lb mono" x="{LBX}" y="{ry + 4:.1f}">rsp {fmt(RSP)}</text>')
    d.add(f'<text class="lb" x="{LBX}" y="{ST + 2 * PX + 4}">committed · 16 KB</text>')
    d.add(f'<text class="lq" x="{LBX}" y="{ST + 2 * PX + 18}">four 4 KB pages, to scale</text>')
    d.add(f'<text class="lb-a" x="{LBX}" y="{SC + PX / 2 + 4}">guard page · 4 KB</text>')
    d.add(f'<text class="lb" x="{LBX}" y="{my - 2}">reserved, not committed</text>')
    d.add(f'<text class="lq" x="{LBX}" y="{my + 12}">{(RESERVE - COMMIT - PAGE) // 1024} KB, not to scale</text>')

    # TEB fields -> boundaries
    for key, target, hot in (("base", ST, False), ("limit", SC, True), ("dealloc", SD, False)):
        i = [r[0] for r in ROWS].index(key)
        y0 = row_y(i) + RH / 2
        x0, x1 = TX + TW, SX - 3
        d.add(f'<path class="{"ln-a" if hot else "ln"}" d="M{x0} {y0} C{x0 + 34} {y0}, {x1 - 34} {target}, {x1 - 5} {target}"/>')
        d.add(f'<path class="{"arw-a" if hot else "arw"}" d="M{x1} {target} l-6 -3.5 v7 z"/>')

    ry = max(row_y(8) + RH, SD) + 40
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">StackLimit is the moving edge. </tspan>'
          'Touch the guard page and the memory manager commits it,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">moves the guard one page down and lowers StackLimit — the program never sees it.</text>')
    return ry + 20


CARDS = {
    "base": ("StackBase", fmt(SB), [
        ("offset", "+0x008", "NT_TIB, the start of the TEB", False),
        ("is", "the highest stack address", "frames are pushed below it", True),
        ("rsp now", f"0x{SB - RSP:x} below it", "in NtWaitForSingleObject", False)]),
    "limit": ("StackLimit", fmt(SL), [
        ("offset", "+0x010", "the lowest committed address", False),
        ("below it", "one guard page", "touching it commits a new page", True),
        ("moves", "down a page at a time", "until the 1 MB reservation ends", False)]),
    "peb": ("ProcessEnvironmentBlock", fmt(PEB), [
        ("offset", "+0x060", "gs:[0x60] reads it", True),
        ("shared", "by all four threads", "one PEB per process", False),
        ("TEBs", "PEB + 0x1000, then every 0x2000", "two pages each on x64", False)]),
    "tlsp": ("ThreadLocalStoragePointer", fmt(dtv("ThreadLocalStoragePointer")), [
        ("offset", "+0x058", "static TLS, per module", True),
        ("indexed by", "each module's _tls_index", "set by the loader", False),
        ("dynamic TLS", "TlsSlots at +0x1480", "64 slots, TlsAlloc", False)]),
    "dealloc": ("DeallocationStack", fmt(DEALLOC), [
        ("offset", "+0x1478", "the bottom of the reservation", False),
        ("StackBase minus it", f"0x{RESERVE:x}", "the default 1 MB reserve", True),
        ("past it", "STATUS_STACK_OVERFLOW", "no reservation left to commit", False)]),
}
NOTCH = {"base": SX + SW / 2, "limit": SX + SW / 2 - 20, "peb": TX + TW / 2, "tlsp": TX + TW / 2 - 40,
         "dealloc": SX + SW / 2 + 20}


def static():
    d = Doc(SLUG, "tsm-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "tsm-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a TEB field, or Tab to it, to see what it holds.")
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
                 emphasis="StackLimit and the guard page below it: the edge that moves as the stack grows",
                 resting="the nine TEB fields and the stack region with rsp marked (static asset)",
                 a11y={"static": {"title_id": "tsm-s-title", "desc_id": "tsm-s-desc"},
                       "interactive": {"title_id": "tsm-i-title", "desc_id": "tsm-i-desc",
                                       "fields": "five TEB fields, keyboard focusable"}},
                 facts={"source": "the note's ~*, ~3k, !teb, dt ntdll!_TEB, !thread, dqs and breakpoint output; the loader, "
                                  "native API and imports notes for the PEB, the stub layout, the image base and module ranges",
                        "model": "x64 _TEB offsets from public ntdll symbols; default 1 MB stack reserve, 4 KB pages",
                        "omitted": "the 1004 KB uncommitted part is compressed (break marks); other TEB fields",
                        "verified": ("The generator asserts the TEB offsets, !teb and dt agreement, Self/ClientId against ~*, "
                                     "TEB spacing from the loader note's PEB, a 1 MB reserve with 16 KB committed, every "
                                     "Child-SP inside the committed part, return addresses in the imports note's module "
                                     "ranges, the stub's ret at +0x14 from the native API note, and the TLS directory, "
                                     "callback array and breakpoint against the image base.")})
    for f in out:
        print("wrote", f.relative_to(ROOT))


if __name__ == "__main__":
    main()

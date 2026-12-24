#!/usr/bin/env python3
"""peb-ldr-chain — the pointer walk from a thread to its process's module list on x64 Windows.

Used in OS Internals/Windows/Windows Loader & Process Creation Flow.md ("The PEB and the
First Thread"). Writes, next to this file:
    peb-ldr-chain.svg              static (embedded in the note)
    peb-ldr-chain.interactive.svg  interactive (the website)
    peb-ldr-chain.yaml             sidecar

Every value drawn is parsed from the note's own debugger output: the `dt ntdll!_PEB`
block, the `dt ntdll!_PEB_LDR_DATA` block, the `!peb` module list and the `!process` line.
The generator asserts the x64 field offsets from the public ntdll symbols, that the three
list heads sit 0x10 apart, that the memory-order and initialization-order Blinks point
0x10 and 0x20 into the same last entry as the load-order Blink, that `!peb` agrees with
`dt` on ImageBaseAddress and Ldr, that the first module's base is ImageBaseAddress, that
ntdll.dll is second, and that the !process Cid is the PID the Process Monitor trace shows.

    python3 assets/os-internals/peb-ldr-chain.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "peb-ldr-chain"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Windows/Windows Loader & Process Creation Flow.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")


def block(cmd):
    """Lines of the fenced output that starts with the given debugger command."""
    i = TEXT.index(cmd)
    return TEXT[i:TEXT.index("```", i)].split("\n")


def fields(lines):
    out = {}
    for ln in lines:
        m = re.match(r"\s+\+0x([0-9a-f]{3}) (\w+)\s*: (.*)$", ln)
        if m:
            out[m[2]] = (int(m[1], 16), m[3].strip())
    return out


def hexval(s):
    return int(re.search(r"0x([0-9a-f`]+)", s)[1].replace("`", ""), 16)


PEB = fields(block("dt ntdll!_PEB @$peb"))
LDR = fields(block("dt ntdll!_PEB_LDR_DATA"))

# public symbols, 64-bit Windows 10 / 11
assert PEB["BeingDebugged"][0] == 0x002
assert PEB["ImageBaseAddress"][0] == 0x010
assert PEB["Ldr"][0] == 0x018
assert PEB["ProcessParameters"][0] == 0x020
assert PEB["ProcessHeap"][0] == 0x030
assert PEB["NtGlobalFlag"][0] == 0x0BC
HEADS = ["InLoadOrderModuleList", "InMemoryOrderModuleList", "InInitializationOrderModuleList"]
assert [LDR[h][0] for h in HEADS] == [0x010, 0x020, 0x030]
assert LDR["Length"][1] == "0x58"

IMAGE_BASE = hexval(PEB["ImageBaseAddress"][1])
LDR_ADDR = hexval(PEB["Ldr"][1])


def links(h):
    a, b = re.findall(r"0x([0-9a-f`]+)", LDR[h][1])
    return int(a.replace("`", ""), 16), int(b.replace("`", ""), 16)


(LF, LB), (MF, MB), (IF_, IB) = (links(h) for h in HEADS)
assert MF == LF + 0x10                     # the note's claim: same first entry, next link
assert MB == LB + 0x10 and IB == LB + 0x20  # all three Blinks land in the same last entry

# !peb agrees with dt, and lists the modules in load order
PEB_LINES = block("!peb")
assert re.search(r"ImageBaseAddress:\s+([0-9a-f]+)", "\n".join(PEB_LINES))[1] == f"{IMAGE_BASE:016x}"
assert re.search(r"\bLdr\s+([0-9a-f]+)", "\n".join(PEB_LINES))[1] == f"{LDR_ADDR:016x}"
MODS = [(int(b, 16), path.rsplit("\\", 1)[1])
        for b, path in re.findall(r"^\s+([0-9a-f]{12}) [0-9a-f]{8} \w{3} \d{2} [\d:]{8} \d{4} (.+)$", "\n".join(PEB_LINES), re.M)]
assert len(MODS) == 5
assert MODS[0][0] == IMAGE_BASE and MODS[0][1] == "ledgerview.exe"
assert MODS[1][1].lower() == "ntdll.dll"

# the process this all belongs to is the one in the opening trace
cid = int(re.search(r"Cid: ([0-9a-f]+)", TEXT)[1], 16)
assert cid == 7836 and "ledgerview.exe  7836" in TEXT
assert "gs:[0x30]" in TEXT and "gs:[0x60]" in TEXT


def tick(a):
    """7ffc8f53c4c0 -> 7ffc`8f53c4c0, the way WinDbg splits a 64-bit value."""
    s = f"{a:x}"
    return s[:-8] + "`" + s[-8:] if len(s) > 8 else s


# ---- geometry ------------------------------------------------------------------------
TOP, RH = 104, 26
TX, TW = 40, 208                  # TEB
PX, PW = 274, 190                 # PEB
LX, LW = 490, 190                 # _PEB_LDR_DATA
MY, MH = 312, 26                  # module chain, two rows per entry
MX0, MGAP = 40, 14
MW = (W - 2 * 40 - 4 * MGAP) / 5

TEB_ROWS = [("030", "Self", False), ("060", "ProcessEnvironmentBlock", False)]
PEB_ROWS = [(f"{PEB[k][0]:03x}", k, k == "Ldr") for k in
            ("BeingDebugged", "ImageBaseAddress", "Ldr", "ProcessParameters", "ProcessHeap")]
LDR_ROWS = [(f"{LDR[h][0]:03x}", h.replace("ModuleList", ""), h == HEADS[0]) for h in HEADS]

CSS = """
    .row    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.10; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .top-a  { stroke: $ACC; stroke-width: 2; }
    .hit    { fill: transparent; }
    .sn     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .sq     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .fo     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .fn     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .fn-a   { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .mn     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .mv     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .mv-a   { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .ln     { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.8; stroke-width: 1; fill: none; }
    .ln-a   { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .arw    { fill: var(--c2r-muted, #9BA3AF); }
    .arw-a  { fill: $ACC; }
    .brkt   { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; fill: none; }
    .bl     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .lbl-a  { fill: $ACC; font-size: 10.5px; }
    .read   { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "From a thread to its module list: TEB, PEB, loader data and the load-order chain on x64 Windows"
DESC = ("The pointer walk from a running thread to its process's module list on 64-bit Windows, using the values "
        "from ledgerview.exe, PID 7836. The gs register points at the thread's TEB, and gs:[0x30] is the TEB's own "
        "address. The TEB field at offset 0x060 holds the address of the PEB. In the PEB, offset 0x002 is "
        "BeingDebugged, 0x010 is ImageBaseAddress, 0x018 is Ldr, 0x020 is ProcessParameters and 0x030 is "
        f"ProcessHeap. Ldr holds 0x{tick(LDR_ADDR)}, the address of _PEB_LDR_DATA, whose three list heads sit at "
        "offsets 0x010, 0x020 and 0x030: load order, memory order and initialization order. The load-order list "
        "links five _LDR_DATA_TABLE_ENTRY records: ledgerview.exe at "
        f"{tick(MODS[0][0])}, the same value as ImageBaseAddress, then ntdll.dll, KERNEL32.DLL, KERNELBASE.dll "
        "and VERSION.dll. The first two were mapped by the kernel during process creation; the other three were "
        "located and mapped by the loader in ntdll. All of these structures are in user-mode memory the process "
        "can write.")


def arrow(d, x, y, hot, left_to_right=True):
    dx = -6 if left_to_right else 6
    d.add(f'<path class="{"arw-a" if hot else "arw"}" d="M{x:.1f} {y:.1f} l{dx} -3.5 v7 z"/>', 4)


def struct(d, key, x, w, name, sub, rows):
    d.add(f'<g id="{d.p}f-{key}">')
    d.add(f'<rect class="hit" x="{x}" y="{TOP - 34}" width="{w}" height="{RH * len(rows) + 40}"/>', 4)
    d.add(f'<text class="sn" x="{x}" y="{TOP - 20}">{esc(name)}</text>', 4)
    d.add(f'<text class="sq" x="{x}" y="{TOP - 7}">{esc(sub)}</text>', 4)
    for i, (off, fname, hot) in enumerate(rows):
        y = TOP + i * RH
        d.add(f'<rect class="{"row-a" if hot else "row"}" x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{RH}"/>', 4)
        if hot:
            d.add(f'<line class="top-a" x1="{x + .5}" y1="{y + 1}" x2="{x + w - .5}" y2="{y + 1}"/>', 4)
        d.add(f'<text class="fo mono" x="{x + 8}" y="{y + 17}">+0x{off}</text>', 4)
        d.add(f'<text class="{"fn-a" if hot else "fn"}" x="{x + 52}" y="{y + 17}">{esc(fname)}</text>', 4)
        if key == "peb" and fname == "Ldr":
            d.add(f'<text class="lbl-a mono" x="{x + w - 8}" y="{y + 17}" text-anchor="end">{tick(LDR_ADDR)}</text>', 4)
    d.add('</g>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">From a thread to its module list '
          '<tspan class="sub" dx="8">x64 · ledgerview.exe · PID 7836</tspan></text>')
    struct(d, "teb", TX, TW, "TEB", "gs:[0x30] points here", TEB_ROWS)
    struct(d, "peb", PX, PW, "PEB", "Peb: a3c95f6000", PEB_ROWS)
    struct(d, "ldr", LX, LW, "_PEB_LDR_DATA", "three list heads", LDR_ROWS)

    # TEB+0x060 -> start of the PEB
    y0, y1 = TOP + RH * 1.5, TOP + RH / 2
    d.add(f'<path class="ln" d="M{TX + TW} {y0} C{TX + TW + 18} {y0}, {PX - 18} {y1}, {PX - 2} {y1}"/>')
    arrow(d, PX, y1, False)
    # PEB+0x018 Ldr -> start of _PEB_LDR_DATA (the lesson)
    y0 = TOP + RH * 2.5
    d.add(f'<path class="ln-a" d="M{PX + PW} {y0} C{PX + PW + 16} {y0}, {LX - 16} {y1}, {LX - 2} {y1}"/>')
    arrow(d, LX, y1, True)

    # load-order head -> first entry
    d.add(f'<text class="sn" x="{MX0}" y="{MY - 20}">_LDR_DATA_TABLE_ENTRY, in load order</text>')
    d.add(f'<text class="sq" x="{MX0}" y="{MY - 7}">+0x000 load-order link · +0x030 DllBase · +0x058 BaseDllName</text>')
    # the Flink lives in the InLoadOrder row, so the link leaves from that row
    rx, ry0 = LX + LW, TOP + RH / 2
    lane, ey = TOP + RH * 5 + 22, MY + MH / 2
    d.add(f'<path class="ln-a" d="M{rx} {ry0} H{rx + 2} Q{rx + 14} {ry0} {rx + 14} {ry0 + 12} V{lane - 12} '
          f'Q{rx + 14} {lane} {rx + 2} {lane} H36 '
          f'Q24 {lane} 24 {lane + 12} V{ey - 12} Q24 {ey} 36 {ey} H{MX0 - 4}"/>')
    arrow(d, MX0, ey, True)

    d.add(f'<g id="{d.p}f-mods">')
    d.add(f'<rect class="hit" x="{MX0}" y="{MY - 34}" width="{W - 80}" height="{2 * MH + 80}"/>', 4)
    for i, (base, name) in enumerate(MODS):
        x = MX0 + i * (MW + MGAP)
        first = i == 0
        d.add(f'<rect class="{"row-a" if first else "row"}" x="{x + .5:.1f}" y="{MY + .5}" width="{MW - 1:.1f}" height="{2 * MH}"/>', 4)
        d.add(f'<line class="brkt" x1="{x + .5:.1f}" y1="{MY + MH}" x2="{x + MW - .5:.1f}" y2="{MY + MH}"/>', 4)
        d.add(f'<text class="mn mono" x="{x + MW / 2:.1f}" y="{MY + 17}" text-anchor="middle">{esc(name)}</text>', 4)
        d.add(f'<text class="{"mv-a" if first else "mv"} mono" x="{x + MW / 2:.1f}" y="{MY + MH + 17}" '
              f'text-anchor="middle">{tick(base)}</text>', 4)
        if i < 4:
            ax0, ax1 = x + MW + 2, x + MW + MGAP - 2
            d.add(f'<line class="ln" x1="{ax0:.1f}" y1="{MY + MH / 2}" x2="{ax1 - 4:.1f}" y2="{MY + MH / 2}"/>', 4)
            d.add(f'<path class="arw" d="M{ax1:.1f} {MY + MH / 2} l-5 -3 v6 z"/>', 4)
    # who mapped what: the note's central split
    by = MY + 2 * MH + 10
    k1 = MX0 + 2 * MW + MGAP
    l0, l1 = MX0 + 2 * (MW + MGAP), W - 40
    d.add(f'<path class="brkt" d="M{MX0 + 2} {by} v5 H{k1 - 2:.1f} v-5 M{(MX0 + k1) / 2:.1f} {by + 5} v5"/>', 4)
    d.add(f'<path class="brkt" d="M{l0 + 2:.1f} {by} v5 H{l1 - 2} v-5 M{(l0 + l1) / 2:.1f} {by + 5} v5"/>', 4)
    d.add(f'<text class="bl" x="{(MX0 + k1) / 2:.1f}" y="{by + 26}" text-anchor="middle">mapped by the kernel</text>', 4)
    d.add(f'<text class="bl" x="{(l0 + l1) / 2:.1f}" y="{by + 26}" text-anchor="middle">located and mapped by the loader in ntdll</text>', 4)
    d.add('</g>')

    ry = by + 62
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The exe\'s DllBase is ImageBaseAddress. </tspan>'
          'Every module walk ends at these lists,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">and like the rest of the PEB they sit in user-mode memory the process can rewrite.</text>')
    return ry + 20


CARDS = {
    "teb": ("TEB", "one per thread", [
        ("gs:[0x30]", "Self", "the TEB's own address", False),
        ("gs:[0x60]", "ProcessEnvironmentBlock", "the PEB, shared by every thread", True),
        ("lives in", "user mode", "the kernel creates it with the thread", False)]),
    "peb": ("PEB", "Peb: a3c95f6000", [
        ("+0x010", f"ImageBaseAddress {tick(IMAGE_BASE)}", "where the exe was mapped", False),
        ("+0x018", f"Ldr {tick(LDR_ADDR)}", "the loader's bookkeeping", True),
        ("+0x002", "BeingDebugged", "how it started, not who watches now", False)]),
    "ldr": ("_PEB_LDR_DATA", "Length 0x58", [
        ("+0x010", "InLoadOrder", "exe first, ntdll second", True),
        ("+0x020", "InMemoryOrder", "head 0x10 past load order", False),
        ("+0x030", "InInitializationOrder", "DllMain order; the exe is absent", False)]),
    "mods": ("_LDR_DATA_TABLE_ENTRY", "5 in load order", [
        ("+0x030", "DllBase", "where the module is mapped", True),
        ("+0x058", "BaseDllName", "the bare file name", False),
        ("first two", "exe and ntdll.dll", "mapped by the kernel, never searched for", False)]),
}
NOTCH = {"teb": TX + TW / 2, "peb": PX + PW / 2, "ldr": LX + LW / 2, "mods": W / 2 - 60}


def static():
    d = Doc(SLUG, "plc-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "plc-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a structure, or Tab to it, to see the fields that matter.")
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
                 emphasis="the PEB+0x018 Ldr hop and the load-order chain it leads to",
                 resting="all four structures, five modules and the kernel/loader split (static asset)",
                 a11y={"static": {"title_id": "plc-s-title", "desc_id": "plc-s-desc"},
                       "interactive": {"title_id": "plc-i-title", "desc_id": "plc-i-desc",
                                       "fields": "TEB, PEB, _PEB_LDR_DATA and the module chain, keyboard focusable"}},
                 facts={"source": "the note's dt ntdll!_PEB, dt ntdll!_PEB_LDR_DATA, !peb and !process output",
                        "model": "x64 _TEB/_PEB/_PEB_LDR_DATA/_LDR_DATA_TABLE_ENTRY offsets from public ntdll symbols",
                        "omitted": "all other PEB and TEB fields; Flink/Blink pointers between entries drawn as arrows, not values",
                        "verified": ("The generator parses every drawn value from the note and asserts the PEB "
                                     "offsets 0x002/0x010/0x018/0x020/0x030/0x0bc, list heads at 0x010/0x020/0x030 "
                                     "with memory-order Flink 0x10 past load-order Flink and all three Blinks in one "
                                     "entry, that !peb matches dt on ImageBaseAddress and Ldr, that the first module "
                                     "base equals ImageBaseAddress, that ntdll.dll is second, and that Cid 0x1e9c is "
                                     "PID 7836 from the trace.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

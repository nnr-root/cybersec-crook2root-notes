#!/usr/bin/env python3
"""access-violation-record — reading a 0xC0000005 exception: the two parameters that say what and where.

Used in OS Internals/Windows/Windows Diagnostics Crash Dumps & Performance.md ("Crash
Dumps & Bugchecks"). Writes, next to this file:
    access-violation-record.svg              static (embedded in the note)
    access-violation-record.interactive.svg  interactive (the website)
    access-violation-record.yaml             sidecar

The exception record, the faulting instruction and the register are parsed from the
note's WinDbg session. The generator reads the two parameters the way the debugger
documents them — Parameter[0] is the access type (0 read, 1 write, 8 DEP execute) and
Parameter[1] is the attempted address — decodes the faulting instruction's `[rcx+18h]`
against rcx = 0, and asserts the arithmetic the note draws its conclusion from: 0 + 0x18
is the attempted address 0x18, a null base plus a field offset, so the fault is a
null-pointer field dereference rather than a wild address.

    python3 assets/os-internals/access-violation-record.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "access-violation-record"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Windows/Windows Diagnostics Crash Dumps & Performance.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

CODE = re.search(r"ExceptionCode: ([0-9a-f]{8}) \(Access violation\)", TEXT)[1]
P0 = int(re.search(r"Parameter\[0\]: ([0-9A-Fa-f]{16})", TEXT)[1], 16)
P1 = int(re.search(r"Parameter\[1\]: ([0-9A-Fa-f]{16})", TEXT)[1], 16)
RCX = int(re.search(r"rcx=([0-9a-f]{16})", TEXT)[1], 16)
FIELD = int(re.search(r"\[rcx\+([0-9a-f]+)h\]", TEXT)[1], 16)
assert CODE == "c0000005" and P0 == 0 and P1 == 0x18 and RCX == 0 and FIELD == 0x18
assert RCX + FIELD == P1                                # base + offset == the attempted address
# decode the instruction bytes independently of the disassembly text: 48 8B 41 18
INSN = bytes.fromhex(re.search(r"`1200102a ([0-9a-f]+)\s+mov rax,qword ptr \[rcx\+", TEXT)[1])
rex, opc, modrm, disp8 = INSN
assert rex == 0x48 and opc == 0x8B                      # REX.W + MOV r64, r/m64
assert (modrm >> 6, (modrm >> 3) & 7, modrm & 7) == (1, 0, 1)   # mod=01 disp8, reg=rax, rm=rcx
assert disp8 == FIELD

ACCESS = {0: ("read", "the page could not be read"), 1: ("write", "the page could not be written"),
          8: ("execute", "DEP blocked execution from a data page")}
assert P0 in ACCESS

# the exception-record fields, in order, with the value each carries
FIELDS = [
    ("code", "ExceptionCode", f"0x{CODE}", "access violation"),
    ("p0", "Parameter[0]", f"0x{P0:016X}", f"access type: {ACCESS[P0][0]}"),
    ("p1", "Parameter[1]", f"0x{P1:016X}", "the address it tried to touch"),
]

# ---- geometry ------------------------------------------------------------------------
X0 = 40
ROWY = 96
RH = 40
LBLW = 150
VALX = 200

CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .row-a   { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .hit     { fill: transparent; }
    .fl      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .fv      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; }
    .fv-a    { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .fq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .box     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .box-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .op      { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .eqn     { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .eql     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .arw     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; fill: none; }
    .arh     { fill: var(--c2r-muted, #9BA3AF); }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Reading an access-violation record: parameter 0 is what, parameter 1 is where, and rcx says why"
DESC = ("The 0xC0000005 exception record from the note's crash dump. The exception code names an access violation; "
        "the two parameters carry the detail. Parameter 0 is 0, the access type, which means a read — 1 would be a "
        "write and 8 an execute blocked by DEP. Parameter 1 is 0x18, the address the code tried to read. The "
        "faulting instruction reads the qword at rcx plus 0x18, and rcx holds 0, so the attempted address is 0 plus "
        "0x18, a null base pointer with a field offset of 0x18. That makes the fault a null-pointer field "
        "dereference, not a wild address: a member was read through an object pointer that was null.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">What a crash record actually says '
          '<tspan class="sub" dx="8">0xC0000005 · the two parameters, decoded</tspan></text>')
    for r, (key, label, val, why) in enumerate(FIELDS):
        y = ROWY + r * RH
        hot = key in ("p0", "p1")
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="{"row-a" if hot else "row"} hl" x="{X0 + .5}" y="{y + .5}" width="{W - 80}" height="{RH - 8}" rx="5"/>', 4)
        d.add(f'<text class="fl mono" x="{X0 + 14}" y="{y + 21}">{esc(label)}</text>', 4)
        d.add(f'<text class="{"fv-a" if hot else "fv"} mono" x="{VALX}" y="{y + 21}">{esc(val)}</text>', 4)
        d.add(f'<text class="fq" x="{VALX + 168}" y="{y + 21}">{esc(why)}</text>', 4)
        d.add('</g>')
    # the decode: rcx + 0x18 = 0x18
    dy = ROWY + len(FIELDS) * RH + 30
    d.text(X0, dy - 12, "the faulting instruction: mov rax, qword ptr [rcx+18h]", "fq")
    parts = [("rcx", f"0x{RCX:016X}", "0", "rcx: the base pointer, null"),
             ("off", f"0x{FIELD:X}", "0x18", "the field offset in [rcx+18h]"),
             ("addr", f"0x{P1:X}", "0x18", "= Parameter[1]")]
    bx = X0
    bw = 150
    for i, (k, expr, _, cap) in enumerate(parts):
        hot = k == "addr"
        d.add(f'<rect class="{"box-a" if hot else "box"}" x="{bx + .5}" y="{dy + .5}" width="{bw}" height="44" rx="4"/>')
        d.add(f'<text class="{"fv-a" if hot else "fv"} mono" x="{bx + bw / 2}" y="{dy + 22}" text-anchor="middle">{esc(expr)}</text>')
        d.add(f'<text class="eql" x="{bx + bw / 2}" y="{dy + 37}" text-anchor="middle">{esc(cap)}</text>')
        if i < len(parts) - 1:
            mx = bx + bw + 14
            d.text(mx, dy + 27, "+" if i == 0 else "=", "op", "middle")
        bx += bw + 28
    ry = dy + 84
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A read at 0x18 is not a random address; it is field +0x18 of a null pointer. </tspan></text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">The record gives the operation and the address; the register shows the base pointer was null.</text>')
    return ry + 20


CARDS = {
    "code": ("ExceptionCode", f"0x{CODE}", [
        ("means", "access violation", "the thread touched memory it could not", False),
        ("detail", "in the two parameters", "the code alone is not the diagnosis", True)]),
    "p0": ("Parameter[0]", "the access type", [
        ("0", "read", "this record", True),
        ("1", "write", "the page could not be written", False),
        ("8", "execute", "DEP blocked a data page", False)]),
    "p1": ("Parameter[1]", f"0x{P1:016X}", [
        ("is", "the attempted address", "not where the code was", False),
        ("here", "0x18", "small: a low field offset, not a real object", True),
        ("with rcx = 0", "null base + 0x18", "a field of a null pointer", True)]),
}


def static():
    d = Doc(SLUG, "avr-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "avr-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see what it tells the analyst.")
    drawer(d, ct, ch, CARDS, {"code": 120, "p0": 300, "p1": 480})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the two parameters and the rcx+0x18 decode",
                 resting="the exception record and the address decode (static asset)",
                 a11y={"static": {"title_id": "avr-s-title", "desc_id": "avr-s-desc"},
                       "interactive": {"title_id": "avr-i-title", "desc_id": "avr-i-desc",
                                       "fields": "the exception code and two parameters, keyboard focusable"}},
                 facts={"source": "the note's WinDbg exception record, faulting instruction and rcx register",
                        "model": "Parameter[0] access type (0 read, 1 write, 8 DEP execute); Parameter[1] attempted address",
                        "verified": ("The generator asserts the code is c0000005, P0 = 0, P1 = 0x18, rcx = 0 and the "
                                     "instruction's field offset 0x18 (bytes 48 8B 41 18 decoded as REX.W MOV rax, [rcx+disp8]), so rcx + 0x18 equals the attempted address.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

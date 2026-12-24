#!/usr/bin/env python3
"""ntdll-syscall-stub — the 24 bytes of ntdll!NtCreateFile, original and inline-hooked, to scale.

Used in OS Internals/Windows/Windows Native API & System Calls.md ("Why Security Products
Watch ntdll, and Where That Stops"). Writes, next to this file:
    ntdll-syscall-stub.svg              static (embedded in the note)
    ntdll-syscall-stub.interactive.svg  interactive (the website)
    ntdll-syscall-stub.yaml             sidecar

Every byte drawn is parsed from the note's own WinDbg output. The generator decodes each
instruction of the `u ntdll!NtCreateFile L8` listing from its bytes and asserts the
mnemonic WinDbg printed (mov r10,rcx; mov eax,imm32; test byte [disp32],imm8; jne rel8;
syscall; ret; int 2Eh; ret), that each address follows the previous one by its length,
and that the jne target is the int 2Eh path. It parses `!chkimg -d ntdll`, asserts the
original bytes are the stub's first five and that the replacement is e9 + rel32 whose
target equals the hooked `u` listing. It also asserts the note's KiServiceTable decode
(entry >> 4 lands on nt!NtCreateFile, low nibble 7 = 11 arguments - 4 in registers), that
NtOpenProcess and NtQueryInformationProcess sit 0x20 bytes per service number away, and
that the stub lies inside the `lm m ntdll` range.

    python3 assets/os-internals/ntdll-syscall-stub.py
"""
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "ntdll-syscall-stub"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Windows/Windows Native API & System Calls.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")


def addr(s):
    return int(s.replace("`", ""), 16)


def block(cmd):
    i = TEXT.index(cmd)
    return TEXT[i:TEXT.index("```", i)]


# ---- the original stub ---------------------------------------------------------------
LIST = re.findall(r"^([0-9a-f]{8}`[0-9a-f]{8}) ([0-9a-f]+)\s+(\S.*)$", block("u ntdll!NtCreateFile L8"), re.M)
assert len(LIST) == 8
STUB = addr(LIST[0][0])
INSNS = [(addr(a), bytes.fromhex(h), re.sub(r"\s+", " ", m).strip()) for a, h, m in LIST]
RAW = b"".join(b for _, b, _ in INSNS)
assert len(RAW) == 24

pc = STUB
for a, b, _ in INSNS:
    assert a == pc, (hex(a), hex(pc))
    pc += len(b)


def decode(a, b):
    if b == bytes.fromhex("4c8bd1"):
        return "mov r10,rcx"
    if b[0] == 0xB8 and len(b) == 5:
        return f"mov eax,{struct.unpack('<I', b[1:])[0]:x}h"
    if b[:3] == bytes.fromhex("f60425") and len(b) == 8:
        disp, imm = struct.unpack("<I", b[3:7])[0], b[7]
        return f"test byte ptr [SharedUserData+0x{disp - 0x7FFE0000:x} (00000000`{disp:08x})],{imm}"
    if b[0] == 0x75 and len(b) == 2:
        t = a + 2 + struct.unpack("b", b[1:])[0]
        return f"jne ntdll!NtCreateFile+0x{t - STUB:x} ({t >> 32:08x}`{t & 0xFFFFFFFF:08x})"
    if b == b"\x0f\x05":
        return "syscall"
    if b == b"\xc3":
        return "ret"
    if b == b"\xcd\x2e":
        return "int 2Eh"
    raise ValueError(b.hex())


for a, b, m in INSNS:
    assert decode(a, b) == m, (decode(a, b), m)
SSN = struct.unpack("<I", INSNS[1][1][1:])[0]
assert SSN == 0x55
assert INSNS[4][0] - STUB == 0x12            # syscall at +0x12, as the note's layout says
assert INSNS[3][0] + 2 + 3 == INSNS[6][0]    # jne lands on int 2Eh

# ---- the hook --------------------------------------------------------------------------
CHK = block("!chkimg -d ntdll")
rng = re.search(r"([0-9a-f]{16})-([0-9a-f]{16})\s+(\d+) bytes - ntdll!NtCreateFile", CHK)
assert int(rng[1], 16) == STUB and int(rng[2], 16) == STUB + 4 and int(rng[3]) == 5
orig, new = re.search(r"\[ ([0-9a-f ]+):([0-9a-f ]+) \]", CHK).groups()
ORIG, HOOK = bytes.fromhex(orig), bytes.fromhex(new)
assert ORIG == RAW[:5]
assert HOOK[0] == 0xE9
REL = struct.unpack("<i", HOOK[1:])[0]
TARGET = (STUB + 5 + REL) & 0xFFFFFFFFFFFFFFFF
hooked_u = re.search(r"([0-9a-f]{8}`[0-9a-f]{8}) e95b27fdbf\s+jmp\s+([0-9a-f]{8}`[0-9a-f]{8})", TEXT)
assert addr(hooked_u[1]) == STUB and addr(hooked_u[2]) == TARGET == 0x00007FFC4F440000
HOOKED = HOOK + RAW[5:]

# ---- the rest of the note's numbers ----------------------------------------------------
dd = re.search(r"dd nt!KiServiceTable\+0x55\*4 L1\n([0-9a-f]{8}`[0-9a-f]{8})\s+([0-9a-f]{8})", TEXT)
slot, entry = addr(dd[1]), int(dd[2], 16)
table = slot - SSN * 4
ln = re.search(r"\(([0-9a-f]{8}`[0-9a-f]{8})\)\s+nt!NtCreateFile ", TEXT)
assert table + (entry >> 4) == addr(ln[1])
assert entry & 0xF == 11 - 4
nop = re.search(r"([0-9a-f]{8}`[0-9a-f]{8}) 4c8bd1\s+mov\s+r10,rcx\n\S+ b826000000", TEXT)
assert STUB - addr(nop[1]) == (0x55 - 0x26) * 0x20 == 0x5E0
qip = re.search(r"NtQueryInformationProcess\+0x14:\n([0-9a-f]{8}`[0-9a-f]{8}) c3", TEXT)
assert addr(qip[1]) == STUB - (0x55 - 0x19) * 0x20 + 0x14
lm = re.search(r"^([0-9a-f]{8}`[0-9a-f]{8}) ([0-9a-f]{8}`[0-9a-f]{8})\s+ntdll", TEXT, re.M)
assert addr(lm[1]) <= STUB < addr(lm[2]) and STUB - addr(lm[1]) == 0x9D8A0

# ---- geometry ------------------------------------------------------------------------
CW, RH = 26, 30
X0 = (W - 24 * CW) / 2
R1, R2 = 112, 262
# key, first byte, length, mnemonic, note-line, focusable
GROUPS = [("r10", 0, 3, "mov r10, rcx", "", True),
          ("eax", 3, 5, f"mov eax, 0x{SSN:x}", "service number", True),
          ("test", 8, 8, "test [0x7ffe0308], 1", "SystemCall bit", True),
          ("jne", 16, 2, "jne", "", False),
          ("sys", 18, 2, "syscall", "", True),
          ("ret1", 20, 1, "ret", "", False),
          ("int", 21, 2, "int 2Eh", "", False),
          ("ret2", 23, 1, "ret", "", False)]

CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .cell-q  { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .ins     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .top-a   { stroke: $ACC; stroke-width: 2; }
    .cut     { stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 3 3; }
    .hit     { fill: transparent; }
    .bx      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .bx-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .bx-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .brk     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; fill: none; }
    .brk-a   { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .mn      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .mn-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .mq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .rl      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "ntdll!NtCreateFile, original and inline-hooked: a 5-byte jmp over the first one and a half instructions"
DESC = ("The 24 bytes of ntdll!NtCreateFile at 0x00007ffc8f46d8a0, drawn twice at the same scale, one cell per byte. "
        "The original reads 4c 8b d1, mov r10, rcx; b8 55 00 00 00, mov eax, 0x55, the service number; "
        "f6 04 25 08 03 fe 7f 01, test the SystemCall byte of KUSER_SHARED_DATA at 0x7ffe0308; 75 03, jne to the "
        "int 2Eh path; 0f 05, syscall, at offset 0x12; c3, ret; cd 2e, int 2Eh; c3, ret. The hooked copy, as "
        "!chkimg reports it, differs only in its first five bytes, e9 5b 27 fd bf: a jmp whose displacement "
        "0xbffd275b, added to the next address 0x00007ffc8f46d8a5, reaches 0x00007ffc4f440000 in the security "
        "product's DLL. The jmp covers mov r10, rcx and the first two bytes of the service-number instruction; the "
        "remaining nineteen bytes, including syscall, are unchanged.")


def strip(d, y, data, hooked):
    for i, byte in enumerate(data):
        x = X0 + i * CW
        if hooked:
            cls, tcls = ("cell-a", "bx-a") if i < 5 else ("cell-q", "bx-q")
        else:
            cls, tcls = "cell", "bx"
        d.add(f'<rect class="{cls}" x="{x + .5:.1f}" y="{y + .5}" width="{CW - 1}" height="{RH}"/>', 4)
        d.add(f'<text class="{tcls} mono" x="{x + CW / 2:.1f}" y="{y + 20}" text-anchor="middle">{byte:02x}</text>', 4)


def bracket(d, x0, x1, y, hot):
    cx = (x0 + x1) / 2
    d.add(f'<path class="{"brk-a" if hot else "brk"}" d="M{x0 + 3:.1f} {y} v5 H{x1 - 3:.1f} v-5 M{cx:.1f} {y + 5} v5"/>', 4)
    return cx


def drawing(d):
    d.add('<text class="title" x="40" y="42">One stub, two states '
          '<tspan class="sub" dx="8">ntdll!NtCreateFile · 24 bytes · offsets in hex</tspan></text>')
    d.add(f'<text class="rl" x="{X0}" y="{R1 - 30}">Original, as the file on disk has it</text>')
    d.add(f'<text class="rq mono" x="{X0 + 24 * CW}" y="{R1 - 30}" text-anchor="end">0x{STUB:016x}</text>')
    for key, b0, n, mn, sub, focus in GROUPS:
        x0, x1 = X0 + b0 * CW, X0 + (b0 + n) * CW
        d.add(f'<text class="off mono" x="{x0 + 2:.1f}" y="{R1 - 6}">+{b0:x}</text>')
        if focus:
            d.add(f'<g id="{d.p}f-{key}">')
            d.add(f'<rect class="hit" x="{x0:.1f}" y="{R1 - 4}" width="{x1 - x0:.1f}" height="{RH + 74}"/>', 4)
        for j, byte in enumerate(RAW[b0:b0 + n]):
            x = x0 + j * CW
            d.add(f'<rect class="cell" x="{x + .5:.1f}" y="{R1 + .5}" width="{CW - 1}" height="{RH}"/>', 4)
            d.add(f'<text class="bx mono" x="{x + CW / 2:.1f}" y="{R1 + 20}" text-anchor="middle">{byte:02x}</text>', 4)
        d.add(f'<rect class="ins" x="{x0 + .5:.1f}" y="{R1 + .5}" width="{x1 - x0 - 1:.1f}" height="{RH}"/>', 4)
        cx = bracket(d, x0, x1, R1 + RH + 8, False)
        ly = R1 + RH + (46 if key.startswith("ret") else 32)   # one-byte rets drop a line so labels separate
        d.add(f'<text class="{"mn-a" if key in ("eax", "sys") else "mn"} mono" x="{cx:.1f}" y="{ly}" '
              f'text-anchor="middle">{esc(mn)}</text>', 4)
        if sub:
            d.add(f'<text class="mq" x="{cx:.1f}" y="{R1 + RH + 46}" text-anchor="middle">{esc(sub)}</text>', 4)
        if focus:
            d.add('</g>')

    # the hooked copy
    d.add(f'<text class="rl" x="{X0}" y="{R2 - 30}">Hooked, as !chkimg reports it in memory</text>')
    d.add(f'<text class="rq mono" x="{X0 + 24 * CW}" y="{R2 - 30}" text-anchor="end">jmp 0x{TARGET:016x}</text>')
    d.add(f'<g id="{d.p}f-hook">')
    d.add(f'<rect class="hit" x="{X0:.1f}" y="{R2 - 4}" width="{5 * CW}" height="{RH + 60}"/>', 4)
    strip(d, R2, HOOKED, True)
    d.add(f'<line class="top-a" x1="{X0 + .5:.1f}" y1="{R2 + 1}" x2="{X0 + 5 * CW - .5:.1f}" y2="{R2 + 1}"/>', 4)
    cx = bracket(d, X0, X0 + 5 * CW, R2 + RH + 8, True)
    d.add(f'<text class="mn-a mono" x="{cx:.1f}" y="{R2 + RH + 32}" text-anchor="middle">jmp rel32</text>', 4)
    d.add(f'<text class="mq" x="{cx:.1f}" y="{R2 + RH + 46}" text-anchor="middle">5 bytes replaced</text>', 4)
    d.add('</g>')
    cx = bracket(d, X0 + 5 * CW, X0 + 24 * CW, R2 + RH + 8, False)
    d.add(f'<text class="mn" x="{cx:.1f}" y="{R2 + RH + 32}" text-anchor="middle">unchanged, syscall still at +12</text>')
    # where the overwrite ends: inside the service-number instruction
    cut = X0 + 5 * CW
    for y in (R1, R2):          # mark the boundary on both strips, never across a label
        d.add(f'<line class="cut" x1="{cut:.1f}" y1="{y - 4}" x2="{cut:.1f}" y2="{y + RH + 4}"/>')

    ry = R2 + RH + 86
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The overwrite ends inside mov eax, 0x55. </tspan>'
          'The hook needs control before the transition,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">so it takes the first bytes and leaves syscall alone. Unpatched stubs begin 4c 8b d1 b8.</text>')
    return ry + 20


CARDS = {
    "r10": ("mov r10, rcx", "4c 8b d1", [
        ("why", "syscall overwrites rcx", "with the return address", False),
        ("so", "argument 1 moves to r10", "where the kernel reads it", True),
        ("hooked", "overwritten", "the jmp starts here", False)]),
    "eax": (f"mov eax, 0x{SSN:x}", "b8 55 00 00 00", [
        ("imm32", f"0x{SSN:08x}", "little-endian 55 00 00 00", True),
        ("means", "service number", f"index 0x{SSN:x} in KiServiceTable", False),
        ("hooked", "first two bytes lost", "the 5-byte jmp ends mid-instruction", False)]),
    "test": ("test [0x7ffe0308], 1", "f6 04 25 08 03 fe 7f 01", [
        ("disp32", "0x7ffe0308", "KUSER_SHARED_DATA.SystemCall", True),
        ("imm8", "1", "the legacy-path bit", False),
        ("if set", "jne to int 2Eh", "otherwise fall through to syscall", False)]),
    "sys": ("syscall", "0f 05 at +0x12", [
        ("loads RIP", "IA32_LSTAR", "KiSystemCall64(Shadow)", True),
        ("saves", "RIP to rcx, RFLAGS to r11", "the reason for mov r10, rcx", False),
        ("returns", "NTSTATUS in rax", "then ret", False)]),
    "hook": ("jmp rel32", "e9 5b 27 fd bf", [
        ("rel32", f"0x{REL & 0xFFFFFFFF:08x}", f"signed: -0x{-REL:x}", False),
        ("target", f"0x{TARGET:016x}", "next RIP 0x...8a5 + rel32", True),
        ("covers", "mov r10 + half of mov eax", "found by !chkimg -d ntdll", False)]),
}
NOTCH = {"r10": X0 + 1.5 * CW, "eax": X0 + 5.5 * CW, "test": X0 + 12 * CW, "sys": X0 + 19 * CW,
         "hook": X0 + 2.5 * CW}


def static():
    d = Doc(SLUG, "nss-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "nss-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover an instruction, or Tab to it, to decode its bytes.")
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
                 emphasis="the five replaced bytes and where the overwrite ends inside the service-number instruction",
                 resting="both 24-byte strips with every instruction decoded (static asset)",
                 a11y={"static": {"title_id": "nss-s-title", "desc_id": "nss-s-desc"},
                       "interactive": {"title_id": "nss-i-title", "desc_id": "nss-i-desc",
                                       "fields": "four stub instructions and the jmp, keyboard focusable"}},
                 facts={"source": "the note's u ntdll!NtCreateFile L8, !chkimg -d ntdll, hooked u, dd/ln of KiServiceTable, "
                                  "u ntdll!NtOpenProcess, NtQueryInformationProcess and lm m ntdll output",
                        "model": "x64 ntdll system-call stub template, Windows 10/11; service numbers are build-specific",
                        "omitted": "the 8 bytes of alignment padding after each stub; the security product's handler",
                        "verified": ("The generator decodes all eight instructions from their bytes and asserts WinDbg's "
                                     "mnemonics, the address chain, the jne target and syscall at +0x12; asserts the "
                                     "!chkimg original bytes are the stub's first five and that e9 + rel32 reaches the "
                                     "hooked listing's target; and asserts the KiServiceTable decode, the 0x20-per-service "
                                     "stub spacing and the lm range.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

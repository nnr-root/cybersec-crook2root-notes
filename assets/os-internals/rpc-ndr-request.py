#!/usr/bin/env python3
"""rpc-ndr-request — the 64-byte NDR 2.0 request buffer of one LsSyncExport call, byte by byte.

Used in OS Internals/Windows/Windows ALPC & RPC.md ("Reading the Marshalled Arguments"). Writes,
next to this file:
    rpc-ndr-request.svg              static (embedded in the note)
    rpc-ndr-request.interactive.svg  interactive (the website)
    rpc-ndr-request.yaml             sidecar

Every byte drawn is parsed from the note's own `db` dump. The generator decodes the dump with
NDR 2.0 rules — maximum count, offset and actual count of a conformant varying string, the
UTF-16LE characters and terminator, 4-byte alignment, then the Flags argument — and asserts
the result against the call shown in the note, the IDL's opnum order, the RPC_MESSAGE fields
(BufferLength, ProcNum, DataRepresentation, the NDR 2.0 transfer-syntax GUID), the embed's alt
text and the arithmetic of the bad-stub-data example. It also checks the note's object
addresses: ObjectHeader offsets, one port address everywhere it appears, the \\RPC Control
parent against the handles note's root directory, the ledgerview.exe EPROCESS against the
loader note and r.okonkwo's SID against the AppContainer note.

    python3 assets/os-internals/rpc-ndr-request.py
"""
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "rpc-ndr-request"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
WIN = "OS Internals/Windows/"
NOTE = WIN + "Windows ALPC & RPC.md"
TEXT = (ROOT / NOTE).read_text(encoding="utf-8")
LOADER = (ROOT / (WIN + "Windows Loader & Process Creation Flow.md")).read_text(encoding="utf-8")
HANDLES = (ROOT / (WIN + "Windows Handles & Object Manager.md")).read_text(encoding="utf-8")
APPC = (ROOT / (WIN + "Windows AppContainer & Job Objects.md")).read_text(encoding="utf-8")

NDR20 = "8a885d04-1ceb-11c9-9fe8-08002b104860"
NDR64 = "71710533-beba-4937-8319-b5dbef9ccc36"

# ---- the dump ------------------------------------------------------------------------------
DUMP = re.findall(r"^000001c8`([0-9a-f]{8})  ((?:[0-9a-f]{2}[ -]){15}[0-9a-f]{2})  (.{16})$", TEXT, re.M)
BUF = b""
for k, (a, hexes, ascii_) in enumerate(DUMP):
    row = bytes(int(x, 16) for x in re.split(r"[ -]", hexes))
    assert ascii_ == "".join(chr(b) if 32 <= b < 127 else "." for b in row)
    if k:
        assert int(a, 16) == int(DUMP[0][0], 16) + 16 * k
    BUF += row
BASE = int(DUMP[0][0], 16)

# ---- RPC_MESSAGE and the IDL ------------------------------------------------------------------
msg = TEXT[TEXT.index("dt ledgersvc!_RPC_MESSAGE"):]
field = lambda n: re.search(rf"\+0x\w+ {n}\s+: (\S+)", msg)[1]  # noqa: E731
assert int(field("BufferLength"), 16) == len(BUF) == 64
assert int(field("Buffer").replace("`", ""), 16) & 0xFFFFFFFF == BASE
PROCNUM = int(field("ProcNum"))
assert int(field("DataRepresentation"), 16) == 0x10
assert re.search(r"SyntaxGUID\s+: _GUID \{([0-9a-f-]+)\}", msg)[1] == NDR20
assert "/protocol dce" in TEXT and NDR64 in TEXT

idl = TEXT[TEXT.index("interface LedgerSync"):]
OPS = re.findall(r"^\s+long (\w+)\(", idl[:idl.index("}")], re.M)
assert OPS.index("LsSyncExport") == PROCNUM == 2
UUID = re.search(r"uuid\(([0-9a-f-]+)\)", TEXT)[1]
assert f"interface `{UUID[:8]}-…`" in TEXT

call = re.search(r'LsSyncExport\(binding, L"([^"]+)", (\d+)\)', TEXT)
PATH, FLAGS = call[1].replace("\\\\", "\\"), int(call[2])

# ---- NDR 2.0 decoding --------------------------------------------------------------------------
MAX, OFF, ACT = struct.unpack_from("<III", BUF, 0)
assert MAX == ACT == len(PATH) + 1 and OFF == 0
S0, S1 = 12, 12 + 2 * ACT                       # characters, terminator included
assert BUF[S0:S1].decode("utf-16-le") == PATH + "\0"
FL0 = S1 + (-S1) % 4
assert FL0 == S1 == 60 and struct.unpack_from("<I", BUF, FL0)[0] == FLAGS and FL0 + 4 == len(BUF)

alt = re.search(r"!\[\[" + SLUG + r"\.svg\|([^\]]+)\]\]", TEXT)[1]
assert f"{len(BUF)}-byte" in alt and f"maximum count, {MAX}" in alt and f"actual count, {ACT}" in alt
assert f"Bytes {S0} to {S1 - 1}" in alt and f"{ACT} UTF-16LE characters of {PATH}" in alt
assert f"Bytes {FL0} to {FL0 + 3} are the Flags argument, {FLAGS}" in alt and f"opnum {PROCNUM}" in alt
assert f"`0x{MAX:x}`, {MAX}" in TEXT
bad = int(re.search(r"actual count of `(0x\w+)` in the same", TEXT)[1], 16)
assert f"claiming {2 * bad:,} bytes" in TEXT and f"buffer with {len(BUF) - S0} left" in TEXT

# ---- the note's objects agree with the other notes -----------------------------------------------
for o, h in re.findall(r"Object: (\w+)\s+Type: \(\w+\) [\w ]+\n\s+ObjectHeader: (\w+)", TEXT):
    assert int(o, 16) - int(h, 16) == 0x30
PORT = re.search(r'!object "\\RPC Control\\LedgerSyncRpc"\nObject: (\w+)', TEXT)[1]
assert f"{PORT}('LedgerSyncRpc')" in TEXT and f"!alpc /p {PORT}" in TEXT
assert re.search(rf"^\s+\d+\s+{PORT} ALPC Port\s+LedgerSyncRpc$", TEXT, re.M)
root = re.search(r"Directory Object: (\w+)\s+Name: KnownDlls", HANDLES)[1]
assert re.search(r"Directory Object: (\w+)\s+Name: RPC Control", TEXT)[1] == root
rpcdir = re.search(r'!object "\\RPC Control"\nObject: (\w+)', TEXT)[1]
assert re.search(r"Directory Object: (\w+)\s+Name: LedgerSyncRpc", TEXT)[1] == rpcdir
lv = re.search(r"!alpc /lpp (\w+)", TEXT)[1]
assert re.search(rf"^PROCESS {lv}\n.*Cid: 1e9c", LOADER, re.M)
owner = re.search(r"OwnerProcess\s+: (\w+) \(ledgersvc\.exe\)", TEXT)[1]
assert f"{owner}('ledgersvc.exe')" in TEXT and f"Owning Process            {owner}" in TEXT
sid = re.search(r"^User: (S-1-5-21-[\d-]+)", APPC, re.M)[1]
assert f"User: {sid} (User: MERIDIAN\\r.okonkwo)" in TEXT

# ---- geometry ------------------------------------------------------------------------
CX0 = 88                     # first cell
CW = 36                      # cell width: 16 cells = 576 px
CH = 26
ROW0, ROWH = 112, 62
ROWS = len(BUF) // 16


def cell_xy(i):
    return CX0 + CW * (i % 16), ROW0 + ROWH * (i // 16)


def kind(i):
    if i < 4:
        return "max"
    if i < 8:
        return "off"
    if i < 12:
        return "act"
    if i < S1 - 2:
        return "str"
    if i < S1:
        return "nul"
    return "flags"


CSS = """
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1; }
    .cell-n  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.05; stroke: $ACC; stroke-width: 1; stroke-dasharray: 3 2; }
    .hit     { fill: transparent; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .byte    { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .byte-a  { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .glyph   { fill: $ACC; font-size: 11.5px; }
    .lab     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .lab-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .t3      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .brk     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"The {len(BUF)}-byte NDR 2.0 request buffer of an LsSyncExport call"
DESC = (f"The {len(BUF)}-byte NDR request buffer of an LsSyncExport call, opnum {PROCNUM}, as four rows of sixteen "
        f"bytes. Bytes 0 to 3 are the maximum count, {MAX}; bytes 4 to 7 the offset, {OFF}; bytes 8 to 11 the actual "
        f"count, {ACT}. Bytes {S0} to {S1 - 1} are the {ACT} UTF-16LE characters of {PATH}, two bytes each, the last two "
        f"being the terminating zero. Bytes {FL0} to {FL0 + 3} are the Flags argument, {FLAGS}. The binding handle is not "
        "in the buffer.")


def bracket_above(d, a, b, label, cls):
    x0, y = cell_xy(a)
    x1 = cell_xy(b)[0] + CW
    d.add(f'<path class="brk" d="M{x0 + 3} {y - 6} v-4 H{x1 - 3} v4"/>', 4)
    d.add(f'<text class="{cls}" x="{(x0 + x1) / 2}" y="{y - 16}" text-anchor="middle">{esc(label)}</text>', 4)


def drawing(d):
    d.add(f'<text class="title" x="40" y="42">One call, {len(BUF)} bytes '
          f'<tspan class="sub" dx="8">the NDR 2.0 buffer of LsSyncExport, opnum {PROCNUM}</tspan></text>')
    for r in range(ROWS):
        d.add(f'<text class="off mono" x="40" y="{ROW0 + ROWH * r + 17}">+{16 * r:02x}</text>')
    groups = {}
    for i in range(len(BUF)):
        groups.setdefault(kind(i), []).append(i)
    for key, idx in groups.items():
        d.add(f'<g id="{d.p}f-{key}">')
        rows = sorted({i // 16 for i in idx})
        for r in rows:
            on = [i for i in idx if i // 16 == r]
            x0, y = cell_xy(on[0])
            d.add(f'<rect class="hit" x="{x0}" y="{y - 22}" width="{CW * len(on)}" height="{CH + 40}"/>', 4)
        for i in idx:
            x, y = cell_xy(i)
            cls = {"str": "cell-a", "nul": "cell-n"}.get(key, "cell")
            d.add(f'<rect class="{cls}" x="{x + .5}" y="{y + .5}" width="{CW - 1}" height="{CH - 1}"/>', 4)
            bcls = "byte-a" if key in ("str", "nul") else "byte"
            d.add(f'<text class="{bcls} mono" x="{x + CW / 2}" y="{y + 17}" text-anchor="middle">{BUF[i]:02x}</text>', 4)
        if key in ("str", "nul"):
            for i in idx[::2]:
                x, y = cell_xy(i)
                ch = BUF[i:i + 2].decode("utf-16-le")
                g = "\\0" if ch == "\0" else ch
                d.add(f'<text class="glyph mono" x="{x + CW}" y="{y + CH + 15}" text-anchor="middle">{esc(g)}</text>', 4)
        if key == "max":
            bracket_above(d, 0, 3, f"max count {MAX}", "lab")
        elif key == "off":
            bracket_above(d, 4, 7, f"offset {OFF}", "lab")
        elif key == "act":
            bracket_above(d, 8, 11, f"actual count {ACT}", "lab")
        elif key == "str":
            bracket_above(d, S0, 15, "characters →", "lab-a")
        elif key == "nul":
            x0, y = cell_xy(S1 - 2)
            d.add(f'<text class="t3" x="{x0 + CW}" y="{y + CH + 29}" text-anchor="middle">terminator</text>', 4)
        elif key == "flags":
            x0, y = cell_xy(FL0)
            x1 = x0 + 4 * CW
            d.add(f'<path class="brk" d="M{x0 + 3} {y + CH + 4} v4 H{x1 - 3} v-4"/>', 4)
            d.add(f'<text class="lab" x="{(x0 + x1) / 2}" y="{y + CH + 21}" text-anchor="middle">Flags = {FLAGS}</text>', 4)
        d.add('</g>')
    ry = ROW0 + ROWH * (ROWS - 1) + CH + 66
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Counts first, then the characters. </tspan>'
          f'The server\'s stub checks every count against the {len(BUF)} bytes</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">it received before LsSyncExport runs. The binding handle never travels: it chose the connection.</text>')
    return ry + 20


CARDS = {
    "max": ("Maximum count", f"bytes 0–3 · {MAX}", [
        ("means", "allocated size", "in characters, not bytes", True),
        ("type", "uint32", "little-endian (DataRepresentation 0x10)", False),
        ("why", "conformance", "the receiver can size its buffer", False)]),
    "off": ("Offset", f"bytes 4–7 · {OFF}", [
        ("means", "first character sent", "within the allocated array", True),
        ("for [string]", "always 0", "the whole string travels", False),
        ("together with", "actual count", "this is the variance", False)]),
    "act": ("Actual count", f"bytes 8–11 · {ACT}", [
        ("means", "characters sent", f"{ACT - 1} plus the terminator", True),
        ("checked", "≤ maximum count", "and against bytes left", False),
        ("forged", "0x400", "RPC_X_BAD_STUB_DATA, 1783", False)]),
    "str": ("DestPath", PATH, [
        ("encoding", "UTF-16LE", "two bytes per character", True),
        ("bytes", f"{S0}–{S1 - 3}", f"{ACT - 1} characters", False),
        ("chosen by", "the client", "trusted only after checks", False)]),
    "nul": ("Terminator", f"bytes {S1 - 2}–{S1 - 1}", [
        ("value", "00 00", "one UTF-16 zero", True),
        ("counted", "yes", f"part of the {ACT}", False),
        ("checked", "by the stub", "a [string] must end in zero", False)]),
    "flags": ("Flags", f"bytes {FL0}–{FL0 + 3} · {FLAGS}", [
        ("argument", "unsigned long Flags", "the third parameter", True),
        ("aligned", "to 4 bytes", f"byte {S1} already is", False),
        ("not here", "handle_t h", "it selects the connection", False)]),
}
NOTCH = {k: round(cell_xy(min(i for i in range(len(BUF)) if kind(i) == k))[0] + CW * 2) for k in CARDS}
NOTCH["str"], NOTCH["nul"] = 360, NOTCH["nul"] - CW


def static():
    d = Doc(SLUG, "ndr-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "ndr-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see what it holds.")
    drawer(d, ct, ch, CARDS, NOTCH)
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
                 emphasis="the client-chosen path, which the server's stub checks before the routine sees it",
                 resting="four rows of sixteen bytes with every field labelled (static asset)",
                 a11y={"static": {"title_id": "ndr-s-title", "desc_id": "ndr-s-desc"},
                       "interactive": {"title_id": "ndr-i-title", "desc_id": "ndr-i-desc",
                                       "fields": "the three counts, the characters, the terminator and Flags"}},
                 facts={"source": "the note's db dump of RPC_MESSAGE.Buffer, its dt output, IDL and call; the loader, "
                                  "handles and AppContainer notes for addresses and the user SID",
                        "model": "NDR 2.0 (DCE transfer syntax), little-endian: a [string] wchar_t* as a conformant "
                                 "varying string, followed by a 4-aligned unsigned long",
                        "omitted": "the ALPC PORT_MESSAGE and the LRPC runtime header that precede the stub data",
                        "verified": ("The generator decodes the dump with NDR 2.0 rules and asserts the counts, the string, "
                                     "the alignment and Flags against the note's call, IDL opnums, RPC_MESSAGE fields and "
                                     "alt text, and checks the note's object addresses against the other Windows notes.")})
    for f in out:
        print("wrote", f.relative_to(ROOT))


if __name__ == "__main__":
    main()

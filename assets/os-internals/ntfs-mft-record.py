#!/usr/bin/env python3
"""ntfs-mft-record — one 1,024-byte MFT record for a small file: header, attributes, and the data living inside it.

Used in OS Internals/Windows/Windows File System and Registry.md ("NTFS On-Disk
Architecture"). Writes, next to this file:
    ntfs-mft-record.svg              static (embedded in the note)
    ntfs-mft-record.interactive.svg  interactive (the website)
    ntfs-mft-record.yaml             sidecar

The record size is parsed from the note's `fsutil fsinfo ntfsinfo` output. The generator
lays out a record for an illustrative 120-byte file named `todo.txt` from NTFS's fixed
structure sizes — a 56-byte record header, then resident attributes each with a 24-byte
resident header: $STANDARD_INFORMATION (72 bytes of content), $FILE_NAME (66 fixed bytes
plus the UTF-16 name), $DATA (the file's own bytes), each padded to 8 bytes, then the
0xFFFFFFFF end marker. It asserts every attribute starts 8-aligned, the record fits in
1,024 bytes, and computes how large this file could grow before $DATA must go
nonresident — the point where the bytes leave the record for clusters elsewhere.

    python3 assets/os-internals/ntfs-mft-record.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "ntfs-mft-record"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Windows/Windows File System and Registry.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

RECORD = int(re.search(r"Bytes Per FileRecord Segment\s*:\s*(\d+)", TEXT)[1])
assert RECORD == 1024
for attr in ("$STANDARD_INFORMATION", "$FILE_NAME", "$DATA"):
    assert attr in TEXT

NAME = "todo.txt"                      # illustrative file
DATA_LEN = 120
HDR = 0x38                             # record header incl. update sequence array; first attribute offset
RES_HDR = 0x18                         # resident attribute header, unnamed
SI_BODY = 0x48                         # $STANDARD_INFORMATION content, NTFS 3.x
FN_FIXED = 0x42                        # $FILE_NAME fixed part before the UTF-16 name
END = 8                                # 0xFFFFFFFF end marker, padded to 8


def al8(n):
    return (n + 7) // 8 * 8


SEGS = [  # key, label, type code, size
    ("hdr", "record header", None, HDR),
    ("si", "$STANDARD_INFORMATION", 0x10, al8(RES_HDR + SI_BODY)),
    ("fn", "$FILE_NAME", 0x30, al8(RES_HDR + FN_FIXED + 2 * len(NAME))),
    ("data", "$DATA (resident)", 0x80, al8(RES_HDR + DATA_LEN)),
    ("end", "end marker", None, END),
]
OFF, o = {}, 0
for key, _, _, size in SEGS:
    OFF[key] = o
    o += size
USED = o
FREE = RECORD - USED
assert all(OFF[k] % 8 == 0 for k in OFF) and OFF["si"] == 0x38
assert [s for _, _, _, s in SEGS] == [56, 96, 112, 144, 8] and USED == 416
MAX_RESIDENT = RECORD - (USED - al8(RES_HDR + DATA_LEN)) - RES_HDR     # data bytes that still fit
MAX_RESIDENT -= MAX_RESIDENT % 8
assert MAX_RESIDENT == 728                                          # 1024 - 272 fixed - 24 data header

# ---- geometry ------------------------------------------------------------------------
X0, X1 = 44, 676
BY = 188
BH = 46


def bx(b):
    return X0 + (X1 - X0) * b / RECORD


CSS = """
    .hdr     { fill: var(--c2r-line-strong, #4A5160); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .attr    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1; }
    .data    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.5; }
    .endm    { fill: var(--c2r-text-soft, #C9CED6); }
    .free    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; stroke-dasharray: 3 3; }
    .tick    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .lead    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .lead-a  { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .hit     { fill: transparent; }
    .sl      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .sl-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .so      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .fl      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"One {RECORD}-byte MFT record for a {DATA_LEN}-byte file: the header, three attributes, and the data inside the record"
DESC = (f"A single NTFS Master File Table record, {RECORD} bytes, drawn to scale for an illustrative {DATA_LEN}-byte "
        f"file named {NAME}. The first {HDR} bytes are the record header, ending at offset 0x38 where attributes "
        f"begin. Then $STANDARD_INFORMATION takes 96 bytes of timestamps and flags, $FILE_NAME takes 112 bytes "
        f"including the name, and $DATA takes {al8(RES_HDR + DATA_LEN)} bytes: a 24-byte header followed by the "
        f"file's own {DATA_LEN} bytes, stored resident inside the record. An end marker follows at offset "
        f"0x{OFF['end']:X}, and the remaining {FREE} bytes are unused. A file of this name could grow to about "
        f"{MAX_RESIDENT} bytes before its data no longer fits and moves out to clusters described by a runlist.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">A small file lives inside its record '
          f'<tspan class="sub" dx="8">one {RECORD}-byte MFT record, to scale</tspan></text>')
    for b in range(0, RECORD + 1, 128):
        d.add(f'<line class="tick" x1="{bx(b):.1f}" y1="{BY + BH}" x2="{bx(b):.1f}" y2="{BY + BH + 6}"/>')
        d.text(bx(b), BY + BH + 18, f"0x{b:X}", "ax mono", "middle")
    rows = {"hdr": 4, "si": 3, "fn": 2, "data": 1, "end": 0}   # rightmost segment nearest the bar: no crossings
    LX = 318
    for key, label, tcode, size in SEGS:
        x0, x1 = bx(OFF[key]), bx(OFF[key] + size)
        cls = {"hdr": "hdr", "data": "data", "end": "endm"}.get(key, "attr")
        d.add(f'<g id="{d.p}s-{key}">')
        d.add(f'<rect class="hit" x="{x0:.1f}" y="{BY}" width="{max(x1 - x0, 8):.1f}" height="{BH}"/>', 4)
        d.add(f'<rect class="{cls} hl" x="{x0 + .5:.1f}" y="{BY + .5}" width="{max(x1 - x0 - 1, 2):.1f}" height="{BH}"/>', 4)
        cx = (x0 + x1) / 2
        ly = BY - 18 - rows[key] * 26
        hot = key == "data"
        d.add(f'<path class="{"lead-a" if hot else "lead"}" d="M{cx:.1f} {BY} V{ly} H{LX - 6}"/>', 4)
        tag = f" · type 0x{tcode:02X}" if tcode else ""
        d.add(f'<text class="{"sl-a" if hot else "sl"}" x="{LX}" y="{ly + 4}">{esc(label)}'
              f'<tspan class="so mono" dx="8">@0x{OFF[key]:X} · {size} B{tag}</tspan></text>', 4)
        d.add('</g>')
    fx0 = bx(USED)
    d.add(f'<rect class="free" x="{fx0 + .5:.1f}" y="{BY + .5}" width="{X1 - fx0 - 1:.1f}" height="{BH}"/>')
    d.add(f'<text class="fl" x="{(fx0 + X1) / 2:.1f}" y="{BY + BH / 2 + 4}" text-anchor="middle">{FREE} bytes unused</text>')
    ry = BY + BH + 58
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Resident data never touches a cluster of its own. </tspan>'
          f'This file\'s {DATA_LEN} bytes sit at offset 0x{OFF["data"] + RES_HDR:X}</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">of the record; past about {MAX_RESIDENT} bytes $DATA goes nonresident and a runlist points to clusters instead.</text>')
    return ry + 20


CARDS = {
    "hdr": ("Record header", "56 bytes", [
        ("starts", "\"FILE\"", "the record's signature", False),
        ("carries", "sequence, links, flags", "plus the update-sequence array", False),
        ("ends at", "0x38", "the first attribute's offset", False)]),
    "si": ("$STANDARD_INFORMATION", "type 0x10 · 96 bytes", [
        ("holds", "four timestamps", "created, modified, MFT-changed, accessed", True),
        ("also", "attributes, security ID", "the file's flags and ACL reference", False)]),
    "fn": ("$FILE_NAME", "type 0x30 · 112 bytes", [
        ("holds", NAME, "UTF-16, plus the parent directory reference", False),
        ("and", "its own four timestamps", "why timestamps disagree across attributes", True)]),
    "data": ("$DATA, resident", f"type 0x80 · {al8(RES_HDR + DATA_LEN)} bytes", [
        ("holds", f"the file's {DATA_LEN} bytes", "inside the record itself", True),
        ("limit", f"≈ {MAX_RESIDENT} bytes", "then it becomes nonresident", False),
        ("forensics", "survives in the record", "even when no cluster was ever allocated", True)]),
    "end": ("End marker", "0xFFFFFFFF", [
        ("marks", "no more attributes", "parsers stop here", False),
        ("after it", f"{FREE} unused bytes", "which may hold stale earlier content", True)]),
}


def static():
    d = Doc(SLUG, "nmr-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "nmr-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}s-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a region, or Tab to it, to see what that part of the record holds.")
    drawer(d, ct, ch, CARDS, {k: round(bx(OFF[k] + s / 2)) for k, _, _, s in SEGS})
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
                 emphasis="the resident $DATA attribute holding the file's bytes",
                 resting="the whole record, header to free space (static asset)",
                 a11y={"static": {"title_id": "nmr-s-title", "desc_id": "nmr-s-desc"},
                       "interactive": {"title_id": "nmr-i-title", "desc_id": "nmr-i-desc",
                                       "fields": "the header, three attributes and the end marker, keyboard focusable"}},
                 facts={"source": "the note's fsutil record size (1,024) and attribute list; an illustrative 120-byte file",
                        "sizes": "header 0x38; resident attribute header 0x18; SI body 0x48; FN fixed 0x42 + 2·name; 8-byte alignment",
                        "verified": (f"The generator lays out the record, asserts 8-aligned offsets, a used size of "
                                     f"{USED} bytes within {RECORD}, and a resident ceiling of about {MAX_RESIDENT} bytes.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

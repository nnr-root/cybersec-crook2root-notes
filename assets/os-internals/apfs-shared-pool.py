#!/usr/bin/env python3
"""apfs-shared-pool — why two APFS volumes both report the same free space: the pool belongs to the container.

Used in OS Internals/macOS/macOS APFS and File System.md ("From Physical Store to
Namespace", the cold open). Writes, next to this file:
    apfs-shared-pool.svg              static (embedded in the note)
    apfs-shared-pool.interactive.svg  interactive (the website)
    apfs-shared-pool.yaml             sidecar

The `diskutil list`, `diskutil apfs list` and `diskutil info` output is parsed from the
note. The generator lays the 494.4 GB container out as one bar to scale — each volume's
consumption from its `diskutil list` row, then the unallocated remainder — and draws the
free space both volumes report as two brackets over the same segment. It asserts the
arithmetic the note's answer rests on: in-use plus not-allocated equals the capacity
ceiling, both volumes' Container Free Space equals the container's not-allocated bytes
(and its 512-byte-unit count), the rounded volume rows account for the in-use figure, and
the two reported free figures together exceed the whole container.

    python3 assets/os-internals/apfs-shared-pool.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "apfs-shared-pool"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/macOS/macOS APFS and File System.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

CAP_GB = float(re.search(r"APFS Container Scheme -\s+\+([\d.]+) GB\s+disk3", TEXT)[1])
ROWS = {m[1].strip(): float(m[2]) for m in
        re.finditer(r"^\s+\d+:\s+APFS Volume (.+?)\s+([\d.]+) GB\s+disk3s\d+$", TEXT, re.M)}
CAP = int(re.search(r"Size \(Capacity Ceiling\):\s+(\d+) B \(([\d.]+) GB\)", TEXT)[1])
m = re.search(r"Capacity In Use By Volumes:\s+(\d+) B \(([\d.]+) GB\) \(([\d.]+)% used\)", TEXT)
INUSE, INUSE_GB, USED_PCT = int(m[1]), float(m[2]), float(m[3])
m = re.search(r"Capacity Not Allocated:\s+(\d+) B \(([\d.]+) GB\) \(([\d.]+)% free\)", TEXT)
FREE, FREE_GB, FREE_PCT = int(m[1]), float(m[2]), float(m[3])
REPORTS = re.findall(r"Volume Name:\s+(.+)\n\s+Container Free Space:\s+([\d.]+) GB \((\d+) Bytes\) "
                     r"\(exactly (\d+) 512-Byte-Units\)", TEXT)

assert list(ROWS) == ["Macintosh HD", "Preboot", "Recovery", "Macintosh HD - Data", "VM"]
assert round(CAP / 1e9, 1) == CAP_GB == 494.4
assert INUSE + FREE == CAP                                        # the pool is fully accounted
assert round(INUSE / 1e9, 1) == INUSE_GB and round(FREE / 1e9, 1) == FREE_GB
assert round(100 * INUSE / CAP, 1) == USED_PCT and round(100 * FREE / CAP, 1) == FREE_PCT
assert abs(sum(ROWS.values()) - INUSE_GB) <= 0.15                 # rounded rows account for in-use
assert [r[0] for r in REPORTS] == ["Macintosh HD", "Macintosh HD - Data"]
for _, gb, b, units in REPORTS:
    assert int(b) == FREE and float(gb) == FREE_GB and int(units) * 512 == FREE   # one shared figure
assert 2 * FREE_GB > CAP_GB                                        # the cold open's paradox
assert "each report 258.8 GB free" in TEXT

SYS, DATA = ROWS["Macintosh HD"], ROWS["Macintosh HD - Data"]
SMALL = ROWS["Preboot"] + ROWS["Recovery"] + ROWS["VM"]

# ---- geometry ------------------------------------------------------------------------
BX0, BX1 = 44, 676
BARY = 150
BH = 52


def bx(gb):
    return BX0 + (BX1 - BX0) * gb / CAP_GB


FX0 = bx(CAP_GB * INUSE / CAP)      # where the unallocated pool begins

CSS = """
    .sys     { fill: var(--c2r-line-strong, #4A5160); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .small   { fill: var(--c2r-muted, #9BA3AF); fill-opacity: 0.45; stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; }
    .data    { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.3; stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1; }
    .free    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 5 3; }
    .brk     { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .drop    { stroke: $ACC; stroke-width: 1; stroke-dasharray: 3 3; fill: none; }
    .lead    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .hit     { fill: transparent; }
    .bl      { fill: $ACC; font-size: 12px; font-weight: 600; }
    .sh      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .sv      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .fv      { fill: $ACC; font-size: 12px; font-weight: 600; }
    .sq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"One APFS container, one free pool: both volumes report the same {FREE_GB} GB"
DESC = (f"The {CAP_GB} GB APFS container from the note's diskutil output, drawn as one bar to scale. From the left, "
        f"the sealed System volume Macintosh HD consumes {SYS} GB; Preboot, Recovery and VM together consume "
        f"{SMALL:.1f} GB; the Data volume consumes {DATA} GB. The remaining {FREE_GB} GB is capacity not allocated to "
        f"any volume. Above the bar, Macintosh HD and Macintosh HD - Data each report {FREE_GB} GB of free space, and "
        f"both of their brackets span the same unallocated segment. Added together the two figures would exceed the "
        f"whole container; they are one pool counted once and offered to every volume, and whichever volume writes "
        f"first consumes it for all of them.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">One pool, counted once '
          f'<tspan class="sub" dx="8">APFS container disk3 · {CAP_GB} GB · to scale</tspan></text>')
    fx1 = bx(CAP_GB)
    fc = (FX0 + fx1) / 2
    # the two reports, both bracketing the same segment
    for i, (vol, gb, _, _) in enumerate(REPORTS):
        ty = 78 + i * 30
        d.add(f'<text class="bl" x="{fc:.1f}" y="{ty}" text-anchor="middle">{esc(vol)} reports {gb} GB free</text>')
        d.add(f'<path class="brk" d="M{FX0 + .5:.1f} {ty + 14} v-6 H{fx1 - .5:.1f} v6"/>')
    d.add(f'<path class="drop" d="M{FX0 + .5:.1f} {108 + 8} V{BARY}"/>')
    d.add(f'<path class="drop" d="M{fx1 - .5:.1f} {108 + 8} V{BARY}"/>')
    d.text(44, 88, "Two free figures, one segment:", "sq")
    d.text(44, 104, f"{FREE_GB} + {FREE_GB} would exceed the {CAP_GB} GB disk.", "sq")

    segs = [("sys", 0.0, SYS), ("small", SYS, SMALL), ("data", SYS + SMALL, DATA)]
    for key, start, val in segs:
        x0, x1 = bx(start), bx(start + val)
        d.add(f'<g id="{d.p}s-{key}">')
        d.add(f'<rect class="hit" x="{x0:.1f}" y="{BARY - 6}" width="{max(x1 - x0, 6):.1f}" height="{BH + 12}"/>', 4)
        d.add(f'<rect class="{key} hl" x="{x0 + .5:.1f}" y="{BARY + .5}" width="{max(x1 - x0 - 1, 1):.1f}" height="{BH}"/>', 4)
        cx = (x0 + x1) / 2
        if key == "data":
            d.add(f'<text class="sh" x="{cx:.1f}" y="{BARY + 22}" text-anchor="middle">Macintosh HD - Data</text>', 4)
            d.add(f'<text class="sv mono" x="{cx:.1f}" y="{BARY + 38}" text-anchor="middle">{val} GB</text>', 4)
        elif key == "sys":
            d.add(f'<path class="lead" d="M{cx:.1f} {BARY + BH} V{BARY + BH + 44}"/>', 4)
            d.text(44, BARY + BH + 60, f"Macintosh HD (System, sealed) · {val} GB", "sq")
        else:
            d.add(f'<path class="lead" d="M{cx:.1f} {BARY + BH} V{BARY + BH + 18} H{cx + 40:.1f}"/>', 4)
            d.text(cx + 44, BARY + BH + 22, f"Preboot {ROWS['Preboot']} · Recovery {ROWS['Recovery']} · VM {ROWS['VM']} "
                   f"= {val:.1f} GB", "sq")
        d.add('</g>')
    d.add(f'<g id="{d.p}s-free">')
    d.add(f'<rect class="hit" x="{FX0:.1f}" y="{BARY - 6}" width="{fx1 - FX0:.1f}" height="{BH + 12}"/>', 4)
    d.add(f'<rect class="free hl" x="{FX0 + .5:.1f}" y="{BARY + .5}" width="{fx1 - FX0 - 1:.1f}" height="{BH}"/>', 4)
    d.add(f'<text class="fv" x="{fc:.1f}" y="{BARY + 22}" text-anchor="middle">not allocated</text>', 4)
    d.add(f'<text class="fv mono" x="{fc:.1f}" y="{BARY + 38}" text-anchor="middle">{FREE_GB} GB</text>', 4)
    d.add('</g>')
    ry = BARY + BH + 100
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Free space belongs to the container, not to a volume. </tspan>'
          'Every volume reports</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">the same pool, so adding their free figures counts it twice.</text>')
    return ry + 20


CARDS = {
    "sys": ("Macintosh HD", f"System · {SYS} GB", [
        ("role", "System", "sealed and read-only; booted as a snapshot", False),
        ("free", f"reports {FREE_GB} GB", "the container's pool, not its own", True)]),
    "small": ("Preboot · Recovery · VM", f"{SMALL:.1f} GB", [
        ("Preboot", f"{ROWS['Preboot']} GB", "boot support, FileVault context", False),
        ("Recovery", f"{ROWS['Recovery']} GB", "recoveryOS", False),
        ("VM", f"{ROWS['VM']} GB", "swap and sleep image", False)]),
    "data": ("Macintosh HD - Data", f"Data · {DATA} GB", [
        ("role", "Data", "users, apps, mutable state", False),
        ("free", f"reports {FREE_GB} GB", "the very same pool as System", True)]),
    "free": ("Capacity Not Allocated", f"{FREE:,} B", [
        ("size", f"{FREE_GB} GB", f"{FREE_PCT}% of the container", False),
        ("owner", "the container", "no volume holds it in reserve", True),
        ("consumed", "first come, first served", "any volume's write shrinks it for all", True)]),
}


def static():
    d = Doc(SLUG, "asp-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "asp-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}s-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a segment, or Tab to it, to see who owns that space.")
    notch = {"sys": 60, "small": round(bx(SYS + SMALL / 2)) + 14, "data": round(bx(SYS + SMALL + DATA / 2)),
             "free": round((FX0 + bx(CAP_GB)) / 2)}
    drawer(d, ct, ch, CARDS, notch)
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="both volumes' free-space brackets over the one unallocated segment",
                 resting="the container bar and both free-space reports (static asset)",
                 a11y={"static": {"title_id": "asp-s-title", "desc_id": "asp-s-desc"},
                       "interactive": {"title_id": "asp-i-title", "desc_id": "asp-i-desc",
                                       "fields": "the System, small-volume, Data and unallocated segments, keyboard focusable"}},
                 facts={"source": "the note's diskutil list, diskutil apfs list and diskutil info output",
                        "model": "APFS volumes share the container's unallocated capacity; each reports it as its free space",
                        "verified": (f"The generator asserts in-use {INUSE} B + not allocated {FREE} B = capacity {CAP} B, "
                                     "that both volumes' Container Free Space equals the not-allocated bytes and 512-byte "
                                     "units, and that the rounded volume rows account for the in-use figure.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""write-durability-ladder — where a write's bytes are after each call, and which failures they survive.

Used in OS Internals/OS Theory and Architecture/I-O and File System Paradigms.md
("Prerequisites & First Mental Model", beside the write(fd, buffer, 4096) walk-through). Writes:
    write-durability-ladder.svg              static (embedded in the note)
    write-durability-ladder.interactive.svg  interactive (the website)
    write-durability-ladder.yaml             sidecar

Four places the same bytes can be, from the application's own buffer down to the
stable medium, each reached by a named call or event. The survival rule is written once:
a failure destroys every layer at or above the one it takes out — a process crash takes
the process's memory, a kernel panic takes kernel memory too, a power loss takes the
device's volatile cache as well — and the generator derives the grid from it and asserts
it is monotonic: each step down survives everything the step above did, plus one more
failure. It also checks the note names the calls the ladder uses (fflush, write, fsync).

    python3 assets/os-internals/write-durability-ladder.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "write-durability-ladder"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/OS Theory and Architecture/I-O and File System Paradigms.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
for phrase in ("`fflush()` drains a userspace stream into the kernel", "`fsync()` asks the kernel and filesystem",
               "A successful `write()` does not necessarily mean power-loss durability"):
    assert phrase in TEXT, phrase

LAYERS = [  # key, where the bytes are, how they got there, depth
    ("app", "the process's own buffer", "fwrite() returned", 0),
    ("cache", "the kernel page cache", "fflush() → write() returned", 1),
    ("dev", "the drive's volatile cache", "writeback, or fsync() submitted", 2),
    ("media", "the stable medium", "fsync() returned: flush or FUA done", 3),
]
FAILS = [  # key, label, the deepest layer it destroys
    ("proc", "process crash", 0),
    ("kern", "kernel panic", 1),
    ("power", "power loss", 2),
]
SURVIVES = {(l, f): depth > kills for l, _, _, depth in LAYERS for f, _, kills in FAILS}
for (l, _, _, d), (l2, _, _, d2) in zip(LAYERS, LAYERS[1:]):      # monotonic: deeper never survives less
    assert all(SURVIVES[(l2, f)] >= SURVIVES[(l, f)] for f, _, _ in FAILS)
    assert sum(SURVIVES[(l2, f)] for f, _, _ in FAILS) == sum(SURVIVES[(l, f)] for f, _, _ in FAILS) + 1
assert [SURVIVES[("cache", f)] for f, _, _ in FAILS] == [True, False, False]   # write() returned: only a crash
assert all(SURVIVES[("media", f)] for f, _, _ in FAILS)

# ---- geometry ------------------------------------------------------------------------
TOP = 116
RH = 54
FX = [488, 568, 648]                  # failure columns (centres)

CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .row-a   { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .step    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; fill: none; }
    .sth     { fill: var(--c2r-line-strong, #4A5160); }
    .yes     { fill: var(--c2r-text-soft, #C9CED6); }
    .no      { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .hit     { fill: transparent; }
    .where   { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .where-a { fill: $ACC; font-size: 12px; font-weight: 600; }
    .how     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .grp     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Where written bytes are after each call, and which failures they survive: write() returning survives only a process crash"
DESC = ("Four places the same bytes can be, from top to bottom, each reached by a call or event, with three failures "
        "across the top. In the process's own buffer, after fwrite returns, they survive nothing. In the kernel page "
        "cache, after fflush hands them to write and write returns, they survive a crash of the process but not a "
        "kernel panic or a power loss. In the drive's volatile cache, after writeback or fsync submits them, they "
        "survive a process crash and a kernel panic but not a power loss. On the stable medium, after fsync returns "
        "with a flush or force-unit-access completed, they survive all three. A successful write() is the second "
        "row, not the fourth.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Where the bytes are, and what they survive '
          '<tspan class="sub" dx="8">one write, followed down the stack</tspan></text>')
    d.text(sum(FX) / 3, TOP - 38, "survives a", "grp", "middle")
    for (fk, lab, _), x in zip(FAILS, FX):
        d.text(x, TOP - 18, lab, "col-h", "middle")
    for r, (key, where, how, depth) in enumerate(LAYERS):
        y = TOP + r * RH
        hot = key == "cache"
        d.add(f'<g id="{d.p}l-{key}">')
        d.add(f'<rect class="{"row-a" if hot else "row"} hl" x="{40.5 + depth * 14}" y="{y + .5}" width="{639 - depth * 14}" height="{RH - 11}" rx="6"/>', 4)
        tx = 56 + depth * 14
        d.add(f'<text class="{"where-a" if hot else "where"}" x="{tx}" y="{y + 18}">{esc(where)}</text>', 4)
        d.add(f'<text class="how mono" x="{tx}" y="{y + 34}">{esc(how)}</text>', 4)
        cy = y + (RH - 11) / 2
        for (fk, _, _), x in zip(FAILS, FX):
            if SURVIVES[(key, fk)]:
                d.add(f'<circle class="yes" cx="{x}" cy="{cy}" r="6"/>', 4)
            else:
                d.add(f'<circle class="no" cx="{x}" cy="{cy}" r="6"/>', 4)
        d.add('</g>')
    ry = TOP + len(LAYERS) * RH + 26
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A successful write() is the second rung, not the last. </tspan>'
          f'Only fsync() asks for the</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">bottom one — on the file, and on its directory after a create or rename.</text>')
    return ry + 20


CARDS = {
    "app": ("In the process's buffer", "stdio, language runtime", [
        ("got here", "fwrite() returned", "nothing has reached the kernel", False),
        ("survives", "nothing", "the process dies, the bytes die", True)]),
    "cache": ("In the page cache", "kernel memory, marked dirty", [
        ("got here", "write() returned", "what most code treats as done", True),
        ("survives", "a process crash", "the kernel still holds the page", False),
        ("lost on", "panic or power loss", "writeback had not happened yet", True)]),
    "dev": ("In the drive's cache", "volatile, on the device", [
        ("got here", "writeback or fsync submit", "the device acknowledged receipt", False),
        ("survives", "a kernel panic, usually", "the drive stays powered and completes it", False),
        ("lost on", "power loss", "unless the drive has power-loss protection", True)]),
    "media": ("On the stable medium", "flash or platter", [
        ("got here", "fsync() returned", "after a cache flush or FUA write", False),
        ("survives", "all three", "if the drive honours flush commands", False),
        ("and", "fsync the directory", "or a new name can still vanish", True)]),
}


def static():
    d = Doc(SLUG, "wdl-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "wdl-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}l-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a layer, or Tab to it, to see what put the bytes there and what can still lose them.")
    drawer(d, ct, ch, CARDS, {k: 200 for k in CARDS})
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
                 emphasis="the page-cache row: where write() returning actually leaves the data",
                 resting="all four layers and three failures (static asset)",
                 a11y={"static": {"title_id": "wdl-s-title", "desc_id": "wdl-s-desc"},
                       "interactive": {"title_id": "wdl-i-title", "desc_id": "wdl-i-desc",
                                       "fields": "the four layers, keyboard focusable"}},
                 facts={"source": "the note's buffering and fsync sections",
                        "model": ("a failure destroys every layer at or above the one it takes out: process crash "
                                  "(process memory), kernel panic (kernel memory), power loss (volatile device cache)"),
                        "verified": ("The generator derives the survival grid from that rule and asserts it is "
                                     "monotonic, that the page-cache row survives only a process crash, and that "
                                     "the medium row survives all three.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

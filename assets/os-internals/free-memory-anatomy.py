#!/usr/bin/env python3
"""free-memory-anatomy — what `free -h` really shows: buff/cache is not "used up", and `available` is the number.

Used in OS Internals/Linux/Linux Memory & Storage Internals.md (the deliberate break on
`free -h`). Writes, next to this file:
    free-memory-anatomy.svg              static (embedded in the note)
    free-memory-anatomy.interactive.svg  interactive (the website)
    free-memory-anatomy.yaml             sidecar

The `free -h` line is parsed from the note. The generator lays the total RAM out as one
bar to scale — used, then buff/cache, then free — and draws the `available` figure as a
band beneath, showing that it covers free plus the reclaimable part of the cache rather
than only the small `free` column. It asserts the note's arithmetic: used + free +
buff/cache equals the total, available far exceeds free, and available is most of free
plus buff/cache, so a nearly empty `free` column with a healthy `available` is a working
system.

    python3 assets/os-internals/free-memory-anatomy.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "free-memory-anatomy"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Linux/Linux Memory & Storage Internals.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

m = re.search(r"Mem:\s+([\d.]+)Gi\s+([\d.]+)Gi\s+([\d.]+)Gi\s+([\d.]+)Mi\s+([\d.]+)Gi\s+([\d.]+)Gi", TEXT)
TOTAL, USED, FREE, SHARED_MI, CACHE, AVAIL = (float(m[1]), float(m[2]), float(m[3]),
                                              float(m[4]), float(m[5]), float(m[6]))
assert "The number that answers \"am I short of memory\" is the **`available`** column" in TEXT
assert abs((USED + FREE + CACHE) - TOTAL) < 0.5              # the columns add up to the total
assert AVAIL > 8 * FREE                                       # available dwarfs the free column
RECLAIM = AVAIL - FREE                                        # reclaimable cache counted into available
assert 0 < RECLAIM <= CACHE and RECLAIM > 0.85 * CACHE       # most of the cache is reclaimable
assert (USED, FREE, CACHE, AVAIL) == (8.2, 2.1, 21.0, 22.0)

SEGS = [("used", USED, "applications and the kernel"),
        ("cache", CACHE, "page cache: file data held while idle"),
        ("free", FREE, "never handed to anything yet")]

# ---- geometry ------------------------------------------------------------------------
BX0, BX1 = 44, 676
BARY = 132
BH = 52
AVY = 214                             # the available band


def bx(gi):
    return BX0 + (BX1 - BX0) * gi / TOTAL


CSS = """
    .used    { fill: var(--c2r-line-strong, #4A5160); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cache   { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.35; stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1; }
    .free    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .avail   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .tick    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .brk     { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .hit     { fill: transparent; }
    .sh      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .sh-c    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; font-weight: 600; }
    .sv      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .sq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .avl     { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .avq     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"free -h on a healthy {TOTAL:.0f} GiB host: {FREE:.1f} GiB free, yet {AVAIL:.0f} GiB available"
DESC = (f"The {TOTAL:.0f} gibibytes of RAM from the note's free -h output, drawn as one bar to scale. {USED:.1f} GiB "
        f"is used by applications and the kernel. {CACHE:.0f} GiB is buff/cache: copies of file data the kernel keeps "
        f"because the memory was otherwise idle. Only {FREE:.1f} GiB is free — never handed to anything. Reading the "
        f"free column alone suggests the host is nearly out of memory. The available column, {AVAIL:.0f} GiB, is the "
        f"honest figure: it is the {FREE:.1f} GiB of free memory plus the roughly {RECLAIM:.0f} GiB of cache the "
        f"kernel would hand back the instant anything asked. A full free -h with a healthy available column is a "
        f"working system, not a short one.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Unused RAM is wasted RAM '
          '<tspan class="sub" dx="8">free -h · one bar to scale · buff/cache is reclaimable</tspan></text>')
    for gi in range(0, int(TOTAL) + 1, 4):
        d.add(f'<line class="tick" x1="{bx(gi):.1f}" y1="{BARY - 6}" x2="{bx(gi):.1f}" y2="{BARY + BH + 6}"/>')
        d.text(bx(gi), BARY + BH + 20, f"{gi}", "ax mono", "middle")
    x = 0.0
    for key, val, why in SEGS:
        x0, x1 = bx(x), bx(x + val)
        d.add(f'<g id="{d.p}s-{key}">')
        d.add(f'<rect class="hit" x="{x0}" y="{BARY - 24}" width="{x1 - x0}" height="{BH + 48}"/>', 4)
        d.add(f'<rect class="{key} hl" x="{x0 + .5:.1f}" y="{BARY + .5}" width="{x1 - x0 - 1:.1f}" height="{BH}"/>', 4)
        cx = (x0 + x1) / 2
        d.add(f'<text class="{"sh-c" if key == "cache" else "sh"}" x="{cx:.1f}" y="{BARY - 10}" text-anchor="middle">{key}</text>', 4)
        d.add(f'<text class="sv mono" x="{cx:.1f}" y="{BARY + BH / 2 + 4:.1f}" text-anchor="middle">{val:.1f} GiB</text>', 4)
        d.add('</g>')
        x += val
    # the available band: free + reclaimable cache
    ax0, ax1 = bx(USED + (CACHE - RECLAIM)), bx(TOTAL)
    d.add(f'<rect class="avail" x="{ax0 + .5:.1f}" y="{AVY + .5}" width="{ax1 - ax0 - 1:.1f}" height="26" rx="3"/>')
    d.add(f'<text class="avl" x="{(ax0 + ax1) / 2:.1f}" y="{AVY + 17}" text-anchor="middle">available  {AVAIL:.0f} GiB</text>')
    d.add(f'<path class="brk" d="M{ax0 + 1:.1f} {BARY + BH + 6} v{AVY - BARY - BH - 6}"/>')
    d.text(ax0, AVY + 42, f"free ({FREE:.1f}) + reclaimable cache (≈ {RECLAIM:.0f}) — what the kernel can hand back on demand", "avq")
    ry = AVY + 78
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The number that means \'am I short of memory\' is available, not free. </tspan>'
          f'Here {FREE:.1f} GiB free</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">reads like a crisis; {AVAIL:.0f} GiB available says the cache is doing its job. Real pressure is available near zero.</text>')
    return ry + 20


CARDS = {
    "used": ("used", f"{USED:.1f} GiB", [
        ("holds", "process and kernel memory", "anonymous pages, slabs, kernel structures", False),
        ("reclaimable", "no", "this is memory genuinely in use", True)]),
    "cache": ("buff/cache", f"{CACHE:.0f} GiB", [
        ("holds", "file data kept while idle", "so re-reads skip the disk", False),
        ("reclaimable", f"≈ {RECLAIM:.0f} GiB of it", "dropped or written back the instant needed", True),
        ("so", "not \"used up\"", "the mistake the whole break is about", True)]),
    "free": ("free", f"{FREE:.1f} GiB", [
        ("holds", "nothing yet", "never handed to anything", False),
        ("meaning", "not the health figure", "Linux fills idle RAM on purpose", True)]),
}


def static():
    d = Doc(SLUG, "fma-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "fma-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}s-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a segment, or Tab to it, to see whether it is really in use.")
    x, notch = 0.0, {}
    for key, val, _ in SEGS:
        notch[key] = round(bx(x + val / 2))
        x += val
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
                 emphasis="the available band covering free plus reclaimable cache",
                 resting="the whole bar and the available band (static asset)",
                 a11y={"static": {"title_id": "fma-s-title", "desc_id": "fma-s-desc"},
                       "interactive": {"title_id": "fma-i-title", "desc_id": "fma-i-desc",
                                       "fields": "the used, cache and free segments, keyboard focusable"}},
                 facts={"source": "the note's free -h output, parsed from the note",
                        "model": "available = free + reclaimable page cache; used + free + buff/cache = total",
                        "verified": (f"The generator asserts {USED}+{FREE}+{CACHE} = {TOTAL} GiB, that available "
                                     f"({AVAIL}) exceeds free eightfold, and that it is over 85% of free plus cache.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

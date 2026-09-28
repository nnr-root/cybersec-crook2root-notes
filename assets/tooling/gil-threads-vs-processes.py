#!/usr/bin/env python3
"""gil-threads-vs-processes — the note's six CPU-bound timings: threads stay flat, processes stop at the core count.

Used in Tooling & Scripting/Programming for Security/Python.md ("The measurement, on a real
box"). Writes, next to this file:
    gil-threads-vs-processes.svg              static (embedded in the note)
    gil-threads-vs-processes.interactive.svg  interactive (the website)
    gil-threads-vs-processes.yaml             sidecar

The core count and all six timings are parsed from the note's measurement block. The
generator asserts the relationships the note argues from: the thread timings never drop
below the one-thread time (the GIL serialises them); eight threads is 0.04 s slower than one;
four processes are at least 40% faster than one; and eight processes are no faster than four,
because the machine has two cores. It draws the six values as bars on one time axis to scale,
with a reference line at a perfect two-core split of the single-thread time.

    python3 assets/tooling/gil-threads-vs-processes.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "gil-threads-vs-processes"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Tooling & Scripting/Programming for Security/Python.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

CPUS = int(re.search(r"\ncpus: (\d+)\n", TEXT)[1])
ROWS = [(m[1], int(m[2]), float(m[3])) for m in
        re.finditer(r"^(threads|procs)\s+k=(\d+)\s+([\d.]+)s$", TEXT, re.M)]
T = {(kind, k): v for kind, k, v in ROWS}

assert CPUS == 2 and len(ROWS) == 6
assert min(T[("threads", k)] for k in (1, 4, 8)) >= T[("threads", 1)]      # threads never beat one
assert round(T[("threads", 8)] - T[("threads", 1)], 2) == 0.04              # the note's "extra 0.04s"
assert T[("procs", 4)] <= 0.6 * T[("procs", 1)]                             # processes scale...
assert T[("procs", 8)] == T[("procs", 4)]                                   # ...until the core count
IDEAL = T[("threads", 1)] / CPUS

# ---- geometry ------------------------------------------------------------------------
X0, X1 = 150, 660
TMAX = 0.35
BH = 22


def tx(t):
    return X0 + (X1 - X0) * t / TMAX


GROUPS = [("threads", "threads", "one lock, shared", 108), ("procs", "processes", "one lock each", 238)]

CSS = """
    .bar     { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.3; stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1; }
    .bar-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.2; stroke: $ACC; stroke-width: 1.25; }
    .ideal   { stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 5 4; fill: none; }
    .grid    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .hit     { fill: transparent; }
    .gl      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .gq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .kl      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .bv      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .bv-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .il      { fill: $ACC; font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "CPU-bound Python on two cores: threads stay flat at ~0.3 s, processes halve it and then stop"
DESC = (f"The six timings from the note's measurement, 400,000 SHA-256 iterations split across a growing number of "
        f"workers on a {CPUS}-core machine, drawn as bars on one time axis. Threads: {T[('threads', 1)]} seconds with one "
        f"worker, {T[('threads', 4)]} with four, {T[('threads', 8)]} with eight — no faster, and slightly slower, because "
        f"the global interpreter lock lets only one thread run Python bytecode at a time. Processes: "
        f"{T[('procs', 1)]} seconds with one worker, {T[('procs', 4)]} with four, {T[('procs', 8)]} with eight — halved once "
        f"both cores are busy, then flat, because a worker count above the core count adds nothing. A dashed line at "
        f"{IDEAL:.3f} seconds marks a perfect two-core split of the one-thread time.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">More workers, same lock '
          f'<tspan class="sub" dx="8">CPython 3.11 · {CPUS} cores · 400,000 SHA-256 iterations</tspan></text>')
    ay = GROUPS[1][3] + 3 * (BH + 10) + 6
    for t in (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35):
        x = tx(t)
        d.add(f'<line class="grid" x1="{x:.1f}" y1="{GROUPS[0][3] - 14}" x2="{x:.1f}" y2="{ay}"/>')
        d.text(x, ay + 14, f"{t:.2f}s", "ax mono", "middle")
    xi = tx(IDEAL)
    d.add(f'<line class="ideal" x1="{xi:.1f}" y1="{GROUPS[0][3] - 20}" x2="{xi:.1f}" y2="{ay}"/>')
    d.text(xi + 4, GROUPS[0][3] - 24, f"perfect 2-core split · {IDEAL:.3f}s", "il")
    for kind, name, sub, y0 in GROUPS:
        d.add(f'<g id="{d.p}f-{kind}">')
        d.add(f'<rect class="hit" x="40" y="{y0 - 34}" width="{W - 80}" height="{3 * (BH + 10) + 30}"/>', 4)
        d.add(f'<text class="gl" x="40" y="{y0 - 14}">{name}</text>', 4)
        d.add(f'<text class="gq" x="{40 + (78 if kind == "threads" else 90)}" y="{y0 - 14}">{sub}</text>', 4)
        for i, k in enumerate((1, 4, 8)):
            y = y0 + i * (BH + 10)
            v = T[(kind, k)]
            hot = kind == "procs" and k > 1
            d.add(f'<text class="kl mono" x="{X0 - 10}" y="{y + 15}" text-anchor="end">k={k}</text>', 4)
            d.add(f'<rect class="{"bar-a" if hot else "bar"}" x="{X0 + .5}" y="{y + .5}" width="{tx(v) - X0 - 1:.1f}" height="{BH}" rx="2"/>', 4)
            d.add(f'<text class="{"bv-a" if hot else "bv"} mono" x="{tx(v) + 6:.1f}" y="{y + 15}">{v:.2f}s</text>', 4)
        d.add('</g>')
    ry = ay + 52
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Measure one worker against many before choosing. </tspan>'
          'Flat means CPU-bound under the GIL;</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">faster until the core count means processes are doing real parallel work.</text>')
    return ry + 20


CARDS = {
    "threads": ("threads", f"{T[('threads', 1)]:.2f}s → {T[('threads', 8)]:.2f}s", [
        ("why flat", "the GIL", "one thread runs bytecode at a time", True),
        ("8 vs 1", f"+{T[('threads', 8)] - T[('threads', 1)]:.2f}s", "lock contention, nothing else", False),
        ("good for", "I/O-bound work", "the lock is released while waiting", False)]),
    "procs": ("processes", f"{T[('procs', 1)]:.2f}s → {T[('procs', 4)]:.2f}s", [
        ("why faster", "one interpreter each", "one GIL each, both cores busy", True),
        ("8 vs 4", "no change", f"bounded by {CPUS} cores, not workers", True),
        ("k=1 cost", f"{T[('procs', 1)]:.2f}s vs {T[('threads', 1)]:.2f}s", "spawning a process is not free", False)]),
}


def static():
    d = Doc(SLUG, "gtp-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "gtp-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a group, or Tab to it, to see why it behaves that way.")
    drawer(d, ct, ch, CARDS, {"threads": 80, "procs": 90})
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
                 emphasis="flat thread bars against process bars that halve and then stop at the core count",
                 resting="all six timings on one axis with the two-core reference line (static asset)",
                 a11y={"static": {"title_id": "gtp-s-title", "desc_id": "gtp-s-desc"},
                       "interactive": {"title_id": "gtp-i-title", "desc_id": "gtp-i-desc",
                                       "fields": "the thread and process groups, keyboard focusable"}},
                 facts={"source": "the note's CPython 3.11 measurement block",
                        "model": "the GIL serialises CPU-bound threads; processes parallelise up to the core count",
                        "verified": ("The generator asserts threads never beat one worker (+0.04 s at eight), four "
                                     "processes are at least 40% faster than one, and eight equal four on two cores.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

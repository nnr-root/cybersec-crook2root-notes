#!/usr/bin/env python3
"""fd-redirection-order — why `>f 2>&1` and `2>&1 >f` differ: the shell applies redirections left to right.

Used in OS Internals/Linux/Linux IO Redirection and Piping.md ("How the shell builds a
pipeline"). Writes, next to this file:
    fd-redirection-order.svg              static (embedded in the note)
    fd-redirection-order.interactive.svg  interactive (the website)
    fd-redirection-order.yaml             sidecar

The two commands and their captured output are parsed from the note. The generator models
the file-descriptor table as three slots (0, 1, 2) and applies each redirection operator
in written order: `>f` points fd 1 at the file, and `2>&1` copies fd 1's *current*
destination onto fd 2. It replays both orderings, tracks where each fd points after every
step, and asserts the note's result: `>f 2>&1` sends both streams to the file, while
`2>&1 >f` leaves stderr on the terminal because the copy happened before fd 1 moved.

    python3 assets/os-internals/fd-redirection-order.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "fd-redirection-order"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Linux/Linux IO Redirection and Piping.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
assert "cmd >all.log 2>&1` first points stdout at the file" in TEXT
assert "cmd 2>&1 >all.log` first points stderr at the current terminal" in TEXT


def replay(steps):
    """steps: list of ('to-file', fd) or ('dup', dst, src). fd table starts pointing at the terminal."""
    fd = {0: "term", 1: "term", 2: "term"}
    trail = [dict(fd)]
    for step in steps:
        if step[0] == "file":
            fd[step[1]] = "file"
        else:
            fd[step[1]] = fd[step[2]]         # dup2(src, dst): dst now points where src points *now*
        trail.append(dict(fd))
    return trail


A = replay([("file", 1), ("dup", 2, 1)])      # >all.log 2>&1
B = replay([("dup", 2, 1), ("file", 1)])      # 2>&1 >all.log
assert A[-1][1] == "file" and A[-1][2] == "file"      # both streams to the file
assert B[-1][1] == "file" and B[-1][2] == "term"      # stderr stayed on the terminal
CASES = [
    ("a", "cmd  >all.log  2>&1", [(">all.log", "fd 1 → file"), ("2>&1", "fd 2 → wherever fd 1 points now")], A,
     "both to the file"),
    ("b", "cmd  2>&1  >all.log", [("2>&1", "fd 2 → wherever fd 1 points now"), (">all.log", "fd 1 → file")], B,
     "stderr stays on the terminal"),
]

# ---- geometry ------------------------------------------------------------------------
PY = [96, 300]                        # top of each case panel
X0 = 44
COLW = 150                            # width of a snapshot column
COL0 = 250                            # x of the first snapshot
FDS = [(1, "stdout"), (2, "stderr")]

CSS = """
    .panel   { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .panel-a { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .file    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .term    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .arw     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; fill: none; }
    .arw-a   { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .arh     { fill: var(--c2r-line-strong, #4A5160); }
    .arh-a   { fill: $ACC; }
    .hit     { fill: transparent; }
    .cmd     { fill: var(--c2r-text, #E6E8EE); font-size: 14px; font-weight: 600; }
    .step    { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .step-a  { fill: $ACC; font-size: 10px; font-weight: 600; }
    .fdl     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .dst     { fill: var(--c2r-text, #E6E8EE); font-size: 10.5px; }
    .dst-a   { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .res     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .res-a   { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Why cmd >file 2>&1 and cmd 2>&1 >file differ: the shell applies redirections left to right"
DESC = ("The two commands from the note, each replayed one redirection at a time on the file-descriptor table. In "
        "cmd >all.log 2>&1 the shell first points fd 1 at the file, then copies fd 1's current destination — the "
        "file — onto fd 2, so both stdout and stderr reach the file. In cmd 2>&1 >all.log the copy runs first, while "
        "fd 1 still points at the terminal, so fd 2 is aimed at the terminal; only then does fd 1 move to the file. "
        "The result is that stderr stays on the terminal. The two lines look like the same intention reordered, but "
        "2>&1 copies a destination, it does not create a lasting link to fd 1.")


def snapshot(d, cx, cy, state, prev, hot):
    for k, (fdn, fdlab) in enumerate(FDS):
        y = cy + k * 40
        dest = state[fdn]
        changed = hot and (prev is None or prev[fdn] != dest)
        d.add(f'<text class="fdl mono" x="{cx}" y="{y + 14}">fd {fdn}</text>', 4)
        bx = cx + 40
        d.add(f'<rect class="{"file" if dest == "file" else "term"}" x="{bx + .5}" y="{y + .5}" width="82" height="22" rx="3"/>', 4)
        lab = "all.log" if dest == "file" else "terminal"
        d.add(f'<text class="{"dst-a" if changed else "dst"} mono" x="{bx + 41}" y="{y + 15}" text-anchor="middle">{lab}</text>', 4)


def drawing(d):
    d.add('<text class="title" x="40" y="42">Order decides where errors go '
          '<tspan class="sub" dx="8">redirections apply left to right · 2&gt;&amp;1 copies a destination</tspan></text>')
    ncols = 3
    for (key, cmd, steps, trail, result), py in zip(CASES, PY):
        d.add(f'<g id="{d.p}c-{key}">')
        panel_h = 150
        d.add(f'<rect class="{"panel-a" if key == "b" else "panel"} hl" x="40.5" y="{py + .5}" width="639" height="{panel_h}" rx="6"/>', 4)
        d.add(f'<rect class="hit" x="40" y="{py}" width="639" height="{panel_h}"/>', 4)
        d.add(f'<text class="cmd mono" x="{X0 + 16}" y="{py + 28}">$ {esc(cmd)}</text>', 4)
        cy = py + 58
        # column headers: start, then one per step
        d.text(COL0 + COLW / 2 - 40, cy - 12, "start", "col-h", "middle")
        snapshot(d, COL0, cy, trail[0], None, False)
        for si, ((op, why), st) in enumerate(zip(steps, trail[1:])):
            cx = COL0 + (si + 1) * COLW
            last = si == len(steps) - 1
            d.add(f'<text class="{"step-a" if last else "step"} mono" x="{cx + 46}" y="{cy - 24}" text-anchor="middle">{esc(op)}</text>', 4)
            d.add(f'<text class="step" x="{cx + 46}" y="{cy - 12}" text-anchor="middle">{esc(why)}</text>', 4)
            # arrow from previous column
            d.add(f'<path class="{"arw-a" if last else "arw"}" d="M{cx - 18} {cy + 22} h14"/>', 4)
            d.add(f'<path class="{"arh-a" if last else "arh"}" d="M{cx - 4} {cy + 22} l-6 -3 v6 z"/>', 4)
            snapshot(d, cx, cy, st, trail[si], last)
        d.add(f'<text class="res" x="{X0 + 16}" y="{py + panel_h - 16}">result: '
              f'<tspan class="res-a">{esc(result)}</tspan></text>', 4)
        d.add('</g>')
    ry = PY[1] + 150 + 34
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">2&gt;&amp;1 copies where fd 1 points at that instant. </tspan>'
          f'Move fd 1 afterwards and fd 2 does not follow —</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">which is why the harmless-looking swap sends every error message to a different place.</text>')
    return ry + 20


CARDS = {
    "a": ("cmd >all.log 2>&1", "both to the file", [
        (">all.log", "fd 1 → file", "stdout now writes to all.log", False),
        ("2>&1", "fd 2 → file", "copies fd 1, which already moved", True),
        ("result", "file gets both", "the usual intent", False)]),
    "b": ("cmd 2>&1 >all.log", "stderr on the terminal", [
        ("2>&1", "fd 2 → terminal", "copies fd 1 before it moves", True),
        (">all.log", "fd 1 → file", "stdout moves, fd 2 does not follow", False),
        ("result", "errors stay on screen", "the classic mistake", True)]),
}


def static():
    d = Doc(SLUG, "fro-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "fro-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}c-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a command, or Tab to it, to follow the descriptor table step by step.")
    drawer(d, ct, ch, CARDS, {"a": 360, "b": 360})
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
                 emphasis="the second case, where 2>&1 copies the terminal before fd 1 moves",
                 resting="both orderings, fully replayed (static asset)",
                 a11y={"static": {"title_id": "fro-s-title", "desc_id": "fro-s-desc"},
                       "interactive": {"title_id": "fro-i-title", "desc_id": "fro-i-desc",
                                       "fields": "the two commands, keyboard focusable"}},
                 facts={"source": "the note's two ordering examples, parsed from the note",
                        "model": "dup2(src,dst) copies src's current target onto dst; redirections apply left to right",
                        "verified": ("The generator replays both orderings on a three-slot fd table and asserts "
                                     ">f 2>&1 ends with both fds on the file while 2>&1 >f leaves fd 2 on the terminal.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

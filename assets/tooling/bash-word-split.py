#!/usr/bin/env python3
"""bash-word-split — one value, two argument vectors: what quoting changes in `printf '[%s]\\n' $f`.

Used in Tooling & Scripting/Programming for Security/Bash.md ("One mechanism, two
outcomes"). Writes, next to this file:
    bash-word-split.svg              static (embedded in the note)
    bash-word-split.interactive.svg  interactive (the website)
    bash-word-split.yaml             sidecar

The variable's value and both printf outputs are parsed from the note's session. The
generator applies Bash's default field splitting itself — split the unquoted expansion on
characters in the default IFS (space, tab, newline) and drop empty fields — and leaves the
quoted expansion whole. It asserts each result reproduces the bracketed lines the note shows:
two arguments unquoted, one quoted. Each character of the value is drawn in its own cell with
the IFS character marked, so the split point is exactly where the drawing puts it.

    python3 assets/tooling/bash-word-split.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "bash-word-split"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Tooling & Scripting/Programming for Security/Bash.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

VALUE = re.search(r"\n\$ f='([^']+)'\n", TEXT)[1]
m = re.search(r"\$ printf '\[%s\]\\n' \$f\n((?:\[[^\]]*\]\n)+)\$ printf '\[%s\]\\n' \"\$f\"\n((?:\[[^\]]*\]\n)+)", TEXT)
UNQ_OUT = re.findall(r"\[([^\]]*)\]", m[1])
Q_OUT = re.findall(r"\[([^\]]*)\]", m[2])
IFS = " \t\n"

UNQ = [w for w in re.split(f"[{re.escape(IFS)}]+", VALUE) if w]
QUO = [VALUE]
assert UNQ == UNQ_OUT == ["auth", "log.txt"] and QUO == Q_OUT == ["auth log.txt"]
SPLIT_AT = [i for i, c in enumerate(VALUE) if c in IFS]
assert SPLIT_AT == [4]

# ---- geometry ------------------------------------------------------------------------
CW = 26
VX = 250
VY = 100
AY = [210, 318]
SW = 118

CSS = """
    .ch      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ifs     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.25; stroke: $ACC; stroke-width: 1.5; }
    .slot    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .slot-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .cut     { stroke: $ACC; stroke-width: 1.5; stroke-dasharray: 4 3; fill: none; }
    .hit     { fill: transparent; }
    .cv      { fill: var(--c2r-text, #E6E8EE); font-size: 14px; }
    .cv-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .lab     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .lab-a   { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .cmd     { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .ai      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .av      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .av-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "One value, two argument lists: unquoted $f becomes two arguments, quoted \"$f\" stays one"
DESC = (f"The value '{VALUE}', {len(VALUE)} characters with a space at position {SPLIT_AT[0]}, drawn one character "
        f"per cell with the space marked as an IFS character. Below, the argument vector printf receives each way. "
        f"Unquoted, the shell splits the expansion on the space: argv[1] is the format string, argv[2] is "
        f"'{UNQ[0]}' and argv[3] is '{UNQ[1]}' — two arguments where one was meant, so printf prints two bracketed "
        f"lines. Quoted, the same {len(VALUE)} characters arrive as one argument, argv[2] = '{VALUE}', space included, "
        f"and printf prints one line.")


def argv(d, key, y, cmd, args, hot):
    d.add(f'<g id="{d.p}f-{key}">')
    d.add(f'<rect class="hit" x="40" y="{y - 34}" width="{W - 80}" height="96"/>', 4)
    d.add(f'<text class="{"lab-a" if hot else "lab"}" x="40" y="{y - 14}">{esc(cmd[0])}</text>', 4)
    d.add(f'<text class="cmd mono" x="{40 + len(cmd[0]) * 7.6 + 12:.1f}" y="{y - 14}">{esc(cmd[1])}</text>', 4)
    slots = ["printf", "[%s]\\n"] + args
    x = 40
    for i, a in enumerate(slots):
        w = max(SW, len(a) * 8.2 + 24)
        data = i >= 2
        cls = ("slot-a" if hot else "slot") if data else "slot"
        d.add(f'<rect class="{cls}" x="{x + .5:.1f}" y="{y + .5}" width="{w - 1:.1f}" height="34" rx="4"/>', 4)
        d.add(f'<text class="ai mono" x="{x + 6:.1f}" y="{y + 12}">argv[{i}]</text>', 4)
        d.add(f'<text class="{("av-a" if hot else "av") if data else "av"} mono" x="{x + w / 2:.1f}" y="{y + 27}" '
              f'text-anchor="middle">{esc(a)}</text>', 4)
        x += w + 8
    d.add(f'<text class="rq" x="{x + 4:.1f}" y="{y + 22}">{len(args)} data argument{"s" if len(args) > 1 else ""}</text>', 4)
    d.add('</g>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">Quoting decides the argument count '
          '<tspan class="sub" dx="8">Bash · field splitting on IFS</tspan></text>')
    d.text(40, VY + 22, f"f='{VALUE}'", "cmd mono")
    for i, c in enumerate(VALUE):
        x = VX + i * CW
        ifs = c in IFS
        d.add(f'<rect class="{"ifs" if ifs else "ch"}" x="{x + 1}" y="{VY}" width="{CW - 2}" height="32" rx="3"/>')
        d.add(f'<text class="{"cv-a" if ifs else "cv"} mono" x="{x + CW / 2}" y="{VY + 21}" text-anchor="middle">{"SP" if c == " " else esc(c)}</text>')
    cx = VX + SPLIT_AT[0] * CW + CW / 2
    d.add(f'<path class="cut" d="M{cx} {VY + 36} V{AY[0] - 40}"/>')
    d.text(cx + 8, VY + 58, "a space is in IFS: the unquoted expansion is cut here", "rq")
    argv(d, "unq", AY[0], ("unquoted", "printf '[%s]\\n' $f"), UNQ, True)
    argv(d, "quo", AY[1], ("quoted", "printf '[%s]\\n' \"$f\""), QUO, False)
    ry = AY[1] + 80
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Quotes do not change the value; they change the count. </tspan>'
          'The shell splits the</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">expansion after substituting it, so an IFS character in the data becomes an argument boundary.</text>')
    return ry + 20


CARDS = {
    "unq": ("unquoted $f", f"{len(UNQ)} arguments", [
        ("argv[2]", UNQ[0], "the text before the space", True),
        ("argv[3]", UNQ[1], "the text after it", True),
        ("shellcheck", "SC2086", "flags the unquoted expansion", False)]),
    "quo": ("quoted \"$f\"", "1 argument", [
        ("argv[2]", VALUE, "the whole value, space included", True),
        ("rule", "quote every expansion", "unless splitting is the point", False)]),
}


def static():
    d = Doc(SLUG, "bws-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "bws-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover an argument list, or Tab to it.")
    drawer(d, ct, ch, CARDS, {"unq": 330, "quo": 330})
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
                 emphasis="the space cell and the two argv slots it produces when unquoted",
                 resting="the value's characters and both argument vectors (static asset)",
                 a11y={"static": {"title_id": "bws-s-title", "desc_id": "bws-s-desc"},
                       "interactive": {"title_id": "bws-i-title", "desc_id": "bws-i-desc",
                                       "fields": "the unquoted and quoted argument vectors, keyboard focusable"}},
                 facts={"source": "the note's printf '[%s]\\n' session",
                        "model": "unquoted expansions undergo field splitting on IFS; quoted ones do not",
                        "verified": ("The generator splits the value on the default IFS and asserts two fields "
                                     "unquoted and one quoted, matching the note's printed brackets.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

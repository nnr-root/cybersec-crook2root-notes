#!/usr/bin/env python3
"""macos-time-epochs — one instant, four stored numbers: the epochs macOS evidence counts from, to scale.

Used in OS Internals/macOS/macOS Observability Incident Response & Forensics.md ("Evidence
Sources & Time"). Writes, next to this file:
    macos-time-epochs.svg              static (embedded in the note)
    macos-time-epochs.interactive.svg  interactive (the website)
    macos-time-epochs.yaml             sidecar

The four `date -u -r` conversions are parsed from the note. The generator evaluates each
shell arithmetic expression itself — Unix seconds as-is, Cocoa seconds plus 978307200,
1904-based seconds minus 2082844800, 1601-based microseconds divided down and shifted by
11644473600 — and asserts every one lands on the note's collection instant, 2026-07-31
12:30:11 UTC, a Friday, matching the four output lines. It derives each offset from the
calendar rather than trusting the constants, draws a bar from each epoch to that instant
on a year axis to scale, and asserts the note's warning: the Cocoa number read as Unix
seconds is 1995-07-31 12:30:11, exactly 31 years early.

    python3 assets/os-internals/macos-time-epochs.py
"""
import datetime as dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "macos-time-epochs"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/macOS/macOS Observability Incident Response & Forensics.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
UTC = dt.timezone.utc


def unix_of(y, mo=1, d=1):
    return int(dt.datetime(y, mo, d, tzinfo=UTC).timestamp())


INSTANT = dt.datetime(2026, 7, 31, 12, 30, 11, tzinfo=UTC)
T = int(INSTANT.timestamp())
assert "2026-07-31T12:30:11Z" in TEXT

UNIX = int(re.search(r"date -u -r (\d+) +# Unix seconds", TEXT)[1])
m = re.search(r"date -u -r \$\(\((\d+) \+ (\d+)\)\) +# Cocoa", TEXT)
COCOA, C_OFF = int(m[1]), int(m[2])
m = re.search(r"date -u -r \$\(\((\d+) - (\d+)\)\) +# seconds since 1904", TEXT)
HFS, H_OFF = int(m[1]), int(m[2])
m = re.search(r"date -u -r \$\(\((\d+) / 1000000 - (\d+)\)\) +# microseconds since 1601", TEXT)
CHROME, W_OFF = int(m[1]), int(m[2])

assert C_OFF == unix_of(2001) and H_OFF == -unix_of(1904) and W_OFF == -unix_of(1601)
assert UNIX == T and COCOA + C_OFF == T and HFS - H_OFF == T and CHROME // 1_000_000 - W_OFF == T
assert CHROME % 1_000_000 == 0
assert INSTANT.strftime("%a %b %d %H:%M:%S UTC %Y") == "Fri Jul 31 12:30:11 UTC 2026"
assert TEXT.count("Fri Jul 31 12:30:11 UTC 2026\n") == 4
GHOST = dt.datetime.fromtimestamp(COCOA, UTC)                    # Cocoa read as if it were Unix
assert GHOST == INSTANT.replace(year=1995)
assert "the Cocoa value 807193811 becomes 1995-07-31 12:30:11" in TEXT and "31 years early" in TEXT

# key, epoch year, label, stored value, unit, used by
ROWS = [
    ("chrome", 1601, "Chromium/WebKit", f"{CHROME}", "µs", "Chromium History, some app databases"),
    ("hfs", 1904, "HFS+", f"{HFS}", "s", "legacy HFS+ catalog dates"),
    ("unix", 1970, "Unix", f"{UNIX}", "s", "TCC.db, quarantine xattr, most logs"),
    ("cocoa", 2001, "Cocoa", f"{COCOA}", "s", "QuarantineEventsV2, KnowledgeC, plists"),
]

# ---- geometry ------------------------------------------------------------------------
AX0, AX1 = 56, 664
Y0, Y1 = 1600, 2030
ROW0 = 106
RS = 40
BH = 14


def yx(year_frac):
    return AX0 + (AX1 - AX0) * (year_frac - Y0) / (Y1 - Y0)


def frac(t):
    return t.year + (t.timetuple().tm_yday - 1 + t.hour / 24) / (366 if t.year % 4 == 0 else 365)


XI = yx(frac(INSTANT))
AXY = ROW0 + 5 * RS + 6

CSS = """
    .bar     { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.28; stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1; }
    .bar-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.2; stroke: $ACC; stroke-width: 1.25; }
    .ghost   { fill: none; stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; stroke-dasharray: 4 3; }
    .now     { stroke: $ACC; stroke-width: 1.5; }
    .guide   { stroke: var(--c2r-line, #2F3440); stroke-width: 1; stroke-dasharray: 2 3; }
    .axis    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .tick    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .hit     { fill: transparent; }
    .lab     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .lab-a   { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .gl      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .yr      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .nowl    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "One instant, four numbers: the epochs macOS evidence counts from, on one time axis"
DESC = (f"A time axis from 1600 to 2030 drawn to scale. The instant {INSTANT:%Y-%m-%d %H:%M:%S} UTC is a vertical line "
        f"near the right edge. Four bars run to it from the epochs macOS evidence uses, each labelled with the number an "
        f"artifact stores for that same instant: from 1601-01-01, {CHROME} microseconds, the Chromium and WebKit form; "
        f"from 1904-01-01, {HFS} seconds, the legacy HFS+ form; from 1970-01-01, {UNIX} seconds, Unix time; and from "
        f"2001-01-01, {COCOA} seconds, Cocoa or Mac absolute time. The numbers differ only because the bars start in "
        f"different places. A fifth, dashed bar shows the classic error: the Cocoa number measured from 1970 instead of "
        f"2001 ends in July 1995, a plausible date exactly 31 years early.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">A timestamp is a distance from an origin '
          '<tspan class="sub" dx="8">four epochs · one instant · to scale</tspan></text>')
    d.add(f'<line class="now" x1="{XI:.1f}" y1="{ROW0 - 26}" x2="{XI:.1f}" y2="{AXY}"/>')
    d.add(f'<text class="nowl mono" x="{XI:.1f}" y="{ROW0 - 32}" text-anchor="end">{INSTANT:%Y-%m-%d %H:%M:%S} UTC</text>')
    for i, (key, year, name, val, unit, _) in enumerate(ROWS):
        y = ROW0 + i * RS
        x0 = yx(year)
        hot = key in ("unix", "cocoa")
        d.add(f'<line class="guide" x1="{x0 + .5:.1f}" y1="{y + BH}" x2="{x0 + .5:.1f}" y2="{AXY}"/>')
        d.add(f'<g id="{d.p}r-{key}">')
        d.add(f'<rect class="hit" x="{AX0}" y="{y - 20}" width="{XI - AX0:.1f}" height="{BH + 22}"/>', 4)
        d.add(f'<rect class="{"bar-a" if hot else "bar"} hl" x="{x0 + .5:.1f}" y="{y + .5}" width="{XI - x0 - 1:.1f}" '
              f'height="{BH}" rx="2"/>', 4)
        d.add(f'<text class="{"lab-a" if hot else "lab"}" x="{XI - 6:.1f}" y="{y - 5}" text-anchor="end">{esc(name)} '
              f'<tspan class="mono">{val}</tspan> {unit}</text>', 4)
        d.add('</g>')
    # the wrong-epoch reading
    y = ROW0 + 4 * RS
    gx0, gx1 = yx(1970), yx(frac(GHOST))
    d.add(f'<g id="{d.p}r-ghost">')
    d.add(f'<rect class="hit" x="{AX0}" y="{y - 20}" width="{XI - AX0:.1f}" height="{BH + 22}"/>', 4)
    d.add(f'<rect class="ghost hl" x="{gx0 + .5:.1f}" y="{y + .5}" width="{gx1 - gx0 - 1:.1f}" height="{BH}" rx="2"/>', 4)
    d.add(f'<text class="gl" x="{gx1 - 4:.1f}" y="{y - 5}" text-anchor="end">Cocoa <tspan class="mono">{COCOA}</tspan> '
          f'read from 1970 → {GHOST:%Y-%m-%d}</text>', 4)
    d.add('</g>')
    d.add(f'<line class="axis" x1="{AX0}" y1="{AXY}" x2="{AX1}" y2="{AXY}"/>')
    for yr in range(1600, 2031, 100):
        d.add(f'<line class="tick" x1="{yx(yr):.1f}" y1="{AXY}" x2="{yx(yr):.1f}" y2="{AXY + 4}"/>')
    for yr, anchor in [(1601, "start"), (1904, "middle"), (1970, "end"), (2001, "start")]:
        x = yx(yr) + (-3 if anchor == "end" else 3 if anchor == "start" and yr == 2001 else 0)
        d.add(f'<line class="tick" x1="{yx(yr):.1f}" y1="{AXY}" x2="{yx(yr):.1f}" y2="{AXY + 8}"/>')
        d.text(x, AXY + 21, f"{yr}", "yr mono", anchor)
    ry = AXY + 58
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Every number above is the same moment. </tspan>'
          'Record which origin an artifact counts from</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">before its number; the wrong origin converts cleanly to a wrong date.</text>')
    return ry + 20


CARDS = {k: (f"{name} time", f"since {year}-01-01", [
    ("stores", f"{val} {unit}", "for this one instant", k in ("unix", "cocoa")),
    ("to Unix", {"chrome": f"÷ 10⁶ − {W_OFF}", "hfs": f"− {H_OFF}", "unix": "as is",
                 "cocoa": f"+ {C_OFF}"}[k], "the date -u -r arithmetic", False),
    ("found in", used, "on a Mac under investigation", False)])
    for k, year, name, val, unit, used in ROWS}
CARDS["ghost"] = ("the wrong-epoch trap", f"{COCOA} from 1970", [
    ("lands on", f"{GHOST:%Y-%m-%d %H:%M:%S}", "a real, plausible date", True),
    ("error", f"{C_OFF} s", "exactly 31 years early", True),
    ("guard", "record the origin", "with every extracted value", False)])


def notch(k):
    if k == "ghost":
        return round((yx(1970) + yx(frac(GHOST))) / 2)
    year = {r[0]: r[1] for r in ROWS}[k]
    return round(max((yx(year) + XI) / 2, 80))


def static():
    d = Doc(SLUG, "mte-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "mte-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a bar, or Tab to it, to see where that number comes from.")
    drawer(d, ct, ch, CARDS, {k: notch(k) for k in CARDS})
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
                 emphasis="four bars from four origins ending on one instant, and the dashed wrong-epoch bar",
                 resting="the axis, all four epoch bars and the trap (static asset)",
                 a11y={"static": {"title_id": "mte-s-title", "desc_id": "mte-s-desc"},
                       "interactive": {"title_id": "mte-i-title", "desc_id": "mte-i-desc",
                                       "fields": "the four epoch bars and the wrong-epoch bar, keyboard focusable"}},
                 facts={"source": "the note's four date -u -r conversions and their output",
                        "model": "Unix 1970, Cocoa 2001, HFS+ 1904, Chromium/WebKit 1601 (microseconds)",
                        "verified": ("The generator derives each epoch offset from the calendar, asserts all four "
                                     "conversions equal 2026-07-31 12:30:11 UTC (a Friday), and that the Cocoa value "
                                     "read as Unix time is 1995-07-31 12:30:11.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

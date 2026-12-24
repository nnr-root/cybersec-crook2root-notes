#!/usr/bin/env python3
"""snapshot-stream-gap — the note's fifteen minutes on one axis: two osquery snapshots miss a three-minute process the Sysmon stream records.

Used in Tooling & Scripting/Tooling/Defensive Tools/Endpoint Telemetry Tools/osquery.md ("A
snapshot cannot see what already exited"). Writes, next to this file:
    snapshot-stream-gap.svg              static (embedded in the note)
    snapshot-stream-gap.interactive.svg  interactive (the website)
    snapshot-stream-gap.yaml             sidecar

The schedule interval, the two query times, the process start time and its lifetime are all
parsed from the note's session and prose. The generator asserts the arithmetic the note's
argument rests on: the two runs are exactly one interval apart, both return zero rows, and the
process starts after the first run and has exited before the second — it lives entirely
inside the gap. Everything is drawn on one minute-scaled axis.

    python3 assets/tooling/snapshot-stream-gap.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer  # noqa: E402

SLUG = "snapshot-stream-gap"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Tooling & Scripting/Tooling/Defensive Tools/Endpoint Telemetry Tools/osquery.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")


def mins(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def hhmm(m):
    return f"{m // 60}:{m % 60:02d}"


INTERVAL = int(re.search(r"runs this query every (\d+) seconds", TEXT)[1])
Q1 = mins(re.search(r"# (\d+:\d+) scheduled query runs — clean\n", TEXT)[1])
START, PROC = re.search(r"# (\d+:\d+) attacker runs (\S+\.exe)", TEXT).groups()
START = mins(START)
Q2 = mins(re.search(r"# (\d+:\d+) next scheduled query runs — clean again", TEXT)[1])
WORDS = {"two": 2, "three": 3, "four": 4, "five": 5}
LIFE = WORDS[re.search(r"even though it lived for (\w+) minutes", TEXT)[1]]
END = START + LIFE
ZERO = re.findall(r"WHERE name LIKE '%mimikatz%';\s+-- 0 rows", TEXT)

assert (Q2 - Q1) * 60 == INTERVAL == 900
assert len(ZERO) == 2
assert Q1 < START and END < Q2                    # the process lives entirely inside the gap
assert PROC == "mimikatz.exe" and LIFE == 3

# ---- geometry ------------------------------------------------------------------------
T0, T1 = Q1 - 2, Q2 + 2
X0, X1 = 178, 676
ROWS = {"snap": 120, "proc": 196, "stream": 272}
AXY = 322


def tx(m):
    return X0 + (X1 - X0) * (m - T0) / (T1 - T0)


CSS = """
    .gap     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.06; stroke: none; }
    .gapb    { stroke: $ACC; stroke-width: 1; stroke-dasharray: 3 3; fill: none; }
    .lane    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .strm    { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 2; }
    .run     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.5; }
    .pbar    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.22; stroke: $ACC; stroke-width: 1.5; }
    .evt     { fill: $ACC; }
    .evl     { stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 2 3; }
    .tick    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .hit     { fill: transparent; }
    .rl      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .rq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .rv      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .pv      { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .ev-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .gl      { fill: $ACC; font-size: 10.5px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = (f"Two osquery runs {INTERVAL} seconds apart both return zero rows; the {LIFE}-minute process between them "
         f"appears only in Sysmon's stream")
DESC = (f"The note's example on one time axis from {hhmm(T0)} to {hhmm(T1)}. Top lane, osquery: the scheduled query runs "
        f"at {hhmm(Q1)} and again at {hhmm(Q2)}, {INTERVAL} seconds apart, and both runs return zero rows. Middle lane: "
        f"{PROC} starts at {hhmm(START)} and has exited by {hhmm(END)}, {LIFE} minutes later, entirely inside the shaded "
        f"gap between the two runs. Bottom lane, Sysmon: a continuous event stream that records a ProcessCreate event, "
        f"Event ID 1, at {hhmm(START)}. The snapshot answers what exists when it runs; the stream records what happened.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">The gap between two snapshots '
          f'<tspan class="sub" dx="8">osquery every {INTERVAL} s · Sysmon continuous</tspan></text>')
    gx0, gx1 = tx(Q1), tx(Q2)
    d.add(f'<rect class="gap" x="{gx0:.1f}" y="{ROWS["snap"] - 26}" width="{gx1 - gx0:.1f}" height="{ROWS["proc"] - ROWS["snap"] + 50}"/>')
    d.text((gx0 + gx1) / 2, ROWS["snap"] - 32, f"blind for {INTERVAL} s: nothing between runs is seen", "gl", "middle")
    for m in range(Q1, Q2 + 1, 3):
        d.add(f'<line class="tick" x1="{tx(m):.1f}" y1="{AXY - 4}" x2="{tx(m):.1f}" y2="{AXY + 4}"/>')
        d.text(tx(m), AXY + 18, hhmm(m), "ax mono", "middle")
    d.add(f'<line class="lane" x1="{X0}" y1="{AXY}" x2="{X1}" y2="{AXY}"/>')

    y = ROWS["snap"]
    d.add(f'<g id="{d.p}f-snap">')
    d.add(f'<rect class="hit" x="40" y="{y - 24}" width="{W - 80}" height="48"/>', 4)
    d.add(f'<text class="rl" x="40" y="{y - 2}">osquery</text>', 4)
    d.add(f'<text class="rq" x="40" y="{y + 14}">snapshot every {INTERVAL} s</text>', 4)
    d.add(f'<line class="lane" x1="{X0}" y1="{y}" x2="{X1}" y2="{y}"/>', 4)
    for q in (Q1, Q2):
        d.add(f'<rect class="run" x="{tx(q) - 7:.1f}" y="{y - 7}" width="14" height="14" rx="2" transform="rotate(45 {tx(q):.1f} {y})"/>', 4)
        d.text(tx(q), y + 26, "0 rows", "rv mono", "middle")
    d.add('</g>')

    y = ROWS["proc"]
    d.add(f'<g id="{d.p}f-proc">')
    d.add(f'<rect class="hit" x="40" y="{y - 24}" width="{W - 80}" height="48"/>', 4)
    d.add(f'<text class="rl" x="40" y="{y - 2}">process</text>', 4)
    d.add(f'<text class="rq" x="40" y="{y + 14}">starts, runs, exits</text>', 4)
    d.add(f'<rect class="pbar" x="{tx(START):.1f}" y="{y - 11}" width="{tx(END) - tx(START):.1f}" height="22" rx="3"/>', 4)
    d.text(tx(END) + 8, y + 4, f"{PROC} · {LIFE} min", "pv mono")
    d.add('</g>')

    y = ROWS["stream"]
    d.add(f'<g id="{d.p}f-stream">')
    d.add(f'<rect class="hit" x="40" y="{y - 24}" width="{W - 80}" height="48"/>', 4)
    d.add(f'<text class="rl" x="40" y="{y - 2}">Sysmon</text>', 4)
    d.add(f'<text class="rq" x="40" y="{y + 14}">event stream, always on</text>', 4)
    d.add(f'<line class="strm" x1="{X0}" y1="{y}" x2="{X1}" y2="{y}"/>', 4)
    d.add(f'<line class="evl" x1="{tx(START):.1f}" y1="{ROWS["proc"] + 12}" x2="{tx(START):.1f}" y2="{y - 6}"/>', 4)
    d.add(f'<circle class="evt" cx="{tx(START):.1f}" cy="{y}" r="5.5"/>', 4)
    d.text(tx(START) + 10, y - 9, f"Event ID 1 · ProcessCreate · {hhmm(START)}", "ev-a")
    d.add('</g>')

    ry = AXY + 58
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A snapshot sees what exists when it runs; a stream sees what happened. </tspan></text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">A process shorter than the schedule interval can fall entirely between two runs. You want both.</text>')
    return ry + 20


CARDS = {
    "snap": ("osquery", f"{hhmm(Q1)} and {hhmm(Q2)}", [
        ("sees", "state at run time", "what exists at that moment", False),
        ("misses", f"anything < {INTERVAL // 60} min", "that starts and exits between runs", True),
        ("best for", "fleet-wide state", "persistence, inventory, live IR", False)]),
    "proc": ("the process", f"{hhmm(START)} → {hhmm(END)}", [
        ("lifetime", f"{LIFE} min", f"shorter than the {INTERVAL // 60}-minute interval", True),
        ("run 1 to start", f"{START - Q1} min", f"not running yet at {hhmm(Q1)}", False),
        ("exit to run 2", f"{Q2 - END} min", f"already gone at {hhmm(Q2)}", False)]),
    "stream": ("Sysmon", f"Event ID 1 at {hhmm(START)}", [
        ("records", "ProcessCreate", "the moment the process starts", True),
        ("keeps", "ordered history", "replayable after the process is gone", False),
        ("pairs with", "osquery", "stream for history, snapshot for state", False)]),
}


def static():
    d = Doc(SLUG, "ssg-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "ssg-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a lane, or Tab to it, to see what it catches and misses.")
    drawer(d, ct, ch, CARDS, {"snap": 80, "proc": 80, "stream": 80})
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
                 emphasis="the process bar inside the shaded gap, and the one stream event beneath it",
                 resting="all three lanes on one time axis with the gap shaded (static asset)",
                 a11y={"static": {"title_id": "ssg-s-title", "desc_id": "ssg-s-desc"},
                       "interactive": {"title_id": "ssg-i-title", "desc_id": "ssg-i-desc",
                                       "fields": "the osquery, process and Sysmon lanes, keyboard focusable"}},
                 facts={"source": "the note's scheduled-query session and its three-minute lifetime",
                        "model": "a point-in-time snapshot misses processes shorter than its interval; an event stream does not",
                        "verified": ("The generator asserts the runs are 900 s apart with zero rows each, and that the "
                                     "process starts after the first run and exits before the second.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

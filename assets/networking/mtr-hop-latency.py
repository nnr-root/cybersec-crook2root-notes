#!/usr/bin/env python3
"""mtr-hop-latency — reading an mtr report as a picture: where the delay enters, and that it stays.

Used in Networking/Network Analysis & Troubleshooting/Performance & Latency Analysis.md
("Finding Where the Slowness Is"). Writes, next to this file:
    mtr-hop-latency.svg              static (embedded in the note)
    mtr-hop-latency.interactive.svg  interactive (the website)
    mtr-hop-latency.yaml             sidecar

The five hops are parsed from the note's mtr report. Each hop is drawn on one latency
axis: best-to-worst as a thin range, average plus and minus one standard deviation as a
band, the average as a dot, and loss beside it. The generator asserts the note's reading:
the first three hops are clean and under 10 ms, latency jumps by more than 80 ms at hop
4, loss and jitter appear there, and both persist to the destination — which is what
makes the hop-4 impairment real rather than a reporting artifact.

    python3 assets/networking/mtr-hop-latency.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "mtr-hop-latency"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Network Analysis & Troubleshooting/Performance & Latency Analysis.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

ROW = re.compile(r"^\s+(\d+)\.\|-- (\S+)\s+([\d.]+)%\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", re.M)
HOPS = [dict(n=int(n), addr=a, loss=float(l), snt=int(s), last=float(la), avg=float(av), best=float(b),
             wrst=float(w), sd=float(sd)) for n, a, l, s, la, av, b, w, sd in ROW.findall(TEXT)]
assert [h["n"] for h in HOPS] == [1, 2, 3, 4, 5]
DEST = HOPS[-1]
assert DEST["addr"] == "192.0.2.10" and f"--report-cycles {DEST['snt']} {DEST['addr']}" in TEXT
assert all(h["loss"] == 0 and h["avg"] < 10 for h in HOPS[:3])                        # clean, near
JUMP = HOPS[3]["avg"] - HOPS[2]["avg"]
assert JUMP > 80                                                                        # "jumps from 9 ms to 88 ms"
assert HOPS[3]["loss"] > 0 and HOPS[3]["sd"] > 10 * HOPS[2]["sd"]                      # loss and jitter appear
assert DEST["loss"] > 0 and abs(DEST["avg"] - HOPS[3]["avg"]) < 5 and DEST["sd"] > 10   # and persist
FIRST_BAD = 4

# ---- geometry ------------------------------------------------------------------------
TOP = 110
RH = 44
AX0, AX1 = 246, 598
MAXMS = 150
LOSSX = 626


def mx(ms):
    return AX0 + (AX1 - AX0) * ms / MAXMS


CSS = """
    .grid    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .axis    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .rng     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; }
    .rng-a   { stroke: $ACC; stroke-width: 1.25; }
    .sd      { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.35; }
    .sd-a    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.35; }
    .avg     { fill: var(--c2r-text, #E6E8EE); }
    .avg-a   { fill: $ACC; }
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .row-a   { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .step    { stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 3 3; fill: none; }
    .step-h  { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .hn      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .ad      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ls      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .ls-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .note-a  { fill: $ACC; font-size: 11px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "An mtr report drawn per hop: latency, jitter and loss enter at hop 4 and persist to the destination"
DESC = ("Five hops from the workstation to 192.0.2.10, thirty probes each, on one latency axis from 0 to 150 "
        "milliseconds. For each hop a thin line spans best to worst, a band spans the average plus and minus one "
        "standard deviation, and a dot marks the average. Hops 1 to 3 sit under 10 milliseconds with tight bands and "
        "no loss. At hop 4, 192.0.2.23, the average jumps to 91 milliseconds, the worst probe reaches 140, the "
        "standard deviation grows to 12, and 2.1 percent of probes are lost. The destination shows the same: 91 "
        "milliseconds average and 2.0 percent loss. Because the impairment continues to the destination, it is real, "
        "and it enters at hop 4.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Where the delay enters '
          '<tspan class="sub" dx="8">mtr, 30 probes per hop · best–worst, average ± σ, loss</tspan></text>')
    bot = TOP + len(HOPS) * RH
    for ms in range(0, MAXMS + 1, 25):
        x = mx(ms)
        d.add(f'<line class="grid" x1="{x:.1f}" y1="{TOP - 6}" x2="{x:.1f}" y2="{bot - 4}"/>')
        d.text(x, bot + 12, f"{ms}", "ax mono", "middle")
    d.text(AX1, bot + 28, "milliseconds, round trip", "ax", "end")
    d.text(LOSSX, TOP - 14, "loss", "col-h")
    d.text(40, TOP - 14, "hop", "col-h")
    for i, h in enumerate(HOPS):
        y = TOP + i * RH
        bad = h["n"] >= FIRST_BAD
        cy = y + (RH - 8) / 2
        d.add(f'<g id="{d.p}h-{h["n"]}">')
        d.add(f'<rect class="{"row-a" if bad else "row"} hl" x="40.5" y="{y + .5}" width="639" height="{RH - 9}" rx="6"/>', 4)
        for ms in range(0, MAXMS + 1, 25):
            d.add(f'<line class="grid" x1="{mx(ms):.1f}" y1="{y + 4}" x2="{mx(ms):.1f}" y2="{y + RH - 13}"/>', 4)
        d.add(f'<text class="hn mono" x="54" y="{cy + 4}">{h["n"]}</text>', 4)
        d.add(f'<text class="ad mono" x="76" y="{cy + 4}">{h["addr"]}</text>', 4)
        d.add(f'<line class="{"rng-a" if bad else "rng"}" x1="{mx(h["best"]):.1f}" y1="{cy}" x2="{mx(h["wrst"]):.1f}" y2="{cy}"/>', 4)
        for v in (h["best"], h["wrst"]):
            d.add(f'<line class="{"rng-a" if bad else "rng"}" x1="{mx(v):.1f}" y1="{cy - 5}" x2="{mx(v):.1f}" y2="{cy + 5}"/>', 4)
        lo, hi = max(h["avg"] - h["sd"], 0), h["avg"] + h["sd"]
        d.add(f'<rect class="{"sd-a" if bad else "sd"}" x="{mx(lo):.1f}" y="{cy - 6}" width="{max(mx(hi) - mx(lo), 2):.1f}" height="12" rx="2"/>', 4)
        d.add(f'<circle class="{"avg-a" if bad else "avg"}" cx="{mx(h["avg"]):.1f}" cy="{cy}" r="4"/>', 4)
        d.add(f'<text class="{"ls-a" if h["loss"] else "ls"} mono" x="{LOSSX}" y="{cy + 4}">{h["loss"]:.1f}%</text>', 4)
        d.add('</g>')
    # the step: from hop 3's average across to hop 4's, then down to it
    c3 = TOP + 2 * RH + (RH - 8) / 2
    c4 = TOP + 3 * RH + (RH - 8) / 2
    x3, x4 = mx(HOPS[2]["avg"]), mx(HOPS[3]["avg"])
    d.add(f'<path class="step" d="M{x3 + 7:.1f} {c3} H{x4:.1f} V{c4 - 7:.1f}"/>')
    d.add(f'<path class="step-h" d="M{x4 - 4:.1f} {c4 - 12:.1f} L{x4:.1f} {c4 - 6:.1f} L{x4 + 4:.1f} {c4 - 12:.1f}"/>')
    d.text((x3 + x4) / 2, c3 - 6, f"+{JUMP:.0f} ms enters here", "note-a", "middle")
    ry = bot + 60
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Only impairment that reaches the destination is real. </tspan>'
          f'Here the jump, the jitter and the loss</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">all start at hop 4 and are still there at hop 5 — so hop 4 is where the problem enters.</text>')
    return ry + 20


def card(h, extra):
    return (f"Hop {h['n']}", h["addr"], [
        ("average", f"{h['avg']:.1f} ms", f"best {h['best']:.1f} · worst {h['wrst']:.1f}", h["n"] >= FIRST_BAD),
        ("jitter", f"σ {h['sd']:.1f} ms", "spread of the thirty probes", h["n"] >= FIRST_BAD and h["sd"] > 5),
        ("loss", f"{h['loss']:.1f}%", extra[0], extra[1])])


CARDS = {
    "1": card(HOPS[0], ("the local gateway, under a millisecond", False)),
    "2": card(HOPS[1], ("the core, still near", False)),
    "3": card(HOPS[2], ("the edge of the provider: 9 ms and clean", False)),
    "4": card(HOPS[3], ("impairment appears here", True)),
    "5": card(HOPS[4], ("and persists: so it is real", True)),
}


def static():
    d = Doc(SLUG, "mtr-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "mtr-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}h-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a hop, or Tab to it, to read its line of the report.")
    drawer(d, ct, ch, CARDS, {k: 110 for k in CARDS})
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
                 emphasis="the step at hop 4 and its persistence to the destination",
                 resting="all five hops (static asset)",
                 a11y={"static": {"title_id": "mtr-s-title", "desc_id": "mtr-s-desc"},
                       "interactive": {"title_id": "mtr-i-title", "desc_id": "mtr-i-desc",
                                       "fields": "the five hops, keyboard focusable"}},
                 facts={"source": "the note's mtr --report output, parsed from the note",
                        "verified": ("The generator parses the five hops and asserts hops 1-3 are clean and under "
                                     "10 ms, the average jumps by more than 80 ms at hop 4 with loss and a tenfold "
                                     "standard deviation, and the destination carries the same impairment.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

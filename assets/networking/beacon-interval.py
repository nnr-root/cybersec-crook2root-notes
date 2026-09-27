#!/usr/bin/env python3
"""beacon-interval — one host's proxy log on a time axis: a rhythm no person keeps.

Used in Networking/Network Security Architecture/Egress Control & Web Proxies.md
("The lines that were allowed"). Writes, next to this file:
    beacon-interval.svg              static (embedded in the note)
    beacon-interval.interactive.svg  interactive (the website)
    beacon-interval.yaml             sidecar

The eight log lines are parsed from the note itself. The generator places every
connection on a time axis by its timestamp, computes the gaps between consecutive
allowed connections and their sizes, and asserts the note's reading: five gaps within
a twentieth of a second of 300, sizes clustered near 1,430 bytes, one transfer about
sixty times larger, and a denied attempt in the one slot where a check-in is missing.

    python3 assets/networking/beacon-interval.py
"""
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "beacon-interval"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Network Security Architecture/Egress Control & Web Proxies.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

LINE = re.compile(r"^(\d+\.\d+)\s+\d+ 10\.10\.10\.14 (TCP_\w+)/(\d+)\s+(\d+) CONNECT (\S+) \S+ (\S+)$", re.M)
block = TEXT[TEXT.index("awk '$3==\"10.10.10.14\"'"):]
LOG = [(float(t), res, int(code), int(size), dst, verdict) for t, res, code, size, dst, verdict in LINE.findall(block)][:8]
assert len(LOG) == 8
ALLOWED = [e for e in LOG if e[5] == "ALLOWED"]
DENIED = [e for e in LOG if e[5] != "ALLOWED"]
assert len(ALLOWED) == 7 and len(DENIED) == 1
GAPS = [round(b[0] - a[0], 3) for a, b in zip(ALLOWED, ALLOWED[1:])]
assert [round(g, 2) for g in GAPS[:5]] == [300.01, 299.98, 300.04, 299.98, 300.01]       # the note's arithmetic
assert all(abs(g - 300) < 0.05 for g in GAPS[:5])
assert abs(GAPS[5] - 600) < 0.05                                                            # one slot empty
T0 = ALLOWED[0][0]
MISSING = T0 + 6 * 300
assert abs(DENIED[0][0] - MISSING) < 1.0                                                   # the denied try fills it
SMALL = [e[3] for e in ALLOWED if e[3] < 10000]
BIG = max(ALLOWED, key=lambda e: e[3])
assert round(statistics.mean(SMALL)) == 1429 and BIG[3] == 84219 and round(BIG[3] / statistics.mean(SMALL)) == 59

# ---- geometry ------------------------------------------------------------------------
AX0, AX1 = 70, 660
SPAN = 2400                           # seconds shown: eight 300 s slots
AY = 206                              # time axis
BH = 120                              # height of the size scale (log)


def tx(t):
    return AX0 + (AX1 - AX0) * (t - T0) / SPAN


def hy(size):
    import math
    return AY - BH * (math.log10(size) - 3) / (math.log10(100000) - 3)        # 1 KB .. 100 KB


CSS = """
    .axis    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .slot    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; stroke-dasharray: 2 4; }
    .grid    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .stem    { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 2; }
    .stem-a  { stroke: $ACC; stroke-width: 2.5; }
    .dot     { fill: var(--c2r-text-soft, #C9CED6); }
    .dot-a   { fill: $ACC; }
    .deny    { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .gap     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10px; }
    .lab     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .lab-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .lab-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "One host's proxy log on a time axis: a five-minute rhythm, one large transfer, one denied attempt"
DESC = (f"Every connection WS-014 made through the proxy over forty minutes, placed by timestamp, with its size on a "
        f"logarithmic scale. Seven were allowed, all to cdn.meridian-freight.test. The gaps between them are 300.01, "
        f"299.98, 300.04, 299.98 and 300.01 seconds, then 600 — one check-in slot is empty. Six of the seven transfers "
        f"are about 1,430 bytes; the sixth allowed connection moved 84,219 bytes, about sixty times more. In the empty "
        f"slot sits the one denied connection, to known-bad.example. The rhythm, not any single line, is the finding.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">What WS-014 contacted '
          '<tspan class="sub" dx="8">the proxy log, placed on a clock · sizes on a log scale</tspan></text>')
    for kb, lab in ((1000, "1 KB"), (10000, "10 KB"), (100000, "100 KB")):
        y = hy(kb)
        d.add(f'<line class="grid" x1="{AX0}" y1="{y:.1f}" x2="{AX1}" y2="{y:.1f}"/>')
        d.text(AX0 - 8, y + 4, lab, "ax", "end")
    for k in range(9):
        x = tx(T0 + k * 300)
        d.add(f'<line class="slot" x1="{x:.1f}" y1="{AY - BH - 6}" x2="{x:.1f}" y2="{AY}"/>')
        d.text(x, AY + 16, f"{k * 5}", "ax mono", "middle")
    d.text(AX1, AY + 32, "minutes after the first check-in", "ax", "end")
    d.add(f'<line class="axis" x1="{AX0}" y1="{AY}" x2="{AX1}" y2="{AY}"/>')
    for i, (t, res, code, size, dst, verdict) in enumerate(LOG):
        x = tx(t)
        key = "big" if size == BIG[3] else ("deny" if verdict != "ALLOWED" else f"a{i}")
        d.add(f'<g id="{d.p}e-{key}">')
        if verdict != "ALLOWED":
            d.add(f'<circle class="deny" cx="{x:.1f}" cy="{AY - 10}" r="6"/>', 4)
            d.text(x, AY - 24, "denied", "lab-a", "middle")
        else:
            big = size == BIG[3]
            d.add(f'<line class="{"stem-a" if big else "stem"}" x1="{x:.1f}" y1="{AY}" x2="{x:.1f}" y2="{hy(size):.1f}"/>', 4)
            d.add(f'<circle class="{"dot-a" if big else "dot"}" cx="{x:.1f}" cy="{hy(size):.1f}" r="4"/>', 4)
        d.add('</g>')
    # the gaps
    gy = AY + 52
    d.text(AX0 - 8, gy, "gap, s", "ax", "end")
    for a, b, g in zip(ALLOWED, ALLOWED[1:], GAPS):
        xm = (tx(a[0]) + tx(b[0])) / 2
        d.text(xm, gy, f"{g:.2f}", "gap mono", "middle")
    # annotations
    bx = tx(BIG[0])
    d.text(bx + 8, hy(BIG[3]) + 4, f"{BIG[3]:,} bytes", "lab-a")
    d.text(tx(ALLOWED[2][0]), hy(1430) - 12, "≈ 1,430 bytes, every five minutes", "lab", "middle")
    ry = gy + 42
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Every allowed line is the incident. </tspan>'
          f'A person does not return every 300 seconds to within a</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">twentieth of a second; software does. The denied line fills the one missing slot.</text>')
    return ry + 20


CARDS = {
    "a0": ("A check-in", "cdn.meridian-freight.test:443", [
        ("verdict", "ALLOWED", "a CDN category, not known-bad", False),
        ("size", "≈ 1,430 bytes", "a fixed-shape check-in", True),
        ("next", "300 s later", "to a twentieth of a second", True)]),
    "big": ("The large transfer", f"{BIG[3]:,} bytes", [
        ("verdict", "ALLOWED", "same destination, same rhythm", False),
        ("size", "≈ 59× a check-in", "something was sent", True)]),
    "deny": ("The denied attempt", "known-bad.example:443", [
        ("verdict", "DENIED", "category: malware", False),
        ("timing", "the missing slot", "where a check-in should be", True),
        ("so", "one domain on a list", "the allowed lines found the channel", False)]),
}


def static():
    d = Doc(SLUG, "bcn-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "bcn-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}e-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a connection, or Tab to it, to read its log line.")
    drawer(d, ct, ch, CARDS, {"a0": round(tx(ALLOWED[0][0])), "big": round(bx_of()), "deny": round(tx(DENIED[0][0]))})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def bx_of():
    return tx(BIG[0])


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the regular 300-second spacing, the one large transfer, and the denied attempt in the gap",
                 resting="the whole forty-minute window (static asset)",
                 a11y={"static": {"title_id": "bcn-s-title", "desc_id": "bcn-s-desc"},
                       "interactive": {"title_id": "bcn-i-title", "desc_id": "bcn-i-desc",
                                       "fields": "a check-in, the large transfer and the denied attempt, keyboard focusable"}},
                 facts={"source": "the note's eight proxy-log lines for 10.10.10.14, parsed from the note",
                        "verified": ("The generator parses the lines, computes the gaps (300.01, 299.98, 300.04, 299.98, "
                                     "300.01, then 600) and sizes (mean 1,429; one of 84,219), and asserts the denied "
                                     "attempt sits in the empty 300-second slot.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

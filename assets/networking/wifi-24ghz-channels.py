#!/usr/bin/env python3
"""wifi-24ghz-channels — why only 1, 6 and 11: channels 5 MHz apart, each 22 MHz wide.

Used in Networking/Wireless Networking/Wireless Fundamentals & 802.11.md
("A Wire You Cannot See or Contain"). Writes, next to this file:
    wifi-24ghz-channels.svg              static (embedded in the note)
    wifi-24ghz-channels.interactive.svg  interactive (the website)
    wifi-24ghz-channels.yaml             sidecar

2.4 GHz channel n is centred on 2407 + 5n MHz, and a classic 802.11b/g transmission
occupies about 22 MHz around its centre. Two channels interfere when their centres are
closer than that width. The generator lays channels 1–11 (the North American set) on a
frequency axis, computes every pairwise overlap, and asserts the note's sentence: among
channels 1–11, the only three that are pairwise clear of each other are 1, 6 and 11.
The access points come from the note's own scan, parsed from the note: MERIDIAN-CORP on
2437 MHz (channel 6) and MERIDIAN-GUEST on 2412 MHz (channel 1).

    python3 assets/networking/wifi-24ghz-channels.py
"""
import itertools
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "wifi-24ghz-channels"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Wireless Networking/Wireless Fundamentals & 802.11.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

WIDTH = 22                                          # MHz occupied by one DSSS/CCK channel
CH = list(range(1, 12))                             # 1–11, the North American set


def centre(n):
    return 2407 + 5 * n


def overlap(a, b):
    return a != b and abs(centre(a) - centre(b)) < WIDTH


CLEAR = [s for s in itertools.combinations(CH, 3) if not any(overlap(a, b) for a, b in itertools.combinations(s, 2))]
assert CLEAR == [(1, 6, 11)]                        # the note: "only channels 1, 6, and 11 do not interfere"
assert not any(all(not overlap(a, b) for a, b in itertools.combinations(s, 2)) for s in itertools.combinations(CH, 4))
assert "only channels 1, 6, and 11 do not interfere" in TEXT
CLEAN = (1, 6, 11)

# the note's scan: every 2.4 GHz network it lists
SCAN = re.findall(r"freq: (\d+)\n\s*signal: (-?\d+)\.00 dBm\n\s*SSID: (\S+)", TEXT)
APS = {int(f): (ssid, int(sig)) for f, sig, ssid in SCAN if int(f) < 2500}
CH_OF = {centre(n): n for n in CH}
assert {CH_OF[f]: v for f, v in APS.items()} == {6: ("MERIDIAN-CORP", -42), 1: ("MERIDIAN-GUEST", -71)}
assert "`freq: 2437` is channel 6" in TEXT and centre(6) == 2437
OVER3 = [n for n in CH if overlap(3, n)]
assert OVER3 == [1, 2, 4, 5, 6, 7]                  # a channel in between collides with both Meridian networks

# ---- geometry ------------------------------------------------------------------------
F0, F1 = 2398, 2476
X0, X1 = 70, 660
BASE = 250                                          # the frequency axis
PEAK = 112                                          # height of a channel's hump


def fx(f):
    return X0 + (X1 - X0) * (f - F0) / (F1 - F0)


def hump(n):
    c, h = centre(n), WIDTH / 2
    a, b, m = fx(c - h), fx(c + h), fx(c)
    return f"M{a:.1f} {BASE} Q{m:.1f} {BASE - 2 * PEAK} {b:.1f} {BASE}"


CSS = """
    .axis    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .tk      { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ch      { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; stroke-dasharray: 3 3; }
    .ch-c    { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.08; stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.75; }
    .ch-a    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 2; }
    .span    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; }
    .hit     { fill: transparent; }
    .n       { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .n-c     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .fq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .ap      { fill: $ACC; font-size: 11px; font-weight: 600; }
    .ap-q    { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .free    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The 2.4 GHz band: channels 5 MHz apart, each about 22 MHz wide, so only 1, 6 and 11 stay clear"
DESC = ("Channels 1 to 11 of the 2.4 GHz band drawn on a frequency axis. Channel n is centred on 2407 plus 5n "
        "megahertz, so channel 1 sits at 2412, channel 6 at 2437 and channel 11 at 2462, but each transmission "
        "spreads over roughly 22 megahertz. Neighbouring channels therefore overlap heavily: channel 3, for example, "
        "collides with channels 1, 2, 4, 5, 6 and 7. Channels 1, 6 and 11 are 25 megahertz apart and are the only "
        "three that stay clear of each other. The scan in the note puts MERIDIAN-GUEST on channel 1 at -71 dBm and "
        "MERIDIAN-CORP on channel 6 at -42 dBm; channel 11 is free.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Why only 1, 6 and 11 '
          '<tspan class="sub" dx="8">2.4 GHz channels are 5 MHz apart but about 22 MHz wide</tspan></text>')
    # the overlapping channels first, dashed; the clean three on top
    for n in CH:
        if n in CLEAN:
            continue
        if n == 3:
            d.add(f'<g id="{d.p}c-3">')
            d.add(f'<path class="ch hl" d="{hump(n)}"/>', 4)
            d.text(fx(centre(n)), BASE + 17, str(n), "n", "middle")
            d.add('</g>')
        else:
            d.add(f'<path class="ch" d="{hump(n)}"/>')
            d.text(fx(centre(n)), BASE + 17, str(n), "n", "middle")
    for n in CLEAN:
        x = fx(centre(n))
        ap = APS.get(centre(n))
        d.add(f'<g id="{d.p}c-{n}">')
        d.add(f'<path class="{"ch-a" if ap else "ch-c"} hl" d="{hump(n)}"/>', 4)
        d.add(f'<text class="n-c" x="{x:.1f}" y="{BASE + 17}" text-anchor="middle">{n}</text>', 4)
        d.add(f'<text class="fq mono" x="{x:.1f}" y="{BASE + 31}" text-anchor="middle">{centre(n)}</text>', 4)
        if ap:
            d.add(f'<text class="ap mono" x="{x:.1f}" y="{BASE - PEAK - 26}" text-anchor="middle">{esc(ap[0])}</text>', 4)
            d.add(f'<text class="ap-q mono" x="{x:.1f}" y="{BASE - PEAK - 12}" text-anchor="middle">{ap[1]} dBm</text>', 4)
        else:
            d.add(f'<text class="free" x="{x:.1f}" y="{BASE - PEAK - 12}" text-anchor="middle">free</text>', 4)
        d.add('</g>')
    # the 22 MHz width, marked once on channel 11
    a, b = fx(centre(11) - WIDTH / 2), fx(centre(11) + WIDTH / 2)
    yy = BASE + 50
    d.add(f'<line class="span" x1="{a:.1f}" y1="{yy}" x2="{b:.1f}" y2="{yy}"/>')
    for x in (a, b):
        d.add(f'<line class="span" x1="{x:.1f}" y1="{yy - 4}" x2="{x:.1f}" y2="{yy + 4}"/>')
    d.text((a + b) / 2, yy + 15, f"≈ {WIDTH} MHz", "ax", "middle")
    # 5 MHz step, marked between 1 and 2
    a, b = fx(centre(1)), fx(centre(2))
    d.add(f'<line class="span" x1="{a:.1f}" y1="{yy}" x2="{b:.1f}" y2="{yy}"/>')
    for x in (a, b):
        d.add(f'<line class="span" x1="{x:.1f}" y1="{yy - 4}" x2="{x:.1f}" y2="{yy + 4}"/>')
    d.text(b + 8, yy + 4, "5 MHz step", "ax")
    d.add(f'<line class="axis" x1="{X0}" y1="{BASE}" x2="{X1}" y2="{BASE}"/>')
    d.text(X1, BASE + 31, "MHz", "ax", "end")
    d.text(X0 - 8, BASE + 17, "ch", "ax", "end")
    ry = yy + 48
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">25 MHz apart is the first gap wider than 22. </tspan>'
          f'Channels 1, 6 and 11 are the only three that</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">never share spectrum; an AP on channel 3 would collide with both Meridian networks at once.</text>')
    return ry + 20


CARDS = {
    "1": ("Channel 1", "2412 MHz", [
        ("heard", "MERIDIAN-GUEST", "-71 dBm: usable, not strong", False),
        ("occupies", "2401–2423 MHz", "22 MHz around the centre", False),
        ("clear of", "6 and 11", "25 and 50 MHz away", True)]),
    "3": ("Channel 3", "2422 MHz", [
        ("occupies", "2411–2433 MHz", "straddles two clean channels", False),
        ("collides with", "1, 2, 4, 5, 6, 7", "six of the other ten", True),
        ("so", "both Meridian networks", "slowed by one badly placed AP", True)]),
    "6": ("Channel 6", "2437 MHz", [
        ("heard", "MERIDIAN-CORP", "-42 dBm: strong", False),
        ("occupies", "2426–2448 MHz", "22 MHz around the centre", False),
        ("clear of", "1 and 11", "25 MHz either side", True)]),
    "11": ("Channel 11", "2462 MHz", [
        ("heard", "nothing", "in this scan", False),
        ("clear of", "1 and 6", "the third clean channel", True),
        ("so", "the place for a third AP", "not 3, 4, 8 or 9", False)]),
}


def static():
    d = Doc(SLUG, "w24-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "w24-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}c-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}",
                 (fx(centre(int(k))) - 14, BASE + 4, 28, 30)) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a channel, or Tab to it, to see what it overlaps.")
    drawer(d, ct, ch, CARDS, {k: round(fx(centre(int(k)))) for k in CARDS})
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
                 emphasis="the three clean channels, and the two Meridian networks on 1 and 6",
                 resting="channels 1–11 with the scan's access points (static asset)",
                 a11y={"static": {"title_id": "w24-s-title", "desc_id": "w24-s-desc"},
                       "interactive": {"title_id": "w24-i-title", "desc_id": "w24-i-desc",
                                       "fields": "channels 1, 3, 6 and 11, keyboard focusable"}},
                 facts={"source": "the note's channel sentence and its iw scan, parsed from the note",
                        "model": "centre 2407 + 5n MHz; about 22 MHz occupied (802.11b/g spectral mask)",
                        "verified": ("The generator computes every pairwise overlap among channels 1–11 and asserts "
                                     "{1, 6, 11} is the only pairwise-clear triple and no clear quadruple exists; it "
                                     "parses the scan and asserts MERIDIAN-CORP on 6 and MERIDIAN-GUEST on 1.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

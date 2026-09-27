#!/usr/bin/env python3
"""traceroute-ttl — how traceroute walks a path with TTL, and why a silent hop is not a broken one.

Used in Networking/Network Foundations/Reachability Testing & ICMP.md
("Traceroute: Weaponizing TTL for Good"). Writes, next to this file:
    traceroute-ttl.svg              animated (embedded in the note)
    traceroute-ttl.interactive.svg  interactive (the website)
    traceroute-ttl.yaml             sidecar

The path, the first-probe times and the mtr loss column are the note's own
output for `traceroute -n -T -p 443 203.0.113.10` and `mtr -n --report` from
WS-014 to edge. Each probe's fate is computed from the TTL rule, not drawn:
a probe with TTL n expires at hop n, which answers Time Exceeded unless it is
silent; the destination answers the probe itself. The reading of the mtr
column is computed too: loss that does not persist to the last hop is a
reporting artefact; loss at the last hop is real.

    python3 assets/networking/traceroute-ttl.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "traceroute-ttl"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

# hop: (address or None if silent, name, first traceroute time in ms as printed, mtr Loss%)
HOPS = [("10.10.10.1", "gateway", "0.498", 0.0),
        ("10.10.250.1", "router", "2.104", 0.0),
        (None, "silent", None, 100.0),
        ("10.10.250.9", "router", "2.410", 0.0),
        ("203.0.113.10", "edge", "3.011", 5.0)]
DEST = len(HOPS)


def fate(ttl):
    """What comes back for a probe sent with this TTL."""
    addr, name, ms, _ = HOPS[ttl - 1]
    if ttl == DEST:
        return "dest", f"SYN-ACK from {addr}:443 · {ms} ms"
    if addr is None:
        return "silent", "* * *  no Time Exceeded"
    return "expired", f"Time Exceeded from {addr} · {ms} ms"


def reading(i):
    loss = HOPS[i][3]
    later = [h[3] for h in HOPS[i + 1:]]
    if loss == 0:
        return "clean"
    if i == DEST - 1:
        return "real"
    return "artefact" if any(l < loss for l in later) else "real"


FATES = [fate(t)[0] for t in range(1, DEST + 1)]
READ = [reading(i) for i in range(DEST)]
assert FATES == ["expired", "expired", "silent", "expired", "dest"]
assert READ == ["clean", "clean", "artefact", "clean", "real"]      # hop 3: artefact; hop 5: the real 5%

# ---- geometry ------------------------------------------------------------------------
CX = 70                                  # the client
HX = [176 + i * 112 for i in range(DEST)]  # hop centres
NY0, NY1 = 80, 132
LANE0, LANE = 176, 32
MTR_Y = LANE0 + DEST * LANE + 28

CSS = """
    .dev     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .dev-s   { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 4; }
    .wire    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .probe   { stroke: $ACC; stroke-width: 1.5; }
    .probe-s { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.5; stroke-dasharray: 3 3; }
    .head    { fill: $ACC; }
    .head-s  { fill: var(--c2r-muted, #9BA3AF); }
    .x-mark  { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.75; stroke-linecap: round; fill: none; }
    .d-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .d-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ttl     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 600; }
    .lane-l  { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .lane-la { fill: $ACC; font-size: 11px; font-weight: 500;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .lane-lq { fill: var(--c2r-muted, #9BA3AF); font-size: 11px;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .mtr-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .mtr     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .mtr-a   { fill: $ACC; font-size: 12px; font-weight: 600; }
    .mtr-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .note    { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .note-a  { fill: $ACC; font-size: 11px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Traceroute's TTL walk from WS-014 to edge, and what mtr's loss column means"
DESC = ("WS-014 sends TCP probes to 203.0.113.10 port 443 with TTL 1, 2, 3, 4 and 5. The probe with TTL 1 expires at "
        "hop 1, 10.10.10.1, which returns Time Exceeded in 0.498 ms. TTL 2 expires at hop 2, 10.10.250.1, 2.104 ms. "
        "TTL 3 expires at hop 3, which returns nothing: three asterisks. TTL 4 expires at hop 4, 10.10.250.9, "
        "2.410 ms, so traffic clearly passed hop 3. TTL 5 reaches edge itself, which answers with a SYN-ACK in "
        "3.011 ms and ends the walk. In mtr's report, hop 3 shows 100 per cent loss and the hops after it show "
        "none: that is a reporting artefact, a hop that does not generate Time Exceeded. Only the 5 per cent at "
        "the last hop describes the path.")

T = 17.0
PH = [(0.4, 3.0), (3.0, 5.6), (5.6, 8.2), (8.2, 10.8), (10.8, 13.4), (13.4, 16.6)]


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Traceroute, one TTL at a time '
          '<tspan class="sub" dx="8">each probe dies one hop further on</tspan></text>')
    cy = (NY0 + NY1) / 2
    # the path
    xs = [CX] + HX
    for a, b in zip(xs, xs[1:]):
        d.add(f'<line class="wire" x1="{a + 44}" y1="{cy}" x2="{b - 48}" y2="{cy}"/>')
    d.add(f'<rect class="dev" x="{CX - 43.5}" y="{NY0 + .5}" width="87" height="{NY1 - NY0 - 1}" rx="6"/>')
    d.text(CX, NY0 + 21, "WS-014", "d-n", "middle")
    d.text(CX, NY0 + 37, "10.10.10.14", "d-a mono", "middle")
    for i, (addr, name, ms, loss) in enumerate(HOPS):
        x = HX[i]
        d.add(f'<g id="{d.p}hop-{i + 1}">')
        d.add(f'<rect class="{"dev-s" if addr is None else "dev"} hl" x="{x - 47.5}" y="{NY0 + .5}" width="95" '
              f'height="{NY1 - NY0 - 1}" rx="6"/>', 4)
        d.add(f'<text class="d-n" x="{x}" y="{NY0 + 21}" text-anchor="middle">{i + 1} · {esc(name)}</text>', 4)
        d.add(f'<text class="d-a mono" x="{x}" y="{NY0 + 37}" text-anchor="middle">{esc(addr or "? ? ?")}</text>', 4)
        d.add('</g>')
    # the probes: lane n runs from the client to hop n
    for n in range(1, DEST + 1):
        y = LANE0 + (n - 1) * LANE
        kind, text = fate(n)
        if not g_open(d, c("hold", n)):
            continue
        x1 = HX[n - 1]
        silent = kind == "silent"
        d.add(f'<text class="ttl mono" x="{CX - 30}" y="{y + 4}">ttl {n}</text>', 4)
        d.add(f'<line class="{"probe-s" if silent else "probe"}" x1="{CX + 14}" y1="{y}" x2="{x1 - 8}" y2="{y}"/>', 4)
        if silent:
            d.add(f'<path class="x-mark" d="{x_mark(x1, y, 5)}"/>', 4)
        else:
            d.add(f'<path class="{"head"}" d="M{x1} {y} l-9 -4.5 v9 z"/>', 4)
        cls = "lane-la" if kind == "dest" else ("lane-lq" if silent else "lane-l")
        d.add(f'<text class="{cls} mono" x="{CX + 22}" y="{y - 6}">{esc(text)}</text>', 4)
        d.add('</g>')
    if tl:
        for n in range(1, DEST + 1):
            t0, _ = PH[n - 1]
            y = LANE0 + (n - 1) * LANE
            d.add(f'<circle class="{tl.move(f"p{n}", t0 + 0.2, t0 + 1.2, HX[n - 1] - 8 - (CX + 14))}" '
                  f'cx="{CX + 14}" cy="{y}" r="4.5"/>')
    # mtr's loss column, under each hop
    if g_open(d, c("hold", 6)):
        d.add(f'<text class="mtr-h" x="{CX}" y="{MTR_Y + 4}" text-anchor="middle">mtr Loss%</text>', 4)
        for i, (addr, name, ms, loss) in enumerate(HOPS):
            r = READ[i]
            cls = {"clean": "mtr", "artefact": "mtr-q", "real": "mtr-a"}[r]
            d.add(f'<text class="{cls} mono" x="{HX[i]}" y="{MTR_Y + 4}" text-anchor="middle">{loss:.1f}%</text>', 4)
            if r != "clean":
                lab = "artefact" if r == "artefact" else "real"
                d.add(f'<text class="{"note-a" if r == "real" else "note"}" x="{HX[i]}" y="{MTR_Y + 22}" '
                      f'text-anchor="middle">{lab}</text>', 4)
        d.add('</g>')
    ry = MTR_Y + 54
    if g_open(d, c("hold", 6)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Hop 3 is silent, not broken: </tspan>'
              f'probes with ttl 4 and 5 went through it.</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">Loss that does not persist to the last hop is an artefact; '
              f'<tspan class="read-a">only the 5% at edge is real.</tspan></text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("tt-a-", T, PH)
    d = Doc(SLUG, "tt-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("ttl 1.", "It dies at the gateway, which says so: Time Exceeded."),
            2: ("ttl 2.", "One hop further, one more router revealed."),
            3: ("ttl 3.", "Hop 3 drops it and says nothing: * * *."),
            4: ("ttl 4.", "Hop 4 answers, so the probe went through hop 3."),
            5: ("ttl 5.", "edge answers the probe itself. The walk ends."),
            6: ("Read mtr.", "100% at a middle hop is an artefact; 5% at the end is real.")},
           '<tspan class="st-b">1–5</tspan> one hop further per probe · <tspan class="st-b">6</tspan> '
           'only end-to-end loss is real')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {}
for i, (addr, name, ms, loss) in enumerate(HOPS):
    n = i + 1
    kind, _ = fate(n)
    rows = {"expired": [("returned", "Time Exceeded", f"for the ttl {n} probe, {ms} ms", False),
                        ("mtr", f"{loss:.1f}% loss", "answers every probe", False),
                        ("proves", "it forwards", "and it chooses to report", False)],
            "silent": [("returned", "nothing: * * *", "no Time Exceeded, by policy or rate limit", True),
                       ("mtr", "100.0% loss", "an artefact: hops 4 and 5 answer", True),
                       ("proves", "it forwards", "the ttl 4 probe went through it", False)],
            "dest": [("returned", "SYN-ACK from :443", f"the probe itself was answered, {ms} ms", True),
                     ("mtr", f"{loss:.1f}% loss", "real: loss at the last hop persists", True),
                     ("proves", "the path works", "end to end, on the port that matters", False)]}[kind]
    CARDS[str(n)] = (f"Hop {n} · {name}", addr or "no address shown", rows)


def interactive():
    p = "tt-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}hop-{k}", k, f"Hop {k}, {HOPS[int(k) - 1][0] or 'silent'}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a hop, or Tab to it, to read what it returned and what mtr says about it.")
    drawer(d, ct, ch, CARDS, {k: HX[int(k) - 1] for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Network Foundations/Reachability Testing & ICMP.md",
                 emphasis="the silent hop that forwards anyway, and the one loss figure that is real",
                 resting="all five probes and the mtr column with its reading",
                 a11y={"animated": {"title_id": "tt-a-title", "desc_id": "tt-a-desc"},
                       "interactive": {"title_id": "tt-i-title", "desc_id": "tt-i-desc",
                                       "fields": "the five hops, keyboard focusable"}},
                 facts={"source": "the note's `traceroute -n -T -p 443` and `mtr --report` output to edge",
                        "rule": "a probe with ttl n expires at hop n; the destination answers the probe itself",
                        "verified": ("The generator derives each probe's fate from the TTL rule and asserts the "
                                     "note's shape: hop 3 silent; its 100% loss an artefact; 5% at edge real.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

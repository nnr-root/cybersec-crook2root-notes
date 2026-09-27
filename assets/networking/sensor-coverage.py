#!/usr/bin/env python3
"""sensor-coverage — a sensor sees only what passes it: four flows, two sensors, one blind spot.

Used in Networking/Network Security Architecture/Intrusion Detection & Network Monitoring.md
("Sensor Placement: You Only See What Reaches the Sensor"). Writes, next to this file:
    sensor-coverage.svg              static (embedded in the note)
    sensor-coverage.interactive.svg  interactive (the website)
    sensor-coverage.yaml             sidecar

Meridian's hosts from The Thread, two sensors: one at the perimeter (the edge link) and
one on a mirror of the core router, which carries traffic routed between VLANs. Each flow
is described by the links it crosses; a sensor sees a flow exactly when its link is on
that path. The generator computes the coverage matrix and asserts the note's argument:
the perimeter sensor sees north-south traffic only, the core mirror sees traffic routed
between segments, and a same-VLAN conversation crosses neither, so it is invisible.

    python3 assets/networking/sensor-coverage.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "sensor-coverage"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

SENSORS = {"perim": ("perimeter sensor", "on the edge link"), "core": ("core mirror", "on the inter-VLAN router")}
TAP = {"perim": "edge", "core": "core"}                      # the link each sensor copies
FLOWS = [  # key, from, to, kind, path (links crossed)
    ("in", "the Internet", "edge.meridian.test", "north-south, inbound", ["edge"]),
    ("out", "WS-014", "the Internet", "north-south, outbound", ["access10", "core", "edge"]),
    ("xvlan", "WS-014", "FS01", "east-west, between VLANs", ["access10", "core", "access20"]),
    ("same", "WS-014", "WS-030", "east-west, same VLAN", ["access10"]),
]
SEEN = {(f[0], s): TAP[s] in f[4] for f in FLOWS for s in SENSORS}
BLIND = [f[0] for f in FLOWS if not any(SEEN[(f[0], s)] for s in SENSORS)]
assert [f[0] for f in FLOWS if SEEN[(f[0], "perim")]] == ["in", "out"]        # the perimeter: north-south only
assert [f[0] for f in FLOWS if SEEN[(f[0], "core")]] == ["out", "xvlan"]      # the core mirror: routed traffic
assert BLIND == ["same"]                                                      # lateral movement in one VLAN: unseen

# ---- geometry ------------------------------------------------------------------------
TOP = 120
RH = 50
CF = 56                               # flow column
CS = [470, 590]                       # sensor columns

CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-b   { fill: var(--c2r-cover, #161A1F); stroke: $ACC; stroke-width: 1.25; }
    .yes     { fill: var(--c2r-text-soft, #C9CED6); }
    .no      { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; stroke-dasharray: 2 2; }
    .col-h   { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .col-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .f-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .f-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .f-p     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10px; }
    .v       { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .v-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Sensor coverage: four flows, two sensors, and the conversation neither one sees"
DESC = ("Two sensors: one on the perimeter link at the edge, one on a mirror of the core router that carries "
        "traffic routed between VLANs. An inbound connection from the Internet to edge crosses only the edge link: "
        "the perimeter sensor sees it. WS-014 reaching the Internet crosses its access switch, the core and the edge: "
        "both sensors see it. WS-014 reaching FS01 on the server VLAN is routed through the core: the core mirror sees "
        "it, the perimeter does not. WS-014 reaching WS-030 on the same VLAN is switched locally and crosses neither: "
        "no sensor sees it. That is where lateral movement within a segment happens.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">What each sensor sees '
          '<tspan class="sub" dx="8">a sensor sees only the links it is attached to</tspan></text>')
    for x, (k, (n, q)) in zip(CS, SENSORS.items()):
        d.text(x, TOP - 28, n, "col-h", "middle")
        d.text(x, TOP - 14, q, "col-q", "middle")
    for r, (key, a, b, kind, path) in enumerate(FLOWS):
        y = TOP + r * RH
        blind = key in BLIND
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="{"row-b" if blind else "row"} hl" x="40.5" y="{y + .5}" width="639" height="{RH - 9}" rx="6"/>', 4)
        d.add(f'<text class="f-n" x="{CF}" y="{y + 18}">{esc(a)} → {esc(b)}</text>', 4)
        d.add(f'<text class="f-q" x="{CF}" y="{y + 33}">{esc(kind)}<tspan class="f-p mono" dx="10">via {esc(" · ".join(path))}</tspan></text>', 4)
        for x, s in zip(CS, SENSORS):
            cy = y + (RH - 9) / 2
            if SEEN[(key, s)]:
                d.add(f'<circle class="yes" cx="{x}" cy="{cy}" r="6"/>', 4)
            else:
                d.add(f'<circle class="no" cx="{x}" cy="{cy}" r="6"/>', 4)
        if blind:
            d.add(f'<text class="v-a" x="{CS[1] + 20}" y="{y + 25}">blind</text>', 4)
        d.add('</g>')
    ry = TOP + len(FLOWS) * RH + 26
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Coverage follows the topology, not the org chart. </tspan>'
          f'A same-VLAN conversation is switched</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">locally and never reaches either sensor — so map the blind spots before someone else does.</text>')
    return ry + 20


CARDS = {
    "in": ("Internet → edge", "north-south, inbound", [
        ("crosses", "the edge link", "and nothing internal", False),
        ("seen by", "the perimeter sensor", "only", False)]),
    "out": ("WS-014 → Internet", "north-south, outbound", [
        ("crosses", "access, core, edge", "every tap point", False),
        ("seen by", "both sensors", "the best-covered flow", True)]),
    "xvlan": ("WS-014 → FS01", "east-west, between VLANs", [
        ("crosses", "the core router", "routed between segments", False),
        ("seen by", "the core mirror", "never the perimeter", True)]),
    "same": ("WS-014 → WS-030", "east-west, same VLAN", [
        ("crosses", "one access switch", "switched, never routed", False),
        ("seen by", "no sensor", "lateral movement lives here", True),
        ("fix", "access tap, flow export", "or route it past a sensor", False)]),
}


def static():
    d = Doc(SLUG, "sc2-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "sc2-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a flow, or Tab to it, to see which links it crosses.")
    drawer(d, ct, ch, CARDS, {k: 200 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Network Security Architecture/Intrusion Detection & Network Monitoring.md",
                 emphasis="the same-VLAN flow that no sensor sees",
                 resting="the whole coverage matrix (static asset)",
                 a11y={"static": {"title_id": "sc2-s-title", "desc_id": "sc2-s-desc"},
                       "interactive": {"title_id": "sc2-i-title", "desc_id": "sc2-i-desc",
                                       "fields": "the four flows, keyboard focusable"}},
                 facts={"source": "the note's sensor-placement section; hosts from The Thread",
                        "model": "a sensor sees a flow when the link it copies is on the flow's path",
                        "verified": ("The generator computes coverage from each flow's path and asserts the perimeter "
                                     "sees north-south only, the core mirror sees routed traffic, and the same-VLAN "
                                     "flow is seen by neither.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

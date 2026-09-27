#!/usr/bin/env python3
"""osi-isolation-ladder — bottom-up fault isolation, stopping at the first failure.

Used in Networking/Network Foundations/The OSI Model.md ("Layer Isolation as a
Procedure"). Writes, next to this file:
    osi-isolation-ladder.svg              animated (embedded in the note)
    osi-isolation-ladder.interactive.svg  interactive (the website)
    osi-isolation-ladder.yaml             sidecar

The six checks are the note's procedure, in the note's order, and the results
are the note's "failure mode that teaches the most": the link, the neighbour
entry and both pings succeed, and name resolution fails. What the ladder
concludes is computed, not drawn: walk upward, stop at the first failure;
everything below it is proved, everything above it is untested.

    python3 assets/networking/osi-isolation-ladder.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "osi-isolation-ladder"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

# (layer badge, command as shown, result in the failure scenario, passed?)
STEPS = [
    ("L1/L2", "ip link show eth0", "state UP · LOWER_UP", True),
    ("L2", "ip neigh show 10.10.10.1", "REACHABLE", True),
    ("L3", "ping -c 2 10.10.10.1", "2 received · 0% loss", True),
    ("L3", "ping -c 2 192.0.2.10", "2 received · 0% loss", True),
    ("L7", "getent hosts example.com", "no answer · exit 2", False),
    ("L4–L7", "curl https://example.com", "not run", None),
]
FAIL = next(i for i, s in enumerate(STEPS) if s[3] is False)      # first failure, walking upward
PROVED = list(range(FAIL))
UNTESTED = list(range(FAIL + 1, len(STEPS)))
assert FAIL == 4 and PROVED == [0, 1, 2, 3] and UNTESTED == [5]

# ---- geometry: step 1 at the bottom, the way the procedure climbs ------------------------
RH, GAP = 40, 8
TOP = 104
ROWY = {i: TOP + (len(STEPS) - 1 - i) * (RH + GAP) for i in range(len(STEPS))}
X0, X1 = 64, 680
BADGE, CMD, RES, MARK = 84, 158, 384, 648
BOTTOM = ROWY[0] + RH

CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-f   { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .row-u   { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 4; }
    .proved  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.06; }
    .badge   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .badge-f { fill: var(--c2r-cover, #161A1F); stroke: $ACC; stroke-width: 1; }
    .b-t     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .b-ta    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .cmd     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .cmd-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .res     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .res-a   { fill: $ACC; font-size: 11.5px; font-weight: 500; }
    .res-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .tick    { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 2; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .x-mark  { stroke: $ACC; stroke-width: 2; stroke-linecap: round; fill: none; }
    .dash    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 2; stroke-linecap: round; }
    .climb   { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; fill: none; }
    .climb-h { fill: var(--c2r-line-strong, #4A5160); }
    .num     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 600; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Layer isolation: work upward and stop at the first failure"
DESC = ("Six checks, run from the bottom up. Step 1, ip link show eth0, layers 1 and 2: state UP, LOWER_UP, "
        "passes. Step 2, ip neigh show 10.10.10.1, layer 2: REACHABLE, passes. Step 3, ping 10.10.10.1, layer 3: "
        "0% loss, passes. Step 4, ping 192.0.2.10, off-segment, layer 3: 0% loss, passes. Step 5, getent hosts "
        "example.com, layer 7: no answer, exit status 2, fails. Step 6, curl https://example.com, layers 4 to 7: not "
        "run, because it depends on step 5. The procedure stops at step 5. Everything below it is proved to work, "
        "so the fault is at layer 7, name resolution, and no amount of cable-checking will fix it.")

T = 15.0
PH = [(0.4, 2.4), (2.4, 4.4), (4.4, 6.4), (6.4, 8.4), (8.4, 11.2), (11.2, 14.6)]


def tick(x, y):
    return f"M{x - 6} {y} l4 5 l8 -10"


def row(d, i, tl):
    c = lambda *a: when(tl, *a)
    badge, cmd, res, ok = STEPS[i]
    y = ROWY[i]
    cy = y + RH / 2
    fail = i == FAIL
    d.add(f'<g id="{d.p}step-{i + 1}">')
    d.add(f'<rect class="{"row-u" if ok is None else "row"} hl" x="{X0 + .5}" y="{y + .5}" '
          f'width="{X1 - X0 - 1}" height="{RH - 1}" rx="6"/>', 4)
    d.add(f'<text class="num" x="{X0 - 14}" y="{cy + 4}" text-anchor="middle">{i + 1}</text>', 4)
    d.add(f'<rect class="{"badge-f" if fail else "badge"}" x="{BADGE - 13.5}" y="{cy - 10.5}" '
          f'width="58" height="21" rx="4"/>', 4)
    d.add(f'<text class="{"b-ta" if fail else "b-t"}" x="{BADGE + 15.5}" y="{cy + 4}" '
          f'text-anchor="middle">{esc(badge)}</text>', 4)
    d.add(f'<text class="{"cmd-q" if ok is None else "cmd"} mono" x="{CMD}" y="{cy + 4}">{esc(cmd)}</text>', 4)
    d.add('</g>')
    # the result and its mark appear when the step runs
    k = c("hold", i + 1) if i <= FAIL else c("hold", len(PH))
    if g_open(d, k):
        cls = "res-a" if fail else ("res-q" if ok is None else "res")
        d.add(f'<text class="{cls} mono" x="{RES}" y="{cy + 4}">{esc(res)}</text>', 4)
        if ok:
            d.add(f'<path class="tick" d="{tick(MARK, cy)}"/>', 4)
        elif fail:
            d.add(f'<path class="x-mark" d="{x_mark(MARK, cy, 6)}"/>', 4)
        else:
            d.add(f'<line class="dash" x1="{MARK - 6}" y1="{cy}" x2="{MARK + 6}" y2="{cy}"/>', 4)
        d.add('</g>', 2)
    if fail and g_open(d, c("hold", FAIL + 1)):
        d.add(f'<rect class="row-f" x="{X0 + .5}" y="{y + .5}" width="{X1 - X0 - 1}" height="{RH - 1}" rx="6"/>', 4)
        d.add('</g>')


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Layer isolation '
          '<tspan class="sub" dx="8">work upward · stop at the first failure</tspan></text>')
    d.text(CMD, TOP - 14, "check", "col-h")
    d.text(RES, TOP - 14, "result", "col-h")
    # the climb
    d.add(f'<path class="climb" d="M{X0 - 30} {BOTTOM} V{ROWY[len(STEPS) - 1] + 10}"/>')
    d.add(f'<path class="climb-h" d="M{X0 - 30} {ROWY[len(STEPS) - 1] + 2} l-4 9 h8 z"/>')
    # proved band behind steps 1-4, once the failure is found
    if g_open(d, c("hold", FAIL + 1)):
        y0, y1 = ROWY[PROVED[-1]], ROWY[PROVED[0]] + RH
        d.add(f'<rect class="proved" x="{X0 - 6}" y="{y0 - 5}" width="{X1 - X0 + 12}" height="{y1 - y0 + 10}" rx="9"/>', 4)
        d.add('</g>')
    for i in range(len(STEPS)):
        row(d, i, tl)
    # the reading
    ry = BOTTOM + 34
    if g_open(d, c("hold", len(PH))):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Steps 1–4 are proved: </tspan>'
              f'the link, the neighbour, local and off-segment routing all work.</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}"><tspan class="read-a">The fault is at L7: </tspan>'
              f'the resolver. Step 6 means nothing until step 5 passes.</text>', 4)
        d.add('</g>')


def animated():
    tl = Timeline("oil-a-", T, PH)
    H = BOTTOM + 34 + 20 + 30 + 56
    d = Doc(SLUG, "oil-a-", W, H, TITLE, DESC, "")
    drawing(d, tl)
    tl.bar(d, 40, H - 56,
           {1: ("L1.", "The interface is up and carries a signal."),
            2: ("L2.", "The gateway answered address resolution."),
            3: ("L3.", "The local gateway answers a ping."),
            4: ("L3.", "Routing off the segment works, both ways."),
            5: ("L7.", "Name resolution fails. Stop here."),
            6: ("Conclude.", "Everything below is proved; the fault is the resolver.")},
           '<tspan class="st-b">1–4</tspan> pass · <tspan class="st-b">5</tspan> fails at L7 · '
           '<tspan class="st-b">6</tspan> untested until 5 passes')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "1": ("Step 1 · ip link", "L1/L2", [
        ("proves", "a signal on the link", "state UP and LOWER_UP", False),
        ("if it fails", "no link", "no ping result below means anything", True),
        ("look at", "cable, port, driver", "the physical layer", False)]),
    "2": ("Step 2 · ip neigh", "L2", [
        ("proves", "the gateway answered", "address resolution on this link", False),
        ("if it fails", "link, but no neighbour", "a layer 2 problem", True),
        ("look at", "VLAN, port, switch", "who is on this segment", False)]),
    "3": ("Step 3 · ping the gateway", "L3", [
        ("proves", "the local gateway", "is reachable at layer 3", False),
        ("if it fails", "neighbour, but no ping", "a layer 3 problem", True),
        ("note", "ICMP may be filtered", "silence is not proof of absence", False)]),
    "4": ("Step 4 · ping off-segment", "L3", [
        ("proves", "routing, both ways", "out through the gateway and back", False),
        ("if it fails", "routing or return path", "still layer 3", True),
        ("proves not", "anything above L3", "ping never touches a port", False)]),
    "5": ("Step 5 · name resolution", "L7", [
        ("result", "no answer · exit 2", "the failure in this example", True),
        ("so", "the fault is at L7", "the resolver is wrong or unreachable", True),
        ("users see", "“no Internet”", "a layer 7 symptom of a layer 7 fault", False)]),
    "6": ("Step 6 · fetch the page", "L4–L7", [
        ("status", "not run", "it needs step 5 to pass first", False),
        ("once 5 passes", "a port or an app", "refused is L4; an error is L7", True),
        ("rule", "stop at the first failure", "higher tests are meaningless below it", False)]),
}


def interactive():
    p = "oil-i-"
    ct = BOTTOM + 34 + 20 + 38
    ch = 150
    H = ct + ch + 20
    d = Doc(SLUG, p, W, H, TITLE, DESC, "", role="group")
    drawing(d)
    nodeify(d, [(f"{p}step-{k}", k, f"Step {k}: {STEPS[int(k) - 1][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a step, or Tab to it, to read what it proves and what a failure there means.")
    drawer(d, ct, ch, CARDS, {k: 110 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Network Foundations/The OSI Model.md",
                 emphasis="the first failing step, and the proved band beneath it",
                 resting="all six steps with results: 1-4 proved, 5 failed, 6 not run",
                 a11y={"animated": {"title_id": "oil-a-title", "desc_id": "oil-a-desc"},
                       "interactive": {"title_id": "oil-i-title", "desc_id": "oil-i-desc",
                                       "fields": "the six steps, keyboard focusable, each with a detail card"}},
                 facts={"source": "the note's isolation procedure and its 'failure mode that teaches the most'",
                        "rule": "walk upward; the first failure bounds the fault from below",
                        "verified": ("The generator finds the first failing step and asserts steps 1-4 are "
                                     "proved, step 5 is the fault and step 6 is untested.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""l2-control-coverage — which link-layer control stops which attack.

Used in Networking/Switching & the Link Layer/Link Layer Security Controls.md.
Writes, next to this file:
    l2-control-coverage.svg              static (embedded in the note)
    l2-control-coverage.interactive.svg  interactive (the website)
    l2-control-coverage.yaml             sidecar

The grid is not drawn by hand. Each attack row names the one thing it exploits
and each control names the one lie it refuses; a cell is filled iff the control
refuses that attack's lie, computed below. That reproduces the note's argument:
802.1X is a solid column because it removes the unauthenticated device before
any lie is told, and every other control holds exactly one cell — VLAN hopping
is the one attack no single-purpose control here answers.

    python3 assets/networking/l2-control-coverage.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, card, note_sidecar  # noqa: E402

SLUG = "l2-control-coverage"
W = 720

# attack: (label, the lie it tells — from the note's "common root cause" table)
ATTACKS = [("MAC flooding", "thousands of fake source addresses"),
           ("ARP spoofing", "the gateway is at my MAC"),
           ("Rogue DHCP", "I am your DHCP server"),
           ("VLAN hopping", "my port is a trunk"),
           ("STP takeover", "I am the root bridge"),
           ("IP spoofing", "my source IP is someone else's")]
# control: (short label, what it refuses). 802.1X refuses the unauthenticated
# device itself, so it answers every row.
CONTROLS = [
    ("802.1X", "any attack from an unauthenticated port", lambda a: True),
    ("Port security", "MAC flooding", lambda a: a == "MAC flooding"),
    ("DHCP snooping", "Rogue DHCP", lambda a: a == "Rogue DHCP"),
    ("DAI", "ARP spoofing", lambda a: a == "ARP spoofing"),
    ("IP Source Guard", "IP spoofing", lambda a: a == "IP spoofing"),
    ("BPDU Guard", "STP takeover", lambda a: a == "STP takeover"),
]
COVER = {(ci, ri): ctl[2](atk[0]) for ci, ctl in enumerate(CONTROLS) for ri, atk in enumerate(ATTACKS)}
# the note's claims, asserted so the drawing can never drift from the prose
assert sum(COVER[(0, r)] for r in range(6)) == 6, "802.1X must be the solid column"
assert all(sum(COVER[(c, r)] for r in range(6)) == 1 for c in range(1, 6)), "each other control holds one cell"
assert sum(COVER[(c, 3)] for c in range(6)) == 1, "VLAN hopping is answered only by 802.1X"

# ---- geometry ----------------------------------------------------------------------
LX0, LX1 = 40, 232          # row-label column
GY0 = 150                    # grid top (first cell row)
CW, RH = (680 - LX1) / 6, 46
CELL_R = 11


def cx(i):
    return LX1 + i * CW


def cyr(r):
    return GY0 + r * RH


CSS = """
    .grid    { fill: none; stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .colhdr  { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .col-solid { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.06; stroke: $ACC; stroke-opacity: 0.5; }
    .cell-on { fill: $ACC; }
    .cell-off{ fill: var(--c2r-line, #2F3440); }
    .ch      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .ch-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .rl      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .rl-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .col-l   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .col-la  { fill: $ACC; font-size: 11px; font-weight: 600; }
    .cap     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .cap-a   { fill: $ACC; font-size: 11.5px; font-weight: 600; }"""

TITLE = "Which link-layer control stops which attack"
DESC = ("A coverage grid. Six attacks are the rows: MAC flooding, ARP spoofing, rogue DHCP, VLAN hopping, STP takeover "
        "and IP spoofing. Six controls are the columns: 802.1X, port security, DHCP snooping, Dynamic ARP Inspection, "
        "IP Source Guard and BPDU Guard. A filled cell means the control stops that attack from an untrusted port. "
        "The 802.1X column is filled for every attack, because an unauthenticated device never reaches the segment. "
        "Every other column is filled for exactly one attack: port security stops MAC flooding, DHCP snooping stops "
        "rogue DHCP, Dynamic ARP Inspection stops ARP spoofing, IP Source Guard stops IP spoofing, BPDU Guard stops "
        "STP takeover. VLAN hopping is the one attack no single-purpose control here answers; only 802.1X covers it.")


def wrap2(label):
    """Split a short control name onto at most two lines for the column header."""
    if " " in label and len(label) > 8:
        a, b = label.split(" ", 1)
        return [a, b]
    return [label]


def draw_grid(d, active_col=None):
    d.add(f'<text class="title" x="40" y="42">Which control stops which attack '
          f'<tspan class="sub" dx="8">one solid column; the rest are single answers</tspan></text>')
    d.text(40, 74, "Rows are attacks, columns are controls. A filled square means that control refuses that",
           "cap", extra="")
    d.text(40, 92, "attack from an untrusted port.", "cap")

    # column headers, sitting fully above the grid's top edge (GY0 - 23.5)
    for i, (label, refuses, _) in enumerate(CONTROLS):
        x = cx(i)
        solid = i == 0
        cls = "col-solid" if solid else "colhdr"
        d.add(f'<rect class="{cls}" x="{x + 3.5}" y="{GY0 - 61.5}" width="{CW - 7}" height="34" rx="5"/>')
        lines = wrap2(label)
        ty = GY0 - 48 + (0 if len(lines) == 2 else 6)
        for ln in lines:
            d.text(x + CW / 2, ty, ln, "ch", "middle")
            ty += 12

    # rows: the attack name, and under it the lie it tells (both left-aligned)
    for r, (atk, lie) in enumerate(ATTACKS):
        y = cyr(r)
        d.text(LX0, y - 3, atk, "rl", extra="")
        d.text(LX0, y + 13, f"“{lie}”", "rl-q")

    # grid lines + cells
    d.add(f'<rect class="grid" x="{LX1 + .5}" y="{GY0 - 23.5}" width="{6 * CW - 1}" height="{6 * RH}" rx="4"/>')
    for i in range(1, 6):
        d.add(f'<line class="grid" x1="{cx(i):g}" y1="{GY0 - 23.5}" x2="{cx(i):g}" y2="{GY0 - 23.5 + 6 * RH}"/>')
    for r in range(1, 6):
        d.add(f'<line class="grid" x1="{LX1 + .5}" y1="{cyr(r) - 23.5}" x2="{LX1 + 6 * CW - .5}" y2="{cyr(r) - 23.5}"/>')
    for i in range(6):
        d.add(f'<g id="{d.p}cellcol-{i}">')
        for r in range(6):
            on = COVER[(i, r)]
            mx, my = cx(i) + CW / 2, cyr(r)
            if on:
                d.add(f'<rect class="cell-on" x="{mx - CELL_R}" y="{my - CELL_R}" width="{2 * CELL_R}" '
                      f'height="{2 * CELL_R}" rx="4"/>')
            else:
                d.add(f'<circle class="cell-off" cx="{mx}" cy="{my}" r="2.5"/>')
        d.add('</g>')

    # bottom caption: the argument
    by = cyr(5) + 44
    d.add(f'<text class="cap" x="40" y="{by}">'
          f'<tspan class="cap-a">802.1X</tspan> is the only solid column: it removes the unauthenticated device before '
          f'any lie is told.</text>')
    d.add(f'<text class="cap" x="40" y="{by + 18}">Every other control answers exactly one attack — and '
          f'<tspan class="cap-a">VLAN hopping</tspan> has no single-purpose answer here.</text>')


def static():
    d = Doc(SLUG, "l2c-s-", W, cyr(5) + 74, TITLE, DESC, CSS)
    draw_grid(d)
    return d


# interactive: hover a control column to see the row(s) it covers named
CARD_ROWS = {
    "802.1X": [("stops", "every attack here", "the device never reaches the segment", True),
               ("checks", "who the device is", "a credential or certificate, via RADIUS", False),
               ("depends on", "nothing below it", "the strongest control, deployed last", False),
               ("weak spot", "MAC Auth Bypass", "admits a copied MAC: keep that list short", True)],
    "Port security": [("stops", "MAC flooding", "its single purpose", True),
                      ("checks", "MACs per port", "maximum 2 on an access port", False),
                      ("depends on", "nothing", "independent: deploy at any point", False),
                      ("on violation", "restrict", "drops the excess; read the counter", False)],
    "DHCP snooping": [("stops", "Rogue DHCP", "its single purpose", True),
                      ("checks", "who may offer leases", "trusted ports only", False),
                      ("depends on", "nothing", "deploy it first", True),
                      ("builds", "the binding table", "port + MAC + IP + VLAN + lease", True)],
    "DAI": [("stops", "ARP spoofing", "its single purpose", True),
            ("checks", "every ARP reply", "on untrusted ports", False),
            ("depends on", "the binding table", "deploy after DHCP snooping", True),
            ("if too early", "an empty register", "fails open, or drops every ARP", False)],
    "IP Source Guard": [("stops", "IP spoofing", "its single purpose", True),
                        ("checks", "each source IP", "against the address leased to the port", False),
                        ("depends on", "the binding table", "deploy after DHCP snooping", True),
                        ("static hosts", "no lease, no entry", "they need static bindings", False)],
    "BPDU Guard": [("stops", "STP takeover", "its single purpose", True),
                   ("checks", "any BPDU", "on an access port, where none belong", False),
                   ("depends on", "nothing", "paired with PortFast on edge ports", False),
                   ("on violation", "err-disable", "the port shuts and logs why", False)],
}
CARDS = {str(i): (label, "control", CARD_ROWS[label]) for i, (label, _, _) in enumerate(CONTROLS)}
assert all(CARD_ROWS[c[0]][0][1] in ("every attack here",) + tuple(a for a, _ in ATTACKS) for c in CONTROLS)


def interactive():
    p = "l2c-i-"
    ct, ch = cyr(5) + 74, 176
    return _interactive_overlay(p, list(CARDS), ct, ch, ct + ch + 16)


def _interactive_overlay(p, ids, ct, ch, H):
    """Rebuild interactive cleanly: draw grid, then focusable column overlays, then cards."""
    extra = """
    .hit { cursor: pointer; fill: transparent; stroke: transparent; }
    svg:has(.node:hover) .cell-on, svg[data-active] .cell-on { opacity: 0.5; }
    """
    # per-column: light the covered cells when active
    lit = ""
    for i in range(6):
        sel = (f'svg:has(#{p}node-{i}:hover) #{p}cellcol-{i} .cell-on,\n'
               f'    svg:not(:has(.node:hover)):has(#{p}node-{i}:focus) #{p}cellcol-{i} .cell-on,\n'
               f'    svg[data-active="{i}"] #{p}cellcol-{i} .cell-on')
        lit += f"    {sel} {{ opacity: 1; }}\n"
    d = Doc(SLUG, p, W, H, TITLE, DESC, "", role="group")
    draw_grid(d)
    # focusable overlays over each column
    d.add(f'<g id="{p}nodes">')
    for i, (label, refuses, _) in enumerate(CONTROLS):
        x = cx(i)
        covered = ", ".join(ATTACKS[r][0] for r in range(6) if COVER[(i, r)])
        d.add(f'<g id="{p}node-{i}" class="node" tabindex="0" aria-label="{label}: stops {covered}" '
              f'aria-describedby="{p}detail-{i}">', 4)
        d.add(f'<rect class="hit hl" x="{x + 3.5}" y="{GY0 - 61.5}" width="{CW - 7}" '
              f'height="{6 * RH + 38}" rx="5"/>', 6)
        d.add('</g>', 4)
    d.add('</g>')
    from c2rkit import idle
    idle(d, ct + ch / 2 + 4, "Hover a control, or Tab to it, to see the attacks it stops.")
    d.add(f'<g id="{p}cards">')
    for k in ids:
        title, meta, rows = CARDS[k]
        d.add(card(p, k, cx(int(k)) + CW / 2, W, ct, ch, title, meta, rows), 0)
    d.add('</g>')
    d.css = (interactive_css(p, ids, extra + lit + "\n    .hl { stroke: none; }", CSS)
             ).replace("$ACC", "var(--c2r-accent, #E8B04C)")
    return d


def main():
    out = [static().save(HERE / f"{SLUG}.svg"), interactive().save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="matrix", created="2026-09-26",
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 720 {cyr(5) + 74:g}"),
                        (f"{SLUG}.interactive.svg", "interactive", None)],
                 note="Networking/Switching & the Link Layer/Link Layer Security Controls.md",
                 emphasis="the solid 802.1X column, and the empty VLAN-hopping row outside it",
                 resting="the full grid (this is a static asset; the note reads it as a shape)",
                 replaces="assets/networking/l2-control-coverage.png (Gemini, retired)",
                 a11y={"static": {"title_id": "l2c-s-title", "desc_id": "l2c-s-desc"},
                       "interactive": {"title_id": "l2c-i-title", "desc_id": "l2c-i-desc",
                                       "fields": "the six control columns, keyboard focusable"}},
                 facts={"source": "the attack/control mapping stated in Link Layer Security Controls.md",
                        "cells": "computed from each control's single purpose; asserted against the note's claims",
                        "802.1X": "solid column: an unauthenticated device never reaches the segment",
                        "VLAN hopping": "the one attack answered only by 802.1X in this set",
                        "verified": ("The generator asserts the note's three claims before drawing: 802.1X covers all "
                                     "six, every other control covers exactly one, and VLAN hopping is covered only by 802.1X.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

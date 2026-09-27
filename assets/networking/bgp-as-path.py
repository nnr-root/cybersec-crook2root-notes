#!/usr/bin/env python3
"""bgp-as-path — how an announcement crosses the Internet: prepend, reject your own number, check the origin.

Used in Networking/Routing & the Network Layer/BGP & Internet Routing.md ("A Network
of Networks"), where it replaces the Mermaid chain. Writes, next to this file:
    bgp-as-path.svg              animated (embedded in the note)
    bgp-as-path.interactive.svg  interactive (the website)
    bgp-as-path.yaml             sidecar

Meridian's AS 64500 originates 203.0.113.0/24 (The Thread; RFC 5398 documentation
ASNs). Each AS's received path is computed by propagating the announcement and
prepending, so the drawing cannot show a path the protocol would not build. Two
checks are computed too: the loop rule (an AS rejects a path that already
contains its own number) and route origin validation against a ROA authorizing
AS 64500 — which, as the note stresses, checks the origin and nothing else.

    python3 assets/networking/bgp-as-path.py
"""
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "bgp-as-path"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

PREFIX = ipaddress.ip_network("203.0.113.0/24")
CHAIN = [64500, 64501, 64502, 64503]
ROA = {"prefix": PREFIX, "origin": 64500, "maxlen": 24}


def propagate(chain):
    """AS -> the AS-path it hears (the sender's path with the sender prepended)."""
    heard, path = {chain[0]: []}, []
    for sender, receiver in zip(chain, chain[1:]):
        path = [sender] + path
        heard[receiver] = list(path)
    return heard


def accepts(asn, path):
    return asn not in path


def rov(prefix, path):
    origin = path[-1]
    ok = prefix.subnet_of(ROA["prefix"]) and prefix.prefixlen <= ROA["maxlen"]
    return "valid" if ok and origin == ROA["origin"] else "invalid"


HEARD = propagate(CHAIN)
assert HEARD[64502] == [64501, 64500]                  # the note's show ip bgp, seen from AS 64502
assert HEARD[64503] == [64502, 64501, 64500]
BACK = [64502] + HEARD[64502]                           # 64502 advertising back towards 64501
assert not accepts(64501, BACK)                         # 64501 finds itself in the path and rejects it
assert rov(PREFIX, HEARD[64503]) == "valid"

# ---- geometry ------------------------------------------------------------------------
AX = {a: 100 + i * 173 for i, a in enumerate(CHAIN)}
BY0, BY1 = 96, 150
PY = 186                                  # received path line
BACK_Y = 262
ROV_Y = 318

CSS = """
    .as      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .as-o    { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.5; }
    .wire    { stroke: $ACC; stroke-width: 1.75; }
    .wire-q  { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; stroke-dasharray: 4 3; fill: none; }
    .head    { fill: $ACC; }
    .head-q  { fill: var(--c2r-line-strong, #4A5160); }
    .x-mark  { stroke: $ACC; stroke-width: 2.25; stroke-linecap: round; fill: none; }
    .a-n     { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .a-r     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .pfx     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .path    { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .path-a  { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .lab     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .lab-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .box     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "How a BGP announcement travels: the AS-path grows, loops are refused, the origin is checked"
DESC = ("AS 64500, Meridian, originates 203.0.113.0/24. AS 64501 hears it with the AS-path 64500, prepends its own "
        "number and passes it on; AS 64502 hears 64501 64500; AS 64503 hears 64502 64501 64500. Read right to left, "
        "the path is the route's history. When AS 64502 advertises the route back towards AS 64501, 64501 finds its "
        "own number in the path and rejects it: that is BGP's loop prevention. Finally AS 64503 checks the origin, "
        "the rightmost AS, against a signed Route Origin Authorization that names AS 64500 for 203.0.113.0/24: valid. "
        "Origin validation checks that last number only, not the path in front of it.")

T = 17.0
PH = [(0.4, 3.0), (3.0, 5.6), (5.6, 8.2), (8.2, 10.8), (10.8, 13.4), (13.4, 16.6)]


def path_text(path):
    return " ".join(str(a) for a in path) if path else "i (originated here)"


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">The AS-path '
          '<tspan class="sub" dx="8">each network prepends itself and passes the claim on</tspan></text>')
    for i, a in enumerate(CHAIN):
        x = AX[a]
        role = "origin · Meridian" if i == 0 else ("transit" if i < len(CHAIN) - 1 else "far away")
        d.add(f'<g id="{d.p}as-{a}">')
        d.add(f'<rect class="{"as-o" if i == 0 else "as"} hl" x="{x - 64.5}" y="{BY0 + .5}" width="129" height="{BY1 - BY0 - 1}" rx="6"/>', 4)
        d.add(f'<text class="a-n" x="{x}" y="{BY0 + 22}" text-anchor="middle">AS {a}</text>', 4)
        d.add(f'<text class="a-r" x="{x}" y="{BY0 + 39}" text-anchor="middle">{role}</text>', 4)
        d.add('</g>')
    # announcements and received paths
    for i, a in enumerate(CHAIN):
        x = AX[a]
        if not g_open(d, c("hold", i + 1)):
            continue
        if i > 0:
            px = AX[CHAIN[i - 1]]
            d.add(f'<line class="wire" x1="{px + 66}" y1="{(BY0 + BY1) / 2}" x2="{x - 74}" y2="{(BY0 + BY1) / 2}"/>', 4)
            d.add(f'<path class="head" d="M{x - 66} {(BY0 + BY1) / 2} l-9 -4.5 v9 z"/>', 4)
        d.add(f'<text class="pfx mono" x="{x}" y="{PY}" text-anchor="middle">{PREFIX}</text>', 4)
        pth = HEARD[a]
        if pth:
            d.add(f'<text class="path mono" x="{x}" y="{PY + 18}" text-anchor="middle">'
                  f'<tspan class="path-a">{pth[0]}</tspan>{(" " + " ".join(map(str, pth[1:]))) if len(pth) > 1 else ""}</text>', 4)
        else:
            d.add(f'<text class="lab" x="{x}" y="{PY + 18}" text-anchor="middle">originated here</text>', 4)
        d.add('</g>')
    d.text(40, PY + 36, "received AS-path, newest first; the rightmost AS is the origin", "lab")
    # the loop check
    if g_open(d, c("hold", 5)):
        x1, x2 = AX[64502], AX[64501]
        d.add(f'<path class="wire-q" d="M{x1} {BY1 + 70} V{BACK_Y} H{x2 + 10}"/>', 4)
        d.add(f'<path class="head-q" d="M{x2 + 2} {BACK_Y} l9 -4.5 v9 z"/>', 4)
        d.add(f'<path class="x-mark" d="{x_mark(x2 - 10, BACK_Y, 6)}"/>', 4)
        d.add(f'<text class="path mono" x="{(x1 + x2) / 2}" y="{BACK_Y - 8}" text-anchor="middle">'
              f'64502 <tspan class="path-a">64501</tspan> 64500</text>', 4)
        d.add(f'<text class="lab-a" x="{x2 - 22}" y="{BACK_Y + 4}" text-anchor="end">my own number: rejected</text>', 4)
        d.add('</g>')
    # origin validation at the far end
    if g_open(d, c("hold", 6)):
        x = AX[64503]
        bx0, bw = 330, 350
        d.add(f'<rect class="box" x="{bx0 + .5}" y="{ROV_Y + .5}" width="{bw - 1}" height="62" rx="6"/>', 4)
        d.add(f'<text class="lab" x="{bx0 + 14}" y="{ROV_Y + 20}">ROA, signed · {ROA["prefix"]} · origin AS {ROA["origin"]} · max /{ROA["maxlen"]}</text>', 4)
        d.add(f'<text class="path mono" x="{bx0 + 14}" y="{ROV_Y + 44}">origin in the path: '
              f'<tspan class="path-a">64500</tspan> → {rov(PREFIX, HEARD[64503])}</text>', 4)
        d.add(f'<line class="wire-q" x1="{x}" y1="{PY + 26}" x2="{x}" y2="{ROV_Y}"/>', 4)
        d.add('</g>')
    ry = ROV_Y + 96
    if g_open(d, c("hold", 6)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The path is a claim built by others. </tspan>'
              f'Origin validation checks its last number;</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">it does not check the numbers in front of it — '
              f'the gap path validation exists to close.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("bgp-a-", T, PH)
    d = Doc(SLUG, "bgp-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Originate.", "AS 64500 announces 203.0.113.0/24."),
            2: ("Prepend.", "AS 64501 hears the path 64500 and passes it on."),
            3: ("Prepend.", "AS 64502 hears 64501 64500."),
            4: ("Prepend.", "AS 64503 hears 64502 64501 64500."),
            5: ("Loop check.", "Sent back to 64501, the path contains 64501: rejected."),
            6: ("Origin check.", "The ROA names AS 64500: valid. The path is unchecked.")},
           '<tspan class="st-b">prepend</tspan> · <tspan class="st-b">refuse your own number</tspan> · '
           'check the <tspan class="st-b">origin</tspan>')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "64500": ("AS 64500", "Meridian · the origin", [
        ("announces", "203.0.113.0/24", "its own address space", True),
        ("publishes", "a ROA", "signing AS 64500 as the origin", True),
        ("can monitor", "who originates it", "a foreign origin is a hijack", False)]),
    "64501": ("AS 64501", "Meridian's upstream", [
        ("hears", "64500", "", False),
        ("passes on", "64501 64500", "its own number prepended", False),
        ("refuses", "any path with 64501", "that is the loop rule", True)]),
    "64502": ("AS 64502", "transit", [
        ("hears", "64501 64500", "the note's show ip bgp", False),
        ("chooses by", "policy", "who it pays, who pays it", True),
        ("passes on", "64502 64501 64500", "", False)]),
    "64503": ("AS 64503", "far away", [
        ("hears", "64502 64501 64500", "read right to left", False),
        ("validates", "origin 64500", "against the ROA: valid", True),
        ("cannot see", "if the path is true", "only its last number is signed", True)]),
}


def interactive():
    p = "bgp-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}as-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a network, or Tab to it, to see what it hears and what it checks.")
    drawer(d, ct, ch, CARDS, {str(a): AX[a] for a in CHAIN})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Routing & the Network Layer/BGP & Internet Routing.md",
                 emphasis="each prepended AS, the refused loop, and the one number origin validation checks",
                 resting="the full chain, the refused loop and the origin check",
                 a11y={"animated": {"title_id": "bgp-a-title", "desc_id": "bgp-a-desc"},
                       "interactive": {"title_id": "bgp-i-title", "desc_id": "bgp-i-desc",
                                       "fields": "the four autonomous systems, keyboard focusable"}},
                 facts={"source": "the note's AS chain and show ip bgp output; ASNs from RFC 5398 per Lab Topology",
                        "verified": ("The generator propagates the announcement, asserts each received path, that "
                                     "64501 rejects a path containing itself, and that origin validation returns valid.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

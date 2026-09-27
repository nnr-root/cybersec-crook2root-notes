#!/usr/bin/env python3
"""switch-port-visibility — what a capture on an ordinary switch port can and cannot contain.

Used in Networking/Network Analysis & Troubleshooting/Packet Capture & Analysis.md
("Reading the Wire Directly", the deliberate break). Writes, next to this file:
    switch-port-visibility.svg              static (embedded in the note)
    switch-port-visibility.interactive.svg  interactive (the website)
    switch-port-visibility.yaml             sidecar

The six captured lines are parsed from the note's unfiltered tcpdump excerpt and sorted
by the one rule a switch applies: unicast goes only to the port that owns the destination
MAC; broadcast and link-local multicast go to every port. The generator asserts the
note's reading — every unicast line involves the capture host 10.10.10.14, every ARP
line is a request, the IPv6 line is link-local multicast — and lays the capture beside
what happened on the VLAN in the same window but could never reach this port: the ARP
replies, and the WS-030 to DC01 transfer.

    python3 assets/networking/switch-port-visibility.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "switch-port-visibility"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Network Analysis & Troubleshooting/Packet Capture & Analysis.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
ME = "10.10.10.14"

blk = TEXT[TEXT.index("taken while two other hosts on the VLAN are actively talking:"):]
blk = blk[blk.index("```text\n") + 8:]
LINES = blk[:blk.index("```")].strip().splitlines()
assert len(LINES) == 6


def kind(line):
    if line.startswith("ARP, Request"):
        return "bcast"
    if line.startswith("IP6 ") and " > ff02::" in line:
        return "mcast"
    m = re.match(r"(\d+\.\d+\.\d+\.\d+)\.\d+ > (\d+\.\d+\.\d+\.\d+)\.\d+:", line)
    assert m, line
    assert ME in m.groups(), line                       # every unicast line has the capture host on one side
    return "own"


KINDS = [kind(l) for l in LINES]
COUNT = {k: KINDS.count(k) for k in ("own", "bcast", "mcast")}
assert COUNT == {"own": 3, "bcast": 2, "mcast": 1}
assert "ARP, Reply" not in blk[:blk.index("```")]        # replies are unicast to the asker: never here
assert "`WS-030` and `DC01` exchanged several megabytes" in TEXT

ROWS = [  # key, what, how the switch delivers it, seen?, lines
    ("own", f"{ME} ↔ 203.0.113.20, HTTPS", "unicast to this port's MAC", True, COUNT["own"]),
    ("bcast", "ARP requests", "broadcast: flooded to every port", True, COUNT["bcast"]),
    ("mcast", "IPv6 router solicitation", "link-local multicast: flooded", True, COUNT["mcast"]),
    ("reply", "the ARP replies", "unicast to whoever asked", False, 0),
    ("peer", "WS-030 ↔ DC01, several MB", "unicast between two other ports", False, 0),
]

# ---- geometry ------------------------------------------------------------------------
TOP = 118
RH = 46
CX = 580                              # the "in the capture" column

CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .row-x   { fill: var(--c2r-cover, #161A1F); stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 4 3; }
    .sep     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .yes     { fill: var(--c2r-text-soft, #C9CED6); }
    .no      { fill: none; stroke: $ACC; stroke-width: 1.5; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .grp     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .grp-a   { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .w       { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .w-x     { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .how     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .n       { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .n-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "An unfiltered capture on an ordinary switch port: your own traffic and the flooded frames, nothing else"
DESC = (f"What happened on the VLAN during the capture, sorted by how the switch delivers it. Three lines of the "
        f"capture are unicast between the capture host, {ME}, and 203.0.113.20: the switch sent them because this "
        f"port owns that MAC address. Two are ARP requests and one is an IPv6 router solicitation: broadcast and "
        f"link-local multicast, flooded to every port. Everything else never arrived. The ARP replies were unicast "
        f"back to whoever asked, and WS-030 and DC01 exchanged several megabytes between two other ports. A capture "
        f"full of plausible traffic, and none of the conversation the responder was looking for.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">What this switch port was sent '
          '<tspan class="sub" dx="8">tcpdump, no filter, promiscuous mode, no mirror</tspan></text>')
    d.text(CX - 6, TOP - 34, "in the capture", "col-h")
    d.text(40, TOP - 34, "on the VLAN during the capture", "col-h")
    d.text(40, TOP - 12, "reached this port", "grp")
    y = TOP
    for i, (key, what, how, seen, n) in enumerate(ROWS):
        if i == 3:
            y += 40
            d.add(f'<line class="sep" x1="40" y1="{y - 36}" x2="{W - 40}" y2="{y - 36}"/>')
            d.text(40, y - 12, "never reached this port", "grp-a")
        d.add(f'<g id="{d.p}r-{key}">')
        d.add(f'<rect class="{"row" if seen else "row-x"} hl" x="40.5" y="{y + .5}" width="639" height="{RH - 9}" rx="6"/>', 4)
        d.add(f'<text class="{"w" if seen else "w-x"} mono" x="56" y="{y + 17}">{esc(what)}</text>', 4)
        d.add(f'<text class="how" x="56" y="{y + 31}">{esc(how)}</text>', 4)
        cx, cy = CX + 18, y + (RH - 9) / 2
        if seen:
            d.add(f'<circle class="yes" cx="{cx - 18}" cy="{cy}" r="5"/>', 4)
            d.add(f'<text class="n mono" x="{cx - 6}" y="{cy + 4}">{n} line{"s" if n > 1 else ""}</text>', 4)
        else:
            d.add(f'<circle class="no" cx="{cx - 18}" cy="{cy}" r="5"/>', 4)
            d.add(f'<text class="n-a" x="{cx - 6}" y="{cy + 4}">none</text>', 4)
        d.add('</g>')
        y += RH
    ry = y + 22
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Promiscuous mode cannot ask for frames the switch never sends. </tspan>'
          f'The capture</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">describes this port — to see WS-030 and DC01 you need a mirror, a tap, or a place in their path.</text>')
    return ry + 20


CARDS = {
    "own": ("Your own traffic", f"{COUNT['own']} lines", [
        ("delivered", "unicast", "this port owns the destination MAC", False),
        ("tells you", "about this host", "and nothing about the segment", False)]),
    "bcast": ("ARP requests", f"{COUNT['bcast']} lines", [
        ("delivered", "broadcast", "every port gets a copy", False),
        ("but", "only the questions", "the answers are unicast", True)]),
    "mcast": ("IPv6 router solicitation", f"{COUNT['mcast']} line", [
        ("to", "ff02::2", "all routers, link-local scope", False),
        ("delivered", "flooded", "like a broadcast on this switch", False)]),
    "reply": ("The ARP replies", "never here", [
        ("delivered", "unicast", "straight back to the asker", True),
        ("so", "half of every ARP exchange", "is missing from this capture", False)]),
    "peer": ("WS-030 ↔ DC01", "never here", [
        ("delivered", "unicast", "between two other ports", True),
        ("size", "several megabytes", "not one byte captured", True),
        ("to see it", "SPAN, tap, or chokepoint", "not a tcpdump flag", False)]),
}


def static():
    d = Doc(SLUG, "spv-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "spv-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a row, or Tab to it, to see how the switch delivered it.")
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
                 note=NOTE,
                 emphasis="the two kinds of traffic that never reached the port",
                 resting="all five kinds of traffic (static asset)",
                 a11y={"static": {"title_id": "spv-s-title", "desc_id": "spv-s-desc"},
                       "interactive": {"title_id": "spv-i-title", "desc_id": "spv-i-desc",
                                       "fields": "the five kinds of traffic, keyboard focusable"}},
                 facts={"source": "the note's unfiltered tcpdump excerpt, parsed from the note",
                        "rule": "a switch sends unicast to the owning port only; broadcast and link-local multicast to all",
                        "verified": ("The generator classifies the six lines and asserts three are unicast involving "
                                     "10.10.10.14, two are ARP requests, one is ff02:: multicast, and no ARP reply "
                                     "appears.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

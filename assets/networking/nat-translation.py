#!/usr/bin/env python3
"""nat-translation — one flow through PAT: rewrite, remember, reverse; and a packet with no entry.

Used in Networking/Addressing & Subnetting/NAT & Address Translation.md
("Why Rewriting Became Necessary"), where it replaces the Mermaid sequence.
Writes, next to this file:
    nat-translation.svg              animated (embedded in the note)
    nat-translation.interactive.svg  interactive (the website)
    nat-translation.yaml             sidecar

The flow is the note's own: WS-014 10.10.10.14:15401 to 192.0.2.20:443, leaving
as 203.0.113.5:19273 (Meridian's egress address on The Thread) — the same
tuples as its conntrack output. The rewrites are computed by applying a
translation table to each packet, so the drawing cannot show a field changing
that the table does not change; the last step shows a packet for which the
table has no entry.

    python3 assets/networking/nat-translation.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "nat-translation"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

INSIDE = ("10.10.10.14", 15401)
PUBLIC = ("203.0.113.5", 19273)
SERVER = ("192.0.2.20", 443)
TABLE = {INSIDE: PUBLIC}                       # created by the first outbound packet
REVERSE = {v: k for k, v in TABLE.items()}


def snat(pkt):
    src, dst = pkt
    return (TABLE[src], dst)


def unnat(pkt):
    src, dst = pkt
    return (src, REVERSE[dst]) if dst in REVERSE else None


OUT_IN = (INSIDE, SERVER)
OUT_EX = snat(OUT_IN)
REP_EX = (SERVER, PUBLIC)
REP_IN = unnat(REP_EX)
assert OUT_EX == (PUBLIC, SERVER) and REP_IN == (SERVER, INSIDE)
# the note's conntrack line: original tuple, then the reply tuple as it arrives from outside
assert (OUT_IN, REP_EX) == ((("10.10.10.14", 15401), ("192.0.2.20", 443)), (("192.0.2.20", 443), ("203.0.113.5", 19273)))
UNSOLICITED = (("192.0.2.20", 443), ("203.0.113.5", 44321))   # any port with no entry behaves the same
assert unnat(UNSOLICITED) is None

# ---- geometry ------------------------------------------------------------------------
NY0, NY1 = 80, 134
NX = {"ws": 98, "nat": 360, "srv": 622}
NW = {"ws": 104, "nat": 124, "srv": 104}
L_OUT, L_REP, L_UNS = 186, 350, 424
TB_Y = 232


def ep(t):
    return f"{t[0]}:{t[1]}"


CSS = """
    .dev     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .zone    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 4; }
    .wire    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .wire-a  { stroke: $ACC; stroke-width: 1.75; }
    .head    { fill: $ACC; }
    .head-q  { fill: var(--c2r-line-strong, #4A5160); }
    .x-mark  { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.75; stroke-linecap: round; fill: none; }
    .tbl     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-hl  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; }
    .d-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .d-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .zl      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .h       { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .h-a     { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .h-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .t-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .t-v     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .t-g     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .lane    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Port address translation: one flow rewritten, remembered and reversed, and a packet with no entry"
DESC = ("WS-014, 10.10.10.14, behind the NAT router whose public address is 203.0.113.5, talks to a server at "
        "192.0.2.20 port 443. Step 1: the packet leaves WS-014 from 10.10.10.14 port 15401. Step 2: the router "
        "rewrites the source to 203.0.113.5 port 19273 and records the pair in its translation table; the server "
        "sees only the public address. Step 3: the reply comes back to 203.0.113.5 port 19273; the router finds "
        "the entry and rewrites the destination back to 10.10.10.14 port 15401. Step 4: a packet arrives for a "
        "public port with no entry; there is nothing to translate it to, so it is dropped — a side effect of a "
        "missing entry, not a policy decision.")

T = 16.0
PH = [(0.4, 3.0), (3.0, 6.2), (6.2, 9.6), (9.6, 12.6), (12.6, 15.6)]


def hdr(d, x, y, src, dst, changed, anchor="middle"):
    """A two-line header label: src over dst; `changed` names the field the router rewrote."""
    d.add(f'<text class="{"h-a" if changed == "src" else "h"} mono" x="{x}" y="{y - 22}" text-anchor="{anchor}">'
          f'src {ep(src)}</text>')
    d.add(f'<text class="{"h-a" if changed == "dst" else "h"} mono" x="{x}" y="{y - 9}" text-anchor="{anchor}">'
          f'dst {ep(dst)}</text>')


def arrow(d, x1, x2, y, cls="wire-a", hcls="head"):
    d.add(f'<line class="{cls}" x1="{x1}" y1="{y}" x2="{x2 - (8 if x2 > x1 else -8)}" y2="{y}"/>')
    if x2 > x1:
        d.add(f'<path class="{hcls}" d="M{x2} {y} l-9 -4.5 v9 z"/>')
    else:
        d.add(f'<path class="{hcls}" d="M{x2} {y} l9 -4.5 v9 z"/>')


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Port address translation '
          '<tspan class="sub" dx="8">rewrite on the way out, remember, reverse on the way back</tspan></text>')
    xl = {k: NX[k] - NW[k] / 2 for k in NX}
    xr = {k: NX[k] + NW[k] / 2 for k in NX}
    # inside / outside
    d.add(f'<line class="zone" x1="{NX["nat"]}" y1="{NY1 + 6}" x2="{NX["nat"]}" y2="{TB_Y - 8}"/>')
    d.text(NX["nat"] - 10, NY1 + 20, "inside", "zl", "end")
    d.text(NX["nat"] + 10, NY1 + 20, "outside", "zl")
    for key, name, sub in (("ws", "WS-014", "10.10.10.14"), ("nat", "NAT router", "203.0.113.5"),
                           ("srv", "server", "192.0.2.20")):
        d.add(f'<g id="{d.p}dev-{key}">')
        d.add(f'<rect class="dev hl" x="{xl[key] + .5}" y="{NY0 + .5}" width="{NW[key] - 1}" height="{NY1 - NY0 - 1}" rx="6"/>', 4)
        d.add(f'<text class="d-n" x="{NX[key]}" y="{NY0 + 22}" text-anchor="middle">{name}</text>', 4)
        d.add(f'<text class="d-a mono" x="{NX[key]}" y="{NY0 + 39}" text-anchor="middle">{sub}</text>', 4)
        d.add('</g>')
    # 1: out from WS-014
    if g_open(d, c("hold", 1)):
        arrow(d, xr["ws"], xl["nat"], L_OUT, "wire", "head-q")
        hdr(d, (xr["ws"] + xl["nat"]) / 2, L_OUT, *OUT_IN, None)
        d.add('</g>')
    # 2: rewritten source, and the table entry
    if g_open(d, c("hold", 2)):
        arrow(d, xr["nat"], xl["srv"], L_OUT)
        hdr(d, (xr["nat"] + xl["srv"]) / 2, L_OUT, *OUT_EX, "src")
        d.add('</g>')
    tw, th = 300, 64
    tx0 = NX["nat"] - tw / 2
    d.add(f'<g id="{d.p}table">')
    d.add(f'<rect class="tbl hl" x="{tx0 + .5}" y="{TB_Y + .5}" width="{tw - 1}" height="{th - 1}" rx="6"/>', 4)
    d.add(f'<text class="t-h" x="{tx0 + 14}" y="{TB_Y + 20}">translation table</text>', 4)
    d.add(f'<text class="t-h" x="{tx0 + tw - 14}" y="{TB_Y + 20}" text-anchor="end">inside ↔ public</text>', 4)
    d.add('</g>')
    if g_open(d, c("hold", 2)):
        d.add(f'<rect class="row-hl" x="{tx0 + 1}" y="{TB_Y + 30}" width="{tw - 2}" height="24"/>', 4)
        d.add(f'<text class="t-v mono" x="{NX["nat"]}" y="{TB_Y + 46}" text-anchor="middle">'
              f'{ep(INSIDE)}  ↔  {ep(PUBLIC)}</text>', 4)
        d.add('</g>')
    # 3: the reply, reversed
    if g_open(d, c("hold", 3)):
        arrow(d, xl["srv"], xr["nat"], L_REP, "wire", "head-q")
        hdr(d, (xr["nat"] + xl["srv"]) / 2, L_REP, *REP_EX, None)
        arrow(d, xl["nat"], xr["ws"], L_REP)
        hdr(d, (xr["ws"] + xl["nat"]) / 2, L_REP, *REP_IN, "dst")
        d.add('</g>')
    # 4: a packet with no entry
    if g_open(d, c("hold", 4)):
        arrow(d, xl["srv"], xr["nat"] + 14, L_UNS, "wire", "head-q")
        d.add(f'<path class="x-mark" d="{x_mark(xr["nat"] + 4, L_UNS, 6)}"/>', 4)
        d.add(f'<text class="h-q mono" x="{(xr["nat"] + xl["srv"]) / 2 + 10}" y="{L_UNS - 9}" text-anchor="middle">'
              f'dst {ep(UNSOLICITED[1])}</text>', 4)
        d.add(f'<text class="h-q" x="{(xr["nat"] + xl["srv"]) / 2 + 10}" y="{L_UNS + 18}" text-anchor="middle">'
              f'no entry: nothing to translate it to</text>', 4)
        d.add('</g>')
    ry = L_UNS + 52
    if g_open(d, c("hold", 5)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Blocked by a missing entry, not by a rule. </tspan>'
              f'Anything WS-014 starts outbound</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">creates its own entry, and its own way back in. '
              f'NAT is not a firewall.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("nt-a-", T, PH)
    d = Doc(SLUG, "nt-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Out.", "WS-014 sends from 10.10.10.14:15401 to 192.0.2.20:443."),
            2: ("Rewrite.", "Source becomes 203.0.113.5:19273, and the pair is recorded."),
            3: ("Reverse.", "The reply to :19273 matches the entry: back to :15401."),
            4: ("No entry.", "A packet nobody asked for has nothing to translate to."),
            5: ("Read it.", "The drop is a side effect; outbound is wide open.")},
           '<tspan class="st-b">rewrite</tspan> · <tspan class="st-b">remember</tspan> · '
           '<tspan class="st-b">reverse</tspan> · no entry, no way in')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "ws": ("WS-014", "10.10.10.14 · inside", [
        ("sends from", ep(INSIDE), "an ephemeral source port", False),
        ("never sees", ep(PUBLIC), "the rewrite is invisible to it", False),
        ("outbound", "unrestricted", "each flow opens its own way back", True)]),
    "nat": ("NAT router", "PAT · masquerade", [
        ("rewrites", "source, outbound", f"{ep(INSIDE)} → {ep(PUBLIC)}", True),
        ("remembers", "the pair", "conntrack: original and reply tuple", False),
        ("reverses", "destination, inbound", "only if an entry matches", True),
        ("logs", "must, for attribution", "or the public address names no one", False)]),
    "srv": ("server", ep(SERVER), [
        ("sees", ep(PUBLIC), "never the inside address", True),
        ("so", "one address", "for everything behind the router", False),
        ("attribution", "needs the NAT log", "timestamp, public and inside tuples", True)]),
    "table": ("translation table", "created by traffic", [
        ("entry", f"{ep(INSIDE)} ↔ {ep(PUBLIC)}", "", True),
        ("lifetime", "until the flow ends", "then it expires", False),
        ("capacity", "finite", "count = max drops new flows", True)]),
}


def interactive():
    p = "nt-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}dev-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in ("ws", "nat", "srv")] +
               [(f"{p}table", "table", "translation table", None)])
    idle(d, ct + ch / 2 + 4, "Hover a device or the table, or Tab to it, to see what it rewrites and what it sees.")
    drawer(d, ct, ch, CARDS, {"ws": NX["ws"], "nat": NX["nat"], "srv": NX["srv"], "table": NX["nat"]})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B + D", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Addressing & Subnetting/NAT & Address Translation.md",
                 emphasis="the rewritten field on each side, and the table entry that makes the reverse possible",
                 resting="the whole exchange, the dropped packet and the reading",
                 a11y={"animated": {"title_id": "nt-a-title", "desc_id": "nt-a-desc"},
                       "interactive": {"title_id": "nt-i-title", "desc_id": "nt-i-desc",
                                       "fields": "the three devices and the table, keyboard focusable"}},
                 facts={"source": "the note's sequence and conntrack tuples; 203.0.113.5 is Meridian's egress on The Thread",
                        "unsolicited_port": "44321 stands for any public port with no entry; the value is illustrative",
                        "verified": ("The generator applies the table to each packet and asserts the note's tuples, "
                                     "and that the unsolicited packet has no entry.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

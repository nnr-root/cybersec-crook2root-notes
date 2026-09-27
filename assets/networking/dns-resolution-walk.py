#!/usr/bin/env python3
"""dns-resolution-walk — a cache miss walks the tree; thirteen seconds later, a memory answers.

Used in Networking/Core Network Services/DNS Resolution & Records.md ("Walking the
Hierarchy"), where it replaces the Mermaid sequence. Writes, next to this file:
    dns-resolution-walk.svg              animated (embedded in the note)
    dns-resolution-walk.interactive.svg  interactive (the website)
    dns-resolution-walk.yaml             sidecar

The walk is computed, not drawn from memory: the generator holds the lab's
delegations as data (the same NS records and TTLs the note's `dig +trace` prints),
lets a recursive resolver find the closest enclosing zone step by step, and asserts
the trace. The cached answer's TTL is computed from elapsed time and asserted
against the note's second `dig`: 300, then 287 thirteen seconds later.

    python3 assets/networking/dns-resolution-walk.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "dns-resolution-walk"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

QNAME = "track.meridian.test."
# The lab's delegations: zone -> (NS target, TTL). The note's +trace prints exactly these.
DELEG = {".": ("a.root-servers.net.", 518400), "test.": ("ns1.meridian.test.", 172800),
         "meridian.test.": ("ns1.meridian.test.", 172800)}
RECORDS = {("track.meridian.test.", "A"): ("203.0.113.20", 300)}      # held by meridian.test.
WAIT = 13                                                              # seconds between the note's two digs


def parents(name):
    labels = name.rstrip(".").split(".")
    return ["."] + [".".join(labels[i:]) + "." for i in range(len(labels) - 1, -1, -1)]


def walk(qname):
    """Ask the deepest zone known so far; each answer is a referral one level down, or the record."""
    steps, zone = [], "."
    while True:
        child = next((z for z in parents(qname) if z in DELEG and len(z) > len(zone)
                      and qname.endswith(z)), None)
        if child is None:
            rdata, ttl = RECORDS[(qname, "A")]
            steps.append((zone, "answer", f"A {rdata}", ttl))
            return steps
        steps.append((zone, "referral", f"{child} NS {DELEG[child][0]}", DELEG[child][1]))
        zone = child


STEPS = walk(QNAME)
TRACE = [(".", DELEG["."][1], "NS", DELEG["."][0])] + \
        [(s[2].split()[0], s[3], "NS", s[2].split()[-1]) for s in STEPS if s[1] == "referral"] + \
        [(QNAME, STEPS[-1][3], "A", STEPS[-1][2].split()[1])]
assert TRACE == [(".", 518400, "NS", "a.root-servers.net."), ("test.", 172800, "NS", "ns1.meridian.test."),
                 ("meridian.test.", 172800, "NS", "ns1.meridian.test."), (QNAME, 300, "A", "203.0.113.20")]
assert [s[0] for s in STEPS] == [".", "test.", "meridian.test."]      # three servers asked, two referrals
TTL0 = STEPS[-1][3]
TTL_LATER = TTL0 - WAIT
assert TTL_LATER == 287                                                # the note's second dig

# ---- geometry ------------------------------------------------------------------------
LANES = [("ws", "WS-014", "stub resolver", 72), ("dc", "DC01", "recursive resolver", 230),
         ("root", "root", "a.root-servers.net", 382), ("tld", "test.", "lab: served by ns1", 514),
         ("auth", "meridian.test.", "ns1.meridian.test", 648)]
LX = {k: x for k, _, _, x in LANES}
HY = 70                               # lane header top
Y0 = 138                              # first message
DY = 32

# messages: (phase, from, to, label, kind)
MSGS = [
    (1, "ws", "dc", "A? track.meridian.test", "q"),
    (2, "dc", "root", "A? track.meridian.test", "q"),
    (2, "root", "dc", f"referral · test. NS {DELEG['test.'][0].rstrip('.')}", "ref"),
    (3, "dc", "tld", "A? track.meridian.test", "q"),
    (3, "tld", "dc", f"referral · meridian.test. NS {DELEG['meridian.test.'][0].rstrip('.')}", "ref"),
    (4, "dc", "auth", "A? track.meridian.test", "q"),
    (4, "auth", "dc", f"answer · A 203.0.113.20 · TTL {TTL0} · aa", "ans"),
    (4, "dc", "ws", f"203.0.113.20 · TTL {TTL0}", "ans"),
]
Y_CACHE = Y0 + (len(MSGS) - 1) * DY + 22
Y_LATER = Y_CACHE + 76
LANE_END = Y_LATER + 2 * DY + 4

CSS = """
    .hd      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .lane    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 4; }
    .m-q     { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.25; }
    .m-qh    { fill: var(--c2r-text-soft, #C9CED6); }
    .m-r     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; stroke-dasharray: 5 3; }
    .m-rh    { fill: var(--c2r-muted, #9BA3AF); }
    .m-a     { stroke: $ACC; stroke-width: 1.75; }
    .m-ah    { fill: $ACC; }
    .h-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .h-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .l-q     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .l-r     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .l-a     { fill: $ACC; font-size: 10.5px; font-weight: 600;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .cache   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1.25; }
    .c-t     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .c-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .gap     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .quiet   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "DNS resolution: a cache miss walks the delegation tree, and a cache hit answers from memory"
DESC = ("WS-014 asks its recursive resolver, DC01 at 10.10.20.10, for track.meridian.test. DC01 has nothing cached, so "
        "it walks the tree. The root does not know the answer and refers it to the test. servers — in the lab, "
        "ns1.meridian.test. The test. zone refers it to meridian.test.'s server, ns1.meridian.test. That server owns "
        "the zone and answers authoritatively: A 203.0.113.20, TTL 300, with the aa flag. DC01 returns the address "
        "to WS-014 and keeps a copy. Thirteen seconds later WS-014 asks again: DC01 answers from its cache without "
        "asking anyone, and the TTL now reads 287 — a countdown on a remembered copy.")

T = 20.0
PH = [(0.4, 2.8), (2.8, 6.0), (6.0, 9.2), (9.2, 13.6), (13.6, 19.6)]


def arrow(d, y, a, b, kind):
    x0, x1 = LX[a], LX[b]
    s = 1 if x1 > x0 else -1
    cls, hcls = {"q": ("m-q", "m-qh"), "ref": ("m-r", "m-rh"), "ans": ("m-a", "m-ah")}[kind]
    d.add(f'<line class="{cls}" x1="{x0 + 4 * s}" y1="{y}" x2="{x1 - 9 * s}" y2="{y}"/>', 4)
    d.add(f'<path class="{hcls}" d="M{x1 - 3 * s} {y} l{-8 * s} -4 v8 z"/>', 4)


def label(d, y, a, b, text, kind):
    x = (LX[a] + LX[b]) / 2
    cls = {"q": "l-q", "ref": "l-r", "ans": "l-a"}[kind]
    d.add(f'<text class="{cls} mono" x="{x}" y="{y - 6}" text-anchor="middle">{esc(text)}</text>', 4)


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">Walking the hierarchy '
          '<tspan class="sub" dx="8">one cache miss, then one cache hit</tspan></text>')
    for key, name, sub, x in LANES:
        d.add(f'<g id="{d.p}l-{key}">')
        d.add(f'<rect class="hd hl" x="{x - 59.5}" y="{HY + .5}" width="119" height="40" rx="6"/>', 4)
        d.add(f'<text class="h-n" x="{x}" y="{HY + 18}" text-anchor="middle">{esc(name)}</text>', 4)
        d.add(f'<text class="h-a mono" x="{x}" y="{HY + 32}" text-anchor="middle">{esc(sub)}</text>', 4)
        d.add('</g>')
        d.add(f'<line class="lane" x1="{x}" y1="{HY + 42}" x2="{x}" y2="{LANE_END}"/>')
    for i, (ph, a, b, text, kind) in enumerate(MSGS):
        y = Y0 + i * DY
        if g_open(d, c("hold", ph)):
            arrow(d, y, a, b, kind)
            label(d, y, a, b, text, kind)
            d.add('</g>')
    # the cached copy
    if g_open(d, c("hold", 4)):
        x = LX["dc"]
        d.add(f'<rect class="cache" x="{x - 80.5}" y="{Y_CACHE + .5}" width="338" height="38" rx="5"/>', 4)
        d.add(f'<text class="c-a" x="{x - 70}" y="{Y_CACHE + 16}">DC01 keeps a copy</text>', 4)
        d.add(f'<text class="c-t mono" x="{x - 70}" y="{Y_CACHE + 31}">track.meridian.test A 203.0.113.20 · TTL {TTL0}↓</text>', 4)
        d.add('</g>')
    # thirteen seconds later
    if g_open(d, c("hold", 5)):
        yl = Y_LATER
        d.add(f'<text class="gap" x="40" y="{yl - 12}">{WAIT} seconds later</text>', 4)
        arrow(d, yl + 8, "ws", "dc", "q")
        label(d, yl + 8, "ws", "dc", "A? track.meridian.test", "q")
        arrow(d, yl + 8 + DY, "dc", "ws", "ans")
        label(d, yl + 8 + DY, "dc", "ws", f"203.0.113.20 · TTL {TTL_LATER}", "ans")
        d.add(f'<text class="quiet" x="{LX["root"] - 40}" y="{yl + 20}">root, test. and ns1: not asked</text>', 4)
        d.add(f'<text class="quiet" x="{LX["root"] - 40}" y="{yl + 36}">no aa flag · the TTL is counting down</text>', 4)
        d.add('</g>')
    ry = LANE_END + 34
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Referrals, not answers, until the last step. </tspan>'
          f'Only ns1 owns the record; every later</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">answer is DC01’s memory of it, trusted until TTL {TTL0} runs down to zero.</text>')
    return ry + 20


def animated():
    tl = Timeline("dw-a-", T, PH)
    d = Doc(SLUG, "dw-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("The question.", "WS-014 asks DC01; DC01's cache is empty."),
            2: ("The root.", "Not the answer: a referral to the test. servers."),
            3: ("test.", "Another referral: ask ns1.meridian.test."),
            4: ("The owner.", "ns1 answers with aa; DC01 passes it on and keeps a copy."),
            5: ("13 seconds later.", "Answered from memory: TTL 287, nobody else asked.")},
           '<tspan class="st-b">two referrals</tspan> and one answer · then a <tspan class="st-b">remembered</tspan> copy')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "ws": ("WS-014", "the stub resolver", [
        ("knows", "one resolver address", "DC01, from its lease", False),
        ("asks", "and waits", "it never walks the tree itself", False)]),
    "dc": ("DC01", "recursive resolver · 10.10.20.10", [
        ("does", "the walk", "three servers, two referrals", False),
        ("caches", "answers and referrals", "each for its TTL", True),
        ("so later", f"TTL {TTL_LATER}, no aa", "a copy, counting down", True)]),
    "root": ("Root", "a.root-servers.net", [
        ("knows", "only the TLDs", "never the final address", False),
        ("answers", "a referral", f"test. NS, TTL {DELEG['test.'][1]}", False)]),
    "tld": ("test.", "in the lab: ns1.meridian.test", [
        ("knows", "who serves meridian.test.", "delegation, one level down", False),
        ("lab note", "RFC 6761 reserves .test", "the lab runs its own root and test.", True)]),
    "auth": ("meridian.test.", "ns1.meridian.test · authoritative", [
        ("owns", "the zone", "states what it holds", False),
        ("answers", f"A 203.0.113.20, TTL {TTL0}", "full TTL every time", False),
        ("flag", "aa", "the only fact in the picture", True)]),
}


def interactive():
    p = "dw-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}l-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a server, or Tab to it, to see what it knows and what it answers.")
    drawer(d, ct, ch, CARDS, LX)
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="C", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Core Network Services/DNS Resolution & Records.md",
                 replaces="the Mermaid sequence diagram in \"Walking the Hierarchy\"",
                 emphasis="the single authoritative answer, and the cached copy counting down",
                 resting="the whole walk, the cached copy, and the second answer at TTL 287",
                 a11y={"animated": {"title_id": "dw-a-title", "desc_id": "dw-a-desc"},
                       "interactive": {"title_id": "dw-i-title", "desc_id": "dw-i-desc",
                                       "fields": "the five participants, keyboard focusable"}},
                 facts={"source": "the note's dig +trace and its two digs thirteen seconds apart; The Thread",
                        "lab": "RFC 6761 reserves .test; the lab runs its own root and test. zone",
                        "verified": ("The generator walks the lab delegations as data, asserts the four +trace lines, "
                                     "three servers asked and two referrals, and TTL 300 - 13 s = 287.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

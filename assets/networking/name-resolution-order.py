"""name-resolution-order — the ordered sources a host tries, and where an unresolved name goes next.

Used in Networking/Core Network Services/Local Name Resolution & Service Discovery.md
("Resolution Before DNS"). Writes, next to this file:
    name-resolution-order.svg              static (embedded in the note)
    name-resolution-order.interactive.svg  interactive (the website)
    name-resolution-order.yaml             sidecar

The chain drawn is the Windows one the note describes — the hosts file, DNS, and then
the broadcast fallbacks LLMNR and NetBIOS — and the generator reads that sentence from the
note itself, so the picture cannot drift from the text. (The Linux chain in the note's
nsswitch.conf line has no such fallback: there, a name DNS cannot answer simply fails.)
Three names from the note are run through it: one pinned in the hosts file, one held in
DNS, and the unqualified `fileserv` of the note's capture. The generator asserts which
source answers each, and that only the name DNS cannot answer reaches the two fallbacks,
which put the question to the whole segment: LLMNR to 224.0.0.252 port 5355 and NetBIOS
to the VLAN 10 broadcast address on port 137, as in the note's capture.

    python3 assets/networking/name-resolution-order.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "name-resolution-order"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Core Network Services/Local Name Resolution & Service Discovery.md"

NOTE_TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
assert "hosts file, DNS, and then broadcast fallbacks (LLMNR and NetBIOS)" in NOTE_TEXT   # the chain drawn
assert "224.0.0.252.5355" in NOTE_TEXT and "10.10.10.255.137" in NOTE_TEXT                # the capture's targets

ORDER = ["hosts", "dns", "llmnr", "nbns"]
HOSTS_FILE = {"track.meridian.test": "203.0.113.20"}             # the note's hosts-file entry
DNS_ZONE = {"app01.meridian.test": "10.10.20.30", "track.meridian.test": "203.0.113.20"}
SEARCH = "meridian.test"                                         # the search suffix tried for bare names

# The three names the picture follows.
NAMES = [
    ("track", "track.meridian.test", "pinned in the hosts file"),
    ("app01", "app01.meridian.test", "held in DNS"),
    ("fileserv", "fileserv", "a name DNS does not hold"),
]

SRC_META = {
    "hosts": ("hosts file", "static, local"),
    "dns": ("DNS", "10.10.20.10:53"),
    "llmnr": ("LLMNR", "224.0.0.252:5355"),
    "nbns": ("NetBIOS", "10.10.10.255:137"),
}


def try_source(src, name):
    """An address, or None. The fallbacks never 'answer' here: they ask the segment."""
    if src == "hosts":
        return HOSTS_FILE.get(name)
    if src == "dns":
        return DNS_ZONE.get(name) or DNS_ZONE.get(f"{name}.{SEARCH}")
    return None


def resolve(name):
    """Walk the order; return (winning source or None, address or None, steps)."""
    steps = []
    for src in ORDER:
        if src in ("llmnr", "nbns"):
            steps.append((src, "ask"))
            continue
        r = try_source(src, name)
        if r:
            steps.append((src, "hit"))
            return src, r, steps
        steps.append((src, "miss"))
    return None, None, steps


RESOLVED = {k: resolve(fq) for k, fq, _ in NAMES}
assert RESOLVED["track"][:2] == ("hosts", "203.0.113.20")
assert RESOLVED["app01"][:2] == ("dns", "10.10.20.30")
assert RESOLVED["fileserv"][0] is None
ASKED_SEGMENT = [k for k, (_, _, st) in RESOLVED.items() if any(o == "ask" for _, o in st)]
assert ASKED_SEGMENT == ["fileserv"]                             # only the name DNS cannot answer reaches the segment

# ---- geometry ------------------------------------------------------------------------
NX0, NX1 = 40, 190                   # name column
COLX = [256, 380, 504, 628]          # the four sources
CW = 104
TOP = 122
RH = 58

CSS = """
    .name    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .hit     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.5; }
    .miss    { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .seg     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 4; }
    .fb      { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1.25; }
    .flow    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; }
    .flow-h  { fill: var(--c2r-muted, #9BA3AF); }
    .flow-a  { stroke: $ACC; stroke-width: 1.5; }
    .flow-ah { fill: $ACC; }
    .col-h   { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .col-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .n-n     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .n-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .v-hit   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .v-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .fb-t    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .fb-q    { fill: var(--c2r-text-soft, #C9CED6); font-size: 9.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Name resolution order: which source answers, and where an unresolved name goes"
DESC = ("A Windows host resolves a name through the hosts file, then DNS, then two fallbacks that ask the whole local "
        "segment: LLMNR, multicast to 224.0.0.252 port 5355, and NetBIOS name service, broadcast to 10.10.10.255 port "
        "137. track.meridian.test is pinned in the hosts file, which answers 203.0.113.20; DNS is never asked. "
        "app01.meridian.test is not in the hosts file, and DNS answers 10.10.20.30. fileserv is in neither: the hosts "
        "file misses and DNS returns no such name, so the host asks the segment, over LLMNR and over NetBIOS — the "
        "point at which any host on the wire, not a configured server, may supply the answer.")


def cell(d, cx, y, kind, top, sub):
    cls = {"hit": "hit", "miss": "miss", "ask": "fb"}[kind]
    d.add(f'<rect class="{cls}" x="{cx - CW / 2 + .5}" y="{y + .5}" width="{CW - 1}" height="40" rx="5"/>', 4)
    tcls = {"hit": "v-hit mono", "miss": "v-q mono", "ask": "fb-t"}[kind]
    d.add(f'<text class="{tcls}" x="{cx}" y="{y + 18}" text-anchor="middle">{esc(top)}</text>', 4)
    d.add(f'<text class="{"fb-q" if kind == "ask" else "v-q"}" x="{cx}" y="{y + 32}" text-anchor="middle">{esc(sub)}</text>', 4)


def arrow(d, x0, x1, y, acc):
    d.add(f'<line class="{"flow-a" if acc else "flow"}" x1="{x0}" y1="{y}" x2="{x1 - 6}" y2="{y}"/>', 4)
    d.add(f'<path class="{"flow-ah" if acc else "flow-h"}" d="M{x1} {y} l-7 -4 v8 z"/>', 4)


def drawing(d):
    d.add('<text class="title" x="40" y="42">Where a name goes '
          '<tspan class="sub" dx="8">hosts file → DNS → the segment, on a Windows host</tspan></text>')
    for i, src in enumerate(ORDER):
        name, sub = SRC_META[src]
        d.add(f'<text class="col-h" x="{COLX[i]}" y="{TOP - 26}" text-anchor="middle">{i + 1}. {esc(name)}</text>')
        d.add(f'<text class="col-q mono" x="{COLX[i]}" y="{TOP - 13}" text-anchor="middle">{esc(sub)}</text>')
    sx = (COLX[1] + COLX[2]) / 2
    y_end = TOP + len(NAMES) * RH
    d.add(f'<line class="seg" x1="{sx}" y1="{TOP - 44}" x2="{sx}" y2="{y_end - 14}"/>')
    d.text(sx + 8, TOP - 48, "asks the whole segment →", "fb-t")
    d.text(sx - 8, TOP - 48, "← asks a configured source", "v-q", "end")
    for r, (key, fq, why) in enumerate(NAMES):
        y = TOP + r * RH
        src_win, addr, steps = RESOLVED[key]
        d.add(f'<g id="{d.p}row-{key}">')
        d.add(f'<rect class="name hl" x="{NX0 + .5}" y="{y + .5}" width="{NX1 - NX0 - 1}" height="40" rx="6"/>', 4)
        d.add(f'<text class="n-n mono" x="{NX0 + 10}" y="{y + 18}">{esc(fq)}</text>', 4)
        d.add(f'<text class="n-q" x="{NX0 + 10}" y="{y + 32}">{esc(why)}</text>', 4)
        prev_x = NX1
        for i, (src, outcome) in enumerate(steps):
            cx = COLX[i]
            acc = outcome in ("hit", "ask")
            arrow(d, prev_x, cx - CW / 2, y + 20, acc)
            top, sub = {"hit": (addr, "answers"),
                        "miss": ("miss", "not here" if src == "hosts" else "no such name"),
                        "ask": ("who is fileserv?", "multicast" if src == "llmnr" else "broadcast")}[outcome]
            cell(d, cx, y, outcome, top, sub)
            prev_x = cx + CW / 2
        d.add('</g>')
    ry = y_end + 26
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The first source with the name wins. </tspan>'
          f'Only a name DNS cannot answer is put to the segment —</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">where no server is in charge, and any host on the wire may reply.</text>')
    return ry + 20


CARDS = {
    "track": ("track.meridian.test", "answered by the hosts file", [
        ("source 1", "hosts file", "203.0.113.20", True),
        ("wins over", "DNS", "the file is read first", False),
        ("so", "a silent override", "one edit reroutes a name", True)]),
    "app01": ("app01.meridian.test", "answered by DNS", [
        ("source 1", "hosts file", "not listed", False),
        ("source 2", "DNS", "10.10.20.30", True),
        ("fallbacks", "never used", "the segment is not asked", False)]),
    "fileserv": ("fileserv", "no configured source has it", [
        ("hosts, DNS", "miss", "not listed, no such name", False),
        ("then", "LLMNR and NetBIOS", "the question goes to the segment", True),
        ("so", "anyone may answer", "no server, no authentication", True),
        ("the cure", "resolve it in DNS", "a real record, or no lookup at all", False)]),
}


def static():
    d = Doc(SLUG, "nro-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "nro-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}row-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a name, or Tab to it, to see which source answers it.")
    drawer(d, ct, ch, CARDS, {k: 110 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Core Network Services/Local Name Resolution & Service Discovery.md",
                 emphasis="the source that answers each name, and the one name put to the segment",
                 resting="the whole table (static asset)",
                 a11y={"static": {"title_id": "nro-s-title", "desc_id": "nro-s-desc"},
                       "interactive": {"title_id": "nro-i-title", "desc_id": "nro-i-desc",
                                       "fields": "the three names, keyboard focusable"}},
                 facts={"source": "the note's Windows resolution chain, hosts-file entry, capture and example names; The Thread",
                        "order": "hosts file, DNS, LLMNR (224.0.0.252:5355), NetBIOS name service (10.10.10.255:137)",
                        "linux": "the note's nsswitch.conf chain has no segment fallback: an unresolved name just fails",
                        "verified": ("The generator reads the chain from the note, resolves each name source by source, "
                                     "and asserts the hosts file answers track, DNS answers app01, and only fileserv "
                                     "reaches the fallbacks that ask the segment.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

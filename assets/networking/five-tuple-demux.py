#!/usr/bin/env python3
"""five-tuple-demux — one listening port, three conversations, told apart by five values.

Used in Networking/Transport Layer & Sockets/Ports & Sockets.md ("The Socket and the
Five-Tuple"), where it replaces the Mermaid flowchart. Writes, next to this file:
    five-tuple-demux.svg              static (embedded in the note)
    five-tuple-demux.interactive.svg  interactive (the website)
    five-tuple-demux.yaml             sidecar

The note's three clients reach edge.meridian.test (203.0.113.10) on port 443.
The generator keys each connection on its five-tuple exactly as the kernel's
lookup does, asserts that the three tuples are distinct while the destination
half is identical, and finds — rather than places — the fields in which each
client differs from client A. It asserts the note's claim: A and B differ in
one value only, the ephemeral source port.

    python3 assets/networking/five-tuple-demux.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "five-tuple-demux"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

SERVER = ("203.0.113.10", 443)                                   # edge.meridian.test (The Thread)
CLIENTS = [("a", "Client A", "192.0.2.10", 52418),               # the note's Mermaid clients
           ("b", "Client B", "192.0.2.10", 52419),
           ("c", "Client C", "192.0.2.40", 41003)]
COLS = ("proto", "src IP", "src port", "dst IP", "dst port")


def tuple5(ip, port):
    return ("tcp", ip, port, SERVER[0], SERVER[1])


TUP = {k: tuple5(ip, pt) for k, _, ip, pt in CLIENTS}
SOCKETS = {t: i + 1 for i, t in enumerate(TUP.values())}         # the kernel's table: one entry per tuple
assert len(SOCKETS) == 3                                          # three distinct keys -> three connections
assert len({t[3:] for t in TUP.values()}) == 1                    # identical destination half: one port
DIFF = {k: [COLS[i] for i in range(5) if TUP[k][i] != TUP["a"][i]] for k in TUP}
assert DIFF["b"] == ["src port"]                                  # the note: same machine, same server, same port
assert DIFF["c"] == ["src IP", "src port"]
assert all(32768 <= t[2] <= 65535 for t in TUP.values())   # ephemeral: IANA 49152+, Linux's default from 32768

# ---- geometry ------------------------------------------------------------------------
CX = {"proto": 142, "src IP": 226, "src port": 318, "dst IP": 420, "dst port": 506}
NX = 54                              # row name
SX = 626                             # socket column centre
TOP = 132
RH = 46
ROWS = [("listen", "Listener", None, None)] + CLIENTS

CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-l   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .dcell   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1; }
    .sock    { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .sock-l  { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .arr     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; }
    .arr-h   { fill: var(--c2r-muted, #9BA3AF); }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .col-ha  { fill: $ACC; font-size: 11px; font-weight: 600; }
    .n       { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .v       { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .v-d     { fill: $ACC; font-size: 12px; font-weight: 600; }
    .v-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .s-t     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .s-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .brace   { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The five-tuple: one listening port, three connections the kernel keeps apart"
DESC = ("edge.meridian.test listens on 203.0.113.10 port 443. Three clients connect to it, and the kernel keys each "
        "connection on five values: protocol, source IP, source port, destination IP and destination port. The "
        "destination half is identical in every row: tcp to 203.0.113.10 port 443. Client A is 192.0.2.10 port "
        "52418; client B is the same machine, 192.0.2.10, on port 52419 — it differs from A only in the source port; "
        "client C is 192.0.2.40 port 41003, differing in source IP and source port. Three distinct five-tuples, so "
        "three independent established sockets behind one listening socket.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Three conversations, one port '
          '<tspan class="sub" dx="8">the kernel keys each connection on all five values</tspan></text>')
    y_end = TOP + len(ROWS) * RH
    # the identical destination half
    x0, x1 = CX["dst IP"] - 60, CX["dst port"] + 30
    d.add(f'<path class="brace" d="M{x0 + 4} {TOP - 36} V{TOP - 30} H{x1 - 4} V{TOP - 36}"/>')
    d.text((x0 + x1) / 2, TOP - 42, "identical in every row", "col-h", "middle")
    for c in COLS:
        d.text(CX[c], TOP - 14, c, "col-h", "middle")
    d.text(SX, TOP - 14, "socket", "col-ha", "middle")
    for r, (key, name, ip, pt) in enumerate(ROWS):
        y = TOP + r * RH
        gid = f"{d.p}row-{key}"
        d.add(f'<g id="{gid}">')
        cls = "row-l" if key == "listen" else "row"
        d.add(f'<rect class="{cls} hl" x="40.5" y="{y - 3.5}" width="{CX["dst port"] + 34 - 40}" height="{RH - 9}" rx="6"/>', 4)
        if key == "listen":
            vals = ("tcp", "*", "*", SERVER[0], str(SERVER[1]))
            diffs = []
        else:
            vals = tuple(str(v) for v in TUP[key])
            diffs = DIFF[key]
        d.add(f'<text class="n" x="{NX}" y="{y + 19}">{esc(name)}</text>', 4)
        for c, v in zip(COLS, vals):
            if c in diffs:
                w = 92 if c == "src IP" else 58
                d.add(f'<rect class="dcell" x="{CX[c] - w / 2:.1f}" y="{y + 3.5}" width="{w}" height="22" rx="3"/>', 4)
            vcls = "v-d" if c in diffs else ("v-q" if v == "*" else "v")
            d.add(f'<text class="{vcls} mono" x="{CX[c]}" y="{y + 19}" text-anchor="middle">{esc(v)}</text>', 4)
        # arrow into the socket
        ax0, ax1 = CX["dst port"] + 38, SX - 58
        d.add(f'<line class="arr" x1="{ax0}" y1="{y + 15}" x2="{ax1 - 6}" y2="{y + 15}"/>', 4)
        d.add(f'<path class="arr-h" d="M{ax1} {y + 15} l-7 -4 v8 z"/>', 4)
        sc = "sock-l" if key == "listen" else "sock"
        d.add(f'<rect class="{sc}" x="{SX - 56.5}" y="{y + .5}" width="113" height="{RH - 15}" rx="5"/>', 4)
        if key == "listen":
            d.add(f'<text class="s-q mono" x="{SX}" y="{y + 20}" text-anchor="middle">LISTEN</text>', 4)
        else:
            d.add(f'<text class="s-t mono" x="{SX}" y="{y + 20}" text-anchor="middle">ESTAB #{SOCKETS[TUP[key]]}</text>', 4)
        d.add('</g>')
    ry = y_end + 30
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A and B differ in one number: the source port. </tspan>'
          f'Same machine, same server, same</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">port — and still two separate connections, because the key is the whole tuple.</text>')
    return ry + 20


CARDS = {
    "listen": ("Listening socket", "203.0.113.10:443", [
        ("bound to", "an address and a port", "no peer yet", False),
        ("accepts", "every new connection", "each becomes its own socket", True)]),
    "a": ("Client A", "192.0.2.10:52418", [
        ("source port", "52418", "ephemeral, chosen by its kernel", False),
        ("socket", "ESTAB #1", "keyed on all five values", False)]),
    "b": ("Client B", "192.0.2.10:52419", [
        ("differs from A", "source port only", "same IP, same server, same port", True),
        ("socket", "ESTAB #2", "a separate conversation", False),
        ("limit", "the ephemeral range", "run out and new connections fail", True)]),
    "c": ("Client C", "192.0.2.40:41003", [
        ("differs from A", "source IP and port", "another machine", False),
        ("socket", "ESTAB #3", "the kernel never confuses them", False)]),
}


def static():
    d = Doc(SLUG, "ftd-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "ftd-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}row-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a row, or Tab to it, to see what sets it apart.")
    drawer(d, ct, ch, CARDS, {k: SX for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Transport Layer & Sockets/Ports & Sockets.md",
                 replaces="the Mermaid flowchart in \"The Socket and the Five-Tuple\"",
                 emphasis="the cells in which each client differs from client A",
                 resting="the whole table (static asset)",
                 a11y={"static": {"title_id": "ftd-s-title", "desc_id": "ftd-s-desc"},
                       "interactive": {"title_id": "ftd-i-title", "desc_id": "ftd-i-desc",
                                       "fields": "the listener and the three client rows, keyboard focusable"}},
                 facts={"source": "the note's three clients and edge.meridian.test 203.0.113.10:443 (The Thread)",
                        "rule": "a connection is identified by (protocol, source IP, source port, destination IP, destination port)",
                        "verified": ("The generator keys the connections on their five-tuples, asserts three distinct "
                                     "keys with an identical destination half, and computes that B differs from A only "
                                     "in the source port and C in source IP and port.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""xff-chain — how X-Forwarded-For grows across a proxy, and which entry the application may believe.

Used in Networking/Web & Application Protocols/Web Architecture & Proxies.md ("The Identity
Problem"). Writes, next to this file:
    xff-chain.svg              static (embedded in the note)
    xff-chain.interactive.svg  interactive (the website)
    xff-chain.yaml             sidecar

The path is The Thread's: a client at 192.0.2.10 reaches track.meridian.test through
edge (203.0.113.10), which forwards to APP01. The client's request already carries
X-Forwarded-For: 10.10.10.1 — the note's own example of a value the client wrote.
edge appends the address it received the request from, as every proxy does. The
generator reads the header two ways: the leftmost entry, which is what the note's
misconfigured application reported, and the correct rule — start from the connecting
peer, walk from the right, skip every proxy you operate, and stop at the first
address that is not yours. It asserts both answers, the note's output, and that a
proxy which overwrites instead of appending makes the two readings agree.

    python3 assets/networking/xff-chain.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "xff-chain"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Web & Application Protocols/Web Architecture & Proxies.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

CLIENT, EDGE, APP = "192.0.2.10", "203.0.113.10", "10.10.20.30"
CLIENT_WROTE = "10.10.10.1"                                    # the note's example header value
TRUSTED = {EDGE}                                               # the proxies this application operates
assert f"X-Forwarded-For: {CLIENT_WROTE}" in TEXT and '"client_ip":"10.10.10.1"' in TEXT


def entries(xff):
    return [a.strip() for a in xff.split(",") if a.strip()]


def append(xff, received_from):
    """A proxy on the way through appends the address it received the request from."""
    return ", ".join(entries(xff) + [received_from])


def leftmost(xff):
    return entries(xff)[0]


def walk_from_right(peer, xff, trusted):
    """Start at the connecting peer; while the address is one of ours, step one entry left."""
    chain = entries(xff) + [peer]
    for addr in reversed(chain):
        if addr not in trusted:
            return addr
    return chain[0]


SENT = CLIENT_WROTE                                            # as the client sent it
AT_APP = append(SENT, CLIENT)                                  # after edge appends what it saw
PEER = EDGE                                                    # APP01's TCP peer is edge
assert AT_APP == f"{CLIENT_WROTE}, {CLIENT}"
WRONG = leftmost(AT_APP)
RIGHT = walk_from_right(PEER, AT_APP, TRUSTED)
assert WRONG == CLIENT_WROTE                                   # the note's misconfigured {"client_ip":"10.10.10.1"}
assert RIGHT == CLIENT                                         # the address edge actually saw
OVERWRITTEN = CLIENT                                           # edge overwrites untrusted inbound values instead
assert leftmost(OVERWRITTEN) == walk_from_right(PEER, OVERWRITTEN, TRUSTED) == CLIENT

# ---- geometry ------------------------------------------------------------------------
NXC = [130, 360, 590]                 # client, edge, APP01
NW, NY0, NY1 = 150, 84, 132
HY = 170                              # header rows (first row baseline)
CELL_W = 120
WY = 290                              # the walk

CSS = """
    .dev     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .dev-t   { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .link    { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.5; }
    .link-h  { fill: var(--c2r-text-soft, #C9CED6); }
    .n-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .n-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .h-l     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .h-v     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .h-k     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell-c  { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .cell-t  { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.5; }
    .c-v     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .c-va    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .c-vq    { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .c-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .walk    { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .walk-h  { fill: $ACC; }
    .vd      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .vd-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "X-Forwarded-For: how the header grows across a proxy, and which entry to believe"
DESC = (f"A client at {CLIENT} reaches track.meridian.test through edge, {EDGE}, which forwards to APP01. The request "
        f"arrives already carrying X-Forwarded-For: {CLIENT_WROTE}, a value the client wrote itself. edge appends the "
        f"address it received the request from, so APP01 sees X-Forwarded-For: {AT_APP}, over a connection whose peer "
        f"is edge. Read from the left, the header names {WRONG} — whatever the client typed. Read correctly, starting "
        f"at the connecting peer and walking right to left past every proxy the application operates, the first "
        f"address that is not ours is {RIGHT}: the one edge actually saw. A proxy that overwrites the header instead of "
        f"appending to it makes both readings agree.")


def device(d, i, key, name, sub, trusted=False):
    x = NXC[i]
    d.add(f'<g id="{d.p}n-{key}">')
    d.add(f'<rect class="{"dev-t" if trusted else "dev"} hl" x="{x - NW / 2 + .5}" y="{NY0 + .5}" '
          f'width="{NW - 1}" height="{NY1 - NY0 - 1}" rx="6"/>', 4)
    d.add(f'<text class="n-n" x="{x}" y="{NY0 + 21}" text-anchor="middle">{esc(name)}</text>', 4)
    d.add(f'<text class="n-q mono" x="{x}" y="{NY0 + 37}" text-anchor="middle">{esc(sub)}</text>', 4)
    d.add('</g>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">Whose address is it? '
          '<tspan class="sub" dx="8">the header grows at each proxy; the client writes the left end</tspan></text>')
    device(d, 0, "client", "client", CLIENT)
    device(d, 1, "edge", "edge · a proxy we run", EDGE, trusted=True)
    device(d, 2, "app", "APP01", APP)
    ym = (NY0 + NY1) / 2
    for i in (0, 1):
        x0, x1 = NXC[i] + NW / 2, NXC[i + 1] - NW / 2
        d.add(f'<line class="link" x1="{x0 + 2}" y1="{ym}" x2="{x1 - 8}" y2="{ym}"/>')
        d.add(f'<path class="link-h" d="M{x1 - 1} {ym} l-8 -4.5 v9 z"/>')
    # the header as it travels
    rows = [("leaves the client", SENT, ""), ("leaves edge", AT_APP, f"edge appended {CLIENT}, the address it received the request from")]
    for r, (lab, val, note) in enumerate(rows):
        y = HY + r * 26
        d.text(56, y, lab, "h-l")
        d.add(f'<text class="h-k mono" x="176" y="{y}">X-Forwarded-For: <tspan class="h-v">{esc(val)}</tspan></text>')
    d.text(176, HY + 48, f"edge appended {CLIENT}: the address it received the request from", "h-l")
    # what APP01 reads: the entries, then the connecting peer
    d.text(40, WY - 44, "what APP01 has to read", "h-l")
    cells = [(CLIENT_WROTE, "written by the client", "cell-c", "c-vq"),
             (CLIENT, "appended by edge", "cell-a", "c-va"),
             (EDGE, "the TCP peer · ours", "cell-t", "c-v")]
    cx0 = 132
    xs = []
    for j, (v, q, cls, vcls) in enumerate(cells):
        x = cx0 + j * (CELL_W + 44)
        xs.append(x)
        key = ["forged", "real", "peer"][j]
        d.add(f'<g id="{d.p}c-{key}">')
        d.add(f'<rect class="{cls} hl" x="{x - CELL_W / 2 + .5}" y="{WY - 22.5}" width="{CELL_W - 1}" height="34" rx="5"/>', 4)
        d.add(f'<text class="{vcls} mono" x="{x}" y="{WY - 1}" text-anchor="middle">{esc(v)}</text>', 4)
        d.add(f'<text class="c-q" x="{x}" y="{WY + 28}" text-anchor="middle">{esc(q)}</text>', 4)
        d.add('</g>')
    d.text(xs[2] + CELL_W / 2 + 12, WY - 1, "← start here", "vd-a")
    # the walk: from the peer, leftwards, one step, stop
    wy = WY + 46
    d.add(f'<path class="walk" d="M{xs[2]} {wy} H{xs[1] + 8}"/>')
    d.add(f'<path class="walk-h" d="M{xs[1] + 1} {wy} l8 -4.5 v9 z"/>')
    d.text((xs[1] + xs[2]) / 2, wy + 16, "ours: step left", "c-q", "middle")
    d.text(xs[1], wy + 16, "not ours: stop", "vd-a", "middle")
    # verdicts
    vy = wy + 54
    d.add(f'<text class="vd" x="40" y="{vy}"><tspan class="vd-a">Walk from the right: {RIGHT}.</tspan> '
          f'The furthest address a proxy you run can vouch for.</text>')
    d.add(f'<text class="vd" x="40" y="{vy + 20}">Read from the left: {WRONG}, whatever the client typed.</text>')
    d.add(f'<text class="vd" x="40" y="{vy + 40}">Or have edge overwrite the header instead of appending, and both readings agree.</text>')
    ry = vy + 74
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The client writes the left; your proxies write the right. </tspan>'
          f'Trust only what</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">a proxy you operate added, counting in from the connection you can actually see.</text>')
    return ry + 20


CARDS = {
    "forged": ("10.10.10.1", "written by the client", [
        ("arrived", "in the first request", "before any proxy touched it", False),
        ("leftmost", "yes", "what a naive app reports", True),
        ("vouched for", "by nobody", "a header is client input", True)]),
    "real": ("192.0.2.10", "appended by edge", [
        ("source", "edge's own TCP peer", "the address it really saw", True),
        ("trusted", "because edge is ours", "and the app's peer is edge", False),
        ("so", "the client address", "the answer the walk stops at", True)]),
    "peer": ("203.0.113.10", "the connecting peer", [
        ("from", "APP01's socket", "not from any header", False),
        ("is", "edge, a proxy we run", "so the walk steps past it", True),
        ("if not ours", "stop here", "and ignore the header entirely", False)]),
}


def static():
    d = Doc(SLUG, "xff-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "xff-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}c-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover an entry, or Tab to it, to see who wrote it and whether to trust it.")
    drawer(d, ct, ch, CARDS, {"forged": 132, "real": 132 + CELL_W + 44, "peer": 132 + 2 * (CELL_W + 44)})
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
                 emphasis="the entry edge appended, where the right-to-left walk stops",
                 resting="the whole chain, the header at each hop, and the walk (static asset)",
                 a11y={"static": {"title_id": "xff-s-title", "desc_id": "xff-s-desc"},
                       "interactive": {"title_id": "xff-i-title", "desc_id": "xff-i-desc",
                                       "fields": "the three addresses APP01 reads, keyboard focusable"}},
                 facts={"source": "the note's X-Forwarded-For example and edge / APP01 from The Thread",
                        "rule": "each proxy appends the address it received the request from; walk from the right",
                        "verified": ("The generator builds the header hop by hop, reads it leftmost and by the "
                                     "right-to-left walk, asserts 10.10.10.1 and 192.0.2.10, and that overwriting "
                                     "makes the two readings agree.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

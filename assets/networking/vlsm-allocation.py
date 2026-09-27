#!/usr/bin/env python3
"""vlsm-allocation — carving 10.10.40.0/22 largest-first, drawn to scale.

Used in Networking/Addressing & Subnetting/VLSM & Route Summarization.md
("Worked Allocation"). Writes, next to this file:
    vlsm-allocation.svg              animated (embedded in the note)
    vlsm-allocation.interactive.svg  interactive (the website)
    vlsm-allocation.yaml             sidecar

The allocation is computed, not drawn: each requirement gets the smallest
prefix that holds it (hosts + network + broadcast), taken largest-first from
the next aligned address. The generator asserts the note's ranges — /23, /25,
/27, /30 at 10.10.40.0, .42.0, .42.128, .42.160 — and its 348 free addresses,
then draws the /22 to scale with a zoom on 10.10.42.0/24, where the three
small blocks are too narrow to read at the parent's scale.

    python3 assets/networking/vlsm-allocation.py
"""
import ipaddress
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "vlsm-allocation"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

PARENT = ipaddress.ip_network("10.10.40.0/22")
NEEDS = [("staff", "Staff", 500), ("servers", "Servers", 100), ("mgmt", "Management", 25), ("p2p", "P2P link", 2)]


def allocate(parent, needs):
    """Largest first: smallest prefix that fits, placed at the next aligned address."""
    out, cursor = [], int(parent.network_address)
    for key, name, hosts in sorted(needs, key=lambda n: -n[2]):
        size = 2 ** math.ceil(math.log2(hosts + 2))
        cursor = (cursor + size - 1) // size * size          # align to the block's own size
        net = ipaddress.ip_network((cursor, 32 - int(math.log2(size))))
        assert net.subnet_of(parent)
        out.append((key, name, hosts, net))
        cursor += size
    return out, cursor


ALLOC, CURSOR = allocate(PARENT, NEEDS)
FREE = int(PARENT.broadcast_address) + 1 - CURSOR
assert [str(n) for *_, n in ALLOC] == ["10.10.40.0/23", "10.10.42.0/25", "10.10.42.128/27", "10.10.42.160/30"]
assert FREE == 348 and str(ipaddress.ip_address(CURSOR)) == "10.10.42.164"
BASE = int(PARENT.network_address)
ZOOM = ipaddress.ip_network("10.10.42.0/24")

# ---- geometry ------------------------------------------------------------------------
X0, X1 = 40, 680
MAIN_Y, BAR_H = 112, 40
ZOOM_Y = 262
S_MAIN = (X1 - X0) / PARENT.num_addresses
S_ZOOM = (X1 - X0) / ZOOM.num_addresses


def mx(addr):
    return X0 + (addr - BASE) * S_MAIN


def zx(addr):
    return X0 + (addr - int(ZOOM.network_address)) * S_ZOOM


CSS = """
    .blk     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .blk-n   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .free    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .frame   { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .zoomln  { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.6; stroke-width: 1; stroke-dasharray: 2 3; fill: none; }
    .b-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .b-q     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .b-f     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .ed      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ed-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .cap     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "VLSM, largest first: 10.10.40.0/22 carved into /23, /25, /27 and /30, to scale"
DESC = ("The parent block 10.10.40.0/22, 1,024 addresses, drawn to scale, with a zoom on 10.10.42.0/24. Staff, 500 "
        "hosts, takes 10.10.40.0/23, the first 512 addresses. Servers, 100 hosts, takes 10.10.42.0/25, 128. "
        "Management, 25 hosts, takes 10.10.42.128/27, 32. The point-to-point link, 2 hosts, takes 10.10.42.160/30, 4. "
        "Each block starts on a multiple of its own size. The remaining 348 addresses, 10.10.42.164 to 10.10.43.255, "
        "stay contiguous and free for growth.")

T = 15.0
PH = [(0.4, 3.0), (3.0, 5.6), (5.6, 8.2), (8.2, 10.8), (10.8, 14.6)]


def block(d, key, x0, x1, y, h, cls, label, sub, tl_k):
    d.add(f'<rect class="{cls} hl" x="{x0 + .5:.2f}" y="{y + .5}" width="{max(x1 - x0 - 1, 1):.2f}" height="{h - 1}" rx="3"/>')
    w = x1 - x0
    if w >= len(label) * 7 + 10:
        d.add(f'<text class="b-n" x="{(x0 + x1) / 2:.1f}" y="{y + h / 2 - 1}" text-anchor="middle">{esc(label)}</text>')
        if sub and w >= len(sub) * 6.4 + 8:
            d.add(f'<text class="b-q mono" x="{(x0 + x1) / 2:.1f}" y="{y + h / 2 + 13}" text-anchor="middle">{esc(sub)}</text>')


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">VLSM, largest first '
          '<tspan class="sub" dx="8">one /22, four needs, every block aligned to its own size</tspan></text>')
    d.text(X0, MAIN_Y - 12, f"{PARENT} · {PARENT.num_addresses:,} addresses · to scale", "cap")
    d.add(f'<rect class="frame" x="{X0 + .5}" y="{MAIN_Y + .5}" width="{X1 - X0 - 1}" height="{BAR_H - 1}" rx="3"/>')
    d.text(X0 + ZOOM.num_addresses * 0, ZOOM_Y - 12, f"zoom: {ZOOM} · {ZOOM.num_addresses} addresses", "cap")
    d.add(f'<rect class="frame" x="{X0 + .5}" y="{ZOOM_Y + .5}" width="{X1 - X0 - 1}" height="{BAR_H - 1}" rx="3"/>')
    zs, ze = int(ZOOM.network_address), int(ZOOM.broadcast_address) + 1
    d.add(f'<path class="zoomln" d="M{mx(zs):.1f} {MAIN_Y + BAR_H + 24} L{X0} {ZOOM_Y - 26} M{mx(ze):.1f} {MAIN_Y + BAR_H + 24} L{X1} {ZOOM_Y - 26}"/>')
    # boundary labels, main bar
    for a in (BASE, BASE + 512, BASE + 768, BASE + 1024):
        lab = str(ipaddress.ip_address(a)) if a < BASE + 1024 else "10.10.44.0"
        anchor = "start" if a == BASE else ("end" if a == BASE + 1024 else "middle")
        d.text(mx(a), MAIN_Y + BAR_H + 16, lab, "ed mono", anchor)
    for n, (key, name, hosts, net) in enumerate(ALLOC, start=1):
        a0, a1 = int(net.network_address), int(net.broadcast_address) + 1
        if not g_open(d, c("hold", n)):
            continue
        d.add(f'<g id="{d.p}blk-{key}">', 4)
        block(d, key, mx(a0), mx(a1), MAIN_Y, BAR_H, "blk-n", name, f"/{net.prefixlen} · {net.num_addresses}", None)
        if net.subnet_of(ZOOM):
            block(d, key, zx(a0), zx(a1), ZOOM_Y, BAR_H, "blk-n",
                  {"Management": "Mgmt"}.get(name, name) if zx(a1) - zx(a0) < 90 else name,
                  f"/{net.prefixlen} · {net.num_addresses}", None)
            if key != "servers":
                d.add(f'<text class="ed-a mono" x="{zx(a0):.1f}" y="{ZOOM_Y + BAR_H + 16}" text-anchor="middle">'
                      f'.{a0 - zs}</text>', 6)
        d.add('</g>', 4)
        d.add('</g>', 2)
    # the free remainder
    if g_open(d, c("hold", 5)):
        d.add(f'<g id="{d.p}blk-free">', 4)
        d.add(f'<rect class="free hl" x="{mx(CURSOR) + .5:.1f}" y="{MAIN_Y + .5}" width="{mx(BASE + 1024) - mx(CURSOR) - 1:.1f}" '
              f'height="{BAR_H - 1}" rx="3"/>', 6)
        d.add(f'<text class="b-f" x="{(mx(CURSOR) + X1) / 2:.1f}" y="{MAIN_Y + BAR_H / 2 + 4}" text-anchor="middle">'
              f'free · {FREE}</text>', 6)
        d.add(f'<rect class="free" x="{zx(CURSOR) + .5:.1f}" y="{ZOOM_Y + .5}" width="{X1 - zx(CURSOR) - 1:.1f}" '
              f'height="{BAR_H - 1}" rx="3"/>', 6)
        d.add(f'<text class="b-f" x="{(zx(CURSOR) + X1) / 2:.1f}" y="{ZOOM_Y + BAR_H / 2 + 4}" text-anchor="middle">'
              f'free → continues through 10.10.43.255</text>', 6)
        d.add('</g>', 4)
        d.add('</g>', 2)
    for a in (zs, ze):
        d.text(zx(a), ZOOM_Y + BAR_H + 16, "." + str(a - zs) if a < ze else ".255", "ed mono",
               "start" if a == zs else "end")
    ry = ZOOM_Y + BAR_H + 50
    if g_open(d, c("hold", 5)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Each block starts on a multiple of its own size, </tspan>'
              f'so the {FREE} addresses left over</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">stay in one contiguous run — '
              f'10.10.42.164 to 10.10.43.255 — still summarizable into the /22.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("vl-a-", T, PH)
    d = Doc(SLUG, "vl-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Staff, 500.", "512 needed: a /23, 10.10.40.0 – 10.10.41.255."),
            2: ("Servers, 100.", "128 needed: a /25 from 10.10.42.0."),
            3: ("Management, 25.", "32 needed: a /27 from 10.10.42.128."),
            4: ("The link, 2.", "4 needed: a /30 from 10.10.42.160."),
            5: ("What is left.", "348 addresses, contiguous, held for growth.")},
           '<tspan class="st-b">/23 · /25 · /27 · /30</tspan>, largest first · <tspan class="st-b">348</tspan> free, contiguous')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


def _card(key, name, hosts, net):
    usable = net.num_addresses - 2
    return (f"{name} · needs {hosts}", str(net), [
        ("block", f"{net.num_addresses} addresses", f"/{net.prefixlen}: {32 - net.prefixlen} host bits", False),
        ("usable", f"{usable} hosts", f"for {hosts} needed", True),
        ("range", f".{str(net[1]).split('.', 2)[2]} – .{str(net[-2]).split('.', 2)[2]}", f"broadcast {net.broadcast_address}", False),
        ("aligned", f"on a multiple of {net.num_addresses}", "what keeps the remainder usable", False)])


CARDS = {k: _card(k, n, h, net) for k, n, h, net in ALLOC}
_free_nets = list(ipaddress.summarize_address_range(ipaddress.ip_address(CURSOR), PARENT.broadcast_address))
assert sum(n.num_addresses for n in _free_nets) == FREE
CARDS["free"] = ("Free for growth", f"{FREE} addresses", [
    ("range", "10.10.42.164 – 10.10.43.255", "one contiguous run", True),
    ("as prefixes", " ".join(f"/{n.prefixlen}" for n in _free_nets), f"{len(_free_nets)} prefixes to write it down", False),
    ("security", "deny and monitor it", "until it is formally assigned", True)])


def interactive():
    p = "vl-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}blk-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a block, or Tab to it, to read its range and why it is that size.")
    notch = {k: (mx(int(n.network_address)) + mx(int(n.broadcast_address) + 1)) / 2 for k, _, _, n in ALLOC}
    notch["free"] = (mx(CURSOR) + X1) / 2
    drawer(d, ct, ch, CARDS, notch)
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Addressing & Subnetting/VLSM & Route Summarization.md",
                 emphasis="each block landing on an aligned boundary, and the contiguous remainder",
                 resting="the finished allocation and the free run",
                 a11y={"animated": {"title_id": "vl-a-title", "desc_id": "vl-a-desc"},
                       "interactive": {"title_id": "vl-i-title", "desc_id": "vl-i-desc",
                                       "fields": "the four allocations and the free run, keyboard focusable"}},
                 facts={"source": "the note's depot requirements and worked allocation; 10.10.40.0/22 per Lab Topology §5c",
                        "to_scale": f"{S_MAIN:.3f} px per address in the /22, {S_ZOOM:.2f} in the zoom",
                        "verified": ("The generator allocates largest-first with alignment and asserts the note's four "
                                     "prefixes and the 348 free addresses; the card lists the prefixes the free run needs.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

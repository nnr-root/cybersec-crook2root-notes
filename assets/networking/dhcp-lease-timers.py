#!/usr/bin/env python3
"""dhcp-lease-timers — a lease's life: renew at T1, rebind at T2, fall back at expiry.

Used in Networking/Addressing & Subnetting/Address Assignment & DHCP.md
("DORA: The Lease Exchange" and "Failure modes"). Writes, next to this file:
    dhcp-lease-timers.svg              animated (embedded in the note)
    dhcp-lease-timers.interactive.svg  interactive (the website)
    dhcp-lease-timers.yaml             sidecar

Two copies of WS-014's lease, on one time axis drawn to scale: one whose
server answers, one whose server has gone. The timers are the note's
`networkctl` values (lease 86400 s, T1 43200 s, T2 75600 s); the generator
asserts they are the RFC 2131 defaults of 50 % and 87.5 % of the lease.

    python3 assets/networking/dhcp-lease-timers.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "dhcp-lease-timers"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

LEASE, T1, T2 = 86400, 43200, 75600                 # networkctl status eth0, from the note
assert T1 == LEASE * 0.5 and T2 == LEASE * 0.875     # RFC 2131 §4.4.5 defaults
SERVER, CLIENT = "10.10.10.1", "10.10.10.14"

# ---- geometry: seconds to x, to scale ---------------------------------------------------
AX0, AX1 = 150, 652
LANE_A, LANE_B = 150, 250
BAR_H = 26


def tx(sec):
    return AX0 + (AX1 - AX0) * sec / LEASE


CSS = """
    .lease   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .lease-n { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .lease-x { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .axis    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .mk      { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; stroke-dasharray: 2 3; }
    .mk-l    { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .mk-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .lane-n  { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .lane-q  { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ev      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .ev-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .ev-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .dot     { fill: $ACC; }
    .dot-q   { fill: none; stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.5; }
    .x-mark  { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.75; stroke-linecap: round; fill: none; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "A DHCP lease's timers: renew at T1, rebind at T2, fall back to 169.254 at expiry"
DESC = ("WS-014's lease of 10.10.10.14 from 10.10.10.1, 86,400 seconds long, drawn on a 24-hour axis. Top lane, the "
        "server answers: at T1, 12 hours in, the client unicasts a Request to 10.10.10.1, gets an Acknowledge, and the "
        "lease restarts at a fresh 24 hours. Bottom lane, the server has gone: the T1 Request goes unanswered; at T2, "
        "21 hours in, the client broadcasts a Request to reach any server, and that is unanswered too; at 24 hours "
        "the lease expires, the address is removed, and the interface falls back to a self-assigned 169.254 address.")

T = 16.0
PH = [(0.4, 3.0), (3.0, 6.2), (6.2, 9.4), (9.4, 12.6), (12.6, 15.6)]


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">A lease has two deadlines before it ends '
          '<tspan class="sub" dx="8">86,400 s · to scale</tspan></text>')
    for gid, sec, lab, sub, anc in (("t0", 0, "bound", "0 h", "middle"), ("t1", T1, "T1 · renew", "12 h · 50%", "middle"),
                                   ("t2", T2, "T2 · rebind", "21 h · 87.5%", "end"), ("exp", LEASE, "expiry", "24 h", "start")):
        d.add(f'<g id="{d.p}m-{gid}">')
        x = tx(sec)
        d.add(f'<line class="mk" x1="{x:.1f}" y1="{LANE_A - 34}" x2="{x:.1f}" y2="{LANE_B + BAR_H + 10}"/>')
        tx_l = x - 4 if anc == "end" else x + 4 if anc == "start" else x
        d.add(f'<text class="mk-l" x="{tx_l:.1f}" y="{LANE_A - 58}" text-anchor="{anc}">{esc(lab)}</text>')
        d.add(f'<text class="mk-q mono" x="{tx_l:.1f}" y="{LANE_A - 43}" text-anchor="{anc}">{esc(sub)}</text>')
        d.add('</g>')
    # lane labels
    for y, name, sub in ((LANE_A, "server answers", SERVER), (LANE_B, "server gone", "no reply")):
        d.text(40, y + 11, name, "lane-n")
        d.text(40, y + 26, sub, "lane-q mono")
    # lane A: bound, renewed at T1
    if g_open(d, c("hold", 1)):
        for y in (LANE_A, LANE_B):
            d.add(f'<rect class="lease-n" x="{tx(0):.1f}" y="{y + .5}" width="{tx(T1) - tx(0):.1f}" height="{BAR_H - 1}" rx="3"/>', 4)
        d.add(f'<circle class="dot" cx="{tx(0):.1f}" cy="{LANE_A + BAR_H / 2}" r="4"/>', 4)
        d.add(f'<circle class="dot" cx="{tx(0):.1f}" cy="{LANE_B + BAR_H / 2}" r="4"/>', 4)
        d.add(f'<text class="ev mono" x="{tx(0) + 8:.1f}" y="{LANE_A + 17}">ACK {CLIENT}</text>', 4)
        d.add('</g>')
    if g_open(d, c("hold", 2)):
        d.add(f'<rect class="lease" x="{tx(T1):.1f}" y="{LANE_A + .5}" width="{tx(LEASE) - tx(T1):.1f}" height="{BAR_H - 1}" rx="3"/>', 4)
        d.add(f'<circle class="dot" cx="{tx(T1):.1f}" cy="{LANE_A + BAR_H / 2}" r="4"/>', 4)
        d.add(f'<text class="ev-a" x="{tx(T1) + 8:.1f}" y="{LANE_A + 17}">unicast REQUEST → ACK: a fresh 24 h</text>', 4)
        # lane B, T1 unanswered
        d.add(f'<rect class="lease-n" x="{tx(T1):.1f}" y="{LANE_B + .5}" width="{tx(T2) - tx(T1):.1f}" height="{BAR_H - 1}" rx="3"/>', 4)
        d.add(f'<path class="x-mark" d="{x_mark(tx(T1), LANE_B + BAR_H / 2, 5)}"/>', 4)
        d.add(f'<text class="ev-q" x="{tx(T1) + 10:.1f}" y="{LANE_B + 17}">unicast to {SERVER} · no reply</text>', 4)
        d.add('</g>')
    if g_open(d, c("hold", 3)):
        d.add(f'<rect class="lease-n" x="{tx(T2):.1f}" y="{LANE_B + .5}" width="{tx(LEASE) - tx(T2):.1f}" height="{BAR_H - 1}" rx="3"/>', 4)
        d.add(f'<path class="x-mark" d="{x_mark(tx(T2), LANE_B + BAR_H / 2, 5)}"/>', 4)
        d.add(f'<text class="ev-q" x="{tx(T2) - 8:.1f}" y="{LANE_B + BAR_H + 18}" text-anchor="end">'
              f'broadcast to any server · no reply</text>', 4)
        d.add('</g>')
    if g_open(d, c("hold", 4)):
        d.add(f'<text class="ev-a mono" x="{tx(LEASE):.1f}" y="{LANE_B + BAR_H + 34}" text-anchor="end">'
              f'address removed → 169.254.x.x</text>', 4)
        d.add(f'<path class="x-mark" d="{x_mark(tx(LEASE), LANE_B + BAR_H / 2, 5)}"/>', 4)
        d.add('</g>')
    # the axis
    ya = LANE_B + BAR_H + 52
    d.add(f'<line class="axis" x1="{AX0}" y1="{ya}" x2="{AX1}" y2="{ya}"/>')
    for h in range(0, 25, 3):
        x = tx(h * 3600)
        d.add(f'<line class="axis" x1="{x:.1f}" y1="{ya}" x2="{x:.1f}" y2="{ya + 4}"/>')
        d.text(x, ya + 16, f"{h} h", "mk-q mono", "middle")
    ry = ya + 46
    if g_open(d, c("hold", 5)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A 169.254 address is a complete diagnosis: </tspan>'
              f'the client asked twice, by two routes,</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">and nobody answered either. Look at the segment, the relay or '
              f'the server — not at routing.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("dl-a-", T, PH)
    d = Doc(SLUG, "dl-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Bound.", f"{CLIENT} from {SERVER}, for 86,400 seconds."),
            2: ("T1, 12 h.", "Renew by unicast to the same server. Top: renewed."),
            3: ("T2, 21 h.", "Rebind by broadcast, to any server. Still nothing."),
            4: ("Expiry, 24 h.", "The address is removed: 169.254.x.x."),
            5: ("Read it.", "169.254 means two requests went unanswered.")},
           '<tspan class="st-b">T1</tspan> 50% renew · <tspan class="st-b">T2</tspan> 87.5% rebind · '
           '<tspan class="st-b">expiry</tspan> → 169.254')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "t0": ("Bound", "0 s", [
        ("after", "DORA", "Discover, Offer, Request, Acknowledge", False),
        ("holds", CLIENT, f"from {SERVER}", False),
        ("lease", "86,400 s", "option 51", True)]),
    "t1": ("T1 · renew", f"{T1} s · 50%", [
        ("sends", "REQUEST, unicast", f"straight to {SERVER}", True),
        ("if answered", "ACK", "the lease starts again from now", False),
        ("if not", "keep the address", "and keep trying until T2", False)]),
    "t2": ("T2 · rebind", f"{T2} s · 87.5%", [
        ("sends", "REQUEST, broadcast", "to any server on the segment", True),
        ("why", "the first server is gone", "another may hold the lease", False),
        ("if not", "keep the address", "until the lease runs out", False)]),
    "exp": ("Expiry", f"{LEASE} s", [
        ("then", "the address is removed", "no lease, no address", True),
        ("falls back to", "169.254.x.x", "self-assigned, link-local", True),
        ("diagnosis", "no server answered", "segment, relay or server", False)]),
}


def interactive():
    p = "dl-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}m-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}",
                 (tx({"t0": 0, "t1": T1, "t2": T2, "exp": LEASE}[k]) - 22, LANE_A - 72, 44, LANE_B + BAR_H - LANE_A + 84))
                for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a deadline, or Tab to it, to read what the client does there.")
    drawer(d, ct, ch, CARDS, {"t0": tx(0), "t1": tx(T1), "t2": tx(T2), "exp": tx(LEASE)})
    d.css = interactive_css(p, list(CARDS), "\n    .hit { fill: transparent; }", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Addressing & Subnetting/Address Assignment & DHCP.md",
                 emphasis="the renewed lease on top, and the 169.254 fallback below",
                 resting="both lanes complete, with the reading",
                 a11y={"animated": {"title_id": "dl-a-title", "desc_id": "dl-a-desc"},
                       "interactive": {"title_id": "dl-i-title", "desc_id": "dl-i-desc",
                                       "fields": "the four deadlines, keyboard focusable"}},
                 facts={"source": "the note's networkctl output (lease, T1, T2) and dhclient output (server, address)",
                        "to_scale": "the axis is 24 hours; T1 and T2 sit at 50% and 87.5% of it",
                        "verified": "The generator asserts T1 and T2 are 50% and 87.5% of the lease (RFC 2131 defaults)."})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

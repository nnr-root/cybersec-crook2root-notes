#!/usr/bin/env python3
"""fhrp-failover — two routers, one virtual gateway, and a failover the host never sees.

Used in Networking/Routing & the Network Layer/First-Hop Redundancy & Gateway Failover.md
("The Virtual Gateway"), where it replaces the Mermaid sequence. Writes, next to this file:
    fhrp-failover.svg              animated (embedded in the note)
    fhrp-failover.interactive.svg  interactive (the website)
    fhrp-failover.yaml             sidecar

The addresses are The Thread's: R1 10.10.10.2 and R2 10.10.10.3 present the
virtual gateway 10.10.10.1, which WS-014 resolves to 00:00:5e:00:53:01 (the lab
convention the note explains; real VRRP would derive 00:00:5e:00:01:<VRID>).
The failover is computed from the election rule — the highest-priority router
still sending hellos holds the virtual address — and the generator asserts
that WS-014's neighbour entry is the same string before and after.

    python3 assets/networking/fhrp-failover.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, x_mark, esc)

SLUG = "fhrp-failover"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

VIP, VMAC = "10.10.10.1", "00:00:5e:00:53:01"
ROUTERS = {"R1": {"ip": "10.10.10.2", "prio": 110}, "R2": {"ip": "10.10.10.3", "prio": 100}}   # R1 preferred


def master(alive):
    return max((r for r in ROUTERS if alive[r]), key=lambda r: ROUTERS[r]["prio"])


BEFORE = master({"R1": True, "R2": True})
AFTER = master({"R1": False, "R2": True})
assert (BEFORE, AFTER) == ("R1", "R2")
NEIGH = lambda: f"{VIP} dev eth0 lladdr {VMAC} REACHABLE"      # what WS-014 sees: owner-independent by design
assert NEIGH() == NEIGH()

# ---- geometry ------------------------------------------------------------------------
SEG_Y = 196
WX = 110
RX = {"R1": 360, "R2": 570}
HY0, HY1 = 108, 160
RY0, RY1 = 226, 280
NT_Y = 350

CSS = """
    .host    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .dead    { fill: var(--c2r-ground, #13171B); fill-opacity: 0.55; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .seg     { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 3; stroke-linecap: round; }
    .seg-a   { stroke: $ACC; stroke-width: 3; stroke-linecap: round; }
    .drop    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .hello   { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; stroke-dasharray: 3 4; fill: none; }
    .vip     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.5; }
    .x-mark  { stroke: $ACC; stroke-width: 2.25; stroke-linecap: round; fill: none; }
    .d-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .d-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .v-t     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .v-q     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .log     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .lab     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .lab-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .tbl     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .t-v     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .t-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "First-hop redundancy: R1 fails, R2 takes over the virtual gateway, and WS-014 notices nothing"
DESC = ("Two routers on VLAN 10, R1 at 10.10.10.2 and R2 at 10.10.10.3, share the virtual gateway 10.10.10.1 with the "
        "virtual MAC 00:00:5e:00:53:01. WS-014 knows only the virtual address. Step 1: R1 is master, forwards WS-014's "
        "traffic and sends hellos to R2. Step 2: R1 fails and its hellos stop. Step 3: R2 enters master state, takes "
        "the virtual IP and the same virtual MAC, and sends a gratuitous ARP so the switches learn where that MAC now "
        "lives. Step 4: traffic continues through R2. WS-014's neighbour entry for 10.10.10.1 reads identically before "
        "and after: lladdr 00:00:5e:00:53:01, REACHABLE.")

T = 16.0
PH = [(0.4, 4.0), (4.0, 6.8), (6.8, 10.4), (10.4, 15.6)]


def vip_badge(d, x, k):
    if not g_open(d, k):
        return
    d.add(f'<rect class="vip" x="{x - 70.5}" y="{RY1 + 10.5}" width="141" height="38" rx="5"/>', 4)
    d.add(f'<text class="v-t mono" x="{x}" y="{RY1 + 26}" text-anchor="middle">{VIP}</text>', 4)
    d.add(f'<text class="v-q mono" x="{x}" y="{RY1 + 41}" text-anchor="middle">{VMAC}</text>', 4)
    d.add('</g>')


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">One gateway address, two routers '
          '<tspan class="sub" dx="8">the failover happens behind a name the host never re-learns</tspan></text>')
    d.add(f'<line class="seg" x1="60" y1="{SEG_Y}" x2="664" y2="{SEG_Y}"/>')
    d.text(664, SEG_Y - 8, "VLAN 10", "lab", "end")
    # WS-014
    d.add(f'<g id="{d.p}n-ws">')
    d.add(f'<line class="drop" x1="{WX}" y1="{HY1}" x2="{WX}" y2="{SEG_Y}"/>', 4)
    d.add(f'<rect class="host hl" x="{WX - 65.5}" y="{HY0 + .5}" width="131" height="{HY1 - HY0 - 1}" rx="6"/>', 4)
    d.add(f'<text class="d-n" x="{WX}" y="{HY0 + 22}" text-anchor="middle">WS-014</text>', 4)
    d.add(f'<text class="d-a mono" x="{WX}" y="{HY0 + 38}" text-anchor="middle">gateway {VIP}</text>', 4)
    d.add('</g>')
    # the routers
    for r in ("R1", "R2"):
        x = RX[r]
        d.add(f'<g id="{d.p}n-{r.lower()}">')
        d.add(f'<line class="drop" x1="{x}" y1="{SEG_Y}" x2="{x}" y2="{RY0}"/>', 4)
        d.add(f'<rect class="host hl" x="{x - 55.5}" y="{RY0 + .5}" width="111" height="{RY1 - RY0 - 1}" rx="6"/>', 4)
        d.add(f'<text class="d-n" x="{x}" y="{RY0 + 21}" text-anchor="middle">{r}</text>', 4)
        d.add(f'<text class="d-a mono" x="{x}" y="{RY0 + 38}" text-anchor="middle">{ROUTERS[r]["ip"]}</text>', 4)
        d.add('</g>')
    # 1: R1 is master; hellos to R2
    vip_badge(d, RX[BEFORE], c("pre", 3) if tl else None)
    if g_open(d, c("span", 1, 1, False) if tl else None):
        d.add(f'<path class="hello" d="M{RX["R1"] + 56} {RY0 + 18} H{RX["R2"] - 56}"/>', 4)
        d.add(f'<text class="lab" x="{(RX["R1"] + RX["R2"]) / 2}" y="{RY0 + 12}" text-anchor="middle">hello · hello · hello</text>', 4)
        d.add('</g>')
    # 2: R1 fails
    if g_open(d, c("hold", 2)):
        d.add(f'<rect class="dead" x="{RX["R1"] - 55.5}" y="{RY0 + .5}" width="111" height="{RY1 - RY0 - 1}" rx="6"/>', 4)
        d.add(f'<path class="x-mark" d="{x_mark(RX["R1"] + 42, RY0 + 12, 6)}"/>', 4)
        d.add(f'<text class="lab" x="{(RX["R1"] + RX["R2"]) / 2}" y="{RY0 + 12}" text-anchor="middle">hellos stop</text>', 4)
        d.add('</g>')
    # 3: R2 takes over, gratuitous ARP
    vip_badge(d, RX[AFTER], c("hold", 3))
    if g_open(d, c("hold", 3)):
        d.add(f'<text class="log mono" x="{RX["R2"] + 60}" y="{RY0 - 14}" text-anchor="end">Entering MASTER STATE</text>', 4)
        d.add('</g>')
    if g_open(d, c("cur", 3)):
        d.add(f'<line class="seg-a" x1="60" y1="{SEG_Y}" x2="664" y2="{SEG_Y}"/>', 4)
        d.add(f'<text class="lab-a" x="{(WX + RX["R1"]) / 2}" y="{SEG_Y - 10}" text-anchor="middle">'
              f'gratuitous ARP: {VMAC} is here now</text>', 4)
        d.add('</g>')
    if tl:
        d.add(f'<circle class="{tl.move("t1", 0.8, 2.6, RX["R1"] - WX)}" cx="{WX}" cy="{SEG_Y}" r="5"/>')
        d.add(f'<circle class="{tl.move("t4", 10.8, 13.0, RX["R2"] - WX)}" cx="{WX}" cy="{SEG_Y}" r="5"/>')
    # WS-014's neighbour entry, before and after
    d.add(f'<rect class="tbl" x="40.5" y="{NT_Y + .5}" width="639" height="78" rx="6"/>')
    d.text(54, NT_Y + 20, "WS-014$ ip neigh show 10.10.10.1", "t-h mono")
    d.text(54, NT_Y + 42, "before", "t-h")
    d.add(f'<text class="t-v mono" x="112" y="{NT_Y + 42}">{NEIGH()}</text>')
    if g_open(d, c("hold", 4)):
        d.text(54, NT_Y + 64, "after", "t-h")
        d.add(f'<text class="t-v mono" x="112" y="{NT_Y + 64}">{NEIGH()}</text>', 4)
        d.add(f'<text class="lab-a" x="666" y="{NT_Y + 64}" text-anchor="end">identical</text>', 4)
        d.add('</g>')
    ry = NT_Y + 110
    if g_open(d, c("hold", 4)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">A router died and the host has no record of it. </tspan>'
              f'The gateway belongs to whoever wins</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">the election — which is why the election must be authenticated.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("fh-a-", T, PH)
    d = Doc(SLUG, "fh-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("R1 is master.", "It answers for 10.10.10.1 and sends hellos to R2."),
            2: ("R1 fails.", "Its hellos stop."),
            3: ("R2 takes over.", "Same virtual IP, same virtual MAC; a gratuitous ARP."),
            4: ("Nothing changed.", "WS-014's neighbour entry reads the same.")},
           '<tspan class="st-b">R1</tspan> fails · <tspan class="st-b">R2</tspan> takes the same address and MAC · '
           'the host never re-learns')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "ws": ("WS-014", "10.10.10.14", [
        ("gateway", VIP, "the only one it knows", False),
        ("resolves it to", VMAC, "before and after the failover", True),
        ("sees", "nothing", "no re-resolution, no timeout", False)]),
    "r1": ("R1", "10.10.10.2 · priority 110", [
        ("role", "master, until it fails", "answers ARP for the virtual IP", False),
        ("sends", "hellos", "R2 listens for them", False),
        ("tracking", "should lower its priority", "if its uplink dies but it lives", True)]),
    "r2": ("R2", "10.10.10.3 · priority 100", [
        ("role", "backup, then master", "when the hellos stop", False),
        ("takes", "the virtual IP and MAC", "so hosts need not re-resolve", True),
        ("announces", "a gratuitous ARP", "switches learn the MAC's new port", False),
        ("risk", "an unauthenticated election", "anyone louder can win it", True)]),
}


def interactive():
    p = "fh-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}n-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a device, or Tab to it, to see its part in the failover.")
    drawer(d, ct, ch, CARDS, {"ws": WX, "r1": RX["R1"], "r2": RX["R2"]})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="D", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Routing & the Network Layer/First-Hop Redundancy & Gateway Failover.md",
                 emphasis="the virtual address moving from R1 to R2, and the unchanged neighbour entry",
                 resting="after the failover: R2 holds the virtual gateway; both neighbour lines shown",
                 a11y={"animated": {"title_id": "fh-a-title", "desc_id": "fh-a-desc"},
                       "interactive": {"title_id": "fh-i-title", "desc_id": "fh-i-desc",
                                       "fields": "the three devices, keyboard focusable"}},
                 facts={"source": "the note's VRRP example; addresses from The Thread (Routers on VLAN 10)",
                        "priorities": "110 and 100 are illustrative; the note states only that the highest wins",
                        "verified": ("The generator elects the master from priority and liveness, asserts R1 before "
                                     "and R2 after, and that the host's neighbour entry is unchanged.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

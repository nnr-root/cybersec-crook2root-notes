#!/usr/bin/env python3
"""switch-learn-flood — how a switch learns a source and floods an unknown destination.

Used in Networking/Switching & the Link Layer/MAC Addressing & Switch Operation.md.
Writes, next to this file:
    switch-learn-flood.svg              animated (embedded in the note)
    switch-learn-flood.interactive.svg  interactive (the website)
    switch-learn-flood.yaml             sidecar

Every value comes from The Thread (docs/Crook2Root Lab Topology.md): the VLAN 10
access ports Gi0/1-Gi0/4 of `show vlan brief`, WS-014 on Gi0/3 and WS-030 on
Gi0/4 as the DHCP snooping binding table in Link Layer Security Controls
records them, and the two VLAN 10 routers R1 and R2 on the remaining ports.
The forwarding decisions are not drawn by hand: they are computed by running
the three rules of the note (learn, forward, flood) over the frames below.

    python3 assets/networking/switch-learn-flood.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, Timeline, ANIM_CSS, card, interactive_css, node, idle, write_sidecar  # noqa: E402

SLUG = "switch-learn-flood"
W = 720

# port, host, IP, MAC
PORTS = [("Gi0/1", "R1", "10.10.10.2", "00:00:5e:00:53:02"),
         ("Gi0/2", "R2", "10.10.10.3", "00:00:5e:00:53:03"),
         ("Gi0/3", "WS-014", "10.10.10.14", "00:00:5e:00:53:0e"),
         ("Gi0/4", "WS-030", "10.10.10.30", "00:00:5e:00:53:1e")]
MAC = {p: m for p, _, _, m in PORTS}
# The table as the frame finds it: R1 and R2 spoke recently, WS-030 has been
# silent past the five-minute ageing timer, WS-014 is about to speak.
TABLE0 = {MAC["Gi0/1"]: "Gi0/1", MAC["Gi0/2"]: "Gi0/2"}


def switch(table, in_port, src, dst):
    """The note's three rules. Returns (learned, out_ports)."""
    table[src] = in_port                                       # 1. learn
    if dst in table:                                           # 2. forward
        return (src, in_port), [table[dst]]
    return (src, in_port), [p for p, *_ in PORTS if p != in_port]   # 3. flood


table = dict(TABLE0)
LEARN1, OUT1 = switch(table, "Gi0/3", MAC["Gi0/3"], MAC["Gi0/4"])   # WS-014 -> WS-030
LEARN2, OUT2 = switch(table, "Gi0/4", MAC["Gi0/4"], MAC["Gi0/3"])   # the reply
assert OUT1 == ["Gi0/1", "Gi0/2", "Gi0/4"], OUT1                   # three copies, never four
assert OUT2 == ["Gi0/3"], OUT2                                       # the reply is unicast
TAIL = lambda m: "…" + m[-5:]                                        # "…53:0e"

# ---- geometry ----------------------------------------------------------------------
SX0, SX1, SY0, SY1 = 40, 420, 76, 176          # switch box
PX = {p: round(SX0 + (SX1 - SX0) / 8 * (2 * i + 1)) for i, (p, *_) in enumerate(PORTS)}
HY0, HY1 = 246, 302                            # host boxes
TX0, TX1 = 444, 680                            # address table
ROW0, RH = 116, 26
ROWS = [MAC["Gi0/1"], MAC["Gi0/2"], MAC["Gi0/3"], MAC["Gi0/4"]]
ROW_Y = {m: ROW0 + i * RH for i, m in enumerate(ROWS)}

CSS = """
    .sw      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .port    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .host    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .tbl     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-hl  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; }
    .link    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .link-a  { stroke: $ACC; stroke-width: 2; }
    .head    { fill: $ACC; }
    .conn    { stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 3 3; fill: none; }
    .sw-n    { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .sw-m    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .dec     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .dec-a   { fill: $ACC; font-size: 11.5px; font-weight: 500; }
    .p-l     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .h-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .h-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .fr      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .verdict { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .verdict-a { fill: $ACC; font-size: 11px; font-weight: 600; }
    .t-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .t-v     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .t-vq    { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .t-sep   { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }"""

TITLE = "How a switch learns a source and floods an unknown destination"
DESC = (f"Switch SW-01, VLAN 10, with four access ports. R1 ({PORTS[0][2]}) is on Gi0/1, R2 ({PORTS[1][2]}) on Gi0/2, "
        f"WS-014 ({PORTS[2][2]}) on Gi0/3 and WS-030 ({PORTS[3][2]}) on Gi0/4. The MAC address table already holds R1 and R2. "
        f"WS-014 sends a frame from {MAC['Gi0/3']} to {MAC['Gi0/4']}. Step 1: the frame arrives on Gi0/3 and the switch "
        f"records its source, {MAC['Gi0/3']}, against Gi0/3. Step 2: the destination {MAC['Gi0/4']} has no entry, because "
        f"WS-030 has been silent past the ageing timer, so the switch floods the frame out Gi0/1, Gi0/2 and Gi0/4: every "
        f"port except the one it arrived on, three copies. R1 and R2 discard theirs; WS-030 keeps its copy. Step 3: WS-030 "
        f"replies; the switch learns {MAC['Gi0/4']} on Gi0/4 and sends the reply out Gi0/3 alone.")


def up_head(x, tip):
    return f"M{x} {tip} l-5 9 h10 z"


def down_head(x, tip):
    return f"M{x} {tip} l-5 -9 h10 z"


def drawing(d, tl=None):
    """The shared drawing. With a timeline it is the animated treatment; without,
    it is the resting frame (the flood), used by the interactive treatment."""
    def c(kind, *a):          # animation classes, or None for a step that is not in the rest frame
        if tl is None:
            return "" if kind in ("span", "only", "hold") else None
        return " " + getattr(tl, kind)(*a)

    d.add(f'<text class="title" x="40" y="42">How a switch learns '
          f'<tspan class="sub" dx="8">record the source, then forward or flood</tspan></text>')
    # switch
    d.add(f'<rect class="sw" x="{SX0 + .5}" y="{SY0 + .5}" width="{SX1 - SX0 - 1}" height="{SY1 - SY0 - 1}" rx="8"/>')
    d.text(SX0 + 16, SY0 + 24, "SW-01", "sw-n")
    d.text(SX0 + 64, SY0 + 24, "access switch · VLAN 10", "sw-m")
    decisions = [(SY0 + 52, [("learn   ", "dec"), (f"src {LEARN1[0]}", "dec-a"), (f" → {LEARN1[1]}", "dec")], ("span", 1, 2)),
                 (SY0 + 70, [("look up ", "dec"), (f"dst {MAC['Gi0/4']}", "dec"), (" → none: flood", "dec-a")], ("only", 2)),
                 (SY0 + 52, [("learn   ", "dec"), (f"src {LEARN2[0]}", "dec-a"), (f" → {LEARN2[1]}", "dec")], ("cur", 3)),
                 (SY0 + 70, [("look up ", "dec"), (f"dst {MAC['Gi0/3']}", "dec"), (f" → {OUT2[0]} only", "dec-a")], ("cur", 3))]
    for y, runs, when in decisions:
        k = c(*when)
        if k is None:
            continue
        spans = "".join(f'<tspan class="{cl}">{t}</tspan>' for t, cl in runs)
        d.add(f'<text class="mono{k}" x="{SX0 + 16}" y="{y}" xml:space="preserve">{spans}</text>')

    # links, ports, hosts
    for p, host, ip, mac in PORTS:
        x = PX[p]
        d.add(f'<g id="{d.p}port-{p[-1]}">')
        d.add(f'<line class="link" x1="{x}" y1="{SY1}" x2="{x}" y2="{HY0}"/>', 4)
        d.add(f'<rect class="port" x="{x - 26.5}" y="{SY1 - 22.5}" width="53" height="22" rx="3"/>', 4)
        d.text(x, SY1 - 7, p, "p-l mono", "middle")
        d.add(f'<rect class="host hl" x="{x - 44.5}" y="{HY0 + .5}" width="89" height="{HY1 - HY0 - 1}" rx="6"/>', 4)
        d.text(x, HY0 + 19, host, "h-n", "middle")
        d.text(x, HY0 + 34, ip, "h-a mono", "middle")
        d.text(x, HY0 + 48, TAIL(mac), "h-a mono", "middle")
        d.add('</g>')

    # step 1: the frame arrives on Gi0/3
    x3 = PX["Gi0/3"]
    k = c("span", 1, 2)
    d.add(f'<g class="{k.strip()}">' if k else "<g>")
    d.add(f'<line class="link-a" x1="{x3}" y1="{SY1 + 9}" x2="{x3}" y2="{HY0}"/>', 4)
    d.add(f'<path class="head" d="{up_head(x3, SY1 + 1)}"/>', 4)
    d.text(x3 + 8, SY1 + 33, f"src {TAIL(MAC['Gi0/3'])}", "fr mono")
    d.text(x3 + 8, SY1 + 47, f"dst {TAIL(MAC['Gi0/4'])}", "fr mono")
    d.add('</g>')
    if tl:
        d.add(f'<circle class="{tl.move("t1", 0.6, 1.6, 0, -(HY0 - SY1 - 12))}" cx="{x3}" cy="{HY0 - 6}" r="5"/>')

    # step 2: flood out every port but Gi0/3
    k = c("only", 2)
    d.add(f'<g class="{k.strip()}">' if k else "<g>")
    for p in OUT1:
        x = PX[p]
        d.add(f'<line class="link-a" x1="{x}" y1="{SY1}" x2="{x}" y2="{HY0 - 9}"/>', 4)
        d.add(f'<path class="head" d="{down_head(x, HY0 - 1)}"/>', 4)
    d.add('</g>')
    for i, p in enumerate(OUT1):
        if tl:
            d.add(f'<circle class="{tl.move(f"t2{i}", 4.5, 5.5, 0, HY0 - SY1 - 12)}" cx="{PX[p]}" cy="{SY1 + 6}" r="5"/>')
    k = c("only", 2)
    if k is not None:
        for p, host, *_ in PORTS:
            if p in OUT1:
                mine = p == "Gi0/4"
                d.text(PX[p], HY1 + 18, "kept" if mine else "dropped",
                       ("verdict-a" if mine else "verdict") + k, "middle")

    # step 3: the reply teaches the switch, and goes out one port
    k = c("cur", 3)
    if k is not None:
        x4 = PX["Gi0/4"]
        d.add(f'<g class="{k.strip()}">')
        d.add(f'<line class="link-a" x1="{x4}" y1="{SY1 + 9}" x2="{x4}" y2="{HY0}"/>', 4)
        d.add(f'<path class="head" d="{up_head(x4, SY1 + 1)}"/>', 4)
        d.add(f'<line class="link-a" x1="{x3}" y1="{SY1}" x2="{x3}" y2="{HY0 - 9}"/>', 4)
        d.add(f'<path class="head" d="{down_head(x3, HY0 - 1)}"/>', 4)
        d.text(x4 - 8, SY1 + 33, f"src {TAIL(MAC['Gi0/4'])}", "fr mono", "end")
        d.text(x4 - 8, SY1 + 47, f"dst {TAIL(MAC['Gi0/3'])}", "fr mono", "end")
        d.text(x3, HY1 + 18, "reply: one port", "verdict-a", "middle")
        d.add('</g>')
        d.add(f'<circle class="{tl.move("t3a", 8.1, 9.1, 0, -(HY0 - SY1 - 12))}" cx="{x4}" cy="{HY0 - 6}" r="5"/>')
        d.add(f'<circle class="{tl.move("t3b", 9.5, 10.5, 0, HY0 - SY1 - 12)}" cx="{x3}" cy="{SY1 + 6}" r="5"/>')

    # the MAC address table
    d.add(f'<g id="{d.p}table">')
    d.add(f'<rect class="tbl" x="{TX0 + .5}" y="{SY0 + .5}" width="{TX1 - TX0 - 1}" height="{ROW0 + 4 * RH - SY0 - 6}" rx="6"/>', 4)
    d.text(TX0 + 14, SY0 + 22, "MAC address", "t-h", extra="")
    d.text(TX1 - 14, SY0 + 22, "port", "t-h", "end")
    d.add(f'<line class="t-sep" x1="{TX0 + 1}" y1="{SY0 + 30.5}" x2="{TX1 - 1}" y2="{SY0 + 30.5}"/>', 4)
    for m in ROWS:
        y = ROW_Y[m]
        port = table[m]
        if m in TABLE0:
            d.text(TX0 + 14, y + 4, m, "t-vq mono")
            d.text(TX1 - 14, y + 4, port, "t-vq mono", "end")
            continue
        when = ("span", 1, 3) if m == LEARN1[0] else ("cur", 3)
        k = c(*when)
        if k is None:
            continue
        d.add(f'<g class="{k.strip()}">' if k.strip() else "<g>", 4)
        d.add(f'<rect class="row-hl" x="{TX0 + 1}" y="{y - 13}" width="{TX1 - TX0 - 2}" height="{RH - 2}"/>', 6)
        d.add(f'<text class="t-v mono" x="{TX0 + 14}" y="{y + 4}">{m}</text>', 6)
        d.add(f'<text class="t-v mono" x="{TX1 - 14}" y="{y + 4}" text-anchor="end">{port}</text>', 6)
        d.add('</g>', 4)
    d.add('</g>')
    # the connector into the table: the "learn" line writes the row
    gx = (SX1 + TX0) / 2
    for m, when in ((LEARN1[0], ("span", 1, 2)), (LEARN2[0], ("cur", 3))):
        k = c(*when)
        if k is not None:
            d.add(f'<path class="conn{k}" d="M{SX1} {SY0 + 48} H{gx} V{ROW_Y[m]} H{TX0}"/>')


def animated():
    tl = Timeline("slf-a-", 12.0, [(0.4, 4.2), (4.2, 7.8), (7.8, 11.6)])
    d = Doc(SLUG, "slf-a-", W, 386, TITLE, DESC, "")
    drawing(d, tl)
    tl.bar(d, 40, 386 - 56,
           {1: ("Learn.", f"The frame enters Gi0/3; its source is written into the table."),
            2: ("Flood.", f"No entry for {TAIL(MAC['Gi0/4'])}: out every other port, three copies."),
            3: ("Reply.", f"WS-030 answers from Gi0/4; the reply leaves by Gi0/3 alone.")},
           '<tspan class="st-b">1</tspan> learn the source · <tspan class="st-b">2</tspan> unknown: flood · '
           '<tspan class="st-b">3</tspan> the reply is unicast')
    d.css = (ANIM_CSS + CSS).replace("$ACC", "var(--c2r-accent, #E8B04C)") + "\n" + tl.css()
    return d


CARDS = {
    "1": ("Gi0/1 · R1", PORTS[0][2], [
        ("MAC", MAC["Gi0/1"], "learned before this frame", False),
        ("in the table", "yes", "R1 has spoken recently", False),
        ("this frame", "a flooded copy", "not addressed to R1: dropped", True)]),
    "2": ("Gi0/2 · R2", PORTS[1][2], [
        ("MAC", MAC["Gi0/2"], "learned before this frame", False),
        ("in the table", "yes", "R2 has spoken recently", False),
        ("this frame", "a flooded copy", "not addressed to R2: dropped", True)]),
    "3": ("Gi0/3 · WS-014", PORTS[2][2], [
        ("MAC", MAC["Gi0/3"], "the frame's source", True),
        ("in the table", "learned now", "written as the frame arrives", True),
        ("this frame", "arrived here", "never sent back out this port", False),
        ("the reply", "leaves here", "the one port the reply uses", False)]),
    "4": ("Gi0/4 · WS-030", PORTS[3][2], [
        ("MAC", MAC["Gi0/4"], "the frame's destination", True),
        ("in the table", "no entry", "aged out: 5 minutes of silence", True),
        ("this frame", "a flooded copy", "the one copy that is wanted", False),
        ("the reply", "teaches the switch", "learned here, unicast from now", False)]),
}


def interactive():
    p = "slf-i-"
    ids = list(CARDS)
    ct, ch = 340, 176
    H = ct + ch + 20
    extra = """
    .node .link { transition: stroke 160ms ease; }
    .hit { fill: transparent; }"""
    d = Doc(SLUG, p, W, H, TITLE, DESC, "", role="group")
    drawing(d)
    # wrap each port group as a focusable node: re-emit the body with the port groups as nodes
    body = "\n".join(d.body)
    for i, (port, host, ip, mac) in enumerate(PORTS, start=1):
        grp = f'<g id="{p}port-{port[-1]}">'
        body = body.replace(grp, f'<g id="{p}node-{port[-1]}" class="node" tabindex="0" '
                                 f'aria-label="{port}, {host}, {ip}" aria-describedby="{p}detail-{port[-1]}">\n'
                                 f'    <rect class="hit" x="{PX[port] - 47}" y="{SY1 - 24}" width="94" height="{HY1 - SY1 + 26}"/>', 1)
    d.body = body.split("\n")
    idle(d, ct + ch / 2 + 4, "Hover a port, or Tab to it, to read what the switch knows about it.")
    d.add(f'<g id="{p}cards">')
    for k in ids:
        title, meta, rows = CARDS[k]
        d.add(card(p, k, PX[f"Gi0/{k}"], W, ct, ch, title, meta, rows), 0)
    d.add('</g>')
    d.css = interactive_css(p, ids, extra, CSS).replace("$ACC", "var(--c2r-accent, #E8B04C)")
    return d


def main():
    out = [animated().save(HERE / f"{SLUG}.svg"), interactive().save(HERE / f"{SLUG}.interactive.svg")]
    write_sidecar(HERE / f"{SLUG}.yaml", {
        "slug": SLUG,
        "title": TITLE,
        "tier": 2,
        "kind": "diagram",
        "treatment": "animated (note) + interactive (website)",
        "archetype": "D",
        "status": "draft",
        "created": "2026-09-26",                  # pinned: regenerating must not change the sidecar
        "author": "Claude (Crook2Root design system)",
        "replaces": "assets/networking/switch-learn-flood.png (Gemini, retired)",
        "files": [
            {"path": f"assets/networking/{SLUG}.svg", "variant": "animated", "viewbox": "0 0 720 386",
             "embedded_in_note": True},
            {"path": f"assets/networking/{SLUG}.interactive.svg", "variant": "interactive",
             "viewbox": f"0 0 720 {340 + 176 + 20}"},
            {"path": f"assets/networking/{SLUG}.py", "variant": "source"},
        ],
        "style": {"tokens": "docs/templates/c2r-tokens.css", "shared": "docs/scripts/c2rkit.py",
                  "territory_default": "foundations", "accent_only": True, "glow": False,
                  "narrow_variant": "not needed: drawn at 720 px, the note column",
                  "emphasis": "the port the frame arrived on, the three flooded copies, the learned row",
                  "resting_frame": "the flood (step 2), which is what the note's caption describes"},
        "used_in": [{"note": "Networking/Switching & the Link Layer/MAC Addressing & Switch Operation.md"}],
        "accessibility": {"animated": {"title_id": "slf-a-title", "desc_id": "slf-a-desc"},
                          "interactive": {"title_id": "slf-i-title", "desc_id": "slf-i-desc",
                                          "fields": "the four ports, keyboard focusable, each with a detail card"}},
        "facts": {
            "source": "the learn / forward / flood rules as the note states them; addresses from The Thread",
            "ports": "Gi0/1-Gi0/4 are VLAN 10 in `show vlan brief` (VLANs & Trunking)",
            "WS-014": f"{MAC['Gi0/3']} on Gi0/3, per the DHCP snooping binding table (Link Layer Security Controls)",
            "WS-030": f"{MAC['Gi0/4']} on Gi0/4, same source",
            "R1_R2": "the two VLAN 10 routers, 10.10.10.2 and 10.10.10.3 (Lab Topology, Routers on VLAN 10)",
            "verified": ("The generator runs the three rules over both frames and asserts the result: the first "
                         "frame is flooded to exactly Gi0/1, Gi0/2 and Gi0/4, and the reply leaves by Gi0/3 only."),
        },
        "regenerate": (f"python3 assets/networking/{SLUG}.py && python3 docs/scripts/svg-lint.py "
                       f"assets/networking/{SLUG}.svg assets/networking/{SLUG}.interactive.svg"),
    }, f"# Sidecar for assets/networking/{SLUG}.svg (+ .interactive.svg)\n"
       f"# Schema: docs/templates/Crook2Root Style Bible.md → \"Asset sidecars\"\n"
       f"# Written by {SLUG}.py: edit the generator, not this file.")
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

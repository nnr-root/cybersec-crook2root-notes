#!/usr/bin/env python3
"""archetypes.py — reference SVGs for diagram-library archetypes B, C, D and E.

Archetype A lives in build_2.py and is locked. This module reuses A's helpers
(svg_open, hatch_def, hx) and its verified CSS patterns — grouped `.hl` highlight
matching, a bottom detail drawer with a `.notch`, consolidated `.phase-N` keyframes,
keyboard `:focus`, hover/`data-paused` pause, and a reduced-motion `.summary` with
numbered `.badge`s — so every archetype behaves the same way.

    B  Sequence & protocol flow     TCP three-way handshake
    C  Memory & execution state     stack frame / buffer overflow
    D  Topology & attack graph      attacker -> dual-homed pivot -> internal target
    E  Cryptographic & bitwise      4-byte XOR: plaintext ^ key = ciphertext

Each returns (static, interactive, animated) SVG strings.
"""
from build_2 import svg_open, hatch_def, hx


def acc(kind):
    return {"amber": "var(--c2r-accent, #E8B04C)",
            "red": "var(--c2r-red, #F96040)",
            "violet": "var(--c2r-violet, #9B8CFF)"}[kind]


def open_svg(slug, w, h, title, desc, css, role="img"):
    s = svg_open(w, h, slug, title, desc, css)
    return s if role == "img" else s.replace('role="img"', f'role="{role}"', 1)


# --- shared CSS: the detail drawer (interactive) and the loop scaffold (animated) ---
# $ACC is replaced per archetype with the territory accent token.
CARD_CSS = """
    .node        { cursor: pointer; outline: none; transition: opacity 160ms ease; }
    .node .hl    { transition: stroke 160ms ease, fill-opacity 160ms ease; }
    .detail-card { opacity: 0; pointer-events: none; transition: opacity 160ms ease; }
    .card   { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-opacity: 0.45; stroke-width: 1; }
    .notch  { fill: var(--c2r-surface, #1B2026); }
    .k      { fill: var(--c2r-muted, #9BA3AF); font-size: 12.5px; }
    .v      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; }
    .g      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .g-hl   { fill: $ACC; font-size: 12.5px; font-weight: 500; }
    .c-t    { fill: var(--c2r-text, #E6E8EE); font-size: 14px; font-weight: 600; }
    .c-m    { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .rule-l { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .idle   { fill: var(--c2r-muted, #9BA3AF); font-size: 13px; }
    @media (prefers-reduced-motion: reduce) { .node, .node .hl, .detail-card { transition: none; } }"""

ANIM_CSS = """
    .badge   { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1; }
    .badge-n { fill: $ACC; font-size: 9.5px; font-weight: 600; }
    .bar     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .pip     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; }
    .pip-n   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 600; }
    .pip-ring{ fill: none; stroke: $ACC; stroke-width: 1.25; }
    .pip-fill{ fill: $ACC; }
    .pip-nd  { fill: var(--c2r-ground, #13171B); font-size: 11px; font-weight: 600; }
    .st      { fill: var(--c2r-text-soft, #C9CED6); font-size: 13px; }
    .st-b    { fill: var(--c2r-text, #E6E8EE); font-weight: 600; }"""


def drawer_css(p, ids, extra=""):
    """Interactive CSS: hover / keyboard focus / data-active opens one card, dims the rest.
    Every node's highlightable shape carries class `.hl` (the general form of A's
    `:is(.cell, .ghost)`), so all node kinds light up the same way."""
    show = ",\n    ".join(
        f"svg:has(#{p}node-{i}:hover) #{p}detail-{i},\n"
        f"    svg:not(:has(.node:hover)):has(#{p}node-{i}:focus) #{p}detail-{i},\n"
        f"    svg[data-active=\"{i}\"] #{p}detail-{i}" for i in ids)
    lit = ",\n    ".join(f"svg[data-active=\"{i}\"] #{p}node-{i} .hl" for i in ids)
    act = ", ".join(f'svg[data-active="{i}"] #{p}node-{i}' for i in ids)
    return f"""
    .node:hover .hl,
    svg:not(:has(.node:hover)) .node:focus .hl,
    {lit} {{ stroke: $ACC; }}
    svg:has(.node:hover) .node:not(:hover),
    svg:not(:has(.node:hover)):has(.node:focus) .node:not(:focus),
    svg[data-active] .node {{ opacity: 0.55; }}
    {act} {{ opacity: 1; }}
    {show} {{ opacity: 1; }}
    #{p}idle {{ transition: opacity 160ms ease; }}
    svg:has(.node:hover) #{p}idle, svg:has(.node:focus) #{p}idle, svg[data-active] #{p}idle {{ opacity: 0; }}
    {extra}"""


def card(p, cid, notch_x, w, ct, ch, title, meta, rows, x0=40):
    """A detail card in the bottom drawer, notch pointing up at its node."""
    x1 = w - x0
    o = [f'    <g id="{p}detail-{cid}" class="detail-card">',
         f'      <rect class="card" x="{x0 + .5}" y="{ct + .5}" width="{x1 - x0 - 1}" height="{ch - 1}" rx="8"/>',
         f'      <path class="notch" d="M{notch_x - 9:g} {ct + 1.5} L{notch_x:g} {ct - 8.5} L{notch_x + 9:g} {ct + 1.5} Z"/>',
         f'      <path class="card" d="M{notch_x - 9:g} {ct + .5} L{notch_x:g} {ct - 8.5} L{notch_x + 9:g} {ct + .5}" fill="none"/>',
         f'      <text class="c-t" x="{x0 + 22}" y="{ct + 32}">{title}</text>',
         f'      <text class="c-m mono" x="{x1 - 22}" y="{ct + 32}" text-anchor="end">{meta}</text>',
         f'      <line class="rule-l" x1="{x0 + 22}" y1="{ct + 48.5}" x2="{x1 - 22}" y2="{ct + 48.5}"/>']
    for r, (k, v, g, hl) in enumerate(rows):
        y = ct + 76 + r * 25
        o.append(f'      <text class="k" x="{x0 + 22}" y="{y}">{k}</text>')
        o.append(f'      <text class="v mono" x="{x0 + 150}" y="{y}">{v}</text>')
        if g:
            o.append(f'      <text class="{"g-hl" if hl else "g"}" x="{x0 + 350}" y="{y}">{g}</text>')
    o.append('    </g>')
    return "\n".join(o) + "\n"


def pips_bar(p, x0, w, bar_y, n):
    """The passive phase indicator: n numbered pips + a bar. Pip i completes at phase i."""
    o = [f'  <g id="{p}status">',
         f'    <rect class="bar" x="{x0 + .5}" y="{bar_y + .5}" width="{w - 2 * x0 - 1}" height="39" rx="8"/>']
    for i in range(1, n + 1):
        px, cy = x0 + 22 + (i - 1) * 28, bar_y + 20
        done = {k: f" phase-{k + 1}-fade" for k in range(1, n)}.get(i, "")
        o += [f'    <g id="{p}pip-{i}">',
              f'      <circle class="pip" cx="{px}" cy="{cy}" r="9"/>',
              f'      <text class="pip-n" x="{px}" y="{cy + 4}" text-anchor="middle">{i}</text>',
              f'      <circle class="pip-ring pip-done anim{done}" cx="{px}" cy="{cy}" r="9"/>',
              f'      <g class="pip-on anim phase-{i}-fade"><circle class="pip-fill" cx="{px}" cy="{cy}" r="9"/>'
              f'<text class="pip-nd" x="{px}" y="{cy + 4}" text-anchor="middle">{i}</text></g>',
              '    </g>']
    o.append('  </g>')
    return "\n".join(o) + "\n", x0 + 22 + (n - 1) * 28 + 26  # markup, x where the status text starts


def phase_keyframes(p, t, phases):
    """CSS for the shared phase-fade keyframes + pause + reduced-motion rest.
    `phases` maps a name (e.g. 'phase-1-fade') to a list of (time_s, opacity) points."""
    pct = lambda x: f"{100 * x / t:.2f}%"
    css = ["    /* Resting frame: summary + all pips complete (reduced motion, print). */",
           "    .status, .pip-on { opacity: 0; }",
           "    .pip-done, .mark, .summary { opacity: 1; }",
           "    @media (prefers-reduced-motion: no-preference) {",
           f"      .summary, #{p}pip-{len(phases) // 2 or 1}-todo {{ opacity: 0; }}",
           "      .summary { opacity: 0; }"]
    for name, pts in phases.items():
        frames = " ".join(f"{pct(x)} {{ opacity: {v}; }}" for x, v in pts)
        css.append(f"      @keyframes {p}{name} {{ {frames} }}")
        css.append(f"      .{name} {{ animation: {p}{name} {t:g}s ease-in-out infinite; }}")
    css.append("    }")
    css.append("    svg:hover .anim, svg[data-paused] .anim { animation-play-state: paused; }")
    return "\n".join(css)


# =====================================================================================
# Archetype B — Sequence & protocol flow: the TCP three-way handshake
# =====================================================================================
CLIENT = ("Client", "10.0.0.1")
SERVER = ("Server", "10.0.0.9:80")
# msg: id, label, direction (1 = client->server), flags, seq, ack, window, from_state, to_state, side
B_MSGS = [
    ("1", "SYN",     1, "SYN",     "1000", "—",  "64240", ("client", "CLOSED", "SYN-SENT")),
    ("2", "SYN-ACK", 0, "SYN ACK", "5000", "1001",    "65535", ("server", "LISTEN", "SYN-RCVD")),
    ("3", "ACK",     1, "ACK",     "1001", "5001",    "64240", ("client", "SYN-SENT", "ESTABLISHED")),
]
B_STATES = {  # side: list of (y, label, appears_after_phase)
    "client": [("CLOSED", 0), ("SYN-SENT", 1), ("ESTABLISHED", 3)],
    "server": [("LISTEN", 0), ("SYN-RCVD", 2), ("ESTABLISHED", 3)],
}


def _b_common(slug, css, role="img"):
    W, H, x0 = 900, 400, 40
    cx, sx = 250, 650                                  # client / server lifeline x
    top, y_msg = 118, [176, 250, 324]
    o = open_svg(slug, W, H, "The TCP three-way handshake", (
        "A TCP three-way handshake between a client (10.0.0.1) and a server on port 80. "
        "Message 1: the client sends SYN, seq 1000, moving from CLOSED to SYN-SENT. "
        "Message 2: the server replies SYN ACK, seq 5000 ack 1001, moving from LISTEN to SYN-RCVD. "
        "Message 3: the client sends ACK, seq 1001 ack 5001; both ends reach ESTABLISHED."), css, role)
    o += f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>\n'
    o += (f'  <text class="title" x="{x0}" y="42">TCP three-way handshake '
          f'<tspan class="sub" dx="8">SYN → SYN-ACK → ACK</tspan></text>\n')
    o += f'  <g id="{slug}-lanes">\n'
    for lx, (name, addr) in ((cx, CLIENT), (sx, SERVER)):
        o += f'    <rect class="node-box" x="{lx - 78}" y="{top - 40}" width="156" height="34" rx="6"/>\n'
        o += f'    <text class="lane-n" x="{lx}" y="{top - 23}" text-anchor="middle">{name}</text>\n'
        o += f'    <text class="lane-a mono" x="{lx}" y="{top - 9}" text-anchor="middle">{addr}</text>\n'
        o += f'    <line class="life" x1="{lx}" y1="{top}" x2="{lx}" y2="{H - 46}"/>\n'
    o += '  </g>\n'
    return o, W, H, x0, cx, sx, y_msg


def _b_states_markup(cx, sx, y_states, cls_of=lambda side, i: ""):
    o = ""
    for side, lx, anchor, dx in (("client", cx, "end", -90), ("server", sx, "start", 90)):
        for i, (label, after) in enumerate(B_STATES[side]):
            o += (f'    <text class="stlabel{cls_of(side, i)}" x="{lx + dx}" y="{y_states[side][i]}" '
                  f'text-anchor="{anchor}">{label}</text>\n')
    return o


def _b_arrow(mid, cx, sx, y, direction, label, extra_cls=""):
    a, b = (cx, sx) if direction else (sx, cx)
    head = f'M{b:g} {y} l{-9 if direction else 9} -4 v8 z'
    return (f'    <text class="msg-l mono" x="{(a + b) / 2:g}" y="{y - 8}" text-anchor="middle">{label}</text>\n'
            f'    <line class="arrow{extra_cls} hl" x1="{a + (12 if direction else -12):g}" y1="{y}" '
            f'x2="{b + (-12 if direction else 12):g}" y2="{y}"/>\n'
            f'    <path class="arrowhead{extra_cls}" d="{head}"/>\n')


# y positions of each side's state labels (aligned to the messages)
_B_YST = {"client": [150, 210, 360], "server": [150, 288, 360]}


def arch_b():
    # ---- static -----------------------------------------------------------------
    css = ("""
    .node-box { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .lane-n  { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .lane-a  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .life    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 4; }
    .arrow   { stroke: $ACC; stroke-width: 1.5; }
    .arrowhead { fill: $ACC; }
    .msg-l   { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .stlabel { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 500; }""").replace("$ACC", acc("amber"))
    o, W, H, x0, cx, sx, ym = _b_common("tcp-ref", css)
    o += '  <g id="tcp-ref-states">\n' + _b_states_markup(cx, sx, _B_YST) + '  </g>\n'
    o += '  <g id="tcp-ref-messages">\n'
    for (mid, label, d, *_), y in zip(B_MSGS, ym):
        o += _b_arrow(mid, cx, sx, y, d, label)
    o += '  </g>\n</svg>\n'
    static = o

    # ---- interactive ------------------------------------------------------------
    ids = [m[0] for m in B_MSGS]
    # hovering a message lights the state labels it changes (side + the "to" state index)
    st_extra = ""
    for m in B_MSGS:
        mid, side, to = m[0], m[7][0], m[7][2]
        idx = [i for i, (lab, _) in enumerate(B_STATES[side]) if lab == to][0]
        st_extra += (f"    svg:has(#tcp-int-node-{mid}:hover) .st-{side}-{idx},\n"
                     f"    svg[data-active=\"{mid}\"] .st-{side}-{idx} {{ fill: $ACC; font-weight: 600; }}\n")
    css = (CARD_CSS + """
    .node-box { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .lane-n  { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .lane-a  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .life    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 4; }
    .hit     { fill: transparent; }
    .arrow   { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .arrowhead { fill: $ACC; }
    .msg-l   { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .stlabel { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 500; transition: fill 160ms ease; }"""
        + drawer_css("tcp-int-", ids, st_extra)).replace("$ACC", acc("amber"))
    o, W, H, x0, cx, sx, ym = _b_common("tcp-int", css, role="group")
    def cls_of(side, i):
        return f" st-{side}-{i}"
    o += '  <g id="tcp-int-states">\n' + _b_states_markup(cx, sx, _B_YST, cls_of) + '  </g>\n'
    o += '  <g id="tcp-int-messages">\n'
    for (mid, label, d, flags, seq, ackv, win, tr), y in zip(B_MSGS, ym):
        a, b = (cx, sx) if d else (sx, cx)
        o += (f'    <g id="tcp-int-node-{mid}" class="node" tabindex="0" '
              f'aria-label="Message {mid}, {label}" aria-describedby="tcp-int-detail-{mid}">\n')
        o += "  " + _b_arrow(mid, cx, sx, y, d, label).replace("\n", "\n  ").rstrip() + "\n"
        o += f'      <rect class="hit" x="{min(a, b):g}" y="{y - 20}" width="{abs(b - a):g}" height="34"/>\n'
        o += '    </g>\n'
    o += '  </g>\n'
    o += (f'  <text id="tcp-int-idle" class="idle" x="{W / 2}" y="{H - 20}" text-anchor="middle">'
          f'Hover a message, or Tab to it, to read its flags and sequence numbers.</text>\n')
    ct, ch = 372, 172
    # cards render in a bottom drawer; move H down to fit
    o = o.replace(f'viewBox="0 0 {W} {H}"', f'viewBox="0 0 {W} {ct + ch + 20}"').replace(
        f'width="{W}" height="{H}"', f'width="{W}" height="{ct + ch + 20}"', 1)
    o = o.replace(f'<rect class="bg" width="{W}" height="{H}"', f'<rect class="bg" width="{W}" height="{ct + ch + 20}"')
    o = o.replace(f'class="idle" x="{W / 2}" y="{H - 20}"', f'class="idle" x="{W / 2}" y="{ct + ch / 2 + 4}"')
    o += '  <g id="tcp-int-cards">\n'
    for (mid, label, d, flags, seq, ackv, win, tr) in B_MSGS:
        notch = (cx + sx) / 2
        rows = [("flags", flags, "the bits that drive the state machine", True),
                ("seq", seq, "this end's sequence number", False),
                ("ack", ackv, "next byte expected from the peer" if ackv != "—" else "no ack on the first SYN", ackv != "—"),
                ("window", win, "bytes this end will accept", False),
                ("state", f"{tr[1]} → {tr[2]}", f"on the {tr[0]}", True)]
        o += card("tcp-int-", mid, notch, W, ct, ch, f"Message {mid} · {label}", "TCP segment", rows)
    o += '  </g>\n</svg>\n'
    interactive = o

    # ---- animated ---------------------------------------------------------------
    T = 9.0
    phases = {
        "phase-1-fade": [(0, 0), (0.3, 0), (0.6, 1), (2.6, 1), (2.9, 0), (T, 0)],
        "phase-2-fade": [(0, 0), (2.9, 0), (3.2, 1), (5.2, 1), (5.5, 0), (T, 0)],
        "phase-3-fade": [(0, 0), (5.5, 0), (5.8, 1), (8.4, 1), (8.7, 0), (T, 0)],
        "phase-2-hold": [(0, 0), (2.9, 0), (3.2, 1), (8.4, 1), (8.7, 0), (T, 0)],
        "phase-3-hold": [(0, 0), (5.5, 0), (5.8, 1), (8.4, 1), (8.7, 0), (T, 0)],
    }
    # token travel: each token is visible+moving only in its phase window
    tok = {}
    windows = [(0.6, 2.4), (3.2, 5.0), (5.8, 7.6)]
    for (mid, label, d, *_), (t0, t1) in zip(B_MSGS, windows):
        a, b = (cx, sx) if d else (sx, cx)
        pct = lambda x: f"{100 * x / T:.2f}%"
        tok[mid] = (f"      @keyframes tcp-anim-tok{mid} {{ 0%,{pct(t0)} {{ opacity:0; transform:translateX(0); }} "
                    f"{pct(t0 + 0.01)} {{ opacity:1; }} {pct(t1)} {{ opacity:1; transform:translateX({b - a:g}px); }} "
                    f"{pct(t1 + 0.2)},100% {{ opacity:0; transform:translateX({b - a:g}px); }} }}\n"
                    f"      .tok-{mid} {{ animation: tcp-anim-tok{mid} {T}s linear infinite; }}")
    st_css = phase_keyframes("tcp-anim-", T, phases)
    st_css = st_css.replace("    }\n    svg:hover", "".join("\n" + v for v in tok.values()) + "\n    }\n    svg:hover")
    css = (ANIM_CSS + """
    .node-box { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .lane-n  { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .lane-a  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .life    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 4; }
    .arrow   { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; fill: none; }
    .arrowhead { fill: var(--c2r-line-strong, #4A5160); }
    .msg-l   { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .stlabel { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 500; }
    .tok     { fill: $ACC; }
    .st      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }""" + "\n" + st_css).replace("$ACC", acc("amber"))
    o, W, H, x0, cx, sx, ym = _b_common("tcp-anim", css)
    o += '  <g id="tcp-anim-states">\n' + _b_states_markup(cx, sx, _B_YST) + '  </g>\n'
    o += '  <g id="tcp-anim-messages">\n'
    for (mid, label, d, *_), y in zip(B_MSGS, ym):
        o += _b_arrow(mid, cx, sx, y, d, label)
        a, b = (cx, sx) if d else (sx, cx)
        o += f'    <circle class="tok anim tok-{mid}" cx="{a + (12 if d else -12):g}" cy="{y}" r="5"/>\n'
    o += '  </g>\n'
    bar, sxb = pips_bar("tcp-anim-", x0, W, H - 46, 3)
    o += bar
    summ = ("<tspan class=\"st-b\">1</tspan> SYN · <tspan class=\"st-b\">2</tspan> SYN-ACK · "
            "<tspan class=\"st-b\">3</tspan> ACK → both ESTABLISHED")
    o += f'  <text class="summary st" x="{sxb}" y="{H - 46 + 25}">{summ}</text>\n'
    stat = {1: ("Client → Server.", " SYN, seq 1000. The client moves CLOSED → SYN-SENT."),
            2: ("Server → Client.", " SYN ACK, seq 5000 ack 1001. The server moves LISTEN → SYN-RCVD."),
            3: ("Client → Server.", " ACK, ack 5001. Both ends reach ESTABLISHED.")}
    for k in (1, 2, 3):
        o += (f'  <g id="tcp-anim-phase-{k}"><text class="status st anim phase-{k}-fade" x="{sxb}" y="{H - 46 + 25}">'
              f'<tspan class="st-b">{stat[k][0]}</tspan>{stat[k][1]}</text></g>\n')
    o += '</svg>\n'
    animated = o
    return static, interactive, animated


# =====================================================================================
# Archetype C — Memory & execution state: a stack frame overwritten by a buffer overflow
# =====================================================================================
# Slots top (high address) to bottom (low address). Writes into the buffer grow UP.
C_SLOTS = [  # id, name, address, size, holds, hl-on-overflow
    ("rip", "return address", "0x7fffffffe048", "8", "0x000000000040117d", True),
    ("rbp", "saved RBP", "0x7fffffffe040", "8", "0x00007fffffffe070", True),
    ("buf", "char buf[64]", "0x7fffffffe000", "64", "user input", False),
]
C_Y = {"rip": (132, 46), "rbp": (186, 46), "buf": (240, 96)}   # y, height


def _c_common(slug, css, role="img"):
    W, H, x0 = 900, 420, 40
    bx, bw = 300, 420
    o = open_svg(slug, W, H, "A stack frame overwritten by a buffer overflow", (
        "A 64-bit stack frame, high addresses at the top: an 8-byte return address at "
        "0x7fffffffe048, the 8-byte saved RBP below it, and a 64-byte buffer at 0x7fffffffe000 "
        "at the bottom. Writes into the buffer grow upward. When the input is longer than 64 bytes "
        "it overruns the saved RBP and overwrites the return address with 0x41414141, so the CPU "
        "returns into attacker-controlled memory."), css, role)
    o += f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>\n'
    o += (f'  <text class="title" x="{x0}" y="42">Stack frame &amp; buffer overflow '
          f'<tspan class="sub" dx="8">high addresses at the top · writes grow up</tspan></text>\n')
    # the "writes grow up" axis
    o += (f'  <path class="axis" d="M{bx - 26} {C_Y["buf"][0] + C_Y["buf"][1] - 6} V{C_Y["rip"][0] + 10} '
          f'l-4 8 m4 -8 l4 8"/>\n'
          f'  <text class="axis-t" x="{bx - 40}" y="{(C_Y["rip"][0] + C_Y["buf"][0]) / 2}" '
          f'transform="rotate(-90 {bx - 40} {(C_Y["rip"][0] + C_Y["buf"][0]) / 2})" text-anchor="middle">writes grow up</text>\n')
    return o, W, H, x0, bx, bw


def _c_slot_rects(bx, bw, skip_holds=()):
    o = ""
    for sid, name, addr, size, holds, _ in C_SLOTS:
        holds = "" if sid in skip_holds else holds
        y, h = C_Y[sid]
        o += (f'      <rect class="slot hl" x="{bx + .5}" y="{y + .5}" width="{bw - 1}" height="{h - 1}" rx="5"/>\n'
              f'      <text class="slot-n" x="{bx + 16}" y="{y + 20}">{name}</text>\n'
              f'      <text class="slot-v mono" x="{bx + 16}" y="{y + h - 12 if h > 60 else y + 36}">{holds}</text>\n'
              f'      <text class="slot-a mono" x="{bx + bw - 14}" y="{y + 20}" text-anchor="end">{addr}</text>\n'
              f'      <text class="slot-s mono" x="{bx + bw - 14}" y="{y + h - 12 if h > 60 else y + 36}" text-anchor="end">{size} B</text>\n')
    return o


def arch_c():
    A = acc("red")
    base = """
    .axis    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .axis-t  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .slot    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .slot-n  { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 500; }
    .slot-v  { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .slot-a  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .slot-s  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }"""

    # ---- static -----------------------------------------------------------------
    css = (base).replace("$ACC", A)
    o, W, H, x0, bx, bw = _c_common("mem-ref", css)
    o += '  <g id="mem-ref-slots">\n' + _c_slot_rects(bx, bw) + '  </g>\n</svg>\n'
    static = o

    # ---- interactive ------------------------------------------------------------
    ids = [s[0] for s in C_SLOTS]
    css = (CARD_CSS + base + drawer_css("mem-int-", ids)).replace("$ACC", A)
    o, W, H, x0, bx, bw = _c_common("mem-int", css, role="group")
    o += '  <g id="mem-int-slots">\n'
    for sid, name, addr, size, holds, _ in C_SLOTS:
        y, h = C_Y[sid]
        o += (f'    <g id="mem-int-node-{sid}" class="node" tabindex="0" aria-label="{name}, {size} bytes at {addr}" '
              f'aria-describedby="mem-int-detail-{sid}">\n')
        o += (f'      <rect class="slot hl" x="{bx + .5}" y="{y + .5}" width="{bw - 1}" height="{h - 1}" rx="5"/>\n'
              f'      <text class="slot-n" x="{bx + 16}" y="{y + 20}">{name}</text>\n'
              f'      <text class="slot-v mono" x="{bx + 16}" y="{y + h - 12 if h > 60 else y + 36}">{holds}</text>\n'
              f'      <text class="slot-a mono" x="{bx + bw - 14}" y="{y + 20}" text-anchor="end">{addr}</text>\n'
              f'      <text class="slot-s mono" x="{bx + bw - 14}" y="{y + h - 12 if h > 60 else y + 36}" text-anchor="end">{size} B</text>\n'
              '    </g>\n')
    o += '  </g>\n'
    ct, ch = 380, 166
    o = o.replace(f'viewBox="0 0 {W} {H}"', f'viewBox="0 0 {W} {ct + ch + 20}"').replace(
        f'width="{W}" height="{H}"', f'width="{W}" height="{ct + ch + 20}"', 1).replace(
        f'<rect class="bg" width="{W}" height="{H}"', f'<rect class="bg" width="{W}" height="{ct + ch + 20}"')
    o += (f'  <text id="mem-int-idle" class="idle" x="{W / 2}" y="{ct + ch / 2 + 4}" text-anchor="middle">'
          f'Hover a slot, or Tab to it, to read its address and what it holds.</text>\n')
    o += '  <g id="mem-int-cards">\n'
    C_ROWS = {
        "rip": [("address", "0x7fffffffe048", "highest of the three", False),
                ("size", "8 bytes", "one 64-bit pointer", False),
                ("holds", "0x40117d", "where the CPU resumes after ret", False),
                ("if overwritten", "control flow", "the attacker chooses the next instruction", True)],
        "rbp": [("address", "0x7fffffffe040", "just below the return address", False),
                ("size", "8 bytes", "the caller's frame pointer", False),
                ("holds", "0x7fffffffe070", "restored into RBP on leave", False),
                ("if overwritten", "frame confusion", "locals resolve against a bad base", True)],
        "buf": [("address", "0x7fffffffe000", "lowest of the three", False),
                ("size", "64 bytes", "char buf[64]", False),
                ("holds", "user input", "filled by e.g. gets(buf)", False),
                ("danger", "no bounds check", "byte 65 lands in saved RBP", True)],
    }
    for sid, name, addr, size, holds, _ in C_SLOTS:
        y, h = C_Y[sid]
        o += card("mem-int-", sid, bx + bw / 2, W, ct, ch, name, f"{size} B · {addr}", C_ROWS[sid])
    o += '  </g>\n</svg>\n'
    interactive = o

    # ---- animated ---------------------------------------------------------------
    T = 9.0
    bufY, bufH = C_Y["buf"]
    rbpY, rbpH = C_Y["rbp"]
    ripY, ripH = C_Y["rip"]
    phases = {
        "phase-1-fade": [(0, 0), (0.3, 0), (0.6, 1), (2.6, 1), (2.9, 0), (T, 0)],
        "phase-2-fade": [(0, 0), (2.9, 0), (3.2, 1), (5.4, 1), (5.7, 0), (T, 0)],
        "phase-3-fade": [(0, 0), (5.7, 0), (6.0, 1), (8.4, 1), (8.7, 0), (T, 0)],
        "phase-2-hold": [(0, 0), (2.9, 0), (3.2, 1), (8.4, 1), (8.7, 0), (T, 0)],
        "phase-3-hold": [(0, 0), (5.7, 0), (6.0, 1), (8.4, 1), (8.7, 0), (T, 0)],
        "rip-before": [(0, 1), (5.7, 1), (6.0, 0), (8.7, 0), (T, 1)],
    }
    pct = lambda x: f"{100 * x / T:.2f}%"
    grow = (f"      @keyframes mem-anim-grow {{ 0%,{pct(0.6)} {{ transform: scaleY(0); }} "
            f"{pct(2.6)},{pct(8.4)} {{ transform: scaleY(1); }} {pct(8.7)},100% {{ transform: scaleY(0); }} }}\n"
            f"      .fill-buf {{ transform-box: fill-box; transform-origin: bottom; animation: mem-anim-grow {T}s ease-in-out infinite; }}")
    st_css = phase_keyframes("mem-anim-", T, phases).replace(
        "    }\n    svg:hover", grow + "\n    }\n    svg:hover")
    css = (ANIM_CSS + base + """
    .fill    { fill: $ACC; fill-opacity: 0.22; }
    .fill-r  { fill: $ACC; fill-opacity: 0.34; }
    .aaaa    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .st      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }""" + "\n" + st_css).replace("$ACC", A)
    o, W, H2, x0, bx, bw = _c_common("mem-anim", css)
    H2 = 420
    o += '  <g id="mem-anim-slots">\n' + _c_slot_rects(bx, bw, skip_holds={"rip"}) + '  </g>\n'
    o += '  <g id="mem-anim-fills">\n'
    o += f'    <rect class="fill anim fill-buf" x="{bx + 3}" y="{bufY + 3}" width="{bw - 6}" height="{bufH - 6}" rx="3"/>\n'
    o += f'    <rect class="fill anim phase-2-hold" x="{bx + 3}" y="{rbpY + 3}" width="{bw - 6}" height="{rbpH - 6}" rx="3"/>\n'
    o += f'    <rect class="fill-r anim phase-3-hold" x="{bx + 3}" y="{ripY + 3}" width="{bw - 6}" height="{ripH - 6}" rx="3"/>\n'
    o += (f'    <text class="slot-v mono anim rip-before" x="{bx + 16}" y="{ripY + 36}">0x000000000040117d</text>\n')
    o += (f'    <text class="aaaa mono anim phase-3-hold" x="{bx + 16}" y="{ripY + 36}">41 41 41 41 41 41 41 41</text>\n')
    o += '  </g>\n'
    bar, sxb = pips_bar("mem-anim-", x0, W, H2 - 46, 3)
    o += bar
    summ = ("<tspan class=\"st-b\">1</tspan> buf fills · <tspan class=\"st-b\">2</tspan> overruns saved RBP · "
            "<tspan class=\"st-b\">3</tspan> return address → 0x41414141")
    o += f'  <text class="summary st" x="{sxb}" y="{H2 - 46 + 25}">{summ}</text>\n'
    stat = {1: ("Normal write.", " Input fills char buf[64] from the bottom up."),
            2: ("Overflow.", " Past 64 bytes, the write overruns the saved RBP: no bounds check."),
            3: ("Takeover.", " The return address becomes 0x41414141; ret jumps into attacker memory.")}
    for k in (1, 2, 3):
        o += (f'  <g id="mem-anim-phase-{k}"><text class="status st anim phase-{k}-fade" x="{sxb}" y="{H2 - 46 + 25}">'
              f'<tspan class="st-b">{stat[k][0]}</tspan>{stat[k][1]}</text></g>\n')
    o += '</svg>\n'
    animated = o
    return static, interactive, animated


# =====================================================================================
# Archetype D — Topology & attack graph: attacker -> dual-homed pivot -> internal target
# =====================================================================================
D_NODES = [  # id, x, role, ip, ports, status, hl
    ("attacker", 150, "Attacker", "10.10.14.5", "—", "you"),
    ("pivot", 460, "Dual-homed pivot", "10.10.14.20 / 172.16.5.10", "22, 80", "compromised"),
    ("target", 770, "Internal target", "172.16.5.50", "445, 3389", "the goal"),
]
D_NW, D_NH, D_YMID = 156, 78, 214
D_FW = 612                                             # firewall / subnet boundary x


def _d_common(slug, css, role="img"):
    W, H, x0 = 920, 372, 40
    by = D_YMID - D_NH / 2
    o = open_svg(slug, W, H, "Pivoting from an attacker host to an internal target", (
        "A three-node network. The attacker at 10.10.14.5 can reach a dual-homed pivot "
        "(10.10.14.20 on the external subnet, 172.16.5.10 on the internal one), which it has "
        "compromised. The pivot can reach the internal target 172.16.5.50 on ports 445 and 3389. "
        "A firewall separates the two subnets, so the attacker cannot reach the target directly; "
        "that path is dropped. The route to the target runs only through the pivot."), css, role)
    o += f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>\n'
    o += (f'  <text class="title" x="{x0}" y="42">Pivoting to an internal target '
          f'<tspan class="sub" dx="8">the only route in runs through the pivot</tspan></text>\n')
    # subnet zones + firewall
    o += f'  <text class="zone mono" x="{x0}" y="{D_YMID + 88}">external · 10.10.14.0/24</text>\n'
    o += f'  <text class="zone mono" x="{W - x0}" y="{D_YMID + 88}" text-anchor="end">internal · 172.16.5.0/24</text>\n'
    o += f'  <line class="fw" x1="{D_FW}" y1="96" x2="{D_FW}" y2="{D_YMID + 70}"/>\n'
    o += f'  <text class="fw-t" x="{D_FW}" y="90" text-anchor="middle">firewall</text>\n'
    return o, W, H, x0, by


def _d_edge(x1, x2, y, label, cls="edge", dash="", lx=None):
    d = f'M{x1:g} {y} l-9 -4 v8 z' if x2 < x1 else f'M{x2:g} {y} l9 -4 v8 z'
    tx = (x1 + x2) / 2 if lx is None else lx
    return (f'    <line class="{cls}" x1="{x1:g}" y1="{y}" x2="{x2:g}" y2="{y}"{dash}/>\n'
            f'    <path class="{cls}-h" d="{d}"/>\n'
            f'    <text class="edge-l" x="{tx:g}" y="{y - 9}" text-anchor="middle">{label}</text>\n')


def _d_node_box(nid, x, role, ip, ports, status, by, interactive=False):
    left = x - D_NW / 2
    inner = (f'      <rect class="hostbox hl" x="{left + .5}" y="{by + .5}" width="{D_NW - 1}" height="{D_NH - 1}" rx="7"/>\n'
             f'      <text class="host-r" x="{x}" y="{by + 22}" text-anchor="middle">{role}</text>\n'
             f'      <text class="host-ip mono" x="{x}" y="{by + 40}" text-anchor="middle">{ip}</text>\n'
             f'      <text class="host-s mono" x="{x}" y="{by + 61}" text-anchor="middle">{status}</text>\n')
    if interactive:
        return (f'    <g id="net-int-node-{nid}" class="node" tabindex="0" aria-label="{role}, {ip}" '
                f'aria-describedby="net-int-detail-{nid}">\n{inner}    </g>\n')
    return f'    <g>\n{inner}    </g>\n'


def arch_d():
    A = acc("red")
    base = """
    .zone    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .fw      { stroke: $ACC; stroke-width: 1.25; stroke-dasharray: 4 4; }
    .fw-t    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .hostbox { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .host-r  { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .host-ip { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .host-s  { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .edge    { stroke: $ACC; stroke-width: 1.5; }
    .edge-h  { fill: $ACC; }
    .drop    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; stroke-dasharray: 5 4; fill: none; }
    .drop-h  { fill: var(--c2r-line-strong, #4A5160); }
    .edge-l  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 3px; stroke-linejoin: round; }
    .drop-x  { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.75; stroke-linecap: round; }"""
    ax, px, tx = (n[1] for n in D_NODES)
    e1 = (ax + D_NW / 2, px - D_NW / 2)
    e2 = (px + D_NW / 2, tx - D_NW / 2)
    drop_y = 128

    # ---- static -----------------------------------------------------------------
    css = base.replace("$ACC", A)
    o, W, H, x0, by = _d_common("net-ref", css)
    o += '  <g id="net-ref-edges">\n'
    o += _d_edge(*e1, D_YMID, "SSH 22 · allowed")
    o += _d_edge(*e2, D_YMID, "SMB 445 · via pivot")
    # dropped direct path
    o += (f'    <path class="drop" d="M{ax} {by} V{drop_y} H{tx} V{by}"/>\n'
          f'    <text class="edge-l" x="{(ax + tx) / 2:g}" y="{drop_y - 8}" text-anchor="middle">direct · dropped at the firewall</text>\n'
          f'    <path class="drop-x" d="M{D_FW - 6} {drop_y - 6} l12 12 m0 -12 l-12 12"/>\n')
    o += '  </g>\n  <g id="net-ref-nodes">\n'
    for nid, x, role, ip, ports, status in D_NODES:
        o += _d_node_box(nid, x, role, ip, ports, status, by)
    o += '  </g>\n</svg>\n'
    static = o

    # ---- interactive ------------------------------------------------------------
    ids = [n[0] for n in D_NODES]
    css = (CARD_CSS + base + drawer_css("net-int-", ids)).replace("$ACC", A)
    o, W, H, x0, by = _d_common("net-int", css, role="group")
    o += '  <g id="net-int-edges">\n'
    o += _d_edge(*e1, D_YMID, "SSH 22 · allowed")
    o += _d_edge(*e2, D_YMID, "SMB 445 · via pivot")
    o += (f'    <path class="drop" d="M{ax} {by} V{drop_y} H{tx} V{by}"/>\n'
          f'    <text class="edge-l" x="{(ax + tx) / 2:g}" y="{drop_y - 8}" text-anchor="middle">direct · dropped at the firewall</text>\n'
          f'    <path class="drop-x" d="M{D_FW - 6} {drop_y - 6} l12 12 m0 -12 l-12 12"/>\n')
    o += '  </g>\n  <g id="net-int-nodes">\n'
    for nid, x, role, ip, ports, status in D_NODES:
        o += _d_node_box(nid, x, role, ip, ports, status, by, interactive=True)
    o += '  </g>\n'
    ct, ch = 330, 168
    o = o.replace(f'viewBox="0 0 {W} {H}"', f'viewBox="0 0 {W} {ct + ch + 20}"').replace(
        f'width="{W}" height="{H}"', f'width="{W}" height="{ct + ch + 20}"', 1).replace(
        f'<rect class="bg" width="{W}" height="{H}"', f'<rect class="bg" width="{W}" height="{ct + ch + 20}"')
    o += (f'  <text id="net-int-idle" class="idle" x="{W / 2}" y="{ct + ch / 2 + 4}" text-anchor="middle">'
          f'Hover a host, or Tab to it, to read its ports, status and routes.</text>\n')
    D_ROWS = {
        "attacker": [("interface", "10.10.14.5", "external subnet only", False),
                     ("open ports", "—", "nothing listening here", False),
                     ("status", "controlled", "your starting foothold", False),
                     ("reaches", "the pivot", "10.10.14.20 on SSH 22", True)],
        "pivot": [("interfaces", "10.10.14.20 / 172.16.5.10", "one foot in each subnet", True),
                  ("open ports", "22, 80", "reached from the attacker", False),
                  ("status", "compromised", "the bridge between subnets", True),
                  ("reaches", "the target", "172.16.5.50 on SMB 445", True)],
        "target": [("interface", "172.16.5.50", "internal subnet only", False),
                   ("open ports", "445, 3389", "SMB, RDP", False),
                   ("status", "the goal", "not yet reached", False),
                   ("reachable", "via the pivot", "the firewall drops the direct path", True)],
    }
    o += '  <g id="net-int-cards">\n'
    for nid, x, role, ip, ports, status in D_NODES:
        o += card("net-int-", nid, x, W, ct, ch, role, ip, D_ROWS[nid])
    o += '  </g>\n</svg>\n'
    interactive = o

    # ---- animated ---------------------------------------------------------------
    T = 9.0
    phases = {
        "phase-1-fade": [(0, 0), (0.3, 0), (0.6, 1), (2.6, 1), (2.9, 0), (T, 0)],
        "phase-2-fade": [(0, 0), (2.9, 0), (3.2, 1), (5.4, 1), (5.7, 0), (T, 0)],
        "phase-3-fade": [(0, 0), (5.7, 0), (6.0, 1), (8.4, 1), (8.7, 0), (T, 0)],
        "phase-2-hold": [(0, 0), (2.9, 0), (3.2, 1), (8.4, 1), (8.7, 0), (T, 0)],
        "phase-3-hold": [(0, 0), (5.7, 0), (6.0, 1), (8.4, 1), (8.7, 0), (T, 0)],
    }
    pct = lambda x: f"{100 * x / T:.2f}%"
    win = [(0.6, 2.4), (3.2, 5.0)]
    toks = []
    for i, ((sx, ex), (t0, t1)) in enumerate(zip([e1, e2], win), start=1):
        toks.append(f"      @keyframes net-anim-p{i} {{ 0%,{pct(t0)} {{ opacity:0; transform:translateX(0); }} "
                    f"{pct(t0 + 0.01)} {{ opacity:1; }} {pct(t1)} {{ opacity:1; transform:translateX({ex - sx:g}px); }} "
                    f"{pct(t1 + 0.2)},100% {{ opacity:0; transform:translateX({ex - sx:g}px); }} }}\n"
                    f"      .tok-p{i} {{ animation: net-anim-p{i} {T}s linear infinite; }}")
    # dropped attempt: token from attacker to the firewall, then stop
    dt0, dt1 = 6.0, 7.2
    toks.append(f"      @keyframes net-anim-drop {{ 0%,{pct(dt0)} {{ opacity:0; transform:translateX(0); }} "
                f"{pct(dt0 + 0.01)} {{ opacity:1; }} {pct(dt1)},{pct(8.4)} {{ opacity:1; transform:translateX({D_FW - ax:g}px); }} "
                f"{pct(8.7)},100% {{ opacity:0; transform:translateX({D_FW - ax:g}px); }} }}\n"
                f"      .tok-drop {{ animation: net-anim-drop {T}s ease-out infinite; }}")
    st_css = phase_keyframes("net-anim-", T, phases).replace(
        "    }\n    svg:hover", "".join("\n" + t for t in toks) + "\n    }\n    svg:hover")
    css = (ANIM_CSS + base + """
    .tok     { fill: $ACC; }
    .st      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }""" + "\n" + st_css).replace("$ACC", A)
    o, W, H2, x0, by = _d_common("net-anim", css)
    H2 = 372
    o += '  <g id="net-anim-edges">\n'
    o += _d_edge(*e1, D_YMID, "SSH 22 · allowed")
    o += _d_edge(*e2, D_YMID, "SMB 445 · via pivot")
    o += (f'    <path class="drop" d="M{ax} {by} V{drop_y} H{tx} V{by}"/>\n'
          f'    <text class="edge-l" x="{(ax + tx) / 2:g}" y="{drop_y - 8}" text-anchor="middle">direct · dropped at the firewall</text>\n'
          f'    <path class="drop-x anim phase-3-hold" d="M{D_FW - 6} {drop_y - 6} l12 12 m0 -12 l-12 12"/>\n')
    o += '  </g>\n  <g id="net-anim-nodes">\n'
    for nid, x, role, ip, ports, status in D_NODES:
        o += _d_node_box(nid, x, role, ip, ports, status, by)
    o += '  </g>\n  <g id="net-anim-tokens">\n'
    o += f'    <circle class="tok anim tok-p1" cx="{e1[0]:g}" cy="{D_YMID}" r="5"/>\n'
    o += f'    <circle class="tok anim tok-p2" cx="{e2[0]:g}" cy="{D_YMID}" r="5"/>\n'
    o += f'    <circle class="tok anim tok-drop" cx="{ax}" cy="{drop_y}" r="5"/>\n'
    o += '  </g>\n'
    bar, sxb = pips_bar("net-anim-", x0, W, H2 - 46, 3)
    o += bar
    summ = ("<tspan class=\"st-b\">1</tspan> reach the pivot · <tspan class=\"st-b\">2</tspan> pivot → target · "
            "<tspan class=\"st-b\">3</tspan> direct path dropped")
    o += f'  <text class="summary st" x="{sxb}" y="{H2 - 46 + 25}">{summ}</text>\n'
    stat = {1: ("Foothold.", " The attacker reaches the pivot on SSH 22 and compromises it."),
            2: ("Lateral.", " From the pivot, 172.16.5.50 is reachable on SMB 445."),
            3: ("Segmented.", " A direct attacker → target packet is dropped at the firewall.")}
    for k in (1, 2, 3):
        o += (f'  <g id="net-anim-phase-{k}"><text class="status st anim phase-{k}-fade" x="{sxb}" y="{H2 - 46 + 25}">'
              f'<tspan class="st-b">{stat[k][0]}</tspan>{stat[k][1]}</text></g>\n')
    o += '</svg>\n'
    animated = o
    return static, interactive, animated


# =====================================================================================
# Archetype E — Cryptographic & bitwise: a 4-byte XOR (plaintext ^ key = ciphertext)
# =====================================================================================
E_PT  = b"root"
E_KEY = b"C2R!"
E_CT  = bytes(p ^ k for p, k in zip(E_PT, E_KEY))
# real instance, asserted: XOR is its own inverse, so key(ciphertext) recovers plaintext
assert bytes(c ^ k for c, k in zip(E_CT, E_KEY)) == E_PT
assert len(E_PT) == len(E_KEY) == len(E_CT) == 4

E_LX, E_CW, E_GAP = 234, 96, 16                 # first column x, cell width, gap
E_COLW = E_CW + E_GAP
E_PT_Y, E_KEY_Y, E_CT_Y = 128, 196, 286         # row-top y for plaintext / key / ciphertext
E_RH = 46                                        # cell height
E_RULEY = E_CT_Y - 22                            # arithmetic rule between key and ciphertext


def _e_colx(i):
    return E_LX + i * E_COLW


def _bits(x):
    return f"{x >> 4:04b} {x & 15:04b}"


def _pc(b):
    return f"'{chr(b)}'" if 32 <= b < 127 else "·"


def _e_cell(i, y, byte, cls="cell"):
    x = _e_colx(i)
    cx = x + E_CW / 2
    return (f'      <rect class="{cls} hl" x="{x + .5}" y="{y + .5}" width="{E_CW - 1}" height="{E_RH - 1}" rx="6"/>\n'
            f'      <text class="e-hex mono" x="{cx}" y="{y + 22}" text-anchor="middle">0x{byte:02x}</text>\n'
            f'      <text class="e-ch mono" x="{cx}" y="{y + 38}" text-anchor="middle">{_pc(byte)}</text>\n')


def _e_common(slug, css, role="img"):
    W, H, x0 = 900, 380, 40
    o = open_svg(slug, W, H, "A four-byte XOR cipher", (
        "A four-byte XOR: the plaintext bytes 0x72 0x6f 0x6f 0x74 (\"root\") are XORed with the "
        "repeating key 0x43 0x32 0x52 0x21 (\"C2R!\") to give the ciphertext 0x31 0x5d 0x3d 0x55. "
        "In each column the ciphertext bit is 1 exactly where the plaintext and key bits differ, so "
        "XORing the ciphertext with the same key returns the plaintext: XOR is its own inverse."), css, role)
    o += f'  <rect class="bg" width="{W}" height="{H}" rx="8"/>\n'
    o += (f'  <text class="title" x="{x0}" y="42">Four-byte XOR cipher '
          f'<tspan class="sub" dx="8">plaintext ⊕ key = ciphertext</tspan></text>\n')
    right = _e_colx(3) + E_CW
    o += f'  <g id="{slug}-frame">\n'
    # row labels + operator glyphs
    o += f'    <text class="e-lbl" x="{E_LX - 22}" y="{E_PT_Y + 27}" text-anchor="end">plaintext</text>\n'
    o += f'    <text class="e-lbl" x="{E_LX - 22}" y="{E_KEY_Y + 27}" text-anchor="end">key</text>\n'
    o += f'    <text class="e-lbl" x="{E_LX - 22}" y="{E_CT_Y + 27}" text-anchor="end">ciphertext</text>\n'
    o += f'    <text class="e-op" x="{E_LX - 148}" y="{E_KEY_Y + 30}">⊕</text>\n'
    o += f'    <text class="e-op" x="{E_LX - 148}" y="{E_CT_Y + 30}">=</text>\n'
    o += f'    <line class="e-rule" x1="{E_LX}" y1="{E_RULEY}" x2="{right}" y2="{E_RULEY}"/>\n'
    o += f'    <text class="e-ascii mono" x="{E_LX - 22}" y="{E_PT_Y - 14}" text-anchor="end">"root"</text>\n'
    o += f'    <text class="e-ascii mono" x="{E_LX - 22}" y="{E_KEY_Y - 12}" text-anchor="end">"C2R!"</text>\n'
    # column index ticks
    for i in range(4):
        o += (f'    <text class="e-idx mono" x="{_e_colx(i) + E_CW / 2}" y="{E_PT_Y - 14}" '
              f'text-anchor="middle">byte {i + 1}</text>\n')
    o += '  </g>\n'
    # plaintext + key rows (identical in every treatment)
    o += f'  <g id="{slug}-inputs">\n'
    for i in range(4):
        o += _e_cell(i, E_PT_Y, E_PT[i])
    for i in range(4):
        o += _e_cell(i, E_KEY_Y, E_KEY[i])
    o += '  </g>\n'
    return o, W, H, x0


def arch_e():
    A = acc("violet")
    base = """
    .e-lbl   { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .e-op    { fill: var(--c2r-muted, #9BA3AF); font-size: 20px; }
    .e-rule  { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .e-ascii { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .e-idx   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .e-hex   { fill: var(--c2r-text, #E6E8EE); font-size: 15px; font-weight: 500; }
    .e-ch    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .out     { fill: $ACC; fill-opacity: 0.09; stroke: $ACC; stroke-opacity: 0.55; }"""

    ids = [str(i) for i in range(4)]

    # ---- static -----------------------------------------------------------------
    css = base.replace("$ACC", A)
    o, W, H, x0 = _e_common("xor-ref", css)
    o += '  <g id="xor-ref-out">\n'
    for i in range(4):
        o += _e_cell(i, E_CT_Y, E_CT[i], cls="cell out")
    o += '  </g>\n</svg>\n'
    static = o

    # ---- interactive ------------------------------------------------------------
    css = (CARD_CSS + base + drawer_css("xor-int-", ids)).replace("$ACC", A)
    o, W, H, x0 = _e_common("xor-int", css, role="group")
    o += '  <g id="xor-int-cols">\n'
    for i in range(4):
        cx = _e_colx(i)
        o += (f'    <g id="xor-int-node-{i}" class="node" tabindex="0" '
              f'aria-label="byte {i + 1}: 0x{E_PT[i]:02x} xor 0x{E_KEY[i]:02x} equals 0x{E_CT[i]:02x}" '
              f'aria-describedby="xor-int-detail-{i}">\n')
        o += f'      <rect class="hit" x="{cx}" y="{E_PT_Y}" width="{E_CW}" height="{E_CT_Y + E_RH - E_PT_Y}" rx="6" fill="transparent"/>\n'
        # the column's three cells carry .hl so the whole column lights together
        for y, val, cls in ((E_PT_Y, E_PT[i], "cell"), (E_KEY_Y, E_KEY[i], "cell"),
                            (E_CT_Y, E_CT[i], "cell out")):
            ccx = cx + E_CW / 2
            o += (f'      <rect class="{cls} hl" x="{cx + .5}" y="{y + .5}" width="{E_CW - 1}" height="{E_RH - 1}" rx="6"/>\n'
                  f'      <text class="e-hex mono" x="{ccx}" y="{y + 22}" text-anchor="middle">0x{val:02x}</text>\n'
                  f'      <text class="e-ch mono" x="{ccx}" y="{y + 38}" text-anchor="middle">{_pc(val)}</text>\n')
        o += '    </g>\n'
    o += '  </g>\n'
    ct, ch = 360, 150
    o = o.replace(f'viewBox="0 0 {W} {H}"', f'viewBox="0 0 {W} {ct + ch + 20}"').replace(
        f'width="{W}" height="{H}"', f'width="{W}" height="{ct + ch + 20}"', 1).replace(
        f'<rect class="bg" width="{W}" height="{H}"', f'<rect class="bg" width="{W}" height="{ct + ch + 20}"')
    o += (f'  <text id="xor-int-idle" class="idle" x="{W / 2}" y="{ct + ch / 2 + 4}" text-anchor="middle">'
          f'Hover a byte column, or Tab to it, to see the bitwise XOR.</text>\n')
    o += '  <g id="xor-int-cards">\n'
    for i in range(4):
        rows = [("plaintext", _bits(E_PT[i]), f"0x{E_PT[i]:02x}  {_pc(E_PT[i])}", False),
                ("key", _bits(E_KEY[i]), f"0x{E_KEY[i]:02x}  {_pc(E_KEY[i])}", False),
                ("ciphertext", _bits(E_CT[i]), f"0x{E_CT[i]:02x}  {_pc(E_CT[i])}", True)]
        o += card("xor-int-", str(i), _e_colx(i) + E_CW / 2, W, ct, ch, f"Byte {i + 1}",
                  f"0x{E_CT[i]:02x} = 0x{E_PT[i]:02x} ⊕ 0x{E_KEY[i]:02x}", rows)
    o += '  </g>\n</svg>\n'
    interactive = o

    # ---- animated ---------------------------------------------------------------
    T = 9.0
    phases = {
        "phase-1-fade": [(0, 0), (0.3, 0), (0.6, 1), (2.6, 1), (2.9, 0), (T, 0)],
        "phase-2-fade": [(0, 0), (2.9, 0), (3.2, 1), (5.4, 1), (5.7, 0), (T, 0)],
        "phase-3-fade": [(0, 0), (5.7, 0), (6.0, 1), (8.4, 1), (8.7, 0), (T, 0)],
        "phase-3-hold": [(0, 0), (5.7, 0), (6.0, 1), (8.4, 1), (8.7, 0), (T, 0)],
    }
    pct = lambda x: f"{100 * x / T:.2f}%"
    dx = 3 * E_COLW
    scan = (f"      @keyframes xor-anim-scan {{ 0%,{pct(3.0)} {{ opacity:0; transform:translateX(0); }} "
            f"{pct(3.2)} {{ opacity:1; transform:translateX(0); }} "
            f"{pct(5.4)} {{ opacity:1; transform:translateX({dx:g}px); }} "
            f"{pct(5.6)},100% {{ opacity:0; transform:translateX({dx:g}px); }} }}\n"
            f"      .mv-scan {{ animation: xor-anim-scan {T}s ease-in-out infinite; }}")
    st_css = phase_keyframes("xor-anim-", T, phases).replace(
        "    }\n    svg:hover", scan + "\n    }\n    svg:hover")
    css = (ANIM_CSS + base + """
    .scan    { fill: $ACC; fill-opacity: 0.14; stroke: $ACC; stroke-opacity: 0.5; stroke-width: 1; }
    .st      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }""" + "\n" + st_css).replace("$ACC", A)
    o, W, H2, x0 = _e_common("xor-anim", css)
    H2 = 400
    o = o.replace('viewBox="0 0 900 380"', 'viewBox="0 0 900 400"').replace(
        'width="900" height="380"', 'width="900" height="400"', 1).replace(
        '<rect class="bg" width="900" height="380"', '<rect class="bg" width="900" height="400"')
    # the XOR sweep bar (the one moving part)
    o += (f'  <rect id="xor-anim-scan" class="scan anim mv-scan" x="{_e_colx(0) - 2}" y="{E_PT_Y - 6}" '
          f'width="{E_CW + 4}" height="{E_CT_Y + E_RH - E_PT_Y + 12}" rx="7"/>\n')
    # ciphertext row emerges at phase 3
    o += '  <g class="anim phase-3-fade" id="xor-anim-out">\n'
    for i in range(4):
        o += _e_cell(i, E_CT_Y, E_CT[i], cls="cell out")
    o += '  </g>\n'
    bar, sxb = pips_bar("xor-anim-", x0, W, H2 - 46, 3)
    o += bar
    summ = ("<tspan class=\"st-b\">1</tspan> load bytes · <tspan class=\"st-b\">2</tspan> XOR each column · "
            "<tspan class=\"st-b\">3</tspan> emit ciphertext")
    o += f'  <text class="summary st" x="{sxb}" y="{H2 - 46 + 25}">{summ}</text>\n'
    stat = {1: ("Load.", " Plaintext \"root\" and repeating key \"C2R!\" line up column by column."),
            2: ("Combine.", " Each column XORs to 1 exactly where its plaintext and key bits differ."),
            3: ("Emit.", " The ciphertext 0x31 0x5d 0x3d 0x55 falls out; the same key reverses it.")}
    for k in (1, 2, 3):
        o += (f'  <g id="xor-anim-phase-{k}"><text class="status st anim phase-{k}-fade" x="{sxb}" y="{H2 - 46 + 25}">'
              f'<tspan class="st-b">{stat[k][0]}</tspan>{stat[k][1]}</text></g>\n')
    o += '</svg>\n'
    animated = o
    return static, interactive, animated

#!/usr/bin/env python3
"""dot1x-port-admission — a closed port, an EAP-TLS exchange, and a VLAN handed back with the accept.

Used in Networking/Network Security Architecture/Network Access Control.md ("802.1X:
Authenticating at the Port"), where it replaces the Mermaid sequence. Writes, next to this file:
    dot1x-port-admission.svg              animated (embedded in the note)
    dot1x-port-admission.interactive.svg  interactive (the website)
    dot1x-port-admission.yaml             sidecar

The three roles are the note's — supplicant, authenticator, RADIUS server — and the
exchange follows the note's worked example: EAP-TLS (method 13), the accept carrying the
tunnel attributes that assign a VLAN, and the reserved PAE group address the client
"connects to". The generator reads the EAP method and the assigned VLAN from the note,
and asserts the one property the whole control rests on: before the accept, the port
forwards only EAP; after it, and only then, the device is placed in its VLAN and may
send normal traffic.

    python3 assets/networking/dot1x-port-admission.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "dot1x-port-admission"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Network Security Architecture/Network Access Control.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

VLAN = re.search(r'Tunnel-Private-Group-Id = "(\d+)"', TEXT).group(1)
assert VLAN == "10"                                                      # WS-014 lives on VLAN 10 (The Thread)
assert "method 13 (TLS)" in TEXT and "01:80:c2:00:00:03" in TEXT               # EAP-TLS; the PAE group address
PAE = "01:80:c2:00:00:03"

# key, from, to, label, phase-open (does the port carry only EAP here?)
MSGS = [
    ("start", "s", "a", "EAPOL-Start", "closed"),
    ("id", "a", "s", "EAP Identity request", "closed"),
    ("cert", "s", "a", "EAP-TLS: client certificate", "closed"),
    ("fwd", "a", "r", "RADIUS: forward credentials", "closed"),
    ("accept", "r", "a", "Access-Accept + VLAN " + VLAN, "opening"),
    ("open", "a", "s", "port opened, placed in VLAN " + VLAN, "open"),
]
BEFORE = [m for m in MSGS if m[4] == "closed"]
assert all(m[4] == "closed" for m in MSGS[:4])                                 # nothing but EAP crosses until the accept
assert MSGS[4][0] == "accept" and MSGS[5][4] == "open"                         # accept, then the port opens

# ---- geometry ------------------------------------------------------------------------
LANE = {"s": 130, "a": 384, "r": 636}
LY0 = 118
MY = {"start": 168, "id": 208, "cert": 248, "fwd": 292, "accept": 336, "open": 384}
GATE_Y = 314                          # the port-state divider: closed above, open below
LY1 = 410

CSS = """
    .lane    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .end     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .closed  { fill: var(--c2r-cover, #161A1F); }
    .openb   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.08; }
    .eap     { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.5; }
    .eap-h   { fill: var(--c2r-text-soft, #C9CED6); }
    .acc     { stroke: $ACC; stroke-width: 1.75; }
    .acc-h   { fill: $ACC; }
    .e-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .e-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .m       { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .m-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .gate    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .gate-a  { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "802.1X port admission: the port carries only authentication until RADIUS says otherwise"
DESC = (f"Three roles: the supplicant, WS-014; the authenticator, the switch; and the RADIUS server. The device "
        f"connects to the reserved 802.1X group address {PAE}, not to a host. EAPOL-Start opens the exchange, the "
        f"switch asks for an identity, and the supplicant presents a client certificate — EAP-TLS, method 13, with no "
        f"password. The switch forwards the credentials to RADIUS, which validates them and returns Access-Accept "
        f"carrying tunnel attributes that assign VLAN {VLAN}. Only then does the switch open the port and place the "
        f"device in that VLAN. Until the accept, the port forwards nothing but EAP: an unauthenticated device cannot "
        f"flood, spoof, scan or inject, because the port will not carry its traffic.")

T = 15.0
PH = [(0.4, 2.6), (2.6, 4.6), (4.6, 6.6), (6.6, 8.8), (8.8, 11.0), (11.0, 14.6)]
STEP = {k: i + 1 for i, (k, *_ ) in enumerate(MSGS)}


def arrow(d, frm, to, y, accent):
    x0, x1 = LANE[frm], LANE[to]
    s = 1 if x1 > x0 else -1
    cls = "acc" if accent else "eap"
    d.add(f'<line class="{cls}" x1="{x0 + 3 * s}" y1="{y}" x2="{x1 - 9 * s}" y2="{y}"/>', 4)
    d.add(f'<path class="{cls}-h" d="M{x1 - 2 * s} {y} l{-9 * s} -4.5 v9 z"/>', 4)


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">A port deciding whether to let you in '
          '<tspan class="sub" dx="8">only EAP crosses until the accept</tspan></text>')
    # closed / open bands
    d.add(f'<rect class="closed" x="40" y="{LY0 - 4}" width="639" height="{GATE_Y - LY0 + 4}" rx="6"/>')
    d.add(f'<rect class="openb" x="40" y="{GATE_Y}" width="639" height="{LY1 - GATE_Y}" rx="6"/>')
    bx = (LANE["a"] + LANE["r"]) / 2
    d.add(f'<rect class="closed" x="{bx - 104}" y="{LY0 + 2}" width="208" height="20" rx="4"/>')
    d.text(bx, LY0 + 16, "port closed — only EAP forwarded", "gate", "middle")
    # roles
    for key, name, sub in (("s", "WS-014", "supplicant"), ("a", "switch port", "authenticator"), ("r", "RADIUS", "auth server")):
        x = LANE[key]
        d.add(f'<g id="{d.p}e-{key}">')
        d.add(f'<rect class="end hl" x="{x - 72.5}" y="{LY0 - 40.5}" width="145" height="36" rx="6"/>', 4)
        d.add(f'<text class="e-n" x="{x}" y="{LY0 - 23}" text-anchor="middle">{name}</text>', 4)
        d.add(f'<text class="e-a" x="{x}" y="{LY0 - 10}" text-anchor="middle">{sub}</text>', 4)
        d.add('</g>')
        d.add(f'<line class="lane" x1="{x}" y1="{LY0 - 3}" x2="{x}" y2="{LY1}"/>')
    # the gate line: port opens
    if g_open(d, c("hold", 5)):
        d.add(f'<line class="acc" x1="40" y1="{GATE_Y}" x2="679" y2="{GATE_Y}" stroke-dasharray="3 3"/>', 4)
        gx = (LANE["s"] + LANE["a"]) / 2
        d.add(f'<rect class="closed" x="{gx - 118}" y="{GATE_Y - 11}" width="236" height="22" rx="4"/>', 4)
        d.add(f'<text class="gate-a" x="{gx}" y="{GATE_Y + 4}" text-anchor="middle">port opens: VLAN {VLAN}, normal traffic</text>', 4)
        d.add('</g>')
    # messages
    for key, frm, to, label, phase in MSGS:
        y = MY[key]
        if not g_open(d, c("hold", STEP[key])):
            continue
        d.add(f'<g id="{d.p}m-{key}">', 4) if tl is None else None
        accent = phase != "closed"
        arrow(d, frm, to, y, accent)
        cls = "m-a" if accent else "m"
        d.add(f'<text class="{cls} mono" x="{(LANE[frm] + LANE[to]) / 2}" y="{y - 8}" text-anchor="middle">{esc(label)}</text>', 4)
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    if tl:
        for key, frm, to, *_ in MSGS:
            y = MY[key]
            t0 = PH[STEP[key] - 1][0] + 0.2
            d.add(f'<circle class="{tl.move(f"t{STEP[key]}", t0, t0 + 1.2, LANE[to] - LANE[frm])}" cx="{LANE[frm]}" cy="{y}" r="4.5"/>')
    ry = LY1 + 30
    if g_open(d, c("hold", 6)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Nothing but EAP crosses a closed port. </tspan>'
              f'An unauthenticated device cannot flood, spoof,</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">scan or inject — and the same accept that admits it also decides which VLAN it lands in.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("d1x-a-", T, PH)
    d = Doc(SLUG, "d1x-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("EAPOL-Start.", "The device asks the port, not a host."),
            2: ("Identity request.", "The switch asks who is connecting."),
            3: ("EAP-TLS.", "A client certificate — method 13, no password."),
            4: ("To RADIUS.", "The switch relays; it does not decide."),
            5: ("Access-Accept.", f"Validated, with an attribute: VLAN {VLAN}."),
            6: ("Port opens.", "Only now can the device send normal traffic.")},
           'closed port: <tspan class="st-b">only EAP</tspan> · the accept carries the '
           '<tspan class="st-b">VLAN</tspan>')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "e-s": ("WS-014", "the supplicant", [
        ("presents", "a client certificate", "EAP-TLS, no password", True),
        ("talks to", PAE, "the port, not a host", False),
        ("before accept", "no IP, no traffic", "link up, network closed", True)]),
    "e-a": ("switch port", "the authenticator", [
        ("relays", "credentials to RADIUS", "it does not decide", True),
        ("enforces", "the verdict at the edge", "opens or stays closed", False),
        ("tells RADIUS", "which physical port", "the decision is enforceable", False)]),
    "e-r": ("RADIUS", "the auth server", [
        ("validates", "against the directory", "the single decision point", False),
        ("returns", "Accept + tunnel attributes", f"Tunnel-Private-Group-Id {VLAN}", True),
        ("so", "identity sets the VLAN", "placement decided centrally", True)]),
    "m-accept": ("Access-Accept", f"carries VLAN {VLAN}", [
        ("more than", "a yes", "authorization attributes ride along", True),
        ("VLAN", VLAN, "finance laptop vs a visitor's", False),
        ("then", "the port opens", "and not one moment sooner", True)]),
}


def interactive():
    p = "d1x-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    hit = {"m-accept": (LANE["a"] - 10, MY["accept"] - 22, LANE["r"] - LANE["a"] + 20, 34)}
    nodeify(d, [(f"{p}e-{k}", f"e-{k}", f"{CARDS['e-' + k][0]}, {CARDS['e-' + k][1]}", None) for k in ("s", "a", "r")]
            + [(f"{p}m-accept", "m-accept", f"{CARDS['m-accept'][0]}, {CARDS['m-accept'][1]}", hit["m-accept"])])
    idle(d, ct + ch / 2 + 4, "Hover a role or the accept, or Tab to it, to see what it decides.")
    drawer(d, ct, ch, CARDS, {"e-s": LANE["s"], "e-a": LANE["a"], "e-r": LANE["r"],
                              "m-accept": round((LANE["a"] + LANE["r"]) / 2)})
    d.css = interactive_css(p, list(CARDS), "\n    .hit { fill: transparent; }", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="C", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 replaces="the Mermaid sequence diagram in \"802.1X: Authenticating at the Port\"",
                 emphasis="the closed/open boundary at the accept, and the VLAN it carries",
                 resting="the whole exchange, the port opened into VLAN " + VLAN,
                 a11y={"animated": {"title_id": "d1x-a-title", "desc_id": "d1x-a-desc"},
                       "interactive": {"title_id": "d1x-i-title", "desc_id": "d1x-i-desc",
                                       "fields": "the three roles and the accept, keyboard focusable"}},
                 facts={"source": "the note's 802.1X worked example; EAP-TLS method 13; VLAN " + VLAN,
                        "verified": ("The generator reads the EAP method and assigned VLAN from the note and asserts "
                                     "that only EAP crosses before the accept, and the accept both admits the device "
                                     "and assigns its VLAN.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""tls13-handshake — one round trip, and the line between what the path can read and what it cannot.

Used in Networking/Web & Application Protocols/HTTPS & the TLS Handshake.md
("The Handshake"), where it replaces the Mermaid sequence. Writes, next to this file:
    tls13-handshake.svg              animated (embedded in the note)
    tls13-handshake.interactive.svg  interactive (the website)
    tls13-handshake.yaml             sidecar

WS-014 opens HTTPS to edge.meridian.test (203.0.113.10:443). The messages are
TLS 1.3's (RFC 8446); the cipher suite and group are the ones the note's nmap
output lists for TLS 1.3 on edge, read from the note so the picture cannot drift
from the text. The generator marks each message clear or encrypted and asserts
what the note's argument rests on: only the two Hellos cross in clear, the SNI is
among them, the certificate is encrypted under TLS 1.3, and the client's first
request leaves after one round trip.

    python3 assets/networking/tls13-handshake.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "tls13-handshake"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Web & Application Protocols/HTTPS & the TLS Handshake.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
SUITE, GROUP = "TLS_AES_256_GCM_SHA384", "x25519"
assert f"{SUITE} (ecdh_{GROUP})" in TEXT                      # edge's TLS 1.3 offer, per the note's nmap output
SNI = "edge.meridian.test"
assert f"-servername {SNI}" in TEXT

# key, sender, label, carries, clear?  — clear means visible to a network observer
MSGS = [
    ("ch", "c", "ClientHello", "ciphers offered · key share · SNI", True),
    ("sh", "s", "ServerHello", "chosen cipher · ephemeral key share", True),
    ("enc", "s", "{Certificate · CertVerify · Finished}", "the server's identity, encrypted", False),
    ("cf", "c", "{Finished}", "the client confirms", False),
    ("req", "c", "[GET /account]", "the first HTTP request", False),
]
CLEAR = [m[0] for m in MSGS if m[4]]
assert CLEAR == ["ch", "sh"]                                  # only the two Hellos are on the wire in clear
assert any("SNI" in m[2] + m[3] and m[4] for m in MSGS)      # the SNI travels in the clear ClientHello
assert not next(m for m in MSGS if m[0] == "enc")[4]         # TLS 1.3 encrypts the certificate
RTT_MSGS = ["ch", "sh", "cf"]                                # ClientHello, the server's flight, client Finished + request
assert MSGS[-1][0] == "req" and MSGS[-1][1] == "c"           # the request rides the client's second flight: 1-RTT

# ---- geometry ------------------------------------------------------------------------
LX, RX = 168, 552
LY0, LY1 = 120, 436
MY = {"ch": 160, "sh": 222, "enc": 300, "cf": 356, "req": 408}   # message y (arrow midline)
SPLIT = (LX + RX) / 2
DIV_Y = 260                           # keys set: encrypted below this line

CSS = """
    .lane    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .end     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .clearband { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.07; }
    .encband { fill: var(--c2r-cover, #161A1F); }
    .clr     { stroke: $ACC; stroke-width: 1.5; }
    .clr-h   { fill: $ACC; }
    .enc     { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.5; }
    .enc-h   { fill: var(--c2r-text-soft, #C9CED6); }
    .e-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .e-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .m-c     { fill: $ACC; font-size: 12px; font-weight: 600; }
    .m-e     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .m-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .band-c  { fill: $ACC; font-size: 11px; font-weight: 600; }
    .band-e  { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .lock    { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.25; fill: none; }
    .lock-b  { fill: var(--c2r-text-soft, #C9CED6); }
    .rtt     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; stroke-dasharray: 3 3; fill: none; }
    .rtt-t   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .fs-t    { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The TLS 1.3 handshake: one round trip, and what the network can still see"
DESC = (f"WS-014 opens an HTTPS connection to edge.meridian.test, 203.0.113.10 port 443. ClientHello: the client "
        f"offers its ciphers, a key share and the server name it wants, {SNI}, all in the clear. ServerHello: the "
        f"server chooses the cipher — here {SUITE} over {GROUP} — and sends its own key share, in the clear. From that "
        f"point both sides derive handshake keys, and everything after is encrypted: the server sends its certificate, "
        f"a signature and a Finished message, all protected, so a network observer cannot read the certificate. The "
        f"client sends its own Finished and, in the same flight, its first HTTP request. Application data flows after "
        f"one round trip. A network observer learns the two Hellos and the SNI, and nothing more — not the "
        f"certificate, not the request.")

T = 15.0
PH = [(0.4, 3.6), (3.6, 6.4), (6.4, 9.2), (9.2, 12.0), (12.0, 14.6)]
STEP = {"ch": 1, "sh": 2, "enc": 3, "cf": 4, "req": 5}


def arrow(d, key, sender, y, clear):
    x0, x1 = (LX, RX) if sender == "c" else (RX, LX)
    s = 1 if x1 > x0 else -1
    cls = "clr" if clear else "enc"
    d.add(f'<line class="{cls}" x1="{x0 + 3 * s}" y1="{y}" x2="{x1 - 9 * s}" y2="{y}"/>', 4)
    d.add(f'<path class="{cls}-h" d="M{x1 - 2 * s} {y} l{-9 * s} -4.5 v9 z"/>', 4)


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">One round trip to a secure channel '
          '<tspan class="sub" dx="8">and the line the network cannot cross</tspan></text>')
    # the two regions, split by the line where keys are set
    d.add(f'<rect class="clearband" x="40" y="{LY0 - 4}" width="639" height="{DIV_Y - LY0 + 4}" rx="6"/>')
    d.text(52, LY0 + 12, "in the clear — the path reads this", "band-c")
    # the divider: encrypted below
    d.add(f'<line class="rtt" x1="40" y1="{DIV_Y}" x2="679" y2="{DIV_Y}"/>')
    lx, ly = SPLIT - 118, DIV_Y
    d.add(f'<rect class="encband" x="{lx - 12}" y="{ly - 11}" width="252" height="20" rx="4"/>')
    d.add(f'<rect class="lock" x="{lx - 7}" y="{ly - 3}" width="14" height="11" rx="2"/>')
    d.add(f'<path class="lock" d="M{lx - 4} {ly - 3} v-3 a4 4 0 0 1 8 0 v3"/>')
    d.add(f'<circle class="lock-b" cx="{lx}" cy="{ly + 2.5}" r="1.5"/>')
    d.text(lx + 14, DIV_Y + 4, "handshake keys set — encrypted below", "band-e")
    # endpoints and lanes
    for key, x, name, addr in (("c", LX, "WS-014", "the client"), ("s", RX, "edge.meridian.test", "203.0.113.10:443")):
        d.add(f'<g id="{d.p}e-{key}">')
        d.add(f'<rect class="end hl" x="{x - 82.5}" y="{LY0 - 40.5}" width="165" height="36" rx="6"/>', 4)
        d.add(f'<text class="e-n" x="{x}" y="{LY0 - 24}" text-anchor="middle">{name}</text>', 4)
        d.add(f'<text class="e-a" x="{x}" y="{LY0 - 10}" text-anchor="middle">{addr}</text>', 4)
        d.add('</g>')
        d.add(f'<line class="lane" x1="{x}" y1="{LY0 - 3}" x2="{x}" y2="{LY1}"/>')
    # messages
    for key, sender, label, carries, clear in MSGS:
        y = MY[key]
        if not g_open(d, c("hold", STEP[key])):
            continue
        d.add(f'<g id="{d.p}m-{key}">', 4) if tl is None else None
        arrow(d, key, sender, y, clear)
        tcls = "m-c" if clear else "m-e"
        anchor = "start" if key not in ("enc",) else "middle"
        lx0 = SPLIT
        d.add(f'<text class="{tcls}" x="{lx0}" y="{y - 9}" text-anchor="middle">{esc(label)}</text>', 4)
        d.add(f'<text class="m-q" x="{lx0}" y="{y + 15}" text-anchor="middle">{esc(carries)}</text>', 4)
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    if tl:
        for key, sender, *_ in MSGS:
            y = MY[key]
            x0 = LX if sender == "c" else RX
            dx = (RX - LX) if sender == "c" else (LX - RX)
            t0 = PH[STEP[key] - 1][0] + 0.3
            d.add(f'<circle class="{tl.move(f"t{STEP[key]}", t0, t0 + 1.6, dx)}" cx="{x0}" cy="{y}" r="4.5"/>')
    # 1-RTT bracket, left of the client lane
    if g_open(d, c("hold", 5)):
        bx = LX - 30
        d.add(f'<path class="rtt" d="M{bx} {MY["ch"]} h-8 v{MY["req"] - MY["ch"]} h8"/>', 4)
        ty = MY["cf"] - 8
        d.add(f'<text class="rtt-t" x="{bx - 12}" y="{ty}" text-anchor="end">one round</text>', 4)
        d.add(f'<text class="rtt-t" x="{bx - 12}" y="{ty + 14}" text-anchor="end">trip, then</text>', 4)
        d.add(f'<text class="rtt-t" x="{bx - 12}" y="{ty + 28}" text-anchor="end">HTTP</text>', 4)
        d.add('</g>')
    ry = LY1 + 30
    if g_open(d, c("hold", 5)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The certificate is inside the encryption, not before it. </tspan>'
              f'The observer sees</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">which host you asked for, from the SNI, and then only ciphertext — one round trip, then HTTP.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("tls-a-", T, PH)
    d = Doc(SLUG, "tls-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("ClientHello.", "Ciphers, a key share, and the SNI — all in the clear."),
            2: ("ServerHello.", "The cipher is chosen and a key share returned. Keys are set."),
            3: ("Encrypted flight.", "Certificate, signature, Finished — the observer cannot read them."),
            4: ("Client Finished.", "The client confirms and derives the same keys."),
            5: ("Request.", "The first HTTP request rides the same flight: one round trip.")},
           'clear: <tspan class="st-b">two Hellos and the SNI</tspan> · '
           'encrypted: <tspan class="st-b">the certificate and everything after</tspan>')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "e-c": ("WS-014", "the client", [
        ("offers", "ciphers and a key share", "in the ClientHello", False),
        ("names", f"the host: {SNI}", "the SNI, in the clear", True),
        ("sends", "its request early", "in the same flight as Finished", False)]),
    "m-ch": ("ClientHello", "clear · on the wire", [
        ("carries", "the SNI", "which host, visible to the path", True),
        ("also", "ciphers and key share", "the offer the server picks from", False),
        ("ECH", "the emerging fix", "encrypts the SNI too", False)]),
    "m-sh": ("ServerHello", "clear · on the wire", [
        ("chooses", SUITE, f"over {GROUP}", True),
        ("returns", "a key share", "ephemeral: forward secrecy", True),
        ("after this", "keys are derived", "the rest is encrypted", False)]),
    "m-enc": ("The server's flight", "encrypted", [
        ("Certificate", "the server's identity", "TLS 1.3 hides it from the path", True),
        ("CertVerify", "proof of the private key", "signed over the handshake", False),
        ("so", "no observer reads it", "unlike TLS 1.2, which sent it clear", True)]),
    "e-s": ("edge.meridian.test", "203.0.113.10:443", [
        ("presents", "a cert for this host", "check 1: the name must match", False),
        ("chain", "up to a trusted root", "check 2: reaches a root CA", False),
        ("proves", "it holds the private key", "with CertVerify", True)]),
}


def interactive():
    p = "tls-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    hit = {"m-ch": (SPLIT - 140, MY["ch"] - 24, 280, 44), "m-sh": (SPLIT - 140, MY["sh"] - 24, 280, 40),
           "m-enc": (SPLIT - 150, MY["enc"] - 12, 300, 44)}
    nodeify(d, [(f"{p}e-{k}", f"e-{k}", f"{CARDS['e-' + k][0]}, {CARDS['e-' + k][1]}", None) for k in ("c", "s")]
            + [(f"{p}m-{k}", f"m-{k}", f"{CARDS['m-' + k][0]}, {CARDS['m-' + k][1]}", hit[f"m-{k}"]) for k in ("ch", "sh", "enc")])
    idle(d, ct + ch / 2 + 4, "Hover a message or an endpoint, or Tab to it, to see what crosses in clear.")
    drawer(d, ct, ch, CARDS, {"e-c": LX, "e-s": RX, "m-ch": round(SPLIT), "m-sh": round(SPLIT), "m-enc": round(SPLIT)})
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
                 replaces="the Mermaid sequence diagram in \"The Handshake\"",
                 emphasis="the clear/encrypted boundary: the two Hellos and the SNI cross in clear, the certificate does not",
                 resting="the full handshake, both bands, and the one-round-trip bracket",
                 a11y={"animated": {"title_id": "tls-a-title", "desc_id": "tls-a-desc"},
                       "interactive": {"title_id": "tls-i-title", "desc_id": "tls-i-desc",
                                       "fields": "the two endpoints and the three visible messages, keyboard focusable"}},
                 facts={"source": "the note's TLS 1.3 handshake and its nmap cipher output for edge.meridian.test",
                        "suite": f"{SUITE} over {GROUP}, read from the note",
                        "verified": ("The generator reads the suite and SNI from the note and asserts that only the two "
                                     "Hellos are clear, the SNI is among them, TLS 1.3 encrypts the certificate, and "
                                     "the first request ships in the client's second flight — one round trip.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

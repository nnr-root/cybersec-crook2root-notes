#!/usr/bin/env python3
"""mail-path — one message, three connections, two protocols, and what each hop can check.

Used in Networking/Core Network Services/Email Transport Protocols.md ("Two Directions,
Different Protocols"), where it answers the note's opening question. Writes, next to this file:
    mail-path.svg              animated (embedded in the note)
    mail-path.interactive.svg  interactive (the website)
    mail-path.yaml             sidecar

R. Okonkwo, on WS-014, sends to a recipient at another domain, who reads it on a
phone. The ports are read from the note's own protocol table, and the generator
asserts the note's roles: submission on 587 with authentication, server-to-server
relay on 25 to the host named by the recipient domain's MX record, and retrieval
over IMAP on 993. It asserts the answer the picture gives — three connections, two
protocols — and that only the first hop authenticates the sending user; the relay
hop can establish only which domain sent the message.

    python3 assets/networking/mail-path.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "mail-path"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Core Network Services/Email Transport Protocols.md"

TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
PORTS = {m.group(1): [int(p) for p in re.findall(r"\d+", m.group(2))]
         for m in re.finditer(r"^\| \*\*(\w+)\*\* \| [^|]+\| ([\d, ]+) \|", TEXT, re.M)}
assert PORTS["SMTP"] == [25, 587, 465] and PORTS["IMAP"] == [143, 993]      # the note's table
assert "**Port 587** is authenticated submission" in TEXT and "**Port 25** is server-to-server relay" in TEXT

SENDER, RCPT = "r.okonkwo@meridian.test", "j.lind@example.net"
MX = ("example.net.", 10, "mx.example.net.")                                   # the recipient domain's MX record
NODES = [("ws", "WS-014", "R. Okonkwo's laptop"), ("out", "mail.meridian.test", "sending server"),
         ("mx", "mx.example.net", "receiving server"), ("ph", "phone", "J. Lind reads it")]
HOPS = [  # key, protocol, port, role, how the far end is found, what that hop can check
    ("sub", "SMTP", 587, "submission", "configured in the mail client", "the user", "AUTH: r.okonkwo's login"),
    ("rel", "SMTP", 25, "relay", "MX lookup: " + MX[2].rstrip("."), "the domain", "SPF · DKIM · DMARC"),
    ("imap", "IMAP", 993, "retrieval", "the phone connects and pulls", "the reader", "j.lind's login"),
]
for _, proto, port, *_ in HOPS:
    assert port in PORTS[proto]
assert len(HOPS) == 3 and len({h[1] for h in HOPS}) == 2                     # three connections, two protocols
AUTH_USER = [h[0] for h in HOPS if h[5] == "the user"]
assert AUTH_USER == ["sub"]                                                  # only submission knows the sending user

# ---- geometry ------------------------------------------------------------------------
NXC = [96, 272, 448, 624]            # node centres
NW, NY0, NY1 = 136, 128, 180
HX = [(NXC[i] + NXC[i + 1]) / 2 for i in range(3)]
DNS_Y = 70
HY = 206                              # hop label block
CY = 290                              # "checked here" row

CSS = """
    .dev     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .dns     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .link    { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.5; }
    .link-h  { fill: var(--c2r-text-soft, #C9CED6); }
    .q       { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; stroke-dasharray: 3 3; fill: none; }
    .q-h     { fill: var(--c2r-muted, #9BA3AF); }
    .chk     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .chk-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .n-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .n-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .p-n     { fill: $ACC; font-size: 12.5px; font-weight: 600; }
    .p-q     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .p-m     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .d-t     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .c-h     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .c-n     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .c-na    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .c-q     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "One message's path: three connections, two protocols, and what each hop can check"
DESC = (f"R. Okonkwo, on WS-014, sends a message from {SENDER} to {RCPT}, who reads it on a phone. Connection 1: the "
        f"mail client submits it to mail.meridian.test over SMTP on port 587, with STARTTLS and then AUTH, so this hop "
        f"knows which user is sending. Connection 2: mail.meridian.test looks up the MX record for example.net, finds "
        f"mx.example.net, and relays the message to it over SMTP on port 25; this hop can check only which domain sent "
        f"it, with SPF, DKIM and DMARC, and records the result in an Authentication-Results header. Connection 3: the "
        f"phone connects to the recipient's server over IMAP on port 993 and pulls the message, authenticating the "
        f"reader. Three connections, two protocols: SMTP pushes the message twice, IMAP pulls it once.")

T = 16.0
PH = [(0.4, 4.0), (4.0, 7.2), (7.2, 11.2), (11.2, 15.6)]


def node(d, i, key, name, sub):
    x = NXC[i]
    d.add(f'<g id="{d.p}n-{key}">')
    d.add(f'<rect class="dev hl" x="{x - NW / 2 + .5}" y="{NY0 + .5}" width="{NW - 1}" height="{NY1 - NY0 - 1}" rx="6"/>', 4)
    d.add(f'<text class="n-n" x="{x}" y="{NY0 + 21}" text-anchor="middle">{esc(name)}</text>', 4)
    d.add(f'<text class="n-q" x="{x}" y="{NY0 + 38}" text-anchor="middle">{esc(sub)}</text>', 4)
    d.add('</g>')


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">One message, end to end '
          '<tspan class="sub" dx="8">how many protocols carried it?</tspan></text>')
    for i, (k, n, s) in enumerate(NODES):
        node(d, i, k, n, s)
    ymid = (NY0 + NY1) / 2
    for i, (key, proto, port, role, how, who, what) in enumerate(HOPS):
        x0, x1 = NXC[i] + NW / 2, NXC[i + 1] - NW / 2
        if not g_open(d, c("hold", {"sub": 1, "rel": 3, "imap": 4}[key])):
            continue
        d.add(f'<g id="{d.p}h-{key}">', 4) if tl is None else None
        d.add(f'<line class="link" x1="{x0 + 2}" y1="{ymid}" x2="{x1 - 8}" y2="{ymid}"/>', 4)
        d.add(f'<path class="link-h" d="M{x1 - 1} {ymid} l-8 -4.5 v9 z"/>', 4)
        hx = HX[i]
        d.add(f'<text class="p-n" x="{hx}" y="{HY}" text-anchor="middle">{proto} · {port}</text>', 4)
        d.add(f'<text class="p-q" x="{hx}" y="{HY + 16}" text-anchor="middle">{esc(role)}</text>', 4)
        d.add(f'<text class="p-m" x="{hx}" y="{HY + 31}" text-anchor="middle">{esc(how)}</text>', 4)
        # what this hop can check
        cls, ncls = ("chk-a", "c-na") if key == "rel" else ("chk", "c-n")
        d.add(f'<rect class="{cls}" x="{hx - 80.5}" y="{CY + .5}" width="161" height="44" rx="5"/>', 4)
        d.add(f'<text class="{ncls}" x="{hx}" y="{CY + 18}" text-anchor="middle">{esc(who)}</text>', 4)
        d.add(f'<text class="c-q" x="{hx}" y="{CY + 34}" text-anchor="middle">{esc(what)}</text>', 4)
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    d.text(40, CY - 10, "what this connection can check", "c-h")
    # the MX lookup
    if g_open(d, c("hold", 2)):
        d.add(f'<g id="{d.p}dns">', 4) if tl is None else None
        dx = HX[1]
        d.add(f'<rect class="dns" x="{dx - 150.5}" y="{DNS_Y + .5}" width="301" height="30" rx="5"/>', 4)
        d.add(f'<text class="d-t mono" x="{dx}" y="{DNS_Y + 19}" text-anchor="middle">'
              f'{MX[0]} MX {MX[1]} {MX[2]}</text>', 4)
        d.add(f'<text class="c-h" x="{dx - 158}" y="{DNS_Y + 19}" text-anchor="end">DNS</text>', 4)
        qx = NXC[1] + 30
        d.add(f'<path class="q" d="M{qx} {NY0 - 1} V{DNS_Y + 31}"/>', 4)
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    if tl:
        for k, i, t0 in ((1, 0, 0.8), (3, 1, 7.6), (4, 2, 11.6)):
            x0 = NXC[i] + NW / 2 + 2
            d.add(f'<circle class="{tl.move(f"t{k}", t0, t0 + 1.8, NXC[i + 1] - NW / 2 - 10 - x0)}" cx="{x0}" cy="{ymid}" r="5"/>')
    ry = CY + 84
    if g_open(d, c("hold", 4)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Three connections, two protocols. </tspan>'
              f'SMTP pushes it twice and IMAP pulls it once.</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">Only the first hop knows who the sender is; the relay can learn only which domain sent it.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("mp-a-", T, PH)
    d = Doc(SLUG, "mp-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("Submission.", "SMTP on 587: STARTTLS, then AUTH. The user is known."),
            2: ("MX lookup.", "Where does example.net take its mail? mx.example.net."),
            3: ("Relay.", "SMTP on 25. The receiver can check the domain, not the user."),
            4: ("Retrieval.", "The phone pulls it over IMAP on 993.")},
           '<tspan class="st-b">SMTP</tspan> twice, <tspan class="st-b">IMAP</tspan> once · '
           'three connections, two protocols')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "h-sub": ("Connection 1 · submission", "SMTP, port 587", [
        ("from", "the mail client", "on WS-014", False),
        ("secured by", "STARTTLS, then AUTH", "credentials only after encryption", False),
        ("knows", "which user sends", "the only hop that does", True)]),
    "dns": ("The MX lookup", f"{MX[0]} MX {MX[1]} {MX[2]}", [
        ("asked by", "mail.meridian.test", "not by the client", False),
        ("answers", "where the domain takes mail", "lowest preference first", False),
        ("so", "DNS routes mail", "the same records carry SPF and DMARC", True)]),
    "h-rel": ("Connection 2 · relay", "SMTP, port 25", [
        ("between", "two servers", "no user credentials", False),
        ("checks", "SPF, DKIM, DMARC", "which domain sent it", True),
        ("writes", "Authentication-Results", "the header an investigation reads", False),
        ("TLS", "opportunistic", "STARTTLS can be stripped", True)]),
    "h-imap": ("Connection 3 · retrieval", "IMAP, port 993", [
        ("from", "the phone", "it connects; the server waits", False),
        ("secured by", "TLS from the first byte", "and the reader's login", False),
        ("never", "sends mail", "IMAP and POP3 only retrieve", True)]),
}


def interactive():
    p = "mp-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a connection or the MX lookup, or Tab to it, to see what it carries and checks.")
    drawer(d, ct, ch, CARDS, {"h-sub": round(HX[0]), "dns": round(HX[1]), "h-rel": round(HX[1]), "h-imap": round(HX[2])})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="C", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the relay hop, which can check only the sending domain",
                 resting="all three connections, the MX lookup, and what each hop can check",
                 a11y={"animated": {"title_id": "mp-a-title", "desc_id": "mp-a-desc"},
                       "interactive": {"title_id": "mp-i-title", "desc_id": "mp-i-desc",
                                       "fields": "the three connections and the MX lookup, keyboard focusable"}},
                 facts={"source": "the note's protocol table and port roles; sender r.okonkwo@meridian.test from the note",
                        "illustrative": "the recipient j.lind@example.net and its MX record are illustrative (RFC 2606 domain)",
                        "verified": ("The generator reads the ports from the note's table, asserts each hop's port "
                                     "belongs to its protocol, that the path is three connections over two protocols, "
                                     "and that only submission authenticates the sending user.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""syn-cookies — the same honest handshake twice: once holding state, once holding nothing.

Used in Networking/Transport Layer & Sockets/Transport Layer Threats & Controls.md
("Attack Class 1: State Exhaustion"), beside the SYN-cookie explanation. Writes,
next to this file:
    syn-cookies.svg              animated (embedded in the note)
    syn-cookies.interactive.svg  interactive (the website)
    syn-cookies.yaml             sidecar

WS-014 (10.10.10.14:52630) opens a connection to APP01 (10.10.20.30:443), first
to a server that allocates a half-open entry on SYN, then to one using SYN
cookies. The cookie is computed in the classic layout — 5 bits of a slow
counter, 3 bits indexing the MSS, 24 bits of a keyed hash over the connection's
addresses, ports and counter — sent as the server's initial sequence number,
and recovered from the client's acknowledgment minus one. The generator models
the server's table and asserts the note's claim: with cookies nothing is stored
until the final ACK, which rebuilds the connection and verifies.

    python3 assets/networking/syn-cookies.py
"""
import hashlib
import hmac
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "syn-cookies"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

CLI = (ipaddress.ip_address("10.10.10.14"), 52630)          # WS-014, as in TCP Connections & State
SRV = (ipaddress.ip_address("10.10.20.30"), 443)            # APP01
X_ISN = 2419087713                                          # the client's ISN from that note's capture
Y_NORMAL = 3872140556                                       # the server's ISN without cookies (same capture)
SECRET = b"app01-syncookie-key"                             # illustrative server secret
MSS_TABLE = [64, 256, 512, 536, 1024, 1220, 1440, 1460]     # illustrative 3-bit MSS table
MSS = 1460
COUNTER = 29810015                                          # a slow counter (minutes); only t = COUNTER % 32 is sent


def mac24(t):
    msg = CLI[0].packed + CLI[1].to_bytes(2, "big") + SRV[0].packed + SRV[1].to_bytes(2, "big") + bytes([t])
    return int.from_bytes(hmac.new(SECRET, msg, hashlib.sha256).digest()[:3], "big")


def make_cookie():
    t = COUNTER % 32
    m = MSS_TABLE.index(MSS)
    return (t << 27) | (m << 24) | mac24(t), t, m


def check_cookie(ack):
    c = (ack - 1) & 0xFFFFFFFF
    t, m, h = c >> 27, (c >> 24) & 7, c & 0xFFFFFF
    return (t == COUNTER % 32 and h == mac24(t)), MSS_TABLE[m], (t, m, h)


COOKIE, T_BITS, M_BITS = make_cookie()
OK, MSS_BACK, FIELDS = check_cookie(COOKIE + 1)
assert OK and MSS_BACK == MSS and FIELDS[:2] == (T_BITS, M_BITS)


def serve(cookies):
    """The server's table after each of the three segments."""
    table, after = {}, []
    key = (CLI, SRV)
    table[key] = None if cookies else "SYN-RECV"             # segment 1: SYN
    if cookies:
        table.pop(key)                                       # nothing kept: the state travels in the ISN
    after.append(dict(table))
    after.append(dict(table))                                # segment 2: SYN+ACK sent, nothing changes
    if cookies:
        ok, *_ = check_cookie(COOKIE + 1)                    # segment 3: ACK, ack = cookie + 1
        assert ok
    table[key] = "ESTAB"
    after.append(dict(table))
    return [len(a) and list(a.values())[0] or None for a in after]


NORMAL, COOKIES = serve(False), serve(True)
assert NORMAL == ["SYN-RECV", "SYN-RECV", "ESTAB"]           # an entry from the first segment
assert COOKIES == [None, None, "ESTAB"]                      # nothing until the handshake completes

# ---- geometry ------------------------------------------------------------------------
COLX = [206, 384, 562]               # the three steps
CW = 168
PANEL = {"normal": 82, "cookie": 226}
PANEL_H = 128
AY = 400                             # cookie anatomy bar
AX0, AX1 = 56, 664
BIT = (AX1 - AX0) / 32

CSS = """
    .panel   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .held    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .none    { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .est     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.25; }
    .arr     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; }
    .arr-h   { fill: var(--c2r-muted, #9BA3AF); }
    .h-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .h-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .row-l   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .sg      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .sg-n    { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .sg-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .st      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .st-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .st-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .fld     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .fld-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .f-n     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .f-v     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "SYN cookies: the server keeps nothing until the handshake completes"
DESC = (f"The same handshake from WS-014, 10.10.10.14 port 52630, to APP01, 10.10.20.30 port 443, drawn twice. Without "
        f"cookies, the SYN makes the server allocate a half-open SYN-RECV entry, which it holds while it sends "
        f"SYN+ACK and waits for the final ACK; only then does the entry become ESTABLISHED. With SYN cookies, the "
        f"server stores nothing on SYN: it encodes what it needs into its initial sequence number, {COOKIE}, and "
        f"sends that in the SYN+ACK. The cookie's 32 bits are a 5-bit counter, a 3-bit index for the MSS of {MSS}, "
        f"and a 24-bit keyed hash of the addresses, ports and counter. When the ACK arrives acknowledging "
        f"{COOKIE + 1}, the server subtracts one, recomputes the hash, finds it matches, recovers the MSS, and "
        f"only then creates the connection. A handshake that is never completed costs it nothing.")

T = 16.0
PH = [(0.4, 4.0), (4.0, 8.0), (8.0, 12.0), (12.0, 15.6)]


def step_cell(d, x, y, kind, top, sub, subcls="st-q"):
    cls = {"held": "held", "none": "none", "est": "est"}[kind]
    d.add(f'<rect class="{cls}" x="{x - CW / 2 + .5}" y="{y + .5}" width="{CW - 1}" height="38" rx="5"/>', 4)
    tcls = {"held": "st-a", "none": "st-q", "est": "st"}[kind]
    d.add(f'<text class="{tcls} mono" x="{x}" y="{y + 16}" text-anchor="middle">{esc(top)}</text>', 4)
    d.add(f'<text class="{subcls}" x="{x}" y="{y + 31}" text-anchor="middle">{esc(sub)}</text>', 4)


def segment(d, x, y, flags, num, sub, right):
    d.add(f'<text class="sg" x="{x}" y="{y}" text-anchor="middle">{esc(flags)}'
          f'<tspan class="sg-a mono" dx="6">{esc(num)}</tspan></text>', 4)
    ax0, ax1 = x - 56, x + 56
    if right:
        d.add(f'<line class="arr" x1="{ax0}" y1="{y + 10}" x2="{ax1 - 6}" y2="{y + 10}"/>', 4)
        d.add(f'<path class="arr-h" d="M{ax1} {y + 10} l-7 -4 v8 z"/>', 4)
    else:
        d.add(f'<line class="arr" x1="{ax0 + 6}" y1="{y + 10}" x2="{ax1}" y2="{y + 10}"/>', 4)
        d.add(f'<path class="arr-h" d="M{ax0} {y + 10} l7 -4 v8 z"/>', 4)
    d.add(f'<text class="sg-n" x="{x}" y="{y + 26}" text-anchor="middle">{esc(sub)}</text>', 4)


def panel(d, key, tl):
    c = lambda *a: when(tl, *a)
    y0 = PANEL[key]
    cookies = key == "cookie"
    d.add(f'<rect class="panel" x="40.5" y="{y0 + .5}" width="639" height="{PANEL_H - 1}" rx="8"/>')
    name, sub = (("Without cookies", "state allocated on the first segment") if not cookies
                 else ("With SYN cookies", "state carried in the server's sequence number"))
    d.add(f'<text class="h-n" x="56" y="{y0 + 22}">{name}<tspan class="h-q" dx="8">{sub}</tspan></text>')
    sy, hy = y0 + 44, y0 + 78
    d.text(56, sy + 14, "segment", "row-l")
    d.text(56, hy + 22, "server holds", "row-l")
    y_isn = COOKIE if cookies else Y_NORMAL
    segs = [("SYN", f"seq {X_ISN}", "WS-014 → APP01", True),
            ("SYN, ACK", f"seq {y_isn}", "the cookie" if cookies else "APP01's own ISN", False),
            ("ACK", f"ack {y_isn + 1}", "WS-014 → APP01", True)]
    states = COOKIES if cookies else NORMAL
    for k, ((fl, num, sb, right), st) in enumerate(zip(segs, states)):
        x = COLX[k]
        if not g_open(d, c("hold", k + 1)):
            continue
        d.add(f'<g id="{d.p}{key}-{k + 1}">', 4) if tl is None else None
        segment(d, x, sy, fl, num, sb, right)
        if st is None:
            step_cell(d, x, hy, "none", "nothing", "no entry, no timer")
        elif st == "SYN-RECV":
            step_cell(d, x, hy, "held", "SYN-RECV entry", "held, waiting" if k else "allocated now")
        else:
            step_cell(d, x, hy, "est", "ESTABLISHED",
                      "rebuilt from ack − 1, verified" if cookies else "the entry is promoted")
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')


def anatomy(d, tl):
    c = lambda *a: when(tl, *a)
    if not g_open(d, c("hold", 2)):
        return
    d.add(f'<g id="{d.p}anat">', 4) if tl is None else None
    d.add(f'<text class="h-n" x="{AX0}" y="{AY - 30}">The cookie, bit by bit'
          f'<tspan class="h-q" dx="8">{COOKIE} = 0x{COOKIE:08x}</tspan></text>', 4)
    parts = [(0, 5, "counter", f"t = {T_BITS}", "fld"), (5, 8, "MSS", f"idx {M_BITS}", "fld"),
             (8, 32, "keyed hash of addresses, ports and counter", f"0x{COOKIE & 0xFFFFFF:06x}", "fld-a")]
    for a, b, n, v, cls in parts:
        x0, x1 = AX0 + a * BIT, AX0 + b * BIT
        d.add(f'<rect class="{cls}" x="{x0 + .5:.1f}" y="{AY + .5}" width="{x1 - x0 - 1:.1f}" height="40" rx="4"/>', 4)
        d.add(f'<text class="f-n" x="{(x0 + x1) / 2:.1f}" y="{AY + 17}" text-anchor="middle">{esc(n)}</text>', 4)
        d.add(f'<text class="f-v mono" x="{(x0 + x1) / 2:.1f}" y="{AY + 32}" text-anchor="middle">{esc(v)}</text>', 4)
        d.add(f'<text class="ax mono" x="{x0 + 2:.1f}" y="{AY - 6}">{a}</text>', 4)
    d.add(f'<text class="ax mono" x="{AX1 - 2}" y="{AY - 6}" text-anchor="end">31</text>', 4)
    d.add(f'<text class="ax" x="{AX0}" y="{AY + 58}">5 + 3 + 24 = 32 bits, the classic layout · MSS index {M_BITS} '
          f'decodes to {MSS} · the hash needs the server\'s secret</text>', 4)
    d.add('</g>', 4) if tl is None else None
    d.add('</g>')


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">SYN cookies '
          '<tspan class="sub" dx="8">one honest handshake, with and without them</tspan></text>')
    panel(d, "normal", tl)
    panel(d, "cookie", tl)
    anatomy(d, tl)
    ry = AY + 92
    if g_open(d, c("hold", 4)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The middle column is the whole defence. </tspan>'
              f'Without cookies the server holds</text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">an entry for a client that may never answer; with them it holds nothing until the ACK proves one did.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("sc-a-", T, PH)
    d = Doc(SLUG, "sc-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("SYN.", "Without cookies an entry is allocated; with them, nothing is stored."),
            2: ("SYN, ACK.", "The cookie server's sequence number carries the state instead."),
            3: ("ACK.", "ack − 1 is the cookie: the server recomputes it, it matches."),
            4: ("Same result.", "Both ESTABLISHED; only one held state for an unfinished handshake.")},
           'state held <tspan class="st-b">from the SYN</tspan> · or <tspan class="st-b">only after the ACK</tspan>')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "normal-2": ("Without cookies · after SYN, ACK", "the half-open entry", [
        ("server holds", "a SYN-RECV entry", "memory and a retransmit timer", True),
        ("for", "a client that may never answer", "until it times out", False),
        ("limit", "the backlog is finite", "full backlog: new SYNs refused", True)]),
    "cookie-2": ("With cookies · after SYN, ACK", f"seq {COOKIE}", [
        ("server holds", "nothing", "the state is in the sequence number", True),
        ("the cookie", "counter · MSS · keyed hash", "only the server can make a valid one", False)]),
    "cookie-3": ("With cookies · the ACK", f"ack {COOKIE + 1}", [
        ("server computes", "ack − 1", f"= {COOKIE}", False),
        ("checks", "the hash and the counter", "match: this client did answer", True),
        ("recovers", f"MSS {MSS}", "from the 3-bit index", False)]),
    "anat": ("The cookie's 32 bits", "the classic layout", [
        ("counter", "5 bits", "a slowly ticking clock: old cookies expire", False),
        ("MSS", "3 bits", "an index into a small table", False),
        ("hash", "24 bits", "over addresses, ports, counter, with a secret", True),
        ("cost", "little room for options", "why stacks use cookies only under pressure", True)]),
}


def interactive():
    p = "sc-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a step or the cookie, or Tab to it, to see what the server keeps.")
    drawer(d, ct, ch, CARDS, {"normal-2": COLX[1], "cookie-2": COLX[1], "cookie-3": COLX[2],
                              "anat": round(AX0 + 20 * BIT)})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    a, i = animated(), interactive()
    out = [a.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="C", created=CREATED,
                 treatment="animated (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "animated", f"0 0 {a.w} {a.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Transport Layer & Sockets/Transport Layer Threats & Controls.md",
                 emphasis="the middle column: an entry held versus nothing held",
                 resting="both handshakes complete, and the cookie's anatomy",
                 a11y={"animated": {"title_id": "sc-a-title", "desc_id": "sc-a-desc"},
                       "interactive": {"title_id": "sc-i-title", "desc_id": "sc-i-desc",
                                       "fields": "the key steps and the cookie layout, keyboard focusable"}},
                 facts={"source": "the note's SYN-cookie explanation; WS-014 and APP01 from The Thread",
                        "layout": "classic: 5-bit counter, 3-bit MSS index, 24-bit keyed hash (Linux differs in detail)",
                        "illustrative": "the secret, the counter value and the MSS table are illustrative",
                        "verified": ("The generator computes the cookie, recovers it from ack - 1, verifies the hash, "
                                     "recovers MSS 1460, and models the server's table: an entry from the SYN without "
                                     "cookies, none until the ACK with them.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))
    print(f"cookie {COOKIE} = 0x{COOKIE:08x} · t {T_BITS} · mss index {M_BITS}")


if __name__ == "__main__":
    main()

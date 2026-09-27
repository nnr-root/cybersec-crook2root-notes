#!/usr/bin/env python3
"""websocket-upgrade — one HTTP request becomes a channel, and the per-request controls see the door only.

Used in Networking/Web & Application Protocols/WebSockets & Real-Time Protocols.md
("The WebSocket Upgrade"), where it replaces the Mermaid sequence. Writes, next to this file:
    websocket-upgrade.svg              animated (embedded in the note)
    websocket-upgrade.interactive.svg  interactive (the website)
    websocket-upgrade.yaml             sidecar

WS-014 opens a WebSocket to track.meridian.test/chat through the edge. The one
HTTP request — GET with Upgrade — is inspected by the edge WAF like any request;
the 101 Switching Protocols turns the connection into frames, and every frame
after it travels the same connection without being a new request. The generator
computes the note's Sec-WebSocket-Accept from the client key and RFC 6455's
fixed GUID (SHA-1, base64), asserts it against the note's value, and asserts the
picture's point: exactly one HTTP request, then frames a per-request control
never sees.

    python3 assets/networking/websocket-upgrade.py
"""
import base64
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import (Doc, Timeline, ANIM_CSS, interactive_css, idle, note_sidecar,  # noqa: E402
                    nodeify, drawer, when, g_open, esc)

SLUG = "websocket-upgrade"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Web & Application Protocols/WebSockets & Real-Time Protocols.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

CLIENT_KEY = "dGhlIHNhbXBsZSBub25jZQ=="
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"                 # RFC 6455's fixed handshake GUID
ACCEPT = base64.b64encode(hashlib.sha1((CLIENT_KEY + GUID).encode()).digest()).decode()
assert ACCEPT == "s3pPLMBiTxaQ9kYGzzhZRbK+xOo="              # the note's Sec-WebSocket-Accept
assert f"Sec-WebSocket-Accept: {ACCEPT}" in TEXT and GUID in TEXT

# the conversation: one HTTP request, the switch, then frames (either direction)
STEPS = [  # key, sender, kind, label
    ("get", "c", "http", "GET /chat  Upgrade: websocket"),
    ("switch", "s", "http", "101 Switching Protocols"),
    ("f1", "s", "frame", "welcome"),
    ("f2", "c", "frame", "hello"),
    ("f3", "s", "frame", "notification"),
    ("f4", "c", "frame", "ack"),
]
HTTP_REQS = [s for s in STEPS if s[2] == "http" and s[1] == "c"]
assert [s[0] for s in HTTP_REQS] == ["get"]                  # exactly one HTTP request in the whole conversation
FRAMES = [s for s in STEPS if s[2] == "frame"]
assert len(FRAMES) == 4 and STEPS[1][3].startswith("101")    # the 101 is the transition

# ---- geometry ------------------------------------------------------------------------
LX, WX, RX = 120, 300, 636           # client, edge (WAF), server
LY0 = 116
Y = {"get": 170, "switch": 220, "f1": 300, "f2": 342, "f3": 384, "f4": 426}   # step y (arrow midline)
BAND_TOP = 252                       # where the frames begin
LABEL_X = (WX + RX) / 2              # labels sit right of the WAF lane

CSS = """
    .lane    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .lane-w  { stroke: $ACC; stroke-width: 1.5; stroke-dasharray: 5 4; }
    .end     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .waf     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1; }
    .http    { stroke: $ACC; stroke-width: 1.5; }
    .http-h  { fill: $ACC; }
    .frame   { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.5; }
    .frame-h { fill: var(--c2r-text-soft, #C9CED6); }
    .e-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .e-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .s-h     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .s-f     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .s-t     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .band101 { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.10; }
    .b-t     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .insp    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .insp-t  { fill: var(--c2r-text, #E6E8EE); font-size: 10.5px; font-weight: 600; }
    .insp-q  { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .acc-t   { fill: var(--c2r-text-soft, #C9CED6); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The WebSocket upgrade: one HTTP request, then frames a per-request control never sees"
DESC = (f"WS-014 opens a WebSocket to track.meridian.test/chat through the edge. It sends one HTTP request — GET with "
        f"Upgrade: websocket and a Sec-WebSocket-Key — which the edge WAF inspects like any request. The server "
        f"replies 101 Switching Protocols with Sec-WebSocket-Accept {ACCEPT}, computed by appending RFC 6455's fixed "
        f"GUID to the client key, taking SHA-1 and base64-encoding it. From the 101 onward the connection carries "
        f"WebSocket frames, not HTTP requests: welcome, hello, notification, ack, and thousands more, in either "
        f"direction, for as long as the connection lives. None of them is a new HTTP request, so a control that "
        f"inspects requests saw the one handshake and nothing since. Validation has to move into the message handler.")

T = 15.0
STEP_N = {k: i + 1 for i, (k, *_ ) in enumerate(STEPS)}
PH = [(0.4, 2.6), (2.6, 4.6), (4.6, 6.6), (6.6, 8.6), (8.6, 10.6), (10.6, 14.6)]


def arrow(d, sender, y, kind):
    x0, x1 = (LX, RX) if sender == "c" else (RX, LX)
    s = 1 if x1 > x0 else -1
    cls = "http" if kind == "http" else "frame"
    d.add(f'<line class="{cls}" x1="{x0 + 3 * s}" y1="{y}" x2="{x1 - 9 * s}" y2="{y}"/>', 4)
    d.add(f'<path class="{cls}-h" d="M{x1 - 2 * s} {y} l{-9 * s} -4.5 v9 z"/>', 4)


def drawing(d, tl=None):
    c = lambda *a: when(tl, *a)
    d.add('<text class="title" x="40" y="42">One request, then a channel '
          '<tspan class="sub" dx="8">the 101 is where HTTP ends</tspan></text>')
    y_last = Y["f4"]
    # the frames region, below the 101
    d.add(f'<rect class="band101" x="40" y="{BAND_TOP}" width="639" height="{y_last + 16 - BAND_TOP}" rx="6"/>')
    d.add(f'<text class="b-t" x="{LABEL_X}" y="{BAND_TOP + 18}" text-anchor="middle">after the 101: WebSocket frames — not HTTP requests</text>')
    # endpoints
    for key, x, name, sub in (("c", LX, "WS-014", "client"), ("w", WX, "edge WAF", "per-request checks"),
                              ("s", RX, "APP01", "the app")):
        d.add(f'<g id="{d.p}e-{key}">')
        w = 96 if key != "w" else 120
        d.add(f'<rect class="{"waf" if key == "w" else "end"} hl" x="{x - w / 2 + .5}" y="{LY0 - 38.5}" '
              f'width="{w - 1}" height="34" rx="6"/>', 4)
        d.add(f'<text class="e-n" x="{x}" y="{LY0 - 22}" text-anchor="middle">{name}</text>', 4)
        d.add(f'<text class="e-a" x="{x}" y="{LY0 - 9}" text-anchor="middle">{sub}</text>', 4)
        d.add('</g>')
    # lanes: solid to the switch, dashed accent after (the persistent channel)
    for x in (LX, RX):
        d.add(f'<line class="lane" x1="{x}" y1="{LY0 - 3}" x2="{x}" y2="{BAND_TOP}"/>')
        d.add(f'<line class="lane-w" x1="{x}" y1="{BAND_TOP}" x2="{x}" y2="{y_last + 16}"/>')
    d.add(f'<line class="lane" x1="{WX}" y1="{LY0 - 3}" x2="{WX}" y2="{Y["switch"] + 8}"/>')
    # steps
    for key, sender, kind, label in STEPS:
        y = Y[key]
        if not g_open(d, c("hold", STEP_N[key])):
            continue
        d.add(f'<g id="{d.p}s-{key}">', 4) if tl is None else None
        arrow(d, sender, y, kind)
        if key == "switch":
            d.add(f'<text class="s-h" x="{LABEL_X}" y="{y - 8}" text-anchor="middle">101 Switching Protocols</text>', 4)
            d.add(f'<text class="insp-q mono" x="{LABEL_X}" y="{y + 16}" text-anchor="middle">'
                  f'Sec-WebSocket-Accept: {ACCEPT}</text>', 4)
        else:
            cls = "s-h" if kind == "http" else "s-f"
            pre = "" if kind == "http" else "frame · "
            d.add(f'<text class="{cls} mono" x="{LABEL_X}" y="{y - 8}" text-anchor="middle">{esc(pre + label)}</text>', 4)
            if key == "get":
                d.add(f'<circle class="http-h" cx="{WX}" cy="{y}" r="4"/>', 4)
                d.add(f'<text class="insp-q" x="{WX - 8}" y="{y + 16}" text-anchor="end">inspected here</text>', 4)
        d.add('</g>', 4) if tl is None else None
        d.add('</g>')
    if tl:
        for key, sender, kind, _ in STEPS:
            y = Y[key]
            x0 = LX if sender == "c" else RX
            dx = (RX - LX) if sender == "c" else (LX - RX)
            t0 = PH[STEP_N[key] - 1][0] + 0.2
            d.add(f'<circle class="{tl.move(f"t{STEP_N[key]}", t0, t0 + 1.2, dx)}" cx="{x0}" cy="{y}" r="4.5"/>')
    ry = y_last + 46
    if g_open(d, c("hold", 6)):
        d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The doorway was checked; nothing that came through it is. </tspan></text>', 4)
        d.add(f'<text class="read" x="40" y="{ry + 20}">Every frame is fresh untrusted input, so each must be validated where it arrives — in the handler.</text>', 4)
        d.add('</g>')
    return ry + 20


def animated():
    tl = Timeline("ws-a-", T, PH)
    d = Doc(SLUG, "ws-a-", W, 10, TITLE, DESC, "")
    end = drawing(d, tl)
    d.h = end + 30 + 56
    tl.bar(d, 40, d.h - 56,
           {1: ("GET /chat.", "One HTTP request, with Upgrade. The WAF inspects it."),
            2: ("101.", "Switching Protocols: the connection stops being HTTP."),
            3: ("frame.", "The server pushes, unprompted."),
            4: ("frame.", "The client replies on the same channel."),
            5: ("frame.", "Either side, any time."),
            6: ("…and on.", "Thousands of frames, none a new request the WAF can see.")},
           'one <tspan class="st-b">HTTP request</tspan> inspected · then '
           '<tspan class="st-b">frames</tspan> the per-request checks never see')
    d.css = (ANIM_CSS + CSS).replace("$ACC", ACC) + "\n" + tl.css()
    return d


CARDS = {
    "e-c": ("WS-014", "the client", [
        ("sends", "one GET with Upgrade", "and a random Sec-WebSocket-Key", False),
        ("then", "frames", "hello, ack — not requests", True)]),
    "s-get": ("The handshake", "GET /chat · Upgrade: websocket", [
        ("is", "an ordinary HTTP request", "cookies attach automatically", True),
        ("so", "the WAF inspects it", "origin should be checked here", False),
        ("carries", "Sec-WebSocket-Key", "a random client nonce", False)]),
    "s-switch": ("101 Switching Protocols", f"Accept: {ACCEPT}", [
        ("means", "HTTP ends here", "the one status code that says so", True),
        ("Accept", "SHA-1(key + GUID)", "base64; proves the server understood", False),
        ("not", "a security check", "the GUID is public, the key is not", False)]),
    "s-f1": ("A frame", "after the 101", [
        ("is not", "an HTTP request", "no method, no path, no headers", True),
        ("so", "the WAF is blind to it", "per-request rules do not fire", True),
        ("fix", "validate in the handler", "every frame, as it arrives", False)]),
    "e-w": ("edge WAF", "per-request checks", [
        ("sees", "the GET only", "its one and only look", True),
        ("cannot see", "the frames", "they are not requests", False),
        ("also stale", "authorization", "a long channel outlives a revoked grant", True)]),
}


def interactive():
    p = "ws-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    mid = LABEL_X
    hit = {"s-get": (mid - 150, Y["get"] - 22, 300, 34), "s-switch": (mid - 160, Y["switch"] - 22, 320, 44),
           "s-f1": (mid - 150, Y["f1"] - 22, 300, 34)}
    nodeify(d, [(f"{p}e-{k}", f"e-{k}", f"{CARDS['e-' + k][0]}, {CARDS['e-' + k][1]}", None) for k in ("c", "w")]
            + [(f"{p}s-{k}", f"s-{k}", f"{CARDS['s-' + k][0]}, {CARDS['s-' + k][1]}", hit[f"s-{k}"]) for k in ("get", "switch", "f1")])
    idle(d, ct + ch / 2 + 4, "Hover a step or an endpoint, or Tab to it, to see what each control can inspect.")
    drawer(d, ct, ch, CARDS, {"e-c": LX, "e-w": WX, "s-get": round(mid), "s-switch": round(mid), "s-f1": round(mid)})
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
                 replaces="the Mermaid sequence diagram in \"The WebSocket Upgrade\"",
                 emphasis="the 101 transition and the frames the per-request checks never see",
                 resting="the whole conversation: one request, the 101, then frames",
                 a11y={"animated": {"title_id": "ws-a-title", "desc_id": "ws-a-desc"},
                       "interactive": {"title_id": "ws-i-title", "desc_id": "ws-i-desc",
                                       "fields": "the endpoints and the handshake steps, keyboard focusable"}},
                 facts={"source": "the note's WebSocket handshake and its Sec-WebSocket-Accept value",
                        "accept": f"SHA-1(client key + RFC 6455 GUID), base64 = {ACCEPT}",
                        "verified": ("The generator computes Sec-WebSocket-Accept from the client key and the fixed "
                                     "GUID, asserts it against the note, and that the conversation holds exactly one "
                                     "HTTP request followed by frames that are not requests.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

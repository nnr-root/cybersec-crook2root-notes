#!/usr/bin/env python3
"""http-message-anatomy — an HTTP/1.1 request and response, byte for byte, with every line ending shown.

Used in Networking/Web & Application Protocols/HTTP Fundamentals.md ("A Request and Its
Response"). Writes, next to this file:
    http-message-anatomy.svg              static (embedded in the note)
    http-message-anatomy.interactive.svg  interactive (the website)
    http-message-anatomy.yaml             sidecar

The two messages are the note's own: the GET /cart request curl sends to
track.meridian.test and the response it receives. The generator builds their bytes
with the CR LF line endings HTTP/1.1 requires, splits each one exactly as a parser
does — at the first empty line — and computes every offset and length drawn. It
asserts that the head ends where CR LF CR LF first occurs, that the request carries
the Host header HTTP/1.1 makes mandatory, and that the body length the response
announces is the one the parser will read.

    python3 assets/networking/http-message-anatomy.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "http-message-anatomy"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
CRLF = b"\r\n"

REQ_LINES = ["GET /cart HTTP/1.1", "Host: track.meridian.test", "User-Agent: curl/8.4.0", "Accept: */*",
             "Cookie: session=abc123"]
RSP_LINES = ["HTTP/1.1 200 OK", "Content-Type: text/html; charset=utf-8", "Content-Length: 1274",
             "Set-Cookie: session=abc123; HttpOnly; Secure; SameSite=Lax", "Cache-Control: private, max-age=0"]
BODY_LEN = 1274


def message(lines, body=b""):
    return CRLF.join(l.encode() for l in lines) + CRLF + CRLF + body


def parse(raw):
    """What an HTTP/1.1 parser does first: split the head from the body at the first empty line."""
    end = raw.index(CRLF + CRLF)
    head = raw[:end].decode().split("\r\n")
    start, fields = head[0], dict(h.split(": ", 1) for h in head[1:])
    return start, fields, end + 4, raw[end + 4:]


REQ = message(REQ_LINES)
RSP = message(RSP_LINES, b"x" * BODY_LEN)
R_START, R_FIELDS, R_HEAD, R_BODY = parse(REQ)
S_START, S_FIELDS, S_HEAD, S_BODY = parse(RSP)
assert R_START.split() == ["GET", "/cart", "HTTP/1.1"] and "Host" in R_FIELDS     # Host: mandatory in HTTP/1.1
assert R_HEAD == len(REQ) and R_BODY == b""                                        # a GET with no body
assert S_START.split(" ", 2) == ["HTTP/1.1", "200", "OK"]
assert int(S_FIELDS["Content-Length"]) == len(S_BODY) == BODY_LEN                  # the length the parser reads
REQ_HEAD, RSP_HEAD = R_HEAD, S_HEAD


def offsets(lines):
    out, o = [], 0
    for l in lines:
        out.append(o)
        o += len(l) + 2
    return out + [o]                                  # the last entry is the blank line's offset


# ---- geometry ------------------------------------------------------------------------
OX = 64                               # offset column (right edge)
TX = 78                               # text start
LH = 20
BX = 524                              # bracket x
TOP_R, TOP_S = 92, 262

CSS = """
    .msg     { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ln      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .ln-k    { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .ln-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .off     { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .crlf    { fill: var(--c2r-muted, #9BA3AF); font-size: 9px; }
    .crlf-a  { fill: $ACC; font-size: 9px; font-weight: 600; }
    .blank   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1; }
    .body    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .br      { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .br-a    { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .b-t     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .b-ta    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .h-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .h-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "An HTTP/1.1 request and response, byte for byte, with every line ending shown"
DESC = (f"The request curl sends for GET /cart on track.meridian.test: a start line with the method, path and version, "
        f"four header lines — Host, User-Agent, Accept and Cookie — each ending in carriage return and line feed, then "
        f"an empty line. The empty line is how the parser knows the head is over: it ends at byte {REQ_HEAD}, and a GET "
        f"carries no body. The response: a status line, HTTP/1.1 200 OK, four headers including Content-Length 1274 and "
        f"Set-Cookie, then the empty line at byte {RSP_HEAD}, after which the parser reads exactly 1,274 bytes of body "
        f"because Content-Length said so.")


def block(d, key, top, lines, head_len, label, sub, body=None):
    offs = offsets(lines)
    n = len(lines)
    h = (n + 1) * LH + 16 + (34 if body else 0)
    d.add(f'<g id="{d.p}m-{key}">')
    d.add(f'<rect class="msg hl" x="40.5" y="{top + .5}" width="639" height="{h - 1}" rx="6"/>', 4)
    d.add(f'<text class="h-n" x="{TX}" y="{top - 8}">{esc(label)}<tspan class="h-q" dx="8">{esc(sub)}</tspan></text>', 4)
    y0 = top + 20
    for i, l in enumerate(lines):
        y = y0 + i * LH
        d.add(f'<text class="off mono" x="{OX}" y="{y}" text-anchor="end">{offs[i]}</text>', 4)
        end = '<tspan class="crlf" dx="5">\\r\\n</tspan>'
        if i == 0:
            d.add(f'<text class="ln mono" x="{TX}" y="{y}">{esc(l)}{end}</text>', 4)
        else:
            k, v = l.split(": ", 1)
            cls = "ln-a" if k in ("Host", "Content-Length") else "ln"
            d.add(f'<text class="ln-k mono" x="{TX}" y="{y}">{esc(k)}: <tspan class="{cls}">{esc(v)}</tspan>{end}</text>', 4)
    yb = y0 + n * LH
    d.add(f'<text class="off mono" x="{OX}" y="{yb}" text-anchor="end">{offs[n]}</text>', 4)
    d.add(f'<rect class="blank" x="{TX - 3}" y="{yb - 12}" width="32" height="16" rx="3"/>', 4)
    d.add(f'<text class="crlf-a mono" x="{TX + 2}" y="{yb}">\\r\\n</text>', 4)
    # brackets: start line, headers, end of head
    d.add(f'<path class="br" d="M{BX} {y0 - 11} h5 v14 h-5"/>', 4)
    d.text(BX + 12, y0, "start line", "b-t")
    d.add(f'<path class="br" d="M{BX} {y0 + LH - 11} h5 v{(n - 1) * LH - 6} h-5"/>', 4)
    d.text(BX + 12, y0 + LH * (n / 2) - 2, f"{n - 1} headers", "b-t")
    d.add(f'<path class="br-a" d="M{BX} {yb - 11} h5 v14 h-5"/>', 4)
    d.text(BX + 12, yb, f"end of head · {head_len} bytes", "b-ta")
    if body:
        by = yb + 14
        d.add(f'<rect class="body" x="{TX - 3}" y="{by + .5}" width="{BX - TX - 10}" height="24" rx="4"/>', 4)
        d.text(TX + 8, by + 17, "<!doctype html>…", "ln mono")
        d.add(f'<path class="br-a" d="M{BX} {by + 1} h5 v22 h-5"/>', 4)
        d.text(BX + 12, by + 16, f"body · {body:,} bytes", "b-ta")
    d.add('</g>')
    return top + h


def drawing(d):
    d.add('<text class="title" x="40" y="42">One request, one response '
          '<tspan class="sub" dx="8">text with a strict shape · offsets in bytes</tspan></text>')
    end = block(d, "req", TOP_R, REQ_LINES, REQ_HEAD, "Request", "curl → track.meridian.test")
    end = block(d, "rsp", end + 42, RSP_LINES, RSP_HEAD, "Response", "track.meridian.test → curl", body=BODY_LEN)
    ry = end + 32
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Two bytes, twice, end the head. </tspan>'
          f'Everything after the empty line is body,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">and Content-Length tells the parser exactly where that body stops.</text>')
    return ry + 20


CARDS = {
    "req": ("The request", f"{REQ_HEAD} bytes, all head", [
        ("start line", "GET /cart HTTP/1.1", "method, path, version", False),
        ("Host", "track.meridian.test", "mandatory: one IP, many sites", True),
        ("Cookie", "session=abc123", "the only thing that says who asks", True),
        ("body", "none", "the empty line is the last byte", False)]),
    "rsp": ("The response", f"{RSP_HEAD} bytes of head, then {BODY_LEN} of body", [
        ("status line", "HTTP/1.1 200 OK", "version, code, reason", False),
        ("Content-Length", str(BODY_LEN), "where the parser stops reading", True),
        ("Set-Cookie", "three flags", "HttpOnly, Secure, SameSite", True),
        ("disagree", "two lengths, two parsers", "the root of request smuggling", False)]),
}


def static():
    d = Doc(SLUG, "hma-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "hma-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}m-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a message, or Tab to it, to see how a parser reads it.")
    drawer(d, ct, ch, CARDS, {"req": 200, "rsp": 360})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Web & Application Protocols/HTTP Fundamentals.md",
                 emphasis="the empty line that ends each head, and the Content-Length that bounds the body",
                 resting="both messages (static asset)",
                 a11y={"static": {"title_id": "hma-s-title", "desc_id": "hma-s-desc"},
                       "interactive": {"title_id": "hma-i-title", "desc_id": "hma-i-desc",
                                       "fields": "the request and the response, keyboard focusable"}},
                 facts={"source": "the note's curl request for /cart and its response",
                        "bytes": f"request head {REQ_HEAD} bytes; response head {RSP_HEAD} bytes; body {BODY_LEN}",
                        "verified": ("The generator builds both messages with CR LF endings, splits each at the first "
                                     "empty line as a parser does, and asserts the Host header, the head lengths, and "
                                     "that Content-Length equals the body the parser reads.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))
    print("request head", REQ_HEAD, "· response head", RSP_HEAD)


if __name__ == "__main__":
    main()

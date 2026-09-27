#!/usr/bin/env python3
"""rest-method-map — six REST routes, the promise each method makes, and what infrastructure may do with it.

Used in Networking/Web & Application Protocols/REST & Modern API Transport.md ("An API Is a
Contract Between Programs"). Writes, next to this file:
    rest-method-map.svg              static (embedded in the note)
    rest-method-map.interactive.svg  interactive (the website)
    rest-method-map.yaml             sidecar

The routes are the note's own six, on /api/orders and /api/orders/42. Each method's
two properties — safe and idempotent — are read from the method table in HTTP
Fundamentals, the note this one builds on, so the two cannot disagree. From those
properties the generator derives what the machinery between client and server is
permitted to do without asking anyone: a cache may store and replay a safe request;
a client or proxy may resend an idempotent one after a timeout. It asserts the
note's claims — GET safe and idempotent, DELETE idempotent — and that POST and PATCH
are the only routes nothing may repeat on its own.

    python3 assets/networking/rest-method-map.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "rest-method-map"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Web & Application Protocols/REST & Modern API Transport.md"
HTTP_NOTE = "Networking/Web & Application Protocols/HTTP Fundamentals.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
HTTP_TEXT = (HERE.parents[1] / HTTP_NOTE).read_text(encoding="utf-8")

# the method table from HTTP Fundamentals: | **GET** | Retrieve a resource | Yes | Yes |
PROPS = {m: (s == "Yes", i == "Yes")
         for m, s, i in re.findall(r"^\| \*\*(\w+)\*\* \| [^|]+\| (Yes|No) \| (Yes|No) \|", HTTP_TEXT, re.M)}
ROUTES = re.findall(r"^(GET|POST|PUT|PATCH|DELETE)\s+(/api/orders(?:/42)?)\s+->\s+(.+)$", TEXT, re.M)
assert len(ROUTES) == 6
assert PROPS["GET"] == (True, True) and PROPS["DELETE"] == (False, True)      # the note's two stated promises
CACHE = {m for m, (safe, _) in PROPS.items() if safe}
RETRY = {m for m, (_, idem) in PROPS.items() if idem}
NEVER = [m for m, _, _ in ROUTES if m not in CACHE | RETRY]
assert NEVER == ["POST", "PATCH"]                                              # nothing may repeat these alone

# ---- geometry ------------------------------------------------------------------------
TOP = 110
RH = 38
C_M, C_P, C_D = 56, 124, 250          # method, path, does
C_S, C_I = 412, 486                   # safe, idempotent
C_WHO = 560                           # what the machinery may do

CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-n   { fill: var(--c2r-cover, #161A1F); stroke: $ACC; stroke-width: 1.25; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .m       { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .m-a     { fill: $ACC; font-size: 12px; font-weight: 600; }
    .pth     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .dz      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .yes     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .no      { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .may     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .may-a   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .dot     { fill: var(--c2r-text-soft, #C9CED6); }
    .ring    { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "REST routes and method promises: what caches and retries may do with each call"
DESC = ("The note's six routes on /api/orders and /api/orders/42, each with its method's two promises from the HTTP "
        "method table. GET is safe and idempotent, so a cache may store and replay it and a client may resend it. PUT "
        "and DELETE are not safe but are idempotent: sending either twice leaves the resource in the same state, so a "
        "client or proxy may retry after a timeout. POST and PATCH are neither, so nothing between client and server "
        "may repeat them on its own — a retried POST can create a second order. The promises are relied on by "
        "machinery the API author never sees, which is why deleting on a GET breaks the model.")


def may(m):
    safe, idem = PROPS[m]
    if safe:
        return "cache it, retry it", False
    if idem:
        return "retry it after a timeout", False
    return "never repeat it", True


def mark(d, x, y, on):
    if on:
        d.add(f'<circle class="dot" cx="{x}" cy="{y}" r="4.5"/>', 4)
    else:
        d.add(f'<circle class="ring" cx="{x}" cy="{y}" r="4.5"/>', 4)


def drawing(d):
    d.add('<text class="title" x="40" y="42">Six routes, two promises '
          '<tspan class="sub" dx="8">what the method allows the machinery in between to do</tspan></text>')
    for x, h, a in ((C_M, "method", None), (C_P, "route", None), (C_D, "does", None),
                    (C_S, "safe", "middle"), (C_I, "idempotent", "middle"), (C_WHO, "a cache or proxy may…", None)):
        d.text(x, TOP - 14, h, "col-h", a)
    for r, (m, path, does) in enumerate(ROUTES):
        y = TOP + r * RH
        risky = m in NEVER
        key = f"{m.lower()}{'-one' if path.endswith('42') else ''}"
        d.add(f'<g id="{d.p}r-{key}">')
        d.add(f'<rect class="{"row-n" if risky else "row"} hl" x="40.5" y="{y + .5}" width="639" height="{RH - 7}" rx="5"/>', 4)
        cy = y + (RH - 7) / 2 + 4
        d.add(f'<text class="{"m-a" if risky else "m"} mono" x="{C_M}" y="{cy}">{m}</text>', 4)
        d.add(f'<text class="pth mono" x="{C_P}" y="{cy}">{esc(path)}</text>', 4)
        d.add(f'<text class="dz" x="{C_D}" y="{cy}">{esc(does)}</text>', 4)
        safe, idem = PROPS[m]
        mark(d, C_S, cy - 4, safe)
        mark(d, C_I, cy - 4, idem)
        txt, warn = may(m)
        d.add(f'<text class="{"may-a" if warn else "may"}" x="{C_WHO}" y="{cy}">{esc(txt)}</text>', 4)
        d.add('</g>')
    ly = TOP + len(ROUTES) * RH + 12
    d.add(f'<circle class="dot" cx="{C_S - 34}" cy="{ly - 4}" r="4.5"/>')
    d.text(C_S - 24, ly, "yes", "col-h")
    d.add(f'<circle class="ring" cx="{C_S + 14}" cy="{ly - 4}" r="4.5"/>')
    d.text(C_S + 24, ly, "no", "col-h")
    ry = ly + 34
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The method is a promise to machinery you never see. </tspan>'
          f'A cache replays a GET; a proxy</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">retries a DELETE — so a GET that deletes, or a POST that is retried, does real damage.</text>')
    return ry + 20


CARDS = {
    "get": ("GET /api/orders", "list orders", [
        ("safe", "yes", "must not change anything", False),
        ("so", "a cache may replay it", "and a prefetcher may send it", True)]),
    "post": ("POST /api/orders", "create an order", [
        ("safe, idempotent", "neither", "each one may create a record", True),
        ("so", "no automatic retry", "a resend can make a second order", True),
        ("fix", "an idempotency key", "lets the server spot the duplicate", False)]),
    "put-one": ("PUT /api/orders/42", "replace order 42", [
        ("idempotent", "yes", "twice leaves the same state", False),
        ("so", "a retry is harmless", "after a timeout, resend", True)]),
    "patch-one": ("PATCH /api/orders/42", "modify order 42", [
        ("idempotent", "not guaranteed", "\"add 1\" twice adds 2", True),
        ("so", "treat it like POST", "no automatic retry", False)]),
    "delete-one": ("DELETE /api/orders/42", "delete order 42", [
        ("idempotent", "yes", "gone once is gone twice", False),
        ("safe", "no", "which is why it is never a GET", True)]),
}


def static():
    d = Doc(SLUG, "rmm-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "rmm-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a route, or Tab to it, to see what its method promises.")
    drawer(d, ct, ch, CARDS, {k: C_P + 40 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="POST and PATCH, the two routes nothing may repeat on its own",
                 resting="all six routes with both properties (static asset)",
                 a11y={"static": {"title_id": "rmm-s-title", "desc_id": "rmm-s-desc"},
                       "interactive": {"title_id": "rmm-i-title", "desc_id": "rmm-i-desc",
                                       "fields": "five of the six routes, keyboard focusable"}},
                 facts={"source": "the note's six routes; the method table in HTTP Fundamentals",
                        "rule": "safe: a cache may store and replay; idempotent: a client or proxy may retry",
                        "verified": ("The generator reads the routes from this note and the properties from HTTP "
                                     "Fundamentals, asserts GET safe and idempotent and DELETE idempotent, and that "
                                     "only POST and PATCH may never be repeated automatically.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

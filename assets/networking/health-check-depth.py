#!/usr/bin/env python3
"""health-check-depth — three health-check designs against two failures, and the two opposite ways to get it wrong.

Used in Networking/Web & Application Protocols/Application Delivery & Load Balancing.md
("Distribution Algorithms and Health"). Writes, next to this file:
    health-check-depth.svg              static (embedded in the note)
    health-check-depth.interactive.svg  interactive (the website)
    health-check-depth.yaml             sidecar

Three backends behind the balancer share one database, as in the note. Two failures
from the note: backend-2's application returns 500 while its port still answers; and
the shared database slows to four seconds, which is slow but not down. Three check
designs: a TCP connect (the note's "too shallow"), a deep check that queries the
database (the note's "too deep, and shared"), and a deep check of the backend's own
path that reports the database instead of gating on it (the note's rule). The generator
runs every design against every failure, derives which backends stay in rotation and
what users get, and asserts the note's two failure stories and its rule.

    python3 assets/networking/health-check-depth.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "health-check-depth"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

BACKENDS = ["backend-1", "backend-2", "backend-3"]
CHECK_TIMEOUT = 2.0                     # seconds; a probe slower than this fails
SCENARIOS = {
    "app": {"label": "backend-2's app is broken", "sub": "port open · requests return 500",
            "app_ok": {"backend-1": True, "backend-2": False, "backend-3": True}, "db_latency": 0.02},
    "db": {"label": "the shared database is slow", "sub": "4 s per query · slow, not down",
           "app_ok": {b: True for b in BACKENDS}, "db_latency": 4.0},
}
DESIGNS = {
    "tcp": ("TCP connect", "does the port answer?"),
    "deep": ("deep, through the database", "a real query on every probe"),
    "local": ("deep, the backend's own path", "reports the database only"),
}


def probe(design, backend, sc):
    """Does this backend pass this check in this scenario?"""
    if design == "tcp":
        return True                                            # the port answers in both failures
    if design == "deep":
        return sc["app_ok"][backend] and sc["db_latency"] <= CHECK_TIMEOUT
    return sc["app_ok"][backend]                               # local: its own path; the DB is reported only


def outcome(design, key):
    sc = SCENARIOS[key]
    rot = [b for b in BACKENDS if probe(design, b, sc)]
    if not rot:
        return rot, "total outage", "503 to every user", True
    broken_in = [b for b in rot if not sc["app_ok"][b]]
    if broken_in:
        return rot, f"1 in {len(rot)} requests fail", f"{broken_in[0]} kept: its 500s reach users", True
    if sc["db_latency"] > CHECK_TIMEOUT:
        return rot, "slow, but serving", "every request waits on the database", False
    return rot, "serving", f"{len([b for b in BACKENDS if b not in rot])} removed, the rest carry the load", False


GRID = {(d, s): outcome(d, s) for d in DESIGNS for s in SCENARIOS}
assert GRID[("tcp", "app")][0] == BACKENDS and GRID[("tcp", "app")][1] == "1 in 3 requests fail"   # the note's "too shallow"
assert GRID[("deep", "db")][0] == [] and GRID[("deep", "db")][1] == "total outage"                # "too deep, and shared"
assert not GRID[("local", "app")][3] and not GRID[("local", "db")][3]                            # the rule: fine both ways
assert SCENARIOS["db"]["db_latency"] > CHECK_TIMEOUT                                              # slow, not gone

# ---- geometry ------------------------------------------------------------------------
RX0 = 40                              # row header column
CX = [360, 576]                       # scenario column centres
CW = 204
TOP = 126
RH = 86

CSS = """
    .hd      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ok      { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .bad     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.5; }
    .in      { fill: var(--c2r-text-soft, #C9CED6); }
    .out     { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; stroke-dasharray: 2 2; }
    .brk     { fill: $ACC; }
    .col-h   { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .col-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .r-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .r-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .o-t     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .o-ta    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .o-q     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .pip-l   { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Health-check depth: three check designs against two failures"
DESC = ("Three backends share one database. Two failures: backend-2's application returns 500 while its port still "
        "answers, and the shared database slows to four seconds per query. A TCP-connect check keeps all three "
        "backends in rotation when backend-2 is broken, so one request in three fails, and keeps all three when the "
        "database is slow, so the service is slow but serving. A deep check that queries the database removes "
        "backend-2 correctly, but when the database slows past its two-second timeout every backend fails at once and "
        "the balancer returns 503 to everyone: a slow dependency becomes a total outage. A deep check of each "
        "backend's own path, reporting the database instead of gating on it, removes backend-2 and keeps serving "
        "through the slow database.")


def pips(d, cx, y, rot, sc):
    for j, b in enumerate(BACKENDS):
        x = cx - 40 + j * 40
        if b in rot:
            d.add(f'<circle class="{"brk" if not sc["app_ok"][b] else "in"}" cx="{x}" cy="{y}" r="6"/>', 4)
        else:
            d.add(f'<circle class="out" cx="{x}" cy="{y}" r="6"/>', 4)
        d.add(f'<text class="pip-l mono" x="{x}" y="{y + 18}" text-anchor="middle">{b[-1]}</text>', 4)


def drawing(d):
    d.add('<text class="title" x="40" y="42">How deep should a health check go? '
          '<tspan class="sub" dx="8">three designs, two failures</tspan></text>')
    for i, (k, sc) in enumerate(SCENARIOS.items()):
        d.text(CX[i], TOP - 30, sc["label"], "col-h", "middle")
        d.text(CX[i], TOP - 15, sc["sub"], "col-q", "middle")
    for r, (dk, (name, sub)) in enumerate(DESIGNS.items()):
        y = TOP + r * RH
        d.add(f'<rect class="hd" x="{RX0 + .5}" y="{y + .5}" width="203" height="{RH - 11}" rx="6"/>')
        d.text(RX0 + 14, y + 30, name, "r-n")
        d.text(RX0 + 14, y + 47, sub, "r-q")
        for i, sk in enumerate(SCENARIOS):
            rot, head, why, bad = GRID[(dk, sk)]
            cx = CX[i]
            d.add(f'<g id="{d.p}c-{dk}-{sk}">')
            d.add(f'<rect class="{"bad" if bad else "ok"} hl" x="{cx - CW / 2 + .5}" y="{y + .5}" width="{CW - 1}" '
                  f'height="{RH - 11}" rx="6"/>', 4)
            pips(d, cx, y + 18, rot, SCENARIOS[sk])
            d.add(f'<text class="{"o-ta" if bad else "o-t"}" x="{cx}" y="{y + 52}" text-anchor="middle">{esc(head)}</text>', 4)
            d.add(f'<text class="o-q" x="{cx}" y="{y + 66}" text-anchor="middle">{esc(why)}</text>', 4)
            d.add('</g>')
    ly = TOP + len(DESIGNS) * RH + 14
    d.add(f'<circle class="in" cx="{RX0 + 8}" cy="{ly - 4}" r="5"/>')
    d.text(RX0 + 18, ly, "in rotation", "col-q")
    d.add(f'<circle class="brk" cx="{RX0 + 100}" cy="{ly - 4}" r="5"/>')
    d.text(RX0 + 110, ly, "in rotation, but broken", "col-q")
    d.add(f'<circle class="out" cx="{RX0 + 256}" cy="{ly - 4}" r="5"/>')
    d.text(RX0 + 266, ly, "removed", "col-q")
    ry = ly + 36
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Too shallow keeps the broken; too deep, and shared, removes everyone. </tspan></text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">Test what this backend is responsible for, and report a shared dependency instead of withdrawing over it.</text>')
    return ry + 20


CARDS = {
    "tcp-app": ("TCP connect · broken app", "the note's \"too shallow\"", [
        ("probe", "the port answers", "so backend-2 passes", False),
        ("result", "1 in 3 requests fail", "users get backend-2's 500s", True),
        ("dashboards", "all green", "only the error rate tells", True)]),
    "deep-db": ("Deep via database · slow database", "the note's \"too deep, and shared\"", [
        ("probe", "4 s query, 2 s timeout", "every backend fails together", True),
        ("result", "no healthy backends", "503 to everyone", True),
        ("recovery", "needs a human", "no traffic flows to prove health", False)]),
    "local-app": ("Own-path check · broken app", "the note's rule", [
        ("probe", "backend-2's own path fails", "so it is removed", False),
        ("result", "serving", "the other two carry the load", False)]),
    "local-db": ("Own-path check · slow database", "the note's rule", [
        ("probe", "each backend's path passes", "the database is reported, not gated", True),
        ("result", "slow, but serving", "a degradation, not an outage", False)]),
}


def static():
    d = Doc(SLUG, "hcd-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "hcd-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}c-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a cell, or Tab to it, to see why that design behaves as it does.")
    drawer(d, ct, ch, CARDS, {"tcp-app": CX[0], "deep-db": CX[1], "local-app": CX[0], "local-db": CX[1]})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Web & Application Protocols/Application Delivery & Load Balancing.md",
                 emphasis="the two failure cells: shallow keeps the broken backend, deep-and-shared removes all three",
                 resting="the whole matrix (static asset)",
                 a11y={"static": {"title_id": "hcd-s-title", "desc_id": "hcd-s-desc"},
                       "interactive": {"title_id": "hcd-i-title", "desc_id": "hcd-i-desc",
                                       "fields": "the four instructive cells, keyboard focusable"}},
                 facts={"source": "the note's shallow and shared-deep health-check examples and its rule",
                        "model": "three backends, one shared database; check timeout 2 s; slow database 4 s per query",
                        "illustrative": "the 2-second check timeout is illustrative; the note gives only the 4-second query",
                        "verified": ("The generator runs each check design against each failure, derives rotation and "
                                     "the user outcome, and asserts the note's two failure stories and that the "
                                     "own-path design serves through both.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

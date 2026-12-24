#!/usr/bin/env python3
"""sysmon-onmatch-filter — six events through the note's Sysmon config: exclude logs all but a match, include logs only a match.

Used in Tooling & Scripting/Tooling/Defensive Tools/Endpoint Telemetry Tools/Sysmon.md ("The
config is both the power and the blind spot"). Writes, next to this file:
    sysmon-onmatch-filter.svg              static (embedded in the note)
    sysmon-onmatch-filter.interactive.svg  interactive (the website)
    sysmon-onmatch-filter.yaml             sidecar

The config is parsed from the note's XML block with the standard library's XML parser, and
the six events from the note's event table. The generator applies Sysmon's documented filter
semantics itself — an onmatch="exclude" filter logs an event unless a rule matches, an
onmatch="include" filter logs an event only if a rule matches; "is" compares the whole value
and "end with" the suffix, both case-insensitively — and asserts the outcome the note states:
the updater and the browser connection are dropped, the other four events are logged.

    python3 assets/tooling/sysmon-onmatch-filter.py
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "sysmon-onmatch-filter"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Tooling & Scripting/Tooling/Defensive Tools/Endpoint Telemetry Tools/Sysmon.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

# ---- parse the config and the events -------------------------------------------------
CFG = ET.fromstring(re.search(r"```xml\n(<Sysmon .*?</Sysmon>)\n```", TEXT, re.S)[1])
FILTERS = {}
for grp in CFG.iter("RuleGroup"):
    for f in grp:
        FILTERS[f.tag] = (f.get("onmatch"), [(r.tag, r.get("condition"), r.text) for r in f])
assert FILTERS["ProcessCreate"][0] == "exclude" and FILTERS["NetworkConnect"][0] == "include"

ROWS = re.findall(r"^\| (\d) \| (ProcessCreate|NetworkConnect) \| `([^`]+)` \| (.+?) \|$", TEXT, re.M)
EVENTS = [(int(n), kind, img, det.replace("`", "")) for n, kind, img, det in ROWS]
assert [e[0] for e in EVENTS] == [1, 2, 3, 4, 5, 6]


def matches(cond, field, value):
    v, f = value.lower(), field.lower()
    return {"is": v == f, "end with": v.endswith(f)}[cond]


def evaluate(kind, img):
    lean, rules = FILTERS[kind]
    hit = next((r for r in rules if r[0] == "Image" and matches(r[1], r[2], img)), None)
    logged = (hit is not None) if lean == "include" else (hit is None)
    return hit, logged


OUT = {n: evaluate(kind, img) for n, kind, img, _ in EVENTS}
LOGGED = [n for n in OUT if OUT[n][1]]
assert LOGGED == [1, 3, 5, 6]                       # updater (2) and browser (4) dropped
assert OUT[2][0] is not None and OUT[4][0] is None   # dropped for opposite reasons
assert "exclude wins" in TEXT


def base(img):
    return img.rsplit("\\", 1)[-1]


GROUPS = [("pc", "ProcessCreate", "logs everything except a match", 112),
          ("nc", "NetworkConnect", "logs only a match", 262)]
RH, RS = 26, 32
XE, WE = 40, 330
XM = 392
XO = 574

CSS = """
    .ev      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ev-d    { fill: none; stroke: var(--c2r-line, #2F3440); stroke-width: 1; stroke-dasharray: 4 3; }
    .keep    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .drop    { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 4 3; }
    .arw     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .arh     { fill: var(--c2r-muted, #9BA3AF); }
    .hit     { fill: transparent; }
    .ch      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; letter-spacing: 0.04em; }
    .gl      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .om      { fill: $ACC; font-size: 12px; font-weight: 600; }
    .gq      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 400; }
    .rule    { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; font-weight: 400; }
    .en      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .ei      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .ei-d    { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .ed      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .mt      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .mt-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .ok      { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .no      { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"The same six events through one Sysmon config: {len(LOGGED)} logged, {6 - len(LOGGED)} dropped by filters that lean opposite ways"
DESC = ("The six events from the note's table passing through its example Sysmon config. ProcessCreate has an "
        "onmatch exclude filter with one rule, Image is the Google updater: it logs everything except a match, so the "
        "PowerShell launch from Word and the Notepad launch are logged and the updater is dropped. NetworkConnect has an "
        "onmatch include filter with two rules, Image ends with powershell.exe or certutil.exe: it logs only a match, so "
        "the PowerShell and certutil connections are logged and the Chrome connection, which matches nothing, is dropped. "
        f"{len(LOGGED)} of six events reach the log. No match means logged under exclude and dropped under include.")


def rule_text(kind):
    return "  or  ".join(f"Image {c} {esc(v if c != 'is' else '…' + chr(92) + v.rsplit(chr(92), 2)[-2] + chr(92) + base(v))}"
                          for _, c, v in FILTERS[kind][1])


def drawing(d):
    d.add('<text class="title" x="40" y="42">The config decides what reaches the log '
          '<tspan class="sub" dx="8">Sysmon · onmatch include vs exclude</tspan></text>')
    for x, s in ((XE, "EVENT"), (XM, "RULE"), (XO, "LOG")):
        d.text(x, 76, s, "ch")
    for key, kind, lean_txt, y0 in GROUPS:
        lean = FILTERS[kind][0]
        evs = [e for e in EVENTS if e[1] == kind]
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="40" y="{y0 - 22}" width="{W - 80}" height="{30 + len(evs) * RS + 4}"/>', 4)
        d.add(f'<text class="gl" x="{XE}" y="{y0 - 4}">{kind} <tspan class="om mono" dx="6">onmatch="{lean}"</tspan>'
              f'<tspan class="gq" dx="10">{lean_txt}</tspan></text>', 4)
        d.add(f'<text class="rule mono" x="{XE}" y="{y0 + 12}">{rule_text(kind)}</text>', 4)
        for i, (n, _, img, det) in enumerate(evs):
            y = y0 + 22 + i * RS
            hit, logged = OUT[n]
            d.add(f'<rect class="{"ev" if logged else "ev-d"}" x="{XE + .5}" y="{y + .5}" width="{WE}" height="{RH}" rx="3"/>', 4)
            d.add(f'<text class="en mono" x="{XE + 10}" y="{y + 17}">#{n}</text>', 4)
            d.add(f'<text class="{"ei" if logged else "ei-d"} mono" x="{XE + 34}" y="{y + 17}">{esc(base(img))}</text>', 4)
            d.add(f'<text class="ed" x="{XE + WE - 8}" y="{y + 17}" text-anchor="end">{esc(det)}</text>', 4)
            mt = "matches" if hit else "no match"
            d.add(f'<text class="{"mt-a" if hit else "mt"}" x="{XM}" y="{y + 17}">{mt}</text>', 4)
            ax0, ax1 = XM + 64, XO - 6
            d.add(f'<path class="arw" d="M{ax0} {y + 13} H{ax1 - 5}"/>', 4)
            d.add(f'<path class="arh" d="M{ax1 - 6} {y + 9} L{ax1} {y + 13} L{ax1 - 6} {y + 17} Z"/>', 4)
            d.add(f'<rect class="{"keep" if logged else "drop"}" x="{XO + .5}" y="{y + .5}" width="{W - 40 - XO - 1}" height="{RH}" rx="13"/>', 4)
            d.add(f'<text class="{"ok" if logged else "no"}" x="{(XO + W - 40) / 2:.1f}" y="{y + 17}" text-anchor="middle">'
                  f'{"logged" if logged else "dropped"}</text>', 4)
        d.add('</g>')
    ry = GROUPS[1][3] + 22 + 3 * RS + 34
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">"No match" means opposite things. </tspan>'
          'Under exclude it is logged; under include it is dropped,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">so an include list sees only what its author named, and an exclude list sees everything not named.</text>')
    return ry + 20


N_PC = [e[0] for e in EVENTS if e[1] == "ProcessCreate"]
N_NC = [e[0] for e in EVENTS if e[1] == "NetworkConnect"]
CARDS = {
    "pc": ("ProcessCreate", 'onmatch="exclude"', [
        ("no match", "logged", "the default is to keep the event", True),
        ("rule hit", base(EVENTS[1][2]), "dropped: a named, trusted updater", False),
        ("kept", f"{sum(OUT[n][1] for n in N_PC)} of {len(N_PC)}", "every launch nobody excluded", True)]),
    "nc": ("NetworkConnect", 'onmatch="include"', [
        ("no match", "dropped", "the default is to discard the event", True),
        ("rule hits", "powershell, certutil", "logged: the two binaries named", False),
        ("lost", base(EVENTS[3][2]), "on no list, so gone without a trace", True)]),
}


def static():
    d = Doc(SLUG, "smf-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "smf-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a filter, or Tab to it, to see which way it leans.")
    drawer(d, ct, ch, CARDS, {"pc": 90, "nc": 90})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the two dropped events, dropped for opposite reasons",
                 resting="both filters with all six events and their outcomes (static asset)",
                 a11y={"static": {"title_id": "smf-s-title", "desc_id": "smf-s-desc"},
                       "interactive": {"title_id": "smf-i-title", "desc_id": "smf-i-desc",
                                       "fields": "the ProcessCreate and NetworkConnect filters, keyboard focusable"}},
                 facts={"source": "the note's example Sysmon config and six-event table",
                        "model": "onmatch exclude logs unless a rule matches; onmatch include logs only if a rule matches",
                        "verified": ("The generator parses the XML config, applies the is / end with conditions "
                                     "case-insensitively, and asserts events 1, 3, 5 and 6 are logged.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""syslog-priority — the leading number is two fields: facility x 8 + severity.

Used in Networking/Core Network Services/Network Management Protocols.md ("Syslog:
Receiving Events"). Writes, next to this file:
    syslog-priority.svg              static (embedded in the note)
    syslog-priority.interactive.svg  interactive (the website)
    syslog-priority.yaml             sidecar

The generator decodes the note's two priority values with divmod(PRI, 8): <36> is facility
4 (auth), severity 4 (warning); <134> is facility 16 (local0), severity 6 (informational).
It asserts both, and draws the severity scale 0..7 to show the note's warning: severity runs
backwards, so "greater than 4" selects the least urgent messages.

    python3 assets/networking/syslog-priority.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "syslog-priority"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

FACILITY = {4: "auth", 16: "local0"}
SEVERITY = ["emergency", "alert", "critical", "error", "warning", "notice", "informational", "debug"]


def decode(pri):
    fac, sev = divmod(pri, 8)
    return fac, sev


D36, D134 = decode(36), decode(134)
assert D36 == (4, 4) and FACILITY[4] == "auth" and SEVERITY[4] == "warning"
assert D134 == (16, 6) and FACILITY[16] == "local0" and SEVERITY[6] == "informational"
assert 4 * 8 + 4 == 36 and 16 * 8 + 6 == 134
GT4 = [SEVERITY[s] for s in range(8) if s > 4]            # what "severity > 4" actually selects
assert GT4 == ["notice", "informational", "debug"]         # the least urgent, not the most

# ---- geometry ------------------------------------------------------------------------
ROW = {"36": 112, "134": 196}
SCALE_Y = 300
SX0, SW = 60, 75

CSS = """
    .pri     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.5; }
    .fld     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .op      { fill: var(--c2r-muted, #9BA3AF); font-size: 16px; }
    .p-v     { fill: $ACC; font-size: 18px; font-weight: 600; }
    .f-n     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .f-v     { fill: var(--c2r-text, #E6E8EE); font-size: 14px; font-weight: 600; }
    .f-w     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .s-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .s-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 9px; }
    .s-a     { fill: $ACC; font-size: 9px; font-weight: 600; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ax-a    { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .brace   { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The syslog priority value: facility times eight, plus severity"
DESC = ("The number in angle brackets at the start of a syslog message is two fields packed together as facility times "
        "eight plus severity. 36 decodes as facility 4, auth, and severity 4, warning, since 4 times 8 plus 4 is 36. "
        "134 decodes as facility 16, local0, and severity 6, informational, since 16 times 8 plus 6 is 134. Below, the "
        "severity scale runs from 0, emergency, to 7, debug — backwards from intuition, so a filter for severity "
        "greater than 4 selects notice, informational and debug: the least urgent messages, not the most.")


def decode_row(d, key, pri, fac, sev):
    y = ROW[key]
    d.add(f'<g id="{d.p}r-{key}">')
    d.add(f'<rect class="pri hl" x="40.5" y="{y + .5}" width="86" height="52" rx="6"/>', 4)
    d.add(f'<text class="p-v mono" x="83" y="{y + 33}" text-anchor="middle">&lt;{pri}&gt;</text>', 4)
    d.text(146, y + 33, "=", "op")
    for x0, name, val, word in ((170, "facility", fac, FACILITY[fac]), (412, "severity", sev, SEVERITY[sev])):
        d.add(f'<rect class="fld" x="{x0 + .5}" y="{y + .5}" width="190" height="52" rx="6"/>', 4)
        d.add(f'<text class="f-n" x="{x0 + 14}" y="{y + 18}">{name}</text>', 4)
        d.add(f'<text class="f-v mono" x="{x0 + 14}" y="{y + 40}">{val}</text>', 4)
        d.add(f'<text class="f-w" x="{x0 + 176}" y="{y + 40}" text-anchor="end">{esc(word)}</text>', 4)
    d.text(386, y + 33, "× 8 +", "op", "middle")
    d.add('</g>')


def drawing(d):
    d.add('<text class="title" x="40" y="42">Decoding the priority value '
          '<tspan class="sub" dx="8">PRI = facility × 8 + severity</tspan></text>')
    d.text(40, 94, "the note's two values", "ax")
    decode_row(d, "36", 36, *D36)
    decode_row(d, "134", 134, *D134)
    # the severity scale
    d.text(40, SCALE_Y - 18, "severity runs backwards: 0 is the most urgent", "ax-a")
    d.add(f'<g id="{d.p}r-scale">')
    for s, word in enumerate(SEVERITY):
        x = SX0 + s * SW
        cls = "cell-a" if s > 4 else "cell"
        d.add(f'<rect class="{cls}" x="{x + .5}" y="{SCALE_Y + .5}" width="{SW - 4}" height="46" rx="4"/>', 4)
        d.add(f'<text class="s-n mono" x="{x + (SW - 4) / 2}" y="{SCALE_Y + 20}" text-anchor="middle">{s}</text>', 4)
        d.add(f'<text class="{"s-a" if s > 4 else "s-q"}" x="{x + (SW - 4) / 2}" y="{SCALE_Y + 36}" text-anchor="middle">{esc(word)}</text>', 4)
    bx0, bx1 = SX0 + 5 * SW, SX0 + 8 * SW - 4
    d.add(f'<path class="brace" d="M{bx0 + 2} {SCALE_Y + 54} V{SCALE_Y + 60} H{bx1 - 2} V{SCALE_Y + 54}"/>', 4)
    d.text((bx0 + bx1) / 2, SCALE_Y + 76, '"severity > 4" = notice, info, debug', "ax-a", "middle")
    d.add('</g>')
    ry = SCALE_Y + 110
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Read the number, not the text. </tspan>'
          f'&lt;36&gt; routes to a security queue as auth/warning,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">and a filter for "severity greater than 4" keeps the debug noise and drops the emergencies.</text>')
    return ry + 20


CARDS = {
    "36": ("<36>", "the note's login failure", [
        ("divmod", "36 ÷ 8 = 4 r 4", "facility 4, severity 4", False),
        ("facility", "4 · auth", "an authentication subsystem", True),
        ("severity", "4 · warning", "routes to a security queue", True)]),
    "134": ("<134>", "a different class entirely", [
        ("divmod", "134 ÷ 8 = 16 r 6", "facility 16, severity 6", False),
        ("facility", "16 · local0", "a locally defined source", False),
        ("so", "a <134> rule misses <36>", "the filter mismatch the note warns of", True)]),
    "scale": ("The severity scale", "0 to 7, most to least urgent", [
        ("0", "emergency", "the most urgent", False),
        ("7", "debug", "the least urgent", False),
        ("> 4", "notice, info, debug", "not the emergencies you meant", True)]),
}


def static():
    d = Doc(SLUG, "slg-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "slg-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a value or the scale, or Tab to it, to see the decoding.")
    drawer(d, ct, ch, CARDS, {"36": 83, "134": 83, "scale": 360})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="A", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Core Network Services/Network Management Protocols.md",
                 emphasis="the facility/severity split, and the backwards severity scale",
                 resting="both decodings and the severity scale (static asset)",
                 a11y={"static": {"title_id": "slg-s-title", "desc_id": "slg-s-desc"},
                       "interactive": {"title_id": "slg-i-title", "desc_id": "slg-i-desc",
                                       "fields": "the two priority values and the severity scale, keyboard focusable"}},
                 facts={"source": "the note's <36> login failure and <134> filter example",
                        "rule": "PRI = facility x 8 + severity (RFC 5424); severity 0 = emergency, 7 = debug",
                        "verified": ("The generator decodes 36 and 134 with divmod(PRI, 8), asserts auth/warning and "
                                     "local0/informational, and that severity > 4 selects notice, informational, debug.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

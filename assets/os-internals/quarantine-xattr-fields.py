#!/usr/bin/env python3
"""quarantine-xattr-fields — the com.apple.quarantine value split into fields and joined to its database row.

Used in OS Internals/macOS/macOS Security Mechanisms.md ("Quarantine, Gatekeeper &
Notarization"). Writes, next to this file:
    quarantine-xattr-fields.svg              static (embedded in the note)
    quarantine-xattr-fields.interactive.svg  interactive (the website)
    quarantine-xattr-fields.yaml             sidecar

The attribute value and the QuarantineEventsV2 row are parsed from the note. The
generator splits the attribute on its semicolons, decodes the hexadecimal Unix timestamp,
and joins the event UUID to the database row. It asserts the correlation the note draws:
the two identifiers match, the agent names match, the Cocoa timestamp plus the
2001-to-1970 offset of 978307200 seconds equals the attribute's Unix timestamp to the
second, and that instant is the UTC time and date the note states. The same attribute is
asserted to appear identically in the APFS note, so the two notes describe one download.

    python3 assets/os-internals/quarantine-xattr-fields.py
"""
import datetime as dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "quarantine-xattr-fields"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/macOS/macOS Security Mechanisms.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
APFS = (HERE.parents[1] / "OS Internals/macOS/macOS APFS and File System.md").read_text(encoding="utf-8")

VALUE = re.search(r"```text\n([0-9a-f]{4};[0-9a-f]{8};\w+;[0-9A-F-]{36})\n```", TEXT)[1]
FLAGS, HEXTIME, AGENT, UUID = VALUE.split(";")
ROW = re.search(r"\n([0-9A-F-]{36})\|([\d.]+)\|(\w+)\|(https://\S+)\n", TEXT)
DB_UUID, COCOA, DB_AGENT, URL = ROW[1], float(ROW[2]), ROW[3], ROW[4]

COCOA_EPOCH = 978307200                           # 2001-01-01T00:00:00Z in Unix seconds
UNIX = int(HEXTIME, 16)
WHEN = dt.datetime.fromtimestamp(UNIX, dt.timezone.utc)
assert dt.datetime(2001, 1, 1, tzinfo=dt.timezone.utc).timestamp() == COCOA_EPOCH
assert DB_UUID == UUID and DB_AGENT == AGENT                   # the UUID joins attribute to row
assert int(COCOA) + COCOA_EPOCH == UNIX                         # one instant, two epochs
assert f"`0x{HEXTIME}` is {UNIX}" in TEXT and f"{int(COCOA)} + {COCOA_EPOCH} = {UNIX}" in TEXT
assert WHEN.strftime("%Y-%m-%d %H:%M:%S") + " UTC" in TEXT
assert f"com.apple.quarantine: {VALUE}" in APFS                 # the APFS note shows the same download

WHEN_S = WHEN.strftime("%Y-%m-%d %H:%M:%S UTC")
SHORT = UUID[:8] + "…"

# key, text, chars, decode lines, hot
FIELDS = [
    ("flags", FLAGS, ["flag word", "hex bit field"], False),
    ("time", HEXTIME, ["Unix s, in hex", WHEN.strftime("%H:%M:%S UTC")], True),
    ("agent", AGENT, ["agent", "wrote it"], False),
    ("uuid", UUID, ["event identifier: the key into the", "LaunchServices quarantine database"], True),
]

# ---- geometry ------------------------------------------------------------------------
CH = 8.4                 # px per character in the attribute row
PAD = 10
SEP = 16
MINW = 88
ROWY = 92
RH = 34
DBY = 206


def layout():
    x, out = 44.0, {}
    for key, txt, _, _ in FIELDS:
        w = max(len(txt) * CH + 2 * PAD, MINW)
        out[key] = (x, w)
        x += w + SEP
    return out, x - SEP


BOX, END = layout()
assert END <= W - 40

CSS = """
    .fbox    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .fbox-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1.25; }
    .db      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .dbh     { fill: var(--c2r-line, #2F3440); }
    .link    { stroke: $ACC; stroke-width: 1.25; fill: none; }
    .arh     { fill: $ACC; }
    .hit     { fill: transparent; }
    .fv      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; }
    .fv-a    { fill: $ACC; font-size: 13px; font-weight: 600; }
    .semi    { fill: var(--c2r-muted, #9BA3AF); font-size: 15px; }
    .fq      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .fq-a    { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .dt      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; font-weight: 600; }
    .dk      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .dv      { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; }
    .dv-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .eq      { fill: $ACC; font-size: 12px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The quarantine attribute, field by field, joined to its QuarantineEventsV2 row"
DESC = (f"The com.apple.quarantine value {VALUE} split on its semicolons. {FLAGS} is a hexadecimal flag word that "
        f"LaunchServices and Gatekeeper update as the file is assessed. {HEXTIME} is the download time in hexadecimal "
        f"Unix seconds, {UNIX}, which is {WHEN_S}. {AGENT} is the application that wrote the attribute. The UUID is "
        f"the event identifier, and it leads down to the matching row of the LaunchServices QuarantineEventsV2 "
        f"database: the same identifier, the timestamp {COCOA} in Cocoa seconds counted from 2001, the agent {AGENT}, "
        f"and the download URL {URL}. Adding the 978307200 seconds between 1970 and 2001 to the Cocoa value gives "
        f"{UNIX}, the attribute's own timestamp: one event recorded in two places and two epochs.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">One download, two records '
          '<tspan class="sub" dx="8">com.apple.quarantine · QuarantineEventsV2 · joined by UUID</tspan></text>')
    d.text(44, ROWY - 12, "xattr -p com.apple.quarantine ~/Downloads/Example.dmg", "fq mono")
    for i, (key, txt, lines, hot) in enumerate(FIELDS):
        x, w = BOX[key]
        d.add(f'<g id="{d.p}f-{key}">')
        d.add(f'<rect class="hit" x="{x:.1f}" y="{ROWY - 4}" width="{w:.1f}" height="{RH + 60}"/>', 4)
        d.add(f'<rect class="{"fbox-a" if hot else "fbox"} hl" x="{x + .5:.1f}" y="{ROWY + .5}" width="{w - 1:.1f}" '
              f'height="{RH}" rx="4"/>', 4)
        d.add(f'<text class="{"fv-a" if hot else "fv"} mono" x="{x + w / 2:.1f}" y="{ROWY + 22}" '
              f'text-anchor="middle">{esc(txt)}</text>', 4)
        for j, ln in enumerate(lines):
            d.add(f'<text class="{"fq-a" if j == 0 else "fq"}" x="{x + w / 2:.1f}" y="{ROWY + RH + 18 + 14 * j}" '
                  f'text-anchor="middle">{esc(ln)}</text>', 4)
        d.add('</g>')
        if i < len(FIELDS) - 1:
            d.text(x + w + SEP / 2, ROWY + 23, ";", "semi mono", "middle")
    # UUID -> database row
    ux, uw = BOX["uuid"]
    lx = ux + uw / 2
    d.add(f'<path class="link" d="M{lx:.1f} {ROWY + RH + 48} V{DBY - 7}"/>')
    d.add(f'<path class="arh" d="M{lx - 5:.1f} {DBY - 8} L{lx + 5:.1f} {DBY - 8} L{lx:.1f} {DBY - 1} Z"/>')
    # the database row
    x0, x1 = 44, END
    d.add(f'<g id="{d.p}f-row">')
    d.add(f'<rect class="hit" x="{x0}" y="{DBY}" width="{x1 - x0:.1f}" height="112"/>', 4)
    d.add(f'<rect class="db hl" x="{x0 + .5}" y="{DBY + .5}" width="{x1 - x0 - 1:.1f}" height="112" rx="5"/>', 4)
    d.add(f'<rect class="dbh" x="{x0 + 1}" y="{DBY + 1}" width="{x1 - x0 - 2:.1f}" height="24" rx="4"/>', 4)
    d.add(f'<text class="dt mono" x="{x0 + 12}" y="{DBY + 17}">QuarantineEventsV2 · LSQuarantineEvent</text>', 4)
    cells = [("LSQuarantineEventIdentifier", UUID, True), ("LSQuarantineTimeStamp", f"{COCOA}  (Cocoa s)", True),
             ("LSQuarantineAgentName", DB_AGENT, False), ("LSQuarantineDataURLString", URL, False)]
    for k, (name, val, hot) in enumerate(cells):
        cx = x0 + 12 + (k % 2) * 282
        cy = DBY + 48 + (k // 2) * 38
        d.add(f'<text class="dk mono" x="{cx}" y="{cy}">{name}</text>', 4)
        d.add(f'<text class="{"dv-a" if hot else "dv"} mono" x="{cx}" y="{cy + 16}">{esc(val)}</text>', 4)
    d.add('</g>')
    ey = DBY + 142
    d.add(f'<text class="eq mono" x="44" y="{ey}">0x{HEXTIME} = {UNIX} = {int(COCOA)} + {COCOA_EPOCH}  →  {WHEN_S}</text>')
    ry = ey + 34
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The attribute travels with the file; the row stays on the machine. </tspan>'
          'The UUID</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">joins them, and their timestamps agree only once each leaves its own epoch.</text>')
    return ry + 20


CARDS = {
    "flags": ("flags", FLAGS, [
        ("form", "4 hex digits", "a bit field, not a count", False),
        ("changes", "as the file is assessed", "and again after the user approves it", True),
        ("so", "compare, don't recite", "diff against a known download", False)]),
    "time": ("timestamp", HEXTIME, [
        ("decimal", f"{UNIX}", "seconds since 1970-01-01", False),
        ("instant", WHEN_S, "when the download was recorded", True),
        ("resolution", "whole seconds", "the database keeps the fraction", False)]),
    "agent": ("agent", AGENT, [
        ("is", "the downloading app", "the name it registered", False),
        ("missing", "no attribute at all", "curl and many archivers never set one", True)]),
    "uuid": ("event identifier", SHORT, [
        ("is", "a per-download UUID", "unique to this event", False),
        ("joins", "LSQuarantineEventIdentifier", "the row with the URL and sender", True)]),
    "row": ("QuarantineEventsV2 row", "per-user database", [
        ("time", f"{COCOA}", f"Cocoa s: + {COCOA_EPOCH} = {UNIX}", True),
        ("url", "the download source", "absent from the attribute", False),
        ("stays", "on this machine", "a copied file leaves it behind", True)]),
}


def notch(k):
    if k == "row":
        return round(BOX["uuid"][0] + BOX["uuid"][1] / 2)
    x, w = BOX[k]
    return round(x + w / 2)


def static():
    d = Doc(SLUG, "qxf-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "qxf-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field or the database row, or Tab to it, to read what it records.")
    drawer(d, ct, ch, CARDS, {k: notch(k) for k in CARDS})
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
                 emphasis="the timestamp and UUID fields and the epoch conversion that joins them to the row",
                 resting="the attribute's four fields and the joined database row (static asset)",
                 a11y={"static": {"title_id": "qxf-s-title", "desc_id": "qxf-s-desc"},
                       "interactive": {"title_id": "qxf-i-title", "desc_id": "qxf-i-desc",
                                       "fields": "the four attribute fields and the database row, keyboard focusable"}},
                 facts={"source": "the note's xattr -p output and QuarantineEventsV2 query result",
                        "model": "flags;hex Unix time;agent;event UUID — the UUID keys LSQuarantineEvent",
                        "verified": (f"The generator asserts the UUIDs and agents match, that {int(COCOA)} + "
                                     f"{COCOA_EPOCH} = 0x{HEXTIME} = {UNIX}, that this is {WHEN_S} as the note states, "
                                     "and that the APFS note carries the identical attribute.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

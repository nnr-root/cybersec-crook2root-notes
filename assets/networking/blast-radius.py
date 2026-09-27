#!/usr/bin/env python3
"""blast-radius — what one compromised workstation reaches, before and after segmentation.

Used in Networking/Network Security Architecture/Network Segmentation & Zero Trust.md
("Blast radius, as a number"). Writes, next to this file:
    blast-radius.svg              static (embedded in the note)
    blast-radius.interactive.svg  interactive (the website)
    blast-radius.yaml             sidecar

The two scans are the note's own, parsed from it: what WS-014 can reach with the three
VLANs flat and routed, and what it reaches once inter-VLAN policy permits only what a
workstation needs. The generator reads both host lists from the note, counts hosts and
open ports on each side, and asserts the note's totals — six hosts and twenty-six ports
down to three hosts and six ports — and that the three hosts the note calls out (WS-030,
SCAN-07, LOG01) are exactly the ones that disappear.

    python3 assets/networking/blast-radius.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "blast-radius"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Network Security Architecture/Network Segmentation & Zero Trust.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

ROW = re.compile(r"^(10\.\d+\.\d+\.\d+)\s+(\S+)\s+([\d, ]+)$", re.M)
blocks = TEXT.split("```text")
BEFORE_TXT = next(b for b in blocks if "26 open ports" in b)
AFTER_TXT = next(b for b in blocks if "3 hosts, 6 open ports" in b)


def parse(txt):
    return [(ip, name, [int(p) for p in re.findall(r"\d+", ports)]) for ip, name, ports in ROW.findall(txt)]


BEFORE = parse(BEFORE_TXT)
AFTER = parse(AFTER_TXT)
before_ports = sum(len(p) for _, _, p in BEFORE)
after_ports = sum(len(p) for _, _, p in AFTER)
assert (len(BEFORE), before_ports) == (6, 26) and "6 hosts, 26 open ports" in TEXT
assert (len(AFTER), after_ports) == (3, 6) and "3 hosts, 6 open ports" in TEXT
after_names = {n for _, n, _ in AFTER}
GONE = [n for _, n, _ in BEFORE if n not in after_names]
assert set(GONE) == {"WS-030", "SCAN-07", "LOG01"}                            # the three removals the note calls out
KEPT = {n for _, n, _ in AFTER}

# ---- geometry ------------------------------------------------------------------------
COLX = {"before": 40, "after": 412}
COLW = {"before": 356, "after": 268}
TOP = 132
RH = 40

CSS = """
    .panel   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .host    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .host-g  { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .host-k  { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .pill    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .pill-x  { fill: none; stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 2 2; }
    .h-n     { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .h-ng    { fill: var(--c2r-muted, #9BA3AF); font-size: 11.5px; font-weight: 600; }
    .h-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .pt      { fill: var(--c2r-text-soft, #C9CED6); font-size: 9.5px; }
    .pt-x    { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .ct      { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .ct-a    { fill: $ACC; font-size: 13px; font-weight: 600; }
    .ct-q    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .big     { fill: var(--c2r-text, #E6E8EE); font-size: 26px; font-weight: 600; }
    .big-a   { fill: $ACC; font-size: 26px; font-weight: 600; }
    .arr     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.5; }
    .arr-h   { fill: var(--c2r-muted, #9BA3AF); }
    .gone    { fill: $ACC; font-size: 10px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Blast radius: what one compromised workstation reaches, before and after segmentation"
DESC = (f"From WS-014, the same scan across three VLANs, twice. Flat and routed, it reaches six hosts and twenty-six "
        f"open ports: WS-030, DC01, FS01, APP01, LOG01 and SCAN-07. With inter-VLAN policy permitting only what a "
        f"workstation needs, and host isolation on the access VLAN, it reaches three hosts and six ports: DC01 on 53, "
        f"88, 389 and 445, FS01 on 445, APP01 on 443. Three hosts vanish entirely: WS-030, the admin workstation one "
        f"SMB hop away; SCAN-07, a telnet device on old firmware; and LOG01, the SIEM, which collects from hosts and "
        f"had no reason to accept connections from them. DC01 still answers on 445 because a domain member needs it — "
        f"the honest limit of segmentation.")


def port_pills(d, x, y, ports, gone):
    px = x
    for p in ports:
        w = 7 + len(str(p)) * 5.8
        d.add(f'<rect class="{"pill-x" if gone else "pill"}" x="{px + .5:.1f}" y="{y - 10.5}" width="{w:.1f}" height="15" rx="3"/>', 4)
        d.add(f'<text class="{"pt-x" if gone else "pt"} mono" x="{px + w / 2:.1f}" y="{y}" text-anchor="middle">{p}</text>', 4)
        px += w + 3
    return px


def panel(d, side, hosts_all):
    x0 = COLX[side]
    before = side == "before"
    title = "flat & routed" if before else "inter-VLAN policy + host isolation"
    d.text(x0, TOP - 40, "Before segmentation" if before else "After segmentation", "ct" if before else "ct-a")
    d.text(x0, TOP - 25, title, "ct-q")
    hosts = BEFORE  # both panels list every host that existed before; after-panel greys the gone ones
    y = TOP
    for ip, name, ports in hosts:
        gone = before and False or (not before and name in GONE)
        shown_ports = ports if before else (dict((n, p) for _, n, p in AFTER).get(name, []))
        d.add(f'<g id="{d.p}h-{side}-{name.lower().replace("/", "")}">')
        hc = "host" if before else ("host-g" if name in GONE else "host-k")
        d.add(f'<rect class="{hc}" x="{x0 + .5}" y="{y - 15.5}" width="{COLW[side] - 1}" height="31" rx="5"/>', 4)
        nc = "h-ng" if (not before and name in GONE) else "h-n"
        d.add(f'<text class="{nc}" x="{x0 + 12}" y="{y - 2}">{esc(name)}</text>', 4)
        d.add(f'<text class="h-a mono" x="{x0 + 12}" y="{y + 11}">{ip}</text>', 4)
        if not before and name in GONE:
            d.add(f'<text class="gone" x="{x0 + COLW[side] - 12}" y="{y - 1}" text-anchor="end">unreachable</text>', 4)
        else:
            end = port_pills(d, x0 + 84, y + 3, shown_ports, gone=False)
            assert end <= x0 + COLW[side] - 6, (name, end)
        d.add('</g>')
        y += RH
    return y


def drawing(d):
    d.add('<text class="title" x="40" y="42">Blast radius, as a number '
          '<tspan class="sub" dx="8">what WS-014 can reach, the same scan twice</tspan></text>')
    y_end = panel(d, "before", BEFORE)
    panel(d, "after", AFTER)
    # totals
    ty = y_end + 26
    d.add(f'<text class="big" x="{COLX["before"]}" y="{ty}">{len(BEFORE)} hosts · {before_ports} ports</text>')
    d.add(f'<text class="big-a" x="{COLX["after"]}" y="{ty}">{len(AFTER)} hosts · {after_ports} ports</text>')
    # arrow between the totals
    ax0, ax1 = COLX["before"] + 262, COLX["after"] - 14
    d.add(f'<line class="arr" x1="{ax0}" y1="{ty - 8}" x2="{ax1 - 6}" y2="{ty - 8}"/>')
    d.add(f'<path class="arr-h" d="M{ax1} {ty - 8} l-7 -4 v8 z"/>')
    ry = ty + 40
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Twenty-six services down to six — that ratio is the blast radius. </tspan></text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">DC01 still answers on 445 because a domain member needs it: segmentation removes what nobody needed.</text>')
    return ry + 20


CARDS = {
    "h-before-ws-030": ("WS-030", "the IT admin workstation", [
        ("before", "135, 139, 445, 3389", "one SMB hop from WS-014", True),
        ("after", "unreachable", "the top lateral-movement path, closed", True)]),
    "h-before-scan-07": ("SCAN-07", "telnet on old firmware", [
        ("before", "23, 80", "reachable from a laptop", False),
        ("after", "unreachable", "a fragile device, out of reach", True)]),
    "h-before-log01": ("LOG01", "the SIEM", [
        ("before", "22, 443, 9200", "accepted connections from hosts", True),
        ("after", "unreachable", "it collects from hosts; needs no inbound", True)]),
    "h-after-dc01": ("DC01", "domain controller", [
        ("kept", "53, 88, 389, 445", "a domain member genuinely needs these", True),
        ("so", "the honest limit", "a valid credential still has Kerberos, LDAP, SMB", False)]),
}


def static():
    d = Doc(SLUG, "br-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "br-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    keys = {"h-before-ws-030": COLX["before"], "h-before-scan-07": COLX["before"],
            "h-before-log01": COLX["before"], "h-after-dc01": COLX["after"]}
    nodeify(d, [(f"{p}{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a host, or Tab to it, to see what segmentation did to it.")
    drawer(d, ct, ch, CARDS, {k: v + 120 for k, v in keys.items()})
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
                 emphasis="the three hosts that vanish and the ports that remain on DC01",
                 resting="both scans side by side (static asset)",
                 a11y={"static": {"title_id": "br-s-title", "desc_id": "br-s-desc"},
                       "interactive": {"title_id": "br-i-title", "desc_id": "br-i-desc",
                                       "fields": "the three removed hosts and DC01, keyboard focusable"}},
                 facts={"source": "the note's two nmap scans from WS-014, parsed from the note",
                        "verified": ("The generator parses both host lists, counts 6 hosts / 26 ports before and 3 / 6 "
                                     "after, and asserts WS-030, SCAN-07 and LOG01 are exactly the hosts removed.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

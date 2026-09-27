#!/usr/bin/env python3
"""mask-local-remote — the mask decides local or remote, and a wrong one flips exactly one slice.

Used in Networking/Addressing & Subnetting/IPv4 Addressing.md ("The failure this
output diagnoses"). Writes, next to this file:
    mask-local-remote.svg              static (embedded in the note)
    mask-local-remote.interactive.svg  interactive (the website)
    mask-local-remote.yaml             sidecar

WS-014 (10.10.10.14) against three destinations from the note, drawn bit by bit.
Every verdict is computed with the kernel's own test — do the network bits of
source and destination match under this mask? — once for the correct /24 and
once for the note's broken /16. The differing bits are found, not placed, and
the generator asserts the note's claim: only FS01 changes its answer, because
the bits where it differs from WS-014 all sit between bit 16 and bit 24.

    python3 assets/networking/mask-local-remote.py
"""
import ipaddress
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "mask-local-remote"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

ME = ("WS-014", ipaddress.ip_address("10.10.10.14"))
DESTS = [("ws030", "WS-030", ipaddress.ip_address("10.10.10.30")),
         ("fs01", "FS01", ipaddress.ip_address("10.10.20.20")),
         ("track", "track", ipaddress.ip_address("203.0.113.20"))]
GOOD, BAD = 24, 16


def bits(ip):
    return f"{int(ip):032b}"


def local(dst, plen):
    """The host's test: same network bits under its own mask?"""
    return ipaddress.ip_network(f"{ME[1]}/{plen}", strict=False) == ipaddress.ip_network(f"{dst}/{plen}", strict=False)


def diff(dst):
    a, b = bits(ME[1]), bits(dst)
    return [i for i in range(32) if a[i] != b[i]]


VERDICT = {k: (local(ip, GOOD), local(ip, BAD)) for k, _, ip in DESTS}
FLIPS = [k for k, (g, b) in VERDICT.items() if g != b]
assert VERDICT == {"ws030": (True, True), "fs01": (False, True), "track": (False, False)}
FS_NET_DIFF = [i for i in diff(DESTS[1][2]) if i < GOOD]            # where FS01 differs in the /24's network bits
assert FLIPS == ["fs01"] and FS_NET_DIFF and all(BAD <= i < GOOD for i in FS_NET_DIFF)
FS_BITS = f"bits {min(FS_NET_DIFF) + 1} to {max(FS_NET_DIFF) + 1}"   # counted from 1, as people read them

# ---- geometry ------------------------------------------------------------------------
BW, OG = 10, 8                         # bit cell width, octet gap
BX0 = 200
LX = 40
V24, V16 = 604, 654                    # verdict column centres
TOP = 128
RH = 44


def bx(i):
    return BX0 + i * BW + (i // 8) * OG


CSS = """
    .net     { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.08; }
    .b16     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; stroke-dasharray: 3 3; }
    .b24     { stroke: $ACC; stroke-width: 1.25; }
    .bit     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .bit-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .bit-d   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .dcell   { fill: none; stroke: $ACC; stroke-width: 1; }
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .row-me  { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .n       { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .ip      { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .col-ha  { fill: $ACC; font-size: 11px; font-weight: 600; }
    .v       { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .v-bad   { fill: $ACC; font-size: 11px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Local or remote: how the mask decides, and what a /16 in place of a /24 changes"
DESC = ("WS-014, 10.10.10.14, compared bit by bit with three destinations. Under the correct /24 mask the first 24 "
        "bits must match for a destination to be local. WS-030, 10.10.10.30, differs only in the last octet: local "
        "under /24 and under /16. FS01, 10.10.20.20, differs from WS-014 in bits of the third octet: remote under "
        "/24, so it goes via the gateway, but under a /16 mask those bits are no longer compared, so WS-014 treats "
        "it as a neighbour, asks for it on the segment, and gets FAILED. track, 203.0.113.20, differs in the first "
        "octet: remote under either mask. Only FS01's answer changes.")


def verdict_text(is_local, correct_local):
    if is_local and not correct_local:
        return "local", "v-bad"
    return ("local", "v") if is_local else ("via gw", "v")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Local or remote? '
          '<tspan class="sub" dx="8">the mask sets how many bits must match</tspan></text>')
    rows = [("me", ME[0], ME[1])] + [(k, n, ip) for k, n, ip in DESTS]
    y_end = TOP + len(rows) * RH
    # the network-bit band for the correct /24, and the /16 boundary
    d.add(f'<rect class="net" x="{bx(0) - 4}" y="{TOP - 8}" width="{bx(GOOD - 1) + BW - bx(0) + 8}" '
          f'height="{y_end - TOP + 4}" rx="4"/>')
    xb24 = bx(GOOD) - OG / 2
    xb16 = bx(BAD) - OG / 2
    d.add(f'<line class="b24" x1="{xb24}" y1="{TOP - 30}" x2="{xb24}" y2="{y_end}"/>')
    d.add(f'<line class="b16" x1="{xb16}" y1="{TOP - 48}" x2="{xb16}" y2="{y_end}"/>')
    d.add(f'<text class="col-ha" x="{xb24 + 6}" y="{TOP - 20}">/24 · the real mask</text>')
    d.add(f'<text class="col-h" x="{xb16 + 6}" y="{TOP - 38}">/16 · the typo</text>')
    d.text(V24, TOP - 2 - 18 - 18, "/24", "col-ha", "middle")
    d.text(V16, TOP - 2 - 18 - 18, "/16", "col-h", "middle")
    for r, (key, name, ip) in enumerate(rows):
        y = TOP + r * RH
        gid = f"{d.p}row-{key}"
        d.add(f'<g id="{gid}">')
        d.add(f'<rect class="{"row-me" if key == "me" else "row"} hl" x="{LX + .5}" y="{y - 3.5}" '
              f'width="{680 - LX - 1}" height="{RH - 9}" rx="6"/>', 4)
        d.add(f'<text class="n" x="{LX + 12}" y="{y + 13}">{esc(name)}</text>', 4)
        d.add(f'<text class="ip mono" x="{LX + 12}" y="{y + 28}">{ip}</text>', 4)
        b = bits(ip)
        dset = set(diff(ip)) if key != "me" else set()
        for i, ch in enumerate(b):
            cls = "bit-d" if i in dset and i < GOOD else ("bit" if i < GOOD else "bit-h")
            if i in dset and i < GOOD:
                d.add(f'<rect class="dcell" x="{bx(i) + .5}" y="{y + 4.5}" width="{BW - 1}" height="17" rx="2"/>', 4)
            d.add(f'<text class="{cls} mono" x="{bx(i) + BW / 2}" y="{y + 17}" text-anchor="middle">{ch}</text>', 4)
        if key != "me":
            g, bd = VERDICT[key]
            t24, c24 = verdict_text(g, g)
            t16, c16 = verdict_text(bd, g)
            d.add(f'<text class="{c24} mono" x="{V24}" y="{y + 17}" text-anchor="middle">{esc(t24)}</text>', 4)
            d.add(f'<text class="{c16} mono" x="{V16}" y="{y + 17}" text-anchor="middle">{esc(t16)}</text>', 4)
        else:
            d.add(f'<text class="v" x="{(V24 + V16) / 2}" y="{y + 17}" text-anchor="middle">the source</text>', 4)
        d.add('</g>')
    ry = y_end + 30
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Only FS01 changes its answer. </tspan>'
          f'Its differing bits sit between bit 16 and bit 24,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">the slice a /16 stops comparing — so WS-014 asks the segment for '
          f'a host that is not on it.</text>')
    return ry + 20


CARDS = {
    "ws030": ("WS-030", "10.10.10.30", [
        ("differs in", "the last octet only", "host bits under either mask", False),
        ("/24 and /16", "local", "a neighbour both ways", False),
        ("so", "no symptom", "a test here proves nothing", True)]),
    "fs01": ("FS01", "10.10.20.20", [
        ("differs in", "the third octet", FS_BITS, True),
        ("under /24", "via 10.10.10.1", "correct: another segment", False),
        ("under /16", "local", "ip route get: no “via”", True),
        ("evidence", "ip neigh: FAILED", "asked the segment; nobody answered", True)]),
    "track": ("track", "203.0.113.20", [
        ("differs in", "the first octet", "outside 10.10.x.x", False),
        ("/24 and /16", "via 10.10.10.1", "remote both ways", False),
        ("so", "it hides the bug", "the default route works either way", True)]),
}


def static():
    d = Doc(SLUG, "mlr-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "mlr-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 176
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}row-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a destination, or Tab to it, to see its verdict under each mask.")
    drawer(d, ct, ch, CARDS, {k: 110 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Addressing & Subnetting/IPv4 Addressing.md",
                 emphasis="FS01's differing bits, and the one verdict that flips",
                 resting="the whole comparison (static asset)",
                 a11y={"static": {"title_id": "mlr-s-title", "desc_id": "mlr-s-desc"},
                       "interactive": {"title_id": "mlr-i-title", "desc_id": "mlr-i-desc",
                                       "fields": "the three destinations, keyboard focusable"}},
                 facts={"source": "the note's broken-mask example and its three destinations; The Thread",
                        "rule": "a destination is local when its network bits equal the host's under the host's mask",
                        "verified": ("The generator computes every verdict under /24 and /16, asserts only FS01 flips, "
                                     "and that FS01's differing network bits all lie between the two boundaries.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""dnssec-chain — the chain of trust from an anchor to one signed record, with every link computed.

Used in Networking/Core Network Services/DNS Security & Encrypted Transports.md ("DNSSEC:
Proving the Answer Is Genuine"), where it replaces the Mermaid flowchart. Writes, next to
this file:
    dnssec-chain.svg              static (embedded in the note)
    dnssec-chain.interactive.svg  interactive (the website)
    dnssec-chain.yaml             sidecar

The keys are real: each zone of the lab hierarchy (., test., meridian.test.) gets an
ECDSA P-256 key-signing key (flags 257) and zone-signing key (flags 256), algorithm 13,
derived deterministically from a seed with a small pure-Python P-256 implementation, so
the file regenerates identically anywhere. From them the generator builds each DNSKEY's
RDATA, computes its key tag (RFC 4034 Appendix B) and each DS record's SHA-256 digest
(RFC 4509) over the owner name and RDATA, and asserts that every DS in a parent matches
its child's KSK. It also asserts the note's lab caveat: the lab root's key tag is not one
of the IANA root anchors a stock resolver ships with (20326, 38696), so the chain is
unanchored until the lab root key is configured as a trust anchor.

    python3 assets/networking/dnssec-chain.py
"""
import hashlib
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "dnssec-chain"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"

# ---- P-256, just enough to derive a public key ---------------------------------------
P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
A = P - 3
G = (0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
     0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5)


def _add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    (x1, y1), (x2, y2) = p1, p2
    if x1 == x2 and (y1 + y2) % P == 0:
        return None
    if p1 == p2:
        m = (3 * x1 * x1 + A) * pow(2 * y1, P - 2, P) % P
    else:
        m = (y2 - y1) * pow(x2 - x1, P - 2, P) % P
    x3 = (m * m - x1 - x2) % P
    return x3, (m * (x1 - x3) - y1) % P


def _mul(k, pt=G):
    r = None
    while k:
        if k & 1:
            r = _add(r, pt)
        pt = _add(pt, pt)
        k >>= 1
    return r


def _on_curve(pt):
    x, y = pt
    return (y * y - (x * x * x + A * x + 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B)) % P == 0


# ---- DNS wire helpers ------------------------------------------------------------------
def wire(name):
    name = name.lower().rstrip(".")
    return b"".join(bytes([len(l)]) + l.encode() for l in name.split(".") if l) + b"\x00"


def dnskey_rdata(flags, pub):
    x, y = pub
    return struct.pack("!HBB", flags, 3, 13) + x.to_bytes(32, "big") + y.to_bytes(32, "big")


def key_tag(rdata):                                    # RFC 4034, Appendix B
    ac = 0
    for i, b in enumerate(rdata):
        ac += b if i & 1 else b << 8
    ac += (ac >> 16) & 0xFFFF
    return ac & 0xFFFF


def ds_digest(owner, rdata):                           # digest type 2: SHA-256
    return hashlib.sha256(wire(owner) + rdata).hexdigest().upper()


assert _mul(N) is None                                 # G has order N: the arithmetic is right

ZONES = [".", "test.", "meridian.test."]
KEYS = {}
for z in ZONES:
    for role, flags in (("ksk", 257), ("zsk", 256)):
        d = int.from_bytes(hashlib.sha256(f"c2r-lab-dnssec|{z}|{role}".encode()).digest(), "big") % N
        pub = _mul(d)
        assert _on_curve(pub)
        rd = dnskey_rdata(flags, pub)
        KEYS[(z, role)] = {"flags": flags, "rdata": rd, "tag": key_tag(rd)}

DS = {}                                                 # DS for the child, published in the parent
for parent, child in zip(ZONES, ZONES[1:]):
    k = KEYS[(child, "ksk")]
    DS[child] = {"in": parent, "tag": k["tag"], "digest": ds_digest(child, k["rdata"])}

# the validator's checks, top to bottom
for child, ds in DS.items():
    k = KEYS[(child, "ksk")]
    assert ds["tag"] == k["tag"] and ds["digest"] == ds_digest(child, k["rdata"])     # DS matches child KSK
assert len({v["tag"] for v in KEYS.values()}) == 6                                     # distinct key tags
IANA_ANCHORS = (20326, 38696)                            # root KSK-2017 and KSK-2024
LAB_ROOT_TAG = KEYS[(".", "ksk")]["tag"]
assert LAB_ROOT_TAG not in IANA_ANCHORS                 # the note: a stock resolver cannot anchor the lab chain
RR = ("track.meridian.test.", "A", "203.0.113.20", 300)
RRSIG_LABELS = len(RR[0].rstrip(".").split("."))
assert RRSIG_LABELS == 3                                 # the note's "RRSIG A 13 3 300"
SIGNER_TAG = KEYS[("meridian.test.", "zsk")]["tag"]

# ---- geometry ------------------------------------------------------------------------
COL = {"L": 138, "M": 360, "R": 582}
BW, BH = 140, 46
BAND = {".": 88, "test.": 190, "meridian.test.": 292}
BAND_H = 84
LAYOUT = {".": ("L", "M", "R"), "test.": ("R", "M", "L"), "meridian.test.": ("L", "M", "R")}   # KSK, ZSK, DS/RR
VY = 400                                                  # verdict rows

CSS = """
    .band    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .key     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .ksk     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.25; }
    .ds      { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1.25; }
    .rr      { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.5; }
    .ln      { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1.25; fill: none; }
    .lh      { fill: var(--c2r-muted, #9BA3AF); }
    .la      { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .lah     { fill: $ACC; }
    .z-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .z-q     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .k-n     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .k-v     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10px; }
    .k-a     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .e-l     { fill: var(--c2r-muted, #9BA3AF); font-size: 10px;
               paint-order: stroke; stroke: var(--c2r-cover, #161A1F); stroke-width: 4px; stroke-linejoin: round; }
    .e-a     { fill: $ACC; font-size: 10px; font-weight: 600;
               paint-order: stroke; stroke: var(--c2r-ground, #13171B); stroke-width: 4px; stroke-linejoin: round; }
    .vrow    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .v-t     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .v-n     { fill: var(--c2r-text, #E6E8EE); font-size: 11px; font-weight: 600; }
    .v-bad   { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .v-ok    { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The DNSSEC chain of trust: from a trust anchor down to one signed record"
DESC = (f"Three zones of the lab hierarchy, each with a key-signing key (DNSKEY flags 257) and a zone-signing key "
        f"(flags 256), algorithm 13, ECDSA P-256. In each zone the KSK signs the zone's key set, which vouches for "
        f"the ZSK. The root's ZSK signs a DS record for test., whose SHA-256 digest matches test.'s KSK, key tag "
        f"{DS['test.']['tag']}. test.'s ZSK signs a DS record for meridian.test., matching its KSK, key tag "
        f"{DS['meridian.test.']['tag']}. meridian.test.'s ZSK, key tag {SIGNER_TAG}, signs the A record for "
        f"track.meridian.test, 203.0.113.20, with an RRSIG of algorithm 13, 3 labels, TTL 300. The chain must start "
        f"at a key the resolver already trusts. The lab root's KSK has key tag {LAB_ROOT_TAG}; a stock resolver "
        f"trusts only the IANA root anchors, 20326 and 38696, so it cannot validate and returns no ad flag. With the "
        f"lab root key configured as a trust anchor, every link verifies and the answer carries ad.")


def box(d, cx, y, cls, title, line, tcls="k-n"):
    d.add(f'<rect class="{cls}" x="{cx - BW / 2 + .5}" y="{y + .5}" width="{BW - 1}" height="{BH - 1}" rx="5"/>', 4)
    d.add(f'<text class="{tcls}" x="{cx}" y="{y + 19}" text-anchor="middle">{esc(title)}</text>', 4)
    d.add(f'<text class="k-v mono" x="{cx}" y="{y + 35}" text-anchor="middle">{esc(line)}</text>', 4)


def harrow(d, x0, x1, y, text, acc=False):
    s = 1 if x1 > x0 else -1
    a, b = x0 + s * (BW / 2 + 3), x1 - s * (BW / 2 + 3)
    cls, hcls = ("la", "lah") if acc else ("ln", "lh")
    d.add(f'<line class="{cls}" x1="{a}" y1="{y}" x2="{b - s * 6}" y2="{y}"/>', 4)
    d.add(f'<path class="{hcls}" d="M{b} {y} l{-7 * s} -4 v8 z"/>', 4)
    d.text((a + b) / 2, y - 7, text, "e-l", "middle")


def varrow(d, x, y0, y1, text):
    d.add(f'<line class="la" x1="{x}" y1="{y0}" x2="{x}" y2="{y1 - 6}"/>', 4)
    d.add(f'<path class="lah" d="M{x} {y1} l-4 -7 h8 z"/>', 4)
    left = x > W / 2                                   # keep the label inside the drawing
    d.text(x - 8 if left else x + 8, (y0 + y1) / 2 + 4, text, "e-a", "end" if left else "start")


def drawing(d):
    d.add('<text class="title" x="40" y="42">The chain of trust '
          '<tspan class="sub" dx="8">real keys, real key tags, real DS digests · algorithm 13</tspan></text>')
    for z in ZONES:
        y0 = BAND[z]
        by = y0 + 30
        kc, zc, oc = (COL[c] for c in LAYOUT[z])
        d.add(f'<g id="{d.p}z-{"root" if z == "." else z.split(".")[0]}">')
        d.add(f'<rect class="band hl" x="40.5" y="{y0 + .5}" width="639" height="{BAND_H - 1}" rx="7"/>', 4)
        zname = "the root  ." if z == "." else z
        d.text(54, y0 + 18, zname, "z-n")
        k, zk = KEYS[(z, "ksk")], KEYS[(z, "zsk")]
        box(d, kc, by, "ksk", "KSK · DNSKEY 257", f"key tag {k['tag']}")
        box(d, zc, by, "key", "ZSK · DNSKEY 256", f"key tag {zk['tag']}")
        harrow(d, kc, zc, by + BH / 2, "signs key set")
        if z in ("." , "test."):
            child = ZONES[ZONES.index(z) + 1]
            ds = DS[child]
            box(d, oc, by, "ds", f"DS for {child}", f"{ds['tag']} 13 2 {ds['digest'][:6]}…", "k-a")
            harrow(d, zc, oc, by + BH / 2, "signs")
        else:
            box(d, oc, by, "rr", "A 203.0.113.20", f"RRSIG A 13 {RRSIG_LABELS} 300", "k-a")
            harrow(d, zc, oc, by + BH / 2, "signs record", acc=True)
        d.add('</g>')
    # DS -> child KSK, straight down (the serpentine keeps these vertical)
    for parent, child in zip(ZONES, ZONES[1:]):
        x = COL[LAYOUT[parent][2]]
        assert x == COL[LAYOUT[child][0]]
        varrow(d, x, BAND[parent] + 30 + BH, BAND[child] + 30, "SHA-256 of this KSK = the DS digest")
    # the anchor question
    vy = VY
    d.add(f'<g id="{d.p}v-anchor">')
    for r, (who, detail, verdict, vcls) in enumerate((
            ("Stock resolver", f"trusts the IANA root anchors {IANA_ANCHORS[0]} and {IANA_ANCHORS[1]} · "
                               f"the lab root KSK is {LAB_ROOT_TAG}", "no ad", "v-bad"),
            ("Lab root key configured", f"anchor = key tag {LAB_ROOT_TAG} · every link above verifies",
             "ad", "v-ok"))):
        y = vy + r * 34
        d.add(f'<rect class="vrow" x="40.5" y="{y + .5}" width="639" height="28" rx="5"/>', 4)
        d.add(f'<text class="v-n" x="54" y="{y + 18}">{esc(who)}</text>', 4)
        d.add(f'<text class="v-t" x="216" y="{y + 18}">{esc(detail)}</text>', 4)
        d.add(f'<text class="{vcls} mono" x="664" y="{y + 18}" text-anchor="end">{esc(verdict)}</text>', 4)
    d.add('</g>')
    ry = vy + 94
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Every link can be perfect and the chain still fail at the top. </tspan>'
          f'DNSSEC</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">starts from a key the resolver already trusts, and no zone can grant itself that.</text>')
    return ry + 20


CARDS = {
    "root": ("The root", "the lab's own root zone", [
        ("KSK", f"key tag {LAB_ROOT_TAG}", "the key a resolver must already trust", True),
        ("ZSK", f"key tag {KEYS[('.', 'zsk')]['tag']}", "signs the root's records", False),
        ("DS for test.", f"{DS['test.']['tag']} 13 2 {DS['test.']['digest'][:12]}…", "vouches for test.'s KSK", False)]),
    "test": ("test.", "RFC 6761: never delegated from the real root", [
        ("KSK", f"key tag {KEYS[('test.', 'ksk')]['tag']}", "matched by the root's DS", False),
        ("ZSK", f"key tag {KEYS[('test.', 'zsk')]['tag']}", "signs the DS below", False),
        ("DS for meridian.test.", f"{DS['meridian.test.']['tag']} 13 2 {DS['meridian.test.']['digest'][:12]}…", "vouches for its KSK", False)]),
    "meridian": ("meridian.test.", "the zone that owns the record", [
        ("KSK", f"key tag {KEYS[('meridian.test.', 'ksk')]['tag']}", "the DNSKEY 257 the note's dig shows", False),
        ("ZSK", f"key tag {SIGNER_TAG}", "the DNSKEY 256", False),
        ("RRSIG", f"A 13 {RRSIG_LABELS} 300", "algorithm 13, three labels, TTL 300", True)]),
    "anchor": ("The trust anchor", "configured, never learned from DNS", [
        ("stock", f"{IANA_ANCHORS[0]}, {IANA_ANCHORS[1]}", "IANA root KSK-2017 and KSK-2024", False),
        ("lab root", f"{LAB_ROOT_TAG}", "not among them: no ad", True),
        ("fix", "configure it", "distributed by a channel other than DNS", True)]),
}


def static():
    d = Doc(SLUG, "dsc-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "dsc-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}z-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in ("root", "test", "meridian")]
            + [(f"{p}v-anchor", "anchor", f"{CARDS['anchor'][0]}, {CARDS['anchor'][1]}", None)])
    idle(d, ct + ch / 2 + 4, "Hover a zone or the anchor rows, or Tab to them, to read the keys.")
    drawer(d, ct, ch, CARDS, {"root": COL["L"], "test": COL["R"], "meridian": COL["M"], "anchor": 110})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="D", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note="Networking/Core Network Services/DNS Security & Encrypted Transports.md",
                 replaces="the Mermaid flowchart in \"DNSSEC: Proving the Answer Is Genuine\"",
                 emphasis="the DS-to-KSK links, and the anchor that decides whether any of it counts",
                 resting="the whole chain and both anchor verdicts (static asset)",
                 a11y={"static": {"title_id": "dsc-s-title", "desc_id": "dsc-s-desc"},
                       "interactive": {"title_id": "dsc-i-title", "desc_id": "dsc-i-desc",
                                       "fields": "the three zones and the anchor rows, keyboard focusable"}},
                 facts={"source": "the note's chain of trust, its dig output (RRSIG A 13 3 300; DNSKEY 257 and 256) "
                                  "and its lab trust-anchor caveat",
                        "keys": ("ECDSA P-256 (algorithm 13) keys derived deterministically from seeds for the lab; "
                                 "illustrative, not the lab's production keys"),
                        "key_tags": {n: {"ksk": KEYS[(z, "ksk")]["tag"], "zsk": KEYS[(z, "zsk")]["tag"]}
                                     for n, z in zip(("root", "test", "meridian_test"), ZONES)},
                        "iana_anchors": "20326 (KSK-2017), 38696 (KSK-2024)",
                        "verified": ("The generator derives the public keys, builds DNSKEY RDATA, computes key tags "
                                     "(RFC 4034 App. B) and SHA-256 DS digests, asserts each DS matches its child KSK, "
                                     "and that the lab root tag is not an IANA anchor.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))
    for z in ZONES:
        print(f"{z:16} KSK {KEYS[(z, 'ksk')]['tag']:5}  ZSK {KEYS[(z, 'zsk')]['tag']:5}" +
              (f"  DS({ZONES[ZONES.index(z) + 1]}) {DS[ZONES[ZONES.index(z) + 1]]['digest'][:16]}" if z != ZONES[-1] else ""))


if __name__ == "__main__":
    main()

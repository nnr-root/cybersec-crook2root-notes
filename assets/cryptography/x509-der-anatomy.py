#!/usr/bin/env python3
"""x509-der-anatomy — the note's real 420-byte certificate, its DER fields drawn to scale.

Used in Cryptography/Applied Trust & Tooling/TLS and PKI.md ("Worked Example: A Private CA,
End to End"). Writes, next to this file:
    x509-der-anatomy.svg              static (embedded in the note)
    x509-der-anatomy.interactive.svg  interactive (the website)
    x509-der-anatomy.yaml             sidecar

The PEM certificate is parsed from the note, Base64-decoded with the standard library, and
walked with a small DER tag-length-value reader written here — no crypto package. The
generator asserts the DER length equals the note's `wc -c` output (420), that the structure
is Certificate = SEQUENCE { tbsCertificate, signatureAlgorithm, signatureValue } with the
eight tbsCertificate fields RFC 5280 defines, that the issuer and subject common names equal
the note's printed subject and issuer, that the validity window is exactly 365 days, that
the subjectAltName carries demo.example.test, and that the key and signature algorithms are
id-ecPublicKey on prime256v1 and ecdsa-with-SHA256 by their encoded OIDs. Every field's
offset and length comes from the bytes, so the bar is to scale by construction.

    python3 assets/cryptography/x509-der-anatomy.py
"""
import base64
import datetime as dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "x509-der-anatomy"
CREATED = "2026-09-28"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Cryptography/Applied Trust & Tooling/TLS and PKI.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

PEM = re.search(r"-----BEGIN CERTIFICATE-----\n(.+?)\n-----END CERTIFICATE-----", TEXT, re.S)[1]
DER = base64.b64decode("".join(PEM.split()))
WC = int(re.search(r"-outform DER \| wc -c\n(\d+)\n", TEXT)[1])
SUBJ = re.search(r"\nsubject=CN = (.+)\nissuer=", TEXT)[1]
ISSU = re.search(r"\nissuer=CN = (.+)\n", TEXT)[1]


def tlv(buf, off):
    """Return (tag, header_len, value_len) of the DER element at off."""
    tag = buf[off]
    ln = buf[off + 1]
    if ln < 0x80:
        return tag, 2, ln
    n = ln & 0x7F
    return tag, 2 + n, int.from_bytes(buf[off + 2:off + 2 + n], "big")


def children(buf, off):
    tag, hl, vl = tlv(buf, off)
    out, p, end = [], off + hl, off + hl + vl
    while p < end:
        t, h, v = tlv(buf, p)
        out.append((p, t, h, v))
        p += h + v
    assert p == end
    return out


def cn_of(buf, off):
    """The first UTF8String/PrintableString value inside a Name."""
    p, end = off, off + sum(tlv(buf, off)[1:])
    while p < end:
        t, h, v = tlv(buf, p)
        if t in (0x0C, 0x13):
            return buf[p + h:p + h + v].decode()
        p += h if t in (0x30, 0x31) else h + v
    raise ValueError


OID_ECDSA_SHA256 = bytes.fromhex("2a8648ce3d040302")      # 1.2.840.10045.4.3.2
OID_EC_PUBKEY = bytes.fromhex("2a8648ce3d0201")           # 1.2.840.10045.2.1
OID_P256 = bytes.fromhex("2a8648ce3d030107")              # 1.2.840.10045.3.1.7
OID_SAN = bytes.fromhex("551d11")                         # 2.5.29.17

assert len(DER) == WC == 420
cert_tag, cert_hl, cert_vl = tlv(DER, 0)
assert cert_tag == 0x30 and cert_hl + cert_vl == len(DER)
TOP = children(DER, 0)
assert [t for _, t, _, _ in TOP] == [0x30, 0x30, 0x03]
(TBS_OFF, _, TBS_HL, TBS_VL), (SA_OFF, _, SA_HL, SA_VL), (SV_OFF, _, SV_HL, SV_VL) = TOP
TBS = children(DER, TBS_OFF)
assert [t for _, t, _, _ in TBS] == [0xA0, 0x02, 0x30, 0x30, 0x30, 0x30, 0x30, 0xA3]
NAMES = ["version", "serial", "sigalg", "issuer", "validity", "subject", "spki", "ext"]
F = {n: (o, h + v) for n, (o, _, h, v) in zip(NAMES, TBS)}
assert cn_of(DER, F["issuer"][0]) == ISSU == "Crook2Root Demo Root CA"
assert cn_of(DER, F["subject"][0]) == SUBJ == "demo.example.test"
v_off = F["validity"][0]
nb, na = children(DER, v_off)
t0 = dt.datetime.strptime(DER[nb[0] + nb[2]:nb[0] + nb[2] + nb[3]].decode(), "%y%m%d%H%M%SZ")
t1 = dt.datetime.strptime(DER[na[0] + na[2]:na[0] + na[2] + na[3]].decode(), "%y%m%d%H%M%SZ")
assert (t1 - t0).days == 365
assert OID_ECDSA_SHA256 in DER[F["sigalg"][0]:sum(F["sigalg"])] and OID_ECDSA_SHA256 in DER[SA_OFF:SV_OFF]
assert OID_EC_PUBKEY in DER[F["spki"][0]:sum(F["spki"])] and OID_P256 in DER[F["spki"][0]:sum(F["spki"])]
ext = DER[F["ext"][0]:sum(F["ext"])]
assert OID_SAN in ext and b"demo.example.test" in ext
SERIAL_LEN = TBS[1][3]
SIG_LEN = SV_VL - 1                                      # BIT STRING: one unused-bits byte
assert SERIAL_LEN == 20 and F["spki"][1] == 91 and F["ext"][1] == 98
assert DER[SV_OFF + SV_HL] == 0 and DER[SV_OFF + SV_HL + 1] == 0x30      # no unused bits; a DER (r, s) pair
assert SIG_LEN == DER[SV_OFF + SV_HL + 2] + 2

SEGS = [("hdr", "outer header", 0, cert_hl, "SEQUENCE · Certificate", False),
        ("tbshdr", "tbs header", TBS_OFF, TBS_HL, "SEQUENCE · tbsCertificate", False)] + \
       [(n, n, o, ln, "", n in ("issuer", "subject", "spki")) for n, (o, ln) in F.items()] + \
       [("sa", "sigalg", SA_OFF, SA_HL + SA_VL, "", False),
        ("sv", "signature", SV_OFF, SV_HL + SV_VL, "", True)]
assert sum(s[3] for s in SEGS) == len(DER)
LABEL = {"version": "v3", "serial": "serial", "sigalg": "alg", "issuer": "issuer", "validity": "validity",
         "subject": "subject", "spki": "public key", "ext": "extensions", "sa": "alg", "sv": "signature"}

# ---- geometry ------------------------------------------------------------------------
X0, X1 = 40, 680
BPX = (X1 - X0) / len(DER)
BY = 150
BH = 44

CSS = """
    .sg      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .sg-h    { fill: var(--c2r-line, #2F3440); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .sg-a    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.16; stroke: $ACC; stroke-width: 1.25; }
    .brk     { stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1.25; fill: none; }
    .brk-a   { stroke: $ACC; stroke-width: 1.5; fill: none; }
    .lead    { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .hit     { fill: transparent; }
    .sl      { fill: var(--c2r-text, #E6E8EE); font-size: 10px; font-weight: 600; }
    .sl-a    { fill: $ACC; font-size: 10px; font-weight: 600; }
    .sn      { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .bl      { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; font-weight: 600; }
    .bl-a    { fill: $ACC; font-size: 11.5px; font-weight: 600; }
    .tk      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .tv      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .tv-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TBS_LEN = TBS_HL + TBS_VL
SIGPART = len(DER) - cert_hl - TBS_LEN
TITLE = f"The example certificate's {len(DER)} DER bytes, field by field, to scale"
DESC = (f"The {len(DER)} DER bytes of the note's certificate drawn as one bar to scale. After a {cert_hl}-byte outer "
        f"header come {TBS_LEN} bytes of tbsCertificate — the part the CA signs: its own header, the version, a "
        f"{SERIAL_LEN}-byte serial number, the signature algorithm, the issuer {ISSU}, the validity window of 365 days, "
        f"the subject {SUBJ}, a {F['spki'][1]}-byte P-256 public key and {F['ext'][1]} bytes of extensions including "
        f"the subjectAltName. The final {SIGPART} bytes are the CA's signature: the algorithm ecdsa-with-SHA256 again "
        f"and the signature value, computed over exactly the tbsCertificate bytes. Change any of those bytes and the "
        f"signature no longer verifies.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">What 420 bytes of certificate hold '
          '<tspan class="sub" dx="8">X.509 · DER · RFC 5280 · to scale</tspan></text>')
    # brackets: tbsCertificate above, signature part below
    tx0, tx1 = X0 + TBS_OFF * BPX, X0 + (TBS_OFF + TBS_LEN) * BPX
    d.add(f'<path class="brk" d="M{tx0 + 1:.1f} {BY - 36} v-6 H{tx1 - 1:.1f} v6"/>')
    d.text((tx0 + tx1) / 2, BY - 50, f"tbsCertificate · {TBS_LEN} bytes · what the CA signs", "bl", "middle")
    sx0, sx1 = X0 + SA_OFF * BPX, X0 + len(DER) * BPX
    d.add(f'<path class="brk-a" d="M{sx0 + 1:.1f} {BY + BH + 30} v6 H{sx1 - 1:.1f} v-6"/>')
    d.text(sx1, BY + BH + 52, f"the CA's signature · {SIGPART} bytes", "bl-a", "end")
    for i, (key, name, off, ln, _, hot) in enumerate(SEGS):
        x0, x1 = X0 + off * BPX, X0 + (off + ln) * BPX
        cls = "sg-h" if key in ("hdr", "tbshdr") else ("sg-a" if hot else "sg")
        grouped = key not in ("hdr", "tbshdr")
        if grouped:
            d.add(f'<g id="{d.p}f-{key}">')
            d.add(f'<rect class="hit" x="{x0:.1f}" y="{BY - 30}" width="{max(x1 - x0, 6):.1f}" height="{BH + 60}"/>', 4)
        ind = 4 if grouped else 0
        d.add(f'<rect class="{cls}" x="{x0 + .5:.1f}" y="{BY + .5}" width="{max(x1 - x0 - 1, 1):.1f}" height="{BH}" rx="2"/>', ind)
        if grouped:
            cx = (x0 + x1) / 2
            if x1 - x0 >= 40:
                d.add(f'<text class="{"sl-a" if hot else "sl"}" x="{cx:.1f}" y="{BY + 20}" text-anchor="middle">{LABEL[key]}</text>', ind)
                d.add(f'<text class="sn mono" x="{cx:.1f}" y="{BY + 34}" text-anchor="middle">{ln} B</text>', ind)
            else:
                up = key in ("version", "sa")
                tier = 30 if key == "sigalg" else 16
                ly = BY - 12 if up else BY + BH + tier
                d.add(f'<path class="lead" d="M{cx:.1f} {BY if up else BY + BH} V{ly + (4 if up else -10)}"/>', ind)
                d.add(f'<text class="sn mono" x="{cx:.1f}" y="{ly}" text-anchor="middle">{LABEL[key]} {ln}</text>', ind)
            d.add('</g>')
    # decoded values table
    ty = BY + BH + 86
    rows = [("issuer", ISSU, False), ("subject", SUBJ, True), ("valid", f"{t0:%Y-%m-%d} → {t1:%Y-%m-%d} (365 days)", False),
            ("key", "EC P-256 (id-ecPublicKey, prime256v1)", False), ("extension", "subjectAltName = DNS:demo.example.test", True),
            ("signature", "ecdsa-with-SHA256, over the tbsCertificate bytes", True)]
    for i, (k, v, hot) in enumerate(rows):
        x = 40 + (i % 2) * 320
        y = ty + (i // 2) * 34
        d.text(x, y, k, "tk")
        d.text(x, y + 15, v, "tv-a mono" if hot else "tv mono")
    ry = ty + 3 * 34 + 26
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">Trust is a signature over bytes. </tspan>'
          'The CA signed bytes 4 to 333; alter any of them — the name,</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">the key, the dates — and the last 86 no longer verify.</text>')
    return ry + 20


CARDS = {
    "serial": ("serial number", f"{SERIAL_LEN} bytes", [
        ("is", "unique per CA", "how revocation names a certificate", False),
        ("value", DER[TBS[1][0] + 2:TBS[1][0] + 8].hex() + "…", "chosen randomly by openssl", False)]),
    "issuer": ("issuer", ISSU, [
        ("is", "the CA's name", "must match the next certificate's subject", True),
        ("check", "chain building", "error 20 when it leads nowhere trusted", False)]),
    "validity": ("validity", "365 days", [
        ("notBefore", f"{t0:%Y-%m-%d %H:%M:%S}", "UTC", False),
        ("notAfter", f"{t1:%Y-%m-%d %H:%M:%S}", "error 10 after this", True)]),
    "subject": ("subject", SUBJ, [
        ("is", "the named identity", "the CN", False),
        ("browsers", "match subjectAltName", "error 62 on a mismatch", True)]),
    "spki": ("subject public key", f"{F['spki'][1]} bytes", [
        ("algorithm", "EC, curve P-256", "id-ecPublicKey · prime256v1", False),
        ("the point", "65 bytes, uncompressed", "04 ‖ x ‖ y", False),
        ("the binding", "this key ↔ this name", "the whole point of the certificate", True)]),
    "ext": ("extensions", f"{F['ext'][1]} bytes", [
        ("subjectAltName", "DNS:demo.example.test", "what hostnames match", True),
        ("key identifiers", "subject and authority", "link this cert to its issuer's key", False)]),
    "sigalg": ("signature algorithm", "inside tbs", [
        ("is", "ecdsa-with-SHA256", "repeated after tbs", False),
        ("why twice", "the signed copy", "cannot be swapped for a weaker one", True)]),
    "sa": ("signature algorithm", "outside tbs", [
        ("must equal", "the signed copy inside", "RFC 5280 requires it", True)]),
    "sv": ("signature value", f"{SV_HL + SV_VL} bytes", [
        ("is", "an ECDSA signature", "the DER pair (r, s)", False),
        ("over", "the tbsCertificate", "bytes 4 to 333", True),
        ("made with", "the CA's private key", "ca.key, never in the certificate", False)]),
    "version": ("version", "v3", [
        ("encoded", "02", "0-based: 2 means v3", False),
        ("needed for", "extensions", "v1 certificates have none", True)]),
}


def notch(k):
    off, ln = {s[0]: (s[2], s[3]) for s in SEGS}[k]
    return round(X0 + (off + ln / 2) * BPX)


def static():
    d = Doc(SLUG, "xda-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "xda-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see what a verifier does with it.")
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
                 emphasis="the tbsCertificate span the CA signs, and the signature that covers it",
                 resting="all DER fields to scale with their decoded values (static asset)",
                 a11y={"static": {"title_id": "xda-s-title", "desc_id": "xda-s-desc"},
                       "interactive": {"title_id": "xda-i-title", "desc_id": "xda-i-desc",
                                       "fields": "the tbsCertificate fields and the signature, keyboard focusable"}},
                 facts={"source": "the note's PEM certificate and its openssl output",
                        "model": "RFC 5280: Certificate = SEQUENCE { tbsCertificate, signatureAlgorithm, signatureValue }",
                        "verified": ("The generator walks the DER itself and asserts 420 bytes, the eight tbs fields, "
                                     "the issuer and subject the note prints, a 365-day validity, the SAN and the "
                                     "encoded OIDs for P-256 and ecdsa-with-SHA256.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""appcontainer-sid-derivation — from an AppContainer profile name to its 40-byte package SID.

Used in OS Internals/Windows/Windows AppContainer & Job Objects.md ("The AppContainer Token").
Writes, next to this file:
    appcontainer-sid-derivation.svg              static (embedded in the note)
    appcontainer-sid-derivation.interactive.svg  interactive (the website)
    appcontainer-sid-derivation.yaml             sidecar

Nothing drawn is typed in by hand. The generator reads the profile name from the note,
lowercases it, encodes it as UTF-16LE and hashes it with SHA-256; reads the first 28 digest
bytes as seven little-endian 32-bit sub-authorities; and builds the binary SID from them. It
then asserts that the result equals the PackageSid in the note's !token output, the directory
name in its !object output, and every number in the embed's alt text. Along the way it checks
the rest of the note's debugger output: the job's LimitFlags against the four flag names and
values, the memory limit, the logon SID against the authentication ID, the user and primary
group against one domain SID, the parent PID against the handles note, and that the
container's LedgerViewRecent is a different object from the sections note's.

    python3 assets/os-internals/appcontainer-sid-derivation.py
"""
import hashlib
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "appcontainer-sid-derivation"
CREATED = "2026-10-13"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
WIN = "OS Internals/Windows/"
NOTE = WIN + "Windows AppContainer & Job Objects.md"
TEXT = (ROOT / NOTE).read_text(encoding="utf-8")
HANDLES = (ROOT / (WIN + "Windows Handles & Object Manager.md")).read_text(encoding="utf-8")
SECTIONS = (ROOT / (WIN + "Windows Sections & Shared Memory.md")).read_text(encoding="utf-8")

# ---- the derivation ----------------------------------------------------------------------------
NAME = re.search(r"from the AppContainer's profile name, `([^`]+)`", TEXT)[1]
LOWER = NAME.lower()
assert f"`{LOWER}`" in TEXT or LOWER in TEXT
UTF16 = LOWER.encode("utf-16-le")
DIGEST = hashlib.sha256(UTF16).digest()
RIDS = struct.unpack("<7I", DIGEST[:28])
SUBS = (2,) + RIDS
BINARY = bytes([1, len(SUBS)]) + (15).to_bytes(6, "big") + struct.pack(f"<{len(SUBS)}I", *SUBS)
SID = "S-1-15-" + "-".join(str(s) for s in SUBS)
assert len(UTF16) == 36 and len(BINARY) == 40 and BINARY[1] == 8

# ---- the note agrees with it -------------------------------------------------------------------
assert re.search(r"^PackageSid: (\S+)$", TEXT, re.M)[1] == SID
assert re.search(r"!object \\Sessions\\1\\AppContainerNamedObjects\\(\S+)", TEXT)[1] == SID
assert re.search(r"Directory Object: \w+\s+Name: (\S+)", TEXT)[1] == SID
alt = re.search(r"!\[\[" + SLUG + r"\.svg\|([^\]]+)\]\]", TEXT)[1]
assert all(str(r) in alt for r in RIDS) and f"{len(UTF16)} bytes" in alt and "40 bytes" in alt
assert f"sub-authority count {len(SUBS)}" in alt and DIGEST[:4].hex(" ") in alt
assert re.search(r"^CapabilityCount: (\d+)", TEXT, re.M)[1] == "0"

LIMITS = {"JOB_OBJECT_LIMIT_ACTIVE_PROCESS": 0x8, "JOB_OBJECT_LIMIT_PROCESS_MEMORY": 0x100,
          "JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION": 0x400, "JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE": 0x2000}
flags = int(re.search(r"LimitFlags: (0x[0-9a-f]+)", TEXT)[1], 16)
listed = re.findall(r"^    (JOB_OBJECT_LIMIT_\w+)$", TEXT, re.M)
assert sorted(listed) == sorted(LIMITS) and sum(LIMITS.values()) == flags
assert all(f"`0x{v:x}`" in TEXT for v in LIMITS.values())
assert int(re.search(r"ProcessMemoryLimit:\s+(0x\w+)", TEXT)[1], 16) == 256 << 20 and "256 MB" in TEXT

user = re.search(r"^User: (S-1-5-21-[\d-]+)-(\d+)$", TEXT, re.M)
assert re.search(r"^Primary Group: (S-1-5-21-[\d-]+)-513$", TEXT, re.M)[1] == user[1]
assert f"{user[1]}-513" in TEXT and f"RID `{user[2]}`" in TEXT
luid = int(re.search(r"Authentication ID:\s+\(0,(\w+)\)", TEXT)[1], 16)
assert f"S-1-5-5-0-{luid}" in TEXT and f"`0x{luid:x}`" in TEXT
assert re.search(r"^ 00 S-1-16-(\d+)$", TEXT, re.M)[1] == "4096"

parent = re.search(r"Cid: 23d4\s+Peb: \w+\s+ParentCid: (\w+)", TEXT)[1]
assert re.search(rf"Cid: {parent}\s+Peb:", HANDLES)
theirs = re.search(r"Object: (\w+)\s+Type: \(\w+\) Section", SECTIONS)[1]
ours = re.search(r"^\s+\d+\s+(\w+) Section\s+LedgerViewRecent", TEXT, re.M)[1]
assert ours != theirs and f"`{theirs}`" in TEXT and f"`{ours}`" in TEXT
dir_type = re.search(r"Object: \w+\s+Type: \((\w+)\) Directory", TEXT)[1]
assert re.search(rf"Type: \({dir_type}\) Directory", HANDLES)

# ---- geometry ------------------------------------------------------------------------
X0 = 40
DC = 20                      # digest cell width: 32 cells = 640 px
SC = 16                      # SID cell width: 40 cells = 640 px
CH = 24
Y_NAME, Y_DIG, Y_SID = 92, 196, 318


def hx(b):
    return f"{b:02x}"


CSS = """
    .box     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; stroke: $ACC; stroke-width: 1; }
    .cell-q  { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; stroke-dasharray: 3 3; }
    .band    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.07; stroke: $ACC; stroke-opacity: 0.5; stroke-width: 1; stroke-dasharray: 4 3; }
    .hit     { fill: transparent; }
    .step    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; letter-spacing: 0.02em; }
    .t1      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .t2      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .t3      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .t3-a    { fill: $ACC; font-size: 10px; }
    .byte    { fill: var(--c2r-text-soft, #C9CED6); font-size: 10px; }
    .byte-q  { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .rid     { fill: $ACC; font-size: 10px; }
    .sid     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .sid-a   { fill: $ACC; font-size: 11px; }
    .ln      { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.8; stroke-width: 1; fill: none; }
    .arw     { fill: var(--c2r-muted, #9BA3AF); }
    .brk     { stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; fill: none; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"How the package SID of the {NAME} AppContainer is derived from its name"
DESC = (f"The profile name {NAME} is lowercased to {LOWER} and encoded as UTF-16LE, {len(UTF16)} bytes. Its SHA-256 "
        f"digest is 32 bytes beginning {DIGEST[:4].hex(' ')}. The first 28 bytes, read as seven little-endian 32-bit "
        f"numbers, are {', '.join(str(r) for r in RIDS[:-1])} and {RIDS[-1]}; the last 4 bytes are discarded. The binary "
        f"SID is 40 bytes: revision 1, sub-authority count {len(SUBS)}, identifier authority 15 in six big-endian bytes, "
        f"sub-authority 2 in four little-endian bytes marking an AppContainer, then the same 28 digest bytes unchanged. "
        f"As text it is {SID}.")


def arrow_r(d, x0, x1, y):
    d.add(f'<path class="ln" d="M{x0} {y} H{x1 - 6}"/>')
    d.add(f'<path class="arw" d="M{x1} {y} l-6 -3.5 v7 z"/>')


def arrow_d(d, x, y0, y1):
    d.add(f'<path class="ln" d="M{x} {y0} V{y1 - 6}"/>')
    d.add(f'<path class="arw" d="M{x} {y1} l-3.5 -6 h7 z"/>')


def g(d, key):
    d.add(f'<g id="{d.p}f-{key}">')


def name_row(d):
    d.add(f'<text class="step" x="{X0}" y="{Y_NAME - 12}">1 · the profile name, lowercased and encoded</text>')
    boxes = [(X0, 170, NAME, "profile name"), (250, 170, LOWER, "lowercased"),
             (460, 220, " ".join(hx(b) for b in UTF16[:8]) + " …", f"UTF-16LE · {len(UTF16)} bytes")]
    g(d, "name")
    d.add(f'<rect class="hit" x="{X0}" y="{Y_NAME}" width="{W - 2 * X0}" height="46"/>', 4)
    for x, w, a, b in boxes:
        d.add(f'<rect class="box" x="{x + .5}" y="{Y_NAME + .5}" width="{w - 1}" height="45" rx="3"/>', 4)
        d.add(f'<text class="t1 mono" x="{x + 10}" y="{Y_NAME + 19}">{esc(a)}</text>', 4)
        d.add(f'<text class="t3" x="{x + 10}" y="{Y_NAME + 36}">{esc(b)}</text>', 4)
    d.add('</g>')
    arrow_r(d, X0 + 170, 250, Y_NAME + 23)
    arrow_r(d, 420, 460, Y_NAME + 23)
    arrow_d(d, 570, Y_NAME + 46, Y_DIG - 2)
    d.add(f'<text class="t3" x="580" y="{(Y_NAME + 46 + Y_DIG) / 2 + 4}">SHA-256</text>')


def digest_row(d):
    d.add(f'<text class="step" x="{X0}" y="{Y_DIG - 12}">2 · the SHA-256 digest, 32 bytes</text>')
    g(d, "digest")
    d.add(f'<rect class="hit" x="{X0}" y="{Y_DIG}" width="{28 * DC}" height="{CH + 26}"/>', 4)
    for i, b in enumerate(DIGEST[:28]):
        x = X0 + DC * i
        d.add(f'<rect class="cell-a" x="{x + .5}" y="{Y_DIG + .5}" width="{DC - 1}" height="{CH - 1}"/>', 4)
        d.add(f'<text class="byte mono" x="{x + DC / 2}" y="{Y_DIG + 16}" text-anchor="middle">{hx(b)}</text>', 4)
    for k, r in enumerate(RIDS):
        cx = X0 + 4 * DC * k + 2 * DC
        d.add(f'<path class="brk" d="M{X0 + 4 * DC * k + 3} {Y_DIG + CH + 4} v3 H{X0 + 4 * DC * (k + 1) - 3} v-3"/>', 4)
        d.add(f'<text class="rid mono" x="{cx}" y="{Y_DIG + CH + 20}" text-anchor="middle">{r}</text>', 4)
    d.add('</g>')
    g(d, "unused")
    d.add(f'<rect class="hit" x="{X0 + 28 * DC}" y="{Y_DIG}" width="{4 * DC}" height="{CH + 26}"/>', 4)
    for i, b in enumerate(DIGEST[28:], 28):
        x = X0 + DC * i
        d.add(f'<rect class="cell-q" x="{x + .5}" y="{Y_DIG + .5}" width="{DC - 1}" height="{CH - 1}"/>', 4)
        d.add(f'<text class="byte-q mono" x="{x + DC / 2}" y="{Y_DIG + 16}" text-anchor="middle">{hx(b)}</text>', 4)
    d.add(f'<text class="t3" x="{X0 + 30 * DC}" y="{Y_DIG + CH + 20}" text-anchor="middle">discarded</text>', 4)
    d.add('</g>')
    # the 28 bytes travel into the SID unchanged
    top, bot = Y_DIG + CH + 30, Y_SID - 4
    d.add(f'<path class="band" d="M{X0} {top} H{X0 + 28 * DC} L{X0 + 40 * SC} {bot} H{X0 + 12 * SC} Z"/>')
    d.add(f'<text class="t3-a" x="{(X0 + 28 * DC + X0 + 40 * SC) / 2 - 150}" y="{(top + bot) / 2 + 4}" '
          'text-anchor="middle">same 28 bytes, copied unchanged</text>')


SID_FIELDS = [  # key, first byte, last byte, label, note, nudge right (labels clear their neighbours)
    ("header", 0, 1, f"1 · {len(SUBS)}", "rev · count", 0),
    ("auth", 2, 7, "authority 15", "big-endian", 4),
    ("sub2", 8, 11, "2 = AppContainer", "little-endian", 10),
    ("hash", 12, 39, "seven sub-authorities from the digest", "little-endian: the digest bytes as they are", 0),
]


def sid_row(d):
    d.add(f'<text class="step" x="{X0}" y="{Y_SID - 12}">3 · the binary SID</text>')
    for key, a, b, label, note, nudge in SID_FIELDS:
        g(d, key)
        x0, x1 = X0 + SC * a, X0 + SC * (b + 1)
        d.add(f'<rect class="hit" x="{x0}" y="{Y_SID}" width="{x1 - x0}" height="{CH + 44}"/>', 4)
        for i in range(a, b + 1):
            x = X0 + SC * i
            cls = "cell-a" if key == "hash" else "cell"
            d.add(f'<rect class="{cls}" x="{x + .5}" y="{Y_SID + .5}" width="{SC - 1}" height="{CH - 1}"/>', 4)
            d.add(f'<text class="byte mono" x="{x + SC / 2}" y="{Y_SID + 16}" text-anchor="middle">'
                  f'{hx(BINARY[i])}</text>', 4)
        d.add(f'<path class="brk" d="M{x0 + 2} {Y_SID + CH + 4} v3 H{x1 - 2} v-3"/>', 4)
        cx = (x0 + x1) / 2 + nudge
        anchor = "start" if key == "header" else "middle"
        tx = x0 + 1 if key == "header" else cx
        d.add(f'<text class="t2" x="{tx}" y="{Y_SID + CH + 21}" text-anchor="{anchor}">{esc(label)}</text>', 4)
        d.add(f'<text class="t3" x="{tx}" y="{Y_SID + CH + 35}" text-anchor="{anchor}">{esc(note)}</text>', 4)
        d.add('</g>')


def text_row(d):
    y = Y_SID + CH + 76
    d.add(f'<text class="step" x="{X0}" y="{y}">4 · written as text</text>')
    rest = "-".join(str(r) for r in RIDS)
    d.add(f'<text class="sid mono" x="{X0}" y="{y + 22}">S-1-15-2-<tspan class="sid-a">{rest}</tspan></text>')
    ry = y + 62
    d.add(f'<text class="read" x="{X0}" y="{ry}"><tspan class="read-a">The SID is a hash of the name. </tspan>'
          'The same name gives the same SID on every machine,</text>')
    d.add(f'<text class="read" x="{X0}" y="{ry + 20}">so no registry or directory has to record it: anything that knows the name can compute it.</text>')
    return ry + 20


def drawing(d):
    d.add(f'<text class="title" x="{X0}" y="42">From a name to a package SID '
          f'<tspan class="sub" dx="8">the {esc(NAME)} AppContainer</tspan></text>')
    name_row(d)
    digest_row(d)
    sid_row(d)
    return text_row(d)


CARDS = {
    "name": ("Profile name", NAME, [
        ("lowercased", LOWER, "so case never changes the SID", True),
        ("encoded", "UTF-16LE", f"{len(UTF16)} bytes, two per character", False),
        ("chosen by", "the broker", "ledgerview.exe, at profile creation", False)]),
    "digest": ("SHA-256 digest", "bytes 0–27 of 32", [
        ("read as", "7 × uint32", "little-endian", True),
        ("first", f"{DIGEST[:4].hex(' ')}", f"= {RIDS[0]}", False),
        ("last used", f"{DIGEST[24:28].hex(' ')}", f"= {RIDS[-1]}", False)]),
    "unused": ("Digest bytes 28–31", "discarded", [
        ("bytes", DIGEST[28:].hex(" "), "not part of any SID", False),
        ("why", "8 sub-authorities", "is all the SID carries", True),
        ("so", "224 bits of hash", "identify the container", False)]),
    "header": ("SID header", "2 bytes", [
        ("revision", "1", "the only SID revision", False),
        ("count", f"{len(SUBS)}", "sub-authorities that follow", True),
        ("size", f"8 + 4 × {len(SUBS)}", "= 40 bytes", False)]),
    "auth": ("Identifier authority", "15", [
        ("meaning", "app packages", "APPLICATION_PACKAGE_AUTHORITY", True),
        ("stored", "6 bytes", "big-endian, unlike the rest", False),
        ("also used by", "S-1-15-3-…", "capability SIDs", False)]),
    "sub2": ("First sub-authority", "2", [
        ("means", "AppContainer", "package SID", True),
        ("S-1-15-2-1", "ALL APPLICATION", "PACKAGES group", False),
        ("stored", "02 00 00 00", "little-endian", False)]),
    "hash": ("Sub-authorities 2–8", "from the digest", [
        ("bytes", "the digest's 0–27", "copied without change", True),
        ("printed", "as decimal", "each read little-endian", False),
        ("found in", "the token, ACLs", "and the namespace path", False)]),
}
NOTCH = {"name": 340, "digest": 320, "unused": 640, "header": 56, "auth": 120, "sub2": 200, "hash": 456}


def static():
    d = Doc(SLUG, "acs-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "acs-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}f-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a field, or Tab to it, to see what it holds.")
    drawer(d, ct, ch, CARDS, NOTCH)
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
                 emphasis="the 28 digest bytes that become the SID's last seven sub-authorities unchanged",
                 resting="name, digest, binary SID and text form, top to bottom (static asset)",
                 a11y={"static": {"title_id": "acs-s-title", "desc_id": "acs-s-desc"},
                       "interactive": {"title_id": "acs-i-title", "desc_id": "acs-i-desc",
                                       "fields": "the name, the used and discarded digest bytes, and the four SID fields"}},
                 facts={"source": "the profile name in the note, hashed by the generator; the note's !token, !object "
                                  "and !job output; the handles and sections notes for the parent PID and section object",
                        "model": "package SID = S-1-15-2 followed by the first 28 bytes of SHA-256 over the lowercased "
                                 "UTF-16LE name, read as seven little-endian 32-bit sub-authorities",
                        "omitted": "capability SIDs, which hash capability names by a related scheme",
                        "verified": ("The generator recomputes the hash, the seven sub-authorities and the 40-byte binary "
                                     "SID, asserts them against the note's PackageSid, namespace directory and alt text, and "
                                     "checks the job flags, memory limit, logon SID, domain SID, parent PID and section "
                                     "object against the note and its neighbours.")})
    for f in out:
        print("wrote", f.relative_to(ROOT))


if __name__ == "__main__":
    main()

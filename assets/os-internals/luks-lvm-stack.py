#!/usr/bin/env python3
"""luks-lvm-stack — how a byte reaches the platter: partition, LUKS, LVM, filesystem, each seeing only the layer below.

Used in OS Internals/Linux/Linux Memory & Storage Internals.md ("The block stack & device
mapper"). Writes, next to this file:
    luks-lvm-stack.svg              static (embedded in the note)
    luks-lvm-stack.interactive.svg  interactive (the website)
    luks-lvm-stack.yaml             sidecar

The lsblk tree and the luksDump fields are parsed from the note. The generator rebuilds
the device-mapper stack for the encrypted partition — the crypto_LUKS partition, the
dm-crypt mapping over it, the LVM physical volume it exposes, and the two logical volumes
and their filesystems — and draws each layer nested inside the one it sits on, so it is
visible that each layer transforms and only sees the layer directly beneath. It asserts
the note's facts: p3 is crypto_LUKS, its child is the dm-crypt LVM2_member, and the two
logical volumes carry the note's filesystems and mount points.

    python3 assets/os-internals/luks-lvm-stack.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "luks-lvm-stack"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/Linux/Linux Memory & Storage Internals.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

assert "crypto_LUKS 474G" in TEXT and "cryptroot    crypt LVM2_member" in TEXT
ALL_LV = re.findall(r"[├└]─(vg-\w+)\s+lvm\s+(\w+)\s+(\d+G)\s+(\S+)", TEXT)
LV = [(n, fs, sz, mp) for n, fs, sz, mp in ALL_LV if mp.startswith("/")]      # the filesystem volumes, not swap
assert LV == [("vg-root", "ext4", "120G", "/"), ("vg-home", "xfs", "340G", "/home")]
DUMP = dict(re.findall(r"(Version|Cipher|PBKDF):\s+(\S+)", TEXT))
assert DUMP == {"Version": "2", "Cipher": "aes-xts-plain64", "PBKDF": "argon2id"}

LAYERS = [  # key, name, kind, detail — outermost (physical) to the mapping
    ("part", "nvme0n1p3", "partition", "crypto_LUKS · 474G of ciphertext on disk"),
    ("crypt", "cryptroot", "dm-crypt", f"{DUMP['Cipher']} · unlocked with {DUMP['PBKDF']}"),
    ("pv", "LVM physical volume", "LVM2_member", "the decrypted 474G, handed to LVM"),
]

# ---- geometry ------------------------------------------------------------------------
X0 = 44
FULLW = 632
TOP = 108
LH = 40                               # nesting step: header height per layer
INSET = 26                            # horizontal inset per layer
LVY = TOP + 3 * LH + 18
LVH = 92

CSS = """
    .part    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .crypt   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.10; stroke: $ACC; stroke-width: 1.5; }
    .pv      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.25; }
    .lv      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .lv-a    { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .hit     { fill: transparent; }
    .key     { fill: $ACC; }
    .ln      { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .lk      { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .ld      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .lvn     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .lvf     { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .lvm     { fill: $ACC; font-size: 11px; font-weight: 600; }
    .side    { fill: var(--c2r-muted, #9BA3AF); font-size: 10px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "The encrypted storage stack: partition, LUKS, LVM, filesystem, each layer seeing only the one beneath it"
DESC = ("The device-mapper stack for the encrypted partition in the note's lsblk output, drawn as nested layers. On "
        "disk, nvme0n1p3 is a 474G crypto_LUKS partition holding only ciphertext. The dm-crypt mapping named "
        "cryptroot sits over it, transforming sectors through aes-xts-plain64 once a passphrase unlocks the volume "
        "key with argon2id. Above that, the decrypted space becomes an LVM physical volume, which LVM carves into two "
        "logical volumes: vg-root, 120G of ext4 mounted at /, and vg-home, 340G of xfs mounted at /home. Each layer "
        "transforms the one below and sees nothing above it, which is why a failure at any level looks like corruption "
        "at the top, and why the passphrase protects data only until the volume is unlocked.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">One partition, four translations '
          '<tspan class="sub" dx="8">nvme0n1p3 · each layer only sees the layer below</tspan></text>')
    # nested layers
    for i, (key, name, kind, detail) in enumerate(LAYERS):
        x = X0 + i * INSET
        w = FULLW - 2 * i * INSET
        y = TOP + i * LH
        h = (LVY + LVH + 16) - y - i * 5
        d.add(f'<g id="{d.p}l-{key}">')
        d.add(f'<rect class="hit" x="{x}" y="{y}" width="{w}" height="34"/>', 4)
        d.add(f'<rect class="{key}" x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h}" rx="6"/>', 4)
        d.add(f'<text class="ln mono" x="{x + 14}" y="{y + 21}">{esc(name)}</text>', 4)
        d.add(f'<text class="lk" x="{x + 14 + len(name) * 8 + 14}" y="{y + 21}">{esc(kind)}</text>', 4)
        d.add(f'<text class="ld" x="{x + w - 14}" y="{y + 21}" text-anchor="end">{esc(detail)}</text>', 4)
        d.add('</g>')
    # the two logical volumes, inside the PV layer
    px = X0 + 3 * INSET
    innerw = FULLW - 6 * INSET
    gap = 14
    lvw = (innerw - gap) / 2
    for j, (lvn, fs, size, mount) in enumerate(LV):
        lx = px + j * (lvw + gap)
        d.add(f'<g id="{d.p}v-{lvn}">')
        d.add(f'<rect class="{"lv-a" if lvn == "vg-home" else "lv"} hl" x="{lx + .5}" y="{LVY + .5}" width="{lvw - 1:.1f}" height="{LVH}" rx="5"/>', 4)
        d.add(f'<text class="lvn mono" x="{lx + 14}" y="{LVY + 24}">{esc(lvn)}</text>', 4)
        d.add(f'<text class="lvf mono" x="{lx + 14}" y="{LVY + 44}">{esc(fs)} · {esc(size)}</text>', 4)
        d.add(f'<text class="lvm mono" x="{lx + 14}" y="{LVY + 66}">mounted at {esc(mount)}</text>', 4)
        d.add(f'<text class="side" x="{lx + 14}" y="{LVY + 84}">a filesystem, unaware it sits on crypto</text>', 4)
        d.add('</g>')
    ry = LVY + LVH + 44
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The passphrase protects the bytes only until the volume is unlocked. </tspan>'
          f'Once cryptroot</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">is open, / and /home are ordinary filesystems — and a fault at any layer surfaces as corruption at the top.</text>')
    return ry + 20


CARDS = {
    "part": ("nvme0n1p3", "the on-disk partition", [
        ("holds", "crypto_LUKS, 474G", "ciphertext plus the LUKS header", False),
        ("header", f"LUKS version {DUMP['Version']}", "keyslots, salts, KDF parameters", False),
        ("without the key", "opaque", "this is all an offline attacker sees", True)]),
    "crypt": ("cryptroot", "the dm-crypt mapping", [
        ("cipher", DUMP["Cipher"], "sectors transformed on the way through", False),
        ("unlocked by", f"{DUMP['PBKDF']} KDF", "derives the key that unwraps the volume key", False),
        ("exposes", "plaintext sectors", "to whatever opens it — nothing above", True)]),
    "pv": ("LVM physical volume", "LVM2_member", [
        ("is", "the decrypted 474G", "LVM never sees the ciphertext", False),
        ("carves", "logical volumes", "vg-root and vg-home", False)]),
    "vg-root": ("vg-root", "120G ext4 at /", [
        ("filesystem", "ext4", "inodes, extents, a journal", False),
        ("sees", "only the block device", "not the crypto two layers down", True)]),
    "vg-home": ("vg-home", "340G xfs at /home", [
        ("filesystem", "xfs", "allocation groups, extents", False),
        ("sees", "only the block device", "each layer is blind to the ones above", True)]),
}


def static():
    d = Doc(SLUG, "lls-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "lls-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    keys = ["part", "crypt", "pv", "vg-root", "vg-home"]
    nodeify(d, [(f"{p}l-{k}" if k in ("part", "crypt", "pv") else f"{p}v-{k}", k,
                 f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in keys])
    idle(d, ct + ch / 2 + 4, "Hover a layer, or Tab to it, to see what it transforms and what it can see.")
    px = X0 + 3 * INSET
    innerw = FULLW - 6 * INSET
    lvw = (innerw - 14) / 2
    notch = {"part": X0 + 90, "crypt": X0 + INSET + 90, "pv": X0 + 2 * INSET + 120,
             "vg-root": round(px + lvw / 2), "vg-home": round(px + lvw + 14 + lvw / 2)}
    drawer(d, ct, ch, CARDS, notch)
    d.css = interactive_css(p, keys, "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="E", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the dm-crypt layer, above which everything is plaintext",
                 resting="the whole stack, partition to filesystems (static asset)",
                 a11y={"static": {"title_id": "lls-s-title", "desc_id": "lls-s-desc"},
                       "interactive": {"title_id": "lls-i-title", "desc_id": "lls-i-desc",
                                       "fields": "the five stack layers, keyboard focusable"}},
                 facts={"source": "the note's lsblk tree and luksDump output, parsed from the note",
                        "stack": "partition (crypto_LUKS) → dm-crypt → LVM PV → logical volumes → filesystems",
                        "verified": ("The generator asserts p3 is crypto_LUKS, its child is the dm-crypt "
                                     "LVM2_member, and the LVs are vg-root (ext4, /) and vg-home (xfs, /home).")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

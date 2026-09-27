#!/usr/bin/env python3
"""conversation-direction — reading a tshark conversation table by its arrows: download shape, upload shape.

Used in Networking/Network Analysis & Troubleshooting/Traffic Analysis & Flow Inspection.md
("Following a Stream", the conversation view). Writes, next to this file:
    conversation-direction.svg              static (embedded in the note)
    conversation-direction.interactive.svg  interactive (the website)
    conversation-direction.yaml             sidecar

The two rows are parsed from the note's `tshark -z conv,ip` excerpt. For each pair the
generator splits the traffic by direction — `<-` is what arrived at the first address,
`->` what the first address sent — and computes the average frame size each way, which
is the shape the note reads: data travels in near-full frames, acknowledgements in small
ones. It asserts the frame columns add up, that the workstation's page download is
inbound-heavy with small outbound frames, and that 10.10.10.99's conversation is the
reverse: over forty times more bytes out than in, in near-full frames, answered by
frames averaging under 70 bytes.

    python3 assets/networking/conversation-direction.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "conversation-direction"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "Networking/Network Analysis & Troubleshooting/Traffic Analysis & Flow Inspection.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")
UNIT = {"kB": 1_000, "MB": 1_000_000}

ROW = re.compile(r"^(\S+)\s+<-> (\S+)\s+(\d+) (\d+) (kB|MB)\s+(\d+) (\d+) (kB|MB)\s+(\d+) (\d+) (kB|MB)$", re.M)
CONV = []
for a, b, f_in, v_in, u_in, f_out, v_out, u_out, f_t, v_t, u_t in ROW.findall(TEXT):
    c = dict(a=a, b=b, f_in=int(f_in), b_in=int(v_in) * UNIT[u_in], f_out=int(f_out), b_out=int(v_out) * UNIT[u_out],
             f_t=int(f_t), b_t=int(v_t) * UNIT[u_t], s_in=f"{v_in} {u_in}", s_out=f"{v_out} {u_out}")
    assert c["f_in"] + c["f_out"] == c["f_t"]                                    # the frame columns add up
    assert abs(c["b_in"] + c["b_out"] - c["b_t"]) / c["b_t"] < 0.05              # bytes, to the rounding shown
    c["avg_in"], c["avg_out"] = c["b_in"] / c["f_in"], c["b_out"] / c["f_out"]
    CONV.append(c)
assert "tshark -r capture.pcap -q -z conv,ip" in TEXT and len(CONV) == 2
UP, DOWN = CONV                                                                  # the order the note prints them
assert UP["a"] == "10.10.10.99" and DOWN["a"] == "10.10.10.22"
assert DOWN["b_in"] > 10 * DOWN["b_out"] and DOWN["avg_out"] < 120               # a download: small frames leave
assert UP["b_out"] > 40 * UP["b_in"] and UP["avg_out"] > 1300 and UP["avg_in"] < 70   # the upload: acks come back

# ---- geometry ------------------------------------------------------------------------
TOP = 108
RH = 118
PX = [150, 412]                      # the two direction panels (left edges)
PW = 236
SCALE = 1500                         # average frame size axis, bytes


def fx(px, b):
    return px + PW * min(b, SCALE) / SCALE


CSS = """
    .row     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .row-a   { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .track   { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .bar     { fill: var(--c2r-text-soft, #C9CED6); fill-opacity: 0.35; stroke: var(--c2r-text-soft, #C9CED6); stroke-width: 1; }
    .bar-a   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.35; stroke: $ACC; stroke-width: 1.25; }
    .col-h   { fill: var(--c2r-text, #E6E8EE); font-size: 11.5px; font-weight: 600; }
    .col-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .pa      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; }
    .pb      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .big     { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .big-a   { fill: $ACC; font-size: 13px; font-weight: 600; }
    .q       { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .q-a     { fill: $ACC; font-size: 10.5px; font-weight: 600; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Two conversations read by direction: a page download and a fourteen-megabyte upload answered only by acknowledgements"
DESC = (f"The two rows of the note's conversation table, split by direction. For 10.10.10.22 talking to "
        f"{DOWN['b']}, {DOWN['s_in']} arrived in {DOWN['f_in']} frames averaging about {DOWN['avg_in']:,.0f} bytes, "
        f"and {DOWN['s_out']} left in {DOWN['f_out']} frames averaging about {DOWN['avg_out']:.0f} bytes: requests "
        f"and acknowledgements, the ordinary shape of a download. For 10.10.10.99 talking to {UP['b']}, the shape is "
        f"reversed: {UP['s_out']} left in {UP['f_out']:,} near-full frames averaging about {UP['avg_out']:,.0f} bytes, "
        f"and only {UP['s_in']} came back in {UP['f_in']:,} frames averaging about {UP['avg_in']:.0f} bytes — "
        f"acknowledgements and nothing else. No payload was read to see this.")


def panel(d, px, y, frames, sval, avg, hot, lab_q):
    d.add(f'<text class="{"big-a" if hot else "big"} mono" x="{px}" y="{y + 30}">{sval}</text>', 4)
    d.add(f'<text class="q" x="{px + 76}" y="{y + 30}">in {frames:,} frames</text>', 4)
    ty = y + 44
    d.add(f'<rect class="track" x="{px + .5}" y="{ty + .5}" width="{PW - 1}" height="13" rx="2"/>', 4)
    d.add(f'<rect class="{"bar-a" if hot else "bar"} hl" x="{px + .5}" y="{ty + .5}" width="{max(fx(px, avg) - px - 1, 2):.1f}" height="13" rx="2"/>', 4)
    d.add(f'<text class="{"q-a" if hot else "q"}" x="{px}" y="{ty + 30}">≈ {avg:,.0f} bytes per frame · {lab_q}</text>', 4)


def drawing(d):
    d.add('<text class="title" x="40" y="42">Which way the bytes went '
          '<tspan class="sub" dx="8">tshark -z conv,ip · split by direction, average frame size</tspan></text>')
    d.text(PX[0], TOP - 26, "<-  arrived at the first address", "col-h")
    d.text(PX[1], TOP - 26, "->  sent by the first address", "col-h")
    d.text(56, TOP - 10, "bytes / frame", "ax")
    for px in PX:
        for b in (0, 750, 1500):
            d.text(fx(px, b), TOP - 10, f"{b:,}", "ax mono", "middle" if b else "start")
    for r, c in enumerate(CONV):
        y = TOP + r * RH
        up = c is UP
        key = "up" if up else "down"
        d.add(f'<g id="{d.p}c-{key}">')
        d.add(f'<rect class="{"row-a" if up else "row"} hl" x="40.5" y="{y + .5}" width="639" height="{RH - 12}" rx="6"/>', 4)
        d.add(f'<text class="pa mono" x="56" y="{y + 30}">{c["a"]}</text>', 4)
        d.add(f'<text class="pb" x="56" y="{y + 46}">with</text>', 4)
        d.add(f'<text class="pb mono" x="56" y="{y + 62}">{c["b"]}</text>', 4)
        panel(d, PX[0], y, c["f_in"], c["s_in"], c["avg_in"], False, "acknowledgements" if up else "data")
        panel(d, PX[1], y, c["f_out"], c["s_out"], c["avg_out"], up, "data" if up else "requests and acks")
        d.add('</g>')
    ry = TOP + len(CONV) * RH + 26
    ratio = UP["b_out"] / UP["b_in"]
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The shape is the finding. </tspan>'
          f'A download brings big frames in and sends small ones out; 10.10.10.99 sent</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">about {ratio:.0f} times more than it received, to an outside address, and got back only receipts.</text>')
    return ry + 20


CARDS = {
    "down": ("10.10.10.22 with " + DOWN["b"], "the ordinary shape", [
        ("<- arrived", f"{DOWN['s_in']} in {DOWN['f_in']}", f"≈ {DOWN['avg_in']:,.0f} bytes each: the page", False),
        ("-> sent", f"{DOWN['s_out']} in {DOWN['f_out']}", f"≈ {DOWN['avg_out']:.0f} bytes each: requests, acks", False),
        ("reads as", "a download", "most bytes arrive", False)]),
    "up": ("10.10.10.99 with " + UP["b"], "the reversed shape", [
        ("-> sent", f"{UP['s_out']} in {UP['f_out']:,}", f"≈ {UP['avg_out']:,.0f} bytes each: data", True),
        ("<- arrived", f"{UP['s_in']} in {UP['f_in']:,}", f"≈ {UP['avg_in']:.0f} bytes each: acks only", False),
        ("reads as", "a large upload", "to an address with no business reason", True)]),
}


def static():
    d = Doc(SLUG, "cvd-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "cvd-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}c-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a conversation, or Tab to it, to read its two directions.")
    drawer(d, ct, ch, CARDS, {k: 96 for k in CARDS})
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
                 emphasis="10.10.10.99's outbound direction: near-full frames out, acknowledgements back",
                 resting="both conversations, both directions (static asset)",
                 a11y={"static": {"title_id": "cvd-s-title", "desc_id": "cvd-s-desc"},
                       "interactive": {"title_id": "cvd-i-title", "desc_id": "cvd-i-desc",
                                       "fields": "the two conversations, keyboard focusable"}},
                 facts={"source": "the note's tshark -z conv,ip excerpt, parsed from the note",
                        "columns": "<- = frames and bytes sent to the first address; -> = sent by it",
                        "verified": ("The generator checks the frame columns sum to the totals, then asserts the "
                                     "download is inbound-heavy with small outbound frames and the other "
                                     "conversation sends over forty times more than it receives, in near-full "
                                     "frames, answered by frames under 70 bytes.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate assets/networking/stp-bridge-id.svg (+ .narrow.svg).

Three bridge IDs from "Spanning Tree & Loop Prevention": SW-01 and SW-02 as
`show spanning-tree vlan 10` reports them, and the attacker's laptop after the
takeover. The election compares the eight bytes left to right as one number, so
the drawing marks the byte where each comparison is actually decided.

    python3 assets/networking/stp-bridge-id.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rsvg import Svg, hx  # noqa: E402

VLAN = 10
BRIDGES = [  # label, role note, priority as configured, MAC (Cisco dotted form in the note)
    ("SW-01", "root today", 32768, "0000.5e00.53f1"),
    ("SW-02", "", 32768, "0000.5e00.53f2"),
    ("attacker's laptop", "", 0, "0000.5e00.53de"),
]


def bridge_id(priority, mac):
    field = priority + VLAN                     # sys-id-ext: VLAN rides in the low 12 bits
    return field, field.to_bytes(2, "big") + bytes.fromhex(mac.replace(".", ""))


IDS = [(lbl, note, *bridge_id(p, m), m) for lbl, note, p, m in BRIDGES]
for _, _, field, bid, _ in IDS:
    assert len(bid) == 8
assert [f for _, _, f, _, _ in IDS] == [32778, 32778, 10]   # what the note's output shows


def first_difference(a, b):
    return next(i for i in range(8) if a[i] != b[i])


SW1, SW2, ATK = (i[3] for i in IDS)
assert min(SW1, SW2, ATK) == ATK and min(SW1, SW2) == SW1
D_SWITCHES = first_difference(SW1, SW2)       # 7: the very last byte
D_ATTACKER = first_difference(ATK, SW1)       # 0: the very first byte
assert (D_SWITCHES, D_ATTACKER) == (7, 0)

TITLE = "Bridge IDs compared: two untuned switches and an attacker at priority 0"
DESC = (
    "A bridge ID is eight bytes: a two-byte priority field, then the switch's six-byte MAC "
    "address, compared left to right as one number with the lowest winning. The priority field "
    "of 32778 is 1000 0000 0000 1010 in binary: the top four bits are the configurable priority "
    "(32768) and the low twelve carry VLAN 10. SW-01 is 80 0a 00 00 5e 00 53 f1 and SW-02 is "
    "80 0a 00 00 5e 00 53 f2: identical until the last byte, so SW-01 is root only because its "
    "MAC sorts lower. The attacker's laptop is 00 0a 00 00 5e 00 53 de: it differs at the first "
    "byte, 00 against 80, so it wins there and its MAC address is never read."
)


# --- Motion ----------------------------------------------------------------------
# One 12-second cycle that reads the IDs the way the election does. First the two
# switches: a cursor walks the columns left to right, finding them equal, until the
# last byte settles it. Then the laptop: the comparison starts again and stops at
# the very first byte, and the MAC bytes it never reached fade back. The picture
# then rests, complete. Without motion every element shows its final state.
CYCLE, STEP, REST = 12, 4, 94


def motion(bw):
    walk = "\n".join(f"        {4 + k * STEP}% {{ transform: translateX({-(7 - k) * bw}px); }}" for k in range(8))
    end_a = 4 + 7 * STEP
    return f"""
    .unread {{ opacity: 0.4; }}
    @media (prefers-reduced-motion: no-preference) {{
      .cur-a {{ animation: stpb-walk {CYCLE}s ease-in-out infinite; }}
      @keyframes stpb-walk {{
        0% {{ opacity: 0; transform: translateX({-7 * bw}px); }}
        3% {{ opacity: 1; }}
{walk}
        {REST}% {{ opacity: 1; transform: translateX(0px); }}
        100% {{ opacity: 0; transform: translateX(0px); }}
      }}
      .win-a  {{ animation: stpb-win-a {CYCLE}s ease-out infinite; }}
      .note-a {{ animation: stpb-note-a {CYCLE}s ease-out infinite; }}
      .cur-b  {{ animation: stpb-cur-b {CYCLE}s ease-out infinite; }}
      .win-b  {{ animation: stpb-win-b {CYCLE}s ease-out infinite; }}
      .note-b {{ animation: stpb-note-b {CYCLE}s ease-out infinite; }}
      .unread {{ animation: stpb-unread {CYCLE}s ease-in-out infinite; }}
      @keyframes stpb-win-a  {{ 0%, {end_a + 1}% {{ opacity: 0; }} {end_a + 4}%, {REST}% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
      @keyframes stpb-note-a {{ 0%, {end_a + 3}% {{ opacity: 0; }} {end_a + 7}%, {REST}% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
      @keyframes stpb-cur-b  {{ 0%, 48% {{ opacity: 0; }} 52%, {REST}% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
      @keyframes stpb-win-b  {{ 0%, 53% {{ opacity: 0; }} 56%, {REST}% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
      @keyframes stpb-unread {{ 0%, 56% {{ opacity: 1; }} 61%, {REST}% {{ opacity: 0.4; }} 100% {{ opacity: 1; }} }}
      @keyframes stpb-note-b {{ 0%, 59% {{ opacity: 0; }} 63%, {REST}% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
    }}
    /* Pause hooks (WCAG 2.2.2): hover to read, or the page's data-paused toggle. */
    svg:hover *, svg[data-paused] * {{ animation-play-state: paused !important; }}
"""


def wide():
    bw, rh, gap = 56, 44, 18
    x0, xs = 48, 232
    W = 1000
    s = Svg("stp-bridge-id", "stpb", W, 0, TITLE, DESC)
    s.caption(x0, 46, "Bridge ID", "eight bytes, compared left to right · the lowest wins")

    # Zoom: the priority field bit by bit
    bits = f"{IDS[0][2]:016b}"
    cw, by = 22, 112
    bx = xs
    s.text(x0, by + 19, "priority field", "sans t-quiet")
    s.text(x0, by + 36, "32778, bit by bit", "sans t-group")
    s.text(bx + 2 * cw, by - 10, "priority · 32768", "sans t-gacc", "middle")
    s.text(bx + 10 * cw, by - 10, f"VLAN {VLAN} · the low 12 bits", "sans t-group", "middle")
    s.rect(bx, by, 4 * cw, 28, "tint-strong")
    s.path(f"M{bx:g} {by + 1:g} H{bx + 4 * cw:g}", "acc", ' stroke-width="2"')
    s.box(bx, by, 16 * cw, 28, "neutral", 4)
    for i, b in enumerate(bits):
        if i:
            s.vsep(bx + i * cw, by + 1, by + 27, "sep-strong" if i % 4 == 0 else "sep")
        cls = "mono t-hexa" if i < 4 else ("mono t-hex" if b == "1" else "mono t-hexq")
        s.text(bx + i * cw + cw / 2, by + 19, b, cls, "middle")

    # Rows
    ry0 = 196
    s.line(bx + .5, by + 28, xs + .5, ry0, "quiet", ' stroke-dasharray="2 3"')
    s.line(bx + 16 * cw - .5, by + 28, xs + 2 * bw - .5, ry0, "quiet", ' stroke-dasharray="2 3"')
    for r, (label, note, field, bid, mac) in enumerate(IDS):
        y = ry0 + r * (rh + gap)
        attacker = r == 2
        s.text(x0, y + 20, label, "sans t-name")
        if note:
            s.text(x0, y + 37, note, "sans t-group")
        s.rect(xs, y, 2 * bw, rh, "tint")
        s.box(xs, y, 8 * bw, rh, "strip", 6)
        s.path(f"M{xs + 6:g} {y + 1:g} H{xs + 2 * bw:g}", "acc", ' stroke-width="2"')
        for i in range(1, 8):
            s.vsep(xs + i * bw, y + 1, y + rh - 1, "sep-strong" if i == 2 else "sep")
        for i, byte in enumerate(bid):
            cls = "mono t-hex" if i < 2 or not attacker else "mono t-hex unread"
            s.text(xs + i * bw + bw / 2, y + rh / 2 + 4.5, f"{byte:02x}", cls, "middle")
        s.text(xs + 8 * bw + 24, y + rh / 2 + 4.5, f"{field:>5} · {mac}", "mono t-num")
    # column names under the strips
    yl = ry0 + 3 * (rh + gap) - gap + 22
    s.text(xs + bw, yl, "priority", "sans t-group", "middle")
    s.text(xs + 5 * bw, yl, "MAC address · the tiebreaker", "sans t-group", "middle")

    # Where each comparison is decided
    y_sw2 = ry0 + (rh + gap)
    y_atk = ry0 + 2 * (rh + gap)
    s.rect(xs + 7 * bw + 2, ry0 + 2, bw - 4, rh - 4, "tint-strong win-a", 3)
    s.rect(xs + 2, y_atk + 2, bw - 4, rh - 4, "tint-strong win-b", 3)
    s.path(f"M{xs + 7 * bw + 3:g} {ry0 + 3:g} h{bw - 6:g} v{rh + gap + rh - 6:g} h-{bw - 6:g} z",
           "acc cur-a", ' stroke-dasharray="3 3" stroke-opacity="0.75"')
    s.path(f"M{xs + 3:g} {ry0 + 3:g} h{bw - 6:g} v{2 * (rh + gap) + rh - 6:g} h-{bw - 6:g} z",
           "acc cur-b", ' stroke-width="1.5"')
    s.css.append(motion(bw))

    ny = yl + 42
    s.text(x0, ny, "SW-01 against SW-02", "sans t-name note-a")
    s.text(x0 + 172, ny, "identical until the last byte: f1 < f2, so SW-01 is root by the accident of its MAC",
           "sans t-noteq note-a")
    s.text(x0, ny + 24, "the laptop against both", "sans t-name t-acc note-b")
    s.text(x0 + 172, ny + 24, "decided at the first byte: 00 < 80. Its MAC address is never read",
           "sans t-note note-b")
    s.h = ny + 50
    return s


def narrow():
    bw, rh = 40, 40
    x0, xs = 20, 20
    W = 360
    s = Svg("stp-bridge-id", "stpbn", W, 0, TITLE, DESC, variant="narrow")
    s.add(f'<text class="sans t-title" x="{x0}" y="38">Bridge ID</text>')
    s.text(x0, 58, "eight bytes, compared left to right", "sans t-sub")
    s.text(x0, 76, "the lowest wins", "sans t-sub")

    bits = f"{IDS[0][2]:016b}"
    cw, by = 20, 116
    s.text(x0, by - 12, "priority field of 32778, bit by bit", "sans t-group")
    s.rect(x0, by, 4 * cw, 26, "tint-strong")
    s.path(f"M{x0:g} {by + 1:g} H{x0 + 4 * cw:g}", "acc", ' stroke-width="2"')
    s.box(x0, by, 16 * cw, 26, "neutral", 4)
    for i, b in enumerate(bits):
        if i:
            s.vsep(x0 + i * cw, by + 1, by + 25, "sep-strong" if i % 4 == 0 else "sep")
        cls = "mono t-hexa" if i < 4 else ("mono t-hex" if b == "1" else "mono t-hexq")
        s.text(x0 + i * cw + cw / 2, by + 17.5, b, cls, "middle")
    s.text(x0, by + 44, "priority · 32768", "sans t-gacc")
    s.text(x0 + 16 * cw, by + 44, f"VLAN {VLAN} · low 12 bits", "sans t-group", "end")

    y = by + 80
    for r, (label, note, field, bid, mac) in enumerate(IDS):
        attacker = r == 2
        s.text(x0, y, label + (f" · {note}" if note else ""), "sans t-name")
        s.text(W - 20, y, f"{field}", "mono t-num", "end")
        y += 10
        s.rect(xs, y, 2 * bw, rh, "tint")
        s.box(xs, y, 8 * bw, rh, "strip", 6)
        s.path(f"M{xs + 6:g} {y + 1:g} H{xs + 2 * bw:g}", "acc", ' stroke-width="2"')
        for i in range(1, 8):
            s.vsep(xs + i * bw, y + 1, y + rh - 1, "sep-strong" if i == 2 else "sep")
        for i, byte in enumerate(bid):
            cls = "mono t-hex" if i < 2 or not attacker else "mono t-hexq"
            if attacker and i == 0 or (r == 1 and i == 7):
                cls = "mono t-hexa" if attacker else "mono t-hex"
            s.text(xs + i * bw + bw / 2, y + rh / 2 + 4.5, f"{byte:02x}", cls, "middle")
        if attacker:
            s.path(f"M{xs + 3:g} {y + 3:g} h{bw - 6:g} v{rh - 6:g} h-{bw - 6:g} z", "acc", ' stroke-width="1.5"')
        if r == 1:
            s.path(f"M{xs + 7 * bw + 3:g} {y + 3:g} h{bw - 6:g} v{rh - 6:g} h-{bw - 6:g} z", "quiet",
                   ' stroke-dasharray="3 3"')
        y += rh + 30
    s.text(x0, y - 8, "priority   ·   MAC address, the tiebreaker", "sans t-group")
    y += 20
    for line, cls in (("SW-01 against SW-02: identical until the last", "sans t-noteq"),
                      ("byte. f1 < f2, so SW-01 is root by accident.", "sans t-noteq"),
                      ("", ""),
                      ("The laptop wins at the first byte: 00 < 80.", "sans t-note"),
                      ("Its MAC address is never read.", "sans t-note")):
        if line:
            s.text(x0, y, line, cls)
        y += 19
    s.h = y + 8
    return s


if __name__ == "__main__":
    wide().save(HERE / "stp-bridge-id.svg")
    narrow().save(HERE / "stp-bridge-id.narrow.svg")
    for label, _, field, bid, mac in IDS:
        print(f"{label:18} {field:>5}  {hx(bid)}")

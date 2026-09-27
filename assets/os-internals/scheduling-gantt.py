#!/usr/bin/env python3
"""scheduling-gantt — the same three jobs under FCFS, SJF and Round Robin, on one clock.

Used in OS Internals/OS Theory and Architecture/CPU Scheduling Algorithms.md
("FCFS, SJF & SRTF" and "Round Robin"). Writes, next to this file:
    scheduling-gantt.svg              static (embedded in the note)
    scheduling-gantt.interactive.svg  interactive (the website)
    scheduling-gantt.yaml             sidecar

The bursts, the quantum and the note's stated results are parsed from the note. The
generator simulates each policy on one CPU with every job arriving at time zero and no
switch cost, draws the resulting timelines to scale, and asserts the note's numbers:
FCFS waits 0, 8, 12 (average 6.67); SJF waits 0, 1, 5 (average 2); Round Robin with
q = 2 finishes P3, P2, P1 at 5, 9 and 13 ms, waits 5, 5, 4 (average 4.67), and matches
SJF's average response time of 2 ms without knowing any burst length.

    python3 assets/os-internals/scheduling-gantt.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "scheduling-gantt"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/OS Theory and Architecture/CPU Scheduling Algorithms.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

m = re.search(r"Consider bursts `P1=(\d+)`, `P2=(\d+)`, and `P3=(\d+)`", TEXT)
BURST = {"P1": int(m[1]), "P2": int(m[2]), "P3": int(m[3])}
Q = int(re.search(r"under Round Robin with `q = (\d+)`", TEXT)[1])
assert BURST == {"P1": 8, "P2": 4, "P3": 1} and Q == 2


def fcfs(order):
    t, runs = 0, []
    for p in order:
        runs.append((p, t, t + BURST[p]))
        t += BURST[p]
    return runs


def rr(order, q):
    left, queue, t, runs = dict(BURST), list(order), 0, []
    while queue:
        p = queue.pop(0)
        s = min(q, left[p])
        runs.append((p, t, t + s))
        t += s
        left[p] -= s
        if left[p]:
            queue.append(p)
    return runs


def metrics(runs):
    done = {p: max(e for q, _, e in runs if q == p) for p in BURST}
    first = {p: min(s for q, s, _ in runs if q == p) for p in BURST}
    wait = {p: done[p] - BURST[p] for p in BURST}
    return done, first, wait


ORDER = ["P1", "P2", "P3"]
POL = [
    ("fcfs", "FCFS", "arrival order", fcfs(ORDER)),
    ("sjf", "SJF", "shortest burst first", fcfs(sorted(ORDER, key=BURST.get))),
    ("rr", f"Round Robin, q = {Q}", "rotate every quantum", rr(ORDER, Q)),
]
M = {k: metrics(r) for k, _, _, r in POL}
avg = lambda d: sum(d.values()) / len(d)
# the note's numbers
assert [M["fcfs"][2][p] for p in ORDER] == [0, 8, 12] and "waits `0,8,12`, averaging `6.67`" in TEXT
assert sorted(M["sjf"][2].values()) == [0, 1, 5] and "waits `0,1,5`, averaging `2`" in TEXT
assert [M["rr"][0][p] for p in ("P3", "P2", "P1")] == [5, 9, 13]
assert [M["rr"][2][p] for p in ORDER] == [5, 5, 4] and round(avg(M["rr"][2]), 2) == 4.67
assert avg(M["rr"][1]) == avg(M["sjf"][1]) == 2                     # same average response as SJF
assert [p for p, _, _ in POL[2][3]] == ["P1", "P2", "P3", "P1", "P2", "P1", "P1"]
END = sum(BURST.values())

# ---- geometry ------------------------------------------------------------------------
TOP = 112
RH = 62
X0, X1 = 190, 540
BH = 26
WX, RX = 596, 664                     # average wait / average response columns (right-aligned)


def tx(t):
    return X0 + (X1 - X0) * t / END


CSS = """
    .blk     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .blk-3   { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .grid    { stroke: var(--c2r-line, #2F3440); stroke-width: 1; }
    .hit     { fill: transparent; }
    .pn      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .pn-3    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .done    { fill: var(--c2r-muted, #9BA3AF); font-size: 9.5px; }
    .pol     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .pol-q   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .ax      { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .num     { fill: var(--c2r-text-soft, #C9CED6); font-size: 12px; }
    .num-a   { fill: $ACC; font-size: 12px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = "Three jobs of 8, 4 and 1 ms under FCFS, SJF and Round Robin: who waits, and who starts soon"
DESC = ("The same three jobs, all arriving at time zero, scheduled on one CPU three ways and drawn on one 13 "
        "millisecond timeline. FCFS runs P1, P2, P3 in arrival order: waits 0, 8 and 12, average 6.67 ms, and the "
        "1 ms job waits 12. SJF runs P3, P2, P1: waits 1, 5 and 0 for P2, P1 and P3, average 2 ms, the minimum — "
        "but only because the burst lengths were known. Round Robin with a 2 ms quantum runs P1, P2, P3, P1, P2, "
        "then P1 alone: waits 5, 5 and 4, average 4.67 ms, yet every job starts within 4 ms, giving an average "
        "response of 2 ms, the same as SJF, without knowing any burst length.")


def drawing(d):
    d.add('<text class="title" x="40" y="42">Who waits, who starts soon '
          '<tspan class="sub" dx="8">P1 = 8, P2 = 4, P3 = 1 ms · all arrive at 0 · one CPU</tspan></text>')
    bot = TOP + len(POL) * RH - 20
    for t in range(0, END + 1):
        if t % 2 == 0 or t == END:
            d.add(f'<line class="grid" x1="{tx(t):.1f}" y1="{TOP - 8}" x2="{tx(t):.1f}" y2="{bot}"/>')
            d.text(tx(t), bot + 14, str(t), "ax mono", "middle")
    d.text(X1, bot + 30, "milliseconds", "ax", "end")
    d.text((WX + RX) / 2 - 16, TOP - 36, "averages, ms", "col-h", "middle")
    d.text(WX, TOP - 20, "wait", "col-h", "end")
    d.text(RX, TOP - 20, "response", "col-h", "end")
    for r, (key, name, how, runs) in enumerate(POL):
        y = TOP + r * RH
        done, first, wait = M[key]
        d.add(f'<g id="{d.p}r-{key}">')
        d.add(f'<rect class="hit" x="40" y="{y - 10}" width="640" height="{RH - 12}"/>', 4)
        d.add(f'<text class="pol" x="40" y="{y + 12}">{esc(name)}</text>', 4)
        d.add(f'<text class="pol-q" x="40" y="{y + 27}">{esc(how)}</text>', 4)
        for p, s, e in runs:
            cls = "blk-3" if p == "P3" else "blk"
            d.add(f'<rect class="{cls} hl" x="{tx(s) + .5:.1f}" y="{y + .5}" width="{tx(e) - tx(s) - 1:.1f}" height="{BH}" rx="2"/>', 4)
            d.add(f'<text class="{"pn-3" if p == "P3" else "pn"} mono" x="{(tx(s) + tx(e)) / 2:.1f}" y="{y + 17}" text-anchor="middle">{p}</text>', 4)
        last, drop = -99, 0
        for p in sorted(BURST, key=done.get):                  # stagger labels that land close together
            drop = 11 if tx(done[p]) - last < 48 and drop == 0 else 0
            last = tx(done[p])
            d.add(f'<text class="done mono" x="{tx(done[p]):.1f}" y="{y + BH + 12 + drop}" text-anchor="middle">{p}✓{done[p]}</text>', 4)
        aw, ar = avg(wait), avg(first)
        d.add(f'<text class="{"num-a" if key == "sjf" else "num"} mono" x="{WX}" y="{y + 17}" text-anchor="end">{aw:.2f}</text>', 4)
        d.add(f'<text class="{"num-a" if ar == 2 else "num"} mono" x="{RX}" y="{y + 17}" text-anchor="end">{ar:.2f}</text>', 4)
        d.add('</g>')
    ry = bot + 60
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">SJF wins on waiting only because it knew the burst lengths. </tspan>'
          f'Round Robin</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">knew nothing, waited longer on average, and still started every job as soon as SJF did.</text>')
    return ry + 20


def card(key, verdict):
    done, first, wait = M[key]
    return [("waits", " · ".join(f"{p} {wait[p]}" for p in ORDER), f"average {avg(wait):.2f} ms", key == "sjf"),
            ("first runs", " · ".join(f"{p} {first[p]}" for p in ORDER), f"average {avg(first):.2f} ms", key != "fcfs"),
            ("so", verdict[0], verdict[1], False)]


CARDS = {
    "fcfs": ("FCFS", "arrival order", card("fcfs", ("P3 waits 12 ms", "for a 1 ms job: the convoy effect"))),
    "sjf": ("SJF", "shortest first", card("sjf", ("the minimum average wait", "if burst lengths were knowable"))),
    "rr": (f"Round Robin, q = {Q}", "rotate every quantum", card("rr", ("fair start, longer finish", "no burst length needed"))),
}


def static():
    d = Doc(SLUG, "sgt-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "sgt-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}r-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a policy, or Tab to it, to see each job's wait and first run.")
    drawer(d, ct, ch, CARDS, {k: 96 for k in CARDS})
    d.css = interactive_css(p, list(CARDS), "", CSS).replace("$ACC", ACC)
    return d


def main():
    s, i = static(), interactive()
    out = [s.save(HERE / f"{SLUG}.svg"), i.save(HERE / f"{SLUG}.interactive.svg")]
    note_sidecar(HERE, SLUG, TITLE, archetype="B", created=CREATED,
                 treatment="static (note) + interactive (website)",
                 files=[(f"{SLUG}.svg", "static", f"0 0 {s.w} {s.h}"),
                        (f"{SLUG}.interactive.svg", "interactive", f"0 0 {i.w} {i.h}")],
                 note=NOTE,
                 emphasis="the 1 ms job's position under each policy, and the equal average response of SJF and RR",
                 resting="all three timelines (static asset)",
                 a11y={"static": {"title_id": "sgt-s-title", "desc_id": "sgt-s-desc"},
                       "interactive": {"title_id": "sgt-i-title", "desc_id": "sgt-i-desc",
                                       "fields": "the three policies, keyboard focusable"}},
                 facts={"source": "the note's bursts (8, 4, 1 ms), quantum (2 ms) and stated results, parsed from the note",
                        "model": "one CPU, all jobs arrive at 0, no context-switch cost",
                        "verified": ("The generator simulates FCFS, SJF and RR and asserts waits 0/8/12, 0/1/5 and "
                                     "5/5/4, RR completions at 5, 9, 13 ms, and equal SJF/RR average response of 2 ms.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

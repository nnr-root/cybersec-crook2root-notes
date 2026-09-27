#!/usr/bin/env python3
"""lost-update-interleaving — counter++ is three steps: how two threads lose an increment, and how a mutex keeps it.

Used in OS Internals/OS Theory and Architecture/Theory of Processes and Threads.md
("Races, TOCTOU & Thread Manipulation"). Writes, next to this file:
    lost-update-interleaving.svg              static (embedded in the note)
    lost-update-interleaving.interactive.svg  interactive (the website)
    lost-update-interleaving.yaml             sidecar

The starting value is parsed from the note. The generator runs two schedules on a tiny
machine model — each thread has one register; LOAD copies memory to it, ADD increments
it, STORE copies it back — and records the shared counter after every step. It asserts
the note's claims: the unsynchronized interleaving (both loads before either store)
ends one short, and the mutex schedule, which forbids a load while the other thread
holds the lock, ends with both increments applied.

    python3 assets/os-internals/lost-update-interleaving.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs/scripts"))
from c2rkit import Doc, interactive_css, idle, note_sidecar, nodeify, drawer, esc  # noqa: E402

SLUG = "lost-update-interleaving"
CREATED = "2026-09-27"
W = 720
ACC = "var(--c2r-accent, #E8B04C)"
NOTE = "OS Internals/OS Theory and Architecture/Theory of Processes and Threads.md"
TEXT = (HERE.parents[1] / NOTE).read_text(encoding="utf-8")

START = int(re.search(r"incrementing a counter that holds (\d+)", TEXT)[1])
assert "`counter++`" in TEXT and "three machine steps" in TEXT


def run(schedule):
    """schedule: [(thread, op)]; returns [(thread, op, reg_after, mem_after)] and the final value."""
    mem, reg, held, out = START, {"T1": None, "T2": None}, None, []
    for th, op in schedule:
        if op == "lock":
            assert held is None, "lock is held"
            held = th
        elif op == "unlock":
            assert held == th
            held = None
        else:
            assert held in (None, th), f"{th} ran {op} while {held} held the lock"
            if op == "load":
                reg[th] = mem
            elif op == "add":
                reg[th] += 1
            elif op == "store":
                mem = reg[th]
        out.append((th, op, reg[th], mem))
    return out, mem


RACE = [("T1", "load"), ("T2", "load"), ("T1", "add"), ("T2", "add"), ("T1", "store"), ("T2", "store")]
LOCKED = [("T1", "lock"), ("T1", "load"), ("T1", "add"), ("T1", "store"), ("T1", "unlock"),
          ("T2", "lock"), ("T2", "load"), ("T2", "add"), ("T2", "store"), ("T2", "unlock")]
RACE_STEPS, RACE_END = run(RACE)
LOCK_STEPS, LOCK_END = run(LOCKED)
assert RACE_END == START + 1 and LOCK_END == START + 2        # "two increments, one effect" / "reaches 43"
LOST = len(RACE_STEPS) - 1                                    # T2's store overwrites T1's
assert RACE_STEPS[LOST][:2] == ("T2", "store") and RACE_STEPS[LOST - 1][3] == RACE_STEPS[LOST][3]

# ---- geometry ------------------------------------------------------------------------
PX = [40, 382]                        # panel left edges
PWID = 298
TOP = 128
RH = 22
COL = {"T1": 54, "mem": 149, "T2": 244}  # column centres, relative to the panel

CSS = """
    .panel   { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .panel-a { fill: var(--c2r-surface, #1B2026); stroke: $ACC; stroke-width: 1.25; }
    .cell    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .cell-a  { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.14; stroke: $ACC; stroke-width: 1.25; }
    .hit     { fill: transparent; }
    .ph      { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .ph-a    { fill: $ACC; font-size: 12px; font-weight: 600; }
    .col-h   { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .op      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .op-l    { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .mv      { fill: var(--c2r-text, #E6E8EE); font-size: 11px; }
    .mv-a    { fill: $ACC; font-size: 11px; font-weight: 600; }
    .fin     { fill: var(--c2r-text, #E6E8EE); font-size: 12px; font-weight: 600; }
    .fin-a   { fill: $ACC; font-size: 12px; font-weight: 600; }
    .read    { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .read-a  { fill: $ACC; font-size: 12.5px; font-weight: 600; }"""

TITLE = f"counter++ run by two threads: without a lock one increment is lost ({RACE_END}), with a mutex both land ({LOCK_END})"
DESC = (f"Two schedules of the same two increments on a shared counter that starts at {START}. Each increment is "
        f"three steps: load the counter into the thread's register, add one, store it back. Left, without "
        f"synchronization: thread 1 loads {START}, thread 2 loads {START}, both add to get {START + 1}, thread 1 "
        f"stores {START + 1}, then thread 2 stores {START + 1} over it. The counter ends at {RACE_END}; one increment "
        f"vanished without any error. Right, with a mutex: thread 1 locks, loads, adds, stores {START + 1} and "
        f"unlocks; only then can thread 2 lock and load {START + 1}, so it stores {START + 2}. The counter ends at "
        f"{LOCK_END}.")


def label(th, op, reg):
    if op in ("lock", "unlock"):
        return op
    return {"load": f"load → r={reg}", "add": f"add → r={reg}", "store": f"store r={reg}"}[op]


def panel(d, px, key, head, steps, end, hot):
    h = len(steps) * RH + 80
    d.add(f'<g id="{d.p}p-{key}">')
    d.add(f'<rect class="{"panel-a" if hot else "panel"} hl" x="{px + .5}" y="{TOP - 44.5}" width="{PWID - 1}" height="{h + 8}" rx="6"/>', 4)
    d.add(f'<text class="{"ph-a" if hot else "ph"}" x="{px + 14}" y="{TOP - 24}">{esc(head)}</text>', 4)
    for c, lab in (("T1", "thread 1"), ("mem", "counter"), ("T2", "thread 2")):
        d.add(f'<text class="col-h" x="{px + COL[c]}" y="{TOP - 6}" text-anchor="middle">{lab}</text>', 4)
    y0 = TOP + 4
    for i, (th, op, reg, mem) in enumerate(steps):
        y = y0 + i * RH
        lost = hot and i == LOST
        d.add(f'<text class="{"op-l" if op in ("lock", "unlock") else "op"} mono" x="{px + COL[th]}" y="{y + 15}" text-anchor="middle">{label(th, op, reg)}</text>', 4)
        cls = "cell-a" if lost else "cell"
        d.add(f'<rect class="{cls}" x="{px + COL["mem"] - 20}" y="{y + 2.5}" width="40" height="{RH - 5}" rx="2"/>', 4)
        d.add(f'<text class="{"mv-a" if lost else "mv"} mono" x="{px + COL["mem"]}" y="{y + 15}" text-anchor="middle">{mem}</text>', 4)
    fy = y0 + len(steps) * RH + 22
    d.add(f'<text class="{"fin-a" if hot else "fin"}" x="{px + 14}" y="{fy}">ends at {end}: {"one increment lost" if hot else "both increments applied"}</text>', 4)
    d.add('</g>')
    return fy


def drawing(d):
    d.add('<text class="title" x="40" y="42">Two increments, one effect '
          f'<tspan class="sub" dx="8">counter++ = load, add, store · the counter starts at {START}</tspan></text>')
    f1 = panel(d, PX[0], "race", "no synchronization", RACE_STEPS, RACE_END, True)
    f2 = panel(d, PX[1], "mutex", "with a mutex", LOCK_STEPS, LOCK_END, False)
    ry = max(f1, f2) + 44
    d.add(f'<text class="read" x="40" y="{ry}"><tspan class="read-a">The race is in the gap between load and store. </tspan>'
          f'Thread 2 read the counter before thread 1</text>')
    d.add(f'<text class="read" x="40" y="{ry + 20}">wrote it back, so its store replaced thread 1\'s work. A mutex or an atomic increment closes it.</text>')
    return ry + 20


CARDS = {
    "race": ("No synchronization", f"ends at {RACE_END}", [
        ("steps 1–2", f"both threads load {START}", "neither has stored yet", False),
        ("steps 5–6", f"both store {START + 1}", "the second store erases the first", True),
        ("symptom", "none", "no crash, no error: a wrong number", True)]),
    "mutex": ("With a mutex", f"ends at {LOCK_END}", [
        ("rule", "load only while holding the lock", "thread 2 waits at lock", False),
        ("thread 2 loads", f"{START + 1}", "after thread 1 has stored", False),
        ("cost", "the second thread waits", "correctness bought with serialization", False)]),
}


def static():
    d = Doc(SLUG, "lui-s-", W, 10, TITLE, DESC, CSS.replace("$ACC", ACC))
    d.h = drawing(d) + 26
    return d


def interactive():
    p = "lui-i-"
    d = Doc(SLUG, p, W, 10, TITLE, DESC, "", role="group")
    end = drawing(d)
    ct, ch = end + 34, 150
    d.h = ct + ch + 20
    nodeify(d, [(f"{p}p-{k}", k, f"{CARDS[k][0]}, {CARDS[k][1]}", None) for k in CARDS])
    idle(d, ct + ch / 2 + 4, "Hover a schedule, or Tab to it, to see where the increment goes.")
    drawer(d, ct, ch, CARDS, {"race": PX[0] + PWID // 2, "mutex": PX[1] + PWID // 2})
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
                 emphasis="the second store overwriting the first in the unsynchronized schedule",
                 resting="both schedules side by side (static asset)",
                 a11y={"static": {"title_id": "lui-s-title", "desc_id": "lui-s-desc"},
                       "interactive": {"title_id": "lui-i-title", "desc_id": "lui-i-desc",
                                       "fields": "the two schedules, keyboard focusable"}},
                 facts={"source": "the note's ThreadSanitizer example (counter.c:18, counter++) and its starting value",
                        "model": "one register per thread; LOAD, ADD, STORE; a mutex forbids access while another thread holds it",
                        "verified": (f"The generator executes both schedules and asserts the race ends at {RACE_END} "
                                     f"and the locked schedule at {LOCK_END}, with the lost update at the final store.")})
    for f in out:
        print("wrote", f.relative_to(HERE.parents[1]))


if __name__ == "__main__":
    main()

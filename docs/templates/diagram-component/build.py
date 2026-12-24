#!/usr/bin/env python3
"""build.py — compile the diagram library into the <c2r-diagram> component.

The drawings and every value in them still come from the reference generators
(../diagram-reference/build_2.py for archetype A, archetypes.py for B–E), which
compute real data and assert it. This script does not redraw anything. It
transforms their output into what the component needs:

  * bare SVG templates: no <style>, no fixed ids. Every id and id reference is
    rewritten to "{{u}}-…", which the element replaces with a per-instance uid;
  * prose moved out to HTML data: detail cards (interactive) and the phase
    status bar (animated) are extracted, so they reflow and stay legible at
    any width, and the SVG is cropped to the drawing;
  * interaction scaffolding: each field becomes role="button" with
    aria-pressed, a >= 44 x 44 hit area where neighbours allow, and a focus ring;
  * motion mapped to the parametric clock: keyframe classes become timeline
    classes (step units) defined once in c2r-diagram.css.

Outputs, in src/diagrams/ (then `npm run bundle` builds dist/ and the demo):
  <key>.<treatment>.svg   15 standalone SVG templates, ids written as {{u}}-…
  <key>.ts                one typed module per diagram (satisfies DiagramSchema)
  index.ts                the eager manifest + a lazy import() loader per diagram
  manifest.json           the manifest again, for build.mjs to lay out the demo
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF = HERE.parent / "diagram-reference"
sys.path.insert(0, str(REF))
import build_2          # noqa: E402  archetype A (locked)
import archetypes       # noqa: E402  archetypes B–E

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
Q = lambda tag: f"{{{NS}}}{tag}"                          # noqa: E731

# ---------------------------------------------------------------- registry
# key: (archetype, territory, name, generator, controls). Controls must cover
# EVERY interactive field; build() asserts it (rule 3, now structural).
REGISTRY = {
    "eth": ("a", "foundations", "Ethernet II frame & ARP request",
            lambda: (build_2.asset1(), build_2.asset2(), build_2.asset3()),
            [("preamble", "preamble"), ("sfd", "SFD"), ("dst", "destination"), ("src", "source"),
             ("type", "type"), ("arp", "ARP"), ("pad", "padding"), ("fcs", "FCS")]),
    "tcp": ("b", "foundations", "TCP three-way handshake", archetypes.arch_b,
            [("1", "SYN"), ("2", "SYN-ACK"), ("3", "ACK")]),
    "mem": ("c", "offensive", "Stack frame & buffer overflow", archetypes.arch_c,
            [("rip", "return address"), ("rbp", "saved RBP"), ("buf", "buf")]),
    "net": ("d", "offensive", "Pivoting to an internal target", archetypes.arch_d,
            [("attacker", "attacker"), ("pivot", "pivot"), ("target", "target")]),
    "xor": ("e", "deep", "Four-byte XOR cipher", archetypes.arch_e,
            [("0", "byte 1"), ("1", "byte 2"), ("2", "byte 3"), ("3", "byte 4")]),
}

# Keyframe classes of the reference SVGs -> parametric timeline classes.
# Once the status bar is moved to HTML, every phase class left in the drawing
# marks something that has happened, so it holds to the end of the cycle.
MOTION_MAP = [
    (r"^phase-(\d)-(fade|hold)$", r"tw h\1"),
    (r"^phase-2-mark$",  "tw tl-mark2"),
    (r"^rip-before$",    "tw u3"),
    (r"^fill-buf$",      "tw gr tl-grow"),
    (r"^mv-body$",       "tw mv tl-body"),
    (r"^mv-lead$",       "tw mv sp tl-lead"),
    (r"^mv-fcs$",        "tw mv sp tl-fcs"),
    (r"^tok-(\d)$",      r"tw mv tl-tok\1"),
    (r"^tok-(p\d)$",     r"tw mv tl-\1"),
    (r"^tok-drop$",      "tw mv tl-drop"),
    (r"^mv-scan$",       "tw mv tl-scan"),
]
B_STATE_AFTER = {"SYN-SENT": 1, "SYN-RCVD": 2, "ESTABLISHED": 3}   # from archetypes.B_STATES
MIN_TARGET = 44


# ---------------------------------------------------------------- helpers
def classes(el):
    return el.get("class", "").split()


def has(el, c):
    return c in classes(el)


def parents(root):
    return {c: p for p in root.iter() for c in p}


def text_of(el):
    return "".join(el.itertext()).strip()


def strip_style(svg):
    return re.sub(r"\s*<style>.*?</style>", "", svg, flags=re.S)


def namespace_ids(root, slug):
    """eth-int-field-arp -> {{u}}-field-arp, in ids and every reference to them."""
    pre = slug + "-"
    fix = lambda v: v.replace(pre, "{{u}}-")                # noqa: E731
    for el in root.iter():
        for a in ("id", "aria-labelledby", "aria-describedby", "fill", "clip-path", "href"):
            if a in el.attrib and pre in el.attrib[a]:
                el.set(a, fix(el.attrib[a]))
    return root


def finish(root, w, h):
    clips_to_viewports(root)
    for a in ("width", "height", "data-c2r-asset"):
        root.attrib.pop(a, None)
    root.set("viewBox", f"0 0 {w:g} {h:g}")
    root.set("class", "c2r-svg")
    for bg in root.iter(Q("rect")):
        if has(bg, "bg"):
            bg.set("height", f"{h:g}")
    s = ET.tostring(root, encoding="unicode")
    return re.sub(r"\n\s*\n", "\n", s)


def clips_to_viewports(root):
    """A <clipPath> referenced through url(#…) inside a shadow root is retained by
    Chromium after its host is removed (a measured leak, one instance per mount).
    A single-rectangle clip needs no reference at all: a nested <svg> viewport clips
    its contents by geometry. Rewrite each such clip that way."""
    pm = parents(root)
    clips = {c.get("id"): c for c in root.iter(Q("clipPath"))}
    for el in list(root.iter()):
        m = re.fullmatch(r"url\(#(.+)\)", el.get("clip-path", ""))
        if not m:
            continue
        clip = clips[m.group(1)]
        rects = list(clip)
        assert len(rects) == 1 and rects[0].tag == Q("rect"), "only single-rect clips can become viewports"
        x, y, w, h = (rects[0].get(a) for a in ("x", "y", "width", "height"))
        del el.attrib["clip-path"]
        port = ET.Element(Q("svg"), {"x": x, "y": y, "width": w, "height": h, "viewBox": f"{x} {y} {w} {h}"})
        parent = pm[el]
        parent.insert(list(parent).index(el), port)
        parent.remove(el)
        port.append(el)
    for cid, clip in clips.items():
        pm[clip].remove(clip)
    for d in list(root.iter(Q("defs"))):
        if len(d) == 0:
            parents(root)[d].remove(d)


def bbox(el):
    xs, ys = [], []
    for r in el.iter():
        tag = r.tag.split("}")[1]
        if tag == "rect" and not has(r, "c2r-hit"):
            x, y = float(r.get("x", 0)), float(r.get("y", 0))
            xs += [x, x + float(r.get("width"))]
            ys += [y, y + float(r.get("height"))]
        elif tag == "line":
            xs += [float(r.get("x1")), float(r.get("x2"))]
            ys += [float(r.get("y1")), float(r.get("y2"))]
    return min(xs), min(ys), max(xs), max(ys)


def content_bottom(root):
    """Lowest drawn point, ignoring the background: the crop never cuts content."""
    low = 0.0
    for e in root.iter():
        tag = e.tag.split("}")[1]
        if has(e, "bg") or has(e, "c2r-hit"):
            continue
        if tag == "rect":
            low = max(low, float(e.get("y", 0)) + float(e.get("height", 0)))
        elif tag == "text" and e.get("y"):
            low = max(low, float(e.get("y")) + 4)
        elif tag == "line":
            low = max(low, float(e.get("y1")), float(e.get("y2")))
        elif tag == "circle":
            low = max(low, float(e.get("cy")) + float(e.get("r")))
    return low


def grow_axis(lo, hi, others):
    """Expand [lo, hi] to MIN_TARGET, stopping halfway to any neighbour."""
    need = MIN_TARGET - (hi - lo)
    if need <= 0:
        return lo, hi
    nlo, nhi = lo - need / 2, hi + need / 2
    for olo, ohi in others:
        if ohi <= lo:
            nlo = max(nlo, (ohi + lo) / 2)
        if olo >= hi:
            nhi = min(nhi, (hi + olo) / 2)
    return nlo, nhi


# ---------------------------------------------------------------- treatments
def t_static(svg):
    root = ET.fromstring(strip_style(svg))
    slug = root.get("data-c2r-asset")
    namespace_ids(root, slug)
    root.set("focusable", "false")
    _, _, w, h = map(float, root.get("viewBox").split())
    return {"svg": finish(root, w, h), "w": w, "h": h}


def t_interactive(svg, controls):
    links = {}   # B: which state labels a message changes, from its own CSS
    for key, cls in re.findall(r"#[\w-]+-node-(\w+):hover\)\s*\.(st-[\w-]+)", svg):
        links.setdefault(key, []).append(cls)
    if links:
        links.setdefault("3", []).append("st-server-2")  # the ACK moves the server to ESTABLISHED too

    root = ET.fromstring(strip_style(svg))
    slug = root.get("data-c2r-asset")
    pm = parents(root)

    # 1. Lift the detail cards out as data; drop the in-SVG drawer.
    fields, card_top = {}, None
    for g in [e for e in root.iter(Q("g")) if has(e, "detail-card")]:
        key = g.get("id").split("detail-", 1)[1]
        title = meta = ""
        rows = {}
        for t in g.iter(Q("text")):
            c = classes(t)
            if "c-t" in c:
                title = text_of(t)
            elif "c-m" in c:
                meta = text_of(t)
            else:
                row = rows.setdefault(float(t.get("y")), {"k": "", "v": "", "g": "", "hl": False})
                if "k" in c:
                    row["k"] = text_of(t)
                elif "v" in c:
                    row["v"] = text_of(t)
                elif "g" in c or "g-hl" in c:
                    row["g"], row["hl"] = text_of(t), "g-hl" in c
        for r in g.iter(Q("rect")):
            if has(r, "card"):
                y = float(r.get("y"))
                card_top = y if card_top is None else min(card_top, y)
        fields[key] = {"title": title, "meta": meta, "rows": [rows[y] for y in sorted(rows)]}
    for e in list(root.iter()):
        if has(e, "detail-card") or has(e, "idle"):
            pm[e].remove(e)
    for g in list(root.iter(Q("g"))):   # emptied containers
        if len(g) == 0 and g.get("id", "").endswith(("details", "cards")):
            parents(root)[g].remove(g)

    # 2. Fields become toggle buttons with a hit area and a focus ring.
    nodes = [e for e in root.iter(Q("g")) if e.get("tabindex") == "0"]
    boxes = {id(n): bbox(n) for n in nodes}
    order, small = [], []
    for n in nodes:
        key = re.split(r"-(?:field|node)-", n.get("id"), maxsplit=1)[1]
        order.append(key)
        x0, y0, x1, y1 = boxes[id(n)]
        others = [b for m, b in boxes.items() if m != id(n)]
        hx0, hx1 = grow_axis(x0, x1, [(a, c) for a, b, c, d in others if b < y1 and d > y0])
        hy0, hy1 = grow_axis(y0, y1, [(b, d) for a, b, c, d in others if a < x1 and c > x0])
        if hx1 - hx0 < MIN_TARGET or hy1 - hy0 < MIN_TARGET:
            small.append(key)
        hit = ET.Element(Q("rect"), {"class": "c2r-hit", "x": f"{hx0:g}", "y": f"{hy0:g}",
                                     "width": f"{hx1 - hx0:g}", "height": f"{hy1 - hy0:g}"})
        ring = ET.Element(Q("rect"), {"class": "c2r-ring", "x": f"{x0 - 4:g}", "y": f"{y0 - 4:g}",
                                      "width": f"{x1 - x0 + 8:g}", "height": f"{y1 - y0 + 8:g}", "rx": "7"})
        n.insert(0, hit)
        n.append(ring)
        n.set("class", " ".join(classes(n) + ["c2r-node"]))
        n.set("data-key", key)
        n.set("role", "button")
        n.set("aria-pressed", "false")
        n.set("aria-controls", "{{u}}-card")
        n.attrib.pop("aria-describedby", None)
        n.attrib.pop("data-bytes", None)

    for key, cls_list in links.items():   # linked highlights, set by JS as .is-linked
        for t in root.iter():
            if set(cls_list) & set(classes(t)):
                t.set("data-for", (t.get("data-for", "") + " " + key).strip())

    namespace_ids(root, slug)
    root.set("role", "group")
    root.set("aria-labelledby", "{{u}}-title")
    root.set("aria-describedby", "{{u}}-desc {{u}}-hint")
    _, _, w, _ = map(float, root.get("viewBox").split())
    h = content_bottom(root) + 16

    # Direct touch targets: a field whose own hit area cannot reach 44 x 44
    # without covering a neighbour (the drawing is to scale) gets a callout tab
    # below the drawing: a 44 x 44 hit area joined to the field by a hairline.
    # It is part of the field's own node, so a tap on it selects the field.
    labels = dict(controls)
    if small:
        floor = max(b[3] for b in boxes.values())
        placed = []
        for n in sorted(nodes, key=lambda n: bbox(n)[0]):
            key = n.get("data-key")
            if key not in small:
                continue
            x0, y0, x1, y1 = boxes[id(n)]
            cx = (x0 + x1) / 2
            left = cx - MIN_TARGET / 2
            for pl, pr in placed:                                  # no two tabs overlap
                if left < pr + 4:
                    left = pr + 4
            placed.append((left, left + MIN_TARGET))
            tx = left + MIN_TARGET / 2
            top = floor + 4
            tab = ET.Element(Q("g"), {"class": "c2r-tab"})
            tab.append(ET.Element(Q("rect"), {"class": "c2r-hit", "x": f"{left:g}", "y": f"{top:g}",
                                              "width": f"{MIN_TARGET}", "height": f"{MIN_TARGET}"}))
            tab.append(ET.Element(Q("line"), {"class": "c2r-lead", "x1": f"{cx:g}", "y1": f"{y1:g}",
                                              "x2": f"{tx:g}", "y2": f"{top + 11:g}"}))
            tab.append(ET.Element(Q("rect"), {"class": "c2r-pill hl", "x": f"{tx - 20:g}", "y": f"{top + 11:g}",
                                              "width": "40", "height": "22", "rx": "11"}))
            label = ET.Element(Q("text"), {"class": "c2r-pill-t", "x": f"{tx:g}", "y": f"{top + 26:g}",
                                           "text-anchor": "middle"})
            label.text = labels[key]
            tab.append(label)
            ring = n.find(Q("rect") + "[@class='c2r-ring']")
            n.insert(list(n).index(ring), tab)
        small = []
    h = content_bottom(root) + 16                # crop after the tabs, or they are clipped away

    keys = [k for k, _ in controls]
    assert sorted(keys) == sorted(order), f"{slug}: controls {keys} != fields {order}"
    assert set(fields) == set(order), f"{slug}: cards {sorted(fields)} != fields {order}"
    out = [{"key": k, "label": lbl, **fields[k]} for k, lbl in
           sorted(controls, key=lambda c: order.index(c[0]))]      # DOM order = tab order
    return {"svg": finish(root, w, h), "w": w, "h": h, "fields": out, "narrow_targets": small}


def t_animated(svg, arch):
    root = ET.fromstring(strip_style(svg))
    slug = root.get("data-c2r-asset")
    pm = parents(root)

    # 1. Lift the status bar out: pip count, resting summary, one line per phase.
    status = next(e for e in root.iter(Q("g")) if e.get("id", "").endswith("-status"))
    bar_y = min(float(r.get("y")) for r in status.iter(Q("rect")) if has(r, "bar"))
    pips = len([g for g in status.iter(Q("g")) if re.search(r"-pip-\d+$", g.get("id", ""))])
    summary, lines = "", {}
    for t in list(root.iter(Q("text"))):
        if has(t, "summary"):
            summary = inline_runs(t)
    for g in list(root.iter(Q("g"))):
        m = re.search(r"-phase-(\d)$", g.get("id", ""))
        if m:   # a phase group holds its status line AND its marks: lift only the line
            line = next(t for t in g.findall(Q("text")) if has(t, "status"))
            lines[int(m.group(1))] = inline_runs(line)
            g.remove(line)
    for e in list(root.iter()):
        if e is status or has(e, "summary"):
            pm[e].remove(e)
    for g in list(root.iter(Q("g"))):   # phase groups left empty (B–E keep no marks there)
        if len(g) == 0 and re.search(r"-phase-\d$", g.get("id", "")):
            parents(root)[g].remove(g)

    # 2. Keyframe classes -> timeline classes.
    for e in root.iter():
        c = classes(e)
        if "anim" not in c:
            continue
        new = []
        for token in c:
            if token == "anim":
                continue
            for pat, rep in MOTION_MAP:
                if re.match(pat, token):
                    token = re.sub(pat, rep, token)
                    break
            new.append(token)
        e.set("class", " ".join(dict.fromkeys(" ".join(new).split())))
    if arch == "c":   # the overwrite wash was painted OVER the slot labels; put it beneath
        slots = next(g for g in root.iter(Q("g")) if g.get("id", "").endswith("-slots"))
        fills = next(g for g in root.iter(Q("g")) if g.get("id", "").endswith("-fills"))
        parent = parents(root)[slots]
        parent.remove(fills)
        backs = ET.Element(Q("g"), {"id": f"{slug}-backs"})
        for r in slots.findall(Q("rect")):
            backs.append(ET.Element(Q("rect"), {**r.attrib, "class": "slot-back"}))
        at = list(parent).index(slots)
        parent.insert(at, fills)
        parent.insert(at, backs)            # plate, wash, outline + text
    if arch == "b":   # states now appear when the message that causes them lands
        for t in root.iter(Q("text")):
            if has(t, "stlabel") and text_of(t) in B_STATE_AFTER:
                t.set("class", f"stlabel tw tl-after{B_STATE_AFTER[text_of(t)]}")

    namespace_ids(root, slug)
    _, _, w, _ = map(float, root.get("viewBox").split())
    h = content_bottom(root) + 16
    return {"svg": finish(root, w, h), "w": w, "h": h, "pips": pips,
            "summary": summary, "lines": [lines[k] for k in sorted(lines)]}


def inline_runs(t):
    """<text>…<tspan class="st-b">x</tspan>…</text> -> typed runs: prose is data, not markup."""
    runs = []
    def add(kind, text):
        if text:
            runs.append({"kind": kind, "text": text})
    add("text", (t.text or "").lstrip())
    for ts in t:
        s = ts.text or ""
        add("step" if s.strip().isdigit() else "strong", s)
        add("text", ts.tail or "")
    if runs and runs[-1]["kind"] == "text":
        runs[-1]["text"] = runs[-1]["text"].rstrip()
    return runs


# ---------------------------------------------------------------- build
def build():
    reg = {}
    for key, (arch, territory, name, gen, controls) in REGISTRY.items():
        s, i, a = gen()
        inter = t_interactive(i, controls)
        reg[key] = {"arch": arch, "territory": territory, "name": name,
                    "static": t_static(s), "interactive": inter, "animated": t_animated(a, arch)}
        if inter["narrow_targets"]:
            print(f"  {key}: below 44 px on one axis (covered by the equivalent control): "
                  f"{', '.join(inter['narrow_targets'])}")
    return reg


def ts(obj):
    """A JSON literal is a valid TypeScript literal."""
    return json.dumps(obj, ensure_ascii=False, indent=2)


def pretty_svg(svg):
    return svg.replace("><", ">\n<") + "\n"


def write_sources(reg):
    out = HERE / "src" / "archetypes"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*"):
        old.unlink()
    index = []
    for key, d in reg.items():
        for tr in ("static", "interactive", "animated"):
            (out / f"{key}.{tr}.svg").write_text(pretty_svg(d[tr]["svg"]), encoding="utf-8")
        i, a, st = d["interactive"], d["animated"], d["static"]
        fields = [{"key": f["key"], "label": f["label"], "title": f["title"], "meta": f["meta"],
                   "rows": [{"key": r["k"], "value": r["v"], "gloss": r["g"], "highlight": r["hl"]}
                            for r in f["rows"]]} for f in i["fields"]]
        body = {
            "key": key,
            "name": d["name"],
            "territory": d["territory"],
            "narrowTargets": i["narrow_targets"],
            "styles": "@@styles@@",
            "static": {"kind": "static", "svg": "@@static@@", "width": st["w"], "height": st["h"]},
            "interactive": {"kind": "interactive", "svg": "@@interactive@@", "width": i["w"], "height": i["h"],
                            "fields": fields},
            "animated": {"kind": "animated", "svg": "@@animated@@", "width": a["w"], "height": a["h"],
                         "steps": a["pips"], "summary": a["summary"], "phases": a["lines"]},
        }
        lit = ts(body)
        for tr in ("static", "interactive", "animated"):
            lit = lit.replace(f'"@@{tr}@@"', f"{tr}Svg")
        lit = lit.replace('"@@styles@@"', "[archetype]")
        (out / f"{key}.ts").write_text(
            f"// Generated by build.py from ../diagram-reference. Do not edit.\n"
            f"// One self-contained lazy module (\"arch/{key}\"): this diagram's drawings, card data\n"
            f"// and archetype stylesheet. Its only imports are inlined text, so it loads, or\n"
            f"// fails and is retried, on its own (see src/core/load.ts).\n"
            f"import type {{ DiagramSchema }} from '../types/index.js';\n"
            f"import archetype from '../styles/arch-{d['arch']}.css';\n"
            f"import staticSvg from './{key}.static.svg';\n"
            f"import interactiveSvg from './{key}.interactive.svg';\n"
            f"import animatedSvg from './{key}.animated.svg';\n\n"
            f"const diagram = {lit} as const satisfies DiagramSchema;\n\n"
            f"export default diagram;\n", encoding="utf-8")
        entry = {"key": key, "arch": d["arch"],
                 "sizes": {tr: [round(d[tr]["w"]), round(d[tr]["h"])] for tr in ("static", "interactive", "animated")}}
        page = {"key": key, "name": d["name"], "arch": d["arch"], "territory": d["territory"]}
        index.append((entry, key, page))
    rows = ",".join(" ".join([e["key"], e["arch"]] + [str(n) for tr in ("static", "interactive", "animated")
                                                         for n in e["sizes"][tr]]) for e, _, _ in index)
    (out / "index.ts").write_text(
        "// Generated by build.py. The index is eager and tiny: per diagram, its key,\n"
        "// archetype and the static, interactive and animated drawing sizes, as\n"
        "// \"key arch sw sh iw ih aw ah\" rows (src/core/registry.ts parses them; about\n"
        "// 35 bytes a diagram). Everything else is the diagram's own lazy module,\n"
        "// \"arch/<key>\" (scripts/build.ts builds src/archetypes/<key>.ts under that name).\n\n"
        f"export const BUILTIN = {json.dumps(rows)};\n", encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps([p for _, _, p in index], ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    return out


DATA_TOKEN = re.compile(r"^(?:0x)?[0-9a-f]+$|^[\d.,:/=+×⊕–—-]+$")


def translatable(text):
    """Does a string need a dictionary entry? Yes if any word in it is not data
    (lower-case hex, numbers, addresses, operators). 'SYN' and 'ARP' count as
    words: the dictionary maps them to themselves, which is a reviewed decision
    rather than an omission."""
    words = re.findall(r"[^\s·()\[\]'\"\u201c\u201d,;.→←≥≤]+", text)
    return any(not DATA_TOKEN.match(w) for w in words) and bool(re.search(r"[A-Za-z]", text))


def svg_strings(markup):
    """Mirror of words() in src/core/runtime.ts: every non-blank text node and
    every aria-label value, trimmed."""
    root = ET.fromstring(markup)
    out = []
    for el in root.iter():
        for s in (el.text, el.tail if el is not root else None):
            if s and s.strip():
                out.append(s.strip())
        if el.get("aria-label"):
            out.append(el.get("aria-label").strip())
    return out


def catalog(reg):
    """Every translatable source string of every diagram, in first-seen order:
    what a locale's diagrams[key] dictionary must cover (tests check tr.ts)."""
    cat = {}
    for key, d in reg.items():
        seen = [d["name"]]
        for tr in ("static", "interactive", "animated"):
            seen += svg_strings(d[tr]["svg"])
        for f in d["interactive"]["fields"]:
            seen += [f["label"], f["title"], f["meta"]]
            for r in f["rows"]:
                seen += [r["k"], r["v"], r["g"]]
        for runs in [d["animated"]["summary"], *d["animated"]["lines"]]:
            seen += [r["text"].strip() for r in runs if r["kind"] != "step"]
        cat[key] = list(dict.fromkeys(s for s in seen if s and translatable(s)))
    return cat


def fix_copy(reg):
    """Copy fixes the component makes over the reference generators' output (the
    reference files themselves are locked): number agreement in aria-labels."""
    for d in reg.values():
        for tr in ("static", "interactive", "animated"):
            d[tr]["svg"] = d[tr]["svg"].replace(', 1 bytes"', ', 1 byte"')
    return reg


if __name__ == "__main__":
    reg = fix_copy(build())
    out = write_sources(reg)
    (out / "catalog.json").write_text(json.dumps(catalog(reg), ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len(d["interactive"]["fields"]) for d in reg.values())
    size = sum(f.stat().st_size for f in out.glob("*.svg")) // 1024
    print(f"wrote {out.relative_to(HERE)}/: {len(reg)} diagrams, 15 SVG templates ({size} KB), "
          f"{len(reg)} typed modules, index · {n} fields")

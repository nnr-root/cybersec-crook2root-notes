"""c2rkit — the note-asset kit: one drawing, three treatments.

Every generator in assets/<domain>/<slug>.py that ships an animated or
interactive treatment builds on this module. It reuses the locked reference
system in docs/templates/diagram-reference/ (the base stylesheet of archetype A
and the detail drawer of archetypes B–E), so a note asset looks and behaves
exactly like the reference archetypes and can be registered with the
<c2r-diagram> component unchanged.

    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "docs/scripts"))
    from c2rkit import Doc, Timeline, card, drawer_css, CARD_CSS, write_sidecar

What it provides
    Doc        an SVG document: header, <title>/<desc>, one stylesheet, body
    Timeline   a looping phase timeline for the animated treatment:
                 cur(k)   shown while phase k is current (status text)
                 hold(k)  appears at phase k and stays to the end of the cycle
                 pre(k)   shown from the start of the cycle until phase k
                 move()   a token travelling between two points in one window
               plus the numbered progress pips and the one-line status bar.
               With reduced motion (and in print) the drawing rests on its
               final frame: every hold() shown, every pre() and cur() hidden,
               the summary line in place of the status text.
    card / drawer_css / CARD_CSS
               the interactive detail drawer from the reference archetypes
    write_sidecar
               the <slug>.yaml sidecar, written from the generator so its file
               list and facts can never drift from what was drawn

Widths: note assets are drawn 720 px wide or less, the reading column of the
note, so they need no .narrow.svg variant (docs/templates/diagram-library-guide.md).
"""
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/templates/diagram-reference"))
from build_2 import BASE_CSS  # noqa: E402  (locked archetype A stylesheet)
from archetypes import CARD_CSS, card, drawer_css  # noqa: E402,F401

ACCENT = {"foundations": "var(--c2r-accent, #E8B04C)",
          "offensive": "var(--c2r-red, #F96040)",
          "deep": "var(--c2r-violet, #9B8CFF)"}

# Shared by every animated treatment: progress pips and the status bar.
ANIM_CSS = """
    .bar     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .pip     { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-muted, #9BA3AF); stroke-width: 1; }
    .pip-n   { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; font-weight: 600; }
    .pip-fill{ fill: $ACC; }
    .pip-nd  { fill: var(--c2r-ground, #13171B); font-size: 11px; font-weight: 600; }
    .st      { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .st-b    { fill: var(--c2r-text, #E6E8EE); font-weight: 600; }
    .tok     { fill: $ACC; }"""


def esc(s):
    return escape(str(s), quote=False)


def attr(s):
    return escape(str(s), quote=True)


class Doc:
    """One SVG file. `p` is the id prefix and ends with '-' (e.g. 'slf-a-')."""

    def __init__(self, asset, p, w, h, title, desc, css, role="img", territory="foundations"):
        assert p.endswith("-")
        self.asset, self.p, self.w, self.h = asset, p, w, h
        self.title, self.desc, self.role, self.territory = title, desc, role, territory
        self.css = css.replace("$ACC", ACCENT[territory])
        self.body = []

    def add(self, markup, indent=2):
        for line in markup.strip("\n").split("\n"):
            self.body.append(" " * indent + line if line.strip() else "")

    def text(self, x, y, s, cls, anchor=None, extra="", raw=False):
        a = f' text-anchor="{anchor}"' if anchor else ""
        self.add(f'<text class="{cls}" x="{x:g}" y="{y:g}"{a}{extra}>{s if raw else esc(s)}</text>')

    def render(self):
        t = ' data-c2r-territory="' + self.territory + '"' if self.territory != "foundations" else ""
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w:g} {self.h:g}" '
                f'width="{self.w:g}" height="{self.h:g}"\n     role="{self.role}" '
                f'aria-labelledby="{self.p}title {self.p}desc" data-c2r-asset="{self.asset}"{t}>\n'
                f'  <title id="{self.p}title">{esc(self.title)}</title>\n'
                f'  <desc id="{self.p}desc">{esc(self.desc)}</desc>\n'
                f'  <style><![CDATA[{BASE_CSS}{self.css}\n  ]]></style>\n'
                f'  <rect class="bg" width="{self.w:g}" height="{self.h:g}" rx="8"/>\n')
        return head + "\n".join(self.body) + "\n</svg>\n"

    def save(self, path):
        Path(path).write_text(self.render(), encoding="utf-8")
        return Path(path)


class Timeline:
    """A looping sequence of phases for the animated treatment.

    phases: [(t_in, t_out), ...] in seconds; phase k (1-based) is current
    between its t_in and t_out. T is the cycle length. Everything fades over
    FADE seconds; whatever is still shown at the end of the last phase clears
    in the short gap before the cycle restarts.

    span(a, b, rest)  shown from the start of phase a to the end of phase b.
                      `rest` says whether it is part of the resting frame, the
                      single picture shown with reduced motion and in print.
    cur(k)   = span(k, k, rest=False)   status text, a transient step
    only(k)  = span(k, k, rest=True)    a step that is also the picture at rest
    hold(k)  = span(k, last, rest=True) appears at phase k and stays
    pre(k)   shown from the start of the cycle until phase k (hidden at rest)
    """
    FADE = 0.3

    def __init__(self, p, T, phases):
        self.p, self.T, self.phases = p, T, phases
        self.used, self.extra = {}, []

    def _pct(self, t):
        return f"{100 * max(0.0, min(t, self.T)) / self.T:.2f}%"

    def span(self, a, b, rest=True):
        name = f"s{a}-{b}" + ("" if rest else "x")
        T, F, n = self.T, self.FADE, len(self.phases)
        t_in = self.phases[a - 1][0]
        t_out = T - 0.35 if b == n else self.phases[b - 1][1]
        pts = [(0, 0), (t_in, 0), (t_in + F, 1), (t_out - F, 1), (t_out, 0), (T, 0)]
        if t_in <= 0:
            pts = [(0, 1), (t_out - F, 1), (t_out, 0), (T - F, 0), (T, 1)]
        self.used[name] = (pts, rest)
        return f"anim {name}"

    def cur(self, k):
        return self.span(k, k, rest=False)

    def only(self, k):
        return self.span(k, k, rest=True)

    def hold(self, k):
        return self.span(k, len(self.phases), rest=True)

    def pre(self, k):
        name = f"pre-{k}"
        T, F = self.T, self.FADE
        t_in = self.phases[k - 1][0]
        self.used[name] = ([(0, 1), (t_in, 1), (t_in + F, 0), (T - F, 0), (T, 1)], False)
        return f"anim {name}"

    def move(self, name, t0, t1, dx, dy=0, ease="ease-in-out", stay=None):
        """A token that appears at t0, travels (dx, dy) by t1, and is gone after
        `stay` (default t1 + 0.25). Draw it at its start point; it is never
        part of the resting frame."""
        stay = t1 + 0.25 if stay is None else stay
        f = self.FADE / 2
        pts = (f"0%, {self._pct(t0 - f)} {{ opacity: 0; transform: translate(0px, 0px); }} "
               f"{self._pct(t0)} {{ opacity: 1; transform: translate(0px, 0px); }} "
               f"{self._pct(t1)} {{ opacity: 1; transform: translate({dx:g}px, {dy:g}px); }} "
               f"{self._pct(stay)} {{ opacity: 1; transform: translate({dx:g}px, {dy:g}px); }} "
               f"{self._pct(stay + f)}, 100% {{ opacity: 0; transform: translate({dx:g}px, {dy:g}px); }}")
        self.extra.append(f"      @keyframes {self.p}{name} {{ {pts} }}\n"
                          f"      .{name} {{ animation: {self.p}{name} {self.T:g}s {ease} infinite; }}")
        return f"tok anim {name}"

    def keyframes(self, name, frames, ease="ease-in-out"):
        """Arbitrary keyframes: frames = [(t_seconds, 'css declarations'), ...]."""
        body = " ".join(f"{self._pct(t)} {{ {decl} }}" for t, decl in frames)
        self.extra.append(f"      @keyframes {self.p}{name} {{ {body} }}\n"
                          f"      .{name} {{ animation: {self.p}{name} {self.T:g}s {ease} infinite; }}")
        return f"anim {name}"

    def css(self):
        hidden = sorted(n for n, (_, rest) in self.used.items() if not rest)
        out = ["    /* Resting frame (reduced motion, print): the picture the note describes. */",
               "    .status, .tok { opacity: 0; }",
               "    .summary { opacity: 1; }"]
        if hidden:
            out.append("    " + ", ".join(f".{n}" for n in hidden) + " { opacity: 0; }")
        out += ["    @media (prefers-reduced-motion: no-preference) {",
                "      .summary { opacity: 0; }"]
        for name, (pts, _) in sorted(self.used.items()):
            frames = " ".join(f"{self._pct(t)} {{ opacity: {v}; }}" for t, v in pts)
            out.append(f"      @keyframes {self.p}{name} {{ {frames} }}")
            out.append(f"      .{name} {{ animation: {self.p}{name} {self.T:g}s ease-in-out infinite; }}")
        out += self.extra
        out.append("    }")
        out.append("    svg:hover .anim, svg[data-paused] .anim { animation-play-state: paused; }")
        return "\n" + "\n".join(out)

    def bar(self, doc, x0, y, status, summary):
        """The progress pips and the status line, in a bar at y (39 px tall).
        status: {k: (bold, rest)}; summary: markup shown when motion is off."""
        n = len(self.phases)
        w = doc.w - 2 * x0
        doc.add(f'<g id="{self.p}status">')
        doc.add(f'<rect class="bar" x="{x0 + .5}" y="{y + .5}" width="{w - 1}" height="39" rx="8"/>', 4)
        for k in range(1, n + 1):
            cx, cy = x0 + 22 + (k - 1) * 28, y + 20
            doc.add(f'<circle class="pip" cx="{cx}" cy="{cy}" r="9"/>'
                    f'<text class="pip-n" x="{cx}" y="{cy + 4}" text-anchor="middle">{k}</text>', 4)
            doc.add(f'<g class="{self.hold(k)}"><circle class="pip-fill" cx="{cx}" cy="{cy}" r="9"/>'
                    f'<text class="pip-nd" x="{cx}" y="{cy + 4}" text-anchor="middle">{k}</text></g>', 4)
        sx = x0 + 22 + (n - 1) * 28 + 24
        doc.add(f'<text class="summary st" x="{sx}" y="{y + 25}">{summary}</text>', 4)
        for k in range(1, n + 1):
            b, rest = status[k]
            doc.add(f'<text class="status st {self.cur(k)}" x="{sx}" y="{y + 25}">'
                    f'<tspan class="st-b">{esc(b)}</tspan> {esc(rest)}</text>', 4)
        doc.add('</g>')


def interactive_css(p, ids, extra="", base=""):
    """CSS for an interactive treatment: the reference drawer plus the drawing's own rules."""
    return CARD_CSS + base + drawer_css(p, ids, extra)


def node(p, key, label, inner, indent=4):
    """A focusable field of the interactive treatment (archetype convention)."""
    return (f'<g id="{p}node-{key}" class="node" tabindex="0" aria-label="{attr(label)}" '
            f'aria-describedby="{p}detail-{key}">\n{inner.rstrip()}\n</g>')


def idle(doc, y, msg):
    doc.add(f'<text id="{doc.p}idle" class="idle" x="{doc.w / 2:g}" y="{y:g}" text-anchor="middle">{esc(msg)}</text>')


# --- sidecar ---------------------------------------------------------------------------
def _yaml(v, ind=0):
    pad = " " * ind
    if isinstance(v, dict):
        out = []
        for k, x in v.items():
            if isinstance(x, (dict, list)):
                out.append(f"{pad}{k}:")
                out.append(_yaml(x, ind + 2))
            else:
                out.append(f"{pad}{k}: {_scalar(x)}")
        return "\n".join(out)
    if isinstance(v, list):
        out = []
        for x in v:
            if isinstance(x, dict):
                first, *rest = list(x.items())
                out.append(f"{pad}- {first[0]}: {_scalar(first[1])}")
                for k, y in rest:
                    out.append(f"{pad}  {k}: {_scalar(y)}")
            else:
                out.append(f"{pad}- {_scalar(x)}")
        return "\n".join(out)
    return pad + _scalar(v)


def _scalar(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, (int, float)):
        return str(x)
    s = str(x)
    if s == "" or any(c in s for c in ':#{}[]&*!|>\'"%@`,') or s.strip() != s:
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def write_sidecar(path, data, header):
    text = header.rstrip() + "\n\n"
    for k, v in data.items():
        if isinstance(v, (dict, list)):
            text += f"{k}:\n{_yaml(v, 2)}\n\n"
        else:
            text += f"{k}: {_scalar(v)}\n"
    Path(path).write_text(text.rstrip() + "\n", encoding="utf-8")


def note_sidecar(here, slug, title, *, archetype, treatment, files, note, emphasis, resting,
                 a11y, facts, replaces=None, created=None, status="draft"):
    """The standard sidecar of a note asset. `files` = [(filename, variant, viewbox)].
    The domain is the generator's own folder: assets/<domain>/<slug>.py."""
    from datetime import date
    dom = f"assets/{Path(here).name}"
    data = {"slug": slug, "title": title, "tier": 2, "kind": "diagram", "treatment": treatment,
            "archetype": archetype, "status": status, "created": created or date.today().isoformat(),
            "author": "Claude (Crook2Root design system)"}
    if replaces:
        data["replaces"] = replaces
    data["files"] = [dict({"path": f"{dom}/{f}", "variant": v}, **({"viewbox": vb} if vb else {}))
                     for f, v, vb in files] + [{"path": f"{dom}/{slug}.py", "variant": "source"}]
    data["style"] = {"tokens": "docs/templates/c2r-tokens.css", "shared": "docs/scripts/c2rkit.py",
                     "territory_default": "foundations", "accent_only": True, "glow": False,
                     "narrow_variant": "not needed: drawn at 720 px, the note column",
                     "emphasis": emphasis, "resting_frame": resting}
    data["used_in"] = [{"note": note}]
    data["accessibility"] = a11y
    data["facts"] = facts
    data["regenerate"] = (f"python3 {dom}/{slug}.py && python3 docs/scripts/svg-lint.py "
                          + " ".join(f"{dom}/{f}" for f, _, _ in files))
    write_sidecar(Path(here) / f"{slug}.yaml", data,
                  f"# Sidecar for {dom}/{slug}.svg\n"
                  f"# Schema: docs/templates/Crook2Root Style Bible.md → \"Asset sidecars\"\n"
                  f"# Written by {slug}.py: edit the generator, not this file.")


# --- switch topology (archetype D, link layer) ---------------------------------------------
# A switch drawn as a box with its access ports along the bottom edge and one host
# under each port. Used by the switching notes so every switch looks the same.
TOPO_CSS = """
    .sw      { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .port    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .port-a  { fill: var(--c2r-cover, #161A1F); stroke: $ACC; stroke-width: 1.5; }
    .host    { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1; }
    .link    { stroke: var(--c2r-line-strong, #4A5160); stroke-width: 1.5; }
    .link-a  { stroke: $ACC; stroke-width: 2; }
    .head    { fill: $ACC; }
    .x-mark  { stroke: $ACC; stroke-width: 2; stroke-linecap: round; fill: none; }
    .sw-n    { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 600; }
    .sw-m    { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .dec     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11.5px; }
    .dec-a   { fill: $ACC; font-size: 11.5px; font-weight: 500; }
    .p-l     { fill: var(--c2r-text-soft, #C9CED6); font-size: 11px; }
    .h-n     { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; font-weight: 600; }
    .h-a     { fill: var(--c2r-muted, #9BA3AF); font-size: 10.5px; }
    .fr      { fill: var(--c2r-text-soft, #C9CED6); font-size: 10.5px; }
    .verdict { fill: var(--c2r-muted, #9BA3AF); font-size: 11px; }
    .verdict-a { fill: $ACC; font-size: 11px; font-weight: 600; }"""


def up_head(x, tip):
    return f"M{x:g} {tip:g} l-5 9 h10 z"


def down_head(x, tip):
    return f"M{x:g} {tip:g} l-5 -9 h10 z"


def x_mark(x, y, r=5):
    return f"M{x - r:g} {y - r:g} l{2 * r} {2 * r} m0 {-2 * r} l{-2 * r} {2 * r}"


def port_x(x0, x1, n):
    return [round(x0 + (x1 - x0) / (2 * n) * (2 * i + 1)) for i in range(n)]


def switch_box(d, x0, x1, y0, y1, name, sub):
    d.add(f'<rect class="sw" x="{x0 + .5}" y="{y0 + .5}" width="{x1 - x0 - 1}" height="{y1 - y0 - 1}" rx="8"/>')
    d.text(x0 + 16, y0 + 24, name, "sw-n")
    d.text(x0 + 16 + 8.2 * len(name) + 8, y0 + 24, sub, "sw-m")


def port_host(d, gid, x, sy1, hy0, hy1, port, lines, port_cls="port"):
    """One access port on the switch's bottom edge, its link, and the host under it.
    lines: (name, second, third). Grouped as <g id=gid> so the interactive
    treatment can turn it into a focusable node."""
    name, l2, l3 = lines
    d.add(f'<g id="{gid}">')
    d.add(f'<line class="link" x1="{x}" y1="{sy1}" x2="{x}" y2="{hy0}"/>', 4)
    d.add(f'<rect class="{port_cls}" x="{x - 26.5}" y="{sy1 - 22.5}" width="53" height="22" rx="3"/>', 4)
    d.add(f'<text class="p-l mono" x="{x}" y="{sy1 - 7}" text-anchor="middle">{esc(port)}</text>', 4)
    d.add(f'<rect class="host hl" x="{x - 44.5}" y="{hy0 + .5}" width="89" height="{hy1 - hy0 - 1}" rx="6"/>', 4)
    d.add(f'<text class="h-n" x="{x}" y="{hy0 + 19}" text-anchor="middle">{esc(name)}</text>', 4)
    d.add(f'<text class="h-a mono" x="{x}" y="{hy0 + 34}" text-anchor="middle">{esc(l2)}</text>', 4)
    d.add(f'<text class="h-a mono" x="{x}" y="{hy0 + 48}" text-anchor="middle">{esc(l3)}</text>', 4)
    d.add('</g>')


def nodeify(d, groups):
    """Turn <g id=gid> groups of an already drawn body into focusable nodes.
    groups: [(gid, key, aria_label, hit_rect_or_None)]"""
    body = "\n".join(d.body)
    for gid, key, label, hit in groups:
        h = (f'\n    <rect class="hit" x="{hit[0]:g}" y="{hit[1]:g}" width="{hit[2]:g}" height="{hit[3]:g}"/>'
             if hit else "")
        new = (f'<g id="{d.p}node-{key}" class="node" tabindex="0" aria-label="{attr(label)}" '
               f'aria-describedby="{d.p}detail-{key}">{h}')
        assert f'<g id="{gid}">' in body, gid
        body = body.replace(f'<g id="{gid}">', new, 1)
    d.body = body.split("\n")


def drawer(d, ct, ch, cards, notch_x):
    """The bottom detail drawer: cards = {key: (title, meta, rows)}; notch_x = {key: x}."""
    d.add(f'<g id="{d.p}cards">')
    for k, (title, meta, rows) in cards.items():
        d.add(card(d.p, k, notch_x[k], d.w, ct, ch, esc(title), esc(meta),
                   [(esc(a), esc(b), esc(c), hl) for a, b, c, hl in rows]), 0)
    d.add('</g>')


def sidecar_header(slug, extra=""):
    return (f"# Sidecar for assets/<domain>/{slug}.svg (+ .interactive.svg){extra}\n"
            f"# Schema: docs/templates/Crook2Root Style Bible.md → \"Asset sidecars\"\n"
            f"# Written by {slug}.py: edit the generator, not this file.")


def when(tl, kind, *args):
    """Classes for one step of a drawing shared by the animated and interactive treatments.
    With a Timeline: ' anim …'. Without (the interactive treatment, drawn as the resting
    frame): '' for steps that belong to the resting frame, None for steps that do not."""
    if tl is None:
        return "" if kind in ("span", "only", "hold") else None
    return " " + getattr(tl, kind)(*args)


def g_open(d, k, indent=2):
    """Open a <g> carrying step classes k (from when()); returns False if the step is skipped."""
    if k is None:
        return False
    d.add(f'<g class="{k.strip()}">' if k.strip() else "<g>", indent)
    return True

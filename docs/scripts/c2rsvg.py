"""c2rsvg — shared building blocks for Crook2Root's authored SVG diagrams.

Every generator in assets/<domain>/<slug>.py imports this, so all diagrams share
one stylesheet, one type scale and one set of drawing habits. Rules live in
docs/templates/Crook2Root Style Bible.md; the linter is docs/scripts/svg-lint.py.

    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "docs/scripts"))
    from c2rsvg import Svg, hx
"""
from html import escape

# One stylesheet for every diagram. Colours and fonts read --c2r-* tokens from
# docs/templates/c2r-tokens.css; the value after the comma is the fallback used
# when the SVG is shown as an image (Obsidian, GitHub).
CSS = """
    .bg      { fill: var(--c2r-svg-bg, var(--c2r-ground, #13171B)); }
    .strip   { fill: var(--c2r-surface, #1B2026); stroke: var(--c2r-line-strong, #4A5160); }
    .well    { fill: var(--c2r-cover, #161A1F); }
    .lead    { fill: var(--c2r-cover, #161A1F); stroke: var(--c2r-line-strong, #4A5160); stroke-dasharray: 3 3; }
    .sep     { stroke: var(--c2r-line, #2F3440); }
    .sep-strong { stroke: var(--c2r-line-strong, #4A5160); }
    .tick    { stroke: var(--c2r-line-strong, #4A5160); }
    .tint    { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.06; }
    .tint-strong { fill: var(--c2r-accent, #E8B04C); fill-opacity: 0.12; }
    .acc     { stroke: var(--c2r-accent, #E8B04C); fill: none; }
    .acc-dot { fill: var(--c2r-accent, #E8B04C); }
    .neutral { stroke: var(--c2r-line-strong, #4A5160); fill: none; }
    .quiet   { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.6; fill: none; }
    .rule    { stroke: var(--c2r-muted, #9BA3AF); stroke-opacity: 0.5; fill: none; }
    .dot     { fill: var(--c2r-muted, #9BA3AF); }
    .brk     { fill: var(--c2r-surface, #1B2026); }
    .brk-ln  { stroke: var(--c2r-line-strong, #4A5160); }
    .hatch-ln { stroke: var(--c2r-line-strong, #4A5160); stroke-opacity: 0.4; }
    .sans    { font-family: var(--c2r-font-sans, "IBM Plex Sans", system-ui, -apple-system, sans-serif); }
    .mono    { font-family: var(--c2r-font-mono, "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, monospace); }
    .t-title { fill: var(--c2r-text, #E6E8EE); font-size: 15px; font-weight: 600; }
    .t-sub   { fill: var(--c2r-muted, #9BA3AF); font-size: 13px; font-weight: 400; }
    .t-name  { fill: var(--c2r-text, #E6E8EE); font-size: 13px; font-weight: 500; }
    .t-quiet { fill: var(--c2r-muted, #9BA3AF); font-size: 13px; font-weight: 500; }
    .t-group { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .t-gacc  { fill: var(--c2r-accent, #E8B04C); font-size: 12px; font-weight: 600; }
    .t-hex   { fill: var(--c2r-text, #E6E8EE); font-size: 12.5px; }
    .t-hexq  { fill: var(--c2r-muted, #9BA3AF); font-size: 12.5px; }
    .t-hexa  { fill: var(--c2r-accent, #E8B04C); font-size: 12.5px; font-weight: 500; }
    .t-desc  { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .t-num   { fill: var(--c2r-muted, #9BA3AF); font-size: 12px; }
    .t-note  { fill: var(--c2r-text-soft, #C9CED6); font-size: 12.5px; }
    .t-noteq { fill: var(--c2r-muted, #9BA3AF); font-size: 12.5px; }
    .t-acc   { fill: var(--c2r-accent, #E8B04C); }
    .t-title { font-size: 16px; }
    svg[data-territory="offensive"] { --c2r-accent: #F96040; }
    svg[data-territory="deep"]      { --c2r-accent: #9B8CFF; }
"""


def hx(b, sep=" "):
    """Bytes as lowercase hex pairs."""
    return sep.join(f"{x:02x}" for x in b)


def esc(text):
    return escape(str(text), quote=False)


class Svg:
    """A diagram canvas. Coordinates are CSS px; 1px lines sit on half pixels."""

    def __init__(self, slug, prefix, width, height, title, desc, variant=None):
        self.slug, self.p, self.w, self.h = slug, prefix, width, height
        self.title, self.desc, self.variant = title, desc, variant
        self.defs, self.body = [], []
        self.css = []   # extra rules (e.g. motion) appended after the shared stylesheet

    # --- primitives -----------------------------------------------------------
    def add(self, markup):
        self.body.append("  " + markup)

    def text(self, x, y, s, cls, anchor=None, extra=""):
        a = f' text-anchor="{anchor}"' if anchor else ""
        self.add(f'<text class="{cls}" x="{x:g}" y="{y:g}"{a}{extra}>{esc(s)}</text>')

    def rect(self, x, y, w, h, cls, rx=0, extra=""):
        r = f' rx="{rx:g}"' if rx else ""
        self.add(f'<rect class="{cls}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"{r}{extra}/>')

    def box(self, x, y, w, h, cls="strip", rx=6):
        """An outlined shape on half-pixel edges so its 1px border is crisp."""
        self.rect(x + .5, y + .5, w - 1, h - 1, cls, rx)

    def line(self, x1, y1, x2, y2, cls, extra=""):
        self.add(f'<line class="{cls}" x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}"{extra}/>')

    def vsep(self, x, y1, y2, cls="sep", extra=""):
        self.line(x + .5, y1, x + .5, y2, cls, extra)

    def path(self, d, cls, extra=""):
        self.add(f'<path class="{cls}" d="{d}"{extra}/>')

    def arrow_up(self, x, tip_y, cls="acc-dot"):
        self.path(f"M{x:g} {tip_y:g} l-4 8 h8 z", cls)

    def arrow_left(self, tip_x, y, cls="acc-dot"):
        self.path(f"M{tip_x:g} {y:g} l8 -4 v8 z", cls)

    def arrow_right(self, tip_x, y, cls="acc-dot"):
        self.path(f"M{tip_x:g} {y:g} l-8 -4 v8 z", cls)

    def arrow_down(self, x, tip_y, cls="acc-dot"):
        self.path(f"M{x:g} {tip_y:g} l-4 -8 h8 z", cls)

    def bracket(self, xa, xb, y, label, text_cls="t-group", line_cls="rule", above=True):
        """A quiet group rule with end caps and a centred label."""
        cap = 4.5 if above else -4.5
        self.text((xa + xb) / 2, y - 8 if above else y + 18, label, f"sans {text_cls}", "middle")
        self.path(f"M{xa + .5:g} {y + cap:g} V{y + .5:g} H{xb - .5:g} V{y + cap:g}", line_cls)

    def hatch(self):
        """Define the diagonal hatch used for filler (padding, reserved bits)."""
        pid = f"{self.p}-hatch"
        self.defs.append(f'<pattern id="{pid}" width="6" height="6" patternUnits="userSpaceOnUse" '
                         f'patternTransform="rotate(45)"><line class="hatch-ln" x1="0" y1="0" x2="0" y2="6"/></pattern>')
        return f"url(#{pid})"

    def caption(self, x, y, title, sub):
        self.add(f'<text class="sans t-title" x="{x:g}" y="{y:g}">{esc(title)}'
                 f'<tspan class="t-sub" dx="10">{esc(sub)}</tspan></text>')

    # --- output ---------------------------------------------------------------
    def render(self):
        v = f' data-c2r-variant="{self.variant}"' if self.variant else ""
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w:g} {self.h:g}" '
               f'width="{self.w:g}" height="{self.h:g}" role="img" '
               f'aria-labelledby="{self.p}-title {self.p}-desc" data-c2r-asset="{self.slug}"{v}>',
               f'  <title id="{self.p}-title">{esc(self.title)}</title>',
               f'  <desc id="{self.p}-desc">{esc(self.desc)}</desc>',
               f'  <style><![CDATA[{CSS}{"".join(self.css)}  ]]></style>']
        if self.defs:
            out.append("  <defs>" + "".join(self.defs) + "</defs>")
        out.append(f'  <rect class="bg" width="{self.w:g}" height="{self.h:g}" rx="8"/>')
        out += self.body
        out.append("</svg>")
        return "\n".join(out) + "\n"

    def save(self, path):
        path.write_text(self.render(), encoding="utf-8")

#!/usr/bin/env python3
"""svg-lint.py — enforce the Crook2Root SVG authoring contract (read-only).

Usage:
    python3 docs/scripts/svg-lint.py                 # every assets/**/*.svg
    python3 docs/scripts/svg-lint.py assets/<domain>/x.svg ...  # specific files
    python3 docs/scripts/svg-lint.py --reference docs/templates/diagram-reference/*.svg
                                                     # reference samples: no sidecar needed

The treatment is detected from the file (docs/templates/diagram-library-guide.md):
  static       no tabindex, no @keyframes          root role="img"
  interactive  focusable fields (tabindex)          root role="group"
  animated     @keyframes                           root role="img"

Errors (exit 1):
  - not well-formed XML
  - root role does not match the treatment, or aria-labelledby does not resolve to <title> and <desc>
  - a file that is both interactive and animated (one treatment per file)
  - interactive: a focusable field without aria-label, a dangling aria-describedby, no :focus style
  - animated: no reduced-motion guard, an animation outside it, a loop that is not infinite,
    or no pause hook (hover and data-paused)
  - <image>, <foreignObject>, <script>, blur filters (glow), or any external href
  - a colour written as a presentation attribute (fill="#…", stroke="#…")
  - a hex colour in CSS that is not the fallback of a var(--c2r-*) token
  - a fallback hex that is not a value defined in docs/templates/c2r-tokens.css
  - an element id not prefixed with the asset's id prefix (inline SVGs share one document)
  - a filter using objectBoundingBox units (it collapses on zero-height lines)
  - an element faded below opacity 0.35 (0 is fine: that is hidden, not faded)
  - a missing assets/<domain>/<slug>.yaml sidecar, or a sidecar without the required keys
Warnings:
  - a <text> element without a class (styling must come from the token classes)
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOKENS = ROOT / "docs/templates/c2r-tokens.css"
SVG_NS = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}href"
FORBIDDEN = {"image", "foreignObject", "script", "feGaussianBlur"}  # blur = artificial glow (Rule 0)
SIDECAR_KEYS = ("slug:", "title:", "tier:", "files:", "style:", "accessibility:", "facts:", "regenerate:")
HEX = re.compile(r"#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b")
VAR_FALLBACK = re.compile(r"var\(\s*--c2r-[\w-]+\s*,\s*(#[0-9A-Fa-f]{3,6})\s*\)")


def token_hexes():
    text = TOKENS.read_text(encoding="utf-8")
    return {h.upper() for h in HEX.findall(text)}


def local(tag):
    return tag.split("}", 1)[-1]


def lint(path, allowed_hex, reference=False):
    errors, warnings = [], []
    try:
        tree = ET.parse(path)
    except ET.ParseError as exc:
        return [f"not well-formed XML: {exc}"], []
    root = tree.getroot()
    ids = {el.get("id"): el for el in root.iter() if el.get("id")}

    css = "".join((el.text or "") for el in root.iter(f"{SVG_NS}style"))
    focusable = [el for el in root.iter() if el.get("tabindex") is not None]
    animated = "@keyframes" in css
    treatment = "interactive" if focusable else ("animated" if animated else "static")
    if focusable and animated:
        errors.append("one treatment per file: this SVG is both interactive and animated")

    # Accessibility
    want = "group" if treatment == "interactive" else "img"
    if root.get("role") != want:
        errors.append(f'{treatment} SVG needs role="{want}" on the root')
    labelled = (root.get("aria-labelledby") or "").split()
    kinds = {local(ids[i].tag) for i in labelled if i in ids}
    if not {"title", "desc"} <= kinds:
        errors.append("aria-labelledby must point at both a <title> and a <desc>")

    # Id prefix: derived from the <title> id, e.g. eth2-title → eth2-
    prefix = labelled[0].rsplit("-", 1)[0] + "-" if labelled else None
    for i in ids:
        if prefix and not i.startswith(prefix):
            errors.append(f'id "{i}" should start with "{prefix}" to stay unique when inlined')

    for el in root.iter():
        name = local(el.tag)
        if name in FORBIDDEN:
            errors.append(f"<{name}> is not allowed")
        href = el.get("href") or el.get(XLINK)
        if href and not href.startswith("#"):
            errors.append(f"external reference not allowed: {href}")
        for attr in ("fill", "stroke", "stop-color", "flood-color", "color"):
            val = el.get(attr)
            if val and HEX.search(val):
                errors.append(f'<{name} {attr}="{val}">: colours must come from token classes')
        if name == "filter" and el.get("filterUnits", "objectBoundingBox") != "userSpaceOnUse":
            errors.append(f'filter "{el.get("id")}" must use filterUnits="userSpaceOnUse"')
        if name == "text" and not el.get("class"):
            warnings.append("unclassed <text>: style it with a token class")

    # Interactive: every focusable field is named, described and visibly focusable
    if treatment == "interactive":
        for el in focusable:
            if not el.get("aria-label"):
                errors.append(f'focusable <{local(el.tag)} id="{el.get("id")}"> has no aria-label')
            for ref in (el.get("aria-describedby") or "").split():
                if ref not in ids:
                    errors.append(f'aria-describedby="{ref}" does not resolve')
        if ":focus" not in css:
            errors.append("interactive SVG has no :focus style")

    # Animated: infinite, guarded by reduced motion, pausable
    if treatment == "animated":
        guard = re.search(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*no-preference\s*\)\s*\{", css)
        if not guard:
            errors.append("animations must sit inside @media (prefers-reduced-motion: no-preference)")
        else:
            depth, i = 1, guard.end()
            while depth and i < len(css):
                depth += {"{": 1, "}": -1}.get(css[i], 0)
                i += 1
            outside = css[:guard.start()] + css[i:]
            if re.search(r"(?<![-\w])animation\s*:", outside):
                errors.append("an animation is declared outside the reduced-motion guard")
            if "infinite" not in css[guard.start():i]:
                errors.append("animated SVGs loop: use animation-iteration-count infinite")
        if "animation-play-state" not in css or "[data-paused]" not in css or ":hover" not in css:
            errors.append("animated SVG needs a pause hook: :hover and [data-paused] set animation-play-state")

    # Contrast floor: something shown faded must stay readable (0 = hidden is allowed)
    faded = [float(v) for v in re.findall(r"(?<![-\w])opacity\s*:\s*([0-9]*\.?[0-9]+)", css)]
    faded += [float(el.get("opacity")) for el in root.iter() if el.get("opacity")]
    for v in sorted({v for v in faded if 0 < v < 0.35}):
        errors.append(f"opacity {v:g} is below the 0.35 floor: fade to 0.35 or more, or restyle with --c2r-muted")

    # CSS colours: every hex must be a var() fallback, and a real token value
    fallbacks = VAR_FALLBACK.findall(css)
    stripped = VAR_FALLBACK.sub("", css)
    # Territory overrides inside the SVG may set the accent directly.
    stripped = re.sub(r"--c2r-accent\s*:\s*#[0-9A-Fa-f]{6}", "", stripped)
    nested = re.findall(r"var\(\s*--c2r-[\w-]+\s*,\s*var\(\s*--c2r-[\w-]+\s*,\s*(#[0-9A-Fa-f]{3,6})\s*\)\s*\)", css)
    for h in HEX.findall(stripped):
        if h not in nested:
            errors.append(f"raw colour {h} in CSS: wrap it as var(--c2r-…, {h})")
    for h in fallbacks + nested:
        if h.upper() not in allowed_hex:
            errors.append(f"fallback {h} is not a value in c2r-tokens.css")

    # Sidecar
    slug = root.get("data-c2r-asset")
    if not slug:
        errors.append('root <svg> needs data-c2r-asset="<slug>"')
    elif not reference:
        sidecar = path.parent / f"{slug}.yaml"
        if not sidecar.exists():
            errors.append(f"missing sidecar {sidecar.name}")
        else:
            text = sidecar.read_text(encoding="utf-8")
            for key in SIDECAR_KEYS:
                if not re.search(rf"^{re.escape(key)}", text, re.M):
                    errors.append(f"sidecar {sidecar.name} lacks '{key[:-1]}'")
            if path.name not in text:
                errors.append(f"sidecar {sidecar.name} does not list {path.name}")
    return errors, warnings


def main(argv):
    reference = "--reference" in argv
    argv = [a for a in argv if a != "--reference"]
    files = [Path(a).resolve() for a in argv] or sorted((ROOT / "assets").rglob("*.svg"))
    allowed = token_hexes()
    failed = 0
    for f in files:
        errors, warnings = lint(f, allowed, reference)
        rel = f.relative_to(ROOT) if f.is_relative_to(ROOT) else f
        status = "FAIL" if errors else "ok"
        print(f"[{status}] {rel}")
        for e in errors:
            print(f"   error: {e}")
        for w in warnings:
            print(f"   warn:  {w}")
        failed += bool(errors)
    print(f"\n{len(files)} file(s), {failed} failing")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

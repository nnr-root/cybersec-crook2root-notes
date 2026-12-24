#!/usr/bin/env python3
"""test_component.py — checks <c2r-diagram> against its spec, in a real browser.

    python3 test_component.py            (needs: pip install playwright)
    AXE=/path/to/axe.min.js python3 test_component.py    also runs axe-core (WCAG 2.2 A–AAA rules)

Every check prints PASS or FAIL; the exit code is the number of failures.
Contrast is measured on rendered pixels: each SVG label is compared with the
colour actually painted behind it (tints, fills and fades included), because
static analysis cannot see compositing.
"""
import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

# Pages run under the demo's CSP (no 'unsafe-eval'). Playwright polls a string
# predicate with eval(); a function predicate is called directly. So every
# wait_for_function expression is wrapped as a function.
_wait = Page.wait_for_function
def _wait_fn(self, expression, **kw):
    e = expression.strip()
    if not re.match(r"^(\(|async\b|function\b)", e):
        expression = f"() => ({e})"
    return _wait(self, expression, **kw)
Page.wait_for_function = _wait_fn

HERE = Path(__file__).resolve().parent
AXE = os.environ.get("AXE", "")
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not ok else ""))


# The library's public API for test code. The demo page puts nothing on window,
# so the harness imports the package itself (the same module instance the page
# uses) and keeps it under a test-only name.
def expose():
    return f"""Promise.all([import('{base}dist/esm/index.js'), import('{base}dist/esm/locales/tr.js')])
    .then(([m, tr]) => {{ window.C2R = {{ ...m, tr: tr.default, glossary: tr.glossary,
        sanitizer: () => import('{base}dist/esm/sanitize.js') }}; }})"""


def page(browser, html=None, width=1180, reduced=False, scale=1, bypass_csp=False):
    ctx = browser.new_context(viewport={"width": width, "height": 900}, device_scale_factor=scale, bypass_csp=bypass_csp,
                              reduced_motion="reduce" if reduced else "no-preference")
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    if html:
        src = (HERE / "library.html").read_text(encoding="utf-8")
        head, _, rest = src.partition("<main id=\"main\">")
        _, _, tail = rest.partition("</main>")
        (HERE / "_test.html").write_text(head + f"<main id=\"main\">{html}</main>" + tail, encoding="utf-8")
        pg.goto(base + "_test.html")
        # style="" attributes are refused by the page's CSP (style-src 'self'); fixtures that
        # need one get it through the CSSOM, which CSP allows, as the component itself does.
        pg.evaluate("document.querySelectorAll('[style]').forEach(e => { e.style.cssText = e.getAttribute('style'); })")
    else:
        pg.goto(LIB)
    pg.evaluate(expose())
    pg.evaluate("document.fonts.ready")
    pg.wait_for_function("""[...document.querySelectorAll('c2r-diagram')]
        .every(d => d.ready || d.shadowRoot?.querySelector('.error'))""", timeout=15000)
    pg.wait_for_timeout(200)
    return pg, errors


def L(rgb):
    c = [x / 255 for x in rgb]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = L(a), L(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def svg_text_contrast(pg, label, scale=2):
    """Every visible SVG label, measured as painted: the glyph pixels (a screenshot
    with the text minus one without it) against the pixels behind them. Anything
    drawn over a label, such as a translucent wash, counts. Returns failures (< 7:1)."""
    from PIL import Image, ImageChops
    import io
    texts = pg.evaluate("""() => {
      const out = [];
      document.querySelectorAll('c2r-diagram').forEach(d => d.shadowRoot.querySelectorAll('svg text').forEach(t => {
        let op = 1;
        for (let e = t; e && e.nodeType === 1; e = e.parentElement) {
          const cs = getComputedStyle(e);
          op *= parseFloat(cs.opacity);
          if (cs.visibility === 'hidden' || cs.display === 'none') op = 0;
        }
        const r = t.getBoundingClientRect();
        if (op < 0.35 || r.width < 2 || !t.textContent.trim()) return;
        out.push({text: t.textContent.trim().slice(0, 28), cls: t.getAttribute('class'),
                  diagram: d.getAttribute('diagram') + '/' + d.treatment,
                  x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height});
      }));
      return out; }""")
    shot = lambda: Image.open(io.BytesIO(pg.screenshot(full_page=True, animations="allow"))).convert("RGB")
    with_text = shot()
    pg.evaluate("""() => { const s = new CSSStyleSheet(); s.replaceSync('svg text { visibility: hidden !important }');
      window.__probe = s;
      document.querySelectorAll('c2r-diagram').forEach(d => d.shadowRoot.adoptedStyleSheets = [...d.shadowRoot.adoptedStyleSheets, s]); }""")
    without = shot()
    pg.evaluate("""() => document.querySelectorAll('c2r-diagram').forEach(d =>       // remove only the probe
      d.shadowRoot.adoptedStyleSheets = d.shadowRoot.adoptedStyleSheets.filter(x => x !== window.__probe))""")
    bad = []
    for t in texts:
        box = tuple(int(v * scale) for v in (t["x"], t["y"], t["x"] + t["w"], t["y"] + t["h"]))
        a, b = with_text.crop(box), without.crop(box)
        diff = ImageChops.difference(a, b).convert("L")
        pa, pb, pd = a.load(), b.load(), diff.load()
        best = 1.0
        for yy in range(a.height):
            for xx in range(a.width):
                if pd[xx, yy] > 12:
                    best = max(best, ratio(pa[xx, yy], pb[xx, yy]))
        if best < 7:
            bad.append(f"{label} {t['diagram']}: '{t['text']}' .{t['cls']} {best:.2f}:1")
    return bad, len(texts)


def scrub(pg, step):
    """Hold every animated diagram at a given step of its cycle."""
    pg.evaluate("""s => document.querySelectorAll('c2r-diagram[treatment="animated"]').forEach(d => {
        const a = d.shadowRoot.querySelector('.stage').getAnimations()[0];
        if (a) { a.pause(); a.currentTime = s * 3000; } })""", step)
    pg.wait_for_timeout(150)


# ---------------------------------------------------------------- http server with fault injection
import functools, http.server, threading, time
CSP_OVERRIDE = {}    # {"csp": "<policy>"} replaces the header; {"csp": False} drops it
FAULTS = {}          # path substring -> {"fail": n, "status": 503, "delay": seconds, "hits": [paths]}
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")     # every context sees the server, never a stale copy
        if self.path.split("?")[0].endswith(("library.html", "_test.html")) and CSP_OVERRIDE.get("csp") is not False:
            # the demo's policy as a header too, as a strict production host would send it
            self.send_header("Content-Security-Policy", CSP_OVERRIDE.get("csp") or (HERE / "dist" / "csp.txt").read_text().strip())
        super().end_headers()
    def do_GET(self):
        for pat, f in list(FAULTS.items()):
            if pat in self.path:
                f.setdefault("hits", []).append(self.path.split("/")[-1])
                if f.get("delay"):
                    time.sleep(f["delay"])
                if f.get("fail", 0) > 0:
                    f["fail"] -= 1
                    self.send_response(f.get("status", 503))
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
        return super().do_GET()
root = HERE.parent
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(root)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}/diagram-component/"
LIB = base + "library.html"
PKG = base + "dist/esm/"


with sync_playwright() as pw:
    browser = pw.chromium.launch()

    # ---------------------------------------------------------------- build output
    styles = "\n".join(f.read_text(encoding="utf-8") for f in sorted((HERE / "src" / "styles").glob("*.css")))
    svg_files = sorted((HERE / "src" / "archetypes").glob("*.svg"))
    svgs = [f.read_text(encoding="utf-8") for f in svg_files]
    code = {str(f.relative_to(HERE)): f.read_text(encoding="utf-8") for f in (HERE / "src").rglob("*.ts")}
    strip = lambda t: re.sub(r"/\*.*?\*/|//[^\n]*", "", t, flags=re.S)       # noqa: E731
    sinks = [f"{n}: {m}" for n, t in code.items()
             for m in re.findall(r"\.innerHTML|\.outerHTML|insertAdjacentHTML|document\.write|replaceAll\(|eval\(|new Function", strip(t))]
    check("no HTML string sinks in the component source (innerHTML, insertAdjacentHTML, …)", not sinks, ", ".join(sinks))
    dist_js = "".join(f.read_text() for f in (HERE / "dist" / "esm").rglob("*.js"))
    dist_sinks = re.findall(r"innerHTML|insertAdjacentHTML|outerHTML", dist_js)
    check("…nor in the shipped bundle", not dist_sinks, str(dist_sinks))
    modules = sorted((HERE / "src" / "archetypes").glob("*.ts"))
    check("assets decoupled: 15 SVG files and one typed module per diagram",
          len(svg_files) == 15 and len([m for m in modules if m.name != "index.ts"]) == 5
          and all("satisfies DiagramSchema" in m.read_text() for m in modules if m.name != "index.ts"))
    lazy_dir = HERE / "dist" / "esm" / "lazy"
    chunks = sorted(lazy_dir.rglob("*.js"))
    size = json.loads((HERE / "dist" / "size.json").read_text())
    core = "".join((HERE / f).read_text() for f in size["initial"])
    check("core bundle carries no drawing; each diagram is its own lazy module",
          len([c for c in (lazy_dir / "arch").glob("*.js") if re.match(r"(eth|tcp|mem|net|xor)-[A-Z0-9]+\.js$", c.name)]) == 5
          and "<svg" not in core and not re.search(r"c2r-pill|tl-body|Destination MAC", core))
    check(f"core runtime within budget: {size['initialGzip']} B gzipped (limit {size['budget']} B, {len(size['initial'])} files)",
          size["initialGzip"] <= size["budget"])
    check("runtime (sanitiser + drawing styles), interaction and animation are separate on-demand modules",
          all(any(c.name.startswith(n) for c in chunks) for n in ("runtime-", "interactive-", "animated-"))
          and not any(re.search(r"lazy/|sanitize\.js", f) for f in size["initial"]))
    static_imports = {str(c.relative_to(HERE)): re.findall(r'(?:^|[;}\s])import\s*(?:[\w{*][^;]*?from\s*)?["\']', c.read_text())
                      for c in chunks}
    check("every lazy module is one self-contained file: no static imports, so each can be retried alone",
          len(chunks) == 8 and not any(static_imports.values()), str({k: v for k, v in static_imports.items() if v}))
    check("the core is exactly index.js -> core.js (no shared chunk a failure could poison)",
          size["initial"] == ["dist/esm/index.js", "dist/esm/core.js"]
          and not re.search(r'import\s*[^;]*?from\s*["\']\./', (HERE / "dist/esm/core.js").read_text()), str(size["initial"]))
    check("15 templates, none with a <style> block", len(svgs) == 15 and not any("<style" in s for s in svgs))
    check("no inline style attributes in templates", not any(re.search(r"\sstyle=", s) for s in svgs))
    check("no fixed ids: every id and reference uses the {{u}} prefix",
          all(v.startswith("{{u}}-") for s in svgs for v in re.findall(r'\sid="([^"]+)"', s)))
    check("stylesheet never depends on :has()", ":has(" not in re.sub(r"/\*.*?\*/", "", styles, flags=re.S))
    check("no percentage keyframes; one clock keyframe",
          re.findall(r"@keyframes\s+([\w-]+)", styles) == ["c2r-clock"] and not re.search(r"\d%\s*\{", styles))
    check("step duration is a custom property", "var(--c2r-step-duration" in styles)
    S = HERE / "src" / "styles"
    defined = lambda css: set(re.findall(r"\.([a-zA-Z][\w-]*)", re.sub(r"/\*.*?\*/", "", css, flags=re.S)))  # noqa: E731
    shared = set().union(*(defined((S / f).read_text()) for f in ("chrome.css", "view.css", "engine.css", "interactive.css", "animated.css")))
    hooks = {"c2r-node", "c2r-tab", "hl", "field", "node", "mark", "bg", "c2r-svg"}
    gaps = []
    for key, arch in (("eth", "a"), ("tcp", "b"), ("mem", "c"), ("net", "d"), ("xor", "e")):
        have = shared | defined((S / f"arch-{arch}.css").read_text())
        for f in (HERE / "src" / "archetypes").glob(f"{key}.*.svg"):
            used = {c for cl in re.findall(r'class="([^"]+)"', f.read_text()) for c in cl.split()}
            gaps += [f"{f.name}: .{c}" for c in sorted(used - have - hooks) if not re.match(r"st-(client|server)-\d$", c)]
    check("every class a template uses is styled by a sheet its archetype adopts", not gaps, ", ".join(gaps))

    # ---------------------------------------------------------------- the library page
    pg, errors = page(browser)
    check("library boots with no script errors", not errors, "; ".join(errors))
    n = pg.evaluate("document.querySelectorAll('c2r-diagram').length")
    check("16 diagrams rendered (5 archetypes x 3 treatments, and TCP on the rAF clock)", n == 16 and pg.evaluate(
        "[...document.querySelectorAll('c2r-diagram')].every(d => d.shadowRoot.querySelector('svg'))"))
    sheets = pg.evaluate("""() => { const all = [...document.querySelectorAll('c2r-diagram')].flatMap(d => d.shadowRoot.adoptedStyleSheets);
        return [all.length, new Set(all).size]; }""")
    check(f"stylesheets are shared objects: {sheets[0]} adoptions of {sheets[1]} sheets "
          "(core, engine, 2 treatments, 5 archetypes)", sheets[1] == 9, str(sheets))
    check("control parity: one bound button per field", pg.evaluate("""() =>
        [...document.querySelectorAll('c2r-diagram-controls')].every(c => {
          const d = document.getElementById(c.getAttribute('for'));
          const keys = [...c.querySelectorAll('[data-c2r-key]')].map(b => b.dataset.c2rKey).filter(Boolean);
          return keys.join() === d.fields.map(f => f.key).join(); })"""))

    # ---------------------------------------------------------------- bidirectional state
    ev = lambda js: pg.evaluate(js)                               # noqa: E731
    node = lambda k: f"document.getElementById('d-eth').shadowRoot.querySelector('.c2r-node[data-key=\"{k}\"]')"
    btn = lambda k: f"document.querySelector('[data-c2r-for=\"d-eth\"][data-c2r-key=\"{k}\"]')"
    pg.locator('c2r-diagram#d-eth').scroll_into_view_if_needed()
    box = ev(f"(() => {{ const r = {node('arp')}.getBoundingClientRect(); return [r.x + r.width/2, r.y + r.height/2]; }})()")
    pg.mouse.click(*box)
    check("click in the SVG presses the page's button",
          ev(f"{btn('arp')}.getAttribute('aria-pressed')") == "true" and ev(f"{node('arp')}.getAttribute('aria-pressed')") == "true")
    check("…and reflects to the active attribute", ev("document.getElementById('d-eth').getAttribute('active')") == "arp")
    pg.locator('[data-c2r-for="d-eth"][data-c2r-key="fcs"]').click()
    check("page button selects in the SVG and releases the previous",
          ev(f"{node('fcs')}.getAttribute('aria-pressed')") == "true" and ev(f"{btn('arp')}.getAttribute('aria-pressed')") == "false"
          and ev(f"{node('fcs')}.classList.contains('is-active')"))
    pg.keyboard.press("Escape")
    check("Escape on a bound button clears the selection everywhere",
          ev(f"{btn('fcs')}.getAttribute('aria-pressed')") == "false" and ev("document.getElementById('d-eth').active") is None)
    ev("document.getElementById('d-eth').setAttribute('active', 'src')")
    check("setting the attribute from outside selects and syncs",
          ev(f"{node('src')}.getAttribute('aria-pressed')") == "true" and ev(f"{btn('src')}.getAttribute('aria-pressed')") == "true")
    fired = ev("""new Promise(res => { const d = document.getElementById('d-tcp');
        d.addEventListener('c2r-change', e => res(e.detail), { once: true }); d.toggle('2'); })""")
    check("c2r-change event carries the new selection", fired.get("active") == "2")
    check("linked state labels light with their message (B)", ev("""
        [...document.getElementById('d-tcp').shadowRoot.querySelectorAll('.is-linked')].map(e => e.textContent).join()""") == "SYN-RCVD")

    # ---------------------------------------------------------------- keyboard + live region
    ev("document.getElementById('d-mem').clear()")
    ev("document.getElementById('d-mem').shadowRoot.querySelector('.c2r-node').focus()")
    pg.wait_for_timeout(50)
    live = "document.getElementById('d-mem').shadowRoot.querySelector('.card-live')"
    check("focus previews the card through the live region",
          ev(f"{live}.getAttribute('aria-live')") == "polite" and ev(f"{live}.getAttribute('aria-atomic')") == "true"
          and "return address" in ev(f"{live}.textContent"))
    pg.keyboard.press("Enter")
    check("Enter pins the focused field", ev("document.getElementById('d-mem').active") == "rip")
    pg.keyboard.press("ArrowRight")
    check("arrow keys move between fields",
          ev("document.getElementById('d-mem').shadowRoot.activeElement?.dataset.key") == "rbp")
    pg.keyboard.press("Escape")
    check("Escape inside the diagram clears selection and preview",
          ev("document.getElementById('d-mem').active") is None and ev(f"{live}.textContent.trim()") == "")
    focus_ring = ev("""(() => { const n = document.getElementById('d-mem').shadowRoot.activeElement;
        return getComputedStyle(n.querySelector('.c2r-ring')).opacity; })()""")
    check("keyboard focus shows the focus ring", focus_ring == "1")

    # ---------------------------------------------------------------- targets
    small = ev("""[...document.querySelectorAll('c2r-diagram[treatment="interactive"]')].flatMap(d =>
        [...d.shadowRoot.querySelectorAll('.c2r-node')].map(n => [d.getAttribute('diagram') + ':' + n.dataset.key,
          Math.max(...[...n.querySelectorAll('.c2r-hit')].map(h => { const r = h.getBoundingClientRect();
            return Math.min(Math.round(r.width), Math.round(r.height)); }))])).filter(([, m]) => m < 44)""")
    check("every field has a direct >= 44 x 44 CSS px target on the canvas (WCAG 2.5.5), no exceptions",
          not small, str(small))
    check("page buttons are >= 44 px high", ev("""[...document.querySelectorAll('.c2r-control')]
        .every(b => b.getBoundingClientRect().height >= 44)"""))

    # ---------------------------------------------------------------- motion
    check("animated diagrams run when motion is allowed (CSS clock; motion=\"raf\" forces the rAF clock)",
          ev("""[...document.querySelectorAll('c2r-diagram[treatment="animated"]')]
        .every(d => d.shadowRoot.querySelector('.stage').dataset.motion === (d.getAttribute('motion') === 'raf' ? 'raf' : 'css'))"""))
    pg.locator("#motion").click()
    check("page toggle pauses all five into the resting frame", ev("""[...document.querySelectorAll('c2r-diagram[treatment="animated"]')]
        .every(d => d.paused && d.shadowRoot.querySelector('.stage').dataset.motion === 'rest'
                    && d.shadowRoot.querySelector('.tools .btn').getAttribute('aria-pressed') === 'true')"""))
    ev("document.querySelector('c2r-diagram[diagram=\"xor\"][treatment=\"animated\"]').shadowRoot.querySelector('.tools .btn').click()")
    check("resuming one diagram un-presses the page toggle", ev("document.getElementById('motion').getAttribute('aria-pressed')") == "false")
    rest = ev("""(() => { const s = document.querySelector('c2r-diagram[diagram="eth"][treatment="animated"]').shadowRoot;
        const op = q => [...s.querySelectorAll(q)].map(e => getComputedStyle(e).opacity);
        return { summary: op('.summary'), lines: op('.line'), done: op('.p-done'), on: op('.p-on') }; })()""")
    check("resting frame: summary shown, phase lines hidden, all pips complete",
          rest["summary"] == ["1"] and set(rest["lines"]) == {"0"} and set(rest["done"]) == {"1"} and set(rest["on"]) == {"0"}, str(rest))
    pg.close()

    rm, _ = page(browser, reduced=True)
    check("prefers-reduced-motion: resting frame, no pause button to offer", rm.evaluate("""
        [...document.querySelectorAll('c2r-diagram[treatment="animated"]')].every(d =>
          d.shadowRoot.querySelector('.stage').dataset.motion === 'rest' && getComputedStyle(d.shadowRoot.querySelector('.tools')).display === 'none')"""))
    check("the status bar is hidden from assistive tech (the <desc> tells the story)",
          rm.evaluate("""[...document.querySelectorAll('c2r-diagram[treatment="animated"]')].every(d =>
            d.shadowRoot.querySelector('.status').getAttribute('aria-hidden') === 'true')"""))

    # ---------------------------------------------------------------- contrast (AAA 1.4.6, measured)
    rm.close()
    for reduced, frames in ((True, [None]), (False, [0.6, 1.5, 2.5])):
        cp, _ = page(browser, reduced=reduced, scale=2)
        cp.evaluate("""['eth','tcp','mem','net','xor'].forEach((k, i) =>
            document.getElementById('d-' + k).setAttribute('active', ['arp','3','rip','pivot','2'][i]))""")
        for f in frames:
            if f is not None:
                scrub(cp, f)
            label = "rest" if f is None else f"step {f}"
            bad, counted = svg_text_contrast(cp, label)
            check(f"SVG text >= 7:1 as painted, {label} ({counted} labels)", not bad, "; ".join(bad[:8]))
        cp.close()

    # ---------------------------------------------------------------- 100 instances
    many = "".join(f'<c2r-diagram diagram="eth" treatment="interactive" id="x{i}"></c2r-diagram>' for i in range(100))
    pg, errors = page(browser, html=many)
    dup = pg.evaluate("""() => {
        const ids = [], refs = [];
        for (const d of document.querySelectorAll('c2r-diagram')) {
          const root = d.shadowRoot;
          root.querySelectorAll('[id]').forEach(e => ids.push(e.id));
          root.querySelectorAll('[aria-labelledby],[aria-describedby],[aria-controls]').forEach(e =>
            ['aria-labelledby','aria-describedby','aria-controls'].forEach(a =>
              (e.getAttribute(a) || '').split(/\\s+/).filter(Boolean).forEach(id => refs.push(!!root.getElementById(id)))));
        }
        return { total: ids.length, unique: new Set(ids).size, dangling: refs.filter(ok => !ok).length }; }""")
    check("100 instances: zero id collisions", dup["total"] == dup["unique"] and dup["total"] > 1000, str(dup))
    check("100 instances: every ARIA reference resolves in its own root", dup["dangling"] == 0, str(dup))
    check("100 instances boot without errors", not errors, "; ".join(errors[:2]))
    pg.close()

    # ---------------------------------------------------------------- narrow screens
    pg, _ = page(browser, width=375, bypass_csp=True)     # bypass only so axe-core can be injected below
    w = pg.evaluate("[document.documentElement.scrollWidth, innerWidth]")
    check("375 px: no horizontal page scroll (diagrams scroll inside themselves)", w[0] <= w[1], str(w))
    check("375 px: drawings keep native size, so text is never shrunk", pg.evaluate("""
        [...document.querySelectorAll('c2r-diagram')].every(d => { const s = d.shadowRoot.querySelector('svg');
          return s.getBoundingClientRect().width >= s.viewBox.baseVal.width - 0.5; })"""))
    check("375 px: an overflowing static drawing is a focusable, named region", pg.evaluate("""(() => {
        const s = document.querySelector('c2r-diagram[treatment="static"]').shadowRoot.querySelector('.scroller');
        return s.tabIndex === 0 && s.getAttribute('role') === 'region' && !!s.getAttribute('aria-label'); })()"""))

    # ---------------------------------------------------------------- axe-core
    if AXE and Path(AXE).exists():
        pg.set_viewport_size({"width": 1180, "height": 900})
        pg.add_script_tag(path=AXE)
        res = pg.evaluate("""axe.run(document, { runOnly: { type: 'tag',
            values: ['wcag2a','wcag2aa','wcag2aaa','wcag21a','wcag21aa','wcag22aa','best-practice'] } })""")
        v = [f"{x['id']} ({len(x['nodes'])}: {[n['target'] for n in x['nodes'][:3]]})" for x in res["violations"]]
        check(f"axe-core: no WCAG A/AA/AAA violations ({len(res['passes'])} rules passed)", not v, ", ".join(v))
    else:
        print("SKIP  axe-core (set AXE=/path/to/axe.min.js)")

    # ---------------------------------------------------------------- sanitiser + XSS
    pg, errors = page(browser)
    reports = pg.evaluate("""async svgs => { const { parseTemplate } = await C2R.sanitizer();
        return svgs.map(s => { const r = parseTemplate(s).report; return r.removedElements.length + r.removedAttributes.length; }); }""", svgs)
    check("all 15 templates pass the allowlist untouched", sum(reports) == 0, str(reports))
    evil_svg = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 100 50" '
                'onload="window.__pwned=1" class="c2r-svg" role="group" aria-labelledby="{{u}}-title">'
                '<title id="{{u}}-title">evil</title>'
                '<script>window.__pwned=2</script>'
                '<g class="c2r-node" data-key="a" tabindex="0" role="button" aria-label="a" onclick="window.__pwned=3" '
                'style="background:url(javascript:alert(1))"><rect class="cell hl" x="1" y="1" width="40" height="40"/></g>'
                '<foreignObject><img xmlns="http://www.w3.org/1999/xhtml" src="x" onerror="window.__pwned=4"/></foreignObject>'
                '<a xlink:href="javascript:window.__pwned=5"><text x="1" y="9">link</text></a>'
                '<image href="https://example.invalid/x.png"/><set attributeName="onmouseover" to="window.__pwned=6"/>'
                '<rect id="plain-id" fill="url(https://example.invalid/#x)" x="1" y="1" width="1" height="1"/></svg>')
    pg.evaluate("""svg => {
        C2R.registerDiagram({ key: 'evil', arch: 'a', sizes: { static: [100, 50], interactive: [100, 50], animated: [100, 50] } },
          () => Promise.resolve({ default: { key: 'evil', name: '<img src=x onerror=window.__pwned=9>', territory: 'foundations',
            narrowTargets: [], styles: [],
            static: { kind: 'static', svg, width: 100, height: 50 },
            interactive: { kind: 'interactive', svg, width: 100, height: 50, fields: [{ key: 'a',
              label: '<img src=x onerror=window.__pwned=7>', title: '<img src=x onerror=window.__pwned=8>', meta: '', rows: [] }] },
            animated: { kind: 'animated', svg, width: 100, height: 50, steps: 3, summary: [], phases: [] } } }));
        const d = document.createElement('c2r-diagram');
        d.id = 'evil'; d.setAttribute('diagram', 'evil'); d.setAttribute('treatment', 'interactive');
        d.setAttribute('controls', 'inline');
        document.querySelector('main').prepend(d);
    }""", evil_svg)
    pg.wait_for_timeout(300)
    pg.evaluate("""() => { const d = document.getElementById('evil');
        d.shadowRoot.querySelectorAll('*').forEach(e => { e.dispatchEvent(new MouseEvent('mouseover', {bubbles: true}));
          e.dispatchEvent(new MouseEvent('click', {bubbles: true})); });
        d.select('a'); }""")
    pg.wait_for_timeout(300)
    leftovers = pg.evaluate("""() => { const r = document.getElementById('evil').shadowRoot;
        return { pwned: window.__pwned ?? null,
          bad: [...r.querySelectorAll('script, foreignObject, image, set, a, [onclick], [onload], [style]:not(svg):not(.card):not(.ph)')].map(e => e.localName),
          badStyle: [...r.querySelectorAll('svg [style]')].map(e => e.getAttribute('style')).filter(v => !/^--vbw/.test(v || '')),
          plainId: !!r.getElementById('plain-id'),
          cardText: r.querySelector('.card-title')?.textContent ?? '' }; }""")
    check("XSS: script, handlers, foreignObject, javascript: links, <image>, <set> never reach the page",
          leftovers["pwned"] is None and not leftovers["bad"] and not leftovers["badStyle"], str(leftovers))
    check("XSS: ids outside the {{u}} namespace are stripped", leftovers["plainId"] is False)
    check("XSS: markup in data renders as inert text", leftovers["cardText"].startswith("<img"), leftovers["cardText"])
    pg.close()

    # ---------------------------------------------------------------- Trusted Types
    def tt_page(csp):
        CSP_OVERRIDE["csp"] = csp
        src = (HERE / "library.html").read_text(encoding="utf-8")
        (HERE / "_tt.html").write_text(re.sub(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">',
                                              f'<meta http-equiv="Content-Security-Policy" content="{csp}">', src), encoding="utf-8")
        ctx = browser.new_context(viewport={"width": 1180, "height": 900})
        p = ctx.new_page()
        p.add_init_script("window.__tt = []; document.addEventListener('securitypolicyviolation', e => __tt.push(e.violatedDirective + ' ' + e.sample));")
        p.goto(base + "_tt.html")
        p.wait_for_timeout(900)
        CSP_OVERRIDE.clear()
        return p
    strict = (HERE / "dist" / "csp.txt").read_text().strip()
    tp = tt_page(strict)
    ok = tp.evaluate("[...document.querySelectorAll('c2r-diagram')].every(d => d.ready)")
    check("strict CSP + Trusted Types enforced: all 16 render with zero violations", ok and tp.evaluate("__tt.length") == 0,
          str(tp.evaluate("__tt")))
    tp.close()
    tp = tt_page(strict.replace("trusted-types c2r-diagram", "trusted-types some-other-policy"))
    errs = tp.evaluate("[...document.querySelectorAll('c2r-diagram')].map(d => d.shadowRoot.querySelector('.error') ? 1 : 0).reduce((a, b) => a + b, 0)")
    check("…and when the policy is not allowed, each diagram shows an error instead of breaking the page", errs == 16, str(errs))
    tp.close()
    (HERE / "_tt.html").unlink(missing_ok=True)

    # ---------------------------------------------------------------- rAF fallback
    ctx = browser.new_context(viewport={"width": 1180, "height": 900})
    fb = ctx.new_page()
    fb.add_init_script("Object.defineProperty(CSS, 'registerProperty', { value: undefined, configurable: true });")
    fb.goto(LIB)
    fb.locator('c2r-diagram[diagram="tcp"][treatment="animated"]:not([motion])').scroll_into_view_if_needed()
    fb.wait_for_timeout(300)
    sample = """() => { const d = document.querySelector('c2r-diagram[diagram="tcp"][treatment="animated"]');
        const st = d.shadowRoot.querySelector('.stage');
        return { mode: st.dataset.motion, t: st.style.getPropertyValue('--c2r-t'),
                 tok: getComputedStyle(d.shadowRoot.querySelector('.tl-tok1')).transform }; }"""
    a = fb.evaluate(sample); fb.wait_for_timeout(700); b = fb.evaluate(sample)
    check("no @property: requestAnimationFrame drives the same clock", a["mode"] == "raf" and a["t"] != b["t"] and a["t"] != "", f"{a} {b}")
    check("…and the timelines move (a token travels)", a["tok"] != b["tok"], f"{a['tok']} -> {b['tok']}")
    fb.locator("#motion").click(); fb.wait_for_timeout(100)
    c = fb.evaluate(sample)
    check("…and pausing returns it to the resting frame", c["mode"] == "rest" and c["t"] == "", str(c))
    ctx.close()

    # ---------------------------------------------------------------- offscreen
    pg, _ = page(browser)
    pg.locator('c2r-diagram[diagram="eth"][treatment="animated"]:not([motion])').scroll_into_view_if_needed()
    pg.wait_for_timeout(200)
    off = pg.evaluate("""[...document.querySelectorAll('c2r-diagram[treatment="animated"]')].map(d =>
        d.shadowRoot.querySelector('.stage').hasAttribute('data-offscreen'))""")
    paused = pg.evaluate("""getComputedStyle(document.querySelector('c2r-diagram[diagram="xor"][treatment="animated"]')
        .shadowRoot.querySelector('.stage')).animationPlayState""")
    pg.close()
    check("offscreen animated diagrams idle (no per-frame work)", off[0] is False and off[-1] is True and paused == "paused",
          f"{off} {paused}")

    # ---------------------------------------------------------------- touch targets
    ctx = browser.new_context(viewport={"width": 375, "height": 800}, has_touch=True, is_mobile=True, device_scale_factor=2)
    tp = ctx.new_page()
    src = (HERE / "library.html").read_text(encoding="utf-8")
    head, _, rest = src.partition('<main id="main">')
    (HERE / "_test.html").write_text(head + '<main id="main"><c2r-diagram id="solo" diagram="eth" treatment="interactive"></c2r-diagram>'
                                     '<c2r-diagram id="solo2" diagram="tcp" treatment="interactive"></c2r-diagram></main>'
                                     + rest.partition("</main>")[2], encoding="utf-8")
    tp.goto(base + "_test.html")
    tp.wait_for_function("['solo','solo2'].every(id => document.getElementById(id).ready)", timeout=15000)
    taps = {}
    for key in ("sfd", "type"):
        box = tp.evaluate("""k => { const n = document.getElementById('solo').shadowRoot.querySelector(`.c2r-node[data-key="${k}"] .c2r-tab .c2r-hit`);
            n.scrollIntoView({ block: 'center', inline: 'center' }); const r = n.getBoundingClientRect();
            return [r.x + r.width / 2, r.y + r.height / 2, r.width, r.height]; }""", key)
        tp.touchscreen.tap(box[0], box[1])
        tp.wait_for_timeout(100)
        taps[key] = (tp.evaluate("document.getElementById('solo').active"), round(box[2]), round(box[3]))
    check("a real touch tap on the canvas selects SFD and EtherType through 44 x 44 callout tabs",
          all(v[0] == k and v[1] >= 44 and v[2] >= 44 for k, v in taps.items()), str(taps))
    check("every hit area meets WCAG 2.5.8 (24 x 24) on its own", tp.evaluate("""[...document.querySelectorAll('c2r-diagram')]
        .flatMap(d => [...d.shadowRoot.querySelectorAll('.c2r-hit')]).every(h => { const r = h.getBoundingClientRect();
          return r.width >= 24 && r.height >= 24; })"""))
    check("no built-in field bar is needed any more: not rendered by default",
          tp.evaluate("""['solo','solo2'].every(id => { const bar = document.getElementById(id).shadowRoot.querySelector('.fieldbar');
            return bar.hidden && getComputedStyle(bar).display === 'none' && bar.getClientRects().length === 0; })"""))
    tp.evaluate("document.getElementById('solo').setAttribute('controls', 'inline')")
    check('controls="inline" still offers it, with 44 x 44 buttons', tp.evaluate("""(() => {
        const bar = document.getElementById('solo').shadowRoot.querySelector('.fieldbar');
        return !bar.hidden && [...bar.querySelectorAll('.btn')].every(b => { const r = b.getBoundingClientRect(); return r.width >= 44 && r.height >= 44; }); })()"""))
    ctx.close()

    # ---------------------------------------------------------------- i18n and slots
    tr_html = ('<div lang="tr"><c2r-diagram-controls for="t1"></c2r-diagram-controls>'
               '<c2r-diagram id="t1" diagram="eth" treatment="interactive" controls="inline"></c2r-diagram>'
               '<c2r-diagram id="t2" diagram="tcp" treatment="animated"><span slot="pause-label">Durdur</span></c2r-diagram>'
               '<c2r-diagram id="t3" diagram="xor" treatment="static" style="width:400px;display:block"></c2r-diagram></div>')
    pg, errors = page(browser, html=tr_html)
    pg.evaluate("""C2R.defineMessages('tr', { clear: 'Temizle', pause: 'Animasyonu duraklat', idle: 'Ne tuttuğunu okumak için bir alan seçin.',
        hint: 'Bir alanın üzerine gelin, dokunun ya da Sekme ile gidin. {enter} sabitler, {esc} temizler.', keyEnter: 'Giriş', keyEscape: 'Esc',
        fieldsLabel: '{name} alanları', scrollRegion: '{name} (yana kayar)' })""")
    pg.wait_for_timeout(200)
    shown = pg.evaluate("""(() => {
        const r1 = document.getElementById('t1').shadowRoot, r2 = document.getElementById('t2').shadowRoot, r3 = document.getElementById('t3').shadowRoot;
        const flat = el => [...el.childNodes].map(n => n.nodeName === 'SLOT'
            ? (n.assignedNodes({ flatten: true }).length ? n.assignedNodes({ flatten: true }) : [...n.childNodes]).map(x => x.textContent).join('')
            : n.textContent).join('');
        return { clear: flat(r1.querySelector('.fieldbar .btn:last-child')), idle: flat(r1.querySelector('.card-idle')),
                 hint: flat(r1.querySelector('.hint')), kbd: [...r1.querySelectorAll('.hint kbd')].map(k => k.textContent),
                 bar: r1.querySelector('.fieldbar').getAttribute('aria-label'), pause: flat(r2.querySelector('.tools .btn')),
                 region: r3.querySelector('.scroller').getAttribute('aria-label'),
                 pageClear: document.querySelector('c2r-diagram-controls .c2r-clear').textContent,
                 pageGroup: document.querySelector('c2r-diagram-controls [role=group]').getAttribute('aria-label') }; })()""")
    check('lang="tr" + defineMessages: every UI string in Turkish, including attributes and page controls',
          shown["clear"] == "Temizle" and shown["idle"].startswith("Ne tuttuğunu") and "Sekme" in shown["hint"]
          and shown["kbd"] == ["Giriş", "Esc"] and shown["bar"].endswith("alanları") and (shown["region"] or "").endswith("(yana kayar)")
          and shown["pageClear"] == "Temizle" and shown["pageGroup"].endswith("alanları"), str(shown))
    check("a slotted label overrides the bundle (pause-label)", shown["pause"] == "Durdur", shown["pause"])
    check("…and is the button's accessible name", pg.get_by_role("button", name="Durdur").count() == 1)
    pg.evaluate("document.getElementById('t1').messages = { idle: 'Özel metin.' }")
    check("per-instance messages override the locale bundle",
          pg.evaluate("document.getElementById('t1').shadowRoot.querySelector('slot[name=idle-text]').textContent") == "Özel metin.")
    pg.evaluate("document.getElementById('t1').setAttribute('lang', 'en')")
    check("the element's own lang switches its labels live",
          pg.evaluate("document.getElementById('t1').shadowRoot.querySelector('slot[name=clear-label]').textContent") == "Clear")
    english = {"Clear", "Pause animation", "Pick a field to read what it holds."}
    leftovers = pg.evaluate("""(() => [document.getElementById('t2').shadowRoot, document.getElementById('t3').shadowRoot]
        .flatMap(r => [...r.querySelectorAll('button, p, slot')].map(e => e.textContent.trim())))()""")
    check("no hard-coded English left in a Turkish diagram", not (english & set(leftovers)), str(english & set(leftovers)))
    check("i18n checks ran without script errors", not errors, "; ".join(errors[:2]))
    pg.close()

    # ---------------------------------------------------------------- package: registration and tree-shaking
    import subprocess, tempfile
    def bundle(entry_code):
        with tempfile.NamedTemporaryFile("w", suffix=".ts", dir=HERE, delete=False) as f:
            f.write(entry_code)
        try:
            out = subprocess.run(["node_modules/.bin/esbuild", f.name, "--bundle", "--format=esm", "--minify",
                                  "--loader:.css=text", "--loader:.svg=text", "--external:c2r:lazy"],
                                 cwd=HERE, capture_output=True, text=True)
            return out.stdout, out.stderr
        finally:
            Path(f.name).unlink()
    if (HERE / "node_modules" / ".bin" / "esbuild").exists():
        bare, err = bundle("import './src/core/index.ts';\n")
        check("importing the core registers nothing and keeps nothing (side-effect free)",
              "customElements" not in bare and len(re.sub(r'import\s*"c2r:lazy";?', "", bare).strip()) < 200,
              f"{len(bare)} bytes {err[:120]}")
        some, err = bundle("import { defineMessages } from './src/core/index.ts';\ndefineMessages('tr', { clear: 'Temizle' });\n")
        check("using one helper keeps only that helper (tree-shaking)",
              "customElements" not in some and "attachShadow" not in some and len(some) < 1500, f"{len(some)} bytes")
        auto, _ = bundle("import './src/index.ts';\n")
        check("the default entry auto-registers", "customElements.define" in auto)
    else:
        print("SKIP  tree-shaking checks (run npm ci)")
    pg, errors = page(browser, html='<c2r-diagram id="cust" diagram="net" treatment="static"></c2r-diagram>')
    try:
        tags = pg.evaluate("""(() => { const t = C2R.define({ diagram: 'lesson-diagram', controls: 'lesson-controls' });
            const again = C2R.define();
            const el = document.createElement('lesson-diagram'); el.setAttribute('diagram', 'tcp'); el.setAttribute('treatment', 'static');
            document.querySelector('main').append(el);
            return [t, again, el instanceof C2R.C2RDiagramElement]; })()""")
    except Exception as e:
        tags = [{}, {}, False]
        print(f"      (define() threw: {str(e)[:120]})")
    try:
        pg.wait_for_function("document.querySelector('lesson-diagram')?.ready", timeout=5000)
    except Exception:
        pass
    check("define() is idempotent and supports custom tag names",
          tags[0] == {"diagram": "lesson-diagram", "controls": "lesson-controls",
                      "status": {"diagram": "defined", "controls": "defined"}}
          and tags[1].get("status") == {"diagram": "already-defined", "controls": "already-defined"} and tags[2] is True
          and pg.evaluate("!!document.querySelector('lesson-diagram').shadowRoot.querySelector('svg')"), str(tags))
    pg.close()

    # ---------------------------------------------------------------- demo: real files, strict CSP, no globals, local fonts
    import base64, hashlib
    demo = (HERE / "library.html").read_text(encoding="utf-8")
    m = re.search(r'<script type="importmap">(.*?)</script>', demo, re.S)
    imap = json.loads(m.group(1))["imports"]
    csp_meta = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', demo).group(1)
    map_hash = base64.b64encode(hashlib.sha256(m.group(1).encode()).digest()).decode()
    check("demo: no data: modules, no inline script but the import map, no inline style, no remote origin",
          "data:" not in demo and "fonts.googleapis" not in demo and not re.search(r"\sstyle=", demo)
          and len(re.findall(r"<script(?![^>]*\bsrc=)(?![^>]*type=\"importmap\")[^>]*>", demo)) == 0
          and not re.search(r'(?:src|href)="(?:https?:)?//', demo))
    check("demo: every import-map entry is a real ES module file in dist/",
          all(v.startswith("./dist/esm/") and (HERE / v[2:]).is_file() for v in imap.values()) and len(imap) == 4, str(imap))
    check(f"demo: CSP allows exactly the import map by hash (sha256-{map_hash[:10]}…), nothing inline else",
          f"'sha256-{map_hash}'" in csp_meta and "unsafe-inline" not in csp_meta and "unsafe-eval" not in csp_meta
          and "require-trusted-types-for 'script'" in csp_meta and "default-src 'none'" in csp_meta, csp_meta)
    ctx = browser.new_context(viewport={"width": 1180, "height": 900})
    blank = ctx.new_page()
    blank.goto(base + "dist/csp.txt")
    base_globals = set(blank.evaluate("Object.getOwnPropertyNames(window)"))
    dp = ctx.new_page()
    remote, violations, errs = [], [], []
    dp.on("request", lambda r: remote.append(r.url) if not r.url.startswith(base.split("/diagram-component")[0]) else None)
    dp.on("pageerror", lambda e: errs.append(str(e)))
    dp.add_init_script("window.__v = []; document.addEventListener('securitypolicyviolation', e => __v.push(e.violatedDirective + ' ' + e.blockedURI));")
    dp.goto(LIB)
    dp.wait_for_function("[...document.querySelectorAll('c2r-diagram')].every(d => d.ready)", timeout=15000)
    dp.evaluate("document.fonts.ready")
    leaked = sorted(set(dp.evaluate("Object.getOwnPropertyNames(window)")) - base_globals - {"__v"})
    check("no global scope pollution: the page, the package and the demo add nothing to window",
          not leaked and dp.evaluate("typeof window.C2R === 'undefined' && typeof window.C2RDiagramConfig === 'undefined'"), str(leaked))
    fonts = dp.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight).sort()")
    check("fonts: IBM Plex Sans 400/500/600 and Mono 400/500 load from dist/fonts, zero remote requests (air-gap safe)",
          not remote and {"IBM Plex Sans 400", "IBM Plex Sans 500", "IBM Plex Sans 600", "IBM Plex Mono 400", "IBM Plex Mono 500"} <= set(fonts),
          f"remote={remote[:3]} fonts={fonts}")
    tr_ext = dp.evaluate("""(async () => { await document.fonts.load("600 16px 'IBM Plex Sans'", 'ğşİı');
        return [...document.fonts].filter(f => f.status === 'loaded' && f.unicodeRange.includes('U+100')).length; })()""")
    check("fonts: the latin-ext subset (ğ ş İ) is local too, so Turkish never falls back to another face", tr_ext >= 1, str(tr_ext))
    dp.select_option("#lang", "tr")
    dp.wait_for_timeout(300)
    check("strict CSP under use: zero violations after load and a live language switch", dp.evaluate("__v") == [] and not errs,
          f"{dp.evaluate('__v')} {errs[:1]}")
    ctx.close()

    # ---------------------------------------------------------------- i18n: every diagram string in the pipeline (tr)
    cat = json.loads((HERE / "src" / "archetypes" / "catalog.json").read_text())
    pg, errors = page(browser)
    tr_bundle = pg.evaluate("C2R.tr")
    gloss = set(pg.evaluate("C2R.glossary"))
    missing = {k: [x for x in v if x not in tr_bundle["diagrams"].get(k, {})] for k, v in cat.items()}
    extra = {k: [x for x in d if x not in cat.get(k, [])] for k, d in tr_bundle["diagrams"].items()}
    n_src = sum(len(v) for v in cat.values())
    check(f"i18n: the tr bundle covers all {n_src} source strings of the 5 diagrams (catalog.json), none stale",
          not any(missing.values()) and not any(extra.values()),
          f"missing={ {k: v[:3] for k, v in missing.items() if v} } extra={ {k: v[:3] for k, v in extra.items() if v} }")
    WORD = re.compile(r"\b[^\W\d_][\w\-/]*")       # Unicode words: "için" is one word, not "i" + "n"
    DATA = re.compile(r"^(?:0x[0-9a-f]+|[0-9a-f]{1,2}|[a-f0-9:]+)$")
    def english_words(src, dst):
        """Words of a translation that are identical to words of its English source,
        and are neither glossary identifiers nor data."""
        en = set(WORD.findall(src))
        return sorted({w for w in WORD.findall(dst) if w in en and w not in gloss and len(w) > 1 and not DATA.match(w)})
    kept = {f"{k}: {src}": english_words(src, dst) for k, d in tr_bundle["diagrams"].items() for src, dst in d.items()}
    kept = {k: v for k, v in kept.items() if v}
    identity = sum(1 for d in tr_bundle["diagrams"].values() for src, dst in d.items() if src == dst)
    check(f"i18n: no English word survives in a translation unless it is a glossary identifier ({len(gloss)} listed; "
          f"{identity} entries are pure identifiers or data)", not kept, str(list(kept.items())[:4]))
    pg.close()

    # ---------------------------------------------------------------- i18n: live Turkish on every surface, and back
    pg, errors = page(browser)
    cp = pg.context.new_cdp_session(pg)
    collect = """async () => {
        const out = [];
        const texts = (root, where) => {
          const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
          for (let n = w.nextNode(); n; n = w.nextNode()) {
            const p = n.parentElement;
            if (!n.data.trim() || !p || p.closest('style, script, [hidden], .ph')) continue;
            out.push([where, n.data.trim()]);
          }
          root.querySelectorAll('[aria-label]').forEach(e => out.push([where + '@aria', e.getAttribute('aria-label').trim()]));
          root.querySelectorAll('slot').forEach(s => { if (!s.assignedNodes().length && s.textContent.trim()) out.push([where + '@slot', s.textContent.trim()]); });
        };
        for (const d of document.querySelectorAll('c2r-diagram')) {
          const where = d.diagram + '/' + d.treatment + (d.getAttribute('motion') ? '/' + d.getAttribute('motion') : '');
          if (d.treatment === 'interactive') {          // every card, one field at a time
            for (const f of d.fields) { d.select(f.key); texts(d.shadowRoot.querySelector('.card-live'), where + '/card:' + f.key); }
            d.clear();
          }
          texts(d.shadowRoot, where);
        }
        document.querySelectorAll('c2r-diagram-controls').forEach(c => texts(c, 'controls:' + c.getAttribute('for')));
        return out; }"""
    en_snapshot = pg.evaluate(collect)
    pg.select_option("#lang", "tr")
    pg.wait_for_timeout(250)
    tr_snapshot = pg.evaluate(collect)
    sources = {s_ for v in cat.values() for s_ in v}
    en_ui = {v for k, v in pg.evaluate("""(() => { const d = document.createElement('c2r-diagram'); d.lang = 'en';
        document.body.append(d); const m = d.messages; d.remove(); return m; })()""").items() if isinstance(v, str)}
    tr_values = {v for d in tr_bundle["diagrams"].values() for v in d.values()} | {v for v in tr_bundle.values() if isinstance(v, str)}
    en_vocab = {w for s_ in sources | en_ui for w in WORD.findall(s_)}
    tr_vocab = {w for s_ in tr_values for w in WORD.findall(s_)}
    left = sorted({(where, t) for where, t in tr_snapshot
                   if (t in sources and tr_bundle["diagrams"].get(where.split("/")[0], {}).get(t, t) != t) or (t in en_ui and t not in tr_values)})
    stray = sorted({(where, w) for where, t in tr_snapshot for w in WORD.findall(t)
                    if w in en_vocab and w not in tr_vocab and w not in gloss and len(w) > 1 and not DATA.match(w)})
    surfaces = sorted({w.split("/card:")[0].split("@")[0] for w, _ in tr_snapshot})
    check(f"i18n: Turkish page, {len(tr_snapshot)} strings on {len(surfaces)} surfaces (16 drawings, 21 cards, status lines, "
          "UI, page controls): no English source left", not left, str(left[:6]))
    check("i18n: …and no stray English word anywhere (only glossary identifiers and data)", not stray, str(stray[:8]))
    check("i18n: the Turkish page really differs from the English one on every diagram",
          all(sum(1 for w, t in tr_snapshot if w.startswith(k)) and
              {t for w, t in tr_snapshot if w.startswith(k)} != {t for w, t in en_snapshot if w.startswith(k)} for k in cat))
    pg.select_option("#lang", "en")
    pg.wait_for_timeout(250)
    back = pg.evaluate(collect)
    check("i18n: switching back to English restores every string exactly (live toggle, no reload)",
          back == en_snapshot, str([x for x in back if x not in en_snapshot][:4]))

    # text fit: Turkish labels stay inside the drawing and overlap nothing they did not overlap in English
    fit = """() => {
        const res = {};
        document.querySelectorAll('c2r-diagram').forEach((d, i) => {
          const svg = d.shadowRoot.querySelector('svg.c2r-svg'); const vb = svg.viewBox.baseVal;
          const boxes = [...svg.querySelectorAll('text')].filter(t => t.textContent.trim() && getComputedStyle(t).display !== 'none')
            .map(t => { const b = t.getBBox(); const m = t.getCTM(), r = svg.getCTM();
              const x = b.x + (m ? m.e - r.e : 0), y = b.y + (m ? m.f - r.f : 0);
              return { t: t.textContent.trim(), x, y, w: b.width, h: b.height,
                       rot: /rotate/.test(t.getAttribute('transform') || '') }; });
          const out = boxes.map((b, i) => (!b.rot && (b.x < vb.x - 1 || b.x + b.w > vb.x + vb.width + 1)) ? i : -1).filter(i => i >= 0);
          const pairs = [];
          for (let a = 0; a < boxes.length; a++) for (let b = a + 1; b < boxes.length; b++) {
            const p = boxes[a], q = boxes[b];
            if (p.rot || q.rot) continue;
            const ox = Math.min(p.x + p.w, q.x + q.w) - Math.max(p.x, q.x), oy = Math.min(p.y + p.h, q.y + q.h) - Math.max(p.y, q.y);
            if (ox > 1 && oy > 1) pairs.push(a + ':' + b);
          }
          res[i + ':' + d.diagram + '/' + d.treatment] = { out, pairs };
        });
        return res; }"""
    en_fit = pg.evaluate(fit)
    pg.select_option("#lang", "tr")
    pg.wait_for_timeout(250)
    tr_fit = pg.evaluate(fit)
    newly = {k: {"out": sorted(set(v["out"]) - set(en_fit[k]["out"])), "overlaps": sorted(set(v["pairs"]) - set(en_fit[k]["pairs"]))}
             for k, v in tr_fit.items() if set(v["out"]) - set(en_fit[k]["out"]) or set(v["pairs"]) - set(en_fit[k]["pairs"])}
    check("i18n: Turkish drawing text fits: nothing leaves the drawing, no label collides that did not in English", not newly, str(newly)[:300])
    check("i18n checks (tr) ran without script errors", not errors, "; ".join(errors[:2]))
    pg.close()

    # ---------------------------------------------------------------- examples/audit.html: EN / TR, 5 archetypes x 3 treatments
    ctx = browser.new_context(viewport={"width": 1180, "height": 900})
    ap = ctx.new_page()
    aerr = []
    ap.on("pageerror", lambda e: aerr.append(str(e)))
    ap.add_init_script("window.__v = []; document.addEventListener('securitypolicyviolation', e => __v.push(e.violatedDirective));")
    ap.goto(base + "examples/audit.html")
    ap.wait_for_function("document.querySelectorAll('c2r-diagram').length === 30 && [...document.querySelectorAll('c2r-diagram')].every(d => d.ready)", timeout=15000)
    audit = ap.evaluate("""(() => {
        const text = (root) => { const out = []; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
          for (let n = w.nextNode(); n; n = w.nextNode()) if (n.data.trim() && !n.parentElement.closest('style, [hidden]')) out.push(n.data.trim());
          return out; };
        return [...document.querySelectorAll('figure')].map(f => ({ lang: f.lang,
          strings: [...f.querySelectorAll('c2r-diagram, c2r-diagram-controls')].flatMap(e => text(e.shadowRoot ?? e)) })); })()""")
    en_sources_all = {s_ for v in cat.values() for s_ in v} | {"Clear", "Pause animation", "Pick a field to read what it holds."}
    tr_leftover = sorted({t for f in audit if f["lang"] == "tr" for t in f["strings"]
                          if t in en_sources_all and t not in {v for d in tr_bundle["diagrams"].values() for v in d.values()}})
    check("examples/audit.html: 30 elements (5 archetypes x 3 treatments x EN/TR) under strict CSP, zero violations, zero errors",
          ap.evaluate("__v") == [] and not aerr, f"{ap.evaluate('__v')} {aerr[:1]}")
    check("…every Turkish figure is free of English sources; every English figure is untouched",
          not tr_leftover and all(f["strings"] for f in audit)
          and all(not ({t for t in f["strings"]} & ({v for d in tr_bundle["diagrams"].values() for k, v in d.items() if k != v} - en_sources_all))
                  for f in audit if f["lang"] == "en"),
          str(tr_leftover[:5]))
    ctx.close()

    # ---------------------------------------------------------------- lifecycle and memory
    pg, errors = page(browser, html='<div id="host"></div><div id="narrow" style="width:320px"></div>')
    cdp = pg.context.new_cdp_session(pg)
    def live_objects():
        cdp.send("HeapProfiler.collectGarbage")
        proto = cdp.send("Runtime.evaluate", {"expression": "C2R.C2RDiagramElement.prototype"})["result"]["objectId"]
        objs = cdp.send("Runtime.queryObjects", {"prototypeObjectId": proto})["objects"]["objectId"]
        n = cdp.send("Runtime.callFunctionOn", {"objectId": objs, "functionDeclaration": "function() { return this.length; }",
                                                "returnByValue": True})["result"]["value"]
        return n
    baseline = live_objects()
    pg.evaluate("""async () => { const host = document.getElementById('host');
        for (let round = 0; round < 5; round++) {
          for (let i = 0; i < 100; i++) { const d = document.createElement('c2r-diagram');
            d.setAttribute('diagram', ['eth','tcp','mem','net','xor'][i % 5]);
            d.setAttribute('treatment', ['static','interactive','animated'][i % 3]); host.append(d); }
          await new Promise(r => setTimeout(r, 50));
          host.replaceChildren();
        } }""")
    pg.wait_for_timeout(200)
    after = live_objects()
    check("500 mounts + unmounts: diagnostics().instances back to 0",
          pg.evaluate("C2R.C2RDiagramElement.diagnostics().instances") == 0)
    check("500 mounts + unmounts: no instance survives garbage collection", after <= baseline, f"{baseline} -> {after}")
    moved = pg.evaluate("""async () => {
        const d = document.createElement('c2r-diagram'); d.setAttribute('diagram', 'eth'); d.setAttribute('treatment', 'static');
        document.getElementById('host').append(d);
        await new Promise(r => setTimeout(r, 100));
        const before = d.shadowRoot.querySelector('.scroller').hasAttribute('data-overflow');
        document.getElementById('narrow').append(d);                  // disconnect + reconnect
        await new Promise(r => setTimeout(r, 150));
        return [before, d.shadowRoot.querySelector('.scroller').hasAttribute('data-overflow')]; }""")
    check("moved into a narrow container: observers re-attach and overflow is detected", moved == [False, True], str(moved))
    race = pg.evaluate("""async () => {
        const d = document.createElement('c2r-diagram'); d.setAttribute('treatment', 'static');
        d.setAttribute('diagram', 'eth'); document.getElementById('host').append(d);
        d.setAttribute('diagram', 'tcp'); d.setAttribute('diagram', 'xor');
        await new Promise(r => setTimeout(r, 150));
        return d.shadowRoot.querySelector('svg title')?.textContent; }""")
    check("rapid attribute changes: the last one wins", race == "A four-byte XOR cipher", str(race))
    back = pg.evaluate("""async () => {
        const d = document.createElement('c2r-diagram'); d.setAttribute('diagram', 'mem'); d.setAttribute('treatment', 'interactive');
        const host = document.getElementById('host'); host.append(d); d.remove();          // removed mid-load
        await new Promise(r => setTimeout(r, 100)); host.append(d);
        await new Promise(r => setTimeout(r, 100)); return d.ready; }""")
    check("removed while loading, rendered on reconnect", back is True)
    ids = pg.evaluate("""() => { const a = document.createElement('c2r-diagram'); a.setAttribute('diagram','eth'); a.setAttribute('treatment','interactive');
        const b = a.cloneNode(); document.getElementById('host').append(a, b);
        return new Promise(r => setTimeout(() => r([a, b].map(x => x.shadowRoot.querySelector('svg').getAttribute('aria-labelledby'))), 100)); }""")
    check("instance prefixes are unique without any registry", ids[0] != ids[1], str(ids))
    check("lifecycle checks ran without script errors", not errors, "; ".join(errors[:2]))
    pg.close()

    (HERE / "_net.html").write_text("""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>net</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body { margin: 0; padding: 16px; background: #13171B; color: #E6E8EE; font: 16px system-ui; }</style></head>
<body><main id="main"></main><div id="host"></div>
<script type="module">
  import * as C2R from './dist/esm/index.js';
  window.C2R = C2R;
  window.__events = [];
  for (const t of ['c2r-ready', 'c2r-error', 'c2r-warning', 'c2r-change'])
    document.addEventListener(t, (e) => __events.push({ type: t, id: e.target.id, detail: e.detail }));
  window.__booted = true;
</script></body></html>""", encoding="utf-8")

    def net_page(width=1180, scale=1, init=None, height=900):
        ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=scale)
        pg = ctx.new_page()
        errs, warns = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: warns.append(m.text) if m.type == "warning" else None)
        for script in (init or []):
            pg.add_init_script(script)
        pg.goto(base + "_net.html")
        pg.wait_for_function("window.__booted === true", timeout=10000)
        return ctx, pg, errs, warns
    def waited(pg, expr, timeout):
        """wait_for_function that reports instead of aborting the suite (a timeout is a FAIL below)."""
        try:
            pg.wait_for_function(expr, timeout=timeout)
            return True
        except Exception:
            return False
    mount = """([id, key, treatment, where]) => { const d = document.createElement('c2r-diagram'); d.id = id;
        d.setAttribute('diagram', key); d.setAttribute('treatment', treatment);
        document.getElementById(where || 'main').append(d); return true; }"""
    zero = {"instances": 0, "listeners": 0, "observers": 0, "frames": 0, "langWatchers": 0, "pendingLoads": 0, "langObserver": False}

    # ---------------------------------------------------------------- lazy chunks over http
    ctx = browser.new_context()
    lz = ctx.new_page()
    reqs = []
    lz.on("request", lambda r: reqs.append(r.url.split("/")[-1]) if ".js" in r.url else None)
    lz.goto(base + "examples/lazy.html")
    lz.wait_for_function("document.getElementById('hs')?.ready === true", timeout=5000)
    first = sorted(reqs)
    check("lazy: a page with one diagram fetches the core and only that diagram's chunk",
          any(r.startswith("tcp-") for r in first) and not any(re.match(r"(eth|mem|net|xor)-", r) for r in first), str(first))
    lz.evaluate("document.getElementById('hs').setAttribute('diagram', 'xor')")
    lz.wait_for_function("document.getElementById('hs')?.ready === true && document.getElementById('hs').diagram === 'xor'", timeout=5000)
    lz.wait_for_timeout(100)
    check("lazy: switching diagrams fetches the next chunk on demand",
          any(r.startswith("xor-") for r in reqs) and not any(re.match(r"(eth|mem|net)-", r) for r in reqs), str(sorted(reqs)))
    ctx.close()

    # ---------------------------------------------------------------- network failures: 5xx, retries, Retry, offline
    FAULTS.clear()
    FAULTS["lazy/arch/tcp-"] = {"fail": 2}
    ctx, pg, errs, _ = net_page()
    t0 = time.time()
    pg.evaluate(mount, ["n1", "tcp", "static"])
    waited(pg, "document.getElementById('n1').ready", 8000)
    hits = FAULTS["lazy/arch/tcp-"]["hits"]
    check("5xx twice, then OK: the element retries with fresh URLs and renders, no error shown",
          len(hits) == 3 and "?" not in hits[0] and hits[1].endswith("?c2r-retry=1") and hits[2].endswith("?c2r-retry=2")
          and not pg.evaluate("__events.some(e => e.type === 'c2r-error')"), str(hits))
    check("…after back-off (0 / 0.5 / 1.5 s), not a tight loop", 1.9 <= time.time() - t0 < 6, f"{time.time() - t0:.2f}s")
    ctx.close()

    FAULTS.clear()
    FAULTS["lazy/runtime-"] = {"fail": 99}
    ctx, pg, errs, _ = net_page()
    pg.evaluate(mount, ["n2", "eth", "interactive"])
    waited(pg, "!!document.getElementById('n2').shadowRoot.querySelector('.error')", 8000)
    err = pg.evaluate("""(() => { const d = document.getElementById('n2'), r = d.shadowRoot;
        const b = r.querySelector('.error button'), box = b?.getBoundingClientRect();
        return { ev: __events.filter(e => e.type === 'c2r-error').map(e => e.detail), ready: d.ready,
                 button: b ? [b.textContent, Math.round(box.width), Math.round(box.height)] : null,
                 diag: C2R.C2RDiagramElement.diagnostics() }; })()""")
    hits = FAULTS["lazy/runtime-"]["hits"]
    check("persistent 5xx: three attempts, then a load-failed error that is retryable",
          len(hits) == 3 and len(err["ev"]) == 1 and err["ev"][0]["reason"] == "load-failed" and err["ev"][0]["retryable"] is True
          and not err["ready"], f"{hits} {err['ev']}")
    check("…the error offers a Retry button (44 x 44, named from the message bundle)",
          err["button"] is not None and err["button"][0] == "Try again" and err["button"][1] >= 44 and err["button"][2] >= 44, str(err["button"]))
    check("…and holds nothing but its online listener, with no load in flight",
          err["diag"]["pendingLoads"] == 0 and err["diag"]["listeners"] == 1 and err["diag"]["frames"] == 0, str(err["diag"]))
    FAULTS["lazy/runtime-"]["fail"] = 0
    pg.evaluate("document.getElementById('n2').shadowRoot.querySelector('.error button')?.focus()")
    pg.keyboard.press("Enter")
    waited(pg, "document.getElementById('n2').ready", 8000)
    after = pg.evaluate("""(() => { const d = document.getElementById('n2');
        return { focusInside: document.activeElement === d && !!d.shadowRoot.activeElement,
                 frameFocused: d.shadowRoot.activeElement?.classList.contains('frame') ?? false,
                 svg: !!d.shadowRoot.querySelector('svg.c2r-svg') }; })()""")
    check("Retry (keyboard) reaches the network with a URL never tried before, and the diagram renders",
          hits[-1].endswith("?c2r-retry=3") and after["svg"], f"{hits} {after}")
    check("…and keyboard focus stays in the diagram instead of falling to <body>",
          after["focusInside"] and after["frameFocused"], str(after))
    check("network-failure scenarios raise no script errors", not errs, "; ".join(errs[:2]))
    ctx.close()

    FAULTS.clear()
    FAULTS["lazy/"] = {}
    ctx, pg, errs, _ = net_page()
    ctx.set_offline(True)
    t0 = time.time()
    pg.evaluate(mount, ["n3", "net", "animated"])
    waited(pg, "!!document.getElementById('n3').shadowRoot.querySelector('.error')", 8000)
    elapsed = time.time() - t0
    check("offline: fails at once (no pointless back-off) and shows Retry",
          elapsed < 1.2 and pg.evaluate("!!document.getElementById('n3').shadowRoot.querySelector('.error button')"), f"{elapsed:.2f}s")
    ctx.set_offline(False)
    waited(pg, "document.getElementById('n3').ready", 8000)
    check("…and retries by itself when the browser comes back online",
          pg.evaluate("document.getElementById('n3').motionMode") in ("css", "rest")
          and pg.evaluate("__events.filter(e => e.id === 'n3').map(e => e.type).join()") == "c2r-error,c2r-ready")
    ctx.close()

    # ---------------------------------------------------------------- races: removed while chunks are in flight
    FAULTS.clear()
    FAULTS["lazy/arch/mem-"] = {"delay": 1.2}
    ctx, pg, errs, _ = net_page()
    pg.evaluate("""() => { const d = document.createElement('c2r-diagram'); d.id = 'r1';
        d.setAttribute('diagram', 'mem'); d.setAttribute('treatment', 'interactive');
        document.getElementById('main').append(d);
        window.__r1 = d; window.__muts = [];
        setTimeout(() => {
          new MutationObserver((m) => __muts.push(...m.map(x => x.type))).observe(d.shadowRoot, { subtree: true, childList: true, attributes: true, characterData: true });
          new MutationObserver((m) => __muts.push(...m.map(x => 'host:' + x.attributeName))).observe(d, { attributes: true });
          d.remove(); }, 150); }""")
    pg.wait_for_timeout(2200)                                       # the chunk has long arrived
    race = pg.evaluate("""(() => ({ muts: __muts, events: __events.filter(e => e.id === 'r1').length, ready: __r1.ready,
        placeholder: !!__r1.shadowRoot.querySelector('.ph'), diag: C2R.C2RDiagramElement.diagnostics() }))()""")
    check("removed mid-load: the late chunk mutates nothing (shadow tree or host) and dispatches nothing",
          race["muts"] == [] and race["events"] == 0 and race["ready"] is False and race["placeholder"], str(race))
    check("…and leaves nothing behind (diagnostics all zero)", race["diag"] == zero, str(race["diag"]))
    pg.evaluate("document.getElementById('main').append(__r1)")
    waited(pg, "__r1.ready", 5000)
    check("…and renders from the cached chunk when reattached", pg.evaluate("!!__r1.shadowRoot.querySelector('svg.c2r-svg')"))
    ctx.close()

    FAULTS.clear()
    FAULTS["lazy/arch/net-"] = {"delay": 3.0}
    ctx, pg, errs, _ = net_page()
    cdp = pg.context.new_cdp_session(pg)
    def survivors(cls="C2RDiagramElement"):
        cdp.send("HeapProfiler.collectGarbage")
        proto = cdp.send("Runtime.evaluate", {"expression": f"C2R.{cls}.prototype"})["result"]["objectId"]
        objs = cdp.send("Runtime.queryObjects", {"prototypeObjectId": proto})["objects"]["objectId"]
        n = cdp.send("Runtime.callFunctionOn", {"objectId": objs, "functionDeclaration": "function() { return this.length; }",
                                                "returnByValue": True})["result"]["value"]
        cdp.send("Runtime.releaseObject", {"objectId": objs})         # the query result must not retain them
        return n
    base_n = survivors()
    pg.evaluate("""async () => { const host = document.getElementById('host');
        for (let i = 0; i < 200; i++) {
          const d = document.createElement('c2r-diagram');
          d.setAttribute('diagram', 'net'); d.setAttribute('treatment', ['static', 'interactive', 'animated'][i % 3]);
          host.append(d);
          if (i % 4 === 0) d.setAttribute('diagram', 'net');          // attribute churn
          if (i % 2) await new Promise(r => setTimeout(r, Math.random() * 8));
          d.remove();
          if (i % 5 === 0) { host.append(d); d.remove(); }             // reattach and remove again
        } }""")
    pg.wait_for_timeout(300)
    pending = pg.evaluate("C2R.C2RDiagramElement.diagnostics()")
    mid = survivors()
    check("200 rapid mount/unmount cycles while the chunk is still in flight: no instance is retained by the pending load",
          pending["pendingLoads"] >= 1 and mid <= base_n, f"pending={pending['pendingLoads']} survivors {base_n} -> {mid}")
    pg.wait_for_timeout(3200)
    end = pg.evaluate("({ d: C2R.C2RDiagramElement.diagnostics(), ev: __events.length })")
    check("…and when it lands: no events, no errors, diagnostics all zero, still nothing retained",
          end["ev"] == 0 and not errs and end["d"] == zero and survivors() <= base_n, f"{end} {errs[:1]}")
    ctx.close()

    # ---------------------------------------------------------------- reactive lang (MutationObserver on <html> and ancestors)
    FAULTS.clear()
    ctx, pg, errs, _ = net_page()
    pg.evaluate("""() => {
        C2R.defineMessages('tr', { clear: 'Temizle', pause: 'Animasyonu duraklat', idle: 'Bir alan seçin.', fieldsLabel: '{name} alanları',
          scrollRegion: '{name} (yana kayar)', unknownDiagram: '“{key}” adlı bir diyagram yok.', retry: 'Tekrar dene' });
        C2R.defineMessages('de', { clear: 'Leeren', pause: 'Animation anhalten', idle: 'Wählen Sie ein Feld.', fieldsLabel: '{name}: Felder',
          unknownDiagram: 'Kein Diagramm „{key}“.' });
        const main = document.getElementById('main');
        main.innerHTML = `<section id="sec"><c2r-diagram-controls for="L1"></c2r-diagram-controls>
          <c2r-diagram id="L1" diagram="eth" treatment="interactive" controls="inline"></c2r-diagram>
          <c2r-diagram id="L2" diagram="tcp" treatment="animated"></c2r-diagram>
          <c2r-diagram id="L3" diagram="nope" treatment="static"></c2r-diagram></section>
          <div lang="en" id="pinned"><c2r-diagram id="L4" diagram="xor" treatment="interactive" controls="inline"></c2r-diagram></div>`; }""")
    waited(pg, "['L1','L2','L4'].every(id => document.getElementById(id).ready)", 8000)
    read = """() => { const q = (id, sel) => document.getElementById(id).shadowRoot.querySelector(sel);
        const txt = (el) => el ? [...el.childNodes].map(n => n.nodeName === 'SLOT' ? n.textContent : n.textContent).join('').trim() : null;
        return { clear: txt(q('L1', '.fieldbar .btn:last-child')), idle: txt(q('L1', '.card-idle')),
                 bar: q('L1', '.fieldbar').getAttribute('aria-label'), pause: txt(q('L2', '.tools .btn')),
                 error: q('L3', '.error')?.textContent, pinned: txt(q('L4', '.fieldbar .btn:last-child')),
                 page: document.querySelector('c2r-diagram-controls .c2r-clear')?.textContent }; }"""
    en = pg.evaluate(read)
    pg.evaluate("document.documentElement.lang = 'tr'")
    tr = pg.evaluate("new Promise(r => queueMicrotask(() => setTimeout(r, 0)))") or pg.evaluate(read)
    check('<html lang> switched en -> tr (SPA route change): every label, the error and the page controls re-render at once',
          en["clear"] == "Clear" and tr["clear"] == "Temizle" and tr["idle"] == "Bir alan seçin." and tr["bar"].endswith("alanları")
          and tr["pause"] == "Animasyonu duraklat" and "adlı bir diyagram yok" in (tr["error"] or "") and tr["page"] == "Temizle",
          f"{en} -> {tr}")
    check("…but a subtree with its own lang keeps it", tr["pinned"] == "Clear", tr["pinned"])
    pg.evaluate("document.getElementById('sec').setAttribute('lang', 'de')")
    de = pg.evaluate("new Promise(r => setTimeout(r, 0))") or pg.evaluate(read)
    check("an ancestor's lang (tr -> de) re-renders the diagrams and controls inside it",
          de["clear"] == "Leeren" and de["pause"] == "Animation anhalten" and "Kein Diagramm" in (de["error"] or "") and de["page"] == "Leeren"
          and de["pinned"] == "Clear", str(de))
    pg.evaluate("document.getElementById('L1').setAttribute('lang', 'tr')")
    own = pg.evaluate(read)
    check("the element's own lang wins over its ancestors", own["clear"] == "Temizle" and own["pause"] == "Animation anhalten", str(own))
    pg.evaluate("document.getElementById('pinned').append(document.getElementById('L2'))")
    moved = pg.evaluate(read)
    check("moved into another language's subtree: relabelled on reconnect", moved["pause"] == "Pause animation", str(moved))
    pg.evaluate("document.getElementById('sec').removeAttribute('lang'); document.documentElement.lang = 'de-AT'")
    region = pg.evaluate("new Promise(r => setTimeout(r, 0))") or pg.evaluate(read)
    check("a regional tag falls back to its base bundle (de-AT -> de)", region["page"] == "Leeren" and region["idle"] == "Bir alan seçin.", str(region))
    watched = pg.evaluate("C2R.C2RDiagramElement.diagnostics()")
    pg.evaluate("document.getElementById('main').replaceChildren()")
    gone = pg.evaluate("C2R.C2RDiagramElement.diagnostics()")
    check("one shared lang observer while elements are on the page; disconnected when the last one leaves",
          watched["langObserver"] is True and watched["langWatchers"] == 5 and gone["langObserver"] is False and gone == zero,
          f"{watched} -> {gone}")
    check("lang checks ran without script errors", not errs, "; ".join(errs[:2]))
    ctx.close()

    # ---------------------------------------------------------------- deterministic teardown, verified independently
    INSTRUMENT = """(() => {
      const live = window.__live = { frames: new Set(), requested: 0, observers: new Set(), mqls: [] };
      const rAF = window.requestAnimationFrame.bind(window), cAF = window.cancelAnimationFrame.bind(window);
      window.requestAnimationFrame = (cb) => { live.requested++; const id = rAF((t) => { live.frames.delete(id); cb(t); }); live.frames.add(id); return id; };
      window.cancelAnimationFrame = (id) => { live.frames.delete(id); cAF(id); };
      for (const C of ['ResizeObserver', 'IntersectionObserver', 'MutationObserver']) {
        const P = window[C].prototype, observe = P.observe, disconnect = P.disconnect;
        P.observe = function (...a) { live.observers.add(this); return observe.apply(this, a); };
        P.disconnect = function () { live.observers.delete(this); return disconnect.call(this); };
      }
      const mm = window.matchMedia.bind(window);
      window.matchMedia = (q) => { const m = mm(q); live.mqls.push(m); return m; };
    })();"""
    NO_PROPERTY = "Object.defineProperty(CSS, 'registerProperty', { value: undefined, configurable: true });"
    for mode, init in (("css", [INSTRUMENT]), ("raf", [INSTRUMENT, NO_PROPERTY])):
        FAULTS.clear()
        ctx, pg, errs, _ = net_page(init=init)
        cdp = pg.context.new_cdp_session(pg)
        def listeners():
            out = {}
            for name, expr in (("document", "document"), ("window", "window")):
                oid = cdp.send("Runtime.evaluate", {"expression": expr})["result"]["objectId"]
                out[name] = len(cdp.send("DOMDebugger.getEventListeners", {"objectId": oid})["listeners"])
            n = pg.evaluate("__live.mqls.length")
            out["media"] = 0
            for i in range(n):
                oid = cdp.send("Runtime.evaluate", {"expression": f"__live.mqls[{i}]"})["result"]["objectId"]
                out["media"] += len(cdp.send("DOMDebugger.getEventListeners", {"objectId": oid})["listeners"])
            return out
        def survivors(cls):
            cdp.send("HeapProfiler.collectGarbage")
            proto = cdp.send("Runtime.evaluate", {"expression": f"C2R.{cls}.prototype"})["result"]["objectId"]
            objs = cdp.send("Runtime.queryObjects", {"prototypeObjectId": proto})["objects"]["objectId"]
            n = cdp.send("Runtime.callFunctionOn", {"objectId": objs, "functionDeclaration": "function() { return this.length; }",
                                                    "returnByValue": True})["result"]["value"]
            cdp.send("Runtime.releaseObject", {"objectId": objs})
            return n
        live_js = "({ frames: __live.frames.size, observers: __live.observers.size, requested: __live.requested })"
        base_l, base_live = listeners(), pg.evaluate(live_js)
        base_heap = (survivors("C2RDiagramElement"), survivors("C2RControlElement"))
        cycle = """async (round) => { const host = document.getElementById('host');
            for (const k of ['eth', 'tcp', 'mem', 'net', 'xor']) {
              const c = document.createElement('c2r-diagram-controls'); c.setAttribute('for', 'cy-' + k); host.append(c);
              for (const t of ['static', 'interactive', 'animated']) {
                const d = document.createElement('c2r-diagram'); d.id = t === 'interactive' ? 'cy-' + k : '';
                d.setAttribute('diagram', k); d.setAttribute('treatment', t); host.append(d);
              } }
            await new Promise((r) => { const wait = () => [...host.querySelectorAll('c2r-diagram')].every(d => d.ready) ? r() : setTimeout(wait, 20); wait(); });
            host.querySelector('c2r-diagram[treatment="animated"]').scrollIntoView();
            await new Promise(r => setTimeout(r, 120));
            const during = C2R.C2RDiagramElement.diagnostics();
            for (let i = 0; i < 3; i++) { const els = [...host.children]; host.replaceChildren(); host.append(...els); }   // moves
            await new Promise(r => setTimeout(r, 30));
            const moved = C2R.C2RDiagramElement.diagnostics();
            host.replaceChildren();
            return { during, moved, after: C2R.C2RDiagramElement.diagnostics(), frames: __live.frames.size, observers: __live.observers.size }; }"""
        rounds = [pg.evaluate(cycle, i) for i in range(26)]
        mid_l = None
        pg.evaluate(cycle.replace("host.replaceChildren();\n            return", "return"), 0)   # one more, kept on the page
        mid_l = listeners()
        pg.evaluate("document.getElementById('host').replaceChildren()")
        pg.wait_for_timeout(300)
        end_l, end_live = listeners(), pg.evaluate(live_js)
        pg.wait_for_timeout(400)
        idle_live = pg.evaluate(live_js)
        heap = (survivors("C2RDiagramElement"), survivors("C2RControlElement"))
        d0 = rounds[0]["during"]
        check(f"[{mode}] 26 attach/detach cycles of 15 diagrams + 5 controls (520 element mounts): every cycle ends with diagnostics all zero",
              all(r["after"] == zero for r in rounds) and d0["instances"] == 15 and d0["listeners"] > 0 and d0["observers"] > 0
              and (d0["frames"] > 0) == (mode == "raf"), f"during={d0} after={[r['after'] for r in rounds if r['after'] != zero][:1]}")
        check(f"[{mode}] moving elements (disconnect + reconnect) never duplicates a listener or observer",
              all(r["moved"] | {"frames": 0} == r["during"] | {"frames": 0} for r in rounds), f"{rounds[0]['during']} vs {rounds[0]['moved']}")
        check(f"[{mode}] independent count (CDP getEventListeners): document, window and media-query listeners back to baseline",
              end_l == base_l and (mid_l["document"] > base_l["document"]) and mid_l["media"] > base_l["media"], f"{base_l} / {mid_l} / {end_l}")
        check(f"[{mode}] independent count (wrapped rAF and observers): no frame pending, no observer connected, no frame requested after teardown",
              end_live["frames"] == base_live["frames"] == 0 and end_live["observers"] == base_live["observers"]
              and idle_live["requested"] == end_live["requested"],
              f"{base_live} / {end_live} / {idle_live}")
        check(f"[{mode}] heap: no diagram or controls instance survives garbage collection",
              heap[0] <= base_heap[0] and heap[1] <= base_heap[1], f"{base_heap} -> {heap}")
        check(f"[{mode}] teardown cycles ran without script errors", not errs, "; ".join(errs[:2]))
        ctx.close()

    # ---------------------------------------------------------------- registration: collisions never throw
    try:
        FOREIGN = "customElements.define('c2r-diagram', class extends HTMLElement { connectedCallback() { this.textContent = 'foreign'; } });"
        ctx, pg, errs, warns = net_page(init=[FOREIGN])
        r = pg.evaluate("""async () => {
            const out = {};
            out.foreign = customElements.get('c2r-diagram') !== C2R.C2RDiagramElement;
            out.again = C2R.define();
            out.invalid = C2R.define({ diagram: 'nodash', controls: 'Upper-Case' });
            out.custom = C2R.define({ diagram: 'lesson-diagram', controls: 'lesson-controls' });
            out.reuse = C2R.define({ diagram: 'other-diagram' }).status.diagram;
            out.sub = customElements.get('other-diagram').prototype instanceof C2R.C2RDiagramElement;
            const copy = await import('./dist/esm/core.js?copy=2');         // a second copy of the package on one page
            out.copyIsOther = copy.C2RDiagramElement !== C2R.C2RDiagramElement;
            out.copy = copy.define({ diagram: 'lesson-diagram', controls: 'lesson-controls' });
            const d = document.createElement('lesson-diagram'); d.setAttribute('diagram', 'tcp'); d.setAttribute('treatment', 'static');
            document.getElementById('main').append(d);
            await new Promise(r => setTimeout(r, 400));
            out.rendered = d.ready && d instanceof C2R.C2RDiagramElement;
            return out; }""")
        check("a foreign <c2r-diagram> registered first: define() reports 'conflict' and warns, nothing throws",
              r["foreign"] and r["again"]["status"]["diagram"] == "conflict" and any("<c2r-diagram> not registered: conflict" in w for w in warns)
              and not errs, f"{r['again']} {warns[:2]} {errs[:1]}")
        check("invalid tag names: 'invalid', no exception",
              r["invalid"]["status"] == {"diagram": "invalid", "controls": "invalid"}, str(r["invalid"]))
        check("custom names still work alongside the conflict; one class backing a second name is subclassed",
              r["custom"]["status"] == {"diagram": "defined", "controls": "defined"} and r["reuse"] == "defined" and r["sub"] and r["rendered"], str(r))
        check("a second copy of the package: 'other-version' for both tags, with a warning, no exception",
              r["copyIsOther"] and r["copy"]["status"] == {"diagram": "other-version", "controls": "other-version"}
              and any("other-version" in w for w in warns), f"{r['copy']}")
        ctx.close()
    except Exception as e:          # a throwing define() must be a FAIL, not a crash
        check("registration never throws", False, str(e)[:200])

    # ---------------------------------------------------------------- touch targets in screen space (WCAG 2.5.5 AAA / 2.5.8 AA)
    measure = """async (cond) => {
        const main = document.getElementById('main'); main.replaceChildren(); __events.length = 0;
        const wrap = document.createElement('div');
        if (cond === 'container-280') wrap.style.width = '280px';
        if (cond === 'transform-0.5') wrap.style.cssText = 'transform: scale(0.5); transform-origin: 0 0; width: 200%';
        if (cond === 'zoom-0.5') wrap.style.zoom = '0.5';
        main.append(wrap);
        const make = (k, t) => { const d = document.createElement('c2r-diagram'); d.setAttribute('diagram', k); d.setAttribute('treatment', t);
          if (cond === 'min-scale-0.5') d.style.setProperty('--min-scale', '0.5'); wrap.append(d); return d; };
        const els = ['eth', 'tcp', 'mem', 'net', 'xor'].map(k => make(k, 'interactive'));
        const control = make('eth', 'static');                  // negative control: static drawings may shrink
        await new Promise((r) => { const wait = () => [...els, control].every(d => d.ready) ? r() : setTimeout(wait, 20); wait(); });
        await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
        let worstAAA = Infinity, worstAA = Infinity; const fails = [];
        for (const d of els) for (const n of d.shadowRoot.querySelectorAll('.c2r-node')) {
          const rects = [...n.querySelectorAll('.c2r-hit')].map(h => h.getBoundingClientRect());
          const best = Math.max(...rects.map(r => Math.min(r.width, r.height)));
          const least = Math.min(...rects.map(r => Math.min(r.width, r.height)));
          worstAAA = Math.min(worstAAA, best); worstAA = Math.min(worstAA, least);
          if (best < 44 - 0.01 || least < 24 - 0.01) fails.push(d.diagram + ':' + n.dataset.key + ' ' + best.toFixed(1));
        }
        const cs = control.shadowRoot.querySelector('svg');
        return { worstAAA, worstAA, fails, nodes: els.reduce((n, d) => n + d.shadowRoot.querySelectorAll('.c2r-node').length, 0),
                 warnings: __events.filter(e => e.type === 'c2r-warning').map(e => +e.detail.scale.toFixed(3)),
                 undersized: els.filter(d => d.shadowRoot.querySelector('.stage').hasAttribute('data-undersized')).length,
                 staticScale: cs.getBoundingClientRect().width / cs.viewBox.baseVal.width,
                 pageOverflow: document.documentElement.scrollWidth > innerWidth + 1 };
      }"""
    conds = ["default", "container-280", "min-scale-0.5", "transform-0.5", "zoom-0.5"]
    matrix = [(w, dpr) for w in (320, 375, 414, 768, 1024, 1440) for dpr in (1, 2)] + [(375, 3), (414, 3)]
    rows, bad = [], []
    for w, dpr in matrix:
        ctx, pg, errs, warns = net_page(width=w, scale=dpr, height=800)
        for cond in conds:
            m = pg.evaluate(measure, cond)
            rows.append((w, dpr, cond, m))
            shrunk = cond in ("transform-0.5", "zoom-0.5")
            ok = (not m["fails"] and m["nodes"] == 21 and m["worstAAA"] >= 43.99 and m["worstAA"] >= 23.99
                  and (m["undersized"] == 5 and len(m["warnings"]) == 5 and all(0.49 <= x <= 0.51 for x in m["warnings"])
                       if shrunk else m["undersized"] == 0 and not m["warnings"]))
            if not ok:
                bad.append(f"{w}px@{dpr}x {cond}: {m}")
        if errs:
            bad.append(f"{w}px@{dpr}x errors: {errs[:1]}")
        ctx.close()
    check(f"screen-space targets, {len(matrix)} viewport x DPR combinations x {len(conds)} layouts ({len(rows) * 21} field checks): "
          "every field's own hit area >= 44 x 44 CSS px, every hit area >= 24 x 24", not bad, "; ".join(bad[:3]))
    worst = min(m["worstAAA"] for *_, m in rows)
    check(f"…the smallest best-target anywhere is {worst:.2f} px", worst >= 43.99)
    ms = [m for w, dpr, c, m in rows if c == "min-scale-0.5" and w <= 414]
    check("…negative control: --min-scale 0.5 really shrinks static drawings on narrow screens, but never interactive targets",
          ms and all(m["staticScale"] < 0.99 and not m["fails"] for m in ms), str([round(m["staticScale"], 2) for m in ms]))
    tf = [m for w, dpr, c, m in rows if c in ("transform-0.5", "zoom-0.5")]
    check("…an ancestor transform or zoom (x0.5) is detected (c2r-warning, data-undersized) and compensated back to >= 44 px",
          tf and all(m["undersized"] == 5 and not m["fails"] for m in tf), str([(m["warnings"], m["worstAAA"]) for m in tf][:2]))
    check("…and no layout scrolls the page sideways (drawings scroll inside themselves)",
          all(not m["pageOverflow"] for w, dpr, c, m in rows if c != "transform-0.5"),
          str([(w, dpr, c) for w, dpr, c, m in rows if m["pageOverflow"]][:4]))
    (HERE / "_targets.json").write_text(json.dumps([{"width": w, "dpr": d, "layout": c, **m} for w, d, c, m in rows], indent=1))

    srv.shutdown()
    (HERE / "_net.html").unlink(missing_ok=True)
    browser.close()

(HERE / "_test.html").unlink(missing_ok=True)
print(f"\n{fails} failing")
sys.exit(fails)

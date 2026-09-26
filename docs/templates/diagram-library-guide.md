# Crook2Root Diagram Library

**Locked 2026-09-25.** Companion to the [Style Bible](Crook2Root%20Style%20Bible.md). The Style Bible governs how every visual **looks** (Rule 0: nothing artificial; one accent; real, verifiable data). This guide governs how a diagram **behaves**: which treatment it uses, which archetype it draws, and the implementation rules every diagram must meet.

- **Reference implementation:** [`diagram-reference/`](diagram-reference/). Archetype **A** (an Ethernet II frame carrying an ARP request) is built in all three treatments by [`build_2.py`](diagram-reference/build_2.py) and is the locked engineering standard. Archetypes **B–E** are built by [`archetypes.py`](diagram-reference/archetypes.py), which reuses A's helpers and verified CSS so every archetype behaves identically. Running `python3 build_2.py` renders all five archetypes, three treatments each, side by side with host-page controls into [`compare.html`](diagram-reference/compare.html).
- **Enforcement:** [`../scripts/svg-lint.py`](../scripts/svg-lint.py) detects each file's treatment and checks the rules below.
- **On the website:** diagrams ship as the [`<c2r-diagram>`](diagram-component/) custom element (section V). The self-contained SVG files remain the format for the notes repo, where a diagram must survive being loaded as an `<img>`.

---

## I. Treatments: a strict separation of concerns

Every diagram is exactly one treatment. The linter rejects a file that is both interactive and animated.

| | **Static** | **Interactive** | **CSS-animated** |
|---|---|---|---|
| Purpose | Baseline reference for quick inline use | User-driven inspector | Autonomous ambient loop |
| Driven by | nothing | hover, click, keyboard Tab, or the page's `data-active` | its own infinite timeline |
| Motion | none | state changes on input only | `@keyframes … infinite` |
| Controls in the SVG | none | the fields themselves | **none**: no play, pause or step buttons |
| Page hooks | none | `data-active="<field>"` (and `data-step` for step engines) | `data-paused` |
| Root `role` | `img` | `group` | `img` |

### Static
Pure baseline: zero interaction, zero animation. Use it when the picture alone teaches the point, and wherever a diagram must survive being loaded as an `<img>` (Obsidian, GitHub, print).

### Interactive
Nothing moves until the reader acts. The default view is clean: the structure, names and values only. Detail lives in a **detail card** (`.detail-card`) that opens beneath the diagram with a `.notch` pointing at the element it describes. A card opens on:

- **hover**,
- **keyboard focus** (Tab), or **click**, which focuses the field and so pins its card,
- the page setting **`data-active="<field>"`** on the `<svg>`, for its own buttons or lesson steps.

All step-by-step control belongs to this treatment.

### CSS-animated
An autonomous, continuous, infinite loop. It asks nothing of the reader and carries no controls.

- **Hover freezes the frame** so a reader can stop and read:
  `svg:hover .anim { animation-play-state: paused; }`
- **The page pauses it** by setting `data-paused` on the `<svg>`. The lesson page's global "Pause motion" toggle does this for every diagram at once. This is what satisfies **WCAG 2.2.2 Pause, Stop, Hide**: hover alone does not, because keyboard and touch users cannot hover.
- **Reduced motion** shows the complete resting frame, still (see III.4).

---

## II. The five archetypes

The archetype is the *shape* of the subject. The static treatment of each is its clean reference drawing; the interactive and animated treatments follow these house patterns.

| | Archetype | Examples | Interactive | Animated |
|---|---|---|---|---|
| **A** | **Structure & buffer format** | Ethernet, IP headers, ELF/PE headers, structs | **Field grid + bottom detail drawer.** Hover or focus a field; its card parses the value into key–value rows. | **Stack elevation.** The buffer climbs the OSI/TCP-IP layers, headers stripping as it rises. |
| **B** | **Sequence & protocol flow** | TCP handshake, TLS, OAuth, Kerberos | **Swimlane sequence inspector.** Hover or focus a message arrow; the state change it causes lights on both the client and server lanes. | **Token stream.** Packets pulse between lanes, states advancing (SYN → SYN-ACK → ESTABLISHED). |
| **C** | **Memory & execution state** | Stack frames, buffer overflow, shellcode, ROP | **Memory layout inspector.** Hover an address or a register (`EIP`, `RBP`); the buffer it points at and its dereferenced value light up. | **Overwrite loop.** Allocation, a sequential byte overflow, then control of the saved pointer, cycling. |
| **D** | **Topology & attack graph** | Subnetting, lateral movement, AD forests, pivoting | **Node graph inspector.** Hover a host; its open ports, compromise state and pivot routes are revealed. | **Pulse propagation.** Vector pulses route, filter at a firewall, or spread laterally. |
| **E** | **Cryptographic & bitwise** | XOR, AES S-box, Diffie–Hellman, hashes | **Transformation matrix.** Hover a byte block; the XOR, S-box substitution or modular step behind it is shown. | **Pipeline conveyor.** Plaintext blocks feed transformation boxes and emerge as ciphertext. |

The accent is set by the lesson's **territory**, not the archetype: foundations `#E8B04C`, offensive `#F96040`, deep `#9B8CFF`. Archetype C diagrams usually sit in offensive territory, for example. New archetypes are added here before they are drawn.

### The reference instances

Each archetype's house pattern is fixed by a real, generator-computed instance in `build_2.py` (A) or `archetypes.py` (B–E). Copy these when drawing a new diagram of the same shape.

| | Slug prefix | Real instance | Interactive mechanism | Animated loop (motion parts) | Accent |
|---|---|---|---|---|---|
| **A** | `eth-` | Ethernet II frame carrying an ARP who-has (FCS asserted against the CRC residue `0x2144DF1C`) | field grid → bottom detail card parsing the value into key–value rows | header strip up the stack (`mv-lead` / `mv-body` / `mv-fcs`) | amber |
| **B** | `tcp-` | TCP handshake, client `10.0.0.1` ↔ server `10.0.0.9:80`, real seq/ack/flags | hover a message arrow → the state change it causes lights on both lanes (`.st-<side>-<idx>`) | token pulses between lanes as states advance (one token per message) | amber |
| **C** | `mem-` | 64-byte `buf` under saved `RBP` and return address `0x40117d` at real stack addresses | hover an address/register → its cell and dereferenced value light | `buf` fills (`fill-buf` scaleY), overruns RBP, return address → `0x41414141` | red |
| **D** | `net-` | attacker `10.10.14.5` → dual-homed pivot `10.10.14.20 / 172.16.5.10` → target `172.16.5.50` (445/3389) | hover a host → its ports, compromise state and reachable routes light | two route tokens (foothold, then pivot→target) + one dropped-at-firewall token | red |
| **E** | `xor-` | 4-byte XOR: `"root"` ⊕ `"C2R!"` = `0x31 5d 3d 55` (self-inverse asserted) | hover a byte column → the bitwise XOR of that column, plaintext/key/result in binary | a sweep bar performs the XOR column by column; the ciphertext row emerges (`mv-scan`) | violet |

Every one keeps the same scaffold: a bottom detail card with a `.notch` for interactive (`drawer_css` + `card`), and a status bar of numbered pips with a one-line summary resting frame for animated (`pips_bar` + `phase_keyframes`). The interactive drawer highlights every node kind through one grouped `.hl` selector — the general form of A's `:is(.cell, .ghost)` — so a field, a lifeline state, a memory slot, a host box and a byte column all light the same way.

---

## III. Mandatory implementation rules

These apply to every diagram. Each one is shown working in `build_2.py`.

### 1. Highlight every kind of field
Fields drawn as outlined cells (`.cell`) and fields drawn as dashed on-the-wire ghosts (`.ghost`, such as the preamble and SFD) must highlight the same way. Target both with one grouped selector, never `.cell` alone:

```css
.field:hover :is(.cell, .ghost),
svg:not(:has(.field:hover)) .field:focus :is(.cell, .ghost),
svg[data-active="<field>"] #<slug>-field-<field> :is(.cell, .ghost) {
  stroke: var(--c2r-accent);
}
```

A hovered field wins over a focused one, so two cards never open at once.

### 2. Phase keyframes, not one keyframe per element
Do not write a separate `@keyframes` block for every element. Build one timeline and express it as:

- **one motion keyframe per moving part** (parts travel different paths), and
- a small set of **shared phase keyframes**, applied by class to every element that belongs to a phase. For example, `phase-2-fade` drives the phase-2 status line *and* the phase-2 active pip.

`build_2.py`'s animated asset uses 8 keyframes in total: 3 motion paths (`mv-lead`, `mv-body`, `mv-fcs`) and 5 phase keyframes (`phase-1-fade`, `phase-2-fade`, `phase-3-fade`, `phase-2-hold`, `phase-2-mark`). Animations are applied by class, so the hover pause needs no `!important`.

### 3. Host controls cover every field
When a page drives an interactive diagram through `data-active`, it offers a control for **every** field the SVG contains, including the on-the-wire fields (preamble, SFD). `compare.html` is the reference.

### 4. The resting frame never shows an orphaned mark
The resting frame is what reduced-motion users, print and static renderers see. Every mark in the scene must belong visibly to the step it describes:

- each mark carries its **phase number** in the same form as the status-bar pips (②CRC ok, ②stripped, ③60 bytes delivered);
- in the resting frame, **all pips read complete**, and the status bar shows a **one-line summary of every phase** instead of a single step's text;
- while the loop runs, the summary steps aside for the live status, and each mark appears only once its phase has happened.

### 5. Readable when faded — text never fades (revised for AAA)
Every label must reach **7:1** against what is actually painted behind it (WCAG 1.4.6, AAA), in every frame a reader can stop on.

- **Never fade below `opacity: 0.35`.** `0` (hidden) is allowed; anything between 0 and 0.35 fails the linter.
- **Fade shapes, not text.** A stripped part recedes by fading its fills and strokes; its label keeps full colour. The old 0.55 group fade left labels at 5.2:1: AA, not AAA.
- **Do not dim the inactive.** The old interactive rule dimmed every other field to 0.55, which took muted labels to **2.9:1**, below even AA. Mark the active field instead: accent stroke, accent label.
- **Text on a tint or wash** (header cells, the XOR output row, the overflow fill) uses `--c2r-text` or `--c2r-text-soft`, never muted. A wash is drawn *under* the labels it covers, never over them.
- **Text tokens:** muted text uses `--c2r-muted-strong` (`#A7AEB9`, 7.3:1 on surface). Accent-coloured text, or text on an accent fill, uses `--c2r-accent-text`: amber passes as is; red becomes `#FF9075` and violet `#AEA2FF`. Brand accents stay on strokes and fills.
- The component's test measures this on rendered pixels: resting frame, three mid-loop frames, with a selection in every interactive diagram.

### 6. Tokens only
Every colour and font consumes a `--c2r-*` variable, written `var(--c2r-token, #fallback)` with a fallback taken from [`c2r-tokens.css`](c2r-tokens.css). Ground `#13171B`, surface `#1B2026`, line `#2F3440`; accents `#E8B04C` / `#F96040` / `#9B8CFF`. No colour as a presentation attribute, and no raw hex in CSS.

### 7. Also required
- **Real data from a generator.** Every value drawn is computed by the asset's `.py` from a real instance and checked with assertions (the reference asserts the FCS against the Ethernet CRC residue).
- **Namespaced ids.** Every `id` starts with the asset slug (`eth-int-field-arp`), because a lesson page inlines many diagrams into one document.
- **Accessibility.** Static and animated roots are `role="img"` with `aria-labelledby` to a `<title>` and a `<desc>` stating every fact drawn. Interactive roots are `role="group"`; every field has `tabindex="0"`, an `aria-label`, an `aria-describedby` pointing at its detail card, and a visible `:focus` style.
- **Self-contained.** No `<script>`, `<image>`, `<foreignObject>`, blur or external reference. Interaction and motion are CSS only.

---

## IV. Files and linting

```
assets/<domain>/<slug>.py            generator: computes the data, writes the SVGs
assets/<domain>/<slug>.svg           the chosen treatment
assets/<domain>/<slug>.narrow.svg    stacked variant when wider than 720 px
assets/<domain>/<slug>.yaml          sidecar, including  treatment:  and  archetype:
```

`python3 docs/scripts/svg-lint.py` checks every asset. It detects the treatment (focusable fields → interactive; `@keyframes` → animated; otherwise static) and enforces the matching rules: root role, accessibility attributes, the reduced-motion guard, the infinite loop, both pause hooks, the 0.35 opacity floor, token-only colours and namespaced ids. Reference samples without a sidecar are checked with `--reference`.

---

## V. The `<c2r-diagram>` component (website)

The notes repo needs self-contained SVG files. The website needs many diagrams per page, page-owned controls, AAA accessibility, phones, other languages, and only the bytes a page uses. [`diagram-component/`](diagram-component/) compiles the same generators into a framework-agnostic custom element in strict TypeScript: it works the same in React, Vue or plain HTML.

```html
<link rel="stylesheet" href="@crook2root/diagram/fonts.css">          <!-- local IBM Plex WOFF2, no font service -->
<c2r-diagram id="frame" diagram="eth" treatment="interactive"></c2r-diagram>
<c2r-diagram-controls for="frame"></c2r-diagram-controls>          <!-- one button per field -->
<button data-c2r-for="frame" data-c2r-key="fcs">FCS</button>        <!-- or bind your own -->
<section lang="tr">                                                  <!-- every string follows lang, live -->
  <c2r-diagram diagram="tcp" treatment="animated"></c2r-diagram>
</section>
<script type="module" src="./page.js"></script>                     <!-- no inline script: CSP-clean -->
```

```js
// page.js
import { defineMessages } from '@crook2root/diagram';               // registers both elements
import tr from '@crook2root/diagram/locales/tr';                    // UI + every string of the five diagrams
defineMessages('tr', tr);
document.getElementById('frame').addEventListener('c2r-change', (e) => e.detail.active);   // typed: string | null
// side-effect free alternative: import { define } from '@crook2root/diagram/core'; define({ diagram: 'lesson-diagram' });
```

**Layout**

```
src/index.ts                 auto-registering entry: imports core.js, calls define()   → dist/esm/index.js
src/core/index.ts            side-effect free: define(), classes, registerDiagram, defineMessages, configure → dist/esm/core.js (one file)
src/core/c2r-diagram.ts      C2RDiagramElement: the shell (lifecycle, abortable render, placeholder, error + Retry, events)
src/core/c2r-controls.ts     C2RControlElement: a shell; its behaviour is controls() in the runtime
src/core/scope.ts            Scope: every listener, observer and frame an instance holds outside its own nodes; until()
src/core/load.ts             lazy(): memoised, retried, cache-busted dynamic import; configure({ base }) (module state)
src/core/registry.ts         the built-in index (key, archetype, sizes) and registerDiagram()
src/core/i18n.ts             message bundles (UI + diagram dictionaries), lang resolution, the one shared lang MutationObserver
src/core/define.ts           registration that never throws: a status per tag
src/core/runtime.ts          LAZY "runtime": render() (sanitise, translate, style, mount), view(), controls(); also the public sanitiser
src/core/interactive.ts      LAZY "interactive": state store, keyboard, card, bound page controls
src/core/animated.ts         LAZY "animated": status bar, pause, motion.ts (css | raf | rest; motion="raf" forces rAF)
src/core/sanitize.ts         DOMParser allowlist, id stamping, the Trusted Types policy "c2r-diagram"
src/locales/tr.ts            Turkish: every UI string + all 314 diagram strings, and the glossary of kept identifiers → dist/esm/locales/tr.js
src/types/index.ts           DiagramSchema, C2RMessages, MessageBundle, DiagramDictionary, C2RConfig, DefineStatus, C2RDiagnostics, events
src/styles/                  chrome.css (core) · view.css + engine.css (runtime) · interactive.css · animated.css · arch-a…e.css
src/archetypes/              GENERATED by build.py: <key>.<treatment>.svg, <key>.ts (LAZY "arch/<key>"), index.ts, catalog.json (every source string)
scripts/build.ts             esbuild, two passes (self-contained lazy modules, then the core with their hashes); .d.ts; budget;
                             fonts (dist/fonts), tokens, CSP (dist/csp.txt), library.html, examples/audit.html
scripts/serve.ts             npm run serve: the package over HTTP with the CSP as a header (ES modules need http)
demo/                        demo.js + demo.css: library.html's script and styles (no inline code)
examples/                    audit.html (EN/TR × 5 archetypes × 3 treatments + dictionaries), lazy.html
test_component.py            145 browser checks · test/events.typecheck.ts: compile-time checks
```

`npm run build` = generate (Python, from the reference generators) → typecheck → bundle. `npm run serve` serves `library.html` and `examples/audit.html` at http://127.0.0.1:8080. `npm test` runs the browser suite (it starts its own server).

**What a page downloads.** `import '@crook2root/diagram'` loads 2 files (`index.js` → `core.js`), **5,092 B gzipped**; the build fails above 5,120 B. Everything else is a lazy module fetched when a diagram needs it, in parallel: the runtime (4.5 KB: sanitiser, translation, the shared drawing styles, layout upkeep, the page-controls renderer), the interactive (2.7 KB) or animated (2.1 KB) module, and the diagram's own module `arch/<key>` (2.1–5.0 KB). A language is opt-in: `@crook2root/diagram/locales/tr` is 7.6 KB gzipped for the UI and all five diagrams. Fonts are local WOFF2 (IBM Plex Sans 400/500/600, Mono 400/500, latin + latin-ext for Turkish, 176 KB in all, fetched per `unicode-range`), linked by the page from `dist/fonts/c2r-fonts.css`: `@font-face` does not work inside shadow roots, so fonts belong to the document.

**The demo is a production page.** `library.html` is served over HTTP (no `data:` modules any more): a standard import map points `@crook2root/diagram` at the real files in `dist/esm/`, the page's script and styles are files, and it carries a strict Content-Security-Policy: `default-src 'none'; script-src 'self' 'sha256-…'` (the hash is the import map's, computed by the build), `style-src 'self'`, `font-src 'self'`, `require-trusted-types-for 'script'; trusted-types c2r-diagram`, no `unsafe-inline`, no `unsafe-eval`, no remote origin. The component needs nothing more: its styles are constructed stylesheets and CSSOM properties, which CSP does not block, and its one HTML-parsing sink goes through the Trusted Types policy.

**Decisions**

- **Geometry in SVG, prose in HTML.** Cards and the status bar are HTML beneath the drawing, so they reflow at 14 px. The drawing never scales below its native size; narrower containers scroll it (WCAG 1.4.10 allows this for two-dimensional content).
- **Touch targets on the canvas, proven in screen space.** Every field has a direct target of at least 44 × 44 CSS px (WCAG 2.5.5, AAA), and every hit area is at least 24 × 24 on its own (2.5.8, AA). A field too narrow to carry one without covering its neighbours (SFD, EtherType) gets a callout tab under the drawing: a pill joined to the field by a hairline, part of the field's own node. The guarantee holds after layout: an interactive drawing never renders below native size whatever `--min-scale` a page sets (clamped to ≥ 1), and when an ancestor `transform: scale()` or `zoom` shrinks it anyway, the runtime measures the ratio, widens the drawing by its inverse (`--c2r-fit`; it scrolls), marks it `data-undersized` and dispatches one `c2r-warning`. The suite measures every hit area with `getBoundingClientRect` across 14 viewport × DPR combinations (320–1440 px, 1–3×) and 5 layouts (default, 280 px container, `--min-scale: .5`, ×0.5 transform, ×0.5 zoom): 1,470 field checks, smallest best target 44.00 px. Limit: the guard runs on mount and on resize, so a transform applied later is seen at the next resize. The built-in field bar remains as `controls="inline"`.
- **Every string is in the locale pipeline; language is reactive.** One call, `defineMessages(locale, bundle)`, carries the UI strings (`C2RMessages`) and, under `diagrams[key]`, a dictionary for each diagram's own text: every label, `<title>`, `<desc>` and `aria-label` in its drawings, its name, field labels, every card title, meta, row key, value and gloss, and every status and summary run. Dictionaries are keyed by the English source (gettext style); `build.py` writes the full list to `src/archetypes/catalog.json` (314 strings for the five diagrams). The runtime records each text node and `aria-label` of a drawing with its source once, translates before the drawing is shown, and re-translates in place on every language change; cards, status lines, field bars and page controls go through the same lookup. The language is the element's `lang`, else its nearest `[lang]` ancestor, else `<html lang>`, a regional tag falling back to its base (`de-AT` → `de`); overrides: `element.messages`, then slots (`idle-text`, `hint`, `clear-label`, `pause-label`). One MutationObserver on `<html>` (`attributeFilter: ['lang']`), connected only while an element is on the page, re-labels everything the moment an SPA switches the language. Translation rule for Turkish: protocol identifiers stay as written on the wire and in the tools a learner uses (TCP flags and RFC 793 state names, field acronyms such as EtherType, SFD, FCS, register, instruction and C identifiers, key caps, hex, addresses, the plaintext and key); they are listed in `glossary` next to the bundle, and the suite fails if a Turkish page shows any other English word. Values are plain text rendered as text nodes, so a translation can never inject markup.
- **No global state.** Nothing is put on `window`: `configure({ base })` replaces the old `window.C2RDiagramConfig`, as module state of the copy that exports it, so micro-frontends with two copies never see each other's settings. What is unavoidably page-wide is named and deliberate: the custom element registry (`define()` reports collisions), the CSS registered property `--c2r-t` (the motion clock), `Symbol.for('c2r.diagram')` (so copies recognise each other), and the Trusted Types policy name `c2r-diagram`. The public sanitiser entry re-exports the runtime module, so a page using both creates the policy once; a page running two copies of the package must add `'allow-duplicates'` to `trusted-types`.
- **No markup strings reach the DOM.** Chrome is built with `createElement`; drawings go through the sanitiser: an inert parse, an allowlist of elements and attributes with a pattern for every value that can carry a reference, cached once per template, cloned per instance, ids stamped attribute by attribute. Works under an enforced Trusted Types CSP.
- **Diagrams load by key only.** An attribute can select a registered diagram; it can never make the element fetch a URL. `registerDiagram()` is the extension point.
- **One state store, one announcement.** Selection and preview go through one update that sets classes, `aria-pressed` on fields and every bound control, the card (the `aria-live="polite" aria-atomic="true"` region) and a typed `c2r-change` event. `aria-pressed` tracks the selection, not the hover.
- **Parametric motion, three engines.** One number, `--c2r-t`, drives every timeline, written in steps. With `@property`, one CSS animation; without it, `requestAnimationFrame` writes the same number; otherwise the resting frame. Offscreen diagrams do no per-frame work. Paused means the complete resting frame. Each animated instance carries its own Pause button (WCAG 2.2.2); `C2RDiagramElement.pauseAll()` serves a page-level toggle.
- **Resilient lazy loading.** Browsers cache a failed module fetch per URL for the life of the page (measured in Chromium: a second `import()` of the same URL rejects without touching the network), so a retry must request a new URL. Every lazy module is therefore one self-contained file with no imports of its own (a failed shared chunk would poison every module importing it; the build refuses one that imports), content-hashed, its hash baked into the core. Loads are shared and memoised; a failure is retried at 0 / 0.5 / 1.5 s with `?c2r-retry=N`, where N never repeats for that module, including across later Retry presses. Offline (`navigator.onLine === false`) fails at once. A final failure shows the error with a **Retry** button (44 × 44, message `retry`), keeps keyboard focus in the diagram when pressed, and retries by itself on the `online` event or when the element is re-attached; `c2r-error` carries `retryable: true`. `element.reload()` re-renders on demand. Diagrams registered at run time get the same treatment: their loader receives the attempt number to vary its URL.
- **Deterministic lifecycle.** Every resource an instance holds outside its own nodes (listeners on `document`, `window` or a media query, observers, animation frames) is taken through a `Scope`: one per connection, one per mounted drawing. `disconnectedCallback` disposes both; lazy modules receive the scope in `attach(scope)` and have no other way to acquire such resources. A render is abortable: removing the element, or changing its `diagram` / `treatment`, mid-load aborts it, and the late chunk touches no DOM and dispatches nothing. `until()` lets a detached element be collected while a shared load is still in flight (a heap snapshot found the one hidden edge: an `AbortSignal`'s reason is a `DOMException` whose stack trace holds the element as a call-site receiver). `C2RDiagramElement.diagnostics()` reports instances, listeners, observers, frames, lang subscriptions and loads in flight. The suite runs 20 attach/detach cycles of 15 diagrams + 5 controls in both motion engines and checks, independently of our own counters, that `document`, `window` and media-query listeners (CDP `getEventListeners`), pending frames and connected observers (wrapped browser APIs) return to baseline and that no instance survives garbage collection; also 200 rapid mount/unmount cycles against a chunk delayed 3 s. The only page-lifetime state is the element registry and the module caches. (A `url(#…)` clip inside a shadow root is also retained by Chromium; the generator clips with nested `<svg>` viewports, and the sanitiser refuses `clipPath`.)
- **Registration never throws.** The core entry is side-effect free (verified: importing it and calling nothing bundles to nothing). `define({ diagram, controls })` returns `{ diagram, controls, status }` with a `DefineStatus` per tag: `defined`, `already-defined` (idempotent), `other-version` (another copy of this package owns the tag, recognised by `Symbol.for('c2r.diagram')`), `conflict` (an unrelated element owns it) or `invalid` (not a valid name). Anything but the first two is logged once with `console.warn`. A class already backing one tag is subclassed for another. Bound page controls (`data-c2r-for`) are handled by each interactive instance inside its scope, so `define()` adds no listeners.
- **The component supersedes the interactive SVG files on the website.** Those files still dim inactive fields (an AA failure) and are left untouched because archetype A's file output is locked.

---

### Decision log

- **2026-09-25:** Library defined: three treatments (static, interactive, animated) as a strict separation of concerns, and five archetypes (A–E). `build_2.py` is the reference for Archetype A.
- **2026-09-25:** Animated diagrams are infinite ambient loops with no in-SVG controls. They freeze on hover and expose `data-paused` for the page's WCAG 2.2.2 pause. Step control belongs to the interactive treatment.
- **2026-09-25:** Locked with six implementation fixes: grouped `:is(.cell, .ghost)` highlighting; shared phase keyframes (14 → 8 in the reference); host controls for every field; phase-numbered marks and a summary resting frame; a 0.35 opacity floor (stripped parts at 0.55, about 5.2:1); tokens only.
- **2026-09-25:** Archetypes B–E built as reference instances in `archetypes.py`, reusing A's locked helpers (`svg_open`, `drawer_css`, `card`, `pips_bar`, `phase_keyframes`) and the six fixes. B TCP handshake, C stack overflow, D pivoting, E four-byte XOR — each in all three treatments, each lint-clean under `--reference`. `build_2.py` now renders all five archetypes into one `compare.html` with per-archetype `data-active` controls and a single global `data-paused` motion toggle. A's SVG output is unchanged (FCS `44 d3 ca 95`).
- **2026-09-25:** `<c2r-diagram>` component built for the website (section V): Shadow DOM, one shared stylesheet, per-instance id prefixes, two-way state with page controls, HTML cards and status, a parametric motion clock, WCAG 2.2 AAA contrast. Rule 5 revised: text never fades, inactive fields are never dimmed (the 0.55 dim measured 2.9:1), and washes sit under text. New tokens `--c2r-muted-strong`, `--c2r-accent-text`, `--c2r-red-text`, `--c2r-violet-text`. Two defects in the reference SVGs, fixed in the component: C's overflow wash was drawn over its labels, and B's status bar covered the final ESTABLISHED states.
- **2026-09-25:** Component rebuilt in strict TypeScript: lazily loaded per-diagram modules generated as standalone SVG files, a sanitising DOMParser pipeline with Trusted Types, a `requestAnimationFrame` clock where `@property` is missing, full lifecycle cleanup. Found and fixed on the way: `clip-path` was never namespaced (A's arrival clip never applied), and a Chromium retention of `url(#…)` clips in shadow roots leaked instances.
- **2026-09-25:** Packaged: `src/core` (shell + on-demand interactive, animated, sanitiser, controls renderer), `src/archetypes`, `src/types`, `src/styles` split by who needs them. Core 4.9 KB gzipped with a 5 KB build gate (was 13.7 KB). i18n through message bundles, `lang` and slots. Direct 44 × 44 canvas targets for every field via callout tabs. `define()` side-effect free with custom tag names; `import '@crook2root/diagram'` auto-registers.
- **2026-09-25:** Phase 2 blockers closed. Lazy modules rebuilt as self-contained, content-hashed files with memoised, cache-busted retries, a Retry button and online recovery; abortable renders; a `Scope` for every shared resource and `diagnostics()`; one shared lang MutationObserver; `define()` never throws and reports a status per tag; touch targets proven in screen space with a transform/zoom guard. Core 5,098 B gzipped under the unchanged 5,120 B gate (runtime took the post-load work, the controls renderer and the rest of the theme; the adoptedStyleSheets `<style>` fallback was dropped, baseline Safari 16.4). `liveCount` replaced by `diagnostics().instances`; `<c2r-diagram-controls diagram>` removed (controls render from their ready target). 130 browser checks.
- **2026-09-26:** Production packaging. The demo runs as a real site under a strict CSP (import map to real files, its hash in `script-src`, Trusted Types enforced; `npm run serve`); the `data:`-URL single-file demo is gone. IBM Plex ships as local WOFF2 with latin-ext for Turkish; no request leaves the origin. No globals: `configure({ base })` replaces `window.C2RDiagramConfig`, and the demo exposes nothing. All diagram text (314 strings: drawings, cards, status, names, aria) goes through `defineMessages`, with a complete Turkish bundle `@crook2root/diagram/locales/tr` and a glossary of identifiers kept as written; live EN ⇄ TR switching is exact both ways. `motion="raf"` forces the rAF clock. `examples/audit.html` shows every archetype in every treatment in both languages with its dictionary. Core 5,092 B gzipped. 145 browser checks.

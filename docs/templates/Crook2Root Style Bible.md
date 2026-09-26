# Crook2Root Style Bible

**Direction C — "Escalation"** · locked 2026-09-25 · tokens: [`c2r-tokens.css`](c2r-tokens.css) · linter: `docs/scripts/svg-lint.py`

This is how every page, diagram, cover and recording on Crook2Root looks. The **Authoring Standard** says how a note is written; this document says how it is *shown*. When they seem to conflict, the Authoring Standard wins on content and this document wins on appearance.

---

## 0. Natural, never artificial

This rule outranks every rule below. Nothing on Crook2Root may look synthetic, generated or "cyber" for its own sake. Everything should look like it was made carefully by a person who understands the subject. When a choice looks impressive but slightly fake, take the plain, true one.

**What reads as artificial, and what to do instead**

| Artificial | Natural |
|---|---|
| Blur glow, bloom and neon halos on lines and text | Crisp 1px hairlines; emphasis through weight, tone and position |
| Placeholder values (`XX:XX`, "data") | Real, verifiable data, computed by a committed script |
| Arbitrary sizes that ignore the subject | Drawn to scale; where a part must be compressed, say so with break marks |
| Every element boxed, outlined and floating | One continuous object divided by hairlines, the way the real thing is |
| Right-angled dashed connector lines | Short, smooth curves that lead the eye |
| Title Case labels, SHOUTED MONO EYEBROWS | Sentence case, quiet labels, one voice |
| Decoration added to fill space | Space left empty |
| Effects that are the same everywhere | Emphasis only where the lesson is |

**Tests before anything ships**

1. Would a careful engineer draw it this way on a whiteboard for a colleague?
2. Is every value in it true, and could a reader check it?
3. Remove one decorative element. Is it better? Then remove it.

---

## 1. The idea in one paragraph

The structure never changes. Every room card, task list, terminal and diagram has the same shape, the same anthracite base and the same type from the first room to the last. What changes is a single **micro-accent**, set by the *territory* the learner is standing in: warm amber in the foundations, red-orange where things get offensive, cold violet in the deep internals. Nothing announces "Stage 2". The learner just notices that the light has changed.

## 2. Territories

| Territory | Path shown in UI | Accent | Covers | Examples |
|---|---|---|---|---|
| `foundations` | `~/foundations/<domain>` | `--c2r-amber` `#E8B04C` | Structural, explanatory vectors | Networking, OS Internals, Cryptography |
| `offensive` | `~/offensive/<domain>` | `--c2r-red` `#F96040` | Flow schematics, trust boundaries | Exploitation, privilege escalation, web attacks |
| `deep` | `/root/<domain>` | `--c2r-violet` `#9B8CFF` | Abstract, minimal code/assembly schematics | Reversing, kernel internals, malware |

- A room's territory is **platform data**: it lives in the private repo's `rooms.yaml` (`territory:` per room), consistent with blueprint Decision 5. Notes never carry it.
- The website sets `data-territory="…"` on the room's root element. The tokens file maps that to `--c2r-accent` and everything downstream follows.
- The path is the only visible hint of territory. It is written in Plex Mono and doubles as the non-colour cue: `~` is home, `/root` is deep.

---

## Rule A — Colour & light

**Base (identical everywhere)**

| Token | Value | Use |
|---|---|---|
| `--c2r-ground` | `#13171B` | Page background, SVG canvas |
| `--c2r-surface` | `#1B2026` | Cards, panels |
| `--c2r-terminal` | `#0F1215` | Code blocks, terminals, casts |
| `--c2r-cover` | `#161A1F` | Cover-art wells |
| `--c2r-line` | `#2F3440` | 1px borders, progress tracks |
| `--c2r-line-strong` | `#4A5160` | Neutral diagram strokes, outlined controls |
| `--c2r-text` | `#E6E8EE` | Primary text (never pure white) |
| `--c2r-text-soft` | `#C9CED6` | Long-form body text |
| `--c2r-muted` | `#9BA3AF` | Meta, captions, byte counts |

**Where the accent may appear:** progress bars, completed-task ticks, the current-task marker, the primary button, the terminal cursor and prompt character, card border glows, badge fills (14% tint), small icons, and the accent strokes of diagrams and covers. **Nowhere else.** Body text, headings, code and backgrounds never take the accent.

**Card states**

| State | Border | Glow | Extra |
|---|---|---|---|
| Untouched | `--c2r-line` | none | — |
| Active | accent at 55% | `0 0 18px` accent at 15% | — |
| Completed | accent at 30% | `0 0 14px` accent at 10% | Accent tick icon |

Glow means **state**, never decoration. A card that is neither active nor completed does not glow.

---

## Rule B — Visuals & cognitive load

### Media ladder (blueprint Decision 6, revised 2026-09-25)

Always take the lowest tier that works.

| Tier | Medium | When |
|---|---|---|
| 0 | Reuse an existing asset | It already shows the mechanism |
| 1 | Mermaid | Simple flows and hierarchies where the default layout is fine |
| 2 | **Authored SVG**, token-driven, static or CSS-animated | Anything with exact fields, bytes, layers or motion |
| 3 | **Asciinema cast** | Anything typed into a shell |

**Dropped:** AI image and video generation (including Higgsfield), raster GIFs, Lottie. Lottie needs After Effects to author and a runtime to play, and cannot be regenerated from a script.

**Never:** stock photos, raster GIFs, colourful illustration, a second hue inside a diagram, or text rendered by an image model.

### Diagram standard — natural line drawings

Diagrams come in three treatments — static, interactive and animated — and five archetypes. How a diagram behaves, and the accessibility and motion rules for each, are in the [Diagram Library Guide](diagram-library-guide.md). What follows is how they all *look*.

A diagram is a **true, measured drawing of one real example**, in one accent plus neutrals.

- **Real data.** Show an actual instance, such as a real frame, a real header or a real key, with its values computed by a committed generator script. The sidecar records the exact bytes and how they were verified.
- **To scale.** Sizes are proportional to what they represent (bytes, bits, time). A part too large to draw is compressed and marked with break marks (`//`) on its edges, never silently shrunk.
- **One object, not a row of chips.** A frame is one continuous strip divided by hairlines. Byte boundaries appear as small ticks along its edge.
- **One accent, used once or twice.** It goes on the part the lesson is about (a 6% tint plus a 2px top edge) and on the one relationship that matters (a thin line with a smooth curve and a small arrowhead). Everything else is neutral.
- **Quiet context.** Things outside the main subject, such as the preamble and SFD, are drawn dashed and muted.
- **No blur, no glow, no double outlines** in diagrams. Glow is reserved for UI state (Rule A).
- **Words:** field names in Plex Sans 500 above the drawing, values in Plex Mono inside it, sizes in Plex Mono below it, and one plain sentence for the relationship. Everything is sentence case.

Every diagram must show the **mechanism**, not just the layout. The reference asset shows which 60 bytes the FCS protects and the FCS those bytes actually produce.

**Reference asset:** [`assets/networking/ethernet-ii-frame.svg`](../../assets/networking/ethernet-ii-frame.svg), generated by `assets/networking/ethernet-ii-frame.py`.

### Cover art — depth evolves with territory

Covers follow Rule 0. They are line drawings with hairline weights, no glow, and real structure.

- **foundations:** structural and explanatory, such as nested layers, stacks and containers. Friendly density.
- **offensive:** flow schematics, such as paths crossing a dashed trust boundary, escalation arrows and broken locks.
- **deep:** abstract and minimal, such as disassembly listings drawn as bars, a single highlighted instruction and one jump arrow.

Covers follow the SVG contract below, sit in a `--c2r-cover` well, and carry **no text**.

### Asciinema casts

- The file is `assets/<domain>/<slug>.cast` and is played by the asciinema web player, themed with the base tokens and the territory accent for the cursor.
- Every cast has a committed script (`assets/<domain>/<slug>.cast.sh`) that regenerates it. A cast with no script is rejected, for the same reason capture scripts existed for GIFs.
- The output must be real. Never type fabricated output into a recording.

### CSS animation in SVG

- Animate only `opacity`, `transform` or `stroke-dashoffset`.
- One idea per animation, 2–6 s, and it must be pausable when it loops.
- Wrap all motion in `@media (prefers-reduced-motion: no-preference)`. The static frame must teach on its own.

---

## Rule C — Typography & code hierarchy

| Role | Face | Size / line-height | Token |
|---|---|---|---|
| Display | Plex Sans 700 | 56 / 1.1 | `--c2r-fs-display` |
| Room title | Plex Sans 600 | 28 / 1.3 | `--c2r-fs-h1` |
| Task title | Plex Sans 600 | 20 / 1.3 | `--c2r-fs-h2` |
| Long-form body | Plex Sans 400 | **16 / 1.6**, max 68ch | `--c2r-fs-body` |
| UI controls | Plex Sans 500 | 14 / 1.5 | `--c2r-fs-ui` |
| Code, terminal, output | Plex Mono 400 | 14 / 1.6 | `--c2r-fs-code` |
| Paths, meta, eyebrows | Plex Mono 500 | 12 / 1.4 | `--c2r-fs-meta` |

Headings are always Plex Sans, because long headings in mono read slowly. Inline code sits on `--c2r-terminal` with a 4px radius and is never accent-coloured.

---

## Rule D — Motion & state

1. **One accent per screen:** the territory's. Nothing else on the page carries a hue.
2. **Glow means state:** active or completed only.
3. **Colour is never alone.** The path (`~` vs `/root`), icons and labels carry the same meaning, because amber and red-orange are hard to tell apart for some colour-blind readers.
4. **Quiet transitions.** The accent crossfades over 400 ms (`--c2r-accent-transition`) when entering a territory, and changes instantly under reduced motion.

**Shape:** 8px radius for cards, buttons and diagram blocks, 4px for badges, chips and inline code, and 1px borders everywhere.

---

## The SVG authoring contract

Enforced by `python3 docs/scripts/svg-lint.py` (read-only; errors exit 1).

1. **Valid XML.** CSS goes inside `<style><![CDATA[ … ]]></style>`. Never write a raw `<` in a comment inside `<style>`.
2. **Accessible.** The root has `role="img"` and `aria-labelledby` pointing at a `<title>` and a `<desc>`. The `<desc>` states every fact the picture shows.
3. **Token-driven.** Colours and fonts come only from classes in the SVG's `<style>` block, written as `var(--c2r-token, #fallback)`. The fallback must be a value from `c2r-tokens.css`. No `fill="#…"` or `stroke="#…"` attributes.
4. **Works both ways.**
   - *Inlined* on the website, the SVG inherits the page's tokens and territory.
   - *Loaded as an image* (Obsidian, GitHub, `<img>`), it falls back to the foundations palette.
   - It may carry `svg[data-territory="…"]` overrides so a standalone inline copy can be recoloured.
5. **Namespaced ids.** Every id starts with the asset's prefix (`eth2-…`), because several inline SVGs share one document.
6. **Filters are rare.** When one is genuinely needed, it uses `filterUnits="userSpaceOnUse"`, because the default bounding-box region collapses on zero-height lines and the stroke vanishes.
7. **Self-contained and plain.** No `<image>`, `<foreignObject>`, `<script>`, blur filters or external `href`.
8. **Responsive.** A diagram wider than about 720px ships a `.narrow.svg` stacked variant. The website serves it with `<picture>`:

```html
<picture>
  <source media="(max-width: 719px)" srcset="assets/networking/ethernet-ii-frame.narrow.svg">
  <img src="assets/networking/ethernet-ii-frame.svg" alt="…same text as the SVG's <desc>…">
</picture>
```

When the page inlines SVGs to pick up the territory accent, it inlines both variants and toggles them with CSS instead.

## Asset sidecars

Every asset has `assets/<domain>/<slug>.yaml`. The linter checks that these keys exist:

| Key | Content |
|---|---|
| `slug`, `title` | Match the SVG's `data-c2r-asset` and `<title>` |
| `tier` | 0–3, from the ladder above |
| `files` | Each variant, with `viewbox` and render-width range |
| `style` | Tokens file, default territory, `accent_only`, `animated` |
| `used_in` | Notes that embed it |
| `accessibility` | Title and desc ids, plus the alt text |
| `facts` | Every number drawn, its source, and what was deliberately omitted |
| `regenerate` | How to rebuild it (the lint command for hand-authored SVG, the script for casts) |

The `facts` block is the anti-rot mechanism. A reviewer checks the drawing against it, and it against the source, without having to trust the picture.

## Studio workflow

1. **Explore** on a Claude Design canvas: layout options, territory variants, review comments.
2. **Approve** one direction on the canvas.
3. **Author** the approved design as SVG source in `assets/<domain>/`. Never commit a PNG or PDF export, because it loses the tokens, the sharpness and the text.
4. **Lint** with `svg-lint.py`, write the sidecar, then embed.

---

### Decision log

- **2026-09-25:** Direction C chosen over THM-leaning and HTB-leaning directions.
- **2026-09-25:** Stage labels removed in favour of territory atmosphere, and the ident/profile prompt line removed.
- **2026-09-25:** Rule 0 added. The first neon-wireframe Ethernet diagram looked artificial, so diagrams became real-data, to-scale line drawings with no glow.
- **2026-09-25:** Media ladder revised. AI video and Higgsfield were dropped, GIFs were replaced by asciinema, Lottie was rejected, and SVG sources are committed with sidecars.

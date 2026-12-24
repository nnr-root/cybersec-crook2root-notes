# Crook2Root — Visual Identity

**Status: superseded on 2026-09-25** by `docs/templates/Crook2Root Style Bible.md`.

> [!warning] Read the Style Bible, not this document
> The product look, palette, diagrams and motion are now governed by the
> **Crook2Root Style Bible** (Direction C, "Escalation"), whose Rule 0 is that
> nothing may look artificial. Consequences for what follows:
>
> - The Gemini prompt library (§4), the sweep-derived GIFs (§5.1) and the domain
>   palette in §4 are **retired**. Instructional assets are authored SVGs drawn
>   from real data by committed scripts.
> - The Gemini assets in `assets/networking/` are being redrawn as SVG and
>   removed; `ethernet-minimum-frame.png` was the first to go.
> - The neon `#` mark (§1) is being redrawn in the same natural, glow-free style.
>   Until a replacement is approved, the files in `docs/brand/` stay in use.
>
> This document is kept as the record of how the identity got here.

*Original status line:* adopted; style technical schematic; scope brand only.

---

## 0. Why this document exists, and a correction

On 2026-09-01 all 227 image files were removed from the repo and a CI gate was
added to keep them out. The Master Blueprint recorded the reason as *"the
AI-generated visuals read as AI-generated."*

**That reason was wrong, and this note corrects the record.** The removed files were read before this was written — they sat in
`_to_delete/assets/` until that staging directory was cleared on 2026-09-02, and
remain recoverable from history at `a489d0c^`. They showed two different
problems, neither of which was AI art:

1. **Lifted third-party screenshots.** Tool captures taken from other people's
   training material — one still carries a `DRAFT` watermark and a stack trace
   from an unrelated commercial course. Unknown licence, unknown provenance, and
   nothing about them was ours to publish.
2. **Generic stock clipart.** A red clipboard with tick marks. A magnifying
   glass. Decoration adjacent to technical prose, which is precisely what the
   coherence principle (d = 0.97, and *negative* in technical subjects) says
   depresses comprehension.

The distinction matters because it changes what is permitted now. What was
removed was borrowed and decorative. A purpose-built identity, authored for this
platform and kept out of the teaching material, is a different proposition and is
not what the gate was built to stop.

**The two rules that survive from the original Visual Standard are unchanged:**

- A visual that could mislead is worse than no visual.
- Media that regenerates itself does not rot.

Everything below is downstream of those two.

---

## 1. The mark

**The mark is a neon `#`.** The master is `docs/brand/mark.png`, and it is used as
supplied — this document describes it rather than specifying how to redraw it.

`$` is a user shell. `#` is root. Every practitioner this platform is for reads
that instantly, without a legend, before they have read a word of the corpus. It
is the most economical mark available for the second half of the name.

| | |
|:--|:--|
| Ground | `#17181A` with a soft vignette |
| Tube | `#20B57C` — the neon body |
| Core | `#CDFEE8` — the hot centre of the tube |
| Fringe | Chromatic separation, red and cyan, at the stroke edges |

### How it was chosen

A technical-schematic mark was drafted first — flat orthographic line work
matching the field tables in the corpus. It was **rejected on sight, correctly**:
it was defensible and forgettable, and it read as a UI icon rather than a brand.
A mark nobody wants to put on a landing page has failed at its actual job.

Two arguments were made against the neon treatment. One of them was wrong, and
recording which is the point of this section:

- **Wrong — "glow next to flat Mermaid line work reads as two projects."** Brand
  assets never appear inside a note. The scope is brand-only and always was, so
  the mark never sits beside a diagram and there was no continuity to break. This
  was a constraint defended after it had already been removed.
- **Partly right — the neighbourhood.** Green-on-black is the most-used palette
  in this market. That remains true, and it was overruled deliberately: the mark
  has to earn attention in marketing contexts, and a differentiated palette that
  nobody looks at twice is worth less than a familiar one that lands.
- **Weakest, and stated accurately — reduction.** The mark does soften below
  32 px. This was measured rather than asserted, and it is handled by the icon
  ladder below rather than by changing the design.

## 2. Usage

- **Dark grounds only.** The glow is part of the mark; on a light ground it has
  nothing to bloom into. Where a light or single-colour reproduction is
  unavoidable — print, embroidery, a fax of a purchase order — use
  `docs/brand/mark.svg`, the flat monochrome fallback retained for exactly this.
- **Do not recolour, rotate, outline or place on a busy photograph.**
- **Minimum size 32 px.** Below that the tube closes up.
- **Clear space** of at least one bar-width on every side. The master already
  carries generous margin; the icon crop does not.

## 3. The asset ladder

```text
docs/brand/
  mark.png       2048²   master, as supplied, untouched
  hero.png       2400×1260   README and site header
  og-card.png    1200×630    link previews
  favicon.ico    multi-res, 16 → 256
  icon-512.png … icon-16.png
  mark.svg       flat monochrome fallback — print and single-colour only
```

**The icon ladder is a crop, not a redraw.** The master centres the glyph in a
lot of empty frame, which is right for a hero and wrong for a browser tab, so the
icons are cropped square to the glyph at ×1.25 and nothing else is altered.

At **32 px and below** two things change, and only because plain downscaling
destroys legibility there: the crop tightens a further 15%, and contrast and
unsharp are applied. Every size at 48 px and above is a straight Lanczos
reduction of the master with no adjustment at all. The 16 px result was compared
across four treatments before this one was chosen.

## 4. Supporting visuals

Anything made *around* the mark — social cards, launch graphics, headers — follows
the mark: dark ground, neon tube, restrained chromatic fringe.

**Domain plates were dropped.** The original plan called for eight
technical-schematic plates, one per domain. A flat orthographic plate in eight
different accent colours does not sit with a neon mark, and reconciling them
would mean either eight neon variants (repetitive) or two visual systems
(incoherent). The mark, hero, OG card and icon ladder are a complete identity for
a repository and a site; the plates were a nice-to-have that stopped being
coherent the moment the mark changed.

The schematic specification below is retained for the **flat fallback** only —
`mark.svg`, and any print or single-colour reproduction.

| Property | Specification |
|:--|:--|
| Ground | `#0F1419` flat, with an 8 px grid at `#1A2129` (barely visible) |
| Line work | Uniform **1.5 px** strokes, `#C8D3DD`. No variable weight |
| Accent | Exactly **one** per asset, from the domain palette below |
| Fills | Flat or none. No gradients, no bevels, no drop shadows, no glow |
| Projection | Orthographic. Front-facing or true cross-section. Never perspective |
| Annotation | Leader lines with small-caps labels, set in the layout — **never drawn by the model** |
| Texture | None. No scanlines, no noise, no film grain, no lens effects |

The style is chosen for three reasons. It sits continuously with the field
tables, hex dumps and Mermaid already in the corpus. It is reproducible — two
assets made three months apart will match, which is the thing atmospheric styles
cannot promise. And it is close to unmistakable for generic AI output, because
almost nothing else in this space looks like a drawing office.

### Palette

Taken from the frontmatter `Color:` values already in use across the corpus, so
the brand and the vault agree without anyone maintaining a mapping.

| Domain | Hex | Notes |
|:--|:--|:--|
| Offensive Security | `#DC143C` | 152 notes — the dominant accent |
| Tooling & Scripting | `#708090` | 86 |
| Networking | `#42D4F4` | 70 |
| OS Internals | `#FFA500` | 45 |
| Cryptography | `#FFE119` | 21 |
| Application Security | `#911EB4` | 6 |
| Defensive Security | `#4363D8` | 3 |
| DevSecOps | `#3CB44B` | 2 |

Platform-level assets use `#DC143C` on `#0F1419`. Domain assets use their own.

---

## 3. What gets made

Twelve assets. All live in `docs/brand/`. None is referenced from a note.

```text
docs/brand/
  mark.svg              the hash, monochrome line work, on grid
  mark-accent.svg       the hash in the strata stack, crimson descent strokes
  hero.png              2400×1260 — README and site header
  og-card.png           1200×630 — link previews
  favicon.svg           16px-legible reduction of the mark
  domain-offensive.png   1600×900
  domain-tooling.png     …
  domain-networking.png  …
  domain-os.png          …
  domain-crypto.png      …
  domain-appsec.png      …
  domain-defensive.png   …
```

**Text is never generated.** Image models garble lettering, and a wordmark with a
malformed glyph is worse than no wordmark. Every label, the name, and all
annotation are set afterwards in SVG or CSS over the generated plate.

---

## 4. Prompt library

Written for **Nano Banana Pro** (Gemini's image model as of 2026). Paste
verbatim; the constraints matter more than the subject line and are what keeps
twelve assets looking like one set.

### 4.1 The shared style block

Append this to every prompt.

> [!warning] Never put a hex code in a prompt body
> The first version of this block specified the palette as `#0F1419`,
> `#1A2129` and `#C8D3DD`. Nano Banana Pro **drew those strings into the
> image**, one per cell. Any token in a prompt can end up rendered. Colour is
> described in words here and remapped to the exact palette afterwards.

```text
STYLE: technical schematic illustration, engineering drawing, orthographic
projection. Flat very dark neutral charcoal background, near black, edge to
edge with no vignette, overlaid with a faint square grid of hairline lines
only one shade lighter than the background. Uniform thin line work of
constant weight in a pale cool grey. Absolutely flat — no gradients, no
bevels, no drop shadows, no glow, no ambient occlusion, no 3D rendering, no
photorealism, no texture, no noise. Precise, measured, drafting-table
quality. Generous negative space. Centered composition. Draw every outline
exactly once, with a single clean edge and no offset duplicate.

DO NOT INCLUDE: any text, letters, numbers, digits, words, labels, captions,
legends, keys, annotations, colour codes, hex values, watermarks, signatures,
logos. No people, no faces, no hands. No hoodies, no masks, no skulls, no
padlocks, no binary rain, no circuit-board motifs, no neon, no scanlines, no
lens flare, no glowing edges. No sparkles, no stars, no glints, no twinkles,
no decorative marks, no scattered particles or specks.
```

### 4.1a Rules learned from rejected rounds

Every rule below was paid for with a rejected asset. They are cheaper to obey
than to rediscover.

1. **Any token in the prompt can be drawn.** Hex codes came back as rendered
   labels; position letters (`A B C D`) came back as rendered letters.
   Describe colour in words and positions spatially — never name them.
2. **Counts must be stated positionally.** "Exactly eight" produced thirty-six.
   "All ports except the one it arrived on" produced all four. Say where each
   element sits relative to the others, and the count follows.
3. **Never state a geometric property two ways.** The timing diagram for
   *ARP & Neighbor Discovery* asked for evenly spaced dividers *and* for
   segments of deliberately unequal width — mutually exclusive, since the
   dividers are the segment edges. The model resolved the contradiction by
   breaking the spacing, and the spacing was the whole point of the diagram.
   Derive every position from one stated rule; if a second sentence mentions
   a position, it must be a consequence, not a new constraint.
4. **Make the meaningful relationship structural, not metric.** Rather than
   placing an element at a measured coordinate and separately placing what it
   points at, define one from the other — "the bar is this colour from where
   the short arrow lands until the next tall arrow" cannot come back
   misaligned, because the alignment is what the sentence says.
5. **Motion: never ask for a state change mid-clip.** Veo handled a single
   continuous traversal correctly and then, given a reset beat, rewound the
   moving element and improvised a route that did not exist in the scene.
   One continuous motion per clip. Show a contrast by animating both cases
   side by side in one frame, not one after the other — which is better
   teaching anyway, since the reader compares rather than remembers.
6. **Structural nouns get drawn too.** Rule 1 is broader than it first
   appeared. Describing a scene as "the left rectangle", "the third
   rectangle", "the small square" caused Veo to render the string
   `L—Third—f Right—Square` across the frame, and the word `Left` beside a
   box. It is not only literal values like hex codes that leak — the
   vocabulary used to *organise* the description leaks as well. Name shapes
   by what they are and where they sit in a single flowing sentence, never as
   a labelled inventory the model can mistake for a caption list.
7. **The model can hold one relationship, not two objects that must agree.**
   Nano Banana produced six dividers at a measured pitch of 362.5px with a
   maximum error of 0.5px — flawless — and then floated the six arrows that
   were supposed to sit on them up to 72px away. It has no way to measure one
   object against another. Anything that must line up has to be *one stroke*:
   a divider that continues upward and ends in a point is an arrow that
   cannot miss, because there is nothing for it to miss.
8. **When one row is right and the transform is wrong, derive the rest.** The
   Note 4 frame-peel diagram came back with a correct top row and two lower
   rows that failed to shift — the model blanked a field instead of removing
   it, and shortened the payload instead. Because every boundary was snapped
   to the background grid and the two coloured fields were exactly four grid
   units wide, the correct lower rows were the top row with an exact-phase
   column deletion applied once and then twice. No artwork was authored: the
   lower bars *are* the upper bar with columns removed. Look for this whenever
   a diagram's rows or panels are meant to be transformations of one another.
9. **Flatten every asset before committing it.** Gemini returns JPEG, so a
   drawing made of five tones arrives with several thousand colours and PNG
   can run-length none of it. `docs/scripts/flatten.py` snaps each pixel to the
   drawing's own palette where it is already within a small distance of one,
   which leaves antialiased edges alone. The Note 4 asset went from 1,731 KB
   to 78 KB with a maximum per-pixel change of 13 and not one pixel altered by
   more than 20. `docs/scripts/regif.py` does the equivalent for animation by
   forcing one shared palette across all frames so the encoder can write real
   deltas. Three assets, unchanged to the eye, 3.3 MB lighter; over three
   hundred notes this is the difference between a repository people clone and
   one they give up on.
10. **One dimension holds; two do not.** The clearest split in the assets made
    so far. Asked for a row of cells inside a bar, Nano Banana returned six
    dividers at a 362.5px pitch with 0.5px maximum error, and eight cells
    within a pixel of one another across three stacked bars. Asked for a
    six-by-six lattice it produced eight columns instead of six, with widths
    from 184 to 275px and row heights from 188 to 232. The fill logic was
    correct both times; only the lattice failed. Design mechanism diagrams as
    rows — a bar divided into fields, several bars stacked — and treat a true
    two-dimensional grid as something to be checked hard or avoided.
11. **Judge a defect by whether it misleads, not by whether it is untidy.**
    The Note 6 matrix kept cells that vary by about ten percent, because there
    the cell sizes carry no meaning and the pattern is the whole content. The
    same variance in the Note 3 timing diagram was fatal, because there the
    even spacing *was* the teaching and the prose promised a metronome. Same
    magnitude of error, opposite verdicts.
12. **Audit by measurement, never by eye.** Crop at 2x and count arrowheads;
   read centroid positions frame by frame. Three assets looked right and were
   wrong, in ways only pixel coordinates showed.

### 4.2 The mark — not generated

```text
The mark is authored as SVG, not generated — a form this geometric is
drawn more precisely by code than by any model, and it stays diffable and
exact at every size. See docs/brand/mark.svg. This section is kept only
to record that the decision was deliberate.
```

### 4.3 The hero

```text
A wide technical cross-section of layered strata receding into depth, drawn
as an exploded engineering diagram. Multiple descent paths thread downward
through the layers at different lateral positions, each stepping around the
boundaries rather than piercing them straight. Faint dimension lines and
leader lines extend from several strata boundaries into empty margin space,
ending without labels. One path is a deep crimson red; every other path and
all line work is the same pale cool grey. Wide 2:1 landscape composition
with the strata occupying the lower two thirds and open space above.

*(Colour is named in words here, never as a hex value — see the warning in
4.1. The exact palette is applied after generation.)*

[+ shared style block]
```

### 4.4 Domain plates

One template, eight runs. Swap the two bracketed values.

```text
A technical schematic plate representing [SUBJECT], drawn as an orthographic
engineering diagram: clean geometric forms, thin uniform line work, faint
dimension and leader lines extending into empty margin space and ending
without labels. A single accent colour, [COLOUR IN WORDS], used sparingly on one focal
element; everything else in the same pale cool grey line work. 16:9
landscape, subject centered, generous margins.

*(Never substitute a hex value for [COLOUR IN WORDS] — rule 1. The table
below gives the word form to paste and the hex to remap to afterwards.)*

[+ shared style block]
```

| Domain | `[SUBJECT]` | `[COLOUR IN WORDS]` to paste | remap to |
|:--|:--|:--|:--|
| Offensive Security | a lattice of connected nodes with one traced path crossing several boundary lines | deep crimson red | `#DC143C` |
| Tooling & Scripting | an exploded view of nested modular components on a rail | muted slate grey-blue | `#708090` |
| Networking | concentric routing rings connected by radial links, drawn as a plan view | bright pale cyan | `#42D4F4` |
| OS Internals | nested concentric rectangular boundaries, innermost solid, drawn as a plan view | saturated amber orange | `#FFA500` |
| Cryptography | interlocking geometric key-forms and a lattice of paired points | bright warm yellow | `#FFE119` |
| Application Security | stacked request-response layers as horizontal bands with one vertical connector | deep violet purple | `#911EB4` |
| Defensive Security | overlapping sensor arcs covering a field, with one uncovered wedge | strong medium blue | `#4363D8` |
| DevSecOps | a closed cyclic loop of connected stages with inspection gates on each segment | medium leaf green | `#3CB44B` |

The uncovered wedge in the Defensive plate is deliberate — it is the blind-spot
argument from the monitoring notes, drawn.

### 4.5 Working notes

- **Generate at the largest size the model offers**, then downscale. Schematic
  line work survives downscaling and does not survive upscaling.
- **Iterate on the shared block, not the subject.** If a plate comes back with a
  glow or a gradient, strengthen the negative list rather than rewriting the
  subject.
- **Reject anything with lettering**, however plausible it looks. That is the
  single most reliable tell of a generated asset.
- Keep the raw generations. `docs/brand/` holds finals only, but the accepted
  prompt for each asset belongs in this file so a replacement is reproducible.

---

## 5. Motion, and why it is not Veo

The original pillar wanted terminal GIFs for command sequences, and the instinct
was right: a reader watching `nmap` resolve states learns something a static
block does not show.

**Generated video is the wrong tool for it.** Veo would be inventing terminal
output — plausible text, invented timings, fabricated results — which is the
misleading-visual rule breaking in the most direct way available. A viewer cannot
tell an invented `nmap` run from a real one, and the corpus's entire claim is
that its commands were actually executed.

**The right tool is a recording.** `asciinema` captures a real session as a
timed text file; `svg-term` or `agg` renders that to an animated SVG or GIF.

| Property | Recorded | Generated |
|:--|:--|:--|
| Output shown | Real, executed | Invented |
| Diffs in git | Yes — it is text | No — binary |
| Survives a rename | Yes | Yes |
| Re-recordable when output changes | Yes, one command | Requires regeneration and re-review |
| Can be wrong | Only if the command was | Always possible |

This satisfies both surviving rules, and it pairs with the `verified:` field:
a recording *is* a verification, timestamped and watchable.

**Not in scope yet.** Motion stays out until the brand set is finished and the
gate has a rule for `.cast` files. When it starts, it starts with the handful of
sequences where watching genuinely beats reading — a scan resolving states, a
handshake completing, a `free -h` before and after cache pressure — and not with
302 recordings nobody asked for.

### 5.1 Mechanism motion — derived, not generated

Section 5 is about *terminal* motion, where the objection is that generated
video would invent command output. Mechanism motion is a separate case: a
timing diagram or a topology has no output to fabricate, so the objection does
not apply and Veo was worth trying.

It was tried twice, for the *ARP & Neighbor Discovery* animation, and failed
both times. Given a scene and a two-part sequence it rewound the moving element
and improvised a route that did not exist in the drawing. Given a description
organised as "the left rectangle, the third rectangle, the small square" it
rendered that vocabulary into the frame as visible text. Neither failure is
about quality — both are the model re-planning something the diagram's meaning
depended on.

**So mechanism motion is derived from an audited still.** `docs/scripts/sweep.py`
takes a Gemini timing diagram that has passed audit and sweeps a playhead across
it, revealing the state behind the head and holding it empty ahead. Every pixel
of artwork is Gemini's; the only thing added is the reveal, which is arithmetic
and cannot invent anything. The reader watches the state flip as each arrival
lands instead of reading a finished chart, which is what the animation was for.

```bash
python3 docs/scripts/sweep.py assets/<domain>/<name>.png assets/<domain>/<name>.gif
```

It locates the bar and the ground colour itself, crops dead margin, and holds
one shared palette across all frames so the encoder writes real deltas — that
last detail is the difference between a 7.4 MB file and a 370 KB one. Defaults
are five seconds at twelve frames per second, 1100px wide.

This is a narrow exception to the all-Gemini rule and it should stay narrow: it
applies where a still already carries the whole mechanism and time is the only
thing missing. It is not a licence to author artwork.

---

## 6. The line that does not move

No image appears inside a content note. Not a header, not a diagram, not a
decoration. Instructional visuals are Mermaid or field tables, because those are
exact, diffable, theme-aware and impossible to garble.

The gate enforces it: `ci-check.py` permits image files under `docs/brand/` and
errors on one anywhere else, and the `![[...]]` embed rule is unchanged.

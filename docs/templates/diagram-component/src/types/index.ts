/* ==========================================================================
   @crook2root/diagram · public types.

   The generated archetype modules (src/archetypes/*.ts) are checked against
   DiagramSchema with `satisfies`, so a generator change that breaks the
   contract fails `tsc`, not a reader's browser.
   ========================================================================== */

export type ArchetypeId = 'a' | 'b' | 'c' | 'd' | 'e';
export type Territory = 'foundations' | 'offensive' | 'deep';
export type Treatment = 'static' | 'interactive' | 'animated';
export const TREATMENTS: readonly Treatment[] = ['static', 'interactive', 'animated'];

/** How a diagram animates, decided per instance at run time. */
export type MotionMode =
  | 'rest'   // resting frame: reduced motion, paused, motion="off", or no CSS maths
  | 'css'    // one CSS animation drives the registered --c2r-t clock
  | 'raf';   // no @property support: requestAnimationFrame writes --c2r-t

/* ---- diagram data ------------------------------------------------------------ */

/** A run of prose. Prose is data, never markup: it is rendered with text nodes. */
export interface TextRun {
  readonly kind: 'text' | 'strong' | 'step';
  readonly text: string;
}
export type RichText = readonly TextRun[];

/** One row of a detail card: "value · 44 d3 ca 95 · CRC-32 …". */
export interface CardRow {
  readonly key: string;
  readonly value: string;
  readonly gloss: string;
  readonly highlight: boolean;
}

/** What a control needs to exist for a field. */
export interface FieldMeta {
  readonly key: string;
  readonly label: string;
}

/** Everything the detail card shows for a field. */
export interface FieldDetail extends FieldMeta {
  readonly title: string;
  readonly meta: string;
  readonly rows: readonly CardRow[];
}

interface TemplateBase {
  /** SVG source, every id written "{{u}}-…". Sanitised once, cloned per instance. */
  readonly svg: string;
  readonly width: number;
  readonly height: number;
}
export interface StaticTemplate extends TemplateBase { readonly kind: 'static' }
export interface InteractiveTemplate extends TemplateBase {
  readonly kind: 'interactive';
  /** In tab order. */
  readonly fields: readonly FieldDetail[];
}
export interface AnimatedTemplate extends TemplateBase {
  readonly kind: 'animated';
  readonly steps: number;
  /** Resting-frame summary of every phase. */
  readonly summary: RichText;
  /** One status line per phase. */
  readonly phases: readonly RichText[];
}
export type AnyTemplate = StaticTemplate | InteractiveTemplate | AnimatedTemplate;

/** A complete diagram: one lazily imported module per diagram. */
export interface DiagramSchema {
  readonly key: string;
  readonly name: string;
  readonly territory: Territory;
  /** Fields with no 44 x 44 direct target on the canvas (empty for every built-in diagram). */
  readonly narrowTargets: readonly string[];
  /** Stylesheets this diagram needs beyond the core: the shared engine and its archetype's. */
  readonly styles: readonly string[];
  readonly static: StaticTemplate;
  readonly interactive: InteractiveTemplate;
  readonly animated: AnimatedTemplate;
}

/** The only per-diagram data in the core bundle: enough to reserve the drawing's
 *  exact box before its chunk arrives (no layout shift). Everything else (name,
 *  fields, territory) travels in the diagram's own chunk, so the core does not
 *  grow as diagrams are added. */
export interface DiagramIndexEntry {
  readonly key: string;
  readonly arch: ArchetypeId;
  readonly sizes: { readonly [T in Treatment]: readonly [width: number, height: number] };
}

/** Loads a diagram module registered at run time. `attempt` is 0 for the first
 *  try and counts retries: browsers cache a failed import() per URL, so a loader
 *  that wants its retries to reach the network should vary the URL, e.g.
 *  `(n) => import('./lesson.js' + (n ? '?retry=' + n : ''))`. */
export type DiagramLoader = (attempt: number) => Promise<{ readonly default: DiagramSchema }>;

/* ---- i18n -------------------------------------------------------------------- */

/** Every UI string the elements render, plus (optionally) the translations of
 *  the diagrams' own text. Placeholders: {name} diagram name, {key} diagram
 *  key, {reason} error text, {enter} / {esc} keyboard keys (rendered as <kbd>). */
export interface C2RMessages {
  readonly clear: string;
  readonly pause: string;
  readonly idle: string;
  readonly hint: string;
  readonly keyEnter: string;
  readonly keyEscape: string;
  readonly fieldsLabel: string;
  readonly scrollRegion: string;
  readonly unknownDiagram: string;
  readonly loadFailed: string;
  readonly invalidTemplate: string;
  /** The button on a load error. */
  readonly retry: string;
  /** Translations of diagram content, per diagram key (see DiagramDictionary). */
  readonly diagrams?: DiagramDictionaries;
}

/** One diagram's translations, keyed by the English source string (gettext
 *  style): every text in its drawings (labels, <title>, <desc>, aria-label), its
 *  name, field labels, card titles, rows and glosses, and phase and summary
 *  runs. Keys are the strings exactly as the diagram's module holds them,
 *  trimmed; build.py writes the full list to dist/catalog.json. A string with
 *  no entry is shown in English. */
export type DiagramDictionary = { readonly [source: string]: string };
export type DiagramDictionaries = { readonly [diagramKey: string]: DiagramDictionary };

/** What defineMessages() takes: any UI strings, and any diagrams' dictionaries.
 *  Defining a locale again merges UI strings and replaces a diagram's dictionary
 *  per diagram key. */
export type MessageBundle = Partial<Omit<C2RMessages, 'diagrams'>> & { readonly diagrams?: DiagramDictionaries };

/* ---- events ------------------------------------------------------------------ */

export type ChangeSource =
  | 'pointer' | 'keyboard' | 'focus' | 'control' | 'attribute' | 'property' | 'api';

export interface DiagramChangeEventDetail {
  /** The selected (pinned) field, reflected to aria-pressed and the active attribute. */
  readonly active: string | null;
  /** What the card shows: hover, then focus, then the selection. */
  readonly shown: string | null;
  readonly source: ChangeSource;
}
export interface DiagramPauseEventDetail {
  readonly paused: boolean;
  readonly mode: MotionMode;
}
export interface DiagramReadyEventDetail {
  readonly id: string;
  readonly diagram: string;
  readonly treatment: Treatment;
}
export interface DiagramErrorEventDetail {
  readonly diagram: string;
  readonly reason: 'unknown-diagram' | 'load-failed' | 'invalid-template';
  readonly message: string;
  /** A load failure after every retry: the element shows Retry, and retries
   *  by itself when the browser comes back online. */
  readonly retryable: boolean;
}
/** Dispatched when the page renders a diagram below its native size (an ancestor
 *  transform or zoom): touch targets may be under 44 x 44 CSS px. Development aid. */
export interface DiagramWarningEventDetail {
  readonly diagram: string;
  readonly reason: 'undersized';
  /** Rendered CSS px per drawing unit (1 = native). */
  readonly scale: number;
  readonly message: string;
}
export interface DiagramControlsEventDetail {
  readonly for: string;
}

/** Every event the elements dispatch. All bubble and are composed. */
export interface C2RDiagramEventMap {
  'c2r-change': CustomEvent<DiagramChangeEventDetail>;
  'c2r-pause': CustomEvent<DiagramPauseEventDetail>;
  'c2r-ready': CustomEvent<DiagramReadyEventDetail>;
  'c2r-error': CustomEvent<DiagramErrorEventDetail>;
  'c2r-warning': CustomEvent<DiagramWarningEventDetail>;
  'c2r-controls': CustomEvent<DiagramControlsEventDetail>;
}

/** Tag names used by define(); override to avoid clashes or run two versions side by side. */
export interface DefineOptions {
  readonly diagram?: string;
  readonly controls?: string;
}

/** What define() did with one tag. It never throws.
 *  - defined          registered now
 *  - already-defined  this copy registered it before (define() is idempotent)
 *  - other-version    another copy of this package owns the tag (two bundles on one page)
 *  - conflict         an unrelated element owns the tag: pick another name
 *  - invalid          not a valid custom element name */
export type DefineStatus = 'defined' | 'already-defined' | 'other-version' | 'conflict' | 'invalid';

export interface DefineResult {
  readonly diagram: string;
  readonly controls: string;
  readonly status: { readonly diagram: DefineStatus; readonly controls: DefineStatus };
}

/** Settings for this copy of the package: configure({ base }). Module state, not
 *  a global, so two copies on one page (micro-frontends) never see each other's. */
export interface C2RConfig {
  /** Where the lazy modules live (a URL or import-map prefix ending in "/").
   *  Default: next to the core module, which is right unless a CDN or bundler
   *  moved them. */
  readonly base?: string;
}

/** A snapshot of what the elements hold page-wide (C2RDiagramElement.diagnostics()).
 *  With no diagram on the page, every number is 0 and langObserver is false. */
export interface C2RDiagnostics {
  /** Connected diagrams. */
  readonly instances: number;
  /** Listeners on shared targets (document, window, media queries), all instances. */
  readonly listeners: number;
  /** Resize and intersection observers, all instances. */
  readonly observers: number;
  /** Pending animation frames. */
  readonly frames: number;
  /** Elements subscribed to lang changes. */
  readonly langWatchers: number;
  /** The one shared MutationObserver for lang attributes is connected. */
  readonly langObserver: boolean;
  /** Lazy module loads in flight (including retry back-off). */
  readonly pendingLoads: number;
}

declare global {
  // Typed listeners on any element and on document: el.addEventListener('c2r-change', e => e.detail.active)
  interface HTMLElementEventMap extends C2RDiagramEventMap {}
  interface DocumentEventMap extends C2RDiagramEventMap {}
}

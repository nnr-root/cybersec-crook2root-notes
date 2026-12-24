/* ==========================================================================
   <c2r-diagram>: the element shell.

     <c2r-diagram id="frame" diagram="eth" treatment="interactive"></c2r-diagram>

   Attributes
     diagram     registry key (eth | tcp | mem | net | xor | any registered key)
     treatment   static | interactive | animated                 (default static)
     territory   foundations | offensive | deep                  (default: page accent)
     active      selected field (interactive; reflected, two-way)
     paused      animated: show the resting frame                 (WCAG 2.2.2)
     motion      "off": always the resting frame · "raf": drive the clock from
                 requestAnimationFrame even where @property works
     controls    auto | inline | none: the built-in field bar
     lang        UI language (else the nearest [lang] ancestor)

   Slots (visible labels; attribute-borne strings come from message bundles)
     idle-text · hint · clear-label · pause-label

   The shell is the whole of the core bundle: lifecycle, loading, messages
   and events. Everything a particular diagram needs arrives with it: its
   drawing and stylesheet (arch/<key>), the runtime (sanitiser, shared drawing
   styles, layout upkeep), and the interaction or animation module for its
   treatment. A page of static diagrams never downloads the keyboard logic or
   the motion clock.

   Lifecycle guarantees (each covered by test_component.py)
     - Every resource outside the element's own nodes is held by a Scope:
       one per connection (#conn) and one per mounted drawing (#live).
       disconnectedCallback disposes both; diagnostics() shows the totals.
     - A render is abortable (#run). Removing the element, or changing its
       diagram or treatment, while chunks are in flight aborts it: the late
       result touches no DOM, dispatches no event and holds no reference to
       the element. Reconnecting starts a fresh render.
     - A chunk that fails after its retries (load.ts) shows the error with a
       Retry button; the element also retries by itself when the browser
       comes back online, or when it is re-attached.
     - lang is reactive: the element's own attribute, any ancestor's, and
       <html lang> (one shared MutationObserver, i18n.ts).
   ========================================================================== */
import CHROME from '../styles/chrome.css';
import { h } from './dom.js';
import { format, langObserving, langOf, messagesFor, watchLang } from './i18n.js';
import { KIT } from './kit.js';
import { lazy } from './load.js';
import { indexEntry, loadDiagram } from './registry.js';
import { LIVE, Scope, until } from './scope.js';
import { adopt } from './styles.js';
import { TREATMENTS } from '../types/index.js';
import type { AnyController, TreatmentModule } from './contracts.js';
import type {
  C2RDiagnostics, C2RDiagramEventMap, C2RMessages, ChangeSource, DiagramErrorEventDetail,
  DiagramSchema, FieldMeta, MotionMode, Treatment,
} from '../types/index.js';

type Runtime = typeof import('./runtime.js');

/** Marks classes from any copy of this package, so define() can tell "another
 *  version of us" from an unrelated element that took the tag. */
export const BRAND: unique symbol = Symbol.for('c2r.diagram') as never;

const REDUCED: MediaQueryList | null =
  typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : null;

/* Instance ids: a per-page random salt and a counter. Unique for the life of the
   page with nothing stored, so nothing grows as instances come and go. */
let salt = '';
let issued = 0;
function nextUid(): string {
  // getRandomValues works in insecure contexts, unlike randomUUID.
  salt ||= (crypto.getRandomValues(new Uint32Array(1))[0] ?? 0).toString(36);
  return `c2r-${salt}-${(++issued).toString(36)}`;
}

type LoadState = 'idle' | 'loading' | 'ready' | 'error';
type Failure = { readonly key: string; readonly reason: DiagramErrorEventDetail['reason']; readonly cause: string };
/** 'load-failed' -> 'loadFailed': the error's message key. */
const messageKey = (r: Failure['reason']): 'unknownDiagram' | 'loadFailed' | 'invalidTemplate' =>
  r.replace(/-(\w)/g, (_, c: string) => c.toUpperCase()) as never;

export class C2RDiagramElement extends HTMLElement {
  static readonly observedAttributes = ['diagram', 'treatment', 'active', 'paused', 'motion', 'controls', 'lang'];
  static readonly [BRAND] = true;
  static readonly #instances = new Set<C2RDiagramElement>();

  /** What the elements hold right now, page-wide: connected instances, and the
   *  listeners, observers, frames, lang subscriptions and loads behind them.
   *  All zero (and langObserver false) once no diagram or control is on the
   *  page and no load is in flight. */
  static diagnostics(): C2RDiagnostics {
    return { instances: C2RDiagramElement.#instances.size, ...LIVE, langObserver: langObserving() };
  }

  /** Pause (resting frame) or resume every connected animated diagram. */
  static pauseAll(paused = true): void {
    for (const d of C2RDiagramElement.#instances) if (d.treatment === 'animated') d.paused = paused;
  }

  readonly #shadow: ShadowRoot;
  readonly #uid = nextUid();
  #state: LoadState = 'idle';
  #schema: DiagramSchema | null = null;
  #ctl: AnyController | null = null;
  #view: ReturnType<Runtime['render']>['view'] | null = null;
  #messages: Partial<C2RMessages> | undefined;
  #conn: Scope | null = null;             // this connection: page-level listeners, lang
  #live: Scope | null = null;             // the mounted drawing (or the error's online listener)
  #run: AbortController | null = null;    // the render in flight
  #failure: Failure | null = null;
  #lang = '';
  #refocus = false;

  constructor() {
    super();
    this.#shadow = this.attachShadow({ mode: 'open' });
    adopt(this.#shadow, [CHROME]);
  }

  /* ---- lifecycle ---------------------------------------------------------------- */
  connectedCallback(): void {
    C2RDiagramElement.#instances.add(this);
    const scope = this.#conn = new Scope();
    watchLang(scope, (bundle) => { if (bundle || langOf(this) !== this.#lang) this.#text(); });
    if (this.#state === 'ready') { this.#attach(); this.#text(); }
    else if (this.#state === 'idle' || this.#failure?.reason === 'load-failed') void this.#render();
  }

  disconnectedCallback(): void {
    C2RDiagramElement.#instances.delete(this);
    this.#conn?.dispose();
    this.#conn = null;
    this.#detach();
    if (this.#state === 'loading') {       // abandon the render: it must not touch a detached element
      this.#run?.abort();
      this.#state = 'idle';
    }
  }

  attributeChangedCallback(name: string, oldValue: string | null, value: string | null): void {
    if (oldValue === value) return;
    switch (name) {
      case 'diagram':
      case 'treatment':
        this.reload();
        break;
      case 'active':   // the controller reflects its selection here: equal means nothing to do
        if (this.#ctl?.kind === 'interactive' && this.#ctl.active !== value) this.#ctl.select(value, 'attribute');
        break;
      case 'paused':
      case 'motion':
        this.#animated()?.update();
        break;
      case 'controls':
        if (this.#ctl?.kind === 'interactive') this.#ctl.syncFieldBar();
        break;
      case 'lang':
        this.#text();
        break;
    }
  }

  /* ---- public API ------------------------------------------------------------------ */
  get treatment(): Treatment {
    const t = this.getAttribute('treatment');
    return (TREATMENTS as readonly string[]).includes(t ?? '') ? (t as Treatment) : 'static';
  }
  set treatment(t: Treatment) { this.setAttribute('treatment', t); }
  get diagram(): string { return this.getAttribute('diagram') ?? ''; }
  set diagram(key: string) { this.setAttribute('diagram', key); }
  /** The diagram's name, once it has loaded. */
  get name(): string { return this.#schema?.name ?? ''; }
  /** The interactive fields, once the diagram has loaded. */
  get fields(): readonly FieldMeta[] { return this.#schema?.interactive.fields ?? []; }
  get active(): string | null { return this.#ctl?.kind === 'interactive' ? this.#ctl.active : null; }
  set active(key: string | null) { this.select(key, 'property'); }
  get paused(): boolean { return this.hasAttribute('paused'); }
  set paused(v: boolean) { this.toggleAttribute('paused', v); }
  get motionMode(): MotionMode { return this.#animated()?.mode ?? 'rest'; }
  get ready(): boolean { return this.#state === 'ready'; }

  /** Per-instance message overrides (merged over the locale bundle). */
  get messages(): C2RMessages { return messagesFor(langOf(this), this.#messages); }
  set messages(m: Partial<C2RMessages> | undefined) { this.#messages = m; this.#text(); }

  toggle(key: string, source: ChangeSource = 'api'): void {
    this.select(this.active === key ? null : key, source);
  }
  select(key: string | null, source: ChangeSource = 'api'): void {
    if (this.#ctl?.kind === 'interactive') this.#ctl.select(key, source);
  }
  clear(source: ChangeSource = 'api'): void {
    if (this.#ctl?.kind === 'interactive') this.#ctl.clear(source);
  }
  /** Render again from the registry (after a load error, or to pick up a
   *  re-registered diagram). Detached, it renders on the next connect. */
  reload(): void {
    if (this.isConnected) void this.#render();
    else { this.#run?.abort(); this.#state = 'idle'; }
  }

  /* ---- render ------------------------------------------------------------------------ */
  async #render(): Promise<void> {
    this.#run?.abort();
    const run = this.#run = new AbortController();
    this.#teardown();
    const key = this.diagram;
    const treatment = this.treatment;
    const entry = indexEntry(key);
    if (!entry) { this.#fail(key, 'unknown-diagram', ''); return; }
    this.#state = 'loading';

    // Reserve the drawing's exact box while its chunk loads: no layout shift.
    const [w, ht] = entry.sizes[treatment];
    const placeholder = h('div', { class: 'ph' });   // the frame is aria-busy until the drawing arrives
    placeholder.style.setProperty('--vbw', String(w));
    placeholder.style.setProperty('--vbh', String(ht));
    const scroller = h('div', { class: 'scroller', part: 'scroller' }, placeholder);
    const stage = h('div', { class: 'stage', 'data-arch': entry.arch, 'data-treatment': treatment }, scroller);
    const frame = h('div', { class: 'frame', part: 'frame', 'aria-busy': 'true', tabindex: this.#refocus ? -1 : null }, stage);
    this.#shadow.replaceChildren(frame);
    adopt(this.#shadow, [CHROME]);

    // The drawing, the runtime and the treatment's behaviour load in parallel,
    // each with retries. until() lets go of this element if it is aborted.
    let schema: DiagramSchema;
    let rt: Runtime;
    let mod: TreatmentModule | null;
    try {
      [schema, rt, mod] = await until(Promise.all([
        loadDiagram(key),
        lazy<Runtime>('runtime'),
        treatment === 'static' ? null : lazy<TreatmentModule>(treatment),
      ]), run.signal);
    } catch (e) {
      if (!run.signal.aborted) this.#fail(key, 'load-failed', e);
      return;
    }
    if (run.signal.aborted) return;       // detached or superseded: touch nothing

    try {
      ({ ctl: this.#ctl, view: this.#view } = rt.render({
        host: this, uid: this.#uid, key, treatment, schema, mod, placeholder, shadow: this.#shadow, chrome: CHROME,
        kit: KIT, frame, stage, scroller, reduced: REDUCED,
      }));
    } catch (e) {
      this.#fail(key, 'invalid-template', e);
      return;
    }
    this.#schema = schema;
    frame.removeAttribute('aria-busy');
    this.#state = 'ready';
    this.#lang = langOf(this);
    this.#attach();
    if (this.#refocus) { this.#refocus = false; frame.focus(); }   // Retry had focus: keep it in the diagram

    const initial = this.getAttribute('active');
    if (initial) this.select(initial, 'attribute');
    this.#emit('c2r-ready', { id: this.id, diagram: key, treatment });
  }

  #fail(key: string, reason: Failure['reason'], cause: unknown): void {
    this.#teardown();
    this.#state = 'error';
    this.#failure = { key, reason, cause: String((cause as Error | null)?.message ?? cause) };
    const message = this.#paintError();
    if (reason === 'load-failed' && this.#conn) {
      // Back online: try again without being asked. Released by the next render.
      (this.#live = new Scope()).on(window, 'online', () => this.reload());
    }
    this.#emit('c2r-error', { diagram: key, reason, message, retryable: reason === 'load-failed' });
  }

  /** (Re)draw the error in the current language; returns its text. */
  #paintError(): string {
    const f = this.#failure;
    if (!f) return '';
    const msg = this.messages;
    const text = format(msg[messageKey(f.reason)], { key: f.key, reason: f.cause });
    const p = h('p', { class: 'error', part: 'error' }, text);
    if (f.reason === 'load-failed') {
      const retry = h('button', { type: 'button', class: 'btn', part: 'retry' }, msg.retry);
      retry.addEventListener('click', () => { this.#refocus = true; this.reload(); });
      p.append(' ', retry);
    }
    this.#shadow.replaceChildren(p);
    adopt(this.#shadow, [CHROME]);
    if (this.#refocus) { this.#refocus = false; p.querySelector('button')?.focus(); }   // Retry failed again: keep focus on it
    return text;
  }

  #teardown(): void {
    this.#detach();
    this.#ctl = null;
    this.#view = null;
    this.#schema = null;
    this.#failure = null;
  }

  /** Mount-level resources: a fresh scope per attach, disposed on detach or re-render. */
  #attach(): void {
    this.#detach();
    const scope = this.#live = new Scope();
    this.#view?.attach(scope);
    this.#ctl?.attach(scope);
  }

  #detach(): void {
    this.#live?.dispose();
    this.#live = null;
  }

  #animated(): Extract<AnyController, { kind: 'animated' }> | null {
    return this.#ctl?.kind === 'animated' ? this.#ctl : null;
  }

  /** Locale or bundle changed: re-render every UI string in place. */
  #text(): void {
    this.#lang = langOf(this);
    if (this.#state === 'error') { this.#paintError(); return; }
    if (this.#state !== 'ready') return;
    const msg = this.messages;
    this.#ctl?.text(msg);
    this.#view?.text(msg);
  }

  #emit<K extends keyof C2RDiagramEventMap>(type: K, detail: C2RDiagramEventMap[K]['detail']): void {
    this.dispatchEvent(new CustomEvent(type, { bubbles: true, composed: true, detail }));
  }
}

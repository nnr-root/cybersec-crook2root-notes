/* ==========================================================================
   The motion clock.

   Every timed element derives its state from one number, --c2r-t (0 -> 1 per
   cycle), through CSS math in c2r-diagram.css. How that number advances is
   decided here, per instance:

     css   @property is available: one CSS animation interpolates it.
     raf   no @property (Firefox < 128, Safari < 16.4, older WebViews): an
           unregistered custom property only animates in discrete jumps, so a
           requestAnimationFrame loop writes it instead. Same CSS, same frames.
     rest  motion not allowed, or no clock at all: the complete resting frame.

   Both moving modes stop while the diagram is offscreen or the tab is hidden,
   and freeze while the pointer is over the drawing. Every listener, the
   IntersectionObserver and every animation frame are taken through the
   instance's Scope, so disconnecting the element stops the clock.
   ========================================================================== */
import type { Scope } from './scope.js';
import type { MotionMode } from '../types/index.js';

let registered: boolean | undefined;

/** Register --c2r-t once per document. @property rules inside shadow roots are
 *  ignored by browsers, so this must happen from script. */
export function clockRegistered(): boolean {
  if (registered !== undefined) return registered;
  const css = globalThis.CSS as (typeof CSS & { registerProperty?: (d: PropertyDefinition) => void }) | undefined;
  if (typeof css?.registerProperty !== 'function') return (registered = false);
  try {
    css.registerProperty({ name: '--c2r-t', syntax: '<number>', inherits: true, initialValue: '0' });
    registered = true;
  } catch (e) {
    registered = e instanceof DOMException && e.name === 'InvalidModificationError';   // already registered
  }
  return registered;
}

/** The CSS maths the timelines need. Every engine that can run this element's
 *  syntax (ES2022 private fields) has these, but the check is cheap. */
function mathSupported(): boolean {
  return typeof CSS !== 'undefined' && CSS.supports('opacity', 'clamp(0, min(1, 2), 1)');
}

function durationMs(value: string, fallback: number): number {
  const m = /^\s*(-?[\d.]+)\s*(ms|s)\s*$/.exec(value);
  if (!m || m[1] === undefined) return fallback;
  const n = parseFloat(m[1]) * (m[2] === 's' ? 1000 : 1);
  return Number.isFinite(n) && n > 0 ? n : fallback;
}

export interface MotionHost {
  /** Motion is allowed right now (not paused, not reduced, not motion="off"). */
  readonly allowed: () => boolean;
  /** Called when the effective mode changes. */
  readonly onChange: (mode: MotionMode) => void;
  /** Use the requestAnimationFrame clock even where @property works (motion="raf"). */
  readonly raf: () => boolean;
}

export class MotionDriver {
  readonly #stage: HTMLElement;
  readonly #host: MotionHost;
  #mode: MotionMode = 'rest';
  #scope: Scope | null = null;
  /** Cancels the pending frame (raf mode), or null. */
  #cancel: (() => void) | null = null;
  #elapsed = 0;
  #last = 0;
  #cycle = 9000;
  #onscreen = true;
  #hovered = false;

  constructor(stage: HTMLElement, host: MotionHost) {
    this.#stage = stage;
    this.#host = host;
  }

  get mode(): MotionMode { return this.#mode; }

  /** Take listeners, the observer and frames through `scope`; disposing it stops
   *  everything (there is no stop()). Called on every attach. */
  start(scope: Scope): void {
    this.#scope = scope;
    this.#cancel = null;
    this.#hovered = false;
    this.#onscreen = true;
    scope.on(document, 'visibilitychange', () => this.#tick());
    scope.on(this.#stage, 'pointerenter', () => { this.#hovered = true; this.#tick(); });
    scope.on(this.#stage, 'pointerleave', () => { this.#hovered = false; this.#tick(); });
    if (typeof IntersectionObserver === 'function') {
      scope.observe(new IntersectionObserver((entries) => {
        this.#onscreen = entries.some((e) => e.isIntersecting);
        this.#tick();
      })).observe(this.#stage);
    }
    this.update();
  }

  /** Re-decide the mode (after paused / motion / reduced-motion changes). */
  update(): void {
    const next: MotionMode = !this.#host.allowed() || !mathSupported() ? 'rest'
      : clockRegistered() && !this.#host.raf() ? 'css' : 'raf';
    if (next !== this.#mode) {
      this.#mode = next;
      this.#stage.dataset['motion'] = next;
      if (next !== 'raf') this.#stage.style.removeProperty('--c2r-t');
      if (next === 'raf') { this.#elapsed = 0; this.#last = 0; this.#cycle = this.#measure(); }
      this.#host.onChange(next);
    } else {
      this.#stage.dataset['motion'] = next;
    }
    this.#tick();
  }

  /** Cycle length from the same custom properties the CSS mode uses; read once, not per frame. */
  #measure(): number {
    const cs = getComputedStyle(this.#stage);
    const steps = parseFloat(cs.getPropertyValue('--steps')) || 3;
    return durationMs(cs.getPropertyValue('--c2r-step-duration'), 3000) * steps;
  }

  #tick(): void {
    const running = this.#onscreen && !document.hidden;
    this.#stage.toggleAttribute('data-offscreen', !running);   // pauses the css mode
    if (this.#mode !== 'raf' || !running || this.#hovered) {
      this.#cancel?.();
      this.#cancel = null;
      this.#last = 0;
      return;
    }
    this.#cancel ??= this.#next();
  }

  /** One tracked frame; a disposed scope schedules nothing. */
  #next(): (() => void) | null {
    return this.#scope?.frame((t) => this.#loop(t)) ?? null;
  }

  #loop(now: number): void {
    if (this.#last !== 0) this.#elapsed += Math.min(now - this.#last, 100);   // no jump after a stall
    this.#last = now;
    this.#stage.style.setProperty('--c2r-t', ((this.#elapsed % this.#cycle) / this.#cycle).toFixed(4));
    this.#cancel = this.#next();
  }
}

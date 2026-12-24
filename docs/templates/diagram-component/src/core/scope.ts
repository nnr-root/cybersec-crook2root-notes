/* ==========================================================================
   Scope: every resource an instance holds outside its own nodes.

   An element opens one Scope when it connects and disposes it when it
   disconnects. Anything that can outlive the element's subtree goes through
   it: listeners on shared targets (document, window, a MediaQueryList),
   observers, animation frames. Treatment modules receive the scope in
   attach() and have no other way to acquire such resources, so disposal is
   one call and cannot miss anything.

   Listeners on nodes the instance owns (its SVG, its buttons) are not
   scoped: they are collected with the nodes.

   LIVE counts what every scope on the page holds right now. The
   C2RDiagramElement.diagnostics() snapshot exposes it, and the test suite
   checks it returns to zero after any number of attach/detach cycles.
   ========================================================================== */

type Kind = 'listeners' | 'observers' | 'frames';

/** Page-wide totals: what live scopes hold, elements subscribed to lang
 *  changes (i18n.ts) and module loads in flight (load.ts). Read through
 *  C2RDiagramElement.diagnostics(). */
export const LIVE = { listeners: 0, observers: 0, frames: 0, langWatchers: 0, pendingLoads: 0 };

export class Scope {
  readonly #ac = new AbortController();
  readonly #held = new Set<() => void>();

  /** Aborted on dispose: pass it to fetch, to awaited loads, to anything abortable. */
  get signal(): AbortSignal { return this.#ac.signal; }

  /** Register a release callback; returns it, so the caller can release early. */
  hold(kind: Kind | null, release: () => void): () => void {
    let live = !this.signal.aborted;
    const drop = (): void => {
      if (!live) return;
      live = false;
      if (kind) LIVE[kind]--;
      this.#held.delete(drop);
      release();
    };
    if (!live) { release(); return drop; }
    if (kind) LIVE[kind]++;
    this.#held.add(drop);
    return drop;
  }

  /** addEventListener, removed on dispose. */
  on(target: EventTarget, type: string, fn: (e: Event) => void, options?: AddEventListenerOptions): void {
    // With an aborted signal addEventListener adds nothing, and hold() counts nothing.
    target.addEventListener(type, fn, { ...options, signal: this.signal });
    this.hold('listeners', () => {});   // the abort signal removes it
  }

  /** Track an observer; disconnected on dispose. */
  observe<O extends { disconnect(): void }>(o: O): O {
    this.hold('observers', () => o.disconnect());
    return o;
  }

  /** requestAnimationFrame, cancelled on dispose. Returns a cancel function. */
  frame(cb: FrameRequestCallback): () => void {
    let id = 0;
    const drop = this.hold('frames', () => cancelAnimationFrame(id));
    if (!this.signal.aborted) id = requestAnimationFrame((t) => { drop(); cb(t); });
    return drop;
  }

  /** Release everything. Safe to call twice. */
  dispose(): void {
    this.#ac.abort();
    for (const drop of [...this.#held]) drop();
  }
}

type Slot<T> = { s: readonly [(v: T) => void, (e: unknown) => void] | null };

/** Await a promise unless the signal aborts first. On abort the result is
 *  dropped without holding the awaiting code: the pending promise keeps only
 *  an emptied slot, so a detached element can be collected while a shared
 *  module load is still in flight.
 *
 *  The slot is wired in its own function on purpose: closures there capture
 *  nothing else. Capturing the signal would retain the element: the signal
 *  holds its abort reason, a DOMException whose stack trace records the
 *  caller of abort() (disconnectedCallback) with its receiver, the element.
 *  Found with a heap snapshot; test_component.py guards it. */
export function until<T>(p: Promise<T>, signal: AbortSignal): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const slot: Slot<T> = { s: [resolve, reject] };
    wire(p, slot);
    const abort = (): void => { slot.s?.[1](signal.reason); slot.s = null; };
    if (signal.aborted) abort(); else signal.addEventListener('abort', abort, { once: true });
  });
}

function wire<T>(p: Promise<T>, slot: Slot<T>): void {
  p.then((v) => slot.s?.[0](v), (e: unknown) => slot.s?.[1](e));
}

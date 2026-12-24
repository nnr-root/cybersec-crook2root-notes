/* ==========================================================================
   <c2r-diagram-controls for="id" label="…" clear-label="…">
   One toggle per field of the target diagram plus Clear; light DOM, so the
   page styles it. This class is only a shell: the behaviour is controls() in
   the runtime module, which is loaded (and retried) by the diagram itself
   before the diagram is ready, and the controls only render for a ready
   diagram. Everything the controls hold on the page lives in one Scope per
   connection, including a pending runtime load.
   ========================================================================== */
import { BRAND } from './c2r-diagram.js';
import { KIT } from './kit.js';
import { lazy } from './load.js';
import { Scope, until } from './scope.js';

type Runtime = typeof import('./runtime.js');

export class C2RControlElement extends HTMLElement {
  static readonly observedAttributes = ['for', 'label', 'clear-label', 'lang'];
  static readonly [BRAND] = true;
  #scope: Scope | null = null;
  #render: (() => void) | null = null;

  connectedCallback(): void {
    const scope = this.#scope = new Scope();
    const start = (): void => {
      until(lazy<Runtime>('runtime'), scope.signal).then(
        (rt) => { this.#render = rt.controls(this, scope, KIT); },
        // Not loaded (offline, or detached meanwhile): try again when a diagram
        // is ready, which means the runtime has arrived.
        () => scope.on(document, 'c2r-ready', start, { once: true }));
    };
    start();
  }

  disconnectedCallback(): void {
    this.#scope?.dispose();
    this.#scope = this.#render = null;
  }

  attributeChangedCallback(): void {
    this.#render?.();
  }
}

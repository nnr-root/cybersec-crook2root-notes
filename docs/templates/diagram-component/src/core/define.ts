/* Manual, idempotent registration that never throws. Importing the core has
   no side effects; calling define() is what puts the elements on the page.

   Tag collisions are expected in real pages (two bundles that both include
   this package, a framework that already owns <c2r-diagram>, a typo), so
   define() reports what happened for each tag instead of throwing:

     const { status } = define({ diagram: 'lesson-diagram' });
     if (status.diagram !== 'defined' && status.diagram !== 'already-defined') …

   Anything other than defined / already-defined is also logged once with
   console.warn. Custom names subclass the element, since a class can back
   one tag only. define() adds no listeners: bound page controls are handled
   by each interactive instance, inside its own scope. */
import { BRAND, C2RDiagramElement } from './c2r-diagram.js';
import { C2RControlElement } from './c2r-controls.js';
import type { DefineOptions, DefineResult, DefineStatus } from '../types/index.js';

function register(name: string, Base: CustomElementConstructor): DefineStatus {
  let status: DefineStatus;
  const owner = (): DefineStatus | null => {
    const C = customElements.get(name);
    return !C ? null
      : C === Base || C.prototype instanceof Base ? 'already-defined'
      : (C as unknown as Record<symbol, unknown>)[BRAND] ? 'other-version' : 'conflict';
  };
  try {
    status = owner() ?? (customElements.define(name, Base), 'defined');
  } catch {
    // The class already backs another tag (NotSupportedError): a subclass can take this one.
    try { customElements.define(name, class extends (Base as typeof HTMLElement) {}); status = 'defined'; }
    catch { status = owner() ?? 'invalid'; }
  }
  if (status !== 'defined' && status !== 'already-defined') {
    console.warn(`[c2r] <${name}> not registered: ${status}`);
  }
  return status;
}

/** Register the elements. Never throws; see DefineStatus for each outcome. Safe to call more than once. */
export function define(options: DefineOptions = {}): DefineResult {
  const diagram = options.diagram ?? 'c2r-diagram';
  const controls = options.controls ?? 'c2r-diagram-controls';
  return {
    diagram, controls,
    status: { diagram: register(diagram, C2RDiagramElement), controls: register(controls, C2RControlElement) },
  };
}

/* ==========================================================================
   Runtime: the lazy module every rendered diagram needs, whatever its
   treatment. Loaded in parallel with the drawing, so it costs no round trip:

     render()      sanitise and stamp the drawing (sanitize.ts), translate
                   it, adopt the shared drawing styles (view.css + engine.css),
                   put it in place of the placeholder, mount the treatment
     translation   every text node and aria-label in the drawing is looked up
                   in the current bundle's diagrams[key] dictionary by its
                   English source, now and on every language change; card,
                   status and control text go through Mount.t
     view()        layout upkeep: horizontal overflow, and the touch-target
                   scale guard
     controls()    the behaviour of <c2r-diagram-controls> (whose core class
                   is a shell): it only ever renders for a diagram that is
                   ready, so the runtime is already loaded by then

   Scale guard. The drawing never renders below its native size (1 drawing
   unit = 1 CSS px; chrome.css clamps interactive --min-scale to >= 1), so a 44-unit
   hit area is >= 44 CSS px however narrow the container. What CSS cannot see
   is an ancestor that shrinks the element after layout: a transform: scale()
   or zoom on a wrapper. view() measures the ratio of rendered to laid-out
   width; below 1 it widens the drawing by the inverse (--c2r-fit), so hit
   areas are back to >= 44 px on screen and the drawing scrolls, marks the
   stage data-undersized, and reports it once with a c2r-warning event.
   ========================================================================== */
import VIEW from '../styles/view.css';
import ENGINE from '../styles/engine.css';
import { instantiate } from './sanitize.js';

/* The public '@crook2root/diagram/sanitize' entry re-exports these from this
   very file, so a page that uses both the element and the sanitiser runs one
   module instance and creates the Trusted Types policy "c2r-diagram" once
   (a second createPolicy with the same name is refused unless the page's CSP
   says 'allow-duplicates'). */
export { instantiate, parseTemplate, stampIds, TemplateError, UID_TOKEN } from './sanitize.js';
export type { SanitizeReport } from './sanitize.js';
import type { AnyController, Kit, Mount, RenderContext } from './contracts.js';
import type { Scope } from './scope.js';
import type { C2RMessages, DiagramDictionary, FieldMeta } from '../types/index.js';

/** Everything the drawing needs beyond the core sheet: theme remainder + engine. */
export const engine = VIEW + ENGINE;

/** A diagram string in the dictionary's language, else as it is. The lookup is by
 *  the trimmed source; surrounding whitespace (between runs) is kept. */
export function tr(dict: DiagramDictionary | undefined, source: string): string {
  const key = source.trim();
  const v = dict?.[key];
  return v === undefined ? source : source.replace(key, () => v);
}

/** Every translatable string in a drawing: text nodes (labels, <title>, <desc>)
 *  and aria-label values, each with its English source, recorded once. */
type Word = readonly [node: Node, source: string, attr: boolean];
function words(root: Node, out: Word[] = []): Word[] {
  for (const n of root.childNodes) {
    if (n.nodeType === Node.TEXT_NODE) {
      if ((n as Text).data.trim()) out.push([n, (n as Text).data, false]);
    } else if (n.nodeType === Node.ELEMENT_NODE) {
      const label = (n as Element).getAttribute('aria-label');
      if (label) out.push([n, label, true]);
      words(n, out);
    }
  }
  return out;
}

/** Build the drawing into the element's placeholder and mount its treatment.
 *  Throws (TemplateError) if the template does not survive sanitising. */
export function render(c: RenderContext): { readonly ctl: AnyController | null; readonly view: View } {
  const t = c.schema[c.treatment];
  const svg = instantiate(`${c.key}/${c.treatment}`, t.svg, c.uid);
  const { host, key } = c;
  const list = words(svg);
  const retext = (msg: C2RMessages): void => {
    const dict = msg.diagrams?.[key];
    for (const [n, source, attr] of list) {
      const v = tr(dict, source);
      if (attr) (n as Element).setAttribute('aria-label', v);
      else if ((n as Text).data !== v) (n as Text).data = v;
    }
  };
  retext(host.messages);                         // in the right language before it is shown
  c.kit.adopt(c.shadow, [c.chrome, engine, ...(c.mod ? [c.mod.styles] : []), ...c.schema.styles]);
  svg.style.setProperty('--vbw', String(t.width));
  c.placeholder.replaceWith(svg);
  const m: Mount = {
    ...c, svg, name: c.schema.name, narrowTargets: c.schema.narrowTargets,
    messages: () => host.messages,
    t: (s) => tr(host.messages.diagrams?.[key], s),
    emit: (type, detail) => host.dispatchEvent(new CustomEvent(type, { bubbles: true, composed: true, detail })),
    // The element ignores an `active` change that matches the selection, so this does not re-enter select().
    reflect: (k) => { if (k) host.setAttribute('active', k); else host.removeAttribute('active'); },
  };
  return { ctl: c.mod ? c.mod.mount(m, t as never) : null, view: view(m, retext) };
}

export interface View {
  attach(scope: Scope): void;
  text(msg: C2RMessages): void;
}

export function view(m: Mount, retext: (msg: C2RMessages) => void): View {
  const { host, scroller: s, svg, stage, treatment } = m;
  let warned = false;

  const atEnd = (): void => { s.toggleAttribute('data-at-end', s.scrollLeft + s.clientWidth >= s.scrollWidth - 1); };
  s.addEventListener('scroll', atEnd, { passive: true });   // own node: collected with it

  const label = (msg: C2RMessages): void => {
    const over = s.hasAttribute('data-overflow');
    if (over && treatment !== 'interactive') {
      // A scrollable region with nothing focusable in it must itself be focusable.
      s.tabIndex = 0;
      s.setAttribute('role', 'region');
      s.setAttribute('aria-label', m.kit.format(msg.scrollRegion, { name: tr(msg.diagrams?.[m.key], m.name) }));
    } else {
      s.removeAttribute('tabindex');
      s.removeAttribute('role');
      s.removeAttribute('aria-label');
    }
  };

  /** Rendered CSS px per laid-out CSS px: < 1 when an ancestor transform or zoom shrinks us. */
  const guard = (): void => {
    if (treatment !== 'interactive') return;
    const laid = svg.clientWidth;
    const shown = svg.getBoundingClientRect().width;
    if (laid === 0 || shown === 0) return;                        // hidden: nothing to measure
    const ratio = shown / laid;
    const small = ratio < 0.995;
    if (small) stage.style.setProperty('--c2r-fit', String(Math.ceil((1 / ratio) * 1000) / 1000));
    else stage.style.removeProperty('--c2r-fit');
    stage.toggleAttribute('data-undersized', small);
    if (small && !warned) {
      warned = true;
      const message = `<${host.localName} diagram="${m.key}"> is drawn at ${Math.round(ratio * 100)}% by an ancestor transform or zoom; widened so touch targets stay >= 44 CSS px.`;
      console.warn(`[c2r] ${message}`);
      m.emit('c2r-warning', { diagram: m.key, reason: 'undersized', scale: ratio, message });
    }
  };

  const check = (): void => {
    guard();
    s.toggleAttribute('data-overflow', s.scrollWidth > s.clientWidth + 1);
    atEnd();
    label(m.messages());
  };

  return {
    attach(scope) {
      scope.observe(new ResizeObserver(check)).observe(s);
      check();
    },
    text(msg) { retext(msg); label(msg); },
  };
}

/** The part of a diagram that page controls read. */
interface Target {
  readonly diagram: string; readonly fields: readonly FieldMeta[]; readonly name: string; readonly active: string | null;
}

/** <c2r-diagram-controls for="id">: one toggle per field of the target diagram, plus
 *  Clear. Renders synchronously from the connected target (nothing loads, so
 *  nothing can arrive after the element leaves the page); re-renders when the
 *  target becomes ready, when bundles change and when its language changes.
 *  Page listeners and the lang subscription are held by `scope`. Clicks are
 *  handled by the interactive diagram itself (data-c2r-for), which also keeps
 *  every bound button's aria-pressed current. Returns the re-render function. */
export function controls(el: HTMLElement, scope: Scope, kit: Kit): () => void {
  const { h, format, langOf, messagesFor } = kit;
  let lang = '';
  const render = (): void => {
    const id = el.getAttribute('for') ?? '';
    const d = (id ? document.getElementById(id) : null) as Partial<Target> | null;
    const fields = d?.fields ?? [];               // [] until the diagram is ready (or not a diagram)
    const msg = messagesFor(lang = langOf(el));
    const dict = msg.diagrams?.[d?.diagram ?? ''];     // the controls' own language, not the diagram's
    const button = (key: string, label: string, cls = ''): HTMLButtonElement => h('button', {
      type: 'button', class: `c2r-control${cls}`, 'data-c2r-for': id, 'data-c2r-key': key,
      'aria-pressed': key ? String(key === d?.active) : null,
    }, label);
    el.replaceChildren(...(fields.length ? [h('div', {
      role: 'group', class: 'c2r-controls',
      'aria-label': el.getAttribute('label') ?? format(msg.fieldsLabel, { name: tr(dict, d?.name ?? '') }),
    }, ...fields.map((f) => button(f.key, tr(dict, f.label))),
       button('', el.getAttribute('clear-label') ?? msg.clear, ' c2r-clear'))] : []));
    if (fields.length) el.dispatchEvent(new CustomEvent('c2r-controls', { bubbles: true, composed: true, detail: { for: id } }));
  };
  scope.on(document, 'c2r-ready', (e) => {
    if ((e as CustomEvent<{ id: string }>).detail.id === el.getAttribute('for')) render();
  });
  kit.watchLang(scope, (bundle) => { if (bundle || langOf(el) !== lang) render(); });
  render();
  return render;
}

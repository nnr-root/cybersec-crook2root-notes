/* ==========================================================================
   Interactive treatment: loaded only when a diagram asks for it.

   One state store per instance: the selection (pinned: click, Enter, Space, a
   bound control, the active attribute) and a preview (hover, then focus).
   Every change goes through update(), which sets the drawing's classes,
   aria-pressed on fields, on the built-in bar and on every bound page
   control, the detail card (the live region) and a typed c2r-change event.
   ========================================================================== */
import STYLES from '../styles/interactive.css';
import type { InteractiveController, Mount } from './contracts.js';
import type { C2RMessages, ChangeSource, FieldDetail, InteractiveTemplate } from '../types/index.js';

/** Adopted alongside the core sheet by interactive diagrams only. */
export const styles = STYLES;

export function mount(m: Mount, t: InteractiveTemplate): InteractiveController {
  const { host, uid, frame, scroller, svg, reduced } = m;
  const { h, format } = m.kit;
  /** A message with {enter}/{esc} placeholders -> text nodes and <kbd> elements. */
  const withKeys = (template: string, msg: C2RMessages): DocumentFragment => {
    const f = document.createDocumentFragment();
    for (const part of template.split(/(\{enter\}|\{esc\})/)) {
      if (part === '{enter}') f.append(h('kbd', {}, msg.keyEnter));
      else if (part === '{esc}') f.append(h('kbd', {}, msg.keyEscape));
      else if (part) f.append(part);
    }
    return f;
  };
  const nodes = [...svg.querySelectorAll<SVGGElement>('.c2r-node')];
  const byKey = new Map<string, SVGGElement>();
  for (const n of nodes) { const k = n.dataset['key']; if (k) byKey.set(k, n); }
  const linked = [...svg.querySelectorAll<SVGElement>('[data-for]')];

  let sel: string | null = null;
  let hover: string | null = null;
  let focus: string | null = null;
  let shown: string | null = null;

  /* ---- chrome: built-in field bar, hint, card. Visible labels are slots whose
          fallback text comes from the message bundle. ---- */
  const clearSlot = h('slot', { name: 'clear-label' });
  const fieldButtons = t.fields.map((f) => h('button', { type: 'button', class: 'btn', 'data-key': f.key, 'aria-pressed': 'false' }));
  const bar = h('div', { class: 'fieldbar', role: 'group', hidden: true },
    ...fieldButtons, h('button', { type: 'button', class: 'btn', 'data-key': '' }, clearSlot));
  const hintSlot = h('slot', { name: 'hint' });
  const hint = h('p', { class: 'hint', id: `${uid}-hint` }, hintSlot);
  const idleSlot = h('slot', { name: 'idle-text' });
  const live = h('div', { class: 'card-live', 'aria-live': 'polite', 'aria-atomic': 'true' });
  const card = h('div', { class: 'card', id: `${uid}-card`, 'data-state': 'idle', part: 'card' },
    h('p', { class: 'card-idle' }, idleSlot), live);
  frame.prepend(bar);
  frame.append(hint, card);

  /** Every string, in the current language: the UI from the message bundle,
   *  field labels and the card from the diagram's dictionary (m.t). */
  const text = (msg: C2RMessages): void => {
    clearSlot.replaceChildren(msg.clear);
    hintSlot.replaceChildren(withKeys(msg.hint, msg));
    idleSlot.replaceChildren(msg.idle);
    bar.setAttribute('aria-label', format(msg.fieldsLabel, { name: m.t(m.name) }));
    t.fields.forEach((f, i) => fieldButtons[i]?.replaceChildren(m.t(f.label)));
    if (shown) renderCard(shown);
  };

  /* ---- state -> UI ---- */
  const update = (source: ChangeSource, selectionChanged: boolean): void => {
    const next = hover ?? focus ?? sel;
    const stage = m.stage;
    if (next) stage.dataset['active'] = next; else delete stage.dataset['active'];
    for (const n of nodes) {
      const k = n.dataset['key'] ?? '';
      n.classList.toggle('is-active', k === next);
      n.setAttribute('aria-pressed', String(k === sel));
    }
    for (const el of linked) {
      el.classList.toggle('is-linked', next !== null && (el.dataset['for'] ?? '').split(' ').includes(next));
    }
    if (next !== shown) { shown = next; renderCard(next); }

    m.reflect(sel);
    const press = (b: HTMLElement, k: string | undefined): void => {
      if (k) b.setAttribute('aria-pressed', String(k === sel));
    };
    for (const b of bar.querySelectorAll<HTMLButtonElement>('button')) press(b, b.dataset['key']);
    if (host.id) {
      for (const b of document.querySelectorAll<HTMLElement>(`[data-c2r-for="${CSS.escape(host.id)}"]`)) press(b, b.dataset['c2rKey']);
    }
    if (selectionChanged) m.emit('c2r-change', { active: sel, shown: next, source });
  };

  const renderCard = (key: string | null): void => {
    const f: FieldDetail | undefined = key === null ? undefined : t.fields.find((x) => x.key === key);
    if (!f) {
      card.dataset['state'] = 'idle';
      live.replaceChildren();                          // clearing is not announced
      return;
    }
    card.dataset['state'] = 'active';
    // One replaceChildren call: the live region announces the new card once.
    const { t: tx } = m;
    live.replaceChildren(
      h('div', { class: 'card-head' }, h('span', { class: 'card-title' }, tx(f.title)), h('span', { class: 'card-meta' }, tx(f.meta))),
      h('dl', { class: 'card-rows' }, ...f.rows.map((r) =>
        h('div', { class: r.highlight ? 'card-row hl' : 'card-row' },
          h('dt', {}, tx(r.key)), h('dd', { class: 'v' }, tx(r.value)), h('dd', { class: 'g' }, tx(r.gloss))))));
    placeNotch();
  };

  const placeNotch = (): void => {
    const n = shown ? byKey.get(shown) : undefined;
    if (!n) return;
    const box = (n.querySelector('.c2r-ring') ?? n).getBoundingClientRect();
    card.style.setProperty('--notch-x', `${box.left + box.width / 2 - card.getBoundingClientRect().left}px`);
  };

  text(m.messages());

  /** Bring a field chosen from outside the drawing into view when the drawing scrolls. */
  const reveal = (key: string): void => {
    const n = byKey.get(key);
    if (!n || scroller.scrollWidth <= scroller.clientWidth) return;
    const b = n.getBoundingClientRect();
    const r = scroller.getBoundingClientRect();
    if (b.left < r.left || b.right > r.right) {
      scroller.scrollTo({ left: scroller.scrollLeft + (b.left + b.width / 2) - (r.left + r.width / 2),
                          behavior: reduced?.matches ? 'auto' : 'smooth' });
    }
  };

  const select = (key: string | null, source: ChangeSource): void => {
    const next = key !== null && byKey.has(key) ? key : null;
    const changed = next !== sel;
    sel = next;
    update(source, changed);
    if (next && source !== 'pointer' && source !== 'keyboard') reveal(next);
  };
  const toggle = (key: string, source: ChangeSource): void => select(sel === key ? null : key, source);
  const clear = (source: ChangeSource): void => {
    hover = null;
    focus = null;                          // the focus preview returns when focus next moves
    const changed = sel !== null;
    sel = null;
    update(source, changed);
  };

  /* ---- input: these listeners live on nodes this instance owns, so they are
          collected with it. What does reach the page (the observer, the
          delegated listeners for bound controls) is taken through the scope
          in attach(). ---- */
  const keyOf = (e: Event): string | null =>
    (e.target as Element | null)?.closest<SVGGElement>('.c2r-node')?.dataset['key'] ?? null;
  svg.addEventListener('pointerover', (e) => {
    if (e.pointerType === 'touch') return;                // touch selects on tap instead
    const k = keyOf(e);
    if (k !== hover) { hover = k; update('pointer', false); }
  });
  svg.addEventListener('pointerleave', () => { if (hover !== null) { hover = null; update('pointer', false); } });
  svg.addEventListener('click', (e) => { const k = keyOf(e); if (k) toggle(k, 'pointer'); });
  svg.addEventListener('focusin', (e) => { const k = keyOf(e); if (k !== focus) { focus = k; update('focus', false); } });
  svg.addEventListener('focusout', (e) => {
    if (!(e.relatedTarget as Element | null)?.closest?.('.c2r-node')) { focus = null; update('focus', false); }
  });
  bar.addEventListener('click', (e) => {
    const b = (e.target as Element | null)?.closest('button');
    if (!b) return;
    const k = b.dataset['key'];
    if (k) toggle(k, 'control'); else clear('control');
  });
  frame.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (sel !== null || hover !== null || focus !== null) { clear('keyboard'); e.stopPropagation(); }
      return;
    }
    const node = (e.target as Element | null)?.closest<SVGGElement>('.c2r-node');
    if (!node) return;
    const i = nodes.indexOf(node);
    const step = ({ ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 } as Record<string, number>)[e.key];
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      const k = node.dataset['key'];
      if (k) toggle(k, 'keyboard');
    } else if (step !== undefined) {
      e.preventDefault();
      nodes[(i + step + nodes.length) % nodes.length]?.focus();
    } else if (e.key === 'Home' || e.key === 'End') {
      e.preventDefault();
      nodes[e.key === 'Home' ? 0 : nodes.length - 1]?.focus();
    }
  });
  scroller.addEventListener('scroll', placeNotch, { passive: true });

  /** The built-in bar appears when a field has no 44 x 44 target on the canvas and
   *  the page binds no controls of its own (WCAG 2.5.5 equivalent), or on request. */
  const syncFieldBar = (): void => {
    const mode = host.getAttribute('controls') ?? 'auto';
    const external = host.id !== '' && document.querySelector(`[data-c2r-for="${CSS.escape(host.id)}"]`) !== null;
    bar.hidden = mode === 'none' || (mode !== 'inline' && (external || m.narrowTargets.length === 0));
  };
  syncFieldBar();

  /** Page controls bound with data-c2r-for="<this id>": the key they carry,
   *  '' for a Clear control, null when the event is not for this diagram. */
  const bound = (e: Event): string | null => {
    const b = (e.target as Element | null)?.closest?.<HTMLElement>('[data-c2r-for]');
    return b && host.id && b.dataset['c2rFor'] === host.id ? b.dataset['c2rKey'] ?? '' : null;
  };

  return {
    kind: 'interactive',
    get active() { return sel; },
    select, clear, syncFieldBar, text,
    attach(scope) {
      syncFieldBar();
      scope.observe(new ResizeObserver(placeNotch)).observe(card);
      // Bound controls anywhere on the page. One delegated pair per interactive
      // instance, held by its scope: nothing page-level outlives the element.
      scope.on(document, 'click', (e) => {
        const k = bound(e);
        if (k) toggle(k, 'control'); else if (k === '') clear('control');
      });
      scope.on(document, 'keydown', (e) => {
        if ((e as KeyboardEvent).key === 'Escape' && bound(e) !== null) clear('keyboard');
      });
      // A <c2r-diagram-controls> for this diagram rendered: the built-in bar may no longer be needed.
      scope.on(document, 'c2r-controls', (e) => {
        if ((e as CustomEvent<{ for: string }>).detail.for === host.id) syncFieldBar();
      });
    },
  };
}

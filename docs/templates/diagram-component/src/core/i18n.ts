/* ==========================================================================
   UI strings and diagram content. Nothing the elements render is hard-coded:
   every label comes from a message bundle, chosen by the nearest [lang] (the
   element's own lang attribute, then its ancestors, then <html lang>), and
   every text in a diagram (drawing, card, status) is looked up in the
   bundle's `diagrams[key]` dictionary, keyed by its English source (the
   lookup itself runs in the lazy runtime). Three layers of override, most
   specific last:

     1. defineMessages('tr', { … })      a bundle for a locale, page-wide
     2. element.messages = { … }         per instance
     3. <span slot="clear-label">…</span> visible labels, declaratively

   Values are plain text with {placeholders}; they are rendered with text
   nodes, so a translation can never inject markup.
   ========================================================================== */
import { LIVE, type Scope } from './scope.js';
import type { C2RMessages, MessageBundle } from '../types/index.js';

export const EN: C2RMessages = {
  clear: 'Clear',
  pause: 'Pause animation',
  idle: 'Pick a field to read what it holds.',
  hint: 'Hover or tap a field, or Tab to it; arrow keys move between fields. {enter} pins one, {esc} clears.',
  keyEnter: 'Enter',
  keyEscape: 'Esc',
  fieldsLabel: '{name} fields',
  scrollRegion: '{name} (scrolls sideways)',
  unknownDiagram: 'No diagram “{key}” is registered.',
  loadFailed: 'Diagram “{key}” could not be loaded: {reason}',
  invalidTemplate: 'Diagram “{key}” has an invalid template: {reason}',
  retry: 'Try again',
};

const bundles = new Map<string, MessageBundle>([['en', EN]]);

/** Register (or extend) a locale's bundle. Elements on the page re-render their
 *  labels and drawings at once (through the lang watchers below). */
export function defineMessages(locale: string, messages: MessageBundle): void {
  const tag = locale.toLowerCase();
  const old = bundles.get(tag);
  bundles.set(tag, { ...old, ...messages, ...(messages.diagrams && { diagrams: { ...old?.diagrams, ...messages.diagrams } }) });
  notify(true);
}

/** The language that applies to an element: its own or nearest ancestor's lang, then <html lang>. */
export function langOf(el: Element): string {
  const own = el.closest('[lang]')?.getAttribute('lang');
  return (own || document.documentElement.lang || 'en').toLowerCase();
}

/* One MutationObserver for the whole page, on <html> and its subtree, for the
   lang attribute only. It exists while at least one element is subscribed:
   an SPA that switches <html lang> (or any ancestor's) re-labels every
   diagram at once, and a page without diagrams observes nothing. The same
   subscribers are told when a bundle changes (defineMessages). */
type Watcher = (bundleChanged: boolean) => void;
const watchers = new Set<Watcher>();
let observer: MutationObserver | null = null;
const notify = (bundleChanged: boolean): void => { for (const w of [...watchers]) w(bundleChanged); };

/** Call `changed` whenever a lang attribute in the document or a bundle changes,
 *  until `scope` is disposed. On a lang change the callback re-resolves its own
 *  language and does nothing if that is unchanged. */
export function watchLang(scope: Scope, changed: Watcher): void {
  watchers.add(changed);
  LIVE.langWatchers = watchers.size;
  if (!observer) {
    observer = new MutationObserver(() => notify(false));
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['lang'], subtree: true });
  }
  scope.hold(null, () => {
    watchers.delete(changed);
    LIVE.langWatchers = watchers.size;
    if (watchers.size === 0) { observer?.disconnect(); observer = null; }
  });
}

/** The shared observer is connected (diagnostics). */
export const langObserving = (): boolean => observer !== null;

/** Resolve messages for a language: exact tag, then its base ("pt-br" -> "pt"), then English. */
export function messagesFor(lang: string, overrides?: Partial<C2RMessages>): C2RMessages {
  const base = lang.split('-')[0] ?? 'en';
  return { ...EN, ...bundles.get(base), ...bundles.get(lang), ...overrides };
}

/** "{name} fields" -> "Ethernet II fields". Unknown placeholders are left as they are. */
export function format(template: string, values: Readonly<Record<string, string>>): string {
  return template.replace(/\{(\w+)\}/g, (m, k: string) => values[k] ?? m);
}

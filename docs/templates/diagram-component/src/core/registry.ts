/* ==========================================================================
   The diagram registry: an eager manifest, lazy bodies.

   The index (key, archetype, sizes) ships with the element, so layout space
   can be reserved before a drawing arrives. Each built-in drawing is its own
   self-contained lazy module ("arch/<key>"), fetched the first time a page
   uses it, with retries (load.ts), and cached for the life of the page: a
   page showing only the TCP handshake downloads only the TCP handshake.

   Diagrams are chosen by key from this registry and nowhere else: an
   attribute can never make the element fetch an arbitrary URL.
   ========================================================================== */
import { BUILTIN } from '../archetypes/index.js';
import { lazy, retrying } from './load.js';
import type { ArchetypeId, DiagramLoader, DiagramIndexEntry, DiagramSchema } from '../types/index.js';

type Module = { readonly default: DiagramSchema };
const entries = new Map<string, DiagramIndexEntry>();
const loaders = new Map<string, () => Promise<Module>>();

for (const row of BUILTIN.split(',')) {
  const [key = '', arch, ...n] = row.split(' ');
  const size = (i: number): [number, number] => [Number(n[i]), Number(n[i + 1])];
  entries.set(key, { key, arch: arch as ArchetypeId, sizes: { static: size(0), interactive: size(2), animated: size(4) } });
  loaders.set(key, () => lazy<Module>(`arch/${key}`));   // lazy() memoises and retries
}

/** Add a diagram at run time (for example, one owned by a lesson bundle). */
export function registerDiagram(entry: DiagramIndexEntry, loader: DiagramLoader): void {
  if (!/^[a-z][a-z0-9-]*$/.test(entry.key)) throw new TypeError(`bad key "${entry.key}"`);
  if (entries.has(entry.key)) throw new Error(`"${entry.key}" exists`);
  entries.set(entry.key, entry);
  loaders.set(entry.key, retrying(loader));
}

export function indexEntry(key: string): DiagramIndexEntry | undefined {
  return entries.get(key);
}

export function diagramKeys(): readonly string[] {
  return [...entries.keys()];
}

/** Resolve a diagram's body, once per page (memoised by its loader). Retried with
 *  back-off; a load that still fails is forgotten, so the next call (the
 *  element's Retry) starts over, with fresh URLs. */
export function loadDiagram(key: string): Promise<DiagramSchema> {
  const loader = loaders.get(key);
  return loader ? loader().then((m) => m.default) : Promise.reject(new Error(`unknown diagram "${key}"`));
}

/** Warm the cache ahead of use (e.g. on hover of a lesson link). */
export function preloadDiagram(key: string): Promise<void> {
  return loadDiagram(key).then(() => undefined);
}

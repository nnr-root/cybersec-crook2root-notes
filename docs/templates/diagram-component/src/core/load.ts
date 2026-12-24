/* ==========================================================================
   Resilient lazy loading.

   Everything past the core arrives by dynamic import(): the runtime (the
   sanitiser and the shared drawing styles), the interactive or animated
   behaviour, each diagram's drawing. On a flaky network any of these can fail,
   and browsers cache a failed module fetch for the life of the page: a second
   import() of the same URL rejects at once without touching the network
   (measured in Chromium). A retry must therefore request a different URL.

   So every lazy module is a self-contained file (no imports of its own: a
   failed shared dependency would poison every module that imports it), its
   content hash is baked into the core at build time (the virtual module
   'c2r:lazy': name -> hash, file lazy/<name>-<hash>.js), and retries add
   ?c2r-retry=N. Attempts are spaced 0 / 0.5 / 1.5 s. When the browser reports
   it is offline, retrying is pointless: the load fails at once and the
   element offers Retry, and retries by itself when the connection returns.

   Loads are shared between instances and never aborted: an instance that
   leaves the page stops waiting (see until() in scope.ts), and the module
   is still cached for the next one.
   ========================================================================== */
import FILES from 'c2r:lazy';
import { LIVE } from './scope.js';
import type { C2RConfig } from '../types/index.js';

export const DELAYS = [0, 500, 1500] as const;

let config: C2RConfig = {};

/** Settings for this copy of the package (module state: no globals). */
export function configure(options: C2RConfig): void {
  config = { ...config, ...options };
}

/** A shared, memoised loader: the first call starts a load; calls while it is
 *  in flight or after it succeeded get the same promise. A load that still
 *  fails after DELAYS is forgotten, so the next call (the element's Retry,
 *  or the next element) starts again.
 *  `attempt` receives a counter that never repeats for this loader: it keeps
 *  counting across those later calls, because a URL that failed once fails
 *  for the rest of the page's life. */
export function retrying<T>(attempt: (n: number) => Promise<T>): () => Promise<T> {
  let n = 0;
  let p: Promise<T> | null = null;
  const run = async (): Promise<T> => {
    LIVE.pendingLoads++;
    try {
      for (let i = 0; ; i++) {
        try {
          return await attempt(n++);
        } catch (e) {
          const wait = DELAYS[i + 1];
          if (wait === undefined || !navigator.onLine) throw e;
          await new Promise((r) => setTimeout(r, wait));
        }
      }
    } finally {
      LIVE.pendingLoads--;
    }
  };
  return () => (p ??= run().catch((e: unknown) => { p = null; throw e; }));
}

/** Where lazy module `file` lives: next to the core, or under configure({ base }). */
function url(file: string, n: number): string {
  const base = config.base;
  const u = base !== undefined ? base + file : new URL(file, import.meta.url).href;
  // Only a real URL can be cache-busted; a bare import-map specifier cannot.
  return n > 0 && /^https?:/.test(u) ? `${u}?c2r-retry=${n}` : u;
}

const loaders = new Map<string, () => Promise<unknown>>();

/** Import a lazy module by its build name ('runtime', 'interactive', 'arch/eth' …). */
export function lazy<M>(name: string): Promise<M> {
  let load = loaders.get(name);
  if (!load) {
    const hash = FILES[name];
    if (hash === undefined) return Promise.reject(new Error(`no module "${name}"`));
    loaders.set(name, load = retrying((n) => import(/* @vite-ignore */ url(`lazy/${name}-${hash}.js`, n))));
  }
  return load() as Promise<M>;
}

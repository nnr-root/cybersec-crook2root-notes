import type { C2RConfig } from '../types/index.js';
export declare const DELAYS: readonly [0, 500, 1500];
/** Settings for this copy of the package (module state: no globals). */
export declare function configure(options: C2RConfig): void;
/** A shared, memoised loader: the first call starts a load; calls while it is
 *  in flight or after it succeeded get the same promise. A load that still
 *  fails after DELAYS is forgotten, so the next call (the element's Retry,
 *  or the next element) starts again.
 *  `attempt` receives a counter that never repeats for this loader: it keeps
 *  counting across those later calls, because a URL that failed once fails
 *  for the rest of the page's life. */
export declare function retrying<T>(attempt: (n: number) => Promise<T>): () => Promise<T>;
/** Import a lazy module by its build name ('runtime', 'interactive', 'arch/eth' …). */
export declare function lazy<M>(name: string): Promise<M>;

import type { DiagramLoader, DiagramIndexEntry, DiagramSchema } from '../types/index.js';
/** Add a diagram at run time (for example, one owned by a lesson bundle). */
export declare function registerDiagram(entry: DiagramIndexEntry, loader: DiagramLoader): void;
export declare function indexEntry(key: string): DiagramIndexEntry | undefined;
export declare function diagramKeys(): readonly string[];
/** Resolve a diagram's body, once per page (memoised by its loader). Retried with
 *  back-off; a load that still fails is forgotten, so the next call (the
 *  element's Retry) starts over, with fresh URLs. */
export declare function loadDiagram(key: string): Promise<DiagramSchema>;
/** Warm the cache ahead of use (e.g. on hover of a lesson link). */
export declare function preloadDiagram(key: string): Promise<void>;

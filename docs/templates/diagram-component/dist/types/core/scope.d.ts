type Kind = 'listeners' | 'observers' | 'frames';
/** Page-wide totals: what live scopes hold, elements subscribed to lang
 *  changes (i18n.ts) and module loads in flight (load.ts). Read through
 *  C2RDiagramElement.diagnostics(). */
export declare const LIVE: {
    listeners: number;
    observers: number;
    frames: number;
    langWatchers: number;
    pendingLoads: number;
};
export declare class Scope {
    #private;
    /** Aborted on dispose: pass it to fetch, to awaited loads, to anything abortable. */
    get signal(): AbortSignal;
    /** Register a release callback; returns it, so the caller can release early. */
    hold(kind: Kind | null, release: () => void): () => void;
    /** addEventListener, removed on dispose. */
    on(target: EventTarget, type: string, fn: (e: Event) => void, options?: AddEventListenerOptions): void;
    /** Track an observer; disconnected on dispose. */
    observe<O extends {
        disconnect(): void;
    }>(o: O): O;
    /** requestAnimationFrame, cancelled on dispose. Returns a cancel function. */
    frame(cb: FrameRequestCallback): () => void;
    /** Release everything. Safe to call twice. */
    dispose(): void;
}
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
export declare function until<T>(p: Promise<T>, signal: AbortSignal): Promise<T>;
export {};

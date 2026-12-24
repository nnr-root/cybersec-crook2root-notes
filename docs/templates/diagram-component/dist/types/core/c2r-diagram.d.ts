import type { C2RDiagnostics, C2RMessages, ChangeSource, FieldMeta, MotionMode, Treatment } from '../types/index.js';
/** Marks classes from any copy of this package, so define() can tell "another
 *  version of us" from an unrelated element that took the tag. */
export declare const BRAND: unique symbol;
export declare class C2RDiagramElement extends HTMLElement {
    #private;
    static readonly observedAttributes: string[];
    static readonly [BRAND] = true;
    /** What the elements hold right now, page-wide: connected instances, and the
     *  listeners, observers, frames, lang subscriptions and loads behind them.
     *  All zero (and langObserver false) once no diagram or control is on the
     *  page and no load is in flight. */
    static diagnostics(): C2RDiagnostics;
    /** Pause (resting frame) or resume every connected animated diagram. */
    static pauseAll(paused?: boolean): void;
    constructor();
    connectedCallback(): void;
    disconnectedCallback(): void;
    attributeChangedCallback(name: string, oldValue: string | null, value: string | null): void;
    get treatment(): Treatment;
    set treatment(t: Treatment);
    get diagram(): string;
    set diagram(key: string);
    /** The diagram's name, once it has loaded. */
    get name(): string;
    /** The interactive fields, once the diagram has loaded. */
    get fields(): readonly FieldMeta[];
    get active(): string | null;
    set active(key: string | null);
    get paused(): boolean;
    set paused(v: boolean);
    get motionMode(): MotionMode;
    get ready(): boolean;
    /** Per-instance message overrides (merged over the locale bundle). */
    get messages(): C2RMessages;
    set messages(m: Partial<C2RMessages> | undefined);
    toggle(key: string, source?: ChangeSource): void;
    select(key: string | null, source?: ChangeSource): void;
    clear(source?: ChangeSource): void;
    /** Render again from the registry (after a load error, or to pick up a
     *  re-registered diagram). Detached, it renders on the next connect. */
    reload(): void;
}

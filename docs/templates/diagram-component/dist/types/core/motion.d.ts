import type { Scope } from './scope.js';
import type { MotionMode } from '../types/index.js';
/** Register --c2r-t once per document. @property rules inside shadow roots are
 *  ignored by browsers, so this must happen from script. */
export declare function clockRegistered(): boolean;
export interface MotionHost {
    /** Motion is allowed right now (not paused, not reduced, not motion="off"). */
    readonly allowed: () => boolean;
    /** Called when the effective mode changes. */
    readonly onChange: (mode: MotionMode) => void;
    /** Use the requestAnimationFrame clock even where @property works (motion="raf"). */
    readonly raf: () => boolean;
}
export declare class MotionDriver {
    #private;
    constructor(stage: HTMLElement, host: MotionHost);
    get mode(): MotionMode;
    /** Take listeners, the observer and frames through `scope`; disposing it stops
     *  everything (there is no stop()). Called on every attach. */
    start(scope: Scope): void;
    /** Re-decide the mode (after paused / motion / reduced-motion changes). */
    update(): void;
}

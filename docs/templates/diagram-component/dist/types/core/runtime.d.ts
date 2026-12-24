export { instantiate, parseTemplate, stampIds, TemplateError, UID_TOKEN } from './sanitize.js';
export type { SanitizeReport } from './sanitize.js';
import type { AnyController, Kit, Mount, RenderContext } from './contracts.js';
import type { Scope } from './scope.js';
import type { C2RMessages, DiagramDictionary } from '../types/index.js';
/** Everything the drawing needs beyond the core sheet: theme remainder + engine. */
export declare const engine: string;
/** A diagram string in the dictionary's language, else as it is. The lookup is by
 *  the trimmed source; surrounding whitespace (between runs) is kept. */
export declare function tr(dict: DiagramDictionary | undefined, source: string): string;
/** Build the drawing into the element's placeholder and mount its treatment.
 *  Throws (TemplateError) if the template does not survive sanitising. */
export declare function render(c: RenderContext): {
    readonly ctl: AnyController | null;
    readonly view: View;
};
export interface View {
    attach(scope: Scope): void;
    text(msg: C2RMessages): void;
}
export declare function view(m: Mount, retext: (msg: C2RMessages) => void): View;
/** <c2r-diagram-controls for="id">: one toggle per field of the target diagram, plus
 *  Clear. Renders synchronously from the connected target (nothing loads, so
 *  nothing can arrive after the element leaves the page); re-renders when the
 *  target becomes ready, when bundles change and when its language changes.
 *  Page listeners and the lang subscription are held by `scope`. Clicks are
 *  handled by the interactive diagram itself (data-c2r-for), which also keeps
 *  every bound button's aria-pressed current. Returns the re-render function. */
export declare function controls(el: HTMLElement, scope: Scope, kit: Kit): () => void;

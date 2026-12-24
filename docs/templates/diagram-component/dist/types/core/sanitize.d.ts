export declare const UID_TOKEN = "{{u}}";
export declare class TemplateError extends Error {
    readonly name = "TemplateError";
}
export interface SanitizeReport {
    readonly removedElements: readonly string[];
    readonly removedAttributes: readonly string[];
}
/** Parse and sanitise one template. Throws TemplateError if it is not an SVG document. */
export declare function parseTemplate(markup: string): {
    readonly root: SVGSVGElement;
    readonly report: SanitizeReport;
};
/** Give a cloned tree its instance prefix: attribute values only, token by token. */
export declare function stampIds(root: Element, uid: string): void;
/** A sanitised, id-stamped copy of a template, ready to insert. */
export declare function instantiate(cacheKey: string, markup: string, uid: string): SVGSVGElement;

/* ==========================================================================
   Template parsing: the component's only way from a string to DOM.

   1. Parse with DOMParser as image/svg+xml. The result is an inert document:
      nothing in it runs, loads or fires.
   2. Walk it against an allowlist. Unknown elements are removed with their
      subtree; unknown attributes are removed; every attribute value that can
      carry a reference or a URL must match a strict pattern. This is what makes
      a template from a CDN, a CMS or a future contributor safe to insert.
   3. Cache the clean tree. Each instance clones it with importNode and stamps
      its id prefix attribute by attribute. No markup is ever re-serialised or
      string-substituted.

   Under a Trusted Types CSP, DOMParser needs a TrustedHTML: the policy below
   is the one sink, and its output never reaches the page before step 2.
   ========================================================================== */

const SVG_NS = 'http://www.w3.org/2000/svg';
export const UID_TOKEN = '{{u}}';

/* No <clipPath>/<mask>/<filter>: a url(#…) clip inside a shadow root is retained
   by Chromium after its host is removed (measured: one leaked instance per mount).
   The generator clips with nested <svg> viewports instead. */
const ELEMENTS = new Set([
  'svg', 'g', 'defs', 'pattern', 'title', 'desc',
  'rect', 'line', 'path', 'circle', 'text', 'tspan',
]);

/* Attribute -> value pattern. Anything absent is removed. */
const NUM = /^-?\d*\.?\d+$/;
const ID = /^\{\{u\}\}-[\w-]+$/;
const IDREFS = /^\{\{u\}\}-[\w-]+(?: \{\{u\}\}-[\w-]+)*$/;
const WORDS = /^[\w -]*$/;
const ATTRS: Readonly<Record<string, RegExp>> = {
  id: ID,
  class: WORDS,
  x: NUM, y: NUM, x1: NUM, y1: NUM, x2: NUM, y2: NUM,
  cx: NUM, cy: NUM, r: NUM, rx: NUM, ry: NUM, dx: NUM, dy: NUM,
  width: NUM, height: NUM,
  d: /^[MmLlHhVvZzCcSsQqTtAa\d\s.,-]+$/,
  viewBox: /^[\d\s.-]+$/,
  'text-anchor': /^(?:start|middle|end)$/,
  patternUnits: /^(?:userSpaceOnUse|objectBoundingBox)$/,
  patternTransform: /^rotate\(-?\d+(?:\.\d+)?\)$/,
  fill: /^(?:url\(#\{\{u\}\}-[\w-]+\)|none|transparent)$/,
  transform: /^(?:(?:rotate|translate|scale)\(-?[\d.]+(?:[ ,]+-?[\d.]+){0,2}\)\s*)+$/,
  role: /^(?:img|group|button|presentation)$/,
  tabindex: /^(?:0|-1)$/,
  focusable: /^(?:true|false)$/,
  'aria-label': /^[^<>]*$/,
  'aria-labelledby': IDREFS,
  'aria-describedby': IDREFS,
  'aria-controls': IDREFS,
  'aria-pressed': /^(?:true|false)$/,
  'aria-hidden': /^(?:true|false)$/,
  'data-key': /^[\w-]+$/,
  'data-for': WORDS,
};
/* Attributes whose value may carry the instance token. */
const STAMPED = ['id', 'aria-labelledby', 'aria-describedby', 'aria-controls', 'fill'] as const;

export class TemplateError extends Error {
  override readonly name = 'TemplateError';
}

export interface SanitizeReport {
  readonly removedElements: readonly string[];
  readonly removedAttributes: readonly string[];
}

/* Trusted Types: one named policy, used only for the inert parse above. */
interface TTPolicy { createHTML(input: string): unknown }
interface TTFactory { createPolicy(name: string, rules: { createHTML(s: string): string }): TTPolicy }
let policy: TTPolicy | null | undefined;
function trusted(markup: string): string {
  if (policy === undefined) {
    const tt = (globalThis as { trustedTypes?: TTFactory }).trustedTypes;
    try {
      policy = tt ? tt.createPolicy('c2r-diagram', { createHTML: (s) => s }) : null;
    } catch {
      policy = null;   // policy name not allowed by the page's CSP: parsing will throw, reported below
    }
  }
  return (policy ? policy.createHTML(markup) : markup) as string;
}

/** Parse and sanitise one template. Throws TemplateError if it is not an SVG document. */
export function parseTemplate(markup: string): { readonly root: SVGSVGElement; readonly report: SanitizeReport } {
  let doc: Document;
  try {
    doc = new DOMParser().parseFromString(trusted(markup), 'image/svg+xml');
  } catch (e) {
    throw new TemplateError(`template could not be parsed: ${e instanceof Error ? e.message : String(e)}`);
  }
  const root = doc.documentElement;
  if (doc.getElementsByTagName('parsererror').length > 0 || root.namespaceURI !== SVG_NS || root.localName !== 'svg') {
    throw new TemplateError('template is not a well-formed SVG document');
  }
  const removedElements: string[] = [];
  const removedAttributes: string[] = [];
  clean(root, removedElements, removedAttributes);
  return { root: root as unknown as SVGSVGElement, report: { removedElements, removedAttributes } };
}

function clean(el: Element, dropEls: string[], dropAttrs: string[]): void {
  for (const attr of [...el.attributes]) {
    const rule = ATTRS[attr.name];
    const nsOk = attr.namespaceURI === null || (attr.name === 'xmlns' && el.localName === 'svg');
    if (attr.name === 'xmlns' && nsOk) continue;
    if (!rule || !nsOk || !rule.test(attr.value)) {
      dropAttrs.push(`${el.localName}@${attr.name}`);
      el.removeAttributeNode(attr);
    }
  }
  for (const child of [...el.childNodes]) {
    if (child.nodeType === Node.TEXT_NODE) continue;
    if (child.nodeType === Node.ELEMENT_NODE) {
      const c = child as Element;
      if (c.namespaceURI === SVG_NS && ELEMENTS.has(c.localName)) {
        clean(c, dropEls, dropAttrs);
        continue;
      }
      dropEls.push(c.localName);
    }
    child.remove();           // comments, processing instructions, CDATA, foreign elements
  }
}

/** Give a cloned tree its instance prefix: attribute values only, token by token. */
export function stampIds(root: Element, uid: string): void {
  if (!/^c2r-[a-z0-9-]+$/.test(uid)) throw new TemplateError(`invalid instance id ${uid}`);
  const visit = (el: Element): void => {
    for (const name of STAMPED) {
      const v = el.getAttribute(name);
      if (v !== null && v.includes(UID_TOKEN)) el.setAttribute(name, v.split(UID_TOKEN).join(uid));
    }
    for (const c of el.children) visit(c);
  };
  visit(root);
}

/* Parsed templates, one per diagram x treatment for the life of the page: the
   cost of parsing and sanitising is paid once, however many instances render. */
const parsed = new Map<string, SVGSVGElement>();

/** A sanitised, id-stamped copy of a template, ready to insert. */
export function instantiate(cacheKey: string, markup: string, uid: string): SVGSVGElement {
  let root = parsed.get(cacheKey);
  if (!root) {
    const { root: clean, report } = parseTemplate(markup);
    if (report.removedElements.length || report.removedAttributes.length) {
      console.warn(`[c2r-diagram] ${cacheKey}: removed by the sanitiser`, report);
    }
    parsed.set(cacheKey, clean);
    root = clean;
  }
  const svg = document.importNode(root, true);
  stampIds(svg, uid);
  return svg;
}

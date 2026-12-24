/* Constructed stylesheets, one per CSS text, shared by every shadow root that
   needs it: 100 diagrams of one archetype cost one parse of each sheet.
   Baseline: adoptedStyleSheets (Chrome 73, Firefox 101, Safari 16.4). */
const sheets = new Map<string, CSSStyleSheet>();

/** Apply exactly these stylesheets to a shadow root. */
export function adopt(root: ShadowRoot, cssTexts: readonly string[]): void {
  root.adoptedStyleSheets = cssTexts.map((css) => {
    let s = sheets.get(css);
    if (!s) {
      s = new CSSStyleSheet();
      s.replaceSync(css);
      sheets.set(css, s);
    }
    return s;
  });
}

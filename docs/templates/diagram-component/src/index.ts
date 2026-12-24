/* @crook2root/diagram: import it and <c2r-diagram> works.
   For manual, tree-shakeable registration import '@crook2root/diagram/core'
   and call define() yourself. */
import { define } from './core/define.js';

export * from './core/index.js';

define();

declare global {
  interface HTMLElementTagNameMap {
    'c2r-diagram': import('./core/c2r-diagram.js').C2RDiagramElement;
    'c2r-diagram-controls': import('./core/c2r-controls.js').C2RControlElement;
  }
}

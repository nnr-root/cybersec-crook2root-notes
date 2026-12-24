/* @crook2root/diagram/core: side-effect free. Nothing is registered until
   define() is called, so a bundler can drop whatever an app does not use. */
export { C2RDiagramElement } from './c2r-diagram.js';
export { C2RControlElement } from './c2r-controls.js';
export { define } from './define.js';
export { diagramKeys, preloadDiagram, registerDiagram } from './registry.js';
export { defineMessages } from './i18n.js';
export { configure } from './load.js';
export type * from '../types/index.js';

export * from './core/index.js';
declare global {
    interface HTMLElementTagNameMap {
        'c2r-diagram': import('./core/c2r-diagram.js').C2RDiagramElement;
        'c2r-diagram-controls': import('./core/c2r-controls.js').C2RControlElement;
    }
}

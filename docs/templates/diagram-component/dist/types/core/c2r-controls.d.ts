import { BRAND } from './c2r-diagram.js';
export declare class C2RControlElement extends HTMLElement {
    #private;
    static readonly observedAttributes: string[];
    static readonly [BRAND] = true;
    connectedCallback(): void;
    disconnectedCallback(): void;
    attributeChangedCallback(): void;
}

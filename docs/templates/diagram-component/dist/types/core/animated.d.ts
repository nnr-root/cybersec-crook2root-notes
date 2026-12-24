import type { AnimatedController, Mount } from './contracts.js';
import type { AnimatedTemplate } from '../types/index.js';
/** Adopted alongside the core sheet by animated diagrams only. */
export declare const styles: string;
export declare function mount(m: Mount, t: AnimatedTemplate): AnimatedController;

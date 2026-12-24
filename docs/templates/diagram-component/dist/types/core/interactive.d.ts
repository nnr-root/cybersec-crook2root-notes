import type { InteractiveController, Mount } from './contracts.js';
import type { InteractiveTemplate } from '../types/index.js';
/** Adopted alongside the core sheet by interactive diagrams only. */
export declare const styles: string;
export declare function mount(m: Mount, t: InteractiveTemplate): InteractiveController;

// examples/lazy.js — no globals: everything stays in this module.
import { preloadDiagram } from '../dist/esm/index.js';

// Typed events (see src/types/index.ts): detail.active is string | null.
document.getElementById('hs').addEventListener('c2r-change', (e) => {
  console.log('selected', e.detail.active, 'via', e.detail.source);
});

// Warm a diagram the reader is likely to open next, without rendering it.
document.querySelector('h1').addEventListener('pointerenter', () => preloadDiagram('xor'), { once: true });

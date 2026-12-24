// examples/audit.js — the audit page's only script (a file: script-src 'self').
// Registers the elements, adds the Turkish bundle through the normal pipeline,
// and fills each diagram's dictionary table with text nodes (no HTML strings).
import { C2RDiagramElement, defineMessages } from '../dist/esm/index.js';
import tr from '../dist/esm/locales/tr.js';

defineMessages('tr', tr);

const cell = (tag, text, cls) => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; return e; };
for (const box of document.querySelectorAll('details.dict')) {
  const dict = tr.diagrams[box.dataset.diagram] ?? {};
  const rows = Object.entries(dict);
  const same = rows.filter(([en, t]) => en === t).length;
  const table = document.createElement('table');
  const head = document.createElement('tr');
  head.append(cell('th', 'English source'), cell('th', 'Türkçe'), cell('th', ''));
  table.append(head);
  for (const [en, t] of rows) {
    const r = document.createElement('tr');
    r.append(cell('td', en), cell('td', t), cell('td', en === t ? 'identifier / data, kept' : '', 'id'));
    table.append(r);
  }
  box.append(cell('p', `${rows.length} strings · ${rows.length - same} translated · ${same} identifiers or data kept as written`, 'count'), table);
}

const motion = document.getElementById('motion');
motion.addEventListener('click', () => {
  const pause = motion.getAttribute('aria-pressed') !== 'true';
  C2RDiagramElement.pauseAll(pause);
  motion.setAttribute('aria-pressed', String(pause));
});

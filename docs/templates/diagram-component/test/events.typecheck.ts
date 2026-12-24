/* Compile-time tests: `npm run typecheck`. Nothing here runs. Each
   @ts-expect-error is a negative control: if the line stops being an error,
   tsc fails the build. */
import { C2RDiagramElement as Diagram, configure, define, defineMessages, registerDiagram } from '../src/core/index.js';
import tr, { glossary } from '../src/locales/tr.js';
import type {
  C2RControlElement, C2RDiagnostics, C2RDiagramElement, C2RMessages, DefineStatus, DiagramChangeEventDetail,
  DiagramErrorEventDetail, DiagramSchema, DiagramWarningEventDetail,
} from '../src/index.js';

declare const el: C2RDiagramElement;
declare const controls: C2RControlElement;
void controls;

// Events are typed on the element and on document, no casts.
el.addEventListener('c2r-change', (e) => {
  const d: DiagramChangeEventDetail = e.detail;
  const active: string | null = d.active;
  void active;
  // @ts-expect-error: c2r-change carries no `paused`
  void e.detail.paused;
});
document.addEventListener('c2r-error', (e) => {
  const d: DiagramErrorEventDetail = e.detail;
  const r: 'unknown-diagram' | 'load-failed' | 'invalid-template' = d.reason;
  void r;
});
document.addEventListener('c2r-pause', (e) => { const p: boolean = e.detail.paused; void p; });
document.addEventListener('c2r-error', (e) => { const retry: boolean = e.detail.retryable; void retry; });
el.addEventListener('c2r-warning', (e) => {
  const w: DiagramWarningEventDetail = e.detail;
  const scale: number = w.scale;
  void scale;
  // @ts-expect-error: the only warning is 'undersized'
  const r: 'offline' = w.reason;
  void r;
});

// Diagnostics and reload are public; every counter is a number.
const diag: C2RDiagnostics = Diagram.diagnostics();
const counts: number = diag.listeners + diag.observers + diag.frames + diag.langWatchers + diag.pendingLoads + diag.instances;
const observing: boolean = diag.langObserver;
void counts; void observing;
el.reload();

// Configuration is module state (no globals): configure() for this copy only.
configure({ base: '/assets/c2r/' });
// @ts-expect-error: unknown config key
configure({ baseUrl: '/assets/c2r/' });
// @ts-expect-error: the global is gone
void globalThis.C2RDiagramConfig;

// A locale bundle carries UI strings and diagram dictionaries.
defineMessages('tr', { retry: 'Tekrar dene', diagrams: { eth: { destination: 'hedef' } } });
defineMessages('tr', tr);
const gl: readonly string[] = glossary;
void gl;

// A run-time diagram's loader is told which attempt it is (to vary its URL on retry).
declare const lessonSchema: DiagramSchema;
registerDiagram({ key: 'lesson', arch: 'a', sizes: { static: [1, 1], interactive: [1, 1], animated: [1, 1] } },
  (attempt) => Promise.resolve({ default: attempt >= 0 ? lessonSchema : lessonSchema }));

// The tag map knows the element once the auto-registering entry is in the program.
const found: C2RDiagramElement | null = document.querySelector('c2r-diagram');
void found;

// Registration: default or custom tag names; never throws, reports a status per tag.
const tags: { readonly diagram: string; readonly controls: string } = define({ diagram: 'x-diagram' });
const status: DefineStatus = define().status.diagram;
if (status === 'conflict' || status === 'other-version' || status === 'invalid') void tags;
// @ts-expect-error: not a status define() can report
const never: DefineStatus = 'thrown';
void never;
// @ts-expect-error: unknown option
define({ diagrams: 'x' });

// i18n: partial bundles, known keys only.
defineMessages('tr', { clear: 'Temizle', pause: 'Animasyonu duraklat' });
// @ts-expect-error: not a message key
defineMessages('tr', { clearr: 'Temizle' });
const m: Partial<C2RMessages> = { idle: 'Bir alan seçin.' };
el.messages = m;

// A schema missing its animated treatment, or its stylesheets, must not type-check.
// @ts-expect-error: property 'animated' is missing
const bad: DiagramSchema = { key: 'x', styles: [], static: { kind: 'static', svg: '', width: 1, height: 1 },
  interactive: { kind: 'interactive', svg: '', width: 1, height: 1, fields: [] } };
void bad;

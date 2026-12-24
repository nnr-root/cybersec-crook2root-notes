/* Internal contract between the element shell and the modules it loads on
   demand (runtime.ts, interactive.ts, animated.ts). Types only: nothing here
   ends up in a bundle.

   Resource rule: a lazy module may add listeners to nodes it created itself.
   Anything else (listeners on document, window or a media query, observers,
   animation frames) it acquires through the Scope given to attach(), which
   the element disposes when it leaves the page or re-renders. */
import type { h } from './dom.js';
import type { format, langOf, messagesFor, watchLang } from './i18n.js';
import type { adopt } from './styles.js';
import type { Scope } from './scope.js';
import type { C2RDiagramEventMap, C2RMessages, ChangeSource, DiagramSchema, MotionMode, Treatment } from '../types/index.js';

/** Helpers the core already holds, handed to lazy modules so they import nothing
 *  from it: shared code in two graphs would be split into extra chunk files. */
export interface Kit {
  readonly h: typeof h;
  readonly format: typeof format;
  readonly adopt: typeof adopt;
  readonly langOf: typeof langOf;
  readonly messagesFor: typeof messagesFor;
  readonly watchLang: typeof watchLang;
}

/** What a treatment module is given when it mounts into an instance. */
export interface Mount {
  readonly host: HTMLElement;
  readonly uid: string;
  readonly key: string;
  readonly treatment: Treatment;
  readonly kit: Kit;
  /** Diagram name (from its chunk), for accessible labels. */
  readonly name: string;
  readonly narrowTargets: readonly string[];
  readonly frame: HTMLElement;
  readonly stage: HTMLElement;
  readonly scroller: HTMLElement;
  readonly svg: SVGSVGElement;
  readonly reduced: MediaQueryList | null;
  messages(): C2RMessages;
  /** Translate one of this diagram's own strings (field label, card text, phase
   *  run) into the element's current language: its bundle's diagrams[key]
   *  dictionary, else the English source. */
  t(source: string): string;
  emit<K extends keyof C2RDiagramEventMap>(type: K, detail: C2RDiagramEventMap[K]['detail']): void;
  /** Write the selection to the host's `active` attribute without re-entering select(). */
  reflect(key: string | null): void;
}

export interface TreatmentController {
  /** The element is (again) in the document: acquire shared resources through `scope`.
   *  There is no detach: disposing the scope releases everything. */
  attach(scope: Scope): void;
  /** Re-render every UI string (locale or bundle changed). */
  text(m: C2RMessages): void;
}

export interface InteractiveController extends TreatmentController {
  readonly kind: 'interactive';
  readonly active: string | null;
  select(key: string | null, source: ChangeSource): void;
  clear(source: ChangeSource): void;
  syncFieldBar(): void;
}

export interface AnimatedController extends TreatmentController {
  readonly kind: 'animated';
  readonly mode: MotionMode;
  /** Re-decide motion (paused / motion / reduced-motion changed). */
  update(): void;
}

export type AnyController = InteractiveController | AnimatedController;

/** A treatment module (lazy 'interactive' / 'animated'). */
export interface TreatmentModule {
  readonly styles: string;
  mount(m: Mount, t: never): AnyController;
}

/** What the element hands the runtime once every chunk has arrived: a Mount
 *  without the drawing, plus what is needed to build and style it. */
export interface RenderContext extends Omit<Mount, 'host' | 'svg' | 'name' | 'narrowTargets' | 'messages' | 't' | 'emit' | 'reflect'> {
  /** The element; its public `messages` getter resolves the current bundle. */
  readonly host: HTMLElement & { readonly messages: C2RMessages };
  readonly schema: DiagramSchema;
  readonly mod: TreatmentModule | null;
  readonly placeholder: HTMLElement;
  readonly shadow: ShadowRoot;
  /** The core stylesheet text, first in the adopted list. */
  readonly chrome: string;
}

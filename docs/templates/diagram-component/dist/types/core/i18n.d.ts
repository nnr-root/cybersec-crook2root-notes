import { type Scope } from './scope.js';
import type { C2RMessages, MessageBundle } from '../types/index.js';
export declare const EN: C2RMessages;
/** Register (or extend) a locale's bundle. Elements on the page re-render their
 *  labels and drawings at once (through the lang watchers below). */
export declare function defineMessages(locale: string, messages: MessageBundle): void;
/** The language that applies to an element: its own or nearest ancestor's lang, then <html lang>. */
export declare function langOf(el: Element): string;
type Watcher = (bundleChanged: boolean) => void;
/** Call `changed` whenever a lang attribute in the document or a bundle changes,
 *  until `scope` is disposed. On a lang change the callback re-resolves its own
 *  language and does nothing if that is unchanged. */
export declare function watchLang(scope: Scope, changed: Watcher): void;
/** The shared observer is connected (diagnostics). */
export declare const langObserving: () => boolean;
/** Resolve messages for a language: exact tag, then its base ("pt-br" -> "pt"), then English. */
export declare function messagesFor(lang: string, overrides?: Partial<C2RMessages>): C2RMessages;
/** "{name} fields" -> "Ethernet II fields". Unknown placeholders are left as they are. */
export declare function format(template: string, values: Readonly<Record<string, string>>): string;
export {};

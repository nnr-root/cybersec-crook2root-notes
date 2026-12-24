/* The helpers the core hands to lazy modules, so they import nothing from it
   (a lazy module must be one self-contained file: see load.ts). */
import { h } from './dom.js';
import { format, langOf, messagesFor, watchLang } from './i18n.js';
import { adopt } from './styles.js';
import type { Kit } from './contracts.js';

export const KIT: Kit = { h, format, adopt, langOf, messagesFor, watchLang };

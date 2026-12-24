/* ==========================================================================
   Animated treatment: loaded only when a diagram asks for it.
   Builds the status bar (pips + phase lines, driven by the same clock as the
   drawing) and the Pause button, and runs the MotionDriver.
   ========================================================================== */
import STYLES from '../styles/animated.css';
import { MotionDriver } from './motion.js';
import type { AnimatedController, Mount } from './contracts.js';
import type { AnimatedTemplate, C2RMessages, RichText } from '../types/index.js';

/** Adopted alongside the core sheet by animated diagrams only. */
export const styles = STYLES;

export function mount(m: Mount, t: AnimatedTemplate): AnimatedController {
  const { host, frame, stage, reduced } = m;
  const { h } = m.kit;
  /** Typed prose runs -> DOM: plain text, <b> for emphasis, a ringed step number. */
  const richText = (runs: RichText): DocumentFragment => {
    const f = document.createDocumentFragment();
    for (const r of runs) {
      if (r.kind === 'text') f.append(m.t(r.text));
      else if (r.kind === 'strong') f.append(h('b', {}, m.t(r.text)));
      else f.append(h('span', { class: 'n' }, r.text));
    }
    return f;
  };

  const pips = Array.from({ length: t.steps }, (_, i) => {
    const n = i + 1;
    return h('span', { class: 'pip' },
      h('span', { class: 'p-todo' }, String(n)),
      h('span', { class: `p-done tw ${n === t.steps ? 'w0' : `h${n + 1}`}` }, String(n)),
      h('span', { class: `p-on tw w${n}` }, String(n)));
  });
  const lines = t.phases.map((_, i) => h('p', { class: `line tw w${i + 1}` }));
  const summary = h('p', { class: 'summary' });
  // Decorative: the drawing's <desc> states the whole story for assistive tech.
  stage.append(h('div', { class: 'status', 'aria-hidden': 'true' },
    h('div', { class: 'pips' }, ...pips),
    h('div', { class: 'lines' }, summary, ...lines)));

  const pauseSlot = h('slot', { name: 'pause-label' });
  const button = h('button', { type: 'button', class: 'btn', 'aria-pressed': 'false' }, pauseSlot);
  button.addEventListener('click', () => host.toggleAttribute('paused'));
  const tools = h('div', { class: 'tools' }, button);
  frame.append(tools);

  const motionOff = (): boolean => host.getAttribute('motion') === 'off';
  const driver = new MotionDriver(stage, {
    allowed: () => !host.hasAttribute('paused') && !motionOff() && !(reduced?.matches ?? false),
    onChange: (mode) => m.emit('c2r-pause', { paused: mode === 'rest', mode }),
    raf: () => host.getAttribute('motion') === 'raf',
  });

  const sync = (): void => {
    button.setAttribute('aria-pressed', String(host.hasAttribute('paused')));
    // Nothing moves under reduced motion or motion="off": no pause to offer.
    tools.hidden = (reduced?.matches ?? false) || motionOff();
  };
  /** The Pause label from the bundle; summary and phase lines from the diagram's dictionary. */
  const text = (msg: C2RMessages): void => {
    pauseSlot.replaceChildren(msg.pause);
    summary.replaceChildren(richText(t.summary));
    t.phases.forEach((p, i) => lines[i]?.replaceChildren(richText(p)));
  };
  text(m.messages());

  return {
    kind: 'animated',
    get mode() { return driver.mode; },
    update() { driver.update(); sync(); },
    text,
    attach(scope) {
      if (reduced) scope.on(reduced, 'change', () => { driver.update(); sync(); });
      driver.start(scope);
      sync();
    },
  };
}

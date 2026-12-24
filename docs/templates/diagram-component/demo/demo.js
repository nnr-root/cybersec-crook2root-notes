// The demo page's script (library.html). Plain ES module, loaded from a file so
// the page runs under script-src 'self'; the package is reached through the
// page's import map. Nothing is put on window.
import { C2RDiagramElement, defineMessages, define, registerDiagram } from '@crook2root/diagram';
import tr from '@crook2root/diagram/locales/tr';

defineMessages('tr', tr);

/* ---- the page's own text (the component's comes from its bundles) ---------- */
const PAGE = {
  en: {
    skip: 'Skip to the diagrams', title: 'Crook2Root diagram library', tagline: 'five archetypes · three treatments',
    language: 'Language', pauseAll: 'Pause all motion', archetype: 'Archetype', markup: 'Markup',
    lede: 'Every diagram below is one c2r-diagram element: its own shadow root, shared stylesheets, a unique id prefix per instance, and one selection state that the drawing and the page’s buttons both read and write. Switch the language above: the drawings, cards, status lines and buttons all change at once.',
    static: 'Static', staticText: 'Baseline reference. No motion, no interaction.',
    interactive: 'Interactive', interactiveText: 'Hover, tap or Tab to a field; Enter pins it and Esc clears it. The buttons above the drawing are ordinary page HTML bound to it, and the diagram keeps them in step.',
    animated: 'Animated', animatedText: 'An ambient loop. Hover freezes it; its Pause button, or the page toggle at the top, shows the resting frame, which is also what prefers-reduced-motion gets.',
    raf: 'Animated, requestAnimationFrame clock', rafText: 'The same loop with motion="raf": script writes the clock each frame, as browsers without @property do. Reduced motion still gets the resting frame.',
    benchTitle: 'Robustness bench: language, network, teardown, registration, touch targets',
    benchIntro: 'Nothing below exists until this section is opened: every diagram here is created on demand, so the counters can be watched returning to zero.',
    countersTitle: 'Live counters', countersText: 'C2RDiagramElement.diagnostics(), refreshed twice a second: what the elements hold outside their own nodes, page-wide.',
    langTitle: 'Language, error and page controls', langText: 'A diagram, its page buttons and an error for an unknown diagram, all following the page language.',
    netTitle: 'Network: a diagram whose chunk fails',
    netText: 'A diagram registered with a loader this page controls. While the network is down every attempt fails (simulated HTTP 503): the element retries at 0, 0.5 and 1.5 s, then shows the error with Retry. Bring the network back and press Retry, or send the browser’s online event, which the element answers by itself.',
    netDown: 'Network down', netUp: 'Network up', netMount: 'Mount the diagram', netOnline: 'Send “online”', netRemove: 'Remove it',
    stormTitle: 'Teardown: 200 mounts and removals while a chunk is in flight',
    stormText: 'Creates 200 diagrams whose chunk takes 2 s to arrive and removes each at once. Nothing is left behind, and the late chunk touches nothing.',
    stormRun: 'Run 200 mount / unmount cycles',
    defineTitle: 'Registration: collisions never throw', defineText: 'define() reports a status per tag instead of throwing.', defineRun: 'Try five registrations',
    shrinkTitle: 'Touch targets under an ancestor transform: scale(0.6)',
    shrinkText: 'The wrapper shrinks the drawing after layout, which CSS cannot prevent. The element measures it, widens the drawing so every field’s target is back to 44 × 44 screen px (it scrolls), and reports a c2r-warning.',
    shrinkRun: 'Mount inside the scaled wrapper',
    log: {
      attemptFail: (n) => `attempt ${n}: HTTP 503 (simulated)`, attemptOk: (n) => `attempt ${n}: 200, loaded`,
      error: (d) => `c2r-error: ${d.reason}, retryable: ${d.retryable}`, ready: 'c2r-ready', mounted: 'mounted', removed: 'removed',
      down: 'network: down', up: 'network: up', online: 'window: online',
      counts: (w, d, e) => `${w.padEnd(12)} instances ${d.instances}, listeners ${d.listeners}, observers ${d.observers}, frames ${d.frames}, loads in flight ${d.pendingLoads}${e === undefined ? '' : `, events ${e}`}`,
      before: 'before:', after: 'just after:', later: '2.5 s later:',
      tries: ['again (default names)', 'custom names', 'custom names, again', 'invalid names', 'a tag another library owns'],
      warning: (d) => `c2r-warning: scale ${d.scale.toFixed(2)} (${d.message})`,
      smallest: (px, n) => `smallest field target on screen: ${px} px (${n} fields)`,
    },
  },
  tr: {
    skip: 'Diyagramlara atla', title: 'Crook2Root diyagram kitaplığı', tagline: 'beş arketip · üç işleniş',
    language: 'Dil', pauseAll: 'Tüm hareketi duraklat', archetype: 'Arketip', markup: 'İşaretleme',
    lede: 'Aşağıdaki her diyagram tek bir c2r-diagram öğesidir: kendi gölge kökü, paylaşılan stil sayfaları, örnek başına benzersiz bir kimlik öneki ve çizimle sayfanın düğmelerinin birlikte okuyup yazdığı tek bir seçim durumu. Yukarıdan dili değiştirin: çizimler, kartlar, durum satırları ve düğmeler aynı anda değişir.',
    static: 'Durağan', staticText: 'Temel başvuru. Hareket yok, etkileşim yok.',
    interactive: 'Etkileşimli', interactiveText: 'Bir alanın üzerine gelin, dokunun ya da Sekme ile gidin; Giriş onu sabitler, Esc temizler. Çizimin üstündeki düğmeler çizime bağlı sıradan sayfa HTML’idir ve diyagram onları güncel tutar.',
    animated: 'Canlandırılmış', animatedText: 'Kendiliğinden dönen bir döngü. Üzerine gelmek onu dondurur; Duraklat düğmesi ya da üstteki sayfa anahtarı dinlenme karesini gösterir; hareketin azaltılmasını isteyenler de bunu görür.',
    raf: 'Canlandırılmış, requestAnimationFrame saati', rafText: 'Aynı döngü, motion="raf" ile: saati her karede betik yazar, @property desteği olmayan tarayıcılardaki gibi. Hareketin azaltılması yine dinlenme karesini alır.',
    benchTitle: 'Dayanıklılık tezgâhı: dil, ağ, söküm, kayıt, dokunma hedefleri',
    benchIntro: 'Bu bölüm açılana kadar aşağıdakilerin hiçbiri yoktur: buradaki her diyagram istek üzerine oluşturulur, böylece sayaçların sıfıra döndüğü izlenebilir.',
    countersTitle: 'Canlı sayaçlar', countersText: 'Saniyede iki kez yenilenen C2RDiagramElement.diagnostics(): öğelerin kendi düğümleri dışında tuttukları, sayfa genelinde.',
    langTitle: 'Dil, hata ve sayfa denetimleri', langText: 'Bir diyagram, onun sayfa düğmeleri ve bilinmeyen bir diyagram için bir hata; hepsi sayfanın dilini izler.',
    netTitle: 'Ağ: parçası yüklenemeyen bir diyagram',
    netText: 'Yükleyicisini bu sayfanın denetlediği bir diyagram. Ağ kapalıyken her deneme başarısız olur (benzetilmiş HTTP 503): öğe 0, 0,5 ve 1,5 sn’de yeniden dener, sonra hatayı Tekrar dene düğmesiyle gösterir. Ağı geri getirip Tekrar dene’ye basın ya da tarayıcının online olayını gönderin; öğe buna kendiliğinden yanıt verir.',
    netDown: 'Ağ kapalı', netUp: 'Ağ açık', netMount: 'Diyagramı yerleştir', netOnline: '“online” gönder', netRemove: 'Kaldır',
    stormTitle: 'Söküm: bir parça yoldayken 200 yerleştirme ve kaldırma',
    stormText: 'Parçası 2 sn’de gelen 200 diyagram oluşturur ve her birini hemen kaldırır. Geride hiçbir şey kalmaz; geç gelen parça hiçbir şeye dokunmaz.',
    stormRun: '200 yerleştir / kaldır döngüsü çalıştır',
    defineTitle: 'Kayıt: çakışmalar hiçbir zaman hata fırlatmaz', defineText: 'define() hata fırlatmak yerine her etiket için bir durum bildirir.', defineRun: 'Beş kaydı dene',
    shrinkTitle: 'Üst öğede transform: scale(0.6) altında dokunma hedefleri',
    shrinkText: 'Sarmalayıcı çizimi yerleşimden sonra küçültür; CSS bunu önleyemez. Öğe bunu ölçer, her alanın hedefi ekranda yeniden 44 × 44 px olacak şekilde çizimi genişletir (çizim kayar) ve bir c2r-warning bildirir.',
    shrinkRun: 'Ölçeklenmiş sarmalayıcının içine yerleştir',
    log: {
      attemptFail: (n) => `deneme ${n}: HTTP 503 (benzetilmiş)`, attemptOk: (n) => `deneme ${n}: 200, yüklendi`,
      error: (d) => `c2r-error: ${d.reason}, yeniden denenebilir: ${d.retryable ? 'evet' : 'hayır'}`, ready: 'c2r-ready', mounted: 'yerleştirildi', removed: 'kaldırıldı',
      down: 'ağ: kapalı', up: 'ağ: açık', online: 'window: online',
      counts: (w, d, e) => `${w.padEnd(12)} örnek ${d.instances}, dinleyici ${d.listeners}, gözlemci ${d.observers}, kare ${d.frames}, yoldaki yükleme ${d.pendingLoads}${e === undefined ? '' : `, olay ${e}`}`,
      before: 'önce:', after: 'hemen sonra:', later: '2,5 sn sonra:',
      tries: ['yeniden (varsayılan adlar)', 'özel adlar', 'özel adlar, yeniden', 'geçersiz adlar', 'başka kitaplığın etiketi'],
      warning: (d) => `c2r-warning: ölçek ${d.scale.toFixed(2).replace('.', ',')} (${d.message})`,
      smallest: (px, n) => `ekrandaki en küçük alan hedefi: ${px.replace('.', ',')} px (${n} alan)`,
    },
  },
};
const lang = () => (document.documentElement.lang.startsWith('tr') ? 'tr' : 'en');
const T = () => PAGE[lang()];

function relabel() {
  const t = T();
  for (const el of document.querySelectorAll('[data-t]')) {
    const v = t[el.dataset.t];
    if (typeof v === 'string') el.textContent = v;
  }
  for (const h of document.querySelectorAll('h2[data-diagram]')) {
    const name = h.dataset.name;
    const local = lang() === 'tr' ? tr.diagrams[h.dataset.diagram]?.[name] ?? name : name;
    h.textContent = `${t.archetype} ${h.dataset.arch} · ${local}`;
  }
  const net = document.getElementById('net-toggle');
  if (net) net.textContent = net.getAttribute('aria-pressed') === 'true' ? t.netDown : t.netUp;
}
const select = document.getElementById('lang');
select.value = lang();
select.addEventListener('change', () => { document.documentElement.lang = select.value; relabel(); });
relabel();

/* ---- page-level motion toggle (WCAG 2.2.2) ---------------------------------- */
const motion = document.getElementById('motion');
const animated = () => [...document.querySelectorAll('c2r-diagram[treatment="animated"]')];
const sync = () => motion.setAttribute('aria-pressed', String(animated().every((d) => d.paused)));
motion.addEventListener('click', () => C2RDiagramElement.pauseAll(motion.getAttribute('aria-pressed') !== 'true'));
document.addEventListener('c2r-pause', sync);
new MutationObserver(sync).observe(document.querySelector('main'), { subtree: true, attributeFilter: ['paused'] });

/* ---- robustness bench (created on demand) ------------------------------------ */
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}) => Object.assign(document.createElement(tag), props);
const diagram = (key, treatment, id) => {
  const d = el('c2r-diagram', id ? { id } : {});
  d.setAttribute('diagram', key); d.setAttribute('treatment', treatment);
  return d;
};
const say = (id, line) => { const l = $(id); l.textContent += (l.textContent ? '\n' : '') + line; l.scrollTop = l.scrollHeight; };

if ($('bench')) {                       // absent when a test page replaces <main>
  // The bench borrows two built-in drawings for its own loaders: their files are
  // listed, with content hashes, in dist/size.json (same origin, connect-src 'self').
  const files = fetch(new URL('../dist/size.json', import.meta.url)).then((r) => r.json()).then((s) => s.lazy);
  const borrow = async (from, as) => {
    const hash = (await files)[`arch/${from}`];
    const m = await import(new URL(`../dist/esm/lazy/arch/${from}-${hash}.js`, import.meta.url).href);
    return { default: { ...m.default, key: as } };
  };

  let timer = null;
  $('bench').addEventListener('toggle', () => {
    if (!$('bench').open) { clearInterval(timer); timer = null; for (const s of ['lang-slot', 'net-slot', 'shrink-slot']) $(s).replaceChildren(); return; }
    const render = () => $('diag').replaceChildren(...Object.entries(C2RDiagramElement.diagnostics()).map(([k, v]) => {
      const d = el('div'); d.append(el('dt', { textContent: k }), el('dd', { textContent: String(v) })); return d; }));
    render(); timer = setInterval(render, 500);
    const controls = el('c2r-diagram-controls'); controls.setAttribute('for', 'bench-eth');
    $('lang-slot').replaceChildren(controls, diagram('eth', 'interactive', 'bench-eth'), diagram('nope', 'static'));
  });

  let down = true;
  registerDiagram({ key: 'flaky', arch: 'b', sizes: { static: [900, 400], interactive: [900, 380], animated: [900, 380] } },
    async (attempt) => {
      await new Promise((r) => setTimeout(r, 250));
      if (down) { say('net-log', T().log.attemptFail(attempt)); throw new Error('HTTP 503'); }
      say('net-log', T().log.attemptOk(attempt));
      return borrow('tcp', 'flaky');
    });
  $('net-toggle').addEventListener('click', (e) => {
    down = !down; e.currentTarget.setAttribute('aria-pressed', String(down));
    e.currentTarget.textContent = down ? T().netDown : T().netUp; say('net-log', down ? T().log.down : T().log.up);
  });
  $('net-mount').addEventListener('click', () => {
    const d = diagram('flaky', 'interactive', 'flaky');
    d.addEventListener('c2r-error', (e) => say('net-log', T().log.error(e.detail)));
    d.addEventListener('c2r-ready', () => say('net-log', T().log.ready));
    $('net-slot').replaceChildren(d); say('net-log', T().log.mounted);
  });
  $('net-online').addEventListener('click', () => { say('net-log', T().log.online); window.dispatchEvent(new Event('online')); });
  $('net-remove').addEventListener('click', () => { $('net-slot').replaceChildren(); say('net-log', T().log.removed); });

  registerDiagram({ key: 'slow', arch: 'e', sizes: { static: [900, 380], interactive: [900, 352], animated: [900, 354] } },
    async () => { await new Promise((r) => setTimeout(r, 2000)); return borrow('xor', 'slow'); });
  $('storm').addEventListener('click', () => {
    const L = T().log;
    const host = el('div'); document.body.append(host); let events = 0;
    say('storm-log', L.counts(L.before, C2RDiagramElement.diagnostics()));
    const count = () => { events++; };
    document.addEventListener('c2r-ready', count); document.addEventListener('c2r-error', count);
    for (let i = 0; i < 200; i++) { const d = diagram('slow', ['static', 'interactive', 'animated'][i % 3]); host.append(d); d.remove(); }
    host.remove();
    say('storm-log', L.counts(L.after, C2RDiagramElement.diagnostics(), events));
    setTimeout(() => {
      say('storm-log', L.counts(L.later, C2RDiagramElement.diagnostics(), events));
      document.removeEventListener('c2r-ready', count); document.removeEventListener('c2r-error', count);
    }, 2500);
  });

  $('define').addEventListener('click', () => {
    if (!customElements.get('bench-foreign')) customElements.define('bench-foreign', class extends HTMLElement {});
    const opts = [{}, { diagram: 'bench-diagram', controls: 'bench-controls' }, { diagram: 'bench-diagram', controls: 'bench-controls' },
                  { diagram: 'nodash', controls: 'Upper-Case' }, { diagram: 'bench-foreign', controls: 'bench-controls' }];
    opts.forEach((o, i) => {
      const r = define(o);
      say('define-log', `${T().log.tries[i].padEnd(28)} ${r.diagram}: ${r.status.diagram} · ${r.controls}: ${r.status.controls}`);
    });
  });

  $('shrink').addEventListener('click', () => {
    const d = diagram('eth', 'interactive');
    d.addEventListener('c2r-warning', (e) => say('shrink-log', T().log.warning(e.detail)));
    d.addEventListener('c2r-ready', () => requestAnimationFrame(() => {
      const hits = [...d.shadowRoot.querySelectorAll('.c2r-node')].map((n) => Math.max(...[...n.querySelectorAll('.c2r-hit')]
        .map((h) => { const r = h.getBoundingClientRect(); return Math.min(r.width, r.height); })));
      say('shrink-log', T().log.smallest(Math.min(...hits).toFixed(1), hits.length));
    }));
    $('shrink-slot').replaceChildren(d);
  });
}

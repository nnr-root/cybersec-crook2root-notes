// scripts/build.ts — bundle the package. Run after `python3 build.py` (npm run build does both).
// Node runs this file directly (--experimental-strip-types): no compile step for the build itself.
//
//   dist/esm/index.js     import '@crook2root/diagram'        registers the elements
//   dist/esm/core.js      import '@crook2root/diagram/core'   side-effect free; call define()
//   dist/esm/sanitize.js  import '@crook2root/diagram/sanitize'   (re-exports the lazy runtime)
//   dist/esm/lazy/        self-contained lazy modules: runtime, interactive, animated,
//                         arch/<key> (one per diagram); see src/core/load.ts
//   dist/esm/locales/tr.js import '@crook2root/diagram/locales/tr'   Turkish: UI + every diagram string
//   dist/fonts/           IBM Plex WOFF2 + c2r-fonts.css (no remote font service)
//   dist/c2r-tokens.css   the design tokens
//   dist/csp.txt          the demo's Content-Security-Policy
//   dist/types/           .d.ts
//   library.html          the demo, over HTTP (npm run serve): import map to real files, strict CSP
import { build, transform, type Metafile, type Plugin } from 'esbuild';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const at = (p: string): string => join(root, p);
const CORE_BUDGET_GZ = 5 * 1024;

rmSync(at('dist'), { recursive: true, force: true });

// Text imports are minified as they are bundled: CSS through esbuild's CSS
// minifier, SVG by dropping the whitespace between tags. Sources stay readable.
const minifyText: Plugin = {
  name: 'minify-text',
  setup(b) {
    b.onLoad({ filter: /\.(css|svg)$/ }, async (args) => {
      const src = readFileSync(args.path, 'utf8');
      const contents = args.path.endsWith('.css')
        ? (await transform(src, { loader: 'css', minify: true })).code.trim()
          // esbuild keeps the space after a custom property's colon and after a
          // var() fallback's comma; both are insignificant (values are trimmed).
          .replace(/(--[\w-]+):\s+/g, '$1:').replace(/(var\(--[\w-]+),\s+/g, '$1,')
        : src.replace(/>\s+</g, '><').trim();
      return { contents, loader: 'text' };
    });
  },
};

// 1. Lazy modules. Each is ONE self-contained file (splitting off): no static
//    imports, so a module that fails to load can be retried on its own with a
//    cache-busting URL (browsers cache failed module fetches per URL; a failed
//    shared chunk would poison every module importing it). Content-hashed
//    names: cache them forever.
const manifest = JSON.parse(readFileSync(at('src/archetypes/manifest.json'), 'utf8')) as
  { key: string; name: string; arch: string; territory: string }[];
const lazyEntries: Record<string, string> = {
  runtime: at('src/core/runtime.ts'),
  interactive: at('src/core/interactive.ts'),
  animated: at('src/core/animated.ts'),
  ...Object.fromEntries(manifest.map((d) => [`arch/${d.key}`, at(`src/archetypes/${d.key}.ts`)])),
};
const common = {
  bundle: true, format: 'esm', minify: true, sourcemap: true, metafile: true, target: ['es2022'],
  plugins: [minifyText], legalComments: 'none', logLevel: 'warning',
} as const;
const lazyResult = await build({
  ...common,
  entryPoints: lazyEntries,
  outdir: at('dist/esm/lazy'),
  entryNames: '[dir]/[name]-[hash]',
  splitting: false,
});
const LAZY: Record<string, string> = {};
for (const [out, meta] of Object.entries(lazyResult.metafile.outputs)) {
  if (!out.endsWith('.js') || !meta.entryPoint) continue;
  const name = Object.keys(lazyEntries).find((n) => resolve(root, meta.entryPoint!) === lazyEntries[n]);
  if (!name) throw new Error(`unmapped lazy output ${out}`);
  if (meta.imports.length) throw new Error(`lazy module ${name} imports ${meta.imports.map((i) => i.path).join(', ')}: must be self-contained`);
  // lazy/<name>-<hash>.js: the core stores only the hash (load.ts rebuilds the path).
  const file = relative(at('dist/esm'), at(out));
  const hash = /-([A-Z0-9]+)\.js$/.exec(file)?.[1];
  if (file !== `lazy/${name}-${hash}.js`) throw new Error(`unexpected lazy file name ${file}`);
  LAZY[name] = hash;
}
const LAZY_FILE = (name: string): string => `lazy/${name}-${LAZY[name]}.js`;

// 2. The core: dist/esm/core.js is ONE file (every export of
//    '@crook2root/diagram/core'); dist/esm/index.js is a two-line wrapper that
//    imports it and calls define(). The lazy file names are baked in (the
//    virtual module 'c2r:lazy') and resolved against core.js's own URL.
const lazyMap: Plugin = {
  name: 'c2r-lazy',
  setup(b) {
    b.onResolve({ filter: /^c2r:lazy$/ }, () => ({ path: 'c2r:lazy', namespace: 'c2r-lazy' }));
    b.onLoad({ filter: /.*/, namespace: 'c2r-lazy' }, () => ({ contents: `export default ${JSON.stringify(LAZY)}`, loader: 'js' }));
  },
};
const coreResult = await build({
  ...common,
  plugins: [minifyText, lazyMap],
  entryPoints: { core: at('src/core/index.ts'), 'locales/tr': at('src/locales/tr.ts') },
  outdir: at('dist/esm'),
  splitting: false,
});
// index.js: src/index.ts with its core imports pointed at the built core.js.
const toCore: Plugin = {
  name: 'to-core',
  setup(b) {
    b.onResolve({ filter: /^\.\/core\/(index|define)\.js$/ }, () => ({ path: './core.js', external: true }));
  },
};
const indexResult = await build({
  ...common,
  plugins: [toCore],
  entryPoints: { index: at('src/index.ts') },
  outdir: at('dist/esm'),
});
const result = { metafile: { inputs: {}, outputs: { ...coreResult.metafile.outputs, ...indexResult.metafile.outputs } } };
// sanitize.js: the public sanitiser entry is the lazy runtime module itself
// (re-exported), so element and page share one Trusted Types policy.
writeFileSync(at('dist/esm/sanitize.js'),
  `// @crook2root/diagram/sanitize — the sanitiser, shared with the element (one Trusted Types policy).\n`
  + `export { instantiate, parseTemplate, stampIds, TemplateError, UID_TOKEN } from './${LAZY_FILE('runtime')}';\n`);
for (const f of ['dist/esm/core.js', 'dist/esm/locales/tr.js']) {
  const imports = result.metafile.outputs[f]?.imports ?? [];
  if (imports.length) throw new Error(`${f} must be one file; it imports ${imports.map((i) => i.path).join(', ')}`);
}

// 3. Type declarations.
execFileSync(at('node_modules/.bin/tsc'), ['-p', at('tsconfig.json'), '--emitDeclarationOnly'], { stdio: 'inherit' });

// 4. What does a page actually download? Walk static imports only: dynamic
//    imports are fetched later, when a diagram needs them.
const outputs = result.metafile.outputs;
const allOutputs = { ...outputs, ...lazyResult.metafile.outputs };
const js = (p: string): boolean => p.endsWith('.js');
function initialGraph(entry: string, meta: Metafile['outputs']): string[] {
  const seen = new Set<string>();
  const walk = (file: string): void => {
    if (seen.has(file)) return;
    seen.add(file);
    for (const imp of meta[file]?.imports ?? []) {
      if (imp.kind === 'import-statement') walk(imp.external ? join(dirname(file), imp.path) : imp.path);
    }
  };
  walk(entry);
  return [...seen];
}
const gz = (file: string): number => gzipSync(readFileSync(at(file)), { level: 9 }).length;
const kb = (n: number): string => `${(n / 1024).toFixed(1)} KB`;
const rel = (p: string): string => relative(root, at(p));
const initial = initialGraph('dist/esm/index.js', outputs);
const initialGz = initial.reduce((n, f) => n + gz(f), 0);
console.log(`core (what import '@crook2root/diagram' loads): ${initial.length} files, ${kb(initialGz)} gzipped`
  + ` — budget ${kb(CORE_BUDGET_GZ)}${initialGz <= CORE_BUDGET_GZ ? '' : '  OVER BUDGET'}`);
for (const f of Object.keys(allOutputs).filter(js).sort()) {
  if (!initial.includes(f)) console.log(`  on demand  ${rel(f).padEnd(44)} ${kb(gz(f)).padStart(8)} gz`);
}
writeFileSync(at('dist/metafile.json'), JSON.stringify({ core: coreResult.metafile, index: indexResult.metafile, lazy: lazyResult.metafile }));
writeFileSync(at('dist/size.json'), JSON.stringify({ initial, initialGzip: initialGz, budget: CORE_BUDGET_GZ, lazy: LAZY }, null, 2));
if (initialGz > CORE_BUDGET_GZ) process.exitCode = 1;

// 5. Offline assets. IBM Plex Sans (400/500/600) and Mono (400/500), latin and
//    latin-ext subsets (Turkish needs ğ ı ş İ), as WOFF2 next to one stylesheet
//    with unicode-range, so a browser fetches only the subsets a page uses. No
//    remote font service: the package works air-gapped. @font-face must live
//    in the document (browsers ignore it inside shadow roots), so pages link
//    dist/fonts/c2r-fonts.css. The design tokens ship alongside.
mkdirSync(at('dist/fonts'), { recursive: true });
const fontFaces: string[] = [];
for (const [pkg, weights] of [['ibm-plex-sans', [400, 500, 600]], ['ibm-plex-mono', [400, 500]]] as const) {
  const dir = at(`node_modules/@fontsource/${pkg}`);
  for (const w of weights) {
    for (const subset of ['latin-ext', 'latin']) {
      // The per-weight stylesheet holds one block per subset, each with its unicode-range.
      const all = readFileSync(join(dir, `${w}.css`), 'utf8');
      const css = all.split(`/* ${pkg}-${subset}-${w}-normal */`)[1]?.split('}')[0] ?? '';
      const range = /unicode-range:\s*([^;]+);/.exec(css)?.[1];
      const family = /font-family:\s*'([^']+)'/.exec(css)?.[1];
      const file = `${pkg}-${subset}-${w}-normal.woff2`;
      if (!range || !family) throw new Error(`unexpected fontsource css ${pkg} ${subset} ${w}`);
      copyFileSync(join(dir, 'files', file), at(`dist/fonts/${file}`));
      fontFaces.push(`@font-face{font-family:'${family}';font-style:normal;font-weight:${w};font-display:swap;`
        + `src:url(./${file}) format('woff2');unicode-range:${range}}`);
    }
  }
}
writeFileSync(at('dist/fonts/c2r-fonts.css'), `/* IBM Plex, SIL Open Font License 1.1 (OFL.txt). Generated by scripts/build.ts. */\n${fontFaces.join('\n')}\n`);
copyFileSync(at('node_modules/@fontsource/ibm-plex-sans/LICENSE'), at('dist/fonts/OFL.txt'));
copyFileSync(at('../c2r-tokens.css'), at('dist/c2r-tokens.css'));

// 6. The demo, library.html: served over HTTP (npm run serve), every module a
//    real file reached through a standard import map, the page's script and
//    styles in demo/, a strict Content-Security-Policy whose only inline
//    allowance is the import map's hash. Nothing is inlined as a data: URL.
const importMap = JSON.stringify({
  imports: {
    '@crook2root/diagram': './dist/esm/index.js',
    '@crook2root/diagram/core': './dist/esm/core.js',
    '@crook2root/diagram/sanitize': './dist/esm/sanitize.js',
    '@crook2root/diagram/locales/tr': './dist/esm/locales/tr.js',
  },
}, null, 2);
const mapHash = createHash('sha256').update(importMap).digest('base64');
export const CSP = [
  "default-src 'none'", `script-src 'self' 'sha256-${mapHash}'`, "style-src 'self'", "font-src 'self'",
  "img-src 'self'", "connect-src 'self'", "base-uri 'none'", "form-action 'none'", "object-src 'none'",
  "require-trusted-types-for 'script'", 'trusted-types c2r-diagram',
].join('; ');
writeFileSync(at('dist/csp.txt'), `${CSP}\n`);
const esc = (s: string): string => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const markup = (code: string): string =>
  `<details class="markup"><summary data-t="markup">Markup</summary><pre><code>${esc(code)}</code></pre></details>`;
const setup = `<script type="importmap">
{ "imports": { "@crook2root/diagram": "/dist/esm/index.js",
               "@crook2root/diagram/locales/tr": "/dist/esm/locales/tr.js" } }
</script>
<link rel="stylesheet" href="/dist/fonts/c2r-fonts.css">
<script type="module">
  import { defineMessages } from '@crook2root/diagram';     // registers the elements
  import tr from '@crook2root/diagram/locales/tr';
  defineMessages('tr', tr);                                  // UI + every diagram string
  document.documentElement.lang = 'tr';                      // live: everything re-labels
</script>`;
const sections = manifest.map((d, i) => `
<section class="arch" id="arch-${d.arch}" data-territory="${d.territory}" aria-labelledby="h-${d.key}">
  <h2 id="h-${d.key}" data-diagram="${d.key}" data-arch="${d.arch.toUpperCase()}" data-name="${esc(d.name)}">Archetype ${d.arch.toUpperCase()} · ${esc(d.name)}</h2>
  ${i === 0 ? markup(setup) : ''}
  <h3 data-t="static">Static</h3>
  <p data-t="staticText">Baseline reference. No motion, no interaction.</p>
  <c2r-diagram diagram="${d.key}" treatment="static"></c2r-diagram>
  ${markup(`<c2r-diagram diagram="${d.key}" treatment="static"></c2r-diagram>`)}
  <h3 data-t="interactive">Interactive</h3>
  <p data-t="interactiveText">Hover, tap or Tab to a field.</p>
  <c2r-diagram-controls for="d-${d.key}"></c2r-diagram-controls>
  <c2r-diagram id="d-${d.key}" diagram="${d.key}" treatment="interactive"></c2r-diagram>
  ${markup(`<c2r-diagram-controls for="d-${d.key}"></c2r-diagram-controls>   <!-- one button per field -->
<c2r-diagram id="d-${d.key}" diagram="${d.key}" treatment="interactive"></c2r-diagram>
<!-- or bind any element of the page: -->
<button data-c2r-for="d-${d.key}" data-c2r-key="…">…</button>`)}
  <h3 data-t="animated">Animated</h3>
  <p data-t="animatedText">An ambient loop.</p>
  <c2r-diagram diagram="${d.key}" treatment="animated"></c2r-diagram>
  ${markup(`<c2r-diagram diagram="${d.key}" treatment="animated"></c2r-diagram>`)}${d.key === 'tcp' ? `
  <h3 data-t="raf">Animated, requestAnimationFrame clock</h3>
  <p data-t="rafText">The same loop with motion="raf".</p>
  <c2r-diagram diagram="tcp" treatment="animated" motion="raf"></c2r-diagram>
  ${markup('<c2r-diagram diagram="tcp" treatment="animated" motion="raf"></c2r-diagram>')}` : ''}
</section>`).join('\n');
const page = readFileSync(at('library.src.html'), 'utf8')
  .replace('<!--{{CSP}}-->', () => CSP)
  .replace('<!--{{IMPORTMAP}}-->', () => `<script type="importmap">${importMap}</script>`)
  .replace('<!--{{SECTIONS}}-->', () => sections);
if (/data:text\/javascript|fonts\.googleapis|style="|<script>(?!\s*$)/.test(page)) throw new Error('library.html must carry no data: modules, remote fonts, inline styles or inline scripts');
writeFileSync(at('library.html'), page);
console.log(`library.html ${kb(statSync(at('library.html')).size)} (HTTP demo: import map + ${Object.keys(allOutputs).filter(js).length} module files; CSP in dist/csp.txt)`);

// 7. examples/audit.html: every archetype in every treatment, English and
//    Turkish side by side (lang="en" / lang="tr" on the wrapper; the elements
//    follow it), with the diagram's dictionary and the exact markup. Same
//    strict CSP; no inline script at all (audit.js is a file), so script-src is
//    just 'self'.
const PIN: Record<string, string> = { eth: 'fcs', tcp: '3', mem: 'rip', net: 'target', xor: '0' };
const auditCsp = CSP.replace(/ 'sha256-[^']+'/, '');
const pair = (d: { key: string }, treatment: string): string => (['en', 'tr'] as const).map((lang) => {
  const id = `${d.key}-${lang}`;
  const el = treatment === 'interactive'
    ? `<c2r-diagram-controls for="${id}"></c2r-diagram-controls>\n      <c2r-diagram id="${id}" diagram="${d.key}" treatment="interactive" active="${PIN[d.key]}"></c2r-diagram>`
    : `<c2r-diagram diagram="${d.key}" treatment="${treatment}"></c2r-diagram>`;
  return `    <figure lang="${lang}" class="lang-${lang}">
      <figcaption>${lang === 'en' ? 'English · lang="en"' : 'Türkçe · lang="tr"'}</figcaption>
      ${el}
    </figure>`;
}).join('\n');
const auditSections = manifest.map((d) => {
  const example = `<section lang="tr">
  <c2r-diagram diagram="${d.key}" treatment="static"></c2r-diagram>
  <c2r-diagram-controls for="${d.key}-tr"></c2r-diagram-controls>
  <c2r-diagram id="${d.key}-tr" diagram="${d.key}" treatment="interactive" active="${PIN[d.key]}"></c2r-diagram>
  <c2r-diagram diagram="${d.key}" treatment="animated"></c2r-diagram>
</section>`;
  return `
<section class="arch" id="${d.key}" data-territory="${d.territory}" aria-labelledby="h-${d.key}">
  <h2 id="h-${d.key}">${d.arch.toUpperCase()} · ${esc(d.name)} <code>diagram="${d.key}"</code></h2>
  <h3>Static</h3>
  <div class="pair">
${pair(d, 'static')}
  </div>
  <h3>Interactive <span class="note">· pinned: active="${PIN[d.key]}"</span></h3>
  <div class="pair">
${pair(d, 'interactive')}
  </div>
  <h3>Animated</h3>
  <div class="pair">
${pair(d, 'animated')}
  </div>
  <details class="dict" data-diagram="${d.key}"><summary>Dictionary: every string of this diagram, English → Türkçe</summary></details>
  <details class="markup"><summary>Markup (Turkish)</summary><pre><code>${esc(example)}</code></pre></details>
</section>`;
}).join('\n');
writeFileSync(at('examples/audit.html'), `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="${auditCsp}">
<title>c2r-diagram · EN / TR audit</title>
<link rel="stylesheet" href="../dist/fonts/c2r-fonts.css">
<link rel="stylesheet" href="../dist/c2r-tokens.css">
<link rel="stylesheet" href="../demo/demo.css">
<link rel="stylesheet" href="./audit.css">
<script type="module" src="./audit.js"></script>
</head>
<body>
<header><div class="bar"><h1>c2r-diagram · English / Turkish audit</h1>
  <span>5 archetypes × 3 treatments × 2 languages · generated by scripts/build.ts</span>
  <button type="button" class="c2r-control" id="motion" aria-pressed="false">Pause all motion</button></div></header>
<main id="main">
  <p class="lede">Each pair shows the same element twice. The only difference is the lang attribute on its wrapper:
  the drawing's own text, the card, the status lines, the Pause button and the page buttons all come from the
  message bundle for that language (defineMessages('tr', tr) from @crook2root/diagram/locales/tr). Identifiers such
  as SYN, ACK or EtherType are kept on purpose and are marked in each dictionary.</p>
${auditSections}
</main>
</body>
</html>
`);
console.log('examples/audit.html (EN / TR, every archetype and treatment)');

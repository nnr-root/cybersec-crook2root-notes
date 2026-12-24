/* Build-time text imports (esbuild `loader: text`, or Vite `?raw`). */
declare module '*.svg' {
  const markup: string;
  export default markup;
}
declare module '*.css' {
  const css: string;
  export default css;
}

/* Lazy module name -> content hash (file: lazy/<name>-<hash>.js next to the
   core). A virtual module that scripts/build.ts fills in after building the
   lazy modules. */
declare module 'c2r:lazy' {
  const files: Readonly<Record<string, string>>;
  export default files;
}

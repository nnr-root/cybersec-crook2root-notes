type AttrValue = string | number | boolean | null | undefined;
type Child = Node | string | null | undefined | false;
export declare function h<K extends keyof HTMLElementTagNameMap>(tag: K, attrs?: Readonly<Record<string, AttrValue>>, ...children: readonly Child[]): HTMLElementTagNameMap[K];
export {};

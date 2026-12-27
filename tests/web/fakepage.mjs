// Just enough DOM to run the real web/app.js under Node. Elements exist only for the ids that
// web/index.html has, so a control missing from the page fails here as it would in a browser.
import { readFileSync } from 'node:fs';

export const html = readFileSync(new URL('../../web/index.html', import.meta.url), 'utf8');

class Style {
  setProperty(k, v) { this[k] = v; }
}

class El {
  constructor() {
    Object.assign(this, { style: new Style(), dataset: {}, children: [], on: {}, value: '', hidden: false, text: '' });
    this.classList = { add() {}, remove() {} };
  }
  set textContent(t) { this.text = t; this.children = []; }
  get textContent() { return this.text + this.children.map((c) => c.textContent ?? c).join(' '); }
  addEventListener(type, fn) { (this.on[type] ??= []).push(fn); }
  async fire(type) { for (const fn of this.on[type] ?? []) await fn({ preventDefault() {} }); }
  click() { return this.fire('click'); }
  append(...c) { this.children.push(...c); }
  replaceChildren(...c) { this.text = ''; this.children = c; }
}

export async function openPage() {
  const byId = Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(([, id]) => [id, new El()]));
  const found = {};
  const downloads = [];
  const globals = {
    document: { documentElement: new El(), getElementById: (id) => byId[id] ?? null,
      querySelector: (s) => (found[s] ??= new El()), createElement: () => new El() },
    localStorage: { getItem: () => null, setItem() {} },
    location: { hostname: 'localhost', protocol: 'http:', origin: 'http://localhost' },
  };
  for (const [k, value] of Object.entries(globals)) Object.defineProperty(globalThis, k, { value, configurable: true });
  URL.createObjectURL = (blob) => { downloads.push(blob); return 'blob:'; };
  URL.revokeObjectURL = () => {};
  if (byId.vision) byId.vision.value = 'normal';
  await import('../../web/app.js');
  const saved = async (button) => {
    await byId[button].click();
    return downloads.pop().text();
  };
  return { byId, saved,
    use: async (theme) => { byId['theme-paste'].value = JSON.stringify(theme); await byId['use-paste'].click(); } };
}

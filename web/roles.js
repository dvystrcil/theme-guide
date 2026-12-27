// VS Code colour theme -> theme-guide roles, in the browser. A line-for-line port of
// themeguide/roles.py; tests/test_web_parity.py checks that both give identical results.
// The rules are docs/roles.md. Every role is a #rrggbb this module wrote.

export const ROLES = ['bg', 'fg', 'muted', 'line', 'surface2', 'chrome', 'accent', 'on_accent', 'link',
  'hover', 'control', 'info', 'success', 'warning', 'error'];

// Status colours differ per palette; the reasons are in docs/roles.md, "Status colours".
export const BUILTIN = {
  dark: { bg: '#161614', fg: '#ecebe6', muted: '#9c9a92', line: '#33322e', accent: '#4fc39a',
    info: '#3c89e5', success: '#00c894', warning: '#ff950b', error: '#f44933' },
  light: { bg: '#fbfaf7', fg: '#1d1d1b', muted: '#6b6a65', line: '#e4e1d8', accent: '#0b6e4f',
    info: '#1989e9', success: '#186a02', warning: '#c27400', error: '#ce0b45' },
};

export const MIN_CONTRAST = 3.0;

const HEX = /^#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/;
const NAME_BAD = /[^A-Za-z0-9 _.,()+&'-]/g;

// ---- JSONC ---------------------------------------------------------------------------
function stringEnd(s, i) {
  let j = i + 1;
  while (j < s.length && s[j] !== '"') j += s[j] === '\\' ? 2 : 1;
  return j + 1;
}

export function stripJsonc(src) {
  const out = [];
  let i = 0;
  const n = src.length;
  while (i < n) {
    if (src[i] === '"') {
      const j = stringEnd(src, i);
      out.push(src.slice(i, j));
      i = j;
    } else if (src.startsWith('//', i)) {
      while (i < n && src[i] !== '\n') i += 1;
    } else if (src.startsWith('/*', i)) {
      const e = src.indexOf('*/', i + 2);
      i = e < 0 ? n : e + 2;
    } else {
      out.push(src[i]);
      i += 1;
    }
  }
  const s = out.join('');
  const res = [];
  let k = 0;
  while (k < s.length) {
    const c = s[k];
    if (c === '"') {
      const j = stringEnd(s, k);
      res.push(s.slice(k, j));
      k = j;
      continue;
    }
    if (c === ',') {
      let j = k + 1;
      while (j < s.length && /\s/.test(s[j])) j += 1;
      if (j < s.length && (s[j] === '}' || s[j] === ']')) {
        k += 1;
        continue;
      }
    }
    res.push(c);
    k += 1;
  }
  return res.join('');
}

export function loadTheme(src) {
  const t = JSON.parse(stripJsonc(src));
  if (t === null || typeof t !== 'object' || Array.isArray(t)) throw new Error('a VS Code theme is a JSON object');
  return t;
}

// ---- colours -------------------------------------------------------------------------
export function parseColor(s) {
  if (typeof s !== 'string') return null;
  const m = HEX.exec(s.replace(/^ +| +$/g, ''));
  if (!m) return null;
  let h = m[1];
  if (h.length <= 4) h = [...h].map((c) => c + c).join('');
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  return [r, g, b, h.length === 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1.0];
}

export const toHex = (r, g, b) => '#' + [r, g, b]
  .map((x) => Math.floor(Math.max(0, Math.min(255, x)) + 0.5).toString(16).padStart(2, '0')).join('');

export function over(fg, bg) {
  const f = parseColor(fg);
  const b = parseColor(bg);
  if (!f) return null;
  if (!b || f[3] >= 1) return toHex(f[0], f[1], f[2]);
  const a = f[3];
  return toHex(...[0, 1, 2].map((i) => f[i] * a + b[i] * (1 - a)));
}

export function mix(a, b, t) {
  const x = parseColor(a);
  const y = parseColor(b);
  return toHex(...[0, 1, 2].map((i) => x[i] + (y[i] - x[i]) * t));
}

export function contrast(a, b) {
  const lum = (c) => {
    const lin = c.slice(0, 3).map((v) => (v / 255 <= 0.04045 ? (v / 255) / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  };
  const [la, lb] = [lum(parseColor(a)), lum(parseColor(b))].sort((p, q) => q - p);
  return (la + 0.05) / (lb + 0.05);
}

// Python's max() keeps the first of equal keys; so does this.
export const bestTextOn = (color) => (contrast('#ffffff', color) > contrast('#000000', color) ? '#ffffff' : '#000000');

// ---- mapping -------------------------------------------------------------------------
const colorsOf = (t) => (t.colors && typeof t.colors === 'object' && !Array.isArray(t.colors) ? t.colors : {});

export function themeType(t) {
  const ty = String(t.type || '').toLowerCase();
  if (ty === 'light' || ty === 'hc-light') return 'light';
  if (ty === 'dark' || ty === 'hc-black' || ty === 'hc') return 'dark';
  const bg = parseColor(colorsOf(t)['editor.background']);
  if (bg && (0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]) / 255 > 0.5) return 'light';
  return 'dark';
}

export function safeName(t) {
  return String(t.name || 'Imported theme').replace(NAME_BAD, '').slice(0, 100).trim() || 'Imported theme';
}

export function vscodeToRoles(t) {
  const ty = themeType(t);
  const base = BUILTIN[ty];
  const c = colorsOf(t);

  const bg = over(c['editor.background'], base.bg) || base.bg;
  const on = (...keys) => {
    for (const k of keys) {
      const v = over(c[k], bg);
      if (v) return v;
    }
    return null;
  };
  const readable = (...keys) => {
    for (const k of keys) {
      const v = on(k);
      if (v && contrast(v, bg) >= MIN_CONTRAST) return [k, v];
    }
    return [null, null];
  };

  const fgGiven = on('editor.foreground', 'foreground');
  const fg = fgGiven || base.fg;
  const surface2 = on('editorGroupHeader.tabsBackground', 'sideBar.background', 'activityBar.background')
    || mix(bg, fg, 0.05);
  let [accentKey, accent] = readable('button.background', 'focusBorder', 'textLink.foreground');
  accent = accent || base.accent;
  const onAccent = (accentKey === 'button.background' ? on('button.foreground') : null) || bestTextOn(accent);

  const r = {
    bg,
    fg,
    muted: on('descriptionForeground') || (fgGiven ? mix(fg, bg, 0.3) : base.muted),
    line: on('panel.border', 'editorGroup.border') || (fgGiven ? mix(fg, bg, 0.8) : base.line),
    surface2,
    chrome: on('titleBar.activeBackground', 'activityBar.background') || surface2,
    accent,
    on_accent: onAccent,
    link: readable('textLink.foreground')[1] || accent,
    hover: on('list.hoverBackground') || mix(bg, accent, 0.2),
    control: on('button.secondaryBackground') || mix(bg, fg, 0.15),
    info: on('terminal.ansiBlue') || base.info,
    success: on('terminal.ansiGreen') || base.success,
    warning: on('terminal.ansiYellow') || base.warning,
    error: on('errorForeground', 'terminal.ansiRed') || base.error,
  };
  return { name: safeName(t), type: ty, roles: r };
}

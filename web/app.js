// The theme-guide page: load a VS Code theme, preview it, export or send Fluidd's custom.css,
// or download an OrcaSlicer theme file.
// Everything runs in the browser. Nothing leaves the page unless "Send to printer" is used,
// and then only to the Moonraker address the user typed.
import { ROLES, bestTextOn, loadTheme, vscodeToRoles } from './roles.js';
import { STATUS, simulateRoles, statusWarnings, warningText } from './colorblind.js';
import { render, apply, START } from './fluidd.js';
import { dumps as orcaDumps } from './orca.js';
import { parseRef, importFromOpenVsx, loadTheme as loadVsixTheme, preselect } from './vsix.js';

const $ = (id) => document.getElementById(id);
const HEX6 = /^#[0-9a-f]{6}$/;
const MOONRAKER_KEY = 'theme-guide.moonraker';

let theme = vscodeToRoles({ name: 'theme-guide dark (built-in)', type: 'dark' });
let existingCss = '';

function setStatus(el, text, kind = '') {
  el.textContent = text;
  el.className = `status ${kind}`;
}

function output() {
  return apply(existingCss, render(theme, { layout: $('layout').checked }));
}

function setRoles(el, roles) {
  for (const role of ROLES) {
    const v = roles[role];
    if (HEX6.test(v)) el.style.setProperty(`--tg-${role.replace(/_/g, '-')}`, v);  // roles.js only writes #rrggbb
  }
}

// The preview and the swatches show the chosen vision type. Everything else, the exports included,
// uses theme.roles.
function paint() {
  const root = document.documentElement;
  const shown = simulateRoles(theme.roles, $('vision').value);
  setRoles(root, theme.roles);
  setRoles($('preview'), shown);
  for (const k of STATUS) {
    document.querySelector(`.fl-chip.${k}`).style.setProperty('--on', bestTextOn(shown[k]));
  }
  root.dataset.type = theme.type;
  $('theme-name').textContent = `— ${theme.name} (${theme.type})`;

  const list = $('swatches');
  list.replaceChildren(...ROLES.map((role) => {
    const li = document.createElement('li');
    const sw = document.createElement('i');
    sw.style.background = shown[role];
    const label = document.createElement('span');
    const b = document.createElement('b');
    b.textContent = role;
    const code = document.createElement('code');
    code.textContent = theme.roles[role];
    label.append(b, code);
    li.append(sw, label);
    return li;
  }));

  const warnings = statusWarnings(theme.roles);
  $('cvd-warning').hidden = !warnings.length;
  $('cvd-pairs').replaceChildren(...warnings.map((w) => {
    const li = document.createElement('li');
    li.textContent = warningText(w);
    return li;
  }));

  try {
    $('output').value = output();
  } catch (e) {
    $('output').value = '';
    setStatus($('css-status'), e.message, 'err');
  }
}

function useThemeText(text, source) {
  try {
    theme = vscodeToRoles(loadTheme(text));
    setStatus($('theme-status'), `Loaded “${theme.name}” from ${source}.`, 'ok');
    paint();
  } catch (e) {
    setStatus($('theme-status'), `Not a VS Code theme: ${e.message}`, 'err');
  }
}

function wireDrop(labelId, inputId, onText) {
  const label = $(labelId);
  const input = $(inputId);
  const read = (file) => file && file.text().then((t) => onText(t, file.name));
  input.addEventListener('change', () => read(input.files[0]));
  label.addEventListener('dragover', (e) => { e.preventDefault(); label.classList.add('over'); });
  label.addEventListener('dragleave', () => label.classList.remove('over'));
  label.addEventListener('drop', (e) => {
    e.preventDefault();
    label.classList.remove('over');
    read(e.dataTransfer.files[0]);
  });
}

// ---- import from a theme site (Open VSX) -------------------------------------------------
let imported = null;  // { vsix, themes, version, license, page, ref }

async function showVariant(index) {
  const status = $('import-status');
  try {
    const t = await loadVsixTheme(imported.vsix, index);
    theme = vscodeToRoles(t);
    const lic = imported.license ? `, licence ${imported.license}` : '';
    setStatus(status, `Loaded “${theme.name}” from Open VSX (${imported.ref}${imported.version ? ' ' + imported.version : ''}${lic}).`, 'ok');
    setStatus($('theme-status'), '');
    paint();
  } catch (e) {
    setStatus(status, e.message, 'err');
  }
}

$('import').addEventListener('click', async () => {
  const status = $('import-status');
  const select = $('variant');
  select.hidden = true;
  $('variant-label').hidden = true;
  let ref;
  try {
    ref = parseRef($('ref').value);
  } catch (e) {
    setStatus(status, e.message, 'err');
    return;
  }
  setStatus(status, `Downloading ${ref.pub}.${ref.ext} from Open VSX…`);
  $('import').disabled = true;
  try {
    imported = { ...(await importFromOpenVsx(ref.pub, ref.ext)), ref: `${ref.pub}.${ref.ext}` };
  } catch (e) {
    const hint = /not on Open VSX/.test(e.message) ? ' Some themes are only on the VS Code Marketplace: download the theme file there and use the file option below.' : '';
    setStatus(status, e.message + '.' + hint, 'err');
    imported = null;
    return;
  } finally {
    $('import').disabled = false;
  }
  const chosen = preselect(imported.themes, ref.slug);
  if (imported.themes.length > 1) {
    select.replaceChildren(...imported.themes.map((t) => {
      const o = document.createElement('option');
      o.value = String(t.index);
      o.textContent = t.label;
      return o;
    }));
    select.value = String(chosen ?? imported.themes[0].index);
    select.hidden = false;
    $('variant-label').hidden = false;
  }
  await showVariant(chosen ?? imported.themes[0].index);
});

$('ref').addEventListener('keydown', (e) => { if (e.key === 'Enter') $('import').click(); });
$('variant').addEventListener('change', () => imported && showVariant(Number($('variant').value)));

wireDrop('drop', 'theme-file', useThemeText);
wireDrop('drop-css', 'css-file', (text, name) => {
  existingCss = text;
  setStatus($('css-status'), `Keeping ${name}; the theme-guide block goes after it.`, 'ok');
  paint();
});
$('use-paste').addEventListener('click', () => useThemeText($('theme-paste').value, 'pasted text'));
$('layout').addEventListener('change', paint);
$('vision').addEventListener('change', paint);

function download(text, type, name) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

$('download').addEventListener('click', () => download(output(), 'text/css', 'custom.css'));
$('download-orca').addEventListener('click', () => download(orcaDumps(theme), 'application/json', 'theme.json'));

$('copy').addEventListener('click', async () => {
  await navigator.clipboard.writeText(output());
  $('copy').textContent = 'Copied';
  setTimeout(() => { $('copy').textContent = 'Copy'; }, 1500);
});

// ---- send to printer ---------------------------------------------------------------------
function moonrakerBase(raw) {
  const u = new URL(raw.trim());
  if (u.protocol !== 'http:' && u.protocol !== 'https:') throw new Error('use an http:// or https:// address');
  return u.origin + u.pathname.replace(/\/+$/, '');
}

// Only a copy of this page served from the user's own machine or LAN sends to a printer. A hosted
// copy (GitHub Pages) would need its address in Moonraker's cors_domains, which hands that whole
// origin the printer; the owner chose not to (2026-12-19). The hosted page offers download instead.
const LOCAL_HOST = /^(localhost|127\.0\.0\.1|\[::1\])$|\.(local|lan|localhost)$/;
if (!LOCAL_HOST.test(location.hostname)) {
  $('send-box').hidden = true;
  $('send-hosted').hidden = false;
}

$('moonraker').value = localStorage.getItem(MOONRAKER_KEY) || '';

$('send').addEventListener('click', async () => {
  const status = $('send-status');
  let base;
  try {
    base = moonrakerBase($('moonraker').value);
  } catch (e) {
    setStatus(status, `Moonraker address: ${e.message}.`, 'err');
    return;
  }
  if (location.protocol === 'https:' && base.startsWith('http:')) {
    setStatus(status, 'Browsers block an https page from sending to an http printer. Download the file instead, '
      + 'or open this page over http (for example `python3 -m http.server -d web` in a theme-guide checkout).', 'err');
    return;
  }
  localStorage.setItem(MOONRAKER_KEY, $('moonraker').value.trim());
  setStatus(status, 'Reading the printer’s current custom.css…');
  try {
    const cur = await fetch(`${base}/server/files/config/.fluidd-theme/custom.css`, { cache: 'no-store' });
    let current = '';
    if (cur.ok) current = await cur.text();
    else if (cur.status !== 404) throw new Error(`reading custom.css: HTTP ${cur.status}`);

    const css = apply(current, render(theme, { layout: $('layout').checked }));
    const form = new FormData();
    form.append('root', 'config');
    form.append('path', '.fluidd-theme');
    form.append('file', new Blob([css], { type: 'text/css' }), 'custom.css');
    const up = await fetch(`${base}/server/files/upload`, { method: 'POST', body: form });
    if (!up.ok) throw new Error(`upload: HTTP ${up.status}`);
    const what = !current.trim() ? 'Created custom.css'
      : current.split('\n').some((l) => l.trim() === START) ? 'Replaced the theme-guide block in custom.css'
        : 'Added the theme-guide block after your existing custom.css';
    setStatus(status, `${what}. Reload Fluidd to see it.`, 'ok');
  } catch (e) {
    setStatus(status, `${e.message}. If this is a network or CORS error, add this page’s address `
      + `(${location.origin}) to cors_domains in moonraker.conf, or download the file instead.`, 'err');
  }
});

paint();

// The theme-guide page: load a VS Code theme, preview it, export or send Fluidd's custom.css.
// Everything runs in the browser. Nothing leaves the page unless "Send to printer" is used,
// and then only to the Moonraker address the user typed.
import { ROLES, loadTheme, vscodeToRoles } from './roles.js';
import { render, apply, START } from './fluidd.js';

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

function paint() {
  const root = document.documentElement;
  for (const role of ROLES) {
    const v = theme.roles[role];
    if (HEX6.test(v)) root.style.setProperty(`--tg-${role.replace(/_/g, '-')}`, v);  // roles.js only writes #rrggbb
  }
  root.dataset.type = theme.type;
  $('theme-name').textContent = `— ${theme.name} (${theme.type})`;

  const list = $('swatches');
  list.replaceChildren(...ROLES.map((role) => {
    const li = document.createElement('li');
    const sw = document.createElement('i');
    sw.style.background = theme.roles[role];
    const label = document.createElement('span');
    const b = document.createElement('b');
    b.textContent = role;
    const code = document.createElement('code');
    code.textContent = theme.roles[role];
    label.append(b, code);
    li.append(sw, label);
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

wireDrop('drop', 'theme-file', useThemeText);
wireDrop('drop-css', 'css-file', (text, name) => {
  existingCss = text;
  setStatus($('css-status'), `Keeping ${name}; the theme-guide block goes after it.`, 'ok');
  paint();
});
$('use-paste').addEventListener('click', () => useThemeText($('theme-paste').value, 'pasted text'));
$('layout').addEventListener('change', paint);

$('download').addEventListener('click', () => {
  const url = URL.createObjectURL(new Blob([output()], { type: 'text/css' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: 'custom.css' });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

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

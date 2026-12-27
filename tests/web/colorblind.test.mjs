import { test } from 'node:test';
import assert from 'node:assert/strict';
import { MIN_DISTANCE, VISIONS, statusWarnings, warningText } from '../../web/colorblind.js';
import { BUILTIN, vscodeToRoles } from '../../web/roles.js';
import { openPage, html } from './fakepage.mjs';

// The status colours theme-guide shipped before #14. Their distances were measured there: success/error
// 2.6 deutan, success/warning 3.9 protan, info/success 4.6 tritan.
const CLOSE = { name: 'Close', type: 'dark', colors: { 'editor.background': '#161614', 'terminal.ansiBlue': '#2196f3',
  'terminal.ansiGreen': '#4caf50', 'terminal.ansiYellow': '#fb8c00', errorForeground: '#ff5252' } };
const texts = (theme) => statusWarnings(vscodeToRoles(theme).roles).map(warningText);

test('a hard-to-tell-apart pair gives a warning that names the pair, the vision type and the distance', () => {
  const all = texts(CLOSE);
  assert.match(all.find((t) => t.startsWith('success and error:')), /deutan \(2\.6\)/);
  assert.match(all.find((t) => t.startsWith('success and warning:')), /protan \(3\.8\)/);  // 3.86, rounded down
  assert.match(all.find((t) => t.startsWith('info and success:')), /tritan \(4\.5\)/);  // 4.56, rounded down
});

test('two identical status colours are flagged for normal vision too', () => {
  const same = { ...CLOSE, colors: { ...CLOSE.colors, 'terminal.ansiGreen': '#ff5252' } };
  assert.match(texts(same).find((t) => t.startsWith('success and error:')), /normal vision \(0\.0\)/);
});

test('a well-separated theme gives no warning', () => {
  for (const type of ['dark', 'light']) assert.deepEqual(statusWarnings(BUILTIN[type]), [], type);
});

const page = await openPage();

test('the page shows the warning for a close theme and hides it again for a well-separated one', async () => {
  await page.use(CLOSE);
  assert.equal(page.byId['cvd-warning'].hidden, false);
  assert.ok(html.includes(`under ${MIN_DISTANCE} is hard`));
  assert.match(page.byId['cvd-pairs'].textContent, /success and error: deutan \(2\.6\)/);
  await page.use({ type: 'light' });
  assert.equal(page.byId['cvd-warning'].hidden, true);
});

test('the page offers every vision type', () => {
  const select = /<select id="vision">(.*?)<\/select>/s.exec(html)[1];
  assert.deepEqual([...select.matchAll(/value="(\w+)"/g)].map((m) => m[1]), VISIONS);
});

test('the preview changes with the vision type; the exported files stay byte-identical', async () => {
  await page.use(CLOSE);
  const exported = async () => [await page.saved('download'), await page.saved('download-orca'), page.byId.output.value];
  const normal = await exported();
  assert.match(normal[0], /--tg-error: #ff5252;/);
  const seen = new Set();
  for (const vision of VISIONS) {
    page.byId.vision.value = vision;
    await page.byId.vision.fire('change');
    seen.add(page.byId.preview.style['--tg-error']);
    assert.deepEqual(await exported(), normal, vision);
    assert.equal(document.documentElement.style['--tg-error'], '#ff5252', 'the page around the preview keeps the real colours');
  }
  assert.equal(seen.size, VISIONS.length);
});

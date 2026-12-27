// Prints, as JSON, what the browser modules make of one theme file, for tests/test_web_parity.py.
//   node tests/parity.mjs THEME [EXISTING_CSS]
import { readFileSync } from 'node:fs';
import { loadTheme, vscodeToRoles } from '../web/roles.js';
import { render, apply } from '../web/fluidd.js';
import { MIN_DISTANCE, STATUS, VISIONS, distance } from '../web/colorblind.js';
import { dumps as orcaDumps } from '../web/orca.js';

const [theme, existing] = process.argv.slice(2);
const t = vscodeToRoles(loadTheme(readFileSync(theme, 'utf8')));
const block = render(t, { layout: true });
process.stdout.write(JSON.stringify({
  theme: t,
  css: render(t),
  cssLayout: block,
  orca: orcaDumps(t),
  minDistance: MIN_DISTANCE,
  distances: VISIONS.filter((v) => v !== 'normal').flatMap((v) => STATUS.flatMap((a, i) => STATUS.slice(i + 1)
    .map((b) => [a, b, v, distance(t.roles[a], t.roles[b], v)]))),
  applied: existing ? apply(readFileSync(existing, 'utf8'), block) : null,
}));

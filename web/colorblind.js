// How a theme looks to colour-blind users: which status colours are hard to tell apart, and the
// colours for the simulated preview. The page only shows these; they never reach an exported file.
// The simulation and the minimum distance are the ones docs/roles.md, "Status colours", explains;
// tests/test_web_parity.py checks that they match tests/test_roles.py.
import { parseColor, toHex } from './roles.js';

export const STATUS = ['info', 'success', 'warning', 'error'];
export const MIN_DISTANCE = 10;

// Machado, Oliveira & Fernandes 2009, severity 1.0, applied to linear RGB:
// https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html
const SIMULATIONS = {
  normal: [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
  protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
  tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
};
export const VISIONS = Object.keys(SIMULATIONS);

// linear sRGB -> OKLab: https://bottosson.github.io/posts/oklab/
const LMS = [[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
  [0.0883024619, 0.2817188376, 0.6299787005]];
const LAB = [[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
  [0.0259040371, 0.7827717662, -0.8086757660]];

const times = (m, v) => m.map((row) => row.reduce((sum, x, i) => sum + x * v[i], 0));

// linear RGB, 0..1, as someone with this vision sees the colour
function seen(color, vision) {
  const lin = parseColor(color).slice(0, 3).map((c) => c / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return times(SIMULATIONS[vision], lin).map((v) => Math.min(1, Math.max(0, v)));
}

// OKLab distance x100
export function distance(a, b, vision) {
  const [p, q] = [a, b].map((c) => times(LAB, times(LMS, seen(c, vision)).map(Math.cbrt)));
  return 100 * Math.hypot(...p.map((v, i) => v - q[i]));
}

export function simulate(color, vision) {
  if (vision === 'normal') return color;
  return toHex(...seen(color, vision).map((v) => 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055)));
}

// A new object: the roles it was given are what gets exported, and must not change.
export const simulateRoles = (roles, vision) => Object.fromEntries(
  Object.entries(roles).map(([role, color]) => [role, simulate(color, vision)]));

// One entry per pair of status roles that is too close for at least one kind of vision.
export function statusWarnings(roles) {
  const out = [];
  STATUS.forEach((a, i) => STATUS.slice(i + 1).forEach((b) => {
    const close = VISIONS.map((vision) => ({ vision, distance: distance(roles[a], roles[b], vision) }))
      .filter((c) => c.distance < MIN_DISTANCE);
    if (close.length) out.push({ pair: [a, b], close });
  }));
  return out;
}

// Rounded down, so a pair just under the minimum never reads as if it reached it.
const oneDecimal = (n) => (Math.floor(n * 10) / 10).toFixed(1);

export const warningText = ({ pair, close }) => `${pair.join(' and ')}: `
  + close.map((c) => `${c.vision}${c.vision === 'normal' ? ' vision' : ''} (${oneDecimal(c.distance)})`).join(', ');

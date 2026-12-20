// theme-guide roles -> the OrcaSlicer theme file (gDarkColors overrides), in the browser. A port of
// themeguide/targets/orca.py; tests/test_web_parity.py checks both give identical output.
import { mix } from './roles.js';

export const VERSION = 1;

// gDarkColors key -> [its job, rule]. A rule is a role name, or [a, b, t] for mix(role a, role b, t).
export const SLOTS = {
  '#009688': ['Orca accent', 'accent'],
  '#26A69A': ['accent hover, confirm button hover', ['accent', 'fg', 0.15]],
  '#262E30': ['button text, input text', 'fg'],
  '#DFDFDF': ['button background', 'control'],
  '#D4D4D4': ['button background on hover', ['control', 'fg', 0.1]],
  '#6B6A6A': ['button dimmed text', ['muted', 'bg', 0.2]],
  '#6B6B6A': ['input box side text', 'muted'],
  '#6B6B6B': ['disabled text', ['muted', 'bg', 0.35]],
  '#ACACAC': ['disabled text on boxes, dimmed elements', ['muted', 'bg', 0.6]],
  '#EEEEEE': ['separator line, title line', 'line'],
  '#323A3D': ['softer text', ['fg', 'bg', 0.1]],
  '#FFFFFF': ['window background', 'bg'],
  '#F8F8F8': ['sidebar title bar, gradient top', 'surface2'],
  '#F1F1F1': ['sidebar title bar, gradient bottom', ['surface2', 'bg', 0.5]],
  '#3B4446': ['top bar, main tab bar', 'chrome'],
  '#CECECE': ['sidebar panel background', ['surface2', 'fg', 0.15]],
  '#000000': ['main text', 'fg'],
  '#DBDBDB': ['input and combo box border', 'line'],
  '#323A3C': ['search list text', 'fg'],
  '#303A3C': ['object table column header text, static box border', ['fg', 'bg', 0.1]],
  '#FEFFFF': ['side tab bar background', 'surface2'],
  '#A6A9AA': ['separator', 'line'],
  '#363636': ['sidebar parameter label, sidebar tab text', 'muted'],
  '#F0F0F1': ['disabled element background', ['bg', 'fg', 0.04]],
  '#D9D9D9': ['toggle button track', 'control'],
  '#FFFEFE': ['toggle button thumb', ['fg', 'bg', 0.15]],
  '#BFE1DE': ['dropdown checked item background (accent at 25 %)', ['bg', 'accent', 0.25]],
  '#E5F0EE': ['combo / dropdown focused background (accent at 10 %)', ['bg', 'accent', 0.10]],
};

const value = (r, rule) => (typeof rule === 'string' ? r[rule] : mix(r[rule[0]], r[rule[1]], rule[2])).toUpperCase();

export function render(theme) {
  const r = theme.roles;
  const dark = {};
  for (const [k, [, rule]] of Object.entries(SLOTS)) dark[k] = value(r, rule);
  return { theme_guide: { source: theme.name, version: VERSION }, dark_colors: dark };
}

export const dumps = (theme) => JSON.stringify(render(theme), null, 2) + '\n';

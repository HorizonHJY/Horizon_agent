#!/usr/bin/env node
// token-lint — find colours that paint around the design tokens.
//
// Reads the token file (every `:root` and `[data-theme="dark"]` block), then
// reports colour literals, undefined `var()` custom properties, unthemed
// Bootstrap colour classes and text/background pairs that miss WCAG AA.
//
// Default mode reads `git diff --unified=0 <base>...HEAD` and reports only
// lines the branch added. `--all` scans whole files, for acceptance and for
// auditing legacy debt. Exit status is 1 when anything is P1.
//
// Node 22+, no dependencies. Design notes: tools/frontend-review/README.md.

import { execFileSync } from 'node:child_process';
import { readFileSync, existsSync, realpathSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// ── colour parsing ──────────────────────────────────────────────────────────

// The CSS named colours. Only matched inside a colour property's value, so a
// class called `text-red` or a word in prose is not read as a colour.
export const NAMED_COLORS = {
  aliceblue: '#f0f8ff', antiquewhite: '#faebd7', aqua: '#00ffff', aquamarine: '#7fffd4',
  azure: '#f0ffff', beige: '#f5f5dc', bisque: '#ffe4c4', black: '#000000',
  blanchedalmond: '#ffebcd', blue: '#0000ff', blueviolet: '#8a2be2', brown: '#a52a2a',
  burlywood: '#deb887', cadetblue: '#5f9ea0', chartreuse: '#7fff00', chocolate: '#d2691e',
  coral: '#ff7f50', cornflowerblue: '#6495ed', cornsilk: '#fff8dc', crimson: '#dc143c',
  cyan: '#00ffff', darkblue: '#00008b', darkcyan: '#008b8b', darkgoldenrod: '#b8860b',
  darkgray: '#a9a9a9', darkgreen: '#006400', darkgrey: '#a9a9a9', darkkhaki: '#bdb76b',
  darkmagenta: '#8b008b', darkolivegreen: '#556b2f', darkorange: '#ff8c00',
  darkorchid: '#9932cc', darkred: '#8b0000', darksalmon: '#e9967a', darkseagreen: '#8fbc8f',
  darkslateblue: '#483d8b', darkslategray: '#2f4f4f', darkslategrey: '#2f4f4f',
  darkturquoise: '#00ced1', darkviolet: '#9400d3', deeppink: '#ff1493',
  deepskyblue: '#00bfff', dimgray: '#696969', dimgrey: '#696969', dodgerblue: '#1e90ff',
  firebrick: '#b22222', floralwhite: '#fffaf0', forestgreen: '#228b22', fuchsia: '#ff00ff',
  gainsboro: '#dcdcdc', ghostwhite: '#f8f8ff', gold: '#ffd700', goldenrod: '#daa520',
  gray: '#808080', green: '#008000', greenyellow: '#adff2f', grey: '#808080',
  honeydew: '#f0fff0', hotpink: '#ff69b4', indianred: '#cd5c5c', indigo: '#4b0082',
  ivory: '#fffff0', khaki: '#f0e68c', lavender: '#e6e6fa', lavenderblush: '#fff0f5',
  lawngreen: '#7cfc00', lemonchiffon: '#fffacd', lightblue: '#add8e6', lightcoral: '#f08080',
  lightcyan: '#e0ffff', lightgoldenrodyellow: '#fafad2', lightgray: '#d3d3d3',
  lightgreen: '#90ee90', lightgrey: '#d3d3d3', lightpink: '#ffb6c1', lightsalmon: '#ffa07a',
  lightseagreen: '#20b2aa', lightskyblue: '#87cefa', lightslategray: '#778899',
  lightslategrey: '#778899', lightsteelblue: '#b0c4de', lightyellow: '#ffffe0',
  lime: '#00ff00', limegreen: '#32cd32', linen: '#faf0e6', magenta: '#ff00ff',
  maroon: '#800000', mediumaquamarine: '#66cdaa', mediumblue: '#0000cd',
  mediumorchid: '#ba55d3', mediumpurple: '#9370db', mediumseagreen: '#3cb371',
  mediumslateblue: '#7b68ee', mediumspringgreen: '#00fa9a', mediumturquoise: '#48d1cc',
  mediumvioletred: '#c71585', midnightblue: '#191970', mintcream: '#f5fffa',
  mistyrose: '#ffe4e1', moccasin: '#ffe4b5', navajowhite: '#ffdead', navy: '#000080',
  oldlace: '#fdf5e6', olive: '#808000', olivedrab: '#6b8e23', orange: '#ffa500',
  orangered: '#ff4500', orchid: '#da70d6', palegoldenrod: '#eee8aa', palegreen: '#98fb98',
  paleturquoise: '#afeeee', palevioletred: '#db7093', papayawhip: '#ffefd5',
  peachpuff: '#ffdab9', peru: '#cd853f', pink: '#ffc0cb', plum: '#dda0dd',
  powderblue: '#b0e0e6', purple: '#800080', rebeccapurple: '#663399', red: '#ff0000',
  rosybrown: '#bc8f8f', royalblue: '#4169e1', saddlebrown: '#8b4513', salmon: '#fa8072',
  sandybrown: '#f4a460', seagreen: '#2e8b57', seashell: '#fff5ee', sienna: '#a0522d',
  silver: '#c0c0c0', skyblue: '#87ceeb', slateblue: '#6a5acd', slategray: '#708090',
  slategrey: '#708090', snow: '#fffafa', springgreen: '#00ff7f', steelblue: '#4682b4',
  tan: '#d2b48c', teal: '#008080', thistle: '#d8bfd8', tomato: '#ff6347',
  turquoise: '#40e0d0', violet: '#ee82ee', wheat: '#f5deb3', white: '#ffffff',
  whitesmoke: '#f5f5f5', yellow: '#ffff00', yellowgreen: '#9acd32',
};

const HEX_RE = /#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b/g;
const FUNC_RE = /\b(?:rgba?|hsla?)\(\s*[^()]*\)/gi;

/** Parse one colour literal into {r,g,b,a} (0–255, a 0–1) or null. */
export function parseColor(input) {
  if (!input) return null;
  const text = String(input).trim().toLowerCase();
  if (NAMED_COLORS[text]) return parseColor(NAMED_COLORS[text]);
  if (text === 'transparent') return { r: 0, g: 0, b: 0, a: 0 };

  if (text.startsWith('#')) {
    const hex = text.slice(1);
    const expand = (c) => parseInt(c + c, 16);
    if (hex.length === 3 || hex.length === 4) {
      return {
        r: expand(hex[0]), g: expand(hex[1]), b: expand(hex[2]),
        a: hex.length === 4 ? expand(hex[3]) / 255 : 1,
      };
    }
    if (hex.length === 6 || hex.length === 8) {
      const byte = (i) => parseInt(hex.slice(i, i + 2), 16);
      return { r: byte(0), g: byte(2), b: byte(4), a: hex.length === 8 ? byte(6) / 255 : 1 };
    }
    return null;
  }

  const fn = text.match(/^(rgba?|hsla?)\(([^()]*)\)$/);
  if (!fn) return null;
  const parts = fn[2].split(/[\s,/]+/).filter(Boolean);
  if (parts.length < 3) return null;
  const num = (token, scale = 1) => {
    const value = parseFloat(token);
    if (Number.isNaN(value)) return null;
    return token.includes('%') ? (value / 100) * scale : value;
  };
  const alpha = parts[3] === undefined ? 1 : Math.min(1, Math.max(0, num(parts[3], 1) ?? 1));

  if (fn[1].startsWith('rgb')) {
    const channel = (token) => {
      const value = token.includes('%') ? (parseFloat(token) / 100) * 255 : parseFloat(token);
      return Number.isNaN(value) ? null : Math.min(255, Math.max(0, Math.round(value)));
    };
    const [r, g, b] = parts.slice(0, 3).map(channel);
    if (r === null || g === null || b === null) return null;
    return { r, g, b, a: alpha };
  }

  const hue = ((parseFloat(parts[0]) % 360) + 360) % 360;
  const sat = Math.min(1, Math.max(0, parseFloat(parts[1]) / 100));
  const light = Math.min(1, Math.max(0, parseFloat(parts[2]) / 100));
  if ([hue, sat, light].some(Number.isNaN)) return null;
  const c = (1 - Math.abs(2 * light - 1)) * sat;
  const x = c * (1 - Math.abs(((hue / 60) % 2) - 1));
  const m = light - c / 2;
  const sector = [[c, x, 0], [x, c, 0], [0, c, x], [0, x, c], [x, 0, c], [c, 0, x]][Math.floor(hue / 60) % 6];
  return {
    r: Math.round((sector[0] + m) * 255),
    g: Math.round((sector[1] + m) * 255),
    b: Math.round((sector[2] + m) * 255),
    a: alpha,
  };
}

/** Hue in degrees, 0–360; null for a grey. */
export function hueOf(color) {
  const r = color.r / 255, g = color.g / 255, b = color.b / 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  const delta = max - min;
  if (delta < 0.02) return null;
  let hue;
  if (max === r) hue = ((g - b) / delta) % 6;
  else if (max === g) hue = (b - r) / delta + 2;
  else hue = (r - g) / delta + 4;
  hue *= 60;
  return hue < 0 ? hue + 360 : hue;
}

/** HSL saturation 0–1. */
export function saturationOf(color) {
  const r = color.r / 255, g = color.g / 255, b = color.b / 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  const light = (max + min) / 2;
  if (max === min) return 0;
  return light > 0.5 ? (max - min) / (2 - max - min) : (max - min) / (max + min);
}

// ── CIE Lab + CIEDE2000 ─────────────────────────────────────────────────────

export function rgbToLab({ r, g, b }) {
  const lin = (v) => {
    const c = v / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const [R, G, B] = [lin(r), lin(g), lin(b)];
  // sRGB D65 → XYZ, then XYZ → Lab against the D65 white point.
  const x = (R * 0.4124564 + G * 0.3575761 + B * 0.1804375) / 0.95047;
  const y = R * 0.2126729 + G * 0.7151522 + B * 0.072175;
  const z = (R * 0.0193339 + G * 0.119192 + B * 0.9503041) / 1.08883;
  const f = (t) => (t > 216 / 24389 ? Math.cbrt(t) : (841 / 108) * t + 4 / 29);
  const [fx, fy, fz] = [f(x), f(y), f(z)];
  return { L: 116 * fy - 16, a: 500 * (fx - fy), b: 200 * (fy - fz) };
}

/** CIEDE2000 colour difference between two sRGB colours. */
export function deltaE2000(c1, c2) {
  const rad = Math.PI / 180, deg = 180 / Math.PI;
  const lab1 = rgbToLab(c1), lab2 = rgbToLab(c2);
  const avgC = (Math.hypot(lab1.a, lab1.b) + Math.hypot(lab2.a, lab2.b)) / 2;
  const G = 0.5 * (1 - Math.sqrt(avgC ** 7 / (avgC ** 7 + 25 ** 7)));
  const a1p = (1 + G) * lab1.a, a2p = (1 + G) * lab2.a;
  const C1p = Math.hypot(a1p, lab1.b), C2p = Math.hypot(a2p, lab2.b);
  const hp = (b, a) => {
    if (b === 0 && a === 0) return 0;
    const h = Math.atan2(b, a) * deg;
    return h < 0 ? h + 360 : h;
  };
  const h1p = hp(lab1.b, a1p), h2p = hp(lab2.b, a2p);

  const dLp = lab2.L - lab1.L;
  const dCp = C2p - C1p;
  let dhp = 0;
  if (C1p * C2p !== 0) {
    dhp = h2p - h1p;
    if (dhp > 180) dhp -= 360;
    else if (dhp < -180) dhp += 360;
  }
  const dHp = 2 * Math.sqrt(C1p * C2p) * Math.sin((dhp * rad) / 2);

  const Lbar = (lab1.L + lab2.L) / 2;
  const Cbar = (C1p + C2p) / 2;
  let hbar = h1p + h2p;
  if (C1p * C2p !== 0) {
    if (Math.abs(h1p - h2p) > 180) hbar += h1p + h2p < 360 ? 360 : -360;
    hbar /= 2;
  }
  const T = 1 - 0.17 * Math.cos((hbar - 30) * rad) + 0.24 * Math.cos(2 * hbar * rad)
    + 0.32 * Math.cos((3 * hbar + 6) * rad) - 0.2 * Math.cos((4 * hbar - 63) * rad);
  const dTheta = 30 * Math.exp(-(((hbar - 275) / 25) ** 2));
  const Rc = 2 * Math.sqrt(Cbar ** 7 / (Cbar ** 7 + 25 ** 7));
  const Sl = 1 + (0.015 * (Lbar - 50) ** 2) / Math.sqrt(20 + (Lbar - 50) ** 2);
  const Sc = 1 + 0.045 * Cbar;
  const Sh = 1 + 0.015 * Cbar * T;
  const Rt = -Math.sin(2 * dTheta * rad) * Rc;

  return Math.sqrt(
    (dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh),
  );
}

// ── WCAG contrast ───────────────────────────────────────────────────────────

export function relativeLuminance({ r, g, b }) {
  const lin = (v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

export function contrastRatio(fg, bg) {
  // Flatten a translucent foreground over its background first, otherwise the
  // ratio describes a colour nobody sees.
  const flat = fg.a < 1
    ? {
      r: Math.round(fg.r * fg.a + bg.r * (1 - fg.a)),
      g: Math.round(fg.g * fg.a + bg.g * (1 - fg.a)),
      b: Math.round(fg.b * fg.a + bg.b * (1 - fg.a)),
    }
    : fg;
  const l1 = relativeLuminance(flat), l2 = relativeLuminance(bg);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

// ── token file ──────────────────────────────────────────────────────────────

export function stripComments(css, lineComments = false) {
  // Keep the newlines so reported line numbers stay true.
  const blanked = css.replace(/\/\*[\s\S]*?\*\//g, (match) => match.replace(/[^\n]/g, ' '));
  if (!lineComments) return blanked;
  // JS/JSX `//` comments too — a comment explaining which colour was retired
  // must not be read as that colour being used. Skips `://` so a URL survives.
  return blanked.split('\n').map((line) => {
    const at = line.search(/(^|[^:])\/\//);
    if (at < 0) return line;
    const cut = line.indexOf('//', at);
    const before = line.slice(0, cut);
    const quotes = (before.match(/['"`]/g) ?? []).length;
    return quotes % 2 === 0 ? before : line;      // inside a string, keep it
  }).join('\n');
}

const ROOT_SELECTOR = /(^|[\s,}])(:root|\[data-theme=["']?dark["']?\])\s*(,[^{]*)?\{/;

/**
 * Collect custom properties from every `:root` and `[data-theme="dark"]` block.
 * Returns { light, dark } maps of name → raw value, plus `resolved` maps of
 * name → {r,g,b,a} with `var()` references expanded. Several token files merge
 * in the order given; a later file wins.
 */
export function parseTokens(css) {
  const clean = stripComments(Array.isArray(css) ? css.join('\n') : css);
  const light = new Map(), dark = new Map();
  const blockRe = /([^{}]*)\{([^{}]*)\}/g;
  let match;
  while ((match = blockRe.exec(clean)) !== null) {
    const selector = match[1].split(/[{}]/).pop().trim();
    if (!selector) continue;
    const isRoot = /(^|,)\s*:root\s*(,|$)/.test(selector) || selector === ':root';
    const isDark = /\[data-theme=["']?dark["']?\]\s*(,|$)/.test(selector)
      && !/\[data-theme=["']?dark["']?\]\s+\S/.test(selector);
    if (!isRoot && !isDark) continue;
    for (const decl of match[2].split(';')) {
      const pair = decl.match(/^\s*(--[\w-]+)\s*:\s*(.+)$/s);
      if (!pair) continue;
      const name = pair[1];
      const value = pair[2].trim();
      if (isRoot) light.set(name, value);
      if (isDark) dark.set(name, value);
    }
  }
  // Every custom property declared anywhere in the file, not only in the theme
  // blocks: a component may scope its own (`.bazi-card { --bz-ink: ... }`) and
  // those are defined, just not part of the palette.
  const declared = new Set();
  for (const decl of clean.matchAll(/(--[\w-]+)\s*:/g)) declared.add(decl[1]);

  // Bootstrap colour classes the theme restyles are themed, not Bootstrap blue.
  const themed = new Set();
  const themedRe = /\.((?:btn|text|bg|border|link|table|alert|list-group-item|badge)-(?:outline-)?(?:primary|secondary|success|danger|warning|info|light|dark))\b[^{;]*\{/g;
  for (const rule of clean.matchAll(themedRe)) themed.add(rule[1]);

  // Dark inherits everything it does not override.
  const darkFull = new Map(light);
  for (const [k, v] of dark) darkFull.set(k, v);
  return {
    light, dark, declared, themed,
    names: declared,
    resolved: { light: resolveAll(light), dark: resolveAll(darkFull) },
  };
}

function resolveAll(map) {
  const out = new Map();
  for (const name of map.keys()) {
    const color = resolveValue(map.get(name), map, new Set([name]));
    if (color) out.set(name, color);
  }
  return out;
}

/** Resolve a declaration value to a colour, expanding `var()` references. */
export function resolveValue(value, map, seen = new Set()) {
  if (value === undefined || value === null) return null;
  let text = String(value).trim();
  for (let depth = 0; depth < 10 && text.includes('var('); depth += 1) {
    const ref = text.match(/var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*(?:\([^()]*\))?[^()]*))?\)/);
    if (!ref) break;
    const [whole, name, fallback] = ref;
    let replacement;
    if (map.has(name) && !seen.has(name)) {
      seen.add(name);
      replacement = map.get(name);
    } else {
      replacement = fallback ?? '';
    }
    text = text.replace(whole, replacement.trim());
  }
  return firstColorIn(text);
}

/** The first colour literal inside a value (handles `1px solid #fff`). */
export function firstColorIn(value) {
  if (!value) return null;
  const text = String(value).trim().replace(/^['"]|['"]$/g, '');
  const direct = parseColor(text);
  if (direct) return direct;
  const fn = text.match(FUNC_RE);
  if (fn) {
    for (const candidate of fn) {
      const parsed = parseColor(candidate);
      if (parsed) return parsed;
    }
  }
  const hex = text.match(HEX_RE);
  if (hex) {
    for (const candidate of hex) {
      const parsed = parseColor(candidate);
      if (parsed) return parsed;
    }
  }
  for (const word of text.toLowerCase().match(/[a-z]+/g) ?? []) {
    if (NAMED_COLORS[word]) return parseColor(word);
  }
  return null;
}

// ── declarations and blocks ─────────────────────────────────────────────────

const COLOR_PROPS = new Set([
  'color', 'background', 'background-color', 'border', 'border-color', 'border-top',
  'border-right', 'border-bottom', 'border-left', 'border-top-color',
  'border-right-color', 'border-bottom-color', 'border-left-color', 'outline',
  'outline-color', 'fill', 'stroke', 'box-shadow', 'text-shadow', 'caret-color',
  'text-decoration-color', 'column-rule-color', 'accent-color', 'border-block-color',
  'border-inline-color',
]);
const FG_PROPS = new Set(['color', 'fill']);
const BG_PROPS = new Set(['background', 'background-color']);

/** The property whose value spans `index`, or null when the text is not a declaration. */
export function propAt(decls, index) {
  const hit = decls.find((d) => index >= d.start && index < d.end);
  return hit ? hit.prop : null;
}

const isColorProp = (prop) => prop !== null && (COLOR_PROPS.has(prop) || SVG_PAINT.has(prop));

const kebab = (name) => name.replace(/([a-z0-9])([A-Z])/g, '$1-$2').toLowerCase();

/**
 * Split a file into lines with a block id and selector. CSS uses real brace
 * depth so a rule's declarations group together; JS/JSX/HTML group per line,
 * which is where inline style objects live.
 */
export function blocksOf(source, isCss, lineComments = false) {
  const clean = stripComments(source, lineComments);
  const lines = clean.split('\n');
  if (!isCss) return lines.map((text, i) => ({ line: i + 1, text, block: `L${i + 1}`, selector: '' }));

  const out = [];
  let buffer = '';
  const stack = [];
  let blockId = 0;
  for (let i = 0; i < lines.length; i += 1) {
    const text = lines[i];
    out.push({ line: i + 1, text, block: stack.length ? stack[stack.length - 1].id : 'top', selector: stack.map((s) => s.sel).join(' ') });
    for (const ch of text) {
      if (ch === '{') {
        blockId += 1;
        stack.push({ id: `B${blockId}`, sel: buffer.trim().replace(/\s+/g, ' ') });
        out[out.length - 1].block = stack[stack.length - 1].id;
        out[out.length - 1].selector = stack.map((s) => s.sel).join(' ');
        buffer = '';
      } else if (ch === '}') {
        stack.pop();
        buffer = '';
      } else {
        buffer += ch;
      }
    }
    if (!/[{}]/.test(text) && stack.length === 0) buffer += ' ';
  }
  return out;
}

const DECL_RE = /(?:^|[{;,(\s])(['"]?)(-{0,2}[A-Za-z][A-Za-z0-9-]*)\1\s*:\s*/g;
const NEXT_KEY_RE = /^\s*['"]?-{0,2}[A-Za-z][A-Za-z0-9-]*['"]?\s*:/;

/**
 * Every `prop: value` on a line, with the property normalised to kebab-case and
 * the value's `[start, end)` offsets so a `var()` or a literal can be traced
 * back to the property it belongs to. The value ends at `;`, `}`, `{`, end of
 * line, or a top-level comma that starts the next key — so `rgba(1, 2, 3)`
 * stays whole but a JSX style object's `background: '#fff', color: 'red'`
 * splits into two declarations.
 */
export function declarationsOn(text) {
  const out = [];
  DECL_RE.lastIndex = 0;
  let match;
  while ((match = DECL_RE.exec(text)) !== null) {
    const start = DECL_RE.lastIndex;
    let depth = 0;
    let end = start;
    for (; end < text.length; end += 1) {
      const ch = text[end];
      if (ch === '(') depth += 1;
      else if (ch === ')') { if (depth === 0) break; depth -= 1; }
      else if (depth === 0) {
        if (ch === ';' || ch === '}' || ch === '{' || ch === '\n') break;
        if (ch === ',' && NEXT_KEY_RE.test(text.slice(end + 1))) break;
      }
    }
    const value = text.slice(start, end).trim();
    const prop = match[2].startsWith('--') ? match[2] : kebab(match[2]);
    if (value) out.push({ prop, value, start, end });
    DECL_RE.lastIndex = Math.max(DECL_RE.lastIndex, end);
  }
  return out;
}

// ── Bootstrap colour classes ────────────────────────────────────────────────

// `(?<![\w-])` so `var(--text-primary)` is not read as the Bootstrap class.
const BOOTSTRAP_RE = /(?<![\w-])(?:btn|text|bg|border|link|table|alert|list-group-item|badge)-(?:outline-)?(primary|secondary|success|danger|warning|info|light|dark)\b/g;
const BOOTSTRAP_P1 = new Set(['primary', 'info']);

// ── findings ────────────────────────────────────────────────────────────────

// `token-lint-allow: <reason>`. The reason is mandatory: an exception nobody
// justified is the thing a review is supposed to notice, so a bare marker does
// not suppress anything and is reported instead.
const ALLOW_RE = /token-lint-allow\s*(?::\s*(.*?))?\s*(?:\*\/|-->|$)/;
export function allowReason(text) {
  const match = ALLOW_RE.exec(text);
  if (!match) return null;
  const reason = (match[1] ?? '').trim();
  return { reason, ok: reason.length > 0 };
}
// Tokens whose job is accent / link / button / badge ink. `--text-primary` and
// `--bg-*` are surfaces and body copy, so a literal matching one of those is
// ordinary debt (P2), not an accent painted around the theme (P1).
const ACCENTISH = /(^|-)(accent|brand|link|btn|button|badge|cta|action)|^--primary/i;
// Where a colour is an accent decision rather than illustration: the rule's
// selector in CSS, the line in JSX/HTML. An SVG scene's clouds and gradient
// stops are artwork, so a blue there is not a stray accent.
const ACCENT_CONTEXT = /accent|brand|link|btn|button|badge|cta|chip|pill|\btag\b|navbar|nav-|primary|action|anchor|\bhref\b/i;
const SVG_PAINT = new Set(['fill', 'stroke', 'stop-color', 'flood-color', 'lighting-color']);
const BLUE_MIN = 200, BLUE_MAX = 240;
const DELTA_E_SUGGEST = 6;

/**
 * Nearest token by CIEDE2000, among tokens of comparable opacity: a shadow
 * token at 12% alpha is not a substitute for an opaque ink, however close the
 * hue reads.
 */
function closestToken(color, resolved) {
  let best = null;
  for (const [name, tokenColor] of resolved) {
    if (Math.abs((tokenColor.a ?? 1) - color.a) > 0.2) continue;
    const distance = deltaE2000(color, tokenColor);
    if (!best || distance < best.deltaE) best = { name, deltaE: distance };
  }
  return best;
}

const hex = (c) => `#${[c.r, c.g, c.b].map((v) => v.toString(16).padStart(2, '0')).join('')}`;

/**
 * Analyse one file. `tokens` comes from parseTokens; `addedLines` is a Set of
 * 1-based line numbers to keep (null keeps everything, i.e. `--all`).
 */
export function analyzeFile({
  file, source, tokens, addedLines = null, tokensPath = 'the token file', extraDeclared = [],
}) {
  const isCss = /\.css$/i.test(file);
  const rows = blocksOf(source, isCss, !isCss);
  // Read the allow comments off the original text: blocksOf blanks comments out
  // so that a colour mentioned in prose is never reported.
  const allowed = new Set();
  const reasonless = [];
  source.split('\n').forEach((text, i) => {
    const allow = allowReason(text);
    if (!allow) return;
    if (allow.ok) {
      allowed.add(i + 1);
      allowed.add(i + 2);
    } else {
      reasonless.push(i + 1);
    }
  });

  // A file may scope its own custom properties, and so may a sibling CSS file
  // in the same diff; those are defined too.
  const known = new Set([...tokens.names, ...extraDeclared]);
  for (const decl of stripComments(source, !isCss).matchAll(/(--[\w-]+)\s*:/g)) known.add(decl[1]);

  // Whether the palette's own accent is blue. On a branch that has not migrated
  // off a blue accent, a blue literal is not evidence of a stray colour.
  const paletteAccentIsBlue = [...tokens.resolved.light]
    .filter(([name]) => /^--accent(-|$)|^--brand(-|$)|^--primary$/.test(name))
    .some(([, color]) => {
      const h = hueOf(color);
      return h !== null && h >= BLUE_MIN && h <= BLUE_MAX && saturationOf(color) > 0.15;
    });

  const findings = [];
  const blockDecls = new Map();
  const add = (row, severity, rule, message) => {
    if (allowed.has(row.line)) return;
    if (addedLines && !addedLines.has(row.line)) return;
    findings.push({ file, line: row.line, severity, rule, message, selector: row.selector });
  };
  for (const line of reasonless) {
    add({ line, selector: '' }, 'P2', 'allow-without-reason',
      'token-lint-allow carries no reason, so it suppresses nothing. Write `token-lint-allow: <why>`.');
  }

  for (const row of rows) {
    const decls = declarationsOn(row.text);
    if (!blockDecls.has(row.block)) blockDecls.set(row.block, []);
    blockDecls.get(row.block).push({ row, decls });

    // 1. undefined custom properties behind var()
    const varRe = /var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*(?:\([^()]*\))?[^()]*))?\)/g;
    let varMatch;
    while ((varMatch = varRe.exec(row.text)) !== null) {
      const [, name, fallback] = varMatch;
      if (known.has(name)) continue;
      const fallbackText = (fallback ?? '').trim();
      const fallbackIsVar = /^var\(/.test(fallbackText);
      const fallbackColor = firstColorIn(fallbackText);
      // Only a colour property can paint the wrong colour. An undefined
      // `--text-sm`, `--card-h` or `--stack-y` is still a bug, but it is a
      // missing size, not a theme violation — P2, and never this tool's call
      // to block a merge over.
      if (!isColorProp(propAt(decls, varMatch.index))) {
        add(row, 'P2', 'unresolved-var',
          `var(${name}${fallbackText ? `, ${fallbackText}` : ''}) — ${name} is not defined in ${tokensPath}`
          + `${fallbackText ? '; the fallback is what applies.' : ' and has no fallback, so the property is unset.'}`);
      } else if (!fallbackText) {
        add(row, 'P1', 'undefined-var',
          `var(${name}) — ${name} is not defined in ${tokensPath} and there is no fallback, so the property is simply unset.`);
      } else if (fallbackColor && fallbackColor.a === 0) {
        add(row, 'P2', 'undefined-var',
          `var(${name}, ${fallbackText}) — ${name} is not defined in ${tokensPath}; nothing is painted. Drop the dead name or define it.`);
      } else if (fallbackIsVar) {
        add(row, 'P2', 'undefined-var',
          `var(${name}, ${fallbackText}) — ${name} is not defined in ${tokensPath}; the fallback token is what renders. Drop the dead name or define it.`);
      } else if (fallbackColor) {
        const near = closestToken(fallbackColor, tokens.resolved.light);
        const hint = near && near.deltaE < DELTA_E_SUGGEST
          ? ` Closest token: var(${near.name}) (ΔE ${near.deltaE.toFixed(1)}).` : '';
        add(row, 'P1', 'undefined-var',
          `var(${name}, ${fallbackText}) — ${name} is not defined in ${tokensPath}, so the literal ${fallbackText} is what renders.${hint}`);
      } else {
        add(row, 'P2', 'undefined-var',
          `var(${name}, ${fallbackText}) — ${name} is not defined in ${tokensPath}.`);
      }
    }

    // 2. colour literals
    const seenOnLine = new Set();
    const literals = [];
    for (const token of row.text.match(FUNC_RE) ?? []) literals.push(token);
    for (const token of row.text.matchAll(HEX_RE)) {
      // A short hex outside a colour property is more often a fragment id
      // (`href="#add"`, `#bad`, `#fee`) than a colour. Six and eight digits are
      // unambiguous enough to keep wherever they appear, which is how a JSX
      // `const fill = night ? '#3a4660' : '#e9eef5'` is still seen.
      if (token[0].length <= 5 && !isColorProp(propAt(decls, token.index))) continue;
      literals.push(token[0]);
    }
    for (const decl of decls) {
      if (!COLOR_PROPS.has(decl.prop)) continue;
      for (const word of decl.value.toLowerCase().match(/[a-z]+/g) ?? []) {
        if (NAMED_COLORS[word]) literals.push(word);
      }
    }
    const declaresToken = decls.some((d) => d.prop.startsWith('--'));

    // A literal in the fallback slot of a token that IS defined never renders.
    const deadFallbacks = new Set();
    for (const fb of row.text.matchAll(/var\(\s*(--[\w-]+)\s*,\s*([^()]*?)\s*\)/g)) {
      if (!known.has(fb[1])) continue;
      for (const literal of [...(fb[2].match(FUNC_RE) ?? []), ...(fb[2].match(HEX_RE) ?? [])]) {
        deadFallbacks.add(literal);
      }
    }

    // Is a colour here an accent decision, or artwork?
    const colorProps = decls.filter((d) => COLOR_PROPS.has(d.prop) || SVG_PAINT.has(d.prop));
    const paintOnly = colorProps.length > 0 && colorProps.every((d) => SVG_PAINT.has(d.prop));
    const svgAttr = /\b(?:stopColor|stop-color|floodColor|flood-color)\s*=/.test(row.text)
      || (/\b(?:fill|stroke)\s*=/.test(row.text) && !/className|class=/.test(row.text));
    const accentContext = !paintOnly && !svgAttr
      && ACCENT_CONTEXT.test(isCss ? row.selector : row.text);
    for (const literal of literals) {
      if (seenOnLine.has(literal)) continue;
      seenOnLine.add(literal);
      const color = parseColor(literal);
      if (!color) continue;
      if (declaresToken) continue;          // defining a token is where literals belong
      if (color.a === 0) continue;          // transparent carries no colour
      const near = closestToken(color, tokens.resolved.light);
      const hue = hueOf(color);
      const isBlue = hue !== null && hue >= BLUE_MIN && hue <= BLUE_MAX && saturationOf(color) > 0.15;
      const nearAccent = near && near.deltaE < DELTA_E_SUGGEST && ACCENTISH.test(near.name)
        && !/^--(text|bg)-/.test(near.name);
      const suggestion = near && near.deltaE < DELTA_E_SUGGEST
        ? ` Use var(${near.name}) (ΔE ${near.deltaE.toFixed(1)}).`
        : near ? ` No token within ΔE ${DELTA_E_SUGGEST} (closest ${near.name}, ΔE ${near.deltaE.toFixed(1)}).` : '';
      if (deadFallbacks.has(literal)) {
        add(row, 'P2', 'dead-fallback',
          `${literal} is the fallback of a token that is defined, so it never renders. Drop it.`);
      } else if (isBlue && accentContext) {
        add(row, 'P1', 'blue-accent',
          `${literal} is a blue (hue ${Math.round(hue)}°) on an accent/link/button/badge, painted outside the tokens.`
          + `${paletteAccentIsBlue ? ' The palette accent is blue too, so check this against it rather than assuming it is stray.' : ''}${suggestion}`);
      } else if (nearAccent && accentContext) {
        add(row, 'P1', 'hardcoded-color',
          `${literal} duplicates an accent/link/button/badge token.${suggestion}`);
      } else if (isBlue) {
        add(row, 'P2', 'blue-accent',
          `${literal} is a blue (hue ${Math.round(hue)}°) outside the tokens. Confirm it is illustration, not an accent.${suggestion}`);
      } else {
        add(row, 'P2', 'hardcoded-color', `${literal} is a colour literal.${suggestion}`);
      }
    }

    // 3. Bootstrap colour classes — markup only. A CSS file that styles
    //    `.btn-primary` is theming Bootstrap, which is the fix, not the bug.
    if (!isCss) {
      BOOTSTRAP_RE.lastIndex = 0;
      let cls;
      const seenClasses = new Set();
      while ((cls = BOOTSTRAP_RE.exec(row.text)) !== null) {
        if (seenClasses.has(cls[0])) continue;
        seenClasses.add(cls[0]);
        if (tokens.themed?.has(cls[0])) continue;    // the theme restyles this class
        const severity = BOOTSTRAP_P1.has(cls[1]) ? 'P1' : 'P2';
        add(row, severity, 'bootstrap-color',
          `${cls[0]} paints Bootstrap's own ${cls[1]} colour, not a theme token${severity === 'P1' ? ' (Bootstrap primary/info are blue)' : ''}.`);
      }
    }
  }

  // What `[data-theme="dark"] <selector>` rules repaint, so the dark pass does
  // not report a pair the dark theme already overrode. Cascade order, media
  // queries and specificity are not modelled beyond this.
  const darkOverrides = new Map();
  if (isCss) {
    for (const entries of blockDecls.values()) {
      const selector = entries[0]?.row.selector ?? '';
      if (!/\[data-theme=["']?dark["']?\]/.test(selector)) continue;
      const props = new Map();
      for (const { decls } of entries) {
        for (const decl of decls) if (!decl.prop.startsWith('--')) props.set(decl.prop, decl.value);
      }
      for (const part of selector.split(',')) {
        const bare = part.replace(/\[data-theme=["']?dark["']?\]/g, '').trim().replace(/\s+/g, ' ');
        if (!bare) continue;
        const existing = darkOverrides.get(bare) ?? new Map();
        for (const [k, v] of props) existing.set(k, v);
        darkOverrides.set(bare, existing);
      }
    }
  }

  // 4. contrast, per rule block / per inline style object
  for (const entries of blockDecls.values()) {
    const selector = entries[0]?.row.selector ?? '';
    if (/\[data-theme=["']?dark["']?\]/.test(selector) && isCss) continue;   // handled as the dark pass of the base rule
    const overrides = darkOverrides.get(selector.split(',')[0].trim().replace(/\s+/g, ' ')) ?? new Map();
    for (const theme of ['light', 'dark']) {
      const map = theme === 'light' ? tokens.light : new Map([...tokens.light, ...tokens.dark]);
      let fg = null, bg = null, large = false;
      for (const { row, decls } of entries) {
        for (const decl of decls) {
          if (decl.prop.startsWith('--')) continue;
          const raw = theme === 'dark' && overrides.has(decl.prop) ? overrides.get(decl.prop) : decl.value;
          const color = resolveValue(raw, map);
          if (FG_PROPS.has(decl.prop) && color) fg = { color, row, value: raw };
          if (BG_PROPS.has(decl.prop) && color) bg = { color, row, value: raw };
          if (decl.prop === 'font-size') {
            const px = /rem|em/.test(decl.value) ? parseFloat(decl.value) * 16 : parseFloat(decl.value);
            if (px >= 24) large = true;
            else if (px >= 18.66) large = large || /bold|[7-9]00/.test(entries.map((e) => e.row.text).join(' '));
          }
        }
      }
      // A translucent background sits on something this file does not know,
      // so its ratio would describe a colour nobody sees. QA measures those.
      if (!fg || !bg || fg.color.a === 0 || bg.color.a < 0.9) continue;
      const ratio = contrastRatio(fg.color, bg.color);
      const floor = large ? 3 : 4.5;
      if (ratio < floor) {
        const approx = /gradient/i.test(bg.value) ? ' (first gradient stop)' : '';
        add(fg.row, 'P1', 'contrast',
          `${theme} theme: ${fg.value} on ${bg.value}${approx} is ${ratio.toFixed(2)}:1, under the ${floor}:1 floor (${hex(fg.color)} on ${hex(bg.color)}).`);
      }
    }
  }

  // Stable order, and no duplicate message on the same line.
  const unique = new Map();
  for (const f of findings) unique.set(`${f.line}|${f.rule}|${f.message}`, f);
  return [...unique.values()].sort((a, b) => a.line - b.line || a.severity.localeCompare(b.severity));
}

// ── git ─────────────────────────────────────────────────────────────────────

const LINTED_EXT = /\.(css|jsx|js|html)$/i;

export function parseDiff(diff) {
  const files = new Map();
  let current = null;
  for (const line of diff.split('\n')) {
    const header = line.match(/^\+\+\+ b\/(.+)$/);
    if (header) {
      current = header[1];
      if (!files.has(current)) files.set(current, new Set());
      continue;
    }
    const hunk = line.match(/^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@/);
    if (hunk && current) {
      const start = Number(hunk[1]);
      const count = hunk[2] === undefined ? 1 : Number(hunk[2]);
      for (let i = 0; i < count; i += 1) files.get(current).add(start + i);
    }
  }
  for (const [file, lines] of [...files]) {
    if (!LINTED_EXT.test(file) || lines.size === 0) files.delete(file);
  }
  return files;
}

function git(repo, args) {
  return execFileSync('git', ['-C', repo, ...args], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
}

// ── CLI ─────────────────────────────────────────────────────────────────────

function parseArgs(argv) {
  const opts = { repo: process.cwd(), tokens: [], base: null, all: false, json: false, files: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--all') opts.all = true;
    else if (arg === '--json') opts.json = true;
    else if (arg === '--tokens') opts.tokens.push(...String(argv[++i] ?? '').split(',').filter(Boolean));
    else if (arg === '--base') opts.base = argv[++i];
    else if (arg === '--repo') opts.repo = argv[++i];
    else if (arg === '--help' || arg === '-h') opts.help = true;
    else if (arg.startsWith('-')) throw new Error(`unknown flag ${arg}`);
    else opts.files.push(arg);
  }
  return opts;
}

const USAGE = `token-lint — colours that paint around the design tokens

  node tools/frontend-review/token-lint.mjs --tokens <tokens.css> --base <ref> [--repo <dir>]
  node tools/frontend-review/token-lint.mjs --tokens <tokens.css> --all <file> [file...]

  --tokens <file>  CSS file holding :root / [data-theme="dark"] custom properties (required;
                   repeat or comma-separate when the theme spans several files)
  --base <ref>     diff against <ref>...HEAD and report only added lines (default mode)
  --repo <dir>     repository to run git in (default: cwd)
  --all [files]    scan whole files instead of a diff; no files means every file the diff touches
  --json           machine-readable findings
  Suppress one line with a /* token-lint-allow: why */ comment on or above it.

Exit status 1 when anything is P1.`;

export function run(argv) {
  const opts = parseArgs(argv);
  if (opts.help) return { text: USAGE, code: 0, findings: [] };
  if (!opts.tokens.length) return { text: `token-lint: --tokens is required\n\n${USAGE}`, code: 2, findings: [] };

  const tokenPaths = opts.tokens.map((t) => path.resolve(opts.repo, t));
  const missing = tokenPaths.filter((p) => !existsSync(p));
  if (missing.length) return { text: `token-lint: token file not found: ${missing.join(', ')}`, code: 2, findings: [] };
  const tokens = parseTokens(tokenPaths.map((p) => readFileSync(p, 'utf8')));
  const tokensLabel = tokenPaths.map((p) => path.relative(opts.repo, p) || p).join(', ');

  let targets;                                   // Map<file, Set<line> | null>
  if (opts.all && opts.files.length) {
    targets = new Map(opts.files.map((f) => [path.relative(opts.repo, path.resolve(opts.repo, f)) || f, null]));
  } else {
    if (!opts.base) return { text: `token-lint: --base is required unless --all names files\n\n${USAGE}`, code: 2, findings: [] };
    // Never let a ref turn into a git flag.
    if (opts.base.startsWith('-')) return { text: `token-lint: --base must be a git ref, not a flag: ${opts.base}`, code: 2, findings: [] };
    const diff = git(opts.repo, ['diff', '--unified=0', `${opts.base}...HEAD`]);
    const changed = parseDiff(diff);
    targets = new Map([...changed].map(([f, lines]) => [f, opts.all ? null : lines]));
  }

  const findings = [];
  const skipped = [];
  const sources = new Map();
  for (const [file, addedLines] of targets) {
    const absolute = path.resolve(opts.repo, file);
    if (!existsSync(absolute)) { skipped.push(`${file} (not in the working tree)`); continue; }
    if (!LINTED_EXT.test(file)) { skipped.push(`${file} (not a .css/.jsx/.js/.html file)`); continue; }
    sources.set(file, { source: readFileSync(absolute, 'utf8'), addedLines });
  }

  // A diff often defines a custom property in one CSS file and uses it in
  // another. Collect every declaration across the set before judging any of it.
  const extraDeclared = new Set();
  for (const [file, { source }] of sources) {
    if (!/\.css$/i.test(file)) continue;
    for (const decl of stripComments(source).matchAll(/(--[\w-]+)\s*:/g)) extraDeclared.add(decl[1]);
  }

  for (const [file, { source, addedLines }] of sources) {
    findings.push(...analyzeFile({
      file, source, tokens, addedLines, tokensPath: tokensLabel, extraDeclared,
    }));
  }

  const p1 = findings.filter((f) => f.severity === 'P1');
  const p2 = findings.filter((f) => f.severity === 'P2');
  if (opts.json) {
    return {
      text: JSON.stringify({
        mode: opts.all ? 'all' : 'diff', base: opts.base ?? null, tokens: tokensLabel,
        files: [...targets.keys()], skipped, counts: { p1: p1.length, p2: p2.length }, findings,
      }, null, 2),
      code: p1.length ? 1 : 0,
      findings,
    };
  }

  const lines = [
    `token-lint — ${opts.all ? 'whole-file scan' : `added lines vs ${opts.base}`}`,
    `tokens: ${tokensLabel} (${tokens.names.size} custom properties, ${tokens.resolved.light.size} resolve to a colour)`,
    `files: ${targets.size} · P1 ${p1.length} · P2 ${p2.length}`,
    '',
  ];
  for (const f of findings) lines.push(`${f.severity} ${f.file}:${f.line}  [${f.rule}] ${f.message}`);
  if (!findings.length) lines.push('no findings.');
  if (skipped.length) lines.push('', `skipped: ${skipped.join(', ')}`);
  return { text: lines.join('\n'), code: p1.length ? 1 : 0, findings };
}

// realpathSync, not resolve: on macOS /tmp is a symlink to /private/tmp, so the
// argv path and the module URL disagree for any checkout under /tmp.
const samePath = (a, b) => {
  try {
    return realpathSync(a) === realpathSync(b);
  } catch {
    return path.resolve(a) === path.resolve(b);
  }
};
const invokedDirectly = process.argv[1] && samePath(process.argv[1], fileURLToPath(import.meta.url));
if (invokedDirectly) {
  const result = run(process.argv.slice(2));
  process.stdout.write(`${result.text}\n`);
  process.exit(result.code);
}

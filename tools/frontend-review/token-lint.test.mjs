// node --test tools/frontend-review/
//
// Covers the parts other checks depend on: the token parser, the ΔE
// suggestion, undefined var() fallbacks, --all vs diff mode, and exit status.

import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  parseColor, parseTokens, resolveValue, deltaE2000, contrastRatio, hueOf,
  declarationsOn, blocksOf, analyzeFile, parseDiff, run, propAt, allowReason,
} from './token-lint.mjs';

const CLI = fileURLToPath(new URL('./token-lint.mjs', import.meta.url));

const TOKENS = `:root {
  --accent:        #304E42;
  --accent-hover:  #27413a;
  --accent-text:   var(--accent);
  --accent-soft:   rgba(48, 78, 66, 0.10);
  --bg-surface:    #ffffff;
  --text-muted:    #666666;
}
/* a comment with #ff0000 in it must not become a token */
[data-theme="dark"] {
  --accent-text:   #8fc4ad;
  --bg-surface:    #1e293b;
}
[data-theme="dark"] .card { background: var(--bg-surface); }
`;

function tokens() {
  return parseTokens(TOKENS);
}

// ── parser ──────────────────────────────────────────────────────────────────

test('parseTokens reads :root and the dark block, and ignores nested dark rules', () => {
  const t = tokens();
  assert.deepEqual([...t.light.keys()].sort(), [
    '--accent', '--accent-hover', '--accent-soft', '--accent-text', '--bg-surface', '--text-muted',
  ]);
  assert.deepEqual([...t.dark.keys()].sort(), ['--accent-text', '--bg-surface']);
  assert.equal(t.light.get('--bg-surface'), '#ffffff');
  // `[data-theme="dark"] .card` is a rule, not a token block.
  assert.equal(t.dark.has('--card'), false);
});

test('parseTokens tracks component-scoped properties as declared, not as palette', () => {
  const t = parseTokens(`${TOKENS}.bazi { --bz-ink: #333; }\n`);
  assert.ok(t.declared.has('--bz-ink'), 'scoped properties are defined CSS');
  assert.equal(t.light.has('--bz-ink'), false, 'but they are not part of the palette');
  assert.equal(t.resolved.light.has('--bz-ink'), false);
  // Several token files merge; a later one wins.
  const merged = parseTokens([TOKENS, ':root { --accent: #000000; --extra: #111111; }']);
  assert.equal(merged.light.get('--accent'), '#000000');
  assert.ok(merged.light.has('--extra'));
});

test('a property scoped inside the scanned file is not reported as undefined', () => {
  const scoped = '.bazi { --bz-ink: #333333; }\n.bazi p { color: var(--bz-ink); }\n';
  assert.equal(analyze('a.css', scoped).filter((f) => f.rule === 'undefined-var').length, 0);
  // Nor one a sibling CSS file in the same diff declares.
  assert.equal(analyzeFile({
    file: 'a.css', source: '.bazi p { color: var(--bz-ink); }\n', tokens: tokens(),
    extraDeclared: ['--bz-ink'],
  }).filter((f) => f.rule === 'undefined-var').length, 0);
});

test('parseTokens expands var() references and resolves colours per theme', () => {
  const t = tokens();
  assert.deepEqual(t.resolved.light.get('--accent-text'), { r: 48, g: 78, b: 66, a: 1 });
  assert.deepEqual(t.resolved.dark.get('--accent-text'), { r: 143, g: 196, b: 173, a: 1 });
  // Dark inherits what it does not override.
  assert.deepEqual(t.resolved.dark.get('--accent'), { r: 48, g: 78, b: 66, a: 1 });
  assert.equal(t.resolved.light.get('--accent-soft').a.toFixed(2), '0.10');
});

test('parseColor handles hex 3/4/6/8, rgb(), hsl() and names', () => {
  assert.deepEqual(parseColor('#fff'), { r: 255, g: 255, b: 255, a: 1 });
  assert.deepEqual(parseColor('#0003'), { r: 0, g: 0, b: 0, a: 51 / 255 });
  assert.deepEqual(parseColor('#6b9cdb'), { r: 107, g: 156, b: 219, a: 1 });
  assert.equal(parseColor('#6b9cdb1a').a.toFixed(2), '0.10');
  assert.deepEqual(parseColor('rgb(48, 78, 66)'), { r: 48, g: 78, b: 66, a: 1 });
  assert.deepEqual(parseColor('rgba(0 0 0 / 50%)'), { r: 0, g: 0, b: 0, a: 0.5 });
  assert.deepEqual(parseColor('hsl(0, 100%, 50%)'), { r: 255, g: 0, b: 0, a: 1 });
  assert.deepEqual(parseColor('white'), { r: 255, g: 255, b: 255, a: 1 });
  assert.equal(parseColor('var(--accent)'), null);
  assert.equal(parseColor('12px'), null);
});

test('resolveValue falls back when the custom property is missing', () => {
  const map = tokens().light;
  assert.deepEqual(resolveValue('var(--accent)', map), { r: 48, g: 78, b: 66, a: 1 });
  assert.deepEqual(resolveValue('var(--nope, #6b9cdb)', map), { r: 107, g: 156, b: 219, a: 1 });
  assert.deepEqual(resolveValue('1.5px solid var(--accent)', map), { r: 48, g: 78, b: 66, a: 1 });
  assert.equal(resolveValue('var(--nope)', map), null);
});

test('declarationsOn normalises JSX camelCase and quoted keys', () => {
  const decls = declarationsOn("style={{ backgroundColor: '#fff', 'border-color': 'red', fontSize: 14 }}");
  assert.deepEqual(decls.map((d) => d.prop), ['background-color', 'border-color', 'font-size']);
  assert.equal(decls[0].value, "'#fff'");
});

test('blocksOf groups a single-line CSS rule into its own block', () => {
  const rows = blocksOf('.a { color: #111; background: #fff; }\n.b { color: red; }\n', true);
  assert.notEqual(rows[0].block, rows[1].block);
  assert.equal(rows[0].selector, '.a');
  assert.equal(rows[1].selector, '.b');
  // Non-CSS groups per line, which is where inline style objects live.
  assert.equal(blocksOf('a\nb\n', false)[1].block, 'L2');
});

// ── findings ────────────────────────────────────────────────────────────────

const analyze = (file, source, addedLines = null) =>
  analyzeFile({ file, source, tokens: tokens(), addedLines, tokensPath: 'index.css' });

test('a literal within ΔE 6 of an accent token is P1 and names the token', () => {
  const found = analyze('a.css', '.link { color: #304e42; }\n');
  assert.equal(found.length, 1);
  assert.equal(found[0].severity, 'P1');
  assert.equal(found[0].rule, 'hardcoded-color');
  assert.match(found[0].message, /var\(--accent\)/);
  assert.match(found[0].message, /ΔE 0\.0/);
});

test('a far-away literal is P2 and says no token is close', () => {
  const found = analyze('a.css', '.x { color: #a86b4c; }\n');
  assert.equal(found[0].severity, 'P2');
  assert.match(found[0].message, /No token within ΔE 6/);
});

test('a new blue on an accent is P1 even when no token is near it', () => {
  const found = analyze('a.jsx', "<button className='btn-join' style={{ color: '#3b82f6' }} />\n");
  const blue = found.find((f) => f.rule === 'blue-accent');
  assert.equal(blue.severity, 'P1');
  assert.match(blue.message, /hue 217°/);
  assert.equal(analyze('a.css', '.cta-primary { color: #3b82f6; }\n')[0].severity, 'P1');
});

test('a blue in artwork is P2, not a stray accent', () => {
  // An SVG scene's clouds and gradient stops are illustration. PR #32 brought
  // a weather card back with exactly these and must not be blocked for it.
  const stop = analyze('a.jsx', '<stop offset="0%" stopColor="#dce4ff" stopOpacity="0.55" />\n');
  assert.equal(stop[0].severity, 'P2');
  assert.match(stop[0].message, /Confirm it is illustration/);
  assert.equal(analyze('a.css', '.wc-city { color: #475569; }\n')[0].severity, 'P2');
  assert.equal(analyze('a.jsx', "const fill = night ? '#3a4660' : '#e9eef5'\n")[0].severity, 'P2');
});

test('a // comment naming a retired colour is not a use of it', () => {
  assert.deepEqual(analyze('a.jsx', '// the old powder blue (#6b9cdb) belonged to the retired palette\n'), []);
  // A colour inside a string still counts.
  assert.equal(analyze('a.jsx', "const url = 'https://x/y'; const c = '#3b82f6'\n").length, 1);
});

test('a dead fallback behind a defined token is P2', () => {
  const found = analyze('a.css', '.wc-city { color: var(--text-muted, #475569); }\n');
  assert.equal(found.length, 1);
  assert.equal(found[0].rule, 'dead-fallback');
  assert.equal(found[0].severity, 'P2');
});

test('declaring a token is where literals belong', () => {
  assert.deepEqual(analyze('a.css', ':root { --fb-color-blue: #6b9cdb; }\n'), []);
});

test('only a colour property can make an undefined var() a P1', () => {
  // A missing size or counter is a bug, but not a theme violation. Horisation's
  // snapshot has 25+ of these (--text-sm, --card-h, --i, --stack-y).
  for (const decl of ['font-size: var(--text-sm)', 'height: var(--card-h, 60px)',
    '--delay: calc(var(--i) * 40ms)', 'margin-block: var(--stack-y)']) {
    const found = analyze('a.css', `.x { ${decl}; }\n`);
    const unresolved = found.filter((f) => /var$/.test(f.rule) || f.rule === 'unresolved-var');
    assert.equal(unresolved.length, 1, decl);
    assert.equal(unresolved[0].severity, 'P2', decl);
    assert.equal(unresolved[0].rule, 'unresolved-var', decl);
    assert.equal(found.filter((f) => f.severity === 'P1').length, 0, decl);
  }
  // The colour properties still block.
  assert.equal(analyze('a.css', '.x { color: var(--ink); }\n')[0].severity, 'P1');
  assert.equal(analyze('a.css', '.x { border-color: var(--edge, #3b82f6); }\n')
    .find((f) => f.rule === 'undefined-var').severity, 'P1');
});

test('propAt traces a position back to its property', () => {
  const text = '.x { height: var(--card-h); color: var(--ink); }';
  const decls = declarationsOn(text);
  assert.equal(propAt(decls, text.indexOf('--card-h')), 'height');
  assert.equal(propAt(decls, text.indexOf('--ink')), 'color');
  assert.equal(propAt(decls, 0), null);
});

test('a short hex outside a colour property is a fragment id, not a colour', () => {
  assert.deepEqual(analyze('a.jsx', '<a href="#add">add</a><b id="bad" data-x="#fee" />\n'), []);
  // Inside a colour property a short hex is still a colour.
  assert.equal(analyze('a.css', '.x { color: #fee; }\n').length, 1);
  // Six digits are unambiguous wherever they appear.
  assert.equal(analyze('a.jsx', "const fill = night ? '#3a4660' : '#e9eef5'\n").length, 2);
});

test('a blue palette accent is not called a stray colour', () => {
  const blueTheme = parseTokens(':root { --accent: #6b9cdb; --accent-hover: #5286c7; --bg-surface: #ffffff; }');
  const found = analyzeFile({ file: 'a.css', source: '.btn-x { color: #3b82f6; }\n', tokens: blueTheme });
  const blue = found.find((f) => f.rule === 'blue-accent');
  assert.equal(blue.severity, 'P1', 'still outside the tokens, still blocks');
  assert.match(blue.message, /palette accent is blue too/);
  assert.doesNotMatch(blue.message, /retired/);
  // On the green palette there is no such caveat.
  assert.doesNotMatch(analyze('a.css', '.btn-x { color: #3b82f6; }\n')
    .find((f) => f.rule === 'blue-accent').message, /palette accent is blue/);
});

test('an undefined var() with a colour fallback is P1; a token fallback is P2', () => {
  const p1 = analyze('a.jsx', "<a style={{ color: 'var(--accent-link, #6b9cdb)' }} />\n");
  const undef = p1.find((f) => f.rule === 'undefined-var');
  assert.equal(undef.severity, 'P1');
  assert.match(undef.message, /--accent-link is not defined in index\.css/);
  assert.match(undef.message, /#6b9cdb is what renders/);

  const p2 = analyze('a.css', '.w { color: var(--primary, var(--accent-text)); }\n');
  assert.equal(p2.filter((f) => f.severity === 'P1').length, 0);
  assert.equal(p2.find((f) => f.rule === 'undefined-var').severity, 'P2');

  const bare = analyze('a.css', '.w { color: var(--primary); }\n');
  assert.equal(bare[0].severity, 'P1');
  assert.match(bare[0].message, /no fallback/);

  // A defined token must stay silent.
  assert.deepEqual(analyze('a.css', '.w { color: var(--accent-text); }\n'), []);
});

test('a dark-theme override is applied before the dark contrast pass', () => {
  // White on --accent-text is 9.15:1 in light and 1.97:1 in dark, so the pair
  // only passes when the dark theme repaints the ink.
  const base = '.btn-x { background: var(--accent-text); color: #ffffff; }\n';
  const darkFg = (source) => analyze('a.css', source)
    .filter((f) => f.rule === 'contrast' && /dark theme/.test(f.message));
  assert.equal(darkFg(base).length, 1);
  assert.match(darkFg(base)[0].message, /1\.97:1/);
  assert.equal(darkFg(`${base}[data-theme="dark"] .btn-x { color: #14281f; }\n`).length, 0);
  // The override only speaks for its own selector.
  assert.equal(darkFg(`${base}[data-theme="dark"] .btn-other { color: #14281f; }\n`).length, 1);
});

test('Bootstrap primary/info are P1, the rest P2', () => {
  const found = analyze('a.jsx', '<button className="btn btn-primary" /><span className="text-muted bg-light" />\n');
  const classes = Object.fromEntries(found.filter((f) => f.rule === 'bootstrap-color')
    .map((f) => [f.message.split(' ')[0], f.severity]));
  assert.equal(classes['btn-primary'], 'P1');
  assert.equal(classes['bg-light'], 'P2');
  // A CSS file that styles `.btn-primary` is theming Bootstrap, not using its colour.
  assert.equal(analyze('a.css', '.btn-primary { background: var(--accent); }\n')
    .filter((f) => f.rule === 'bootstrap-color').length, 0);
  // Nor when the theme restyles the class: Horisation's index.css does.
  const themed = parseTokens(`${TOKENS}.text-primary { color: var(--accent-text) !important; }\n`);
  assert.ok(themed.themed.has('text-primary'));
  assert.equal(analyzeFile({ file: 'a.jsx', source: '<i className="text-primary" />\n', tokens: themed })
    .filter((f) => f.rule === 'bootstrap-color').length, 0);
});

test('contrast is measured per rule, in both themes', () => {
  const light = analyze('a.css', '.t { color: #999999; background: var(--bg-surface); }\n');
  const contrast = light.filter((f) => f.rule === 'contrast');
  assert.equal(contrast.length, 1, 'fails light only: #999 clears 4.5:1 on the dark surface');
  assert.equal(contrast[0].severity, 'P1');
  assert.match(contrast[0].message, /light theme/);
  assert.match(contrast[0].message, /2\.8\d:1/);

  // Token-on-token pairs the design system already checked stay quiet.
  assert.equal(analyze('a.css', '.ok { color: var(--accent-text); background: var(--bg-surface); }\n')
    .filter((f) => f.rule === 'contrast').length, 0);
  // Large text gets the 3:1 floor.
  assert.equal(analyze('a.css', '.big { color: #949494; background: #ffffff; font-size: 2rem; }\n')
    .filter((f) => f.rule === 'contrast').length, 0);
});

test('a token-lint-allow comment suppresses its line and the next', () => {
  assert.deepEqual(analyze('a.css', '.x { color: #3b82f6; } /* token-lint-allow: data series */\n'), []);
  assert.deepEqual(analyze('a.css', '/* token-lint-allow: data series */\n.x { color: #3b82f6; }\n'), []);
  assert.deepEqual(analyze('a.jsx', "// token-lint-allow: chart series\nconst c = '#3b82f6'\n"), []);
});

test('an allow without a reason suppresses nothing and is itself reported', () => {
  assert.deepEqual(allowReason('/* token-lint-allow: data series */'), { reason: 'data series', ok: true });
  assert.deepEqual(allowReason('/* token-lint-allow */'), { reason: '', ok: false });
  assert.deepEqual(allowReason('/* token-lint-allow: */'), { reason: '', ok: false });
  assert.equal(allowReason('/* nothing here */'), null);

  const found = analyze('a.css', '/* token-lint-allow */\n.btn-x { color: #3b82f6; }\n');
  assert.equal(found.filter((f) => f.rule === 'blue-accent' && f.severity === 'P1').length, 1,
    'the finding it tried to hide is still reported');
  const bare = found.find((f) => f.rule === 'allow-without-reason');
  assert.equal(bare.severity, 'P2');
  assert.equal(bare.line, 1);
});

test('addedLines keeps diff findings to the lines the branch touched', () => {
  const source = '.a { color: #3b82f6; }\n.b { color: #0d6efd; }\n';
  assert.equal(analyze('a.css', source).length, 2);
  const only = analyze('a.css', source, new Set([2]));
  assert.equal(only.length, 1);
  assert.equal(only[0].line, 2);
});

// ── git plumbing ────────────────────────────────────────────────────────────

test('parseDiff keeps added line numbers for linted extensions only', () => {
  const diff = [
    'diff --git a/src/a.css b/src/a.css', '--- a/src/a.css', '+++ b/src/a.css',
    '@@ -10,0 +11,2 @@', '+.a { color: red; }', '+.b { color: blue; }',
    '@@ -30,1 +32,1 @@', '-old', '+.c { color: #fff; }',
    'diff --git a/README.md b/README.md', '--- a/README.md', '+++ b/README.md',
    '@@ -1,0 +2,1 @@', '+text',
  ].join('\n');
  const files = parseDiff(diff);
  assert.deepEqual([...files.keys()], ['src/a.css']);
  assert.deepEqual([...files.get('src/a.css')].sort((a, b) => a - b), [11, 12, 32]);
});

// ── CLI: --all, diff mode, exit status ──────────────────────────────────────

function fixtureRepo() {
  const dir = mkdtempSync(path.join(tmpdir(), 'token-lint-'));
  const git = (...args) => execFileSync('git', ['-C', dir, ...args], { encoding: 'utf8' });
  git('init', '-q', '-b', 'main');
  git('config', 'user.email', 'test@example.com');
  git('config', 'user.name', 'test');
  mkdirSync(path.join(dir, 'src'), { recursive: true });
  writeFileSync(path.join(dir, 'src', 'index.css'), TOKENS);
  writeFileSync(path.join(dir, 'src', 'app.css'), '.ok { color: var(--accent-text); }\n');
  git('add', '-A');
  git('commit', '-qm', 'base');
  const base = git('rev-parse', 'HEAD').trim();
  writeFileSync(path.join(dir, 'src', 'app.css'),
    '.ok { color: var(--accent-text); }\n.btn-new { color: #3b82f6; }\n');
  git('add', '-A');
  git('commit', '-qm', 'add a blue');
  return { dir, base, git };
}

test('diff mode reports only the added line and exits 1 on P1', (t) => {
  const { dir, base } = fixtureRepo();
  t.after(() => rmSync(dir, { recursive: true, force: true }));

  const result = run(['--repo', dir, '--tokens', 'src/index.css', '--base', base]);
  assert.equal(result.code, 1);
  assert.equal(result.findings.length, 1);
  assert.equal(result.findings[0].line, 2);
  assert.match(result.text, /src\/app\.css:2/);

  // The same tree with nothing added is clean and exits 0.
  const clean = run(['--repo', dir, '--tokens', 'src/index.css', '--base', 'HEAD']);
  assert.equal(clean.code, 0);
  assert.match(clean.text, /no findings/);
});

test('--all scans whole files, including lines the diff did not touch', (t) => {
  const { dir } = fixtureRepo();
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  writeFileSync(path.join(dir, 'src', 'legacy.css'), '.badge-old { color: #6b9cdb; }\n');

  const result = run(['--repo', dir, '--tokens', 'src/index.css', '--all', 'src/legacy.css']);
  assert.equal(result.code, 1);
  assert.equal(result.findings.length, 1);
  assert.equal(result.findings[0].rule, 'blue-accent');
  assert.match(result.text, /whole-file scan/);
});

test('the CLI exits 1 for P1, 0 for P2 only, and 2 for a usage error', (t) => {
  const { dir } = fixtureRepo();
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  writeFileSync(path.join(dir, 'src', 'warn.css'), '.x { color: #a86b4c; }\n');

  const p2 = run(['--repo', dir, '--tokens', 'src/index.css', '--all', 'src/warn.css']);
  assert.equal(p2.code, 0);
  assert.equal(p2.findings[0].severity, 'P2');

  assert.equal(run(['--repo', dir]).code, 2);
  assert.equal(run(['--repo', dir, '--tokens', 'nope.css', '--all', 'src/warn.css']).code, 2);
  // A ref must never reach git as a flag.
  const flag = run(['--repo', dir, '--tokens', 'src/index.css', '--base', '--upload-pack=touch /tmp/pwn']);
  assert.equal(flag.code, 2);
  assert.match(flag.text, /must be a git ref/);

  const spawn = (args) => {
    try {
      execFileSync(process.execPath, [CLI, ...args], { cwd: dir, encoding: 'utf8' });
      return 0;
    } catch (error) {
      return error.status;
    }
  };
  assert.equal(spawn(['--tokens', 'src/index.css', '--all', 'src/warn.css']), 0);
  assert.equal(spawn(['--tokens', 'src/index.css', '--all', 'src/app.css']), 1);
});

test('--json reports counts and the file list', (t) => {
  const { dir, base } = fixtureRepo();
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const parsed = JSON.parse(run(['--repo', dir, '--tokens', 'src/index.css', '--base', base, '--json']).text);
  assert.equal(parsed.mode, 'diff');
  assert.deepEqual(parsed.counts, { p1: 1, p2: 0 });
  assert.deepEqual(parsed.files, ['src/app.css']);
});

// ── reference values ────────────────────────────────────────────────────────

test('ΔE and contrast match published reference values', () => {
  // Sharma et al. CIEDE2000 test data, converted via Lab→sRGB is lossy, so use
  // anchors we can state exactly instead: identical colours are 0, and the two
  // blues Horisation retired are far enough apart to be different colours.
  assert.equal(deltaE2000(parseColor('#304e42'), parseColor('#304E42')), 0);
  assert.ok(deltaE2000(parseColor('#6b9cdb'), parseColor('#0d6efd')) > 10);
  assert.ok(deltaE2000(parseColor('#304e42'), parseColor('#304f43')) < 1);
  assert.equal(contrastRatio(parseColor('#ffffff'), parseColor('#000000')).toFixed(2), '21.00');
  assert.equal(contrastRatio(parseColor('#304e42'), parseColor('#ffffff')).toFixed(2), '9.15');
  assert.equal(contrastRatio(parseColor('#6b9cdb'), parseColor('#ffffff')).toFixed(2), '2.84');
  // A translucent foreground is flattened over its background first.
  assert.ok(contrastRatio(parseColor('rgba(0,0,0,0.5)'), parseColor('#ffffff')) < 21);
  assert.equal(Math.round(hueOf(parseColor('#6b9cdb'))), 214);
  assert.equal(hueOf(parseColor('#808080')), null);
});

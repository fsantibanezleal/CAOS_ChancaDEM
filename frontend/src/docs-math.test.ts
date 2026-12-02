// Every formula of the pages parses (ADR-0056, amendment of 2026-11-30; the gate of "the mathematics of the pages renders", ADR-0075).
// The pages write mathematics in the two forms GitHub's Markdown leaves alone (scripts/check_docs_math.py, docs/README.md): a fenced
// block whose info string is `math` and the inline span of a dollar sign, a backtick, the formula, a backtick and a dollar sign. This
// test reads every tracked `*.md` page outside notebooks/ (the pages of docs/ and data/README.md; Jupyter is outside the rule), takes
// each formula of the two forms and parses it with KaTeX (throwOnError, strict ignore), the display form in display mode. A failure
// names the page, the line and KaTeX's message.
//
// It is a gate and not a pass on nothing: it fails when the pages hold no formula of the two forms, and when a page still writes the
// legacy `$$` block (whose formulas it would not read). The page set is what `git ls-files` lists for the repository (the same set as
// the guard's default pages), so a page cannot be skipped by leaving it out of a folder list; DOCS_MATH_ROOT names another repository
// root (a converted copy of the pages) and then every `*.md` under it outside notebooks/ is read.
import { execFileSync } from 'node:child_process';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import katex from 'katex';
import { describe, expect, it } from 'vitest';

interface Formula {
  page: string;
  line: number;
  tex: string;
  display: boolean;
}

// A formula MathJax (GitHub's renderer) accepts and KaTeX does not: the page, the first forty characters of the formula, the reason.
const ALLOW: { page: string; start: string; reason: string }[] = [];

const FENCE = /^((?:[ \t]*>)*[ \t]*)(`{3,}|~{3,})[ \t]*([^\s`]*)(.*)$/;
const PREFIX = /^(?:[ \t]*>)*[ \t]*/;
const INLINE = /\$`([^`\n]+)`\$/y;

/** The formulas of the inline form on one line, read as the guard reads them: an inline code span (any run of backticks) that is
 * not the inline form is skipped whole, so the prose "a `$$` block and a `$...$` span" holds no formula. */
function inlineFormulas(line: string): string[] {
  const out: string[] = [];
  let i = 0;
  while (i < line.length) {
    const c = line[i];
    if (c === '\\') {
      i += 2;
    } else if (c === '$') {
      INLINE.lastIndex = i;
      const m = INLINE.exec(line);
      if (m) {
        out.push(m[1]);
        i += m[0].length;
      } else {
        i += 1;
      }
    } else if (c === '`') {
      let q = i;
      while (q < line.length && line[q] === '`') q += 1;
      const run = '`'.repeat(q - i);
      let k = line.indexOf(run, q);
      while (k >= 0 && (line[k + run.length] === '`' || line[k - 1] === '`')) k = line.indexOf(run, k + 1);
      i = k >= 0 ? k + run.length : q;
    } else {
      i += 1;
    }
  }
  return out;
}

/** The formulas of one page and the lines that still open a legacy `$$` block. */
export function extract(page: string, text: string): { formulas: Formula[]; legacy: number[]; unclosed: number[] } {
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  const formulas: Formula[] = [];
  const legacy: number[] = [];
  const unclosed: number[] = [];
  let fence: { ch: string; size: number; math: boolean; open: number; body: string[] } | null = null;
  let comment = false;
  lines.forEach((line, i) => {
    const n = i + 1;
    if (fence) {
      const closing = new RegExp(`^(?:[ \\t]*>)*[ \\t]*\\${fence.ch}{${fence.size},}[ \\t]*$`);
      if (closing.test(line)) {
        if (fence.math) formulas.push({ page, line: fence.open, tex: fence.body.join('\n'), display: true });
        fence = null;
      } else if (fence.math) {
        fence.body.push(line.replace(PREFIX, ''));
      }
      return;
    }
    if (comment) {
      comment = !line.includes('-->');
      return;
    }
    const content = line.replace(PREFIX, '');
    if (content.startsWith('<!--')) {
      comment = !content.includes('-->');
      return;
    }
    const m = FENCE.exec(line);
    if (m && !(m[2][0] === '`' && (m[3] + m[4]).includes('`'))) {
      fence = { ch: m[2][0], size: m[2].length, math: m[2][0] === '`' && m[3].toLowerCase() === 'math', open: n, body: [] };
      return;
    }
    if (content.startsWith('$$')) legacy.push(n);
    for (const tex of inlineFormulas(line)) formulas.push({ page, line: n, tex, display: false });
  });
  if (fence) unclosed.push((fence as { open: number }).open);
  return { formulas, legacy, unclosed };
}

function walk(dir: string): string[] {
  return readdirSync(dir)
    .sort()
    .flatMap((name) => {
      const path = join(dir, name);
      if (statSync(path).isDirectory()) return name === 'node_modules' || name === '.git' || name.startsWith('.venv') ? [] : walk(path);
      return name.endsWith('.md') ? [path] : [];
    });
}

/** The pages of the rule: the tracked `*.md` files outside the top-level notebooks/ folder, as paths relative to the root. */
export function markdownPages(root: string, fromGit: boolean): string[] {
  const listed = fromGit
    ? execFileSync('git', ['-C', root, 'ls-files', '-z', '--', '*.md'], { encoding: 'utf8' }).split('\0')
    : walk(root).map((p) => relative(root, p).split('\\').join('/'));
  return listed.filter((p) => p.endsWith('.md') && !p.startsWith('notebooks/')).sort();
}

describe('the extractor reads the two forms and nothing else', () => {
  it('adversarial: takes a math fence, an inline span, a fence inside a list item and a block quote', () => {
    const text = ['Text $`a_1`$ and $`b^{2}`$.', '', '```math', 'x = 1', '```', '', '- item', '', '  ```math', '  y = 2', '  ```', '', '> ```math', '> z = 3', '> ```'].join('\n');
    const { formulas, legacy } = extract('docs/p.md', text);
    expect(formulas.map((f) => [f.tex, f.display, f.line])).toEqual([
      ['a_1', false, 1],
      ['b^{2}', false, 1],
      ['x = 1', true, 3],
      ['y = 2', true, 9],
      ['z = 3', true, 13],
    ]);
    expect(legacy).toEqual([]);
  });

  it('adversarial: ignores code, comments and the legacy forms, and reports a legacy block', () => {
    const text = ['```text', '$`a`$', '$$', '```', '', '<!-- $`b`$ -->', '', '~~~math', 'c', '~~~', '', '$$', 'd', '$$', '', 'Money $5 and $6.'].join('\n');
    const { formulas, legacy } = extract('docs/p.md', text);
    expect(formulas).toEqual([]);
    expect(legacy).toEqual([12, 14]);
  });

  it('adversarial: an inline code span that mentions the delimiters is not a formula', () => {
    const text = 'Write a `$$` block or a `$...$` span as ``$`x`$`` shows, then $`a_1`$, and `code $`b`$ here` stays code.';
    expect(extract('docs/p.md', text).formulas.map((f) => f.tex)).toEqual(['a_1']);
  });

  it('adversarial: reports a math fence that is never closed', () => {
    expect(extract('docs/p.md', ['```math', 'x'].join('\n')).unclosed).toEqual([1]);
  });
});

describe('every formula of the pages parses with KaTeX', () => {
  const base = process.env.DOCS_MATH_ROOT ? process.env.DOCS_MATH_ROOT : fileURLToPath(new URL('../..', import.meta.url));
  const pages = markdownPages(base, !process.env.DOCS_MATH_ROOT);
  const all = pages.map((p) => extract(p, readFileSync(join(base, p), 'utf8')));
  const formulas = all.flatMap((a) => a.formulas);

  it('adversarial: the page set holds the docs pages and data/README.md and none of notebooks/', () => {
    expect(pages.length, `no page under ${base}`).toBeGreaterThan(0);
    if (!process.env.DOCS_MATH_ROOT) {
      expect(pages).toContain('data/README.md');
      expect(pages).toContain('docs/README.md');
    }
    expect(pages.filter((p) => p.startsWith('notebooks/'))).toEqual([]);
  });

  it('adversarial: the pages hold mathematics in the accepted forms', () => {
    expect(
      formulas.length,
      'the pages hold no mathematics in the accepted forms (a fenced math block, the dollar-backtick span): run python scripts/check_docs_math.py --fix',
    ).toBeGreaterThan(0);
  });

  it('adversarial: no page writes the legacy $$ block or leaves a math fence open', () => {
    const legacy = all.flatMap((a, i) => a.legacy.map((n) => `${pages[i]}:${n}: the legacy $$ block is not read (run python scripts/check_docs_math.py --fix)`));
    const open = all.flatMap((a, i) => a.unclosed.map((n) => `${pages[i]}:${n}: a math fence is never closed`));
    expect([...legacy.slice(0, 20), ...open]).toEqual([]);
    expect(legacy.length).toBe(0);
  });

  it('adversarial: parses every formula (display mode for a fenced block)', () => {
    const failures: string[] = [];
    for (const f of formulas) {
      if (ALLOW.some((a) => a.page === f.page && f.tex.trim().startsWith(a.start))) continue;
      try {
        katex.renderToString(f.tex, { displayMode: f.display, throwOnError: true, strict: 'ignore' });
      } catch (e) {
        failures.push(`${f.page}:${f.line}: ${String((e as Error).message).replace(/\s+/g, ' ').slice(0, 160)} in ${f.tex.replace(/\s+/g, ' ').slice(0, 60)}`);
      }
    }
    console.info(`docs math: ${formulas.length} formula(s) parsed (${formulas.filter((f) => f.display).length} display), ${pages.length} page(s), ${failures.length} failure(s), ${ALLOW.length} allowed`);
    expect(failures).toEqual([]);
  });

  it('adversarial: every entry of the allow table names a formula that exists and still fails KaTeX', () => {
    for (const a of ALLOW) {
      const hit = formulas.find((f) => f.page === a.page && f.tex.trim().startsWith(a.start));
      expect(hit, `${a.page}: allowed formula ${a.start} is not in the page any more`).toBeDefined();
      expect(a.reason.trim().length).toBeGreaterThan(0);
      expect(() => katex.renderToString(hit!.tex, { displayMode: hit!.display, throwOnError: true, strict: 'ignore' })).toThrow();
    }
  });
});

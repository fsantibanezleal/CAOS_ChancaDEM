// The Gap A section of the Benchmark (GA-009), rendered as static markup on the committed document hp500/subspace.json and on documents planted
// from it: the negative result said plainly in both languages, every number the document's, the exploratory stack apart and unjudged, the charts
// with their zero line and acceptance threshold, and the states of a document that is absent.
import { useLangStore } from '@fasl-work/caos-app-shell';
import { readFileSync } from 'node:fs';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { Loaded } from '../../api/artifacts';
import type { Hp500Subspace } from '../../lib/contract.types';
import { GapAView } from './gapA';

// The props the section hands the shell's chart, recorded as it renders: the real chart is still rendered.
const shellCharts = vi.hoisted(() => [] as { props: Record<string, unknown> }[]);
vi.mock('@fasl-work/caos-app-shell/chart', async (original) => {
  const real = await original<typeof import('@fasl-work/caos-app-shell/chart')>();
  return {
    ...real,
    UPlotChart: (props: Parameters<typeof real.UPlotChart>[0]) => {
      shellCharts.push({ props: props as unknown as Record<string, unknown> });
      return real.UPlotChart(props);
    },
  };
});

const doc = JSON.parse(readFileSync(new URL('../../../../data/derived/hp500/subspace.json', import.meta.url), 'utf8')) as Hp500Subspace;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<Hp500Subspace> => structuredClone(doc) as Mutable<Hp500Subspace>;
const setLang = (lang: 'en' | 'es') => {
  Object.assign(useLangStore.getInitialState(), { lang });
  useLangStore.setState({ lang });
};
afterEach(() => setLang('en'));
const ready = (d: Hp500Subspace): Loaded<Hp500Subspace> => ({ state: 'ready', data: d });
const render = (s: Loaded<Hp500Subspace>) => {
  shellCharts.length = 0;
  return renderToStaticMarkup(<GapAView subspace={s} />);
};
const textOf = (html: string) => html.replace(/<[^>]*>/g, ' ').replace(/&nbsp;| | /g, ' ').replace(/&#x27;|&#39;/g, "'").replace(/\s+/g, ' ');
const block = (html: string, marker: string): string => {
  const start = html.indexOf(marker);
  expect(start, marker).toBeGreaterThan(-1);
  const open = html.lastIndexOf('<', start);
  const tag = /<([a-z0-9]+)/.exec(html.slice(open))![1];
  let depth = 0;
  const re = new RegExp(`<(/?)${tag}\\b[^>]*>`, 'g');
  re.lastIndex = open;
  for (let m = re.exec(html); m; m = re.exec(html)) {
    depth += m[1] ? -1 : 1;
    if (depth === 0) return html.slice(open, re.lastIndex);
  }
  return html.slice(open);
};
const TIER = /classical|state of the art|state-of-the-art|beyond|SOTA|BS-\d|clásic|estado del arte|más allá/i;

describe('the Gap A section on the committed document', () => {
  it('says in one sentence that none of the three methods beats B-lin by the written rule, with the counts', () => {
    const html = render(ready(doc));
    expect(html).toContain('data-ga-state="ready"');
    const verdict = textOf(block(html, 'data-ga-verdict'));
    expect(verdict).toContain('None of the three');
    expect(verdict).toContain('setting-only line');
    expect(verdict).toContain('three methods were judged');
    const rows = [...html.matchAll(/data-ga-method="([A-Za-z0-9_]+)"[^>]*data-ga-verdict-value="([a-z_]+)"/g)].map((m) => [m[1], m[2]]);
    expect(rows).toEqual([['stiff_subspace', 'killed'], ['multifidelity_discrepancy', 'killed'], ['nested_stack', 'killed']]);
  });
  it('shows the setting-only line\'s two errors and the spot-checked numbers of the document, in English', () => {
    const text = textOf(render(ready(doc)));
    for (const s of ['13.67', '12.78', '-0.72', '-5.38', '+3.50', '+0.13', '-3.63', '+17.21']) expect(text, s).toContain(s);
  });
  it('shows the same numbers in Spanish with the decimal comma, and the sentence in Spanish', () => {
    setLang('es');
    const html = render(ready(doc));
    const text = textOf(html);
    expect(text).toContain('Ninguno de los tres');
    for (const s of ['13,67', '12,78', '-0,72', '-5,38', '+3,50', '+0,13', '-3,63']) expect(text, s).toContain(s);
    expect(text).not.toContain('None of the three');
  });
  it('the error table has one row for B-lin and one per judged method, each cell the document\'s, with a label on every cell for the phone', () => {
    const html = render(ready(doc));
    const table = block(html, 'data-ga-table="errors"');
    const ids = [...table.matchAll(/data-ga-row="([A-Za-z0-9_]+)"/g)].map((m) => m[1]);
    expect(ids).toEqual(['B_lin', 'stiff_subspace', 'multifidelity_discrepancy', 'nested_stack']);
    const cells = [...table.matchAll(/<td\b[^>]*>/g)].map((m) => m[0]);
    expect(cells.length).toBeGreaterThan(0);
    for (const c of cells) expect(c).toMatch(/data-label="[^"]+"/);
    expect(table).not.toContain('nested_stack_crusherbayes');
  });
  it('the conditions table lists each condition of the written rule per method and target with met or not met', () => {
    const html = render(ready(doc));
    const table = textOf(block(html, 'data-ga-table="conditions"'));
    expect(table).toContain('not met');
    // power's other-target clause of the first method is met in the document, and the row says so
    expect(html).toContain('data-ga-met="true"');
    expect(html).toContain('data-ga-met="false"');
    const rows = [...html.matchAll(/data-ga-condition="([a-z_]+)"/g)].map((m) => m[1]);
    expect(rows.filter((r) => r === 'diff_at_most')).toHaveLength(4);
    expect(rows.filter((r) => r === 'margin_at_least')).toHaveLength(2);
    expect(rows.filter((r) => r === 'weights_stable')).toHaveLength(2);
  });
  it('the exploratory stack stands apart: labelled not judged, with the document\'s reason, with no verdict and outside the counts', () => {
    const html = render(ready(doc));
    const ex = block(html, 'data-ga-exploratory');
    const text = textOf(ex);
    expect(text).toMatch(/not judged/i);
    expect(ex).not.toContain('data-ga-verdict-value');
    expect(text).not.toMatch(/\bkilled\b|\baccepted\b|\bretained\b/);
    const basis = doc.methods.find((m) => m.id === 'nested_stack_crusherbayes')!.verdict.basis;
    expect(ex).toContain('translate="no"');
    expect(ex).toContain('lang="en"');
    expect(text).toContain(basis.slice(0, 60));
    // the judged rows and the counts never name it
    const before = html.slice(0, html.indexOf('data-ga-exploratory'));
    expect(before).not.toContain('nested_stack_crusherbayes');
    expect(textOf(block(html, 'data-ga-verdict'))).not.toMatch(/crusherbayes/i);
  });
  it('the document\'s own English strings are quoted in blocks that are not translated, with a Spanish lead-in', () => {
    setLang('es');
    const html = render(ready(doc));
    const quotes = [...html.matchAll(/<(?:blockquote|q|p|span|div)[^>]*translate="no"[^>]*lang="en"[^>]*>/g)];
    expect(quotes.length).toBeGreaterThanOrEqual(4);
    expect(textOf(html)).toContain('El documento dice, en inglés');
  });
  it('draws one chart per target: three methods on named ticks, the zero line and the acceptance threshold, and a readout of values', () => {
    render(ready(doc));
    expect(shellCharts).toHaveLength(2);
    const first = [['-0.72', '-5.38'], ['+17.21', '+6.62']];
    for (const [k, { props }] of shellCharts.entries()) {
      const yMarks = props.yMarks as { y: number }[];
      expect(yMarks.map((m) => m.y).sort((a, b) => a - b)).toEqual([doc.protocol.rules.accept_diff_pts, 0]);
      const x = props.x as { ticks: { label: { en: string } }[]; values: number[] };
      expect(x.ticks).toHaveLength(3);
      expect(new Set(x.ticks.map((t) => t.label.en)).size).toBe(3);
      const series = props.series as { id: string; values: number[] }[];
      expect(series.map((s) => s.id)).toEqual(['diff', 'lo', 'hi']);
      expect(typeof props.height).toBe('number'); // a fixed height: a filling chart resized under its readout and lost the crosshair (G20)
      const readout = props.readout as (i: number) => string;
      for (const v of first[k]) expect(readout(0)).toContain(v);
    }
    const tph = shellCharts[0].props.series as { values: number[] }[];
    expect(tph[0].values).toEqual(['stiff_subspace', 'multifidelity_discrepancy', 'nested_stack'].map((id) => doc.methods.find((m) => m.id === id)!.targets.tph.paired.mean_diff_pts));
    const kw = shellCharts[1].props.series as { values: number[] }[];
    expect(kw[2].values).toEqual(['stiff_subspace', 'multifidelity_discrepancy', 'nested_stack'].map((id) => doc.methods.find((m) => m.id === id)!.targets.kW.paired.ci95[1]));
  });
  it('carries no internal tier name, no em dash and no arrow, in either language', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const text = textOf(render(ready(doc)));
      expect(text).not.toMatch(TIER);
      expect(text).not.toMatch(/\u2014|\u2192|\u2190/);
    }
  });
  it('a value the document lacks is an en dash and never a zero', () => {
    const d = copy() as unknown as { methods: { targets: { tph: { paired: Record<string, unknown> } } }[] };
    delete d.methods[0].targets.tph.paired.mean_diff_pts;
    delete d.methods[0].targets.tph.paired.ci95;
    const html = render(ready(d as unknown as Hp500Subspace));
    const row = block(html, 'data-ga-row="stiff_subspace"');
    expect(textOf(row)).toContain('–');
    expect(textOf(row)).not.toContain('-0.72');
  });
});

describe('the Gap A section on planted documents and absent ones', () => {
  it('adversarial: the section states the negative result plainly, shows the exploratory stack apart and shows only the readiness state without the document', () => {
    const html = render(ready(doc));
    expect(textOf(html)).toContain('None of the three');
    expect(html.indexOf('data-ga-exploratory')).toBeGreaterThan(html.indexOf('data-ga-table="conditions"'));
    // a method the document accepts: the negative sentence is not said and the accepted method is marked
    const d = copy();
    d.methods.find((m) => m.id === 'stiff_subspace')!.verdict.verdict = 'accepted';
    const accepted = render(ready(d));
    expect(textOf(accepted)).not.toContain('None of the three');
    expect(accepted).toMatch(/data-ga-method="stiff_subspace"[^>]*data-ga-verdict-value="accepted"/);
    // a verdict planted on the exploratory row is never shown
    const e = copy();
    e.methods.find((m) => m.id === 'nested_stack_crusherbayes')!.verdict.verdict = 'accepted';
    const exploratory = block(render(ready(e)), 'data-ga-exploratory');
    expect(exploratory).not.toContain('data-ga-verdict-value');
    expect(textOf(exploratory)).not.toMatch(/\baccepted\b/);
    // the document is absent: the reason of the readiness and nothing drawn
    const reason = { en: 'hp500/subspace.json is not available yet: the pipeline did not write it', es: 'hp500/subspace.json aún no está disponible: el pipeline no lo escribió' };
    const missing = render({ state: 'unavailable', reason });
    expect(missing).toContain('data-ga-state="unavailable"');
    expect(textOf(missing)).toContain(reason.en);
    for (const marker of ['data-ga-verdict', 'data-ga-table', 'data-ga-exploratory', 'data-ga-method']) expect(missing).not.toContain(marker);
    expect(shellCharts).toHaveLength(0);
    const failed = render({ state: 'error', error: 'Error: boom' });
    expect(failed).toContain('data-state="error"');
    expect(failed).not.toContain('data-ga-table');
    const loading = render({ state: 'loading' });
    expect(loading).toContain('data-state="loading"');
    expect(loading).not.toContain('data-ga-table');
  });
  it('without CrusherBayes the section says why and shows no exploratory row', () => {
    const d = copy();
    d.methods = d.methods.filter((m) => m.id !== 'nested_stack_crusherbayes');
    d.inputs.crusherbayes = null;
    d.crusherbayes = { included: false, note: { en: 'The CrusherBayes document is absent from this build.', es: 'El documento de CrusherBayes no está en esta versión.' } };
    const html = render(ready(d));
    expect(html).not.toContain('data-ga-exploratory-row');
    expect(textOf(html)).toContain('The CrusherBayes document is absent from this build.');
    setLang('es');
    expect(textOf(render(ready(d)))).toContain('El documento de CrusherBayes no está en esta versión.');
  });
  it('the layout rules exist: every class of the section has a rule, the table restacks on a phone and the charts have a sized box', () => {
    const css = readFileSync(new URL('../../workbench/workbench.css', import.meta.url), 'utf8');
    const html = render(ready(doc));
    const classes = new Set([...html.matchAll(/class="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/)).filter((c) => c.startsWith('cdem-ga')));
    expect(classes.size).toBeGreaterThan(3);
    for (const c of classes) expect(css, c).toContain(`.${c}`);
    // the tables sit in the restacking card of the App's verdict table: one block per row on a phone, nothing scrolled sideways
    expect(html).toMatch(/class="cdem-vt cdem-ga-table"/);
    expect(html).toContain('class="cdem-tablewrap"');
    expect(css).toMatch(/@media \(max-width: 899px\)\s*\{[^@]*\.cdem-vt \.cdem-tablewrap\s*\{\s*overflow-x: visible/);
    expect(css).toMatch(/\.cdem-ga-chart\s*\{/);
  });
});

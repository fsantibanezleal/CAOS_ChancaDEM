// The jaw-test section of the Benchmark (JT-011, JT-012), rendered as static markup on the committed document jaw-tests/study.json and on documents
// planted from it, in both languages. The charts' props are recorded as the real ones render; the controls are driven by calling their handlers
// during the server render, which re-renders the component with the new choice as the browser would.
import { CitationsProvider, formatNumber, useLangStore } from '@fasl-work/caos-app-shell';
import { readFileSync } from 'node:fs';
import { isValidElement, useRef, type ReactElement, type ReactNode } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { Loaded } from '../../api/artifacts';
import type { JawTestsStudy } from '../../lib/contract.types';
import { Benchmark } from '../../pages/Benchmark';
import { CITATIONS } from '../citations';
import { JawReading, JawTestsView } from './jawTests';

const shellCharts = vi.hoisted(() => [] as { kind: string; props: Record<string, unknown> }[]);
vi.mock('@fasl-work/caos-app-shell/chart', async (original) => {
  const real = await original<typeof import('@fasl-work/caos-app-shell/chart')>();
  return {
    ...real,
    UPlotChart: (props: Parameters<typeof real.UPlotChart>[0]) => {
      shellCharts.push({ kind: 'reading', props: props as unknown as Record<string, unknown> });
      return real.UPlotChart(props);
    },
  };
});
vi.mock('@fasl-work/caos-app-shell', async (original) => {
  const real = await original<typeof import('@fasl-work/caos-app-shell')>();
  return {
    ...real,
    BarChart: (props: Parameters<typeof real.BarChart>[0]) => {
      shellCharts.push({ kind: 'errors', props: props as unknown as Record<string, unknown> });
      return real.BarChart(props);
    },
  };
});

const doc = JSON.parse(readFileSync(new URL('../../../../data/derived/jaw-tests/study.json', import.meta.url), 'utf8')) as JawTestsStudy;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<JawTestsStudy> => structuredClone(doc) as Mutable<JawTestsStudy>;
const setLang = (lang: 'en' | 'es') => {
  Object.assign(useLangStore.getInitialState(), { lang });
  useLangStore.setState({ lang });
};
afterEach(() => setLang('en'));
const ready = (d: JawTestsStudy): Loaded<JawTestsStudy> => ({ state: 'ready', data: d });
const wrap = (n: ReactNode) => <CitationsProvider items={CITATIONS}>{n}</CitationsProvider>;
const render = (s: Loaded<JawTestsStudy>) => {
  shellCharts.length = 0;
  return renderToStaticMarkup(wrap(<JawTestsView study={s} />));
};
const textOf = (html: string) => html.replace(/<[^>]*>/g, ' ').replace(/&nbsp;|\u00a0|\u202f/g, ' ').replace(/&#x27;|&#39;/g, "'").replace(/\s+/g, ' ');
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
const TIER = /classical|state of the art|state-of-the-art|beyond|SOTA|BS-\d|clásic|estado del arte|más allá|\bgap\b|killed|decision|JT-\d/i;
const rowIds = (html: string) => [...html.matchAll(/data-jt-method="([a-z0-9_]+)"/g)].map((m) => m[1]);
const by = (id: string) => doc.methods.find((m) => m.id === id)!;

type Props = Record<string, unknown> & { children?: ReactNode };
function find(node: ReactNode, pred: (e: ReactElement<Props>) => boolean): ReactElement<Props>[] {
  if (Array.isArray(node)) return node.flatMap((n) => find(n, pred));
  if (!isValidElement<Props>(node)) return [];
  return [...(pred(node) ? [node] : []), ...find(node.props.children, pred)];
}
/** Renders the reading and then chooses `value` in the control `name`, as a reader would. */
function choose(name: 'test' | 'method' | 'protocol', value: string): string {
  function Harness() {
    const done = useRef(false);
    const tree = JawReading({ doc });
    if (!done.current) {
      done.current = true;
      const [select] = find(tree, (e) => e.type === 'select' && e.props['data-jt-control'] === name);
      (select.props.onChange as (e: { target: { value: string } }) => void)({ target: { value } });
    }
    return tree;
  }
  shellCharts.length = 0;
  return renderToStaticMarkup(wrap(<Harness />));
}

describe('the jaw-test section on the committed document', () => {
  it('shows the outcome clause by clause, says the operator is not accepted and never that it is, in both languages', () => {
    for (const [lang, not, yes] of [['en', /not accepted/g, /\baccept(ed|s)?\b/i], ['es', /no aceptado|no se acepta/g, /\bacept(ado|ada|a)\b/i]] as const) {
      setLang(lang);
      const html = render(ready(doc));
      expect(html).toContain('data-jt-state="ready"');
      expect(html).toContain('data-jt-outcome="not_accepted"');
      expect([...html.matchAll(/data-jt-clause="([a-z_0-9]+)"/g)].map((m) => m[1])).toEqual(doc.rule.clauses.map((c) => c.id));
      for (const c of doc.rule.clauses) expect(textOf(html)).toContain(c.statement[lang]);
      expect(textOf(html).match(not)).not.toBeNull();
      expect(textOf(html).replace(not, '')).not.toMatch(yes);
    }
  });
  it('states what the tests are from the document, cites the sources and the licence, in both languages', () => {
    const text = textOf(render(ready(doc)));
    expect(text).toContain(`${doc.tests.length + 1} `);
    expect(text).toContain(`${doc.sieves_mm.length} sieves`);
    expect(text).toContain('CC BY 4.0');
    expect(text).toContain('Bortnowski');
    expect(text).toContain('before any fit');
    setLang('es');
    expect(textOf(render(ready(doc)))).toContain('antes de cualquier ajuste');
  });
  it('the methods table has one row per method without the ablations, with the best alternatives marked and the stored predictions labelled', () => {
    const html = render(ready(doc));
    const table = block(html, 'data-jt-table="methods"');
    expect(rowIds(table)).toEqual(doc.methods.filter((m) => m.role !== 'ablation').map((m) => m.id));
    const tab = block(table, 'data-jt-method="tabpfn"');
    expect(textOf(tab)).toContain('Stored predictions, not run by this product');
    expect(textOf(tab)).toContain(by('tabpfn').name.en);
    expect(textOf(tab)).toContain(by('tabpfn').reference!);
    expect(textOf(block(table, 'data-jt-method="ridge"'))).toContain('best alternative');
    expect(textOf(block(table, 'data-jt-method="population_balance"'))).toContain('–');
    const cells = [...table.matchAll(/<td\b[^>]*>/g)].map((m) => m[0]);
    expect(cells.length).toBeGreaterThan(0);
    for (const c of cells) expect(c).toMatch(/data-label="[^"]+"/);
  });
  it('adversarial: the ablations are in a table of their own with what each removes, and the left-out test is apart and enters no comparison', () => {
    const html = render(ready(doc));
    const ab = doc.methods.filter((m) => m.role === 'ablation').map((m) => m.id);
    const table = block(html, 'data-jt-table="ablations"');
    expect(rowIds(table)).toEqual(ab);
    expect(textOf(table)).toContain('Removes');
    for (const other of ['data-jt-table="methods"', 'data-jt-table="comparison"', 'data-jt-table="left-out"']) {
      for (const id of ab) expect(block(html, other)).not.toContain(`"${id}"`);
    }
    const left = block(html, 'data-jt-left-out');
    expect(textOf(left)).toContain(doc.left_out.name);
    expect(textOf(left)).toContain('enters no comparison');
    expect(textOf(left)).toContain('–');
    for (const other of ['data-jt-table="methods"', 'data-jt-table="comparison"']) expect(block(html, other)).not.toContain(doc.left_out.name);
  });
  it('draws the error chart by method for both protocols and the reading of one test, each in a sized box, opening on the computed choice', () => {
    const html = render(ready(doc));
    const bars = shellCharts.find((c) => c.kind === 'errors')!.props as { data: { id: string; label: { en: string; es: string }; value: number; group: { id: string } }[]; legend: { label: { en: string; es: string } }[] };
    const order = doc.methods.filter((m) => m.role !== 'ablation').sort((a, b) => a.protocols.one_out.mean_error - b.protocols.one_out.mean_error);
    expect(bars.data.map((d) => d.group.id)).toEqual(order.flatMap((m) => [m.id, m.id]));
    expect(bars.data.map((d) => d.value)).toEqual(order.flatMap((m) => [m.protocols.one_out.mean_error, m.protocols.mixture_out.mean_error]));
    // A phone gives a bar's label about eleven characters: past them the two ways of holding out read the same.
    for (const d of bars.data) for (const l of ['en', 'es'] as const) expect(d.label[l].length).toBeLessThanOrEqual(11);
    expect(bars.legend.map((x) => x.label)).toEqual(['one_out', 'mixture_out'].map((id) => doc.protocols.find((x) => x.id === id)!.name));
    const plot = shellCharts.find((c) => c.kind === 'reading')!.props as { x: { values: number[]; log: boolean }; y: { range: number[] }; height: number; series: { values: number[]; mode?: string }[] };
    expect([plot.x.values, plot.x.log, plot.y.range]).toEqual([doc.sieves_mm, true, [0, 100]]);
    expect(typeof plot.height).toBe('number');
    const errors = by('feed_operator').protocols.one_out.errors;
    const i = errors.indexOf(Math.max(...errors));
    expect(plot.series.map((s) => s.values)).toEqual([doc.tests[i].passing, by('feed_operator').protocols.one_out.predictions[i]]);
    expect(plot.series[0].mode).toBe('points');
    for (const k of ['test', 'method', 'protocol']) expect(html).toContain(`data-jt-control="${k}"`);
    for (const k of ['errors', 'reading']) expect(html).toContain(`data-jt-chart="${k}"`);
  });
  it('adversarial: a chosen test, method or protocol changes the reading chart, its error line and its table of values', () => {
    const read = () => shellCharts.filter((c) => c.kind === 'reading').at(-1)!.props.series as { values: number[] }[];
    const first = doc.tests[0];
    const byTest = choose('test', first.name);
    expect(read()[0].values).toEqual(first.passing);
    expect(textOf(block(byTest, 'data-jt-test-line'))).toContain(first.name);
    const i = doc.tests.indexOf(first);
    expect(textOf(block(byTest, 'data-jt-test-line'))).toContain(formatNumber(by('feed_operator').protocols.one_out.errors[i], 'en', { decimals: 2 }));
    const def = by('feed_operator').protocols.one_out.errors;
    const worst = def.indexOf(Math.max(...def));
    const byMethod = choose('method', 'tabpfn');
    expect(read()[1].values).toEqual(by('tabpfn').protocols.one_out.predictions[worst]);
    expect(textOf(block(byMethod, 'data-jt-test-line'))).toContain(formatNumber(by('tabpfn').protocols.one_out.errors[worst], 'en', { decimals: 2 }));
    expect(textOf(block(byMethod, 'data-jt-test-line'))).toContain('Stored predictions');
    choose('protocol', 'mixture_out');
    expect(read()[1].values).toEqual(by('feed_operator').protocols.mixture_out.predictions[worst]);
  });
  it('writes Spanish with decimal commas and no internal word, em dash or arrow in either language', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const text = textOf(render(ready(doc)));
      expect(text).not.toMatch(TIER);
      expect(text).not.toMatch(/\u2014|\u2192|\u2190/);
    }
    setLang('es');
    const text = textOf(render(ready(doc)));
    expect(text).toContain(formatNumber(by('ridge').protocols.one_out.mean_error, 'es', { decimals: 2 }));
    expect(text).toContain('No aceptado'.toLowerCase());
    expect(text).not.toContain('not accepted');
  });
  it('the layout rules exist: every class of the section has a rule, the tables restack on a phone and headers follow their cells', () => {
    const css = readFileSync(new URL('../../workbench/workbench.css', import.meta.url), 'utf8');
    const html = render(ready(doc));
    const classes = new Set([...html.matchAll(/class="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/)).filter((c) => c.startsWith('cdem-jt')));
    expect(classes.size).toBeGreaterThan(3);
    for (const c of classes) expect(css, c).toContain(`.${c}`);
    expect(html).toContain('class="cdem-vt cdem-jt-table"');
    const tables = [...html.matchAll(/<table\b[\s\S]*?<\/table>/g)].map((m) => m[0]).filter((t) => t.includes('data-jt-table'));
    expect(tables.length).toBeGreaterThanOrEqual(4);
    for (const t of tables) {
      const heads = [...t.matchAll(/<th\b[^>]*scope="col"[^>]*>/g)].map((m) => m[0].includes('caos-col-text'));
      const row = /<tbody>\s*(<tr\b[\s\S]*?<\/tr>)/.exec(t)![1];
      const cells = [...row.matchAll(/<(th|td)\b[^>]*>/g)].map((m) => m[0].includes('caos-col-text'));
      expect(cells).toEqual(heads);
    }
  });
});

describe('the Benchmark page', () => {
  it('mounts the section after the three reparameterisations, under its title in both languages, with its references', () => {
    for (const [lang, title] of [['en', 'Which method predicts the product of a jaw when the feed changes'], ['es', 'Qué método predice el producto de una mandíbula cuando cambia la alimentación']] as const) {
      setLang(lang);
      const text = textOf(renderToStaticMarkup(wrap(<MemoryRouter><Benchmark /></MemoryRouter>)));
      const gap = text.indexOf(lang === 'en' ? 'Three reparameterisations of the engine' : 'Tres reparametrizaciones del motor');
      expect(gap).toBeGreaterThan(-1);
      expect(text.indexOf(title)).toBeGreaterThan(gap);
    }
    for (const id of ['bortnowski2026', 'bortnowski2026data', 'broadbent1956', 'bilgili2012', 'hollmann2025']) expect(CITATIONS.map((c) => c.id)).toContain(id);
  });
});

describe('the jaw-test section on planted documents and absent ones', () => {
  it('adversarial: an accepted outcome changes the headline, the tone and the clauses, and no sentence says the operator did not pass', () => {
    const d = copy();
    d.outcome.product.outcome = 'accepted';
    for (const k of Object.keys(d.outcome.product.clauses) as (keyof typeof d.outcome.product.clauses)[]) d.outcome.product.clauses[k] = true;
    const html = render(ready(d));
    expect(html).toContain('data-jt-outcome="accepted"');
    const verdict = block(html, 'data-jt-outcome');
    expect([...verdict.matchAll(/data-jt-met="(true|false)"/g)].map((m) => m[1])).toEqual(['true', 'true', 'true']);
    // the specific energy is judged apart: its own sentence is excluded
    const rest = html.replace(block(html, 'data-jt-energy'), '');
    expect(textOf(rest)).not.toMatch(/not accepted|not met|did not|not pass|no worse than the operator/i);
  });
  it('adversarial: one clause met alone is shown met and the others not', () => {
    const d = copy();
    d.outcome.product.clauses.interval_below_zero = true;
    const html = render(ready(d));
    expect([...html.matchAll(/data-jt-met="(true|false)"/g)].map((m) => m[1])).toEqual(['false', 'true', 'false']);
    expect(html).toContain('data-jt-outcome="not_accepted"');
  });
  it('adversarial: a changed number changes the page', () => {
    const d = copy();
    d.methods.find((m) => m.id === 'gaussian_process')!.protocols.one_out.mean_error = 7.77;
    const html = render(ready(d));
    expect(textOf(block(html, 'data-jt-table="methods"'))).toContain('7.77');
    d.tests.pop();
    for (const m of d.methods) for (const p of ['one_out', 'mixture_out'] as const) m.protocols[p].errors.pop();
    expect(textOf(render(ready(d)))).toContain(`At these ${d.tests.length} tests`);
  });
  it('adversarial: without the stored predictions the section says which method is absent and why, and keeps every other row', () => {
    const d = copy();
    d.methods = d.methods.filter((m) => m.id !== 'tabpfn');
    d.stored_predictions = { included: false, reason: { en: 'The stored predictions file is absent.', es: 'Falta el archivo de predicciones guardadas.' } };
    d.comparison.energy.mixture_out.best_alternative = 'ridge';
    const html = render(ready(d));
    const note = textOf(block(html, 'data-jt-absent'));
    expect(note).toContain('TabPFN');
    expect(note).toContain('The stored predictions file is absent.');
    expect(rowIds(block(html, 'data-jt-table="methods"'))).toEqual(d.methods.filter((m) => m.role !== 'ablation').map((m) => m.id));
    setLang('es');
    expect(textOf(render(ready(d)))).toContain('Falta el archivo de predicciones guardadas.');
  });
  it('adversarial: a document the index does not list shows the reason and no number and no chart; an unreadable one shows the error', () => {
    const reason = { en: 'jaw-tests/study.json is not available yet: the case index of this build does not declare it', es: 'jaw-tests/study.json aún no está disponible: el índice de casos de esta versión no lo declara' };
    const missing = render({ state: 'unavailable', reason });
    expect(missing).toContain('data-jt-state="unavailable"');
    expect(textOf(missing).trim()).toBe(reason.en);
    for (const marker of ['data-jt-outcome', 'data-jt-table', 'data-jt-chart', 'data-jt-method']) expect(missing).not.toContain(marker);
    expect(shellCharts).toHaveLength(0);
    setLang('es');
    expect(textOf(render({ state: 'unavailable', reason }))).toContain(reason.es);
    const failed = render({ state: 'error', error: 'Error: boom' });
    expect(failed).toContain('Error: boom');
    expect(failed).not.toContain('data-jt-table');
    expect(render({ state: 'loading' })).toContain('data-state="loading"');
  });
});

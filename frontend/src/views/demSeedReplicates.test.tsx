// The card of the replicates over seeds (DM-067, DM-068) rendered as static markup inside the history-matching section, on the planted
// document and on copies of it: each result in both languages, the card only for the study it repeats, the section unchanged when the case
// index does not list the document, the line when it cannot be read, the two charts and their overlay, and the browser check's pure rules.
import { formatNumber, useLangStore } from '@fasl-work/caos-app-shell';
import { readFileSync } from 'node:fs';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { Loaded } from '../api/artifacts';
import type { CaseIndex, DemHistoryMatch, DemSeedReplicates, Readiness } from '../lib/contract.types';
import { HistoryMatch, HistoryMatchSection } from './demHistoryMatch';
import { SeedOverlay, SeedReplicatesCard } from './demSeedReplicates';
import { seedPlot } from './demSeedReplicatesModel';
import { seedsChangeProblems, seedsLayoutProblems } from './dem.rules.mjs';
import { ViewContext } from './shared';

// The props the card hands the shell's chart, recorded as it renders: the real chart is still rendered.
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

const read = <T,>(rel: string): T => JSON.parse(readFileSync(new URL(rel, import.meta.url), 'utf8')) as T;
const doc = read<DemSeedReplicates>('../../../tests/fixtures/dem/seed-replicates-planted.json');
const history = read<DemHistoryMatch>('../../../data/derived/dem/history-match.json');
const sizeLaw = read<DemHistoryMatch>('../../../tests/fixtures/dem/history-match-size-law-planted.json');
const readiness = read<Readiness>('../../../data/derived/readiness.json');
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<DemSeedReplicates> => JSON.parse(JSON.stringify(doc)) as Mutable<DemSeedReplicates>;
const setLang = (lang: 'en' | 'es') => {
  Object.assign(useLangStore.getInitialState(), { lang });
  useLangStore.setState({ lang });
};
afterEach(() => setLang('en'));
const ready = <T,>(data: T): Loaded<T> => ({ state: 'ready', data });
const textOf = (html: string) => html.replace(/<[^>]*>/g, ' ').replace(/&nbsp;| | /g, ' ').replace(/&#x27;|&#39;/g, "'").replace(/\s+/g, ' ');
const card = (d: DemSeedReplicates, lang: 'en' | 'es' = 'en', initialFeed?: '31.5/26.5' | '16/13.2') => {
  setLang(lang);
  shellCharts.length = 0;
  return renderToStaticMarkup(<SeedReplicatesCard doc={d} initialFeed={initialFeed} />);
};
const section = (seeds?: Loaded<DemSeedReplicates>, extra: { sizeLaw?: Loaded<DemHistoryMatch>; initialStudy?: 'seven' | 'size-law' } = {}) =>
  renderToStaticMarkup(<HistoryMatchSection history={ready(history)} seeds={seeds} readiness={readiness} {...extra} />);
const INTERNAL_WORDS = /\bdecision\b|decisión|classical|state of the art|beyond|SOTA|BS-\d|clásic|estado del arte|más allá|\bcalibrated\b|\bcalibrad[oa]\b|replicate wave|\u2014|\u2192/i;
const ACCEPTED = /\baccepted\b|\bacept(ado|ada|ados|adas)\b/i;

type Result = DemSeedReplicates['verdict']['result'];
function planted(result: Result, accepted: boolean | null): Mutable<DemSeedReplicates> {
  const d = copy();
  d.verdict.result = result;
  d.verdict.accepted = accepted;
  if (result === 'pending') {
    d.verdict.pending_reason = 'the file replicates-wave-04-16-13.2.json is absent';
    d.verdict.readings = null;
    d.verdict.readings_that_differ = null;
    d.verdict.points_meeting_on_mean = null;
    d.region = null;
    d.confirmation = null;
    d.feeds = d.feeds.slice(0, 2);
  }
  if (result === 'spread_not_carrying') {
    d.verdict.points_meeting_on_mean = [];
    d.confirmation = null;
  }
  if (result === 'to_confirm') d.confirmation = null;
  if (result === 'not_confirmed') d.confirmation!.points_meeting = [];
  if (result !== 'confirmed') {
    d.calibration_check = null;
    d.step_check = null;
    d.files.step_check = null;
  } else if (accepted) d.step_check!.points_meeting = [...d.confirmation!.points_meeting]; // an accepted one keeps the condition at half the step (DM-072)
  return d;
}

describe('the card of the replicates over seeds (DM-067)', () => {
  it('shows the headline, the seeds, two charts, the held-out, spread, region and confirmation readings from the document in both languages', () => {
    for (const lang of ['en', 'es'] as const) {
      const html = card(doc, lang);
      const text = textOf(html);
      expect(text).toContain(lang === 'en' ? 'The same points with other random draws' : 'Los mismos puntos con otros sorteos aleatorios');
      expect(html).toContain('data-seeds-result="confirmed"');
      expect(shellCharts).toHaveLength(2);
      expect([...html.matchAll(/data-seeds-chart="(\w+)"/g)].map((m) => m[1])).toEqual(['throughput', 'energy']);
      expect([...html.matchAll(/<tr[^>]*data-seeds-row="(p\d)"[^>]*data-seeds-table="held"/g)].map((m) => m[1])).toEqual(['p0', 'p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7', 'p8']);
      expect([...html.matchAll(/<tr[^>]*data-seeds-row="(p\d)"[^>]*data-seeds-table="confirm"/g)].map((m) => m[1])).toEqual(['p4']);
      expect(html.match(/data-seeds-spread="/g)).toHaveLength(3);
      expect(text).toContain(formatNumber(Math.exp(doc.feeds[0].spread.throughput!.sd), lang, { digits: 3 }));
      expect(text).toContain(formatNumber(doc.region!.with_spread!.in_box, lang, { decimals: 0 }));
      expect(text).toContain(lang === 'en' ? '31.5/26.5' : '31,5/26,5');
      expect(text).not.toMatch(INTERNAL_WORDS);
      expect(text).not.toMatch(/random feed|alimentaci[oó]n(es)? aleatoria/i);
    }
  });
  it('the first held-out feed is pressed first, and the chart data are the runs with ratios of that feed, on a log axis', () => {
    const html = card(doc);
    expect(html).toContain('aria-pressed="true" data-seeds-feed="31.5/26.5"');
    expect(html).toContain('aria-pressed="false" data-seeds-feed="16/13.2"');
    const [thr, energy] = shellCharts.map((c) => c.props as { y: { log: boolean }; series: { values: number[] }[]; title: { en: string } });
    expect(thr.y.log && energy.y.log).toBe(true);
    expect(thr.series[0].values).toHaveLength(27);
    expect(thr.title.en).toContain('31.5/26.5');
    card(doc, 'en', '16/13.2');
    expect((shellCharts[0].props as { series: { values: number[] }[] }).series[0].values).toHaveLength(26);
  });
  it('the overlay marks every run with ratios inside the plot, the choked one hollow and crossed, the means and the labelled limit', () => {
    const plot = seedPlot(doc, '31.5/26.5', 'throughput')!;
    const at = (p: { x: number; y: number }) => ({ x: (p.x - plot.frame.x[0]) * 30, y: 200 - (Math.log10(p.y) - Math.log10(plot.frame.y[0])) * 50 });
    const inView = (p: { x: number; y: number }) => p.x >= plot.frame.x[0] && p.x <= plot.frame.x[1] && p.y >= plot.frame.y[0] && p.y <= plot.frame.y[1];
    const svg = renderToStaticMarkup(
      <svg>
        <SeedOverlay plot={plot} at={at} inView={inView} />
      </svg>,
    );
    expect(svg.match(/data-mark="p\d"/g)).toHaveLength(27);
    expect(svg.match(/data-entry="choked"/g)).toHaveLength(1);
    expect(svg).toMatch(/data-mark="p0" data-seed="2" data-entry="choked"[^>]*>\s*<[^>]*var\(--color-surface\)[\s\S]*?M-5 -5L5 5/);
    expect(svg.match(/data-mean="p\d"/g)).toHaveLength(9);
    expect(svg).toContain('data-limit="throughput"');
    expect(textOf(svg)).toContain(formatNumber(doc.thresholds.held_out.throughput_max, 'en', { digits: 3 }));
  });
  it('each result is said, and accepted only of an accepted document, in both languages', () => {
    const cases: [Result, boolean | null][] = [['pending', null], ['spread_not_carrying', false], ['to_confirm', null], ['confirmed', true], ['confirmed', false], ['not_confirmed', false]];
    for (const lang of ['en', 'es'] as const)
      for (const [result, accepted] of cases) {
        const html = card(planted(result, accepted), lang);
        const text = textOf(html);
        expect(html).toContain(`data-seeds-result="${result}"`);
        expect(html.includes('data-seeds-match'), `${result} ${accepted} ${lang}`).toBe(result === 'confirmed');
        expect(html.includes('data-seeds-calibration'), `${result} ${accepted} ${lang}`).toBe(result === 'confirmed');
        expect(html.includes('data-seeds-step'), `${result} ${accepted} ${lang}`).toBe(result === 'confirmed');
        expect(ACCEPTED.test(text), `${result} ${accepted} ${lang}`).toBe(accepted === true);
        expect(text).not.toMatch(INTERNAL_WORDS);
      }
  });
  it('adversarial: a pending document quotes its reason in English, shows the feeds present and writes not evaluated; no confirmation table', () => {
    const d = planted('pending', null);
    const html = card(d, 'es');
    expect(html).toContain('<q class="cdem-quote" translate="no" lang="en">the file replicates-wave-04-16-13.2.json is absent</q>');
    expect(textOf(html)).toContain('63/52');
    expect(textOf(html)).toContain('31,5/26,5');
    expect(textOf(html)).toContain('no evaluad');
    expect(html).not.toContain('data-seeds-table="confirm"');
    expect(html).not.toContain('data-seeds-feed="16/13.2"');
  });
});

describe('the card in the section (DM-067)', () => {
  const without = section(undefined, { initialStudy: 'seven' });
  it('is shown after the held-out card for the study the document repeats', () => {
    const html = section(ready(doc));
    expect(html).toContain('data-seeds-result="confirmed"');
    expect(html.indexOf('data-hm-heldout')).toBeLessThan(html.indexOf('data-seeds-result'));
  });
  it('adversarial: a document of another study is not shown, in either direction, and leaves the markup as without it', () => {
    const size = ready(sizeLaw);
    expect(section(ready(doc), { sizeLaw: size })).toBe(section(undefined, { sizeLaw: size }));
    expect(section(ready(doc), { sizeLaw: size, initialStudy: 'seven' })).toContain('data-seeds-result');
    const sl = copy();
    sl.study = 'size-law';
    expect(section(ready(sl))).toBe(without);
    expect(section(ready(sl), { sizeLaw: size })).toContain('data-seeds-result');
  });
  it('adversarial: a document the index does not list changes nothing; a listed one is loaded', () => {
    const index = (files: string[]) => ({ schema: 'chancadem.index/v1', engine_version: '0', n_cases: 0, default_case: 'A', cases: [], files }) as CaseIndex;
    const view = (files: string[]) =>
      renderToStaticMarkup(
        <ViewContext.Provider value={{ index: index(files) } as never}>
          <HistoryMatch readiness={readiness} history={ready(history)} />
        </ViewContext.Provider>,
      );
    expect(view(['dem/history-match.json'])).toBe(without);
    expect(view(['dem/history-match.json', 'dem/seed-replicates.json'])).toContain('data-seeds-loading');
  });
  it('adversarial: a document that cannot be read is said in one line with its reason, and draws no card', () => {
    const unavailable = section({ state: 'unavailable', reason: { en: 'dem/seed-replicates.json is not available yet: The replicates were not built.', es: 'dem/seed-replicates.json aún no está disponible: No se generaron.' } });
    expect(textOf(unavailable)).toContain('The replicates over seeds are not available yet: the replicates were not built.');
    expect(unavailable).toContain('data-seeds-missing');
    expect(unavailable).not.toContain('data-seeds-chart');
    const bad = section({ state: 'error', error: 'Error: dem/seed-replicates.json: HTTP 500' });
    expect(bad).toContain('role="alert"');
    expect(textOf(bad)).toContain('HTTP 500');
    setLang('es');
    expect(textOf(section({ state: 'error', error: 'Error: x' }))).toContain('Las réplicas con distintas semillas aún no están disponibles');
  });
});

describe('the browser check rules of the card (DM-067)', () => {
  const box = { left: 0, right: 1000, top: 0, bottom: 800 };
  const good = {
    card: box,
    charts: [{ id: 'throughput', box: { left: 10, right: 500, top: 10, bottom: 300 } }],
    tables: [{ id: 'held', columns: [{ name: 'Point', left: 10, right: 100 }], wrapper: { scrollWidth: 900, clientWidth: 900 } }],
  };
  it('adversarial: a chart or a column outside its card, a scrolling table and nothing measured are problems', () => {
    expect(seedsLayoutProblems(good)).toEqual([]);
    expect(seedsLayoutProblems({ ...good, charts: [{ id: 'energy', box: { left: 10, right: 1100, top: 0, bottom: 1 } }] })[0]).toContain('energy');
    expect(seedsLayoutProblems({ ...good, tables: [{ ...good.tables[0], columns: [{ name: 'Both', left: 990, right: 1080 }] }] })[0]).toContain('Both');
    expect(seedsLayoutProblems({ ...good, tables: [{ ...good.tables[0], wrapper: { scrollWidth: 1200, clientWidth: 900 } }] })[0]).toContain('scrolls sideways');
    expect(seedsLayoutProblems({ ...good, charts: [], tables: [] })).toHaveLength(2);
  });
  it('adversarial: a feed control that leaves a chart on the old feed or with the old marks is found', () => {
    const before = [{ id: 'throughput', feed: '31.5/26.5', marks: 'a' }, { id: 'energy', feed: '31.5/26.5', marks: 'b' }];
    const after = [{ id: 'throughput', feed: '16/13.2', marks: 'c' }, { id: 'energy', feed: '16/13.2', marks: 'd' }];
    expect(seedsChangeProblems(before, after, '16/13.2')).toEqual([]);
    expect(seedsChangeProblems(before, [after[0], { ...after[1], marks: 'b' }], '16/13.2')[0]).toContain('energy');
    expect(seedsChangeProblems(before, [{ ...after[0], feed: '31.5/26.5' }, after[1]], '16/13.2')[0]).toContain('throughput');
    expect(seedsChangeProblems(before, [], '16/13.2')).toHaveLength(2);
  });
});

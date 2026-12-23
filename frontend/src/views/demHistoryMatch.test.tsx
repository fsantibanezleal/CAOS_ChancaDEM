// The history-matching section of the particle-simulation view (DM-048), rendered as static markup on the committed document and on documents
// planted from it: the verdict said plainly in both languages, the region share by wave, the ratio plane with its box and limits, the
// held-out table, the states of a document that is absent or pending, and the layout rule that the browser half measures on the built page.
import { formatNumber, useLangStore } from '@fasl-work/caos-app-shell';
import { readFileSync } from 'node:fs';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { Loaded } from '../api/artifacts';
import type { DemHistoryMatch, Readiness } from '../lib/contract.types';
import { HistoryMatchSection, PlaneOverlay } from './demHistoryMatch';
import { PRODUCT_NOT_READ, ratioPlane } from './demHistoryMatchModel';
import { historyMatchLayoutProblems } from './dem.rules.mjs';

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

const doc = JSON.parse(readFileSync(new URL('../../../data/derived/dem/history-match.json', import.meta.url), 'utf8')) as DemHistoryMatch;
const readiness = JSON.parse(readFileSync(new URL('../../../data/derived/readiness.json', import.meta.url), 'utf8')) as Readiness;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (v: DemHistoryMatch): Mutable<DemHistoryMatch> => JSON.parse(JSON.stringify(v)) as Mutable<DemHistoryMatch>;
const setLang = (lang: 'en' | 'es') => {
  Object.assign(useLangStore.getInitialState(), { lang });
  useLangStore.setState({ lang });
};
afterEach(() => setLang('en'));
const ready = (d: DemHistoryMatch): Loaded<DemHistoryMatch> => ({ state: 'ready', data: d });
const render = (history: Loaded<DemHistoryMatch>, r: Readiness | null | undefined = readiness, sizeLaw?: Loaded<DemHistoryMatch>, initialStudy?: 'seven' | 'size-law') => {
  shellCharts.length = 0;
  return renderToStaticMarkup(<HistoryMatchSection history={history} sizeLaw={sizeLaw} initialStudy={initialStudy} readiness={r} />);
};
const textOf = (html: string) => html.replace(/<[^>]*>/g, ' ').replace(/&nbsp;| | /g, ' ').replace(/&#x27;|&#39;/g, "'").replace(/\s+/g, ' ');
const en = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, 'en', o);
const es = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, 'es', o);

describe('the history-matching section (DM-048)', () => {
  it('the section shows the verdict, the region share, the ratio plane and the held-out table from the committed document in both languages', () => {
    const html = render(ready(doc));
    const text = textOf(html);
    expect(html).toContain('data-hm-verdict');
    expect(text).toContain('Neither accepted nor killed');
    // what no rule reads is said beside the rules, once and in the reader's language (DM-069)
    expect(textOf(html.match(/<p[^>]*data-hm-product[^>]*>(.*?)<\/p>/)![1])).toBe(PRODUCT_NOT_READ.en);
    // the spot-checked numbers are the document's: the survivors in the box, wave 4's share under the choke screen, p2's held-out row
    const c1 = doc.verdict.clause_1;
    expect(text).toContain(en(c1.in_box!));
    expect(text).toContain(en(c1.survivors!));
    const w4 = doc.calibration_waves.find((w) => w.wave === 4)!.regions_by_rule!['2026-12-12-choke-screen'];
    expect(html).toContain('data-hm-region');
    expect(html).toContain(`data-hm-share="${en((w4.non_implausible! / w4.candidates!) * 100, { decimals: 1 })}"`);
    const rows = [...html.matchAll(/<tr[^>]*data-hm-row="(p\d+)"[^>]*>(.*?)<\/tr>/g)];
    expect(rows.map((m) => m[1])).toEqual(['p0', 'p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7', 'p8']);
    const p2 = textOf(rows.find((m) => m[1] === 'p2')![2]);
    const raw = doc.held_out_waves.map((w) => w.runs.find((r) => r.id === 'p2')!);
    expect(p2).toContain(en(raw[0].ratios!.throughput, { digits: 3 }));
    expect(p2).toContain(en(raw[1].ratios!.energy, { digits: 3 }));
    // two shell charts: the region share (lines, linear axes) and the ratio plane (points, logarithmic axes)
    expect(shellCharts).toHaveLength(2);
    const [region, plane] = shellCharts.map((c) => c.props as { x: { log?: boolean; values: number[] }; y: { log?: boolean }; series: { values: (number | null)[]; mode?: string }[]; readout?: unknown; zoomOff?: unknown });
    expect(region.series).toHaveLength(3);
    expect(region.x.values).toEqual(doc.calibration_waves.map((w) => w.wave));
    expect(plane.x.log).toBe(true);
    expect(plane.y.log).toBe(true);
    expect(plane.series).toHaveLength(1);
    expect(plane.series[0].mode).toBe('points');
    expect(typeof plane.readout).toBe('function');
    expect(plane.zoomOff).toBeTruthy();
    // the box, the held-out limits and the key (a mark of its own per group and per entry)
    expect(html).toMatch(/data-key-id="calibration-choked"/);
    expect(html).toMatch(/data-key-id="31\.5\/26\.5-complete"/);
    expect(html).toContain('data-key-id="box"');
    // what the plane draws over its chart (the shell measures the plot in the browser: the overlay is rendered here on a scale of its own)
    const model = ratioPlane(doc);
    const overlay = renderToStaticMarkup(
      <svg>
        <PlaneOverlay plane={model} at={(q) => ({ x: Math.log10(q.x) * 100, y: -Math.log10(q.y) * 100 })} inView={() => true} />
      </svg>,
    );
    expect(overlay).toContain('data-hm-box');
    expect(overlay).toContain('data-hm-limit="throughput"');
    expect(overlay).toContain('data-hm-limit="energy"');
    expect([...overlay.matchAll(/data-mark="/g)]).toHaveLength(model.points.length);
    expect(overlay).toMatch(/data-mark="w01-p1" data-group="calibration" data-entry="choked"/);
    expect(overlay).toMatch(/data-mark="p0" data-group="31\.5\/26\.5" data-entry="choked" data-meets="false"/);

    setLang('es');
    const sp = render(ready(doc));
    const spText = textOf(sp);
    expect(spText).toContain('Ni aceptado ni descartado');
    expect(spText).toContain(PRODUCT_NOT_READ.es);
    expect(spText).toContain(es(c1.in_box!));
    expect(sp).toContain(`data-hm-share="${es((w4.non_implausible! / w4.candidates!) * 100, { decimals: 1 })}"`);
    expect(spText).not.toMatch(/Neither accepted/);
    for (const t of [text, spText]) {
      expect(t).not.toMatch(/\bcalibrated\b|\bcalibrado\b|\bcalibrada\b/i);
      expect(t).not.toMatch(/classical|state of the art|beyond|SOTA|BS-\d|clásic|estado del arte|más allá/i);
    }
  });

  it('adversarial: a missing document shows the readiness state and nothing else, a pending document names its files, a choked held-out run is never shown as meeting', () => {
    // the document is absent from the build: the reason of the loader and the readiness note, nothing drawn
    const missing = JSON.parse(JSON.stringify(readiness)) as Mutable<Readiness>;
    const row = missing.contracts.find((c) => c.id === 'dem-history-match')!;
    row.state = 'missing';
    row.reason = { en: 'The history-matching document was not built in this build.', es: 'El documento del emparejamiento histórico no se generó en esta versión.' };
    const unavailable = render({ state: 'unavailable', reason: { en: 'dem/history-match.json is not available yet: the pipeline did not write it', es: 'dem/history-match.json aún no está disponible: el pipeline no lo escribió' } }, missing);
    expect(unavailable).toContain('data-state="unavailable"');
    expect(unavailable).toContain('data-readiness="missing"');
    expect(textOf(unavailable)).toContain('The history-matching document was not built in this build.');
    for (const marker of ['data-hm-verdict', 'data-hm-region', 'data-hm-plane', 'data-hm-heldout', 'data-hm-row']) expect(unavailable).not.toContain(marker);
    expect(shellCharts).toHaveLength(0);
    setLang('es');
    expect(textOf(render({ state: 'unavailable', reason: { en: 'x', es: 'dem/history-match.json aún no está disponible: el pipeline no lo escribió' } }, missing))).toContain('El documento del emparejamiento histórico no se generó en esta versión.');
    setLang('en');
    // an error is said with its cause and draws nothing
    const broken = render({ state: 'error', error: 'Error: bad json' });
    expect(broken).toContain('data-state="unavailable"');
    expect(broken).not.toContain('data-hm-region');
    // loading says so
    expect(render({ state: 'loading' })).toContain('data-state="loading"');

    // pending: the reason is quoted verbatim in a block marked English, and no clause is shown as met
    const pending = copy(doc);
    pending.held_out_waves = [];
    pending.files.missing = ['wave-04-31.5-26.5.json', 'wave-04-16-13.2.json'];
    pending.verdict.result = 'pending';
    pending.verdict.pending_reason = 'the held-out wave files wave-04-31.5-26.5.json and wave-04-16-13.2.json are missing';
    pending.verdict.clause_2 = { met: null, reading: 'per_parameter_set', feeds: ['31.5/26.5', '16/13.2'], points_meeting: null, points_meeting_at_every_feed: null };
    pending.verdict.kills.held_out_throughput = { fired: null, limit: 2, feeds: {} };
    const p = render(ready(pending));
    expect(p).toContain('translate="no" lang="en"');
    expect(p).toContain('the held-out wave files wave-04-31.5-26.5.json and wave-04-16-13.2.json are missing');
    expect(textOf(p)).toMatch(/^.*Pending/);
    expect(p).not.toContain('data-hm-row');
    expect(p).toContain('data-state="pending"');
    // a study without its runs says nothing about their product
    expect(p).not.toContain('data-hm-product');
    expect(p).toMatch(/data-hm-clause="clause_2" data-clause-state="not evaluated"/);
    expect(textOf(p)).not.toMatch(/undefined|NaN/);

    // a choked held-out run planted with meets true is shown as not meeting
    const choked = copy(doc);
    choked.held_out_waves[0].runs.find((r) => r.id === 'p0')!.meets = true;
    const html = render(ready(choked));
    const p0 = html.match(/<tr[^>]*data-hm-row="p0"[^>]*>(.*?)<\/tr>/)![1];
    expect(p0).toContain('data-met="false"');
    expect(p0).not.toContain('data-met="true"');
    // a run without ratios is a dash and its status, never zero
    const none = copy(doc);
    const r = none.held_out_waves[0].runs[1];
    r.ratios = null;
    r.meets = null;
    r.entry = null;
    r.status = 'worker_error';
    const nHtml = render(ready(none));
    const p1 = nHtml.match(/<tr[^>]*data-hm-row="p1"[^>]*>(.*?)<\/tr>/)![1];
    expect(p1).toContain('data-met="none"');
    expect(textOf(p1)).toContain('–');
    expect(textOf(p1)).toMatch(/worker error|worker_error/);
  });

  it('adversarial: the history-matching layout rule finds a column or a chart outside its card and a table that scrolls sideways', () => {
    const card = { left: 100, right: 1100, top: 0, bottom: 600 };
    const good = {
      card,
      columns: [
        { name: 'Point', left: 110, right: 200 },
        { name: 'Condition', left: 900, right: 1090 },
      ],
      wrapper: { scrollWidth: 980, clientWidth: 980 },
      charts: [
        { id: 'region share', card, box: { left: 110, right: 1090, top: 10, bottom: 300 } },
        { id: 'ratio plane', card, box: { left: 110, right: 1090, top: 320, bottom: 590 } },
      ],
      stacked: false,
    };
    expect(historyMatchLayoutProblems(good)).toEqual([]);
    const out = historyMatchLayoutProblems({ ...good, columns: [...good.columns, { name: 'Throughput ratio, 16/13.2 mm', left: 1050, right: 1230 }] });
    expect(out).toHaveLength(1);
    expect(out[0]).toContain('Throughput ratio, 16/13.2 mm');
    expect(out[0]).toContain('outside its card');
    const wide = historyMatchLayoutProblems({ ...good, charts: [good.charts[0], { ...good.charts[1], box: { left: 110, right: 1180, top: 320, bottom: 590 } }] });
    expect(wide).toHaveLength(1);
    expect(wide[0]).toContain('ratio plane');
    const scroll = historyMatchLayoutProblems({ ...good, wrapper: { scrollWidth: 1400, clientWidth: 980 } });
    expect(scroll).toHaveLength(1);
    expect(scroll[0]).toContain('scrolls sideways');
    const phone = historyMatchLayoutProblems({ ...good, wrapper: { scrollWidth: 1400, clientWidth: 380 }, stacked: true });
    expect(phone[0]).toContain('restacked');
    // nothing measured is a problem of its own: a table with no column and a page with no chart
    expect(historyMatchLayoutProblems({ ...good, columns: [], charts: [] })).toHaveLength(2);
  });
});

// ---------------------------------------------------------------------------------------------------------------------------------
// The size-law study beside the seven-parameter one (DM-058).
// ---------------------------------------------------------------------------------------------------------------------------------

const sizeLawDoc = JSON.parse(readFileSync(new URL('../../../tests/fixtures/dem/history-match-size-law-planted.json', import.meta.url), 'utf8')) as DemHistoryMatch;
const INTERNAL_WORDS = /\bdecision\b|decisión|classical|state of the art|beyond|SOTA|BS-\d|clásic|estado del arte|más allá|\bcalibrated\b|\bcalibrado\b|\bcalibrada\b/i;
const rowsOf = (html: string) => [...html.matchAll(/<tr[^>]*data-hm-row="(p\d+)"[^>]*>(.*?)<\/tr>/g)];

describe('the size-law study in the section (DM-058)', () => {
  it('with both documents the control offers the two studies by name, the size-law study first and marked, and the size-law readings are shown in both languages', () => {
    const html = render(ready(doc), readiness, ready(sizeLawDoc));
    const text = textOf(html);
    // the control: a labelled group of two native buttons, the current one pressed
    const group = html.match(/<div[^>]*data-hm-study[^>]*>(.*?)<\/div>/)![0];
    expect(group).toContain('role="group"');
    expect(group).toMatch(/aria-label="[^"]+"/);
    const buttons = [...group.matchAll(/<button([^>]*)>(.*?)<\/button>/g)];
    expect(buttons).toHaveLength(2);
    expect(buttons.every((b) => b[1].includes('type="button"'))).toBe(true);
    expect(buttons.map((b) => /data-study="([^"]+)"/.exec(b[1])![1])).toEqual(['size-law', 'seven']);
    expect(buttons[0][1]).toContain('aria-pressed="true"');
    expect(buttons[1][1]).toContain('aria-pressed="false"');
    expect(textOf(buttons[0][2])).toBe(`Seven parameters and the size-law exponent (crushdem ${sizeLawDoc.crushdem})`);
    expect(textOf(buttons[1][2])).toBe(`Seven open parameters (crushdem ${doc.crushdem})`);
    // the size-law study: its headline, kill 4, the edge reading, the exponent column, the scope sentence
    expect(html).toContain('data-hm-result="at_edge"');
    expect(text).toContain('At the edge of the physical range');
    expect(text).toContain('not an acceptance');
    expect(html).toMatch(/data-hm-clause="size_law_not_carrying" data-clause-state="not fired"/);
    expect(text).toContain('Kill 4: no single parameter set meets the held-out condition at both feeds, so the size law within its physical range does not carry the gap');
    expect(text).toContain('Kill rules: four');
    const edge = html.match(/<li[^>]*data-hm-edge[^>]*>(.*?)<\/li>/)!;
    expect(edge[0]).toContain('data-edge-state="at edge"');
    const e = sizeLawDoc.verdict.edge!;
    for (const p of e.points!) expect(textOf(edge[1])).toContain(`${p.id} ${en(p.size_exponent, { decimals: 3 })}`);
    expect(textOf(edge[1])).toContain(en(e.threshold, { decimals: 3 }));
    expect(text).toContain('the eighth');
    const rows = rowsOf(html);
    expect(rows).toHaveLength(new Set(sizeLawDoc.held_out_waves.flatMap((w) => w.runs.map((r) => r.id))).size);
    for (const m of rows) {
      const raw = sizeLawDoc.held_out_waves.flatMap((w) => w.runs).find((r) => r.id === m[1])!;
      expect(m[2]).toContain(`data-hm-size-exponent="${en(raw.values.size_exponent!, { decimals: 3 })}"`);
    }
    expect(html).toContain('<th>Size exponent</th>');
    // the plane and the region share are the size-law document's (the calibration run counts of its document)
    expect(shellCharts).toHaveLength(2);
    expect(text).toContain(`${en(sizeLawDoc.calibration_waves.flatMap((w) => w.runs).filter((r) => r.ratios !== null).length, { decimals: 0 })} of ${en(sizeLawDoc.calibration_waves.flatMap((w) => w.runs).length, { decimals: 0 })} calibration runs`);

    setLang('es');
    const sp = textOf(render(ready(doc), readiness, ready(sizeLawDoc)));
    expect(sp).toContain('En el borde del rango físico');
    expect(sp).toContain('no es una aceptación');
    expect(sp).toContain('Descarte 4');
    expect(sp).toContain('Reglas de descarte: cuatro');
    expect(sp).toContain(`Siete parámetros y el exponente de la ley de tamaño (crushdem ${sizeLawDoc.crushdem})`);
    expect(sp).toContain('Exponente de tamaño');
    expect(sp).not.toMatch(/Neither|At the edge/);
    for (const t of [text, sp]) expect(t).not.toMatch(INTERNAL_WORDS);
  });

  it('switching to the seven-parameter study replaces the verdict, the table and the plane with its document and drops the size-law readings', () => {
    const html = render(ready(doc), readiness, ready(sizeLawDoc), 'seven');
    const text = textOf(html);
    expect(html).toContain('data-hm-result="neither"');
    expect(text).toContain('Neither accepted nor killed');
    expect(html).not.toContain('data-hm-edge');
    expect(html).not.toContain('size_law_not_carrying');
    expect(html).not.toContain('data-hm-size-exponent');
    expect(text).toContain('Kill rules: three');
    expect(html).toMatch(/aria-pressed="true" data-study="seven"/);
    expect(html).toMatch(/aria-pressed="false" data-study="size-law"/);
    expect(rowsOf(html).map((m) => m[1])).toEqual(['p0', 'p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7', 'p8']);
  });

  it('adversarial: without the size-law document the section is as before, with no control and no size-law reading, and an absent one is not announced', () => {
    for (const sizeLaw of [undefined]) {
      const html = render(ready(doc), readiness, sizeLaw);
      expect(html).not.toContain('data-hm-study');
      expect(html).not.toContain('data-hm-edge');
      expect(html).not.toContain('data-hm-size-exponent');
      expect(html).not.toContain('data-hm-size-law-missing');
      expect(textOf(html)).toContain('Neither accepted nor killed');
    }
    // the same markup as the section without the prop at all
    shellCharts.length = 0;
    const plain = renderToStaticMarkup(<HistoryMatchSection history={ready(doc)} readiness={readiness} />);
    expect(render(ready(doc), readiness, undefined)).toBe(plain);
  });

  it('adversarial: a size-law fetch that fails says the study is not available and keeps the seven-parameter one; with the seven absent the size-law study stands alone', () => {
    const failed = render(ready(doc), readiness, { state: 'error', error: 'Error: bad json' });
    expect(failed).toContain('data-hm-size-law-missing');
    expect(textOf(failed)).toMatch(/size-law study is not available yet/);
    expect(failed).not.toContain('data-hm-study=');
    expect(textOf(failed)).toContain('Neither accepted nor killed');
    const gone = render(ready(doc), readiness, { state: 'unavailable', reason: { en: 'dem/history-match-size-law.json is not available yet: the pipeline did not write it', es: 'dem/history-match-size-law.json aún no está disponible: el pipeline no lo escribió' } });
    expect(gone).toContain('data-hm-size-law-missing');
    expect(gone).toContain('data-hm-result="neither"');
    setLang('es');
    expect(textOf(render(ready(doc), readiness, { state: 'error', error: 'Error: x' }))).toMatch(/estudio de la ley de tamaño aún no está disponible/);
    setLang('en');
    // the seven-parameter document absent, the size-law one present: that study alone, no control
    const alone = render({ state: 'unavailable', reason: { en: 'x', es: 'x' } }, readiness, ready(sizeLawDoc));
    expect(alone).not.toContain('data-hm-study=');
    expect(alone).toContain('data-hm-result="at_edge"');
    expect(alone).toContain('data-hm-edge');
    expect(alone).not.toContain('data-hm-state="unavailable"');
    // while the size-law document loads, the section says it is loading
    expect(render(ready(doc), readiness, { state: 'loading' })).toContain('data-hm-state="loading"');
  });

  it('adversarial: a pending size-law document quotes its reason and shows the edge reading as not evaluated; a killed one names kill 4; an accepted one is not at the edge', () => {
    const pending = copy(sizeLawDoc);
    pending.held_out_waves = [];
    pending.verdict.result = 'pending';
    pending.verdict.pending_reason = 'the held-out wave files are missing';
    pending.verdict.clause_2 = { met: null, reading: 'per_parameter_set', feeds: ['31.5/26.5', '16/13.2'], points_meeting: null, points_meeting_at_every_feed: null };
    pending.verdict.kills.size_law_not_carrying = { fired: null, points_meeting_at_every_feed: null };
    pending.verdict.edge!.points = null;
    pending.verdict.edge!.at_edge = null;
    const p = render({ state: 'unavailable', reason: { en: 'x', es: 'x' } }, readiness, ready(pending));
    expect(p).toContain('the held-out wave files are missing');
    expect(p).toContain('translate="no" lang="en"');
    expect(p).toMatch(/data-hm-edge[^>]*data-edge-state="not evaluated"/);
    expect(p).toMatch(/data-hm-clause="size_law_not_carrying" data-clause-state="not evaluated"/);
    expect(textOf(p)).not.toMatch(/undefined|NaN/);
    // a killed document: the headline names kill 4
    const killed = copy(sizeLawDoc);
    killed.verdict.result = 'killed';
    killed.verdict.clause_2 = { ...killed.verdict.clause_2, met: false, points_meeting_at_every_feed: [] };
    killed.verdict.kills.size_law_not_carrying = { fired: true, points_meeting_at_every_feed: [] };
    killed.verdict.edge!.points = [];
    killed.verdict.edge!.at_edge = null;
    const k = render({ state: 'unavailable', reason: { en: 'x', es: 'x' } }, readiness, ready(killed));
    expect(textOf(k)).toMatch(/Killed: a kill rule fired \(Kill 4\)/);
    expect(k).toMatch(/data-hm-clause="size_law_not_carrying" data-clause-state="fired"/);
    // accepted with the exponent below the threshold: not at the edge, not worded as the edge
    const acc = copy(sizeLawDoc);
    acc.verdict.result = 'accepted';
    acc.verdict.edge!.at_edge = false;
    acc.verdict.edge!.points = [{ id: 'p1', size_exponent: 2.1 }];
    const a = render({ state: 'unavailable', reason: { en: 'x', es: 'x' } }, readiness, ready(acc));
    expect(a).toMatch(/data-hm-edge[^>]*data-edge-state="not at edge"/);
    expect(textOf(a)).not.toContain('At the edge of the physical range');
  });

  it('adversarial: a region empty before the last calibration wave is said in the region-share card, from the document, and a full region says nothing', () => {
    const empty = copy(sizeLawDoc);
    const w = empty.calibration_waves[1];
    w.regions_by_rule![empty.primary_rule].share = 0;
    const html = render({ state: 'unavailable', reason: { en: 'x', es: 'x' } }, readiness, ready(empty));
    const card = html.match(/<p[^>]*data-hm-empty-note[^>]*>(.*?)<\/p>/)!;
    expect(textOf(card[1])).toContain(`wave ${w.wave}`);
    expect(textOf(card[1])).toMatch(/rule that admits stopped runs, screened for chokes, as written before the run/);
    expect(render({ state: 'unavailable', reason: { en: 'x', es: 'x' } }, readiness, ready(sizeLawDoc))).not.toContain('data-hm-empty-note');
    expect(render(ready(doc))).not.toContain('data-hm-empty-note');
    setLang('es');
    expect(textOf(render({ state: 'unavailable', reason: { en: 'x', es: 'x' } }, readiness, ready(empty)))).toMatch(/filtrada por atascos/);
  });

  it('adversarial: the layout rule finds the study control wider than the section, and the exponent column outside its card', () => {
    const card = { left: 100, right: 1100, top: 0, bottom: 600 };
    const base = {
      card,
      columns: [
        { name: 'Point', left: 110, right: 200 },
        { name: 'Size exponent', left: 200, right: 280 },
        { name: 'Both feeds', left: 900, right: 1090 },
      ],
      wrapper: { scrollWidth: 980, clientWidth: 980 },
      charts: [{ id: 'region share', card, box: { left: 110, right: 1090, top: 10, bottom: 300 } }],
      stacked: false,
      control: { box: { left: 110, right: 700, top: 0, bottom: 40 }, section: { left: 100, right: 1100, top: 0, bottom: 2000 } },
    };
    expect(historyMatchLayoutProblems(base)).toEqual([]);
    expect(historyMatchLayoutProblems({ ...base, control: null })).toEqual([]);
    const wide = historyMatchLayoutProblems({ ...base, control: { ...base.control, box: { left: 110, right: 1180, top: 0, bottom: 40 } } });
    expect(wide).toHaveLength(1);
    expect(wide[0]).toContain('study control');
    expect(wide[0]).toContain('outside the section');
    const col = historyMatchLayoutProblems({ ...base, columns: [...base.columns, { name: 'Size exponent', left: 1050, right: 1200 }] });
    expect(col).toHaveLength(1);
    expect(col[0]).toContain('Size exponent');
    // on a phone the control wraps inside the section and nothing scrolls
    const phone = historyMatchLayoutProblems({ ...base, stacked: true, control: { box: { left: 12, right: 380, top: 0, bottom: 90 }, section: { left: 8, right: 392, top: 0, bottom: 2000 } } });
    expect(phone).toEqual([]);
  });
});

// ---------------------------------------------------------------------------------------------------------------------------------
// The released size-law document itself: the planted study above covers every result; this one covers what the app shows (#187).
// ---------------------------------------------------------------------------------------------------------------------------------

describe('the released size-law document in the section (DM-058)', () => {
  const released = JSON.parse(readFileSync(new URL('../../../data/derived/dem/history-match-size-law.json', import.meta.url), 'utf8')) as DemHistoryMatch;

  it('the section states its result, its clauses, its four kill rules and every held-out point in both languages, with no missing value and no internal word', () => {
    const v = released.verdict;
    const state = (fired: boolean | null) => (fired === null ? 'not evaluated' : fired ? 'fired' : 'not fired');
    const met = released.held_out_waves.map((w) => w.runs.filter((r) => r.meets).map((r) => r.id));
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = render(ready(doc), readiness, ready(released));
      const text = textOf(html);
      expect(html).toContain(`data-hm-result="${v.result}"`);
      expect(html).toContain(`data-hm-clause="size_law_not_carrying" data-clause-state="${state(v.kills.size_law_not_carrying!.fired)}"`);
      expect(v.clause_2.points_meeting_at_every_feed).toEqual(met[0].filter((id) => met[1].includes(id)));
      const rows = rowsOf(html);
      expect(rows.map((m) => m[1])).toEqual(released.held_out_waves[0].runs.map((r) => r.id));
      for (const m of rows) {
        expect(html).toContain(`data-hm-row="${m[1]}" data-at-every-feed="${String(met.every((ids) => ids.includes(m[1])))}"`);
      }
      expect(text).not.toMatch(/undefined|NaN|null/);
      expect(text).not.toMatch(INTERNAL_WORDS);
    }
    setLang('en');
  });
});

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
import { ratioPlane } from './demHistoryMatchModel';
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
const render = (history: Loaded<DemHistoryMatch>, r: Readiness | null | undefined = readiness) => {
  shellCharts.length = 0;
  return renderToStaticMarkup(<HistoryMatchSection history={history} readiness={r} />);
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
    expect(textOf(p1)).toContain('—');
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

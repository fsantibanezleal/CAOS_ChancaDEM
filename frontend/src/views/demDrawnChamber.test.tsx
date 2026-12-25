// The section "The chamber the paper draws" (requirement DM-082): its model over the document of the provider tree and over copies of it changed one fact at a
// time, so no sentence can hold a result the document does not; and its card as static markup in both languages, with the line when it cannot be read.
import { formatNumber, useLangStore } from '@fasl-work/caos-app-shell';
import { readFileSync } from 'node:fs';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it } from 'vitest';
import type { Loaded } from '../api/artifacts';
import type { CaseIndex, DemDrawnChamber } from '../lib/contract.types';
import { DrawnChamber, DrawnChamberCard, DrawnChamberSection, DrawnOverlay } from './demDrawnChamber';
import { chamberSentence, drawnEnergy, drawnHeadline, drawnMarks, drawnPlot, energyVerdict, feedReading, fitRows, kindName, rulesSentence, runEnd, runModel, sectionPlot, shownFits } from './demDrawnChamberModel';
import { ViewContext } from './shared';

const doc = JSON.parse(readFileSync(new URL('../../../docs/contracts/fixtures/data/derived/dem/drawn-chamber.json', import.meta.url), 'utf8')) as DemDrawnChamber;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const change = (edit: (d: Mutable<DemDrawnChamber>) => void): DemDrawnChamber => {
  const d = structuredClone(doc) as Mutable<DemDrawnChamber>;
  edit(d);
  return d as DemDrawnChamber;
};
const num = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, 'en', o);
const setLang = (lang: 'en' | 'es') => {
  Object.assign(useLangStore.getInitialState(), { lang });
  useLangStore.setState({ lang });
};
afterEach(() => setLang('en'));
const textOf = (html: string) => html.replace(/<[^>]*>/g, ' ').replace(/&nbsp;| | /g, ' ').replace(/&#x27;|&#39;/g, "'").replace(/\s+/g, ' ');
const card = (d: DemDrawnChamber, lang: 'en' | 'es' = 'en') => {
  setLang(lang);
  return renderToStaticMarkup(<DrawnChamberCard doc={d} />);
};
const INTERNAL_WORDS = /\bdecision\b|decisión|classical|state of the art|beyond|SOTA|BS-\d|clásic|estado del arte|más allá|unit [A-Z]{2}\b|—|→|undefined|NaN/i;
/** Three feeds of a fitted friction, each inside, too slow, too powerful, choked or not run. */
type Kind = 'inside' | 'slow' | 'powerful' | 'choked' | 'none';
const feeds = (kinds: [Kind, Kind, Kind]) =>
  (['63/52', '31.5/26.5', '16/13.2'] as const).map((feed_class, i) => {
    const k = kinds[i];
    const r = { inside: [1, 1], slow: [0.5, 1], powerful: [1, 1.6] }[k as 'inside'] as [number, number] | undefined;
    return { feed_class, runs: k === 'none' ? 0 : 3, counted: r ? 3 : 0, ratios: r ? { throughput: r[0], net_power: r[1], energy: r[1] / r[0] } : null, p80_mm: r ? 7 : null, largest_gap_points: r ? 3 : null, inside: r ? k === 'inside' : null };
  });
const fitted = (middle: [Kind, Kind, Kind], coarse: [Kind, Kind, Kind], results: ['inside' | 'outside' | 'pending', 'inside' | 'outside' | 'pending']) =>
  change((d) => {
    d.fitted = [
      { set: 'friction_from_middle_feed', friction: 0.32, result: results[0], feeds: feeds(middle) },
      { set: 'corrected', friction: 0.6, result: results[1], feeds: feeds(coarse) },
    ];
  });

describe('the words of the section', () => {
  it('the headline says that no friction does it, and what each fitted one does at every feed', () => {
    const h = drawnHeadline(fitted(['choked', 'inside', 'powerful'], ['slow', 'inside', 'powerful'], ['outside', 'outside']), num);
    expect(h.en).toContain('no single friction between rock and plate');
    expect(h.en).toContain('Fitted on the 31.5/26.5 mm feed (0.32): 63/52 mm all 3 runs stopped with rock in the chamber, 31.5/26.5 mm inside and 16/13.2 mm outside: the net power is too high.');
    expect(h.en).toContain('Fitted on the 63/52 mm feed (0.60): 63/52 mm outside: the throughput falls short');
    expect(h.es).toContain('ningún roce único entre roca y placa');
    expect(h.es).toContain('la potencia neta es demasiado alta');
  });
  it('adversarial: a friction that brings the three feeds inside is said to, and one whose runs are not complete has no result', () => {
    const met = drawnHeadline(fitted(['choked', 'inside', 'powerful'], ['inside', 'inside', 'inside'], ['outside', 'inside']), num);
    expect(met.en).toMatch(/^In the drawn chamber a friction of 0\.60 between rock and plate brings/);
    expect(met.en).not.toContain('no single friction');
    const open = drawnHeadline(fitted(['choked', 'inside', 'powerful'], ['inside', 'inside', 'none'], ['outside', 'pending']), num);
    expect(open.en).toMatch(/^The runs in the drawn chamber are not complete/);
    expect(open.en).toContain('16/13.2 mm not run yet');
    expect(open.es).toMatch(/^Las corridas en la cámara dibujada no están completas/);
  });
  it('adversarial: a feed is read against the box of the document, by both quantities, and one run is not three', () => {
    const f = feeds(['inside', 'inside', 'inside'])[0];
    expect(feedReading({ ...f, inside: false, ratios: { throughput: 1.5, net_power: 0.4, energy: 0.27 } }, doc, num).en).toBe('outside: the throughput is too high and the net power falls short');
    expect(feedReading({ ...f, runs: 1, counted: 0, inside: null, ratios: null }, doc, num).en).toBe('its only run stopped with rock in the chamber');
  });
  it('adversarial: the angles, the frictions and the counts are the document’s', () => {
    const c = chamberSentence(change((d) => { d.chamber.open_deg = 41.5; d.chamber.resting[0].holding_friction = 0.77; d.runs.find((r) => r.set === 'paper_friction')!.friction = 0.25; }), num);
    for (const s of ['41.5 degrees', 'a friction of 0.77', 'simulation uses 0.25']) expect(c.en).toContain(s);
    const counted = doc.runs.filter((r) => r.entry !== null).length;
    expect(rulesSentence(doc, num).en).toContain(`${counted} of the ${doc.runs.length} runs count`);
    expect(rulesSentence(change((d) => { d.runs[0].entry = d.runs[0].entry === null ? 'complete' : null; }), num).en).not.toContain(`${counted} of the`);
  });
});

describe('the charts', () => {
  it('a mark is a run that counts, at its own ratio, in the lane of its kind and the place of its feed', () => {
    const plot = drawnPlot(doc, 'net_power');
    expect(plot.marks).toHaveLength(drawnMarks(doc, 'net_power').length);
    for (const m of plot.marks) {
      expect(m.run.entry).not.toBeNull();
      expect(m.ratio).toBe(m.run.ratios!.net_power);
      expect(Math.abs(m.x - doc.measured.findIndex((x) => x.feed_class === m.feed))).toBeLessThan(0.5);
      expect(m.ratio).toBeGreaterThan(plot.frame.y[0]);
      expect(m.ratio).toBeLessThan(plot.frame.y[1]);
    }
    expect(new Set(plot.marks.map((m) => m.x)).size).toBe(plot.marks.length);
    expect(plot.frame.y[0]).toBeLessThan(doc.rules.box.net_power[0]);
  });
  it('adversarial: a choked run has no mark, and neither have the smooth plates, the other contacts of the paper’s model and the runs before the correction', () => {
    const kinds = (d: DemDrawnChamber) => drawnMarks(d, 'throughput').length;
    const k = doc.runs.findIndex((r) => r.set === 'friction_from_middle_feed' && r.entry !== null && Math.abs(r.friction - 0.32) < 1e-9);
    expect(kinds(change((d) => { d.runs[k].entry = null; d.runs[k].ratios = null; }))).toBe(kinds(doc) - 1);
    const drawn = drawnMarks(doc, 'throughput').map((m) => m.run);
    expect(drawn.some((r) => r.plates === 'smooth' || r.set === 'friction_from_coarse_feed' || r.breakage === 'force_threshold_set' && r.set !== 'published_model')).toBe(false);
  });
  it('the overlay draws the box where the document puts it', () => {
    const plot = drawnPlot(doc, 'throughput');
    const at = (p: { x: number; y: number }) => ({ x: 100 * p.x, y: -100 * Math.log(p.y) });
    const html = renderToStaticMarkup(<svg><DrawnOverlay plot={plot} at={at} /></svg>);
    expect((html.match(/data-dc-mark=/g) ?? []).length).toBe(plot.marks.length);
    expect(Number(/data-dc-box="" [^>]*height="([^"]+)"/.exec(html)![1])).toBeCloseTo(100 * Math.log(1.25 / 0.8), 6);
  });
  it('both sections stand on one scale, upside up, and only the drawn one holds rocks, each inside it', () => {
    const [flat, drawn] = [sectionPlot(doc, 'flat', num), sectionPlot(doc, 'drawn', num)];
    expect(flat.box).toEqual(drawn.box);
    expect(flat.rocks).toEqual([]);
    expect(drawn.rocks.map((r) => r.feed)).toEqual(['63/52', '31.5/26.5', '16/13.2']);
    const heights = drawn.rocks.map((r) => -r.y);
    expect(heights).toEqual([...heights].sort((a, b) => b - a));
    for (const r of drawn.rocks) expect(r.y - r.r).toBeGreaterThan(drawn.box.y);
  });
});

describe('the energies and the runs', () => {
  it('adversarial: a feed whose runs do not count has a measured and a least energy and no simulated one', () => {
    const d = change((x) => { x.account = x.account.filter((a) => a.feed_class !== '63/52'); });
    const [coarse] = drawnEnergy(d);
    expect([coarse.net, coarse.parts, coarse.runs]).toEqual([null, null, 0]);
    expect(coarse.measured).toBeCloseTo(1533, 0);
    expect(energyVerdict(change((x) => { x.account = []; }), num).en).toContain('No run of the drawn chamber that counts has its account yet.');
  });
  it('the sentence follows the accounts and the two laws, and a claim about every size needs two feeds', () => {
    const part = { runs: 3, rolling: 100, sliding: 60, damping: 20, returned: 40, closure: 1e-9 };
    const all = change((x) => { x.account = [{ feed_class: '63/52', net: 700, breaks: 500, ...part }, { feed_class: '31.5/26.5', net: 800, breaks: 560, ...part }]; });
    expect(energyVerdict(all, num).en).toContain('spends 700 to 800 J/kg at 2 feeds, 500 to 560 of them on breaks, whatever the size of the rock');
    const one = change((x) => { x.account = [{ feed_class: '31.5/26.5', net: 800, breaks: 560, ...part }]; });
    expect(energyVerdict(one, num).en).not.toContain('whatever the size');
    const least = drawnEnergy(doc)[0];
    expect(energyVerdict(doc, num).en).toContain(`at least ${num(least.least, { digits: 3 })} J/kg from the coarse feed`);
  });
  it('adversarial: a run says how it ended and whether it counts', () => {
    const r = { ...doc.runs[0], held: 3, waiting_kg: 1.25, throw_mm: 10, plates: 'grooved', breakage: 'energy' } as const;
    expect(runEnd({ ...r, status: 'complete', entry: 'complete' }, num).en).toBe('complete');
    expect(runEnd({ ...r, status: 'stalled', entry: 'locked' }, num).en).toBe('stopped, 3 held, counts');
    expect(runEnd({ ...r, status: 'stalled', entry: null }, num).en).toBe('stopped, 3 held, 1.3 kg outside');
    expect(runEnd({ ...r, status: 'overlap_error', entry: null }, num).es).toBe('detenida en el límite de traslape');
    expect(runModel(r, num).en).toBe('energy of the ore; grooved');
    expect(runModel({ ...r, throw_mm: 5.7 }, num).es).toBe('energía de la roca; con surcos, carrera de 5.7 mm');
  });
});

describe('the card', () => {
  it.each(['en', 'es'] as const)('draws both chambers, both charts and the three tables in %s, with no internal word and no broken number', (lang) => {
    const html = card(doc, lang);
    for (const mark of ['data-dc-section="flat"', 'data-dc-section="drawn"', 'data-dc-chart="throughput"', 'data-dc-chart="net_power"', 'data-dc-table="fits"', 'data-dc-table="energy"', 'data-dc-table="runs"']) expect(html).toContain(mark);
    expect((html.match(/data-dc-fit=/g) ?? []).length).toBe(3 * shownFits(doc).length);
    expect((html.match(/data-dc-run=/g) ?? []).length).toBe(doc.runs.length);
    expect(fitRows(doc, num)).toHaveLength(3 * shownFits(doc).length);
    expect(textOf(html)).not.toMatch(INTERNAL_WORDS);
    expect(textOf(html)).toContain(kindName('middle', doc, (v, o) => formatNumber(v, lang, o))[lang]);
  });
  it('a document that is loading, absent or unreadable shows one line and no number of it', () => {
    const line = (drawn: Loaded<DemDrawnChamber>) => renderToStaticMarkup(<DrawnChamberSection drawn={drawn} readiness={null} />);
    expect(line({ state: 'loading' } as Loaded<DemDrawnChamber>)).toContain('data-dc-loading');
    const reason = { en: 'dem/drawn-chamber.json is not available yet: The runs in the drawn chamber were not built in this build.', es: 'x' };
    expect(textOf(line({ state: 'unavailable', reason } as Loaded<DemDrawnChamber>))).toContain('not available yet: the runs in the drawn chamber were not built in this build.');
    expect(line({ state: 'error', error: 'Error: broken' } as Loaded<DemDrawnChamber>)).toContain('role="alert"');
  });
  it('adversarial: nothing is shown when the case index does not list the document', () => {
    const shown = (files: string[]) => renderToStaticMarkup(<ViewContext.Provider value={{ index: { files } as unknown as CaseIndex } as never}><DrawnChamber readiness={null} /></ViewContext.Provider>);
    expect(shown([])).toBe('');
    expect(shown(['dem/drawn-chamber.json'])).toContain('data-dc-loading');
  });
});

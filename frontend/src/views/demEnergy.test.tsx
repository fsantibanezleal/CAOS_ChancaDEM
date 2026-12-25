// The card "Where the energy went" (requirement DM-078) and its model: every number is the document's account divided by the mass its run passed, the bars
// share one scale that holds the measured value, a run that passed no rock divides by nothing, and what the colors say is also in words and in a table.
import { formatNumber, useLangStore } from '@fasl-work/caos-app-shell';
import { readFileSync } from 'node:fs';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it } from 'vitest';
import type { DemRun } from '../lib/contract.types';
import { EnergyBars, EnergyCard } from './demEnergy';
import { ENERGY_CASES, ENERGY_NOTE, ENERGY_PARTS, energyBars, energyReading, energyRows, energyScale, energySentence, energySizeRows } from './demEnergyModel';
import { plain, type DemPoint } from './demModel';

const provider = new URL('../../../docs/contracts/fixtures/data/derived/', import.meta.url);
const run = JSON.parse(readFileSync(new URL('dem/jaw-lab.json', provider), 'utf8')) as DemRun;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<DemRun> => JSON.parse(JSON.stringify(run)) as Mutable<DemRun>;
const setLang = (lang: 'en' | 'es') => {
  Object.assign(useLangStore.getInitialState(), { lang });
  useLangStore.setState({ lang });
};
afterEach(() => setLang('en'));
const textOf = (html: string) => html.replace(/<!-- -->/g, '').replace(/<[^>]+>/g, ' ').replace(/&#x27;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ');

/** An account of 1000 J per kilogram over 2 kg whose parts are all different, so that no two of them can be exchanged unseen. */
const ACCOUNT = {
  given_j: 2000, returned_j: -60, gravity_j: 50, feed_j: 10, breaks_j: 1200, sliding_rock_j: 30, sliding_plates_j: 170, damping_rock_j: 40, damping_plates_j: 80,
  rolling_rock_j: 100, rolling_plates_j: 260, discharge_j: 24, held_j: 90, time_step_j: 6, balance_residual_j: 0,
  breaks_by_size: [
    { from_mm: 4, to_mm: 5.65685, events: 1, released_j: 200 },
    { from_mm: 45.2548, to_mm: 64, events: 12, released_j: 1000 },
  ],
};
const planted = (): Mutable<DemRun> => {
  const d = copy();
  Object.assign(d.points[0].simulation, { mass_passed_kg: 2, status: 'complete' });
  d.points[0].simulation.energy = structuredClone(ACCOUNT) as never;
  return d;
};
const point0 = (d: Mutable<DemRun>) => d.points[0] as DemPoint;

describe('the bars are the account of each run over the mass it passed', () => {
  it('each part is the document’s own sum, the parts add up to what came in, and the shares to one', () => {
    for (const p of run.points) {
      energyBars(run, p).forEach((b, i) => {
        const block = p[ENERGY_CASES[i]];
        const e = block.energy;
        const kg = block.mass_passed_kg;
        if (!(kg > 0)) return expect(b.parts).toBeNull();
        expect(b.total! * kg).toBeCloseTo(e.given_j + e.returned_j + e.gravity_j + e.feed_j, 3);
        expect(b.parts!.reduce((s, x) => s + x.share, 0)).toBeCloseTo(1, 9);
        expect(b.plates! * kg).toBeCloseTo(e.given_j + e.returned_j, 6);
      });
    }
  });
  it('adversarial: no two parts can change places: a planted account gives its own five numbers', () => {
    const d = planted();
    const [b] = energyBars(d as DemRun, point0(d));
    expect(b.parts!.map((p) => [p.id, p.jPerKg])).toEqual([['breaks', 600], ['friction', 100], ['damping', 60], ['rolling', 180], ['rest', 60]]);
    expect([b.total, b.plates]).toEqual([1000, 970]);
    const rows = Object.fromEntries(energyRows(d as DemRun, point0(d)).map((r) => [r.id, r.values[0]]));
    expect(rows).toEqual({ breaks: 600, friction: 100, sliding_rock: 15, sliding_plates: 85, damping: 60, damping_rock: 20, damping_plates: 40, rolling: 180, rolling_rock: 50, rolling_plates: 130, rest: 60, total: 1000, plates: 970 });
  });
  it('adversarial: a run that passed no rock is said to have passed none: no bar, no zero, no infinite number', () => {
    const d = planted();
    d.points[0].simulation.mass_passed_kg = 0;
    const p = point0(d);
    const [b] = energyBars(d as DemRun, p);
    expect([b.parts, b.total, b.plates]).toEqual([null, null, null]);
    expect(energyRows(d as DemRun, p).every((r) => r.values[0] === null)).toBe(true);
    expect(energySizeRows(p).every((r) => r.cells[0] === null)).toBe(true);
    expect(energySentence(d as DemRun, p).en).toContain('passed no rock');
    expect(energyReading(b, 'breaks')).toEqual({ en: 'Product’s case: no rock passed', es: 'Caso del producto: no pasó roca' });
    const html = renderToStaticMarkup(<EnergyCard run={d as DemRun} point={p} />);
    expect(html).toContain('cdem-energy-none');
    expect(html).not.toMatch(/NaN|Infinity/);
  });
});

describe('the scale and the breaks by size', () => {
  it('adversarial: the scale starts at zero and holds every bar and the measured value, whichever is the largest, in at most six whole steps', () => {
    const bar = (total: number | null) => [{ total }] as never;
    expect(energyScale(bar(752), 1533)).toEqual({ max: 2000, ticks: [0, 500, 1000, 1500, 2000] });
    expect(energyScale(bar(2210), 397).max).toBe(2500);
    expect(energyScale(bar(null), 600)).toEqual({ max: 600, ticks: [0, 100, 200, 300, 400, 500, 600] });
    for (let v = 3; v < 9000; v *= 1.07) {
      const s = energyScale(bar(v), v / 2);
      expect(s.max).toBeGreaterThanOrEqual(v * (1 - 1e-9));
      expect(s.ticks.length).toBeLessThanOrEqual(7);
      expect(s.max).toBeLessThan(v * 1.8);
    }
  });
  it('the classes are listed once, the coarsest first, with the rocks that broke; a class a case broke none of is empty', () => {
    const d = planted();
    d.points[0].second_case.energy.breaks_by_size = [{ from_mm: 22.6274, to_mm: 32, events: 3, released_j: 50 }] as never;
    d.points[0].third_case.energy.breaks_by_size = [];
    const rows = energySizeRows(point0(d));
    expect(rows.map((r) => r.fromMm)).toEqual([45.2548, 22.6274, 4]);
    expect(rows.map((r) => r.cells[0])).toEqual([{ jPerKg: 500, events: 12 }, null, { jPerKg: 100, events: 1 }]);
    expect(rows.map((r) => r.cells[2])).toEqual([null, null, null]);
  });
});

describe('the words', () => {
  it('the sentence gives the plates’ energy per kilogram, its ratio to the measured one and the shares, in both languages', () => {
    const d = planted();
    d.points[0].measured.specific_energy_j_kg = 1940;
    const t = energySentence(d as DemRun, point0(d), plain);
    expect(t.en).toContain('gave 970 J per kilogram passed, 0.5 times the 1940 J/kg measured');
    expect(t.en).toContain('60 percent went into breaking it, 10 into friction, 18 into the rolling resistance and 6 into the damping');
    expect(t.es).toContain('dieron 970 J por kilogramo pasado, 0.5 veces los 1940 J/kg medidos');
  });
  it('adversarial: a run that stopped is named so in the sentence, on its bar and over its column', () => {
    const d = planted();
    const s = d.points[0].simulation;
    Object.assign(s, { status: 'overlap_error', strokes: 7 });
    s.attempts = [{ ...s.attempts[s.attempts.length - 1], status: 'overlap_error', strokes: 7 }] as never;
    const p = point0(d);
    expect(energyBars(d as DemRun, p)[0].stopped).not.toBeNull();
    expect(energySentence(d as DemRun, p).en).toMatch(/per kilogram passed, up to its stop at stroke 7, /);
    const html = renderToStaticMarkup(<EnergyCard run={d as DemRun} point={p} />);
    expect(html.match(/<th>Product’s case, up to its stop at stroke 7<\/th>/g)!.length).toBe(2);
    expect(html).toMatch(/data-energy-bar="simulation" data-stopped="true"/);
  });
  it('the note says that the account covers the whole run and what it cannot say', () => {
    expect(ENERGY_NOTE.en).toContain('over the whole run');
    expect(ENERGY_NOTE.en).toContain('not where the rock does');
    expect(ENERGY_NOTE.es).toContain('en toda la corrida');
  });
});

describe('the card', () => {
  for (const lang of ['en', 'es'] as const)
    it(`every part is reached with the keyboard and read in words, and the table holds every number of the bars (${lang})`, () => {
      setLang(lang);
      const p = run.points[0];
      const html = renderToStaticMarkup(<EnergyCard run={run} point={p} />);
      const bars = energyBars(run, p, (v, o) => formatNumber(v, lang, o));
      const drawn = bars.flatMap((b) => (b.parts ?? []).filter((x) => x.jPerKg > 0));
      expect([...html.matchAll(/data-energy-part="[a-z]+"[^>]*role="img" tabindex="0" aria-label="[^"]+"/g)]).toHaveLength(drawn.length);
      expect([...html.matchAll(/data-energy-bar="/g)]).toHaveLength(3);
      const text = textOf(html);
      for (const part of ENERGY_PARTS) expect(text).toContain(part.name[lang]);
      for (const b of bars) for (const x of b.parts ?? []) expect(text).toContain(`${formatNumber(x.jPerKg, lang, { digits: 3 })} J/kg (`);
      expect(html).toContain(`data-energy-measured="${p.measured.specific_energy_j_kg}"`);
      expect(text).toContain(`${lang === 'en' ? 'measured' : 'medida'} ${formatNumber(p.measured.specific_energy_j_kg, lang, { digits: 3 })}`);
      expect(html).not.toMatch(/NaN|undefined/);
    });
  it('adversarial: each part has a color of its own and the four of the parts that have one are tokens of both themes', () => {
    const css = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
    const own = ENERGY_PARTS.filter((p) => p.color.startsWith('--cdem-energy-'));
    expect(new Set(ENERGY_PARTS.map((p) => p.color)).size).toBe(ENERGY_PARTS.length);
    expect(own).toHaveLength(4);
    for (const p of own) {
      const values = [...css.matchAll(new RegExp(`${p.color}: (#[0-9a-f]{6});`, 'g'))].map((m) => m[1]);
      expect(values, p.color).toHaveLength(2);
      expect(new Set(values).size).toBe(2);
    }
  });
  it('adversarial: the measured value past six tenths of the scale is labelled on its left, so the label stays in the card', () => {
    const d = planted();
    const side = (measured: number) => {
      d.points[0].measured.specific_energy_j_kg = measured;
      return /data-side="(left|right)"/.exec(renderToStaticMarkup(<EnergyBars run={d as DemRun} point={point0(d)} onRead={() => undefined} />))![1];
    };
    expect(side(200)).toBe('right');
    expect(side(5000)).toBe('left');
  });
});

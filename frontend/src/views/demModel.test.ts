// The model of the particle-simulation view (DM-012 to DM-015), on the provider tree's document and frames: the decoding of the replay,
// the stroke cursor, the three callouts, the series of the three sides, the sentence that says which is nearer the measurement, the
// verdict words and the run's status. Every function reads the document; a planted copy of the document moves its outputs, and a
// verdict that is not met never yields a sentence, a word or a state of agreement.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { DemRun } from '../lib/contract.types';
import {
  advance,
  basisText,
  calibrationNote,
  calibrationObservation,
  pointButtonText,
  ruleStops,
  staleBakeNote,
  stopClause,
  classCounts,
  calloutSource,
  calloutState,
  cellOf,
  comparisonSeries,
  comparisonReader,
  distributionReader,
  CHART_QUANTITIES,
  cursorOfFrame,
  cursorOfStrokeIndex,
  cursorRange,
  decodeFrames,
  DemFramesError,
  distributionOf,
  finalAttempt as finalAttemptOf,
  frameAt,
  frameLabel,
  frameLabelText,
  feedClassText,
  frameBelow,
  labMachine,
  overlapClause,
  packageMessage,
  plateAt,
  powerRange,
  QUANTITY_DECIMALS,
  storedRateText,
  SIZE_TOKENS,
  verdictSummary,
  hasPaperSimulation,
  noValueNote,
  insetBounds,
  paperSentence,
  paperSimulation,
  VERDICT_SCOPE,
  frameSpheres,
  nearer,
  nearerSentence,
  openingCursor,
  passedAt,
  plain,
  playbackAllowed,
  pointCallouts,
  relativeError,
  runStateText,
  runStatusText,
  sideValue,
  sizeClass,
  sizeClassLabels,
  SIZE_CLASSES,
  stageTransform,
  takeaway,
  verdictCounts,
  verdictRows,
  verdictState,
  verdictWord,
  VERDICT_MARK,
  windowMeanPower,
  type DemPoint,
} from './demModel';

const provider = new URL('../../../docs/contracts/fixtures/data/derived/dem/', import.meta.url);
const run = JSON.parse(readFileSync(new URL('jaw-lab.json', provider), 'utf8')) as DemRun;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<DemRun> => JSON.parse(JSON.stringify(run)) as Mutable<DemRun>;
const bytesOf = (p: DemPoint): ArrayBuffer => {
  const b = readFileSync(new URL(`${p.simulation.replay!.file.slice('dem/'.length)}`, provider));
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer;
};
const [coarse, middle, fine] = run.points;
const SIDE_NAME_FOR = { simulation: 'particle simulation', population_balance: 'population balance' } as const;
const AGREEMENT = /agree|agreement|matches|in line|coincide|concuerda|coinciden/i;
/** A point of the product's case whose run completed with a steady window: the tests of a value read it, whatever the document's states are. */
const okIndex = run.points.findIndex((p) => p.simulation.status === 'complete' && p.simulation.window !== null);
const ok = run.points[okIndex];
/** A copy of the document in which the run of point 1 of the product's case did not complete: planted, so no test rests on which run of the bake stopped. */
const stoppedDoc = (): DemRun => plantStop(copy(), 1, 'simulation') as DemRun;

describe('DM-010 on the web side: the replay file decodes to the recorded frames, little-endian, checked against the document', () => {
  for (const p of run.points) {
    it(`${p.id}: the frame counts, the sphere total and the first and last frames are those of an independent byte reader`, () => {
      const r = p.simulation.replay!;
      const buf = bytesOf(p);
      const f = decodeFrames(buf, r);
      expect(f.frames).toBe(r.frames);
      expect(f.offsets[f.frames]).toBe(r.spheres);
      expect(f.data.length).toBe(r.spheres * 4);
      const raw = Buffer.from(buf);
      const e = r.encoding;
      const lin = (u: number, [lo, hi]: readonly [number, number]) => lo + (u / 65535) * (hi - lo);
      for (const frame of [0, r.frames - 1]) {
        const [a, b] = frameSpheres(f, frame);
        expect(b - a).toBe(r.count[frame]);
        for (const s of [a, b - 1]) {
          if (b === a) continue;
          expect(f.data[s * 4]).toBeCloseTo(lin(raw.readUInt16LE(s * 8), e.x_range_mm), 3);
          expect(f.data[s * 4 + 1]).toBeCloseTo(lin(raw.readUInt16LE(s * 8 + 2), e.y_range_mm), 3);
          expect(f.data[s * 4 + 2]).toBeCloseTo(lin(raw.readUInt16LE(s * 8 + 4), e.z_range_mm), 3);
          expect(f.data[s * 4 + 3]).toBeCloseTo((raw.readUInt16LE(s * 8 + 6) / 65535) * e.radius_max_mm, 3);
        }
      }
    });
  }
  it('the first frame of the 63/52 mm point holds the spheres the document counts, and the largest frame its maximum', () => {
    const r = coarse.simulation.replay!;
    const f = decodeFrames(bytesOf(coarse), r);
    expect(frameSpheres(f, 0)[1] - frameSpheres(f, 0)[0]).toBe(r.count[0]);
    expect(Math.max(...r.count)).toBeGreaterThanOrEqual(r.count[0]);
  });
  it('adversarial: a file of another length is refused with the bytes named, before any value is read', () => {
    const r = coarse.simulation.replay!;
    const buf = bytesOf(coarse);
    expect(() => decodeFrames(buf.slice(0, buf.byteLength - 1), r)).toThrow(DemFramesError);
    expect(() => decodeFrames(buf.slice(0, buf.byteLength - 1), r)).toThrow(String(r.bytes));
    expect(() => decodeFrames(new ArrayBuffer(r.bytes + 8), r)).toThrow(DemFramesError);
  });
  it('adversarial: counts that do not add up to the file are refused', () => {
    const r = { ...fine.simulation.replay!, count: fine.simulation.replay!.count.map((c, i) => (i === 3 ? c + 1 : c)) };
    expect(() => decodeFrames(bytesOf(fine), r)).toThrow(/spheres/);
  });
  it('the decoder reads little-endian explicitly: a record whose two byte orders differ decodes as little-endian', () => {
    const r = { ...coarse.simulation.replay!, bytes: 8, frames: 1, spheres: 1, count: [1] };
    const buf = new ArrayBuffer(8);
    new Uint8Array(buf).set([0x34, 0x12, 0x00, 0x80, 0xff, 0xff, 0x00, 0x00]);
    const f = decodeFrames(buf, r);
    const e = r.encoding;
    expect(f.data[0]).toBeCloseTo(e.x_range_mm[0] + (0x1234 / 65535) * (e.x_range_mm[1] - e.x_range_mm[0]), 3);
    expect(f.data[0]).not.toBeCloseTo(e.x_range_mm[0] + (0x3412 / 65535) * (e.x_range_mm[1] - e.x_range_mm[0]), 1);
    expect(f.data[2]).toBeCloseTo(e.z_range_mm[1], 3);
    const src = readFileSync(new URL('./demModel.ts', import.meta.url), 'utf8');
    expect(src).toMatch(/getUint16\(at, true\)/);
    expect(src).not.toContain('new Uint16Array(');
  });
});

describe('DM-013: the stroke cursor and its frame', () => {
  it('the cursor runs from the first frame to the last stroke, and every frame is its own nearest frame', () => {
    for (const p of run.points) {
      const r = p.simulation.replay!;
      const [lo, hi] = cursorRange(r);
      expect(frameAt(r, lo)).toBe(0);
      expect(frameAt(r, hi)).toBe(r.frames - 1);
      expect(hi).toBe(r.last_stroke);
      for (let i = 0; i < r.frames; i += Math.max(1, Math.floor(r.frames / 40))) expect(frameAt(r, cursorOfFrame(r, i))).toBe(i);
    }
  });
  it('a frame belongs to the stroke the document gives, and a position inside a stroke (the end of the stroke before it excluded) is a frame of the stroke it falls in', () => {
    const r = coarse.simulation.replay!;
    expect(frameLabel(r, frameAt(r, 40.5)).stroke).toBe(41);
    expect(frameLabel(r, frameAt(r, 40)).stroke).toBe(40);
    expect(frameLabel(r, frameAt(r, 40.09)).stroke).toBe(41);
    expect(frameLabel(r, 0).timeS).toBe(r.t_s[0]);
  });
  it('a null, non-finite or out-of-range cursor lands on a frame of the replay', () => {
    const r = fine.simulation.replay!;
    expect(frameAt(r, null)).toBe(r.frames - 1);
    expect(frameAt(r, Number.NaN)).toBe(r.frames - 1);
    expect(frameAt(r, -10)).toBe(0);
    expect(frameAt(r, 1e6)).toBe(r.frames - 1);
  });
  it('the frame label gives the stroke and the simulated time in both languages', () => {
    const r = coarse.simulation.replay!;
    const i = frameAt(r, 37);
    expect(frameLabelText(r, i, plain, 'en')).toBe(`stroke 37, t = ${r.t_s[i].toFixed(2)} s`);
    expect(frameLabelText(r, i, plain, 'es')).toBe(`golpe 37, t = ${r.t_s[i].toFixed(2)} s`);
  });
  it('a run with a window opens at the window’s first stroke; one that stopped opens at the last stroke it holds', () => {
    for (const p of run.points) {
      const r = p.simulation.replay!;
      const [lo, hi] = cursorRange(r);
      const w = p.simulation.window;
      expect(openingCursor(p)).toBe(Math.max(lo, Math.min(hi, w ? w.first_stroke : r.last_stroke)));
    }
    const d = stoppedDoc();
    expect(openingCursor(d.points[1])).toBe(d.points[1].simulation.replay!.last_stroke);
  });
  it('playback advances at the speed asked, ends at the last stroke and says so; reduced motion allows none', () => {
    const r = coarse.simulation.replay!;
    expect(advance(r, 10, 500, 2)).toEqual({ cursor: 11, done: false });
    expect(advance(r, r.last_stroke - 0.1, 500, 2)).toEqual({ cursor: r.last_stroke, done: true });
    expect(playbackAllowed(false)).toBe(true);
    expect(playbackAllowed(true)).toBe(false);
  });
  it('choosing a stroke on a chart is a cursor at the end of that stroke, inside the replay', () => {
    const s = coarse.simulation;
    expect(cursorOfStrokeIndex(s, 36)).toBe(37);
    expect(cursorOfStrokeIndex(s, 0)).toBeCloseTo(Math.max(1, cursorRange(s.replay!)[0]), 9);
    expect(passedAt(s, 37)).toBe(s.series.passed_kg[36]);
    expect(passedAt(s, 36.4)).toBe(s.series.passed_kg[36]);
  });
});

describe('the stage: the section to scale', () => {
  const g = coarse.simulation.replay!.geometry;
  it('one scale on both axes, the section inside the box, the closed edge where the geometry puts it', () => {
    const t = stageTransform(g, 300, 500, 10);
    const lo = t.px(t.bounds.xMin, t.bounds.zMin);
    const hi = t.px(t.bounds.xMax, t.bounds.zMax);
    expect(lo.x).toBeGreaterThanOrEqual(10 - 1e-9);
    expect(hi.x).toBeLessThanOrEqual(290 + 1e-9);
    expect(hi.y).toBeGreaterThanOrEqual(10 - 1e-9);
    expect(lo.y).toBeLessThanOrEqual(490 + 1e-9);
    const a = t.px(0, 0);
    const b = t.px(100, 100);
    expect((b.x - a.x) / 100).toBeCloseTo(t.scale, 9);
    expect((a.y - b.y) / 100).toBeCloseTo(t.scale, 9);
    // 100 mm is the same length across and up
    const wide = stageTransform(g, 900, 300, 10);
    expect(wide.scale).toBeLessThan(t.scale);
  });
  it('the gap between the closed edge and the fixed plate is the closed side setting, to scale', () => {
    const t = stageTransform(g, 400, 600);
    const fixed = t.px(g.fixed_plate_x_mm, 0).x;
    const closed = t.px(g.swing_closed_bottom_mm[0], 0).x;
    expect((closed - fixed) / t.scale).toBeCloseTo(run.settings.css_mm, 6);
  });
});

describe('the mix of a frame by size class', () => {
  it('the counts add up to the frame’s spheres, and the first frame of the 63/52 mm point is all feed-sized', () => {
    const r = coarse.simulation.replay!;
    const f = decodeFrames(bytesOf(coarse), r);
    for (const i of [0, 40, r.frames - 1]) expect(classCounts(f, i, coarse.feed_mm[0]).reduce((a, c) => a + c, 0)).toBe(r.count[i]);
    const first = classCounts(f, 0, coarse.feed_mm[0]);
    expect(first.slice(0, SIZE_CLASSES - 2).every((c) => c === 0)).toBe(true);
    expect(classCounts(f, Math.floor(r.frames / 2), coarse.feed_mm[0])[0]).toBeGreaterThan(0);
  });
});

describe('the colour class of a sphere by its diameter against the feed class', () => {
  it('is monotone in the diameter, finest to feed-sized, and every class is reachable', () => {
    const low = coarse.feed_mm[0];
    let last = -1;
    const seen = new Set<number>();
    for (let d = 1; d <= 90; d += 0.5) {
      const c = sizeClass(d, low);
      expect(c).toBeGreaterThanOrEqual(last);
      last = c;
      seen.add(c);
    }
    expect(seen.size).toBe(SIZE_CLASSES);
    expect(sizeClass(low, low)).toBe(SIZE_CLASSES - 1);
    expect(sizeClass(low * 0.99, low)).toBe(SIZE_CLASSES - 2);
  });
  it('the legend names every class in millimetres from the feed class', () => {
    const labels = sizeClassLabels(coarse.feed_mm[0], plain);
    expect(labels).toHaveLength(SIZE_CLASSES);
    expect(labels[0]).toBe(`< ${plain(0.1 * coarse.feed_mm[0], { digits: 2 })}`);
    expect(labels[SIZE_CLASSES - 1].startsWith(String.fromCharCode(0x2265))).toBe(true);
  });
});

describe('verdict words, marks and states: only a verdict that is met reads as within the band', () => {
  it('maps the document’s verdicts and the resolved rule', () => {
    expect(verdictState({ verdict: 'met', resolved: true })).toBe('met');
    expect(verdictState({ verdict: 'met', resolved: null })).toBe('met');
    expect(verdictState({ verdict: 'met', resolved: false })).toBe('met-unresolved');
    expect(verdictState({ verdict: 'not met', resolved: true })).toBe('not-met');
    expect(verdictState({ verdict: 'not compared', resolved: null })).toBe('not-compared');
  });
  it('a verdict that is not met or not compared never has the state, the word or the mark of a met one', () => {
    for (const s of ['not-met', 'not-compared'] as const) {
      expect(calloutState(s)).not.toBe('normal');
      expect(VERDICT_MARK[s]).not.toBe(VERDICT_MARK.met);
      expect(verdictWord(s).en).not.toMatch(/^met/i);
      expect(verdictWord(s).en).toMatch(/not/i);
      expect(verdictWord(s).es).toMatch(/no |sin /i);
      expect(`${verdictWord(s).en} ${verdictWord(s).es}`).not.toMatch(AGREEMENT);
    }
    expect(calloutState('met-unresolved')).toBe('warning');
    expect(calloutState('met')).toBe('normal');
    expect(new Set(Object.values(VERDICT_MARK)).size).toBe(6);
  });
});

describe('DM-012: the three callouts of a point, from the document', () => {
  it('a point whose run completed: throughput, net power and product P80 of the particle simulation with the measured value, the relative error and the verdict of the document', () => {
    const [t, w, p] = pointCallouts(ok);
    expect(t.id).toBe('throughput');
    expect(t.value).toBe(ok.simulation.throughput_kg_h);
    expect(t.measured).toBe(ok.measured.throughput_kg_h.value);
    expect(t.relativeError!).toBeCloseTo(cellOf(ok, 'simulation_vs_measured', 'throughput').relative_error!, 4);
    expect(t.state).toBe(verdictState(cellOf(ok, 'simulation_vs_measured', 'throughput')));
    expect(t.unit.en).toBe('kg/h');
    expect(w.value).toBe(ok.simulation.net_power_kw);
    expect(w.state).toBe(verdictState(cellOf(ok, 'simulation_vs_measured', 'net_power')));
    expect(w.unit.en).toBe('kW');
    expect(p.value).toBe(ok.simulation.p80_mm);
    expect(p.measured).toBe(ok.measured.p80_mm);
    expect(p.unit.en).toBe('mm');
    expect(p.state).toBe(verdictState(cellOf(ok, 'simulation_vs_measured', 'reduction_ratio')));
    for (const c of [t, w, p]) {
      const src = calloutSource(c, plain);
      expect(src.en).toContain('Measured');
      expect(src.es).toContain('Medido');
      expect(src.en).toContain(VERDICT_MARK[c.state]);
    }
  });
  it('a run that did not complete has no throughput and no power, and the callout says why instead of a number', () => {
    const d = stoppedDoc();
    const [t, w, p] = pointCallouts(d.points[1]);
    expect(t.value).toBeNull();
    expect(w.value).toBeNull();
    expect(t.state).toBe('not-compared');
    expect(t.basis!.en).toContain('stroke 7');
    expect(calloutSource(t, plain).en).toContain('run incomplete');
    expect(calloutSource(w, plain).es).toContain('corrida incompleta');
    // the product of the mass passed before the stop is a value, but its verdict is still not compared
    expect(p.value).toBe(d.points[1].simulation.p80_mm);
    expect(p.state).toBe('not-compared');
    expect(calloutSource(p, plain).en).toContain('passed before the stop');
    expect(calloutSource(p, plain).en).not.toMatch(/Measured|%/);
  });
  it('a verdict met inside two standard errors of its band edge is a warning, not a plain agreement', () => {
    const d = copy();
    Object.assign(d.points[okIndex].verdicts.simulation_vs_measured.net_power, { verdict: 'met', resolved: false });
    const w = pointCallouts(d.points[okIndex] as DemPoint)[1];
    expect(w.state).toBe('met-unresolved');
    expect(calloutState(w.state)).toBe('warning');
    expect(calloutSource(w, plain).en).toContain('not resolved');
  });
  it('adversarial: a value changed in a copy of the document moves the callout, and a verdict turned to not met moves its state and word', () => {
    const d = copy();
    d.points[0].simulation.throughput_kg_h = 1234.5;
    d.points[0].verdicts.simulation_vs_measured.net_power.verdict = 'not met';
    const [t, w] = pointCallouts(d.points[0]);
    expect(t.value).toBe(1234.5);
    expect(w.state).toBe('not-met');
    expect(calloutState(w.state)).toBe('alarm');
    expect(calloutSource(w, plain).en).toContain('Not met');
    expect(calloutSource(w, plain).en).not.toMatch(AGREEMENT);
  });
});

describe('DM-014: the series of the three sides on shared axes', () => {
  it('the abscissa of each point is the feed’s mean size, and each side’s value is the document’s', () => {
    const s = comparisonSeries(run, 'throughput');
    expect(s.points.map((p) => p.x)).toEqual(run.points.map((p) => p.feed_mean_mm));
    expect(s.points.map((p) => p.measurement.value)).toEqual(run.points.map((p) => p.measured.throughput_kg_h.value));
    expect(s.points[0].simulation.value).toBe(coarse.simulation.throughput_kg_h);
    expect(s.points[0].population_balance.value).toBe(coarse.population_balance.throughput_kg_h);
    expect(s.unit.en).toBe('kg/h');
  });
  it('the measurement carries its band, the simulation its standard error, and the band is the relative band of the document', () => {
    const t = comparisonSeries(run, 'throughput').points[0];
    expect(t.band).toBe(run.bands.throughput_relative);
    expect(t.measurement.lo!).toBeCloseTo(coarse.measured.throughput_kg_h.value * (1 - run.bands.throughput_relative), 9);
    expect(t.measurement.hi!).toBeCloseTo(coarse.measured.throughput_kg_h.value * (1 + run.bands.throughput_relative), 9);
    if (coarse.simulation.throughput_kg_h !== null && coarse.simulation.throughput_se_kg_h !== null) {
      expect(t.simulation.lo!).toBeCloseTo(coarse.simulation.throughput_kg_h - coarse.simulation.throughput_se_kg_h, 9);
      expect(t.simulation.hi!).toBeCloseTo(coarse.simulation.throughput_kg_h + coarse.simulation.throughput_se_kg_h, 9);
    }
    expect(t.population_balance.lo).toBeNull();
  });
  it('a null is never zero: a run that did not complete has no simulation mark, and the population balance has no power, each with its reason', () => {
    const d = stoppedDoc();
    const t = comparisonSeries(d, 'throughput').points[1];
    expect(t.simulation.value).toBeNull();
    expect(t.simulation.lo).toBeNull();
    expect(t.simulation.reason!.en).toContain('did not complete');
    const w = comparisonSeries(d, 'net_power');
    for (const p of w.points) {
      expect(p.population_balance.value).toBeNull();
      expect(p.population_balance.reason!.en).toContain('no work index');
    }
    expect(w.points[1].simulation.value).toBeNull();
    for (const q of CHART_QUANTITIES) for (const p of comparisonSeries(d, q).points) for (const side of [p.measurement, p.simulation, p.population_balance]) if (side.value === null) expect(side.reason).not.toBeNull();
  });
  it('the product P80 carries the population balance’s spread and the measurement’s band as the reduction ratio’s band on P80', () => {
    const s = comparisonSeries(run, 'p80');
    const p = s.points[0];
    expect(p.population_balance.lo).toBe(coarse.population_balance.band.p80_mm[0]);
    expect(p.population_balance.hi).toBe(coarse.population_balance.band.p80_mm[1]);
    const b = run.bands.reduction_ratio_relative;
    // a product at either end of the band has a reduction ratio at the band's edge against the measured one
    const rrAt = (p80: number) => coarse.measured.p80_mm / p80;
    expect(rrAt(p.measurement.hi!) - 1).toBeCloseTo(-b, 9);
    expect(rrAt(p.measurement.lo!) - 1).toBeCloseTo(b, 9);
  });
  it('the product of a run that stopped is a value marked as the product of the mass passed before the stop', () => {
    const d = stoppedDoc();
    const p = comparisonSeries(d, 'p80').points[1];
    expect(p.simulation.value).toBe(d.points[1].simulation.p80_mm);
    expect(p.simulation.stopped).toBe(true);
    expect(p.simulation.reason!.en).toContain('before the stop');
  });
  it('a value changed in a copy of the document moves the series', () => {
    const d = copy();
    d.points[2].population_balance.throughput_kg_h = 4321;
    expect(comparisonSeries(d, 'throughput').points[2].population_balance.value).toBe(4321);
  });
});

describe('DM-014: which side is nearer the measurement, as a sentence', () => {
  it('the side the sentence names nearer is the one the document’s percentages put nearer, and both verdicts are worded from the document', () => {
    for (const [i, p] of run.points.entries()) {
      for (const q of CHART_QUANTITIES) {
        const n = nearer(p, q);
        const s = nearerSentence(run, i, q);
        if (n.side === 'simulation') expect(s.en).toContain('the particle simulation is nearer the measurement');
        if (n.side === 'population_balance') {
          expect(s.en).toContain('the population balance is nearer the measurement');
          expect(s.es).toContain('el balance poblacional está más cerca de la medición');
        }
        if (n.side !== null) {
          const pct = (v: number) => plain(v, { digits: 3 });
          expect(s.en).toContain(`${pct(n.simulationPct!)} percent`);
          expect(s.en).toContain(`${pct(n.populationBalancePct!)} percent`);
        }
        for (const [pair, name] of [['simulation_vs_measured', 'particle simulation'], ['population_balance_vs_measured', 'population balance']] as const) {
          const st = verdictState(cellOf(p, pair, q === 'p80' ? 'reduction_ratio' : q));
          if (st === 'not-met') expect(s.en).toContain(`${name} not within the band`);
          if (st === 'met') expect(s.en).toContain(`${name} within the band`);
        }
      }
    }
  });
  it('net power: the population balance is not compared for want of a work index, and a side that states a value is named', () => {
    const s = nearerSentence(run, okIndex, 'net_power');
    expect(s.en).toContain('only the particle simulation states a value');
    expect(s.en).toContain('no work index');
    expect(s.es).toContain('índice de trabajo');
  });
  it('a point whose run did not complete: the simulation states no value and the sentence says why', () => {
    const d = stoppedDoc();
    const s = nearerSentence(d, 1, 'throughput');
    expect(s.en).toContain('states no value to compare (the particle run did not complete');
    expect(s.es).toContain('no entrega valor que comparar');
  });
  it('the product P80 of a stopped run is a value whose verdict is still not compared', () => {
    const s = nearerSentence(stoppedDoc(), 1, 'p80');
    expect(s.en).toContain('particle simulation states no value to compare');
    expect(s.en).not.toContain('particle simulation within the band');
  });
  it('adversarial: a verdict turned to not met in a copy never yields a sentence of agreement, for every point and quantity, in both languages', () => {
    const d = copy();
    for (const p of d.points) for (const pair of ['simulation_vs_measured', 'population_balance_vs_measured'] as const) for (const q of ['throughput', 'net_power', 'reduction_ratio'] as const) {
      p.verdicts[pair][q].verdict = 'not met';
      p.verdicts[pair][q].resolved = null;
    }
    d.points.forEach((_, i) => {
      for (const q of CHART_QUANTITIES) {
        const s = nearerSentence(d, i, q);
        for (const lang of ['en', 'es'] as const) {
          expect(s[lang]).not.toMatch(AGREEMENT);
          expect(s[lang]).not.toMatch(/(?<!not )(?<!fuera de la banda; )within the band|dentro de la banda/);
        }
        expect(s.en).toContain('not within the band');
      }
    });
  });
  it('adversarial: a verdict turned to met in a copy for a side that states no value is still worded as not compared', () => {
    const d = copy();
    d.points[1].verdicts.simulation_vs_measured.throughput.verdict = 'not compared';
    d.points[1].simulation.throughput_kg_h = null;
    expect(nearerSentence(d, 1, 'throughput').en).toContain('states no value');
  });
});

describe('DM-012: the run’s status and the takeaway', () => {
  it('a run that did not complete says at which stroke it stopped, why, how many spheres it held and how much mass had passed', () => {
    const d = stoppedDoc();
    const s = d.points[1].simulation;
    const a = finalAttemptOf(s);
    const t = runStatusText(s, plain);
    expect(t.en).toContain('did not complete');
    expect(t.en).toContain('during stroke 7');
    expect(t.en).toContain('overlap');
    expect(t.en).toContain(`${a.held_spheres} spheres held`);
    expect(t.en).toContain(plain(a.mass_passed_kg, { digits: 3 }));
    expect(t.es).toContain('durante el golpe 7');
    expect(runStateText(s).en).toBe('stopped in stroke 7');
  });
  it('a complete run says its strokes and its overlap limit', () => {
    const s = ok.simulation;
    expect(runStatusText(s, plain).en).toContain(`${s.strokes} strokes`);
    expect(runStateText(s).en).toBe(`complete, ${s.strokes} strokes`);
    expect(runStateText(s).es).toBe(`completa, ${s.strokes} golpes`);
  });
  it('the takeaway of a complete run quotes the document’s numbers and verdict words; that of a stopped run states no window statistic', () => {
    const t = takeaway(ok, run.bands, plain);
    expect(t.en).toContain(plain(ok.simulation.throughput_kg_h!, { digits: 3 }));
    expect(t.en).toContain(`${plain(run.bands.net_power_relative * 100, { digits: 2 })} percent band`);
    const rr = cellOf(ok, 'simulation_vs_measured', 'reduction_ratio');
    expect(t.en).toContain(`its reduction ratio F80/P80 is ${plain(rr.first!, { digits: 3 })} against ${plain(rr.second!, { digits: 3 })} (${verdictWord(verdictState(rr)).en.toLowerCase()} for the ${plain(run.bands.reduction_ratio_relative * 100, { digits: 2 })} percent band)`);
    const d = stoppedDoc();
    const u = takeaway(d.points[1], run.bands, plain);
    expect(u.en).toContain('during stroke 7');
    expect(u.en).toContain('no steady window');
    expect(u.es).toContain('no tiene ventana estacionaria');
    expect(u.en).not.toMatch(/\d{3,} kg\/h/);
  });
  it('the basis of each verdict names its cause in words', () => {
    const d = stoppedDoc();
    expect(basisText('no_work_index', null).en).toContain('no work index');
    expect(basisText('run_incomplete', d.points[1]).en).toContain('during stroke 7');
    expect(basisText('no_window', null).es).toContain('ventana');
    expect(basisText('nothing_passed', null).en).toContain('no mass');
    expect(basisText(null, null).en).toContain('no basis');
  });
});

describe('DM-014: the verdict table, the product distribution and the per-stroke window', () => {
  it('nine rows per point, each from the document’s cell; the totals are those of the bake', () => {
    for (const p of run.points) {
      const rows = verdictRows(p);
      expect(rows).toHaveLength(9);
      for (const r of rows) {
        const c = cellOf(p, r.pair, r.quantity);
        expect(r.first).toBe(c.first);
        expect(r.second).toBe(c.second);
        expect(r.band).toBe(c.band);
        expect(r.basis === null).toBe(c.verdict !== 'not compared');
      }
    }
    const words = run.points.flatMap((p) => (['simulation_vs_measured', 'population_balance_vs_measured', 'population_balance_vs_simulation'] as const).flatMap((k) => QS.map((q) => p.verdicts[k][q])));
    expect(verdictCounts(run)).toEqual({
      met: words.filter((c) => c.verdict === 'met').length,
      unresolved: words.filter((c) => c.verdict === 'met' && c.resolved === false).length,
      notMet: words.filter((c) => c.verdict === 'not met').length,
      notCompared: words.filter((c) => c.verdict === 'not compared').length,
      total: words.length,
    });
    const d = copy();
    const cell = d.points[0].verdicts.simulation_vs_measured.throughput;
    const was = cell.verdict;
    cell.verdict = 'met';
    expect(verdictCounts(d).met).toBe(verdictCounts(run).met + (was === 'met' ? 0 : 1));
  });
  it('a relative error is (first - second) over second, and null when either value is absent', () => {
    expect(relativeError(110, 100)).toBeCloseTo(0.1, 12);
    expect(relativeError(null, 100)).toBeNull();
    expect(relativeError(1, null)).toBeNull();
    expect(sideValue(coarse, 'population_balance', 'net_power')).toBeNull();
  });
  it('the distribution has the document’s sieves, gaps where a side states none, and the spread of the population balance', () => {
    const d = distributionOf(run, coarse);
    expect(d.sieves).toEqual(coarse.population_balance.product.sieves_mm);
    expect(d.simulation).toEqual(coarse.simulation.product ? coarse.simulation.product.passing_pct : coarse.population_balance.product.sieves_mm.map(() => null));
    expect(d.measured.sieves).toHaveLength(9);
    expect(d.populationBalanceLow).toHaveLength(d.sieves.length);
    expect(d.css_mm).toBe(run.settings.css_mm);
    expect(d.oss_mm).toBe(run.settings.oss_mm);
    for (const p of run.points) expect(distributionOf(run, p).simulationStopped).toBe(p.simulation.status !== 'complete');
    const sd = stoppedDoc();
    expect(distributionOf(sd, sd.points[1]).simulationStopped).toBe(true);
  });
  it('the steady-window mean of the per-stroke power is the document’s net power; a run without a window has none', () => {
    for (const p of run.points) {
      const mean = windowMeanPower(p.simulation);
      if (p.simulation.window === null) expect(mean).toBeNull();
      else expect(mean! / 1000).toBeCloseTo(p.simulation.net_power_kw!, 4);
    }
    expect(windowMeanPower(stoppedDoc().points[1].simulation)).toBeNull();
  });
});

describe('the words of the view never use the internal tier names, and carry no dash or arrow', () => {
  for (const file of ['demModel.ts', 'dem.tsx', 'demReplay.tsx']) {
    it(`${file}`, () => {
      let src: string;
      try {
        src = readFileSync(new URL(`./${file}`, import.meta.url), 'utf8');
      } catch {
        return;
      }
      expect(src).not.toMatch(new RegExp(`${String.fromCharCode(0x2014)}|${String.fromCharCode(0x2192)}|${String.fromCharCode(0x2190)}|${String.fromCharCode(0x21d2)}`));
      expect(src).not.toMatch(/\bclassical\b|state of the art|state-of-the-art|\bSOTA\b|\bbeyond\b|\btier\b/i);
    });
  }
});

describe('the paper’s own simulation: context for the reader, used in no verdict', () => {
  it('at the 63/52 mm point it carries the two values with their sources and their differences against the measurement', () => {
    const ps = paperSimulation(coarse)!;
    expect(ps.netPower!.value).toBe(0.32);
    expect(ps.throughput!.value).toBe(890);
    expect(ps.netPower!.source).toBe(coarse.paper_simulation!.net_power_kw!.source);
    expect(ps.throughput!.source).toContain('read by eye, not digitised');
    expect(ps.netPower!.relativeToMeasured! * 100).toBeCloseTo(-5.88, 2);
    expect(ps.throughput!.relativeToMeasured! * 100).toBeCloseTo(11.4, 1);
    expect(hasPaperSimulation(run)).toBe(true);
  });
  it('the sentence gives the numbers and the direction and never says it agrees', () => {
    const s = paperSentence(coarse, plain)!;
    expect(s.en).toContain('net power 0.32 kW');
    expect(s.en).toContain('5.88 percent below the measured value');
    expect(s.en).toContain('throughput 890 kg/h');
    expect(s.en).toContain('percent above the measured value');
    expect(s.es).toContain('por debajo del valor medido');
    expect(`${s.en} ${s.es}`).not.toMatch(AGREEMENT);
    expect(VERDICT_SCOPE.en).toContain('not about the published study');
    expect(VERDICT_SCOPE.es).toContain('no al estudio publicado');
  });
  it('a point without it has no mark, no sentence and no entry: the null case', () => {
    expect(paperSimulation(middle)).toBeNull();
    expect(paperSimulation(fine)).toBeNull();
    expect(paperSentence(middle, plain)).toBeNull();
    const q = comparisonSeries(run, 'throughput').points;
    expect(q[0].paper).toEqual({ value: coarse.paper_simulation!.throughput_kg_h!.value, source: coarse.paper_simulation!.throughput_kg_h!.source });
    expect(q[1].paper).toBeNull();
    expect(q[2].paper).toBeNull();
    expect(comparisonSeries(run, 'net_power').points[0].paper!.value).toBe(0.32);
    for (const p of comparisonSeries(run, 'p80').points) expect(p.paper).toBeNull();
    const none = JSON.parse(JSON.stringify(run)) as Mutable<DemRun>;
    for (const p of none.points) p.paper_simulation = null;
    expect(hasPaperSimulation(none as DemRun)).toBe(false);
    for (const q2 of CHART_QUANTITIES) for (const p of comparisonSeries(none as DemRun, q2).points) expect(p.paper).toBeNull();
  });
  it('the paper’s value is used in no verdict: changing it moves no verdict, series of the three sides or callout', () => {
    const d = copy();
    d.points[0].paper_simulation!.throughput_kg_h!.value = 5000;
    expect(verdictRows(d.points[0] as DemPoint)).toEqual(verdictRows(coarse));
    expect(pointCallouts(d.points[0] as DemPoint)).toEqual(pointCallouts(coarse));
    expect(paperSimulation(d.points[0] as DemPoint)!.throughput!.value).toBe(5000);
  });
});

describe('a run that did not complete: no relative difference is printed anywhere', () => {
  const dd = () => stoppedDoc();
  it('the point that did not complete is the planted one', () => {
    expect(dd().points.filter((p) => p.simulation.status !== 'complete').map((p) => p.id)).toEqual([run.points[1].id]);
  });
  for (const lang of ['en', 'es'] as const) {
    it(`adversarial: ${lang}: a run that did not complete prints no percentage in any callout, and its P80 is the product of the mass passed before the stop, with a neutral state`, () => {
      const d = dd();
      const p = d.points[1];
      const cs = pointCallouts(p);
      for (const c of cs) {
        expect(c.relativeError).toBeNull();
        expect(calloutSource(c, plain)[lang]).not.toMatch(/[+-]?\d[\d.,]*\s?%/);
      }
      const p80 = cs[2];
      expect(p80.state).toBe('not-compared');
      expect(calloutState(p80.state)).toBe('inactive');
      expect(p80.beforeStop).toEqual({ passedKg: finalAttemptOf(p.simulation).mass_passed_kg, fedKg: p.simulation.mass_fed_kg });
      const src = calloutSource(p80, plain)[lang];
      expect(src).toContain(plain(finalAttemptOf(p.simulation).mass_passed_kg, { digits: 3 }));
      expect(src).toContain(plain(p.simulation.mass_fed_kg, { digits: 3 }));
      expect(src).not.toMatch(/Measured|Medido/);
    });
    it(`adversarial: ${lang}: no sentence of any chart prints a relative difference for a run that did not complete`, () => {
      const d = dd();
      for (const q of CHART_QUANTITIES) {
        const n = nearer(d.points[1], q);
        expect(n.simulationPct).toBeNull();
        const s = nearerSentence(d, 1, q)[lang];
        expect(s).not.toMatch(/agree|agreement/i);
        const rel = relativeError(sideValue(d.points[1], 'simulation', 'throughput'), d.points[1].measured.throughput_kg_h.value);
        expect(rel).toBeNull();
      }
    });
  }
  it('the takeaway and the verdict rows of the run print no difference either', () => {
    const d = dd();
    expect(takeaway(d.points[1], run.bands, plain).en).not.toMatch(/percent/);
    for (const r of verdictRows(d.points[1]).filter((r) => r.pair === 'simulation_vs_measured')) expect(r.relativeError).toBeNull();
  });
});

describe('the inset of the crushing zone', () => {
  it('covers the discharge gap: the closed and open edges and the last 80 mm above the discharge level, to one scale', () => {
    const g = coarse.simulation.replay!.geometry;
    const b = insetBounds(g);
    expect(b.zMin).toBeCloseTo(g.discharge_z_mm - 12, 9);
    expect(b.zMax - g.discharge_z_mm).toBeCloseTo(80, 9);
    expect(b.xMin).toBeLessThan(g.fixed_plate_x_mm);
    expect(b.xMax).toBeGreaterThan(g.fixed_plate_x_mm + run.settings.oss_mm);
    const t = stageTransform(g, 200, 220, 6, b);
    const main = stageTransform(g, 300, 450);
    expect(t.scale).toBeGreaterThan(2.5 * main.scale);
    const gap = t.px(run.settings.oss_mm, 0).x - t.px(0, 0).x;
    expect(gap / t.scale).toBeCloseTo(run.settings.oss_mm, 6);
  });
});

describe('M2 and m13: the reader\u2019s language in the model', () => {
  it('a feed class goes through the number formatter on both numbers, and a class with no decimal keeps none', () => {
    const es = (v: number, o?: { decimals?: number; digits?: number }) => (o?.decimals !== undefined ? v.toFixed(o.decimals) : String(v)).replace('.', ',');
    expect(feedClassText('31.5/26.5', es)).toBe('31,5/26,5');
    expect(feedClassText('63/52', es)).toBe('63/52');
    expect(feedClassText('16/13.2', plain)).toBe('16/13.2');
    expect(nearerSentence(run, 1, 'throughput', es).es).toContain('Con 31,5/26,5 mm');
    expect(nearerSentence(run, 1, 'throughput', es).es).not.toContain('31.5');
    expect(takeaway(stoppedDoc().points[1], run.bands, es).es).toContain('31,5/26,5');
  });
  it('the size classes say "a" and not "to" in Spanish', () => {
    expect(sizeClassLabels(52, plain, 'es')[1]).toBe('5.2 a 10');
    expect(sizeClassLabels(52, plain, 'en')[1]).toBe('5.2 to 10');
  });
  it('the machine is named in the reader\u2019s language with its article', () => {
    expect(labMachine(run.machine.name, 'en')).toBe('the laboratory jaw crusher of Barrios et al. 2020');
    expect(labMachine(run.machine.name, 'es')).toBe('la chancadora de mandíbula de laboratorio de Barrios et al. 2020');
    expect(labMachine('Another machine', 'es')).toBe('Another machine');
  });
  it('the package\u2019s message is kept apart, verbatim, and the status text no longer embeds it', () => {
    const d = stoppedDoc();
    const s = d.points[1].simulation;
    expect(packageMessage(s)).toBe(s.error);
    expect(packageMessage(ok.simulation)).toBeNull();
    expect(runStatusText(s, plain).en).not.toContain(s.error!);
    expect(runStatusText(s, plain).es).not.toContain(s.error!);
  });
});

describe('the verdict summary, the stored rate, the plate between frames, the overlap clause', () => {
  it('the summary counts the verdicts not resolved by the package\u2019s rule', () => {
    const c = verdictCounts(run);
    const un = c.unresolved ? ` (${c.unresolved} of them not resolved by the package\u2019s rule)` : '';
    expect(verdictSummary(run).en).toContain(`${c.met} met${un}, ${c.notMet} not met and ${c.notCompared} not compared`);
    const agree = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;
    expect(verdictSummary(run).es).toContain(`${agree(c.met, 'se cumple', 'se cumplen')}${c.unresolved ?` (${c.unresolved} de ellos sin resolver por la regla del paquete)` : ''}, ${agree(c.notMet, 'no se cumple', 'no se cumplen')} y ${agree(c.notCompared, 'no se compara', 'no se comparan')}`);
    const d = copy();
    for (const p of d.points) for (const pair of ['simulation_vs_measured', 'population_balance_vs_measured', 'population_balance_vs_simulation'] as const) for (const q of ['throughput', 'net_power', 'reduction_ratio'] as const) if (p.verdicts[pair][q].verdict === 'met') p.verdicts[pair][q].resolved = true;
    expect(verdictSummary(d as DemRun).en).not.toContain('not resolved');
  });
  it('a replay that stores 12 frames per stroke has its plate interpolated between the stored frames; the spheres stay at the stored frame below the cursor', () => {
    for (const p of run.points.filter((q) => q.simulation.replay!.frames_per_stroke >= 12)) {
      const r = p.simulation.replay!;
      expect(r.frames_per_stroke).toBeGreaterThanOrEqual(12);
      for (const i of [0, 1, Math.floor(r.frames / 2), r.frames - 1]) {
        const c = cursorOfFrame(r, i);
        expect(plateAt(r, c).x).toBeCloseTo(r.plate_bottom_x_mm[i], 9);
        expect(plateAt(r, c).z).toBeCloseTo(r.plate_bottom_z_mm[i], 9);
        expect(frameBelow(r, c)).toBe(i);
      }
      const i = 3;
      const mid = (cursorOfFrame(r, i) + cursorOfFrame(r, i + 1)) / 2;
      expect(plateAt(r, mid).x).toBeCloseTo((r.plate_bottom_x_mm[i] + r.plate_bottom_x_mm[i + 1]) / 2, 9);
      expect(frameBelow(r, mid)).toBe(i);
    }
    const r = coarse.simulation.replay!;
    expect(plateAt(r, null).x).toBe(r.plate_bottom_x_mm[r.frames - 1]);
    expect(plateAt(r, -5).x).toBe(r.plate_bottom_x_mm[0]);
    expect(plateAt(r, 1e6).x).toBe(r.plate_bottom_x_mm[r.frames - 1]);
  });
  it('adversarial: a replay that stores fewer than 12 frames per stroke holds the plate at the stored frame, whatever the point is called', () => {
    const r = { ...fine.simulation.replay!, frames_per_stroke: 4 };
    const c0 = cursorOfFrame(r, 5);
    for (let k = 0; k <= 15; k++) {
      const c = c0 + (k / 15) * (1 / r.frames_per_stroke) * 0.99;
      const held = plateAt(r, c);
      expect(held.x).toBe(r.plate_bottom_x_mm[frameBelow(r, c)]);
      expect(held.z).toBe(r.plate_bottom_z_mm[frameBelow(r, c)]);
    }
    // the rule reads the document, not the name: the same replay with 12 frames per stroke is interpolated
    const renamed = { ...coarse.simulation.replay!, frames_per_stroke: 4 };
    const c = cursorOfFrame(renamed, 3) + 0.4 / 4;
    expect(plateAt(renamed, c).x).toBe(renamed.plate_bottom_x_mm[frameBelow(renamed, c)]);
  });
  it('says how many frames per stroke each point stores, from the document (12, 12 and 4), and that a held plate is shown as stored', () => {
    expect(run.points.map((p) => storedRateText(p.simulation.replay!).en.match(/stores (\d+) frames/)![1])).toEqual(run.points.map((p) => String(p.simulation.replay!.frames_per_stroke)));
    const held = { ...fine.simulation.replay!, frames_per_stroke: 4 };
    const smooth = { ...coarse.simulation.replay!, frames_per_stroke: 12 };
    expect(storedRateText(held).es).toContain('guarda 4 cuadros por golpe; la placa y las esferas se muestran como se guardaron');
    expect(storedRateText(held).en).toBe('This replay stores 4 frames per stroke; the plate and the spheres are shown as stored.');
    expect(storedRateText(smooth).en).toContain('the plate is interpolated between them');
  });
  it('m7: the status says how many strokes of the window ran above the reference overlap, which the power verdicts rest on', () => {
    const w = ok.simulation.window!;
    const a = ok.simulation.window_strokes_above_overlap_reference;
    expect(overlapClause(ok.simulation, run.settings, plain)!.en).toBe(`${a} of the ${w.strokes} strokes of the steady window ran above the reference overlap of ${plain(run.settings.overlap_reference, { digits: 2 })}.`);
    expect(overlapClause(ok.simulation, run.settings, plain)!.es).toContain(`${a} de los ${w.strokes} golpes`);
    expect(overlapClause(stoppedDoc().points[1].simulation, run.settings, plain)).toBeNull();
  });
  it('m3: the power axis reaches below zero when a stroke\u2019s power is negative; m4: one precision per quantity', () => {
    for (const p of run.points) {
      const [lo, hi] = powerRange(p.simulation);
      const lowest = Math.min(...p.simulation.series.plate_power_w);
      if (lowest < 0) expect(lo).toBeLessThan(lowest + 1e-9);
      else expect(lo).toBe(0);
      expect(hi).toBeGreaterThan(Math.max(...p.simulation.series.plate_power_w));
    }
    expect(QUANTITY_DECIMALS).toEqual({ throughput: 1, net_power: 3, reduction_ratio: 2 });
  });
  it('m1 and m2: the callout\u2019s measured value has its unit; a missing value has no unit', () => {
    expect(calloutSource(pointCallouts(coarse)[0], plain).en).toContain('Measured 799 kg/h');
    expect(calloutSource(pointCallouts(coarse)[1], plain).en).toContain('Measured 0.34 kW');
    expect(calloutSource(pointCallouts(coarse)[2], plain).en).toContain('Measured 7.12 mm');
  });
  it('m12: the takeaway of a complete run names the reduction ratio and its verdict', () => {
    const rr = cellOf(ok, 'simulation_vs_measured', 'reduction_ratio');
    const band = plain(run.bands.reduction_ratio_relative * 100, { digits: 2 });
    expect(takeaway(ok, run.bands, plain).en).toContain(`its reduction ratio F80/P80 is ${plain(rr.first!, { digits: 3 })} against ${plain(rr.second!, { digits: 3 })} (${verdictWord(verdictState(rr)).en.toLowerCase()} for the ${band} percent band)`);
    expect(takeaway(ok, run.bands, plain).es).toContain(`su razón de reducción F80/P80 es ${plain(rr.first!, { digits: 3 })} frente a ${plain(rr.second!, { digits: 3 })} (${verdictWord(verdictState(rr)).es.toLowerCase()} para la banda de ${band} por ciento)`);
  });
  it('M3: the size scale of the spheres is a set of six data tokens of the view', () => {
    expect(SIZE_TOKENS).toEqual(['--cdem-size-0', '--cdem-size-1', '--cdem-size-2', '--cdem-size-3', '--cdem-size-4', '--cdem-size-5']);
  });
});

describe('R3: the missing sides are said in words directly under the tick labels', () => {
  it('names each side in words with the feed classes where it states none; nothing to say for a chart whose sides all state a value', () => {
    const es = (v: number, o?: { decimals?: number; digits?: number }) => (o?.decimals !== undefined ? v.toFixed(o.decimals) : String(v)).replace('.', ',');
    const sides = ['simulation', 'population_balance', 'second_case'] as const;
    for (const q of CHART_QUANTITIES) {
      const series = comparisonSeries(run, q);
      const parts = sides.flatMap((side) => {
        const at = series.points.filter((p) => p[side].value === null && p[side].reason !== null).map((p) => `${feedClassText(p.feedClass, plain)} mm`);
        const name = side === 'second_case' ? series.calibration.en : SIDE_NAME_FOR[side];
        return at.length ? [`${name} at ${at.join(', ')}`] : [];
      });
      const note = noValueNote(series, plain);
      if (parts.length === 0) expect(note).toBeNull();
      else expect(note!.en).toBe(`No value: ${parts.join('; ')}`);
      if (note) expect(noValueNote(comparisonSeries(run, q, es), es)!.es).not.toMatch(/\d\.\d/);
    }
    // the population balance states no power at any point
    expect(noValueNote(comparisonSeries(run, 'net_power'), plain)!.en).toContain(`population balance at ${run.points.map((p) => `${feedClassText(p.feed_class, plain)} mm`).join(', ')}`);
    const none = copy();
    for (const p of none.points) for (const side of ['simulation', 'second_case'] as const) {
      Object.assign(p[side], { throughput_kg_h: 1, throughput_se_kg_h: 0.1, net_power_kw: 1, net_power_se_kw: 0.1 });
    }
    expect(noValueNote(comparisonSeries(none as DemRun, 'throughput'), plain)).toBeNull();
  });
});

describe('R2: the size scale reads in both themes', () => {
  it('the classes keep their hue family across themes, a class is never navy in one theme and yellow in the other', () => {
    const hue = (hex: string) => {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
      const mx = Math.max(r, g, b);
      const d = mx - Math.min(r, g, b);
      if (d === 0) return 0;
      const h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
      return (h * 60 + 360) % 360;
    };
    const stylesheet = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
    const pick = (re: RegExp) => [...stylesheet.match(re)![1].matchAll(/--cdem-size-\d: (#[0-9a-f]{6});/g)].map((x) => x[1]);
    const dark = pick(/:root,\s*\[data-theme='dark'\] \{\s*(--cdem-size-0[^}]*)\}/);
    const light = pick(/\[data-theme='light'\] \{\s*(--cdem-size-0[^}]*)\}/);
    dark.forEach((c, i) => {
      const dh = Math.abs(hue(c) - hue(light[i]));
      expect(Math.min(dh, 360 - dh), `class ${i}`).toBeLessThan(40);
    });
  });
});

// ----------------------------------------------------------------------------------------------------------------------------------
// The second case (a calibration), the model of each case and the limits (DM-014, DM-020): every expected value is read from the loaded
// document; a run that did not complete is planted in a copy, with the shape the schema gives it.
// ----------------------------------------------------------------------------------------------------------------------------------
import { LIMIT_SENTENCE, QUANTITY_NAME, rollingNote, SECOND_PAIR, limitRows, modelRows, ruleRows, secondCaseCounts, secondCaseName, secondCaseRows, secondCaseSentence, secondCaseSummary } from './demModel';

const schema = JSON.parse(readFileSync(new URL('../../../docs/contracts/schemas/dem-run.schema.json', import.meta.url), 'utf8')) as { $defs: { limit: { properties: { code: { enum: string[] } } } } };
const QS = ['throughput', 'net_power', 'reduction_ratio'] as const;
const PAIRS_COUNT = 3;

/** A copy of the document whose run of point `i` of the given case did not complete: the stop, no window statistic, every verdict of that run not compared. */
function plantStop(d: Mutable<DemRun>, i: number, which: 'simulation' | 'second_case' | 'third_case'): Mutable<DemRun> {
  const s = d.points[i][which] as Mutable<DemPoint['simulation']>;
  s.status = 'overlap_error';
  s.error = 'planted: overlap of 0.5 of the smaller radius exceeds the limit';
  const a = s.attempts[s.attempts.length - 1];
  a.status = 'overlap_error';
  a.stopped_during_stroke = 7;
  s.window = null;
  s.throughput_kg_h = null;
  s.throughput_se_kg_h = null;
  s.net_power_kw = null;
  s.net_power_se_kw = null;
  s.reduction_ratio = null;
  const pair = which === 'simulation' ? 'simulation_vs_measured' : SECOND_PAIR;
  for (const q of QS) Object.assign(d.points[i].verdicts[pair][q], { first: null, relative_error: null, verdict: 'not compared', basis: 'run_incomplete', resolved: null, edge_distance_se: null });
  return d;
}
const setSecondVerdicts = (d: Mutable<DemRun>, verdict: 'met' | 'not met') => {
  for (const p of d.points) for (const q of QS) Object.assign(p.verdicts[SECOND_PAIR][q], { verdict, resolved: verdict === 'met' ? true : null, basis: null });
  return d;
};

describe('DM-014: the second case is a calibration, beside the product’s case and never inside its counts', () => {
  it('adversarial: the second case never enters the product’s verdict counts or summary, whatever its verdicts are', () => {
    const before = { c: verdictCounts(run), s: verdictSummary(run) };
    for (const v of ['met', 'not met'] as const) {
      const d = setSecondVerdicts(copy(), v) as DemRun;
      expect(verdictCounts(d)).toEqual(before.c);
      expect(verdictSummary(d)).toEqual(before.s);
      expect(secondCaseCounts(d).total).toBe(run.points.length * QS.length);
      expect(v === 'met' ? secondCaseCounts(d).met : secondCaseCounts(d).notMet).toBe(secondCaseCounts(d).total);
    }
    expect(verdictCounts(run).total).toBe(run.points.length * PAIRS_COUNT * QS.length);
    for (const p of run.points) expect(verdictRows(p).every((r) => (r.pair as string) !== SECOND_PAIR)).toBe(true);
  });
  it('the name of the calibration says it is one and what it read, from the document, in both languages and in its short form', () => {
    const x = plain(run.second_case.read.open_side_mm, { digits: 3 });
    expect(secondCaseName(run).en).toBe(`Calibration: open side ${x} mm, read from the measured product`);
    expect(secondCaseName(run).es).toBe(`Calibración: lado abierto de ${x} mm, leído del producto medido`);
    expect(secondCaseName(run, true).en).toBe(`Calibration (open side ${x} mm)`);
    expect(secondCaseName(run, true).es).toBe(`Calibración (lado abierto ${x} mm)`);
    const d = copy();
    d.second_case.read.open_side_mm = 9.87;
    expect(secondCaseName(d as DemRun).en).toContain('9.87 mm');
  });
  it('the calibration’s rows are the document’s second-case verdicts, each with its held_out; the sentences name it, state the state in words and never read as agreement', () => {
    for (const p of run.points) {
      const rows = secondCaseRows(p);
      expect(rows.map((r) => r.quantity)).toEqual([...QS]);
      rows.forEach((r) => {
        const c = p.verdicts[SECOND_PAIR][r.quantity];
        expect(r.first).toBe(c.first);
        expect(r.second).toBe(c.second);
        expect(r.band).toBe(c.band);
        expect(r.heldOut).toBe(c.held_out);
        expect(r.relativeError).toBe(c.relative_error);
        expect(r.state).toBe(verdictState(c));
        expect(r.basis === null).toBe(c.verdict !== 'not compared');
      });
    }
    const bad = setSecondVerdicts(copy(), 'not met') as DemRun;
    bad.points.forEach((_, i) => {
      for (const q of CHART_QUANTITIES) {
        const s = secondCaseSentence(bad, i, q);
        for (const lang of ['en', 'es'] as const) {
          expect(s[lang]).toContain(secondCaseName(bad, true)[lang]);
          expect(s[lang]).not.toMatch(AGREEMENT);
          expect(s[lang]).not.toMatch(/(?<!not )within the band|dentro de la banda/);
        }
        expect(s.en).toContain('not within the band');
      }
    });
  });
  it('the reduction ratio is marked as not held out wherever the document says so, and every other verdict as held out', () => {
    for (const [i, p] of run.points.entries()) for (const q of CHART_QUANTITIES) {
      const cell = p.verdicts[SECOND_PAIR][q === 'p80' ? 'reduction_ratio' : q];
      const s = secondCaseSentence(run, i, q);
      if (cell.held_out) expect(s.en).not.toContain('not held out');
      else {
        expect(s.en).toContain('not held out: the open side was read from this product’s top size');
        expect(s.es).toContain('no reservado: el lado abierto se leyó del tamaño máximo de este producto');
      }
    }
    const flipped = copy();
    flipped.points[0].verdicts[SECOND_PAIR].throughput.held_out = false;
    expect(secondCaseSentence(flipped as DemRun, 0, 'throughput').en).toContain('not held out');
    const s = secondCaseSummary(run);
    expect(s.en).toContain(secondCaseName(run).en);
    expect(s.en).toContain(`${secondCaseCounts(run).heldOut} of them are held out`);
    expect(s.es).toContain('no se suman');
    expect(`${s.en}${s.es}`).not.toMatch(AGREEMENT);
    // a quantity named inside a sentence keeps the case of its symbols: F80/P80, never f80/p80
    for (const q of run.second_case.informed) {
      const symbols = QUANTITY_NAME[q].en.match(/[A-Z]\d+(?:\/[A-Z]\d+)*/g) ?? [];
      for (const sym of symbols) {
        expect(s.en).toContain(sym);
        expect(s.es).toContain(sym);
      }
    }
    expect(`${s.en}${s.es}`).not.toMatch(/\b[fp]\d{2}\b/);
  });
  it('adversarial: a calibration run that did not complete: its mark is absent with its reason in words, its verdicts say not compared, and nothing of the product’s case moves', () => {
    const d = plantStop(copy(), 1, 'second_case') as DemRun;
    for (const q of CHART_QUANTITIES) {
      const a = comparisonSeries(d, q).points[1].second_case;
      if (q === 'p80') {
        expect(a.stopped).toBe(true);
        expect(a.reason!.en).toContain('before the stop');
      } else {
        expect(a.value).toBeNull();
        expect(a.lo).toBeNull();
        expect(a.reason!.en).toContain('the calibration run did not complete (it stopped during stroke 7)');
        expect(a.reason!.es).toContain('la corrida de la calibración no se completó (se detuvo durante el golpe 7)');
      }
      const note = noValueNote(comparisonSeries(d, q), plain);
      if (q !== 'p80') {
        // the note names the calibration once and every point at which it states no value: the planted one, beside any the document
        // itself already holds (a calibration run of the document may not have completed)
        expect(note!.en).toContain(`${secondCaseName(d, true).en} at `);
        const without = d.points.filter((p) => comparisonSeries(d, q).points[d.points.indexOf(p)].second_case.value === null);
        expect(without).toContain(d.points[1]);
        for (const p of without) expect(note!.en).toContain(`${feedClassText(p.feed_class, plain)} mm`);
      }
      for (const side of ['measurement', 'simulation', 'population_balance'] as const) expect(comparisonSeries(d, q).points.map((p) => p[side])).toEqual(comparisonSeries(run, q).points.map((p) => p[side]));
      expect(nearerSentence(d, 1, q)).toEqual(nearerSentence(run, 1, q));
    }
    for (const r of secondCaseRows(d.points[1])) {
      expect(r.state).toBe('not-compared');
      expect(r.basis!.en).toContain('the calibration run did not complete');
    }
    const s = secondCaseSentence(d, 1, 'throughput');
    expect(s.en).toContain('states no value to compare');
    expect(s.en).not.toMatch(AGREEMENT);
    expect(verdictCounts(d)).toEqual(verdictCounts(run));
    expect(verdictRows(d.points[1])).toEqual(verdictRows(run.points[1]));
    expect(pointCallouts(d.points[1])).toEqual(pointCallouts(run.points[1]));
  });
  it('comparisonSeries gives every point a fourth mark, the second case’s, built like the particle simulation’s, from its own block', () => {
    for (const q of CHART_QUANTITIES) {
      const s = comparisonSeries(run, q);
      expect(s.calibration).toEqual(secondCaseName(run, true));
      s.points.forEach((pt, i) => {
        const sc = run.points[i].second_case;
        const v = q === 'throughput' ? sc.throughput_kg_h : q === 'net_power' ? sc.net_power_kw : sc.p80_mm;
        expect(pt.second_case.value).toBe(v);
        if (q !== 'p80') {
          const se = q === 'throughput' ? sc.throughput_se_kg_h : sc.net_power_se_kw;
          if (v !== null && se !== null) {
            expect(pt.second_case.lo!).toBeCloseTo(v - se, 9);
            expect(pt.second_case.hi!).toBeCloseTo(v + se, 9);
          }
        }
        if (pt.second_case.value === null) expect(pt.second_case.reason).not.toBeNull();
      });
    }
    const d = copy();
    d.points[2].second_case.throughput_kg_h = 4321;
    expect(comparisonSeries(d as DemRun, 'throughput').points[2].second_case.value).toBe(4321);
  });
});

describe('DM-014: the model of each case, the rules and the limits are the document’s', () => {
  it('modelRows equals the document key by key and flags exactly the rows whose two values differ', () => {
    const rows = modelRows(run);
    expect(rows.map((r) => r.id)).toEqual(['package_settings', 'contact', 'retained_load_fraction', 'failure_overlap', 'throw_mm', 'open_side_mm', 'nip_angle_deg', 'feed', 'feed_level', 'feed_rate', 'rolling_law', 'time_step_s', 'service_interval_s']);
    const a = run.model;
    const b = run.second_case.model;
    const by = (id: string) => rows.find((r) => r.id === id)!;
    expect(by('package_settings').product.raw).toBe(a.package_settings);
    expect(by('package_settings').calibration.raw).toBe(b.package_settings);
    expect(by('package_settings').product.code).toBe(true);
    expect(by('contact').product.raw).toEqual(a.contact);
    expect(by('contact').calibration.quoted).toEqual([b.contact.source]);
    expect(by('contact').product.text.en).toContain(plain(a.contact.e_star_ore_steel_pa / 1e9, { digits: 3 }));
    expect(by('contact').product.text.en).toContain(plain(a.contact.e_star_ore_ore_pa / 1e9, { digits: 3 }));
    expect(by('failure_overlap').product.text.en).toContain(plain(a.failure_overlap.value * 100, { digits: 3 }));
    expect(by('failure_overlap').product.text.en).toContain(`${a.failure_overlap.n_tests} tests`);
    expect(by('failure_overlap').product.quoted).toEqual([a.failure_overlap.source, a.failure_overlap.assumption]);
    expect(by('throw_mm').calibration.text.en).toBe(`${plain(b.throw_mm, { digits: 3 })} mm`);
    expect(by('open_side_mm').product.text.es).toBe(`${plain(a.open_side_mm, { digits: 3 })} mm`);
    expect(by('nip_angle_deg').product.raw).toBe(a.nip_angle_deg);
    expect(by('time_step_s').product.raw).toBe(a.time_step_s);
    expect(by('rolling_law').product.raw).toBe(a.rolling_law);
    expect(by('rolling_law').product.quoted).toEqual([a.rolling_law_source]);
    expect(by('service_interval_s').calibration.raw).toBe(b.service_interval_s);
    const differing = (id: 'package_settings' | 'contact' | 'failure_overlap' | 'throw_mm' | 'open_side_mm' | 'nip_angle_deg' | 'time_step_s' | 'service_interval_s') => JSON.stringify(a[id]) !== JSON.stringify(b[id]);
    for (const id of ['package_settings', 'contact', 'failure_overlap', 'throw_mm', 'open_side_mm', 'nip_angle_deg', 'time_step_s', 'service_interval_s'] as const) expect(by(id).differs, id).toBe(differing(id));
    expect(by('retained_load_fraction').differs).toBe(a.retained_load_fraction !== b.retained_load_fraction || a.retained_load_source !== b.retained_load_source);
    // planted: two equal models flag nothing; one changed value flags that row alone
    const eq = copy();
    eq.second_case.model = JSON.parse(JSON.stringify(eq.model));
    expect(modelRows(eq as DemRun).filter((r) => r.differs)).toEqual([]);
    const one = JSON.parse(JSON.stringify(eq)) as Mutable<DemRun>;
    one.second_case.model.nip_angle_deg = one.model.nip_angle_deg + 3;
    expect(modelRows(one as DemRun).filter((r) => r.differs).map((r) => r.id)).toEqual(['nip_angle_deg']);
    const two = JSON.parse(JSON.stringify(eq)) as Mutable<DemRun>;
    two.second_case.model.failure_overlap.n_tests += 1;
    expect(modelRows(two as DemRun).filter((r) => r.differs).map((r) => r.id)).toEqual(['failure_overlap']);
  });
  it('ruleRows gives the five counters of each of a point’s two runs, from the breakage blocks', () => {
    for (const p of run.points) {
      const rows = ruleRows(p);
      expect(rows.map((r) => r.id)).toEqual(['kept_load', 'kept_load_energy_j', 'forced_breaks', 'forced_fines', 'forced_refused']);
      for (const r of rows) {
        expect(r.product).toBe(p.simulation.breakage[r.id]);
        expect(r.calibration).toBe(p.second_case.breakage[r.id]);
        expect(r.name.en.length).toBeGreaterThan(0);
        expect(r.name.es).not.toBe(r.name.en);
      }
      expect(rows.find((r) => r.id === 'kept_load_energy_j')!.unit.en).toBe('J');
    }
    const d = copy();
    d.points[0].second_case.breakage.forced_breaks = 4242;
    expect(ruleRows(d.points[0] as DemPoint).find((r) => r.id === 'forced_breaks')!.calibration).toBe(4242);
  });
  it('adversarial: limitRows covers every code of the schema’s enumeration with a sentence in both languages, and keeps the document’s source', () => {
    const codes = schema.$defs.limit.properties.code.enum;
    expect(Object.keys(LIMIT_SENTENCE).sort()).toEqual([...codes].sort());
    for (const c of codes) {
      const t = LIMIT_SENTENCE[c as keyof typeof LIMIT_SENTENCE];
      expect(t.en.length).toBeGreaterThan(20);
      expect(t.es.length).toBeGreaterThan(20);
      expect(t.es).not.toBe(t.en);
      expect(`${t.en} ${t.es}`).not.toMatch(/\b(classical|state of the art|SOTA|beyond|tier)\b/i);
    }
    const rows = limitRows(run);
    expect(rows.map((r) => r.code)).toEqual(run.limits.map((l) => l.code));
    rows.forEach((r, i) => {
      expect(r.source).toBe(run.limits[i].source);
      expect(r.sentence).toBe(LIMIT_SENTENCE[r.code]);
    });
    // D2-1: the simulation feeds by level, one layer at a time; the third case's throughput is a setting; no sentence says the batch is fed at once or the chamber choked
    expect(LIMIT_SENTENCE.feed_protocol_not_stated.en).toContain('one layer of spheres at a time');
    expect(LIMIT_SENTENCE.feed_protocol_not_stated.en).toContain('a setting and not a result');
    expect(LIMIT_SENTENCE.feed_protocol_not_stated.es).toContain('una capa de esferas a la vez');
    expect(LIMIT_SENTENCE.feed_protocol_not_stated.en).not.toMatch(/at once|choked/i);
    expect(LIMIT_SENTENCE.feed_protocol_not_stated.es).not.toMatch(/de una vez|atorad/i);
    expect(LIMIT_SENTENCE.plates_toothed_modelled_flat.en).toContain('flat');
  });
  it('adversarial: says that the rolling resistance of the runs depends on the time step while the package is older than 0.12.0, and stops saying it after', () => {
    const at = (version: string) => rollingNote({ ...run, package: { ...run.package, version } } as DemRun);
    for (const version of ['0.9.1', '0.11.0', '0.11.12']) {
      const note = at(version)!;
      expect(note.en).toContain(`crushdem ${version}`);
      expect(note.es).toContain(`crushdem ${version}`);
      expect(note.en).toMatch(/time step/);
      expect(note.es).toMatch(/paso de tiempo/);
      expect(`${note.en} ${note.es}`).not.toMatch(/\b(classical|state of the art|SOTA|beyond|tier|decision)\b/i);
    }
    for (const version of ['0.12.0', '0.13.2', '1.0.0']) expect(at(version)).toBeNull();
  });
  it('the source of the view types no value of a model: no modulus, failure overlap, retained fraction, throw, open side or nip angle of either case as a literal', () => {
    const found = (src: string): string[] => {
      const code = src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
      const wanted = new Map<number, string>();
      for (const m of [run.model, run.second_case.model]) {
        wanted.set(m.contact.e_star_ore_steel_pa, 'modulus');
        wanted.set(m.contact.e_star_ore_ore_pa, 'modulus');
        wanted.set(m.contact.e_star_ore_steel_pa / 1e9, 'modulus');
        wanted.set(m.contact.e_star_ore_ore_pa / 1e9, 'modulus');
        wanted.set(m.failure_overlap.value, 'failure overlap');
        wanted.set(m.failure_overlap.value * 100, 'failure overlap');
        if (m.retained_load_fraction !== Math.round(m.retained_load_fraction)) wanted.set(m.retained_load_fraction, 'retained fraction');
        wanted.set(m.throw_mm, 'throw');
        wanted.set(m.open_side_mm, 'open side');
        wanted.set(m.nip_angle_deg, 'nip angle');
      }
      const out: string[] = [];
      code.split('\n').forEach((line, n) => {
        for (const tok of line.matchAll(/(?<![\w.])\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w.])/g)) {
          const v = Number(tok[0]);
          const name = wanted.get(v);
          if (name === undefined) continue;
          // a whole number (a 10 mm scale bar, a margin) is a model value only on a line that names the model
          if (Number.isInteger(v) && !/throw|nip|open|oss|css|modulus|overlap/i.test(line)) continue;
          out.push(`${name} ${tok[0]} on line ${n + 1}`);
        }
      });
      return out;
    };
    for (const file of ['demModel.ts', 'dem.tsx', 'demReplay.tsx']) expect(found(readFileSync(new URL(`./${file}`, import.meta.url), 'utf8')), file).toEqual([]);
    // the scan finds a planted literal of each kind
    expect(found(`const open = ${run.model.open_side_mm};`)).toHaveLength(1);
    expect(found(`const modulus = ${run.model.contact.e_star_ore_steel_pa};`)).toHaveLength(1);
    expect(found(`const f = ${run.model.failure_overlap.value};`)).toHaveLength(1);
    expect(found(`const t = ${run.second_case.model.throw_mm};`)).toHaveLength(1);
    expect(found(`const fine = ${run.model.open_side_mm}; // a comment ${run.model.throw_mm}`)).toHaveLength(1);
  });
});

describe('B1: what a screen reader gets for the comparison charts and the distribution', () => {
  for (const lang of ['en', 'es'] as const) {
    for (const q of CHART_QUANTITIES) {
      it(`${q} (${lang}): one row per feed class, a column per side drawn, every cell the value drawn or the reason, extremes over every series`, () => {
        const s = comparisonSeries(run, q, plain);
        const r = comparisonReader(s, plain, lang);
        // rows are the feed classes of the document, never a drawing offset
        expect(r.rows.map((x) => x[0])).toEqual(run.points.map((p) => `${feedClassText(p.feed_class, plain)} mm`));
        // a column per side with a value somewhere, in the chart's order
        const sides = (['measurement', 'simulation', 'population_balance', 'second_case', 'third_case'] as const).filter((side) => s.points.some((p) => p[side].value !== null));
        const paper = s.points.some((p) => p.paper !== null);
        expect(r.head.length).toBe(1 + sides.length + (paper ? 1 : 0));
        expect(r.rows.every((x) => x.length === r.head.length)).toBe(true);
        // each cell holds the number the chart draws (to three digits) with the unit, or the side's reason in words
        s.points.forEach((p, i) => {
          sides.forEach((side, k) => {
            const cell = r.rows[i][1 + k];
            const m = p[side];
            if (m.value !== null) expect(cell).toContain(`${plain(m.value, { digits: 3 })} ${s.unit[lang]}`);
            else expect(cell).toBe(m.reason ? m.reason[lang] : lang === 'es' ? 'sin valor' : 'no value');
          });
        });
        // the extremes are taken over every value any series draws, with the side and the feed class named
        const all = s.points.flatMap((p) => [p.measurement.value, p.simulation.value, p.population_balance.value, p.second_case.value, p.third_case.value, p.paper?.value ?? null]).filter((v): v is number => v !== null);
        expect(r.lowest.value).toBe(Math.min(...all));
        expect(r.highest.value).toBe(Math.max(...all));
        expect(r.summary).toContain(plain(Math.max(...all), { digits: 3 }));
        expect(r.summary).toContain(r.highest.side);
        expect(r.summary).toContain(r.highest.at);
        expect(r.summary).toContain(plain(Math.min(...all), { digits: 3 }));
        expect(r.summary).not.toMatch(/\b\d\.\d{2}\b(?! ?(mm|kW|kg))/); // no offset such as 0.83 or 2.34 stands as a row or an x
      });
    }
  }
  it('adversarial: a stopped calibration keeps its reason in its cell and a side with no value anywhere has no column', () => {
    const d = copy();
    plantStop(d, 1, 'second_case');
    const s = comparisonSeries(d as DemRun, 'throughput', plain);
    const r = comparisonReader(s, plain, 'en');
    const col = r.head.findIndex((h) => h.startsWith('Calibration (open side'));
    expect(r.rows[1][col]).toBe(s.points[1].second_case.reason!.en);
    for (const p of d.points) {
      p.second_case.throughput_kg_h = null;
    }
    const gone = comparisonReader(comparisonSeries(d as DemRun, 'throughput', plain), plain, 'en');
    expect(gone.head.some((h) => h.startsWith('Calibration (open side'))).toBe(false);
    expect(gone.head.some((h) => h.startsWith('Calibration (fed at the measured throughput)'))).toBe(true);
  });
  it('the size distribution: a row per sieve size with a column per curve, extremes over every curve', () => {
    for (const lang of ['en', 'es'] as const) {
      const p = run.points[0];
      const d = distributionOf(run, p);
      const r = distributionReader(run, p, plain, lang);
      const sizes = [...new Set([...d.sieves, ...d.measured.sieves])].sort((a, b) => a - b);
      expect(r.rows.map((x) => x[0])).toEqual(sizes.map((x) => `${plain(x, { digits: 3 })} mm`));
      const all = [...d.measured.passing, ...d.simulation, ...d.populationBalance, ...d.populationBalanceLow, ...d.populationBalanceHigh, ...d.secondCase].filter((v): v is number => v !== null);
      expect(r.lowest.value).toBe(Math.min(...all));
      expect(r.highest.value).toBe(Math.max(...all));
      expect(r.summary).toContain(r.lowest.side);
      expect(r.rows.every((x) => x.length === r.head.length)).toBe(true);
    }
  });
});

describe('M3: what the calibration read from the measured product', () => {
  it('the observation is the document’s: the quantity in words, the sieve and the source as written, in both languages', () => {
    const o = calibrationObservation(run, plain);
    expect(o.sieve).toBe(plain(run.second_case.observation.sieve_mm, { digits: 3 }));
    expect(o.source).toBe(run.second_case.observation.source);
    for (const lang of ['en', 'es'] as const) {
      expect(o.quantity[lang].length).toBeGreaterThan(10);
      expect(o.text[lang]).toContain(`${o.sieve} mm`);
    }
    expect(o.quantity.es).not.toBe(o.quantity.en);
  });
  it('adversarial: another observation in a copy moves the sieve and the source, nothing is typed in the model', () => {
    const d = copy();
    d.second_case.observation.sieve_mm = 9.5;
    d.second_case.observation.source = 'planted: another paper, Fig. 1';
    const o = calibrationObservation(d as DemRun, plain);
    expect(o.sieve).toBe('9.5');
    expect(o.source).toBe('planted: another paper, Fig. 1');
  });
});

describe('the minor findings of the review of 2026-12-02, in the model', () => {
  it('m1: the sentence that counts the decisions says it counts those of the product’s case at the three points, with the count as before', () => {
    const c = verdictCounts(run);
    expect(verdictSummary(run).en).toContain(`Of the ${c.total} verdicts of the product’s case at the three points`);
    expect(verdictSummary(run).es).toContain(`De los ${c.total} veredictos del caso del producto en los tres puntos`);
    expect(c.total).toBe(run.points.length * 9);
  });
  it('m2: no parenthesis about earlier attempts when the run had one attempt, and the count when it had more', () => {
    const one = run.points.find((p) => p.simulation.status === 'complete' && p.simulation.attempts.length === 1);
    if (one) {
      const t = runStatusText(one.simulation, plain);
      expect(t.en).not.toMatch(/attempt|limits tried/);
      expect(t.es).not.toMatch(/intento|límites anteriores/);
    }
    const d = copy();
    const p = d.points.find((q) => q.simulation.status === 'complete')!;
    p.simulation.attempts.unshift(JSON.parse(JSON.stringify(p.simulation.attempts[0])));
    const t = runStatusText(p.simulation as DemPoint['simulation'], plain);
    expect(t.en).toContain('1 attempt before it');
    expect(t.es).toContain('1 intento previo');
    p.simulation.attempts.unshift(JSON.parse(JSON.stringify(p.simulation.attempts[0])));
    expect(runStatusText(p.simulation as DemPoint['simulation'], plain).en).toContain('2 attempts before it');
  });
  it('m3: the calibration’s note says its bars only for the quantities whose chart draws them (throughput and net power)', () => {
    for (const q of CHART_QUANTITIES) {
      const n = calibrationNote(run, q, plain);
      const has = /standard error/.test(n.en);
      expect(has).toBe(q !== 'p80');
      expect(/error estándar/.test(n.es)).toBe(q !== 'p80');
      expect(n.en).toContain('calibration');
    }
  });
  it('adversarial: m4: a verdict that is not met and not resolved says so in the sentence and the callout; a resolved one does not', () => {
    const d = copy();
    const cell = (pair: string) => (d.points[0].verdicts as never as Record<string, Record<string, { verdict: string; resolved: boolean | null }>>)[pair].net_power;
    Object.assign(cell('simulation_vs_measured'), { verdict: 'not met', resolved: false });
    Object.assign(cell(SECOND_PAIR), { verdict: 'not met', resolved: false });
    const dd = d as DemRun;
    expect(nearerSentence(dd, 0, 'net_power', plain).en).toContain('not within the band, not resolved by the package’s rule');
    expect(nearerSentence(dd, 0, 'net_power', plain).es).toContain('fuera de la banda, sin resolver por la regla del paquete');
    expect(secondCaseSentence(dd, 0, 'net_power', plain).en).toContain('not within the band, not resolved by the package’s rule');
    const callout = pointCallouts(dd.points[0]).find((c) => c.id === 'net_power')!;
    expect(calloutSource(callout, plain).en).toContain('not resolved by the package’s rule');
    expect(calloutSource(callout, plain).es).toContain('sin resolver por la regla del paquete');
    Object.assign(cell('simulation_vs_measured'), { verdict: 'not met', resolved: true });
    expect(nearerSentence(dd, 0, 'net_power', plain).en).not.toContain('not resolved');
    expect(calloutSource(pointCallouts(dd.points[0]).find((c) => c.id === 'net_power')!, plain).en).not.toContain('not resolved');
  });
  it('m5: the counters of a run that did not complete say up to its stop at stroke N', () => {
    const d = copy();
    plantStop(d, 0, 'second_case');
    const stops = ruleStops(d.points[0] as DemPoint);
    expect(stops.calibration).toEqual({ stroke: 7 });
    expect(stops.product).toBeNull();
    expect(stopClause({ stroke: 7 }).en).toBe('up to its stop at stroke 7');
    expect(stopClause({ stroke: 7 }).es).toBe('hasta su detención en el golpe 7');
  });
  it('m10: the point buttons say the state of both cases when they differ', () => {
    for (const lang of ['en', 'es'] as const) {
      for (const p of run.points) {
        const t = pointButtonText(p, plain)[lang];
        const a = runStateText(p.simulation, true)[lang];
        const b = runStateText(p.second_case, true)[lang];
        const c = runStateText(p.third_case, true)[lang];
        expect(t).toContain(a);
        if (a !== b) expect(t).toContain(b);
        if (a === b && a === c) expect(t).not.toMatch(/calibration|calibración/);
        if (a !== b || a !== c) expect(t).toMatch(/calibration|calibración/);
      }
    }
    const d = copy();
    plantStop(d, 1, 'second_case');
    expect(pointButtonText(d.points[1] as DemPoint, plain).en).toBe(`${feedClassText(d.points[1].feed_class, plain)} mm: complete; calibration stopped`);
    plantStop(d, 1, 'simulation');
    expect(pointButtonText(d.points[1] as DemPoint, plain).en).toContain('stopped');
    expect(pointButtonText(d.points[1] as DemPoint, plain).en).toBe(`${feedClassText(d.points[1].feed_class, plain)} mm: stopped; calibration fed at the measured throughput complete`);
    plantStop(d, 1, 'third_case');
    expect(pointButtonText(d.points[1] as DemPoint, plain).en).not.toContain('calibration');
  });
  it('adversarial: m7: a document baked by another version than the build says so, in both languages; the build’s own version says nothing', () => {
    expect(staleBakeNote(run, run.engine_version)).toBeNull();
    // another version than the document's, made from it (no version is written in code: check_version_coherence)
    const other = run.engine_version.replace(/\d$/, (c) => String((Number(c) + 1) % 10));
    expect(other).not.toBe(run.engine_version);
    const n = staleBakeNote(run, other)!;
    expect(n.en).toBe(`Stale bake: Baked by ${run.engine_version}; the product is ${other}.`);
    expect(n.es).toBe(`Generación desactualizada: Generado por ${run.engine_version}; el producto es ${other}.`);
    const d = copy();
    d.engine_version = '0.0.1';
    expect(staleBakeNote(d as DemRun, run.engine_version)!.en).toContain('Baked by 0.0.1');
  });
});

// ----------------------------------------------------------------------------------------------------------------------------------
// c8: the marks and curves the view draws itself, the readouts, the key, and the findings N3, N4 and the residue of m4.
// ----------------------------------------------------------------------------------------------------------------------------------
import { capitalised, comparisonKey, comparisonReadout, comparisonSlot, distributionChart, distributionCurves, distributionKey, distributionReadout, distributionSlot, PAIRS, PAPER_NAME, QUANTITIES as QUANTITIES3, SIDE_NAME as SIDE_NAME_C8, STOP_WORDS, type KeyEntry } from './demModel';

type Text2 = { en: string; es: string };
const es = (v: number, o?: { decimals?: number; digits?: number }) => (o?.decimals !== undefined ? v.toFixed(o.decimals) : String(Number(v.toPrecision(o?.digits ?? 3)))).replace('.', ',');

/** A copy of the document whose 27 verdicts of the product's case are planted: the first `met` of them met, then `notMet` not met, then `notCompared` not compared. */
function plantProductVerdicts(counts: { met: number; notMet: number; notCompared: number }): DemRun {
  const d = copy();
  const order: ('met' | 'not met' | 'not compared')[] = [...Array(counts.met).fill('met'), ...Array(counts.notMet).fill('not met'), ...Array(counts.notCompared).fill('not compared')];
  let k = 0;
  for (const p of d.points)
    for (const pair of PAIRS)
      for (const q of QUANTITIES3) {
        const verdict = order[k++];
        Object.assign(p.verdicts[pair][q], { verdict, resolved: verdict === 'met' ? true : null, basis: verdict === 'not compared' ? 'run_incomplete' : null });
      }
  return d as DemRun;
}
const totalVerdicts = run.points.length * PAIRS.length * QUANTITIES3.length;
const calibrationVerdicts = run.points.length * QUANTITIES3.length;

describe('N3: the Spanish sentences that count decisions agree with the count', () => {
  const word = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;
  for (const [met, notMet, notCompared] of [
    [0, totalVerdicts - 1, 1],
    [1, totalVerdicts - 2, 1],
    [2, totalVerdicts - 3, 1],
    [totalVerdicts - 1, 1, 0],
    [totalVerdicts - 2, 1, 1],
  ]) {
    it(`the product's case at ${met} met, ${notMet} not met and ${notCompared} not compared`, () => {
      const s = verdictSummary(plantProductVerdicts({ met, notMet, notCompared }));
      expect(s.es).toContain(`${word(met, 'se cumple', 'se cumplen')}, ${word(notMet, 'no se cumple', 'no se cumplen')} y ${word(notCompared, 'no se compara', 'no se comparan')}`);
      expect(s.en).toContain(`${met} met, ${notMet} not met and ${notCompared} not compared`);
    });
  }
  for (const k of [0, 1, 2]) {
    it(`the calibration's own counts at ${k} met`, () => {
      const d = copy();
      let n = 0;
      for (const p of d.points)
        for (const q of QS) {
          const verdict = n++ < k ? 'met' : 'not met';
          Object.assign(p.verdicts[SECOND_PAIR][q], { verdict, resolved: verdict === 'met' ? true : null, basis: null, held_out: true });
        }
      const s = secondCaseSummary(d as DemRun, plain);
      expect(s.es).toContain(`${word(k, 'se cumple', 'se cumplen')}, ${word(calibrationVerdicts - k, 'no se cumple', 'no se cumplen')}`);
      expect(s.es).toContain(`${calibrationVerdicts} de ellos son reservados`);
    });
  }
  it('one held out is "1 de ellos es reservado"', () => {
    const d = copy();
    for (const p of d.points) for (const q of QS) p.verdicts[SECOND_PAIR][q].held_out = false;
    d.points[0].verdicts[SECOND_PAIR].throughput.held_out = true;
    expect(secondCaseSummary(d as DemRun, plain).es).toContain('1 de ellos es reservado');
  });
});

describe('N4: a cell of a reader table without a value gives the side’s reason in words', () => {
  for (const lang of ['en', 'es'] as const) {
    it(`the distribution (${lang}): the particle simulation below its smallest sphere, a side with no curve, and the stop clause in a header`, () => {
      const p = run.points[okIndex];
      const r = distributionReader(run, p, plain, lang);
      const d = distributionOf(run, p);
      const prefix = lang === 'es' ? 'Simulación de partículas' : 'Particle simulation';
      const col = r.head.findIndex((h) => h.toLowerCase().startsWith(prefix.toLowerCase()));
      const below = d.simulation.findIndex((v) => v === null);
      expect(below).toBeGreaterThanOrEqual(0);
      const cell = r.rows[below][col];
      expect(cell).not.toMatch(/^(no value|sin valor)$/);
      expect(cell).toContain(plain(run.settings.minimum_sphere_mm, { digits: 2 }));
      const gone = copy();
      (gone.points[okIndex].simulation as { product: unknown }).product = null;
      const rg = distributionReader(gone as DemRun, gone.points[okIndex] as DemPoint, plain, lang);
      for (const row of rg.rows) {
        expect(row[col]).not.toMatch(/^(no value|sin valor)$/);
        expect(row[col].length).toBeGreaterThan(12);
      }
      const stop = copy();
      plantStop(stop, okIndex, 'second_case');
      const st = distributionReader(stop as DemRun, stop.points[okIndex] as DemPoint, plain, lang);
      const mass = plain(finalAttemptOf(stop.points[okIndex].second_case as DemPoint['second_case']).mass_passed_kg, { digits: 3 });
      const head = st.head.find((h) => h.startsWith(lang === 'es' ? 'Calibración' : 'Calibration'))!;
      expect(head).toContain(`${mass} kg`);
      expect(head).toContain(lang === 'es' ? 'antes de la detención' : 'before the stop');
    });
    it(`the comparison reader (${lang}): the paper's column at a point without it says why`, () => {
      const s = comparisonSeries(run, 'throughput', plain);
      expect(s.points.some((p) => p.paper !== null) && s.points.some((p) => p.paper === null)).toBe(true);
      const r = comparisonReader(s, plain, lang);
      const col = r.head.length - 1;
      s.points.forEach((p, i) => {
        if (p.paper === null) {
          expect(r.rows[i][col]).not.toMatch(/^(no value|sin valor)$/);
          expect(r.rows[i][col]).toMatch(lang === 'es' ? /artículo/ : /paper/);
        }
      });
    });
  }
});

describe('the residue of m4: the takeaway says a decision not met and not resolved is not resolved by the package’s rule', () => {
  it('adversarial: planted unresolved not met says so in both languages; a resolved one does not', () => {
    const d = copy();
    const cell = d.points[okIndex].verdicts.simulation_vs_measured.net_power;
    Object.assign(cell, { verdict: 'not met', resolved: false });
    const t = takeaway(d.points[okIndex] as DemPoint, run.bands, plain);
    expect(t.en).toContain('not resolved by the package’s rule');
    expect(t.es).toContain('sin resolver por la regla del paquete');
    expect((t.en.match(/not resolved by the package’s rule/g) ?? []).length).toBe(1);
    Object.assign(cell, { verdict: 'not met', resolved: true });
    expect(takeaway(d.points[okIndex] as DemPoint, run.bands, plain).en).not.toContain('not resolved');
  });
});

describe('N1: every side of a chart has a shape of its own, in the key and in the plot', () => {
  const sig = (e: KeyEntry) => `${e.shape}|${(e.dash ?? []).join(',')}`;
  it('the comparison key: the measurement a square, the population balance a triangle, the paper a diamond, no two entries alike, in any state', () => {
    for (const q of CHART_QUANTITIES) {
      const d = copy();
      plantStop(d, 0, 'second_case');
      plantStop(d, 0, 'simulation');
      for (const doc of [run, d as DemRun]) {
        const key = comparisonKey(comparisonSeries(doc, q, plain));
        const shape = (id: string) => key.find((e) => e.id === id)?.shape;
        expect(shape('measurement')).toBe('square');
        // a side that states no value anywhere in this chart (the population balance's net power) is not drawn and has no entry
        if (key.some((e) => e.id === 'population-balance')) expect(shape('population-balance')).toBe('triangle');
        else expect(comparisonSeries(doc, q, plain).points.every((p) => p.population_balance.value === null)).toBe(true);
        if (key.some((e) => e.id === 'paper')) expect(shape('paper')).toBe('diamond');
        expect(shape('simulation') ?? 'disc').toBe('disc');
        expect(new Set(key.map(sig)).size).toBe(key.length);
        expect(new Set(key.map((e) => e.shape)).size).toBe(key.length);
      }
    }
  });
  it('the distribution curves carry the patterns of the design and the measured sieves are squares', () => {
    const p = run.points[okIndex];
    const curves = distributionCurves(run, p, plain);
    const by = (id: string) => curves.find((c) => c.id === id)!;
    expect(curves.map((c) => c.id)).toEqual(['simulation', 'pb', 'pb-low', 'pb-high', 'second-case', 'third-case']);
    expect(by('third-case').dash).toEqual([12, 3, 2, 3, 2, 3]);
    expect(by('third-case').color).toBe('--color-step-3');
    expect(by('pb').dash).toEqual([9, 4]);
    expect(by('pb').width).toBe(2.2);
    expect(by('pb-low').dash).toEqual([4, 3]);
    expect(by('pb-high').dash).toEqual([4, 3]);
    expect(by('pb-low').width).toBe(1.2);
    expect(by('second-case').dash).toEqual([8, 3, 2, 3]);
    expect(by('second-case').width).toBe(2.2);
    expect(by('simulation').dash).toBeUndefined();
    expect(by('simulation').width).toBe(2.2);
    const stopped = plantStop(copy(), okIndex, 'simulation') as DemRun;
    const sc = distributionCurves(stopped, stopped.points[okIndex], plain).find((c) => c.id === 'simulation')!;
    expect(sc.dash).toEqual([2, 4]);
    expect(sc.color).toBe('--color-fg-subtle');
    expect(sc.label.en).toContain('before the stop');
    const key = distributionKey(run, p, plain);
    expect(key[0]).toMatchObject({ id: 'measured', shape: 'square', color: '--color-fg' });
    expect(new Set(key.map(sig)).size).toBe(key.length);
    expect(key.map((e) => e.id)).toEqual(['measured', 'simulation', 'pb', 'pb-spread', 'second-case', 'third-case']);
  });
  it('the stopped particle simulation and the stopped calibration differ by pattern from each other and from the population balance', () => {
    const d = copy();
    plantStop(d, okIndex, 'simulation');
    plantStop(d, okIndex, 'second_case');
    const key = distributionKey(d as DemRun, d.points[okIndex] as DemPoint, plain);
    expect(new Set(key.map(sig)).size).toBe(key.length);
    expect(key.find((e) => e.id === 'simulation')!.dash).toEqual([2, 4]);
  });
});

describe('the chart x of the distribution and the one shell series', () => {
  it('x is the sorted union of the grid and the measured sieves; the measured series has a value where a sieve stands and null elsewhere; a sieve off the grid is kept and the curves are null there', () => {
    const p = run.points[okIndex];
    const c = distributionChart(run, p, plain);
    const d = distributionOf(run, p);
    expect(c.x).toEqual([...new Set([...d.sieves, ...d.measured.sieves])].sort((a, b) => a - b));
    c.x.forEach((x, i) => {
      const k = d.measured.sieves.indexOf(x);
      expect(c.measured[i]).toBe(k < 0 ? null : d.measured.passing[k]);
    });
    const off = copy();
    const q = off.points[okIndex];
    q.measured.product.sieves_mm.push(2.5 as never);
    q.measured.product.passing_pct.push(33 as never);
    const co = distributionChart(off as DemRun, q as DemPoint, plain);
    const at = co.x.indexOf(2.5);
    expect(at).toBeGreaterThanOrEqual(0);
    expect(co.measured[at]).toBe(33);
    expect(co.curves.every((cv) => cv.values[at] === null)).toBe(true);
    expect(co.curves.every((cv) => cv.values.length === co.x.length)).toBe(true);
  });
});

describe('R1: the shell’s readout is one short line, the view’s slot names the other sides at the position under the cursor', () => {
  for (const lang of ['en', 'es'] as const) {
    const f = lang === 'es' ? es : plain;
    const noValue = lang === 'es' ? 'sin valor' : 'no value';
    const measured = lang === 'es' ? 'medido' : 'measured';
    for (const q of CHART_QUANTITIES) {
      it(`${q} (${lang}): the shell’s line is the feed class and the measurement with its unit; the slot names every other side drawn there with its value or "${noValue}"`, () => {
        const d = copy();
        plantStop(d, 1, 'second_case');
        for (const doc of [run, d as DemRun]) {
          const s = comparisonSeries(doc, q, f);
          s.points.forEach((p, i) => {
            const unit = s.unit[lang];
            expect(comparisonReadout(s, i, f, lang)).toBe(`${feedClassText(p.feedClass, f)} mm: ${measured} ${f(p.measurement.value!, { digits: 3 })} ${unit}`);
            const all: [Text2, 'simulation' | 'population_balance' | 'second_case' | 'third_case'][] = [
              [SIDE_NAME_C8.simulation, 'simulation'],
              [SIDE_NAME_C8.population_balance, 'population_balance'],
              [s.calibration, 'second_case'],
              [s.thirdCalibration, 'third_case'],
            ];
            // the sides the chart draws: those that state a value at some feed class (a side with none anywhere is not drawn and has no column)
            const drawn = all.filter(([, side]) => s.points.some((q2) => q2[side].value !== null));
            expect(drawn.length).toBeGreaterThanOrEqual(2);
            const expected = drawn.map(([name, side]) => {
              const m = p[side];
              const word = capitalised(name[lang]);
              return m.value === null ? `${word}: ${noValue}` : `${word} ${f(m.value, { digits: 3 })} ${unit}${m.stopped ? ` (${STOP_WORDS[lang]})` : ''}${m.imposed ? ` (${IMPOSED_WORDS[lang]})` : ''}`;
            });
            // the paper's own simulation is a column wherever one point has it; a point without it says "no value"
            if (s.points.some((q2) => q2.paper !== null)) expected.push(p.paper ? `${PAPER_NAME[lang]} ${f(p.paper.value, { digits: 3 })} ${unit}` : `${PAPER_NAME[lang]}: ${noValue}`);
            expect(comparisonSlot(s, i, f, lang).split('; ')).toEqual(expected);
            // the measurement is read in the shell's line, so the slot never repeats it
            expect(comparisonSlot(s, i, f, lang)).not.toContain(capitalised(SIDE_NAME_C8.measurement[lang]));
          });
        }
      });
    }
    it(`the distribution (${lang}): the shell’s line is the size and the measured sieve (or says the size is not one); the slot has every curve that has a value there and none that has none, also with both runs stopped`, () => {
      const both = copy();
      plantStop(both, okIndex, 'simulation');
      plantStop(both, okIndex, 'second_case');
      for (const doc of [run, both as DemRun]) {
        for (const p of doc.points) {
          const c = distributionChart(doc, p, f);
          c.x.forEach((x, i) => {
            const size = `${f(x, { digits: 3 })} mm`;
            const v = c.measured[i];
            expect(distributionReadout(doc, p, i, f, lang)).toBe(v === null ? `${size}: ${lang === 'es' ? 'no es un tamiz medido' : 'not a measured sieve'}` : `${size}: ${measured} ${f(v, { digits: 3 })} %`);
            const expected = c.curves.flatMap((cv) => (cv.values[i] === null ? [] : [`${capitalised(cv.name[lang])}${cv.stopped ? `, ${STOP_WORDS[lang]}` : ''} ${f(cv.values[i] as number, { digits: 3 })} %`]));
            expect(distributionSlot(doc, p, i, f, lang).split('; ')).toEqual(expected.length ? expected : [noValue]);
          });
        }
      }
    });
  }
});

describe('N7: a side’s name starts with a capital letter wherever it begins a header of a reader table or an entry of a readout, with one function', () => {
  it('capitalised raises the first letter and keeps the rest, in both languages, and leaves an empty text alone', () => {
    expect(capitalised('particle simulation')).toBe('Particle simulation');
    expect(capitalised('simulación de partículas')).toBe('Simulación de partículas');
    expect(capitalised('Calibration (open side 13.2 mm)')).toBe('Calibration (open side 13.2 mm)');
    expect(capitalised('')).toBe('');
  });
  for (const lang of ['en', 'es'] as const) {
    it(`${lang}: every column header of the two reader tables starts with an upper-case letter and the summary still lists the sides in lower case`, () => {
      const f = lang === 'es' ? es : plain;
      const both = copy();
      plantStop(both, okIndex, 'second_case');
      for (const doc of [run, both as DemRun]) {
        for (const q of CHART_QUANTITIES) {
          const r = comparisonReader(comparisonSeries(doc, q, f), f, lang);
          for (const h of r.head) expect(h.charAt(0), h).toBe(h.charAt(0).toLocaleUpperCase());
          expect(r.summary).toContain(SIDE_NAME_C8.simulation[lang]);
        }
        const dr = distributionReader(doc, doc.points[okIndex], f, lang);
        for (const h of dr.head) expect(h.charAt(0), h).toBe(h.charAt(0).toLocaleUpperCase());
        expect(dr.summary).toContain(SIDE_NAME_C8.simulation[lang]);
      }
    });
  }
});

import { curveRuns, markOf } from './demModel';

describe('curveRuns: the pieces of a curve are cut at the rendered range and broken at a missing value', () => {
  const x = [1, 10, 100, 1000];
  it('a full view keeps every segment as one piece; a null splits it into two', () => {
    expect(curveRuns(x, [10, 20, 30, 40], [1, 1000], true)).toEqual([[{ x: 1, y: 10 }, { x: 10, y: 20 }, { x: 100, y: 30 }, { x: 1000, y: 40 }]]);
    expect(curveRuns(x, [10, 20, null, 40], [1, 1000], true)).toEqual([[{ x: 1, y: 10 }, { x: 10, y: 20 }]]);
    expect(curveRuns([1, 10, 100, 1000, 10000], [10, 20, null, 40, 50], [1, 10000], true)).toHaveLength(2);
  });
  it('a segment that leaves the range is cut where it crosses the edge, in the axis’s own scale, and never clamped to it', () => {
    // 10 to 100 rises 20 to 30 over one decade: at 31.6228 (half a decade) it stands at 25
    const runs = curveRuns(x, [10, 20, 30, 40], [1, Math.sqrt(10) * 10], true);
    expect(runs).toHaveLength(1);
    const last = runs[0][runs[0].length - 1];
    expect(last.x).toBeCloseTo(Math.sqrt(10) * 10, 9);
    expect(last.y).toBeCloseTo(25, 9);
    const left = curveRuns(x, [10, 20, 30, 40], [Math.sqrt(10), 1000], true);
    expect(left[0][0].x).toBeCloseTo(Math.sqrt(10), 9);
    expect(left[0][0].y).toBeCloseTo(15, 9);
    // a linear axis interpolates linearly
    expect(curveRuns([0, 10], [0, 100], [0, 5], false)).toEqual([[{ x: 0, y: 0 }, { x: 5, y: 50 }]]);
  });
  it('a segment wholly outside the range is dropped, and nothing of it is joined to the next piece', () => {
    expect(curveRuns(x, [10, 20, 30, 40], [2000, 3000], true)).toEqual([]);
    const inside = curveRuns(x, [10, 20, 30, 40], [20, 50], true);
    expect(inside).toHaveLength(1);
    expect(inside[0]).toHaveLength(2);
    for (const p of inside[0]) {
      expect(p.x).toBeGreaterThanOrEqual(20 - 1e-9);
      expect(p.x).toBeLessThanOrEqual(50 + 1e-9);
    }
  });
});

describe('markOf: the one place the plot and the key take a side’s shape and colour from', () => {
  it('every side has its own shape; a run that stopped has the mark of its product before the stop', () => {
    const shapes = (['measurement', 'simulation', 'population_balance', 'second_case', 'paper'] as const).map((s) => markOf(s).shape);
    expect(new Set(shapes).size).toBe(5);
    expect(markOf('simulation', true).shape).toBe('disc-bar');
    expect(markOf('second_case', true).shape).toBe('ring-cross');
    expect(markOf('simulation', true).color).not.toBe(markOf('simulation').color);
    expect(markOf('second_case', true).color).toBe(markOf('second_case').color);
    expect(markOf('measurement').color).toBe('--color-fg');
  });
});

describe('c8: the planted-document gates of the findings, with literal names for the validation rows', () => {
  const agree = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;
  it('adversarial: N3: the Spanish sentences that count decisions agree with the number at 0, 1 and 2 of each kind, through a copy of the document', () => {
    for (const k of [0, 1, 2]) {
      const only = plantProductVerdicts({ met: k, notMet: totalVerdicts - k - 1, notCompared: 1 });
      expect(verdictSummary(only).es).toContain(`${agree(k, 'se cumple', 'se cumplen')}, ${agree(totalVerdicts - k - 1, 'no se cumple', 'no se cumplen')} y 1 no se compara`);
      const none = plantProductVerdicts({ met: totalVerdicts - k - 1, notMet: k, notCompared: 1 });
      expect(verdictSummary(none).es).toContain(`${agree(totalVerdicts - k - 1, 'se cumple', 'se cumplen')}, ${agree(k, 'no se cumple', 'no se cumplen')} y 1 no se compara`);
    }
    expect(verdictSummary(plantProductVerdicts({ met: 3, notMet: 3, notCompared: totalVerdicts - 6 })).es).toContain('3 se cumplen, 3 no se cumplen y 21 no se comparan');
  });
  it('adversarial: N4: a reader cell with no value gives the side’s reason in words, and the calibration’s header of a stopped run carries the stop clause', () => {
    for (const lang of ['en', 'es'] as const) {
      const p = run.points[okIndex];
      const r = distributionReader(run, p, plain, lang);
      const cells = r.rows.flatMap((row) => row.slice(1));
      expect(cells.filter((c) => /^(no value|sin valor)$/.test(c))).toEqual([]);
      const stop = copy();
      plantStop(stop, okIndex, 'second_case');
      const st = distributionReader(stop as DemRun, stop.points[okIndex] as DemPoint, plain, lang);
      expect(st.head.find((h) => /^(Calibration|Calibración)/.test(h))).toContain(lang === 'es' ? 'antes de la detención' : 'before the stop');
    }
  });
  it('adversarial: the two readouts together name every side drawn at the position with the document’s value in the page’s number format, a side without a value says so, and no side the chart does not draw is named (a side absent, a stopped run, both stopped)', () => {
    const absent = copy();
    for (const p of absent.points) Object.assign(p.second_case, { throughput_kg_h: null, net_power_kw: null, p80_mm: null });
    const stopped = copy();
    plantStop(stopped, 1, 'second_case');
    const both = copy();
    plantStop(both, 1, 'second_case');
    plantStop(both, 1, 'simulation');
    for (const lang of ['en', 'es'] as const) {
      const f = lang === 'es' ? es : plain;
      const noValue = lang === 'es' ? 'sin valor' : 'no value';
      for (const doc of [run, absent as DemRun, stopped as DemRun, both as DemRun]) {
        for (const q of CHART_QUANTITIES) {
          const s = comparisonSeries(doc, q, f);
          const unit = s.unit[lang];
          s.points.forEach((p, i) => {
            const text = `${comparisonReadout(s, i, f, lang)}; ${comparisonSlot(s, i, f, lang)}`;
            for (const [name, side] of [[SIDE_NAME_C8.measurement, 'measurement'], [SIDE_NAME_C8.simulation, 'simulation'], [SIDE_NAME_C8.population_balance, 'population_balance'], [s.calibration, 'second_case']] as [Text2, 'measurement' | 'simulation' | 'population_balance' | 'second_case'][]) {
              const m = p[side];
              const drawn = s.points.some((q2) => q2[side].value !== null);
              if (m.value !== null) expect(text, `${side} value`).toContain(`${f(m.value, { digits: 3 })} ${unit}`);
              else if (drawn) expect(text, `${side} words`).toContain(`${capitalised(name[lang])}: ${noValue}`);
              else expect(text, `${side} not drawn`).not.toContain(capitalised(name[lang]));
            }
          });
        }
      }
    }
  });
  it('adversarial: the key and the curves give every side a shape and every line a pattern of its own, in a complete document and with both runs stopped', () => {
    const both = copy();
    plantStop(both, okIndex, 'simulation');
    plantStop(both, okIndex, 'second_case');
    for (const doc of [run, both as DemRun]) {
      const key = distributionKey(doc, doc.points[okIndex], plain);
      expect(new Set(key.map((e) => `${e.shape}|${(e.dash ?? []).join(',')}`)).size).toBe(key.length);
      for (const q of CHART_QUANTITIES) {
        const k = comparisonKey(comparisonSeries(doc, q, plain));
        expect(new Set(k.map((e) => e.shape)).size).toBe(k.length);
      }
    }
  });
});

import { settingLabelPlacement } from './demModel';

describe('m11: settingLabelPlacement: a setting mark’s label stands where it covers nothing, on a side of its line, whole or as its number', () => {
  const plot = { left: 20, top: 10, width: 400, height: 200 };
  const foot = plot.top + plot.height - 6;
  // the closed line stands at x 200: its label is 60 px wide whole and 20 px as its number
  const closed = { id: 'closed', x: 200, width: 60, shortWidth: 20, side: 'left' as const };
  type Spec = typeof closed | { id: string; x: number; width: number; shortWidth: number; side: 'left' | 'right' };
  const one = (curves: { x: number; y: number }[][], marks: { x: number; y: number; r: number }[] = [], spec: Spec = closed) => settingLabelPlacement([spec], curves, marks, plot)[spec.id];
  const wall = (x: number) => [[{ x, y: plot.top }, { x, y: plot.top + plot.height }]];
  it('stands at the foot of its default side, whole, when nothing is there', () => {
    expect(one([])).toEqual({ side: 'left', baseline: foot, short: false, covers: 0 });
    expect(one([], [], { ...closed, side: 'right' })).toEqual({ side: 'right', baseline: foot, short: false, covers: 0 });
  });
  it('adversarial: a curve that runs along the foot under the label lifts the label above it, clear of the curve, on the same side', () => {
    const low = [[{ x: 150, y: foot - 2 }, { x: 195, y: foot - 4 }]];
    const p = one(low);
    expect(p.side).toBe('left');
    expect(p.baseline).toBeLessThan(foot);
    // the box of the text about its baseline (10 px up, 3 px down, 2 px of margin) is above the curve
    expect(p.baseline + 3 + 2).toBeLessThan(foot - 4);
    expect(p.covers).toBe(0);
  });
  it('a curve beside the label, outside its span, does not move it', () => {
    const beside = [[{ x: 100, y: foot - 2 }, { x: 120, y: foot - 2 }]];
    expect(one(beside)).toEqual({ side: 'left', baseline: foot, short: false, covers: 0 });
  });
  it('a measured mark under the label lifts it', () => {
    const p = one([], [{ x: 170, y: foot - 3, r: 5 }]);
    expect(p.baseline).toBeLessThan(foot - 3 - 5 - 3);
    expect(p.covers).toBe(0);
  });
  it('adversarial: a curve through every height of the default side sends the label, whole, to the other side of its line', () => {
    expect(one(wall(170))).toEqual({ side: 'right', baseline: foot, short: false, covers: 0 });
    expect(one(wall(230), [], { ...closed, side: 'right' })).toEqual({ side: 'left', baseline: foot, short: false, covers: 0 });
  });
  it('adversarial: curves through every height of both sides shorten the label to its number, where it covers nothing (the 390 px case of the 16/13.2 mm point)', () => {
    const p = one([...wall(170), ...wall(225)]);
    expect(p).toEqual({ side: 'left', baseline: foot, short: true, covers: 0 });
    const right = one([...wall(170), ...wall(225)], [], { ...closed, side: 'right' });
    expect(right.short).toBe(true);
    expect(right.covers).toBe(0);
  });
  it('adversarial: when nothing is free even as a number the placement says how many things the label covers, so the rule of the browser fails it', () => {
    expect(one([...wall(190), ...wall(210)]).covers).toBeGreaterThan(0);
  });
  it('two labels whose spans overlap do not take the same height', () => {
    // the closed label stands right of x 200 (204 to 264 px), the open label left of x 280 (216 to 276 px): the spans overlap and neither contains the other's line
    const open = { id: 'open', x: 280, width: 60, shortWidth: 20, side: 'left' as const };
    const got = settingLabelPlacement([{ ...closed, side: 'right' }, open], [], [], plot);
    expect(got.closed.baseline).toBe(foot);
    expect(got.open.side).toBe('left');
    expect(got.open.baseline).toBeLessThan(foot - 10);
  });
  it('a label does not cross the line of the other mark', () => {
    const open = { id: 'open', x: 230, width: 60, shortWidth: 20, side: 'right' as const };
    const got = settingLabelPlacement([{ ...closed, side: 'right' }, open], [], [], plot);
    expect(got.closed.side).toBe('left');
  });
  it('a label stays inside the plot: a span that leaves it is not a free place', () => {
    const p = one([], [], { id: 'closed', x: 40, width: 60, shortWidth: 20, side: 'left' });
    expect(p.side).toBe('right');
    expect(p.covers).toBe(0);
  });
  it('never places a label above the plot', () => {
    const many = Array.from({ length: 40 }, (_, k) => [{ x: 90, y: plot.top + 5 * k }, { x: 270, y: plot.top + 5 * k }]);
    const p = one(many);
    expect(p.baseline - 10).toBeGreaterThanOrEqual(plot.top);
    expect(p.baseline).toBeLessThanOrEqual(foot);
  });
});

// ---------------------------------------------------------------------------------------------------------------------------------
// D2 of #119: the third case, a calibration fed at the measured throughput, and the feed of every run (spec-d2-view-third-case.md).
// ---------------------------------------------------------------------------------------------------------------------------------
import {
  IMPOSED_WORDS,
  THIRD_PAIR,
  feedSentence,
  runsStateText,
  thirdCaseCounts,
  thirdCaseName,
  thirdCaseNote,
  thirdCaseRows,
  thirdCaseSentence,
  thirdCaseSummary,
  thirdHeldOutWord,
} from './demModel';

/** A copy whose third-case throughput verdict at point `i` is planted: imposed with a value, or not compared because its run stopped. */
function plantThird(d: Mutable<DemRun>, i: number, how: 'imposed' | 'stopped'): void {
  const p = d.points[i];
  const t = p.verdicts.third_case_vs_measured.throughput as Mutable<DemPoint['verdicts']['third_case_vs_measured']['throughput']>;
  if (how === 'imposed') {
    p.third_case.throughput_kg_h = 777;
    p.third_case.feed.rate_kg_h = 800;
    Object.assign(t, { first: 777, verdict: 'imposed', basis: 'feed_rate_imposed', resolved: null, edge_distance_se: null, held_out: false });
  } else {
    plantStop(d, i, 'third_case');
    Object.assign(t, { first: null, relative_error: null, verdict: 'not compared', basis: 'run_incomplete', resolved: null, edge_distance_se: null, held_out: false });
    for (const q of ['net_power', 'reduction_ratio'] as const) Object.assign(p.verdicts.third_case_vs_measured[q], { first: null, relative_error: null, verdict: 'not compared', basis: 'run_incomplete', resolved: null, edge_distance_se: null });
  }
}

const AGREE_D2 = /within the band|dentro de la banda|\bmet\b|se cumple/i;

describe('D2: the third case, a calibration fed at the measured throughput', () => {
  it('adversarial: an imposed verdict has a state, a word and a mark of its own, never those of a met one, and says it is not a prediction', () => {
    expect(verdictState({ verdict: 'imposed', resolved: null })).toBe('imposed');
    expect(VERDICT_MARK.imposed).not.toBe(VERDICT_MARK.met);
    expect(verdictWord('imposed')).toEqual({ en: 'Imposed', es: 'Impuesto' });
    expect(calloutState('imposed')).toBe('inactive');
    const d = copy();
    plantThird(d, 0, 'imposed');
    const row = thirdCaseRows(d.points[0] as DemPoint).find((r) => r.quantity === 'throughput')!;
    expect(row.state).toBe('imposed');
    expect(thirdHeldOutWord(row).en).toBe('not held out: the feed sets it');
  });
  it('D2-4: on the throughput chart the sentence states the rate the run was given beside what it passed, imposed by its feed, never agreement', () => {
    const d = copy();
    plantThird(d, 0, 'imposed');
    const t = thirdCaseSentence(d as DemRun, 0, 'throughput', plain);
    expect(t.en).toContain('fed at 800 kg/h');
    expect(t.en).toContain('passed 777 kg/h');
    expect(t.en).toContain('imposed by its feed, not a prediction');
    expect(t.es).toContain('alimentada a 800 kg/h');
    expect(t.es).toContain('impuesta por su alimentación');
    for (const lang of ['en', 'es'] as const) expect(t[lang]).not.toMatch(AGREE_D2);
  });
  it('adversarial: D2-4: a stopped third run states no throughput and its verdicts are not compared, with the run named; nothing reads as agreement', () => {
    const d = copy();
    plantThird(d, 1, 'stopped');
    for (const q of CHART_QUANTITIES) {
      const t = thirdCaseSentence(d as DemRun, 1, q, plain);
      for (const lang of ['en', 'es'] as const) expect(t[lang]).not.toMatch(AGREE_D2);
      expect(t.en).toMatch(/not compared|no value to compare|with no relative difference/);
    }
    expect(thirdCaseSentence(d as DemRun, 1, 'throughput', plain).en).toContain('the run of the calibration fed at the measured throughput did not complete');
    const s = comparisonSeries(d as DemRun, 'throughput', plain);
    expect(s.points[1].third_case.value).toBeNull();
    expect(s.points[1].third_case.reason?.en).toContain('did not complete');
    const p80 = comparisonSeries(d as DemRun, 'p80', plain);
    expect(p80.points[1].third_case.stopped).toBe(p80.points[1].third_case.value !== null);
  });
  it('D2-4: on the power and the P80 charts the sentence gives the value, its difference, its decision in words and held out', () => {
    const d = copy();
    const i = d.points.findIndex((p) => p.third_case.net_power_kw !== null && p.verdicts.third_case_vs_measured.net_power.verdict !== 'not compared');
    if (i < 0) return;
    for (const v of ['met', 'not met'] as const) {
      Object.assign(d.points[i].verdicts.third_case_vs_measured.net_power, { verdict: v, resolved: true, held_out: true });
      const t = thirdCaseSentence(d as DemRun, i, 'net_power', plain);
      expect(t.en).toContain(`${plain(d.points[i].third_case.net_power_kw!, { digits: 3 })} kW`);
      expect(t.en).toContain('held out');
      expect(t.en).toContain(v === 'met' ? 'within the band' : 'not within the band');
    }
  });
  it('adversarial: D2-5: the third case’s counts are its own, imposed among them, and the product’s counts never move with them', () => {
    const before = verdictCounts(run);
    const d = copy();
    for (const p of d.points) for (const q of ['net_power', 'reduction_ratio'] as const) Object.assign(p.verdicts.third_case_vs_measured[q], { verdict: 'met', resolved: true });
    expect(verdictCounts(d as DemRun)).toEqual(before);
    const c = thirdCaseCounts(d as DemRun);
    expect(c.total).toBe(9);
    expect(c.imposed + c.met + c.notMet + c.notCompared).toBe(c.total);
    expect(c.imposed).toBe(d.points.filter((p) => p.verdicts.third_case_vs_measured.throughput.verdict === 'imposed').length);
    const sum = thirdCaseSummary(d as DemRun);
    expect(sum.en).toContain(`${c.imposed} imposed`);
    expect(sum.en).toContain('not added to those of the product’s case');
    expect(sum.es).toContain('no se suman');
    expect(THIRD_PAIR).toBe('third_case_vs_measured');
  });
  it('adversarial: D2-3: the third case is a side of its own in the three charts: a hollow square (with a cross when stopped), its own token, a key entry naming it a calibration and, on throughput, imposed', () => {
    for (const q of CHART_QUANTITIES) {
      const s = comparisonSeries(run, q, plain);
      const key = comparisonKey(s);
      const e = key.find((k) => k.id === 'third-case');
      if (s.points.some((p) => p.third_case.value !== null && !p.third_case.stopped)) {
        expect(e?.shape).toBe('box');
        expect(e?.color).toBe('--color-step-3');
        expect(e?.label.en).toMatch(/^Calibration \(fed at the measured throughput\)/);
        if (q === 'throughput') expect(e?.label.en).toContain('throughput imposed by its feed');
        else expect(e?.label.en).not.toContain('imposed');
      }
      expect(new Set(key.map((k) => `${k.shape}|${k.color}`)).size).toBe(key.length);
    }
    expect(markOf('third_case', true).shape).toBe('box-cross');
    const d = copy();
    plantThird(d, 1, 'stopped');
    const key = comparisonKey(comparisonSeries(d as DemRun, 'p80', plain));
    if (d.points[1].third_case.p80_mm !== null) expect(key.find((k) => k.id === 'third-case-stopped')?.shape).toBe('box-cross');
    expect(comparisonSeries(run, 'throughput', plain).points.every((p) => p.third_case.value === null || p.third_case.imposed === true)).toBe(true);
    expect(comparisonSeries(run, 'net_power', plain).points.every((p) => !p.third_case.imposed)).toBe(true);
  });
  it('D2-3: the throughput reader cell and the slot say an imposed value is imposed, in both languages', () => {
    const s = comparisonSeries(run, 'throughput', plain);
    const i = s.points.findIndex((p) => p.third_case.value !== null);
    if (i < 0) return;
    for (const lang of ['en', 'es'] as const) {
      const r = comparisonReader(s, plain, lang);
      const col = r.sides.indexOf('third_case');
      expect(r.rows[i][1 + col]).toContain(IMPOSED_WORDS[lang]);
      expect(comparisonSlot(s, i, plain, lang)).toContain(IMPOSED_WORDS[lang]);
    }
  });
  it('D2-3: the note under each chart names the hollow square and says what the third case is on that chart', () => {
    const t = thirdCaseNote(run, 'throughput');
    expect(t.en).toMatch(/^Hollow square: Calibration: fed at the measured throughput\./);
    expect(t.en).toContain('not a prediction');
    expect(t.es).toContain('Cuadrado hueco');
    expect(thirdCaseNote(run, 'net_power').en).toContain('held out');
    expect(thirdCaseNote(run, 'p80').en).not.toContain('bars');
    for (const q of CHART_QUANTITIES) for (const lang of ['en', 'es'] as const) expect(thirdCaseNote(run, q)[lang]).not.toMatch(/\bmet\b|se cumple/);
  });
  it('adversarial: D2-7: the distribution draws the third case’s curve as a line of its own, in its stopped form when its run stopped', () => {
    const p = run.points[okIndex];
    const c = distributionCurves(run, p, plain).find((x) => x.id === 'third-case')!;
    expect(c.name).toEqual(thirdCaseName(true));
    expect(c.values.length).toBe(distributionChart(run, p, plain).x.length);
    const d = copy();
    plantStop(d, okIndex, 'third_case');
    const stopped = distributionCurves(d as DemRun, d.points[okIndex] as DemPoint, plain).find((x) => x.id === 'third-case')!;
    expect(stopped.stopped).toBe(true);
    expect(stopped.label.en).toContain('before the stop');
    const key = distributionKey(d as DemRun, d.points[okIndex] as DemPoint, plain);
    expect(new Set(key.map((k) => `${k.shape}|${(k.dash ?? []).join(' ')}|${k.color}`)).size).toBe(key.length);
  });
  it('adversarial: D2-6: the model has three columns, the feed’s rows with their sources, and marks per column the rows that differ', () => {
    const rows = modelRows(run);
    const by = (id: string) => rows.find((r) => r.id === id)!;
    expect(by('feed_rate').third.raw).toBe(run.third_case.model.feed_rate);
    expect(by('feed_rate').thirdDiffers).toBe(JSON.stringify([run.model.feed_rate, run.model.feed_rate_source]) !== JSON.stringify([run.third_case.model.feed_rate, run.third_case.model.feed_rate_source]));
    expect(by('feed_rate').third.text.en).toBe('the measured throughput of the feed class');
    expect(by('feed').product.quoted).toEqual(run.model.feed_source ? [run.model.feed_source] : []);
    expect(by('contact').thirdDiffers).toBe(JSON.stringify(run.model.contact) !== JSON.stringify(run.third_case.model.contact));
    expect(by('package_settings').third.raw).toBe('fed_at_measured_rate_spring');
    const d = copy();
    d.third_case.model.throw_mm = d.model.throw_mm + 1;
    expect(modelRows(d as DemRun).find((r) => r.id === 'throw_mm')!.thirdDiffers).toBe(true);
    const rules = ruleRows(run.points[0]);
    for (const r of rules) expect(r.third).toBe(run.points[0].third_case.breakage[r.id]);
  });
  it('adversarial: D2-2: the feed line states the level and the waits of the product’s run, or that the batch was offered at once', () => {
    const p = run.points[0];
    const t = feedSentence(p, plain);
    if (p.simulation.feed.level_height_mm !== null) {
      expect(t.en).toContain(`${plain(p.simulation.feed.level_height_mm, { digits: 3 })} mm`);
      expect(t.en).toContain('one layer of spheres at a time');
      if (p.simulation.level_waits !== null) expect(t.en).toContain(`${p.simulation.level_waits} `);
    }
    const d = copy();
    d.points[0].simulation.feed.level_height_mm = null;
    d.points[0].simulation.level_waits = null;
    expect(feedSentence(d.points[0] as DemPoint, plain)).toEqual({ en: 'The product’s case offered its batch at once.', es: 'El caso del producto ofreció su lote de una vez.' });
    d.points[0].simulation.feed.level_height_mm = 226.7;
    d.points[0].simulation.level_waits = 1;
    expect(feedSentence(d.points[0] as DemPoint, plain).es).toContain('1 servicio de la alimentación esperó');
  });
  it('adversarial: D2-8: the state line names all three runs when any did not complete, and nothing when all three did', () => {
    const d = copy();
    for (const p of d.points) for (const b of ['simulation', 'second_case', 'third_case'] as const) {
      p[b].status = 'complete';
      p[b].attempts[p[b].attempts.length - 1].status = 'complete';
    }
    expect(runsStateText(d as DemRun, d.points[0] as DemPoint, plain)).toBeNull();
    plantStop(d, 0, 'third_case');
    const t = runsStateText(d as DemRun, d.points[0] as DemPoint, plain)!;
    expect(t.en).toMatch(/^The three runs at this point: product’s case complete/);
    expect(t.en).toContain('Calibration (fed at the measured throughput) stopped in stroke 7');
    expect(t.es).toContain('Las tres corridas en este punto');
  });
});

// ---------------------------------------------------------------------------------------------------------------------------------
// dem-run 4.0.0 (C1 of #125, DM-032 to DM-034): what left over the walls, the rate the chamber kept and the verdict held back.
// ---------------------------------------------------------------------------------------------------------------------------------
import { basisShort, HELD_BACK_WORDS, escapeSentence } from './demModel';

/** A copy of the provider tree's document with the keys of 4.0.0 written by hand: nothing escaped, the ratio of each block to its rate. */
function asV4(d: Mutable<DemRun>): Mutable<DemRun> {
  for (const p of d.points) {
    for (const b of ['simulation', 'second_case', 'third_case'] as const) {
      const blk = p[b] as Record<string, unknown> & { feed: { rate_kg_h: number | null }; throughput_kg_h: number | null; attempts: Record<string, unknown>[] };
      const ratio = blk.feed.rate_kg_h === null || blk.throughput_kg_h === null ? null : blk.throughput_kg_h / blk.feed.rate_kg_h;
      Object.assign(blk, { escaped_spheres: 0, escaped_kg: 0, rate_ratio: ratio, kept_up: ratio === null ? null : ratio >= 1 - d.bands.throughput_relative });
      for (const a of blk.attempts) Object.assign(a, { escaped_spheres: 0, escaped_kg: 0 });
    }
  }
  return d;
}

/** The third case at point `i` released at 800 kg/h and passing `ratio` of it, its throughput verdict the one the document would write. */
function plantRate(d: Mutable<DemRun>, i: number, ratio: number): void {
  const p = d.points[i];
  const q = 800 * ratio;
  const kept = ratio >= 1 - d.bands.throughput_relative;
  Object.assign(p.third_case, { throughput_kg_h: q, rate_ratio: ratio, kept_up: kept });
  p.third_case.feed.rate_kg_h = 800;
  Object.assign(p.verdicts.third_case_vs_measured.throughput, {
    first: q, relative_error: (q - p.measured.throughput_kg_h.value) / p.measured.throughput_kg_h.value, verdict: kept ? 'imposed' : 'held_back',
    basis: kept ? 'feed_rate_imposed' : 'feed_rate_held_back', resolved: null, edge_distance_se: null, held_out: false,
  });
}

const v4Doc = (): Mutable<DemRun> => asV4(copy());

describe('dem-run 4.0.0: the verdict held back, the rate the chamber kept and what left over the walls', () => {
  it('adversarial: DM-034: a held-back verdict has a state, a word and a mark of its own, never those of a met, an imposed or a not-compared one', () => {
    expect(verdictState({ verdict: 'held_back', resolved: null })).toBe('held-back');
    expect(verdictWord('held-back')).toEqual({ en: 'Held back', es: 'Retenido' });
    expect(VERDICT_MARK['held-back']).toBe('◪');
    const marks = Object.values(VERDICT_MARK);
    expect(new Set(marks).size).toBe(marks.length);
    expect(calloutState('held-back')).not.toBe('normal');
    expect(verdictState({ verdict: 'imposed', resolved: null })).toBe('imposed');
  });
  it('adversarial: DM-034: the basis feed_rate_held_back says the chamber took a part of the set rate and that the throughput is the chamber’s, in both languages with the Spanish comma', () => {
    const d = v4Doc();
    plantRate(d, 0, 0.85);
    const point = d.points[0] as DemPoint;
    const en = basisText('feed_rate_held_back', point, 'third_case', plain);
    expect(en.en).toContain('the level held the feed back');
    expect(en.en).toContain('took 85 percent of the set rate of 800 kg/h');
    expect(en.en).toContain('the chamber’s, not the feed’s');
    const es0 = basisText('feed_rate_held_back', point, 'third_case', (v, o) => String(Number(v.toPrecision(o?.digits ?? 3))).replace('.', ','));
    expect(es0.es).toContain('el nivel retuvo la alimentación');
    expect(es0.es).toContain('tomó 85 por ciento de la tasa fijada de 800 kg/h');
    expect(es0.es).toContain('la de la cámara, no la de la alimentación');
    plantRate(d, 0, 0.8125);
    expect(basisText('feed_rate_held_back', d.points[0] as DemPoint, 'third_case', (v) => String(v).replace('.', ',')).es).toContain('81,25 por ciento');
    expect(basisShort('feed_rate_held_back')).toEqual({ en: 'held back by the level', es: 'retenida por el nivel' });
  });
  it('adversarial: DM-034: a held-back throughput is drawn and said as held back on the chart: its flag, key entry, reader cell, readout and sentence; an imposed one keeps its own', () => {
    const d = v4Doc();
    plantRate(d, 0, 0.85);
    plantRate(d, 1, 1.027);
    const s = comparisonSeries(d as DemRun, 'throughput', plain);
    expect([s.points[0].third_case.heldBack, s.points[0].third_case.imposed]).toEqual([true, false]);
    expect([s.points[1].third_case.heldBack, s.points[1].third_case.imposed]).toEqual([false, true]);
    expect(s.points[0].third_case.rateRatio).toBeCloseTo(0.85, 12);
    expect(comparisonKey(s).find((k) => k.id === 'third-case')?.label.en).toContain('held back where it did not take it');
    for (const lang of ['en', 'es'] as const) {
      const r = comparisonReader(s, plain, lang);
      const col = r.sides.indexOf('third_case');
      expect(r.rows[0][1 + col]).toContain(HELD_BACK_WORDS[lang]);
      expect(r.rows[0][1 + col]).not.toContain(IMPOSED_WORDS[lang]);
      expect(r.rows[1][1 + col]).toContain(IMPOSED_WORDS[lang]);
      expect(comparisonSlot(s, 0, plain, lang)).toContain(HELD_BACK_WORDS[lang]);
      expect(comparisonSlot(s, 0, plain, lang)).not.toContain(IMPOSED_WORDS[lang]);
    }
    const t = thirdCaseSentence(d as DemRun, 0, 'throughput', plain);
    expect(t.en).toContain('fed at 800 kg/h');
    expect(t.en).toContain('passed 680 kg/h');
    expect(t.en).toContain('held back');
    expect(t.en).toContain('took 85 percent');
    expect(t.es).toContain('retenida');
    for (const lang of ['en', 'es'] as const) expect(t[lang]).not.toMatch(AGREE_D2);
    expect(t.en).not.toContain('imposed by its feed, not a prediction');
    expect(thirdCaseSentence(d as DemRun, 1, 'throughput', plain).en).toContain('imposed by its feed, not a prediction');
    expect(thirdCaseNote(d as DemRun, 'throughput').en).toContain('did not take the set rate');
    expect(thirdCaseNote(v4Doc() as DemRun, 'throughput').en).not.toContain('did not take the set rate');
    const rows = thirdCaseRows(d.points[0] as DemPoint).find((r) => r.quantity === 'throughput')!;
    expect(rows.state).toBe('held-back');
    expect(rows.basis?.en).toContain('the level held the feed back');
    expect(thirdHeldOutWord(rows).en).toBe('not held out: the feed sets it');
    for (const q of ['net_power', 'p80'] as const) expect(comparisonSeries(d as DemRun, q, plain).points.every((p) => !p.third_case.heldBack)).toBe(true);
  });
  it('adversarial: DM-034: the third case counts held back apart, and neither the product’s counts nor the other calibration’s move', () => {
    const base = v4Doc();
    const before = [verdictCounts(base as DemRun), secondCaseCounts(base as DemRun)];
    const d = v4Doc();
    plantRate(d, 0, 0.85);
    plantRate(d, 1, 0.6);
    plantRate(d, 2, 0.99);
    const c = thirdCaseCounts(d as DemRun);
    expect(c.heldBack).toBe(2);
    expect(c.imposed).toBe(1);
    expect(c.imposed + c.heldBack + c.met + c.notMet + c.notCompared).toBe(c.total);
    expect([verdictCounts(d as DemRun), secondCaseCounts(d as DemRun)]).toEqual(before);
    const sum = thirdCaseSummary(d as DemRun);
    expect(sum.en).toContain('1 imposed, 2 held back');
    expect(sum.es).toContain('2 son retenidos');
    expect(thirdCaseSummary(base as DemRun).en).toContain('0 held back');
    expect(thirdCaseSummary(d as DemRun).en).not.toMatch(/2 met|2 not met/);
  });
  it('adversarial: DM-034: what left over the walls is stated for each of the three runs that has any, in grams, in both languages, and not at all when none has', () => {
    const d = v4Doc();
    const point = d.points[1] as DemPoint;
    expect(escapeSentence(d as DemRun, point, plain)).toBeNull();
    Object.assign(d.points[1].simulation, { escaped_spheres: 1, escaped_kg: 0.00018 });
    Object.assign(d.points[1].third_case, { escaped_spheres: 3, escaped_kg: 0.0005 });
    const t = escapeSentence(d as DemRun, d.points[1] as DemPoint, plain)!;
    expect(t.en).toContain('left over the hopper walls');
    expect(t.en).toContain('are not product');
    expect(t.en).toContain('1 sphere, 0.18 g');
    expect(t.en).toContain('3 spheres, 0.5 g');
    expect(t.en).toContain(thirdCaseName(true).en);
    expect(t.en).not.toContain('open side');
    expect(t.es).toContain('por sobre las paredes de la tolva');
    expect(t.es).toContain('1 esfera, 0.18 g');
    expect(t.es).toContain('3 esferas, 0.5 g');
    expect(escapeSentence(d as DemRun, d.points[0] as DemPoint, plain)).toBeNull();
    const es = escapeSentence(d as DemRun, d.points[1] as DemPoint, (v) => String(Number(v.toPrecision(3))).replace('.', ','))!;
    expect(es.es).toContain('1 esfera, 0,18 g');
    expect(es.es).toContain('3 esferas, 0,5 g');
  });
});

// The Methodology topic on the particle simulation against the committed document dem/jaw-lab.json: the counts, the bars and the ratios the
// prose states are the document's, the qualitative statements are identities of the document that hold on any document of the contract, and
// nothing counts the second case (the calibration) with the product's case. No test types the result of a run: every expected value is read
// from the loaded document, and a run that did not complete is planted in a copy.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import type { DemRun } from '../../lib/contract.types';
import { PAIRS, QUANTITIES, completingLimit, energyShareOfMeasured, errorBars, incompletePoints, injectedShare, throughputRatio, verdictCounts, windowOverlapShare } from './demdata';

const doc = JSON.parse(readFileSync(fileURLToPath(new URL('../../../../data/derived/dem/jaw-lab.json', import.meta.url)), 'utf8')) as DemRun;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<DemRun> => JSON.parse(JSON.stringify(doc)) as Mutable<DemRun>;
const SECOND = 'second_case_vs_measured';

/** A copy in which the run of the product's case at point `i` did not complete: planted, with the shape the schema gives it. */
function stopped(i: number): Mutable<DemRun> {
  const d = copy();
  const s = d.points[i].simulation;
  s.status = 'overlap_error';
  s.attempts = s.attempts.map((a) => ({ ...a, status: 'overlap_error' as const, stopped_during_stroke: 7 }));
  s.window = null;
  s.throughput_kg_h = null;
  s.net_power_kw = null;
  s.specific_energy_j_kg = null;                       // a run without a window states no statistic of one (the contract's rule)
  s.window_strokes_above_overlap_reference = null;
  s.reduction_ratio = null;
  for (const q of QUANTITIES) Object.assign(d.points[i].verdicts.simulation_vs_measured[q], { first: null, relative_error: null, verdict: 'not compared', basis: 'run_incomplete', resolved: null });
  return d;
}
const rows = (d: DemRun) => d.points.flatMap((p) => PAIRS.flatMap((k) => QUANTITIES.map((q) => p.verdicts[k][q])));

describe('the verdict counts of the topic', () => {
  it('count the three quantities of the three pairs of the product’s case at every point, every verdict once, and never the second case', () => {
    const c = verdictCounts(doc);
    expect(c.total).toBe(doc.points.length * PAIRS.length * QUANTITIES.length);
    expect(c.met + c.notMet + c.notCompared).toBe(c.total);
    const all = rows(doc);
    expect(c.met).toBe(all.filter((v) => v.verdict === 'met').length);
    expect(c.notMet).toBe(all.filter((v) => v.verdict === 'not met').length);
    expect(c.notCompared).toBe(all.filter((v) => v.verdict === 'not compared').length);
    const byPair = PAIRS.map((p) => verdictCounts(doc, p));
    expect(byPair.reduce((s, x) => s + x.met, 0)).toBe(c.met);
    expect(byPair.reduce((s, x) => s + x.notMet, 0)).toBe(c.notMet);
    expect(byPair.reduce((s, x) => s + x.notCompared, 0)).toBe(c.notCompared);
    expect((PAIRS as readonly string[]).includes(SECOND)).toBe(false);
  });
  it('adversarial: a verdict changed in a copy of the document moves the counts, and a second-case verdict changed in a copy moves nothing', () => {
    const d = copy();
    const before = verdictCounts(d);
    const v = d.points[0].verdicts.simulation_vs_measured.throughput as { verdict: string };
    v.verdict = v.verdict === 'met' ? 'not met' : 'met';
    expect(verdictCounts(d)).not.toEqual(before);
    const e = copy();
    for (const p of e.points) for (const q of QUANTITIES) (p.verdicts[SECOND][q] as { verdict: string }).verdict = 'met';
    expect(verdictCounts(e)).toEqual(verdictCounts(doc));
    expect(errorBars(e)).toEqual(errorBars(doc));
    expect(errorBars(doc).every((b) => b.side === 'simulation' || b.side === 'population_balance')).toBe(true);
  });
});

describe('the sentences of the topic about the result hold on any document', () => {
  it('the points whose run did not complete are those of the product’s case the document lists in `incomplete`', () => {
    const prefix = `${doc.model.package_settings}/`;
    const listed = doc.incomplete.filter((r) => r.startsWith(prefix)).map((r) => r.slice(prefix.length));
    expect(incompletePoints(doc).map((p) => p.id).sort()).toEqual([...listed].sort());
    expect(doc.state === 'partial').toBe(doc.incomplete.length > 0);
    const d = stopped(1);
    expect(incompletePoints(d).map((p) => p.id)).toContain(d.points[1].id);
  });
  it('a run that did not complete states no window statistic and its verdicts are not compared; one that completed has a completing limit of the document', () => {
    for (const p of [...doc.points, ...stopped(1).points]) {
      if (p.simulation.status === 'complete') {
        const hit = p.simulation.attempts.find((a) => a.status === 'complete');
        expect(completingLimit(p)).toBe(hit!.max_overlap_fraction);
      } else {
        expect(completingLimit(p)).toBeNull();
        expect(p.simulation.throughput_kg_h).toBeNull();
        expect(p.simulation.net_power_kw).toBeNull();
        for (const q of QUANTITIES) expect(p.verdicts.simulation_vs_measured[q].verdict).toBe('not compared');
      }
    }
    const planted = stopped(1).points[1];
    expect(completingLimit(planted)).toBeNull();
  });
  it('the ratios of a run to the measurement are the document’s own quotients, and null without a window', () => {
    for (const p of doc.points) {
      const t = throughputRatio(p);
      const e = energyShareOfMeasured(p);
      if (p.simulation.throughput_kg_h === null) expect(t).toBeNull();
      else expect(t).toBeCloseTo(p.simulation.throughput_kg_h / p.measured.throughput_kg_h.value, 12);
      if (p.simulation.specific_energy_j_kg === null) expect(e).toBeNull();
      else expect(e).toBeCloseTo(p.simulation.specific_energy_j_kg / p.measured.specific_energy_j_kg, 12);
      const w = windowOverlapShare(p);
      if (p.simulation.window && p.simulation.window_strokes_above_overlap_reference !== null) expect(w).toEqual({ above: p.simulation.window_strokes_above_overlap_reference, strokes: p.simulation.window.strokes });
      else expect(w).toBeNull();
      const b = p.simulation.breakage;
      const share = injectedShare(p);
      if (b.absorbed_energy_j > 0) expect(share).toBeCloseTo(b.injected_energy_j / b.absorbed_energy_j, 12);
      else expect(share).toBeNull();
    }
    const d = stopped(1).points[1];
    expect(throughputRatio(d)).toBeNull();
    expect(energyShareOfMeasured(d)).toBeNull();
  });
  it('every verdict of the product’s case follows its band: met when the relative error is inside it, not met outside it, and the population balance states no power', () => {
    for (const p of doc.points) {
      for (const k of PAIRS) for (const q of QUANTITIES) {
        const v = p.verdicts[k][q];
        if (v.verdict === 'not compared') expect(v.relative_error === null || v.first === null || v.second === null || v.basis !== null).toBe(true);
        else expect(v.verdict === 'met').toBe(Math.abs(v.relative_error!) <= v.band + 1e-9);
      }
      expect(p.population_balance.throughput_kg_h).not.toBeNull();
      expect(p.verdicts.population_balance_vs_measured.net_power.verdict).toBe('not compared');
      expect(p.verdicts.population_balance_vs_measured.net_power.basis).toBe('no_work_index');
    }
  });
});

describe('the bars of the figure', () => {
  const bars = errorBars(doc);
  it('are one per point, side and quantity, with the error of the document in percent', () => {
    expect(bars).toHaveLength(doc.points.length * 2 * QUANTITIES.length);
    const p = doc.points[0];
    const b = bars.find((x) => x.id === `${p.id}-simulation-throughput`);
    expect(b?.errorPct === null ? null : b?.errorPct).toBe(p.verdicts.simulation_vs_measured.throughput.verdict === 'not compared' || p.verdicts.simulation_vs_measured.throughput.relative_error === null ? null : (p.verdicts.simulation_vs_measured.throughput.relative_error ?? 0) * 100);
    expect(b?.verdict).toBe(p.verdicts.simulation_vs_measured.throughput.verdict);
  });
  it('draw no bar for a verdict that is not compared', () => {
    for (const b of bars.filter((x) => x.verdict === 'not compared')) expect(b.errorPct).toBeNull();
    for (const b of bars.filter((x) => x.verdict !== 'not compared')) expect(b.errorPct).not.toBeNull();
    const d = errorBars(stopped(1) as DemRun).filter((x) => x.pointId === doc.points[1].id && x.side === 'simulation');
    for (const b of d) expect(b.errorPct).toBeNull();
  });
});

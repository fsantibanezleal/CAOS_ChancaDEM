// The model of the replicates over seeds (DM-067, DM-068), on the planted document `tests/fixtures/dem/seed-replicates-planted.json` (study
// seven, result confirmed, one choked run, one run without ratios) and on copies planted from it: each result in both languages, the spread per
// feed, every point at every seed with its mean, the held-out and confirmation rows and the region read with the spread. Every expected number
// is read from the document here.
import { formatNumber } from '@fasl-work/caos-app-shell';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { DemSeedReplicates } from '../lib/contract.types';
import { calibrationSentence, confirmationRows, heldOutRows, matchSentence, regionRows, seedPlot, seedsSentence, seedVerdict, spreadRows, stepSentence, waitedSentence } from './demSeedReplicatesModel';

const doc = JSON.parse(readFileSync(new URL('../../../tests/fixtures/dem/seed-replicates-planted.json', import.meta.url), 'utf8')) as DemSeedReplicates;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<DemSeedReplicates> => JSON.parse(JSON.stringify(doc)) as Mutable<DemSeedReplicates>;
const en = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, 'en', o);
const es = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, 'es', o);
const held = (d: DemSeedReplicates | Mutable<DemSeedReplicates>, i: number) => d.feeds[i] as Mutable<Extract<DemSeedReplicates['feeds'][number], { kind: 'held_out' }>>;
/** The word said of a parameter set taken as good, in either language (the acceptance box keeps its name). */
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

describe('the verdict of the replicates (DM-068)', () => {
  it('each result has its own headline in both languages, and the accepted word is said only of an accepted document', () => {
    const cases: [Result, boolean | null, RegExp, RegExp][] = [
      ['pending', null, /not evaluated yet/i, /aún no evaluado/i],
      ['spread_not_carrying', false, /the random draws of one run do not explain why none met it/i, /los sorteos aleatorios de una corrida no explican por qué/i],
      ['to_confirm', null, /same runs chose/i, /las mismas corridas/i],
      ['confirmed', true, /^Accepted: parameter set p4/, /^Aceptado: el conjunto de parámetros p4/],
      ['confirmed', false, /no candidate in the acceptance box, so this is not an acceptance/i, /ninguna candidata en la caja de aceptación, así que no es una aceptación/i],
      ['not_confirmed', false, /^The chosen parameter set \(p4\) does not meet the held-out condition at both feeds with the new seeds alone, so it is not confirmed\.$/, /^El conjunto de parámetros elegido \(p4\) no cumple la condición reservada/],
    ];
    for (const [result, accepted, enRe, esRe] of cases) {
      const s = seedVerdict(planted(result, accepted), en);
      expect(s.headline.en, result).toMatch(enRe);
      expect(s.headline.es, result).toMatch(esRe);
      const said = ACCEPTED.test(`${s.headline.en} ${s.evidence.en}`) || ACCEPTED.test(`${s.headline.es} ${s.evidence.es}`);
      expect(said, `${result} ${accepted}`).toBe(accepted === true);
    }
  });
  it('adversarial: an accepted flag on a result that is not confirmed never gives the word accepted', () => {
    for (const result of ['to_confirm', 'not_confirmed', 'spread_not_carrying', 'pending'] as const) {
      const s = seedVerdict(planted(result, true), en);
      expect(`${s.headline.en} ${s.headline.es}`, result).not.toMatch(ACCEPTED);
    }
  });
  it('a confirmed set is said with its ratios on the new seeds and its rock, and only a confirmed one, never as a match', () => {
    const s = matchSentence(doc, en)!;
    const sEs = matchSentence(doc, es)!;
    expect(s.en).toContain('Meeting the condition is not a match');
    expect(sEs.es).toContain('no es una coincidencia con la medición');
    const [id] = doc.confirmation!.points_meeting;
    for (const f of doc.confirmation!.feeds) {
      const p = f.points.find((x) => x.id === id)!;
      for (const v of [p.mean_ratios!.throughput, p.mean_ratios!.net_power, p.values.fracture_energy_scale]) {
        expect(s.en).toContain(en(v, { digits: 3 }));
        expect(sEs.es).toContain(es(v, { digits: 3 }));
      }
    }
    for (const r of ['pending', 'spread_not_carrying', 'to_confirm', 'not_confirmed'] as const) expect(matchSentence(planted(r, null), en), r).toBeNull();
  });
  it('adversarial: the ratios of the sentence follow the new seeds and not the runs that chose the set', () => {
    const d = copy();
    const [id] = d.confirmation!.points_meeting;
    for (const f of d.confirmation!.feeds) f.points.find((x) => x.id === id)!.mean_ratios!.net_power = 7.77;
    expect(matchSentence(d, en)!.en).toContain('draws 7.77 and 7.77 times');
  });
  it('a confirmed set is said at the calibration feed with its mean ratios, the box and its side, and only when it was run there (DM-071)', () => {
    const p = doc.calibration_check!.points[0];
    const s = calibrationSentence(doc, en)!;
    const sEs = calibrationSentence(doc, es)!;
    expect(p.reading).toBe('outside');
    expect(s.en).toContain(`There ${p.id} passes ${en(p.mean_ratios!.throughput, { digits: 3 })} times the measured throughput and draws ${en(p.mean_ratios!.net_power, { digits: 3 })} times the measured net power, outside the acceptance box (0.8 to 1.25 and 0.7 to 1.3)`);
    expect(s.en).toContain('63/52 mm');
    expect(sEs.es).toContain(`${es(p.mean_ratios!.throughput, { digits: 3 })} veces la capacidad medida`);
    expect(sEs.es).toContain('fuera de la caja de aceptación');
    const d = copy();
    d.calibration_check = null;
    expect(calibrationSentence(d, en)).toBeNull();
  });
  it('adversarial: the side of the box is the document’s reading, and a set without a mean has no ratio', () => {
    const d = copy();
    const p = d.calibration_check!.points[0];
    p.reading = 'inside';
    expect(calibrationSentence(d, en)!.en).toMatch(/, inside the acceptance box/);
    expect(calibrationSentence(d, en)!.en).not.toContain('does not match');
    p.reading = 'no_reading';
    p.mean_ratios = null;
    expect(calibrationSentence(d, en)!.en).toContain('p4 has no reading there: fewer than 2 of its runs entered');
    expect(calibrationSentence(d, es)!.es).toContain('p4 no tiene lectura allí');
  });
  it('a confirmed set is said at half the time step with its ratios at each feed, whether they move and whether it still meets the condition (DM-072)', () => {
    const [a, b] = doc.step_check!.feeds.map((f) => f.points[0]);
    expect([a.reading.throughput, b.reading.throughput, a.meets_on_mean, b.meets_on_mean]).toEqual(['moves', 'holds', false, true]);
    const s = stepSentence(doc, en)!;
    const three = (v: number) => en(v, { digits: 3 });
    expect(s.en).toContain(
      `With half the time step of the simulation, p4 passes ${three(a.mean_ratios!.throughput)} and ${three(b.mean_ratios!.throughput)} times the measured throughput and draws ${three(a.mean_ratios!.net_power)} and ${three(b.mean_ratios!.net_power)} times the measured net power, at 31.5/26.5 mm and 16/13.2 mm in that order`,
    );
    expect(s.en).toContain('its throughput moves at 31.5/26.5 mm and holds at 16/13.2 mm');
    expect(s.en).toContain('its net power holds at 31.5/26.5 mm and 16/13.2 mm');
    expect(s.en).toContain('it no longer meets the held-out condition at 31.5/26.5 mm.');
    const sEs = stepSentence(doc, es)!.es;
    expect(sEs).toContain('Con la mitad del paso de tiempo de la simulación, p4 deja pasar');
    expect(sEs).toContain('su capacidad cambia en 31,5/26,5 mm y se mantiene en 16/13,2 mm');
    expect(sEs).toContain('ya no cumple la condición reservada en 31,5/26,5 mm.');
    for (const said of [s.en, sEs]) expect(said).not.toMatch(/calibrat|calibrad|decision|decisión|wave|oleada|valid|válid/i);
    const d = copy();
    d.step_check = null;
    expect(stepSentence(d, en)).toBeNull();
  });
  it('adversarial: a confirmed set that loses the condition at half the time step is not called accepted, whatever the document accepts (DM-068)', () => {
    expect(doc.verdict.accepted).toBe(true);
    expect(doc.step_check!.points_meeting).toEqual([]);
    const lost = seedVerdict(doc, en);
    expect(lost.accepted).toBe(false);
    expect(lost.headline.en).toBe(
      'Parameter set p4 also meets the held-out condition at both feeds with the new seeds alone, but with half the time step of the simulation p4 no longer does, so the result depends on the time step and does not stand.',
    );
    expect(lost.headline.es).toMatch(/^El conjunto de parámetros p4 también cumple .*, pero con la mitad del paso de tiempo de la simulación p4 ya no la cumple, .* no se sostiene\.$/);
    expect(ACCEPTED.test(`${lost.headline.en} ${lost.headline.es}`)).toBe(false);
    const d = copy();
    d.step_check!.points_meeting = ['p4'];
    expect(seedVerdict(d, en).accepted).toBe(true);
    expect(seedVerdict(d, en).headline.en).toMatch(/^Accepted: parameter set p4 also meets/);
    d.step_check = null;
    expect(seedVerdict(d, en).accepted).toBe(true);
  });
  it('the cause of a move is said for the engine version it is known for, and only when something moves', () => {
    const cause = /The cause is the rolling resistance of crushdem 0\.11\.0/;
    const known = copy();
    known.crushdem = '0.11.0'; // the planted document carries the version that was installed when it was made
    expect(stepSentence(known, en)!.en).toMatch(cause);
    expect(stepSentence(known, es)!.es).toMatch(/La causa es la resistencia a la rodadura de crushdem 0\.11\.0/);
    const other = copy();
    other.crushdem = '0.12.0';
    expect(stepSentence(other, en)!.en).not.toMatch(/The cause/);
    const still = copy();
    still.crushdem = '0.11.0';
    for (const f of still.step_check!.feeds) for (const p of f.points) p.reading = { throughput: 'holds', net_power: 'holds' };
    expect(stepSentence(still, en)!.en).not.toMatch(/The cause/);
  });
  it('adversarial: the reading, the condition and the mean at half the step are the document’s, and a feed without a reading has no number', () => {
    const d = copy();
    d.crushdem = '0.11.0';
    const [a, b] = d.step_check!.feeds.map((f) => f.points[0]);
    a.reading = { throughput: 'holds', net_power: 'moves' };
    a.meets_on_mean = true;
    const s = stepSentence(d, en)!.en;
    expect(s).toContain('its throughput holds at 31.5/26.5 mm and 16/13.2 mm');
    expect(s).toContain('its net power moves at 31.5/26.5 mm and holds at 16/13.2 mm');
    expect(s).toContain('it still meets the held-out condition at both feeds. The cause');
    b.mean_ratios = null;
    b.meets_on_mean = null;
    b.reading = { throughput: 'no_reading', net_power: 'no_reading' };
    const t = stepSentence(d, en)!.en;
    expect(t).toContain('p4 has no reading at half the step at 16/13.2 mm: fewer than 2 runs entered.');
    expect(t).not.toContain('both feeds');
    expect(t).not.toContain('at 31.5/26.5 mm and 16/13.2 mm');
    expect(stepSentence(d, es)!.es).toContain('p4 no tiene lectura con la mitad del paso en 16/13,2 mm');
    a.mean_ratios = null;
    a.meets_on_mean = null;
    a.reading = b.reading;
    expect(stepSentence(d, en)!.en).toBe('p4 has no reading at half the step at 31.5/26.5 mm and 16/13.2 mm: fewer than 2 runs entered.');
  });
  it('the evidence counts the readings on which the seeds disagree, and says not evaluated while pending', () => {
    expect(seedVerdict(doc, en).evidence.en).toContain(`${en(doc.verdict.readings_that_differ!)} of ${en(doc.verdict.readings!)}`);
    expect(seedVerdict(doc, es).evidence.es).toContain(`${es(doc.verdict.readings_that_differ!)} de ${es(doc.verdict.readings!)}`);
    expect(seedVerdict(planted('pending', null), en).evidence.en).toContain('not evaluated');
  });
  it('several chosen points of which none is confirmed are named together', () => {
    const d = planted('not_confirmed', false);
    d.verdict.points_meeting_on_mean = ['p4', 'p7'];
    expect(seedVerdict(d, en).headline.en).toMatch(/^None of the chosen parameter sets \(p4 and p7\) meets .*, so none is confirmed\.$/);
    expect(seedVerdict(d, es).headline.es).toMatch(/^Ninguno de los conjuntos de parámetros elegidos \(p4 y p7\) cumple .*, así que ninguno queda confirmado\.$/);
  });
  it('several chosen points are named together', () => {
    const d = planted('to_confirm', null);
    d.verdict.points_meeting_on_mean = ['p4', 'p7'];
    expect(seedVerdict(d, en).headline.en).toContain('Parameter sets p4 and p7 meet');
    expect(seedVerdict(d, en).headline.es).toContain('Los conjuntos de parámetros p4 y p7 cumplen');
  });
  it('a seed is said as the three things it draws, never as the feed alone', () => {
    const s = seedsSentence(doc, en);
    for (const re of [/size and place of every rock/, /strength of every rock/, /fragments of every break/]) expect(s.en).toMatch(re);
    for (const re of [/tamaño y el lugar de cada roca/, /resistencia de cada roca/, /fragmentos de cada rotura/]) expect(s.es).toMatch(re);
    for (const result of ['pending', 'spread_not_carrying', 'to_confirm', 'confirmed', 'not_confirmed'] as const) {
      const v = seedVerdict(planted(result, null), en);
      expect(`${v.headline.en} ${v.headline.es}`, result).not.toMatch(/random feed|alimentaci[oó]n(es)? aleatoria/i);
    }
  });
  it('the seeds read are the document’s', () => {
    expect(seedsSentence(doc, en).en).toContain('1, 2 and 3');
    expect(seedsSentence(doc, en).en).toContain('4, 5 and 6');
    expect(seedsSentence(planted('to_confirm', null), en).en).not.toContain('4, 5 and 6');
  });
});

describe('the spread between seeds (DM-067)', () => {
  it('is the factor exp(sd) with its interval, per feed and quantity', () => {
    const rows = spreadRows(doc, en);
    expect(rows.map((r) => r.feed)).toEqual(['63/52', '31.5/26.5', '16/13.2']);
    const s = doc.feeds[0].spread.throughput!;
    expect(rows[0].text.throughput.en).toBe(`times ${en(Math.exp(s.sd), { digits: 3 })} (${en(Math.exp(Math.sqrt(s.variance_low)), { digits: 3 })} to ${en(Math.exp(Math.sqrt(s.variance_high)), { digits: 3 })})`);
    expect(spreadRows(doc, es)[0].text.throughput.es).toContain(`por ${es(Math.exp(s.sd), { digits: 3 })}`);
    expect([rows[0].points, rows[0].runs, rows[0].dof]).toEqual([9, 27, 18]);
  });
  it('adversarial: a null spread is a dash and the reason, from the least runs of the document', () => {
    const d = copy();
    d.feeds[1].spread.energy = null;
    d.thresholds.least_runs = 3;
    const r = spreadRows(d, en)[1];
    expect(r.text.energy.en).toBe('– (no point with 3 runs that entered)');
    expect(r.text.throughput.en).toContain('times');
  });
});

describe('what a stopped run only waited (DM-079)', () => {
  const last = held(doc, 2).points[3].runs[1].last_passage!;
  it('names the run, its last passage and the end of the run, and the factors read to that passage', () => {
    const s = waitedSentence(doc, en)!;
    const f = doc.feeds[2].spread_to_last_passage!;
    expect(s.en).toContain('At 16/13.2 mm, p3 with seed 2 passed its last rock at stroke 60 and waited to stroke 100');
    expect(s.en).toContain(`the factors are ${en(Math.exp(f.throughput!.sd), { digits: 3 })} in throughput, ${en(Math.exp(f.net_power!.sd), { digits: 3 })} in net power and ${en(Math.exp(f.energy!.sd), { digits: 3 })} in energy per kilogram`);
    expect(waitedSentence(doc, es)!.es).toContain('A 16/13,2 mm, p3 con la semilla 2 pasó su última roca en el golpe 60 y esperó hasta el golpe 100');
    expect(s.en).not.toContain('31.5');
  });
  it('says that no reading of the held-out condition changes only when none does', () => {
    expect(waitedSentence(doc, en)!.en).toContain('No reading of the held-out condition changes.');
    const d = copy();
    const run = held(d, 2).points[3].runs[1];
    run.last_passage!.ratios.throughput = run.meets ? 9 : 0.5;
    run.last_passage!.ratios.energy = run.meets ? 0.1 : 1;
    expect(waitedSentence(d, en)!.en).toContain('A reading of the held-out condition changes.');
    expect(waitedSentence(d, en)!.es).toContain('Una lectura de la condición reservada cambia.');
  });
  it('adversarial: nothing is said of a run that passed rock to its end, of a missing record or of a document of the version before', () => {
    const toEnd = copy();
    held(toEnd, 2).points[3].runs[1].last_passage!.stroke = last.strokes;
    expect(waitedSentence(toEnd, en)).toBeNull();
    const missing = copy();
    held(missing, 2).points[3].runs[1].last_passage = null;
    missing.feeds[2].spread_to_last_passage = null;
    expect(waitedSentence(missing, en)).toBeNull();
    const before = copy();
    delete held(before, 2).points[3].runs[1].last_passage;
    delete before.feeds[2].spread_to_last_passage;
    expect(waitedSentence(before, en)).toBeNull();
  });
});

describe('every point at every seed (DM-067)', () => {
  it('the plot holds the marks of the runs with ratios, the mean, the limit of the quantity and a frame around them', () => {
    const p = seedPlot(doc, '31.5/26.5', 'throughput')!;
    expect(p.points).toHaveLength(9);
    expect(p.limit).toBe(doc.thresholds.held_out.throughput_max);
    expect(seedPlot(doc, '31.5/26.5', 'energy')!.limit).toBe(doc.thresholds.held_out.energy_min);
    expect(seedPlot(doc, '31.5/26.5', 'net_power')!.limit).toBeNull();
    const p0 = p.points[0];
    expect(p0.marks.map((m) => [m.seed, m.entry])).toEqual([[1, 'complete'], [2, 'choked'], [3, 'complete']]);
    expect(p0.mean).toBe(held(doc, 1).points[0].mean_ratios!.throughput);
    // the run without ratios has no mark
    expect(seedPlot(doc, '16/13.2', 'throughput')!.points[1].marks.map((m) => m.seed)).toEqual([1, 2]);
    for (const q of p.points) for (const m of q.marks) expect(m.ratio > p.frame.y[0] && m.ratio < p.frame.y[1], `${q.id} ${m.seed}`).toBe(true);
    expect(p.limit! > p.frame.y[0] && p.limit! < p.frame.y[1]).toBe(true);
  });
  it('adversarial: a choked run of any value never moves the mean, and a point with fewer than the least entered runs has no mean', () => {
    const d = copy();
    held(d, 1).points[0].runs[1].ratios!.throughput = 500;
    expect(seedPlot(d, '31.5/26.5', 'throughput')!.points[0].mean).toBe(held(doc, 1).points[0].mean_ratios!.throughput);
    const f = seedPlot(d, '31.5/26.5', 'throughput')!;
    expect(500 < f.frame.y[1]).toBe(true);
    // a mean the document states for a point with one entered run is not shown
    const e = copy();
    held(e, 1).points[0].entered = 1;
    expect(seedPlot(e, '31.5/26.5', 'throughput')!.points[0].mean).toBeNull();
    expect(heldOutRows(e, en)[0].feeds['31.5/26.5']!.throughput).toBeNull();
    expect(heldOutRows(e, en)[0].feeds['31.5/26.5']!.why!.en).toBe('fewer than 2 runs entered');
  });
  it('the held-out rows give the state of each seed, the entered count, the means and whether the point meets at both feeds', () => {
    const rows = heldOutRows(doc, en);
    expect(rows.map((r) => r.id)).toEqual(['p0', 'p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7', 'p8']);
    const p0 = rows[0].feeds['31.5/26.5']!;
    expect(p0.seeds.map((s) => s.text.en)).toEqual(['does not meet', 'choked (upper bound of throughput)', 'does not meet']);
    expect(p0.entered).toBe(2);
    expect(rows[1].feeds['16/13.2']!.seeds[2].text.en).toBe('– (worker error)');
    expect(rows[1].feeds['16/13.2']!.seeds[2].text.es).toBe('– (error del proceso)');
    expect(rows[4].atBoth).toBe(true);
    expect(rows.filter((r) => r.atBoth)).toHaveLength(1);
  });
  it('adversarial: a point meeting on the mean at one feed only does not meet at both; an absent feed leaves it not evaluated', () => {
    const d = copy();
    held(d, 2).points[4].meets_on_mean = false;
    expect(heldOutRows(d, en)[4].atBoth).toBe(false);
    const one = planted('pending', null);
    const rows = heldOutRows(one, en);
    expect(rows[4].feeds['16/13.2']).toBeNull();
    expect(rows[4].atBoth).toBeNull();
  });
  it('the confirmation rows hold the chosen points and their new seeds, and are empty without a confirmation', () => {
    const rows = confirmationRows(doc, en);
    expect(rows.map((r) => r.id)).toEqual(['p4']);
    expect(rows[0].feeds['31.5/26.5']!.seeds.map((s) => s.seed)).toEqual([4, 5, 6]);
    expect(rows[0].atBoth).toBe(true);
    expect(confirmationRows(planted('to_confirm', null), en)).toEqual([]);
  });
});

describe('the region read with the spread (DM-067)', () => {
  it('gives the candidates not implausible and in the box, as read and with the spread', () => {
    const rows = regionRows(doc, en);
    expect(rows.map((r) => r.id)).toEqual(['as_read', 'with_spread']);
    expect(rows[0].text.en).toContain(`${en(doc.region!.as_read.non_implausible!, { decimals: 0 })} of ${en(doc.region!.as_read.candidates!, { decimals: 0 })}`);
    expect(rows[1].text.en).toContain(`${en(doc.region!.with_spread!.in_box, { decimals: 0 })} of them in the box`);
  });
  it('adversarial: a pending document, a missing spread reading and a region with a reason are said, never zero', () => {
    for (const r of regionRows(planted('pending', null), en)) expect(r.text.en).toContain('not evaluated');
    const d = copy();
    d.region!.with_spread = null;
    expect(regionRows(d, en)[1].text.en).toContain('–');
    const e = copy();
    e.region!.as_read = { candidates: null, non_implausible: null, screened_out: null, in_box: 0, reason: 'too few runs', noise_variance: null };
    expect(regionRows(e, en)[0].quote).toBe('too few runs');
    expect(regionRows(e, en)[0].text.en).not.toContain('0 of');
  });
});

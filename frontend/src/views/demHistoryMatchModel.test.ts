// The model of the history-matching section (DM-048), on the committed document `data/derived/dem/history-match.json` and on documents planted
// from it: the verdict summary with its clauses and kills, the region share by wave under each failed-run rule, the calibration runs in the
// ratio plane with the box and the limits, and the nine held-out points at both feeds. Every expected number is counted here from the
// document's own runs, never typed from a run, so a change of the committed bake moves both sides.
import { formatNumber } from '@fasl-work/caos-app-shell';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { conform, DEM_HISTORY_MATCH, type DemHistoryMatch } from '../lib/contract.types';
import { feedClassText } from './demModel';
import { heldOutRows, historyMatchCounts, isPending, isSizeLaw, studyLabel, planeKey, planeReadout, PRODUCT_NOT_READ, ratioPlane, regionShare, scopeSentence, verdictSummary, HM_FEEDS, HM_RULES } from './demHistoryMatchModel';

const doc = JSON.parse(readFileSync(new URL('../../../data/derived/dem/history-match.json', import.meta.url), 'utf8')) as DemHistoryMatch;
const fixture = JSON.parse(readFileSync(new URL('../../../docs/contracts/fixtures/data/derived/dem/history-match.json', import.meta.url), 'utf8')) as DemHistoryMatch;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (v: DemHistoryMatch): Mutable<DemHistoryMatch> => JSON.parse(JSON.stringify(v)) as Mutable<DemHistoryMatch>;
const en = (v: number | null | undefined, o?: { digits?: number; decimals?: number }) => formatNumber(v, 'en', o);
const es = (v: number | null | undefined, o?: { digits?: number; decimals?: number }) => formatNumber(v, 'es', o);
const allRuns = doc.calibration_waves.flatMap((w) => w.runs);
// dem-history-match 1.1.0: a size-law study built by the real builder from planted runs (result at_edge); no bake writes this file
const sizeLawFixture = JSON.parse(readFileSync(new URL('../../../tests/fixtures/dem/history-match-size-law-planted.json', import.meta.url), 'utf8')) as DemHistoryMatch;

describe('the size-law document against the descriptor (dem-history-match 1.1.0, DM-055)', () => {
  it('the size-law fixture conforms, with its eighth parameter, kill 4, the edge reading and the result at_edge', () => {
    expect(conform(sizeLawFixture, { object: DEM_HISTORY_MATCH })).toEqual([]);
    expect(sizeLawFixture.verdict.result).toBe('at_edge');
    expect(sizeLawFixture.verdict.edge?.threshold).toBeCloseTo(2.25, 12);
    expect(sizeLawFixture.verdict.kills.size_law_not_carrying?.fired).toBe(false);
    expect(sizeLawFixture.calibration_waves[0].runs[0].values.size_exponent).toBeTypeOf('number');
    // the seven-parameter documents carry none of the three
    for (const d of [doc, fixture]) {
      expect(d.verdict.edge).toBeUndefined();
      expect(d.verdict.kills.size_law_not_carrying).toBeUndefined();
    }
  });
  it('adversarial: a size-law document with a malformed edge or kill 4, or an unknown result, does not conform', () => {
    const badEdge = copy(sizeLawFixture);
    (badEdge.verdict.edge as unknown as Record<string, unknown>).at_edge = 'yes';
    expect(conform(badEdge, { object: DEM_HISTORY_MATCH }).join(' ')).toContain('at_edge');
    const badKill = copy(sizeLawFixture);
    (badKill.verdict.kills.size_law_not_carrying as unknown as Record<string, unknown>).points_meeting_at_every_feed = 'p1';
    expect(conform(badKill, { object: DEM_HISTORY_MATCH }).join(' ')).toContain('size_law_not_carrying');
    const badResult = copy(sizeLawFixture);
    (badResult.verdict as unknown as Record<string, unknown>).result = 'edge';
    expect(conform(badResult, { object: DEM_HISTORY_MATCH }).join(' ')).toContain('result');
  });
});

describe('the history-matching model (DM-048)', () => {
  it('the committed document conforms to the descriptor and the verdict summary reads its numbers', () => {
    expect(conform(doc, { object: DEM_HISTORY_MATCH })).toEqual([]);
    expect(conform(fixture, { object: DEM_HISTORY_MATCH })).toEqual([]);
    const s = verdictSummary(doc, en);
    expect(s.result).toBe(doc.verdict.result);
    expect(s.pending).toBeNull();
    const c1 = doc.verdict.clause_1;
    expect(s.clauses.map((c) => c.id)).toEqual(['clause_1', 'clause_2']);
    // clause 1: the survivors in the box, from the document (2,572 of 26,157 at the committed bake)
    expect(s.clauses[0].evidence.en).toContain(en(c1.in_box));
    expect(s.clauses[0].evidence.en).toContain(en(c1.survivors));
    expect(s.clauses[0].evidence.en).toContain(en(c1.candidates));
    // the Spanish text takes the numbers of the formatter it is given: the reader's language (here the Spanish one)
    expect(verdictSummary(doc, es).clauses[0].evidence.es).toContain(es(c1.in_box));
    expect(s.clauses[0].state).toBe(c1.met ? 'met' : 'not met');
    // clause 2: the points meeting at each feed, and at both
    const meeting = doc.verdict.clause_2.points_meeting!;
    for (const feed of HM_FEEDS) for (const id of meeting[feed]) expect(s.clauses[1].evidence.en).toContain(id);
    expect(s.clauses[1].state).toBe(doc.verdict.clause_2.met ? 'met' : 'not met');
    // the three kills, each with whether it fired and its evidence
    expect(s.kills.map((k) => k.id)).toEqual(['region_empty', 'held_out_throughput', 'parameter_outside_range']);
    expect(s.kills.map((k) => k.state)).toEqual([doc.verdict.kills.region_empty.fired, doc.verdict.kills.held_out_throughput.fired, doc.verdict.kills.parameter_outside_range.fired].map((f) => (f ? 'fired' : 'not fired')));
    const k2 = doc.verdict.kills.held_out_throughput.feeds['31.5/26.5']!;
    expect(s.kills[1].evidence.en).toContain(`${k2.above_limit} of ${k2.runs_with_ratios}`);
    // the result is said plainly and never as a calibrated model
    const scope = scopeSentence(doc, en);
    expect(scope.en).toContain(`${doc.parameters.length} open parameters`);
    expect(scope.en).toContain(`${doc.calibration_waves.length} calibration waves of ${doc.calibration_waves[0].runs.length} runs`);
    expect(scope.es).toContain('antes de las corridas');
    expect(s.headline.en).toMatch(/^Neither accepted nor killed/);
    expect(s.headline.es).toMatch(/^Ni aceptado ni descartado/);
    for (const text of [s.headline, ...s.clauses.map((c) => c.title), ...s.clauses.map((c) => c.evidence), ...s.kills.map((k) => k.title), ...s.kills.map((k) => k.evidence)]) {
      expect(`${text.en} ${text.es}`).not.toMatch(/\bcalibrated\b|\bcalibrado\b|\bcalibrada\b/i);
      expect(`${text.en} ${text.es}`).not.toMatch(/classical|state of the art|beyond|sota|BS-\d|clásic|estado del arte|más allá/i);
    }
  });

  it('the region share by wave is the document\'s share under each failed-run rule', () => {
    const r = regionShare(doc, en);
    expect(r.waves).toEqual(doc.calibration_waves.map((w) => w.wave));
    expect(r.series.map((s) => s.rule)).toEqual([...HM_RULES]);
    for (const s of r.series) {
      s.values.forEach((v, i) => {
        const share = doc.calibration_waves[i].regions_by_rule![s.rule].share;
        expect(v).toBeCloseTo(share! * 100, 9);
      });
    }
    // wave 4 under the choke screen, the primary rule: 26.2 percent at the committed bake (its survivors over its candidates)
    const w4 = doc.calibration_waves.find((w) => w.wave === 4)!.regions_by_rule!['2026-12-12-choke-screen'];
    const primary = r.series.find((s) => s.rule === doc.primary_rule)!;
    expect(primary.text[r.waves.indexOf(4)]).toBe(en((w4.non_implausible! / w4.candidates!) * 100, { decimals: 1 }));
    expect(primary.primary).toBe(true);
    expect(r.series.filter((s) => s.primary)).toHaveLength(1);
    expect(r.series.every((s) => s.name.en.length > 0 && s.name.es.length > 0)).toBe(true);
  });

  it('the calibration plane holds the runs with ratios by entry and the box and the limits of the document', () => {
    const p = ratioPlane(doc);
    const withRatios = allRuns.filter((r) => r.ratios !== null);
    const cal = p.points.filter((q) => q.group === 'calibration');
    expect(cal).toHaveLength(withRatios.length);
    expect(p.withoutRatios.filter((id) => id.startsWith('w'))).toEqual(allRuns.filter((r) => r.ratios === null).map((r) => r.id));
    for (const q of cal) {
      const run = allRuns.find((r) => r.id === q.id)!;
      expect(q.throughput).toBe(run.ratios!.throughput);
      expect(q.netPower).toBe(run.ratios!.net_power);
      expect(q.entry).toBe(run.entry ?? 'none');
    }
    for (const entry of ['complete', 'drained', 'choked'] as const) expect(cal.filter((q) => q.entry === entry)).toHaveLength(withRatios.filter((r) => r.entry === entry).length);
    expect(p.box).toEqual({ throughput: doc.thresholds.calibration_box.throughput, netPower: doc.thresholds.calibration_box.net_power });
    expect(p.limits).toEqual({ throughputMax: doc.thresholds.held_out.throughput_max, energyMin: doc.thresholds.held_out.energy_min, killThroughput: doc.thresholds.kill_throughput });
    // the runs in the box are those the document names (none at the committed bake)
    expect(cal.filter((q) => q.inBox).map((q) => q.id)).toEqual(doc.verdict.clause_1.runs_in_box);
    // the held-out points of each feed are marked apart, in their own groups, with the document's `meets`
    for (const wave of doc.held_out_waves) {
      const group = p.points.filter((q) => q.group === wave.feed_class);
      expect(group.map((q) => q.id)).toEqual(wave.runs.filter((r) => r.ratios !== null).map((r) => r.id));
      for (const q of group) expect(q.meets).toBe(wave.runs.find((r) => r.id === q.id)!.meets);
    }
    // the frame holds every point and the box on logarithmic axes
    for (const q of p.points) {
      expect(q.throughput).toBeGreaterThanOrEqual(p.frame.x[0]);
      expect(q.throughput).toBeLessThanOrEqual(p.frame.x[1]);
      expect(q.netPower).toBeGreaterThanOrEqual(p.frame.y[0]);
      expect(q.netPower).toBeLessThanOrEqual(p.frame.y[1]);
    }
    expect(p.frame.x[0]).toBeGreaterThan(0);
    expect(p.frame.y[0]).toBeGreaterThan(0);
    expect(p.frame.x[1]).toBeGreaterThan(p.limits.killThroughput);
    const counts = historyMatchCounts(doc);
    expect(counts.calibrationRuns).toBe(allRuns.length);
    expect(counts.calibrationWithRatios).toBe(withRatios.length);
    expect(counts.heldOutRuns).toBe(doc.held_out_waves.reduce((a, w) => a + w.runs.length, 0));
    expect(counts.heldOutMeeting['31.5/26.5']).toBe(doc.verdict.clause_2.points_meeting!['31.5/26.5'].length);
    expect(counts.heldOutMeeting['16/13.2']).toBe(doc.verdict.clause_2.points_meeting!['16/13.2'].length);
  });

  it('the held-out rows are the nine points at both feeds with the condition read per run', () => {
    const rows = heldOutRows(doc);
    expect(rows.map((r) => r.id)).toEqual(['p0', 'p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7', 'p8']);
    const lim = doc.thresholds.held_out;
    for (const row of rows) {
      for (const feed of HM_FEEDS) {
        const raw = doc.held_out_waves.find((w) => w.feed_class === feed)!.runs.find((r) => r.id === row.id)!;
        const cell = row.feeds[feed];
        expect(cell.status).toBe(raw.status);
        expect(cell.throughput).toBe(raw.ratios ? raw.ratios.throughput : null);
        expect(cell.energy).toBe(raw.ratios ? raw.ratios.energy : null);
        if (raw.ratios === null) {
          expect(cell.met).toBeNull();
          expect(cell.reason).toBe('no_ratios');
        } else {
          expect(cell.met).toBe(raw.meets);
          // a run that meets is inside both limits and never choked
          if (cell.met) {
            expect(raw.entry).not.toBe('choked');
            expect(raw.ratios.throughput).toBeLessThanOrEqual(lim.throughput_max);
            expect(raw.ratios.energy).toBeGreaterThanOrEqual(lim.energy_min);
          } else expect(cell.reason).not.toBeNull();
        }
      }
      expect(row.atEveryFeed).toBe(doc.verdict.clause_2.points_meeting_at_every_feed!.includes(row.id));
    }
    // p2 meets at the first feed and fails the energy limit at the second, so no point meets at both
    const p2 = rows.find((r) => r.id === 'p2')!;
    expect(p2.feeds['31.5/26.5'].met).toBe(true);
    expect(p2.feeds['16/13.2'].met).toBe(false);
    expect(p2.feeds['16/13.2'].reason).toBe('energy');
    expect(rows.some((r) => r.atEveryFeed)).toBe(false);
    // a choked run at the first feed has a throughput that is an upper bound and does not meet
    const p0 = rows[0].feeds['31.5/26.5'];
    expect(p0.entry).toBe('choked');
    expect(p0.met).toBe(false);
    expect(p0.reason).toBe('choked');
  });

  it('adversarial: a pending document, a run without ratios, a choked run that claims to meet and an empty points_meeting are read as planted', () => {
    // pending: wave 4 and the held-out files absent; the clauses are null and none is read as met
    const pending = copy(doc);
    pending.held_out_waves = [];
    pending.files.missing = ['wave-04-31.5-26.5.json', 'wave-04-16-13.2.json'];
    pending.verdict.result = 'pending';
    pending.verdict.pending_reason = 'the held-out wave files wave-04-31.5-26.5.json and wave-04-16-13.2.json are missing';
    pending.verdict.clause_2 = { met: null, reading: 'per_parameter_set', feeds: ['31.5/26.5', '16/13.2'], points_meeting: null, points_meeting_at_every_feed: null };
    pending.verdict.kills.held_out_throughput = { fired: null, limit: 2, feeds: {} };
    expect(isPending(pending)).toBe(true);
    expect(isPending(doc)).toBe(false);
    const s = verdictSummary(pending, en);
    expect(s.result).toBe('pending');
    expect(s.pending).toBe(pending.verdict.pending_reason);
    expect(s.headline.en).toMatch(/^Pending/);
    expect(s.headline.es).toMatch(/^Pendiente/);
    expect(s.clauses[1].state).toBe('not evaluated');
    expect(s.clauses[1].evidence.en).toMatch(/Cannot be evaluated/);
    expect(s.kills[1].state).toBe('not evaluated');
    expect(`${s.headline.en} ${s.clauses.map((c) => c.evidence.en).join(' ')}`).not.toMatch(/undefined|NaN|null/);
    expect(heldOutRows(pending)).toEqual([]);
    expect(ratioPlane(pending).points.every((q) => q.group === 'calibration')).toBe(true);

    // a held-out run without ratios: a dash and its status, never zero
    const noRatios = copy(doc);
    const run = noRatios.held_out_waves[1].runs[3];
    run.ratios = null;
    run.meets = null;
    run.entry = null;
    run.status = 'worker_error';
    const cell = heldOutRows(noRatios)[3].feeds['16/13.2'];
    expect(cell.throughput).toBeNull();
    expect(cell.energy).toBeNull();
    expect(cell.met).toBeNull();
    expect(cell.status).toBe('worker_error');
    expect(cell.reason).toBe('no_ratios');
    expect(ratioPlane(noRatios).points.some((q) => q.group === '16/13.2' && q.id === run.id)).toBe(false);
    expect(ratioPlane(noRatios).withoutRatios).toContain(run.id);

    // a choked held-out run whose `meets` is planted true is never read as meeting
    const choked = copy(doc);
    const liar = choked.held_out_waves[0].runs.find((r) => r.id === 'p0')!;
    liar.meets = true;
    expect(liar.entry).toBe('choked');
    const lied = heldOutRows(choked)[0].feeds['31.5/26.5'];
    expect(lied.met).toBe(false);
    expect(lied.reason).toBe('choked');
    expect(ratioPlane(choked).points.find((q) => q.group === '31.5/26.5' && q.id === 'p0')!.meets).toBe(false);
    expect(historyMatchCounts(choked).heldOutMeeting['31.5/26.5']).toBe(historyMatchCounts(doc).heldOutMeeting['31.5/26.5']);

    // an empty points_meeting reads as none, not as a blank or the word undefined
    const none = copy(doc);
    none.verdict.clause_2.points_meeting = { '31.5/26.5': [], '16/13.2': [] };
    none.verdict.clause_2.points_meeting_at_every_feed = [];
    const evidence = verdictSummary(none, en).clauses[1].evidence;
    expect(evidence.en).toMatch(/none/);
    expect(evidence.es).toMatch(/ninguno/);
    expect(`${evidence.en} ${evidence.es}`).not.toMatch(/undefined|\[\]|NaN/);
  });

  it('the calibration feed is the one the document\'s calibration waves state, never a typed 63/52', () => {
    const other = copy(doc);
    for (const w of other.calibration_waves) (w as { feed_class: string }).feed_class = '40/30';
    const texts = (d: DemHistoryMatch, num: typeof en) => {
      const plane = ratioPlane(d);
      const point = plane.points.find((q) => q.group === 'calibration')!;
      return [scopeSentence(d, num), ...planeKey(plane.points, num, plane.calibrationFeed).map((k) => k.label), planeReadout(point, num, plane.calibrationFeed)].flatMap((t) => [t.en, t.es]).join(' | ');
    };
    const shown = texts(other, en);
    expect(ratioPlane(other).calibrationFeed).toBe('40/30');
    expect(shown).toContain('40/30 mm');
    expect(shown).not.toContain('63/52');
    expect(texts(doc, en)).toContain('63/52 mm');
    // no calibration wave: a dash, never a feed
    const none = copy(doc);
    none.calibration_waves = [];
    expect(ratioPlane(none).calibrationFeed).toBeNull();
    expect(scopeSentence(none, en).en).toContain('at – mm');
    expect(scopeSentence(none, en).en).not.toContain('63/52');
  });
});

// ---------------------------------------------------------------------------------------------------------------------------------
// The size-law study (DM-058): the same functions on the size-law fixture and on documents planted from it.
// ---------------------------------------------------------------------------------------------------------------------------------

describe('the size-law study in the model (DM-058)', () => {
  const sl = sizeLawFixture;
  const edgeOf = (d: DemHistoryMatch) => d.verdict.edge!;

  it('the study is told from the parameters and named by its package version from the document', () => {
    expect(isSizeLaw(sl)).toBe(true);
    expect(isSizeLaw(doc)).toBe(false);
    expect(studyLabel(doc, en).en).toBe(`Seven open parameters (crushdem ${doc.crushdem})`);
    expect(studyLabel(doc, en).es).toBe(`Siete parámetros abiertos (crushdem ${doc.crushdem})`);
    expect(studyLabel(sl, en).en).toBe(`Seven parameters and the size-law exponent (crushdem ${sl.crushdem})`);
    expect(studyLabel(sl, en).es).toBe(`Siete parámetros y el exponente de la ley de tamaño (crushdem ${sl.crushdem})`);
    const other = copy(sl);
    (other as { crushdem: string }).crushdem = '9.9.9';
    expect(studyLabel(other, en).en).toContain('crushdem 9.9.9');
  });

  it('the at_edge fixture says it is not an acceptance, states kill 4 and the edge reading from the document', () => {
    const s = verdictSummary(sl, en);
    expect(s.result).toBe('at_edge');
    const e = edgeOf(sl);
    expect(s.headline.en).toContain('At the edge of the physical range');
    expect(s.headline.en).toContain('not an acceptance');
    expect(s.headline.en).toContain(en(e.threshold, { decimals: 3 }));
    expect(s.headline.en).toContain(en(e.upper, { decimals: 3 }));
    expect(verdictSummary(sl, es).headline.es).toContain(es(e.threshold, { decimals: 3 }));
    expect(s.headline.es).toMatch(/borde/);
    expect(s.headline.es).toMatch(/no es una aceptación/);
    expect(`${s.headline.en} ${s.headline.es}`).not.toMatch(/Neither|Ni aceptado|calibrated|calibrad/i);
    expect(s.kills.map((k) => k.id)).toEqual(['region_empty', 'held_out_throughput', 'parameter_outside_range', 'size_law_not_carrying']);
    const k4 = s.kills[3];
    expect(k4.state).toBe('not fired');
    expect(k4.title.en).toBe('Kill 4: no single parameter set meets the held-out condition at both feeds, so the size law within its physical range does not carry the gap');
    for (const id of sl.verdict.kills.size_law_not_carrying!.points_meeting_at_every_feed!) expect(k4.evidence.en).toContain(id);
    expect(s.edge).not.toBeNull();
    expect(s.edge!.state).toBe('at edge');
    expect(s.edge!.threshold).toBe(e.threshold);
    expect(s.edge!.upper).toBe(e.upper);
    expect(s.edge!.points.map((p) => [p.id, p.sizeExponent])).toEqual(e.points!.map((p) => [p.id, p.size_exponent]));
    for (const p of e.points!) {
      expect(s.edge!.evidence.en).toContain(p.id);
      expect(s.edge!.evidence.en).toContain(en(p.size_exponent, { decimals: 3 }));
      expect(verdictSummary(sl, es).edge!.evidence.es).toContain(es(p.size_exponent, { decimals: 3 }));
    }
    expect(s.edge!.evidence.en).toContain(en(e.threshold, { decimals: 3 }));
    // a seven-parameter document has no kill 4 and no edge
    const seven = verdictSummary(doc, en);
    expect(seven.edge).toBeNull();
    expect(seven.kills).toHaveLength(3);
    expect(seven.headline.en).toContain('Neither accepted nor killed');
  });

  it('the scope sentence names the eighth parameter with its range, and a seven-parameter document does not', () => {
    const p = sl.parameters.find((q) => q.name === 'size_exponent')!;
    const t = scopeSentence(sl, en);
    expect(t.en).toContain('the eighth');
    expect(t.en).toMatch(/size law of the fracture energy/);
    expect(t.en).toContain(en(p.low, { decimals: 2 }));
    expect(t.en).toContain(en(p.high, { decimals: 2 }));
    expect(t.es).toMatch(/ley de tamaño de la energía de fractura/);
    // the held-out feeds are joined with a word: a slash between two classes written with a slash cannot be read (#194)
    const [a, b] = sl.held_out_waves.map((w) => w.feed_class);
    expect(t.en).toContain(`runs at ${feedClassText(a, en)} and ${feedClassText(b, en)} mm`);
    expect(scopeSentence(sl, es).es).toContain(`corridas a ${feedClassText(a, es)} y ${feedClassText(b, es)} mm`);
    expect(`${t.en} ${t.es}`).not.toContain(' / ');
    expect(scopeSentence(doc, en).en).not.toMatch(/size law|eighth/);
    expect(scopeSentence(doc, en).es).not.toMatch(/ley de tamaño|octavo/);
  });

  it('adversarial: not at edge reads accepted, and an exponent below the threshold is never reported at the edge', () => {
    const acc = copy(sl);
    acc.verdict.result = 'accepted';
    acc.verdict.edge!.at_edge = false;
    acc.verdict.edge!.points = [
      { id: 'p1', size_exponent: 2.1 },
      { id: 'p4', size_exponent: 2.26 },
    ];
    const s = verdictSummary(acc, en);
    expect(s.edge!.state).toBe('not at edge');
    expect(s.headline.en).toMatch(/^Accepted/);
    expect(s.headline.en).not.toMatch(/edge of the physical range/);
    expect(s.edge!.evidence.en).toContain(en(2.1, { decimals: 3 }));
  });

  it('adversarial: kill 4 fired is a killed headline that names Kill 4, and the document with the edge null is not evaluated', () => {
    const k = copy(sl);
    k.verdict.result = 'killed';
    k.verdict.clause_2 = { ...k.verdict.clause_2, met: false, points_meeting_at_every_feed: [] };
    k.verdict.kills.size_law_not_carrying = { fired: true, points_meeting_at_every_feed: [] };
    k.verdict.edge!.points = [];
    k.verdict.edge!.at_edge = null;
    const s = verdictSummary(k, en);
    expect(s.kills[3].state).toBe('fired');
    expect(s.kills[3].evidence.en).toMatch(/none/);
    expect(s.kills[3].evidence.es).toMatch(/ninguno/);
    expect(s.headline.en).toMatch(/^Killed/);
    expect(s.headline.en).toContain('Kill 4');
    expect(s.headline.es).toContain('Descarte 4');
    expect(s.edge!.state).toBe('not evaluated');
    expect(`${s.edge!.evidence.en} ${s.headline.en}`).not.toMatch(/undefined|NaN|\[\]/);
    // both a fired kill 1 and kill 4 are named
    k.verdict.kills.region_empty.fired = true;
    const two = verdictSummary(k, en).headline.en;
    expect(two).toContain('Kill 1');
    expect(two).toContain('Kill 4');
  });

  it('adversarial: a pending size-law document quotes its reason, evaluates no edge and no kill 4', () => {
    const p = copy(sl);
    p.verdict.result = 'pending';
    p.verdict.pending_reason = 'the held-out wave files are missing';
    p.verdict.clause_2 = { met: null, reading: 'per_parameter_set', feeds: ['31.5/26.5', '16/13.2'], points_meeting: null, points_meeting_at_every_feed: null };
    p.verdict.kills.size_law_not_carrying = { fired: null, points_meeting_at_every_feed: null };
    p.verdict.edge!.points = null;
    p.verdict.edge!.at_edge = null;
    const s = verdictSummary(p, en);
    expect(s.pending).toBe('the held-out wave files are missing');
    expect(s.headline.en).toMatch(/^Pending/);
    expect(s.kills[3].state).toBe('not evaluated');
    expect(s.edge!.state).toBe('not evaluated');
    expect(s.edge!.points).toEqual([]);
  });

  it('the held-out rows carry each point\'s size exponent from the document, null for a seven-parameter document', () => {
    const rows = heldOutRows(sl);
    expect(rows.length).toBeGreaterThan(0);
    for (const r of rows) {
      const raw = sl.held_out_waves.flatMap((w) => w.runs).find((q) => q.id === r.id)!;
      expect(r.sizeExponent).toBe(raw.values.size_exponent);
    }
    for (const r of heldOutRows(doc)) expect(r.sizeExponent).toBeNull();
    // a point whose run lacks the value is null, never zero
    const none = copy(sl);
    delete (none.held_out_waves[0].runs[0].values as Record<string, unknown>).size_exponent;
    delete (none.held_out_waves[1].runs[0].values as Record<string, unknown>).size_exponent;
    expect(heldOutRows(none)[0].sizeExponent).toBeNull();
  });

  it('adversarial: a calibration wave before the last with a primary share of 0 is named in the note, and a fixture without one has none', () => {
    expect(regionShare(sl, en).emptyBeforeLast).toEqual([]);
    expect(regionShare(sl, en).emptyNote).toBeNull();
    expect(regionShare(doc, en).emptyBeforeLast).toEqual(doc.calibration_waves.filter((w, i, a) => i < a.length - 1 && w.regions_by_rule?.[doc.primary_rule].share === 0).map((w) => w.wave));
    const e = copy(sl);
    const w2 = e.calibration_waves[1];
    w2.regions_by_rule![e.primary_rule].share = 0;
    w2.regions_by_rule![e.primary_rule].non_implausible = 0;
    const r = regionShare(e, en);
    expect(r.emptyBeforeLast).toEqual([w2.wave]);
    expect(r.emptyNote!.en).toContain(String(w2.wave));
    expect(r.emptyNote!.en).toMatch(/rule that admits stopped runs, screened for chokes/);
    expect(r.emptyNote!.en).toMatch(/as written before the run/);
    expect(r.emptyNote!.es).toMatch(/filtrad[ao] por atascos|filtro de atascos/);
    // the last wave is read by the verdict, never by this note; a null share is not zero
    const last = copy(sl);
    last.calibration_waves[last.calibration_waves.length - 1].regions_by_rule![last.primary_rule].share = 0;
    last.calibration_waves[0].regions_by_rule = null;
    expect(regionShare(last, en).emptyBeforeLast).toEqual([]);
    // the other rules at 0 do not count
    const other = copy(sl);
    other.calibration_waves[1].regions_by_rule!['2026-12-08'].share = 0;
    expect(regionShare(other, en).emptyBeforeLast).toEqual([]);
  });
});

interface ProductRow { size_mm: number; measured_pct: number; simulated_pct: number }
interface Products { waves: { wave: number; feed_class: string; runs: { id: string; emulator_entry: string | null; passing: ProductRow[] | null }[] }[] }
/** The runs a products file would make the sentence false for: completed or drained, and finer than measured at a sieve or never coarser. */
const notCoarser = (p: Products): string[] =>
  p.waves
    .flatMap((w) => w.runs)
    .filter((r) => (r.emulator_entry === 'complete' || r.emulator_entry === 'drained') && r.passing !== null)
    .filter((r) => r.passing!.some((x) => x.simulated_pct > x.measured_pct) || !r.passing!.some((x) => x.simulated_pct < x.measured_pct))
    .map((r) => r.id);

describe('what the rules do not read: the size of the product (DM-069)', () => {
  const examples = new URL('../../../data/examples/', import.meta.url);
  // every study folder with its held-out waves, so a study cannot be shown without the products its sentence rests on
  const studies = readdirSync(examples).filter((d) => existsSync(new URL(`${d}/wave-04-16-13.2.json`, examples)));

  it('the sentence is true of the committed products of every study that has its held-out waves', () => {
    expect(studies).toContain('history-match');
    for (const study of studies) {
      const p = JSON.parse(readFileSync(new URL(`${study}/products.json`, examples), 'utf8')) as Products;
      const entered = p.waves.flatMap((w) => w.runs).filter((r) => r.emulator_entry === 'complete' || r.emulator_entry === 'drained');
      expect(entered.length, study).toBeGreaterThan(0);
      expect(notCoarser(p), study).toEqual([]);
    }
    expect(PRODUCT_NOT_READ.en).toContain('no rule of this study reads');
    expect(PRODUCT_NOT_READ.en).toContain('coarser than the measured one');
    expect(PRODUCT_NOT_READ.es).toContain('ninguna regla de este estudio lee');
    expect(PRODUCT_NOT_READ.es).toContain('más grueso que el medido');
  });

  it('adversarial: a drained run finer than measured at one sieve is named, and a choked one is not', () => {
    const p = JSON.parse(readFileSync(new URL('history-match/products.json', examples), 'utf8')) as Products;
    const runs = p.waves.flatMap((w) => w.runs);
    const whole = runs.find((r) => r.emulator_entry === 'drained' && r.passing !== null)!;
    whole.passing![0].simulated_pct = whole.passing![0].measured_pct + 0.1;
    const choked = runs.find((r) => r.emulator_entry !== 'complete' && r.emulator_entry !== 'drained' && r.passing !== null)!;
    choked.passing![0].simulated_pct = choked.passing![0].measured_pct + 0.1;
    expect(notCoarser(p)).toEqual([whole.id]);
  });
});

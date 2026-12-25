// The arithmetic of the jaw-test section (JT-011, JT-012) against the committed document jaw-tests/study.json and documents planted from it: every
// number is the document's, the outcome is read and never recomputed, the ablations and the left-out test stay out of every ranking.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { JawTestsStudy } from '../../lib/contract.types';
import { jtClosing, jtComparison, jtDefault, jtErrorPlot, jtLeftOut, jtRows, jtTest, jtVerdict } from './jawTestsModel';

const doc = JSON.parse(readFileSync(new URL('../../../../data/derived/jaw-tests/study.json', import.meta.url), 'utf8')) as JawTestsStudy;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<JawTestsStudy> => structuredClone(doc) as Mutable<JawTestsStudy>;
const num = (v: number, d: number) => v.toFixed(d);
const by = (id: string) => doc.methods.find((m) => m.id === id)!;

describe('the outcome of the written rule', () => {
  it('says not accepted with each clause as the document reads it, and its number', () => {
    const v = jtVerdict(doc, num);
    expect(v.accepted).toBe(false);
    expect(v.tone).toBe('warn');
    expect(v.met).toBe(0);
    expect(v.headline.en).toContain('not accepted');
    expect(v.headline.es).toContain('no aceptado');
    expect(v.clauses.map((c) => c.id)).toEqual(doc.rule.clauses.map((c) => c.id));
    expect(v.clauses.map((c) => c.met)).toEqual([false, false, false]);
    expect(v.clauses.map((c) => c.statement.es)).toEqual(doc.rule.clauses.map((c) => c.statement.es));
    expect(v.clauses.map((c) => c.number)).toEqual([-doc.comparison.product.one_out.relative, doc.comparison.product.one_out.interval[1], doc.comparison.product.mixture_out.difference]);
    expect(v.energy.en).toContain('not accepted');
    expect(v.energy.en).toContain(num(doc.comparison.energy.one_out.error, 1));
    expect(v.energy.en).toContain(by(doc.comparison.energy.one_out.best_alternative).name.en);
  });
  it('adversarial: a planted accepted outcome changes the headline, the tone and the clauses', () => {
    const d = copy();
    d.outcome.product.outcome = 'accepted';
    for (const k of Object.keys(d.outcome.product.clauses) as (keyof typeof d.outcome.product.clauses)[]) d.outcome.product.clauses[k] = true;
    const v = jtVerdict(d, num);
    expect([v.accepted, v.tone, v.met]).toEqual([true, 'good', 3]);
    expect(v.headline.en).not.toContain('not accepted');
    expect(v.headline.en).toContain('accepted');
    expect(v.headline.es).not.toContain('no aceptado');
    expect(v.clauses.every((c) => c.met)).toBe(true);
  });
  it('adversarial: the outcome is read, never recomputed: one clause met alone is counted and the outcome stays not accepted', () => {
    const d = copy();
    d.outcome.product.clauses.mixture_difference_below_zero = true;
    const v = jtVerdict(d, num);
    expect([v.accepted, v.met]).toEqual([false, 1]);
    expect(v.clauses.map((c) => c.met)).toEqual([false, false, true]);
  });
});

describe('the methods, the comparison and the chart', () => {
  it('one row per method in the order of the document, with the errors, fines, oversize over 4 mm, energy and the best alternative of each protocol', () => {
    const rows = jtRows(doc);
    expect(rows.map((r) => r.id)).toEqual(doc.methods.map((m) => m.id));
    for (const r of rows) {
      const m = by(r.id);
      expect([r.role, r.stored]).toEqual([m.role, m.run === 'stored']);
      expect([r.error.one_out, r.error.mixture_out]).toEqual([m.protocols.one_out.mean_error, m.protocols.mixture_out.mean_error]);
      expect(r.fines.one_out).toBe(m.protocols.one_out.mean_dust);
      expect(r.oversize.mixture_out).toBe(m.protocols.mixture_out.mean_over_4mm);
      expect(r.energy.one_out).toBe(m.energy?.one_out.mean_error ?? null);
    }
    expect(rows.filter((r) => r.best.one_out).map((r) => r.id)).toEqual([doc.comparison.product.one_out.best_alternative]);
    expect(rows.filter((r) => r.best.mixture_out).map((r) => r.id)).toEqual([doc.comparison.product.mixture_out.best_alternative]);
  });
  it('the comparison per protocol is the document', () => {
    const c = jtComparison(doc);
    expect(c.map((x) => x.protocol)).toEqual(['one_out', 'mixture_out']);
    for (const x of c) {
      const s = doc.comparison.product[x.protocol];
      expect([x.best.id, x.error, x.bestError, x.difference, x.interval, x.betterIn, x.tests]).toEqual([s.best_alternative, s.error, s.best_error, s.difference, s.interval, s.better_in, s.tests]);
      expect(x.name).toEqual(doc.protocols.find((p) => p.id === x.protocol)!.name);
    }
  });
  it('adversarial: the error chart holds the methods ordered by the error with one test out, never an ablation', () => {
    const p = jtErrorPlot(doc);
    const want = doc.methods.filter((m) => m.role !== 'ablation').sort((a, b) => a.protocols.one_out.mean_error - b.protocols.one_out.mean_error);
    expect(p.series.map((s) => s.id)).toEqual(want.map((m) => m.id));
    expect(p.series.map((s) => s.oneOut)).toEqual(want.map((m) => m.protocols.one_out.mean_error));
    expect(p.series.map((s) => s.mixtureOut)).toEqual(want.map((m) => m.protocols.mixture_out.mean_error));
    expect(p.series.some((s) => s.id.startsWith('feed_operator_'))).toBe(false);
    expect(p.range[0]).toBe(0);
    expect(p.range[1]).toBeGreaterThan(Math.max(...p.series.flatMap((s) => [s.oneOut, s.mixtureOut])));
  });
});

describe('the reading of one test', () => {
  it('gives the measured and predicted passing at the sieves, the error of the test and its feed; the error is that of the two curves', () => {
    for (const protocol of ['one_out', 'mixture_out'] as const) {
      for (const m of doc.methods) {
        for (const [i, t] of doc.tests.entries()) {
          const r = jtTest(doc, t.name, m.id, protocol);
          expect(r.measured).toEqual(t.passing);
          expect(r.predicted).toEqual(m.protocols[protocol].predictions[i]);
          expect(r.error).toBe(m.protocols[protocol].errors[i]);
          const mean = r.measured.reduce((s, v, k) => s + Math.abs(v - r.predicted[k]), 0) / r.measured.length;
          expect(mean).toBeCloseTo(r.error, 2);
        }
      }
    }
    const r = jtTest(doc, doc.tests[1].name, 'ridge', 'one_out');
    expect(r.feed.map((f) => f.upper)).toEqual(doc.feed_classes.map((c) => c.upper_limit_mm));
    expect(r.feed.at(-1)!.passing).toBeCloseTo(100, 4);
    expect(r.feed[0].passing).toBeCloseTo(doc.tests[1].feed_fraction[0] * 100, 6);
  });
  it('opens on the operator, one test out, on the test of its largest error (computed)', () => {
    const errors = by('feed_operator').protocols.one_out.errors;
    const worst = doc.tests[errors.indexOf(Math.max(...errors))].name;
    expect(jtDefault(doc)).toEqual({ method: 'feed_operator', protocol: 'one_out', test: worst });
    const d = copy();
    const last = d.tests.length - 1;
    d.methods[0].protocols.one_out.errors[last] = 99;
    expect(jtDefault(d).test).toBe(d.tests[last].name);
  });
  it('the left-out test has its error per method, no ablation, and no energy', () => {
    const l = jtLeftOut(doc);
    expect(l.name).toBe(doc.left_out.name);
    expect(l.energy).toBeNull();
    expect(l.errors.map((e) => e.id)).toEqual(doc.methods.filter((m) => m.role !== 'ablation').map((m) => m.id));
    expect(l.errors.map((e) => e.error)).toEqual(doc.methods.filter((m) => m.role !== 'ablation').map((m) => m.left_out.error));
  });
});

describe('the closing note', () => {
  /** The note with the regression's mean errors planted beside the operator's, both given. */
  const planted = (two: [number, number], op: [number, number]) => {
    const d = copy();
    for (const [id, v] of [['two_term_regression', two], ['feed_operator', op]] as const) {
      const p = d.methods.find((m) => m.id === id)!.protocols;
      [p.one_out.mean_error, p.mixture_out.mean_error] = v;
    }
    return jtClosing(d, num);
  };
  it('says from the numbers that the regression on two numbers of the feed does no worse than the operator', () => {
    const c = jtClosing(doc, num);
    expect(c.en).toContain('does no worse than the operator');
    expect(c.en).toContain(String(doc.tests.length));
    expect(c.en).toContain(num(by('two_term_regression').protocols.mixture_out.mean_error, 2));
    expect(c.es).toContain('no predice peor que el operador');
  });
  it('adversarial: planted errors, at the edge and far from it, change what the note says', () => {
    expect(planted([2.299, 2.4], [2.25, 2.4]).en).toContain('does no worse than the operator'); // 0.049 behind
    expect(planted([2.301, 2.4], [2.25, 2.4]).en).toContain('does worse than the operator'); // 0.051 behind, equal in the other
    expect(planted([1.0, 1.0], [2.3, 2.4]).en).toContain('does no worse than the operator');
    expect(planted([3.2, 3.2], [2.3, 2.4]).es).toContain('predice peor que el operador');
    const one = planted([3.5, 1.0], [2.3, 2.4]);
    expect(one.en).toContain('the operator has the lower error with one test out and a regression on two numbers of the feed with a mixture out');
    expect(one.en).toContain('3.50');
    expect(planted([1.0, 3.5], [2.3, 2.4]).es).toContain('el operador tiene el menor error dejando una mezcla fuera');
  });
  it('adversarial: under an accepted outcome the note does not say the operator failed', () => {
    const d = copy();
    d.outcome.product.outcome = 'accepted';
    const c = jtClosing(d, num);
    expect(c.en).not.toMatch(/worse|lower error|not accepted|not pass/);
    expect(c.en).toContain('met the rule');
  });
});

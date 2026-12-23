// The Gap A view's arithmetic against the committed document hp500/subspace.json (GA-009): every number the section draws is the document's, the
// verdicts and the conditions are read and never recomputed, the exploratory stack stays apart and unjudged, and a missing value is a null (an en
// dash on the page), never a zero. Planted documents prove each rule can fail.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { HP500_SUBSPACE, SCHEMAS, conform, type Hp500Subspace } from '../../lib/contract.types';
import { GA_TARGETS, gaConditionRows, gaModel, gaSentence, signedText } from './gapAModel';

const doc = JSON.parse(readFileSync(fileURLToPath(new URL('../../../../data/derived/hp500/subspace.json', import.meta.url)), 'utf8')) as Hp500Subspace;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = (): Mutable<Hp500Subspace> => structuredClone(doc) as Mutable<Hp500Subspace>;
const method = (d: Mutable<Hp500Subspace>, id: string) => d.methods.find((m) => m.id === id)!;

describe('the Gap A model on the committed document', () => {
  it('the document conforms to the descriptor the web declares, in both directions', () => {
    expect(doc.schema).toBe(SCHEMAS.subspace);
    expect(conform(doc, { object: HP500_SUBSPACE })).toEqual([]);
  });
  it('the reference line is B-lin as the document holds it: 13.67 percent on throughput and 12.78 on power', () => {
    const m = gaModel(doc);
    expect(m.reference.tph).toBe(doc.reference.targets.tph.mape_pct);
    expect(m.reference.kW).toBe(doc.reference.targets.kW.mape_pct);
    expect([m.reference.tph, m.reference.kW]).toEqual([13.67, 12.78]);
  });
  it('three methods are judged, in the document order, and the exploratory stack stands apart', () => {
    const m = gaModel(doc);
    expect(m.judged.map((x) => x.id)).toEqual(['stiff_subspace', 'multifidelity_discrepancy', 'nested_stack']);
    expect(m.exploratory?.id).toBe('nested_stack_crusherbayes');
    expect(m.judged.every((x) => x.verdict !== null)).toBe(true);
    expect(m.exploratory?.verdict).toBeNull();
    expect(m.counts).toEqual({ judged: 3, killed: 3, accepted: 0 });
  });
  it('every cell is the document: the error, the paired difference with its interval, the surveys B-lin wins, and the spot-checked values', () => {
    const m = gaModel(doc);
    for (const v of [...m.judged, ...(m.exploratory ? [m.exploratory] : [])]) {
      const src = method(doc, v.id);
      for (const t of GA_TARGETS) {
        const c = v.cells[t];
        const s = src.targets[t];
        expect(c.mapePct).toBe(s.mape_pct);
        expect(c.diffPts).toBe(s.paired.mean_diff_pts);
        expect(c.ci).toEqual(s.paired.ci95);
        expect(c.blinWins).toBe(s.paired.wins);
        expect(c.passes).toBe(s.check.passes);
        expect(c.n).toBe(doc.n);
      }
    }
    const a5 = m.judged[0].cells;
    expect([a5.tph.diffPts, a5.tph.ci]).toEqual([-0.720101, [-5.377287, 3.500823]]);
    expect(m.judged[1].cells.tph.diffPts).toBe(0.128675);
    expect(m.judged[2].stack?.tph.marginPts).toBe(-3.630974);
  });
  it('the conditions are the document\'s booleans with the number each reads, and the verdict basis is its own text', () => {
    const m = gaModel(doc);
    const a5 = gaConditionRows(m.judged[0], 'tph', m.rules);
    expect(a5.map((r) => [r.id, r.met])).toEqual([['diff_at_most', false], ['upper_below_zero', false], ['other_target_within', false]]);
    expect(a5.map((r) => r.value)).toEqual([-0.720101, 3.500823, 17.213343]);
    expect(a5.map((r) => r.threshold)).toEqual([-3, 0, 1]);
    const a4 = gaConditionRows(m.judged[2], 'kW', m.rules);
    expect(a4.map((r) => [r.id, r.met, r.value, r.threshold])).toEqual([['margin_at_least', false, -1.346013, 1.5], ['weights_stable', false, 1.720082, 0.5]]);
    expect(m.judged[0].basis).toBe(method(doc, 'stiff_subspace').verdict.basis);
    expect(m.judged[2].failed.map((f) => `${f.target}:${f.condition}`)).toEqual(['tph:margin_at_least', 'tph:weights_stable', 'kW:margin_at_least', 'kW:weights_stable']);
  });
  it('a target the document marks exploratory carries no part of the failed list', () => {
    const a3 = gaModel(doc).judged[1];
    expect(a3.cells.kW.exploratory).toBe(true);
    expect(a3.failed.every((f) => f.target === 'tph')).toBe(true);
  });
  it('the stack methods carry their members, weights and margins; the others carry none', () => {
    const m = gaModel(doc);
    expect(m.judged[0].stack).toBeNull();
    expect(m.judged[1].stack).toBeNull();
    const s = m.judged[2].stack!;
    expect(s.tph.bestMember).toBe('engine_M0');
    expect(s.tph.maxL1).toBe(2);
    expect(s.tph.members.map((x) => x.id)).toEqual(['B_lin', 'line_css_f80', 'engine_M0']);
    expect(s.kW.members.find((x) => x.id === 'engine_M0')?.weight).toBe(0);
    expect(m.exploratory?.stack?.tph.members.map((x) => x.id)).toContain('crusherbayes');
  });
  it('the signed text writes the sign of the rounded value, an en dash for a missing one and never a minus on zero', () => {
    const fmt = (v: number) => v.toFixed(2);
    expect(signedText(-0.720101, fmt, 2)).toBe('-0.72');
    expect(signedText(3.500823, fmt, 2)).toBe('+3.50');
    expect(signedText(-0.000363, fmt, 2)).toBe('0.00');
    expect(signedText(null, fmt, 2)).toBe('–');
  });
  it('the sentence says the negative result plainly in both languages and claims no win', () => {
    const m = gaModel(doc);
    const en = gaSentence(m, 'en');
    const es = gaSentence(m, 'es');
    expect(en).toContain('None of the three');
    expect(es).toContain('Ninguno de los tres');
    for (const s of [en, es]) {
      expect(s).not.toMatch(/\u2014|\u2192/);
      expect(s).not.toMatch(/classical|state of the art|beyond|SOTA|BS-\d|clásico|estado del arte/i);
    }
    expect(en).not.toMatch(/\b(outperforms|improves on|better than B-lin)\b/i);
  });
});

describe('the Gap A model on planted documents', () => {
  it('adversarial: a method the document accepts is accepted, a planted verdict is not softened and the exploratory stack never carries a verdict', () => {
    const d = copy();
    method(d, 'stiff_subspace').verdict.verdict = 'accepted';
    const m = gaModel(d);
    expect(m.judged[0].verdict).toBe('accepted');
    expect(m.counts).toEqual({ judged: 3, killed: 2, accepted: 1 });
    expect(gaSentence(m, 'en')).not.toContain('None of the three');
    expect(gaSentence(m, 'es')).not.toContain('Ninguno de los tres');
    // a verdict planted on the exploratory row is not read, and the row is not counted
    const e = copy();
    method(e, 'nested_stack_crusherbayes').verdict.verdict = 'accepted';
    const me = gaModel(e);
    expect(me.exploratory?.verdict).toBeNull();
    expect(me.counts).toEqual({ judged: 3, killed: 3, accepted: 0 });
    // a stack kept by the rule counts as kept, not killed
    const k = copy();
    method(k, 'nested_stack').verdict.verdict = 'retained';
    expect(gaModel(k).counts).toEqual({ judged: 3, killed: 2, accepted: 1 });
  });
  it('without CrusherBayes the document has no exploratory row and says why; the model shows none and keeps the note', () => {
    const d = copy();
    d.methods = d.methods.filter((x) => x.id !== 'nested_stack_crusherbayes');
    d.inputs.crusherbayes = null;
    d.crusherbayes = { included: false, note: { en: 'The CrusherBayes document is absent.', es: 'El documento de CrusherBayes está ausente.' } };
    const m = gaModel(d);
    expect(m.exploratory).toBeNull();
    expect(m.crusherbayes).toEqual({ included: false, note: d.crusherbayes.note });
    expect(m.counts).toEqual({ judged: 3, killed: 3, accepted: 0 });
    expect(gaModel(doc).crusherbayes).toEqual({ included: true, note: null });
  });
  it('a value the document lacks is a null, never a zero', () => {
    const d = copy() as unknown as { methods: { targets: { tph: { paired: Record<string, unknown>; mape_pct: unknown } } }[] };
    delete d.methods[0].targets.tph.paired.mean_diff_pts;
    delete d.methods[0].targets.tph.paired.ci95;
    d.methods[0].targets.tph.mape_pct = undefined;
    const c = gaModel(d as unknown as Hp500Subspace).judged[0].cells.tph;
    expect(c.diffPts).toBeNull();
    expect(c.ci).toBeNull();
    expect(c.mapePct).toBeNull();
    expect(signedText(c.diffPts, (v) => String(v), 2)).toBe('–');
  });
  it('a planted condition flips with the document and nothing else is recomputed', () => {
    const d = copy();
    method(d, 'stiff_subspace').targets.tph.check.conditions.diff_at_most = true;
    const m = gaModel(d);
    expect(gaConditionRows(m.judged[0], 'tph', m.rules)[0].met).toBe(true);
    expect(m.judged[0].failed.some((f) => f.target === 'tph' && f.condition === 'diff_at_most')).toBe(false);
    expect(m.judged[0].verdict).toBe('killed');
  });
});

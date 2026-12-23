// The Gap A view's arithmetic: pure functions from the document hp500/subspace.json to what the Benchmark section draws. Nothing here is a
// figure typed in: the errors, the paired differences with their 95 percent intervals, the conditions of the written rules with their truth
// values and the verdicts are read from the document and carried through, never recomputed. A value the document lacks is a null (the page writes
// an en dash), never a zero. The exploratory stack is the row whose verdict is not_evaluated (its CrusherBayes member saw the held-out survey): it
// is returned apart, with no verdict, and is outside every count.
import type { Hp500Subspace, Text } from '../../lib/contract.types';

export type GaTarget = 'tph' | 'kW';
export const GA_TARGETS: readonly GaTarget[] = ['tph', 'kW'];

type Method = Hp500Subspace['methods'][number];
type Rules = Hp500Subspace['protocol']['rules'];

/** The en dash that stands where the document lacks a value. */
export const DASH = '–';

/** The reader's name of each method of the document, in both languages (the document's own label is English only and is quoted verbatim where shown). */
export const GA_METHOD_NAME: Record<string, { name: Text; short: Text }> = {
  stiff_subspace: { name: { en: 'The engine with its stiff directions free', es: 'El motor con sus direcciones rígidas libres' }, short: { en: 'Free directions', es: 'Direcciones libres' } },
  multifidelity_discrepancy: { name: { en: 'The engine with a scale and two discrepancy scalars', es: 'El motor con una escala y dos escalares de discrepancia' }, short: { en: 'Scale and offsets', es: 'Escala y desfases' } },
  nested_stack: { name: { en: 'The nested stack of the setting-only line, a line on css and f80, and the engine', es: 'El apilamiento anidado de la recta solo de la abertura, una recta en css y f80 y el motor' }, short: { en: 'Nested stack', es: 'Apilamiento' } },
  nested_stack_crusherbayes: { name: { en: 'The same stack with CrusherBayes as a fourth member', es: 'El mismo apilamiento con CrusherBayes como cuarto miembro' }, short: { en: 'Stack with CrusherBayes', es: 'Apilamiento con CrusherBayes' } },
};

/** The name of a method; an id the web does not know is shown as the document writes it. */
export const methodName = (id: string): { name: Text; short: Text } => GA_METHOD_NAME[id] ?? { name: { en: id, es: id }, short: { en: id, es: id } };

export const VERDICT_WORD: Record<string, Text> = {
  accepted: { en: 'accepted', es: 'aceptado' },
  retained: { en: 'kept', es: 'conservado' },
  killed: { en: 'killed', es: 'descartado' },
};

/** The members of a stack, by the document's id. */
export const MEMBER_NAME: Record<string, Text> = {
  B_lin: { en: 'setting-only line', es: 'recta solo de la abertura' },
  line_css_f80: { en: 'line on css and f80', es: 'recta en css y f80' },
  engine_M0: { en: 'the engine', es: 'el motor' },
  crusherbayes: { en: 'CrusherBayes', es: 'CrusherBayes' },
};
export const memberName = (id: string): Text => MEMBER_NAME[id] ?? { en: id, es: id };

const num = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) ? v : null);

export interface GaCondition {
  id: string;
  met: boolean | null;
}

export interface GaCell {
  target: GaTarget;
  /** The held-out mean absolute percentage error of the method on the target [%]. */
  mapePct: number | null;
  /** The mean paired difference against the setting-only line [points]; negative is better than the setting-only line. */
  diffPts: number | null;
  /** The 95 percent percentile-bootstrap interval of the difference [points]. */
  ci: [number, number] | null;
  /** The surveys on which the setting-only line has the strictly lower error. */
  blinWins: number | null;
  n: number;
  passes: boolean | null;
  /** True when the document reports the target for information and it carries no part of the verdict. */
  exploratory: boolean;
  conditions: GaCondition[];
  numbers: Record<string, number | string | null>;
}

export interface GaStackTarget {
  members: { id: string; mapePct: number | null; weight: number | null }[];
  bestMember: string | null;
  bestMemberMapePct: number | null;
  /** The best member's error minus the stack's [points]: positive when the stack is better. */
  marginPts: number | null;
  /** The largest L1 distance between the weight vectors of two folds (0 to 2). */
  maxL1: number | null;
}

export interface GaMethodView {
  id: string;
  /** The document's own English label, quoted verbatim where shown. */
  label: string;
  rule: string;
  leakageFree: boolean;
  /** accepted, retained or killed; null for the exploratory row, which carries no verdict. */
  verdict: string | null;
  /** The document's own words: the verdict and the numbers it rests on, or for the exploratory row why it is not judged. */
  basis: string;
  exploratory: boolean;
  cells: Record<GaTarget, GaCell>;
  stack: Record<GaTarget, GaStackTarget> | null;
  /** Every condition the document marks not met, on the targets that take part in the verdict. */
  failed: { target: GaTarget; condition: string }[];
}

export interface GaModel {
  n: number;
  /** the setting-only line's held-out error per target [%], as the document states it. */
  reference: Record<GaTarget, number | null>;
  rules: Rules;
  folds: string;
  judged: GaMethodView[];
  exploratory: GaMethodView | null;
  counts: { judged: number; killed: number; accepted: number };
  crusherbayes: { included: boolean; note: Text | null };
}

function cellOf(m: Method, target: GaTarget, n: number): GaCell {
  const t = m.targets[target];
  const ci = t.paired?.ci95;
  const lo = num(ci?.[0]);
  const hi = num(ci?.[1]);
  return {
    target,
    mapePct: num(t.mape_pct),
    diffPts: num(t.paired?.mean_diff_pts),
    ci: lo !== null && hi !== null ? [lo, hi] : null,
    blinWins: num(t.paired?.wins),
    n,
    passes: typeof t.check?.passes === 'boolean' ? t.check.passes : null,
    exploratory: t.check?.exploratory === true,
    conditions: Object.entries(t.check?.conditions ?? {}).map(([id, met]) => ({ id, met: typeof met === 'boolean' ? met : null })),
    numbers: Object.fromEntries(Object.entries(t.check?.numbers ?? {}).map(([k, v]) => [k, typeof v === 'string' ? v : num(v)])),
  };
}

function stackOf(m: Method): Record<GaTarget, GaStackTarget> | null {
  if (!m.stack) return null;
  const one = (target: GaTarget): GaStackTarget => {
    const s = m.stack![target];
    return {
      members: (s.members ?? []).map((id) => ({ id, mapePct: num(s.member_mape_pct?.[id]), weight: num(s.mean_weights?.[id]) })),
      bestMember: typeof s.best_member === 'string' ? s.best_member : null,
      bestMemberMapePct: num(s.best_member_mape_pct),
      marginPts: num(s.margin_pts),
      maxL1: num(s.max_l1_weight_distance),
    };
  };
  return { tph: one('tph'), kW: one('kW') };
}

function viewOf(m: Method, n: number, exploratory: boolean): GaMethodView {
  const cells = { tph: cellOf(m, 'tph', n), kW: cellOf(m, 'kW', n) };
  const failed = exploratory
    ? []
    : GA_TARGETS.flatMap((t) => (cells[t].exploratory ? [] : cells[t].conditions.filter((c) => c.met === false).map((c) => ({ target: t, condition: c.id }))));
  return {
    id: m.id,
    label: m.label,
    rule: m.rule,
    leakageFree: m.leakage_free === true,
    verdict: exploratory ? null : m.verdict.verdict,
    basis: m.verdict.basis,
    exploratory,
    cells,
    stack: stackOf(m),
    failed,
  };
}

/** The model of the section. A method is exploratory when the document does not judge it (verdict not_evaluated) or marks it as not leakage free. */
export function gaModel(doc: Hp500Subspace): GaModel {
  const isExploratory = (m: Method) => m.verdict.verdict === 'not_evaluated' || !m.leakage_free;
  const judged = doc.methods.filter((m) => !isExploratory(m)).map((m) => viewOf(m, doc.n, false));
  const ex = doc.methods.find(isExploratory);
  return {
    n: doc.n,
    reference: { tph: num(doc.reference.targets.tph.mape_pct), kW: num(doc.reference.targets.kW.mape_pct) },
    rules: doc.protocol.rules,
    folds: doc.protocol.folds,
    judged,
    exploratory: ex ? viewOf(ex, doc.n, true) : null,
    counts: {
      judged: judged.length,
      killed: judged.filter((m) => m.verdict === 'killed').length,
      accepted: judged.filter((m) => m.verdict === 'accepted' || m.verdict === 'retained').length,
    },
    crusherbayes: { included: doc.crusherbayes.included, note: doc.crusherbayes.note },
  };
}

export type ConditionOp = 'at_most' | 'below' | 'at_least';

export interface GaConditionRow {
  id: string;
  met: boolean | null;
  /** The number the condition reads on this target, from the document; null when it lacks it. */
  value: number | null;
  op: ConditionOp | null;
  /** The threshold of the written rule, from the protocol of the document. */
  threshold: number | null;
}

/** The conditions of the written rule on one target, each with the number it reads and the threshold it is held to, all from the document. */
export function gaConditionRows(m: GaMethodView, target: GaTarget, rules: Rules): GaConditionRow[] {
  const cell = m.cells[target];
  const read = (key: string) => num(cell.numbers[key]);
  const spec: Record<string, { key: string; op: ConditionOp; threshold: number }> = {
    diff_at_most: { key: 'mean_diff_pts', op: 'at_most', threshold: rules.accept_diff_pts },
    upper_below_zero: { key: 'ci_upper', op: 'below', threshold: 0 },
    other_target_within: { key: 'other_target_mean_diff_pts', op: 'at_most', threshold: rules.accept_other_max_pts },
    margin_at_least: { key: 'margin_pts', op: 'at_least', threshold: rules.stack_margin_pts },
    weights_stable: { key: 'max_l1_weight_distance', op: 'at_most', threshold: rules.stack_max_l1 },
  };
  return cell.conditions.map((c) => {
    const s = spec[c.id];
    return { id: c.id, met: c.met, value: s ? read(s.key) : null, op: s?.op ?? null, threshold: s?.threshold ?? null };
  });
}

/** A signed number as text: a plus or a minus on the value as it will be read, none on a value that rounds to zero, an en dash for a missing one. */
export function signedText(v: number | null, fmt: (abs: number) => string, decimals: number): string {
  if (v === null) return DASH;
  const rounded = Math.round(Math.abs(v) * 10 ** decimals);
  if (rounded === 0) return fmt(0);
  return `${v < 0 ? '-' : '+'}${fmt(Math.abs(v))}`;
}

const COUNT_WORD: Record<number, Text> = {
  0: { en: 'none', es: 'ninguno' },
  1: { en: 'one', es: 'uno' },
  2: { en: 'two', es: 'dos' },
  3: { en: 'three', es: 'tres' },
  4: { en: 'four', es: 'cuatro' },
};
const word = (n: number, lang: 'en' | 'es') => COUNT_WORD[n]?.[lang] ?? String(n);

/**
 * The one sentence of the verdict card. When no judged method is accepted it says plainly that none of them beats the setting-only line by the written rule;
 * otherwise it counts the methods the rule accepted and does not say the negative.
 */
export function gaSentence(m: GaModel, lang: 'en' | 'es'): string {
  const { judged, killed, accepted } = m.counts;
  if (judged > 0 && accepted === 0 && killed === judged) {
    return lang === 'es'
      ? `Ninguno de los ${word(judged, 'es')} supera a la recta solo de la abertura por la regla escrita antes de correr: se juzgaron ${word(judged, 'es')} métodos sobre ${m.n} muestreos con pliegues estrictos y los ${word(killed, 'es')} quedaron descartados.`
      : `None of the ${word(judged, 'en')} beats the setting-only line by the rule written before the run: ${word(judged, 'en')} methods were judged on ${m.n} surveys with strict folds and all ${word(killed, 'en')} were killed.`;
  }
  return lang === 'es'
    ? `Por la regla escrita antes de correr, ${word(accepted, 'es')} de ${word(judged, 'es')} métodos juzgados superaron las condiciones y ${word(killed, 'es')} quedaron descartados, sobre ${m.n} muestreos con pliegues estrictos.`
    : `By the rule written before the run, ${word(accepted, 'en')} of ${word(judged, 'en')} judged methods met its conditions and ${word(killed, 'en')} were killed, on ${m.n} surveys with strict folds.`;
}

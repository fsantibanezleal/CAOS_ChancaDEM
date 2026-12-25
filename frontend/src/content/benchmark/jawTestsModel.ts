// The jaw-test section's arithmetic: pure functions from the document jaw-tests/study.json to what the Benchmark section draws. Nothing here is a
// number typed in: the predictions, errors, differences with their intervals, clauses and outcomes are read from the document and carried
// through, never recomputed. Functions that write sentences take the page's number formatter. The ablations are the operator without one of its
// properties: they are never ranked with the methods, and the left-out test enters no comparison.
import type { JawTestsStudy, Text } from '../../lib/contract.types';

type Method = JawTestsStudy['methods'][number];
export type JtMethodId = Method['id'];
export type JtProtocol = 'one_out' | 'mixture_out';
export const JT_PROTOCOLS: readonly JtProtocol[] = ['one_out', 'mixture_out'];
/** What is held out, in the few characters a bar's label has at a phone width; the legend gives the document's full name. */
export const JT_HELD_OUT: Record<JtProtocol, { en: string; es: string }> = { one_out: { en: 'One test', es: 'Un ensayo' }, mixture_out: { en: 'One mixture', es: 'Una mezcla' } };
/** Formats a number with a fixed count of decimals in the page language. */
export type JtNum = (value: number, decimals: number) => string;

/** The sieve of the oversize the paper prints (the contract's field `mean_over_4mm`) [mm]. */
export const JT_OVERSIZE_MM = 4;

/** Short names for chart axes; the document's own name is used in the tables and sentences. */
const SHORT: Record<JtMethodId, Text> = {
  feed_operator: { en: 'Feed-dependent operator', es: 'Operador dependiente' },
  mean: { en: 'Training mean', es: 'Media' },
  two_term_regression: { en: 'Fines and coarse', es: 'Finos y gruesos' },
  d80_regression: { en: 'Feed D80', es: 'D80 de alimentación' },
  ridge: { en: 'Ridge', es: 'Ridge' },
  partial_least_squares: { en: 'Partial least squares', es: 'Mínimos cuadrados parciales' },
  gaussian_process: { en: 'Gaussian process', es: 'Proceso gaussiano' },
  population_balance: { en: 'Population balance', es: 'Balance de población' },
  tabpfn: { en: 'TabPFN', es: 'TabPFN' },
  feed_operator_superposition: { en: 'Superposition alone', es: 'Solo superposición' },
  feed_operator_rough_feed: { en: 'Rough over feed classes', es: 'Sin suavidad en clases' },
  feed_operator_rough_sieves: { en: 'Rough over sieves', es: 'Sin suavidad en tamices' },
};

/** What each ablation takes away from the operator (requirement JT-004). */
export const JT_REMOVES: Partial<Record<JtMethodId, Text>> = {
  feed_operator_superposition: {
    en: 'The square of the superposition kernel: the part that lets one feed class change what another gives.',
    es: 'El cuadrado del núcleo de superposición: la parte que permite que una clase de alimentación cambie lo que entrega otra.',
  },
  feed_operator_rough_feed: {
    en: 'The smoothness over the feed classes: each class is treated as unrelated to its neighbours.',
    es: 'La suavidad entre las clases de alimentación: cada clase se trata sin relación con sus vecinas.',
  },
  feed_operator_rough_sieves: {
    en: 'The smoothness over the sieves: each sieve is treated as unrelated to its neighbours.',
    es: 'La suavidad entre los tamices: cada tamiz se trata sin relación con sus vecinos.',
  },
};

const method = (doc: JawTestsStudy, id: string): Method | undefined => doc.methods.find((m) => m.id === id);
/** A method's name; an id the document does not hold is shown as written. */
const nameOf = (doc: JawTestsStudy, id: string): Text => method(doc, id)?.name ?? { en: id, es: id };
const ranked = (doc: JawTestsStudy): Method[] => doc.methods.filter((m) => m.role !== 'ablation');

/** A signed number as text: the sign of the value as it will be read, none on a value that rounds to zero. */
export function jtSigned(v: number, num: JtNum, decimals: number): string {
  if (Math.round(Math.abs(v) * 10 ** decimals) === 0) return num(0, decimals);
  return `${v < 0 ? '-' : '+'}${num(Math.abs(v), decimals)}`;
}

export interface JtClause {
  id: string;
  statement: Text;
  /** The number the clause reads: the gain over the best alternative [fraction], or a difference [points]. */
  number: number;
  threshold: number;
  met: boolean;
  value: Text;
  required: Text;
}

export interface JtVerdict {
  accepted: boolean;
  tone: 'good' | 'warn';
  met: number;
  headline: Text;
  clauses: JtClause[];
  /** The same rule read for the specific energy, in one sentence. */
  energy: Text;
}

export function jtVerdict(doc: JawTestsStudy, num: JtNum): JtVerdict {
  const product = doc.comparison.product;
  const accepted = doc.outcome.product.outcome === 'accepted';
  const clauses: JtClause[] = doc.rule.clauses.map((c) => {
    const met = doc.outcome.product.clauses[c.id];
    if (c.id === 'gain_at_least_10_percent') {
      const gain = -product.one_out.relative;
      const value = `${jtSigned(gain * 100, num, 1)} %`;
      const required = `${num(c.threshold * 100, 0)} %`;
      return {
        id: c.id,
        statement: c.statement,
        number: gain,
        threshold: c.threshold,
        met,
        value: { en: `gain over the best alternative ${value}`, es: `ganancia sobre la mejor alternativa ${value}` },
        required: { en: `at least ${required}`, es: `al menos ${required}` },
      };
    }
    const interval = c.id === 'interval_below_zero';
    const v = interval ? product.one_out.interval[1] : product.mixture_out.difference;
    const value = jtSigned(v, num, 2);
    const bound = num(c.threshold, 0);
    return {
      id: c.id,
      statement: c.statement,
      number: v,
      threshold: c.threshold,
      met,
      value: interval
        ? { en: `upper end of the interval ${value} points`, es: `extremo superior del intervalo ${value} puntos` }
        : { en: `mean paired difference ${value} points`, es: `diferencia pareada media ${value} puntos` },
      required: { en: `below ${bound}`, es: `menor que ${bound}` },
    };
  });
  const met = clauses.filter((c) => c.met).length;
  const total = clauses.length;
  const name = nameOf(doc, doc.rule.proposed);
  const headline: Text = accepted
    ? {
        en: `${name.en}: accepted. By the rule written before the run it met ${met} of the ${total} clauses.`,
        es: `${name.es}: aceptado. Por la regla escrita antes de correr cumplió ${met} de las ${total} cláusulas.`,
      }
    : {
        en: `${name.en}: not accepted. By the rule written before the run it met ${met} of the ${total} clauses.`,
        es: `${name.es}: no aceptado. Por la regla escrita antes de correr cumplió ${met} de las ${total} cláusulas.`,
      };
  const e = doc.comparison.energy.one_out;
  const best = nameOf(doc, e.best_alternative);
  const energyOk = doc.outcome.energy.outcome === 'accepted';
  const energy: Text = {
    en: `For the specific energy, judged apart by the same rule, the operator is ${energyOk ? 'accepted' : 'not accepted'}: with one test out its mean absolute error is ${num(e.error, 1)} J/kg and that of the best alternative (${best.en}) is ${num(e.best_error, 1)} J/kg. The energies are as the paper prints them, and the electrical record of the same tests does not confirm their level: read them to compare methods, not as the energy of this jaw.`,
    es: `Para la energía específica, juzgada aparte con la misma regla, el operador ${energyOk ? 'se acepta' : 'no se acepta'}: dejando un ensayo fuera su error absoluto medio es ${num(e.error, 1)} J/kg y el de la mejor alternativa (${best.es}) es ${num(e.best_error, 1)} J/kg. Las energías son las que imprime el artículo, y el registro eléctrico de los mismos ensayos no confirma su nivel: sirven para comparar métodos, no como la energía de esta mandíbula.`,
  };
  return { accepted, tone: accepted ? 'good' : 'warn', met, headline, clauses, energy };
}

type Pair = Record<JtProtocol, number>;

export interface JtRow {
  id: JtMethodId;
  name: Text;
  role: Method['role'];
  /** True when the predictions are a stored input: the product does not run the method. */
  stored: boolean;
  reference: string | null;
  error: Pair;
  /** The error at the finest sieve [points]. */
  fines: Pair;
  /** The error of the fraction over 4 mm, the oversize of the paper [points]. */
  oversize: Pair;
  /** The error of the specific energy [J/kg]; null for a method without an energy prediction. */
  energy: Record<JtProtocol, number | null>;
  best: Record<JtProtocol, boolean>;
}

const pair = (f: (p: JtProtocol) => number): Pair => ({ one_out: f('one_out'), mixture_out: f('mixture_out') });

/** One row per method, in the order of the document. */
export function jtRows(doc: JawTestsStudy): JtRow[] {
  const best = (m: Method, p: JtProtocol) => m.role !== 'ablation' && doc.comparison.product[p].best_alternative === m.id;
  return doc.methods.map((m) => ({
    id: m.id,
    name: m.name,
    role: m.role,
    stored: m.run !== 'here',
    reference: m.reference,
    error: pair((p) => m.protocols[p].mean_error),
    fines: pair((p) => m.protocols[p].mean_dust),
    oversize: pair((p) => m.protocols[p].mean_over_4mm),
    energy: { one_out: m.energy?.one_out.mean_error ?? null, mixture_out: m.energy?.mixture_out.mean_error ?? null },
    best: { one_out: best(m, 'one_out'), mixture_out: best(m, 'mixture_out') },
  }));
}

export interface JtComparisonRow {
  protocol: JtProtocol;
  name: Text;
  best: { id: string; name: Text };
  error: number;
  bestError: number;
  difference: number;
  interval: number[];
  betterIn: number;
  tests: number;
}

export function jtComparison(doc: JawTestsStudy): JtComparisonRow[] {
  return JT_PROTOCOLS.map((p) => {
    const c = doc.comparison.product[p];
    return {
      protocol: p,
      name: doc.protocols.find((x) => x.id === p)?.name ?? { en: p, es: p },
      best: { id: c.best_alternative, name: nameOf(doc, c.best_alternative) },
      error: c.error,
      bestError: c.best_error,
      difference: c.difference,
      interval: c.interval,
      betterIn: c.better_in,
      tests: c.tests,
    };
  });
}

export interface JtErrorPlot {
  series: { id: JtMethodId; name: Text; short: Text; oneOut: number; mixtureOut: number; proposed: boolean }[];
  range: [number, number];
}

/** The mean error of each method (never an ablation), ordered by the error with one test out. */
export function jtErrorPlot(doc: JawTestsStudy): JtErrorPlot {
  const series = ranked(doc)
    .map((m) => ({ id: m.id, name: m.name, short: SHORT[m.id], oneOut: m.protocols.one_out.mean_error, mixtureOut: m.protocols.mixture_out.mean_error, proposed: m.role === 'proposed' }))
    .sort((a, b) => a.oneOut - b.oneOut);
  return { series, range: [0, Math.max(...series.flatMap((s) => [s.oneOut, s.mixtureOut])) * 1.1] };
}

export interface JtReading {
  name: string;
  sieves: number[];
  measured: number[];
  predicted: number[];
  error: number;
  d80: number;
  /** The feed as cumulative passing at the upper limit of each class. */
  feed: { upper: number; passing: number }[];
}

export function jtTest(doc: JawTestsStudy, test: string, id: JtMethodId, protocol: JtProtocol): JtReading {
  const i = doc.tests.findIndex((t) => t.name === test);
  const m = method(doc, id);
  if (i < 0 || !m) throw new Error(`jtTest: no test ${test} or method ${id} in the document`);
  const t = doc.tests[i];
  let sum = 0;
  return {
    name: t.name,
    sieves: doc.sieves_mm,
    measured: t.passing,
    predicted: m.protocols[protocol].predictions[i],
    error: m.protocols[protocol].errors[i],
    d80: t.d80_mm,
    feed: doc.feed_classes.map((c, k) => {
      sum += t.feed_fraction[k] * 100;
      return { upper: c.upper_limit_mm, passing: Math.min(sum, 100) };
    }),
  };
}

export interface JtChoice {
  test: string;
  method: JtMethodId;
  protocol: JtProtocol;
}

/** What the reading opens on: the proposed method, one test out, the test of its largest error. */
export function jtDefault(doc: JawTestsStudy): JtChoice {
  const errors = method(doc, doc.rule.proposed)!.protocols.one_out.errors;
  return { method: doc.rule.proposed, protocol: 'one_out', test: doc.tests[errors.indexOf(Math.max(...errors))].name };
}

export function jtLeftOut(doc: JawTestsStudy): { name: string; d80: number; energy: number | null; reason: Text; errors: { id: JtMethodId; name: Text; error: number }[] } {
  const l = doc.left_out;
  return { name: l.name, d80: l.d80_mm, energy: l.specific_energy_j_kg, reason: l.reason, errors: ranked(doc).map((m) => ({ id: m.id, name: m.name, error: m.left_out.error })) };
}

/** Two mean errors closer than this [points of passing] are told as equal in the closing note. */
export const JT_SAME = 0.05;

/**
 * The closing note. Under an outcome that is not accepted it compares the operator with the regression on the fines and coarse of the feed
 * by the difference of their mean errors under each protocol: the regression "does no worse" when neither difference reaches `JT_SAME`
 * against it; otherwise the note names, protocol by protocol, which of the two has the lower error.
 */
export function jtClosing(doc: JawTestsStudy, num: JtNum): Text {
  const n = doc.tests.length;
  const limits: Text = {
    en: 'The tests hold one rock, one machine and one setting, and nothing here says how the operator does with more tests.',
    es: 'Los ensayos tienen una sola roca, una sola máquina y un solo reglaje, y nada aquí dice cómo le va al operador con más ensayos.',
  };
  const op = method(doc, doc.rule.proposed);
  const two = method(doc, 'two_term_regression');
  if (doc.outcome.product.outcome === 'accepted') {
    return {
      en: `At these ${n} tests the operator met the rule written before the run. ${limits.en}`,
      es: `Con estos ${n} ensayos el operador cumplió la regla escrita antes de correr. ${limits.es}`,
    };
  }
  if (!op || !two) return { en: `At these ${n} tests the operator did not meet the rule written before the run. ${limits.en}`, es: `Con estos ${n} ensayos el operador no cumplió la regla escrita antes de correr. ${limits.es}` };
  const lower = (p: JtProtocol): 'regression' | 'operator' | 'same' => {
    const d = two.protocols[p].mean_error - op.protocols[p].mean_error;
    return Math.abs(d) < JT_SAME ? 'same' : d < 0 ? 'regression' : 'operator';
  };
  const sides = JT_PROTOCOLS.map(lower);
  const e = (m: Method, p: JtProtocol) => num(m.protocols[p].mean_error, 2);
  const figures: Text = {
    en: `its mean error is ${e(two, 'one_out')} points against ${e(op, 'one_out')} with one test out, and ${e(two, 'mixture_out')} against ${e(op, 'mixture_out')} with a mixture out.`,
    es: `su error medio es ${e(two, 'one_out')} puntos frente a ${e(op, 'one_out')} dejando un ensayo fuera, y ${e(two, 'mixture_out')} frente a ${e(op, 'mixture_out')} dejando una mezcla fuera.`,
  };
  if (!sides.includes('operator'))
    return {
      en: `At these ${n} tests a regression on two numbers of the feed does no worse than the operator: ${figures.en} ${limits.en}`,
      es: `Con estos ${n} ensayos una regresión sobre dos números de la alimentación no predice peor que el operador: ${figures.es} ${limits.es}`,
    };
  if (!sides.includes('regression'))
    return {
      en: `At these ${n} tests a regression on two numbers of the feed does worse than the operator: ${figures.en} ${limits.en}`,
      es: `Con estos ${n} ensayos una regresión sobre dos números de la alimentación predice peor que el operador: ${figures.es} ${limits.es}`,
    };
  const byOne = sides[0] === 'operator';
  return {
    en: `At these ${n} tests the operator has the lower error with ${byOne ? 'one test out' : 'a mixture out'} and a regression on two numbers of the feed with ${byOne ? 'a mixture out' : 'one test out'}: for the regression, ${figures.en} ${limits.en}`,
    es: `Con estos ${n} ensayos el operador tiene el menor error dejando ${byOne ? 'un ensayo' : 'una mezcla'} fuera y una regresión sobre dos números de la alimentación dejando ${byOne ? 'una mezcla' : 'un ensayo'} fuera: para la regresión, ${figures.es} ${limits.es}`,
  };
}

// The model of the history-matching section of the particle-simulation view (catalog row dem-history-match; requirement DM-048): pure
// functions over the document `data/derived/dem/history-match.json`, never over a number typed here. The section reads the document through
// them: the verdict summary (the result in one sentence, each clause and each kill with its evidence), the share of the candidates that are
// not implausible by calibration wave under each failed-run rule, the calibration runs in the plane of the throughput ratio and the net
// power ratio with the acceptance box and the held-out limits, and the nine held-out points at both feeds. A null stays null: a clause that
// cannot be evaluated is said so, a run without ratios is a dash and its status (never zero), and a choked run never meets the held-out
// condition whatever the field says. The result is said as the document gives it, and no wording says the model is calibrated.
import type { DemHistoryMatch, Text } from '../lib/contract.types';
import { feedClassText, type Num } from './demModel';

export const HM_FEEDS = ['31.5/26.5', '16/13.2'] as const;
export type HmFeed = (typeof HM_FEEDS)[number];
/** The three failed-run rules the regions are stated under, oldest first. */
export const HM_RULES = ['2026-12-08', '2026-12-12', '2026-12-12-choke-screen'] as const;
export type HmRule = (typeof HM_RULES)[number];
export type HmEntry = 'complete' | 'drained' | 'choked' | 'none';
export type HmGroup = 'calibration' | HmFeed;

type CalibrationRun = DemHistoryMatch['calibration_waves'][number]['runs'][number];
type HeldOutRun = DemHistoryMatch['held_out_waves'][number]['runs'][number];

/** The names of the failed-run rules in the reader's words: what each does with a run that stopped. */
export const HM_RULE_NAME: Record<HmRule, Text> = {
  '2026-12-08': { en: 'Completed runs only', es: 'Solo corridas completas' },
  '2026-12-12': { en: 'Stopped runs admitted', es: 'Corridas detenidas admitidas' },
  '2026-12-12-choke-screen': { en: 'Choke screen (primary rule)', es: 'Filtro de atascos (regla principal)' },
};

const entryOf = (e: CalibrationRun['entry']): HmEntry => e ?? 'none';

/** Whether the document is pending: a wave file is absent or not analysed. */
export const isPending = (doc: DemHistoryMatch): boolean => doc.verdict.result === 'pending';

/** Whether the document is the size-law study's: its parameters hold `size_exponent` (the test of `hm_document.document_rel`). */
export const isSizeLaw = (doc: DemHistoryMatch): boolean => doc.parameters.some((p) => p.name === SIZE_PARAMETER);
const SIZE_PARAMETER = 'size_exponent';

/** The name of a study in the app, by what it is; the package version is the document's `crushdem`, never typed. */
export function studyLabel(doc: DemHistoryMatch, _num: Num): Text {
  const v = doc.crushdem === null ? '' : ` (crushdem ${doc.crushdem})`;
  return isSizeLaw(doc) ? both(`Seven parameters and the size-law exponent${v}`, `Siete parámetros y el exponente de la ley de tamaño${v}`) : both(`Seven open parameters${v}`, `Siete parámetros abiertos${v}`);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The verdict: the result, each clause and each kill with its evidence.
// ---------------------------------------------------------------------------------------------------------------------------------

export type RowState = 'met' | 'not met' | 'fired' | 'not fired' | 'not evaluated';

export interface VerdictRow {
  id: 'clause_1' | 'clause_2' | 'region_empty' | 'held_out_throughput' | 'parameter_outside_range' | 'size_law_not_carrying';
  state: RowState;
  title: Text;
  evidence: Text;
}

export interface VerdictSummary {
  result: DemHistoryMatch['verdict']['result'];
  /** The result in one sentence, in both languages. */
  headline: Text;
  /** The document's own words for what is missing, verbatim; null unless the result is pending. */
  pending: string | null;
  clauses: VerdictRow[];
  kills: VerdictRow[];
  /** The edge reading of a size-law document; null for a seven-parameter document. */
  edge: EdgeSummary | null;
}

export type EdgeState = 'at edge' | 'not at edge' | 'not evaluated';

export interface EdgeSummary {
  state: EdgeState;
  /** The size exponent at or above which a point is at the edge, and the end of the physical range. */
  threshold: number;
  upper: number;
  /** The points that meet the held-out condition at both feeds, each with its size exponent. */
  points: { id: string; sizeExponent: number }[];
  title: Text;
  evidence: Text;
}

/** The mark of a missing value: an en dash (the product bans the em dash, ADR-0067). */
const DASH = '–';
const both = (en: string, es: string): Text => ({ en, es });
const NOT_EVALUATED_CLAUSE_1 = both('Cannot be evaluated: a calibration wave from 1 to 4 is absent.', 'No se puede evaluar: falta una oleada de calibración de la 1 a la 4.');
const NOT_EVALUATED_HELD_OUT = both('Cannot be evaluated: a held-out wave file is absent.', 'No se puede evaluar: falta un archivo de oleada reservada.');

/** A list of ids in a sentence: the ids, or the word for none. */
const ids = (list: readonly string[], lang: 'en' | 'es'): string => (list.length === 0 ? (lang === 'es' ? 'ninguno' : 'none') : list.join(', '));
const range = (r: readonly [number, number], num: Num): string => `${num(r[0], { digits: 3 })} to ${num(r[1], { digits: 3 })}`;
const rango = (r: readonly [number, number], num: Num): string => `${num(r[0], { digits: 3 })} a ${num(r[1], { digits: 3 })}`;
const count = (v: number | null, num: Num): string => (v === null ? DASH : num(v, { decimals: 0 }));

function clause1Row(doc: DemHistoryMatch, num: Num): VerdictRow {
  const c = doc.verdict.clause_1;
  const box = doc.thresholds.calibration_box;
  const title = both('Clause 1: the region reaches the measurement', 'Cláusula 1: la región alcanza la medición');
  if (c.met === null || c.in_box === null || c.survivors === null) return { id: 'clause_1', state: 'not evaluated', title, evidence: NOT_EVALUATED_CLAUSE_1 };
  const share = c.in_box_share_of_region === null ? DASH : num(c.in_box_share_of_region * 100, { decimals: 1 });
  const observedEn = c.runs_in_box === null ? '' : c.runs_in_box.length > 0 ? ` Observed runs in the box: ${c.runs_in_box.join(', ')}.` : ' No calibration run that completed or drained lies in the box';
  const observedEs = c.runs_in_box === null ? '' : c.runs_in_box.length > 0 ? ` Corridas observadas en la caja: ${c.runs_in_box.join(', ')}.` : ' Ninguna corrida de calibración completa o drenada está en la caja';
  const closestEn = c.runs_in_box !== null && c.runs_in_box.length === 0 ? (c.closest_run ? `; the closest of them, ${c.closest_run.id}, has an implausibility of ${num(c.closest_run.observed_implausibility, { digits: 3 })} against the cutoff of ${num(doc.thresholds.implausibility_cutoff, { digits: 3 })}.` : '.') : '';
  const closestEs = c.runs_in_box !== null && c.runs_in_box.length === 0 ? (c.closest_run ? `; la más cercana de ellas, ${c.closest_run.id}, tiene una implausibilidad de ${num(c.closest_run.observed_implausibility, { digits: 3 })} frente al corte de ${num(doc.thresholds.implausibility_cutoff, { digits: 3 })}.` : '.') : '';
  return {
    id: 'clause_1',
    state: c.met ? 'met' : 'not met',
    title,
    evidence: both(
      `Wave ${c.wave}, choke screen: ${count(c.in_box, num)} of ${count(c.survivors, num)} surviving candidates (${share} percent) have an emulated throughput ratio of ${range(box.throughput, num)} and a net power ratio of ${range(box.net_power, num)} at once, out of ${count(c.candidates, num)} candidates drawn.${observedEn}${closestEn}`,
      `Oleada ${c.wave}, filtro de atascos: ${count(c.in_box, num)} de ${count(c.survivors, num)} candidatas sobrevivientes (${share} por ciento) tienen a la vez una razón de capacidad emulada de ${rango(box.throughput, num)} y una razón de potencia neta de ${rango(box.net_power, num)}, de ${count(c.candidates, num)} candidatas sorteadas.${observedEs}${closestEs}`,
    ),
  };
}

function clause2Row(doc: DemHistoryMatch, num: Num): VerdictRow {
  const c = doc.verdict.clause_2;
  const lim = doc.thresholds.held_out;
  const title = both('Clause 2: one parameter set meets the held-out condition at both feeds', 'Cláusula 2: un conjunto de parámetros cumple la condición reservada en ambas alimentaciones');
  if (c.met === null || c.points_meeting === null || c.points_meeting_at_every_feed === null) return { id: 'clause_2', state: 'not evaluated', title, evidence: NOT_EVALUATED_HELD_OUT };
  const meeting = c.points_meeting;
  const [a, b] = c.feeds;
  const fa = feedClassText(a, num);
  const fb = feedClassText(b, num);
  return {
    id: 'clause_2',
    state: c.met ? 'met' : 'not met',
    title,
    evidence: both(
      `The condition at each held-out feed: a throughput ratio of at most ${num(lim.throughput_max, { digits: 3 })} and an energy ratio of at least ${num(lim.energy_min, { digits: 3 })}, never a choked run. Meeting it at ${fa} mm: ${ids(meeting[a], 'en')}. At ${fb} mm: ${ids(meeting[b], 'en')}. At both feeds: ${ids(c.points_meeting_at_every_feed, 'en')}.`,
      `La condición en cada alimentación reservada: una razón de capacidad de como máximo ${num(lim.throughput_max, { digits: 3 })} y una razón de energía de al menos ${num(lim.energy_min, { digits: 3 })}, nunca una corrida atascada. La cumplen en ${fa} mm: ${ids(meeting[a], 'es')}. En ${fb} mm: ${ids(meeting[b], 'es')}. En ambas alimentaciones: ${ids(c.points_meeting_at_every_feed, 'es')}.`,
    ),
  };
}

const killState = (fired: boolean | null): RowState => (fired === null ? 'not evaluated' : fired ? 'fired' : 'not fired');

function killRows(doc: DemHistoryMatch, num: Num): VerdictRow[] {
  const k = doc.verdict.kills;
  const empty = k.region_empty;
  const held = k.held_out_throughput;
  const outside = k.parameter_outside_range;
  const feeds = HM_FEEDS.flatMap((f) => {
    const e = held.feeds[f];
    return e ? [{ feed: f, e }] : [];
  });
  const heldEn = feeds.map(({ feed, e }) => `${feedClassText(feed, num)} mm: ${num(e.above_limit, { decimals: 0 })} of ${num(e.runs_with_ratios, { decimals: 0 })} runs with ratios above the limit${e.min_throughput_ratio === null ? '' : `, the lowest throughput ratio ${num(e.min_throughput_ratio, { digits: 3 })}`}`);
  const heldEs = feeds.map(({ feed, e }) => `${feedClassText(feed, num)} mm: ${num(e.above_limit, { decimals: 0 })} de ${num(e.runs_with_ratios, { decimals: 0 })} corridas con razones sobre el límite${e.min_throughput_ratio === null ? '' : `, la menor razón de capacidad ${num(e.min_throughput_ratio, { digits: 3 })}`}`);
  const params = outside.parameters === null ? null : Object.values(outside.parameters);
  const leaving = params === null ? 0 : params.filter((p) => p.outside).length;
  return [
    {
      id: 'region_empty',
      state: killState(empty.fired),
      title: both(`Kill 1: the region is empty after wave ${empty.wave}`, `Descarte 1: la región queda vacía tras la oleada ${empty.wave}`),
      evidence:
        empty.fired === null
          ? NOT_EVALUATED_CLAUSE_1
          : both(`${count(empty.survivors, num)} of ${count(empty.candidates, num)} candidates survive in wave ${empty.wave}.`, `Sobreviven ${count(empty.survivors, num)} de ${count(empty.candidates, num)} candidatas en la oleada ${empty.wave}.`),
    },
    {
      id: 'held_out_throughput',
      state: killState(held.fired),
      title: both(`Kill 2: the throughput ratio is above ${num(held.limit, { digits: 3 })} at a held-out feed for every point tested there`, `Descarte 2: la razón de capacidad supera ${num(held.limit, { digits: 3 })} en una alimentación reservada para todo punto probado allí`),
      evidence:
        held.fired === null || feeds.length === 0
          ? NOT_EVALUATED_HELD_OUT
          : both(`It fires at a feed when every run with ratios there is above the limit and none is choked. ${heldEn.join('; ')}.`, `Se activa en una alimentación cuando toda corrida con razones allí supera el límite y ninguna está atascada. ${heldEs.join('; ')}.`),
    },
    {
      id: 'parameter_outside_range',
      state: killState(outside.fired),
      title: both('Kill 3: the region needs a parameter outside its physical range', 'Descarte 3: la región necesita un parámetro fuera de su rango físico'),
      evidence:
        outside.fired === null || params === null
          ? NOT_EVALUATED_CLAUSE_1
          : both(
              `${num(leaving, { decimals: 0 })} of ${num(params.length, { decimals: 0 })} parameters have survivors outside their range in wave ${outside.wave}.`,
              `${num(leaving, { decimals: 0 })} de ${num(params.length, { decimals: 0 })} parámetros tienen sobrevivientes fuera de su rango en la oleada ${outside.wave}.`,
            ),
    },
  ];
}

const exponent = (v: number, num: Num): string => num(v, { decimals: 3 });

function killFourRow(doc: DemHistoryMatch): VerdictRow | null {
  const k = doc.verdict.kills.size_law_not_carrying;
  if (k === undefined) return null;
  const meeting = k.points_meeting_at_every_feed;
  return {
    id: 'size_law_not_carrying',
    state: killState(k.fired),
    title: both('Kill 4: no single parameter set meets the held-out condition at both feeds, so the size law within its physical range does not carry the gap', 'Descarte 4: ningún conjunto de parámetros cumple la condición reservada en ambas alimentaciones, así que la ley de tamaño dentro de su rango físico no explica la brecha'),
    evidence:
      k.fired === null || meeting === null
        ? NOT_EVALUATED_HELD_OUT
        : both(`It fires when clause 2 is evaluated and not met. Points meeting the condition at every feed: ${ids(meeting, 'en')}.`, `Se activa cuando la cláusula 2 se evalúa y no se cumple. Puntos que cumplen la condición en todas las alimentaciones: ${ids(meeting, 'es')}.`),
  };
}

/** The edge reading of a size-law document: its state, the threshold, the end of the range and each point meeting both feeds with its size exponent. */
function edgeSummary(doc: DemHistoryMatch, num: Num): EdgeSummary | null {
  const e = doc.verdict.edge;
  if (e === undefined) return null;
  const points = (e.points ?? []).map((p) => ({ id: p.id, sizeExponent: p.size_exponent }));
  const state: EdgeState = e.at_edge === null ? 'not evaluated' : e.at_edge ? 'at edge' : 'not at edge';
  const th = exponent(e.threshold, num);
  const up = exponent(e.upper, num);
  const list = points.map((p) => `${p.id} ${exponent(p.sizeExponent, num)}`).join(', ');
  const title = both('Edge of the physical range: the size exponent of the points that meet the held-out condition at both feeds', 'Borde del rango físico: el exponente de tamaño de los puntos que cumplen la condición reservada en ambas alimentaciones');
  const evidence =
    state === 'not evaluated'
      ? points.length === 0
        ? both(`Cannot be read: no point meets the held-out condition at both feeds. The threshold is ${th}; the range ends at ${up}.`, `No se puede leer: ningún punto cumple la condición reservada en ambas alimentaciones. El umbral es ${th}; el rango termina en ${up}.`)
        : NOT_EVALUATED_HELD_OUT
      : both(
          `Size exponent of each point meeting both feeds: ${list}. The threshold is ${th} (the range ends at ${up}); the study is at the edge when every one is at or above it.`,
          `Exponente de tamaño de cada punto que cumple ambas alimentaciones: ${list}. El umbral es ${th} (el rango termina en ${up}); el estudio está en el borde cuando todos están en el umbral o sobre él.`,
        );
  return { state, threshold: e.threshold, upper: e.upper, points, title, evidence };
}

/** The result in one sentence, from the document's result and its clauses and kills: plain, in both languages, and never worded as a calibrated model. */
function headlineOf(doc: DemHistoryMatch, clauses: VerdictRow[], kills: VerdictRow[], num: Num): Text {
  const result = doc.verdict.result;
  if (result === 'pending') return both('Pending: a wave file is missing or not analysed, so the verdict cannot be given yet.', 'Pendiente: falta un archivo de oleada o no está analizado, así que aún no se puede dar el veredicto.');
  if (result === 'at_edge') {
    const e = doc.verdict.edge;
    const th = e ? exponent(e.threshold, num) : DASH;
    const up = e ? exponent(e.upper, num) : DASH;
    return both(
      `At the edge of the physical range: both clauses hold, but every parameter set that meets the held-out condition at both feeds has a size exponent of at least ${th} (the range ends at ${up}), so it is not an acceptance.`,
      `En el borde del rango físico: se cumplen las dos cláusulas, pero todo conjunto de parámetros que cumple la condición reservada en ambas alimentaciones tiene un exponente de tamaño de al menos ${th} (el rango termina en ${up}), así que no es una aceptación.`,
    );
  }
  if (result === 'accepted') return both('Accepted: both clauses hold and no kill rule fired.', 'Aceptado: se cumplen las dos cláusulas y no se activó ninguna regla de descarte.');
  if (result === 'killed') {
    const fired = kills.filter((k) => k.state === 'fired');
    return both(`Killed: a kill rule fired (${fired.map((k) => k.title.en.split(':')[0]).join(', ')}).`, `Descartado: se activó una regla de descarte (${fired.map((k) => k.title.es.split(':')[0]).join(', ')}).`);
  }
  const c = doc.verdict.clause_1;
  const [c1, c2] = clauses;
  const first: Text =
    c1.state === 'met'
      ? both(`in prediction, the region of the calibration feed reaches the measurement (${count(c.in_box, num)} of ${count(c.survivors, num)} surviving candidates inside the box)`, `en predicción, la región de la alimentación de calibración alcanza la medición (${count(c.in_box, num)} de ${count(c.survivors, num)} candidatas sobrevivientes dentro de la caja)`)
      : c1.state === 'not met'
        ? both('the region of the calibration feed does not reach the measurement', 'la región de la alimentación de calibración no alcanza la medición')
        : both('clause 1 cannot be evaluated', 'la cláusula 1 no se puede evaluar');
  const second: Text =
    c2.state === 'met'
      ? both('one parameter set meets the held-out condition at both feeds', 'un conjunto de parámetros cumple la condición reservada en ambas alimentaciones')
      : c2.state === 'not met'
        ? both('no single parameter set meets the held-out condition at both feeds', 'ningún conjunto de parámetros cumple la condición reservada en ambas alimentaciones')
        : both('clause 2 cannot be evaluated', 'la cláusula 2 no se puede evaluar');
  return both(`Neither accepted nor killed: ${first.en}, ${second.en}, and no kill rule fired.`, `Ni aceptado ni descartado: ${first.es}, ${second.es}, y no se activó ninguna regla de descarte.`);
}

/** The verdict of the document: the result with its sentence, the pending reason verbatim, each clause and each kill with its state and evidence. */
export function verdictSummary(doc: DemHistoryMatch, num: Num): VerdictSummary {
  const clauses = [clause1Row(doc, num), clause2Row(doc, num)];
  const four = killFourRow(doc);
  const kills = four === null ? killRows(doc, num) : [...killRows(doc, num), four];
  return { result: doc.verdict.result, headline: headlineOf(doc, clauses, kills, num), pending: doc.verdict.result === 'pending' ? doc.verdict.pending_reason : null, clauses, kills, edge: edgeSummary(doc, num) };
}

/** What was matched, in one sentence from the document: the open parameters, the emulator, the cutoff, the waves and their runs; the rules were written before the runs. */
export function scopeSentence(doc: DemHistoryMatch, num: Num): Text {
  const n = (v: number) => num(v, { decimals: 0 });
  const perWave = doc.calibration_waves[0]?.runs.length ?? 0;
  const heldFeeds = doc.held_out_waves.map((w) => `${feedClassText(w.feed_class, num)}`);
  const heldRuns = doc.held_out_waves[0]?.runs.length ?? 0;
  const feeds = (and: string) => (heldFeeds.length === 0 ? DASH : heldFeeds.join(` ${and} `));
  const cutoff = num(doc.thresholds.implausibility_cutoff, { digits: 3 });
  const calFeed = doc.calibration_waves[0] ? feedClassText(doc.calibration_waves[0].feed_class, num) : DASH;
  const size = doc.parameters.find((p) => p.name === SIZE_PARAMETER);
  const eighthEn = size ? ` (the eighth, the exponent of the size law of the fracture energy, from ${num(size.low, { decimals: 2 })} to ${num(size.high, { decimals: 2 })})` : '';
  const eighthEs = size ? ` (el octavo, el exponente de la ley de tamaño de la energía de fractura, de ${num(size.low, { decimals: 2 })} a ${num(size.high, { decimals: 2 })})` : '';
  return both(
    `The particle simulation of the laboratory jaw was matched to the measured throughput and net power: ${n(doc.parameters.length)} open parameters${eighthEn}, a Gaussian-process emulator per output, an implausibility cutoff of ${cutoff}, ${n(doc.calibration_waves.length)} calibration waves of ${n(perWave)} runs at ${calFeed} mm, and held-out waves of ${n(heldRuns)} runs at ${feeds('and')} mm. The accept and kill rules were written before the runs.`,
    `La simulación de partículas de la mandíbula de laboratorio se emparejó con la capacidad y la potencia neta medidas: ${n(doc.parameters.length)} parámetros abiertos${eighthEs}, un emulador de proceso gaussiano por salida, un corte de implausibilidad de ${cutoff}, ${n(doc.calibration_waves.length)} oleadas de calibración de ${n(perWave)} corridas a ${calFeed} mm, y oleadas reservadas de ${n(heldRuns)} corridas a ${feeds('y')} mm. Las reglas de aceptación y de descarte se escribieron antes de las corridas.`,
  );
}

/** What the rules do not read (DM-069): the size of the product, which the paper measured too. The sentence holds for every run of both
 *  studies that completed or drained; the tests hold it against the committed `products.json` beside each study's wave files. */
export const PRODUCT_NOT_READ: Text = both(
  'The paper also measured the size of the product, which no rule of this study reads: in every run that completed or drained, the product is coarser than the measured one.',
  'El artículo también midió el tamaño del producto, que ninguna regla de este estudio lee: en todas las corridas que se completaron o se drenaron, el producto es más grueso que el medido.',
);

// ---------------------------------------------------------------------------------------------------------------------------------
// The region share by calibration wave under each failed-run rule.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface RegionSeries {
  rule: HmRule;
  name: Text;
  /** Whether it is the rule the verdict is read under. */
  primary: boolean;
  /** The share of the candidates that are not implausible, per wave, in percent; null where the wave states none. */
  values: (number | null)[];
  /** The same values as the reader's text (one decimal), a dash where a wave states none. */
  text: string[];
}

export interface RegionShare {
  waves: number[];
  series: RegionSeries[];
  /** The calibration waves before the last whose region under the primary rule is empty (a share of 0; a null share is not zero). */
  emptyBeforeLast: number[];
  /** What the design of the next wave did after an empty region; null when none was empty. */
  emptyNote: Text | null;
}

/** The share of the candidates that are not implausible by wave, one series per failed-run rule, from `regions_by_rule` of each calibration wave. */
export function regionShare(doc: DemHistoryMatch, num: Num): RegionShare {
  const waves = doc.calibration_waves.map((w) => w.wave);
  const series = HM_RULES.map((rule): RegionSeries => {
    const values = doc.calibration_waves.map((w) => {
      const share = w.regions_by_rule?.[rule].share ?? null;
      return share === null ? null : share * 100;
    });
    return { rule, name: HM_RULE_NAME[rule], primary: rule === doc.primary_rule, values, text: values.map((v) => (v === null ? DASH : num(v, { decimals: 1 }))) };
  });
  const last = waves[waves.length - 1];
  const emptyBeforeLast = doc.calibration_waves.filter((w) => w.wave !== last && w.regions_by_rule?.[doc.primary_rule].share === 0).map((w) => w.wave);
  const list = emptyBeforeLast.join(', ');
  const emptyNote =
    emptyBeforeLast.length === 0
      ? null
      : both(
          `The region under the primary rule was empty in wave ${list}: the next wave was drawn from the region under the rule that admits stopped runs, screened for chokes, as written before the run.`,
          `La región bajo la regla principal estaba vacía en la oleada ${list}: la oleada siguiente se sorteó de la región bajo la regla que admite corridas detenidas, filtrada por atascos, como se escribió antes de la corrida.`,
        );
  return { waves, series, emptyBeforeLast, emptyNote };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The ratio plane: the calibration runs and the held-out points, the acceptance box and the held-out limits.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface PlanePoint {
  id: string;
  group: HmGroup;
  /** The calibration wave, 0 for a held-out point. */
  wave: number;
  entry: HmEntry;
  status: string;
  throughput: number;
  netPower: number;
  energy: number;
  /** A calibration run (complete or drained) whose ratios are inside the box; null for a held-out point. */
  inBox: boolean | null;
  /** Whether a held-out point meets the condition (a choked run never does); null for a calibration run or a point without a reading. */
  meets: boolean | null;
}

export interface RatioPlane {
  points: PlanePoint[];
  /** The ids of the runs without ratios: not in the plane, never at zero. */
  withoutRatios: string[];
  box: { throughput: [number, number]; netPower: [number, number] };
  limits: { throughputMax: number; energyMin: number; killThroughput: number };
  /** The calibration feed class as the document's calibration waves state it (null when there is no calibration wave). */
  calibrationFeed: string | null;
  /** The plane's range on both logarithmic axes, snapped to 1, 2 and 5 times a power of ten, holding every point, the box and the limits. */
  frame: { x: [number, number]; y: [number, number] };
}

/** Whether a held-out run meets the condition as the view shows it: a choked run never does, whatever `meets` says; a run without ratios has no reading. */
export function heldOutMet(run: HeldOutRun): boolean | null {
  if (run.ratios === null) return null;
  if (run.entry === 'choked') return false;
  return run.meets;
}

const decade = (v: number): number => 10 ** Math.floor(Math.log10(v));
/** The largest of 1, 2 and 5 times a power of ten that is at most `v`. */
const snapDown = (v: number): number => {
  const d = decade(v);
  const m = v / d;
  return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * d;
};
/** The smallest of 1, 2, 5 and 10 times a power of ten that is at least `v`. */
const snapUp = (v: number): number => {
  const d = decade(v);
  const m = v / d;
  return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * d;
};

/** The calibration runs and the held-out points with ratios, in the plane of the throughput ratio and the net power ratio, with the box of clause 1, the limits of clause 2 and kill 2, and the range of both logarithmic axes. */
export function ratioPlane(doc: DemHistoryMatch): RatioPlane {
  const box = doc.thresholds.calibration_box;
  const inside = (v: number, r: readonly [number, number]) => v >= r[0] && v <= r[1];
  const points: PlanePoint[] = [];
  const withoutRatios: string[] = [];
  for (const w of doc.calibration_waves) {
    for (const r of w.runs) {
      if (r.ratios === null) {
        withoutRatios.push(r.id);
        continue;
      }
      const entry = entryOf(r.entry);
      const inBox = (entry === 'complete' || entry === 'drained') && inside(r.ratios.throughput, box.throughput) && inside(r.ratios.net_power, box.net_power);
      points.push({ id: r.id, group: 'calibration', wave: w.wave, entry, status: r.status, throughput: r.ratios.throughput, netPower: r.ratios.net_power, energy: r.ratios.energy, inBox, meets: null });
    }
  }
  for (const w of doc.held_out_waves) {
    for (const r of w.runs) {
      if (r.ratios === null) {
        withoutRatios.push(r.id);
        continue;
      }
      points.push({ id: r.id, group: w.feed_class, wave: 0, entry: entryOf(r.entry), status: r.status, throughput: r.ratios.throughput, netPower: r.ratios.net_power, energy: r.ratios.energy, inBox: null, meets: heldOutMet(r) });
    }
  }
  const limits = { throughputMax: doc.thresholds.held_out.throughput_max, energyMin: doc.thresholds.held_out.energy_min, killThroughput: doc.thresholds.kill_throughput };
  const xs = [...points.map((p) => p.throughput), box.throughput[0], box.throughput[1], limits.throughputMax, limits.killThroughput];
  const ys = [...points.map((p) => p.netPower), box.net_power[0], box.net_power[1], limits.energyMin * limits.throughputMax];
  return {
    points,
    withoutRatios,
    calibrationFeed: doc.calibration_waves[0]?.feed_class ?? null,
    box: { throughput: [box.throughput[0], box.throughput[1]], netPower: [box.net_power[0], box.net_power[1]] },
    limits,
    frame: { x: [snapDown(Math.min(...xs)), snapUp(Math.max(...xs))], y: [snapDown(Math.min(...ys)), snapUp(Math.max(...ys))] },
  };
}

export const GROUP_NAME: Record<HmGroup, (num: Num, calibrationFeed: string | null) => Text> = {
  calibration: (num, feed) => {
    const f = feed === null ? DASH : feedClassText(feed, num);
    return both(`Calibration, ${f} mm`, `Calibración, ${f} mm`);
  },
  '31.5/26.5': (num) => both(`Held out, ${feedClassText('31.5/26.5', num)} mm`, `Reservada, ${feedClassText('31.5/26.5', num)} mm`),
  '16/13.2': (num) => both(`Held out, ${feedClassText('16/13.2', num)} mm`, `Reservada, ${feedClassText('16/13.2', num)} mm`),
};

export const ENTRY_NAME: Record<HmEntry, Text> = {
  complete: { en: 'complete', es: 'completa' },
  drained: { en: 'drained', es: 'vaciada' },
  choked: { en: 'choked', es: 'atascada' },
  none: { en: 'not admitted', es: 'no admitida' },
};

/** The colour token of an entry: three tokens of the shell's palette, never the only sign (the mark's fill and cross say the same). */
export const ENTRY_COLOR: Record<HmEntry, string> = { complete: '--color-accent', drained: '--color-accent-2', choked: '--color-magenta', none: '--color-fg-subtle' };

/** The key of the plane: one entry per group and entry present, in the order of the groups then of the entries. */
export function planeKey(points: PlanePoint[], num: Num, calibrationFeed: string | null): { id: string; group: HmGroup; entry: HmEntry; label: Text }[] {
  const out: { id: string; group: HmGroup; entry: HmEntry; label: Text }[] = [];
  for (const group of ['calibration', ...HM_FEEDS] as const) {
    for (const entry of ['complete', 'drained', 'choked', 'none'] as const) {
      if (!points.some((p) => p.group === group && p.entry === entry)) continue;
      const g = GROUP_NAME[group](num, calibrationFeed);
      out.push({ id: `${group}-${entry}`, group, entry, label: both(`${g.en}: ${ENTRY_NAME[entry].en}`, `${g.es}: ${ENTRY_NAME[entry].es}`) });
    }
  }
  return out;
}

/** What the hover or the keyboard reads of one point of the plane. */
export function planeReadout(p: PlanePoint, num: Num, calibrationFeed: string | null): Text {
  const g = GROUP_NAME[p.group](num, calibrationFeed);
  const bound = p.entry === 'choked' ? { en: ' (an upper bound: the run choked)', es: ' (una cota superior: la corrida se atascó)' } : { en: '', es: '' };
  const met = p.group === 'calibration' ? (p.inBox ? { en: ', inside the box', es: ', dentro de la caja' } : { en: '', es: '' }) : p.meets === true ? { en: ', meets the held-out condition', es: ', cumple la condición reservada' } : p.meets === false ? { en: ', does not meet the held-out condition', es: ', no cumple la condición reservada' } : { en: '', es: '' };
  const t = num(p.throughput, { digits: 3 });
  const w = num(p.netPower, { digits: 3 });
  const e = num(p.energy, { digits: 3 });
  return both(`${p.id}, ${g.en}, ${ENTRY_NAME[p.entry].en}: throughput ratio ${t}${bound.en}, net power ratio ${w}, energy ratio ${e}${met.en}`, `${p.id}, ${g.es}, ${ENTRY_NAME[p.entry].es}: razón de capacidad ${t}${bound.es}, razón de potencia neta ${w}, razón de energía ${e}${met.es}`);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The held-out table: the points at both feeds.
// ---------------------------------------------------------------------------------------------------------------------------------

export type HeldReason = 'choked' | 'throughput' | 'energy' | 'no_ratios' | 'no_wave' | 'other';

export interface HeldCell {
  /** How the run ended; null when the feed's wave file is absent. */
  status: string | null;
  entry: HmEntry;
  throughput: number | null;
  energy: number | null;
  netPower: number | null;
  /** Whether the point meets the condition at the feed; null when it has no ratios or the feed's file is absent. */
  met: boolean | null;
  /** Why it does not meet, or why it has no reading; null when it meets. */
  reason: HeldReason | null;
}

export interface HeldRow {
  id: string;
  /** The point's size exponent from its runs; null for a seven-parameter document or a run without the value. */
  sizeExponent: number | null;
  feeds: Record<HmFeed, HeldCell>;
  /** Whether the point meets the condition at every feed (clause 2 read for this parameter set). */
  atEveryFeed: boolean;
}

const idNumber = (id: string): number => Number(id.replace(/\D/g, ''));

/** The points of the held-out waves, each at both feeds: its status, ratios and whether it meets the condition, a choked run never; a feed whose file is absent has no reading. */
export function heldOutRows(doc: DemHistoryMatch): HeldRow[] {
  const lim = doc.thresholds.held_out;
  const idsOf = [...new Set(doc.held_out_waves.flatMap((w) => w.runs.map((r) => r.id)))].sort((a, b) => idNumber(a) - idNumber(b));
  const cellOf = (feed: HmFeed, id: string): HeldCell => {
    const run = doc.held_out_waves.find((w) => w.feed_class === feed)?.runs.find((r) => r.id === id);
    if (!run) return { status: null, entry: 'none', throughput: null, energy: null, netPower: null, met: null, reason: 'no_wave' };
    const met = heldOutMet(run);
    const base = { status: run.status, entry: entryOf(run.entry), throughput: run.ratios ? run.ratios.throughput : null, energy: run.ratios ? run.ratios.energy : null, netPower: run.ratios ? run.ratios.net_power : null, met };
    if (run.ratios === null) return { ...base, reason: 'no_ratios' };
    if (met) return { ...base, reason: null };
    const reason: HeldReason = run.entry === 'choked' ? 'choked' : run.ratios.throughput > lim.throughput_max ? 'throughput' : run.ratios.energy < lim.energy_min ? 'energy' : 'other';
    return { ...base, reason };
  };
  return idsOf.map((id) => {
    const feeds = { '31.5/26.5': cellOf('31.5/26.5', id), '16/13.2': cellOf('16/13.2', id) };
    const sizeExponent = doc.held_out_waves.flatMap((w) => w.runs).find((r) => r.id === id && typeof r.values.size_exponent === 'number')?.values.size_exponent ?? null;
    return { id, sizeExponent, feeds, atEveryFeed: HM_FEEDS.every((f) => feeds[f].met === true) };
  });
}

export const HELD_REASON: Record<HeldReason, Text> = {
  choked: { en: 'choked', es: 'atascada' },
  throughput: { en: 'throughput above the limit', es: 'capacidad sobre el límite' },
  energy: { en: 'energy below the limit', es: 'energía bajo el límite' },
  no_ratios: { en: 'no ratios', es: 'sin razones' },
  no_wave: { en: 'file absent', es: 'archivo ausente' },
  other: { en: 'not admitted', es: 'no admitida' },
};

/** The words of a run's end, as the document names them (a status of the wave files). */
export const STATUS_NAME: Record<string, Text> = {
  complete: { en: 'complete', es: 'completa' },
  stalled: { en: 'stalled', es: 'detenida' },
  max_strokes: { en: 'stroke limit', es: 'límite de golpes' },
  max_wall_time: { en: 'time limit', es: 'límite de tiempo' },
  overlap_error: { en: 'overlap error', es: 'error de traslape' },
  worker_error: { en: 'worker error', es: 'error del proceso' },
};

export interface HmCounts {
  calibrationRuns: number;
  calibrationWithRatios: number;
  byEntry: Record<HmEntry, number>;
  heldOutRuns: number;
  /** The points meeting the held-out condition at each feed, a choked run never counted. */
  heldOutMeeting: Record<HmFeed, number>;
}

/** The counts of the summary: the runs of the calibration waves (with ratios, by entry), the held-out runs and those that meet the condition at each feed. */
export function historyMatchCounts(doc: DemHistoryMatch): HmCounts {
  const runs = doc.calibration_waves.flatMap((w) => w.runs);
  const withRatios = runs.filter((r) => r.ratios !== null);
  const byEntry: Record<HmEntry, number> = { complete: 0, drained: 0, choked: 0, none: 0 };
  for (const r of withRatios) byEntry[entryOf(r.entry)] += 1;
  const meeting = (feed: HmFeed) => doc.held_out_waves.filter((w) => w.feed_class === feed).flatMap((w) => w.runs).filter((r) => heldOutMet(r) === true).length;
  return { calibrationRuns: runs.length, calibrationWithRatios: withRatios.length, byEntry, heldOutRuns: doc.held_out_waves.reduce((a, w) => a + w.runs.length, 0), heldOutMeeting: { '31.5/26.5': meeting('31.5/26.5'), '16/13.2': meeting('16/13.2') } };
}

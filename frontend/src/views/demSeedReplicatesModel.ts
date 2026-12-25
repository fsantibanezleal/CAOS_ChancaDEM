// The model of the replicates over seeds in the particle-simulation view (catalog row dem-seed-replicates; requirements DM-067 and DM-068):
// pure functions over the document `dem/seed-replicates.json`, never over a number typed here. The only transformations are the two of the
// spread: the factor exp(sd) and the interval exp(sqrt(variance_low)) to exp(sqrt(variance_high)). The means, the conditions and the outcome
// are the document's own; a mean is shown only for a point with at least `thresholds.least_runs` entered runs, and a setting is called accepted
// only when the document's `accepted` is true on a confirmed result and, where the document holds the check at half the time step, every confirmed
// setting still meets the held-out condition there.
import type { DemSeedReplicates, Text } from '../lib/contract.types';
import { feedClassText, type Num } from './demModel';
import { HM_FEEDS, STATUS_NAME, type HmEntry, type HmFeed } from './demHistoryMatchModel';

export type SeedResult = DemSeedReplicates['verdict']['result'];
export type SeedQuantity = 'throughput' | 'net_power' | 'energy';
export const SEED_QUANTITIES: SeedQuantity[] = ['throughput', 'net_power', 'energy'];
type Feed = DemSeedReplicates['feeds'][number];
type HeldFeed = Extract<Feed, { kind: 'held_out' }>;
type HeldPoint = HeldFeed['points'][number];
type HeldRun = HeldPoint['runs'][number];
type Region = NonNullable<DemSeedReplicates['region']>['as_read'];

const DASH = '–';
const both = (en: string, es: string): Text => ({ en, es });
const NOT_EVALUATED = both('not evaluated', 'no evaluado');
const whole = (v: number, num: Num): string => num(v, { decimals: 0 });
const join = (list: readonly string[], and: string): string => (list.length < 2 ? (list[0] ?? '') : `${list.slice(0, -1).join(', ')} ${and} ${list[list.length - 1]}`);
const idNumber = (id: string): number => Number(id.replace(/\D/g, ''));

/** The held-out feeds the document holds, in the order of the study. */
export function heldFeeds(doc: DemSeedReplicates): HeldFeed[] {
  const held = doc.feeds.filter((f): f is HeldFeed => f.kind === 'held_out');
  return HM_FEEDS.flatMap((f) => held.filter((h) => h.feed_class === f));
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The result.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface SeedVerdict {
  result: SeedResult;
  /** True only for a confirmed result whose document says `accepted` and whose confirmed sets do not lose the condition at half the time step. */
  accepted: boolean;
  headline: Text;
  evidence: Text;
}

/** "parameter set p4 meets" or "parameter sets p4 and p7 meet", with the verb asked for. */
function sets(ids: readonly string[], verb: { en: [string, string]; es: [string, string] }): Text {
  const many = ids.length !== 1;
  return both(`parameter set${many ? 's' : ''} ${join(ids, 'and')} ${verb.en[many ? 1 : 0]}`, `${many ? 'los conjuntos de parámetros' : 'el conjunto de parámetros'} ${join(ids, 'y')} ${verb.es[many ? 1 : 0]}`);
}
const capital = (s: string): string => s.charAt(0).toUpperCase() + s.slice(1);

/** The confirmed sets that do not meet the held-out condition at both feeds at half the time step; none without that check. */
function lostAtHalfStep(doc: DemSeedReplicates): string[] {
  const check = doc.step_check;
  return check === null ? [] : (doc.confirmation?.points_meeting ?? []).filter((id) => !check.points_meeting.includes(id));
}

function headline(doc: DemSeedReplicates, accepted: boolean): Text {
  const v = doc.verdict;
  if (v.result === 'pending') return both('Not evaluated yet: the runs with other seeds are not complete.', 'Aún no evaluado: las corridas con otras semillas no están completas.');
  if (v.result === 'spread_not_carrying')
    return both(
      'No parameter set meets the held-out condition at both feeds on the mean of its seeds, so the random draws of one run do not explain why none met it.',
      'Ningún conjunto de parámetros cumple la condición reservada en ambas alimentaciones con el promedio de sus semillas, así que los sorteos aleatorios de una corrida no explican por qué ninguno la cumplió.',
    );
  if (v.result === 'to_confirm') {
    const m = sets(v.points_meeting_on_mean ?? [], { en: ['meets', 'meet'], es: ['cumple', 'cumplen'] });
    return both(
      `${capital(m.en)} the held-out condition at both feeds on the mean of the seeds. These same runs chose ${(v.points_meeting_on_mean ?? []).length === 1 ? 'it' : 'them'}, so nothing is settled until new seeds confirm the choice.`,
      `${capital(m.es)} la condición reservada en ambas alimentaciones con el promedio de las semillas. Fueron las mismas corridas las que eligieron, así que nada queda establecido hasta que semillas nuevas confirmen la elección.`,
    );
  }
  if (v.result === 'not_confirmed') {
    const m = v.points_meeting_on_mean ?? [];
    return m.length === 1
      ? both(
          `The chosen parameter set (${m[0]}) does not meet the held-out condition at both feeds with the new seeds alone, so it is not confirmed.`,
          `El conjunto de parámetros elegido (${m[0]}) no cumple la condición reservada en ambas alimentaciones solo con las semillas nuevas, así que no queda confirmado.`,
        )
      : both(
          `None of the chosen parameter sets (${join(m, 'and')}) meets the held-out condition at both feeds with the new seeds alone, so none is confirmed.`,
          `Ninguno de los conjuntos de parámetros elegidos (${join(m, 'y')}) cumple la condición reservada en ambas alimentaciones solo con las semillas nuevas, así que ninguno queda confirmado.`,
        );
  }
  const m = sets(doc.confirmation?.points_meeting ?? [], { en: ['also meets', 'also meet'], es: ['también cumple', 'también cumplen'] });
  if (v.accepted === true && lostAtHalfStep(doc).length > 0) {
    const [one, lost] = [lostAtHalfStep(doc).length === 1, lostAtHalfStep(doc)];
    return both(
      `${capital(m.en)} the held-out condition at both feeds with the new seeds alone, but with half the time step of the simulation ${join(lost, 'and')} no longer ${one ? 'does' : 'do'}, so the result depends on the time step and does not stand.`,
      `${capital(m.es)} la condición reservada en ambas alimentaciones solo con las semillas nuevas, pero con la mitad del paso de tiempo de la simulación ${join(lost, 'y')} ya no la ${one ? 'cumple' : 'cumplen'}, así que el resultado depende del paso de tiempo y no se sostiene.`,
    );
  }
  return accepted
    ? both(
        `Accepted: ${m.en} the held-out condition at both feeds with the new seeds alone, and the calibration region read with the spread has a candidate in the acceptance box.`,
        `Aceptado: ${m.es} la condición reservada en ambas alimentaciones solo con las semillas nuevas, y la región de calibración leída con la dispersión tiene una candidata en la caja de aceptación.`,
      )
    : both(
        `${capital(m.en)} the held-out condition at both feeds with the new seeds alone, but the calibration region read with the spread has no candidate in the acceptance box, so this is not an acceptance.`,
        `${capital(m.es)} la condición reservada en ambas alimentaciones solo con las semillas nuevas, pero la región de calibración leída con la dispersión no tiene ninguna candidata en la caja de aceptación, así que no es una aceptación.`,
      );
}

export function seedVerdict(doc: DemSeedReplicates, num: Num): SeedVerdict {
  const v = doc.verdict;
  const accepted = v.result === 'confirmed' && v.accepted === true && lostAtHalfStep(doc).length === 0;
  const evidence =
    v.readings === null || v.readings_that_differ === null
      ? both('Readings on which the seeds disagree: not evaluated.', 'Lecturas en que las semillas no coinciden: no evaluado.')
      : both(
          `The seeds disagree on ${whole(v.readings_that_differ, num)} of ${whole(v.readings, num)} held-out readings (a reading is one parameter set at one held-out feed).`,
          `Las semillas no coinciden en ${whole(v.readings_that_differ, num)} de ${whole(v.readings, num)} lecturas reservadas (una lectura es un conjunto de parámetros en una alimentación reservada).`,
        );
  return { result: v.result, accepted, headline: headline(doc, accepted), evidence };
}

/** What a confirmed parameter set gives and costs: the condition bounds each quantity on one side only, so meeting it is not a match. Null unless confirmed. */
export function matchSentence(doc: DemSeedReplicates, num: Num): Text | null {
  if (doc.verdict.result !== 'confirmed' || doc.confirmation === null) return null;
  const two = (v: number) => num(v, { digits: 3 });
  const feeds = HM_FEEDS.flatMap((f) => doc.confirmation!.feeds.filter((x) => x.feed_class === f));
  const parts = doc.confirmation.points_meeting.flatMap((id): Text[] => {
    const at = feeds.flatMap((f) => f.points.filter((p) => p.id === id && p.mean_ratios !== null).map((p) => ({ feed: `${feedClassText(f.feed_class, num)} mm`, mean: p.mean_ratios!, values: p.values })));
    if (at.length === 0) return [];
    const said = (and: string, q: SeedQuantity) => join(at.map((x) => two(x.mean[q])), and);
    const scale = two(at[0].values.fracture_energy_scale);
    return [
      both(
        `With the new seeds ${id} passes ${said('and', 'throughput')} times the measured throughput and draws ${said('and', 'net_power')} times the measured net power, at ${join(at.map((x) => x.feed), 'and')} in that order, with rock whose fracture energy is ${scale} times the one fitted to the single-particle tests.`,
        `Con las semillas nuevas ${id} deja pasar ${said('y', 'throughput')} veces la capacidad medida y consume ${said('y', 'net_power')} veces la potencia neta medida, a ${join(at.map((x) => x.feed), 'y')} en ese orden, con roca cuya energía de fractura es ${scale} veces la ajustada a los ensayos de partícula individual.`,
      ),
    ];
  });
  return both(
    `Meeting the condition is not a match: it asks only that the throughput is not too high and the energy per kilogram not too low. ${parts.map((x) => x.en).join(' ')}`.trim(),
    `Cumplir la condición no es una coincidencia con la medición: solo pide que la capacidad no sea demasiado alta ni la energía por kilogramo demasiado baja. ${parts.map((x) => x.es).join(' ')}`.trim(),
  );
}

/** What each confirmed set gives at the calibration feed, where the study had not run it: its mean ratios and whether they lie in the acceptance box. Null without that check. */
export function calibrationSentence(doc: DemSeedReplicates, num: Num): Text | null {
  const check = doc.calibration_check;
  if (check === null) return null;
  const two = (v: number) => num(v, { digits: 3 });
  const feed = `${feedClassText(check.feed_class, num)} mm`;
  const { throughput: t, net_power: p } = doc.thresholds.calibration_box;
  const parts = check.points.map((x): Text => {
    const m = x.mean_ratios;
    if (m === null || x.reading === 'no_reading') {
      const n = whole(doc.thresholds.least_runs, num);
      return both(`${x.id} has no reading there: fewer than ${n} of its runs entered.`, `${x.id} no tiene lectura allí: menos de ${n} de sus corridas fueron admitidas.`);
    }
    const inside = x.reading === 'inside';
    return both(
      `There ${x.id} passes ${two(m.throughput)} times the measured throughput and draws ${two(m.net_power)} times the measured net power, ${inside ? 'inside' : 'outside'} the acceptance box (${two(t[0])} to ${two(t[1])} and ${two(p[0])} to ${two(p[1])})${inside ? '' : ', so it does not match the measurement of that feed'}.`,
      `Allí ${x.id} deja pasar ${two(m.throughput)} veces la capacidad medida y consume ${two(m.net_power)} veces la potencia neta medida, ${inside ? 'dentro' : 'fuera'} de la caja de aceptación (${two(t[0])} a ${two(t[1])} y ${two(p[0])} a ${two(p[1])})${inside ? '' : ', así que no coincide con la medición de esa alimentación'}.`,
    );
  });
  return both(
    `At its calibration feed, ${feed}, the study ran other parameter sets. ${parts.map((x) => x.en).join(' ')}`,
    `En su alimentación de calibración, ${feed}, el estudio corrió otros conjuntos de parámetros. ${parts.map((x) => x.es).join(' ')}`,
  );
}

/** Why a quantity moves with the time step, by the version of the particle engine that ran the study; a version without a known cause says nothing. */
const STEP_CAUSE: Record<string, Text | undefined> = {
  '0.11.0': both(
    'The cause is the rolling resistance of crushdem 0.11.0: it turns the spin of a small loaded rock round at every step instead of holding it, and the plates lose part of their grip on that rock, so the result depends on the step. With the spring that replaces it in crushdem 0.12.0 the throughput of p4 at these feeds no longer moves with the step, and is over the limit.',
    'La causa es la resistencia a la rodadura de crushdem 0.11.0: en cada paso invierte el giro de una roca pequeña cargada en vez de sujetarla, y las placas pierden parte de su agarre sobre ella, así que el resultado depende del paso. Con el resorte que la reemplaza en crushdem 0.12.0 la capacidad de p4 en estas alimentaciones ya no se mueve con el paso, y queda sobre el límite.',
  ),
};

/** What each confirmed set gives with half the time step of the simulation at each held-out feed, whether its throughput and net power move and whether it still meets the held-out condition. Null without that check. */
export function stepSentence(doc: DemSeedReplicates, num: Num): Text | null {
  const check = doc.step_check;
  if (check === null) return null;
  const two = (v: number) => num(v, { digits: 3 });
  const feeds = HM_FEEDS.flatMap((f) => check.feeds.filter((x) => x.feed_class === f));
  const least = whole(doc.thresholds.least_runs, num);
  const ids = [...new Set(feeds.flatMap((f) => f.points.map((p) => p.id)))];
  const parts = ids.map((id): Text => {
    const at = feeds.flatMap((f) => f.points.filter((p) => p.id === id).map((p) => ({ feed: `${feedClassText(f.feed_class, num)} mm`, p })));
    const read = at.filter(({ p }) => p.mean_ratios !== null && p.reading.throughput !== 'no_reading');
    const unread = at.filter((x) => !read.includes(x)).map((x) => x.feed);
    const none = both(
      `${id} has no reading at half the step at ${join(unread, 'and')}: fewer than ${least} runs entered.`,
      `${id} no tiene lectura con la mitad del paso en ${join(unread, 'y')}: menos de ${least} corridas admitidas.`,
    );
    if (read.length === 0) return none;
    const said = (and: string, q: 'throughput' | 'net_power') => join(read.map((x) => two(x.p.mean_ratios![q])), and);
    const state = (q: 'throughput' | 'net_power'): Text => {
      const where = (reading: 'moves' | 'holds', and: string) => join(read.filter((x) => x.p.reading[q] === reading).map((x) => x.feed), and);
      const [movesEn, holdsEn, movesEs, holdsEs] = [where('moves', 'and'), where('holds', 'and'), where('moves', 'y'), where('holds', 'y')];
      return both(
        [movesEn && `moves at ${movesEn}`, holdsEn && `holds at ${holdsEn}`].filter(Boolean).join(' and '),
        [movesEs && `cambia en ${movesEs}`, holdsEs && `se mantiene en ${holdsEs}`].filter(Boolean).join(' y '),
      );
    };
    const fails = read.filter((x) => x.p.meets_on_mean === false).map((x) => x.feed);
    const met = fails.length
      ? both(`it no longer meets the held-out condition at ${join(fails, 'and')}`, `ya no cumple la condición reservada en ${join(fails, 'y')}`)
      : unread.length
        ? both(`it still meets the held-out condition at ${join(read.map((x) => x.feed), 'and')}`, `sigue cumpliendo la condición reservada en ${join(read.map((x) => x.feed), 'y')}`)
        : both('it still meets the held-out condition at both feeds', 'sigue cumpliendo la condición reservada en ambas alimentaciones');
    const order = read.length > 1 ? both(' in that order', ' en ese orden') : both('', '');
    const throughput = state('throughput');
    const power = state('net_power');
    const main = both(
      `With half the time step of the simulation, ${id} passes ${said('and', 'throughput')} times the measured throughput and draws ${said('and', 'net_power')} times the measured net power, at ${join(read.map((x) => x.feed), 'and')}${order.en}; its throughput ${throughput.en}, its net power ${power.en}, and ${met.en}.`,
      `Con la mitad del paso de tiempo de la simulación, ${id} deja pasar ${said('y', 'throughput')} veces la capacidad medida y consume ${said('y', 'net_power')} veces la potencia neta medida, a ${join(read.map((x) => x.feed), 'y')}${order.es}; su capacidad ${throughput.es}, su potencia neta ${power.es}, y ${met.es}.`,
    );
    return unread.length ? both(`${main.en} ${none.en}`, `${main.es} ${none.es}`) : main;
  });
  const moved = feeds.some((f) => f.points.some((p) => p.reading.throughput === 'moves' || p.reading.net_power === 'moves'));
  const cause = moved ? STEP_CAUSE[doc.crushdem] : undefined;
  const all = cause === undefined ? parts : [...parts, cause];
  return both(all.map((x) => x.en).join(' '), all.map((x) => x.es).join(' '));
}

/** What a seed is, and which seeds were read (and which confirmed, when there is a confirmation). */
export function seedsSentence(doc: DemSeedReplicates, num: Num): Text {
  const list = (seeds: readonly number[], and: string) => join(seeds.map((s) => whole(s, num)), and);
  const confirm = doc.confirmation === null ? both('', '') : both(` The confirmation used seeds ${list(doc.confirmation.seeds, 'and')}.`, ` La confirmación usó las semillas ${list(doc.confirmation.seeds, 'y')}.`);
  const first = whole(doc.seeds.read[0], num);
  return both(
    `The seed of a run draws the size and place of every rock fed, the strength of every rock and the fragments of every break; the settings of the point stay the same. The points were read with seeds ${list(doc.seeds.read, 'and')}; seed ${first} is the study’s own run.${confirm.en}`,
    `La semilla de una corrida sortea el tamaño y el lugar de cada roca alimentada, la resistencia de cada roca y los fragmentos de cada rotura; los parámetros del punto no cambian. Los puntos se leyeron con las semillas ${list(doc.seeds.read, 'y')}; la semilla ${first} es la corrida propia del estudio.${confirm.es}`,
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The spread between seeds.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface SpreadRow {
  feed: string;
  points: number;
  runs: number;
  dof: number;
  text: Record<SeedQuantity, Text>;
}

export function spreadRows(doc: DemSeedReplicates, num: Num): SpreadRow[] {
  const f = (v: number) => num(v, { digits: 3 });
  return doc.feeds.map((feed) => {
    const s = feed.spread;
    const cell = (q: SeedQuantity): Text => {
      const x = s[q];
      if (x === null) {
        const n = whole(doc.thresholds.least_runs, num);
        return both(`${DASH} (no point with ${n} runs that entered)`, `${DASH} (ningún punto con ${n} corridas admitidas)`);
      }
      const factor = f(Math.exp(x.sd));
      const low = f(Math.exp(Math.sqrt(x.variance_low)));
      const high = f(Math.exp(Math.sqrt(x.variance_high)));
      return both(`times ${factor} (${low} to ${high})`, `por ${factor} (${low} a ${high})`);
    };
    return { feed: feed.feed_class, points: s.points, runs: s.runs, dof: s.degrees_of_freedom, text: { throughput: cell('throughput'), net_power: cell('net_power'), energy: cell('energy') } };
  });
}

/** The runs of a feed that stopped with their batch passed and waited before they were called stalled, each with what it waited. */
function waitedRuns(feed: Feed): { id: string; seed: number; stroke: number; strokes: number; held: number }[] {
  return feed.points.flatMap((p) => p.runs.flatMap((r) => (r.last_passage != null && r.last_passage.strokes > r.last_passage.stroke ? [{ id: p.id, seed: r.seed, stroke: r.last_passage.stroke, strokes: r.last_passage.strokes, held: r.last_passage.held }] : [])));
}

/** Whether a run or a point keeps its reading of the held-out condition when its drained runs are read to their last passage. */
function heldReadingsKept(doc: DemSeedReplicates): boolean {
  const { throughput_max: q, energy_min: e } = doc.thresholds.held_out;
  const meets = (x: { throughput: number; energy: number }) => x.throughput <= q && x.energy >= e;
  return heldFeeds(doc).every((f) =>
    f.points.every((p) => {
      const entered = p.runs.filter((r) => r.emulator_entry === 'complete' || r.emulator_entry === 'drained').map((r) => ({ meets: r.meets, ratios: r.last_passage?.ratios ?? r.ratios! }));
      const mean = (k: 'throughput' | 'energy') => Math.exp(entered.reduce((a, r) => a + Math.log(r.ratios[k]), 0) / entered.length);
      return entered.every((r) => r.meets === meets(r.ratios)) && (p.meets_on_mean === null || p.meets_on_mean === meets({ throughput: mean('throughput'), energy: mean('energy') }));
    }),
  );
}

/** What the spread owes to runs that only waited at their end: one sentence per feed with the runs, the strokes and the factors read to the
 *  last stroke that passed rock, and one on the held-out condition. None when no run waited or its record was not at hand. */
export function waitedSentence(doc: DemSeedReplicates, num: Num): Text | null {
  const feeds = doc.feeds.flatMap((f) => (f.spread_to_last_passage != null && waitedRuns(f).length > 0 ? [{ feed: f, runs: waitedRuns(f), spread: f.spread_to_last_passage }] : []));
  if (feeds.length === 0) return null;
  const list = (feed: (typeof feeds)[number], lang: 'en' | 'es') =>
    join(
      feed.runs.map((r) =>
        lang === 'en'
          ? `${r.id} with seed ${whole(r.seed, num)} passed its last rock at stroke ${whole(r.stroke, num)} and waited to stroke ${whole(r.strokes, num)}`
          : `${r.id} con la semilla ${whole(r.seed, num)} pasó su última roca en el golpe ${whole(r.stroke, num)} y esperó hasta el golpe ${whole(r.strokes, num)}`,
      ),
      lang === 'en' ? 'and' : 'y',
    );
  const factor = (x: { sd: number } | null) => (x === null ? DASH : num(Math.exp(x.sd), { digits: 3 }));
  const one = (f: (typeof feeds)[number]): Text =>
    both(
      `At ${feedClassText(f.feed.feed_class, num)} mm, ${list(f, 'en')}; without that wait the factors are ${factor(f.spread.throughput)} in throughput, ${factor(f.spread.net_power)} in net power and ${factor(f.spread.energy)} in energy per kilogram.`,
      `A ${feedClassText(f.feed.feed_class, num)} mm, ${list(f, 'es')}; sin esa espera los factores son ${factor(f.spread.throughput)} en flujo, ${factor(f.spread.net_power)} en potencia neta y ${factor(f.spread.energy)} en energía por kilogramo.`,
    );
  const kept = heldReadingsKept(doc);
  const parts = feeds.map(one);
  return both(
    `The table counts the strokes that a stopped run only waited, with rock locked in the chamber. ${parts.map((p) => p.en).join(' ')} ${kept ? 'No reading of the held-out condition changes.' : 'A reading of the held-out condition changes.'}`,
    `La tabla cuenta los golpes en que una corrida detenida solo esperó, con roca trabada en la cámara. ${parts.map((p) => p.es).join(' ')} ${kept ? 'Ninguna lectura de la condición reservada cambia.' : 'Una lectura de la condición reservada cambia.'}`,
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Every point at every seed.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The mean of a point, shown only with at least `least` entered runs. */
const meanOf = (p: HeldPoint, least: number): HeldPoint['mean_ratios'] => (p.entered >= least ? p.mean_ratios : null);

export interface SeedMark {
  seed: number;
  ratio: number;
  entry: HmEntry;
  status: string;
  meets: boolean | null;
}

export interface SeedPlot {
  feed: HmFeed;
  quantity: SeedQuantity;
  points: { id: string; marks: SeedMark[]; mean: number | null }[];
  /** The limit of the held-out condition for the quantity; none for net power. */
  limit: number | null;
  frame: { x: [number, number]; y: [number, number] };
}

const decade = (v: number): number => 10 ** Math.floor(Math.log10(v));
const snapDown = (v: number): number => {
  const m = v / decade(v);
  return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * decade(v);
};
const snapUp = (v: number): number => {
  const m = v / decade(v);
  return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * decade(v);
};
/** The room left between the outermost value and the edge of the log axis, so a mark is not cut by it. */
const ROOM = 1.15;

export function seedPlot(doc: DemSeedReplicates, feed: HmFeed, quantity: SeedQuantity): SeedPlot | null {
  const held = heldFeeds(doc).find((f) => f.feed_class === feed);
  if (!held) return null;
  const limit = quantity === 'throughput' ? doc.thresholds.held_out.throughput_max : quantity === 'energy' ? doc.thresholds.held_out.energy_min : null;
  const points = held.points.map((p) => ({
    id: p.id,
    marks: p.runs.flatMap((r): SeedMark[] => (r.ratios === null ? [] : [{ seed: r.seed, ratio: r.ratios[quantity], entry: r.emulator_entry ?? 'none', status: r.status, meets: r.meets }])),
    mean: meanOf(p, doc.thresholds.least_runs)?.[quantity] ?? null,
  }));
  const values = [...points.flatMap((p) => [...p.marks.map((m) => m.ratio), ...(p.mean === null ? [] : [p.mean])]), ...(limit === null ? [] : [limit])];
  const y: [number, number] = values.length === 0 ? [0.1, 10] : [snapDown(Math.min(...values) / ROOM), snapUp(Math.max(...values) * ROOM)];
  return { feed, quantity, points, limit, frame: { x: [-0.5, points.length - 0.5], y } };
}

const BOUND = both('choked (upper bound of throughput)', 'atascada (cota superior de la capacidad)');

export interface SeedState {
  seed: number;
  entry: HmEntry;
  meets: boolean | null;
  text: Text;
}

export interface SeedCell {
  seeds: SeedState[];
  entered: number;
  /** The mean ratios of the entered runs; null with fewer than the least runs. */
  throughput: number | null;
  energy: number | null;
  meets: boolean | null;
  /** Why there is no mean; null when there is one. */
  why: Text | null;
}

export interface SeedHeldRow {
  id: string;
  /** Null when the document holds no such feed. */
  feeds: Record<HmFeed, SeedCell | null>;
  /** Whether the mean meets at both held-out feeds; null when a feed is absent. */
  atBoth: boolean | null;
}

function stateOf(r: HeldRun): SeedState {
  const entry: HmEntry = r.emulator_entry ?? 'none';
  const status = STATUS_NAME[r.status] ?? both(r.status, r.status);
  const text = r.ratios === null ? both(`${DASH} (${status.en})`, `${DASH} (${status.es})`) : entry === 'choked' ? BOUND : r.meets ? both('meets', 'cumple') : both('does not meet', 'no cumple');
  return { seed: r.seed, entry, meets: entry === 'choked' ? false : r.meets, text };
}

function rowsOf(doc: DemSeedReplicates, feeds: readonly { feed_class: HmFeed; points: HeldPoint[] }[], num: Num): SeedHeldRow[] {
  const least = doc.thresholds.least_runs;
  const cellOf = (feed: HmFeed, id: string): SeedCell | null => {
    const p = feeds.find((f) => f.feed_class === feed)?.points.find((q) => q.id === id);
    if (!p) return null;
    const mean = meanOf(p, least);
    const n = whole(least, num);
    return {
      seeds: p.runs.map(stateOf),
      entered: p.entered,
      throughput: mean?.throughput ?? null,
      energy: mean?.energy ?? null,
      meets: mean === null ? null : p.meets_on_mean,
      why: mean === null ? both(`fewer than ${n} runs entered`, `menos de ${n} corridas admitidas`) : null,
    };
  };
  const ids = [...new Set(feeds.flatMap((f) => f.points.map((p) => p.id)))].sort((a, b) => idNumber(a) - idNumber(b));
  return ids.map((id) => {
    const cells = { '31.5/26.5': cellOf('31.5/26.5', id), '16/13.2': cellOf('16/13.2', id) };
    const atBoth = HM_FEEDS.some((f) => cells[f] === null) ? null : HM_FEEDS.every((f) => cells[f]!.meets === true);
    return { id, feeds: cells, atBoth };
  });
}

export const heldOutRows = (doc: DemSeedReplicates, num: Num): SeedHeldRow[] => rowsOf(doc, heldFeeds(doc), num);

/** The chosen points with their new seeds; empty without a confirmation. */
export const confirmationRows = (doc: DemSeedReplicates, num: Num): SeedHeldRow[] => (doc.confirmation === null ? [] : rowsOf(doc, doc.confirmation.feeds, num));

// ---------------------------------------------------------------------------------------------------------------------------------
// The calibration region read twice.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface SeedRegionRow {
  id: 'as_read' | 'with_spread';
  name: Text;
  text: Text;
  /** The document's own English reason for a region that is not there. */
  quote: string | null;
}

export function regionRows(doc: DemSeedReplicates, num: Num): SeedRegionRow[] {
  const row = (id: SeedRegionRow['id'], name: Text, r: Region | null | undefined): SeedRegionRow => {
    if (r === undefined) return { id, name, text: NOT_EVALUATED, quote: null };
    if (r === null) return { id, name, text: both(`${DASH} (the calibration feed has no spread)`, `${DASH} (la alimentación de calibración no tiene dispersión)`), quote: null };
    if (r.non_implausible === null || r.candidates === null) return { id, name, text: both(DASH, DASH), quote: r.reason };
    return {
      id,
      name,
      text: both(
        `${whole(r.non_implausible, num)} of ${whole(r.candidates, num)} candidates not implausible, ${whole(r.in_box, num)} of them in the box`,
        `${whole(r.non_implausible, num)} de ${whole(r.candidates, num)} candidatas no implausibles, ${whole(r.in_box, num)} de ellas en la caja`,
      ),
      quote: r.reason,
    };
  };
  return [
    row('as_read', both('as the study read it', 'como la leyó el estudio'), doc.region?.as_read),
    row('with_spread', both('with the spread between seeds', 'con la dispersión entre semillas'), doc.region === null ? undefined : doc.region.with_spread),
  ];
}

/** The feeds with runs in the document, as text. */
export const feedsPresent = (doc: DemSeedReplicates, num: Num, lang: 'en' | 'es'): string => join(doc.feeds.map((f) => `${feedClassText(f.feed_class, num)} mm`), lang === 'es' ? 'y' : 'and');

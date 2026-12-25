// The model of the section on the chamber the paper draws (catalog row dem-drawn-chamber; requirement DM-082): pure functions over the document
// `dem/drawn-chamber.json`, never over a number typed here. Which runs count, their figures, the means and the results are the document's own; what is
// made here is the words, the marks of the charts and the rows of the tables.
import type { DemDrawnChamber, Text } from '../lib/contract.types';
import { feedClassText, type Num } from './demModel';
import type { EnergyPartId } from './demEnergyModel';

export type DcFeed = DemDrawnChamber['measured'][number]['feed_class'];
export type DcRun = DemDrawnChamber['runs'][number];
export type DcFitted = DemDrawnChamber['fitted'][number];
type FittedFeed = DcFitted['feeds'][number];
export type DcQuantity = 'throughput' | 'net_power';
export type DcKind = 'flat' | 'paper' | 'middle' | 'coarse';

const bi = (en: string, es: string = en): Text => ({ en, es });
const whole = (v: number, num: Num): string => num(v, { decimals: 0 });
const join = (list: readonly string[], and: string): string => (list.length < 2 ? (list[0] ?? '') : `${list.slice(0, -1).join(', ')} ${and} ${list[list.length - 1]}`);
const mm = (f: DcFeed, num: Num): string => `${feedClassText(f, num)} mm`;

/** The two fitted frictions the section reads: the one fitted on the middle feed, and the one fitted on the coarse feed in its last runs, made after a
 * correction of the package. The runs of that friction before the correction stay in the table of every run. */
export const SHOWN_FITS: ReadonlyArray<{ set: DcFitted['set']; on: DcFeed; kind: DcKind }> = [
  { set: 'friction_from_middle_feed', on: '31.5/26.5', kind: 'middle' },
  { set: 'corrected', on: '63/52', kind: 'coarse' },
];

export const shownFits = (doc: DemDrawnChamber): { fit: DcFitted; on: DcFeed; kind: DcKind }[] =>
  SHOWN_FITS.flatMap(({ set, on, kind }) => {
    const fit = doc.fitted.find((s) => s.set === set);
    return fit ? [{ fit, on, kind }] : [];
  });

// ---------------------------------------------------------------------------------------------------------------------------------
// The chamber.
// ---------------------------------------------------------------------------------------------------------------------------------

/** What the drawing says and what the product's cases assume, with where a rock of each feed is held. */
export function chamberSentence(doc: DemDrawnChamber, num: Num): Text {
  const c = doc.chamber;
  const deg = (v: number) => num(v, { digits: 3 });
  const theirs = num(doc.runs.find((r) => r.set === 'paper_friction')!.friction, { decimals: 2 });
  const at = (and: string, form: (d: string, a: string, f: string) => string) => join(c.resting.map((r) => form(num(r.diameter_mm, { digits: 3 }), deg(r.angle_deg), num(r.holding_friction, { decimals: 2 }))), and);
  return bi(
    `The paper prints no angle, but it draws the machine in section: the plates stand ${deg(c.open_deg)} degrees apart with the jaw open and ${deg(c.closed_deg)} with it closed, and the swing plate ends in an arc. The nine cases of this page assume two flat plates ${deg(c.flat_deg)} degrees apart. The wider the angle, the more friction it takes to hold a rock instead of squeezing it upwards. Coming down between the open plates, ${at('and', (d, a, f) => `a rock of ${d} mm first touches both where they stand ${a} degrees apart and needs a friction of ${f}`)}. The paper’s own simulation uses ${theirs}.`,
    `El artículo no imprime un ángulo, pero dibuja la máquina en corte: las placas están a ${deg(c.open_deg)} grados con la mandíbula abierta y a ${deg(c.closed_deg)} con ella cerrada, y la placa móvil termina en un arco. Los nueve casos de esta página suponen dos placas planas a ${deg(c.flat_deg)} grados. Mientras más ancho el ángulo, más roce se necesita para retener una roca en vez de expulsarla hacia arriba. Al bajar entre las placas abiertas, ${at('y', (d, a, f) => `una roca de ${d} mm toca ambas donde están a ${a} grados y necesita un roce de ${f}`)}. La simulación del propio artículo usa ${theirs}.`,
  );
}

export interface SectionPlot {
  /** The view box, in millimetres, with the height already turned downwards. */
  box: { x: number; y: number; w: number; h: number };
  fixed: string;
  open: string;
  closed: string;
  rocks: { feed: DcFeed; x: number; y: number; r: number; label: string | null }[];
}

/** One chamber in section as SVG paths on the scale both share; the rocks only in the drawn one, where the document says where they rest. */
export function sectionPlot(doc: DemDrawnChamber, which: 'flat' | 'drawn', num: Num): SectionPlot {
  const lines = doc.chamber.outlines_mm;
  const every = [lines.flat, lines.drawn].flatMap((s) => [...s.fixed, ...s.swing_open, ...s.swing_closed]);
  const [x0, x1] = [Math.min(...every.map((p) => p[0])) - 6, Math.max(...every.map((p) => p[0])) + 6];
  const [z0, z1] = [Math.min(...every.map((p) => p[1])) - 6, Math.max(...every.map((p) => p[1])) + 6];
  const path = (points: ReadonlyArray<readonly [number, number]>) => points.map(([x, z], i) => `${i === 0 ? 'M' : 'L'}${x} ${-z}`).join('');
  const s = lines[which];
  return {
    box: { x: x0, y: -z1, w: x1 - x0, h: z1 - z0 },
    fixed: path(s.fixed),
    open: path(s.swing_open),
    closed: path(s.swing_closed),
    rocks: which === 'flat' ? [] : doc.chamber.resting.map((r) => ({ feed: r.feed_class, x: r.x_mm, y: -r.z_mm, r: r.diameter_mm / 2, label: r.diameter_mm > 20 ? num(r.diameter_mm, { digits: 3 }) : null })),
  };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The results.
// ---------------------------------------------------------------------------------------------------------------------------------

/** What a feed says at a fitted friction: its place against the box, or why it has no mean. */
export function feedReading(f: FittedFeed, doc: DemDrawnChamber, num: Num): Text {
  if (f.runs === 0) return bi('not run yet', 'aún sin corridas');
  if (f.ratios === null) return bi(f.runs === 1 ? 'its only run stopped with rock in the chamber' : `all ${whole(f.runs, num)} runs stopped with rock in the chamber`, f.runs === 1 ? 'su única corrida se detuvo con roca en la cámara' : `las ${whole(f.runs, num)} corridas se detuvieron con roca en la cámara`);
  if (f.inside) return bi('inside', 'dentro');
  const out = (['throughput', 'net_power'] as const).flatMap((q) => {
    const [low, high] = doc.rules.box[q];
    const v = f.ratios![q];
    if (v >= low && v <= high) return [];
    const name = q === 'throughput' ? bi('throughput', 'la capacidad') : bi('net power', 'la potencia neta');
    return [bi(`the ${name.en} ${v < low ? 'falls short' : 'is too high'}`, `${name.es} ${v < low ? 'queda corta' : 'es demasiado alta'}`)];
  });
  return bi(`outside: ${join(out.map((t) => t.en), 'and')}`, `fuera: ${join(out.map((t) => t.es), 'y')}`);
}

/** The result in one sentence: whether one friction brings the three feeds inside the box, and what each fitted one does. */
export function drawnHeadline(doc: DemDrawnChamber, num: Num): Text {
  const fits = shownFits(doc);
  const passed = fits.filter((x) => x.fit.result === 'inside');
  const part = ({ fit, on }: { fit: DcFitted; on: DcFeed }, lang: 'en' | 'es') => {
    const said = join(fit.feeds.map((f) => `${mm(f.feed_class, num)} ${feedReading(f, doc, num)[lang]}`), lang === 'en' ? 'and' : 'y');
    const mu = num(fit.friction, { decimals: 2 });
    return lang === 'en' ? `Fitted on the ${mm(on, num)} feed (${mu}): ${said}.` : `Ajustado en la alimentación de ${mm(on, num)} (${mu}): ${said}.`;
  };
  const pending = fits.some((x) => x.fit.result === 'pending');
  const lead =
    passed.length > 0
      ? bi(`In the drawn chamber a friction of ${num(passed[0].fit.friction, { decimals: 2 })} between rock and plate brings the throughput and the net power of the three feeds inside the acceptance box.`, `En la cámara dibujada, un roce de ${num(passed[0].fit.friction, { decimals: 2 })} entre roca y placa lleva la capacidad y la potencia neta de las tres alimentaciones dentro de la caja de aceptación.`)
      : pending
        ? bi('The runs in the drawn chamber are not complete, so no friction has a result for the three feeds yet.', 'Las corridas en la cámara dibujada no están completas, así que ningún roce tiene aún un resultado para las tres alimentaciones.')
        : bi('In the drawn chamber no single friction between rock and plate brings the throughput and the net power of the three feeds inside the acceptance box.', 'En la cámara dibujada, ningún roce único entre roca y placa lleva la capacidad y la potencia neta de las tres alimentaciones dentro de la caja de aceptación.');
  return bi([lead.en, ...fits.map((x) => part(x, 'en'))].join(' '), [lead.es, ...fits.map((x) => part(x, 'es'))].join(' '));
}

/** What the box is, how many runs there are and which count. */
export function rulesSentence(doc: DemDrawnChamber, num: Num): Text {
  const { box, seeds, drained_share, locked_share, waiting_share } = doc.rules;
  const r = (v: number) => num(v, { digits: 3 });
  const counted = doc.runs.filter((x) => x.entry !== null).length;
  const pct = (v: number) => num(100 * v, { digits: 2 });
  return bi(
    `The box asks for a throughput of ${r(box.throughput[0])} to ${r(box.throughput[1])} and a net power of ${r(box.net_power[0])} to ${r(box.net_power[1])} times the measured one. A fitted friction runs each feed with ${whole(seeds, num)} seeds, and the mean is geometric. ${whole(counted, num)} of the ${whole(doc.runs.length, num)} runs count: those that passed their whole batch, those that stopped after at least ${pct(drained_share)} percent of it had passed and, in the sets fitted on the coarse feed, those that stopped with at most ${pct(locked_share)} percent of it held and ${pct(waiting_share)} percent outside. A run that stopped is read to its last passage.`,
    `La caja pide una capacidad de ${r(box.throughput[0])} a ${r(box.throughput[1])} y una potencia neta de ${r(box.net_power[0])} a ${r(box.net_power[1])} veces la medida. Un roce ajustado corre cada alimentación con ${whole(seeds, num)} semillas, y el promedio es geométrico. Cuentan ${whole(counted, num)} de las ${whole(doc.runs.length, num)} corridas: las que pasaron todo su lote, las que se detuvieron después de pasar al menos ${pct(drained_share)} por ciento de él y, en los conjuntos ajustados en la alimentación gruesa, las que se detuvieron con a lo más ${pct(locked_share)} por ciento retenido y ${pct(waiting_share)} por ciento afuera. Una corrida que se detuvo se lee hasta su último paso de roca.`,
  );
}

export interface DcMark {
  feed: DcFeed;
  kind: DcKind;
  seed: number;
  ratio: number;
  run: DcRun;
}

export const KINDS: ReadonlyArray<{ id: DcKind; color: string }> = [
  { id: 'flat', color: '--color-fg-subtle' },
  { id: 'paper', color: '--color-magenta' },
  { id: 'middle', color: '--color-accent' },
  { id: 'coarse', color: '--color-accent-2' },
];

/** The name of a kind of run with the friction the document gives it. */
export function kindName(kind: DcKind, doc: DemDrawnChamber, num: Num): Text {
  const mu = (v: number | undefined) => (v === undefined ? '' : num(v, { digits: 2 }));
  if (kind === 'flat') return bi('the paper’s own model, two flat plates', 'el modelo del propio artículo, dos placas planas');
  const friction = kind === 'paper' ? doc.runs.find((r) => r.set === 'paper_friction')?.friction : shownFits(doc).find((x) => x.kind === kind)?.fit.friction;
  return bi(`drawn chamber, friction ${mu(friction)}`, `cámara dibujada, roce ${mu(friction)}`);
}

/** The runs that count and are drawn, by kind: the paper's model with the contact its table states, the paper's friction on the grooved plates, and the two fits. */
export function drawnMarks(doc: DemDrawnChamber, q: DcQuantity): DcMark[] {
  const kindOf = (r: DcRun): DcKind | null => {
    if (r.set === 'published_model') return r.case === 'published_replacement' && r.throw_mm > 9 ? 'flat' : null;
    if (r.set === 'paper_friction') return r.plates === 'grooved' ? 'paper' : null;
    const fit = shownFits(doc).find((x) => x.fit.set === r.set && Math.abs(x.fit.friction - r.friction) < 1e-9);
    return fit && r.breakage === 'energy' ? fit.kind : null;
  };
  const order = KINDS.map((k) => k.id);
  return doc.runs
    .flatMap((run): DcMark[] => {
      const kind = kindOf(run);
      return kind === null || run.ratios === null ? [] : [{ feed: run.feed_class, kind, seed: run.seed, ratio: run.ratios[q], run }];
    })
    .sort((a, b) => feedsOf(doc).indexOf(a.feed) - feedsOf(doc).indexOf(b.feed) || order.indexOf(a.kind) - order.indexOf(b.kind) || a.seed - b.seed);
}

export const feedsOf = (doc: DemDrawnChamber): DcFeed[] => doc.measured.map((m) => m.feed_class);

export interface DcPlot {
  quantity: DcQuantity;
  marks: (DcMark & { x: number })[];
  box: readonly [number, number];
  frame: { x: [number, number]; y: [number, number] };
}

/** One chart: a place per feed, a lane per kind inside it, the seeds of a lane side by side; the ratio on a logarithmic axis that holds the box and every mark. */
export function drawnPlot(doc: DemDrawnChamber, q: DcQuantity): DcPlot {
  const marks = drawnMarks(doc, q);
  const lane = 0.2;
  const placed = marks.map((m) => {
    const same = marks.filter((o) => o.feed === m.feed && o.kind === m.kind);
    const k = KINDS.findIndex((x) => x.id === m.kind);
    return { ...m, x: feedsOf(doc).indexOf(m.feed) + lane * (k - (KINDS.length - 1) / 2) + 0.05 * (same.indexOf(m) - (same.length - 1) / 2) };
  });
  const box = doc.rules.box[q];
  const values = [...marks.map((m) => m.ratio), ...box, 1];
  const [low, high] = [Math.min(...values) / 1.15, Math.max(...values) * 1.15];
  const steps = [0.1, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 10];
  return { quantity: q, marks: placed, box, frame: { x: [-0.5, feedsOf(doc).length - 0.5], y: [[...steps].reverse().find((s) => s <= low) ?? low, steps.find((s) => s >= high) ?? high] } };
}

export interface FitRow {
  kind: DcKind;
  friction: number;
  on: DcFeed;
  feed: DcFeed;
  first: boolean;
  counted: number;
  runs: number;
  ratios: FittedFeed['ratios'];
  p80: number | null;
  measuredP80: number;
  gap: number | null;
  inside: boolean | null;
  reading: Text;
}

export const fitRows = (doc: DemDrawnChamber, num: Num): FitRow[] =>
  shownFits(doc).flatMap(({ fit, on, kind }) =>
    fit.feeds.map((f, i) => ({ kind, friction: fit.friction, on, feed: f.feed_class, first: i === 0, counted: f.counted, runs: f.runs, ratios: f.ratios, p80: f.p80_mm, measuredP80: doc.measured.find((m) => m.feed_class === f.feed_class)!.p80_mm, gap: f.largest_gap_points, inside: f.inside, reading: feedReading(f, doc, num) })),
  );

// ---------------------------------------------------------------------------------------------------------------------------------
// The energy.
// ---------------------------------------------------------------------------------------------------------------------------------

export const OUR_LAW = 'breakage forces of the paper';
export const IMPACT_LAW = 'impact tests of a gneiss';
/** The size the least energy is read at: under the closed opening of the paper, 7.5 mm. */
const PRODUCT_MM = 7.5;

export interface DcEnergyRow {
  feed: DcFeed;
  measured: number;
  /** The mean account of the corrected runs that count; null when none does. */
  net: number | null;
  runs: number;
  parts: { id: EnergyPartId; jPerKg: number }[] | null;
  least: number;
  leastImpact: number;
}

/** Per feed, in joules per kilogram: the measured net energy, the simulated one with its parts, and the least that two breakage laws ask for. */
export function drawnEnergy(doc: DemDrawnChamber): DcEnergyRow[] {
  const least = (law: string, feed: DcFeed) => doc.least_energy.rows.find((r) => r.law === law && r.feed_class === feed && Math.abs(r.down_to_mm - PRODUCT_MM) < 1e-6)!.j_kg;
  return doc.measured.map((m) => {
    const a = doc.account.find((x) => x.feed_class === m.feed_class);
    return {
      feed: m.feed_class,
      measured: m.energy_j_kg,
      net: a?.net ?? null,
      runs: a?.runs ?? 0,
      parts: a ? [{ id: 'breaks', jPerKg: a.breaks }, { id: 'friction', jPerKg: a.sliding }, { id: 'damping', jPerKg: a.damping }, { id: 'rolling', jPerKg: a.rolling }] : null,
      least: least(OUR_LAW, m.feed_class),
      leastImpact: least(IMPACT_LAW, m.feed_class),
    };
  });
}

/** The reading of the energies: how much the measured one changes between feeds, how much the simulated one and its breaks do, and where that comes from. */
export function energyVerdict(doc: DemDrawnChamber, num: Num): Text {
  const rows = drawnEnergy(doc);
  const [first, last] = [rows[0], rows[rows.length - 1]];
  const j = (v: number) => num(v, { digits: 3 });
  const times = (v: number) => num(v, { digits: 2 });
  const known = rows.filter((r) => r.net !== null);
  const range = (v: number[]) => [Math.min(...v), Math.max(...v)] as const;
  const [n0, n1] = known.length > 0 ? range(known.map((r) => r.net!)) : [0, 0];
  const [b0, b1] = known.length > 0 ? range(known.map((r) => r.parts![0].jPerKg)) : [0, 0];
  const simulated =
    known.length === 0
      ? bi('No run of the drawn chamber that counts has its account yet.', 'Ninguna corrida de la cámara dibujada que cuente tiene aún su contabilidad.')
      : known.length === 1
        ? bi(`The simulated machine spends ${j(n0)} J/kg at ${mm(known[0].feed, num)}, ${j(b0)} of them on breaks.`, `La máquina simulada gasta ${j(n0)} J/kg en ${mm(known[0].feed, num)}, ${j(b0)} de ellos en quiebres.`)
        : bi(`The simulated machine spends ${j(n0)} to ${j(n1)} J/kg at ${whole(known.length, num)} feeds, ${j(b0)} to ${j(b1)} of them on breaks, whatever the size of the rock.`, `La máquina simulada gasta de ${j(n0)} a ${j(n1)} J/kg en ${whole(known.length, num)} alimentaciones, de ${j(b0)} a ${j(b1)} de ellos en quiebres, sea cual sea el tamaño de la roca.`);
  return bi(
    `The measured machine spends ${j(first.measured)} J per kilogram on the coarse feed and ${j(last.measured)} on the fine one, ${times(first.measured / last.measured)} times less. ${simulated.en} That comes from the ore and not from the chamber: with no machine at all, breaking each rock with just the energy it needs down to ${num(PRODUCT_MM, { digits: 2 })} mm, this breakage law asks for at least ${j(first.least)} J/kg from the coarse feed and ${j(last.least)} from the fine one. A law measured by impact on a gneiss asks for ${j(first.leastImpact)} and ${j(last.leastImpact)}.`,
    `La máquina medida gasta ${j(first.measured)} J por kilogramo en la alimentación gruesa y ${j(last.measured)} en la fina, ${times(first.measured / last.measured)} veces menos. ${simulated.es} Eso viene de la roca y no de la cámara: sin máquina alguna, quebrando cada roca con la energía justa que necesita hasta ${num(PRODUCT_MM, { digits: 2 })} mm, esta ley de quiebre pide al menos ${j(first.least)} J/kg a la alimentación gruesa y ${j(last.least)} a la fina. Una ley medida por impacto en un gneis pide ${j(first.leastImpact)} y ${j(last.leastImpact)}.`,
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Every run.
// ---------------------------------------------------------------------------------------------------------------------------------

export const SET_NAME: Record<DcRun['set'], Text> = {
  published_model: bi('The paper’s own model', 'El modelo del propio artículo'),
  paper_friction: bi('The paper’s friction', 'El roce del artículo'),
  friction_from_middle_feed: bi('Fitted on the middle feed', 'Ajustado en la alimentación media'),
  friction_from_coarse_feed: bi('Fitted on the coarse feed', 'Ajustado en la alimentación gruesa'),
  corrected: bi('The same, after a correction', 'El mismo, tras una corrección'),
};

/** How a run ended and whether it counts. */
export function runEnd(r: DcRun, num: Num): Text {
  if (r.entry === 'complete') return bi('complete', 'completa');
  const held = bi(`${whole(r.held, num)} held`, `${whole(r.held, num)} retenidas`);
  if (r.entry !== null) return bi(`stopped, ${held.en}, counts`, `detenida, ${held.es}, cuenta`);
  if (r.status === 'overlap_error') return bi('stopped at the overlap limit', 'detenida en el límite de traslape');
  return bi(`stopped, ${held.en}, ${num(r.waiting_kg, { digits: 2 })} kg outside`, `detenida, ${held.es}, ${num(r.waiting_kg, { digits: 2 })} kg afuera`);
}

/** The breakage and the plates of a run, for the table of every run. */
export function runModel(r: DcRun, num: Num): Text {
  const law = r.breakage === 'energy' ? bi('energy of the ore', 'energía de la roca') : bi('the paper’s fragments', 'los fragmentos del artículo');
  const plate = { grooved: bi('grooved', 'con surcos'), smooth: bi('smooth', 'lisas'), flat: bi('two flat plates', 'dos placas planas') }[r.plates];
  const thrown = Math.abs(r.throw_mm - 10) < 1e-6 ? bi('') : bi(`, throw ${num(r.throw_mm, { digits: 2 })} mm`, `, carrera de ${num(r.throw_mm, { digits: 2 })} mm`);
  return bi(`${law.en}; ${plate.en}${thrown.en}`, `${law.es}; ${plate.es}${thrown.es}`);
}

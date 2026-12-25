// Where the energy of the laboratory jaw's runs went (catalog row dem-run, `energy` of every run; requirements DM-077 and DM-078): the parts of the bar of
// each case, the rows of the table beside it, the scale and the sentence of the selected feed. Every number is the document's, divided by the mass the run
// passed; nothing is estimated here. The account covers the whole run, the filling and the emptying of the chamber included, so its joules per kilogram are
// not those of the steady window that the verdicts read.
import type { DemRun, Text } from '../lib/contract.types';
import { feedClassText, isComplete, plain, ruleStops, secondCaseName, stopClause, thirdCaseName, type DemPoint, type Num } from './demModel';

export type EnergyPartId = 'breaks' | 'friction' | 'damping' | 'rolling' | 'rest';
export type EnergyCaseId = 'simulation' | 'second_case' | 'third_case';
type Account = DemPoint['simulation']['energy'];
type Block = DemPoint['simulation'] | DemPoint['second_case'];

const bi = (en: string, es: string = en): Text => ({ en, es });
export const ENERGY_CASES: readonly EnergyCaseId[] = ['simulation', 'second_case', 'third_case'];
/** The parts of a bar, in the order they are drawn; the color of a part is its own token in every bar and in both themes (workbench.css). */
export const ENERGY_PARTS: ReadonlyArray<{ id: EnergyPartId; name: Text; color: string }> = [
  { id: 'breaks', name: bi('breaking', 'quiebre'), color: '--cdem-energy-breaks' },
  { id: 'friction', name: bi('friction', 'roce'), color: '--cdem-energy-friction' },
  { id: 'damping', name: bi('damping of the contacts', 'amortiguamiento de los contactos'), color: '--cdem-energy-damping' },
  { id: 'rolling', name: bi('rolling resistance', 'resistencia a la rodadura'), color: '--cdem-energy-rolling' },
  { id: 'rest', name: bi('left and held', 'salió y retenida'), color: '--color-fg-faint' },
];

const partOf = (e: Account, id: EnergyPartId): number => {
  switch (id) {
    case 'breaks':
      return e.breaks_j;
    case 'friction':
      return e.sliding_rock_j + e.sliding_plates_j;
    case 'damping':
      return e.damping_rock_j + e.damping_plates_j;
    case 'rolling':
      return e.rolling_rock_j + e.rolling_plates_j;
    case 'rest':
      return e.discharge_j + e.held_j + e.time_step_j;
  }
};

export interface EnergyBar {
  id: EnergyCaseId;
  name: Text;
  /** The run ended before its batch passed: its energy is that of the strokes it made, over the mass passed until then. */
  stopped: { stroke: number } | null;
  /** Null when the run passed no rock: there is no kilogram to divide by. */
  parts: ReadonlyArray<{ id: EnergyPartId; jPerKg: number; share: number }> | null;
  /** The sum of the parts [J/kg]: what came into the rock from the plates, gravity and the feed. */
  total: number | null;
  /** What the plates gave less what they got back [J/kg]: the part of the total that the net power measures. */
  plates: number | null;
}

/** The three bars of a point: the product's case and the two calibrations. */
export function energyBars(run: DemRun, point: DemPoint, num: Num = plain): EnergyBar[] {
  const stops = ruleStops(point);
  const names: Record<EnergyCaseId, Text> = { simulation: bi('Product’s case', 'Caso del producto'), second_case: secondCaseName(run, true, num), third_case: thirdCaseName(true) };
  const stop = { simulation: stops.product, second_case: stops.calibration, third_case: stops.third };
  return ENERGY_CASES.map((id) => {
    const b: Block = point[id];
    const kg = b.mass_passed_kg;
    if (!(kg > 0)) return { id, name: names[id], stopped: stop[id], parts: null, total: null, plates: null };
    const parts = ENERGY_PARTS.map((p) => ({ id: p.id, jPerKg: partOf(b.energy, p.id) / kg }));
    const total = parts.reduce((s, p) => s + p.jPerKg, 0);
    return { id, name: names[id], stopped: stop[id], parts: parts.map((p) => ({ ...p, share: p.jPerKg / total })), total, plates: (b.energy.given_j + b.energy.returned_j) / kg };
  });
}

/** The scale of the bars: from zero to the first whole step past the largest of the bars and the measurement, with at most six steps of 1, 2 or 5 times a power of ten. */
export function energyScale(bars: EnergyBar[], measured: number): { max: number; ticks: number[] } {
  const top = Math.max(measured, ...bars.map((b) => b.total ?? 0));
  const power = 10 ** Math.floor(Math.log10(top / 6));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => top / s <= 6)!;
  const n = Math.ceil(top / step - 1e-9);
  return { max: n * step, ticks: Array.from({ length: n + 1 }, (_, i) => i * step) };
}

export interface EnergyRow {
  id: string;
  name: Text;
  /** The part whose color the row carries; null for a sum or a detail of the part above it. */
  part: EnergyPartId | null;
  detail: boolean;
  /** One value per case [J/kg], null where the run passed no rock. */
  values: ReadonlyArray<number | null>;
  /** The share of the case's total, for the parts only. */
  shares: ReadonlyArray<number | null> | null;
}

/** The table of a point: each part with what it is made of, the total and what the plates gave, in joules per kilogram passed. */
export function energyRows(run: DemRun, point: DemPoint, num: Num = plain): EnergyRow[] {
  const bars = energyBars(run, point, num);
  const per = (read: (e: Account) => number) => ENERGY_CASES.map((id) => (point[id].mass_passed_kg > 0 ? read(point[id].energy) / point[id].mass_passed_kg : null));
  const part = (id: EnergyPartId): EnergyRow => ({
    id,
    name: ENERGY_PARTS.find((p) => p.id === id)!.name,
    part: id,
    detail: false,
    values: bars.map((b) => b.parts?.find((p) => p.id === id)!.jPerKg ?? null),
    shares: bars.map((b) => b.parts?.find((p) => p.id === id)!.share ?? null),
  });
  const detail = (id: string, name: Text, read: (e: Account) => number): EnergyRow => ({ id, name, part: null, detail: true, values: per(read), shares: null });
  const onPlates = bi('on the plates and cheeks', 'en las placas y las laterales');
  const between = bi('between rocks', 'entre rocas');
  return [
    part('breaks'),
    part('friction'),
    detail('sliding_rock', between, (e) => e.sliding_rock_j),
    detail('sliding_plates', onPlates, (e) => e.sliding_plates_j),
    part('damping'),
    detail('damping_rock', between, (e) => e.damping_rock_j),
    detail('damping_plates', onPlates, (e) => e.damping_plates_j),
    part('rolling'),
    detail('rolling_rock', between, (e) => e.rolling_rock_j),
    detail('rolling_plates', onPlates, (e) => e.rolling_plates_j),
    part('rest'),
    { id: 'total', name: bi('All of it', 'Toda'), part: null, detail: false, values: bars.map((b) => b.total), shares: null },
    { id: 'plates', name: bi('Of it, given by the plates less what they got back', 'De ella, dada por las placas menos la que recuperaron'), part: null, detail: false, values: bars.map((b) => b.plates), shares: null },
  ];
}

export interface EnergySizeRow {
  fromMm: number;
  toMm: number;
  /** Per case: what the breaks of the class released [J/kg passed] and the rocks that broke; null where the run passed no rock or broke none of the class. */
  cells: ReadonlyArray<{ jPerKg: number; events: number } | null>;
}

/** The breaks by the size of the rock that broke, the coarsest class first; a class no case broke is not listed. */
export function energySizeRows(point: DemPoint): EnergySizeRow[] {
  const classes = new Map<string, { fromMm: number; toMm: number }>();
  for (const id of ENERGY_CASES) for (const c of point[id].energy.breaks_by_size) classes.set(c.from_mm.toFixed(3), { fromMm: c.from_mm, toMm: c.to_mm });
  return [...classes.values()]
    .sort((a, b) => b.fromMm - a.fromMm)
    .map((k) => ({
      ...k,
      cells: ENERGY_CASES.map((id) => {
        const c = point[id].energy.breaks_by_size.find((x) => x.from_mm.toFixed(3) === k.fromMm.toFixed(3));
        return c && point[id].mass_passed_kg > 0 ? { jPerKg: c.released_j / point[id].mass_passed_kg, events: c.events } : null;
      }),
    }));
}

/** The reading of the product's case at a point, in words: what a kilogram took, how it stands to the measured one and where most of it went. */
export function energySentence(run: DemRun, point: DemPoint, num: Num = plain): Text {
  const bar = energyBars(run, point, num)[0];
  const feed = feedClassText(point.feed_class, num);
  const measured = num(point.measured.specific_energy_j_kg, { digits: 3 });
  if (bar.parts === null || bar.total === null || bar.plates === null)
    return bi(`At ${feed} mm the product’s case passed no rock, so its energy has no kilogram to be divided by. The measured machine took ${measured} J/kg.`, `Con ${feed} mm el caso del producto no pasó roca, así que su energía no tiene kilogramo por el cual dividirse. La máquina medida tomó ${measured} J/kg.`);
  const ratio = num(bar.plates / point.measured.specific_energy_j_kg, { digits: 2 });
  const pct = (id: EnergyPartId) => num(bar.parts!.find((p) => p.id === id)!.share * 100, { digits: 2 });
  const stop = isComplete(point.simulation) || bar.stopped === null ? bi('') : bi(`, ${stopClause(bar.stopped).en}`, `, ${stopClause(bar.stopped).es}`);
  const plates = num(bar.plates, { digits: 3 });
  return bi(
    `At ${feed} mm the plates of the product’s case gave ${plates} J per kilogram passed${stop.en}, ${ratio} times the ${measured} J/kg measured. Of all the energy that entered the rock, ${pct('breaks')} percent went into breaking it, ${pct('friction')} into friction, ${pct('rolling')} into the rolling resistance and ${pct('damping')} into the damping of the contacts.`,
    `Con ${feed} mm las placas del caso del producto dieron ${plates} J por kilogramo pasado${stop.es}, ${ratio} veces los ${measured} J/kg medidos. De toda la energía que entró a la roca, ${pct('breaks')} por ciento se fue en quebrarla, ${pct('friction')} en roce, ${pct('rolling')} en la resistencia a la rodadura y ${pct('damping')} en el amortiguamiento de los contactos.`,
  );
}

/** What a reading of one part of one bar says, for the slot under the bars and for a screen reader. */
export function energyReading(bar: EnergyBar, id: EnergyPartId, num: Num = plain): Text {
  const p = bar.parts?.find((x) => x.id === id);
  const name = ENERGY_PARTS.find((x) => x.id === id)!.name;
  if (!p) return bi(`${bar.name.en}: no rock passed`, `${bar.name.es}: no pasó roca`);
  const v = num(p.jPerKg, { digits: 3 });
  const s = num(p.share * 100, { digits: 2 });
  return bi(`${bar.name.en}, ${name.en}: ${v} J/kg, ${s} percent of its energy`, `${bar.name.es}, ${name.es}: ${v} J/kg, ${s} por ciento de su energía`);
}

/** What the account is and is not, under the bars. */
export const ENERGY_NOTE: Text = bi(
  'Joules per kilogram passed, over the whole run: the filling and the emptying of the chamber count, so these are not the numbers of the steady window that the verdicts read. The account says where the model spends the energy, not where the rock does: a contact of the model gives its elastic work back when it unloads, and a rock keeps part of it.',
  'Joules por kilogramo pasado, en toda la corrida: cuentan el llenado y el vaciado de la cámara, así que no son los números de la ventana estable que leen los veredictos. El balance dice dónde gasta la energía el modelo, no dónde la gasta la roca: un contacto del modelo devuelve su trabajo elástico al descargarse y una roca conserva una parte.',
);

// The model of the particle-simulation view (catalog row dem-run; requirements DM-012 to DM-015): pure functions over the document
// `data/derived/dem/jaw-lab.json`, never over a number typed here. The view reads the document through them: the decoding of a
// point's replay, the stroke cursor and its frame, the three callouts of a point, the series of a quantity over the three points for
// the measurement, the particle simulation and the population balance, the sentence that says which side is nearer the measurement,
// the verdict rows with their basis, the words of a run's status and the colour class of a sphere. A null value is never turned into
// a number: a side that states no value carries the reason, and the view draws no mark for it. A verdict that is not `met` is never
// worded as agreement here, so no view can show it as one.
import type { DemRun, Text } from '../lib/contract.types';

export type Lang = 'en' | 'es';
export type Num = (v: number, o?: { digits?: number; decimals?: number }) => string;

export type DemPoint = DemRun['points'][number];
export type DemSimulation = DemPoint['simulation'];
export type DemReplay = NonNullable<DemSimulation['replay']>;
export type DemAttempt = DemSimulation['attempts'][number];
/** A verdict cell of any group: the third case's throughput cell adds the verdicts `imposed` and `held_back` and the bases `feed_rate_imposed` and `feed_rate_held_back`. */
export type DemVerdictCell = DemPoint['verdicts']['simulation_vs_measured']['throughput'] | DemPoint['verdicts']['third_case_vs_measured']['throughput'];
export type DemBasis = NonNullable<DemVerdictCell['basis']>;
/** The run of the second case at a point: the simulation block without a replay. */
export type DemSecondRun = DemPoint['second_case'];
/** The run of the third case at a point: the product's case with the batch released at the measured throughput. */
export type DemThirdRun = DemPoint['third_case'];
/** What the two runs of a point share: the run without its replay (the calibration has none). */
export type DemRunBlock = Omit<DemSimulation, 'replay'>;

export const QUANTITIES = ['throughput', 'net_power', 'reduction_ratio'] as const;
export type Quantity = (typeof QUANTITIES)[number];
export const PAIRS = ['simulation_vs_measured', 'population_balance_vs_measured', 'population_balance_vs_simulation'] as const;
export type PairKey = (typeof PAIRS)[number];
export const SIDES = ['measurement', 'simulation', 'population_balance'] as const;
export type Side = (typeof SIDES)[number];
/** The quantities of the comparison charts: the product P80 stands for the reduction ratio, whose band the document states (F80 over P80). */
export const CHART_QUANTITIES = ['throughput', 'net_power', 'p80'] as const;
export type ChartQuantity = (typeof CHART_QUANTITIES)[number];

/** The pair key of the second case's verdict group, kept apart from `PAIRS` so no count of the product's case reads it. */
export const SECOND_PAIR = 'second_case_vs_measured' as const;
/** The pair key of the third case's verdict group, kept apart in the same way. */
export const THIRD_PAIR = 'third_case_vs_measured' as const;

/** The names of the three sides, in the reader's words. */
export const SIDE_NAME: Record<Side, Text> = {
  measurement: { en: 'measurement', es: 'medición' },
  simulation: { en: 'particle simulation', es: 'simulación de partículas' },
  population_balance: { en: 'population balance', es: 'balance poblacional' },
};

export const QUANTITY_NAME: Record<Quantity, Text> = {
  throughput: { en: 'Throughput', es: 'Capacidad' },
  net_power: { en: 'Net power', es: 'Potencia neta' },
  reduction_ratio: { en: 'Reduction ratio F80/P80', es: 'Razón de reducción F80/P80' },
};

export const QUANTITY_UNIT: Record<Quantity, Text> = {
  throughput: { en: 'kg/h', es: 'kg/h' },
  net_power: { en: 'kW', es: 'kW' },
  reduction_ratio: { en: 'F80/P80', es: 'F80/P80' },
};

export const PAIR_NAME: Record<PairKey, { first: Side; second: Side }> = {
  simulation_vs_measured: { first: 'simulation', second: 'measurement' },
  population_balance_vs_measured: { first: 'population_balance', second: 'measurement' },
  population_balance_vs_simulation: { first: 'population_balance', second: 'simulation' },
};

export const pairTitle = (pair: PairKey): Text => {
  const p = PAIR_NAME[pair];
  const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
  return { en: `${cap(SIDE_NAME[p.first].en)} against ${SIDE_NAME[p.second].en}`, es: `${cap(SIDE_NAME[p.first].es)} contra ${SIDE_NAME[p.second].es}` };
};

export const pick = (t: Text, lang: Lang): string => t[lang];

/** A feed class ("31.5/26.5") with each of its numbers through the number formatter of the page ("31,5/26,5" in Spanish); a class with no decimal keeps none. */
export const feedClassText = (feedClass: string, num: Num): string => feedClass.replace(/\d+(?:\.\d+)?/g, (n) => num(Number(n), { decimals: n.includes('.') ? n.split('.')[1].length : 0 }));

/** The text of `fmt` for a plain number: the formatter of the interface language, or this fallback in a test. */
export const plain: Num = (v, o) => (o?.decimals !== undefined ? v.toFixed(o.decimals) : Number(v.toPrecision(o?.digits ?? 3)).toString());

// ---------------------------------------------------------------------------------------------------------------------------------
// Frames: the binary replay file, four little-endian unsigned 16-bit integers per sphere, decoded to millimetres.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface DemFrames {
  /** The number of frames. */
  frames: number;
  /** The first sphere of each frame in `data` (in spheres), one more than the frames; the last is the total. */
  offsets: Int32Array;
  /** Four values per sphere: x, y, z and radius, in millimetres. */
  data: Float32Array;
}

export class DemFramesError extends Error {}

const LEVELS = 65535;
const RECORD_BYTES = 8;

/** The replay file's bytes as frames. The length is checked against the document's byte count and against its sphere counts before
 * any value is read, and every value is read with an explicit little-endian view, so the machine's byte order never matters. */
export function decodeFrames(buffer: ArrayBuffer, replay: DemReplay): DemFrames {
  if (buffer.byteLength !== replay.bytes) throw new DemFramesError(`${replay.file}: ${buffer.byteLength} bytes, the document names ${replay.bytes}`);
  const total = replay.count.reduce((a, c) => a + c, 0);
  if (total * RECORD_BYTES !== replay.bytes) throw new DemFramesError(`${replay.file}: the frames hold ${total} spheres, ${replay.bytes} bytes are ${replay.bytes / RECORD_BYTES}`);
  if (replay.count.length !== replay.frames) throw new DemFramesError(`${replay.file}: ${replay.count.length} sphere counts for ${replay.frames} frames`);
  const e = replay.encoding;
  const view = new DataView(buffer);
  const data = new Float32Array(total * 4);
  const lin = (u: number, [lo, hi]: readonly [number, number]) => lo + (u / LEVELS) * (hi - lo);
  for (let s = 0; s < total; s++) {
    const at = s * RECORD_BYTES;
    data[s * 4] = lin(view.getUint16(at, true), e.x_range_mm);
    data[s * 4 + 1] = lin(view.getUint16(at + 2, true), e.y_range_mm);
    data[s * 4 + 2] = lin(view.getUint16(at + 4, true), e.z_range_mm);
    data[s * 4 + 3] = (view.getUint16(at + 6, true) / LEVELS) * e.radius_max_mm;
  }
  const offsets = new Int32Array(replay.frames + 1);
  for (let i = 0; i < replay.frames; i++) offsets[i + 1] = offsets[i] + replay.count[i];
  return { frames: replay.frames, offsets, data };
}

/** The spheres of a frame: the first and one past the last sphere, in spheres. */
export const frameSpheres = (f: DemFrames, i: number): [number, number] => {
  const k = Math.max(0, Math.min(f.frames - 1, i));
  return [f.offsets[k], f.offsets[k + 1]];
};

// ---------------------------------------------------------------------------------------------------------------------------------
// The stroke cursor: one position in strokes. Frame i of the replay is the end of the i-th of `frames_per_stroke` slices of the
// stroke it belongs to, so its position is (first stroke - 1) + (i + 1) / frames_per_stroke: the stroke axis of the per-stroke charts,
// where stroke s is plotted at x = s, the end of that stroke.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The lowest and highest cursor position of a replay [strokes]: its first frame and its last stroke. */
export const cursorRange = (r: DemReplay): [number, number] => [r.first_stroke - 1 + 1 / r.frames_per_stroke, r.last_stroke];

/** The cursor position of frame `i` [strokes]. */
export const cursorOfFrame = (r: DemReplay, i: number): number => r.first_stroke - 1 + (i + 1) / r.frames_per_stroke;

/** The frame nearest a cursor position (clamped to the replay): a null or non-finite cursor is the last frame. */
export function frameAt(r: DemReplay, cursor: number | null): number {
  if (cursor === null || !Number.isFinite(cursor)) return r.frames - 1;
  const i = Math.round((cursor - (r.first_stroke - 1)) * r.frames_per_stroke) - 1;
  return Math.max(0, Math.min(r.frames - 1, i));
}

/** The stored frame at or below a cursor position: the spheres carry no identity across frames, so they are shown as stored, never interpolated. */
export function frameBelow(r: DemReplay, cursor: number | null): number {
  if (cursor === null || !Number.isFinite(cursor)) return r.frames - 1;
  const f = (cursor - (r.first_stroke - 1)) * r.frames_per_stroke - 1;
  return Math.max(0, Math.min(r.frames - 1, Math.floor(f + 1e-9)));
}

/** The least frames per stroke at which the plate is interpolated between stored frames: the machine's path is followed by 12 frames a stroke; fewer would put the plate off its path. */
export const INTERPOLATE_FROM_FRAMES_PER_STROKE = 12;

/**
 * The swing plate's bottom edge at a cursor position [mm]. A replay that stores 12 frames per stroke or more: the two stored positions around the
 * cursor, interpolated, so the plate moves continuously. A replay that stores fewer (the finest feed stores 4): the plate is held at the stored
 * frame below the cursor, as the spheres are. The rule is read from the document's frames per stroke, never from the point.
 */
export function plateAt(r: DemReplay, cursor: number | null): { x: number; z: number } {
  const last = r.frames - 1;
  if (r.frames_per_stroke < INTERPOLATE_FROM_FRAMES_PER_STROKE) {
    const i = frameBelow(r, cursor);
    return { x: r.plate_bottom_x_mm[i], z: r.plate_bottom_z_mm[i] };
  }
  if (cursor === null || !Number.isFinite(cursor)) return { x: r.plate_bottom_x_mm[last], z: r.plate_bottom_z_mm[last] };
  const f = Math.max(0, Math.min(last, (cursor - (r.first_stroke - 1)) * r.frames_per_stroke - 1));
  const i0 = Math.floor(f);
  const i1 = Math.min(last, i0 + 1);
  const t = f - i0;
  return { x: r.plate_bottom_x_mm[i0] + (r.plate_bottom_x_mm[i1] - r.plate_bottom_x_mm[i0]) * t, z: r.plate_bottom_z_mm[i0] + (r.plate_bottom_z_mm[i1] - r.plate_bottom_z_mm[i0]) * t };
}

/** The sentence under the controls: how many frames per stroke this point stores, and what is interpolated. */
export function storedRateText(r: DemReplay): Text {
  const held = r.frames_per_stroke < INTERPOLATE_FROM_FRAMES_PER_STROKE;
  return held
    ? {
        en: `This replay stores ${r.frames_per_stroke} frames per stroke; the plate and the spheres are shown as stored.`,
        es: `Esta repetición guarda ${r.frames_per_stroke} cuadros por golpe; la placa y las esferas se muestran como se guardaron.`,
      }
    : {
        en: `This replay stores ${r.frames_per_stroke} frames per stroke; the spheres are shown as stored and the plate is interpolated between them.`,
        es: `Esta repetición guarda ${r.frames_per_stroke} cuadros por golpe; las esferas se muestran como se guardaron y la placa se interpola entre ellos.`,
      };
}

/** The cursor a point opens at: the first stroke of the steady window for a run that has one, else the last stroke the replay holds. */
export function openingCursor(point: DemPoint): number | null {
  const r = point.simulation.replay;
  if (!r) return null;
  const w = point.simulation.window;
  const [lo, hi] = cursorRange(r);
  return Math.max(lo, Math.min(hi, w ? w.first_stroke : r.last_stroke));
}

/** The label of a frame: its stroke and its simulated time. */
export function frameLabel(r: DemReplay, i: number): { stroke: number; timeS: number } {
  const k = Math.max(0, Math.min(r.frames - 1, i));
  return { stroke: r.stroke[k], timeS: r.t_s[k] };
}

export function frameLabelText(r: DemReplay, i: number, num: Num, lang: Lang): string {
  const { stroke, timeS } = frameLabel(r, i);
  return lang === 'es' ? `golpe ${stroke}, t = ${num(timeS, { decimals: 2 })} s` : `stroke ${stroke}, t = ${num(timeS, { decimals: 2 })} s`;
}

/** Playback is allowed unless the reader prefers reduced motion; the loop itself also stops on a hidden tab and on unmount (the shell's hook). */
export const playbackAllowed = (reducedMotion: boolean): boolean => !reducedMotion;

/** The speeds of playback, in strokes per second: one stroke a second is followed by eye (the machine makes six). */
export const SPEEDS = [0.5, 1, 2, 4] as const;
export const DEFAULT_SPEED = 1;

/** The cursor after `dtMs` of playback at `speed` strokes a second, and whether the replay reached its end. */
export function advance(r: DemReplay, cursor: number, dtMs: number, speed: number): { cursor: number; done: boolean } {
  const [, hi] = cursorRange(r);
  const next = cursor + (dtMs / 1000) * speed;
  return next >= hi ? { cursor: hi, done: true } : { cursor: next, done: false };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The stage's geometry: the section in the x-z plane, to scale.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface StageTransform {
  /** Pixels per millimetre. */
  scale: number;
  /** The pixel position of a point of the section [mm]. */
  px: (x: number, z: number) => { x: number; y: number };
  /** The drawn extent of the section [mm]. */
  bounds: { xMin: number; xMax: number; zMin: number; zMax: number };
}

/** The part of the section the stage draws [mm]: from the sphere-free ground below the discharge level to just above the plates; the hopper
 * rises above and is cropped there, and the stage says so. */
export function stageBounds(g: DemReplay['geometry'], sphereTopMm?: number): StageTransform['bounds'] {
  const gape = g.swing_pivot_mm[0] - g.fixed_plate_x_mm;
  const plateTop = g.fixed_plate_z_mm[1] + 12;
  // cropped to the highest sphere of the replay (with a margin), never above the plates: the hopper above is left out
  const zMax = sphereTopMm !== undefined && Number.isFinite(sphereTopMm) ? Math.min(plateTop, sphereTopMm + 25) : plateTop;
  return {
    xMin: g.fixed_plate_x_mm - 0.55 * gape,
    xMax: g.swing_pivot_mm[0] + 0.3 * gape,
    zMin: g.discharge_z_mm - 20,
    zMax,
  };
}

/**
 * The crushing zone the stage magnifies [mm]: the last 80 mm above the discharge level and 12 mm below it, across 70 mm from 30 mm before
 * the fixed plate: the closed and open edges of the swing plate (7.5 to 17.5 mm from the fixed plate) and the spheres leaving between them.
 */
export function insetBounds(g: DemReplay['geometry']): StageTransform['bounds'] {
  return { xMin: g.fixed_plate_x_mm - 30, xMax: g.fixed_plate_x_mm + 40, zMin: g.discharge_z_mm - 12, zMax: g.discharge_z_mm + 80 };
}

/** The section fitted to a box of `width` by `height` pixels with `pad` pixels around it, centred, one scale on both axes. */
export function stageTransform(g: DemReplay['geometry'], width: number, height: number, pad = 8, bounds: StageTransform['bounds'] = stageBounds(g)): StageTransform {
  const b = bounds;
  const scale = Math.max(0.01, Math.min((width - 2 * pad) / (b.xMax - b.xMin), (height - 2 * pad) / (b.zMax - b.zMin)));
  const w = (b.xMax - b.xMin) * scale;
  const h = (b.zMax - b.zMin) * scale;
  const ox = (width - w) / 2;
  const oy = (height - h) / 2;
  return { scale, bounds: b, px: (x, z) => ({ x: ox + (x - b.xMin) * scale, y: oy + (b.zMax - z) * scale }) };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The colour class of a sphere: its diameter against the lower size of the feed class. Class 5 is feed-sized or larger.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The data tokens of the size scale (defined for both themes in workbench.css): finest class first, ordered in lightness. */
export const SIZE_TOKENS = Array.from({ length: 6 }, (_, c) => `--cdem-size-${c}`);

/** The upper edges of the size classes as fractions of the feed class's lower size. */
export const SIZE_CLASS_EDGES = [0.1, 0.2, 0.35, 0.6, 1.0] as const;
export const SIZE_CLASSES = SIZE_CLASS_EDGES.length + 1;

/** The class (0 finest to 5 feed-sized or coarser) of a sphere of diameter `diameterMm` in a feed class whose lower size is `feedLowMm`. */
export function sizeClass(diameterMm: number, feedLowMm: number): number {
  const f = diameterMm / Math.max(1e-9, feedLowMm);
  for (let c = 0; c < SIZE_CLASS_EDGES.length; c++) if (f < SIZE_CLASS_EDGES[c]) return c;
  return SIZE_CLASS_EDGES.length;
}

/** How many spheres of each size class a frame holds (index 0 finest): the mix the stage's panel draws beside the section. */
export function classCounts(f: DemFrames, i: number, feedLowMm: number): number[] {
  const out = new Array<number>(SIZE_CLASSES).fill(0);
  const [a, b] = frameSpheres(f, i);
  for (let s = a; s < b; s++) out[sizeClass(2 * f.data[s * 4 + 3], feedLowMm)]++;
  return out;
}

/** The legend of the classes: each class's range in millimetres for a feed class. */
export function sizeClassLabels(feedLowMm: number, num: Num, lang: Lang = 'en'): string[] {
  const edges = SIZE_CLASS_EDGES.map((e) => e * feedLowMm);
  return Array.from({ length: SIZE_CLASSES }, (_, c) => {
    if (c === 0) return `< ${num(edges[0], { digits: 2 })}`;
    if (c === SIZE_CLASSES - 1) return `\u2265 ${num(edges[c - 1], { digits: 2 })}`;
    return `${num(edges[c - 1], { digits: 2 })} ${lang === 'es' ? 'a' : 'to'} ${num(edges[c], { digits: 2 })}`;
  });
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Verdicts: a state of a cell, its word, its mark and the callout state it takes. Only `met` may read as within the band.
// ---------------------------------------------------------------------------------------------------------------------------------

export type VerdictState = 'met' | 'met-unresolved' | 'not-met' | 'not-compared' | 'imposed' | 'held-back';

/** The state of a verdict cell: `met` is unresolved when the document says the package's rule does not resolve it. */
export function verdictState(c: Pick<DemVerdictCell, 'verdict' | 'resolved'>): VerdictState {
  if (c.verdict === 'imposed') return 'imposed';
  if (c.verdict === 'held_back') return 'held-back';
  if (c.verdict === 'met') return c.resolved === false ? 'met-unresolved' : 'met';
  return c.verdict === 'not met' ? 'not-met' : 'not-compared';
}

const VERDICT_WORD: Record<VerdictState, Text> = {
  met: { en: 'Met', es: 'Cumple' },
  'met-unresolved': { en: 'Met, not resolved', es: 'Cumple, sin resolver' },
  'not-met': { en: 'Not met', es: 'No cumple' },
  'not-compared': { en: 'Not compared', es: 'Sin comparar' },
  imposed: { en: 'Imposed', es: 'Impuesto' },
  'held-back': { en: 'Held back', es: 'Retenido' },
};
export const verdictWord = (s: VerdictState): Text => VERDICT_WORD[s];

/** A mark that says the state without colour: a check, a cross, a check with a question, an empty circle. */
export const VERDICT_MARK: Record<VerdictState, string> = { met: '✓', 'met-unresolved': '✓?', 'not-met': '✕', 'not-compared': '○', imposed: '▣', 'held-back': '◪' };

/** The state a callout shows (the shell's states): never `normal` for a verdict that is not met. */
export function calloutState(s: VerdictState): 'normal' | 'warning' | 'alarm' | 'inactive' {
  return s === 'met' ? 'normal' : s === 'met-unresolved' ? 'warning' : s === 'not-met' ? 'alarm' : 'inactive';
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Runs: the final attempt, where it stopped and why.
// ---------------------------------------------------------------------------------------------------------------------------------

export const finalAttempt = (s: DemRunBlock): DemAttempt => s.attempts[s.attempts.length - 1];
export const isComplete = (s: DemRunBlock): boolean => s.status === 'complete';

const STATUS_WORD: Record<DemSimulation['status'], Text> = {
  complete: { en: 'completed', es: 'completó' },
  overlap_error: { en: 'stopped on the package’s overlap error', es: 'se detuvo por el error de traslape del paquete' },
  stalled: { en: 'stopped when the mass passed stalled', es: 'se detuvo al estancarse la masa pasada' },
  max_strokes: { en: 'stopped at the stroke limit', es: 'se detuvo en el límite de golpes' },
  max_wall_time: { en: 'stopped at the wall-time limit', es: 'se detuvo en el límite de tiempo' },
};

/** Where and why a run ended, in the reader's words: complete with its strokes, or the stop with its stroke, the mass it had passed and the spheres held. */
export function runStatusText(s: DemRunBlock, num: Num, withReplay = true): Text {
  const a = finalAttempt(s);
  if (isComplete(s)) {
    return {
      en: `The run ${STATUS_WORD.complete.en} in ${s.strokes} strokes at an overlap limit of ${num(a.max_overlap_fraction, { digits: 2 })} ${s.attempts.length > 1 ? ` (the first limits tried stopped earlier: ${s.attempts.length - 1} attempt${s.attempts.length === 2 ? '' : 's'} before it)` : ''}.`,
      es: `La corrida ${STATUS_WORD.complete.es} en ${s.strokes} golpes con un límite de traslape de ${num(a.max_overlap_fraction, { digits: 2 })} ${s.attempts.length > 1 ? ` (los límites anteriores se detuvieron antes: ${s.attempts.length - 1} intento${s.attempts.length === 2 ? '' : 's'} previo${s.attempts.length === 2 ? '' : 's'})` : ''}.`,
    };
  }
  const at = a.stopped_during_stroke;
  const where = at === null ? { en: `after ${s.strokes} strokes`, es: `tras ${s.strokes} golpes` } : { en: `during stroke ${at}`, es: `durante el golpe ${at}` };
  return {
    en: `The run did not complete: it ${STATUS_WORD[s.status].en} ${where.en}, with ${a.held_spheres} spheres held and ${num(a.mass_passed_kg, { digits: 3 })} of ${num(s.mass_fed_kg, { digits: 3 })} kg passed.${withReplay ? ' The replay runs to the stop.' : ''}`,
    es: `La corrida no se completó: ${STATUS_WORD[s.status].es} ${where.es}, con ${a.held_spheres} esferas retenidas y ${num(a.mass_passed_kg, { digits: 3 })} de ${num(s.mass_fed_kg, { digits: 3 })} kg pasados.${withReplay ? ' La repetición llega hasta la detención.' : ''}`,
  };
}

/** The package's own message of a run that did not complete (English, verbatim), or null. */
export const packageMessage = (s: DemRunBlock): string | null => (isComplete(s) ? null : s.error);

/** How many strokes of the steady window ran above the reference overlap, which both "met" power verdicts rest on; null for a run without a window. */
export function overlapClause(s: DemRunBlock, settings: DemRun['settings'], num: Num): Text | null {
  if (!s.window || s.window_strokes_above_overlap_reference === null) return null;
  const a = s.window_strokes_above_overlap_reference;
  const ref = num(settings.overlap_reference, { digits: 2 });
  return {
    en: `${a} of the ${s.window.strokes} strokes of the steady window ran above the reference overlap of ${ref}.`,
    es: `${a} de los ${s.window.strokes} golpes de la ventana estacionaria superaron el traslape de referencia de ${ref}.`,
  };
}

/** The state of a run in one short phrase (the operating point choice). */
export function runStateText(s: DemRunBlock, short = false): Text {
  if (isComplete(s)) return short ? { en: 'complete', es: 'completa' } : { en: `complete, ${s.strokes} strokes`, es: `completa, ${s.strokes} golpes` };
  const at = finalAttempt(s).stopped_during_stroke;
  if (short) return { en: 'stopped', es: 'detenida' };
  return { en: `stopped${at === null ? '' : ` in stroke ${at}`}`, es: `detenida${at === null ? '' : ` en el golpe ${at}`}` };
}

/** Which run a basis speaks of: the product's case, or the calibration (the second case). */
export type RunOf = 'simulation' | 'second_case' | 'third_case';

/** Why a verdict is not compared, in words: the basis the document gives, for the run of the product's case or the calibration's. */
export function basisText(basis: DemBasis | null, point: DemPoint | null, of: RunOf = 'simulation', num: Num = plain): Text {
  switch (basis) {
    case 'run_incomplete': {
      const at = point ? finalAttempt(point[of]).stopped_during_stroke : null;
      const run: Text = of === 'simulation' ? { en: 'the particle run', es: 'la corrida de partículas' } : of === 'second_case' ? { en: 'the calibration run', es: 'la corrida de la calibración' } : { en: 'the run of the calibration fed at the measured throughput', es: 'la corrida de la calibración alimentada a la capacidad medida' };
      return {
        en: `${run.en} did not complete${at === null ? '' : ` (it stopped during stroke ${at})`}, so it has no steady window`,
        es: `${run.es} no se completó${at === null ? '' : ` (se detuvo durante el golpe ${at})`}, así que no tiene ventana estacionaria`,
      };
    }
    case 'feed_rate_imposed':
      return { en: 'its feed releases the batch at the measured throughput, so its throughput is a setting and not a result', es: 'su alimentación entrega el lote a la capacidad medida, así que su capacidad es un ajuste y no un resultado' };
    case 'feed_rate_held_back': {
      const block = point ? point[of] : null;
      const ratio = block?.rate_ratio ?? null;
      const rate = block?.feed.rate_kg_h ?? null;
      if (ratio === null || rate === null) {
        return { en: 'the level held the feed back: the chamber did not take the set rate, so this throughput is the chamber’s, not the feed’s', es: 'el nivel retuvo la alimentación: la cámara no tomó la tasa fijada, así que esta capacidad es la de la cámara, no la de la alimentación' };
      }
      const r = num(ratio * 100, { digits: 3 });
      const q = num(rate, { digits: 3 });
      return {
        en: `the level held the feed back: the chamber took ${r} percent of the set rate of ${q} kg/h, so this throughput is the chamber’s, not the feed’s`,
        es: `el nivel retuvo la alimentación: la cámara tomó ${r} por ciento de la tasa fijada de ${q} kg/h, así que esta capacidad es la de la cámara, no la de la alimentación`,
      };
    }
    case 'no_window':
      return { en: 'the run completed without a steady window', es: 'la corrida se completó sin una ventana estacionaria' };
    case 'no_work_index':
      return { en: 'no work index of the ore is published, so the population balance states no net power', es: 'no se publica un índice de trabajo del mineral, así que el balance poblacional no entrega potencia neta' };
    case 'nothing_passed':
      return { en: 'no mass passed the discharge', es: 'no pasó masa por la descarga' };
    default:
      return { en: 'no basis is stated', es: 'no se declara un fundamento' };
  }
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Values of the three sides, and the relative error the document defines: (first - second) / second.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The value a side states for a quantity at a point, or null (the population balance states no net power; a run that did not complete states no window statistic). */
export function sideValue(p: DemPoint, side: Side, q: Quantity): number | null {
  if (side === 'measurement') return q === 'throughput' ? p.measured.throughput_kg_h.value : q === 'net_power' ? p.measured.net_power_kw.value : p.measured.reduction_ratio;
  if (side === 'simulation') return q === 'throughput' ? p.simulation.throughput_kg_h : q === 'net_power' ? p.simulation.net_power_kw : p.simulation.reduction_ratio;
  return q === 'throughput' ? p.population_balance.throughput_kg_h : q === 'net_power' ? null : p.population_balance.reduction_ratio;
}

/** The product P80 a side states [mm] (the simulation's is that of the mass passed before the stop for a run that did not complete). */
export function sideP80(p: DemPoint, side: Side): number | null {
  return side === 'measurement' ? p.measured.p80_mm : side === 'simulation' ? p.simulation.p80_mm : p.population_balance.p80_mm;
}

/** The verdict cell of a pair and a quantity. */
export const cellOf = (p: DemPoint, pair: PairKey | typeof SECOND_PAIR | typeof THIRD_PAIR, q: Quantity): DemVerdictCell => p.verdicts[pair][q];

/** The relative error of the first against the second [fraction], null when either value is absent. */
export const relativeError = (first: number | null, second: number | null): number | null => (first === null || second === null || second === 0 ? null : (first - second) / second);

// ---------------------------------------------------------------------------------------------------------------------------------
// The three callouts of a point: the particle simulation's throughput, net power and product P80 against the measurement.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface CalloutModel {
  id: 'throughput' | 'net_power' | 'p80';
  eyebrow: Text;
  /** The particle simulation's value; null when the run states none. */
  value: number | null;
  unit: Text;
  decimalsOrDigits: { digits: number };
  measured: number | null;
  /** The relative error of the simulation's value against the measurement [fraction]; null when there is no value. */
  relativeError: number | null;
  state: VerdictState;
  /** The verdict's cell: the one of the quantity (the reduction ratio's for P80). */
  cell: DemVerdictCell;
  /** Why there is no value or no comparison, from the document's basis; null otherwise. */
  basis: Text | null;
  /** The product P80 of a run that did not complete is the product of the mass passed before the stop: that mass and the mass fed [kg]; null otherwise. */
  beforeStop: { passedKg: number; fedKg: number } | null;
}

const CALLOUT_QUANTITY: Record<CalloutModel['id'], Quantity> = { throughput: 'throughput', net_power: 'net_power', p80: 'reduction_ratio' };

export function pointCallouts(p: DemPoint): CalloutModel[] {
  const eyebrow: Record<CalloutModel['id'], Text> = {
    throughput: { en: 'THROUGHPUT', es: 'CAPACIDAD' },
    net_power: { en: 'NET POWER', es: 'POTENCIA NETA' },
    p80: { en: 'PRODUCT P80', es: 'P80 DEL PRODUCTO' },
  };
  const unit: Record<CalloutModel['id'], Text> = { throughput: { en: 'kg/h', es: 'kg/h' }, net_power: { en: 'kW', es: 'kW' }, p80: { en: 'mm', es: 'mm' } };
  return (['throughput', 'net_power', 'p80'] as const).map((id) => {
    const q = CALLOUT_QUANTITY[id];
    const cell = cellOf(p, 'simulation_vs_measured', q);
    const value = id === 'p80' ? p.simulation.p80_mm : sideValue(p, 'simulation', q);
    const measured = id === 'p80' ? p.measured.p80_mm : sideValue(p, 'measurement', q);
    const stopped = !isComplete(p.simulation);
    // a run that did not complete has no relative error and no verdict: no percentage is computed for it, and its P80 is neutral
    const state: VerdictState = id === 'p80' && stopped ? 'not-compared' : verdictState(cell);
    const a = finalAttempt(p.simulation);
    return {
      id,
      eyebrow: eyebrow[id],
      value,
      unit: unit[id],
      decimalsOrDigits: { digits: 3 },
      measured,
      relativeError: stopped ? null : relativeError(value, measured),
      state,
      cell,
      basis: cell.verdict === 'not compared' ? basisText(cell.basis, p) : null,
      beforeStop: id === 'p80' && stopped ? { passedKg: a.mass_passed_kg, fedKg: p.simulation.mass_fed_kg } : null,
    };
  });
}

/** A signed percentage: +171 percent, -11.5 percent. */
export const signedPct = (frac: number, num: Num): string => `${frac > 0 ? '+' : frac < 0 ? '-' : ''}${num(Math.abs(frac) * 100, { digits: 3 })}`;

/** The source line of a callout: the measurement, the relative error and the verdict's word, or the basis when the verdict is not compared. */
export function calloutSource(c: CalloutModel, num: Num): Text {
  const word = verdictWord(c.state);
  const mark = VERDICT_MARK[c.state];
  if (c.beforeStop) {
    const passed = num(c.beforeStop.passedKg, { digits: 3 });
    const fed = num(c.beforeStop.fedKg, { digits: 3 });
    return { en: `P80 of the ${passed} of ${fed} kg passed before the stop; no verdict rests on this run`, es: `P80 de los ${passed} de ${fed} kg pasados antes de la detención; ningún veredicto se apoya en esta corrida` };
  }
  if (c.measured === null) return { en: `${mark} ${word.en}`, es: `${mark} ${word.es}` };
  const m = `${num(c.measured, { digits: 3 })} ${c.unit.en}`;
  if (c.value === null) return { en: `Measured ${m}; ${mark} ${word.en}: ${basisShort(c.cell.basis).en}`, es: `Medido ${m}; ${mark} ${word.es}: ${basisShort(c.cell.basis).es}` };
  const e = c.relativeError === null ? '' : `${signedPct(c.relativeError, num)}% `;
  if (c.state === 'not-compared') return { en: `Measured ${m}; ${e}${mark} ${word.en}: ${basisShort(c.cell.basis).en}`, es: `Medido ${m}; ${e}${mark} ${word.es}: ${basisShort(c.cell.basis).es}` };
  const kind = c.id === 'p80' ? { en: ' (state: reduction ratio)', es: ' (estado: razón de reducción)' } : { en: '', es: '' };
  const un = unresolvedNotMet(c.cell) ? { en: `, ${UNRESOLVED_CLAUSE.en}`, es: `, ${UNRESOLVED_CLAUSE.es}` } : { en: '', es: '' };
  return { en: `Measured ${m}; ${e}${mark} ${word.en}${un.en}${kind.en}`, es: `Medido ${m}; ${e}${mark} ${word.es}${un.es}${kind.es}` };
}

/** The basis in two or three words, for a callout's source. */
export function basisShort(basis: DemBasis | null): Text {
  switch (basis) {
    case 'run_incomplete':
      return { en: 'run incomplete', es: 'corrida incompleta' };
    case 'no_window':
      return { en: 'no steady window', es: 'sin ventana estacionaria' };
    case 'no_work_index':
      return { en: 'no work index', es: 'sin índice de trabajo' };
    case 'nothing_passed':
      return { en: 'nothing passed', es: 'nada pasó' };
    case 'feed_rate_imposed':
      return { en: 'set by its feed', es: 'fijada por su alimentación' };
    case 'feed_rate_held_back':
      return { en: 'held back by the level', es: 'retenida por el nivel' };
    default:
      return { en: 'no basis stated', es: 'sin fundamento declarado' };
  }
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The takeaway: what the selected run shows, in the problem's terms, built from the document.
// ---------------------------------------------------------------------------------------------------------------------------------

export function takeaway(p: DemPoint, bands: DemRun['bands'], num: Num): Text {
  const feed = feedClassText(p.feed_class, num);
  const s = p.simulation;
  if (!isComplete(s) || s.window === null) {
    const a = finalAttempt(s);
    const at = a.stopped_during_stroke;
    return {
      en: `At the ${feed} mm feed the particle run stopped${at === null ? '' : ` during stroke ${at}`} with ${a.held_spheres} spheres held and ${num(a.mass_passed_kg, { digits: 3 })} kg passed: it has no steady window, so it states no throughput, power or reduction ratio to set against the measurement.`,
      es: `Con la alimentación de ${feed} mm la corrida de partículas se detuvo${at === null ? '' : ` durante el golpe ${at}`} con ${a.held_spheres} esferas retenidas y ${num(a.mass_passed_kg, { digits: 3 })} kg pasados: no tiene ventana estacionaria, así que no entrega capacidad, potencia ni razón de reducción para contrastar con la medición.`,
    };
  }
  const t = cellOf(p, 'simulation_vs_measured', 'throughput');
  const w = cellOf(p, 'simulation_vs_measured', 'net_power');
  // the word of a decision in lower case; one that is not met and not resolved by the package's rule says so, as the callout and the sentence do (the residue of m4)
  const lower = (c: DemVerdictCell): Text => {
    const word = verdictWord(verdictState(c));
    return unresolvedNotMet(c) ? { en: `${word.en.toLowerCase()}, ${UNRESOLVED_CLAUSE.en},`, es: `${word.es.toLowerCase()}, ${UNRESOLVED_CLAUSE.es},` } : { en: word.en.toLowerCase(), es: word.es.toLowerCase() };
  };
  const tw = lower(t);
  const ww = lower(w);
  const rr = cellOf(p, 'simulation_vs_measured', 'reduction_ratio');
  const rw = lower(rr);
  const e = (c: DemVerdictCell) => (c.relative_error === null ? '' : `${signedPct(c.relative_error, num)} percent`);
  return {
    en: `At the ${feed} mm feed the particle simulation passes ${num(s.throughput_kg_h ?? 0, { digits: 3 })} kg/h against ${num(t.second ?? 0, { digits: 3 })} measured (${e(t)}, ${tw.en.toLowerCase()} for the ${num(bands.throughput_relative * 100, { digits: 2 })} percent band) and draws ${num(s.net_power_kw ?? 0, { digits: 3 })} kW against ${num(w.second ?? 0, { digits: 3 })} kW (${e(w)}, ${ww.en.toLowerCase()} for the ${num(bands.net_power_relative * 100, { digits: 2 })} percent band); its reduction ratio F80/P80 is ${num(rr.first ?? 0, { digits: 3 })} against ${num(rr.second ?? 0, { digits: 3 })} (${rw.en.toLowerCase()} for the ${num(bands.reduction_ratio_relative * 100, { digits: 2 })} percent band).`,
    es: `Con la alimentación de ${feed} mm la simulación de partículas pasa ${num(s.throughput_kg_h ?? 0, { digits: 3 })} kg/h frente a ${num(t.second ?? 0, { digits: 3 })} medidos (${e(t).replace('percent', 'por ciento')}, ${tw.es.toLowerCase()} para la banda de ${num(bands.throughput_relative * 100, { digits: 2 })} por ciento) y consume ${num(s.net_power_kw ?? 0, { digits: 3 })} kW frente a ${num(w.second ?? 0, { digits: 3 })} kW (${e(w).replace('percent', 'por ciento')}, ${ww.es.toLowerCase()} para la banda de ${num(bands.net_power_relative * 100, { digits: 2 })} por ciento); su razón de reducción F80/P80 es ${num(rr.first ?? 0, { digits: 3 })} frente a ${num(rr.second ?? 0, { digits: 3 })} (${rw.es.toLowerCase()} para la banda de ${num(bands.reduction_ratio_relative * 100, { digits: 2 })} por ciento).`,
  };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The series of a quantity over the three points, side by side on the feed's mean size.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface SideMark {
  /** The value the side states, or null: then no mark is drawn and `reason` says why. */
  value: number | null;
  /** The lower and upper end of what is drawn around the value (the measurement's band, the simulation's standard error, the spread of the population balance's P80); null where there is none. */
  lo: number | null;
  hi: number | null;
  /** Why the side has no value or no verdict, or what the value is (the product before the stop); null otherwise. */
  reason: Text | null;
  /** The value is of a run that did not complete (the product P80 of the mass passed before the stop). */
  stopped: boolean;
  /** The value is set by the run's feed (the third case's throughput): drawn and said as imposed, never as a prediction. */
  imposed?: boolean;
  /** The rate the run's feed released the batch at [kg/h], beside an imposed value; null where the document states none. */
  rate?: number | null;
  /** The chamber did not keep up with the rate its feed was given (the level held the feed back): the value is the chamber's, said as held back and never as imposed. */
  heldBack?: boolean;
  /** The part of the set rate the chamber took, as the document states it; null where it states none. */
  rateRatio?: number | null;
}

export interface SeriesPoint {
  id: DemPoint['id'];
  feedClass: string;
  /** The feed's mean size [mm]: the abscissa. */
  x: number;
  measurement: SideMark;
  simulation: SideMark;
  population_balance: SideMark;
  /** The calibration (the second case): its value, one standard error where the block has one, and the reason where it has no value. */
  second_case: SideMark;
  /** The calibration fed at the measured throughput (the third case): built like the calibration's mark; its throughput is imposed. */
  third_case: SideMark;
  /** The paper's own simulation of this quantity at this point (throughput and net power only), or null. */
  paper: { value: number; source: string } | null;
  /** The relative band of the measurement for this quantity [fraction] (the reduction ratio's for P80). */
  band: number;
}

export interface QuantitySeries {
  quantity: ChartQuantity;
  unit: Text;
  name: Text;
  /** The short name of the calibration, for a key and a note: it says that it is one and what it read. */
  calibration: Text;
  /** The short name of the calibration fed at the measured throughput (the third case). */
  thirdCalibration: Text;
  points: SeriesPoint[];
}

const CHART_UNIT: Record<ChartQuantity, Text> = { throughput: { en: 'kg/h', es: 'kg/h' }, net_power: { en: 'kW', es: 'kW' }, p80: { en: 'mm', es: 'mm' } };
const CHART_NAME: Record<ChartQuantity, Text> = {
  throughput: { en: 'Throughput', es: 'Capacidad' },
  net_power: { en: 'Net power', es: 'Potencia neta' },
  p80: { en: 'Product P80', es: 'P80 del producto' },
};
const CHART_VERDICT_QUANTITY: Record<ChartQuantity, Quantity> = { throughput: 'throughput', net_power: 'net_power', p80: 'reduction_ratio' };
export const verdictQuantityOf = (q: ChartQuantity): Quantity => CHART_VERDICT_QUANTITY[q];

const NO_MARK: SideMark = { value: null, lo: null, hi: null, reason: null, stopped: false };

export function comparisonSeries(run: DemRun, q: ChartQuantity, num: Num = plain): QuantitySeries {
  const vq = CHART_VERDICT_QUANTITY[q];
  const points = run.points.map((p): SeriesPoint => {
    const rrBand = run.bands.reduction_ratio_relative;
    const band = q === 'throughput' ? run.bands.throughput_relative : q === 'net_power' ? run.bands.net_power_relative : rrBand;
    const simCell = cellOf(p, 'simulation_vs_measured', vq);
    const pbCell = cellOf(p, 'population_balance_vs_measured', vq);
    // measurement
    const mv = q === 'p80' ? p.measured.p80_mm : sideValue(p, 'measurement', vq);
    // the band of the reduction ratio F80/P80 as a band on P80: |RR_side / RR_measured - 1| <= b holds for P80_side in [P80_m / (1 + b), P80_m / (1 - b)]
    const measurement: SideMark = {
      value: mv,
      lo: mv === null ? null : q === 'p80' ? mv / (1 + band) : mv * (1 - band),
      hi: mv === null ? null : q === 'p80' ? mv / (1 - band) : mv * (1 + band),
      reason: null,
      stopped: false,
    };
    // particle simulation
    let simulation: SideMark;
    if (q === 'p80') {
      const v = p.simulation.p80_mm;
      const stopped = !isComplete(p.simulation);
      simulation = {
        value: v,
        lo: null,
        hi: null,
        stopped,
        reason: stopped && v !== null ? { en: `the product of the ${num(finalAttempt(p.simulation).mass_passed_kg, { digits: 3 })} kg passed before the stop`, es: `el producto de los ${num(finalAttempt(p.simulation).mass_passed_kg, { digits: 3 })} kg pasados antes de la detención` } : v === null ? basisText(simCell.basis, p) : null,
      };
    } else {
      const v = sideValue(p, 'simulation', vq);
      const se = q === 'throughput' ? p.simulation.throughput_se_kg_h : p.simulation.net_power_se_kw;
      simulation = {
        value: v,
        lo: v === null || se === null ? null : v - se,
        hi: v === null || se === null ? null : v + se,
        reason: v === null ? basisText(simCell.basis, p) : null,
        stopped: false,
      };
    }
    // population balance
    let population_balance: SideMark;
    if (q === 'p80') {
      const [lo, hi] = p.population_balance.band.p80_mm;
      population_balance = { value: p.population_balance.p80_mm, lo, hi, reason: null, stopped: false };
    } else {
      const v = sideValue(p, 'population_balance', vq);
      population_balance = v === null ? { ...NO_MARK, reason: basisText(pbCell.basis, p) } : { value: v, lo: null, hi: null, reason: null, stopped: false };
    }
    // the calibration, built like the particle simulation's mark, from the second case's own block and verdict group
    const scCell = cellOf(p, SECOND_PAIR, vq);
    let second_case: SideMark;
    if (q === 'p80') {
      const v = p.second_case.p80_mm;
      const stopped = !isComplete(p.second_case);
      second_case = {
        value: v,
        lo: null,
        hi: null,
        stopped,
        reason: stopped && v !== null ? { en: `the product of the ${num(finalAttempt(p.second_case).mass_passed_kg, { digits: 3 })} kg passed before the stop`, es: `el producto de los ${num(finalAttempt(p.second_case).mass_passed_kg, { digits: 3 })} kg pasados antes de la detención` } : v === null ? basisText(scCell.basis, p, 'second_case') : null,
      };
    } else {
      const v = q === 'throughput' ? p.second_case.throughput_kg_h : p.second_case.net_power_kw;
      const se = q === 'throughput' ? p.second_case.throughput_se_kg_h : p.second_case.net_power_se_kw;
      second_case = {
        value: v,
        lo: v === null || se === null ? null : v - se,
        hi: v === null || se === null ? null : v + se,
        reason: v === null ? basisText(scCell.basis, p, 'second_case') : null,
        stopped: false,
      };
    }
    // the calibration fed at the measured throughput, built the same way from the third case's block and group; its throughput is imposed by its feed
    const tcCell = cellOf(p, THIRD_PAIR, vq);
    const tc = p.third_case;
    let third_case: SideMark;
    if (q === 'p80') {
      const v = tc.p80_mm;
      const stopped = !isComplete(tc);
      third_case = {
        value: v,
        lo: null,
        hi: null,
        stopped,
        reason: stopped && v !== null ? { en: `the product of the ${num(finalAttempt(tc).mass_passed_kg, { digits: 3 })} kg passed before the stop`, es: `el producto de los ${num(finalAttempt(tc).mass_passed_kg, { digits: 3 })} kg pasados antes de la detención` } : v === null ? basisText(tcCell.basis, p, 'third_case') : null,
      };
    } else {
      const v = q === 'throughput' ? tc.throughput_kg_h : tc.net_power_kw;
      const se = q === 'throughput' ? tc.throughput_se_kg_h : tc.net_power_se_kw;
      third_case = {
        value: v,
        lo: v === null || se === null ? null : v - se,
        hi: v === null || se === null ? null : v + se,
        reason: v === null ? basisText(tcCell.basis, p, 'third_case') : null,
        stopped: false,
        imposed: q === 'throughput' && tc.kept_up !== false,
        rate: q === 'throughput' ? tc.feed.rate_kg_h : null,
        heldBack: q === 'throughput' && tc.kept_up === false,
        rateRatio: q === 'throughput' ? (tc.rate_ratio ?? null) : null,
      };
    }
    const ps = paperSimulation(p);
    const pv = q === 'throughput' ? ps?.throughput : q === 'net_power' ? ps?.netPower : null;
    return { id: p.id, feedClass: p.feed_class, x: p.feed_mean_mm, measurement, simulation, population_balance, second_case, third_case, paper: pv ? { value: pv.value, source: pv.source } : null, band };
  });
  return { quantity: q, unit: CHART_UNIT[q], name: CHART_NAME[q], calibration: secondCaseName(run, true, num), thirdCalibration: thirdCaseName(true), points };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The key of the comparison charts (M1 and M2 of the review of 2026-12-02): every entry has a shape of its own where its meaning is not a
// side's plain mark, so no entry differs from another by colour alone.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The colour token of each side's mark. */
export const MARK_COLORS = { measurement: '--color-fg', simulation: '--color-accent', population_balance: '--color-accent-2', stopped: '--color-fg-subtle', paper: '--color-magenta', second_case: '--color-step-5', third_case: '--color-step-3' } as const;

/** The shape of a mark: `square` (the measurement), `disc` (the particle simulation), `disc-bar` (its product before the stop), `triangle` (the population balance), `ring` (the calibration), `ring-cross` (its product before the stop), `box` (the calibration fed at the measured throughput, a hollow square), `box-cross` (its product before the stop), `diamond` (the paper's own simulation), `line` (a curve, told apart by its pattern). */
export type MarkShape = 'square' | 'disc' | 'disc-bar' | 'triangle' | 'ring' | 'ring-cross' | 'box' | 'box-cross' | 'diamond' | 'line';

export interface KeyEntry {
  id: string;
  label: Text;
  color: string;
  shape: MarkShape;
  /** The dash pattern of a `line` entry, as the chart draws it. */
  dash?: number[];
  width?: number;
}

export type MarkSide = 'measurement' | 'simulation' | 'population_balance' | 'second_case' | 'third_case' | 'paper';

/** The shape and colour token of a side's mark, the one place the plot and the key take it from: a run that stopped has the mark of its product before the stop. */
export function markOf(side: MarkSide, stopped = false): { shape: MarkShape; color: string } {
  switch (side) {
    case 'measurement':
      return { shape: 'square', color: MARK_COLORS.measurement };
    case 'simulation':
      return stopped ? { shape: 'disc-bar', color: MARK_COLORS.stopped } : { shape: 'disc', color: MARK_COLORS.simulation };
    case 'population_balance':
      return { shape: 'triangle', color: MARK_COLORS.population_balance };
    case 'second_case':
      return { shape: stopped ? 'ring-cross' : 'ring', color: MARK_COLORS.second_case };
    case 'third_case':
      return { shape: stopped ? 'box-cross' : 'box', color: MARK_COLORS.third_case };
    case 'paper':
      return { shape: 'diamond', color: MARK_COLORS.paper };
  }
}

/**
 * The pieces of a curve to draw, in data units, cut at the ends of the rendered x range `view`: a missing value ends a piece, a segment that
 * leaves the range is cut where it crosses the edge (interpolated in the axis's own scale, which is how the chart joins two points), and a
 * segment wholly outside is dropped, so nothing is ever drawn through a point clamped to the edge. `x` ascends.
 */
export function curveRuns(x: number[], y: (number | null)[], view: [number, number], log: boolean): { x: number; y: number }[][] {
  const t = (v: number) => (log ? Math.log10(Math.max(v, 1e-12)) : v);
  const lo = t(view[0]);
  const hi = t(view[1]);
  const runs: { x: number; y: number }[][] = [];
  let run: { x: number; y: number }[] | null = null;
  for (let i = 1; i < x.length; i++) {
    const ya = y[i - 1];
    const yb = y[i];
    if (ya === null || yb === null || ya === undefined || yb === undefined) {
      run = null;
      continue;
    }
    const xa = t(x[i - 1]);
    const xb = t(x[i]);
    if ((xa < lo && xb < lo) || (xa > hi && xb > hi)) {
      run = null;
      continue;
    }
    const along = (u: number) => ya + ((u - xa) / (xb - xa)) * (yb - ya);
    const start = xa < lo ? { x: view[0], y: along(lo) } : { x: x[i - 1], y: ya };
    const end = xb > hi ? { x: view[1], y: along(hi) } : { x: x[i], y: yb };
    if (run) run.push(end);
    else {
      run = [start, end];
      runs.push(run);
    }
  }
  return runs;
}

/** The box of a setting mark's label about its baseline [px]: the text's ascent and descent, a margin around it, the distance of the lowest baseline from the foot of the plot and the step between the heights tried. */
export const SETTING_LABEL = { ascent: 10, descent: 3, pad: 2, foot: 6, step: 7 } as const;

/** A setting mark's label to place: the x of its line, the width of its text whole and as its number alone [px], and the side of the line it stands on by default. */
export interface SettingLabelSpec {
  id: string;
  x: number;
  width: number;
  shortWidth: number;
  side: 'left' | 'right';
}

/** Where a label stands: the side of its line, the baseline, whether it is its number alone, and how many things it still covers (0 unless nothing is free). */
export interface SettingLabelPlacement {
  side: 'left' | 'right';
  baseline: number;
  short: boolean;
  covers: number;
}

/** The distance of a label's text from its line [px]. */
const SETTING_LABEL_GAP = 4;

/**
 * Where each setting mark's label stands, in the pixels of the chart's layer (m11 of the first reading, still open at 390 px in the third). A
 * label takes the first of four places that is free at some height, trying each from the foot of the plot upward: whole on its default side of
 * its line, whole on the other side, then, when neither side has a free height, as its number alone on the default side and on the other. A
 * place is free when the label's box covers no curve, no measured mark, no label placed before it, the line of either mark, and stays inside the
 * plot. Only when no place is free does it take the one that covers the fewest, and says how many (`covers`), so the rule that measures the
 * page fails it: a cover is never accepted. `curves` are the drawn pieces of every curve and `marks` the centre and half size of every measured
 * mark. At the finest feed the particle simulation's curve rises through every height of the closed side's label at 390 px, which is why the
 * label may have to leave its side.
 */
export function settingLabelPlacement(
  labels: SettingLabelSpec[],
  curves: { x: number; y: number }[][],
  marks: { x: number; y: number; r: number }[],
  plot: { left: number; top: number; width: number; height: number },
): Record<string, SettingLabelPlacement> {
  const { ascent, descent, pad, foot, step } = SETTING_LABEL;
  const lowest = plot.top + plot.height - foot;
  const highest = plot.top + ascent;
  const out: Record<string, SettingLabelPlacement> = {};
  const placed: { x0: number; x1: number; top: number; bottom: number }[] = [];
  const crosses = (a: { x: number; y: number }, b: { x: number; y: number }, x0: number, x1: number, top: number, bottom: number): boolean => {
    const lo = Math.max(Math.min(a.x, b.x), x0);
    const hi = Math.min(Math.max(a.x, b.x), x1);
    if (lo > hi) return false;
    const at = (x: number) => (a.x === b.x ? a.y : a.y + ((x - a.x) / (b.x - a.x)) * (b.y - a.y));
    const ys = a.x === b.x ? [a.y, b.y] : [at(lo), at(hi)];
    return Math.max(...ys) >= top && Math.min(...ys) <= bottom;
  };
  const hitsAt = (x0: number, x1: number, y: number): number => {
    const top = y - ascent - pad;
    const bottom = y + descent + pad;
    let hits = 0;
    for (const c of curves) for (let i = 1; i < c.length; i++) if (crosses(c[i - 1], c[i], x0, x1, top, bottom)) hits++;
    for (const m of marks) if (m.x + m.r >= x0 && m.x - m.r <= x1 && m.y + m.r >= top && m.y - m.r <= bottom) hits++;
    for (const p of placed) if (p.x1 >= x0 && p.x0 <= x1 && p.bottom >= top && p.top <= bottom) hits++;
    for (const o of labels) if (o.x >= x0 && o.x <= x1) hits++;
    if (x0 < plot.left || x1 > plot.left + plot.width) hits++;
    return hits;
  };
  /** The horizontal span of a label's box on a side of its line, with its margin [px]. */
  const spanOf = (l: SettingLabelSpec, side: 'left' | 'right', short: boolean): { x0: number; x1: number } => {
    const w = short ? l.shortWidth : l.width;
    return side === 'left' ? { x0: l.x - SETTING_LABEL_GAP - w - pad, x1: l.x - SETTING_LABEL_GAP + pad } : { x0: l.x + SETTING_LABEL_GAP - pad, x1: l.x + SETTING_LABEL_GAP + w + pad };
  };
  for (const l of labels) {
    const other = l.side === 'left' ? 'right' : 'left';
    const options = [
      { side: l.side, short: false },
      { side: other, short: false },
      { side: l.side, short: true },
      { side: other, short: true },
    ] as const;
    let chosen: SettingLabelPlacement | null = null;
    let fallback: SettingLabelPlacement | null = null;
    for (const o of options) {
      const { x0, x1 } = spanOf(l, o.side, o.short);
      for (let y = lowest; y >= highest; y -= step) {
        const hits = hitsAt(x0, x1, y);
        if (hits === 0) {
          chosen = { side: o.side, baseline: y, short: o.short, covers: 0 };
          break;
        }
        if (fallback === null || hits < fallback.covers) fallback = { side: o.side, baseline: y, short: o.short, covers: hits };
      }
      if (chosen) break;
    }
    const got = chosen ?? (fallback as SettingLabelPlacement);
    out[l.id] = got;
    const { x0, x1 } = spanOf(l, got.side, got.short);
    placed.push({ x0, x1, top: got.baseline - ascent - pad, bottom: got.baseline + descent + pad });
  }
  return out;
}

/** The entries of a comparison chart's key, in the order its series are drawn; a side with no value anywhere has none. */
export function comparisonKey(series: QuantitySeries): KeyEntry[] {
  const any = (side: 'simulation' | 'population_balance' | 'second_case' | 'third_case', stopped: boolean) => series.points.some((p) => p[side].value !== null && p[side].stopped === stopped);
  const entry = (id: string, label: Text, side: MarkSide, stopped = false): KeyEntry => ({ id, label, ...markOf(side, stopped) });
  const out: KeyEntry[] = [entry('measurement', SIDE_NAME.measurement, 'measurement')];
  if (any('simulation', false)) out.push(entry('simulation', SIDE_NAME.simulation, 'simulation'));
  if (any('simulation', true)) out.push(entry('simulation-stopped', { en: 'Particle simulation, product before the stop', es: 'Simulación de partículas, producto antes de la detención' }, 'simulation', true));
  if (any('population_balance', false)) out.push(entry('population-balance', SIDE_NAME.population_balance, 'population_balance'));
  if (any('second_case', false)) out.push(entry('second-case', series.calibration, 'second_case'));
  if (any('second_case', true)) out.push(entry('second-case-stopped', { en: `${series.calibration.en}, product before the stop`, es: `${series.calibration.es}, producto antes de la detención` }, 'second_case', true));
  const held = series.quantity === 'throughput' && series.points.some((p) => p.third_case.heldBack === true);
  const third: Text = series.quantity !== 'throughput'
    ? series.thirdCalibration
    : held
      ? { en: `${series.thirdCalibration.en}, throughput imposed by its feed where the chamber kept up and held back where it did not take it`, es: `${series.thirdCalibration.es}, capacidad impuesta por su alimentación donde la cámara la siguió y retenida donde no la tomó` }
      : { en: `${series.thirdCalibration.en}, throughput imposed by its feed`, es: `${series.thirdCalibration.es}, capacidad impuesta por su alimentación` };
  if (any('third_case', false)) out.push(entry('third-case', third, 'third_case'));
  if (any('third_case', true)) out.push(entry('third-case-stopped', { en: `${series.thirdCalibration.en}, product before the stop`, es: `${series.thirdCalibration.es}, producto antes de la detención` }, 'third_case', true));
  if (series.points.some((p) => p.paper !== null)) out.push(entry('paper', PAPER_NAME, 'paper'));
  return out;
}

// ---------------------------------------------------------------------------------------------------------------------------------
// What a screen reader gets for a comparison chart and for the size distribution (B1 of the review of 2026-12-02): one table with a row per
// feed class (per sieve size), a column per side the chart draws, and a summary whose extremes run over every series drawn.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface ReaderLayer {
  caption: string;
  /** The first cell is the row header (the feed class or the size), the others name a side with its unit. */
  head: string[];
  rows: string[][];
  summary: string;
  /** The extremes the summary names, for the tests. */
  lowest: { value: number; side: string; at: string };
  highest: { value: number; side: string; at: string };
  /** The side of each column after the first (`measurement`, `simulation`, ...), and for each row whether the cell holds a value: the browser measure counts the marks drawn against them. */
  sides: string[];
  present: boolean[][];
}

const NO_VALUE: Text = { en: 'no value', es: 'sin valor' };

function extremes(cells: { value: number; side: string; at: string }[]): { low: ReaderLayer['lowest']; high: ReaderLayer['highest'] } {
  let low = cells[0];
  let high = cells[0];
  for (const c of cells) {
    if (c.value < low.value) low = c;
    if (c.value > high.value) high = c;
  }
  return { low, high };
}

export const PAPER_NAME: Text = { en: 'The paper’s own simulation', es: 'La simulación propia del artículo' };

/** A side's name starts with a capital letter wherever it begins a column header of a reader table, an entry of a key or an entry of a readout, whatever the case its name has inside a sentence (N7 of the third reading): the one function of the three. */
export const capitalised = (s: string): string => s.charAt(0).toLocaleUpperCase() + s.slice(1);

/** What a stopped run's value is, in a few words, where a readout names it: the mark of a stopped run is drawn for the product of the mass passed before the stop. */
export const STOP_WORDS: Text = { en: 'product before the stop', es: 'producto antes de la detención' };

/** What an imposed value is, in a few words, where a reader table or a readout names it. */
export const IMPOSED_WORDS: Text = { en: 'imposed by its feed', es: 'impuesta por su alimentación' };

/** What a held-back value is, in a few words, where a reader table or a readout names it: the chamber took less than the rate it was given. */
export const HELD_BACK_WORDS: Text = { en: 'the chamber did not take the set rate', es: 'la cámara no tomó la tasa fijada' };

/** The word the shell's readout puts before the measurement's value ("63/52 mm: measured 799 kg/h"). */
const MEASURED_WORD: Text = { en: 'measured', es: 'medido' };

/** The characters of a line of the readout slot, counted at the narrowest card in either language, conservatively (the slot's lines are written for this width). */
export const SLOT_CHARS_PER_LINE = 40;
/** The characters a line of the distribution's slot holds at a desktop width, where its card spans the view: 146 measured at a 1024 px viewport (a card of 780 px), counted as 130. */
export const SLOT_CHARS_PER_LINE_WIDE = 130;

/** What the readout slot of each kind of chart says at rest, before the cursor is on a point. */
export const SLOT_HINT: { comparison: Text; distribution: Text } = {
  comparison: { en: 'The other sides at the feed class under the cursor are read here.', es: 'Aquí se leen los otros lados de la clase de alimentación bajo el cursor.' },
  distribution: { en: 'The curves at the size under the cursor are read here.', es: 'Aquí se leen las curvas del tamaño bajo el cursor.' },
};
const PAPER_NONE: Text = { en: 'the paper states no simulation of this quantity at this point', es: 'el artículo no da una simulación de esta cantidad en este punto' };

interface ComparisonColumn {
  /** The side: `measurement`, `simulation`, `population_balance`, `second_case` or `paper`. */
  id: string;
  name: string;
  cell: (p: SeriesPoint) => { text: string; value: number | null; stopped: boolean; imposed?: boolean; heldBack?: boolean };
}

/** The columns of a comparison chart's reader table and the sides of its readout: one per side drawn (measurement, particle simulation, population balance, the calibration, the paper's own simulation where drawn). A cell without a value says the side's reason in words. */
function comparisonColumns(series: QuantitySeries, num: Num, lang: Lang): ComparisonColumn[] {
  const unit = pick(series.unit, lang);
  const val = (v: number) => `${num(v, { digits: 3 })} ${unit}`;
  const sideCol = (side: 'measurement' | 'simulation' | 'population_balance' | 'second_case' | 'third_case', name: Text): ComparisonColumn | null => {
    if (!series.points.some((p) => p[side].value !== null)) return null;
    return {
      id: side,
      name: pick(name, lang),
      cell: (p) => {
        const m = p[side];
        if (m.value === null) return { text: m.reason ? pick(m.reason, lang) : pick(NO_VALUE, lang), value: null, stopped: false };
        const stopped = m.stopped && m.reason ? ` (${pick(m.reason, lang)})` : '';
        const imposed = m.heldBack ? ` (${pick(HELD_BACK_WORDS, lang)})` : m.imposed ? ` (${pick(IMPOSED_WORDS, lang)})` : '';
        return { text: `${val(m.value)}${stopped}${imposed}`, value: m.value, stopped: m.stopped, imposed: m.imposed === true, heldBack: m.heldBack === true };
      },
    };
  };
  const cols: ComparisonColumn[] = [sideCol('measurement', SIDE_NAME.measurement), sideCol('simulation', SIDE_NAME.simulation), sideCol('population_balance', SIDE_NAME.population_balance), sideCol('second_case', series.calibration), sideCol('third_case', series.thirdCalibration)].filter((c): c is ComparisonColumn => c !== null);
  if (series.points.some((p) => p.paper !== null)) {
    cols.push({ id: 'paper', name: pick(PAPER_NAME, lang), cell: (p) => (p.paper ? { text: val(p.paper.value), value: p.paper.value, stopped: false } : { text: pick(PAPER_NONE, lang), value: null, stopped: false }) });
  }
  return cols;
}

/** The table and the summary of a comparison chart: a row per feed class, a column per side drawn (measurement, particle simulation, population balance, the calibration, the paper's own simulation where drawn). */
export function comparisonReader(series: QuantitySeries, num: Num, lang: Lang): ReaderLayer {
  const unit = pick(series.unit, lang);
  const val = (v: number) => `${num(v, { digits: 3 })} ${unit}`;
  const cols = comparisonColumns(series, num, lang);
  const name = pick(series.name, lang);
  const feed = (p: SeriesPoint) => `${feedClassText(p.feedClass, num)} mm`;
  const drawn: { value: number; side: string; at: string }[] = [];
  const present: boolean[][] = [];
  const rows = series.points.map((p) => {
    const flags: boolean[] = [];
    present.push(flags);
    return [
      feed(p),
      ...cols.map((c) => {
        const r = c.cell(p);
        flags.push(r.value !== null);
        if (r.value !== null) drawn.push({ value: r.value, side: c.name, at: feed(p) });
        return r.text;
      }),
    ];
  });
  const { low, high } = extremes(drawn);
  const summary =
    lang === 'es'
      ? `Gráfico de ${name} por clase de alimentación: ${series.points.length} clases, ${cols.length} lados dibujados (${cols.map((c) => c.name).join(', ')}). Mínimo ${val(low.value)}, ${low.side}, alimentación de ${low.at}; máximo ${val(high.value)}, ${high.side}, alimentación de ${high.at}.`
      : `Chart of ${name} by feed class: ${series.points.length} classes, ${cols.length} sides drawn (${cols.map((c) => c.name).join(', ')}). Lowest ${val(low.value)}, ${low.side}, ${low.at} feed; highest ${val(high.value)}, ${high.side}, ${high.at} feed.`;
  return { caption: lang === 'es' ? `${name} (${unit}) por clase de alimentación` : `${name} (${unit}) by feed class`, head: [lang === 'es' ? 'Clase de alimentación' : 'Feed class', ...cols.map((c) => `${capitalised(c.name)} (${unit})`)], rows, summary, lowest: low, highest: high, sides: cols.map((c) => c.id), present };
}

/**
 * What the shell's readout says on a hover or an arrow key at feed class `i` of a comparison chart (R1 of the third reading): ONE short line, the
 * feed class and the measurement with its unit ("63/52 mm: measured 799 kg/h"), because the shell gives a filling chart what its readout leaves and
 * keeps the readout's tallest height, so a readout that named every side shrank the plot for good. The other sides are read in the view's own
 * slot of a fixed height (`comparisonSlot`).
 */
export function comparisonReadout(series: QuantitySeries, i: number, num: Num, lang: Lang): string {
  const p = series.points[i];
  const head = `${feedClassText(p.feedClass, num)} mm`;
  const m = p.measurement;
  return m.value === null ? `${head}: ${pick(NO_VALUE, lang)}` : `${head}: ${pick(MEASURED_WORD, lang)} ${num(m.value, { digits: 3 })} ${pick(series.unit, lang)}`;
}

/** The sides a comparison chart's slot names, after the measurement the shell's line carries: each side drawn at some feed class (the particle simulation, the population balance, the calibration, the paper's own simulation where one point has it). */
const OTHER_SIDES = ['simulation', 'population_balance', 'second_case', 'third_case', 'paper'];

/** What the view's readout slot says at feed class `i` of a comparison chart: every side drawn there other than the measurement, its name capitalised, with its value and unit, with "(product before the stop)" for a run that stopped, or "no value" (the reason stays in the note under the chart and in the reader table). Entries are joined with "; ". */
export function comparisonSlot(series: QuantitySeries, i: number, num: Num, lang: Lang): string {
  const p = series.points[i];
  return comparisonColumns(series, num, lang)
    .filter((c) => OTHER_SIDES.includes(c.id))
    .map((c) => {
      const r = c.cell(p);
      const name = capitalised(c.name);
      if (r.value === null) return `${name}: ${pick(NO_VALUE, lang)}`;
      return `${name} ${num(r.value, { digits: 3 })} ${pick(series.unit, lang)}${r.stopped ? ` (${pick(STOP_WORDS, lang)})` : ''}${r.heldBack ? ` (${pick(HELD_BACK_WORDS, lang)})` : r.imposed ? ` (${pick(IMPOSED_WORDS, lang)})` : ''}`;
    })
    .join('; ');
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The product size distribution as the view draws it: the shell chart holds one series, the measured sieves, on x values that are the sorted
// union of the document's sieve grid and the measured sieves; every curve is drawn by the view in its own overlay, over the same x values.
// ---------------------------------------------------------------------------------------------------------------------------------

/** A curve of the distribution, over the chart's x values; a null value is a gap (the particle simulation states nothing below its smallest sphere). */
export interface DistributionCurve {
  id: 'simulation' | 'pb' | 'pb-low' | 'pb-high' | 'second-case' | 'third-case';
  /** The curve's label as the reader table and the key say it (a run that stopped says its product is that of the mass passed before the stop). */
  label: Text;
  /** The curve's name without the clause of a stop: what the readout slot starts its entry with. */
  name: Text;
  /** The curve is the product of a run that did not complete. */
  stopped: boolean;
  color: string;
  /** The line pattern; undefined is a solid line. */
  dash?: number[];
  width: number;
  values: (number | null)[];
}

export interface DistributionChart {
  /** The chart's x values [mm], ascending. */
  x: number[];
  /** The measured sieves' passing at the x values where a measured sieve stands, null elsewhere. */
  measured: (number | null)[];
  curves: DistributionCurve[];
  css_mm: number;
  oss_mm: number;
}

/** The long dashes of the population balance, the short dashes of the two ends of its spread, the dash-dot of the calibration, the dash-dot-dot of the calibration fed at the measured throughput and the dots of a run that stopped. */
export const CURVE_PATTERNS = { populationBalance: [9, 4], spread: [4, 3], calibration: [8, 3, 2, 3], thirdCase: [12, 3, 2, 3, 2, 3], stopped: [2, 4] } as const;

const SPREAD_LOW: Text = { en: 'Population balance, low end of the spread', es: 'Balance poblacional, extremo bajo de la dispersión' };
const SPREAD_HIGH: Text = { en: 'Population balance, high end of the spread', es: 'Balance poblacional, extremo alto de la dispersión' };

const stopClauseLabel = (name: Text, kg: string): Text => ({ en: `${name.en}, product of the ${kg} kg passed before the stop`, es: `${name.es}, producto de los ${kg} kg pasados antes de la detención` });

/** The chart of a point's distribution: the x values, the measured series on them and the four curves (the population balance with the two ends of its spread) with the pattern each is drawn with. */
export function distributionChart(run: DemRun, p: DemPoint, num: Num): DistributionChart {
  const d = distributionOf(run, p);
  const x = [...new Set([...d.sieves, ...d.measured.sieves])].sort((a, b) => a - b);
  const onGrid = (values: (number | null)[]): (number | null)[] =>
    x.map((s) => {
      const k = d.sieves.indexOf(s);
      return k < 0 ? null : (values[k] ?? null);
    });
  const measured = x.map((s) => {
    const k = d.measured.sieves.indexOf(s);
    return k < 0 ? null : (d.measured.passing[k] ?? null);
  });
  const kg = (s: DemRunBlock) => num(finalAttempt(s).mass_passed_kg, { digits: 3 });
  const short = secondCaseName(run, true, num);
  const third = thirdCaseName(true);
  const curves: DistributionCurve[] = [
    {
      id: 'simulation',
      label: d.simulationStopped ? stopClauseLabel(SIDE_NAME.simulation, kg(p.simulation)) : SIDE_NAME.simulation,
      name: SIDE_NAME.simulation,
      stopped: d.simulationStopped,
      color: d.simulationStopped ? MARK_COLORS.stopped : MARK_COLORS.simulation,
      dash: d.simulationStopped ? [...CURVE_PATTERNS.stopped] : undefined,
      width: 2.2,
      values: onGrid(d.simulation),
    },
    { id: 'pb', label: SIDE_NAME.population_balance, name: SIDE_NAME.population_balance, stopped: false, color: MARK_COLORS.population_balance, dash: [...CURVE_PATTERNS.populationBalance], width: 2.2, values: onGrid(d.populationBalance) },
    { id: 'pb-low', label: SPREAD_LOW, name: SPREAD_LOW, stopped: false, color: MARK_COLORS.population_balance, dash: [...CURVE_PATTERNS.spread], width: 1.2, values: onGrid(d.populationBalanceLow) },
    { id: 'pb-high', label: SPREAD_HIGH, name: SPREAD_HIGH, stopped: false, color: MARK_COLORS.population_balance, dash: [...CURVE_PATTERNS.spread], width: 1.2, values: onGrid(d.populationBalanceHigh) },
    { id: 'second-case', label: d.secondCaseStopped ? stopClauseLabel(short, kg(p.second_case)) : short, name: short, stopped: d.secondCaseStopped, color: MARK_COLORS.second_case, dash: [...CURVE_PATTERNS.calibration], width: 2.2, values: onGrid(d.secondCase) },
    { id: 'third-case', label: d.thirdCaseStopped ? stopClauseLabel(third, kg(p.third_case)) : third, name: third, stopped: d.thirdCaseStopped, color: MARK_COLORS.third_case, dash: [...CURVE_PATTERNS.thirdCase], width: 2.2, values: onGrid(d.thirdCase) },
  ];
  return { x, measured, curves, css_mm: d.css_mm, oss_mm: d.oss_mm };
}

/** The curves of a point's distribution (the chart's, without its x). */
export const distributionCurves = (run: DemRun, p: DemPoint, num: Num): DistributionCurve[] => distributionChart(run, p, num).curves;

const MEASURED_NAME: Text = { en: 'Measured sieves', es: 'Tamices medidos' };

/** The key of the distribution: the measured sieves as squares, each curve with its pattern; the two ends of the spread, drawn alike, are one entry. No two entries have the same shape and pattern. */
export function distributionKey(run: DemRun, p: DemPoint, num: Num): KeyEntry[] {
  const out: KeyEntry[] = [{ id: 'measured', label: MEASURED_NAME, color: MARK_COLORS.measurement, shape: 'square' }];
  for (const c of distributionCurves(run, p, num)) {
    if (c.id === 'pb-high') continue;
    const label: Text = c.id === 'pb-low' ? { en: 'Population balance, the two ends of its spread', es: 'Balance poblacional, los dos extremos de su dispersión' } : c.label;
    out.push({ id: c.id === 'pb-low' ? 'pb-spread' : c.id, label, color: c.color, shape: 'line', dash: c.dash, width: c.width });
  }
  return out;
}

const OFF_GRID: Text = { en: 'no value: this size is not on the curve’s grid', es: 'sin valor: este tamaño no está en la malla de la curva' };
const NOT_SIEVE: Text = { en: 'not a measured sieve', es: 'no es un tamiz medido' };
const NO_CURVE: Text = { en: 'no product curve at this point', es: 'sin curva de producto en este punto' };

/** The words of a curve's missing value at size `x` [mm]: a size off its grid, a run with no product, or a size below the smallest sphere of the particle simulation. */
function curveReason(run: DemRun, p: DemPoint, curve: DistributionCurve, x: number, num: Num, lang: Lang): string {
  if (!distributionOf(run, p).sieves.includes(x)) return pick(OFF_GRID, lang);
  if (curve.id === 'simulation' || curve.id === 'second-case' || curve.id === 'third-case') {
    const block = curve.id === 'simulation' ? p.simulation : curve.id === 'second-case' ? p.second_case : p.third_case;
    if (!block.product) return pick(NO_CURVE, lang);
    const smallest = num(run.settings.minimum_sphere_mm, { digits: 2 });
    return lang === 'es' ? `sin pasante bajo su esfera más pequeña (${smallest} mm)` : `no passing below its smallest sphere (${smallest} mm)`;
  }
  return pick(NO_VALUE, lang);
}

/** The table and the summary of the size distribution: a row per size, a column per curve drawn, extremes over every curve; a cell without a value says the curve's reason in words, and a header of a run that stopped says its product is that of the mass passed before the stop. */
export function distributionReader(run: DemRun, point: DemPoint, num: Num, lang: Lang): ReaderLayer {
  const c = distributionChart(run, point, num);
  const cols = [{ id: 'measured', name: pick(MEASURED_NAME, lang), values: c.measured, curve: null as DistributionCurve | null }, ...c.curves.map((k) => ({ id: k.id as string, name: pick(k.label, lang), values: k.values, curve: k as DistributionCurve | null }))];
  const sizeText = (s: number) => `${num(s, { digits: 3 })} mm`;
  const drawn: { value: number; side: string; at: string }[] = [];
  const present: boolean[][] = [];
  const rows = c.x.map((s, i) => {
    const flags: boolean[] = [];
    present.push(flags);
    return [
      sizeText(s),
      ...cols.map((col) => {
        const v = col.values[i];
        flags.push(v !== null);
        if (v === null) return col.curve ? curveReason(run, point, col.curve, s, num, lang) : pick(NOT_SIEVE, lang);
        drawn.push({ value: v, side: col.name, at: sizeText(s) });
        return `${num(v, { digits: 3 })} %`;
      }),
    ];
  });
  const { low, high } = extremes(drawn);
  const val = (v: number) => `${num(v, { digits: 3 })} %`;
  const summary =
    lang === 'es'
      ? `Pasante acumulado contra tamaño: ${c.x.length} tamaños, ${cols.length} curvas (${cols.map((k) => k.name).join(', ')}). Mínimo ${val(low.value)}, ${low.side}, a ${low.at}; máximo ${val(high.value)}, ${high.side}, a ${high.at}.`
      : `Cumulative passing against size: ${c.x.length} sizes, ${cols.length} curves (${cols.map((k) => k.name).join(', ')}). Lowest ${val(low.value)}, ${low.side}, at ${low.at}; highest ${val(high.value)}, ${high.side}, at ${high.at}.`;
  return { caption: lang === 'es' ? 'Pasante acumulado contra tamaño' : 'Cumulative passing against size', head: [lang === 'es' ? 'Tamaño' : 'Size', ...cols.map((k) => `${capitalised(k.name)} (%)`)], rows, summary, lowest: low, highest: high, sides: cols.map((k) => k.id), present };
}

/** What the shell's readout says on a hover or an arrow key at position `i` of the distribution's x values (R1 of the third reading): one short line, the size and the measured sieve ("9.5 mm: measured 87.3 %"), or the size and the words of the reader table where it is not a measured sieve. Every curve is read in the view's slot (`distributionSlot`). */
export function distributionReadout(run: DemRun, point: DemPoint, i: number, num: Num, lang: Lang): string {
  const c = distributionChart(run, point, num);
  const size = `${num(c.x[i], { digits: 3 })} mm`;
  const v = c.measured[i];
  return v === null ? `${size}: ${pick(NOT_SIEVE, lang)}` : `${size}: ${pick(MEASURED_WORD, lang)} ${num(v, { digits: 3 })} %`;
}

/** What the view's readout slot says at position `i` of the distribution: the passing of every curve that has a value at that size (a curve with none is not named; "no value" where none has one), its name capitalised, "(product before the stop)" for a curve of a run that stopped. Entries are joined with "; ". */
export function distributionSlot(run: DemRun, point: DemPoint, i: number, num: Num, lang: Lang): string {
  const c = distributionChart(run, point, num);
  const parts = c.curves.flatMap((k) => (k.values[i] === null ? [] : [`${capitalised(pick(k.name, lang))}${k.stopped ? `, ${pick(STOP_WORDS, lang)}` : ''} ${num(k.values[i] as number, { digits: 3 })} %`]));
  return parts.length ? parts.join('; ') : pick(NO_VALUE, lang);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Which side is nearer the measurement, as a sentence that never reads as agreement for a verdict that is not met.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The sides that state no value, as the sentence under the axis: each side named in words with the feed classes where it states none. Null when every side states a value. */
export function noValueNote(series: QuantitySeries, num: Num): Text | null {
  const bySide = (side: 'simulation' | 'population_balance' | 'second_case' | 'third_case') => series.points.filter((p) => p[side].value === null && p[side].reason !== null).map((p) => `${feedClassText(p.feedClass, num)} mm`);
  const name = (side: 'simulation' | 'population_balance' | 'second_case' | 'third_case'): Text => (side === 'second_case' ? series.calibration : side === 'third_case' ? series.thirdCalibration : SIDE_NAME[side]);
  const parts = (['simulation', 'population_balance', 'second_case', 'third_case'] as const).flatMap((side) => {
    const at = bySide(side);
    return at.length === 0 ? [] : [{ side, at }];
  });
  if (!parts.length) return null;
  return {
    en: `No value: ${parts.map((p) => `${name(p.side).en} at ${p.at.join(', ')}`).join('; ')}`,
    es: `Sin valor: ${parts.map((p) => `${name(p.side).es} en ${p.at.join(', ')}`).join('; ')}`,
  };
}

export interface Nearer {
  /** The side nearer the measurement, or null when fewer than two sides state a value. */
  side: 'simulation' | 'population_balance' | null;
  /** The percentage of each side's value from the measurement's, null where the side states none. */
  simulationPct: number | null;
  populationBalancePct: number | null;
}

/** For a quantity of the comparison at a point: the percentage each side is from the measurement and which one is nearer. */
export function nearer(p: DemPoint, q: ChartQuantity): Nearer {
  const vq = CHART_VERDICT_QUANTITY[q];
  const m = q === 'p80' ? sideP80(p, 'measurement') : sideValue(p, 'measurement', vq);
  const s = q === 'p80' ? sideP80(p, 'simulation') : sideValue(p, 'simulation', vq);
  const b = q === 'p80' ? sideP80(p, 'population_balance') : sideValue(p, 'population_balance', vq);
  const sp = relativeError(s, m);
  const bp = relativeError(b, m);
  // a run that did not complete is compared with nothing: no relative difference is computed for its product either
  const simulationPct = sp === null || !isComplete(p.simulation) ? null : Math.abs(sp) * 100;
  const populationBalancePct = bp === null ? null : Math.abs(bp) * 100;
  const side = simulationPct === null || populationBalancePct === null ? null : simulationPct <= populationBalancePct ? 'simulation' : 'population_balance';
  return { side, simulationPct, populationBalancePct };
}

/** A verdict that is not met and that the package's rule does not resolve says so, as the unresolved `met` does (m4 of the review of 2026-12-02). */
const UNRESOLVED_CLAUSE: Text = { en: 'not resolved by the package’s rule', es: 'sin resolver por la regla del paquete' };
const unresolvedNotMet = (cell: Pick<DemVerdictCell, 'verdict' | 'resolved'>): boolean => cell.verdict === 'not met' && cell.resolved === false;
const stateClause = (st: VerdictState, cell: Pick<DemVerdictCell, 'verdict' | 'resolved'>): Text => (unresolvedNotMet(cell) ? { en: `${STATE_CLAUSE[st].en}, ${UNRESOLVED_CLAUSE.en}`, es: `${STATE_CLAUSE[st].es}, ${UNRESOLVED_CLAUSE.es}` } : STATE_CLAUSE[st]);

const STATE_CLAUSE: Record<VerdictState, Text> = {
  met: { en: 'within the band', es: 'dentro de la banda' },
  'met-unresolved': { en: 'within the band, not resolved by the package’s rule', es: 'dentro de la banda, sin resolver por la regla del paquete' },
  'not-met': { en: 'not within the band', es: 'fuera de la banda' },
  'not-compared': { en: 'not compared', es: 'sin comparar' },
  imposed: { en: 'imposed by its feed, not a prediction', es: 'impuesta por su alimentación, no es una predicción' },
  'held-back': { en: 'held back by the level, not a prediction', es: 'retenida por el nivel, no es una predicción' },
};

/** The sentence under a comparison chart for a point: which side is nearer the measurement and by how many percent, then each side's verdict in words. */
export function nearerSentence(run: DemRun, pointIndex: number, q: ChartQuantity, num: Num = plain): Text {
  const p = run.points[pointIndex];
  const vq = CHART_VERDICT_QUANTITY[q];
  const n = nearer(p, q);
  const feed = feedClassText(p.feed_class, num);
  const band = cellOf(p, 'simulation_vs_measured', vq).band;
  const bandName: Text =
    q === 'p80'
      ? { en: `${num(band * 100, { digits: 2 })} percent band of the reduction ratio F80/P80`, es: `banda de ${num(band * 100, { digits: 2 })} por ciento de la razón de reducción F80/P80` }
      : { en: `${num(band * 100, { digits: 2 })} percent band`, es: `banda de ${num(band * 100, { digits: 2 })} por ciento` };
  const pct = (v: number) => num(v, { digits: 3 });
  const simCell = cellOf(p, 'simulation_vs_measured', vq);
  const pbCell = cellOf(p, 'population_balance_vs_measured', vq);
  const status = (cell: DemVerdictCell, has: boolean): Text => {
    const st = verdictState(cell);
    if (!has && st === 'not-compared') return { en: `states no value to compare (${basisText(cell.basis, p).en})`, es: `no entrega valor que comparar (${basisText(cell.basis, p).es})` };
    if (st === 'not-compared') return { en: `${STATE_CLAUSE[st].en} (${basisText(cell.basis, p).en})`, es: `${STATE_CLAUSE[st].es} (${basisText(cell.basis, p).es})` };
    return stateClause(st, cell);
  };
  const sName = SIDE_NAME.simulation;
  const bName = SIDE_NAME.population_balance;
  const esThe = (side: 'simulation' | 'population_balance') => (side === 'simulation' ? 'la simulación de partículas' : 'el balance poblacional');
  const esOf = (side: 'simulation' | 'population_balance') => (side === 'simulation' ? 'de la simulación de partículas' : 'del balance poblacional');
  let lead: Text;
  if (n.side) {
    const near = n.side === 'simulation' ? sName : bName;
    const far = n.side === 'simulation' ? bName : sName;
    const nearPct = n.side === 'simulation' ? n.simulationPct! : n.populationBalancePct!;
    const farPct = n.side === 'simulation' ? n.populationBalancePct! : n.simulationPct!;
    lead = {
      en: `At ${feed} mm the ${near.en} is nearer the measurement: ${pct(nearPct)} percent away, against ${pct(farPct)} percent for the ${far.en}.`,
      es: `Con ${feed} mm ${esThe(n.side)} está más cerca de la medición: a ${pct(nearPct)} por ciento, frente a ${pct(farPct)} por ciento ${esOf(n.side === 'simulation' ? 'population_balance' : 'simulation')}.`,
    };
  } else if (n.simulationPct !== null || n.populationBalancePct !== null) {
    const onlySide = n.simulationPct !== null ? 'simulation' : 'population_balance';
    const only = onlySide === 'simulation' ? sName : bName;
    const v = n.simulationPct ?? n.populationBalancePct!;
    lead = {
      en: `At ${feed} mm only the ${only.en} states a value: ${pct(v)} percent from the measurement.`,
      es: `Con ${feed} mm solo ${esThe(onlySide)} entrega un valor: a ${pct(v)} por ciento de la medición.`,
    };
  } else {
    lead = { en: `At ${feed} mm neither the particle simulation nor the population balance states a value.`, es: `Con ${feed} mm ni la simulación de partículas ni el balance poblacional entregan un valor.` };
  }
  const sc = status(simCell, n.simulationPct !== null);
  const bc = status(pbCell, n.populationBalancePct !== null);
  return {
    en: `${lead.en} Against the ${bandName.en}: particle simulation ${sc.en}; population balance ${bc.en}.`,
    es: `${lead.es} Frente a la ${bandName.es}: simulación de partículas ${sc.es}; balance poblacional ${bc.es}.`,
  };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The paper's own simulation: context for the reader, used in no verdict. Present at the points where the package holds a reading of it.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface PaperValue {
  value: number;
  source: string;
  /** The relative difference of the paper's own value against the measurement [fraction]: (paper - measured) / measured. */
  relativeToMeasured: number | null;
}

export interface PaperSimulation {
  throughput: PaperValue | null;
  netPower: PaperValue | null;
}

/** The paper's own simulation at a point, with its relative differences against the measurement; null where the point has none (nothing is drawn or said for it). */
export function paperSimulation(p: DemPoint): PaperSimulation | null {
  const ps = p.paper_simulation;
  if (!ps) return null;
  const mk = (v: { value: number; source: string } | null, measured: number): PaperValue | null => (v ? { value: v.value, source: v.source, relativeToMeasured: relativeError(v.value, measured) } : null);
  return { throughput: mk(ps.throughput_kg_h, p.measured.throughput_kg_h.value), netPower: mk(ps.net_power_kw, p.measured.net_power_kw.value) };
}

/** Whether any point of the document carries the paper's own simulation. */
export const hasPaperSimulation = (run: DemRun): boolean => run.points.some((p) => paperSimulation(p) !== null);

/** The sentence of the sources: each value with its source and its difference against the measurement, in numbers and with no verdict word. */
export function paperSentence(p: DemPoint, num: Num): Text | null {
  const ps = paperSimulation(p);
  if (!ps) return null;
  const dir = (f: number, en: boolean) => (f < 0 ? (en ? 'below' : 'por debajo del') : f > 0 ? (en ? 'above' : 'por encima del') : en ? 'at' : 'igual al');
  const part = (label: Text, unit: string, v: PaperValue | null): Text | null =>
    v === null || v.relativeToMeasured === null
      ? null
      : {
          en: `${label.en} ${num(v.value, { digits: 3 })} ${unit} (${v.source}), ${num(Math.abs(v.relativeToMeasured) * 100, { digits: 3 })} percent ${dir(v.relativeToMeasured, true)} the measured value`,
          es: `${label.es} ${num(v.value, { digits: 3 })} ${unit} (${v.source}), ${num(Math.abs(v.relativeToMeasured) * 100, { digits: 3 })} por ciento ${dir(v.relativeToMeasured, false)} valor medido`,
        };
  const parts = [part({ en: 'net power', es: 'potencia neta' }, 'kW', ps.netPower), part({ en: 'throughput', es: 'capacidad' }, 'kg/h', ps.throughput)].filter((x): x is Text => x !== null);
  if (!parts.length) return null;
  return { en: `${parts.map((x) => x.en).join('; ')}.`, es: `${parts.map((x) => x.es).join('; ')}.` };
}

/** The sentence near the verdict table: what the verdicts are about. */
export const VERDICT_SCOPE: Text = {
  en: 'The verdicts of this view are about the particle simulation as the package crushdem implements it, not about the published study, whose own simulation is the mark described in the comparison charts.',
  es: 'Los veredictos de esta vista se refieren a la simulación de partículas tal como la implementa el paquete crushdem, no al estudio publicado, cuya propia simulación es la marca descrita en los gráficos de comparación.',
};

/** What the spread of the population balance is, in the reader's words: the ranges King gives for cone crushers (the document's `preset.ranges_source` is the source text). */
export const SPREAD_NAME: Text = {
  en: 'the spread over the ranges King gives for cone crushers',
  es: 'la dispersión sobre los rangos que King da para chancadoras de cono',
};

// ---------------------------------------------------------------------------------------------------------------------------------
// The product size distribution of a point.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface DistributionSeries {
  sieves: number[];
  simulation: (number | null)[];
  /** The mass passed before the stop of a run that did not complete: its product is that of the mass passed so far. */
  simulationStopped: boolean;
  populationBalance: (number | null)[];
  populationBalanceLow: (number | null)[];
  populationBalanceHigh: (number | null)[];
  /** The calibration's product (its own run); a gap where it states none. */
  secondCase: (number | null)[];
  /** The calibration's run did not complete: its curve is the product of the mass passed before the stop. */
  secondCaseStopped: boolean;
  /** The product of the calibration fed at the measured throughput (its own run); a gap where it states none. */
  thirdCase: (number | null)[];
  /** That run did not complete: its curve is the product of the mass passed before the stop. */
  thirdCaseStopped: boolean;
  measured: { sieves: number[]; passing: (number | null)[] };
  css_mm: number;
  oss_mm: number;
}

export function distributionOf(run: DemRun, p: DemPoint): DistributionSeries {
  const sim = p.simulation.product;
  return {
    sieves: [...p.population_balance.product.sieves_mm],
    simulation: sim ? [...sim.passing_pct] : p.population_balance.product.sieves_mm.map(() => null),
    simulationStopped: !isComplete(p.simulation),
    secondCase: p.second_case.product ? [...p.second_case.product.passing_pct] : p.population_balance.product.sieves_mm.map(() => null),
    secondCaseStopped: !isComplete(p.second_case),
    thirdCase: p.third_case.product ? [...p.third_case.product.passing_pct] : p.population_balance.product.sieves_mm.map(() => null),
    thirdCaseStopped: !isComplete(p.third_case),
    populationBalance: [...p.population_balance.product.passing_pct],
    populationBalanceLow: [...p.population_balance.band.passing_low_pct],
    populationBalanceHigh: [...p.population_balance.band.passing_high_pct],
    measured: { sieves: [...p.measured.product.sieves_mm], passing: [...p.measured.product.passing_pct] },
    css_mm: run.settings.css_mm,
    oss_mm: run.settings.oss_mm,
  };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The verdict table of a point: the three quantities by the three pairs of sides.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface VerdictRow {
  pair: PairKey;
  quantity: Quantity;
  first: number | null;
  second: number | null;
  relativeError: number | null;
  band: number;
  state: VerdictState;
  resolved: boolean | null;
  basis: Text | null;
}

export function verdictRows(p: DemPoint): VerdictRow[] {
  return PAIRS.flatMap((pair) =>
    QUANTITIES.map((q): VerdictRow => {
      const c = cellOf(p, pair, q);
      return {
        pair,
        quantity: q,
        first: c.first,
        second: c.second,
        relativeError: c.relative_error,
        band: c.band,
        state: verdictState(c),
        resolved: c.resolved,
        basis: c.verdict === 'not compared' ? basisText(c.basis, p) : null,
      };
    }),
  );
}

/** How many of the document's verdicts are met, not met and not compared (the summary of the whole document). */
export function verdictCounts(run: DemRun): { met: number; unresolved: number; notMet: number; notCompared: number; total: number } {
  let met = 0;
  let unresolved = 0;
  let notMet = 0;
  let notCompared = 0;
  for (const p of run.points) for (const pair of PAIRS) for (const q of QUANTITIES) {
    const v = p.verdicts[pair][q].verdict;
    if (v === 'met') {
      met++;
      if (p.verdicts[pair][q].resolved === false) unresolved++;
    }
    else if (v === 'not met') notMet++;
    else notCompared++;
  }
  return { met, unresolved, notMet, notCompared, total: met + notMet + notCompared };
}

/** A count and the verb that agrees with it: "1 se cumple", "2 se cumplen" (N3 of the second reading of 2026-12-02). */
const agree = (n: number, one: string, many: string): string => `${n} ${n === 1 ? one : many}`;

/** The summary sentence of the verdicts of the whole document, from its counts. */
export function verdictSummary(run: DemRun): Text {
  const c = verdictCounts(run);
  const un: Text = c.unresolved ? { en: ` (${c.unresolved} of them not resolved by the package\u2019s rule)`, es: ` (${c.unresolved} de ellos sin resolver por la regla del paquete)` } : { en: '', es: '' };
  return {
    en: `Of the ${c.total} verdicts of the product’s case at the three points, ${c.met} met${un.en}, ${c.notMet} not met and ${c.notCompared} not compared. A verdict that is met is within the band; one that is not met or not compared is outside it or not judged.`,
    es: `De los ${c.total} veredictos del caso del producto en los tres puntos, ${agree(c.met, 'se cumple', 'se cumplen')}${un.es}, ${agree(c.notMet, 'no se cumple', 'no se cumplen')} y ${agree(c.notCompared, 'no se compara', 'no se comparan')}. Un veredicto que se cumple está dentro de la banda; uno que no se cumple o no se compara está fuera de ella o sin juzgar.`,
  };
}

/** The laboratory machine named in the reader's language and with its article: "the laboratory jaw crusher of Barrios et al. 2020". */
export function labMachine(name: string, lang: Lang): string {
  const m = /^Laboratory jaw crusher of (.+)$/.exec(name);
  if (!m) return name;
  return lang === 'es' ? `la chancadora de mandíbula de laboratorio de ${m[1]}` : `the laboratory jaw crusher of ${m[1]}`;
}

/** The decimals each quantity of the verdict table is written with, so a column reads at one precision. */
export const QUANTITY_DECIMALS: Record<Quantity, number> = { throughput: 1, net_power: 3, reduction_ratio: 2 };

// ---------------------------------------------------------------------------------------------------------------------------------
// The per-stroke series of a run.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The mean of the per-stroke plate power over the steady window [W]; null for a run without one. */
export function windowMeanPower(s: DemSimulation): number | null {
  if (!s.window) return null;
  const { first_stroke: a, last_stroke: b } = s.window;
  let sum = 0;
  let n = 0;
  s.series.stroke.forEach((stroke, i) => {
    if (stroke >= a && stroke <= b) {
      sum += s.series.plate_power_w[i];
      n++;
    }
  });
  return n ? sum / n : null;
}

/** The range of the per-stroke power axis [W]: from zero, or from below the lowest stroke when a stroke's power is negative, to above the highest. */
export function powerRange(s: DemSimulation): [number, number] {
  const lo = Math.min(...s.series.plate_power_w);
  const hi = Math.max(...s.series.plate_power_w);
  return [lo < 0 ? lo * 1.15 : 0, hi * 1.12];
}

/** The stroke a chart click chooses: the stroke at index `i` of the per-stroke series, as a cursor position (the end of that stroke), clamped to the replay. */
export function cursorOfStrokeIndex(s: DemSimulation, i: number): number | null {
  const r = s.replay;
  if (!r) return null;
  const stroke = s.series.stroke[Math.max(0, Math.min(s.series.stroke.length - 1, i))];
  const [lo, hi] = cursorRange(r);
  return Math.max(lo, Math.min(hi, stroke));
}

/** The mass passed at the stroke the cursor stands in [kg] (the series' value at the end of the stroke the cursor is in). */
export function passedAt(s: DemSimulation, cursor: number): number | null {
  const stroke = Math.max(1, Math.ceil(cursor - 1e-9));
  const i = s.series.stroke.indexOf(stroke);
  return i < 0 ? null : s.series.passed_kg[i];
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The second case, a calibration: the open side read from one observation of the measured product. It is named so wherever it is drawn or
// judged, it is never counted with the product's case, and its one verdict that is not held out is marked.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The name of the calibration, with what it read, from the document: the full name, or the short one for a key. */
export function secondCaseName(run: DemRun, short = false, num: Num = plain): Text {
  const x = num(run.second_case.read.open_side_mm, { digits: 3 });
  return short
    ? { en: `Calibration (open side ${x} mm)`, es: `Calibración (lado abierto ${x} mm)` }
    : { en: `Calibration: open side ${x} mm, read from the measured product`, es: `Calibración: lado abierto de ${x} mm, leído del producto medido` };
}

/** Why the one verdict that is not held out is not: the open side was read from the product's top size. */
export const NOT_HELD_OUT_NOTE: Text = {
  en: 'not held out: the open side was read from this product’s top size',
  es: 'no reservado: el lado abierto se leyó del tamaño máximo de este producto',
};
export const HELD_OUT_WORD: Text = { en: 'held out', es: 'reservado' };

/** The words of a verdict's `held_out`: a word, never a colour alone; the one not held out carries its reason. */
export const heldOutWord = (heldOut: boolean): Text => (heldOut ? HELD_OUT_WORD : NOT_HELD_OUT_NOTE);

export interface SecondCaseRow extends Omit<VerdictRow, 'pair'> {
  pair: typeof SECOND_PAIR;
  heldOut: boolean;
}

/** The three verdict rows of the calibration at a point, each with its `held_out` from the document. */
export function secondCaseRows(p: DemPoint): SecondCaseRow[] {
  return QUANTITIES.map((q): SecondCaseRow => {
    const c = cellOf(p, SECOND_PAIR, q);
    return {
      pair: SECOND_PAIR,
      quantity: q,
      first: c.first,
      second: c.second,
      relativeError: c.relative_error,
      band: c.band,
      state: verdictState(c),
      resolved: c.resolved,
      basis: c.verdict === 'not compared' ? basisText(c.basis, p, 'second_case') : null,
      heldOut: c.held_out,
    };
  });
}

export interface SecondCaseCounts {
  met: number;
  unresolved: number;
  notMet: number;
  notCompared: number;
  total: number;
  /** How many of the total rest on a quantity no input of the calibration read. */
  heldOut: number;
}

/** The counts of the calibration's own verdicts (never added to the product's). */
export function secondCaseCounts(run: DemRun): SecondCaseCounts {
  const out: SecondCaseCounts = { met: 0, unresolved: 0, notMet: 0, notCompared: 0, total: 0, heldOut: 0 };
  for (const p of run.points) for (const q of QUANTITIES) {
    const c = cellOf(p, SECOND_PAIR, q);
    out.total++;
    if (c.held_out) out.heldOut++;
    if (c.verdict === 'met') {
      out.met++;
      if (c.resolved === false) out.unresolved++;
    } else if (c.verdict === 'not met') out.notMet++;
    else out.notCompared++;
  }
  return out;
}

/** The quantities the calibration's inputs read (`informed`), in the reader's words. */
const informedNames = (run: DemRun, lang: Lang): string => run.second_case.informed.map((q) => lowerFirst(QUANTITY_NAME[q][lang])).join(lang === 'es' ? ' y ' : ' and ');

/** A name set inside a sentence: its first letter in lower case, the rest as written (a symbol such as F80/P80 keeps its case). */
function lowerFirst(s: string): string {
  return s.charAt(0).toLowerCase() + s.slice(1);
}

/** The summary of the calibration's verdicts: its own counts, how many are held out, and which are not. */
export function secondCaseSummary(run: DemRun, num: Num = plain): Text {
  const c = secondCaseCounts(run);
  const name = secondCaseName(run, false, num);
  const un: Text = c.unresolved ? { en: ` (${c.unresolved} of them not resolved by the package’s rule)`, es: ` (${c.unresolved} de ellos sin resolver por la regla del paquete)` } : { en: '', es: '' };
  return {
    en: `${name.en}. Of its ${c.total} verdicts, ${c.met} met${un.en}, ${c.notMet} not met and ${c.notCompared} not compared; ${c.heldOut} of them are held out. Not held out: ${informedNames(run, 'en')} (${NOT_HELD_OUT_NOTE.en.replace(/^not held out: /, '')}). These counts are the calibration’s own and are not added to those of the product’s case.`,
    es: `${name.es}. De sus ${c.total} veredictos, ${agree(c.met, 'se cumple', 'se cumplen')}${un.es}, ${agree(c.notMet, 'no se cumple', 'no se cumplen')} y ${agree(c.notCompared, 'no se compara', 'no se comparan')}; ${c.heldOut === 1 ? '1 de ellos es reservado' : `${c.heldOut} de ellos son reservados`}. No reservado: ${informedNames(run, 'es')} (${NOT_HELD_OUT_NOTE.es.replace(/^no reservado: /, '')}). Estas cuentas son las propias de la calibración y no se suman a las del caso del producto.`,
  };
}

/** The sentence of the calibration at a point and a chart quantity: its value, its relative error, its verdict's state in words, held out or not. Never agreement for a verdict that is not met or not compared. */
export function secondCaseSentence(run: DemRun, pointIndex: number, q: ChartQuantity, num: Num = plain): Text {
  const p = run.points[pointIndex];
  const vq = CHART_VERDICT_QUANTITY[q];
  const cell = cellOf(p, SECOND_PAIR, vq);
  const name = secondCaseName(run, true, num);
  const feed = feedClassText(p.feed_class, num);
  const unit = CHART_UNIT[q];
  const sc = p.second_case;
  const value = q === 'p80' ? sc.p80_mm : q === 'throughput' ? sc.throughput_kg_h : sc.net_power_kw;
  const stopped = !isComplete(sc);
  const rel = stopped ? null : q === 'p80' ? relativeError(value, p.measured.p80_mm) : cell.relative_error;
  const st = verdictState(cell);
  const band = num(cell.band * 100, { digits: 2 });
  const bandName: Text = q === 'p80' ? { en: `${band} percent band of the reduction ratio F80/P80`, es: `banda de ${band} por ciento de la razón de reducción F80/P80` } : { en: `${band} percent band`, es: `banda de ${band} por ciento` };
  const state: Text = st === 'not-compared' ? { en: `${STATE_CLAUSE[st].en} (${basisText(cell.basis, p, 'second_case').en})`, es: `${STATE_CLAUSE[st].es} (${basisText(cell.basis, p, 'second_case').es})` } : stateClause(st, cell);
  const held = heldOutWord(cell.held_out);
  const v = value === null ? '' : num(value, { digits: 3 });
  const lead: Text =
    value === null
      ? { en: `At ${feed} mm the ${name.en} states no value to compare.`, es: `Con ${feed} mm la ${name.es} no entrega valor que comparar.` }
      : rel === null
        ? { en: `At ${feed} mm the ${name.en} states ${v} ${unit.en}${stopped ? ' (the product of the mass passed before the stop)' : ''}, with no relative difference computed.`, es: `Con ${feed} mm la ${name.es} entrega ${v} ${unit.es}${stopped ? ' (el producto de la masa pasada antes de la detención)' : ''}, sin diferencia relativa calculada.` }
        : { en: `At ${feed} mm the ${name.en} states ${v} ${unit.en}, ${num(Math.abs(rel) * 100, { digits: 3 })} percent from the measurement.`, es: `Con ${feed} mm la ${name.es} entrega ${v} ${unit.es}, a ${num(Math.abs(rel) * 100, { digits: 3 })} por ciento de la medición.` };
  return {
    en: `${lead.en} Against the ${bandName.en}: ${state.en}; ${held.en}.`,
    es: `${lead.es} Frente a la ${bandName.es}: ${state.es}; ${held.es}.`,
  };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The model of each case: the package's settings of the two cases, side by side, every value from the document.
// ---------------------------------------------------------------------------------------------------------------------------------

export type ModelId = 'package_settings' | 'contact' | 'retained_load_fraction' | 'failure_overlap' | 'throw_mm' | 'open_side_mm' | 'nip_angle_deg' | 'feed' | 'feed_level' | 'feed_rate' | 'rolling_law' | 'time_step_s' | 'service_interval_s';

export interface ModelCell {
  /** The value as the document holds it (what two cells are compared by). */
  raw: unknown;
  /** The value in the reader's words, with its unit. */
  text: Text;
  /** The package's setting name: shown as code. */
  code: boolean;
  /** The document's own English words that go with the value (its source, its assumption): quoted verbatim by the view. */
  quoted: string[];
}

export interface ModelRow {
  id: ModelId;
  name: Text;
  product: ModelCell;
  calibration: ModelCell;
  /** The calibration fed at the measured throughput (the third case). */
  third: ModelCell;
  /** The calibration of the open side differs from the product's case in this row. */
  differs: boolean;
  /** The third case differs from the product's case in this row. */
  thirdDiffers: boolean;
}

const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b);
const bi = (en: string, es: string = en): Text => ({ en, es });

/** The rows of the model of each case (the product's case, the calibration of the open side, the calibration fed at the measured throughput), read from `run.model`, `run.second_case.model` and `run.third_case.model`. */
export function modelRows(run: DemRun, num: Num = plain): ModelRow[] {
  type M = DemRun['model'];
  const cell = (raw: unknown, text: Text, quoted: string[] = [], code = false): ModelCell => ({ raw, text, quoted, code });
  const PA_PER_GPA = 1e9;
  const gpa = (pa: number) => num(pa / PA_PER_GPA, { digits: 3 });
  const row = (id: ModelId, name: Text, make: (m: M) => ModelCell, raw: (m: M) => unknown): ModelRow => ({
    id,
    name,
    product: make(run.model),
    calibration: make(run.second_case.model),
    third: make(run.third_case.model),
    differs: !same(raw(run.model), raw(run.second_case.model)),
    thirdDiffers: !same(raw(run.model), raw(run.third_case.model)),
  });
  const src = (t: string | null): string[] => (t ? [t] : []);
  const feedText = (m: M): Text => (m.feed === 'by_level' ? bi('By level: the chamber kept full to its feed opening, one layer of spheres admitted at a time', 'Por nivel: la cámara llena hasta su boca de alimentación, una capa de esferas admitida a la vez') : bi('At once: the whole batch offered to the chamber', 'De una vez: todo el lote ofrecido a la cámara'));
  const levelText = (m: M): Text =>
    m.feed_level === null ? bi('none (no level is kept)', 'ninguno (no se mantiene un nivel)') : bi(`${num(m.feed_level * 100, { digits: 3 })} % of the chamber’s height`, `${num(m.feed_level * 100, { digits: 3 })} % de la altura de la cámara`);
  const rateText = (m: M): Text =>
    m.feed_rate === null
      ? bi('none: the batch is admitted as the level allows', 'ninguna: el lote se admite según lo permita el nivel')
      : m.feed_rate === 'measured'
        ? bi('the measured throughput of the feed class', 'la capacidad medida de la clase de alimentación')
        : bi(`${num(m.feed_rate * 3600, { digits: 3 })} kg/h`);
  const rollingText = (m: M): Text =>
    m.rolling_law === 'spring' ? bi('A spring with a limit: it holds a loaded sphere', 'Un resorte con un límite: retiene una esfera cargada') : bi('A constant torque: a small loaded sphere rolls by an amount that depends on the time step', 'Un torque constante: una esfera pequeña y cargada rueda en una cantidad que depende del paso de tiempo');
  const mm = (v: number) => bi(`${num(v, { digits: 3 })} mm`);
  const micro = (v: number) => bi(`${num(v * 1e6, { digits: 3 })} µs`);
  return [
    row('package_settings', bi('The package’s settings', 'Ajustes del paquete'), (m) => cell(m.package_settings, bi(m.package_settings), [], true), (m) => m.package_settings),
    row('contact', bi('Contact: effective modulus, ore on steel and ore on ore', 'Contacto: módulo efectivo, mineral con acero y mineral con mineral'), (m) => cell(m.contact, bi(`${gpa(m.contact.e_star_ore_steel_pa)} GPa, ${gpa(m.contact.e_star_ore_ore_pa)} GPa`), [m.contact.source]), (m) => m.contact),
    row(
      'retained_load_fraction',
      bi('Fraction of the parent’s load the pieces may keep', 'Fracción de la carga del padre que pueden conservar los trozos'),
      (m) => cell(m.retained_load_fraction, bi(num(m.retained_load_fraction, { digits: 3 })), [m.retained_load_source]),
      (m) => [m.retained_load_fraction, m.retained_load_source],
    ),
    row(
      'failure_overlap',
      bi('Failure overlap, as a percent of the radius, with the tests it rests on', 'Traslape de falla, en porcentaje del radio, con los ensayos que lo sustentan'),
      (m) => cell(m.failure_overlap, bi(`${num(m.failure_overlap.value * 100, { digits: 3 })} % of the radius, from ${m.failure_overlap.n_tests} tests`, `${num(m.failure_overlap.value * 100, { digits: 3 })} % del radio, de ${m.failure_overlap.n_tests} ensayos`), [m.failure_overlap.source, m.failure_overlap.assumption]),
      (m) => m.failure_overlap,
    ),
    row('throw_mm', bi('Throw', 'Carrera'), (m) => cell(m.throw_mm, mm(m.throw_mm)), (m) => m.throw_mm),
    row('open_side_mm', bi('Open side', 'Lado abierto'), (m) => cell(m.open_side_mm, mm(m.open_side_mm)), (m) => m.open_side_mm),
    row('nip_angle_deg', bi('Nip angle', 'Ángulo de mordida'), (m) => cell(m.nip_angle_deg, bi(`${num(m.nip_angle_deg, { digits: 3 })} degrees`, `${num(m.nip_angle_deg, { digits: 3 })} grados`)), (m) => m.nip_angle_deg),
    row('feed', bi('How the batch is fed', 'Cómo se alimenta el lote'), (m) => cell(m.feed, feedText(m), src(m.feed_source)), (m) => [m.feed, m.feed_source]),
    row('feed_level', bi('The level kept', 'El nivel mantenido'), (m) => cell(m.feed_level, levelText(m), src(m.feed_level_source)), (m) => [m.feed_level, m.feed_level_source]),
    row('feed_rate', bi('The rate the batch is released at', 'La tasa a la que se entrega el lote'), (m) => cell(m.feed_rate, rateText(m), src(m.feed_rate_source)), (m) => [m.feed_rate, m.feed_rate_source]),
    row('rolling_law', bi('Rolling resistance', 'Resistencia a la rodadura'), (m) => cell(m.rolling_law, rollingText(m), src(m.rolling_law_source)), (m) => [m.rolling_law, m.rolling_law_source]),
    row('time_step_s', bi('Time step', 'Paso de tiempo'), (m) => cell(m.time_step_s, micro(m.time_step_s)), (m) => m.time_step_s),
    row('service_interval_s', bi('Service interval', 'Intervalo de servicio'), (m) => cell(m.service_interval_s, micro(m.service_interval_s)), (m) => m.service_interval_s),
  ];
}

// ---------------------------------------------------------------------------------------------------------------------------------
// What the two breakage rules did in each of a point's two runs.
// ---------------------------------------------------------------------------------------------------------------------------------

export type RuleId = 'kept_load' | 'kept_load_energy_j' | 'forced_breaks' | 'forced_fines' | 'forced_refused';

export interface RuleRow {
  id: RuleId;
  name: Text;
  unit: Text;
  /** The counter of the product's case run, of the calibration run and of the run of the calibration fed at the measured throughput. */
  product: number;
  calibration: number;
  third: number;
}

/** The counters of the two rules at a point, from the `breakage` blocks of its two runs. */
export function ruleRows(p: DemPoint): RuleRow[] {
  const a = p.simulation.breakage;
  const b = p.second_case.breakage;
  const c = p.third_case.breakage;
  const mk = (id: RuleId, name: Text, unit: Text = bi('')): RuleRow => ({ id, name, unit, product: a[id], calibration: b[id], third: c[id] });
  return [
    mk('kept_load', bi('Replacements that kept the parent’s load', 'Reemplazos que conservaron la carga del padre')),
    mk('kept_load_energy_j', bi('Energy those replacements kept', 'Energía que conservaron esos reemplazos'), bi('J')),
    mk('forced_breaks', bi('Spheres broken at the failure overlap', 'Esferas quebradas en el traslape de falla')),
    mk('forced_fines', bi('Of those, spheres that left as fines', 'De ellas, esferas que salieron como finos')),
    mk('forced_refused', bi('Services in which such a sphere could not be replaced', 'Servicios en que una de esas esferas no pudo reemplazarse')),
  ];
}

// ---------------------------------------------------------------------------------------------------------------------------------
// What the comparison cannot settle: the sentence of each code of the closed set is the view's, the source is the document's.
// ---------------------------------------------------------------------------------------------------------------------------------

export type LimitCode = DemRun['limits'][number]['code'];

export const LIMIT_SENTENCE: Record<LimitCode, Text> = {
  feed_protocol_not_stated: {
    en: 'How the batch was fed is not stated: the paper’s measured power has moments with nothing between the plates. The simulation keeps the chamber full to its feed opening and admits one layer of spheres at a time. A third case releases the batch at the measured throughput of each feed class, so its throughput is a setting and not a result.',
    es: 'No se indica cómo se alimentó el lote: la potencia medida del artículo tiene momentos sin nada entre las placas. La simulación mantiene la cámara llena hasta su boca de alimentación y admite una capa de esferas a la vez. Un tercer caso entrega el lote a la capacidad medida de cada clase de alimentación, así que su capacidad es un ajuste y no un resultado.',
  },
  plates_toothed_modelled_flat: {
    en: 'The plates of the machine are toothed and the simulation models them flat.',
    es: 'Las placas de la máquina tienen dientes y la simulación las modela planas.',
  },
  throw_reference_not_stated: {
    en: 'Where the throw is measured is not stated.',
    es: 'No se indica dónde se mide la carrera.',
  },
  nip_angle_assumed: {
    en: 'The paper prints no nip angle and the simulation assumes one. The paper’s section of the machine draws the plates wider apart, about 32 degrees with the jaw open and 35 with it closed, and the swing plate curved in its lower part. The simulated chamber is not the one that is drawn; the last section of this page has the runs made in that one.',
    es: 'El artículo no imprime un ángulo de mordida y la simulación supone uno. El corte de la máquina del artículo dibuja las placas más separadas, unos 32 grados con la mandíbula abierta y 35 con ella cerrada, y la placa móvil curva en su parte baja. La cámara simulada no es la dibujada; la última sección de esta página tiene las corridas hechas en esa.',
  },
  spheres: {
    en: 'The particles are spheres, and a sphere passes a sieve when its diameter is below the aperture.',
    es: 'Las partículas son esferas, y una esfera pasa un tamiz cuando su diámetro es menor que la abertura.',
  },
};

export interface LimitRow {
  code: LimitCode;
  sentence: Text;
  /** The document's own words, in English: shown as written. */
  source: string;
}

/** One row per limit of the document, in its order: the view's sentence of the code and the document's source. */
export const limitRows = (run: DemRun): LimitRow[] => run.limits.map((l) => ({ code: l.code, sentence: LIMIT_SENTENCE[l.code], source: l.source }));

/** What the runs carry from the package version that made them: up to crushdem 0.11 the rolling resistance turns the spin of a small loaded sphere round at every step, so
 * it and a part of the plates' grip are lost by an amount that depends on the time step. Null from 0.12.0 on, whose law is a spring with a limit that the package computes. */
export function rollingNote(run: DemRun): Text | null {
  const [major, minor] = run.package.version.split('.').map(Number);
  if (major > 0 || minor >= 12) return null;
  const v = `${run.package.name} ${run.package.version}`;
  return {
    en: `The rolling resistance of ${v} turns the spin of a small loaded rock round at every time step instead of holding it, so that rock loses its rolling resistance and a part of the grip of the plates, by an amount that depends on the time step. These runs were made with it at one step. How much they change with the law that replaces it in 0.12.0 is not known until they are made again.`,
    es: `La resistencia a la rodadura de ${v} invierte el giro de una roca pequeña cargada en cada paso de tiempo en vez de sujetarla, así que esa roca pierde su resistencia a la rodadura y una parte del agarre de las placas, en una cantidad que depende del paso de tiempo. Estas corridas se hicieron con ella y con un solo paso. Cuánto cambian con la ley que la reemplaza en la 0.12.0 no se sabe hasta que se hagan otra vez.`,
  };
}

/** The observation the calibration reads from the measured product (M3 of the review of 2026-12-02): the quantity in the reader's words, the sieve [mm] as the page writes it and the document's source text as written. */
export function calibrationObservation(run: DemRun, num: Num = plain): { quantity: Text; sieve: string; source: string; text: Text } {
  const o = run.second_case.observation;
  const quantity: Text = { en: 'The largest sieve that holds measured product', es: 'El tamiz más grande que retiene producto medido' };
  const sieve = num(o.sieve_mm, { digits: 3 });
  return { quantity, sieve, source: o.source, text: { en: `${quantity.en}: ${sieve} mm`, es: `${quantity.es}: ${sieve} mm` } };
}

/** The note under a comparison chart about the calibration: the ring, its bars only where the chart draws them (throughput and net power, m3), the ring with a cross where its run stopped, and that its verdicts are not counted with the particle simulation's. */
export function calibrationNote(run: DemRun, q: ChartQuantity, num: Num = plain): Text {
  const name = secondCaseName(run, false, num);
  const bars: Text = q === 'p80' ? { en: '', es: '' } : { en: ' Its bars are one standard error over its steady window.', es: ' Sus barras son un error estándar sobre su ventana estacionaria.' };
  const stopped = q === 'p80' && run.points.some((p) => !isComplete(p.second_case) && p.second_case.p80_mm !== null);
  const cross: Text = stopped ? { en: ' A ring with a cross is its product of the mass passed before the stop.', es: ' Un anillo con una cruz es su producto de la masa pasada antes de la detención.' } : { en: '', es: '' };
  return {
    en: `Ring: ${name.en}.${bars.en}${cross.en} It is a calibration to one observation of the measured product, so its verdicts are not counted with the particle simulation’s.`,
    es: `Anillo: ${name.es}.${bars.es}${cross.es} Es una calibración a una observación del producto medido, así que sus veredictos no se cuentan con los de la simulación de partículas.`,
  };
}

/** The note about the particle simulation's own product before a stop (a disc with a bar), or null where no run of the product's case stopped with a P80. */
export function stoppedSimulationNote(run: DemRun, q: ChartQuantity): Text | null {
  if (q !== 'p80' || !run.points.some((p) => !isComplete(p.simulation) && p.simulation.p80_mm !== null)) return null;
  return { en: 'Disc with a bar: the particle simulation’s product of the mass passed before the stop.', es: 'Disco con una barra: el producto de la simulación de partículas de la masa pasada antes de la detención.' };
}

/** Where a run that did not complete stopped, for the counters of the rule table (m5): the stroke, or null for a run that completed. */
export function ruleStops(p: DemPoint): { product: { stroke: number } | null; calibration: { stroke: number } | null; third: { stroke: number } | null } {
  const stop = (s: DemRunBlock): { stroke: number } | null => (isComplete(s) ? null : { stroke: finalAttempt(s).stopped_during_stroke ?? s.strokes });
  return { product: stop(p.simulation), calibration: stop(p.second_case), third: stop(p.third_case) };
}
export const stopClause = (s: { stroke: number }): Text => ({ en: `up to its stop at stroke ${s.stroke}`, es: `hasta su detención en el golpe ${s.stroke}` });

/** The label of a point button: the feed class and the state of the product's run, and each calibration's when it differs (m10). */
export function pointButtonText(p: DemPoint, num: Num = plain): Text {
  const feed = feedClassText(p.feed_class, num);
  const a = runStateText(p.simulation, true);
  const b = runStateText(p.second_case, true);
  const c = runStateText(p.third_case, true);
  const all = (lang: Lang) => {
    if (a[lang] === b[lang] && a[lang] === c[lang]) return a[lang];
    const calib = lang === 'es' ? 'calibración' : 'calibration';
    const fed = lang === 'es' ? 'alimentada a la capacidad medida' : 'fed at the measured throughput';
    return `${a[lang]}${b[lang] === a[lang] ? '' : `; ${calib} ${b[lang]}`}${c[lang] === a[lang] ? '' : `; ${calib} ${fed} ${c[lang]}`}`;
  };
  return { en: `${feed} mm: ${all('en')}`, es: `${feed} mm: ${all('es')}` };
}

/** A document baked by another version than the build: the same words as the readiness row of a stale bake, or null (m7). */
export function staleBakeNote(run: DemRun, build: string): Text | null {
  if (run.engine_version === build) return null;
  return { en: `Stale bake: Baked by ${run.engine_version}; the product is ${build}.`, es: `Generación desactualizada: Generado por ${run.engine_version}; el producto es ${build}.` };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The third case, a calibration of its own: the product's case with the batch released at the measured throughput of each feed class.
// Its throughput is set by its feed, so it is imposed and never a prediction; its net power and its product are held out. It is named a
// calibration wherever it is drawn or judged and is never counted with the product's case or with the calibration of the open side.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The name of the calibration fed at the measured throughput: the full name, or the short one for a key, a column or a slot. */
export function thirdCaseName(short = false): Text {
  return short
    ? { en: 'Calibration (fed at the measured throughput)', es: 'Calibración (alimentada a la capacidad medida)' }
    : { en: 'Calibration: fed at the measured throughput', es: 'Calibración: alimentada a la capacidad medida' };
}

/** Why the throughput of the third case is not held out: its feed sets it. */
export const IMPOSED_NOT_HELD_OUT: Text = { en: 'not held out: the feed sets it', es: 'no reservado: la alimentación la fija' };

export interface ThirdCaseRow extends Omit<VerdictRow, 'pair'> {
  pair: typeof THIRD_PAIR;
  heldOut: boolean;
}

/** The three verdict rows of the third case at a point, each with its `held_out` from the document. */
export function thirdCaseRows(p: DemPoint, num: Num = plain): ThirdCaseRow[] {
  return QUANTITIES.map((q): ThirdCaseRow => {
    const c = cellOf(p, THIRD_PAIR, q);
    return {
      pair: THIRD_PAIR,
      quantity: q,
      first: c.first,
      second: c.second,
      relativeError: c.relative_error,
      band: c.band,
      state: verdictState(c),
      resolved: c.resolved,
      basis: c.verdict === 'not compared' || c.verdict === 'held_back' ? basisText(c.basis, p, 'third_case', num) : null,
      heldOut: c.held_out,
    };
  });
}

/** The words of a third-case verdict's `held_out`: an imposed throughput is not held out because its feed sets it. */
export const thirdHeldOutWord = (row: Pick<ThirdCaseRow, 'heldOut' | 'state'>): Text => (row.heldOut ? HELD_OUT_WORD : row.state === 'imposed' || row.state === 'held-back' ? IMPOSED_NOT_HELD_OUT : { en: 'not held out', es: 'no reservado' });

export interface ThirdCaseCounts {
  imposed: number;
  heldBack: number;
  met: number;
  unresolved: number;
  notMet: number;
  notCompared: number;
  total: number;
  heldOut: number;
}

/** The counts of the third case's own verdicts (never added to the product's case's or the other calibration's). */
export function thirdCaseCounts(run: DemRun): ThirdCaseCounts {
  const out: ThirdCaseCounts = { imposed: 0, heldBack: 0, met: 0, unresolved: 0, notMet: 0, notCompared: 0, total: 0, heldOut: 0 };
  for (const p of run.points) for (const q of QUANTITIES) {
    const c = cellOf(p, THIRD_PAIR, q);
    out.total++;
    if (c.held_out) out.heldOut++;
    if (c.verdict === 'imposed') out.imposed++;
    else if (c.verdict === 'held_back') out.heldBack++;
    else if (c.verdict === 'met') {
      out.met++;
      if (c.resolved === false) out.unresolved++;
    } else if (c.verdict === 'not met') out.notMet++;
    else out.notCompared++;
  }
  return out;
}

/** The summary of the third case's verdicts: its own counts, how many are imposed and held out, and what it answers. */
export function thirdCaseSummary(run: DemRun): Text {
  const c = thirdCaseCounts(run);
  const name = thirdCaseName(false);
  const un: Text = c.unresolved ? { en: ` (${c.unresolved} of them not resolved by the package’s rule)`, es: ` (${c.unresolved} de ellos sin resolver por la regla del paquete)` } : { en: '', es: '' };
  const held: Text = c.heldBack ? { en: ', except where the level held the feed back: there the chamber did not take the set rate and the throughput is the chamber’s, not the feed’s', es: ', salvo donde el nivel retuvo la alimentación: ahí la cámara no tomó la tasa fijada y la capacidad es la de la cámara, no la de la alimentación' } : { en: '', es: '' };
  return {
    en: `${name.en}. Of its ${c.total} verdicts, ${c.imposed} imposed, ${c.heldBack} held back, ${c.met} met${un.en}, ${c.notMet} not met and ${c.notCompared} not compared; ${c.heldOut} of them are held out. Its throughput is imposed by its feed, which releases the batch at the measured throughput: it is a setting, not a prediction${held.en}. Its net power and its product answer whether the energy per kilogram comes out the same when the chamber is fed as slowly as the paper’s machine was. These counts are its own and are not added to those of the product’s case or of the other calibration.`,
    es: `${name.es}. De sus ${c.total} veredictos, ${agree(c.imposed, 'es impuesto', 'son impuestos')}, ${agree(c.heldBack, 'es retenido', 'son retenidos')}, ${agree(c.met, 'se cumple', 'se cumplen')}${un.es}, ${agree(c.notMet, 'no se cumple', 'no se cumplen')} y ${agree(c.notCompared, 'no se compara', 'no se comparan')}; ${c.heldOut === 1 ? '1 de ellos es reservado' : `${c.heldOut} de ellos son reservados`}. Su capacidad es impuesta por su alimentación, que entrega el lote a la capacidad medida: es un ajuste, no una predicción${held.es}. Su potencia neta y su producto responden si la energía por kilogramo resulta igual cuando la cámara se alimenta tan lento como la máquina del artículo. Estas cuentas son las suyas y no se suman a las del caso del producto ni a las de la otra calibración.`,
  };
}

/**
 * The sentence of the third case at a point and a chart quantity. On the throughput chart: the rate its feed was given beside what the run
 * passed, imposed by its feed and not a prediction. On the power and the P80 charts: its value, its relative difference, its decision in words
 * and held out. A verdict that is not compared is never worded as agreement.
 */
export function thirdCaseSentence(run: DemRun, pointIndex: number, q: ChartQuantity, num: Num = plain): Text {
  const p = run.points[pointIndex];
  const vq = CHART_VERDICT_QUANTITY[q];
  const cell = cellOf(p, THIRD_PAIR, vq);
  const name = thirdCaseName(true);
  const feed = feedClassText(p.feed_class, num);
  const unit = CHART_UNIT[q];
  const tc = p.third_case;
  const st = verdictState(cell);
  const why = (lang: Lang): string => basisText(cell.basis, p, 'third_case', num)[lang];
  if (q === 'throughput') {
    const rate = tc.feed.rate_kg_h;
    const given: Text = rate === null ? { en: 'with no rate stated', es: 'sin tasa declarada' } : { en: `fed at ${num(rate, { digits: 3 })} kg/h`, es: `alimentada a ${num(rate, { digits: 3 })} kg/h` };
    if (tc.throughput_kg_h === null) {
      return { en: `At ${feed} mm the ${name.en}, ${given.en}, states no throughput: ${STATE_CLAUSE['not-compared'].en} (${why('en')}).`, es: `Con ${feed} mm la ${name.es}, ${given.es}, no entrega capacidad: ${STATE_CLAUSE['not-compared'].es} (${why('es')}).` };
    }
    const passed = num(tc.throughput_kg_h, { digits: 3 });
    const tail: Text =
      st === 'imposed'
        ? STATE_CLAUSE.imposed
        : st === 'held-back'
          ? { en: `${STATE_CLAUSE['held-back'].en}: ${why('en')}`, es: `${STATE_CLAUSE['held-back'].es}: ${why('es')}` }
          : { en: `${STATE_CLAUSE['not-compared'].en} (${why('en')})`, es: `${STATE_CLAUSE['not-compared'].es} (${why('es')})` };
    return {
      en: `At ${feed} mm the ${name.en}, ${given.en}, passed ${passed} kg/h: ${tail.en}.`,
      es: `Con ${feed} mm la ${name.es}, ${given.es}, pasó ${passed} kg/h: ${tail.es}.`,
    };
  }
  const value = q === 'p80' ? tc.p80_mm : tc.net_power_kw;
  const stopped = !isComplete(tc);
  const rel = stopped ? null : q === 'p80' ? relativeError(value, p.measured.p80_mm) : cell.relative_error;
  const band = num(cell.band * 100, { digits: 2 });
  const bandName: Text = q === 'p80' ? { en: `${band} percent band of the reduction ratio F80/P80`, es: `banda de ${band} por ciento de la razón de reducción F80/P80` } : { en: `${band} percent band`, es: `banda de ${band} por ciento` };
  const state: Text = st === 'not-compared' ? { en: `${STATE_CLAUSE[st].en} (${why('en')})`, es: `${STATE_CLAUSE[st].es} (${why('es')})` } : stateClause(st, cell);
  const held = thirdHeldOutWord({ heldOut: cell.held_out, state: st });
  const v = value === null ? '' : num(value, { digits: 3 });
  const lead: Text =
    value === null
      ? { en: `At ${feed} mm the ${name.en} states no value to compare.`, es: `Con ${feed} mm la ${name.es} no entrega valor que comparar.` }
      : rel === null
        ? { en: `At ${feed} mm the ${name.en} states ${v} ${unit.en}${stopped ? ' (the product of the mass passed before the stop)' : ''}, with no relative difference computed.`, es: `Con ${feed} mm la ${name.es} entrega ${v} ${unit.es}${stopped ? ' (el producto de la masa pasada antes de la detención)' : ''}, sin diferencia relativa calculada.` }
        : { en: `At ${feed} mm the ${name.en} states ${v} ${unit.en}, ${num(Math.abs(rel) * 100, { digits: 3 })} percent from the measurement.`, es: `Con ${feed} mm la ${name.es} entrega ${v} ${unit.es}, a ${num(Math.abs(rel) * 100, { digits: 3 })} por ciento de la medición.` };
  return { en: `${lead.en} Against the ${bandName.en}: ${state.en}; ${held.en}.`, es: `${lead.es} Frente a la ${bandName.es}: ${state.es}; ${held.es}.` };
}

/** The note under a comparison chart about the third case: the hollow square, what its throughput is, its bars where the chart draws them, the square with a cross where its run stopped, and that its verdicts are counted apart. */
export function thirdCaseNote(run: DemRun, q: ChartQuantity): Text {
  const name = thirdCaseName(false);
  const held = run.points.some((p) => p.third_case.kept_up === false);
  const heldNote: Text = held ? { en: ' Where the level held the feed back the chamber did not take the set rate and the value is the chamber’s, not the feed’s.', es: ' Donde el nivel retuvo la alimentación la cámara no tomó la tasa fijada y el valor es el de la cámara, no el de la alimentación.' } : { en: '', es: '' };
  const what: Text =
    q === 'throughput'
      ? { en: ` Its throughput is imposed by its feed, which releases the batch at the measured throughput: the mark shows whether the chamber kept up with that feed, not a prediction.${heldNote.en}`, es: ` Su capacidad es impuesta por su alimentación, que entrega el lote a la capacidad medida: la marca muestra si la cámara siguió esa alimentación, no una predicción.${heldNote.es}` }
      : { en: ' It is held out: it answers whether the result comes out the same when the chamber is fed as slowly as the paper’s machine was.', es: ' Es reservada: responde si el resultado resulta igual cuando la cámara se alimenta tan lento como la máquina del artículo.' };
  const bars: Text = q === 'p80' ? { en: '', es: '' } : { en: ' Its bars are one standard error over its steady window.', es: ' Sus barras son un error estándar sobre su ventana estacionaria.' };
  const stopped = q === 'p80' && run.points.some((p) => !isComplete(p.third_case) && p.third_case.p80_mm !== null);
  const cross: Text = stopped ? { en: ' A hollow square with a cross is its product of the mass passed before the stop.', es: ' Un cuadrado hueco con una cruz es su producto de la masa pasada antes de la detención.' } : { en: '', es: '' };
  return {
    en: `Hollow square: ${name.en}.${what.en}${bars.en}${cross.en} Its verdicts are counted apart from the particle simulation’s and the other calibration’s.`,
    es: `Cuadrado hueco: ${name.es}.${what.es}${bars.es}${cross.es} Sus veredictos se cuentan aparte de los de la simulación de partículas y de la otra calibración.`,
  };
}

/** The feed of the selected point's run of the product's case, under the stage: the level's height and the services that waited for it, or that the batch was offered at once. */
export function feedSentence(p: DemPoint, num: Num = plain): Text {
  const f = p.simulation.feed;
  if (f.level_height_mm === null) return { en: 'The product’s case offered its batch at once.', es: 'El caso del producto ofreció su lote de una vez.' };
  const h = num(f.level_height_mm, { digits: 3 });
  const w = p.simulation.level_waits;
  const waits: Text =
    w === null
      ? { en: '', es: '' }
      : { en: `; ${w} ${w === 1 ? 'service' : 'services'} of the feed waited for the level to drop`, es: `; ${w} ${w === 1 ? 'servicio' : 'servicios'} de la alimentación ${w === 1 ? 'esperó' : 'esperaron'} a que bajara el nivel` };
  return {
    en: `The product’s case kept the chamber full to ${h} mm above the discharge and admitted one layer of spheres at a time${waits.en}.`,
    es: `El caso del producto mantuvo la cámara llena hasta ${h} mm sobre la descarga y admitió una capa de esferas a la vez${waits.es}.`,
  };
}

/**
 * What left the jaw over the hopper walls at a point, for each of the three runs that has any: the count and the mass in grams, said as
 * spheres that are not product and are counted apart from the mass that passed; null when none of the three has any.
 */
export function escapeSentence(run: DemRun, p: DemPoint, num: Num = plain): Text | null {
  const runs: [Text, DemRunBlock][] = [
    [{ en: 'the product’s case', es: 'el caso del producto' }, p.simulation],
    [secondCaseName(run, true, num), p.second_case],
    [thirdCaseName(true), p.third_case],
  ];
  const some = runs.filter(([, b]) => b.escaped_spheres > 0);
  if (some.length === 0) return null;
  const items = (lang: Lang) =>
    some
      .map(([name, b]) => {
        const n = b.escaped_spheres;
        const unit = lang === 'es' ? (n === 1 ? 'esfera' : 'esferas') : n === 1 ? 'sphere' : 'spheres';
        return `${name[lang]} ${n} ${unit}, ${num(b.escaped_kg * 1000, { digits: 3 })} g`;
      })
      .join('; ');
  return {
    en: `Spheres that left over the hopper walls are not product and are counted apart from the mass that passed: ${items('en')}.`,
    es: `Las esferas que salieron por sobre las paredes de la tolva no son producto y se cuentan aparte de la masa que pasó: ${items('es')}.`,
  };
}

/** The state of the three runs of a point, when any of them did not complete; null when all three completed. */
export function runsStateText(run: DemRun, p: DemPoint, num: Num = plain): Text | null {
  if (isComplete(p.simulation) && isComplete(p.second_case) && isComplete(p.third_case)) return null;
  const a = runStateText(p.simulation);
  const b = runStateText(p.second_case);
  const c = runStateText(p.third_case);
  const second = secondCaseName(run, true, num);
  const third = thirdCaseName(true);
  return {
    en: `The three runs at this point: product’s case ${a.en}; ${second.en} ${b.en}; ${third.en} ${c.en}.`,
    es: `Las tres corridas en este punto: caso del producto ${a.es}; ${second.es} ${b.es}; ${third.es} ${c.es}.`,
  };
}

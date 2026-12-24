// The history-matching section of the view "Particle simulation" (tab `particles`; catalog row dem-history-match; requirement DM-048): the
// history matching of the laboratory-jaw particle simulation against the measured throughput and net power, and its verdict against the rules
// written before the runs. Four cards below the view's own content: the verdict (the result in one sentence, then each clause and each kill with
// its evidence), the share of the candidates that are not implausible by calibration wave under the three failed-run rules, the calibration
// runs and the held-out points in the plane of the throughput ratio and the net power ratio (logarithmic axes) with the acceptance box and the
// held-out limits, and the table of the nine points at both held-out feeds. Every number is read from the document by a function of
// demHistoryMatchModel.ts. A document that is absent shows the readiness state of its row and nothing drawn; one that is pending quotes which
// files are missing, in the document's own English words, verbatim (translate="no", lang="en"). When the build holds the size-law study's document
// as well (DM-058), a control of two buttons above the cards chooses the study (the size-law one first); that study adds kill 4, the edge reading
// of its size exponent and a size-exponent column to the held-out table, and a note when a calibration wave drew from an empty region.
import { PlotCard, useShellLang, useWorkbenchState, type BiText } from '@fasl-work/caos-app-shell';
import { UPlotChart } from '@fasl-work/caos-app-shell/chart';
import { useMemo, useState, type ReactNode } from 'react';
import { DEM_HISTORY_MATCH_SIZE_LAW_PATH, DEM_SEED_REPLICATES_PATH, loadDemHistoryMatch, loadDemHistoryMatchSizeLaw, loadDemSeedReplicates, useArtifact, type Loaded } from '../api/artifacts';
import type { DemHistoryMatch, DemSeedReplicates, Readiness } from '../lib/contract.types';
import { NoteLine } from '../readiness/ReadinessNote';
import { viewState } from '../readiness/readiness';
import { ChartCallouts } from './callouts';
import { capitalised, feedClassText, type Num } from './demModel';
import {
  ENTRY_COLOR,
  HELD_REASON,
  HM_FEEDS,
  heldOutRows,
  historyMatchCounts,
  isSizeLaw,
  planeKey,
  planeReadout,
  PRODUCT_NOT_READ,
  ratioPlane,
  regionShare,
  scopeSentence,
  STATUS_NAME,
  studyLabel,
  verdictSummary,
  type HmEntry,
  type HmGroup,
  type EdgeState,
  type RatioPlane,
  type RowState,
} from './demHistoryMatchModel';
import { SeedReplicatesCard } from './demSeedReplicates';
import { useNum, useT, useView } from './shared';

const pick = (t: { en: string; es: string }, lang: 'en' | 'es'): string => t[lang];
/** The mark of a missing value: an en dash (the product bans the em dash, ADR-0067). */
const DASH = '–';

/** A quotation of the document's own English words. */
function Q({ children }: { children: ReactNode }) {
  return (
    <q className="cdem-quote" translate="no" lang="en">
      {children}
    </q>
  );
}

const STATE_WORD: Record<RowState, { en: string; es: string }> = {
  met: { en: 'met', es: 'cumplida' },
  'not met': { en: 'not met', es: 'no cumplida' },
  fired: { en: 'fired', es: 'activada' },
  'not fired': { en: 'did not fire', es: 'no se activó' },
  'not evaluated': { en: 'not evaluated', es: 'no evaluada' },
};

const EDGE_WORD: Record<EdgeState, { en: string; es: string }> = {
  'at edge': { en: 'at the edge', es: 'en el borde' },
  'not at edge': { en: 'not at the edge', es: 'no está en el borde' },
  'not evaluated': { en: 'not evaluated', es: 'no evaluado' },
};

// ---------------------------------------------------------------------------------------------------------------------------------
// The marks of the plane: a shape per group (the calibration waves, each held-out feed) and a fill per entry (solid, hollow, crossed).
// ---------------------------------------------------------------------------------------------------------------------------------

const SHAPE: Record<HmGroup, string> = {
  calibration: 'disc',
  '31.5/26.5': 'diamond',
  '16/13.2': 'triangle',
};

function shapeNode(group: HmGroup, props: Record<string, string | number>) {
  switch (SHAPE[group]) {
    case 'diamond':
      return <path d="M0 -6.5L6.5 0L0 6.5L-6.5 0Z" {...props} />;
    case 'triangle':
      return <path d="M0 -6L5.5 4.5L-5.5 4.5Z" {...props} />;
    default:
      return <circle r={4.5} {...props} />;
  }
}

/** One mark, drawn around (0, 0): solid for a complete run, hollow for a drained one, hollow and crossed for a choked one (its throughput is an upper bound). */
function PlaneGlyph({ group, entry }: { group: HmGroup; entry: HmEntry }) {
  const c = `var(${ENTRY_COLOR[entry]})`;
  if (entry === 'complete') return shapeNode(group, { fill: c });
  return (
    <>
      {shapeNode(group, { fill: 'var(--color-surface)', stroke: c, strokeWidth: 2 })}
      {entry === 'choked' && <path d="M-5 -5L5 5M-5 5L5 -5" stroke={c} strokeWidth={1.4} fill="none" />}
    </>
  );
}

/** The key under the plane: a glyph of the mark of each group and entry present, then the box and the limits. */
function PlaneKey({ plane, num }: { plane: RatioPlane; num: Num }) {
  const lang = useShellLang();
  const t = useT();
  const entries = planeKey(plane.points, num, plane.calibrationFeed);
  return (
    <ul className="cdem-key" data-cdem-key="" data-hm-key="" aria-label={t('Series of the chart', 'Series del gráfico')}>
      {entries.map((e) => (
        <li key={e.id} className="cdem-key-item" data-key-id={e.id} data-glyph={`${SHAPE[e.group]}-${e.entry}`} data-color={ENTRY_COLOR[e.entry]}>
          <svg className="cdem-key-glyph" width={14} height={14} viewBox="-7 -7 14 14" aria-hidden="true">
            <PlaneGlyph group={e.group} entry={e.entry} />
          </svg>
          {capitalised(pick(e.label, lang))}
        </li>
      ))}
      <li className="cdem-key-item" data-key-id="box" data-glyph="box-dashed">
        <svg className="cdem-key-glyph" width={14} height={14} viewBox="-7 -7 14 14" aria-hidden="true">
          <rect x={-5.5} y={-4.5} width={11} height={9} fill="color-mix(in oklab, var(--color-fg) 12%, transparent)" stroke="var(--color-fg-subtle)" strokeDasharray="3 2" />
        </svg>
        {t('Acceptance box of clause 1', 'Caja de aceptación de la cláusula 1')}
      </li>
      <li className="cdem-key-item" data-key-id="limits" data-glyph="line-dotted">
        <svg className="cdem-key-glyph" width={14} height={14} viewBox="-7 -7 14 14" aria-hidden="true">
          <line x1={-7} y1={0} x2={7} y2={0} stroke="var(--color-fg)" strokeWidth={1.5} strokeDasharray="1.5 2.5" />
        </svg>
        {t('Held-out limits of clause 2', 'Límites de la condición reservada de la cláusula 2')}
      </li>
    </ul>
  );
}

/** What the plane draws over its chart, in the plot's own logarithmic scales: the acceptance box, the two held-out limits (a throughput ratio at most the limit, an energy ratio at least the limit: a vertical line and a diagonal) and the mark of every point. */
export function PlaneOverlay({ plane, at, inView }: { plane: RatioPlane; at: (p: { x: number; y: number }) => { x: number; y: number }; inView: (p: { x: number; y: number }) => boolean }) {
  const [x0, x1] = plane.frame.x;
  const [y0, y1] = plane.frame.y;
  const b = plane.box;
  const lo = at({ x: b.throughput[0], y: b.netPower[1] });
  const hi = at({ x: b.throughput[1], y: b.netPower[0] });
  const v0 = at({ x: plane.limits.throughputMax, y: y0 });
  const v1 = at({ x: plane.limits.throughputMax, y: y1 });
  // the energy limit: net power = energy_min x throughput, cut to the plot's range on both axes
  const e = plane.limits.energyMin;
  const ex0 = Math.max(x0, y0 / e);
  const ex1 = Math.min(x1, y1 / e);
  const d0 = at({ x: ex0, y: ex0 * e });
  const d1 = at({ x: ex1, y: ex1 * e });
  return (
    <g data-hm-overlay="">
      <rect data-hm-box="" x={lo.x} y={Math.min(lo.y, hi.y)} width={hi.x - lo.x} height={Math.abs(hi.y - lo.y)} fill="color-mix(in oklab, var(--color-fg) 12%, transparent)" stroke="var(--color-fg-subtle)" strokeWidth={1} strokeDasharray="4 3" />
      <line data-hm-limit="throughput" x1={v0.x} y1={v0.y} x2={v1.x} y2={v1.y} stroke="var(--color-fg)" strokeWidth={1.5} strokeDasharray="1.5 3" />
      {ex1 > ex0 && <line data-hm-limit="energy" x1={d0.x} y1={d0.y} x2={d1.x} y2={d1.y} stroke="var(--color-fg)" strokeWidth={1.5} strokeDasharray="1.5 3" />}
      {plane.points.map((p) => {
        if (!inView({ x: p.throughput, y: p.netPower })) return null;
        const q = at({ x: p.throughput, y: p.netPower });
        return (
          <g key={`${p.group}-${p.id}`} data-mark={p.id} data-group={p.group} data-entry={p.entry} data-in-box={p.inBox ? '' : undefined} data-meets={p.meets === null ? undefined : String(p.meets)} transform={`translate(${q.x} ${q.y})`}>
            <PlaneGlyph group={p.group} entry={p.entry} />
          </g>
        );
      })}
    </g>
  );
}

const ZOOM_OFF_PLANE: BiText = {
  en: 'Zoom is off: the acceptance box, the held-out limits and the marks are drawn by the view on this fixed range of both axes, so a zoom would leave them at wrong values.',
  es: 'Sin zoom: la caja de aceptación, los límites de la condición reservada y las marcas las dibuja la vista en este rango fijo de ambos ejes, así que un zoom las dejaría en valores erróneos.',
};
const ZOOM_OFF_SHARE: BiText = { en: 'Zoom is off: four waves on one fixed range of 0 to 100 percent are read whole.', es: 'Sin zoom: cuatro oleadas en un rango fijo de 0 a 100 por ciento se leen completas.' };
const READ_HINT: BiText = { en: 'Hover or touch a point to read its values', es: 'Pase el cursor o toque un punto para leer sus valores' };

/** The ratio plane: the shell's chart of one series (all the points, so the hover, the keyboard and the data table work on every point) with the view's marks over it. */
function PlaneChart({ plane }: { plane: RatioPlane }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const chart = useMemo(
    () => (
      <div className="cdem-axis-chart">
        <ChartCallouts callouts={[]} points={[]} frame={{ x: plane.frame.x, y: plane.frame.y, xLog: true, yLog: true }} overlay={(at, _plot, _view, inView) => <PlaneOverlay plane={plane} at={at} inView={inView} />}>
          <UPlotChart
            title={{ en: 'Net power ratio by throughput ratio of the runs', es: 'Razón de potencia neta por razón de capacidad de las corridas' }}
            height="fill"
            x={{ values: plane.points.map((p) => p.throughput), label: { en: 'Throughput ratio to the measurement', es: 'Razón de capacidad a la medición' }, log: true, range: plane.frame.x, format: { digits: 3 } }}
            y={{ label: { en: 'Net power ratio to the measurement', es: 'Razón de potencia neta a la medición' }, log: true, range: plane.frame.y, format: { digits: 3 } }}
            series={[{ id: 'runs', label: { en: 'Runs', es: 'Corridas' }, values: plane.points.map((p) => p.netPower), mode: 'points', size: 6, color: '--color-fg-subtle' }]}
            hint={READ_HINT}
            readout={(i) => (plane.points[i] ? pick(planeReadout(plane.points[i], num, plane.calibrationFeed), lang) : '')}
            zoomOff={ZOOM_OFF_PLANE}
          />
        </ChartCallouts>
      </div>
    ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [plane, lang],
  );
  return (
    <>
      <div className="cdem-hm-chart cdem-hm-chart-plane" data-hm-chart="plane">
        {chart}
      </div>
      <PlaneKey plane={plane} num={num} />
      <p className="caos-plot-note" data-hm-plane-note="">
        {t(
          'Each mark is a run, at the ratio of its whole-run value to the measurement at its feed. A complete run is solid, a drained one hollow, a choked one hollow and crossed: its throughput is an upper bound. A calibration run is a disc; the held-out points of 31.5/26.5 mm are diamonds and those of 16/13.2 mm triangles. A run without ratios has no mark.',
          'Cada marca es una corrida, en la razón de su valor de la corrida completa a la medición en su alimentación. Una corrida completa es sólida, una vaciada es hueca y una atascada es hueca y cruzada: su capacidad es una cota superior. Una corrida de calibración es un disco; los puntos reservados de 31,5/26,5 mm son rombos y los de 16/13,2 mm triángulos. Una corrida sin razones no tiene marca.',
        )}
      </p>
    </>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The four cards.
// ---------------------------------------------------------------------------------------------------------------------------------

function VerdictCard({ doc, view, readiness }: { doc: DemHistoryMatch; view: ReturnType<typeof viewState>; readiness: Readiness | null | undefined }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const stateKey = useWorkbenchState()?.stateKey;
  const s = verdictSummary(doc, num);
  const row = (r: (typeof s.clauses)[number]) => (
    <li key={r.id} className="cdem-hm-row" data-hm-clause={r.id} data-clause-state={r.state}>
      <span className="cdem-hm-row-title">{pick(r.title, lang)}</span>
      <span className="cdem-hm-state">{pick(STATE_WORD[r.state], lang)}</span>
      <span className="cdem-hm-evidence">{pick(r.evidence, lang)}</span>
    </li>
  );
  return (
    <PlotCard
      title={{ en: 'History matching of the particle simulation: the verdict against the rules written before the runs', es: 'Emparejamiento histórico de la simulación de partículas: el veredicto contra las reglas escritas antes de las corridas' }}
      lane="replay"
      provenance="published"
      dataKey={stateKey}
    >
      <div className="cdem-vt cdem-hm" data-hm-verdict="" data-result={s.result} data-state={s.result === 'pending' ? 'pending' : 'ready'}>
        <p className="cdem-vt-summary" data-hm-headline="">
          {pick(s.headline, lang)}
        </p>
        {s.pending !== null && (
          <p className="cdem-vt-summary" data-hm-pending="">
            {t('The document says: ', 'El documento dice: ')}
            <Q>{s.pending}</Q>
          </p>
        )}
        <p className="caos-plot-note" data-hm-scope="">
          {pick(scopeSentence(doc, num), lang)}
        </p>
        {s.pending === null && (
          <p className="caos-plot-note" data-hm-product="">
            {pick(PRODUCT_NOT_READ, lang)}
          </p>
        )}
        <h4 className="cdem-vt-heading">{t('Accept rule: two clauses', 'Regla de aceptación: dos cláusulas')}</h4>
        <ul className="cdem-hm-rows" data-hm-clauses="">
          {s.clauses.map(row)}
        </ul>
        <h4 className="cdem-vt-heading">{s.kills.length === 4 ? t('Kill rules: four', 'Reglas de descarte: cuatro') : t('Kill rules: three', 'Reglas de descarte: tres')}</h4>
        <ul className="cdem-hm-rows" data-hm-kills="">
          {s.kills.map(row)}
        </ul>
        {s.edge !== null && (
          <>
            <h4 className="cdem-vt-heading">{t('Edge of the physical range', 'Borde del rango físico')}</h4>
            <ul className="cdem-hm-rows" data-hm-edges="">
              <li className="cdem-hm-row" data-hm-edge="" data-edge-state={s.edge.state} data-edge-threshold={s.edge.threshold}>
                <span className="cdem-hm-row-title">{pick(s.edge.title, lang)}</span>
                <span className="cdem-hm-state">{pick(EDGE_WORD[s.edge.state], lang)}</span>
                <span className="cdem-hm-evidence">{pick(s.edge.evidence, lang)}</span>
              </li>
            </ul>
          </>
        )}
        {readiness !== undefined && <NoteLine view={view} lang={lang} />}
      </div>
    </PlotCard>
  );
}

function RegionCard({ doc }: { doc: DemHistoryMatch }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const stateKey = useWorkbenchState()?.stateKey;
  const r = regionShare(doc, num);
  const dashes = [undefined, [6, 4], [2, 3]] as const;
  const colors = ['--color-fg-subtle', '--color-accent-2', '--color-accent'] as const;
  const primary = doc.calibration_waves.find((w) => w.regions_by_rule !== null)?.regions_by_rule?.[doc.primary_rule].candidates ?? null;
  const head = [t('Failed-run rule', 'Regla de corridas fallidas'), ...r.waves.map((w) => t(`Wave ${w}`, `Oleada ${w}`))];
  return (
    <PlotCard title={{ en: 'Share of the candidates that are not implausible, by calibration wave', es: 'Parte de las candidatas no implausibles, por oleada de calibración' }} lane="replay" provenance="published" dataKey={stateKey}>
      <div className="cdem-hm" data-hm-region="">
        <div className="cdem-hm-chart cdem-hm-chart-region" data-hm-chart="region">
          <UPlotChart
            title={{ en: 'Share of the candidates not implausible by calibration wave', es: 'Parte de las candidatas no implausibles por oleada de calibración' }}
            height="fill"
            x={{ values: r.waves, label: { en: 'Calibration wave', es: 'Oleada de calibración' }, ticks: r.waves.map((w) => ({ value: w, label: { en: `Wave ${w}`, es: `Oleada ${w}` } })), range: [r.waves[0] - 0.4, r.waves[r.waves.length - 1] + 0.4] }}
            y={{ label: { en: 'Not implausible', es: 'No implausibles' }, unit: { en: '%', es: '%' }, range: [0, 100], format: { decimals: 1 } }}
            series={r.series.map((s, i) => ({ id: s.rule, label: s.name, values: s.values, mode: 'line' as const, dots: true, color: colors[i], width: s.primary ? 3 : 1.6, dash: dashes[i] ? [...dashes[i]] : undefined }))}
            hint={READ_HINT}
            zoomOff={ZOOM_OFF_SHARE}
          />
        </div>
        <div className="cdem-vt">
          <div className="cdem-tablewrap">
            <table className="caos-table" data-state="ready" data-hm-region-table="">
              <thead>
                <tr>
                  {head.map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {r.series.map((s) => (
                  <tr key={s.rule} data-hm-rule={s.rule} data-primary={s.primary ? 'true' : 'false'}>
                    <th scope="row" className="cdem-hm-point">
                      {pick(s.name, lang)}
                    </th>
                    {s.text.map((v, i) => (
                      <td key={r.waves[i]} data-label={head[i + 1]} data-hm-share={v}>
                        {v === DASH ? v : `${v} %`}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <p className="caos-plot-note" data-hm-region-note="">
          {t(
            `A candidate is not implausible when its largest implausibility is at most ${num(doc.thresholds.implausibility_cutoff, { digits: 3 })}; the share is of the candidates drawn each wave${primary === null ? '' : ` (${num(primary, { decimals: 0 })})`}. The verdict reads wave 4 under the choke screen, the thick line.`,
            `Una candidata no es implausible cuando su mayor implausibilidad es a lo más ${num(doc.thresholds.implausibility_cutoff, { digits: 3 })}; la parte es de las candidatas sorteadas en cada oleada${primary === null ? '' : ` (${num(primary, { decimals: 0 })})`}. El veredicto lee la oleada 4 con el filtro de atascos, la línea gruesa.`,
          )}
        </p>
        {r.emptyNote !== null && (
          <p className="caos-plot-note" data-hm-empty-note="">
            {pick(r.emptyNote, lang)}
          </p>
        )}
      </div>
    </PlotCard>
  );
}

function PlaneCard({ doc }: { doc: DemHistoryMatch }) {
  const num = useNum();
  const t = useT();
  const stateKey = useWorkbenchState()?.stateKey;
  const plane = useMemo(() => ratioPlane(doc), [doc]);
  const counts = historyMatchCounts(doc);
  const inBox = plane.points.filter((p) => p.inBox).length;
  return (
    <PlotCard title={{ en: 'Calibration runs and held-out points in the plane of the ratios to the measurement', es: 'Corridas de calibración y puntos reservados en el plano de las razones a la medición' }} lane="replay" provenance="published" dataKey={stateKey}>
      <div className="cdem-hm" data-hm-plane="">
        <p className="cdem-vt-summary" data-hm-plane-summary="">
          {t(
            `${num(counts.calibrationWithRatios, { decimals: 0 })} of ${num(counts.calibrationRuns, { decimals: 0 })} calibration runs have ratios (${num(counts.byEntry.complete, { decimals: 0 })} complete, ${num(counts.byEntry.drained, { decimals: 0 })} drained, ${num(counts.byEntry.choked, { decimals: 0 })} choked); ${num(inBox, { decimals: 0 })} of them lie inside the acceptance box.`,
            `${num(counts.calibrationWithRatios, { decimals: 0 })} de ${num(counts.calibrationRuns, { decimals: 0 })} corridas de calibración tienen razones (${num(counts.byEntry.complete, { decimals: 0 })} completas, ${num(counts.byEntry.drained, { decimals: 0 })} vaciadas, ${num(counts.byEntry.choked, { decimals: 0 })} atascadas); ${num(inBox, { decimals: 0 })} están dentro de la caja de aceptación.`,
          )}
        </p>
        <PlaneChart plane={plane} />
      </div>
    </PlotCard>
  );
}

/** The cell of a ratio: the number, an upper bound for a choked run, a dash for a run without ratios (never zero). */
function ratioCell(v: number | null, upper: boolean, num: Num): string {
  if (v === null) return DASH;
  return `${upper ? '≤ ' : ''}${num(v, { digits: 3 })}`;
}

function HeldOutCard({ doc }: { doc: DemHistoryMatch }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const stateKey = useWorkbenchState()?.stateKey;
  const rows = heldOutRows(doc);
  const counts = historyMatchCounts(doc);
  const lim = doc.thresholds.held_out;
  const feedHead = (f: (typeof HM_FEEDS)[number]) => [t(`${feedClassText(f, num)} mm: throughput ratio`, `${feedClassText(f, num)} mm: razón de capacidad`), t(`${feedClassText(f, num)} mm: energy ratio`, `${feedClassText(f, num)} mm: razón de energía`), t(`${feedClassText(f, num)} mm: condition`, `${feedClassText(f, num)} mm: condición`)];
  const sizeLaw = isSizeLaw(doc);
  const lead = sizeLaw ? 1 : 0;
  const head = [t('Point', 'Punto'), ...(sizeLaw ? [t('Size exponent', 'Exponente de tamaño')] : []), ...HM_FEEDS.flatMap(feedHead), t('Both feeds', 'Ambas')];
  const [a, b] = HM_FEEDS;
  return (
    <PlotCard title={{ en: 'The held-out points at both feeds: ratios to the measurement and the condition', es: 'Los puntos reservados en ambas alimentaciones: razones a la medición y la condición' }} lane="replay" provenance="published" dataKey={stateKey}>
      <div className="cdem-vt cdem-hm" data-hm-heldout="">
        <p className="cdem-vt-summary" data-hm-summary="">
          {t(
            `The condition: a throughput ratio of at most ${num(lim.throughput_max, { digits: 3 })} and an energy ratio of at least ${num(lim.energy_min, { digits: 3 })}, never a choked run. It is met by ${num(counts.heldOutMeeting[a], { decimals: 0 })} of ${num(rows.length, { decimals: 0 })} points at ${feedClassText(a, num)} mm, by ${num(counts.heldOutMeeting[b], { decimals: 0 })} at ${feedClassText(b, num)} mm and by ${num(rows.filter((r) => r.atEveryFeed).length, { decimals: 0 })} at both.`,
            `La condición: una razón de capacidad de a lo más ${num(lim.throughput_max, { digits: 3 })} y una razón de energía de al menos ${num(lim.energy_min, { digits: 3 })}, nunca una corrida atascada. La cumplen ${num(counts.heldOutMeeting[a], { decimals: 0 })} de ${num(rows.length, { decimals: 0 })} puntos en ${feedClassText(a, num)} mm, ${num(counts.heldOutMeeting[b], { decimals: 0 })} en ${feedClassText(b, num)} mm y ${num(rows.filter((r) => r.atEveryFeed).length, { decimals: 0 })} en ambas.`,
          )}
        </p>
        <div className="cdem-tablewrap">
          <table className="caos-table" data-state="ready" data-hm-table="">
            <thead>
              <tr>
                {head.map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} data-hm-row={r.id} data-at-every-feed={String(r.atEveryFeed)}>
                  <th scope="row" className="cdem-hm-point">
                    {r.id}
                  </th>
                  {sizeLaw && (
                    <td data-label={head[1]} className="cdem-hm-num" data-hm-size-exponent={r.sizeExponent === null ? undefined : num(r.sizeExponent, { decimals: 3 })}>
                      {r.sizeExponent === null ? DASH : num(r.sizeExponent, { decimals: 3 })}
                    </td>
                  )}
                  {HM_FEEDS.flatMap((f, k) => {
                    const c = r.feeds[f];
                    const upper = c.entry === 'choked';
                    const base = 1 + lead + 3 * k;
                    const status = c.status === null ? null : pick(STATUS_NAME[c.status] ?? { en: c.status, es: c.status }, lang);
                    const word = c.met === true ? t('meets', 'cumple') : c.met === false ? `${t('does not meet', 'no cumple')}: ${pick(HELD_REASON[c.reason ?? 'other'], lang)}` : `${DASH} (${c.reason === 'no_wave' ? pick(HELD_REASON.no_wave, lang) : status})`;
                    return [
                      <td key={`${f}-t`} data-label={head[base]} data-upper-bound={upper ? '' : undefined} className="cdem-hm-num">
                        {ratioCell(c.throughput, upper, num)}
                      </td>,
                      <td key={`${f}-e`} data-label={head[base + 1]} className="cdem-hm-num">
                        {ratioCell(c.energy, false, num)}
                      </td>,
                      <td key={`${f}-c`} data-label={head[base + 2]} data-met={c.met === null ? 'none' : String(c.met)} data-entry={c.entry}>
                        {word}
                      </td>,
                    ];
                  })}
                  <td data-label={head[7 + lead]}>{r.atEveryFeed ? t('yes', 'sí') : t('no', 'no')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="caos-plot-note" data-hm-heldout-note="">
          {t(
            'A choked run is marked with an upper bound on its throughput and never meets the condition; a run without ratios is a dash and the way it ended, never a zero. The clause is read per parameter set: the same point must meet the condition at both feeds.',
            'Una corrida atascada lleva una cota superior de su capacidad y nunca cumple la condición; una corrida sin razones es un guion y la forma en que terminó, nunca un cero. La cláusula se lee por conjunto de parámetros: el mismo punto debe cumplir la condición en ambas alimentaciones.',
          )}
        </p>
      </div>
    </PlotCard>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The section.
// ---------------------------------------------------------------------------------------------------------------------------------

export type Study = 'seven' | 'size-law';

/** The control that chooses the study: two native buttons (keyboard reachable, the current one pressed), the size-law study first. */
function StudyControl({ studies, study, onPick }: { studies: { id: Study; doc: DemHistoryMatch }[]; study: Study; onPick: (s: Study) => void }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  return (
    <div className="cdem-controls cdem-points" role="group" aria-label={t('Study shown: which history matching of the particle simulation', 'Estudio mostrado: qué emparejamiento histórico de la simulación de partículas')} data-hm-study="">
      {studies.map((s) => (
        <button key={s.id} type="button" className="btn cdem-pointbtn" aria-pressed={s.id === study} data-study={s.id} onClick={() => onPick(s.id)}>
          {pick(studyLabel(s.doc, num), lang)}
        </button>
      ))}
    </div>
  );
}

/**
 * The section for the loaded documents: four cards when one is there, the readiness state of its row and nothing drawn when none is. The size-law
 * study's document (`sizeLaw`, undefined when the case index does not list it) is the default study; with both, a control chooses; with only one,
 * that study stands alone; a size-law document that cannot be read is said so and the seven-parameter study stays. The replicates over seeds
 * (`seeds`, undefined when the index does not list them) add their card after the held-out card when they repeat the study shown (DM-067).
 */
export function HistoryMatchSection({ history, sizeLaw, seeds, initialStudy, readiness }: { history: Loaded<DemHistoryMatch>; sizeLaw?: Loaded<DemHistoryMatch>; seeds?: Loaded<DemSeedReplicates>; initialStudy?: Study; readiness: Readiness | null | undefined }) {
  const lang = useShellLang();
  const t = useT();
  const [picked, setPicked] = useState<Study>(initialStudy ?? 'size-law');
  const view = viewState(readiness ?? null, ['dem-history-match']);
  const note = readiness !== undefined ? <NoteLine view={view} lang={lang} /> : null;
  if (history.state === 'loading' || sizeLaw?.state === 'loading') {
    return (
      <p className="caos-pending" data-state="loading" data-hm-state="loading">
        {t('Loading the history matching', 'Cargando el emparejamiento histórico')}
      </p>
    );
  }
  const sizeMissing = sizeLaw !== undefined && sizeLaw.state !== 'ready' ? (
    <p className="caos-pending" data-hm-size-law-missing="" data-state="unavailable" role={sizeLaw.state === 'error' ? 'alert' : undefined}>
      {t('The size-law study is not available yet: ', 'El estudio de la ley de tamaño aún no está disponible: ')}
      {sizeLaw.state === 'unavailable' ? bareReason(sizeLaw.reason, lang) : sizeLaw.state === 'error' ? <Q>{sizeLaw.error.replace(/^Error:\s*/, '')}</Q> : null}
    </p>
  ) : null;
  const studies: { id: Study; doc: DemHistoryMatch }[] = [];
  if (sizeLaw?.state === 'ready') studies.push({ id: 'size-law', doc: sizeLaw.data });
  if (history.state === 'ready') studies.push({ id: 'seven', doc: history.data });
  if (studies.length === 0) {
    const bad = history as Extract<Loaded<DemHistoryMatch>, { state: 'unavailable' | 'error' }>;
    return (
      <div className="cdem-hm-missing" data-hm-state="unavailable">
        {sizeMissing}
        <p className="caos-pending" data-state="unavailable" role={bad.state === 'error' ? 'alert' : undefined}>
          {t('The history matching of the particle simulation is not available yet: ', 'El emparejamiento histórico de la simulación de partículas aún no está disponible: ')}
          {bad.state === 'unavailable' ? bareReason(bad.reason, lang) : <Q>{bad.error.replace(/^Error:\s*/, '')}</Q>}
        </p>
        {note}
      </div>
    );
  }
  const current = studies.find((s) => s.id === picked) ?? studies[0];
  const doc = current.doc;
  return (
    <div className="cdem-hm-section" data-hm-state="ready" data-hm-result={doc.verdict.result} data-hm-shown={current.id}>
      {sizeMissing}
      {studies.length > 1 && <StudyControl studies={studies} study={current.id} onPick={setPicked} />}
      <VerdictCard key={`v-${current.id}`} doc={doc} view={view} readiness={readiness} />
      <RegionCard key={`r-${current.id}`} doc={doc} />
      <PlaneCard key={`p-${current.id}`} doc={doc} />
      <HeldOutCard key={`h-${current.id}`} doc={doc} />
      <Seeds seeds={seeds} study={current.id} />
    </div>
  );
}

/** The replicates over seeds: the card for the study they repeat, one line while they load or when they cannot be read, nothing when not listed. */
function Seeds({ seeds, study }: { seeds?: Loaded<DemSeedReplicates>; study: Study }) {
  const lang = useShellLang();
  const t = useT();
  if (seeds === undefined) return null;
  if (seeds.state === 'loading') {
    return (
      <p className="caos-pending" data-state="loading" data-seeds-loading="">
        {t('Loading the replicates over seeds', 'Cargando las réplicas con distintas semillas')}
      </p>
    );
  }
  if (seeds.state !== 'ready') {
    return (
      <p className="caos-pending" data-seeds-missing="" data-state="unavailable" role={seeds.state === 'error' ? 'alert' : undefined}>
        {t('The replicates over seeds are not available yet: ', 'Las réplicas con distintas semillas aún no están disponibles: ')}
        {seeds.state === 'unavailable' ? bareReason(seeds.reason, lang) : <Q>{seeds.error.replace(/^Error:\s*/, '')}</Q>}
      </p>
    );
  }
  return seeds.data.study === study ? <SeedReplicatesCard doc={seeds.data} /> : null;
}

/** The reason of the loader without the path it prefixes it with, so the sentence reads once. */
function bareReason(reason: { en: string; es: string }, lang: 'en' | 'es'): string {
  return reason[lang].replace(/^\S+\s+(?:is not available yet|aún no está disponible):\s*/i, '').replace(/^(\p{Lu})(?=\p{Ll})/u, (c) => c.toLowerCase());
}

/** The section of the App's view: loads the documents through the case index and the readiness, and says why when it cannot; the size-law document only when the index lists it; a test hands the loaded documents in. */
export function HistoryMatch({ readiness, history, sizeLaw, seeds }: { readiness: Readiness | null | undefined; history?: Loaded<DemHistoryMatch>; sizeLaw?: Loaded<DemHistoryMatch>; seeds?: Loaded<DemSeedReplicates> }) {
  const { index } = useView();
  const loaded = useArtifact<DemHistoryMatch>((signal) => (index ? loadDemHistoryMatch(index, signal) : new Promise<DemHistoryMatch>(() => undefined)), [index]);
  const listed = index?.files.includes(DEM_HISTORY_MATCH_SIZE_LAW_PATH) ?? false;
  const loadedSizeLaw = useArtifact<DemHistoryMatch>((signal) => (index && listed ? loadDemHistoryMatchSizeLaw(index, signal) : new Promise<DemHistoryMatch>(() => undefined)), [index, listed]);
  const seedsListed = index?.files.includes(DEM_SEED_REPLICATES_PATH) ?? false;
  const loadedSeeds = useArtifact<DemSeedReplicates>((signal) => (index && seedsListed ? loadDemSeedReplicates(index, signal) : new Promise<DemSeedReplicates>(() => undefined)), [index, seedsListed]);
  return <HistoryMatchSection history={history ?? loaded} sizeLaw={sizeLaw ?? (listed ? loadedSizeLaw : undefined)} seeds={seeds ?? (seedsListed ? loadedSeeds : undefined)} readiness={readiness} />;
}

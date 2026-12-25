// The view "Particle simulation" of the Validation group (tab `particles`; catalog row dem-run; requirements DM-012 to DM-017): the discrete
// element method run by the published package on the laboratory jaw crusher of the paper's tests, beside the measurement and the population
// balance. The stage replays the particles in the jaw's section (cropped to where they are) with the moving plate, the magnified crushing zone
// and three anchored callouts; the per-stroke power and the mass passed share one stroke cursor with the stage in both directions (the shell's
// linked-view store, scoped to this view); the three operating points are on shared axes for throughput, net power and product P80 with the
// measurement's band, the simulation's standard error and the population balance's spread; then the product size distribution, the verdict
// table with its sources, and the states of the row. Every number is read from the document by a function of demModel.ts. The view shows a
// laboratory machine, not the selected case, and says so. The document's and the package's own English texts are quoted verbatim in blocks
// marked as such (translate="no", lang="en"), never rewritten.
import { LinkedViewProvider, PlotCard, prefersReducedMotion, runStagedTransition, ViewsRow, useLinkedCursor, useShellLang, useWorkbenchState, type BiText, type MotionStage } from '@fasl-work/caos-app-shell';
import { UPlotChart, type ChartSeries } from '@fasl-work/caos-app-shell/chart';
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { loadDemFrames, loadDemRun, useArtifact, type Loaded } from '../api/artifacts';
import type { DemDrawnChamber, DemHistoryMatch, DemRun, DemSeedReplicates, Readiness, Text } from '../lib/contract.types';
import { NoteLine } from '../readiness/ReadinessNote';
import { viewState } from '../readiness/readiness';
import { useReadiness } from '../readiness/useReadiness';
import { ChartCallouts, type CalloutSpec, type ChartFrame, type PlotBox } from './callouts';
import {
  calloutSource,
  calloutState,
  capitalised,
  comparisonReadout,
  comparisonSlot,
  curveRuns,
  distributionChart,
  distributionKey,
  distributionReadout,
  distributionSlot,
  markOf,
  settingLabelPlacement,
  SLOT_HINT,
  CHART_QUANTITIES,
  calibrationNote,
  calibrationObservation,
  pointButtonText,
  ruleStops,
  staleBakeNote,
  stopClause,
  stoppedSimulationNote,
  comparisonKey,
  comparisonReader,
  comparisonSeries,
  cursorOfStrokeIndex,
  DEFAULT_SPEED,
  distributionReader,
  feedClassText,
  finalAttempt,
  frameBelow,
  hasPaperSimulation,
  heldOutWord,
  isComplete,
  labMachine,
  limitRows,
  rollingNote,
  MARK_COLORS,
  modelRows,
  nearerSentence,
  noValueNote,
  openingCursor,
  overlapClause,
  packageMessage,
  pairTitle,
  paperSimulation,
  pointCallouts,
  powerRange,
  QUANTITIES,
  ruleRows,
  secondCaseName,
  secondCaseRows,
  secondCaseSentence,
  secondCaseSummary,
  thirdCaseName,
  thirdCaseNote,
  thirdCaseRows,
  thirdCaseSentence,
  thirdCaseSummary,
  thirdHeldOutWord,
  feedSentence,
  escapeSentence,
  runsStateText,
  QUANTITY_DECIMALS,
  QUANTITY_NAME,
  QUANTITY_UNIT,
  runStatusText,
  SIDE_NAME,
  signedPct,
  SPREAD_NAME,
  storedRateText,
  takeaway,
  VERDICT_MARK,
  VERDICT_SCOPE,
  verdictRows,
  verdictSummary,
  verdictWord,
  windowMeanPower,
  type ChartQuantity,
  type DemFrames,
  type DemPoint,
  type DistributionChart,
  type KeyEntry,
  type MarkSide,
  type ModelCell,
  type ReaderLayer,
  type Num,
  type QuantitySeries,
} from './demModel';
import { EnergyCard } from './demEnergy';
import { DrawnChamber } from './demDrawnChamber';
import { HistoryMatch } from './demHistoryMatch';
import { FramesState, REDUCED_NOTE, ReplayControls, ReplayStage, StageCard } from './demReplay';
import { useNum, useT, useView } from './shared';

const pick = (t: { en: string; es: string }, lang: 'en' | 'es'): string => t[lang];

/** The document's or the package's own words, in English, verbatim: marked as foreign-language text so a Spanish page never rewrites their numbers. */
export function Q({ children }: { children: ReactNode }) {
  return (
    <q className="cdem-quote" translate="no" lang="en">
      {children}
    </q>
  );
}

/** The callouts of a point for the stage: the model's three, in the reader's numbers; a value that is missing has no unit. */
export function calloutSpecs(point: DemPoint, num: Num): CalloutSpec[] {
  return pointCallouts(point).map((c) => {
    const source = calloutSource(c, num);
    return {
      id: c.id,
      eyebrow: c.eyebrow,
      value: c.value === null ? null : num(c.value, c.decimalsOrDigits),
      unit: c.value === null ? { en: '', es: '' } : c.unit,
      state: calloutState(c.state),
      source,
      missing: source,
    };
  });
}

/** The note that says what the view shows: a laboratory machine of published tests, not the case selected in the workbench. */
export function LabNote({ run }: { run: DemRun }) {
  const lang = useShellLang();
  const num = useNum();
  const m = run.machine;
  const machine = labMachine(m.name, lang);
  const text =
    lang === 'es'
      ? `Esta vista muestra ${machine} (boca ${num(m.gape_mm, { digits: 3 })} mm, ancho ${num(m.width_mm, { digits: 3 })} mm, carrera ${num(m.throw_mm, { digits: 3 })} mm), una máquina de ensayos publicados, no la máquina del caso elegido en el panel.`
      : `This view shows ${machine} (gape ${num(m.gape_mm, { digits: 3 })} mm, width ${num(m.width_mm, { digits: 3 })} mm, throw ${num(m.throw_mm, { digits: 3 })} mm), a machine of published tests, not the machine of the case selected in the workbench.`;
  return (
    <p className="caos-plot-note cdem-labnote" data-lab-note="">
      {text}
    </p>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The operating point choice.
// ---------------------------------------------------------------------------------------------------------------------------------

function PointChoice({ run, pointId, onPick }: { run: DemRun; pointId: string; onPick: (id: string) => void }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  return (
    <div className="cdem-controls cdem-points" role="group" aria-label={t('Operating point: the feed class of the test', 'Punto de operación: la clase de alimentación del ensayo')} data-point-choice="">
      {run.points.map((p) => (
        <button key={p.id} type="button" className="btn cdem-pointbtn" aria-pressed={p.id === pointId} data-point={p.id} data-run-status={p.simulation.status} onClick={() => onPick(p.id)}>
          {pick(pointButtonText(p, num), lang)}
        </button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The staged change of operating point (ADR-0082 rule 4): the stage first, then the per-stroke series, then the rest; instant under reduced motion.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The stages of a change of operating point, in order: each sets how much of the view is shown (1 the stage, 2 the series, 3 everything). */
export function pointStages(set: (step: number) => void): MotionStage[] {
  return [
    { run: () => set(1), durationMs: 320 },
    { run: () => set(2), durationMs: 320 },
    { run: () => set(3), durationMs: 0 },
  ];
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The linked per-stroke series.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The marker of the stroke cursor on a per-stroke chart: one vertical mark at the cursor. */
export const cursorMark = (cursor: number): { x: number; label: BiText } => ({ x: cursor, label: { en: 'cursor', es: 'cursor' } });

/** The hint under the comparison and distribution charts: it says what a touch does as well as a pointer. */
export const READ_HINT = { en: 'Hover or touch a point to read its values', es: 'Pase el cursor o toque un punto para leer sus valores' } as const;

/** Why zoom, pan and the brush are off on the three comparison charts (R1 and Z1 of the third reading): the shell re-ranges a chart's y axis to the visible data on a zoom and publishes only its x view, so the marks of the other sides, which the view draws over the plot on the chart's fixed range, would stand at wrong values; and three feed classes are compared on one zero line. Until the shell publishes its y view or draws these series itself (a shell defect), the chart does not zoom. */
export const ZOOM_OFF_COMPARISON = {
  en: 'Zoom is off: three feed classes are compared on one zero line, and the marks of the other sides are drawn by the view on that fixed range.',
  es: 'Sin zoom: tres clases de alimentación se comparan sobre una misma línea de cero, y las marcas de los otros lados las dibuja la vista en ese rango fijo.',
} as const;

/** The same for the size distribution: the view draws its curves over the whole range of sizes. */
export const ZOOM_OFF_DISTRIBUTION = {
  en: 'Zoom is off: the curves are drawn by the view over the whole range of sizes and cannot follow a zoom of this chart yet.',
  es: 'Sin zoom: la vista dibuja las curvas sobre todo el rango de tamaños y aún no pueden seguir un zoom de este gráfico.',
} as const;

const SERIES_HINT: BiText = { en: 'Choose a stroke on the chart to move the replay', es: 'Elija un golpe en el gráfico para mover la repetición' };

function StrokeSeries({ point, cursor, onPick }: { point: DemPoint; cursor: number; onPick: (stroke: number) => void }) {
  const lang = useShellLang();
  const num = useNum();
  const s = point.simulation;
  const strokes = [...s.series.stroke];
  const w = s.window;
  const mean = windowMeanPower(s);
  const unitP: BiText = { en: 'W', es: 'W' };
  const x = { values: strokes, label: { en: 'Stroke', es: 'Golpe' }, range: [0, strokes[strokes.length - 1] + 1] as [number, number] };
  const stopAt = finalAttempt(s).stopped_during_stroke;
  // the cursor and, for a run that did not complete, the stroke it stopped in
  // the cursor is the shell's mark; the stop of a run that did not complete is the view's own (StopMark): dashed, in the alarm colour, with its label on a line of its own
  const marks = [cursorMark(cursor)];
  const stopMark = !isComplete(s) && stopAt !== null ? stopAt : null;
  const [pLo, pHi] = powerRange(s);
  const yMaxM = Math.max(...s.series.passed_kg, ...s.series.hold_up_kg, s.mass_fed_kg) * 1.1;
  const power: ChartSeries[] = [{ id: 'plate-power', label: { en: 'Plate power per stroke', es: 'Potencia de la placa por golpe' }, values: [...s.series.plate_power_w], color: '--color-accent', width: 2 }];
  // neutral series: colour is reserved for state and focus, and the cursor has a colour of its own
  const mass: ChartSeries[] = [
    { id: 'passed', label: { en: 'Mass passed', es: 'Masa pasada' }, values: [...s.series.passed_kg], color: '--color-fg', width: 2 },
    { id: 'held', label: { en: 'Mass held in the chamber', es: 'Masa retenida en la cámara' }, values: [...s.series.hold_up_kg], color: '--color-fg-subtle', width: 1.6, dash: [5, 3] },
  ];
  const pick = (i: number) => onPick(strokes[Math.max(0, Math.min(strokes.length - 1, i))]);
  return (
    <div className="cdem-series-row" data-stroke-series="" data-cursor-stroke={cursor} data-window={w ? `${w.first_stroke},${w.last_stroke}` : ''}>
      <div className="cdem-series-cell">
        <ChartCallouts
          callouts={[]}
          points={[]}
          frame={{ x: x.range, y: [pLo, pHi] }}
          overlay={(at) => (
            <>
              {w && <WindowBand at={at} from={w.first_stroke - 0.5} to={w.last_stroke + 0.5} yTop={pHi} yBottom={pLo} cursor={cursor} label={lang === 'es' ? 'ventana estacionaria' : 'steady window'} />}
              {stopMark !== null && <StopMark at={at} x={stopMark} xMax={x.range[1]} yTop={pHi} yBottom={pLo} label={lang === 'es' ? 'corrida detenida' : 'run stopped'} />}
            </>
          )}
        >
          <UPlotChart
            title={{ en: 'Plate power per stroke, with the steady window', es: 'Potencia de la placa por golpe, con la ventana estacionaria' }}
            height="fill"
            x={x}
            y={{ label: { en: 'Plate power', es: 'Potencia de la placa' }, unit: unitP, range: [pLo, pHi], format: { digits: 3 } }}
            series={power}
            marks={marks}
            yMarks={mean === null ? [] : [{ y: mean, label: { en: `window mean ${num(mean, { digits: 3 })} W`, es: `media de la ventana ${num(mean, { digits: 3 })} W` }, tone: 'neutral' }]}
            onPick={pick}
            hint={SERIES_HINT}
            readout={(i) => `${lang === 'es' ? 'golpe' : 'stroke'} ${strokes[i]}: ${num(s.series.plate_power_w[i], { digits: 3 })} W`}
          />
        </ChartCallouts>
      </div>
      <div className="cdem-series-cell">
        <ChartCallouts
          callouts={[]}
          points={[]}
          frame={{ x: x.range, y: [0, yMaxM] }}
          overlay={(at) => (stopMark !== null ? <StopMark at={at} x={stopMark} xMax={x.range[1]} yTop={yMaxM} yBottom={0} label={lang === 'es' ? 'corrida detenida' : 'run stopped'} /> : null)}
        >
        <UPlotChart
          title={{ en: 'Mass passed and held, with the spheres held', es: 'Masa pasada y retenida, con las esferas retenidas' }}
          height="fill"
          x={x}
          y={{ label: { en: 'Mass', es: 'Masa' }, unit: { en: 'kg', es: 'kg' }, range: [0, yMaxM], format: { digits: 3 } }}
          series={mass}
          marks={marks}
          onPick={pick}
          hint={SERIES_HINT}
          readout={(i) =>
            lang === 'es'
              ? `golpe ${strokes[i]}: pasados ${num(s.series.passed_kg[i], { digits: 3 })} kg; retenidas ${s.series.held[i]} esferas (${num(s.series.hold_up_kg[i], { digits: 3 })} kg)`
              : `stroke ${strokes[i]}: passed ${num(s.series.passed_kg[i], { digits: 3 })} kg; held ${s.series.held[i]} spheres (${num(s.series.hold_up_kg[i], { digits: 3 })} kg)`
          }
        />
        </ChartCallouts>
      </div>
    </div>
  );
}

/** The steady window shaded behind a per-stroke chart: a band from stroke `from` to `to` over the plot's height, with its name. */
export function windowLabelSide(from: number, to: number, cursor: number): 'left' | 'right' {
  // the label stands at the inside edge of the band that is farther from the cursor, so it never sits under the cursor's own label
  return cursor < (from + to) / 2 ? 'right' : 'left';
}

function WindowBand({ at, from, to, yTop, yBottom, cursor, label }: { at: (p: { x: number; y: number }) => { x: number; y: number }; from: number; to: number; yTop: number; yBottom: number; cursor: number; label: string }) {
  const a = at({ x: from, y: yTop });
  const b = at({ x: to, y: yBottom });
  const side = windowLabelSide(from, to, cursor);
  return (
    <g data-window-band="" data-window-from={from} data-window-to={to}>
      <rect x={Math.min(a.x, b.x)} y={Math.min(a.y, b.y)} width={Math.abs(b.x - a.x)} height={Math.abs(b.y - a.y)} fill="color-mix(in oklab, var(--color-accent) 12%, transparent)" stroke="var(--color-accent)" strokeWidth={1} strokeDasharray="4 3" />
      <text data-window-label={side} x={side === 'right' ? Math.max(a.x, b.x) - 4 : Math.min(a.x, b.x) + 4} y={Math.min(a.y, b.y) + 26} textAnchor={side === 'right' ? 'end' : 'start'} fontSize={11} fill="var(--color-fg-subtle)" style={{ fontFamily: 'var(--font-sans)' }}>
        {label}
      </text>
    </g>
  );
}

/** The stop of a run that did not complete: a dashed line in the alarm colour with its label on a line of its own, so it is told from the cursor by colour, dash and place. */
export function StopMark({ at, x, xMax, yTop, yBottom, label }: { at: (p: { x: number; y: number }) => { x: number; y: number }; x: number; xMax: number; yTop: number; yBottom: number; label: string }) {
  const a = at({ x, y: yTop });
  const b = at({ x, y: yBottom });
  // the label stands in the top margin, clear of the series and of the cursor's line: at the right of the stop line, or at its left near the plot's right edge
  const room = at({ x: xMax, y: yTop }).x - a.x;
  const right = room > 90;
  return (
    <g data-stop-mark={x}>
      <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="var(--color-bad)" strokeWidth={1.6} strokeDasharray="2 3" />
      <text x={right ? a.x + 5 : a.x - 5} y={a.y - 5} textAnchor={right ? 'start' : 'end'} fontSize={11} fill="var(--color-bad)" data-stop-label="" style={{ fontFamily: 'var(--font-sans)' }}>
        {label}
      </text>
    </g>
  );
}

function SeriesCard({ point, cursor, onPick }: { point: DemPoint; cursor: number; onPick: (stroke: number) => void }) {
  const stateKey = useWorkbenchState()?.stateKey;
  return (
    <PlotCard title={{ en: 'Per stroke: power and mass passed, linked to the replay', es: 'Por golpe: potencia y masa pasada, ligadas a la repetición' }} lane="replay" provenance="published" dataKey={stateKey}>
      <StrokeSeries point={point} cursor={cursor} onPick={onPick} />
    </PlotCard>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The stage of one operating point.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The run's status line: where and why it stopped or how it completed, the overlap clause the power verdicts rest on, and the package's own message in English. */
function StatusLine({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const status = runStatusText(point.simulation, num);
  const clause = overlapClause(point.simulation, run.settings, num);
  const message = packageMessage(point.simulation);
  return (
    <p className="cdem-status" data-run-status={point.simulation.status} data-state-run={isComplete(point.simulation) ? 'complete' : 'stopped'}>
      {pick(status, lang)}
      {clause ? ` ${pick(clause, lang)}` : ''}
      {message && (
        <>
          {' '}
          {t('The package’s message, in English: ', 'Mensaje del paquete, en inglés: ')}
          <Q>{message}</Q>
        </>
      )}
    </p>
  );
}

/** The state of the three runs at the chosen point, said whenever any of them did not complete (D2-8). */
function RunsState({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const text = runsStateText(run, point, num);
  if (!text) return null;
  return (
    <p className="cdem-status" data-runs-state="" data-run-states={[point.simulation.status, point.second_case.status, point.third_case.status].join(' ')}>
      {pick(text, lang)}
    </p>
  );
}

/** What left the jaw over the hopper walls in the three runs of the chosen point, said only when any run has any (DM-034): spheres that are not product. */
function EscapeLine({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const text = escapeSentence(run, point, num);
  if (!text) return null;
  return (
    <p className="cdem-status" data-escapes="" data-escaped-spheres={[point.simulation, point.second_case, point.third_case].map((b) => b.escaped_spheres).join(' ')}>
      {pick(text, lang)}
    </p>
  );
}

/** The state of the run of the calibration fed at the measured throughput, with the package's message, when that run did not complete. */
function ThirdCaseStatus({ point }: { point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  if (isComplete(point.third_case)) return null;
  const name = pick(thirdCaseName(true), lang);
  const message = packageMessage(point.third_case);
  return (
    <p className="cdem-status" data-third-case-status="" data-third-case={name} data-run-status={point.third_case.status}>
      {name}: {pick(runStatusText(point.third_case, num, false), lang)}
      {message && (
        <>
          {' '}
          {t('The package’s message, in English: ', 'Mensaje del paquete, en inglés: ')}
          <Q>{message}</Q>
        </>
      )}
    </p>
  );
}

/** The state of the calibration's run at the chosen point, said whenever any of the point's three runs did not complete; it stands under the stage card so the stage keeps its measured shares. */
function SecondCaseStatus({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  if (isComplete(point.simulation) && isComplete(point.second_case) && isComplete(point.third_case)) return null;
  const calib = pick(secondCaseName(run, true, num), lang);
  const message = packageMessage(point.second_case);
  return (
    <p className="cdem-status" data-second-case-status="" data-second-case={calib} data-run-status={point.second_case.status}>
      {calib}: {pick(runStatusText(point.second_case, num, false), lang)}
      {message && (
        <>
          {' '}
          {t('The package’s message, in English: ', 'Mensaje del paquete, en inglés: ')}
          <Q>{message}</Q>
        </>
      )}
    </p>
  );
}

function MainRow({ run, point, frames, speed, onSpeed, reducedMotion, choice, cursor }: { run: DemRun; point: DemPoint; frames: Loaded<DemFrames>; speed: number; onSpeed: (s: number) => void; reducedMotion?: boolean; choice: ReactNode; cursor: number | null }) {
  const lang = useShellLang();
  const num = useNum();
  const stateKey = useWorkbenchState()?.stateKey;
  const r = point.simulation.replay;
  const at = cursor ?? openingCursor(point);
  if (!r || at === null) {
    return (
      <p className="caos-pending" data-state="unavailable">
        {lang === 'es' ? 'Este punto no registró cuadros: no hay repetición de partículas.' : 'This point recorded no frames: there is no particle replay.'}
      </p>
    );
  }
  const frame = frameBelow(r, at);
  const ready = frames.state === 'ready' ? frames.data : null;
  const reduced = reducedMotion ?? prefersReducedMotion();
  return (
    <StageCard title={{ en: 'Laboratory jaw, not the selected case: particle replay', es: 'Mandíbula de laboratorio, no el caso elegido: repetición de partículas' }} stateKey={stateKey}>
      <div className="cdem-stage-bar">
        {choice}
        <ReplayControls point={point} frame={frame} reducedMotion={reducedMotion} speed={speed} onSpeed={onSpeed} />
      </div>
      <p className="cdem-status" data-stored-rate="" data-reduced-motion-note={reduced ? '' : undefined}>
        {pick(storedRateText(r), lang)}
        {reduced ? ` ${pick(REDUCED_NOTE, lang)}` : ''}
      </p>
      {frames.state === 'loading' || frames.state === 'unavailable' || frames.state === 'error' ? (
        <FramesState frames={frames} />
      ) : (
        <div className="cdem-fill cdem-stage-fill" data-frames="ready">
          <ReplayStage run={run} point={point} frames={ready} cursor={at} callouts={calloutSpecs(point, num)} />
        </div>
      )}
      <StatusLine run={run} point={point} />
    </StageCard>
  );
}

/** The takeaway sentence and the readiness line: the first block after the stage card. */
function AfterStage({ run, point, readiness, stale }: { run: DemRun; point: DemPoint; readiness: ReactNode; stale: Text | null }) {
  const lang = useShellLang();
  const num = useNum();
  return (
    <div className="cdem-after-stage" data-after-stage="">
      <p className="cdem-takeaway" data-takeaway="">
        {pick(takeaway(point, run.bands, num), lang)}
      </p>
      {/* the feed of the product's run stands under the stage card, as the states of the runs do, so the stage keeps its measured
          height (the magnified zone is held at 380 px at 1280 by 800; inside the card this line took 8 px of it) */}
      <p className="cdem-status" data-feed-line="" data-feed-level={point.simulation.feed.level_height_mm ?? undefined} data-level-waits={point.simulation.level_waits ?? undefined}>
        {pick(feedSentence(point, num), lang)}
      </p>
      <RunsState run={run} point={point} />
      <EscapeLine run={run} point={point} />
      <SecondCaseStatus run={run} point={point} />
      <ThirdCaseStatus point={point} />
      {stale && (
        <p className="caos-plot-note" data-readiness="stale" data-engine-version-check="">
          {pick(stale, lang)}
        </p>
      )}
      {readiness}
    </div>
  );
}

/** The cursor of the enclosing linked-view store, read where the per-stroke series are drawn. */
function Linked({ point, children }: { point: DemPoint; children: (cursor: number | null, scrub: (c: number | null) => void) => ReactNode }) {
  const { cursor, scrub } = useLinkedCursor();
  return <>{children(cursor ?? openingCursor(point), scrub)}</>;
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The comparison on shared axes.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The panel's height for the first row: the view's parent is sized by the shell (a flex column of the App's panel), and the stage takes all of it
 * so the rest starts under the fold. Below 900 px the page scrolls and the row keeps its own minimum. */
function usePanelHeight(): [(el: HTMLDivElement | null) => void] {
  const ro = useRef<ResizeObserver | null>(null);
  const ref = (el: HTMLDivElement | null) => {
    ro.current?.disconnect();
    ro.current = null;
    const parent = el?.parentElement;
    if (!el || !parent || typeof ResizeObserver === 'undefined') return;
    const set = () => {
      if (window.innerWidth < 900) el.style.removeProperty('--cdem-main');
      else {
        // what is left of the panel below the first row's top, never more than what is left of the viewport (the footer takes about 44 px)
        const main = el.querySelector('.cdem-dem-main');
        const top = main ? main.getBoundingClientRect().top : parent.getBoundingClientRect().top;
        const inPanel = parent.getBoundingClientRect().bottom - top;
        el.style.setProperty('--cdem-main', `${Math.max(448, Math.min(inPanel, window.innerHeight - top - 34))}px`);
      }
    };
    ro.current = new ResizeObserver(set);
    ro.current.observe(parent);
    set();
  };
  return [ref];
}

const COLORS = MARK_COLORS;

type At = (p: { x: number; y: number }) => { x: number; y: number };

/** Half the side of the measurement's square [px]. */
export const SQUARE_HALF = 5.5;

/** The size across of the marker the shell draws for the one series it is given [px]: the view's square is drawn over it and covers it wholly, in every theme (the square's half side is more than half this size plus the marker's own edge). */
export const SHELL_MARKER_PX = 8;

/** The glyph of a mark, in the key and in the plot (one drawing for both): a square (the measurement), a disc (the particle simulation), a disc with a bar across it (its product before the stop), a triangle pointing up (the population balance), a ring (the calibration), a ring with a cross (its product before the stop), a hollow square (the calibration fed at the measured throughput) and one with a cross (its product before the stop), a diamond (the paper's own simulation) or a line with the curve's pattern. Drawn around (0, 0), 14 by 14. */
export function MarkGlyph({ entry }: { entry: KeyEntry }) {
  const c = `var(${entry.color})`;
  switch (entry.shape) {
    case 'line':
      return <line x1={-7} y1={0} x2={7} y2={0} stroke={c} strokeWidth={entry.width ?? 2} strokeDasharray={entry.dash?.join(' ')} />;
    case 'square':
      return <rect x={-SQUARE_HALF} y={-SQUARE_HALF} width={2 * SQUARE_HALF} height={2 * SQUARE_HALF} fill={c} />;
    case 'triangle':
      return <path d="M0 -6L5.5 4.5L-5.5 4.5Z" fill={c} />;
    case 'diamond':
      return <path d="M0 -6.5L6.5 0L0 6.5L-6.5 0Z" fill={c} />;
    case 'ring':
      return (
        <>
          <circle r={4.5} fill={c} />
          <circle r={3} fill="var(--color-surface)" />
        </>
      );
    case 'ring-cross':
      return (
        <>
          <circle r={4.5} fill={c} />
          <circle r={3} fill="var(--color-surface)" />
          <path d="M-5.5 -5.5L5.5 5.5M-5.5 5.5L5.5 -5.5" stroke={c} strokeWidth={1.4} fill="none" />
        </>
      );
    case 'box':
      return (
        <>
          <rect x={-4.5} y={-4.5} width={9} height={9} fill={c} />
          <rect x={-3} y={-3} width={6} height={6} fill="var(--color-surface)" />
        </>
      );
    case 'box-cross':
      return (
        <>
          <rect x={-4.5} y={-4.5} width={9} height={9} fill={c} />
          <rect x={-3} y={-3} width={6} height={6} fill="var(--color-surface)" />
          <path d="M-5.5 -5.5L5.5 5.5M-5.5 5.5L5.5 -5.5" stroke={c} strokeWidth={1.4} fill="none" />
        </>
      );
    case 'disc-bar':
      return (
        <>
          <circle r={4.5} fill={c} />
          <rect x={-4.5} y={-1} width={9} height={2} fill="var(--color-surface)" />
        </>
      );
    default:
      return <circle r={4.5} fill={c} />;
  }
}

/** The key under a chart: one entry per series with the glyph of its mark (a ring for the calibration, a cross on its stopped product, a bar on the particle simulation's), so no entry differs from another by colour alone. The shell draws no key of its own for these charts (it is given one series). */
function SeriesKey({ entries }: { entries: KeyEntry[] }) {
  const lang = useShellLang();
  return (
    <ul className="cdem-key" data-cdem-key="" aria-label={lang === 'es' ? 'Series del gráfico' : 'Series of the chart'}>
      {entries.map((e) => (
        <li key={e.id} className="cdem-key-item" data-key-id={e.id} data-glyph={e.shape} data-color={e.color} data-dash={e.dash ? e.dash.join(' ') : undefined}>
          <svg className="cdem-key-glyph" width={14} height={14} viewBox="-7 -7 14 14" aria-hidden="true">
            <MarkGlyph entry={e} />
          </svg>
          {capitalised(pick(e.label, lang))}
        </li>
      ))}
    </ul>
  );
}

/**
 * What the view's readout slot holds for the index the shell reports under the cursor or the keyboard crosshair: the text of the reading, or null (the
 * hint) when the cursor is on no point or on an index the chart no longer has (the point changed under it).
 */
export function cursorSlotRead(cursor: number | null, count: number, read: (i: number) => string): string | null {
  const i = cursorSlotIndex(cursor, count);
  return i === null ? null : read(i);
}

/** The index the slot reads: the one the shell reports when it is an index of the chart, else null (the hint). */
export function cursorSlotIndex(cursor: number | null, count: number): number | null {
  return cursor !== null && Number.isInteger(cursor) && cursor >= 0 && cursor < count ? cursor : null;
}

/**
 * The view's readout under a chart, above its key (R1 of the third reading): what a hover or an arrow key reads of the sides the shell's one-line
 * readout does not name. It has one height (workbench.css, `--cdem-slot-lines`), its text wraps inside it and never grows it, so a reading cannot
 * move the plot, the key or the note; at rest it holds a short hint. A live region of its own, announced whole.
 */
export function CursorSlot({ id, text, hint, index = null }: { id: string; text: string | null; hint: string; index?: number | null }) {
  // the index is declared so that a measure reads which position the readings are of: the shell's keyboard crosshair visits the x values
  // where its one series has a value, not every x of the chart
  return (
    <p className="cdem-cursor-slot" data-cursor-slot={id} data-state={text === null ? 'rest' : 'read'} data-index={text === null || index === null ? undefined : index} aria-live="polite" aria-atomic="true">
      {text ?? hint}
    </p>
  );
}

/** What a screen reader gets beside a chart, on top of the shell's own summary and table (which describe the one series the shell is given, the measurement): the summary and one table (a row per feed class or size, a column per side drawn, each column marked with its side and each cell with whether it holds a value). */
function ReaderLayerView({ id, layer }: { id: string; layer: ReaderLayer }) {
  return (
    <div className="sr-only" data-reader-layer={id}>
      <p data-reader-summary="">{layer.summary}</p>
      <table data-reader-table="">
        <caption>{layer.caption}</caption>
        <thead>
          <tr>
            {layer.head.map((h, i) => (
              <th key={i} scope="col" data-side={i === 0 ? undefined : layer.sides[i - 1]}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {layer.rows.map((row, r) => (
            <tr key={r}>
              {row.map((cell, c) =>
                c === 0 ? (
                  <th key={c} scope="row">
                    {cell}
                  </th>
                ) : (
                  <td key={c} data-has-value={String(layer.present[r][c - 1])}>
                    {cell}
                  </td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Whisker({ x, lo, hi, color, at }: { x: number; lo: number; hi: number; color: string; at: At }) {
  const a = at({ x, y: lo });
  const b = at({ x, y: hi });
  return (
    <g stroke={color} strokeWidth={1.6} fill="none">
      <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} />
      <line x1={a.x - 4} y1={a.y} x2={a.x + 4} y2={a.y} />
      <line x1={b.x - 4} y1={b.y} x2={b.x + 4} y2={b.y} />
    </g>
  );
}

/** The x position of a side's mark within its category: the sides of a point are a little apart so none hides another (the paper's own simulation two steps left of the measurement). */
export const sideOffset = (side: MarkSide, dx: number): number => (side === 'simulation' ? -dx : side === 'population_balance' ? dx : side === 'second_case' ? 2 * dx : side === 'third_case' ? 3 * dx : side === 'paper' ? -2 * dx : 0);

/** The horizontal offset of a side's mark [categories] and the half width of the measurement's band: the three feed classes are equally spaced positions 1, 2 and 3. */
export const CATEGORY = { dx: 0.14, half: 0.3 } as const;

/** One mark of a side in the plot: the glyph of its key entry (the same drawing) at the pixel of its value. A calibration mark also carries `data-calibration-mark`, a run that stopped `data-stopped`. */
function SideMark({ id, side, stopped, imposed, heldBack, at }: { id: string; side: MarkSide; stopped?: boolean; imposed?: boolean; heldBack?: boolean; at: { x: number; y: number } }) {
  const m = markOf(side, stopped);
  return (
    <g data-mark={id} data-side={side} data-shape={m.shape} data-calibration-mark={side === 'second_case' || side === 'third_case' ? id : undefined} data-imposed={imposed ? '' : undefined} data-held-back={heldBack ? '' : undefined} data-stopped={stopped ? '' : undefined} transform={`translate(${at.x} ${at.y})`}>
      <MarkGlyph entry={{ id: side, label: { en: '', es: '' }, ...m }} />
    </g>
  );
}

/**
 * What the comparison draws over the chart, in the plot's own scales (`at` maps a data point to pixels): the measurement's band shaded, the
 * standard error of the particle simulation, the calibration and the spread of the population balance as bars, and the mark of every side that
 * states a value, each with a shape of its own (the shell is given the measurement alone; its marker lies under the measurement's square). A
 * side that states no value has no mark at all: it is said in words in the chart's own note (noValueNote), a line of its own under the chart.
 */
export function ComparisonOverlay({ series, at, inView = () => true }: { series: QuantitySeries; at: At; inView?: (p: { x: number; y: number }) => boolean }) {
  const rows = series.points.map((p, i) => ({ p, c: i + 1 }));
  // a mark or a bar whose point lies outside the rendered view is not drawn (Z1: `at` would clamp it onto the plot's edge, where the marks of several classes stack)
  const whisker = (x: number, lo: number, hi: number, color: string) => (inView({ x, y: lo }) && inView({ x, y: hi }) ? <Whisker x={x} lo={lo} hi={hi} color={color} at={at} /> : null);
  const mark = (id: string, side: MarkSide, x: number, y: number, stopped?: boolean, imposed?: boolean, heldBack?: boolean) => (inView({ x, y }) ? <SideMark id={id} side={side} stopped={stopped} imposed={imposed} heldBack={heldBack} at={at({ x, y })} /> : null);
  return (
    <g data-comparison-overlay={series.quantity}>
      {rows.map(({ p, c }) => {
        const m = p.measurement;
        if (m.lo === null || m.hi === null) return null;
        const lo = at({ x: c - CATEGORY.half, y: m.hi });
        const hi = at({ x: c + CATEGORY.half, y: m.lo });
        // a band wholly outside the view has both its edges clamped onto one edge of the plot: it has no width and is not drawn; one that reaches into the view is cut at its edge
        if (hi.x - lo.x < 1e-6) return null;
        return <rect key={`b${p.id}`} data-measurement-band={p.id} x={lo.x} y={Math.min(lo.y, hi.y)} width={hi.x - lo.x} height={Math.abs(hi.y - lo.y)} fill="color-mix(in oklab, var(--color-fg) 12%, transparent)" stroke="var(--color-fg-subtle)" strokeWidth={1} strokeDasharray="4 3" />;
      })}
      {rows.map(({ p, c }) => (
        <g key={`w${p.id}`}>
          {p.simulation.lo !== null && p.simulation.hi !== null && whisker(c + sideOffset('simulation', CATEGORY.dx), p.simulation.lo, p.simulation.hi, `var(${COLORS.simulation})`)}
          {p.population_balance.lo !== null && p.population_balance.hi !== null && whisker(c + sideOffset('population_balance', CATEGORY.dx), p.population_balance.lo, p.population_balance.hi, `var(${COLORS.population_balance})`)}
          {p.second_case.lo !== null && p.second_case.hi !== null && whisker(c + sideOffset('second_case', CATEGORY.dx), p.second_case.lo, p.second_case.hi, `var(${COLORS.second_case})`)}
          {p.third_case.lo !== null && p.third_case.hi !== null && whisker(c + sideOffset('third_case', CATEGORY.dx), p.third_case.lo, p.third_case.hi, `var(${COLORS.third_case})`)}
        </g>
      ))}
      {rows.map(({ p, c }) => (
        <g key={`m${p.id}`}>
          {p.measurement.value !== null && mark(p.id, 'measurement', c + sideOffset('measurement', CATEGORY.dx), p.measurement.value)}
          {p.simulation.value !== null && mark(p.id, 'simulation', c + sideOffset('simulation', CATEGORY.dx), p.simulation.value, p.simulation.stopped)}
          {p.population_balance.value !== null && mark(p.id, 'population_balance', c + sideOffset('population_balance', CATEGORY.dx), p.population_balance.value)}
          {p.second_case.value !== null && mark(p.id, 'second_case', c + sideOffset('second_case', CATEGORY.dx), p.second_case.value, p.second_case.stopped)}
          {p.third_case.value !== null && mark(p.id, 'third_case', c + sideOffset('third_case', CATEGORY.dx), p.third_case.value, p.third_case.stopped, p.third_case.imposed, p.third_case.heldBack)}
          {p.paper !== null && mark(p.id, 'paper', c + sideOffset('paper', CATEGORY.dx), p.paper.value)}
        </g>
      ))}
    </g>
  );
}

/** The one series the shell is given for a comparison chart: the measurement at the feed classes. With one series the shell draws no key of its own, and its summary and table describe what they hold; every other side is drawn by ComparisonOverlay. */
export function comparisonShellSeries(series: QuantitySeries): ChartSeries[] {
  return [{ id: 'measurement', label: SIDE_NAME.measurement, values: series.points.map((p) => p.measurement.value), mode: 'points', size: SHELL_MARKER_PX, color: COLORS.measurement }];
}

function ComparisonChart({ series }: { series: QuantitySeries }) {
  const lang = useShellLang();
  const num = useNum();
  // the index under the pointer or the keyboard crosshair, as the shell's chart reports it: it drives the view's readout slot and nothing else
  const [cursor, setCursor] = useState<number | null>(null);
  // a side with no value has no mark and no key entry; the sides that state none are said in words on a line of their own under the axis title
  const axisNote = noValueNote(series, num);
  // the chart is built once per series and language: a move of the cursor re-renders the slot, never the shell's chart (handed new props for nothing, it would be redrawn under the pointer)
  const chart = useMemo(() => {
    const pts = series.points.map((p, i) => ({ ...p, c: i + 1 }));
    const xs = pts.map((p) => p.c);
    const xRange: [number, number] = [0.45, 3.55];
    const all = pts.flatMap((p) => [p.measurement.hi, p.simulation.hi, p.simulation.value, p.population_balance.hi, p.population_balance.value, p.second_case.hi, p.second_case.value, p.third_case.hi, p.third_case.value, p.paper?.value ?? null]).filter((v): v is number => v !== null);
    const yMax = Math.max(...all) * 1.12;
    const ticks = pts.map((p) => ({ value: p.c, label: { en: `${feedClassText(p.feedClass, num)} mm`, es: `${feedClassText(p.feedClass, num)} mm` } as BiText }));
    return (
      <div className="cdem-axis-chart">
        <ChartCallouts callouts={[]} points={[]} frame={{ x: xRange, y: [0, yMax] }} overlay={(at, _plot, _view, inView) => <ComparisonOverlay series={series} at={at} inView={inView} />}>
          <UPlotChart
            title={{ en: `${series.name.en} by feed class`, es: `${series.name.es} por clase de alimentación` }}
            height="fill"
            x={{ values: xs, label: { en: 'Feed class', es: 'Clase de alimentación' }, ticks, range: xRange }}
            y={{ label: series.name, unit: series.unit, range: [0, yMax], format: { digits: 3 } }}
            series={comparisonShellSeries(series)}
            hint={READ_HINT}
            readout={(i) => comparisonReadout(series, i, num, lang)}
            onCursor={setCursor}
            zoomOff={ZOOM_OFF_COMPARISON}
          />
        </ChartCallouts>
      </div>
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [series, lang]);
  return (
    <>
      {chart}
      <ReaderLayerView id={series.quantity} layer={comparisonReader(series, num, lang)} />
      <CursorSlot id={series.quantity} index={cursorSlotIndex(cursor, series.points.length)} text={cursorSlotRead(cursor, series.points.length, (i) => comparisonSlot(series, i, num, lang))} hint={pick(SLOT_HINT.comparison, lang)} />
      <SeriesKey entries={comparisonKey(series)} />
      {/* the slot is always there, of one height for the three charts, so the three plots have one height and one zero line whatever the note says */}
      <p className="cdem-axis-note" data-axis-note="" aria-hidden={axisNote ? undefined : 'true'}>
        {axisNote ? pick(axisNote, lang) : ''}
      </p>
    </>
  );
}

function ComparisonCard({ run, q, pointId }: { run: DemRun; q: ChartQuantity; pointId: string }) {
  const lang = useShellLang();
  const num = useNum();
  const stateKey = useWorkbenchState()?.stateKey;
  const series = comparisonSeries(run, q, num);
  const t = (en: string, es: string) => (lang === 'es' ? es : en);
  const noValues = series.points.flatMap((p) => (['simulation', 'population_balance'] as const).flatMap((side) => (p[side].value === null && p[side].reason ? [`${pick(SIDE_NAME[side], lang)}, ${feedClassText(p.feedClass, num)} mm: ${pick(p[side].reason as Text, lang)}`] : [])));
  const bandNote =
    q === 'p80'
      ? t(`Shaded: the band of the reduction ratio F80/P80 (${num(series.points[0].band * 100, { digits: 2 })} percent) written as a band on P80. Bars: the population balance’s P80 with ${SPREAD_NAME.en} (its classification parameters), a sensitivity band and not a confidence interval.`, `Sombreado: la banda de la razón de reducción F80/P80 (${num(series.points[0].band * 100, { digits: 2 })} por ciento) escrita como banda de P80. Barras: el P80 del balance poblacional con ${SPREAD_NAME.es} (sus parámetros de clasificación), una banda de sensibilidad y no un intervalo de confianza.`)
      : t(`Shaded: the measurement plus or minus the ${num(series.points[0].band * 100, { digits: 2 })} percent band. Bars: one standard error of the particle simulation over its steady window. The sides of a feed class are drawn a little apart so none hides another.`, `Sombreado: la medición más o menos la banda de ${num(series.points[0].band * 100, { digits: 2 })} por ciento. Barras: un error estándar de la simulación de partículas sobre su ventana estacionaria. Los lados de una clase de alimentación se dibujan algo separados para que ninguno oculte a otro.`);
  const calibNote = pick(calibrationNote(run, q, num), lang);
  const thirdNote = pick(thirdCaseNote(run, q), lang);
  const thirdName = pick(thirdCaseName(true), lang);
  const stoppedNote = stoppedSimulationNote(run, q);
  const paperNote = series.points.some((p) => p.paper !== null) ? t('Diamond: the paper’s own simulation, as context only; no verdict rests on it.', 'Rombo: la simulación propia del artículo, solo como contexto; ningún veredicto se apoya en ella.') : null;
  return (
    <PlotCard title={{ en: `${series.name.en} (${series.unit.en}) against the feed`, es: `${series.name.es} (${series.unit.es}) contra la alimentación` }} lane="replay" provenance="published" dataKey={stateKey}>
      <div data-comparison={q} className="cdem-comparison">
        <div className="cdem-comparison-chart">
          <ComparisonChart series={series} />
        </div>
        <ul className="cdem-sentences" data-sentences={q}>
          {run.points.map((p, i) => (
            <li key={p.id} data-point={p.id} aria-current={p.id === pointId ? 'true' : undefined}>
              {pick(nearerSentence(run, i, q, num), lang)}
            </li>
          ))}
        </ul>
        <ul className="cdem-sentences" data-calibration-sentences={q}>
          {run.points.map((p, i) => (
            <li key={p.id} data-point={p.id} data-second-case={pick(secondCaseName(run, true, num), lang)} aria-current={p.id === pointId ? 'true' : undefined}>
              {pick(secondCaseSentence(run, i, q, num), lang)}
            </li>
          ))}
        </ul>
        <ul className="cdem-sentences" data-third-case-sentences={q}>
          {run.points.map((p, i) => (
            <li key={p.id} data-point={p.id} data-third-case={thirdName} data-verdict={q === 'throughput' ? p.verdicts.third_case_vs_measured.throughput.verdict : undefined} aria-current={p.id === pointId ? 'true' : undefined}>
              {pick(thirdCaseSentence(run, i, q, num), lang)}
            </li>
          ))}
        </ul>
        <p className="caos-plot-note">{bandNote}</p>
        <p className="caos-plot-note" data-calibration-note="" data-second-case={pick(secondCaseName(run, true, num), lang)}>
          {calibNote}
        </p>
        <p className="caos-plot-note" data-third-case-note="" data-third-case={thirdName}>
          {thirdNote}
        </p>
        {stoppedNote && (
          <p className="caos-plot-note" data-stopped-simulation-note="">
            {pick(stoppedNote, lang)}
          </p>
        )}
        {paperNote && (
          <p className="caos-plot-note" data-paper-note="">
            {paperNote}
          </p>
        )}
        {/* the shell keeps the reason of a chart whose zoom is off in an attribute only (Z2 of the fourth reading): the view prints it */}
        <p className="caos-plot-note" data-zoom-note={q}>
          {pick(ZOOM_OFF_COMPARISON, lang)}
        </p>
        {noValues.length > 0 && (
          <p className="caos-plot-note" data-no-value-reasons="">
            {t('No value (the line under the chart): ', 'Sin valor (la línea bajo el gráfico): ')}
            {noValues.join('; ')}.
          </p>
        )}
      </div>
    </PlotCard>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The product size distribution and the verdict table of the chosen point.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The one series the shell is given for the distribution: the measured sieves, on the chart's x values (the sorted union of the document's grid and the measured sieves), a value where a measured sieve stands and none elsewhere. Every curve is drawn by DistributionOverlay. */
export function distributionSeries(run: DemRun, point: DemPoint, num: Num): ChartSeries[] {
  const d = distributionChart(run, point, num);
  return [{ id: 'measured', label: { en: 'Measured sieves', es: 'Tamices medidos' }, values: d.measured, mode: 'points', size: SHELL_MARKER_PX, color: COLORS.measurement }];
}

/** The width one character of a setting mark's label takes at its 11 px size, and the half size kept clear around a measured square [px]: generous, so a label is placed with room. */
const SETTING_LABEL_CHAR_PX = 6.4;
const SETTING_MARK_CLEAR_PX = 7;

/**
 * What the distribution draws over its chart, in the plot's own scales on the log x axis: every curve as a path (a missing value ends a piece, a
 * piece is cut where it leaves the rendered range, so nothing is drawn outside the plot box, zoomed or not), the measured sieves as squares over
 * the shell's marker, the two setting marks as vertical dashed lines and their labels inside the plot: the closed side's to the left of its line and
 * the open side's to the right when there is room, else on the other side of the line, else as its number alone (m11, settingLabelPlacement), at
 * the lowest height where the label covers no curve, no measured sieve and no other label. A point outside the rendered view (`inView`, the
 * context's own test, or the x range of `view` when none is given) is not drawn.
 */
export function DistributionOverlay({ chart, at, plot, view, labels, inView }: { chart: DistributionChart; at: At; plot: PlotBox; view: ChartFrame; labels: { closed: string; open: string }; inView?: (p: { x: number; y: number }) => boolean }) {
  const xIn = (mm: number) => mm >= view.x[0] && mm <= view.x[1];
  const pointIn = (p: { x: number; y: number }) => xIn(p.x) && (inView ? inView(p) : true);
  // every curve in the pixels of the layer, once: the paths are drawn from them and the labels of the setting marks are placed clear of them
  const drawn = chart.curves.map((c) => ({ c, runs: curveRuns(chart.x, c.values, view.x, view.xLog === true).map((r) => r.map((p) => at(p))) }));
  const squares = chart.x.flatMap((x, i) => {
    const v = chart.measured[i];
    return v === null || !pointIn({ x, y: v }) ? [] : [{ ...at({ x, y: v }), r: SETTING_MARK_CLEAR_PX }];
  });
  // a label's number alone: the text after the last space ("closed 7.5" is "7.5")
  const shortOf = (text: string) => text.slice(text.lastIndexOf(' ') + 1);
  const specs = (['closed', 'open'] as const).flatMap((w) => {
    const mm = w === 'closed' ? chart.css_mm : chart.oss_mm;
    if (!xIn(mm)) return [];
    return [{ id: w, x: at({ x: mm, y: view.y[0] }).x, width: labels[w].length * SETTING_LABEL_CHAR_PX, shortWidth: shortOf(labels[w]).length * SETTING_LABEL_CHAR_PX, side: w === 'closed' ? ('left' as const) : ('right' as const) }];
  });
  const placement = settingLabelPlacement(specs, drawn.flatMap((d) => d.runs), squares, plot);
  return (
    <g data-distribution-overlay="">
      {drawn.map(({ c, runs }) => {
        if (runs.length === 0) return null;
        const d = runs.map((r) => `M${r.map((q) => `${q.x} ${q.y}`).join('L')}`).join('');
        return <path key={c.id} data-curve={c.id} d={d} fill="none" stroke={`var(${c.color})`} strokeWidth={c.width} strokeDasharray={c.dash?.join(' ')} strokeLinejoin="round" />;
      })}
      {chart.x.map((x, i) => {
        const v = chart.measured[i];
        if (v === null || !pointIn({ x, y: v })) return null;
        const m = markOf('measurement');
        return (
          <g key={`m${x}`} data-mark={String(x)} data-side="measured" data-shape={m.shape} transform={`translate(${at({ x, y: v }).x} ${at({ x, y: v }).y})`}>
            <MarkGlyph entry={{ id: 'measured', label: { en: '', es: '' }, ...m }} />
          </g>
        );
      })}
      {(['closed', 'open'] as const).map((w) => {
        const mm = w === 'closed' ? chart.css_mm : chart.oss_mm;
        if (!xIn(mm)) return null;
        const a = at({ x: mm, y: view.y[1] });
        const b = at({ x: mm, y: view.y[0] });
        const p = placement[w];
        return (
          <g key={w}>
            <line data-setting-mark={w} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="var(--color-fg-subtle)" strokeWidth={1.2} strokeDasharray="6 4" />
            <text data-setting-label={w} data-label-side={p.side} data-label-short={String(p.short)} data-label-covers={p.covers} x={p.side === 'left' ? a.x - 4 : a.x + 4} y={p.baseline} textAnchor={p.side === 'left' ? 'end' : 'start'} fontSize={11} fill="var(--color-fg-subtle)" style={{ fontFamily: 'var(--font-sans)' }}>
              {p.short ? shortOf(labels[w]) : labels[w]}
            </text>
          </g>
        );
      })}
    </g>
  );
}

function DistributionCard({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const stateKey = useWorkbenchState()?.stateKey;
  const feed = feedClassText(point.feed_class, num);
  const d = distributionChart(run, point, num);
  const stopped = !isComplete(point.simulation);
  const secondCaseStopped = !isComplete(point.second_case);
  const thirdCaseStopped = !isComplete(point.third_case);
  // the index under the pointer or the keyboard crosshair, as the shell's chart reports it: it drives the view's readout slot and nothing else
  // (kept with the point it was read on: another point's chart has other sizes, so an index of the old one reads nothing)
  const [read, setRead] = useState<{ point: string; index: number | null }>({ point: point.id, index: null });
  const cursor = read.point === point.id ? read.index : null;
  const setCursor = (index: number | null) => setRead({ point: point.id, index });
  const labels = { closed: lang === 'es' ? `cerrada ${num(d.css_mm, { digits: 3 })}` : `closed ${num(d.css_mm, { digits: 3 })}`, open: lang === 'es' ? `abierta ${num(d.oss_mm, { digits: 3 })}` : `open ${num(d.oss_mm, { digits: 3 })}` };
  const calib = secondCaseName(run, false, num);
  const third = thirdCaseName(false);
  const note: BiText = {
    en: `Cumulative passing against size, ${feed} mm feed; the vertical dashed lines are the closed and the open side setting in mm. ${stopped ? `The particle run did not complete: its curve is the product of the mass passed before the stop. ` : ''}The particle simulation states no passing below its smallest sphere (${num(run.settings.minimum_sphere_mm, { digits: 2 })} mm), so its curve starts there. Squares: the measured sieves. Solid line: the particle simulation (dotted, in grey, where its run did not complete). Long dashes: the population balance. Short dashes: the two ends of its spread, with ${SPREAD_NAME.en} (its classification parameters). Dash-dot: ${calib.en}.${secondCaseStopped ? ' The calibration run did not complete: its curve is the product of the mass passed before the stop.' : ''} Dash-dot-dot: ${third.en}.${thirdCaseStopped ? ' Its run did not complete: its curve is the product of the mass passed before the stop.' : ''}`,
    es: `Pasante acumulado contra tamaño, alimentación de ${feed} mm; las líneas verticales segmentadas son la abertura cerrada y la abierta en mm. ${stopped ? 'La corrida de partículas no se completó: su curva es el producto de la masa pasada antes de la detención. ' : ''}La simulación de partículas no entrega pasante bajo su esfera más pequeña (${num(run.settings.minimum_sphere_mm, { digits: 2 })} mm), así que su curva parte ahí. Cuadrados: los tamices medidos. Línea continua: la simulación de partículas (punteada, en gris, donde su corrida no se completó). Rayas largas: el balance poblacional. Rayas cortas: los dos extremos de su dispersión, con ${SPREAD_NAME.es} (sus parámetros de clasificación). Raya y punto: ${calib.es}.${secondCaseStopped ? ' La corrida de la calibración no se completó: su curva es el producto de la masa pasada antes de la detención.' : ''} Raya y dos puntos: ${third.es}.${thirdCaseStopped ? ' Su corrida no se completó: su curva es el producto de la masa pasada antes de la detención.' : ''}`,
  };
  // the shell keeps the reason of a chart whose zoom is off in an attribute only (Z2 of the fourth reading): the card's note ends with it
  note.en = `${note.en} ${ZOOM_OFF_DISTRIBUTION.en}`;
  note.es = `${note.es} ${ZOOM_OFF_DISTRIBUTION.es}`;
  // the chart is built once per point and language: a move of the cursor re-renders the slot, never the shell's chart
  const chart = useMemo(() => {
    const list = distributionSeries(run, point, num);
    return (
      <div className="cdem-distribution-chart">
        <ChartCallouts callouts={[]} points={[]} frame={{ x: [0.8, 80], y: [0, 105], xLog: true }} overlay={(at, plot, view, inView) => <DistributionOverlay chart={d} at={at} plot={plot} view={view} labels={labels} inView={inView} />}>
          <UPlotChart
            title={{ en: 'Cumulative passing against size', es: 'Pasante acumulado contra tamaño' }}
            height="fill"
            x={{ values: d.x, label: { en: 'Size', es: 'Tamaño' }, unit: { en: 'mm', es: 'mm' }, log: true, range: [0.8, 80] }}
            y={{ label: { en: 'Cumulative passing', es: 'Pasante acumulado' }, unit: { en: '%', es: '%' }, range: [0, 105], format: { digits: 3 } }}
            series={list}
            hint={READ_HINT}
            readout={(i) => distributionReadout(run, point, i, num, lang)}
            onCursor={setCursor}
            zoomOff={ZOOM_OFF_DISTRIBUTION}
          />
        </ChartCallouts>
      </div>
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [run, point, lang]);
  return (
    <PlotCard title={{ en: `Product size distribution, ${feed} mm feed`, es: `Distribución de tamaños del producto, alimentación de ${feed} mm` }} lane="replay" provenance="published" dataKey={stateKey} note={note}>
      <div className="cdem-distribution" data-distribution={point.id}>
        {chart}
        <ReaderLayerView id="distribution" layer={distributionReader(run, point, num, lang)} />
        <CursorSlot id="distribution" index={cursorSlotIndex(cursor, d.x.length)} text={cursorSlotRead(cursor, d.x.length, (i) => distributionSlot(run, point, i, num, lang))} hint={pick(SLOT_HINT.distribution, lang)} />
        <SeriesKey entries={distributionKey(run, point, num)} />
      </div>
    </PlotCard>
  );
}

/** The verdict table of a point: the summary of the document's counts is a paragraph outside the table, the verdict follows the quantity, the basis is a line under the verdict, and on a phone each quantity is a block. */
export function VerdictTable({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const rows = verdictRows(point);
  const fmt = (q: (typeof QUANTITIES)[number], v: number | null) => (v === null ? t('no value', 'sin valor') : `${num(v, { decimals: QUANTITY_DECIMALS[q] })}${q === 'reduction_ratio' ? '' : ` ${pick(QUANTITY_UNIT[q], lang)}`}`);
  const feed = feedClassText(point.feed_class, num);
  const head = [t('Comparison', 'Comparación'), t('Quantity', 'Cantidad'), t('Verdict', 'Veredicto'), t('First', 'Primero'), t('Second', 'Segundo'), t('Relative error', 'Error relativo'), t('Band', 'Banda'), t('Resolved', 'Resuelto')];
  return (
    <div data-verdict-table={point.id} className="cdem-vt">
      <p className="cdem-vt-summary" data-verdict-summary="">
        {t(`Verdicts of the ${feed} mm point. `, `Veredictos del punto de ${feed} mm. `)}
        {pick(verdictSummary(run), lang)}
      </p>
      <div className="cdem-tablewrap">
        <table className="caos-table" data-state="ready">
          <thead>
            <tr>
              {head.map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={`${r.pair}-${r.quantity}`} data-pair={r.pair} data-quantity={r.quantity} data-verdict={r.state}>
                {i % QUANTITIES.length === 0 && (
                  <th scope="rowgroup" rowSpan={QUANTITIES.length} className="cdem-vt-pair">
                    {pick(pairTitle(r.pair), lang)}
                  </th>
                )}
                <td data-label={head[1]} className="cdem-vt-qty">{pick(QUANTITY_NAME[r.quantity], lang)}</td>
                <td data-label={head[2]} className="cdem-vt-verdict">
                  <span aria-hidden="true">{VERDICT_MARK[r.state]} </span>
                  {pick(verdictWord(r.state), lang)}
                  {r.basis && <div className="cdem-basis">{pick(r.basis, lang)}</div>}
                </td>
                <td data-label={head[3]}>{fmt(r.quantity, r.first)}</td>
                <td data-label={head[4]}>{fmt(r.quantity, r.second)}</td>
                <td data-label={head[5]}>{r.relativeError === null ? t('none', 'ninguno') : `${signedPct(r.relativeError, (v) => num(v, { decimals: 1 }))} %`}</td>
                <td data-label={head[6]}>{`±${num(r.band * 100, { digits: 2 })} %`}</td>
                <td data-label={head[7]}>{r.resolved === null ? t('not applicable', 'no aplica') : r.resolved ? t('yes', 'sí') : t('no', 'no')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/** The calibration's verdicts at a point: a group of its own under the full calibration name, with its own summary and a held-out word on every row, never counted with the product's case. */
export function SecondCaseTable({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const rows = secondCaseRows(point);
  const full = pick(secondCaseName(run, false, num), lang);
  const short = pick(secondCaseName(run, true, num), lang);
  const fmt = (q: (typeof QUANTITIES)[number], v: number | null) => (v === null ? t('no value', 'sin valor') : `${num(v, { decimals: QUANTITY_DECIMALS[q] })}${q === 'reduction_ratio' ? '' : ` ${pick(QUANTITY_UNIT[q], lang)}`}`);
  const head = [t('Comparison', 'Comparación'), t('Quantity', 'Cantidad'), t('Verdict', 'Veredicto'), t('First', 'Primero'), t('Second', 'Segundo'), t('Relative error', 'Error relativo'), t('Band', 'Banda'), t('Resolved', 'Resuelto'), t('Held out', 'Reservado')];
  return (
    <div data-second-case-table={point.id} data-second-case={full} className="cdem-vt">
      <h3 className="cdem-vt-heading" data-second-case={full}>
        {full}
      </h3>
      <p className="cdem-vt-summary" data-second-case-summary="" data-second-case={full}>
        {pick(secondCaseSummary(run, num), lang)}
      </p>
      <div className="cdem-tablewrap">
        <table className="caos-table" data-state="ready" aria-label={full}>
          <thead>
            <tr>
              {head.map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.quantity} data-pair={r.pair} data-quantity={r.quantity} data-verdict={r.state} data-held-out={String(r.heldOut)}>
                {i === 0 && (
                  <th scope="rowgroup" rowSpan={rows.length} className="cdem-vt-pair" data-second-case={short}>
                    {short}
                  </th>
                )}
                <td data-label={head[1]} className="cdem-vt-qty">{pick(QUANTITY_NAME[r.quantity], lang)}</td>
                <td data-label={head[2]} className="cdem-vt-verdict">
                  <span aria-hidden="true">{VERDICT_MARK[r.state]} </span>
                  {pick(verdictWord(r.state), lang)}
                  {r.basis && <div className="cdem-basis">{pick(r.basis, lang)}</div>}
                </td>
                <td data-label={head[3]}>{fmt(r.quantity, r.first)}</td>
                <td data-label={head[4]}>{fmt(r.quantity, r.second)}</td>
                <td data-label={head[5]}>{r.relativeError === null ? t('none', 'ninguno') : `${signedPct(r.relativeError, (v) => num(v, { decimals: 1 }))} %`}</td>
                <td data-label={head[6]}>{`±${num(r.band * 100, { digits: 2 })} %`}</td>
                <td data-label={head[7]}>{r.resolved === null ? t('not applicable', 'no aplica') : r.resolved ? t('yes', 'sí') : t('no', 'no')}</td>
                <td data-label={head[8]} className="cdem-held-out">{pick(heldOutWord(r.heldOut), lang)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/** The third case's verdicts at a point: a group of its own under the calibration's full name, with its own counts (imposed among them) and a held-out word on every row, never counted with the product's case or the other calibration. */
export function ThirdCaseTable({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const rows = thirdCaseRows(point, num);
  const full = pick(thirdCaseName(false), lang);
  const short = pick(thirdCaseName(true), lang);
  const fmt = (q: (typeof QUANTITIES)[number], v: number | null) => (v === null ? t('no value', 'sin valor') : `${num(v, { decimals: QUANTITY_DECIMALS[q] })}${q === 'reduction_ratio' ? '' : ` ${pick(QUANTITY_UNIT[q], lang)}`}`);
  const head = [t('Comparison', 'Comparación'), t('Quantity', 'Cantidad'), t('Verdict', 'Veredicto'), t('First', 'Primero'), t('Second', 'Segundo'), t('Relative error', 'Error relativo'), t('Band', 'Banda'), t('Resolved', 'Resuelto'), t('Held out', 'Reservado')];
  return (
    <div data-third-case-table={point.id} data-third-case={full} className="cdem-vt">
      <h3 className="cdem-vt-heading" data-third-case={full}>
        {full}
      </h3>
      <p className="cdem-vt-summary" data-third-case-summary="" data-third-case={full}>
        {pick(thirdCaseSummary(run), lang)}
      </p>
      <div className="cdem-tablewrap">
        <table className="caos-table" data-state="ready" aria-label={full}>
          <thead>
            <tr>
              {head.map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.quantity} data-pair={r.pair} data-quantity={r.quantity} data-verdict={r.state} data-held-out={String(r.heldOut)}>
                {i === 0 && (
                  <th scope="rowgroup" rowSpan={rows.length} className="cdem-vt-pair" data-third-case={short}>
                    {short}
                  </th>
                )}
                <td data-label={head[1]} className="cdem-vt-qty">{pick(QUANTITY_NAME[r.quantity], lang)}</td>
                <td data-label={head[2]} className="cdem-vt-verdict">
                  <span aria-hidden="true">{VERDICT_MARK[r.state]} </span>
                  {pick(verdictWord(r.state), lang)}
                  {r.basis && <div className="cdem-basis">{pick(r.basis, lang)}</div>}
                </td>
                <td data-label={head[3]}>{fmt(r.quantity, r.first)}</td>
                <td data-label={head[4]}>{fmt(r.quantity, r.second)}</td>
                <td data-label={head[5]}>{r.relativeError === null ? t('none', 'ninguno') : `${signedPct(r.relativeError, (v) => num(v, { decimals: 1 }))} %`}</td>
                <td data-label={head[6]}>{r.state === 'imposed' ? t('none: imposed', 'ninguna: impuesto') : r.state === 'held-back' ? t('none: held back', 'ninguna: retenido') : `±${num(r.band * 100, { digits: 2 })} %`}</td>
                <td data-label={head[7]}>{r.resolved === null ? t('not applicable', 'no aplica') : r.resolved ? t('yes', 'sí') : t('no', 'no')}</td>
                <td data-label={head[8]} className="cdem-held-out">{pick(thirdHeldOutWord(r), lang)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/** What this comparison cannot settle: one item per limit of the document, its sentence in the reader's language and its source as the document wrote it. */
export function LimitsList({ run }: { run: DemRun }) {
  const lang = useShellLang();
  const t = useT();
  const rolling = rollingNote(run);
  return (
    <section className="cdem-limits" data-limits="">
      <h3 className="cdem-vt-heading">{t('What this comparison cannot settle', 'Lo que esta comparación no puede zanjar')}</h3>
      <ul className="cdem-limit-list">
        {limitRows(run).map((r) => (
          <li key={r.code} data-limit={r.code}>
            <span>{pick(r.sentence, lang)}</span>{' '}
            <span className="cdem-limit-source">
              {t('Source: ', 'Fuente: ')}
              <Q>{r.source}</Q>
            </span>
          </li>
        ))}
      </ul>
      {rolling ? <p data-limit-note="rolling">{pick(rolling, lang)}</p> : null}
    </section>
  );
}

function VerdictCard({ run, point }: { run: DemRun; point: DemPoint }) {
  const num = useNum();
  const stateKey = useWorkbenchState()?.stateKey;
  const feed = feedClassText(point.feed_class, num);
  return (
    <PlotCard title={{ en: `Verdicts, ${feed} mm feed`, es: `Veredictos, alimentación de ${feed} mm` }} lane="replay" provenance="published" dataKey={stateKey} note={hasPaperSimulation(run) ? VERDICT_SCOPE : undefined}>
      <VerdictTable run={run} point={point} />
      <SecondCaseTable run={run} point={point} />
      <ThirdCaseTable run={run} point={point} />
      <LimitsList run={run} />
    </PlotCard>
  );
}

/** One cell of the model table: the value in the reader's words (the package's setting name as code), then the document's own English words that go with it, quoted. */
function ModelValue({ cell, lang }: { cell: ModelCell; lang: 'en' | 'es' }) {
  return (
    <>
      {cell.code ? <code>{cell.text[lang]}</code> : cell.text[lang]}
      {cell.quoted.map((q) => (
        <div key={q} className="cdem-basis">
          <Q>{q}</Q>
        </div>
      ))}
    </>
  );
}

/** The model of each case, side by side from the document, and what the two breakage rules did in each of the chosen point's two runs. */
export function ModelCard({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const stateKey = useWorkbenchState()?.stateKey;
  const short = pick(secondCaseName(run, true, num), lang);
  const third = pick(thirdCaseName(true), lang);
  const feed = feedClassText(point.feed_class, num);
  const head = [t('Setting', 'Ajuste'), t('Product’s case', 'Caso del producto'), short, third];
  const rules = ruleRows(point);
  const stops = ruleStops(point);
  const withStop = (name: string, stop: { stroke: number } | null) => (stop ? `${name}, ${pick(stopClause(stop), lang)}` : name);
  const rhead = [t('Rule', 'Regla'), withStop(t('Product’s case', 'Caso del producto'), stops.product), withStop(short, stops.calibration), withStop(third, stops.third)];
  const count = (v: number, unit: string) => (unit ? `${num(v, { digits: 3 })} ${unit}` : num(v, { decimals: 0 }));
  return (
    <PlotCard title={{ en: 'The model of each case', es: 'El modelo de cada caso' }} lane="replay" provenance="published" dataKey={stateKey}>
      <div className="cdem-vt cdem-model" data-model-card="">
        <div className="cdem-tablewrap">
          <table className="caos-table" data-state="ready" data-model-table="">
            <thead>
              <tr>
                {head.map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {modelRows(run, num).map((r) => (
                <tr key={r.id} data-model-row={r.id} data-differs={String(r.differs)} data-third-differs={String(r.thirdDiffers)}>
                  <th scope="row" className="cdem-model-name">{pick(r.name, lang)}</th>
                  <td data-label={head[1]}>
                    <ModelValue cell={r.product} lang={lang} />
                  </td>
                  <td data-label={head[2]} data-second-case={short}>
                    <ModelValue cell={r.calibration} lang={lang} />
                    {r.differs && <span className="cdem-differs">{t('differs', 'difiere')}</span>}
                  </td>
                  <td data-label={head[3]} data-third-case={third}>
                    <ModelValue cell={r.third} lang={lang} />
                    {r.thirdDiffers && <span className="cdem-differs">{t('differs', 'difiere')}</span>}
                  </td>
                </tr>
              ))}
              <tr data-observation-row="" data-observation-sieve={run.second_case.observation.sieve_mm} data-observation-source={run.second_case.observation.source}>
                <th scope="row" className="cdem-model-name">{t('What the calibration read from the measured product', 'Lo que leyó la calibración del producto medido')}</th>
                <td data-label={head[1]}>
                  {t('nothing', 'nada')}
                  <div className="cdem-basis">{t('the product’s case reads no observation of the jaw', 'el caso del producto no lee ninguna observación de la mandíbula')}</div>
                </td>
                <td data-label={head[2]} data-second-case={short}>
                  {pick(calibrationObservation(run, num).text, lang)}
                  {/* the source wraps under the value, like the sources of the other rows: a long source on one line widened the card */}
                  <div className="cdem-basis">
                    <Q>{run.second_case.observation.source}</Q>
                  </div>
                </td>
                <td data-label={head[3]} data-third-case={third}>
                  {t('nothing', 'nada')}
                  <div className="cdem-basis">{t('it reads the measured throughput of each feed class as the rate of its feed', 'lee la capacidad medida de cada clase de alimentación como la tasa de su alimentación')}</div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <h3 className="cdem-vt-heading">{t(`What the two breakage rules did at the ${feed} mm point`, `Lo que hicieron las dos reglas de quiebre en el punto de ${feed} mm`)}</h3>
        <div className="cdem-tablewrap">
          <table className="caos-table" data-state="ready" data-rules-table={point.id} data-second-case={short}>
            <thead>
              <tr>
                {rhead.map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rules.map((r) => (
                <tr key={r.id} data-rule={r.id}>
                  <th scope="row" className="cdem-model-name">{pick(r.name, lang)}</th>
                  <td data-label={rhead[1]}>{count(r.product, r.unit.en)}</td>
                  <td data-label={rhead[2]}>{count(r.calibration, r.unit.en)}</td>
                  <td data-label={rhead[3]}>{count(r.third, r.unit.en)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </PlotCard>
  );
}

/** The sources of the measured values, the package and its seed, and what the bands are and when they were set; the document's own words are quoted in English, verbatim. */
export function Sources({ run, point }: { run: DemRun; point: DemPoint }) {
  const t = useT();
  const lang = useShellLang();
  const num = useNum();
  const stateKey = useWorkbenchState()?.stateKey;
  const m = point.measured;
  const ps = paperSimulation(point);
  const row = (term: string, def: ReactNode) => (
    <div className="cdem-source">
      <dt>{term}</dt>
      <dd>{def}</dd>
    </div>
  );
  const diff = (f: number) => `${num(Math.abs(f) * 100, { digits: 3 })} ${t('percent', 'por ciento')} ${f < 0 ? t('below', 'por debajo del') : f > 0 ? t('above', 'por encima del') : t('at', 'igual al')} ${t('the measured value', 'valor medido')}`;
  const paperPart = (label: string, unit: string, v: { value: number; source: string; relativeToMeasured: number | null } | null) =>
    v && v.relativeToMeasured !== null ? (
      <span key={label}>
        {label} {num(v.value, { digits: 3 })} {unit} (<Q>{v.source}</Q>), {diff(v.relativeToMeasured)}.{' '}
      </span>
    ) : null;
  return (
    <PlotCard title={{ en: 'Sources, package, seed and bands', es: 'Fuentes, paquete, semilla y bandas' }} lane="replay" provenance="published" dataKey={stateKey} note={{ en: 'The quoted texts are the document’s own words, in English, verbatim.', es: 'Los textos entre comillas son las palabras del propio documento, en inglés y sin cambios.' }}>
      <dl className="cdem-sources" data-sources="">
        {row(
          t('Measured throughput', 'Capacidad medida'),
          <>
            {num(m.throughput_kg_h.value, { digits: 4 })} kg/h ({t('digitisation noise', 'ruido de digitalización')} {num(m.throughput_kg_h.digitisation_noise, { digits: 2 })} kg/h): <Q>{m.throughput_kg_h.source}</Q>
          </>,
        )}
        {row(
          t('Measured net power', 'Potencia neta medida'),
          <>
            {num(m.net_power_kw.value, { digits: 3 })} kW: <Q>{m.net_power_kw.source}</Q>
          </>,
        )}
        {row(t('Measured product', 'Producto medido'), <Q>{m.product_source}</Q>)}
        <div className="cdem-source" data-calibration-observation="">
          <dt>{t('What the calibration read', 'Lo que leyó la calibración')}</dt>
          <dd>
            {pick(calibrationObservation(run, num).text, lang)}: <Q>{run.second_case.observation.source}</Q>
          </dd>
        </div>
        {row(
          t('Paper', 'Artículo'),
          <>
            <Q>{run.source.paper}</Q>; DOI {run.source.doi}; <Q>{run.source.license}</Q>
          </>,
        )}
        {row(t('Digitisation', 'Digitalización'), <Q>{run.source.digitised}</Q>)}
        {row(
          t('Machine', 'Máquina'),
          <>
            <Q>{run.machine.name}</Q>: <Q>{run.machine.source}</Q>
          </>,
        )}
        {ps &&
          row(
            t('The paper’s own simulation', 'La simulación propia del artículo'),
            <>
              {paperPart(t('net power', 'potencia neta'), 'kW', ps.netPower)}
              {paperPart(t('throughput', 'capacidad'), 'kg/h', ps.throughput)}
            </>,
          )}
        {row(t('Particle simulation', 'Simulación de partículas'), <span translate="no">{`${run.package.name} ${run.package.version} (${run.package.backend}); ${t('seed', 'semilla')} ${run.seed}`}</span>)}
        {row(
          t('Ore', 'Mineral'),
          <>
            <Q>{run.ore.name}</Q>; <Q>{run.ore.derivation}</Q>
          </>,
        )}
        {row(t('Population balance', 'Balance poblacional'), <Q>{`${run.preset.capacity_model} ${run.preset.first_estimate_source} ${run.preset.ranges_source} ${run.preset.power}`}</Q>)}
        {row(
          t('Bands', 'Bandas'),
          <>
            {t('throughput', 'capacidad')} {num(run.bands.throughput_relative * 100, { digits: 2 })} %, {t('net power', 'potencia neta')} {num(run.bands.net_power_relative * 100, { digits: 2 })} %, {t('reduction ratio', 'razón de reducción')} {num(run.bands.reduction_ratio_relative * 100, { digits: 2 })} %: <Q>{run.bands.set}</Q>
          </>,
        )}
      </dl>
    </PlotCard>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The view.
// ---------------------------------------------------------------------------------------------------------------------------------

export interface DemBodyProps {
  run: DemRun;
  readiness: Readiness | null | undefined;
  /** A test's decoded frames of a point (by its id); without it the view fetches the chosen point's file when it is shown. */
  frames?: Loaded<DemFrames>;
  /** A test's loaded history-matching document; without it the section fetches the document when it is shown. */
  history?: Loaded<DemHistoryMatch>;
  /** A test's loaded size-law history-matching document; without it the section fetches it when the case index lists it. */
  sizeLaw?: Loaded<DemHistoryMatch>;
  /** The replicates over seeds, handed in by a test; the view loads them itself when the case index lists them. */
  seeds?: Loaded<DemSeedReplicates>;
  /** The runs in the chamber the paper draws, handed in by a test; the view loads them itself when the case index lists them. */
  drawn?: Loaded<DemDrawnChamber>;
  initialPoint?: string;
  initialCursor?: number | null;
  reducedMotion?: boolean;
  /** The build's version, against which the document's `engine_version` is compared (default: the version injected at build). */
  buildVersion?: string;
}

/** The loaded document: the stage with the operating point choice, the per-stroke series, the comparison, the distribution, the verdicts and the sources. */
export function DemBody({ run, readiness, frames, history, sizeLaw, seeds, drawn, initialPoint, initialCursor, reducedMotion, buildVersion }: DemBodyProps) {
  const { index } = useView();
  const lang = useShellLang();
  const [pointId, setPointId] = useState(initialPoint ?? run.points[0].id);
  const [speed, setSpeed] = useState<number>(DEFAULT_SPEED);
  // how much of the view is shown: 3 is all of it; a change of point sets 0 and the staged transition brings the stage, the series, then the rest
  const [step, setStep] = useState(3);
  const transition = useRef<AbortController | null>(null);
  const changed = useRef(false);
  const point = run.points.find((p) => p.id === pointId) ?? run.points[0];
  const replay = point.simulation.replay;
  const loaded = useArtifact<DemFrames>((signal) => (index && replay ? loadDemFrames(index, replay, signal) : new Promise<DemFrames>(() => undefined)), [index, replay?.file]);
  const shown: Loaded<DemFrames> = frames ?? loaded;
  const view = viewState(readiness ?? null, ['dem-run']);
  const [panelRef] = usePanelHeight();
  useEffect(() => {
    if (!changed.current) return;
    transition.current?.abort();
    const ctl = new AbortController();
    transition.current = ctl;
    void runStagedTransition(pointStages(setStep), { reducedMotion: reducedMotion ?? prefersReducedMotion(), signal: ctl.signal });
    return () => ctl.abort();
  }, [pointId, reducedMotion]);
  const choosePoint = (id: string) => {
    if (id === pointId) return;
    changed.current = true;
    setStep(0);
    setPointId(id);
  };
  const on = (n: number) => (step >= n ? 'true' : 'false');
  const opening = initialCursor !== undefined && point.id === (initialPoint ?? run.points[0].id) ? initialCursor : openingCursor(point);
  return (
    <div ref={panelRef} className="cdem-dem" data-state="ready" data-point={point.id} data-run-state={run.state} data-incomplete={run.incomplete.join(',')}>
      <LinkedViewProvider key={point.id} initial={{ cursor: opening }}>
        <Linked point={point}>
          {(cursor, scrub) => (
            <>
              <div className="cdem-dem-main cdem-reveal" data-on={on(1)}>
                <MainRow
                  run={run}
                  point={point}
                  frames={shown}
                  speed={speed}
                  onSpeed={setSpeed}
                  reducedMotion={reducedMotion}
                  cursor={cursor}
                  choice={<PointChoice run={run} pointId={point.id} onPick={choosePoint} />}
                />
              </div>
              <div className="cdem-dem-rest cdem-reveal" data-on={on(2)}>
                <AfterStage run={run} point={point} readiness={readiness !== undefined ? <NoteLine view={view} lang={lang} /> : null} stale={view.state === 'stale' ? null : staleBakeNote(run, buildVersion ?? __APP_VERSION__)} />
                <LabNote run={run} />
                {cursor !== null && <SeriesCard point={point} cursor={cursor} onPick={(stroke) => scrub(cursorOfStrokeIndex(point.simulation, point.simulation.series.stroke.indexOf(stroke)) ?? stroke)} />}
              </div>
            </>
          )}
        </Linked>
      </LinkedViewProvider>
      <div className="cdem-dem-rest cdem-reveal" data-on={on(3)}>
        <ViewsRow>
          {CHART_QUANTITIES.map((q) => (
            <ComparisonCard key={q} run={run} q={q} pointId={point.id} />
          ))}
        </ViewsRow>
        <DistributionCard run={run} point={point} />
        <VerdictCard run={run} point={point} />
        <EnergyCard run={run} point={point} />
        <ModelCard run={run} point={point} />
        <Sources run={run} point={point} />
        <HistoryMatch readiness={readiness} history={history} sizeLaw={sizeLaw} seeds={seeds} />
        <DrawnChamber readiness={readiness} drawn={drawn} />
      </div>
    </div>
  );
}

/** The row's reason without the path the loader prefixes it with, so the sentence reads once: "dem/jaw-lab.json is not available yet: the bake was not run." becomes "the bake was not run". */
export function bareReason(reason: Text, lang: 'en' | 'es'): string {
  // the reason follows a colon inside one sentence: its first letter is lower-case unless it begins an acronym or a name written in capitals
  return reason[lang].replace(/^\S+\s+(?:is not available yet|aún no está disponible):\s*/i, '').replace(/^(\p{Lu})(?=\p{Ll})/u, (c) => c.toLowerCase());
}

/** A document that is not in this build: the reader's reason, with nothing drawn. */
export function DemUnavailable({ reason }: { reason: Text }) {
  const lang = useShellLang();
  const t = useT();
  return (
    <div className="cdem-dem" data-state="unavailable-wrap">
      <p className="caos-pending" data-state="unavailable">
        {t('The particle simulation of the laboratory jaw crusher is not available yet: ', 'La simulación de partículas de la chancadora de mandíbula del laboratorio aún no está disponible: ')}
        {bareReason(reason, lang)}
      </p>
    </div>
  );
}

/** A document that could not be read: one sentence in the reader's language, with the cause quoted. */
export function DemUnreadable({ error }: { error: string }) {
  const t = useT();
  return (
    <p className="caos-pending" role="alert" data-state="unavailable">
      {t('The particle simulation of the laboratory jaw crusher could not be read from this build. Cause: ', 'No se pudo leer la simulación de partículas de la chancadora de mandíbula del laboratorio en esta versión. Causa: ')}
      <Q>{error.replace(/^Error:\s*/, '')}</Q>
    </p>
  );
}

/** The App's view: reads the document through the index and the readiness, and says why when it cannot. */
export function DemView() {
  const { index } = useView();
  const lang = useShellLang();
  const readiness = useReadiness();
  const doc = useArtifact<DemRun>((signal) => (index ? loadDemRun(index, signal) : new Promise<DemRun>(() => undefined)), [index]);
  if (doc.state === 'unavailable') return <DemUnavailable reason={doc.reason} />;
  if (doc.state === 'error') return <DemUnreadable error={doc.error} />;
  if (doc.state !== 'ready')
    return (
      <p className="caos-pending" data-state="loading">
        {lang === 'es' ? 'Cargando la simulación de partículas' : 'Loading the particle simulation'}
      </p>
    );
  return <DemBody run={doc.data} readiness={readiness} />;
}

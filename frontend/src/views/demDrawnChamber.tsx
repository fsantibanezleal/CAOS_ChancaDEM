// The section "The chamber the paper draws" of the view "Particle simulation" (catalog row dem-drawn-chamber; requirement DM-082): the two chambers in
// section on one scale with a rock of each feed where the drawn plates hold it, the throughput and the net power of every run that counts against the
// acceptance box, the means at each fitted friction, where the energy goes beside the least that two breakage laws ask for, and the table of every run.
// Every number is read from the document by a function of demDrawnChamberModel.ts.
import { PlotCard, useShellLang, useWorkbenchState, type BiText } from '@fasl-work/caos-app-shell';
import { UPlotChart } from '@fasl-work/caos-app-shell/chart';
import { useMemo } from 'react';
import { DEM_DRAWN_CHAMBER_PATH, loadDemDrawnChamber, useArtifact, type Loaded } from '../api/artifacts';
import type { DemDrawnChamber, Readiness, Text } from '../lib/contract.types';
import { NoteLine } from '../readiness/ReadinessNote';
import { viewState } from '../readiness/readiness';
import { ChartCallouts } from './callouts';
import { ENERGY_PARTS } from './demEnergyModel';
import {
  KINDS,
  SET_NAME,
  chamberSentence,
  drawnEnergy,
  drawnHeadline,
  drawnPlot,
  energyVerdict,
  feedsOf,
  fitRows,
  kindName,
  rulesSentence,
  runEnd,
  runModel,
  sectionPlot,
  type DcKind,
  type DcPlot,
  type DcQuantity,
} from './demDrawnChamberModel';
import { feedClassText } from './demModel';
import { useNum, useT, useView } from './shared';

const pick = (t: Text, lang: 'en' | 'es'): string => t[lang];
const DASH = '–';
const QUANTITY_NAME: Record<DcQuantity, Text> = {
  throughput: { en: 'Throughput ratio', es: 'Razón de capacidad' },
  net_power: { en: 'Net power ratio', es: 'Razón de potencia neta' },
};

// ---------------------------------------------------------------------------------------------------------------------------------
// The sections.
// ---------------------------------------------------------------------------------------------------------------------------------

/** One chamber in section: the fixed plate, the swing plate open and closed, and in the drawn one a rock of each feed where the open plates hold it. */
export function ChamberSection({ doc, which }: { doc: DemDrawnChamber; which: 'flat' | 'drawn' }) {
  const num = useNum();
  const t = useT();
  const s = sectionPlot(doc, which, num);
  const name = which === 'flat' ? t('Two flat plates, as this page’s cases assume', 'Dos placas planas, como suponen los casos de esta página') : t('The chamber the paper draws', 'La cámara que el artículo dibuja');
  return (
    <figure className="cdem-dc-section" data-dc-section={which}>
      <svg viewBox={`${s.box.x} ${s.box.y} ${s.box.w} ${s.box.h}`} role="img" aria-label={name}>
        {s.rocks.map((r) => (
          <g key={r.feed} data-dc-rock={r.feed}>
            <circle cx={r.x} cy={r.y} r={r.r} fill="var(--color-surface-2)" stroke="var(--color-fg-subtle)" strokeWidth={0.9} />
            {r.label !== null && (
              <text x={r.x} y={r.y} textAnchor="middle" dominantBaseline="central" fontSize={8} fill="var(--color-fg)">
                {r.label}
              </text>
            )}
          </g>
        ))}
        <path d={s.fixed} fill="none" stroke="var(--color-fg)" strokeWidth={2.2} />
        <path d={s.open} fill="none" stroke="var(--color-accent)" strokeWidth={2.2} />
        <path d={s.closed} fill="none" stroke="var(--color-accent-2)" strokeWidth={1.6} strokeDasharray="5 3" />
      </svg>
      <figcaption>{name}</figcaption>
    </figure>
  );
}

function SectionKey() {
  const t = useT();
  const line = (color: string, dash?: string) => (
    <svg className="cdem-key-glyph" width={18} height={14} viewBox="-9 -7 18 14" aria-hidden="true">
      <line x1={-9} x2={9} y1={0} y2={0} stroke={`var(${color})`} strokeWidth={2.2} strokeDasharray={dash} />
    </svg>
  );
  return (
    <ul className="cdem-key" data-dc-key="sections" aria-label={t('Lines of the sections', 'Líneas de los cortes')}>
      <li className="cdem-key-item">{line('--color-fg')}{t('Fixed plate', 'Placa fija')}</li>
      <li className="cdem-key-item">{line('--color-accent')}{t('Swing plate, open', 'Placa móvil, abierta')}</li>
      <li className="cdem-key-item">{line('--color-accent-2', '5 3')}{t('Swing plate, closed', 'Placa móvil, cerrada')}</li>
      <li className="cdem-key-item">{t('Circles: a rock of the mean size of each feed [mm] where the open plates first hold it', 'Círculos: una roca del tamaño medio de cada alimentación [mm] donde las placas abiertas la retienen')}</li>
    </ul>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The ratios.
// ---------------------------------------------------------------------------------------------------------------------------------

/** A shape and a color per kind of run, so a kind is told by either. */
function KindGlyph({ kind }: { kind: DcKind }) {
  const props = { fill: `var(${KINDS.find((k) => k.id === kind)!.color})`, stroke: 'var(--color-surface)', strokeWidth: 1.2 };
  switch (kind) {
    case 'flat':
      return <rect x={-4.2} y={-4.2} width={8.4} height={8.4} {...props} />;
    case 'paper':
      return <path d="M0 -5.6L5.2 4.2L-5.2 4.2Z" {...props} />;
    case 'middle':
      return <circle r={4.7} {...props} />;
    case 'coarse':
      return <path d="M0 -6L5.4 0L0 6L-5.4 0Z" {...props} />;
  }
}

/** What is drawn over a chart, in its own scales: the box as a band, the measured value as a line, and one mark per run that counts. */
export function DrawnOverlay({ plot, at }: { plot: DcPlot; at: (p: { x: number; y: number }) => { x: number; y: number } }) {
  const t = useT();
  const [x0, x1] = plot.frame.x;
  const [low, high] = [at({ x: x0, y: plot.box[0] }), at({ x: x1, y: plot.box[1] })];
  const one = [at({ x: x0, y: 1 }), at({ x: x1, y: 1 })];
  return (
    <g data-dc-overlay={plot.quantity}>
      <rect data-dc-box="" x={low.x} y={high.y} width={high.x - low.x} height={low.y - high.y} fill="var(--color-accent)" opacity={0.12} />
      <line x1={one[0].x} y1={one[0].y} x2={one[1].x} y2={one[1].y} stroke="var(--color-fg-subtle)" strokeWidth={1.2} />
      <text x={one[1].x - 2} y={one[1].y - 4} textAnchor="end" fontSize={11} fill="var(--color-fg-subtle)">
        {t('measured', 'medida')}
      </text>
      {plot.marks.map((m) => {
        const q = at({ x: m.x, y: m.ratio });
        return (
          <g key={`${m.kind}-${m.feed}-${m.seed}-${m.run.case}`} data-dc-mark={m.kind} data-feed={m.feed} data-seed={m.seed} data-ratio={m.ratio} transform={`translate(${q.x} ${q.y})`}>
            <KindGlyph kind={m.kind} />
          </g>
        );
      })}
    </g>
  );
}

const ZOOM_OFF: BiText = {
  en: 'Zoom is off: the box and the marks are drawn by the view on this fixed range of both axes, so a zoom would leave them at wrong values.',
  es: 'Sin zoom: la caja y las marcas las dibuja la vista en este rango fijo de ambos ejes, así que un zoom las dejaría en valores erróneos.',
};
const READ_HINT: BiText = { en: 'Hover or touch a mark to read its run', es: 'Pase el cursor o toque una marca para leer su corrida' };

function RatioChart({ doc, q }: { doc: DemDrawnChamber; q: DcQuantity }) {
  const lang = useShellLang();
  const num = useNum();
  const name = QUANTITY_NAME[q];
  const chart = useMemo(() => {
    const plot = drawnPlot(doc, q);
    return (
      <div className="cdem-axis-chart">
        <ChartCallouts callouts={[]} points={[]} frame={{ x: plot.frame.x, y: plot.frame.y, xLog: false, yLog: true }} overlay={(at) => <DrawnOverlay plot={plot} at={at} />}>
          <UPlotChart
            title={{ en: `${name.en} by feed, every run that counts`, es: `${name.es} por alimentación, cada corrida que cuenta` }}
            height="fill"
            x={{ values: plot.marks.map((m) => m.x), label: { en: 'Feed [mm]', es: 'Alimentación [mm]' }, ticks: feedsOf(doc).map((f, i) => ({ value: i, label: { en: f, es: feedClassText(f, num) } })), range: plot.frame.x }}
            y={{ label: { en: `${name.en} to the measurement`, es: `${name.es} a la medición` }, log: true, range: plot.frame.y, format: { digits: 3 } }}
            series={[{ id: 'runs', label: { en: 'Runs', es: 'Corridas' }, values: plot.marks.map((m) => m.ratio), mode: 'points', size: 3, color: '--color-fg-subtle' }]}
            hint={READ_HINT}
            readout={(i) => {
              const m = plot.marks[i];
              if (!m) return '';
              return `${feedClassText(m.feed, num)} mm, ${pick(kindName(m.kind, doc, num), lang)}, ${lang === 'es' ? 'semilla' : 'seed'} ${num(m.seed, { decimals: 0 })}: ${name[lang].toLowerCase()} ${num(m.ratio, { digits: 3 })} (${pick(runEnd(m.run, num), lang)})`;
            }}
            zoomOff={ZOOM_OFF}
          />
        </ChartCallouts>
      </div>
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [doc, q, lang]);
  return (
    <div className="cdem-seeds-chart" data-dc-chart={q}>
      {chart}
    </div>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The tables.
// ---------------------------------------------------------------------------------------------------------------------------------

function FitTable({ doc }: { doc: DemDrawnChamber }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const r3 = (v: number | null | undefined) => (v == null ? DASH : num(v, { digits: 3 }));
  const head = [t('Friction', 'Roce'), t('Feed', 'Alimentación'), t('Runs that count', 'Corridas que cuentan'), t('Throughput ratio', 'Razón de capacidad'), t('Net power ratio', 'Razón de potencia neta'), t('Energy ratio', 'Razón de energía'), t('P80 [mm], measured in brackets', 'P80 [mm], medido entre paréntesis'), t('Against the box', 'Contra la caja')];
  const isText = (i: number) => i < 2 || i === head.length - 1;
  return (
    <div className="cdem-tablewrap">
      <table className="caos-table" data-state="ready" data-dc-table="fits">
        <thead>
          <tr>
            {head.map((h, i) => (
              <th key={h} className={isText(i) ? 'cdem-seeds-word caos-col-text' : undefined}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {fitRows(doc, num).map((r) => (
            <tr key={`${r.kind}-${r.feed}`} data-dc-fit={r.kind} data-feed={r.feed} data-inside={r.inside === null ? 'none' : String(r.inside)}>
              <th scope="row" className="cdem-hm-point cdem-seeds-word caos-col-text">
                {num(r.friction, { decimals: 2 })}, {t(`fitted at ${feedClassText(r.on, num)} mm`, `ajustado en ${feedClassText(r.on, num)} mm`)}
              </th>
              <td className="cdem-seeds-word caos-col-text" data-label={head[1]}>{feedClassText(r.feed, num)} mm</td>
              <td className="cdem-hm-num" data-label={head[2]}>{t(`${num(r.counted, { decimals: 0 })} of ${num(r.runs, { decimals: 0 })}`, `${num(r.counted, { decimals: 0 })} de ${num(r.runs, { decimals: 0 })}`)}</td>
              <td className="cdem-hm-num" data-label={head[3]}>{r3(r.ratios?.throughput)}</td>
              <td className="cdem-hm-num" data-label={head[4]}>{r3(r.ratios?.net_power)}</td>
              <td className="cdem-hm-num" data-label={head[5]}>{r3(r.ratios?.energy)}</td>
              <td className="cdem-hm-num" data-label={head[6]}>{r3(r.p80)} ({r3(r.measuredP80)})</td>
              <td className="cdem-seeds-word caos-col-text" data-label={head[7]}>{pick(r.reading, lang)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function EnergyTable({ doc }: { doc: DemDrawnChamber }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const rows = drawnEnergy(doc);
  const top = Math.max(...rows.flatMap((r) => [r.measured, r.net ?? 0, r.least, r.leastImpact]));
  const parts = ENERGY_PARTS.filter((p) => p.id !== 'rest');
  const head = [t('Feed', 'Alimentación'), t('Measured, net', 'Medida, neta'), t('Simulated, net', 'Simulada, neta'), ...parts.map((p) => pick(p.name, lang)), t('Least, the ore of the cases', 'Mínima, la roca de los casos'), t('Least, a gneiss by impact', 'Mínima, un gneis por impacto')];
  const cell = (v: number | null, i: number, bar?: string) => (
    <td key={head[i]} className="cdem-hm-num" data-label={head[i]}>
      {v === null ? DASH : num(v, { digits: 3 })}
      {v !== null && bar && <span className="cdem-dc-bar" style={{ width: `${(100 * v) / top}%`, background: `var(${bar})` }} aria-hidden="true" />}
    </td>
  );
  return (
    <div className="cdem-tablewrap">
      <table className="caos-table" data-state="ready" data-dc-table="energy">
        <thead>
          <tr>
            {head.map((h, i) => (
              <th key={h} className={i === 0 ? 'cdem-seeds-word caos-col-text' : undefined}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.feed} data-dc-energy={r.feed}>
              <th scope="row" className="cdem-hm-point cdem-seeds-word caos-col-text">{feedClassText(r.feed, num)} mm</th>
              {cell(r.measured, 1, '--color-fg-subtle')}
              {cell(r.net, 2, '--color-accent')}
              {parts.map((p, i) => cell(r.parts?.find((x) => x.id === p.id)?.jPerKg ?? null, 3 + i, p.color))}
              {cell(r.least, 3 + parts.length, '--color-accent-2')}
              {cell(r.leastImpact, 4 + parts.length, '--color-accent-2')}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function RunTable({ doc }: { doc: DemDrawnChamber }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const head = [t('Set', 'Conjunto'), t('Feed', 'Alimentación'), t('Breakage and plates', 'Quiebre y placas'), t('Friction', 'Roce'), t('Seed', 'Semilla'), t('How it ended', 'Cómo terminó'), t('Strokes', 'Golpes'), t('Throughput ratio', 'Razón de capacidad'), t('Net power ratio', 'Razón de potencia neta'), 'P80 [mm]'];
  const isText = (i: number) => [0, 1, 2, 5].includes(i);
  const cls = (i: number) => (isText(i) ? 'cdem-seeds-word caos-col-text' : 'cdem-hm-num');
  return (
    <details className="cdem-dc-runs" data-dc-runs="">
      <summary>{t(`Every run (${num(doc.runs.length, { decimals: 0 })})`, `Todas las corridas (${num(doc.runs.length, { decimals: 0 })})`)}</summary>
      <div className="cdem-tablewrap">
        <table className="caos-table" data-state="ready" data-dc-table="runs">
          <thead>
            <tr>
              {head.map((h, i) => (
                <th key={h} className={isText(i) ? 'cdem-seeds-word caos-col-text' : undefined}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {doc.runs.map((r, k) => {
              const cells = [`${feedClassText(r.feed_class, num)} mm`, pick(runModel(r, num), lang), num(r.friction, { decimals: 2 }), num(r.seed, { decimals: 0 }), pick(runEnd(r, num), lang), num(r.strokes, { decimals: 0 }), r.ratios ? num(r.ratios.throughput, { digits: 3 }) : DASH, r.ratios ? num(r.ratios.net_power, { digits: 3 }) : DASH, r.p80_mm === null ? DASH : num(r.p80_mm, { digits: 3 })];
              return (
                <tr key={k} data-dc-run={r.set} data-entry={r.entry ?? 'none'}>
                  <th scope="row" className="cdem-hm-point cdem-seeds-word caos-col-text">{pick(SET_NAME[r.set], lang)}</th>
                  {cells.map((c, i) => (
                    <td key={head[i + 1]} className={cls(i + 1)} data-label={head[i + 1]}>{c}</td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="caos-plot-note">
        {t('A run that does not count shows no ratio: it stopped with rock in the chamber, and what it passed until then says nothing of the feed.', 'Una corrida que no cuenta no muestra razones: se detuvo con roca en la cámara, y lo que pasó hasta entonces nada dice de la alimentación.')}
      </p>
    </details>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The card and the section.
// ---------------------------------------------------------------------------------------------------------------------------------

export function DrawnChamberCard({ doc, note }: { doc: DemDrawnChamber; note?: React.ReactNode }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const stateKey = useWorkbenchState()?.stateKey;
  const kinds = KINDS.filter((k) => drawnPlot(doc, 'throughput').marks.some((m) => m.kind === k.id));
  return (
    <PlotCard title={{ en: 'The chamber the paper draws', es: 'La cámara que el artículo dibuja' }} lane="replay" provenance="published" dataKey={stateKey}>
      <div className="cdem-seeds cdem-dc" data-dc="" data-state="ready">
        <p className="cdem-vt-summary" data-dc-headline="">{pick(drawnHeadline(doc, num), lang)}</p>
        <div className="cdem-dc-chamber">
          <div className="cdem-dc-sections">
            <ChamberSection doc={doc} which="flat" />
            <ChamberSection doc={doc} which="drawn" />
          </div>
          <div className="cdem-dc-words">
            <p className="caos-plot-note" data-dc-chamber="">{pick(chamberSentence(doc, num), lang)}</p>
            <p className="caos-plot-note" data-dc-rules="">{pick(rulesSentence(doc, num), lang)}</p>
            <SectionKey />
          </div>
        </div>
        <div className="cdem-seeds-charts">
          <RatioChart doc={doc} q="throughput" />
          <RatioChart doc={doc} q="net_power" />
        </div>
        <ul className="cdem-key" data-dc-key="runs" aria-label={t('Kinds of run in the charts', 'Tipos de corrida en los gráficos')}>
          {kinds.map((k) => (
            <li key={k.id} className="cdem-key-item" data-key-id={k.id}>
              <svg className="cdem-key-glyph" width={14} height={14} viewBox="-7 -7 14 14" aria-hidden="true">
                <KindGlyph kind={k.id} />
              </svg>
              {pick(kindName(k.id, doc, num), lang)}
            </li>
          ))}
          <li className="cdem-key-item" data-key-id="box">
            <svg className="cdem-key-glyph" width={14} height={14} viewBox="-7 -7 14 14" aria-hidden="true">
              <rect x={-7} y={-5} width={14} height={10} fill="var(--color-accent)" opacity={0.2} />
            </svg>
            {t('Acceptance box', 'Caja de aceptación')}
          </li>
        </ul>
        <div className="cdem-vt cdem-hm">
          <h3 className="cdem-vt-heading">{t('Means at each fitted friction', 'Promedios en cada roce ajustado')}</h3>
          <FitTable doc={doc} />
          <h3 className="cdem-vt-heading">{t('Energy per kilogram passed [J/kg]', 'Energía por kilogramo pasado [J/kg]')}</h3>
          <p className="cdem-vt-summary" data-dc-energy-sentence="">{pick(energyVerdict(doc, num), lang)}</p>
          <EnergyTable doc={doc} />
          <RunTable doc={doc} />
        </div>
        {note}
      </div>
    </PlotCard>
  );
}

/** The reason of the loader without the path it prefixes it with, so the sentence reads once. */
const bareReason = (reason: Text, lang: 'en' | 'es'): string => reason[lang].replace(/^\S+\s+(?:is not available yet|aún no está disponible):\s*/i, '').replace(/^(\p{Lu})(?=\p{Ll})/u, (c) => c.toLowerCase());

export function DrawnChamberSection({ drawn, readiness }: { drawn: Loaded<DemDrawnChamber>; readiness: Readiness | null | undefined }) {
  const lang = useShellLang();
  const t = useT();
  if (drawn.state === 'loading') {
    return <p className="caos-pending" data-state="loading" data-dc-loading="">{t('Loading the runs in the drawn chamber', 'Cargando las corridas en la cámara dibujada')}</p>;
  }
  if (drawn.state !== 'ready') {
    return (
      <p className="caos-pending" data-dc-missing="" data-state="unavailable" role={drawn.state === 'error' ? 'alert' : undefined}>
        {t('The runs in the drawn chamber are not available yet: ', 'Las corridas en la cámara dibujada aún no están disponibles: ')}
        {drawn.state === 'unavailable' ? bareReason(drawn.reason, lang) : <q className="cdem-quote" translate="no" lang="en">{drawn.error.replace(/^Error:\s*/, '')}</q>}
      </p>
    );
  }
  return <DrawnChamberCard doc={drawn.data} note={readiness !== undefined ? <NoteLine view={viewState(readiness ?? null, ['dem-drawn-chamber'])} lang={lang} /> : null} />;
}

/** The section of the App's view: loads the document when the case index lists it; nothing of it is asked for or shown when it does not. */
export function DrawnChamber({ readiness, drawn }: { readiness: Readiness | null | undefined; drawn?: Loaded<DemDrawnChamber> }) {
  const { index } = useView();
  const listed = index?.files.includes(DEM_DRAWN_CHAMBER_PATH) ?? false;
  const loaded = useArtifact<DemDrawnChamber>((signal) => (index && listed ? loadDemDrawnChamber(index, signal) : new Promise<DemDrawnChamber>(() => undefined)), [index, listed]);
  const shown = drawn ?? (listed ? loaded : undefined);
  return shown === undefined ? null : <DrawnChamberSection drawn={shown} readiness={readiness} />;
}

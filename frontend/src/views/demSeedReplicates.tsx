// The card of the replicates over seeds in the history-matching section of the view "Particle simulation" (catalog row dem-seed-replicates;
// requirements DM-067 and DM-068): the result, what a seed draws, the throughput and energy ratios of every parameter set at every seed with
// their mean against the held-out limit (a button chooses the held-out feed), the held-out table, the spread between seeds per feed, the
// calibration region read with that spread and the confirmation with new seeds. Every number is read from the document by a function of
// demSeedReplicatesModel.ts. The charts follow the section's ratio plane: the shell's chart holds the values, the view draws the marks over it.
import { PlotCard, useShellLang, useWorkbenchState, type BiText } from '@fasl-work/caos-app-shell';
import { UPlotChart } from '@fasl-work/caos-app-shell/chart';
import { useMemo, useState } from 'react';
import type { DemSeedReplicates, Text } from '../lib/contract.types';
import { ChartCallouts } from './callouts';
import { ENTRY_COLOR, HM_FEEDS, type HmEntry, type HmFeed } from './demHistoryMatchModel';
import { feedClassText } from './demModel';
import {
  SEED_QUANTITIES,
  confirmationRows,
  feedsPresent,
  heldFeeds,
  heldOutRows,
  calibrationSentence,
  stepSentence,
  matchSentence,
  regionRows,
  seedPlot,
  seedsSentence,
  seedVerdict,
  spreadRows,
  waitedSentence,
  type SeedHeldRow,
  type SeedPlot,
  type SeedQuantity,
} from './demSeedReplicatesModel';
import { useNum, useT } from './shared';

const pick = (t: { en: string; es: string }, lang: 'en' | 'es'): string => t[lang];
const DASH = '–';

const QUANTITY_NAME: Record<SeedQuantity, Text> = {
  throughput: { en: 'Throughput ratio', es: 'Razón de capacidad' },
  net_power: { en: 'Net power ratio', es: 'Razón de potencia neta' },
  energy: { en: 'Energy ratio', es: 'Razón de energía' },
};

// ---------------------------------------------------------------------------------------------------------------------------------
// The marks: a shape per seed (by its place among the seeds read), a fill per entry, the mean as a short horizontal bar.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The horizontal offset of a seed's mark from its point, in pixels, so seeds at one ratio stay apart. */
const OFFSET = 6;

function shape(place: number, props: Record<string, string | number>) {
  switch (place % 3) {
    case 1:
      return <path d="M0 -6L5 0L0 6L-5 0Z" {...props} />;
    case 2:
      return <path d="M0 -5.5L5 4L-5 4Z" {...props} />;
    default:
      return <circle r={4} {...props} />;
  }
}

/** Solid for a complete run, hollow for a drained one, hollow and crossed for a choked one. */
function SeedGlyph({ place, entry }: { place: number; entry: HmEntry }) {
  const c = `var(${ENTRY_COLOR[entry]})`;
  if (entry === 'complete') return shape(place, { fill: c });
  return (
    <>
      {shape(place, { fill: 'var(--color-surface)', stroke: c, strokeWidth: 2 })}
      {entry === 'choked' && <path d="M-5 -5L5 5M-5 5L5 -5" stroke={c} strokeWidth={1.4} fill="none" />}
    </>
  );
}

/** What is drawn over a chart, in its own scales: the limit line with its value, every run with ratios and the mean of each point. */
export function SeedOverlay({ plot, at, inView }: { plot: SeedPlot; at: (p: { x: number; y: number }) => { x: number; y: number }; inView: (p: { x: number; y: number }) => boolean }) {
  const num = useNum();
  const t = useT();
  const seeds = [...new Set(plot.points.flatMap((p) => p.marks.map((m) => m.seed)))].sort((a, b) => a - b);
  const [x0, x1] = plot.frame.x;
  const left = plot.limit === null ? null : at({ x: x0, y: plot.limit });
  const right = plot.limit === null ? null : at({ x: x1, y: plot.limit });
  return (
    <g data-seeds-overlay="">
      {left && right && plot.limit !== null && (
        <>
          <line data-limit={plot.quantity} x1={left.x} y1={left.y} x2={right.x} y2={right.y} stroke="var(--color-fg)" strokeWidth={1.5} strokeDasharray="1.5 3" />
          <text data-limit-label={plot.quantity} x={right.x - 2} y={right.y - 4} textAnchor="end" fontSize={11} fill="var(--color-fg)">
            {t('limit', 'límite')} {num(plot.limit, { digits: 3 })}
          </text>
        </>
      )}
      {plot.points.map((p, i) => (
        <g key={p.id}>
          {p.marks.map((m) => {
            if (!inView({ x: i, y: m.ratio })) return null;
            const q = at({ x: i, y: m.ratio });
            const place = seeds.indexOf(m.seed);
            return (
              <g key={m.seed} data-mark={p.id} data-seed={m.seed} data-entry={m.entry} data-meets={m.meets === null ? undefined : String(m.meets)} transform={`translate(${q.x + (place - (seeds.length - 1) / 2) * OFFSET} ${q.y})`}>
                <SeedGlyph place={place} entry={m.entry} />
              </g>
            );
          })}
          {p.mean !== null && inView({ x: i, y: p.mean }) && (
            <line data-mean={p.id} x1={at({ x: i, y: p.mean }).x - 11} x2={at({ x: i, y: p.mean }).x + 11} y1={at({ x: i, y: p.mean }).y} y2={at({ x: i, y: p.mean }).y} stroke="var(--color-fg)" strokeWidth={2} />
          )}
        </g>
      ))}
    </g>
  );
}

const ZOOM_OFF: BiText = {
  en: 'Zoom is off: the limit line, the marks and the means are drawn by the view on this fixed range of both axes, so a zoom would leave them at wrong values.',
  es: 'Sin zoom: la línea del límite, las marcas y los promedios los dibuja la vista en este rango fijo de ambos ejes, así que un zoom los dejaría en valores erróneos.',
};
const READ_HINT: BiText = { en: 'Hover or touch a point to read its values', es: 'Pase el cursor o toque un punto para leer sus valores' };

function SeedChart({ plot }: { plot: SeedPlot }) {
  const lang = useShellLang();
  const num = useNum();
  const feed = feedClassText(plot.feed, num);
  const name = QUANTITY_NAME[plot.quantity];
  const chart = useMemo(() => {
    const runs = plot.points.flatMap((p, i) => p.marks.map((m) => ({ ...m, id: p.id, x: i })));
    return (
      <div className="cdem-axis-chart">
        <ChartCallouts callouts={[]} points={[]} frame={{ x: plot.frame.x, y: plot.frame.y, xLog: false, yLog: true }} overlay={(at, _plot, _view, inView) => <SeedOverlay plot={plot} at={at} inView={inView} />}>
          <UPlotChart
            title={{ en: `${name.en} of every seed by parameter set, ${feed} mm`, es: `${name.es} de cada semilla por conjunto de parámetros, ${feed} mm` }}
            height="fill"
            x={{ values: runs.map((r) => r.x), label: { en: 'Parameter set', es: 'Conjunto de parámetros' }, ticks: plot.points.map((p, i) => ({ value: i, label: { en: p.id, es: p.id } })), range: plot.frame.x }}
            y={{ label: { en: `${name.en} to the measurement`, es: `${name.es} a la medición` }, log: true, range: plot.frame.y, format: { digits: 3 } }}
            series={[{ id: 'runs', label: { en: 'Runs', es: 'Corridas' }, values: runs.map((r) => r.ratio), mode: 'points', size: 3, color: '--color-fg-subtle' }]}
            hint={READ_HINT}
            readout={(i) => {
              const r = runs[i];
              if (!r) return '';
              const bound = r.entry === 'choked' && plot.quantity === 'throughput' ? (lang === 'es' ? ' (cota superior: la corrida se atascó)' : ' (an upper bound: the run choked)') : '';
              return `${r.id}, ${lang === 'es' ? 'semilla' : 'seed'} ${num(r.seed, { decimals: 0 })}: ${name[lang].toLowerCase()} ${num(r.ratio, { digits: 3 })}${bound}`;
            }}
            zoomOff={ZOOM_OFF}
          />
        </ChartCallouts>
      </div>
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [plot, lang]);
  return (
    <div className="cdem-seeds-chart" data-seeds-chart={plot.quantity} data-feed={plot.feed}>
      {chart}
    </div>
  );
}

/** The key of both charts: a shape per seed, the states present, the mean and the limit. */
function SeedKey({ plots }: { plots: SeedPlot[] }) {
  const num = useNum();
  const t = useT();
  const marks = plots.flatMap((p) => p.points.flatMap((q) => q.marks));
  const seeds = [...new Set(marks.map((m) => m.seed))].sort((a, b) => a - b);
  const states = (['drained', 'choked'] as const).filter((e) => marks.some((m) => m.entry === e));
  const glyph = (node: React.ReactNode) => (
    <svg className="cdem-key-glyph" width={14} height={14} viewBox="-7 -7 14 14" aria-hidden="true">
      {node}
    </svg>
  );
  return (
    <ul className="cdem-key" data-seeds-key="" aria-label={t('Series of the charts', 'Series de los gráficos')}>
      {seeds.map((s, i) => (
        <li key={s} className="cdem-key-item" data-key-id={`seed-${s}`}>
          {glyph(<SeedGlyph place={i} entry="complete" />)}
          {t('Seed', 'Semilla')} {num(s, { decimals: 0 })}
        </li>
      ))}
      {states.map((e) => (
        <li key={e} className="cdem-key-item" data-key-id={e}>
          {glyph(<SeedGlyph place={0} entry={e} />)}
          {e === 'choked' ? t('Choked run (throughput is an upper bound)', 'Corrida atascada (la capacidad es una cota superior)') : t('Drained run', 'Corrida vaciada')}
        </li>
      ))}
      <li className="cdem-key-item" data-key-id="mean">
        {glyph(<line x1={-7} y1={0} x2={7} y2={0} stroke="var(--color-fg)" strokeWidth={2} />)}
        {t('Mean of the entered runs', 'Promedio de las corridas admitidas')}
      </li>
      <li className="cdem-key-item" data-key-id="limit">
        {glyph(<line x1={-7} y1={0} x2={7} y2={0} stroke="var(--color-fg)" strokeWidth={1.5} strokeDasharray="1.5 2.5" />)}
        {t('Limit of the held-out condition', 'Límite de la condición reservada')}
      </li>
    </ul>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The tables.
// ---------------------------------------------------------------------------------------------------------------------------------

/** The table of the points at both held-out feeds: the replicate runs, or the confirmation's. */
function SeedTable({ rows, table }: { rows: SeedHeldRow[]; table: 'held' | 'confirm' }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const feedHead = (f: HmFeed) => {
    const feed = `${feedClassText(f, num)} mm`;
    return [t(`${feed}: each seed`, `${feed}: cada semilla`), t(`${feed}: mean throughput ratio`, `${feed}: razón de capacidad promedio`), t(`${feed}: mean energy ratio`, `${feed}: razón de energía promedio`), t(`${feed}: the mean`, `${feed}: el promedio`)];
  };
  const head = [t('Point', 'Punto'), ...HM_FEEDS.flatMap(feedHead), t('Both feeds', 'Ambas')];
  const isText = (i: number) => i === 0 || i === head.length - 1 || (i - 1) % 4 === 0 || (i - 1) % 4 === 3;
  const cell = (i: number) => ({ 'data-label': head[i], className: isText(i) ? 'cdem-seeds-word caos-col-text' : 'cdem-hm-num' });
  const ratio = (v: number | null) => (v === null ? DASH : num(v, { digits: 3 }));
  return (
    <div className="cdem-tablewrap">
      <table className="caos-table" data-state="ready" data-seeds-table-of={table}>
        <thead>
          <tr>
            {head.map((h, i) => (
              <th key={h} className={isText(i) ? 'cdem-seeds-word caos-col-text' : undefined}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} data-seeds-row={r.id} data-seeds-table={table} data-at-both={r.atBoth === null ? 'none' : String(r.atBoth)}>
              <th scope="row" className="cdem-hm-point cdem-seeds-word caos-col-text">
                {r.id}
              </th>
              {HM_FEEDS.flatMap((f, k) => {
                const c = r.feeds[f];
                const base = 1 + 4 * k;
                const absent = t('file absent', 'archivo ausente');
                return [
                  <td key={`${f}-s`} {...cell(base)}>
                    {c === null
                      ? `${DASH} (${absent})`
                      : (
                          <div className="cdem-seeds-states">
                            {c.seeds.map((s) => (
                              <span key={s.seed} className="cdem-seeds-state" data-seed={s.seed} data-entry={s.entry}>
                                {t('seed', 'semilla')} {num(s.seed, { decimals: 0 })}: {pick(s.text, lang)}
                              </span>
                            ))}
                          </div>
                        )}
                  </td>,
                  <td key={`${f}-t`} {...cell(base + 1)}>
                    {ratio(c?.throughput ?? null)}
                  </td>,
                  <td key={`${f}-e`} {...cell(base + 2)}>
                    {ratio(c?.energy ?? null)}
                  </td>,
                  <td key={`${f}-m`} {...cell(base + 3)} data-met={c?.meets == null ? 'none' : String(c.meets)}>
                    {c === null
                      ? `${DASH} (${absent})`
                      : `${c.meets === null ? `${DASH} (${pick(c.why!, lang)})` : c.meets ? t('meets', 'cumple') : t('does not meet', 'no cumple')}; ${t('runs entered', 'corridas admitidas')}: ${num(c.entered, { decimals: 0 })}`}
                  </td>,
                ];
              })}
              <td {...cell(head.length - 1)}>{r.atBoth === null ? t('not evaluated', 'no evaluado') : r.atBoth ? t('yes', 'sí') : t('no', 'no')}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The card.
// ---------------------------------------------------------------------------------------------------------------------------------

export function SeedReplicatesCard({ doc, initialFeed }: { doc: DemSeedReplicates; initialFeed?: HmFeed }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const stateKey = useWorkbenchState()?.stateKey;
  const present = heldFeeds(doc).map((f) => f.feed_class);
  const [picked, setPicked] = useState<HmFeed | undefined>(initialFeed);
  const feed = picked !== undefined && present.includes(picked) ? picked : present[0];
  const plots = useMemo(() => (feed === undefined ? [] : (['throughput', 'energy'] as const).flatMap((q) => seedPlot(doc, feed, q) ?? [])), [doc, feed]);
  const verdict = seedVerdict(doc, num);
  const match = matchSentence(doc, num);
  const calibration = calibrationSentence(doc, num);
  const step = stepSentence(doc, num);
  const spread = spreadRows(doc, num);
  const waited = waitedSentence(doc, num);
  const region = regionRows(doc, num);
  const confirm = confirmationRows(doc, num);
  const spreadHead = [t('Feed', 'Alimentación'), ...SEED_QUANTITIES.map((q) => pick(QUANTITY_NAME[q], lang)), t('Points', 'Puntos'), t('Runs', 'Corridas'), t('Degrees of freedom', 'Grados de libertad')];
  return (
    <PlotCard title={{ en: 'The same points with other random draws', es: 'Los mismos puntos con otros sorteos aleatorios' }} lane="replay" provenance="published" dataKey={stateKey}>
      {/* the charts stay out of .cdem-vt: on a phone it restacks every table inside it, and would break the hidden data table of each chart */}
      <div className="cdem-seeds" data-seeds="" data-seeds-result={verdict.result} data-state={verdict.result === 'pending' ? 'pending' : 'ready'}>
        <p className="cdem-vt-summary" data-seeds-headline="">
          {pick(verdict.headline, lang)}
        </p>
        {match !== null && (
          <p className="cdem-vt-summary" data-seeds-match="">
            {pick(match, lang)}
          </p>
        )}
        {calibration !== null && (
          <p className="cdem-vt-summary" data-seeds-calibration="">
            {pick(calibration, lang)}
          </p>
        )}
        {step !== null && (
          <p className="cdem-vt-summary" data-seeds-step="">
            {pick(step, lang)}
          </p>
        )}
        {doc.verdict.result === 'pending' && doc.verdict.pending_reason !== null && (
          <p className="cdem-vt-summary" data-seeds-pending="">
            {t('The document says: ', 'El documento dice: ')}
            <q className="cdem-quote" translate="no" lang="en">
              {doc.verdict.pending_reason}
            </q>
          </p>
        )}
        <p className="caos-plot-note" data-seeds-scope="">
          {pick(seedsSentence(doc, num), lang)} {pick(verdict.evidence, lang)}
        </p>
        {doc.verdict.result === 'pending' && (
          <p className="caos-plot-note" data-seeds-present="">
            {t('Feeds present: ', 'Alimentaciones presentes: ')}
            {feedsPresent(doc, num, lang)}.
          </p>
        )}
        {feed !== undefined && (
          <>
            <div className="cdem-controls cdem-points" role="group" aria-label={t('Held-out feed shown in the charts', 'Alimentación reservada mostrada en los gráficos')}>
              {present.map((f) => (
                <button key={f} type="button" className="btn cdem-pointbtn" aria-pressed={f === feed} data-seeds-feed={f} onClick={() => setPicked(f)}>
                  {feedClassText(f, num)} mm
                </button>
              ))}
            </div>
            <div className="cdem-seeds-charts">
              {plots.map((p) => (
                <SeedChart key={`${p.quantity}-${p.feed}`} plot={p} />
              ))}
            </div>
            <SeedKey plots={plots} />
          </>
        )}
        <div className="cdem-vt cdem-hm">
          {feed !== undefined && <SeedTable rows={heldOutRows(doc, num)} table="held" />}
          <h4 className="cdem-vt-heading">{t('Spread between seeds, as a factor with its 95 percent interval', 'Dispersión entre semillas, como factor con su intervalo de 95 por ciento')}</h4>
          <div className="cdem-tablewrap">
            <table className="caos-table" data-state="ready" data-seeds-table-of="spread">
              <thead>
                <tr>
                  {spreadHead.map((h, i) => (
                    <th key={h} className={i < 4 ? 'cdem-seeds-word caos-col-text' : undefined}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {spread.map((r) => (
                  <tr key={r.feed} data-seeds-spread={r.feed}>
                    <th scope="row" className="cdem-hm-point cdem-seeds-word caos-col-text">
                      {feedClassText(r.feed, num)} mm
                    </th>
                    {SEED_QUANTITIES.map((q, i) => (
                      <td key={q} className="cdem-seeds-word caos-col-text" data-label={spreadHead[i + 1]}>
                        {pick(r.text[q], lang)}
                      </td>
                    ))}
                    {[r.points, r.runs, r.dof].map((v, i) => (
                      <td key={spreadHead[i + 4]} className="cdem-hm-num" data-label={spreadHead[i + 4]}>
                        {num(v, { decimals: 0 })}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {waited !== null && (
            <p className="caos-plot-note" data-seeds-waited="">
              {pick(waited, lang)}
            </p>
          )}
          <p className="caos-plot-note" data-seeds-region="">
            {t('Calibration region: ', 'Región de calibración: ')}
            {region.map((r, i) => (
              <span key={r.id} data-seeds-region-row={r.id}>
                {i > 0 ? '; ' : ''}
                {pick(r.name, lang)}, {pick(r.text, lang)}
                {r.quote !== null && (
                  <>
                    {' '}
                    <q className="cdem-quote" translate="no" lang="en">
                      {r.quote}
                    </q>
                  </>
                )}
              </span>
            ))}
            .
          </p>
          {confirm.length > 0 && (
            <>
              <h4 className="cdem-vt-heading">{t('The chosen points with new seeds alone', 'Los puntos elegidos solo con semillas nuevas')}</h4>
              <SeedTable rows={confirm} table="confirm" />
            </>
          )}
        </div>
        <p className="caos-plot-note" data-seeds-note="">
          {t(
            `A choked run is hollow and crossed: its throughput is an upper bound and it enters no mean. A run without ratios has no mark and is a dash with the way it ended. A mean needs at least ${num(doc.thresholds.least_runs, { decimals: 0 })} entered runs, and a parameter set meets the condition only when its mean meets it at both held-out feeds.`,
            `Una corrida atascada es hueca y cruzada: su capacidad es una cota superior y no entra en ningún promedio. Una corrida sin razones no tiene marca y es un guion con la forma en que terminó. Un promedio necesita al menos ${num(doc.thresholds.least_runs, { decimals: 0 })} corridas admitidas, y un conjunto de parámetros cumple la condición solo cuando su promedio la cumple en ambas alimentaciones reservadas.`,
          )}
        </p>
      </div>
    </PlotCard>
  );
}

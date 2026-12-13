// Gap A on the Benchmark: three reparameterisations of the crusher engine held out on the ten HP500 surveys against the setting-only line,
// with the verdicts of the rules written before the run. Every figure is read at run time from hp500/subspace.json through the pure functions of
// gapAModel.ts; the result is negative and is said plainly. The exploratory stack (its CrusherBayes member saw the held-out survey) is shown apart,
// labelled as not judged, with no verdict. A missing document shows the readiness state of its row and nothing else.
import { Cite, DocSection, PlotCard, Verdict, ViewsRow, pick, useFormat, useShellLang, type BiText } from '@fasl-work/caos-app-shell';
import { UPlotChart } from '@fasl-work/caos-app-shell/chart';
import { useMemo, type ReactNode } from 'react';
import type { Loaded } from '../../api/artifacts';
import type { Hp500Subspace, Text } from '../../lib/contract.types';
import { ReadinessNote } from '../../readiness/ReadinessNote';
import { P, useT } from '../bi';
import { TARGET_LABEL } from './data';
import {
  DASH,
  GA_TARGETS,
  VERDICT_WORD,
  gaConditionRows,
  gaModel,
  gaSentence,
  memberName,
  methodName,
  signedText,
  type ConditionOp,
  type GaCell,
  type GaMethodView,
  type GaModel,
  type GaTarget,
} from './gapAModel';
import { Pending, useBench } from './shared';
import '../../workbench/workbench.css';

/** What each condition of the written rules reads, in words, and how many decimals its number carries. */
const CONDITION: Record<string, { label: Text; short: Text; decimals: number; signed: boolean }> = {
  diff_at_most: { label: { en: 'Mean difference against the setting-only line (points)', es: 'Diferencia media frente a la recta solo de la abertura (puntos)' }, short: { en: 'the difference', es: 'la diferencia' }, decimals: 2, signed: true },
  upper_below_zero: { label: { en: 'Upper end of the 95 percent interval (points)', es: 'Extremo superior del intervalo de 95 por ciento (puntos)' }, short: { en: 'the interval', es: 'el intervalo' }, decimals: 2, signed: true },
  other_target_within: { label: { en: 'Mean difference on the other target (points)', es: 'Diferencia media en la otra magnitud (puntos)' }, short: { en: 'the other target', es: 'la otra magnitud' }, decimals: 2, signed: true },
  margin_at_least: { label: { en: 'Margin over the best member (points)', es: 'Margen sobre el mejor miembro (puntos)' }, short: { en: 'the margin', es: 'el margen' }, decimals: 2, signed: true },
  weights_stable: { label: { en: 'Largest change of the weights between folds (L1)', es: 'Mayor cambio de los pesos entre pliegues (L1)' }, short: { en: 'the weights', es: 'los pesos' }, decimals: 2, signed: false },
};
const conditionOf = (id: string) => CONDITION[id] ?? { label: { en: id, es: id }, short: { en: id, es: id }, decimals: 2, signed: true };

const OP: Record<ConditionOp, Text> = {
  at_most: { en: 'at most', es: 'a lo más' },
  below: { en: 'below', es: 'por debajo de' },
  at_least: { en: 'at least', es: 'al menos' },
};

const TARGET_SHORT: Record<GaTarget, Text> = { tph: { en: 'Throughput', es: 'Capacidad' }, kW: { en: 'Power', es: 'Potencia' } };

/** The document's own English words, quoted verbatim in a block that is not translated, with a lead-in of the section's own in the page language. */
function Quote({ children, lead }: { children: string; lead?: BiText }) {
  const lang = useShellLang();
  const t = useT();
  return (
    <>
      <p className="cdem-ga-lead">{lead ? pick(lead, lang) : t('The document says, in English:', 'El documento dice, en inglés:')}</p>
      <blockquote className="cdem-ga-quote" translate="no" lang="en">
        {children}
      </blockquote>
    </>
  );
}

/** Number formats of the section, bound to the page language. */
function useNums() {
  const f = useFormat();
  const num = (v: number | null, decimals = 2) => (v === null ? DASH : f(v, { decimals }));
  const signed = (v: number | null, decimals = 2) => signedText(v, (a) => f(a, { decimals }), decimals);
  return { num, signed };
}

function interval(c: GaCell, signed: (v: number | null, d?: number) => string, to: string): string {
  return c.ci ? `${signed(c.ci[0])} ${to} ${signed(c.ci[1])}` : DASH;
}

function VerdictCard({ model }: { model: GaModel }) {
  const lang = useShellLang();
  const t = useT();
  const { num, signed } = useNums();
  const kept = model.counts.accepted > 0;
  const sentence: BiText = { en: gaSentence(model, 'en'), es: gaSentence(model, 'es') };
  const failedText = (m: GaMethodView): string => {
    if (m.failed.length === 0) return t('no condition failed', 'ninguna condición falló');
    return m.failed.map((x) => `${pick(TARGET_SHORT[x.target], lang)}: ${pick(conditionOf(x.condition).short, lang)}`).join('; ');
  };
  const r = model.rules;
  return (
    <div data-ga-verdict="">
      <Verdict title={{ en: 'Held-out verdict against the setting-only line', es: 'Veredicto reservado frente a la recta solo de la abertura' }} tone={kept ? 'good' : 'warn'} verdict={sentence}>
        <ul className="cdem-ga-methods">
          {model.judged.map((m) => {
            const v = m.verdict;
            return (
              <li key={m.id} className="cdem-ga-method" data-ga-method={m.id} data-ga-verdict-value={v ?? ''}>
                <span className="cdem-ga-method-name">{pick(methodName(m.id).name, lang)}</span>
                <span className="cdem-ga-method-verdict">{v ? pick(VERDICT_WORD[v] ?? { en: v, es: v }, lang) : DASH}</span>
                <span className="cdem-ga-failed">
                  {t('Conditions not met: ', 'Condiciones no cumplidas: ')}
                  {failedText(m)}
                </span>
                <Quote lead={{ en: 'Its basis, in the document\'s words:', es: 'Su fundamento, en palabras del documento (en inglés):' }}>{m.basis}</Quote>
              </li>
            );
          })}
        </ul>
        <p className="cdem-ga-note">
          {t(
            `The written rule, fixed before any run: a method is accepted on a target when its mean paired difference against the setting-only line is at most ${signed(r.accept_diff_pts, 1)} points, the upper end of its 95 percent interval is below 0 and the other target is at most ${signed(r.accept_other_max_pts, 1)} point worse; the stack is kept on a target when it is at least ${num(r.stack_margin_pts, 1)} points below its best member and its weights change by at most ${num(r.stack_max_l1, 1)} (L1) between folds.`,
            `La regla escrita, fijada antes de cualquier corrida: un método se acepta en una magnitud cuando su diferencia media pareada frente a la recta solo de la abertura es de a lo más ${signed(r.accept_diff_pts, 1)} puntos, el extremo superior de su intervalo de 95 por ciento queda bajo 0 y la otra magnitud no empeora más de ${signed(r.accept_other_max_pts, 1)} punto; el apilamiento se conserva en una magnitud cuando queda al menos ${num(r.stack_margin_pts, 1)} puntos bajo su mejor miembro y sus pesos cambian a lo más ${num(r.stack_max_l1, 1)} (L1) entre pliegues.`,
          )}
        </p>
      </Verdict>
    </div>
  );
}

const READ_HINT: BiText = { en: 'Hover the chart to read each difference with its interval', es: 'Pase el cursor por el gráfico para leer cada diferencia con su intervalo' };

function DiffChart({ model, target }: { model: GaModel; target: GaTarget }) {
  const t = useT();
  const lang = useShellLang();
  const { signed } = useNums();
  const f = useFormat();
  const ms = model.judged;
  const cells = ms.map((m) => m.cells[target]);
  const title: BiText = { en: `Paired difference against the setting-only line, ${TARGET_LABEL[target].en}`, es: `Diferencia pareada frente a la recta solo de la abertura, ${TARGET_LABEL[target].es}` };
  const lo = cells.map((c) => c.ci?.[0] ?? null);
  const hi = cells.map((c) => c.ci?.[1] ?? null);
  const diff = cells.map((c) => c.diffPts);
  const thr = model.rules.accept_diff_pts;
  const all = [...lo, ...hi, ...diff, thr, 0].filter((v): v is number => v !== null);
  const pad = (Math.max(...all) - Math.min(...all)) * 0.08;
  const marks = useMemo(
    () => [
      { y: 0, label: { en: 'Setting-only line (difference 0)', es: 'Recta solo de la abertura (diferencia 0)' } as BiText, tone: 'neutral' as const },
      { y: thr, label: { en: `Acceptance threshold (${signedText(thr, (a) => f(a, { decimals: 1 }), 1)})`, es: `Umbral de aceptación (${signedText(thr, (a) => f(a, { decimals: 1 }), 1)})` } as BiText, tone: 'good' as const },
    ],
    [thr, f],
  );
  return (
    <PlotCard title={title} lane="offline" provenance="real">
      <div className="cdem-ga-chart" data-ga-chart={target}>
        <UPlotChart
          title={title}
          height="fill"
          x={{
            values: ms.map((_, i) => i + 1),
            label: { en: 'Method', es: 'Método' },
            ticks: ms.map((m, i) => ({ value: i + 1, label: methodName(m.id).short })),
            range: [0.5, ms.length + 0.5],
            format: { decimals: 0 },
          }}
          y={{ label: { en: 'Difference against the setting-only line (points)', es: 'Diferencia frente a la recta solo de la abertura (puntos)' }, range: [Math.min(...all) - pad, Math.max(...all) + pad], format: { decimals: 1 } }}
          series={[
            { id: 'diff', label: { en: 'Mean difference', es: 'Diferencia media' }, values: diff, color: '--color-accent', mode: 'points', size: 11 },
            { id: 'lo', label: { en: 'Interval, lower end (2.5th percentile)', es: 'Intervalo, extremo inferior (percentil 2,5)' }, values: lo, color: '--color-accent-2', mode: 'points', size: 6 },
            { id: 'hi', label: { en: 'Interval, upper end (97.5th percentile)', es: 'Intervalo, extremo superior (percentil 97,5)' }, values: hi, color: '--color-warn', mode: 'points', size: 6 },
          ]}
          yMarks={marks}
          solo
          hint={READ_HINT}
          readout={(i) => {
            const c = cells[i];
            const wins = c.blinWins === null ? DASH : `${c.blinWins} ${t('of', 'de')} ${c.n}`;
            return `${pick(methodName(ms[i].id).short, lang)}: ${t('difference', 'diferencia')} ${signed(c.diffPts)} ${t('points', 'puntos')} (${t('95 percent interval', 'intervalo de 95 por ciento')} ${interval(c, signed, t('to', 'a'))}); ${t('the setting-only line better on', 'la recta solo de la abertura mejor en')} ${wins} ${t('surveys', 'muestreos')}`;
          }}
        />
      </div>
    </PlotCard>
  );
}

/** One table: the wrapper restacks it on a phone (the .cdem-vt rules of workbench.css) and nothing scrolls sideways. */
function Card({ title, children }: { title: BiText; children: ReactNode }) {
  return (
    <PlotCard title={title} lane="offline" provenance="real">
      <div className="cdem-vt cdem-ga-table">{children}</div>
    </PlotCard>
  );
}

function ErrorTable({ model }: { model: GaModel }) {
  const t = useT();
  const lang = useShellLang();
  const { num, signed } = useNums();
  const to = t('to', 'a');
  const head = (target: GaTarget) => [
    `${pick(TARGET_SHORT[target], lang)}: ${t('error (%)', 'error (%)')}`,
    `${pick(TARGET_SHORT[target], lang)}: ${t('difference against the setting-only line, points (95 % interval)', 'diferencia frente a la recta solo de la abertura, puntos (intervalo de 95 %)')}`,
    `${pick(TARGET_SHORT[target], lang)}: ${t('surveys where the setting-only line is better', 'muestreos donde la recta solo de la abertura es mejor')}`,
  ];
  const cols = [t('Method', 'Método'), ...head('tph'), ...head('kW'), t('Verdict by the written rule', 'Veredicto por la regla escrita')];
  return (
    <Card title={{ en: 'Held-out error of each method beside the setting-only line', es: 'Error reservado de cada método junto a la recta solo de la abertura' }}>
      <p className="cdem-vt-summary">
        {t(
          `Mean absolute percentage error of each method on the ${model.n} surveys, every fold fitted without the survey it predicts. The difference is the mean over the surveys of the method's error minus the setting-only line's, in percentage points: negative is better than the setting-only line. The interval is the 95 percent percentile bootstrap of that mean.`,
          `Error porcentual absoluto medio de cada método en los ${model.n} muestreos, con cada pliegue ajustado sin el muestreo que predice. La diferencia es la media sobre los muestreos del error del método menos el de la recta solo de la abertura, en puntos porcentuales: negativa es mejor que la recta solo de la abertura. El intervalo es el bootstrap percentil de 95 por ciento de esa media.`,
        )}
      </p>
      <div className="cdem-tablewrap">
        <table className="caos-table" data-state="ready" data-ga-table="errors">
          <thead>
            <tr>
              {cols.map((c, i) => (
                <th key={c} className={i === 0 ? 'cdem-ga-point' : undefined}>
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr data-ga-row="B_lin">
              <th scope="row" className="cdem-ga-point">
                {t('The setting-only line, which knows only the setting', 'La recta solo de la abertura, que solo conoce la abertura')}
              </th>
              {GA_TARGETS.flatMap((target, k) => [
                <td key={`${target}-e`} data-label={cols[1 + 3 * k]}>
                  {num(model.reference[target])}
                </td>,
                <td key={`${target}-d`} data-label={cols[2 + 3 * k]} colSpan={2}>
                  {t('the reference', 'la referencia')}
                </td>,
              ])}
              <td data-label={cols[7]}>{t('the reference', 'la referencia')}</td>
            </tr>
            {model.judged.map((m) => (
              <tr key={m.id} data-ga-row={m.id}>
                <th scope="row" className="cdem-ga-point">
                  {pick(methodName(m.id).name, lang)}
                </th>
                {GA_TARGETS.flatMap((target, k) => {
                  const c = m.cells[target];
                  return [
                    <td key={`${target}-e`} data-label={cols[1 + 3 * k]}>
                      {num(c.mapePct)}
                    </td>,
                    <td key={`${target}-d`} data-label={cols[2 + 3 * k]}>
                      {signed(c.diffPts)}
                      {c.ci ? ` (${interval(c, signed, to)})` : ''}
                      {c.exploratory ? ` ${t('(for information)', '(solo informativo)')}` : ''}
                    </td>,
                    <td key={`${target}-w`} data-label={cols[3 + 3 * k]}>
                      {c.blinWins === null ? DASH : `${c.blinWins} ${t('of', 'de')} ${c.n}`}
                    </td>,
                  ];
                })}
                <td data-label={cols[7]}>{m.verdict ? pick(VERDICT_WORD[m.verdict] ?? { en: m.verdict, es: m.verdict }, lang) : DASH}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function ConditionsTable({ model }: { model: GaModel }) {
  const t = useT();
  const lang = useShellLang();
  const { num, signed } = useNums();
  const cols = [t('Method', 'Método'), t('Target', 'Magnitud'), t('Condition', 'Condición'), t('Reads', 'Lee'), t('Required', 'Exigido'), t('Result', 'Resultado')];
  const shown = (v: number | null, id: string): string => {
    const c = conditionOf(id);
    return c.signed ? signed(v, c.decimals) : num(v, c.decimals);
  };
  return (
    <Card title={{ en: 'The written rule, condition by condition', es: 'La regla escrita, condición por condición' }}>
      <p className="cdem-vt-summary">
        {t(
          'Each condition of the rule on each target, with the number the document reads there and the threshold it is held to. A method is accepted only when every condition of the targets that count is met; a target the document reports for information carries no part of the verdict.',
          'Cada condición de la regla en cada magnitud, con el número que el documento lee allí y el umbral al que se le exige. Un método se acepta solo cuando se cumplen todas las condiciones de las magnitudes que cuentan; una magnitud que el documento informa solo como dato no forma parte del veredicto.',
        )}
      </p>
      <div className="cdem-tablewrap">
        <table className="caos-table" data-state="ready" data-ga-table="conditions">
          <thead>
            <tr>
              {cols.map((c, i) => (
                <th key={c} className={i === 0 ? 'cdem-ga-point' : undefined}>
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {model.judged.flatMap((m) =>
              GA_TARGETS.flatMap((target) =>
                gaConditionRows(m, target, model.rules).map((r) => {
                  const info = m.cells[target].exploratory;
                  return (
                    <tr key={`${m.id}-${target}-${r.id}`} data-ga-condition={r.id} data-ga-met={r.met === null ? 'unknown' : String(r.met)}>
                      <th scope="row" className="cdem-ga-point">
                        {pick(methodName(m.id).short, lang)}
                      </th>
                      <td data-label={cols[1]} className="caos-col-text">
                        {pick(TARGET_SHORT[target], lang)}
                        {info ? ` ${t('(for information)', '(solo informativo)')}` : ''}
                      </td>
                      <td data-label={cols[2]} className="caos-col-text">{pick(conditionOf(r.id).label, lang)}</td>
                      <td data-label={cols[3]}>{shown(r.value, r.id)}</td>
                      <td data-label={cols[4]}>{r.op === null || r.threshold === null ? DASH : `${pick(OP[r.op], lang)} ${shown(r.threshold, r.id)}`}</td>
                      <td data-label={cols[5]}>{r.met === null ? DASH : r.met ? t('met', 'cumplida') : t('not met', 'no cumplida')}</td>
                    </tr>
                  );
                }),
              ),
            )}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function StackTable({ model }: { model: GaModel }) {
  const t = useT();
  const lang = useShellLang();
  const { num } = useNums();
  const stack = model.judged.find((m) => m.stack !== null);
  if (!stack?.stack) return null;
  const cols = [t('Target', 'Magnitud'), t('Member', 'Miembro'), t('Held-out error (%)', 'Error reservado (%)'), t('Mean weight', 'Peso medio')];
  return (
    <Card title={{ en: 'The nested stack: its members and weights', es: 'El apilamiento anidado: sus miembros y pesos' }}>
      <p className="cdem-vt-summary">
        {t(
          'The weights are chosen inside each fold by the inner leave-one-out log predictive density; the table gives each member refit on the same folds and the weight averaged over the folds. The weights move a great deal from fold to fold (the largest L1 distance between two folds is in the conditions above).',
          'Los pesos se eligen dentro de cada pliegue por la densidad predictiva logarítmica de la validación interna dejando uno fuera; la tabla da cada miembro reajustado en los mismos pliegues y el peso promediado sobre los pliegues. Los pesos cambian mucho de un pliegue a otro (la mayor distancia L1 entre dos pliegues está en las condiciones de arriba).',
        )}
      </p>
      <div className="cdem-tablewrap">
        <table className="caos-table" data-state="ready" data-ga-table="stack">
          <thead>
            <tr>
              {cols.map((c, i) => (
                <th key={c} className={i === 0 ? 'cdem-ga-point' : undefined}>
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {GA_TARGETS.flatMap((target) =>
              stack.stack![target].members.map((mem) => (
                <tr key={`${target}-${mem.id}`} data-ga-member={mem.id}>
                  <th scope="row" className="cdem-ga-point">
                    {pick(TARGET_SHORT[target], lang)}
                  </th>
                  <td data-label={cols[1]} className="caos-col-text">{pick(memberName(mem.id), lang)}</td>
                  <td data-label={cols[2]}>{num(mem.mapePct)}</td>
                  <td data-label={cols[3]}>{num(mem.weight)}</td>
                </tr>
              )),
            )}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function Exploratory({ model }: { model: GaModel }) {
  const t = useT();
  const lang = useShellLang();
  const { num, signed } = useNums();
  const ex = model.exploratory;
  if (!ex) {
    const note = model.crusherbayes.note;
    return (
      <p className="cdem-ga-note" data-ga-crusherbayes-note="">
        {note ? pick(note, lang) : t('The stack with CrusherBayes as a member is not part of this build.', 'El apilamiento con CrusherBayes como miembro no forma parte de esta versión.')}
      </p>
    );
  }
  const cols = [t('Target', 'Magnitud'), t('Error (%)', 'Error (%)'), t('Difference against the setting-only line, points (95 % interval)', 'Diferencia frente a la recta solo de la abertura, puntos (intervalo de 95 %)'), t('Surveys where the setting-only line is better', 'Muestreos donde la recta solo de la abertura es mejor')];
  return (
    <div className="cdem-ga-exploratory" data-ga-exploratory="">
      <PlotCard title={{ en: 'Exploratory, not judged: the stack with CrusherBayes', es: 'Exploratorio, no se juzga: el apilamiento con CrusherBayes' }} lane="offline" provenance="real">
        <div className="cdem-vt cdem-ga-table">
          <p className="cdem-vt-summary">
            {t(
              'This variant is reported for information and is not judged: it carries no verdict and is outside the counts above. Its CrusherBayes member predicted each training survey from a posterior fitted on the other nine surveys, the held-out one among them, so its weights and its prediction read the survey it is asked about.',
              'Esta variante se informa solo como dato y no se juzga: no lleva veredicto y queda fuera de los conteos de arriba. Su miembro CrusherBayes predijo cada muestreo de entrenamiento con un posterior ajustado en los otros nueve muestreos, el reservado entre ellos, así que sus pesos y su predicción leen el muestreo por el que se pregunta.',
            )}
          </p>
          <div className="cdem-tablewrap">
            <table className="caos-table" data-state="ready" data-ga-table="exploratory">
              <thead>
                <tr>
                  {cols.map((c, i) => (
                    <th key={c} className={i === 0 ? 'cdem-ga-point' : undefined}>
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {GA_TARGETS.map((target) => {
                  const c = ex.cells[target];
                  return (
                    <tr key={target} data-ga-exploratory-row={target}>
                      <th scope="row" className="cdem-ga-point">
                        {pick(TARGET_SHORT[target], lang)}
                      </th>
                      <td data-label={cols[1]}>{num(c.mapePct)}</td>
                      <td data-label={cols[2]}>
                        {signed(c.diffPts)}
                        {c.ci ? ` (${interval(c, signed, t('to', 'a'))})` : ''}
                      </td>
                      <td data-label={cols[3]}>{c.blinWins === null ? DASH : `${c.blinWins} ${t('of', 'de')} ${c.n}`}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <Quote>{ex.label}</Quote>
          <Quote lead={{ en: 'Why it is not judged, in the document\'s words:', es: 'Por qué no se juzga, en palabras del documento (en inglés):' }}>{ex.basis}</Quote>
        </div>
      </PlotCard>
    </div>
  );
}

/** The section's body for a loaded document, or the state of the document that is not there. */
export function GapAView({ subspace }: { subspace: Loaded<Hp500Subspace> }) {
  const t = useT();
  const model = useMemo(() => (subspace.state === 'ready' ? gaModel(subspace.data) : null), [subspace]);
  const note = <ReadinessNote ids={['hp500-subspace']} />;
  if (subspace.state !== 'ready' || !model) {
    return (
      <div className="cdem-ga" data-ga-state={subspace.state}>
        <Pending of={subspace} wait={{ en: 'Loading the held-out test of the three methods', es: 'Cargando la prueba reservada de los tres métodos' }} />
        {note}
      </div>
    );
  }
  return (
    <div className="cdem-ga" data-ga-state="ready">
      {note}
      <VerdictCard model={model} />
      <ViewsRow>
        {GA_TARGETS.map((target) => (
          <DiffChart key={target} model={model} target={target} />
        ))}
      </ViewsRow>
      <p className="caos-plot-note" data-ga-chart-note="">
        {t(
          'Each point is the mean paired difference against the setting-only line and the two small marks are the ends of its 95 percent interval. The zero line is the setting-only line; the lower line is the acceptance threshold of the written rule for the two methods judged against the setting-only line. The stack is judged by another rule (its margin over its best member and the stability of its weights), so the threshold does not apply to it.',
          'Cada punto es la diferencia media pareada frente a la recta solo de la abertura y las dos marcas pequeñas son los extremos de su intervalo de 95 por ciento. La línea de cero es la recta solo de la abertura; la línea inferior es el umbral de aceptación de la regla escrita para los dos métodos que se juzgan frente a la recta solo de la abertura. El apilamiento se juzga por otra regla (su margen sobre su mejor miembro y la estabilidad de sus pesos), así que el umbral no se aplica a él.',
        )}
      </p>
      <ErrorTable model={model} />
      <ConditionsTable model={model} />
      <StackTable model={model} />
      <Exploratory model={model} />
      <Quote lead={{ en: 'The fold design, in the document\'s words:', es: 'El diseño de los pliegues, en palabras del documento (en inglés):' }}>{model.folds}</Quote>
    </div>
  );
}

/** The Gap A section of the Benchmark page. */
export function GapA() {
  const { subspace } = useBench();
  return (
    <DocSection title={{ en: 'Three reparameterisations of the engine against the setting-only line', es: 'Tres reparametrizaciones del motor frente a la recta solo de la abertura' }} refs={['rocha2024']}>
      <P
        en={
          <>
            On the ten industrial surveys of the source paper <Cite id="rocha2024" /> the held-out line to beat is the setting-only line, a line on the closed-side setting alone. Three candidates were tested against it under the same strict leave-one-survey-out folds, with accept and kill rules written before the run: the engine with its stiff directions free, the engine with a scale and two discrepancy scalars, and a nested stack of the setting-only line, a line on the setting and the feed f80, and the engine. The result is negative and is shown as it is: for each method the held-out error beside the setting-only line&apos;s, the paired difference with its interval, every condition of the rule, and why the rule killed it.
          </>
        }
        es={
          <>
            En los diez muestreos industriales del artículo fuente <Cite id="rocha2024" /> la línea reservada que hay que superar es la recta solo de la abertura, una recta solo de la abertura de lado cerrado. Se probaron tres candidatos frente a ella con los mismos pliegues estrictos dejando un muestreo fuera, con reglas de aceptación y descarte escritas antes de correr: el motor con sus direcciones rígidas libres, el motor con una escala y dos escalares de discrepancia, y un apilamiento anidado de la recta solo de la abertura, una recta en la abertura y el f80 de alimentación, y el motor. El resultado es negativo y se muestra tal cual: para cada método el error reservado junto al de la recta solo de la abertura, la diferencia pareada con su intervalo, cada condición de la regla y por qué la regla lo descartó.
          </>
        }
      />
      <GapAView subspace={subspace} />
    </DocSection>
  );
}

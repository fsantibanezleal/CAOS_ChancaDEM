// The jaw tests with a varied feed on the Benchmark: which method predicts the product of a test nobody showed it, under two ways of holding
// tests out, and whether the feed-dependent operator met the rule written before the run. Every number is read at run time from
// jaw-tests/study.json through the pure functions of jawTestsModel.ts (JT-011, JT-012). A missing document shows the reason of its row and
// nothing else. Predictions the product does not run are labelled stored; the ablations and the left-out test stand apart and are never ranked.
import { BarChart, Cite, DocSection, PlotCard, Verdict, ViewsRow, pick, useFormat, useShellLang, type BiText } from '@fasl-work/caos-app-shell';
import { UPlotChart } from '@fasl-work/caos-app-shell/chart';
import { useState, type ReactNode } from 'react';
import type { Loaded } from '../../api/artifacts';
import type { JawTestsStudy, Text } from '../../lib/contract.types';
import { ReadinessNote } from '../../readiness/ReadinessNote';
import { useT } from '../bi';
import { DASH } from './gapAModel';
import {
  JT_HELD_OUT,
  JT_OVERSIZE_MM,
  JT_PROTOCOLS,
  JT_REMOVES,
  jtClosing,
  jtComparison,
  jtDefault,
  jtErrorPlot,
  jtLeftOut,
  jtRows,
  jtSigned,
  jtTest,
  jtVerdict,
  type JtChoice,
  type JtMethodId,
  type JtNum,
  type JtProtocol,
  type JtRow,
} from './jawTestsModel';
import { Pending, useBench } from './shared';
import '../../workbench/workbench.css';

const STORED: Text = { en: 'Stored predictions, not run by this product', es: 'Predicciones guardadas, no las ejecuta este producto' };
const ROLE: Record<JtRow['role'], Text> = {
  proposed: { en: 'Proposed', es: 'Propuesto' },
  alternative: { en: 'Alternative', es: 'Alternativa' },
  ablation: { en: 'Operator without one part', es: 'Operador sin una parte' },
};
const BEST: Text = { en: 'best alternative', es: 'mejor alternativa' };

function useNum(): JtNum {
  const f = useFormat();
  return (v, decimals) => f(v, { decimals });
}

/** One table in the verdict table's restacking card: on a phone each row is a block and nothing scrolls sideways. */
function Card({ title, summary, children }: { title: BiText; summary?: string; children: ReactNode }) {
  return (
    <PlotCard title={title} lane="offline" provenance="real">
      <div className="cdem-vt cdem-jt-table">
        {summary ? <p className="cdem-vt-summary">{summary}</p> : null}
        <div className="cdem-tablewrap">{children}</div>
      </div>
    </PlotCard>
  );
}

/** A header row; the columns whose indexes are in `text` are text columns and align like their cells. */
function Head({ cols, text }: { cols: string[]; text: number[] }) {
  return (
    <thead>
      <tr>
        {cols.map((c, i) => (
          <th key={c} scope="col" className={text.includes(i) ? 'caos-col-text' : undefined}>
            {c}
          </th>
        ))}
      </tr>
    </thead>
  );
}

function Intro({ doc }: { doc: JawTestsStudy }) {
  const t = useT();
  const all = doc.tests.length + 1;
  const sieves = doc.sieves_mm.length;
  const stored = doc.methods.some((m) => m.run !== 'here');
  return (
    <>
      <p>
        {t('These are ', 'Son ')}
        {all}
        {t(' open laboratory tests of one granite in one jaw crusher at one setting, published by Bortnowski, Ozdoba and Król ', ' ensayos de laboratorio abiertos de un granito en una chancadora de mandíbula con un solo reglaje, publicados por Bortnowski, Ozdoba y Król ')}
        <Cite id="bortnowski2026" />
        {t(' with their data ', ' con sus datos ')}
        <Cite id="bortnowski2026data" />
        {t(` under ${doc.source.license}. What varies is the size distribution of the feed. `, ` bajo licencia ${doc.source.license}. Lo que cambia es la distribución de tamaños de la alimentación. `)}
        {t(
          `A prediction is judged on the cumulative passing at ${sieves} sieves of a test the method never saw, and the rule that judges the proposed operator was written before any fit.`,
          `Una predicción se juzga por el pasante acumulado en ${sieves} tamices de un ensayo que el método nunca vio, y la regla que juzga al operador propuesto se escribió antes de cualquier ajuste.`,
        )}
      </p>
      <p>
        {t('The operator builds on the breakage matrix, in which the product adds up what each feed class gives ', 'El operador parte de la matriz de fractura, en la que el producto suma lo que entrega cada clase de la alimentación ')}
        <Cite id="broadbent1956" />
        {t(', and adds a term for the interaction between classes ', ', y agrega un término para la interacción entre clases ')}
        <Cite id="bilgili2012" />
        {t('.', '.')}
        {stored ? (
          <>
            {t(' One of the methods is a pretrained tabular model ', ' Uno de los métodos es un modelo tabular preentrenado ')}
            <Cite id="hollmann2025" />
            {t('.', '.')}
          </>
        ) : null}
      </p>
    </>
  );
}

function VerdictCard({ doc }: { doc: JawTestsStudy }) {
  const t = useT();
  const lang = useShellLang();
  const v = jtVerdict(doc, useNum());
  return (
    <div data-jt-outcome={doc.outcome.product.outcome}>
      <Verdict title={{ en: 'Outcome of the rule written before the run', es: 'Resultado de la regla escrita antes de correr' }} tone={v.tone} verdict={v.headline}>
        <ul className="cdem-jt-clauses">
          {v.clauses.map((c) => (
            <li key={c.id} className="cdem-jt-clause" data-jt-clause={c.id} data-jt-met={String(c.met)}>
              <span className="cdem-jt-statement">{pick(c.statement, lang)}</span>
              <span className="cdem-jt-met">{c.met ? t('met', 'se cumple') : t('not met', 'no se cumple')}</span>
              <span className="cdem-jt-value">
                {pick(c.value, lang)}; {t('required', 'exigido')}: {pick(c.required, lang)}
              </span>
            </li>
          ))}
        </ul>
        <p className="cdem-jt-note" data-jt-energy="">
          {pick(v.energy, lang)}
        </p>
      </Verdict>
    </div>
  );
}

function ErrorChart({ doc }: { doc: JawTestsStudy }) {
  const plot = jtErrorPlot(doc);
  const name = (p: JtProtocol): BiText => doc.protocols.find((x) => x.id === p)?.name ?? { en: p, es: p };
  const title: BiText = { en: 'Mean error by method, both ways of holding out', es: 'Error medio por método, en las dos formas de dejar fuera' };
  return (
    <PlotCard title={title} lane="offline" provenance="real">
      <div className="cdem-jt-chart" data-jt-chart="errors">
        <BarChart
          title={title}
          axis={{ label: { en: 'Mean error (points of passing)', es: 'Error medio (puntos de pasante)' }, format: { decimals: 1 }, range: plot.range }}
          orientation="horizontal"
          data={plot.series.flatMap((s) =>
            JT_PROTOCOLS.map((p) => ({
              id: `${s.id}-${p}`,
              label: JT_HELD_OUT[p],
              value: p === 'one_out' ? s.oneOut : s.mixtureOut,
              tone: p === 'one_out' ? ('accent' as const) : ('neutral' as const),
              highlight: s.proposed,
              group: { id: s.id, label: s.short },
              format: { decimals: 2 },
            })),
          )}
          legend={[
            { tone: 'accent', label: name('one_out') },
            { tone: 'neutral', label: name('mixture_out') },
          ]}
        />
      </div>
    </PlotCard>
  );
}

/**
 * The reading of one test: the controls, the measured and the predicted product over the sieves, and the test's error and feed. Its state is the
 * chosen test, method and protocol; a choice redraws the chart, the line and the chart's table of values.
 */
export function JawReading({ doc }: { doc: JawTestsStudy }) {
  const t = useT();
  const lang = useShellLang();
  const num = useNum();
  const [chosen, setChosen] = useState<Partial<JtChoice>>({});
  const first = jtDefault(doc);
  const test = doc.tests.some((x) => x.name === chosen.test) ? chosen.test! : first.test;
  const id = doc.methods.some((x) => x.id === chosen.method) ? chosen.method! : first.method;
  const protocol = chosen.protocol ?? first.protocol;
  const r = jtTest(doc, test, id, protocol);
  const m = doc.methods.find((x) => x.id === id)!;
  const stored = m.run !== 'here';
  const title: BiText = { en: 'One test: measured and predicted product', es: 'Un ensayo: producto medido y predicho' };
  const feed = r.feed.map((c) => `${num(c.upper, 1)} mm ${num(c.passing, 1)} %`).join('; ');
  return (
    <PlotCard title={title} lane="offline" provenance="real">
      <div className="cdem-jt-controls">
        <label className="cdem-jt-control">
          {t('Test', 'Ensayo')}
          <select data-jt-control="test" value={test} onChange={(e) => setChosen((c) => ({ ...c, test: e.target.value }))}>
            {doc.tests.map((x) => (
              <option key={x.name} value={x.name}>
                {x.name}
              </option>
            ))}
          </select>
        </label>
        <label className="cdem-jt-control">
          {t('Method', 'Método')}
          <select data-jt-control="method" value={id} onChange={(e) => setChosen((c) => ({ ...c, method: e.target.value as JtMethodId }))}>
            {doc.methods.map((x) => (
              <option key={x.id} value={x.id}>
                {pick(x.name, lang)}
              </option>
            ))}
          </select>
        </label>
        <label className="cdem-jt-control">
          {t('Held out', 'Dejado fuera')}
          <select data-jt-control="protocol" value={protocol} onChange={(e) => setChosen((c) => ({ ...c, protocol: e.target.value as JtProtocol }))}>
            {doc.protocols.map((x) => (
              <option key={x.id} value={x.id}>
                {pick(x.name, lang)}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="cdem-jt-chart" data-jt-chart="reading">
        <UPlotChart
          title={title}
          height={300}
          x={{ values: r.sieves, label: { en: 'Sieve size', es: 'Tamaño de tamiz' }, unit: { en: 'mm', es: 'mm' }, log: true, format: { digits: 3 } }}
          y={{ label: { en: 'Cumulative passing', es: 'Pasante acumulado' }, unit: { en: '%', es: '%' }, range: [0, 100], format: { decimals: 0 } }}
          series={[
            { id: 'measured', label: { en: 'Measured', es: 'Medido' }, values: r.measured, color: '--color-fg', mode: 'points', size: 9 },
            { id: 'predicted', label: { en: `Predicted: ${m.name.en}`, es: `Predicho: ${m.name.es}` }, values: r.predicted, color: '--color-accent' },
          ]}
        />
      </div>
      <p className="cdem-jt-note" data-jt-test-line="">
        {t(
          `Test ${r.name}, ${m.name.en}: error ${num(r.error, 2)} points. Feed D80 ${num(r.d80, 1)} mm; feed passing: ${feed}.`,
          `Ensayo ${r.name}, ${m.name.es}: error ${num(r.error, 2)} puntos. D80 de la alimentación ${num(r.d80, 1)} mm; pasante de la alimentación: ${feed}.`,
        )}
        {stored ? ` ${pick(STORED, lang)}.` : ''}
      </p>
    </PlotCard>
  );
}

function MethodsTable({ doc }: { doc: JawTestsStudy }) {
  const t = useT();
  const lang = useShellLang();
  const num = useNum();
  const rows = jtRows(doc).filter((r) => r.role !== 'ablation');
  const finest = num(doc.sieves_mm[0], 3);
  const cols = [
    t('Method', 'Método'),
    t('Role', 'Papel'),
    t('Error, one test out (points)', 'Error, un ensayo fuera (puntos)'),
    t('Error, one mixture out (points)', 'Error, una mezcla fuera (puntos)'),
    t(`Fines at ${finest} mm, one test / one mixture out (points)`, `Finos en ${finest} mm, un ensayo / una mezcla fuera (puntos)`),
    t(`Over ${JT_OVERSIZE_MM} mm, one test / one mixture out (points)`, `Sobre ${JT_OVERSIZE_MM} mm, un ensayo / una mezcla fuera (puntos)`),
    t('Specific energy, one test / one mixture out (J/kg)', 'Energía específica, un ensayo / una mezcla fuera (J/kg)'),
  ];
  const both = (v: Record<JtProtocol, number | null>, d: number) => (v.one_out === null || v.mixture_out === null ? DASH : `${num(v.one_out, d)} / ${num(v.mixture_out, d)}`);
  return (
    <Card
      title={{ en: 'Every method on tests held out from it', es: 'Cada método en ensayos que se dejaron fuera' }}
      summary={t(
        `Mean over the tests of the absolute difference between predicted and measured. Lower is better. The oversize is the fraction over ${JT_OVERSIZE_MM} mm, as in the paper.`,
        `Media sobre los ensayos de la diferencia absoluta entre lo predicho y lo medido. Menor es mejor. El sobretamaño es la fracción sobre ${JT_OVERSIZE_MM} mm, como en el artículo.`,
      )}
    >
      <table className="caos-table" data-state="ready" data-jt-table="methods">
        <Head cols={cols} text={[0, 1]} />
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} data-jt-method={r.id}>
              <th scope="row" className="caos-col-text">
                {pick(r.name, lang)}
              </th>
              <td data-label={cols[1]} className="caos-col-text">
                {pick(ROLE[r.role], lang)}
                {r.stored ? <span className="cdem-jt-stored">{`. ${pick(STORED, lang)}${r.reference ? `: ${r.reference}` : ''}`}</span> : null}
              </td>
              {JT_PROTOCOLS.map((p, k) => (
                <td key={p} data-label={cols[2 + k]}>
                  {num(r.error[p], 2)}
                  {r.best[p] ? <span className="cdem-jt-best" data-jt-best={p}>{` (${pick(BEST, lang)})`}</span> : null}
                </td>
              ))}
              <td data-label={cols[4]}>{both(r.fines, 2)}</td>
              <td data-label={cols[5]}>{both(r.oversize, 2)}</td>
              <td data-label={cols[6]}>{both(r.energy, 1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function ComparisonTable({ doc }: { doc: JawTestsStudy }) {
  const t = useT();
  const lang = useShellLang();
  const num = useNum();
  const operator = pick(doc.methods.find((m) => m.id === doc.rule.proposed)!.name, lang);
  const cols = [
    t('Held out', 'Dejado fuera'),
    t('Best alternative', 'Mejor alternativa'),
    t('Operator error (points)', 'Error del operador (puntos)'),
    t('Alternative error (points)', 'Error de la alternativa (puntos)'),
    t('Difference (95 % interval)', 'Diferencia (intervalo de 95 %)'),
    t('Tests where the operator is better', 'Ensayos donde el operador es mejor'),
  ];
  return (
    <Card
      title={{ en: 'The operator against the best alternative', es: 'El operador frente a la mejor alternativa' }}
      summary={t(
        `${operator} minus the best alternative, test by test: a negative difference favours the operator. The interval is a bootstrap over the tests.`,
        `${operator} menos la mejor alternativa, ensayo por ensayo: una diferencia negativa favorece al operador. El intervalo es un bootstrap sobre los ensayos.`,
      )}
    >
      <table className="caos-table" data-state="ready" data-jt-table="comparison">
        <Head cols={cols} text={[0, 1]} />
        <tbody>
          {jtComparison(doc).map((c) => (
            <tr key={c.protocol} data-jt-protocol={c.protocol}>
              <th scope="row" className="caos-col-text">
                {pick(c.name, lang)}
              </th>
              <td data-label={cols[1]} className="caos-col-text">
                {pick(c.best.name, lang)}
              </td>
              <td data-label={cols[2]}>{num(c.error, 2)}</td>
              <td data-label={cols[3]}>{num(c.bestError, 2)}</td>
              <td data-label={cols[4]}>{`${jtSigned(c.difference, num, 2)} (${jtSigned(c.interval[0], num, 2)} ${t('to', 'a')} ${jtSigned(c.interval[1], num, 2)})`}</td>
              <td data-label={cols[5]}>{`${c.betterIn} ${t('of', 'de')} ${c.tests}`}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function AblationTable({ doc }: { doc: JawTestsStudy }) {
  const t = useT();
  const lang = useShellLang();
  const num = useNum();
  const rows = jtRows(doc).filter((r) => r.role === 'ablation');
  const cols = [t('Operator variant', 'Variante del operador'), t('Removes', 'Quita'), t('Error, one test out (points)', 'Error, un ensayo fuera (puntos)'), t('Error, one mixture out (points)', 'Error, una mezcla fuera (puntos)')];
  return (
    <Card
      title={{ en: 'The operator without one of its parts', es: 'El operador sin una de sus partes' }}
      summary={t('These variants show what each part of the operator contributes. They are not ranked with the methods.', 'Estas variantes muestran qué aporta cada parte del operador. No se ordenan junto con los métodos.')}
    >
      <table className="caos-table" data-state="ready" data-jt-table="ablations">
        <Head cols={cols} text={[0, 1]} />
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} data-jt-method={r.id}>
              <th scope="row" className="caos-col-text">
                {pick(r.name, lang)}
              </th>
              <td data-label={cols[1]} className="caos-col-text">
                {JT_REMOVES[r.id] ? pick(JT_REMOVES[r.id]!, lang) : DASH}
              </td>
              <td data-label={cols[2]}>{num(r.error.one_out, 2)}</td>
              <td data-label={cols[3]}>{num(r.error.mixture_out, 2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function LeftOut({ doc }: { doc: JawTestsStudy }) {
  const t = useT();
  const lang = useShellLang();
  const num = useNum();
  const l = jtLeftOut(doc);
  const cols = [t('Method', 'Método'), t('Error on the left-out test (points)', 'Error en el ensayo excluido (puntos)')];
  const energy = l.energy === null ? DASH : `${num(l.energy, 1)} J/kg`;
  return (
    <div data-jt-left-out="">
      <Card
        title={{ en: 'The test the authors left out', es: 'El ensayo que los autores excluyeron' }}
        summary={`${t('Test', 'Ensayo')} ${l.name} (D80 ${num(l.d80, 1)} mm, ${t('measured specific energy', 'energía específica medida')} ${energy}). ${pick(l.reason, lang)} ${t('It enters no comparison.', 'No entra en ninguna comparación.')}`}
      >
        <table className="caos-table" data-state="ready" data-jt-table="left-out">
          <Head cols={cols} text={[0]} />
          <tbody>
            {l.errors.map((e) => (
              <tr key={e.id} data-jt-method={e.id}>
                <th scope="row" className="caos-col-text">
                  {pick(e.name, lang)}
                </th>
                <td data-label={cols[1]}>{num(e.error, 2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}

/** The section's body for a loaded document, or the state of the document that is not there. */
export function JawTestsView({ study }: { study: Loaded<JawTestsStudy> }) {
  const lang = useShellLang();
  const t = useT();
  const num = useNum();
  if (study.state !== 'ready') {
    return (
      <div className="cdem-jt" data-jt-state={study.state}>
        <Pending of={study} wait={{ en: 'Loading the jaw-test study', es: 'Cargando el estudio de los ensayos de mandíbula' }} />
        <ReadinessNote ids={['jaw-tests-study']} />
      </div>
    );
  }
  const doc = study.data;
  return (
    <div className="cdem-jt" data-jt-state="ready">
      <ReadinessNote ids={['jaw-tests-study']} />
      <Intro doc={doc} />
      {doc.stored_predictions.included ? null : (
        <p className="cdem-jt-note" data-jt-absent="">
          {t('Not in this build: the predictions of the pretrained tabular model (TabPFN). ', 'No está en esta versión: las predicciones del modelo tabular preentrenado (TabPFN). ')}
          {doc.stored_predictions.reason ? pick(doc.stored_predictions.reason, lang) : ''}
        </p>
      )}
      <VerdictCard doc={doc} />
      <ViewsRow>
        <ErrorChart doc={doc} />
        <JawReading doc={doc} />
      </ViewsRow>
      <MethodsTable doc={doc} />
      <ComparisonTable doc={doc} />
      <AblationTable doc={doc} />
      <LeftOut doc={doc} />
      <p className="cdem-jt-note" data-jt-closing="">
        {pick(jtClosing(doc, num), lang)}
      </p>
    </div>
  );
}

/** The jaw-test section of the Benchmark page. */
export function JawTests() {
  const { jawTests } = useBench();
  return (
    <DocSection
      title={{ en: 'Which method predicts the product of a jaw when the feed changes', es: 'Qué método predice el producto de una mandíbula cuando cambia la alimentación' }}
      refs={['bortnowski2026', 'bortnowski2026data', 'broadbent1956', 'bilgili2012', 'hollmann2025']}
    >
      <JawTestsView study={jawTests} />
    </DocSection>
  );
}

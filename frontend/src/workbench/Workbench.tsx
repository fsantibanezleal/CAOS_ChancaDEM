// The App route (ADR-0016 s9, ADR-0071, ADR-0082): one CaseWorkbench. The rail holds the case picker, the three variants of the
// closed-side setting, the six knobs of the live engine and its live values; the instrument holds the question groups, each opening on
// one stage, the view its catalog row places first (docs/design/SDD.md, Visualization catalog). The replay lane is the committed trace of
// the case; the live lane is the TypeScript engine re-run with the rail's values. The groups are System (the circuit V1, then the
// chamber V2), Product (the gradation V3, then the population balance V5), Performance (the campaign V4 first), Learned and Validation
// (the comparison V6 first), then the Context write-up: six tabs, the most the shell takes (ADR-0071 rule 5). The selection the views
// share (a size class, a stage, a stream, a method, the pass count) is the shell's linked-view store, the hours cursor a second one
// (views/linked.tsx). Focus mode (ADR-0070) is on for every case: the Focus button opens the open group in the full viewport with the
// case, the group and the sub-view kept, and the rail as the parameter column.
import { CaseWorkbench, Knob, Readout, useShellLang, useWorkbenchState, type CaseDef, type RailSection } from '@fasl-work/caos-app-shell';
import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { loadCase, loadHp500Loo, loadIndex, useArtifact, type CaseData } from '../api/artifacts';
import type { CaseIndex, Hp500Loo, Text } from '../lib/contract.types';
import { caseAbsent } from '../readiness/readiness';
import { useReadiness } from '../readiness/useReadiness';
import { SystemGroup } from '../views/chamber';
import { MACHINE_NAME } from '../views/circuit';
import { defaultP80Target } from '../views/campaign';
import { ContextView } from '../views/context';
import { LearnedGroup } from '../views/learned';
import { PerformanceGroup } from '../views/performance';
import { ProductGroup } from '../views/product';
import { ViewContext, provenanceOf, type ViewCtx } from '../views/shared';
import { ValidationGroup } from '../views/validation';
import { bakedOf, BANDED_MACHINE, knobBounds, KNOBS, railMoved, railOf, selectionOf, VARIANTS, type RailValues, type Selection } from './model';
import './workbench.css';

/** The P80 target the URL carries for its case (the story's Operate exit), read once: a positive number, else null. */
export function targetOfUrl(search: string): { caseId: string; mm: number } | null {
  const q = new URLSearchParams(search);
  const mm = Number(q.get('target'));
  const caseId = q.get('case');
  return caseId && Number.isFinite(mm) && mm > 0 ? { caseId, mm } : null;
}

function LiveValues({ sel }: { sel: Selection | null }) {
  const stateKey = useWorkbenchState()?.stateKey;
  const r = sel?.result;
  const prov = sel ? provenanceOf(sel) : 'synthetic';
  return (
    <Readout
      title={{ en: 'Live values', es: 'Valores en vivo' }}
      lane="live"
      provenance={prov}
      dataKey={stateKey}
      items={[
        { label: 'P80', value: r ? r.p80 : null, unit: 'mm', format: { digits: 4 }, hint: { en: 'The size 80 percent of the product passes.', es: 'El tamaño bajo el cual pasa el 80 por ciento del producto.' } },
        { label: { en: 'Reduction ratio', es: 'Reducción' }, value: r ? r.reductionRatio : null, unitless: true, format: { decimals: 2 }, hint: { en: "The model's feed F80 over product P80 (on a real survey the feed is reconstructed from the measured F80).", es: 'El F80 de alimentación del modelo sobre el P80 del producto (en un muestreo real la alimentación se reconstruye desde el F80 medido).' } },
        { label: { en: 'Throughput', es: 'Capacidad' }, value: r ? r.throughputTph : null, unit: 't/h', format: { digits: 4 } },
        { label: { en: 'Power', es: 'Potencia' }, value: r ? r.powerKw : null, unit: 'kW', format: { digits: 4 } },
        { label: { en: 'Specific energy', es: 'Energía' }, value: r ? r.specificEnergyKwhT : null, unit: 'kWh/t', format: { decimals: 2 } },
        // the two inputs of the case that are not knobs: a case is one machine, and the ore's Bond index is the case's
        { label: { en: 'Machine', es: 'Máquina' }, text: sel ? MACHINE_NAME[sel.op.machine] : { en: 'not available', es: 'no disponible' }, hint: { en: 'A case is one machine; the machine is not a knob.', es: 'Un caso es una máquina; la máquina no es una perilla.' } },
        { label: { en: 'Bond work index', es: 'Bond Wi' }, value: sel ? sel.data.manifest.params.ore_wi : null, unit: 'kWh/t', format: { digits: 4 }, hint: { en: 'Energy to grind the ore from a large size to 80 percent passing 100 micrometres.', es: 'Energía para moler el mineral desde un tamaño grande hasta 80 por ciento pasante de 100 micrómetros.' } },
      ]}
    />
  );
}

/** The rail's knobs (BL-049): a memoized group whose props change only with the rail's values, the case's bounds and its lock. The
 * workbench re-renders on every loading state of the page (the index, the case, the readiness document, the held-out set, the model
 * sessions); each re-render handed every knob a new element and a new `onChange`, and React rewrites a controlled input's `name` and
 * `type` attributes on each commit, so the first knob of /app took six re-renders and 23 attribute writes in its first seconds under
 * a 4x CPU throttle, one of them its own (enabled with its value). A gate that waits for the page to be at rest read those writes as
 * motion. Measured by a probe that records the knob's attribute mutations (CHANGELOG 0.17.000). */
type KnobBounds = ReturnType<typeof knobBounds> | null;
export const OperatingKnobs = memo(function OperatingKnobs({ vals, bounds, locked, onSet }: { vals: RailValues | null; bounds: KnobBounds; locked: boolean; onSet: (key: keyof RailValues, v: number) => void }) {
  return (
    <>
      {KNOBS.map((k) => (
        <Knob
          key={k.id}
          id={k.id}
          label={k.label}
          hint={k.hint}
          value={vals ? vals[k.key] : bounds ? bounds[k.key].min : k.min}
          min={bounds ? bounds[k.key].min : k.min}
          max={bounds ? bounds[k.key].max : k.max}
          step={k.step}
          unit={k.unit}
          disabled={!vals || locked}
          onChange={(v) => onSet(k.key, v)}
        />
      ))}
    </>
  );
});

/** What the survey measured: a real case's own values, beside the note that its inputs are not the rail's to change. */
function MeasuredValues({ sel, lang }: { sel: Selection | null; lang: 'en' | 'es' }) {
  const stateKey = useWorkbenchState()?.stateKey;
  const measured = sel?.data.manifest.measured;
  if (!sel || !measured) return null;
  return (
    <>
      <p className="caos-plot-note">
        {lang === 'es' ? 'Las entradas de un muestreo real son medidas: el panel las muestra y no las cambia.' : 'The inputs of a real survey are measured: the rail shows them and does not change them.'}
      </p>
      <Readout
        title={{ en: `Measured, survey ${measured.survey}`, es: `Medido, muestreo ${measured.survey}` }}
        lane="replay"
        provenance="real"
        dataKey={stateKey}
        items={[
          { label: { en: 'Measured feed F80', es: 'F80 medido de la alimentación' }, value: measured.f80_mm, unit: 'mm', format: { digits: 4 } },
          { label: { en: 'Closed-side setting', es: 'Abertura de descarga' }, value: measured.css_mm, unit: 'mm', format: { digits: 4 } },
          { label: { en: 'Throughput', es: 'Capacidad' }, value: measured.feed_tph, unit: 't/h', format: { digits: 4 } },
          { label: { en: 'Power', es: 'Potencia' }, value: measured.power_kw, unit: 'kW', format: { digits: 4 } },
        ]}
      />
    </>
  );
}

export function Workbench() {
  const lang = useShellLang();
  const readiness = useReadiness();
  const index = useArtifact((signal) => loadIndex(signal), []);
  const [caseId, setCaseId] = useState<string | null>(null);
  const selected = caseId ?? (index.state === 'ready' ? index.data.default_case : null);
  const loaded = useArtifact((signal) => (selected ? loadCase(selected, signal) : new Promise<CaseData>(() => undefined)), [selected]);
  const [variant, setVariant] = useState<string>(VARIANTS[0].id);
  const [rail, setRail] = useState<{ caseId: string; vals: RailValues } | null>(null);
  const [target, setTarget] = useState(12);
  const [drift, setDrift] = useState<number | null>(null);
  const urlTarget = useRef(typeof window === 'undefined' ? null : targetOfUrl(window.location.search));

  // A new case starts from its own parameters (the rail shows when they were moved, and resets them), and its target P80 from the one
  // target rule of the App and the story (the case's P80 plus 10 percent), or from the target the URL carries for that case (the story's
  // Operate exit keeps its state), read once.
  const data = loaded.state === 'ready' && loaded.data.manifest.case_id === selected ? loaded.data : null;
  useEffect(() => {
    if (!data) return;
    setRail({ caseId: data.manifest.case_id, vals: railOf(data.manifest.params) });
    const p80 = bakedOf(data.manifest).result.p80;
    // the default case can load before the URL's case is selected: the carried target waits for its own case
    const carried = urlTarget.current && urlTarget.current.caseId === data.manifest.case_id ? urlTarget.current.mm : null;
    if (carried !== null) urlTarget.current = null;
    setTarget(carried ?? (Number.isFinite(p80) ? defaultP80Target(p80) : 12));
  }, [data]);
  const vals = rail && data && rail.caseId === data.manifest.case_id ? rail.vals : null;

  const sel: Selection | null = useMemo(() => (data && vals ? selectionOf(data, vals, variant) : null), [data, vals, variant]);

  const isReal = data?.manifest.real_or_synthetic === 'real';
  // CrusherCal's document is read by a real survey (its measured band) and by a synthetic case of the machine the model family was calibrated on (a lower-bound band).
  const readsLoo = isReal || (data?.manifest.real_or_synthetic === 'synthetic' && data.manifest.params.machine === BANDED_MACHINE);
  const loo = useArtifact<Hp500Loo>((signal) => (index.state === 'ready' && readsLoo ? loadHp500Loo(index.data, signal) : new Promise<Hp500Loo>(() => undefined)), [index.state, readsLoo]);

  // A case the readiness document lists as absent stays in the selector, marked, so its reason can be read.
  const absent = lang === 'es' ? ' (aún no disponible)' : ' (not available yet)';
  const cases: CaseDef[] =
    index.state === 'ready'
      ? index.data.cases.map((c) => ({
          id: c.case_id,
          name: c.title[lang] + (caseAbsent(readiness ?? null, c.case_id, c.manifest_path) ? absent : ''),
          category: c.category[lang],
          kind: c.real_or_synthetic,
        }))
      : [];
  const unavailable: Text | null = index.state === 'unavailable' ? index.reason : loaded.state === 'unavailable' ? loaded.reason : null;
  const moved = !!(data && vals && railMoved(data.manifest.params, vals));
  const locked = !!data?.manifest.params.calibrated;

  const ctx: ViewCtx = {
    sel,
    unavailable,
    index: index.state === 'ready' ? (index.data as CaseIndex) : null,
    loo: readsLoo ? loo : null,
    target,
    setTarget,
    canApplyCss: !!sel && !locked,
    applyCss: (mm) => rail && sel && setRail({ caseId: rail.caseId, vals: { ...rail.vals, cssMm: mm / sel.variant.cssFactor } }),
    drift,
    setDrift,
    pickCase: (id) => {
      setCaseId(id);
      setVariant(VARIANTS[0].id);
    },
  };

  const params = data?.manifest.params;
  const bounds = useMemo(() => (params ? knobBounds(params) : null), [params]);
  // stable across re-renders, so the memoized knobs re-render only when their values, bounds or lock change
  const setKnob = useCallback((key: keyof RailValues, v: number) => setRail((r) => (r ? { caseId: r.caseId, vals: { ...r.vals, [key]: v } } : r)), []);
  const operating = unavailable ? (
    <p className="caos-pending" data-state="unavailable">
      {lang === 'es' ? 'Los parámetros de este caso aún no están disponibles.' : "This case's parameters are not available yet."}
    </p>
  ) : (
    <OperatingKnobs vals={vals} bounds={bounds} locked={locked} onSet={setKnob} />
  );
  const sections: RailSection[] = [
    { id: 'operating', label: { en: 'Inputs', es: 'Entradas' }, content: operating },
    {
      id: 'values',
      label: { en: 'Values', es: 'Valores' },
      content: (
        <>
          {index.state === 'error' && <p role="alert">{index.error}</p>}
          {loaded.state === 'error' && <p role="alert">{loaded.error}</p>}
          <LiveValues sel={sel} />
        </>
      ),
    },
    ...(isReal ? [{ id: 'measured', label: { en: 'Measured', es: 'Medido' }, content: <MeasuredValues sel={sel} lang={lang} /> }] : []),
  ];

  const prov = sel ? provenanceOf(sel) : 'synthetic';
  const manifest = data?.manifest;
  return (
    <ViewContext.Provider value={ctx}>
      <CaseWorkbench
        caseId={selected ?? ''}
        source={manifest?.real_or_synthetic}
        cases={{
          cases,
          selectedId: selected ?? '',
          onSelect: (id) => {
            setCaseId(id);
            setVariant(VARIANTS[0].id);
          },
          layout: 'select',
          deepLink: true,
          modifiedFromId: moved ? selected : null,
          onResetToCanonical: () => data && setRail({ caseId: data.manifest.case_id, vals: railOf(data.manifest.params) }),
        }}
        controls={vals ? { ...vals, target, drift } : {}}
        variants={{
          variants: VARIANTS.map((v) => ({ id: v.id, label: v.label, note: manifest ? v.note(manifest) : undefined, lane: 'live' as const })),
          activeId: variant,
          onSelect: setVariant,
          title: { en: 'Closed-side setting', es: 'Abertura de descarga' },
        }}
        rail={sections}
        railWidth={184}
        tabDensity="compact"
        focus
        groups={[
          { id: 'system', label: { en: 'System', es: 'Sistema' }, lane: 'live', provenance: prov, content: <SystemGroup /> },
          { id: 'product', label: { en: 'Product', es: 'Producto' }, lane: 'live', provenance: prov, content: <ProductGroup /> },
          { id: 'performance', label: { en: 'Performance', es: 'Desempeño' }, lane: 'live', provenance: prov, content: <PerformanceGroup /> },
          { id: 'learned', label: { en: 'Learned', es: 'Aprendido' }, lane: 'live', provenance: prov, content: <LearnedGroup /> },
          { id: 'validation', label: { en: 'Validation', es: 'Validación' }, lane: 'live', provenance: prov, content: <ValidationGroup /> },
        ]}
        context={{ content: <ContextView /> }}
      />
    </ViewContext.Provider>
  );
}

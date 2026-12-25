// The artifact layer (T3): every committed artifact is fetched from a root-absolute URL under the site's base, with
// ?v=VERSION so a new release never reads an old cached file, and must answer JSON: a static host answering a
// missing file with its HTML page would otherwise parse as an error far from the cause (failure classes 2, 9).
import { useEffect, useState } from 'react';
import type { AnomalyModel, CaseIndex, CaseManifest, DemDrawnChamber, DemHistoryMatch, DemRun, DemSeedReplicates, Hp500Backbone, Hp500Comparison, Hp500CrusherBayes, Hp500Loo, Hp500Subspace, JawTestsStudy, ModelMetrics, SurrogateModel, Text, Trace } from '../lib/contract.types';
import { loadReadiness, modelAnswers, rowUnavailable, unavailableRow } from '../readiness/readiness';
import { decodeFrames, type DemFrames, type DemReplay } from '../views/demModel';

export class ArtifactError extends Error {}

/** The readiness document lists this artifact as absent: the view says not available yet, with the reason. */
export class ArtifactUnavailable extends Error {
  constructor(
    readonly path: string,
    readonly reason: Text,
  ) {
    super(`${path}: not available yet (${reason.en})`);
  }
}

/** Throws ArtifactUnavailable when the readiness document marks `path` absent; an unreadable document never does. */
async function requireAvailable(path: string): Promise<void> {
  const row = unavailableRow(await loadReadiness(), path);
  if (!row) return;
  const why = row.reason ?? { en: 'the pipeline did not write it', es: 'el pipeline no lo escribió' };
  throw new ArtifactUnavailable(path, {
    en: `${path} is not available yet: ${why.en}`,
    es: `${path} aún no está disponible: ${why.es}`,
  });
}

const DATA = `${import.meta.env.BASE_URL}data/`;

export async function getJSON<T>(rel: string, signal?: AbortSignal): Promise<T> {
  const url = `${DATA}${rel}?v=${encodeURIComponent(__APP_VERSION__)}`;
  const res = await fetch(url, { signal });
  if (!res.ok) throw new ArtifactError(`${rel}: HTTP ${res.status}`);
  const type = res.headers.get('content-type') ?? '';
  if (!type.includes('json')) throw new ArtifactError(`${rel}: answered ${type || 'no content type'}, not JSON`);
  return (await res.json()) as T;
}

const INDEX_PATH = 'manifests/index.json';

export async function loadIndex(signal?: AbortSignal): Promise<CaseIndex> {
  await requireAvailable(INDEX_PATH);
  return getJSON<CaseIndex>(INDEX_PATH, signal);
}

export async function loadManifest(caseId: string, signal?: AbortSignal): Promise<CaseManifest> {
  const path = `manifests/${caseId}.json`;
  await requireAvailable(path);
  return getJSON<CaseManifest>(path, signal);
}

export interface CaseData {
  manifest: CaseManifest;
  /** The replay of the case; null when the readiness lists it absent (the live lane still runs from the manifest). */
  trace: Trace | null;
  /** Why the trace is absent (bilingual, from the readiness document); null when it is there. */
  traceReason: Text | null;
}

/**
 * A case: its manifest and its trace. A manifest the readiness lists as absent rejects with ArtifactUnavailable; a trace it lists
 * as absent does not (catalog row trace: the live lane runs from the manifest's parameters, the replay views say not available yet).
 */
export async function loadCase(caseId: string, signal?: AbortSignal): Promise<CaseData> {
  const manifest = await loadManifest(caseId, signal);
  try {
    await requireAvailable(manifest.artifact.path);
  } catch (e) {
    if (e instanceof ArtifactUnavailable) return { manifest, trace: null, traceReason: e.reason };
    throw e;
  }
  const trace = await getJSON<Trace>(manifest.artifact.path, signal);
  return { manifest, trace, traceReason: null };
}

/**
 * A document the index declares among its further files (the HP500 documents, the model metrics). One the index does not declare,
 * or the readiness marks missing, rejects with ArtifactUnavailable and its reason: the site never asks for a file it does not hold.
 */
async function loadDeclared<T>(index: CaseIndex, path: string, row: string, signal?: AbortSignal): Promise<T> {
  const missing = rowUnavailable(await loadReadiness(), row);
  if (missing) {
    throw new ArtifactUnavailable(path, {
      en: `${path} is not available yet: ${missing.reason?.en ?? 'the pipeline did not write it'}`,
      es: `${path} aún no está disponible: ${missing.reason?.es ?? 'el pipeline no lo escribió'}`,
    });
  }
  if (!index.files.includes(path)) {
    throw new ArtifactUnavailable(path, {
      en: `${path} is not available yet: the case index of this build does not declare it`,
      es: `${path} aún no está disponible: el índice de casos de esta versión no lo declara`,
    });
  }
  await requireAvailable(path);
  return getJSON<T>(path, signal);
}

export const HP500_LOO_PATH = 'hp500/loo.json';
export const HP500_CRUSHERBAYES_PATH = 'hp500/crusherbayes.json';
export const HP500_BACKBONE_PATH = 'hp500/backbone.json';
export const HP500_COMPARISON_PATH = 'hp500/comparison.json';
export const HP500_SUBSPACE_PATH = 'hp500/subspace.json';
export const JAW_TESTS_STUDY_PATH = 'jaw-tests/study.json';
export const METRICS_PATH = 'model-metrics.json';
export const DEM_RUN_PATH = 'dem/jaw-lab.json';
export const DEM_HISTORY_MATCH_PATH = 'dem/history-match.json';
export const DEM_HISTORY_MATCH_SIZE_LAW_PATH = 'dem/history-match-size-law.json';
export const DEM_SEED_REPLICATES_PATH = 'dem/seed-replicates.json';
export const DEM_DRAWN_CHAMBER_PATH = 'dem/drawn-chamber.json';
export const SURROGATE_PATH = 'models/surrogate.json';
export const ANOMALY_PATH = 'models/psd-ae.json';

/** CrusherCal: the leave-one-survey-out validation of the HP500 backbone, with its predictive bands (catalog row hp500-loo). */
export const loadHp500Loo = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<Hp500Loo>(index, HP500_LOO_PATH, 'hp500-loo', signal);
/** CrusherBayes: the Bayesian calibration of the engine with a structural discrepancy, held out on the ten surveys (catalog row hp500-crusherbayes). */
export const loadHp500CrusherBayes = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<Hp500CrusherBayes>(index, HP500_CRUSHERBAYES_PATH, 'hp500-crusherbayes', signal);
/** The paired comparison of the held-out methods against the recommended one, with its bootstrap interval (catalog row hp500-comparison). */
export const loadHp500Comparison = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<Hp500Comparison>(index, HP500_COMPARISON_PATH, 'hp500-comparison', signal);
/** Three held-out predictors against the setting-only line, with the verdicts of the rules written before the run (catalog row hp500-subspace). */
export const loadHp500Subspace = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<Hp500Subspace>(index, HP500_SUBSPACE_PATH, 'hp500-subspace', signal);
/** The hold-out study of the open jaw tests with a varied feed (catalog row jaw-tests-study); a `partial` row still loads and the section shows its reason. */
export const loadJawTestsStudy = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<JawTestsStudy>(index, JAW_TESTS_STUDY_PATH, 'jaw-tests-study', signal);
/** The calibrated engine on each of the ten HP500 surveys (catalog row hp500-backbone). */
export const loadHp500Backbone = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<Hp500Backbone>(index, HP500_BACKBONE_PATH, 'hp500-backbone', signal);
/** The held-out evaluation of the two model slots (catalog row model-metrics). */
export const loadModelMetrics = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<ModelMetrics>(index, METRICS_PATH, 'model-metrics', signal);

/**
 * The particle-simulation document (catalog row dem-run): the discrete element method on the laboratory jaw crusher at three operating
 * points, beside the measurement and the population balance. A row the readiness says is `partial` or `stale` still loads: the view
 * shows its reason and draws what the document holds; one that is `missing` rejects with the row's reason.
 */
export const loadDemRun = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<DemRun>(index, DEM_RUN_PATH, 'dem-run', signal);

/**
 * The history-matching document (catalog row dem-history-match): the history matching of the laboratory-jaw particle simulation against the
 * measured throughput and net power, and its verdict against the rules written before the runs. A row the readiness says is `stale` still
 * loads; one that is `missing`, or a document the case index does not declare, rejects with the reason.
 */
export const loadDemHistoryMatch = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<DemHistoryMatch>(index, DEM_HISTORY_MATCH_PATH, 'dem-history-match', signal);

/**
 * The size-law study's history-matching document (the same catalog row, contract 1.1.0): the seven parameters and the exponent of the size law of
 * the fracture energy. The section asks for it only when the case index lists it; it rejects like the first one when it cannot be read.
 */
export const loadDemHistoryMatchSizeLaw = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<DemHistoryMatch>(index, DEM_HISTORY_MATCH_SIZE_LAW_PATH, 'dem-history-match', signal);

/** The replicates over seeds of the history matching (catalog row dem-seed-replicates): the same points run again with other seeds, and their readings. */
export const loadDemSeedReplicates = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<DemSeedReplicates>(index, DEM_SEED_REPLICATES_PATH, 'dem-seed-replicates', signal);

/** The runs of the laboratory jaw in the chamber its paper draws (catalog row dem-drawn-chamber): both chambers, every run, the fitted frictions and the energies. */
export const loadDemDrawnChamber = (index: CaseIndex, signal?: AbortSignal) => loadDeclared<DemDrawnChamber>(index, DEM_DRAWN_CHAMBER_PATH, 'dem-drawn-chamber', signal);

/**
 * The replay file of one operating point, as bytes, decoded to frames. The file is named by the document (`replay.file`, under the
 * data root) and must be declared by the case index; it is fetched only when a view asks for its point. A file of a length other than
 * the document's `bytes`, an HTML answer and an error status are refused before any value is decoded (the host's fallback page for a
 * missing file is never read as spheres).
 */
export async function loadDemFrames(index: CaseIndex, replay: DemReplay, signal?: AbortSignal): Promise<DemFrames> {
  const rel = replay.file;
  if (!index.files.includes(rel)) {
    throw new ArtifactUnavailable(rel, { en: `${rel} is not available yet: the case index of this build does not declare it`, es: `${rel} aún no está disponible: el índice de casos de esta versión no lo declara` });
  }
  await requireAvailable(rel);
  const res = await fetch(`${DATA}${rel}?v=${encodeURIComponent(__APP_VERSION__)}`, { signal });
  if (!res.ok) throw new ArtifactError(`${rel}: HTTP ${res.status}`);
  const type = res.headers.get('content-type') ?? '';
  if (type.includes('html') || type.includes('json')) throw new ArtifactError(`${rel}: answered ${type}, not a binary file`);
  const buffer = await res.arrayBuffer();
  if (buffer.byteLength !== replay.bytes) throw new ArtifactError(`${rel}: ${buffer.byteLength} bytes, the document names ${replay.bytes}`);
  return decodeFrames(buffer, replay);
}

/** A model slot: the released model's contract, or the reason the slot's baseline answers instead. */
export type ModelSlot<T> = { answer: 'released'; contract: T } | { answer: 'baseline'; reason: Text };

async function loadSlot<T>(index: CaseIndex, slot: string, path: string, signal?: AbortSignal): Promise<ModelSlot<T>> {
  const doc = await loadReadiness();
  if (modelAnswers(doc, slot) === 'baseline') {
    const row = doc?.contracts.find((c) => c.id === slot);
    return { answer: 'baseline', reason: row?.reason ?? { en: 'the slot has no released model', es: 'la ranura no tiene un modelo publicado' } };
  }
  if (!index.files.includes(path)) {
    return { answer: 'baseline', reason: { en: `the case index of this build does not declare ${path}`, es: `el índice de casos de esta versión no declara ${path}` } };
  }
  try {
    return { answer: 'released', contract: await getJSON<T>(path, signal) };
  } catch (e) {
    if (signal?.aborted) throw e;
    console.warn(`[artifacts] ${String(e)}; the baseline answers`);
    return { answer: 'baseline', reason: { en: `the contract could not be read (${String(e)})`, es: `no se pudo leer el contrato (${String(e)})` } };
  }
}

/** The surrogate's contract (catalog row surrogate-model); the engine answers when the slot is in training or has no contract. */
export const loadSurrogate = (index: CaseIndex, signal?: AbortSignal) => loadSlot<SurrogateModel>(index, 'surrogate-model', SURROGATE_PATH, signal);
/** The autoencoder's contract (catalog row anomaly-model); the envelope gate answers when the slot is in training or has no contract. */
export const loadAnomaly = (index: CaseIndex, signal?: AbortSignal) => loadSlot<AnomalyModel>(index, 'anomaly-model', ANOMALY_PATH, signal);

export interface AbsentCase {
  caseId: string;
  title: Text;
  reason: Text;
}

/**
 * Every case's manifest and trace, for the cross-case pages (Experiments, Benchmark). A case the readiness document
 * lists as absent is not in `cases`: it is in `absent`, with its reason, and the others still load.
 */
export async function loadAllCases(signal?: AbortSignal): Promise<{ index: CaseIndex; cases: CaseData[]; absent: AbsentCase[] }> {
  const index = await loadIndex(signal);
  const settled = await Promise.all(
    index.cases.map((c) =>
      loadCase(c.case_id, signal).then(
        (data) => ({ data }),
        (e: unknown) => {
          if (e instanceof ArtifactUnavailable) return { absent: { caseId: c.case_id, title: c.title, reason: e.reason } };
          throw e;
        },
      ),
    ),
  );
  const cases = settled.flatMap((r) => ('data' in r ? [r.data] : []));
  const absent = settled.flatMap((r) => ('absent' in r ? [r.absent] : []));
  return { index, cases, absent };
}

/** A loaded value with its declared state; views write `data-state` from it, and the gate waits on it. */
export type Loaded<T> =
  | { state: 'loading' }
  | { state: 'ready'; data: T }
  | { state: 'unavailable'; reason: Text }
  | { state: 'error'; error: string };

export function useArtifact<T>(load: (signal: AbortSignal) => Promise<T>, deps: unknown[]): Loaded<T> {
  const [value, setValue] = useState<Loaded<T>>({ state: 'loading' });
  useEffect(() => {
    const ctl = new AbortController();
    setValue({ state: 'loading' });
    load(ctl.signal).then(
      (data) => {
        if (!ctl.signal.aborted) setValue({ state: 'ready', data });
      },
      (e: unknown) => {
        if (ctl.signal.aborted) return;
        if (e instanceof ArtifactUnavailable) {
          setValue({ state: 'unavailable', reason: e.reason });
          return;
        }
        console.error(`[artifacts] ${String(e)}`);
        setValue({ state: 'error', error: String(e) });
      },
    );
    return () => ctl.abort();
    // the caller names the dependencies of its loader
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return value;
}

// T11: the committed artifacts against the web's declared contract, in both directions, types included. The same
// assertions run on two roots: the committed bake (data/derived, when it holds the product's own bake) and the provider
// tree (docs/contracts/fixtures/data/derived). They are the swap test and the consumer test of the catalog rows
// case-index, case-manifest, trace, hp500-backbone, hp500-loo, hp500-comparison, dem-run, surrogate-model, anomaly-model and model-metrics,
// and the consumer side of readiness. A document the root must hold and does not is a failure naming its path, never a pass.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import {
  ANOMALY_MODEL,
  conform,
  DEM_LIMIT_CODES,
  DEM_RUN,
  DEM_DRAWN_CHAMBER,
  DEM_SEED_REPLICATES,
  FLAG_CODES,
  HP500_BACKBONE,
  HP500_COMPARISON,
  HP500_CRUSHERBAYES,
  HP500_LOO,
  INDEX,
  JAW_TESTS_STUDY,
  MANIFEST,
  MODEL_METRICS,
  READINESS,
  SCHEMAS,
  SURROGATE_MODEL,
  TRACE,
  TRACE_SUMMARY,
  UNAVAILABLE,
  type AnomalyModel,
  type CaseIndex,
  type CaseManifest,
  type DemRun,
  type Hp500Backbone,
  type Hp500Comparison,
  type Hp500CrusherBayes,
  type Hp500Loo,
  type ModelMetrics,
  type Readiness,
  type SurrogateModel,
  type Trace,
} from './contract.types';

// the product version, read from VERSION like the build does, never written here
const VERSION = readFileSync(new URL('../../../VERSION', import.meta.url), 'utf8').trim();

const BAKE = new URL('../../../data/derived/', import.meta.url);
const PROVIDER = new URL('../../../docs/contracts/fixtures/data/derived/', import.meta.url);

/**
 * A dem-run document of the shape of 4.0.0 for the tests of the descriptor alone: the provider tree's document with the new keys of the
 * contract written by hand (a copy of one already at 4.0.0 is returned as it is; one at 3.0.0 gains only the keys of 4.0.0, one at 2.0.0
 * those of 3.0.0 and 4.0.0). The tests that read the committed bake and the provider tree as they are (the first of the dem-run tests
 * above) stay red until the real bake of 4.0.0 is committed.
 */
function demNewShape(): DemRun {
  const doc = JSON.parse(readFileSync(new URL('dem/jaw-lab.json', PROVIDER), 'utf8')) as DemRun;
  if (doc.schema === SCHEMAS.demRun) return doc;
  const feedOf = (rate: string | null) => ({
    feed: 'by_level',
    feed_level: 1,
    feed_rate: rate,
    feed_source: 'the feed keeps a level',
    feed_level_source: 'full to the opening',
    feed_rate_source: rate === null ? null : 'Fig. 14a, p. 12',
  });
  const model = (name: string, openSide: number, throwMm: number, rate: string | null = null) => ({
    package_settings: name,
    role: 'the role of the settings',
    contact: { name: 'fig6a', e_star_ore_steel_pa: 3e8, e_star_ore_ore_pa: 2e8, source: 'Fig. 6a, p. 7' },
    retained_load_fraction: 1,
    retained_load_source: 'the package requirement',
    failure_overlap: { value: 0.1, n_tests: 90, per_class: [{ size_class: '63/53', diameter_mm: 57.5, largest: 0.1, median: 0.05 }], source: 'Fig. 6b, p. 7', assumption: 'taken for every size' },
    throw_mm: throwMm,
    open_side_mm: openSide,
    nip_angle_deg: 20,
    ...feedOf(rate),
    time_step_s: 1e-6,
    service_interval_s: 5e-5,
  });
  const raw = doc as unknown as Record<string, unknown> & { points: Array<Record<string, any>>; incomplete: string[] };
  if (raw.schema === 'chancadem.dem.run/v4') return toV5(raw as never) as unknown as DemRun;
  if (raw.schema === 'chancadem.dem.run/v3') return toV5(toV4(raw as never) as never) as unknown as DemRun;
  if (raw.schema === 'chancadem.dem.run/v2') return toV5(toV4(toV3(raw, feedOf, model) as never) as never) as unknown as DemRun;
  raw.schema = 'chancadem.dem.run/v3';
  raw.model = model('single_particle', 17.5, 10);
  raw.second_case = {
    model: model('open_side_from_product', 13.2, 5.7),
    observation: { quantity: 'largest_sieve_with_product', sieve_mm: 13.2, source: 'Fig. 7a, p. 7' },
    read: { open_side_mm: 13.2, throw_mm: 5.7 },
    held_out: ['throughput', 'net_power'],
    informed: ['reduction_ratio'],
  };
  raw.limits = DEM_LIMIT_CODES.map((code) => ({ code, source: `the source of ${code}` }));
  raw.incomplete = raw.incomplete.map((id) => `single_particle/${id}`).sort();
  for (const p of raw.points) {
    Object.assign(p.simulation.breakage, { kept_load: 3, kept_load_energy_j: 1.5, forced_breaks: 2, forced_fines: 1, forced_refused: 0 });
    const { replay: _replay, ...second } = structuredClone(p.simulation);
    p.second_case = second;
    p.verdicts.second_case_vs_measured = structuredClone(p.verdicts.simulation_vs_measured);
    for (const [pair, group] of Object.entries(p.verdicts as Record<string, Record<string, Record<string, unknown>>>)) {
      for (const [q, v] of Object.entries(group)) v.held_out = !(pair === 'second_case_vs_measured' && q === 'reduction_ratio');
    }
  }
  return toV5(toV4(toV3(raw, feedOf, model) as never) as never) as unknown as DemRun;
}

/** The keys of 5.0.0 added by hand to a document of 4.0.2: the names of the cases with the rolling spring, the law of each model and an energy account that closes in every run. */
function toV5(raw: Record<string, any> & { points: Array<Record<string, any>> }): Record<string, unknown> {
  raw.schema = SCHEMAS.demRun;
  for (const m of [raw.model, raw.second_case.model, raw.third_case.model]) {
    Object.assign(m, { package_settings: `${m.package_settings}_spring`, rolling_law: 'spring', rolling_law_source: 'the law of the package' });
  }
  raw.incomplete = (raw.incomplete as string[]).map((r) => r.replace('/', '_spring/')).sort();
  for (const p of raw.points) {
    for (const block of ['simulation', 'second_case', 'third_case']) {
      const kg = Math.max(p[block].mass_passed_kg as number, 1);
      const e = { given_j: 720, returned_j: -40, gravity_j: 20, feed_j: 0, breaks_j: 450, sliding_rock_j: 40, sliding_plates_j: 60, damping_rock_j: 30, damping_plates_j: 20, rolling_rock_j: 50, rolling_plates_j: 45, discharge_j: 1, held_j: 3.9, time_step_j: 0.1, balance_residual_j: 0 };
      const scaled = Object.fromEntries(Object.entries(e).map(([k, v]) => [k, v * kg]));
      p[block].energy = { ...scaled, breaks_by_size: [{ from_mm: 45.2548, to_mm: 64, events: 4, released_j: scaled.breaks_j }] };
    }
  }
  return raw;
}

/** The keys of 4.0.0 added by hand to a document of 3.0.0: what left over the walls and the rate the chamber kept in every block, and the third case's throughput verdict held back where the chamber did not keep up. */
function toV4(raw: Record<string, any> & { points: Array<Record<string, any>> }): Record<string, unknown> {
  raw.schema = 'chancadem.dem.run/v4';
  const band = raw.bands.throughput_relative as number;
  for (const p of raw.points) {
    for (const block of ['simulation', 'second_case', 'third_case']) {
      const b = p[block];
      const ratio = b.feed.rate_kg_h === null || b.throughput_kg_h === null ? null : b.throughput_kg_h / b.feed.rate_kg_h;
      Object.assign(b, { escaped_spheres: 0, escaped_kg: 0, rate_ratio: ratio, kept_up: ratio === null ? null : ratio >= 1 - band });
      for (const a of b.attempts) Object.assign(a, { escaped_spheres: 0, escaped_kg: 0 });
    }
    const t = p.verdicts.third_case_vs_measured.throughput;
    if (t.verdict === 'imposed' && p.third_case.kept_up === false) Object.assign(t, { verdict: 'held_back', basis: 'feed_rate_held_back' });
  }
  return raw;
}

/** The keys of 3.0.0 added by hand to a document of 2.0.0: how each case feeds, the feed of each run, the third case and its verdicts. */
function toV3(
  raw: Record<string, any> & { points: Array<Record<string, any>> },
  feedOf: (rate: string | null) => Record<string, unknown>,
  model: (name: string, openSide: number, throwMm: number, rate?: string | null) => Record<string, unknown>,
): Record<string, unknown> {
  raw.schema = 'chancadem.dem.run/v3';
  Object.assign(raw.model, feedOf(null));
  Object.assign(raw.second_case.model, feedOf(null));
  raw.third_case = {
    model: model('fed_at_measured_rate', raw.model.open_side_mm, raw.model.throw_mm, 'measured'),
    rate_source: 'Fig. 14a, p. 12',
    imposed: ['throughput'],
    held_out: ['net_power', 'reduction_ratio'],
  };
  for (const p of raw.points) {
    for (const block of ['simulation', 'second_case']) Object.assign(p[block], { feed: { level_height_mm: 226.7, rate_kg_h: null }, level_waits: 4 });
    const third = structuredClone(p.second_case);
    third.feed = { level_height_mm: 226.7, rate_kg_h: p.measured.throughput_kg_h.value };
    p.third_case = third;
    const group = structuredClone(p.verdicts.simulation_vs_measured) as Record<string, Record<string, unknown>>;
    for (const [q, v] of Object.entries(group)) v.held_out = q !== 'throughput';
    const t = group.throughput;
    if (t.verdict !== 'not compared') Object.assign(t, { verdict: 'imposed', basis: 'feed_rate_imposed', resolved: null, edge_distance_se: null });
    else if (t.basis !== 'run_incomplete' && t.basis !== 'no_window') t.basis = 'run_incomplete';
    p.verdicts.third_case_vs_measured = group;
  }
  return raw;
}
const catalogUrl = new URL('../../../docs/contracts/catalog.md', import.meta.url);

/** The bake is checked once it is the product's own: until unit U3b-1 bakes it, data/derived still holds the template's example. */
function bakeState(): { run: boolean; why: string } {
  const index = new URL('manifests/index.json', BAKE);
  if (!existsSync(index)) return { run: false, why: 'data/derived/manifests/index.json is absent' };
  const schema = (JSON.parse(readFileSync(index, 'utf8')) as { schema?: string }).schema ?? '';
  return schema === SCHEMAS.index ? { run: true, why: '' } : { run: false, why: `data/derived still holds the template example bake (${schema})` };
}

const roots: Array<[string, URL, boolean, string]> = [
  ['data/derived (the bake)', BAKE, bakeState().run, bakeState().why],
  ['docs/contracts/fixtures/data/derived (the provider)', PROVIDER, true, ''],
];

/** The rows of the `## Contracts` table of the catalog, with their cells by header name. */
function catalogRows(): Array<Record<string, string>> {
  const rows: Array<Record<string, string>> = [];
  let inTable = false;
  let header: string[] = [];
  for (const line of readFileSync(catalogUrl, 'utf8').split(/\r?\n/)) {
    if (line.startsWith('## ')) {
      inTable = line.trim() === '## Contracts';
      continue;
    }
    if (!inTable || !line.startsWith('|')) continue;
    const cells = line.split('|').slice(1, -1).map((c) => c.trim());
    if (cells[0] === 'id') header = cells;
    else if (!/^-+$/.test(cells[0])) rows.push(Object.fromEntries(header.map((h, i) => [h, cells[i]])));
  }
  return rows;
}
const catalogIds = (): string[] => catalogRows().map((r) => r.id);
/** The model slots of the catalog: the rows whose `model io` cell is not `-`. */
const modelSlots = (): string[] => catalogRows().filter((r) => r['model io'] !== '-').map((r) => r.id);

function readFrom(root: URL, rel: string): unknown {
  const url = new URL(rel, root);
  if (!existsSync(url)) throw new Error(`missing committed document: ${fileURLToPath(url)}`);
  return JSON.parse(readFileSync(url, 'utf8'));
}

for (const [label, root, run, why] of roots) {
  describe(`CONTRACT 2: ${label} is exactly what the web declares`, () => {
    if (!run) {
      it.skip(`not checked: ${why}`, () => undefined);
      return;
    }
    const read = (rel: string): unknown => readFrom(root, rel);
    const index = read('manifests/index.json') as CaseIndex;

    it('the index conforms and names a baked default case', () => {
      expect(conform(index, { object: INDEX })).toEqual([]);
      expect(index.schema).toBe(SCHEMAS.index);
      expect(index.n_cases).toBe(index.cases.length);
      expect(index.cases.length).toBeGreaterThan(0);
      const ids = index.cases.map((c) => c.case_id);
      expect(ids).toContain(index.default_case);
      expect(ids).toEqual([...ids].sort());
    });

    it('the files the index declares exist, and name the HP500 documents and the model contracts and graphs', () => {
      for (const rel of index.files) expect(existsSync(new URL(rel, root)), rel).toBe(true);
      for (const rel of ['hp500/backbone.json', 'hp500/loo.json', 'hp500/crusherbayes.json', 'hp500/comparison.json', 'models/surrogate.json', 'models/psd-ae.json']) expect(index.files, rel).toContain(rel);
      if (existsSync(new URL('dem/jaw-lab.json', root))) expect(index.files, 'dem/jaw-lab.json').toContain('dem/jaw-lab.json');
    });

    for (const entry of index.cases) {
      it(`${entry.case_id}: manifest and trace conform`, () => {
        const m = read(entry.manifest_path) as CaseManifest;
        expect(conform(m, { object: MANIFEST })).toEqual([]);
        expect(m.schema).toBe(SCHEMAS.manifest);
        expect(m.case_id).toBe(entry.case_id);
        expect(m.real_or_synthetic).toBe(entry.real_or_synthetic);
        expect(m.lane).toBe(m.gate.lane);
        // models: only catalog model slots (a row with a model io cell), each real or baseline
        expect(Object.keys(m.models).length).toBeGreaterThan(0);
        for (const [slot, which] of Object.entries(m.models)) {
          expect(modelSlots()).toContain(slot);
          expect(['real', 'baseline']).toContain(which);
        }
        // a real case carries its survey and its publication; a synthetic one neither
        expect(m.measured !== undefined).toBe(m.real_or_synthetic === 'real');
        expect(m.source.kind).toBe(m.real_or_synthetic === 'real' ? 'publication' : 'authored');
        const t = read(m.artifact.path) as Trace;
        expect(conform(t, { object: TRACE })).toEqual([]);
        expect(t.schema).toBe(SCHEMAS.trace);
        expect(t.case_id).toBe(entry.case_id);
        expect(m.artifact.trace_schema).toBe(SCHEMAS.trace);
        // the sieve grid has one more edge than it has classes, every gradation has the grid's length
        expect(t.sieve_mm.length).toBe(t.mid_mm.length + 1);
        for (const k of ['feed_passing', 'product_passing'] as const) expect(t[k].length, k).toBe(t.sieve_mm.length);
        for (const k of ['feed_mass', 'product_mass', 'classification'] as const) expect(t[k].length, k).toBe(t.mid_mm.length);
        // each sweep's arrays have one length
        expect(new Set(Object.values(t.speed_sweep).map((a) => a.length)).size).toBe(1);
        expect(new Set(Object.values(t.css_sweep).map((a) => a.length)).size).toBe(1);
        // the artifact bytes are the size of the file
        expect(readFileSync(new URL(m.artifact.path, root)).length).toBe(m.artifact.bytes);
        // the bake enforces the expected ranges; the committed metrics must lie inside them, and the summary equals the metrics
        for (const [metric, [lo, hi]] of Object.entries(m.expect)) {
          expect(m.metrics[metric]).toBeGreaterThanOrEqual(lo - 0.005);
          expect(m.metrics[metric]).toBeLessThanOrEqual(hi + 0.005);
        }
        // every flag is a code the web maps to bilingual text
        for (const f of m.flags) expect(FLAG_CODES).toContain(f);
      });
    }

    it('the HP500 documents conform, ten surveys each, and agree with the real cases', () => {
      const b = read('hp500/backbone.json') as Hp500Backbone;
      const l = read('hp500/loo.json') as Hp500Loo;
      expect(conform(b, { object: HP500_BACKBONE })).toEqual([]);
      expect(conform(l, { object: HP500_LOO })).toEqual([]);
      expect(b.schema).toBe(SCHEMAS.backbone);
      expect(l.schema).toBe(SCHEMAS.loo);
      expect(b.surveys.length).toBe(b.n);
      expect(b.surveys.map((s) => s.n)).toEqual(b.surveys.map((_, i) => i + 1));
      for (const k of ['tph', 'kW', 'p80'] as const) expect(l.loo[k].measured.length, k).toBe(l.n);
      // the band the gauges draw is a half-width of the strict folds: positive for a held-out target
      expect(l.loo.tph.strict.uq.band_halfwidth).toBeGreaterThanOrEqual(0);
      expect(l.loo.kW.strict.uq.band_halfwidth).toBeGreaterThanOrEqual(0);
      // from 1.2.0: the line on both measured targets, Morrell's two variants on power only, each prediction list of n values
      for (const k of ['tph', 'kW'] as const) {
        expect(l.loo[k].strict.B_lin, `${k} B_lin`).toBeDefined();
        expect(l.loo[k].strict.pred.B_lin?.length, `${k} B_lin pred`).toBe(l.n);
      }
      for (const m of ['Morrell', 'Morrell_noload'] as const) {
        expect(l.loo.kW.strict[m], m).toBeDefined();
        expect(l.loo.kW.strict.pred[m]?.length, `${m} pred`).toBe(l.n);
      }
      expect(l.loo.kW.strict.morrell_fit?.m_ic_noload_kwh_t.length).toBe(l.n);
      expect(l.config.morrell?.circuit).toBeDefined();
    });

    it('the CrusherBayes document conforms, ten surveys per target, and its verdict agrees with its own numbers', () => {
      const c = read('hp500/crusherbayes.json') as Hp500CrusherBayes;
      expect(conform(c, { object: HP500_CRUSHERBAYES })).toEqual([]);
      expect(c.schema).toBe(SCHEMAS.crusherbayes);
      for (const k of ['tph', 'kW'] as const) for (const s of ['measured', 'pred_mean', 'lo80', 'hi80'] as const) expect(c.loo[k][s].length, `${k} ${s}`).toBe(c.n);
      // one posterior per held-out survey and one from all ten; all_converged is true exactly when every one is
      expect(c.convergence.folds.length).toBe(c.n + 1);
      expect(c.convergence.all_converged).toBe(c.convergence.folds.every((f) => f.converged));
      const k = c.kill_criterion;
      // the SDD rule: dropped as a predictor only when (a) it neither beats B-lin on power nor M0 on throughput by the margin and (b) a coverage or width fails
      expect(k.verdict).toBe(k.a_holds && k.b_holds ? 'dropped as a predictor' : 'kept');
      expect(k.a_holds).toBe(!k.a_power_beats_blin_by_margin && !k.a_tph_beats_m0_by_margin);
    });

    it('the comparison document conforms, its recommended method is the one the web recommends from hp500-loo and CrusherBayes, and every paired row is against it', () => {
      const c = read('hp500/comparison.json') as Hp500Comparison;
      const l = read('hp500/loo.json') as Hp500Loo;
      expect(conform(c, { object: HP500_COMPARISON })).toEqual([]);
      expect(c.schema).toBe(SCHEMAS.comparison);
      for (const t of ['tph', 'kW'] as const) {
        const block = c.targets[t];
        expect(block.measured).toEqual(l.loo[t].measured);
        const free = block.methods.filter((m) => !m.control).sort((a, b) => a.mape_pct - b.mape_pct);
        expect(block.recommended, t).toBe(free[0].id);
        expect(block.runner_up, t).toBe(free[1].id);
        for (const p of block.paired) {
          expect(p.against).toBe(block.recommended);
          expect(p.ci95[0]).toBeLessThanOrEqual(p.mean_diff_pts);
          expect(p.ci95[1]).toBeGreaterThanOrEqual(p.mean_diff_pts);
        }
      }
      expect(c.crusherbayes.included).toBe(c.targets.kW.methods.some((m) => m.id === 'crusherbayes'));
    });

    it('the particle-simulation document conforms in both directions, follows its own state, and its replay files are the bytes it names', () => {
      const url = new URL('dem/jaw-lab.json', root);
      if (!existsSync(url)) {
        // the provider tree must hold the document; a bake without it is the readiness state missing, and nothing else fails
        expect(root.href, `${fileURLToPath(url)} is absent`).not.toBe(PROVIDER.href);
        return;
      }
      const d = read('dem/jaw-lab.json') as DemRun;
      expect(conform(d, { object: DEM_RUN })).toEqual([]);
      expect(d.schema).toBe(SCHEMAS.demRun);
      expect(d.points.map((p) => p.id)).toEqual(['63-52', '31.5-26.5', '16-13.2']);
      expect(d.state).toBe(d.incomplete.length > 0 ? 'partial' : 'available');
      const stopped = d.points.flatMap((p) =>
        [['single_particle_spring', p.simulation.status], ['open_side_from_product_spring', p.second_case.status], ['fed_at_measured_rate_spring', p.third_case.status]]
          .filter(([, status]) => status !== 'complete')
          .map(([name]) => `${name}/${p.id}`),
      );
      expect(d.incomplete).toEqual(stopped.sort());
      expect(d.model.package_settings).toBe('single_particle_spring');
      expect(d.second_case.model.package_settings).toBe('open_side_from_product_spring');
      expect(d.third_case.model.package_settings).toBe('fed_at_measured_rate_spring');
      expect(d.limits.map((l) => l.code)).toEqual([...DEM_LIMIT_CODES]);
      for (const p of d.points) {
        const r = p.simulation.replay;
        if (r === null) continue;
        const bytes = readFileSync(new URL(r.file, root));
        expect(bytes.length, `${p.id} bytes`).toBe(r.bytes);
        expect(createHash('sha256').update(bytes).digest('hex'), `${p.id} sha256`).toBe(r.sha256);
        expect(r.bytes).toBe(8 * r.spheres);
        expect(index.files).toContain(r.file);
        expect([r.t_s.length, r.stroke.length, r.plate_bottom_x_mm.length, r.plate_bottom_z_mm.length, r.count.length]).toEqual(Array(5).fill(r.frames));
      }
    });

    it('the model contracts conform and name graphs that exist with the bytes they declare', () => {
      const s = read('models/surrogate.json') as SurrogateModel;
      const a = read('models/psd-ae.json') as AnomalyModel;
      expect(conform(s, { object: SURROGATE_MODEL })).toEqual([]);
      expect(conform(a, { object: ANOMALY_MODEL })).toEqual([]);
      expect(s.schema).toBe(SCHEMAS.surrogate);
      expect(a.schema).toBe(SCHEMAS.anomaly);
      expect(s.in_mean.length).toBe(s.input_order.length);
      expect(s.in_std.length).toBe(s.input_order.length);
      for (const k of ['out_log', 'out_mean', 'out_std'] as const) expect(s[k].length, k).toBe(s.output_order.length);
      expect(a.mean.length).toBe(a.feature_order.length);
      expect(a.std.length).toBe(a.feature_order.length);
      for (const g of [s.graphs.float32, s.graphs.int8, a.graph]) expect(readFileSync(new URL(g.path, root)).length, g.path).toBe(g.bytes);
    });

    // The provider tree of unit U3a does not hold model-metrics.json although the catalog row names it, and its index does not
    // declare it: the site then says the metrics are not available yet. A root whose index declares it is checked in full.
    it(index.files.includes('model-metrics.json') ? 'the model metrics conform and score every output of the surrogate' : 'the index does not declare model-metrics.json: the App says the metrics are not available yet', () => {
      if (!index.files.includes('model-metrics.json')) {
        expect(existsSync(new URL('model-metrics.json', root))).toBe(false);
        return;
      }
      const m = read('model-metrics.json') as ModelMetrics;
      expect(conform(m, { object: MODEL_METRICS })).toEqual([]);
      expect(m.schema).toBe(SCHEMAS.metrics);
      const s = read('models/surrogate.json') as SurrogateModel;
      expect(Object.keys(m.surrogate.per_output).sort()).toEqual([...s.output_order].sort());
    });

    it('the readiness document conforms and lists the catalog rows in order', () => {
      const r = read('readiness.json') as Readiness;
      expect(conform(r, { object: READINESS })).toEqual([]);
      expect(r.schema).toBe(SCHEMAS.readiness);
      const expected = catalogIds().filter((id) => id !== 'readiness');
      expect(expected.length).toBeGreaterThan(0);
      expect(r.contracts.map((e) => e.id)).toEqual(expected);
    });
  });
}

describe('CONTRACT 2: the checker', () => {
  it('adversarial: fails on a drifted document: a boolean is not a number, and extra and missing keys are named', () => {
    const problems = conform({ f80_mm: true, p80_mm: 3, extra: 1 }, { object: TRACE_SUMMARY }).join('\n');
    expect(problems).toMatch(/f80_mm: expected a finite number/);
    expect(problems).toMatch(/extra: written by the pipeline, not declared/);
    expect(problems).toMatch(/p50_mm: declared by the web, not written/);
  });
  it('adversarial: a value outside a closed set, a tuple of the wrong length and a union that matches nothing are named', () => {
    expect(conform('warm', { enum: ['choke', 'trickle'] }).join('')).toMatch(/expected one of choke, trickle/);
    expect(conform([1, 2, 3], { tuple: ['number', 'number'] }).join('')).toMatch(/expected 2 values, found 3/);
    expect(conform([1, 'x'], { tuple: ['number', 'number'] }).join('')).toMatch(/\[1\]: expected a finite number/);
    const source = MANIFEST.source;
    expect(conform({ kind: 'authored' }, source)).toEqual([]);
    expect(conform({ kind: 'publication', citation: 'c', doi: 'd', license: 'CC BY 4.0' }, source)).toEqual([]);
    expect(conform({ kind: 'publication', citation: 'c' }, source).join('')).toMatch(/matches none of 2 alternatives/);
    expect(conform('Infinity', TRACE_SUMMARY.cond_estimate)).toEqual([]);
    expect(conform('NaN', TRACE_SUMMARY.cond_estimate).join('')).toMatch(/matches none/);
  });
  it('an optional member may be absent and is checked when present', () => {
    const kind = { object: { a: 'number', b: { optional: 'number' } } } as const;
    expect(conform({ a: 1 }, kind)).toEqual([]);
    expect(conform({ a: 1, b: 2 }, kind)).toEqual([]);
    expect(conform({ a: 1, b: 'x' }, kind).join('')).toMatch(/\.b: expected a finite number/);
    expect(conform({ b: 1 }, kind).join('')).toMatch(/\.a: declared by the web/);
  });
  it('a nullable kind accepts null and still checks a value', () => {
    expect(conform(null, { nullable: 'number' })).toEqual([]);
    expect(conform(2, { nullable: 'number' })).toEqual([]);
    expect(conform('2', { nullable: 'number' }).join('')).toMatch(/expected a finite number/);
  });
  it('the 503 body of the API conforms, and a body without its reason does not', () => {
    const body = { detail: { state: 'missing', reason: { en: 'x', es: 'y' } } };
    expect(conform(body, { object: UNAVAILABLE })).toEqual([]);
    expect(conform({ detail: { state: 'missing' } }, { object: UNAVAILABLE }).join('')).toMatch(/reason: declared by the web/);
  });
  it('the model-metrics descriptor accepts a document written to the schema, and refuses one that lacks an output', () => {
    const output = { r2: 0.99, mape_pct: 1.2, mape_pct_int8: 1.4 };
    const names = ['p80_mm', 'p50_mm', 'p20_mm', 'pass_1', 'pass_4', 'pass_8', 'pass_16', 'pass_32', 'throughput_tph', 'power_kw'];
    const doc = {
      schema: SCHEMAS.metrics,
      engine_version: VERSION,
      surrogate: {
        n_train: 6000,
        n_test: 2000,
        test_seed: 7,
        per_output: Object.fromEntries(names.map((n) => [n, output])),
        p80_monotone_vs_css: true,
        parity: { torch_vs_float32_max_abs: 1e-6, float32_vs_int8_max_abs: 1e-2 },
        note: 'held out',
      },
      anomaly: { n_heldout: 2000, false_alarm_rate: 0.01, n_planted: 200, detection_rate: 0.9, envelope_false_alarm_rate: 0, envelope_detection_rate: 0.5, planted: 'x', note: 'n' },
    };
    expect(conform(doc, { object: MODEL_METRICS })).toEqual([]);
    const lacking = structuredClone(doc) as typeof doc;
    delete (lacking.surrogate.per_output as Record<string, unknown>).power_kw;
    expect(conform(lacking, { object: MODEL_METRICS }).join('')).toMatch(/power_kw: declared by the web, not written/);
  });
  it('the model slots are the catalog rows with a model io cell', () => {
    expect(modelSlots()).toEqual(['surrogate-model', 'anomaly-model']);
  });
  it('adversarial: a CrusherBayes document that lacks a required field, or breaks a type, is refused and the field is named', () => {
    const good = JSON.parse(readFileSync(new URL('hp500/crusherbayes.json', PROVIDER), 'utf8')) as Hp500CrusherBayes;
    expect(conform(good, { object: HP500_CRUSHERBAYES })).toEqual([]);
    const noVerdict = structuredClone(good) as Record<string, unknown>;
    delete (noVerdict.kill_criterion as Record<string, unknown>).verdict;
    expect(conform(noVerdict, { object: HP500_CRUSHERBAYES }).join(' ')).toMatch(/kill_criterion\.verdict: declared by the web, not written/);
    const noConvergence = structuredClone(good) as Record<string, unknown>;
    delete noConvergence.convergence;
    expect(conform(noConvergence, { object: HP500_CRUSHERBAYES }).join(' ')).toMatch(/convergence: declared by the web, not written/);
    const drifted = structuredClone(good);
    (drifted.convergence.folds[0] as Record<string, unknown>).converged = 'yes';
    expect(conform(drifted, { object: HP500_CRUSHERBAYES }).join(' ')).toMatch(/converged/);
    const unknownVerdict = structuredClone(good) as Record<string, unknown>;
    (unknownVerdict.kill_criterion as Record<string, unknown>).verdict = 'maybe';
    expect(conform(unknownVerdict, { object: HP500_CRUSHERBAYES }).join(' ')).toMatch(/expected one of kept, dropped as a predictor/);
  });
  it('adversarial: a comparison document that lacks its runner-up, or carries a paired interval of the wrong shape, is refused', () => {
    const good = JSON.parse(readFileSync(new URL('hp500/comparison.json', PROVIDER), 'utf8')) as Hp500Comparison;
    expect(conform(good, { object: HP500_COMPARISON })).toEqual([]);
    const noRunner = structuredClone(good) as unknown as { targets: { kW: Record<string, unknown> } };
    delete noRunner.targets.kW.runner_up;
    expect(conform(noRunner, { object: HP500_COMPARISON }).join(' ')).toMatch(/runner_up: declared by the web, not written/);
    const badCi = structuredClone(good) as unknown as { targets: { kW: { paired: Array<Record<string, unknown>> } } };
    badCi.targets.kW.paired[0].ci95 = 'wide';
    expect(conform(badCi, { object: HP500_COMPARISON }).join(' ')).toMatch(/ci95/);
  });
  it('the dem-run descriptor holds the closed sets of the schema, both ways: the five limit codes, the nine runs, the settings of the three cases', () => {
    const schema = JSON.parse(readFileSync(new URL('../../../docs/contracts/schemas/dem-run.schema.json', import.meta.url), 'utf8')) as {
      properties: { limits: { prefixItems: Array<{ properties: { code: { const: string } } }> }; incomplete: { items: { enum: string[] } } };
      $defs: { limit: { properties: { code: { enum: string[] } } } };
    };
    expect([...DEM_LIMIT_CODES]).toEqual(schema.properties.limits.prefixItems.map((p) => p.properties.code.const));
    expect([...DEM_LIMIT_CODES].sort()).toEqual([...schema.$defs.limit.properties.code.enum].sort());
    const runs = schema.properties.incomplete.items.enum;
    expect([...runs].sort()).toEqual(runs);
    const descriptor = (DEM_RUN.incomplete as { array: { enum: readonly string[] } }).array.enum;
    expect([...descriptor]).toEqual(runs);
    expect(DEM_RUN.schema.enum).toEqual([SCHEMAS.demRun]);
  });
  it('a dem-run document of the new shape conforms in both directions, and each key the web declares and the pipeline does not write is named', () => {
    const good = demNewShape();
    expect(conform(good, { object: DEM_RUN })).toEqual([]);
    expect(good.schema).toBe(SCHEMAS.demRun);
    for (const key of ['model', 'second_case', 'third_case', 'limits'] as const) {
      const lacking = structuredClone(good) as unknown as Record<string, unknown>;
      delete lacking[key];
      expect(conform(lacking, { object: DEM_RUN }).join(' ')).toMatch(new RegExp(`\\.${key}: declared by the web, not written`));
    }
    const noBlock = structuredClone(good) as unknown as { points: Array<Record<string, unknown>> };
    delete noBlock.points[1].second_case;
    expect(conform(noBlock, { object: DEM_RUN }).join(' ')).toMatch(/points\[1\]\.second_case: declared by the web, not written/);
    const noGroup = structuredClone(good) as unknown as { points: Array<{ verdicts: Record<string, unknown> }> };
    delete noGroup.points[0].verdicts.second_case_vs_measured;
    expect(conform(noGroup, { object: DEM_RUN }).join(' ')).toMatch(/verdicts\.second_case_vs_measured: declared by the web, not written/);
    const noThird = structuredClone(good) as unknown as { points: Array<Record<string, unknown>> };
    delete noThird.points[2].third_case;
    expect(conform(noThird, { object: DEM_RUN }).join(' ')).toMatch(/points\[2\]\.third_case: declared by the web, not written/);
    const noFeed = structuredClone(good) as unknown as { points: Array<{ simulation: Record<string, unknown> }> };
    delete noFeed.points[0].simulation.feed;
    expect(conform(noFeed, { object: DEM_RUN }).join(' ')).toMatch(/points\[0\]\.simulation\.feed: declared by the web, not written/);
    const imposedElsewhere = structuredClone(good);
    (imposedElsewhere.points[0].verdicts.simulation_vs_measured.throughput as { verdict: string }).verdict = 'imposed';
    expect(conform(imposedElsewhere, { object: DEM_RUN }).join(' ')).toMatch(/simulation_vs_measured\.throughput\.verdict: expected one of met/);
    const bandOnImposed = structuredClone(good);
    (bandOnImposed.points[0].verdicts.third_case_vs_measured.throughput as { verdict: string }).verdict = 'met';
    expect(conform(bandOnImposed, { object: DEM_RUN }).join(' ')).toMatch(/third_case_vs_measured\.throughput\.verdict: expected one of imposed/);
  });
  it('adversarial: a dem-run run without its energy account, an account without one of its terms and a rolling law of another name are refused', () => {
    const good = demNewShape();
    expect(conform(good, { object: DEM_RUN })).toEqual([]);
    for (const block of ['simulation', 'second_case', 'third_case'] as const) {
      const none = structuredClone(good) as unknown as { points: Array<Record<string, Record<string, unknown>>> };
      delete none.points[1][block].energy;
      expect(conform(none, { object: DEM_RUN }).join(' ')).toMatch(new RegExp(`points\\[1\\]\\.${block}\\.energy: declared by the web, not written`));
    }
    for (const term of Object.keys(good.points[0].simulation.energy)) {
      const lacking = structuredClone(good) as unknown as { points: Array<{ simulation: { energy: Record<string, unknown> } }> };
      delete lacking.points[0].simulation.energy[term];
      expect(conform(lacking, { object: DEM_RUN }).join(' '), term).toMatch(new RegExp(`energy\\.${term}: declared by the web, not written`));
    }
    const law = structuredClone(good);
    (law.model as { rolling_law: string }).rolling_law = 'constant';
    expect(conform(law, { object: DEM_RUN }).join(' ')).toMatch(/model\.rolling_law: expected one of/);
  });
  it('adversarial: a dem-run verdict without held_out, an unknown limit code, a replay on the second case and a run named by its point alone are refused', () => {
    const good = demNewShape();
    const noHeldOut = structuredClone(good) as unknown as { points: Array<{ verdicts: { simulation_vs_measured: { net_power: Record<string, unknown> } } }> };
    delete noHeldOut.points[2].verdicts.simulation_vs_measured.net_power.held_out;
    expect(conform(noHeldOut, { object: DEM_RUN }).join(' ')).toMatch(/points\[2\]\.verdicts\.simulation_vs_measured\.net_power\.held_out: declared by the web, not written/);
    const heldOutType = structuredClone(good);
    (heldOutType.points[0].verdicts.second_case_vs_measured.reduction_ratio as { held_out: unknown }).held_out = 'no';
    expect(conform(heldOutType, { object: DEM_RUN }).join(' ')).toMatch(/second_case_vs_measured\.reduction_ratio\.held_out: expected a boolean/);
    const code = structuredClone(good) as unknown as { limits: Array<{ code: string }> };
    code.limits[2].code = 'throw_is_vague';
    expect(conform(code, { object: DEM_RUN }).join(' ')).toMatch(/limits\[2\]\.code: expected one of feed_protocol_not_stated/);
    const replay = structuredClone(good) as unknown as { points: Array<{ second_case: Record<string, unknown> }> };
    replay.points[0].second_case.replay = null;
    expect(conform(replay, { object: DEM_RUN }).join(' ')).toMatch(/points\[0\]\.second_case\.replay: written by the pipeline, not declared by the web/);
    const named = structuredClone(good) as unknown as { incomplete: string[] };
    named.incomplete = ['63-52'];
    expect(conform(named, { object: DEM_RUN }).join(' ')).toMatch(/incomplete\[0\]: expected one of fed_at_measured_rate_spring\/16-13.2/);
    const noCounter = structuredClone(good) as unknown as { points: Array<{ second_case: { breakage: Record<string, unknown> } }> };
    delete noCounter.points[0].second_case.breakage.forced_refused;
    expect(conform(noCounter, { object: DEM_RUN }).join(' ')).toMatch(/second_case\.breakage\.forced_refused: declared by the web, not written/);
    const noObservation = structuredClone(good) as unknown as { second_case: { observation: Record<string, unknown> } };
    delete noObservation.second_case.observation.sieve_mm;
    expect(conform(noObservation, { object: DEM_RUN }).join(' ')).toMatch(/second_case\.observation\.sieve_mm: declared by the web, not written/);
  });
  it('adversarial: a dem-run document of 4.0.0 that lacks the escape record or the rate the chamber kept, or writes held_back outside the third case’s throughput, is refused, and the field is named', () => {
    const good = demNewShape();
    expect(conform(good, { object: DEM_RUN })).toEqual([]);
    for (const block of ['simulation', 'second_case', 'third_case'] as const) {
      for (const key of ['escaped_spheres', 'escaped_kg', 'rate_ratio', 'kept_up']) {
        const bad = structuredClone(good) as unknown as { points: Array<Record<string, Record<string, unknown>>> };
        delete bad.points[0][block][key];
        expect(conform(bad, { object: DEM_RUN }).join(' ')).toContain(`points[0].${block}.${key}: declared by the web, not written`);
      }
      const att = structuredClone(good) as unknown as { points: Array<Record<string, { attempts: Array<Record<string, unknown>> }>> };
      delete att.points[0][block].attempts[0].escaped_kg;
      expect(conform(att, { object: DEM_RUN }).join(' ')).toMatch(/attempts\[0\]\.escaped_kg: declared by the web, not written/);
    }
    const kept = structuredClone(good) as unknown as { points: Array<{ third_case: { kept_up: unknown; escaped_spheres: unknown } }> };
    kept.points[1].third_case.kept_up = 'no';
    kept.points[1].third_case.escaped_spheres = 1.5;
    expect(conform(kept, { object: DEM_RUN }).join(' ')).toMatch(/third_case\.kept_up: expected a boolean/);
    expect(conform(kept, { object: DEM_RUN }).join(' ')).toMatch(/third_case\.escaped_spheres: expected an integer/);
    const held = structuredClone(good);
    Object.assign(held.points[0].verdicts.third_case_vs_measured.throughput, { verdict: 'held_back', basis: 'feed_rate_held_back' });
    expect(conform(held, { object: DEM_RUN })).toEqual([]);
    (held.points[0].verdicts.simulation_vs_measured.throughput as { verdict: string }).verdict = 'held_back';
    expect(conform(held, { object: DEM_RUN }).join(' ')).toMatch(/simulation_vs_measured\.throughput\.verdict: expected one of met, not met, not compared/);
  });
  it('adversarial: a dem-run document that lacks a side, breaks a type or an enum, or carries a wall time is refused, and the field is named', () => {
    const good = demNewShape();
    expect(conform(good, { object: DEM_RUN })).toEqual([]);
    const noSide = structuredClone(good) as unknown as { points: Array<Record<string, unknown>> };
    delete noSide.points[0].population_balance;
    expect(conform(noSide, { object: DEM_RUN }).join(' ')).toMatch(/points\[0\]\.population_balance: declared by the web, not written/);
    const badVerdict = structuredClone(good);
    (badVerdict.points[0].verdicts.simulation_vs_measured.throughput as { verdict: string }).verdict = 'maybe';
    expect(conform(badVerdict, { object: DEM_RUN }).join(' ')).toMatch(/expected one of met, not met, not compared/);
    const wall = structuredClone(good) as unknown as { points: Array<{ simulation: Record<string, unknown> }> };
    wall.points[0].simulation.wall_s = 12;
    expect(conform(wall, { object: DEM_RUN }).join(' ')).toMatch(/wall_s: written by the pipeline, not declared by the web/);
    const badType = structuredClone(good) as unknown as { seed: unknown };
    badType.seed = '1';
    expect(conform(badType, { object: DEM_RUN }).join(' ')).toMatch(/seed: expected an integer/);
  });
  it('adversarial: a loo 1.2.0 block with a Morrell score of the wrong type is refused', () => {
    const l = JSON.parse(readFileSync(new URL('hp500/loo.json', PROVIDER), 'utf8')) as Hp500Loo;
    const bad = structuredClone(l);
    (bad.loo.kW.strict.Morrell as Record<string, unknown>).mape_pct = 'x';
    expect(conform(bad, { object: HP500_LOO }).join(' ')).toMatch(/Morrell\.mape_pct: expected a finite number/);
  });
  it('the catalog table is parsed: twenty-two rows, readiness among them', () => {
    expect(catalogIds()).toEqual([
      'params-record',
      'hp500-survey',
      'case-index',
      'case-manifest',
      'trace',
      'hp500-backbone',
      'hp500-loo',
      'hp500-crusherbayes',
      'hp500-comparison',
      'hp500-subspace',
      'surrogate-model',
      'anomaly-model',
      'model-metrics',
      'dem-run',
      'dem-history-match',
      'dem-seed-replicates',
      'dem-drawn-chamber',
      'jaw-test',
      'jaw-tests-external',
      'jaw-tests-study',
      'readiness',
      'api',
    ]);
  });
  it('every consumer test the catalog names for the web exists', () => {
    const named = catalogRows().flatMap((r) => [r['consumer test'], r['swap test']]).flatMap((c) => c.split(', ')).map((c) => c.split('::')[0]).filter((p) => p.startsWith('frontend/'));
    expect(named.length).toBeGreaterThan(0);
    for (const rel of new Set(named)) expect(existsSync(new URL(`../../../${rel}`, import.meta.url)), rel).toBe(true);
  });
});

describe('the replicates over seeds against the descriptor (dem-seed-replicates 1.1.0, DM-065, DM-079)', () => {
  const load = (rel: string) => JSON.parse(readFileSync(new URL(rel, import.meta.url), 'utf8')) as Record<string, unknown>;
  const planted = load('../../../tests/fixtures/dem/seed-replicates-planted.json');
  it('the planted document and the provider tree conform in both directions', () => {
    expect(conform(planted, { object: DEM_SEED_REPLICATES })).toEqual([]);
    expect(conform(load('../../../docs/contracts/fixtures/data/derived/dem/seed-replicates.json'), { object: DEM_SEED_REPLICATES })).toEqual([]);
  });
  it('adversarial: a value of the wrong type, an extra key and an unknown result are refused', () => {
    type Bad = { feeds: { spread: Record<string, unknown>; points: { runs: Record<string, unknown>[] }[] }[]; verdict: Record<string, unknown> };
    const wrong = structuredClone(planted) as unknown as Bad;
    wrong.feeds[1].points[0].runs[0].meets = 'yes';
    expect(conform(wrong, { object: DEM_SEED_REPLICATES }).join(' ')).toContain('meets');
    const extra = structuredClone(planted) as unknown as Bad;
    extra.feeds[0].spread.median = 1;
    expect(conform(extra, { object: DEM_SEED_REPLICATES }).join(' ')).toContain('median');
    const result = structuredClone(planted) as unknown as Bad;
    result.verdict.result = 'accepted';
    expect(conform(result, { object: DEM_SEED_REPLICATES }).join(' ')).toContain('result');
  });
});

describe('the runs in the drawn chamber against the descriptor (dem-drawn-chamber 1.0.0, DM-081)', () => {
  const load = (rel: string) => JSON.parse(readFileSync(new URL(rel, import.meta.url), 'utf8')) as Record<string, unknown>;
  const provider = load('../../../docs/contracts/fixtures/data/derived/dem/drawn-chamber.json');
  it('the committed document and the provider tree conform in both directions', () => {
    expect(conform(provider, { object: DEM_DRAWN_CHAMBER })).toEqual([]);
    expect(conform(load('../../../data/derived/dem/drawn-chamber.json'), { object: DEM_DRAWN_CHAMBER })).toEqual([]);
  });
  it('adversarial: a missing key, a value of the wrong type, an extra key and an unknown result are refused, and the field is named', () => {
    type Bad = { runs: Record<string, unknown>[]; fitted: Record<string, unknown>[]; chamber: Record<string, unknown> };
    const refused = (edit: (d: Bad) => void) => {
      const bad = structuredClone(provider) as unknown as Bad;
      edit(bad);
      return conform(bad, { object: DEM_DRAWN_CHAMBER }).join(' ');
    };
    expect(refused((d) => delete d.runs[0].entry)).toContain('entry');
    expect(refused((d) => (d.runs[0].friction = 'high'))).toContain('friction');
    expect(refused((d) => (d.chamber.note = 1))).toContain('note');
    expect(refused((d) => (d.fitted[0].result = 'accepted'))).toContain('result');
  });
});

describe('the jaw-test study against the descriptor (jaw-tests-study 1.0.0, JT-011)', () => {
  const load = () => JSON.parse(readFileSync(new URL('../../../data/derived/jaw-tests/study.json', import.meta.url), 'utf8')) as Record<string, unknown>;
  it('the committed document and the provider tree conform in both directions', () => {
    expect(load().schema).toBe(SCHEMAS.jawTests);
    expect(conform(load(), { object: JAW_TESTS_STUDY })).toEqual([]);
    const provider = JSON.parse(readFileSync(new URL('jaw-tests/study.json', PROVIDER), 'utf8')) as unknown;
    expect(conform(provider, { object: JAW_TESTS_STUDY })).toEqual([]);
  });
  it('adversarial: a missing key, a wrong type and a key or a value outside the contract are refused, and the field is named', () => {
    type Bad = { methods: Array<Record<string, unknown>>; outcome: { product: Record<string, unknown> }; tests: Array<Record<string, unknown>> };
    const gone = load() as unknown as Bad;
    delete gone.methods[0].role;
    expect(conform(gone, { object: JAW_TESTS_STUDY }).join(' ')).toMatch(/methods\[0\]\.role: declared by the web, not written/);
    const type = load() as unknown as Bad;
    type.tests[0].d80_mm = 'x';
    expect(conform(type, { object: JAW_TESTS_STUDY }).join(' ')).toMatch(/tests\[0\]\.d80_mm: expected a finite number/);
    const extra = load() as unknown as Bad;
    extra.outcome.product.outcome = 'maybe';
    extra.methods[0].score = 1;
    const said = conform(extra, { object: JAW_TESTS_STUDY }).join(' ');
    expect(said).toMatch(/outcome\.product\.outcome: expected one of accepted, not_accepted/);
    expect(said).toMatch(/methods\[0\]\.score: written by the pipeline, not declared by the web/);
  });
});

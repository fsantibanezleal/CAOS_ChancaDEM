// The particle-simulation view (DM-012 to DM-015), rendered as static markup on the provider tree's document and frames: the tab, the three
// callouts with value, unit and state, the stroke cursor shared by the stage's frame label and the per-stroke charts, reduced motion, a run
// that did not complete, the readiness states, and the numbers on the page against the document. The browser half (the canvas, the anchors,
// the stage share, the themes) is measured by the shell's gate on the release build.
import { formatNumber, LinkedViewProvider, runStagedTransition, useLangStore } from '@fasl-work/caos-app-shell';
import { readFileSync } from 'node:fs';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { Loaded } from '../api/artifacts';
import type { DemRun, Readiness } from '../lib/contract.types';
import { toCallout } from './callouts';
import { bareReason, calloutSpecs, windowLabelSide, CATEGORY, ComparisonOverlay, cursorMark, DemBody, DemUnavailable, DemUnreadable, LabNote, StopMark, pointStages, Q, sideOffset, Sources, VerdictTable } from './dem';
import { calloutState, cellOf, comparisonKey, distributionCurves, comparisonReader, comparisonSeries, decodeFrames, feedClassText, frameAt, frameLabelText, nearerSentence, openingCursor, plain, QUANTITY_DECIMALS, runStateText, sizeClassLabels, verdictCounts as productCounts, verdictRows as productRows, type DemFrames, type DemPoint } from './demModel';
import { frameSpheres, stageBounds, stageTransform } from './demModel';
import { calloutTargets, CALLOUT_COLUMN, FramesState, GUTTER, NAMES, panelWidth, plateExtremes, drawReplay, GUTTER_PHONE, replayShapes, routeLeaders, stageColumns, stageRects, sphereTop, TRACK_OFFSETS } from './demReplay';
import { axisNoteProblems, chartOverlapProblems, columnAlignmentProblems, columnWidthProblems, headerAlignProblems, keyGlyphProblems, isReferenceWord, numberBreakProblems, observationRowProblems, readerTableProblems, classContrastProblems, contrast, decimalProblems, labelOverlapProblems, labelShapeProblems, leaderPathProblems, leaderProblems, noValueStripProblems, pathConflicts, nullMarkProblems, stageTimesProblems, stageGeometryProblems, stageShare, stageShareProblems, verdictLayoutProblems } from './dem.rules.mjs';
import { subOfUrl, ViewContext, type ViewCtx } from './shared';
import { ValidationGroup } from './validation';

// The props the view hands the shell's chart, recorded as it renders (the browser half is measured on the built page): the real chart is still rendered.
const shellCharts = vi.hoisted(() => [] as { props: Record<string, unknown> }[]);
vi.mock('@fasl-work/caos-app-shell/chart', async (original) => {
  const real = await original<typeof import('@fasl-work/caos-app-shell/chart')>();
  return {
    ...real,
    UPlotChart: (props: Parameters<typeof real.UPlotChart>[0]) => {
      shellCharts.push({ props: props as unknown as Record<string, unknown> });
      return real.UPlotChart(props);
    },
  };
});

const provider = new URL('../../../docs/contracts/fixtures/data/derived/', import.meta.url);
const run = JSON.parse(readFileSync(new URL('dem/jaw-lab.json', provider), 'utf8')) as DemRun;
// the committed bake's readiness (every particle run complete, the document available); the provider tree's own says the row is served by a fixture
const readiness = JSON.parse(readFileSync(new URL('../../../data/derived/readiness.json', import.meta.url), 'utf8')) as Readiness;
type Mutable<T> = { -readonly [K in keyof T]: Mutable<T[K]> };
const copy = <T,>(v: T): Mutable<T> => JSON.parse(JSON.stringify(v)) as Mutable<T>;
const framesOf = (p: DemPoint): Loaded<DemFrames> => {
  const r = p.simulation.replay!;
  const b = readFileSync(new URL(`dem/${r.file.slice('dem/'.length)}`, provider));
  return { state: 'ready', data: decodeFrames(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer, r) };
};
const QS3 = ['throughput', 'net_power', 'reduction_ratio'] as const;
/** The first point whose run of the product's case completed with a steady window: the tests of a value read it, whatever states the document holds. */
const okPoint = run.points.find((p) => p.simulation.status === 'complete' && p.simulation.window !== null)!;
/** A copy in which the run of point 1 of the product's case did not complete: planted, so no test rests on which run of the bake stopped. */
const stoppedDoc = (): DemRun => plantStop(copy(run), 1, 'simulation') as DemRun;
const setLang = (lang: 'en' | 'es') => {
  Object.assign(useLangStore.getInitialState(), { lang });
  useLangStore.setState({ lang });
};
afterEach(() => setLang('en'));
const en = (v: number, d = 3) => formatNumber(v, 'en', { digits: d });

const ctx: ViewCtx = {
  sel: null,
  unavailable: null,
  index: null,
  loo: null,
  target: 12,
  setTarget: () => undefined,
  canApplyCss: false,
  applyCss: () => undefined,
  drift: null,
  setDrift: () => undefined,
  pickCase: () => undefined,
};
const render = (props: Partial<Parameters<typeof DemBody>[0]> = {}, doc: DemRun = run) => {
  const p = doc.points.find((q) => q.id === (props.initialPoint ?? doc.points[0].id)) ?? doc.points[0];
  return renderToStaticMarkup(
    <ViewContext.Provider value={ctx}>
      <DemBody run={doc} readiness={readiness} frames={framesOf(p)} {...props} />
    </ViewContext.Provider>,
  );
};
const textOf = (html: string) => html.replace(/<!-- -->/g, '').replace(/<\/?q[^>]*>/g, '').replace(/<[^>]+>/g, ' ').replace(/&#x27;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ');

describe('the tab', () => {
  it('Particle simulation is a tab of the Validation group, in both languages, and its deep link names it', () => {
    const html = renderToStaticMarkup(
      <ViewContext.Provider value={ctx}>
        <ValidationGroup />
      </ViewContext.Provider>,
    );
    expect(html).toContain('Particle simulation');
    expect(html).toContain('Methods compared');
    setLang('es');
    const es = renderToStaticMarkup(
      <ViewContext.Provider value={ctx}>
        <ValidationGroup />
      </ViewContext.Provider>,
    );
    expect(es).toContain('Simulación de partículas');
    expect(subOfUrl('?case=S01&view=validation&sub=particles', 'validation', ['compare', 'parity', 'particles'])).toBe('particles');
    expect(subOfUrl('?view=chamber&sub=particles', 'validation', ['compare', 'parity', 'particles'])).toBeUndefined();
    const src = readFileSync(new URL('./validation.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/id: 'particles', label: \{ en: 'Particle simulation', es: 'Simulación de partículas' \}/);
  });
});

describe('DM-012: the view with the provider document', () => {
  it('renders the coarsest feed first, the laboratory machine’s note and the three operating points with their run states in words', () => {
    const html = render();
    expect(html).toContain('data-point="63-52"');
    expect(html).toContain('data-lab-note');
    const text = textOf(html);
    expect(text).toContain('a machine of published tests, not the machine of the case selected in the workbench');
    for (const p of run.points) expect(text).toContain(`${feedClassText(p.feed_class, plain)} mm: ${runStateText(p.simulation, true).en}`);
    expect((html.match(/data-point-choice/g) ?? []).length).toBe(1);
    expect(html).toContain('data-frames="ready"');
  });
  it('is complete in Spanish: the note, the point choice, the controls and the verdict words', () => {
    setLang('es');
    const text = textOf(render());
    expect(text).toContain('no la máquina del caso elegido en el panel');
    for (const p of run.points) expect(text).toContain(`${feedClassText(p.feed_class, numEs)} mm: ${runStateText(p.simulation, true).es}`);
    expect(text).toContain('Reproducir');
    expect(text).toContain('Veredictos');
    expect(text).toContain('No cumple');
    expect(text).toContain('Sin comparar');
    expect(text).not.toMatch(/\bNot met\b/);
  });
  it('three callouts with value, unit and state, read from the document', () => {
    for (const p of run.points) {
      const specs = calloutSpecs(p, plain);
      expect(specs.map((s) => s.id)).toEqual(['throughput', 'net_power', 'p80']);
      for (const s of specs) {
        if (s.value !== null) expect(s.unit.en.length).toBeGreaterThan(0);
        else expect(s.unit.en).toBe('');
        expect(['normal', 'warning', 'alarm', 'inactive']).toContain(s.state);
        expect(s.source.en).toContain(s.id === 'p80' && p.simulation.status !== 'complete' ? 'passed before the stop' : 'Measured');
      }
    }
    const coarse = calloutSpecs(okPoint, plain);
    expect(coarse[0].value).toBe(String(Number(okPoint.simulation.throughput_kg_h!.toPrecision(3))));
    expect(coarse[0].state).toBe(calloutState(verdictState(cellOf(okPoint, 'simulation_vs_measured', 'throughput'))));
    expect(coarse[1].state).toBe(calloutState(verdictState(cellOf(okPoint, 'simulation_vs_measured', 'net_power'))));
    // the shell's callout carries value, unit, state and source for each; a missing value says not available with its reason
    const card = toCallout(calloutSpecs(stoppedDoc().points[1], plain)[0], { x: 0.5, y: 0.5 }, 'en');
    expect(card.value).toBe('not available');
    expect(card.state).toBe('inactive');
    expect((card.source as { en: string }).en).toContain('run incomplete');
    const shown = toCallout(coarse[1], { x: 0.4, y: 0.8 }, 'es');
    expect(shown.value).toBe(coarse[1].value);
    expect((shown.unit as { es: string }).es).toBe('kW');
  });
  it('adversarial: a value or a verdict changed in a copy of the document moves the callout', () => {
    const d = copy(run);
    d.points[0].simulation.net_power_kw = 0.987;
    d.points[0].verdicts.simulation_vs_measured.net_power.verdict = 'not met';
    const specs = calloutSpecs(d.points[0], plain);
    expect(specs[1].value).toBe('0.987');
    expect(specs[1].state).toBe('alarm');
    expect(specs[1].source.en).toContain('Not met');
  });
  it('the takeaway line is the document’s numbers in the problem’s terms', () => {
    const text = textOf(render({ initialPoint: okPoint.id }));
    expect(text).toContain(`At the ${feedClassText(okPoint.feed_class, plain)} mm feed the particle simulation passes ${en(okPoint.simulation.throughput_kg_h!)} kg/h against ${en(okPoint.measured.throughput_kg_h.value)} measured`);
  });
});

describe('DM-013: one stroke cursor for the stage and the charts, and reduced motion', () => {
  it('adversarial: the frame label, the slider and both charts marker follow a planted cursor, for any cursor', () => {
    for (const cursor of [37, 40.5, 70.25, 83]) {
      const html = render({ initialCursor: cursor });
      const p = run.points[0];
      const r = p.simulation.replay!;
      const label = frameLabelText(r, frameAt(r, cursor), (v, o) => formatNumber(v, 'en', o), 'en');
      expect(textOf(html)).toContain(label);
      expect(html).toContain(`data-cursor-stroke="${cursor}"`);
      expect(html).toContain(`data-linked-cursor-position="${cursor}"`);
      expect(html).toContain(`data-frame="${frameAt(r, cursor)}"`);
    }
  });
  it('a cursor chosen on a chart is the stage’s cursor: the page writes both from the one linked-view store of the view', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/useLinkedCursor\(\)/);
    expect(src).toContain('onPick={(stroke) => scrub(cursorOfStrokeIndex(');
    expect(src).toMatch(/onPick=\{pick\}/);
    expect(src).toMatch(/marks=\{marks\}/);
    expect(cursorMark(37.5).x).toBe(37.5);
    const rep = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(rep).toMatch(/useLinkedCursor\(\)/);
    expect(rep).toMatch(/scrub\(next\.cursor\)/);
  });
  it('the view opens at the first stroke of the steady window, and playback never starts by itself', () => {
    const html = render();
    expect(html).toContain(`data-cursor-stroke="${openingCursor(run.points[0])}"`);
    expect(html).toContain('data-playing="false"');
    expect(html).toContain('data-autoplay="false"');
    const src = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/autoStart: false/);
    expect(src).not.toMatch(/autoStart: true/);
    expect(src).not.toMatch(/request\w*Frame/);
  });
  it('adversarial: under reduced motion the play button is off, the note says so and the frame at the cursor is shown', () => {
    const html = render({ reducedMotion: true, initialCursor: 40.5 });
    expect(html).toContain('data-reduced-motion="true"');
    expect(html).toContain('data-playing="false"');
    expect(html).toMatch(/<button[^>]*disabled[^>]*>Play<\/button>/);
    expect(textOf(html)).toContain('Reduced motion is on: the replay does not play; step with the slider or the arrow keys.');
    expect(html).toContain('data-cursor-stroke="40.5"');
    expect(textOf(html)).toContain(frameLabelText(run.points[0].simulation.replay!, frameAt(run.points[0].simulation.replay!, 40.5), (v, o) => formatNumber(v, 'en', o), 'en'));
    const normal = render({ reducedMotion: false });
    expect(normal).toContain('data-reduced-motion="false"');
    expect(normal).not.toMatch(/<button[^>]*disabled[^>]*>Play<\/button>/);
    expect(textOf(normal)).not.toContain('Reduced motion:');
  });
});

describe('DM-012: a point whose run did not complete', () => {
  const sd = stoppedDoc();
  const stoppedId = sd.points[1].id;
  const html = render({ initialPoint: stoppedId }, sd);
  const text = textOf(html);
  it('says at which stroke and why it stopped, with the spheres held and the mass passed, and shows no window statistic', () => {
    expect(html).toContain(`data-point="${stoppedId}"`);
    expect(text).toContain('The run did not complete');
    expect(text).toContain('during stroke 7');
    expect(text).toContain('overlap');
    expect(text).toContain(`${finalAttemptOf(sd.points[1].simulation).held_spheres} spheres held`);
    expect(html).toContain('data-run-status="overlap_error"');
    expect(html).toContain('data-window=""');
    expect(html).not.toContain('data-window-band');
    expect(text).not.toContain('window mean');
    expect(text).toContain('it has no steady window, so it states no throughput, power or reduction ratio to set against the measurement');
  });
  it('its callouts state no throughput or power, and its verdict table says not compared with the basis, never a number or an agreement', () => {
    const specs = calloutSpecs(sd.points[1], plain);
    expect(specs[0].value).toBeNull();
    expect(specs[1].value).toBeNull();
    expect(text).toContain('Not compared');
    expect(text).toContain('the particle run did not complete (it stopped during stroke 7), so it has no steady window');
    expect(text).toContain('no value');
    // the one use of the word is the document's own source of the model (the paper's curve and its table disagree), not a verdict
    expect(text.replace(/does not agree with the stiffness of its Table 3/g, '')).not.toMatch(/agree|agreement/i);
  });
  it('its product distribution is named as the product of the mass passed before the stop', () => {
    expect(text).toContain('The particle run did not complete: its curve is the product of the mass passed before the stop.');
  });
  it('in Spanish the stop and its stroke are said in the reader’s words', () => {
    setLang('es');
    const es = textOf(render({ initialPoint: stoppedId }, sd));
    expect(es).toContain('La corrida no se completó');
    expect(es).toContain('durante el golpe 7');
  });
});

describe('DM-014: the comparison, the distribution, the verdicts and the sources on the page', () => {
  const html = render();
  const text = textOf(html);
  it('three comparison charts of the three points, each with the sentence of every point', () => {
    for (const q of ['throughput', 'net_power', 'p80'] as const) {
      expect(html).toContain(`data-comparison="${q}"`);
      run.points.forEach((_, i) => expect(text).toContain(nearerSentence(run, i, q, (v, o) => formatNumber(v, 'en', o)).en));
    }
    expect(text).toContain(`Shaded: the measurement plus or minus the ${plain(run.bands.throughput_relative * 100, { digits: 2 })} percent band.`);
    expect(text).toContain('a sensitivity band and not a confidence interval');
    expect(text).toContain('No value (the line under the chart):');
  });
  it('a side that states no value is named with its reason, and no sentence of any chart reads as agreement for a verdict that is not met', () => {
    expect(text).toContain('population balance, 63/52 mm: no work index of the ore is published, so the population balance states no net power');
    const bad = copy(run);
    for (const p of bad.points) for (const pair of ['simulation_vs_measured', 'population_balance_vs_measured'] as const) for (const q of ['throughput', 'net_power', 'reduction_ratio'] as const) p.verdicts[pair][q].verdict = 'not met';
    const page = render({}, bad as DemRun);
    // the lists of the product's case: the calibration's lists (data-calibration-sentences) are judged apart, below
    const sentences = [...page.matchAll(/<ul class="cdem-sentences"(?! data-calibration-sentences| data-third-case-sentences)[^>]*>(.*?)<\/ul>/gs)].map((m) => textOf(m[1])).join(' ');
    expect(sentences.length).toBeGreaterThan(500);
    expect(sentences).not.toMatch(/(?<!not )within the band/);
    expect(sentences).not.toMatch(/agree|agreement/i);
    expect(sentences).toContain('not within the band');
  });
  it('the verdict table has the nine rows of the chosen point with the words, the marks and the bands of the document', () => {
    expect((html.match(/data-pair=/g) ?? []).length).toBeGreaterThanOrEqual(9);
    expect(html).toContain(`data-verdict-table="${run.points[0].id}"`);
    expect(text).toContain('Particle simulation against measurement');
    expect(text).toContain('Population balance against particle simulation');
    // the words are those of the verdicts the document holds at the chosen point (no document is assumed to hold a met one there)
    const words = { met: 'Met', 'not met': 'Not met', 'not compared': 'Not compared' } as const;
    const held = new Set((['simulation_vs_measured', 'population_balance_vs_measured', 'population_balance_vs_simulation'] as const)
      .flatMap((pair) => (['throughput', 'net_power', 'reduction_ratio'] as const).map((q) => run.points[0].verdicts[pair][q].verdict)));
    expect(held.size).toBeGreaterThan(0);
    for (const v of held) expect(text).toContain(words[v]);
    expect(text).toContain(`±${plain(run.bands.throughput_relative * 100, { digits: 2 })} %`);
    expect(text).toContain('A verdict that is met is within the band; one that is not met or not compared is outside it or not judged.');
    expect(text).toContain(verdictSummary(run).en);
    expect(html).toMatch(/data-verdict="not-met"/);
    expect(html).toMatch(/data-verdict="not-compared"/);
  });
  it('the sources: each measured value’s figure and page, the package and its version, the seed, and the bands with when they were set', () => {
    const p = run.points[0];
    expect(text).toContain(p.measured.throughput_kg_h.source);
    expect(text).toContain(p.measured.net_power_kw.source);
    expect(text).toContain(p.measured.product_source);
    expect(text).toContain(`${run.package.name} ${run.package.version} (${run.package.backend}); seed ${run.seed}`);
    expect(text).toContain(run.bands.set);
    expect(text).toContain(run.source.doi);
  });
  it('every number on the page follows the document: a value changed in a copy changes the table and the sentences', () => {
    const d = copy(run);
    d.points[0].verdicts.simulation_vs_measured.throughput.first = 1234;
    d.points[0].verdicts.population_balance_vs_measured.reduction_ratio.relative_error = 0.4321;
    const t = textOf(render({}, d as DemRun));
    expect(t).toContain('1,234.0 kg/h');
    expect(t).toContain('+43.2 %');
    expect(text).not.toContain('+43.2 %');
  });
  it('the sides of a point are drawn a little apart on the size axis, simulation to the left, population balance to the right', () => {
    expect(sideOffset('simulation', 2)).toBe(-2);
    expect(sideOffset('population_balance', 2)).toBe(2);
    expect(sideOffset('measurement', 2)).toBe(0);
  });
});

describe('a Spanish page writes no decimal point in the sources', () => {
  it('the sources block holds no digit.digit outside a DOI or a version', () => {
    setLang('es');
    const html = render();
    // the document and the package own English words are quoted blocks (translate=no): everything outside them is the page own text
    const outside = html.replace(/<q [^>]*translate="no"[^>]*>.*?<\/q>/gs, "");
    const block = outside.slice(outside.indexOf("data-sources"));
    const text = textOf(block.slice(0, block.indexOf("</dl>"))).replace(/10\.3390\/\S+/g, "");
    // a version or a section number with two dots is not a decimal (the gate reads it the same way)
    expect((text.match(/\S*\d\.\d\S*/g) ?? []).filter((tok) => !/\d\.\d+\.\d/.test(tok))).toEqual([]);
  });
});

describe('the paper’s own simulation, the scope of the verdicts and the spread wording', () => {
  it('the sources state the paper’s own simulation at the point that has it, with both sources and both differences in numbers, and no agreement', () => {
    const text = textOf(render());
    expect(text).toContain('The paper’s own simulation');
    expect(text).toContain('net power 0.32 kW (text, section 3.2, p. 10), 5.88 percent below the measured value');
    expect(text).toContain('throughput 890 kW'.replace('kW', 'kg/h') + ' (Fig. 14a dashed curve at 57 mm read by eye, not digitised (about 880 to 890), p. 12), 11.4 percent above the measured value');
    expect(text).toContain('Diamond: the paper’s own simulation, as context only; no verdict rests on it.');
  });
  it('the verdict table’s note says the verdicts are about the particle simulation of the package, not about the published study', () => {
    expect(textOf(render())).toContain('The verdicts of this view are about the particle simulation as the package crushdem implements it, not about the published study, whose own simulation is the mark described in the comparison charts.');
    setLang('es');
    expect(textOf(render())).toContain('no al estudio publicado');
  });
  it('a point without it says nothing: no row in its sources', () => {
    for (const id of ['31.5-26.5', '16-13.2']) {
      const html = render({ initialPoint: id });
      const sources = html.slice(html.indexOf('data-sources'));
      expect(sources.slice(0, sources.indexOf('</dl>'))).not.toContain('own simulation');
    }
  });
  it('a document with none anywhere draws no mark note, no sources row and no scope sentence', () => {
    const none = copy(run);
    for (const p of none.points) p.paper_simulation = null;
    const text = textOf(render({}, none as DemRun));
    expect(text).not.toContain('The paper’s own simulation');
    expect(text).not.toContain('Diamond: the paper’s own simulation');
    expect(text).not.toContain('published study');
  });
  it('on a Spanish page the paper’s sources write their numbers with a comma, and its legend entry is Spanish', () => {
    setLang('es');
    const html = render();
    const text = textOf(html);
    expect(text).toContain('La simulación propia del artículo');
    expect(text).toContain('potencia neta 0,32 kW (text, section 3.2, p. 10), 5,88 por ciento por debajo del valor medido');
    const src = readFileSync(new URL('./demModel.ts', import.meta.url), 'utf8');
    expect(src).toContain("es: 'La simulación propia del artículo' }");
  });
  it('the spread of the population balance is named as the ranges King gives for cone crushers, never published ranges of a jaw', () => {
    const text = textOf(render());
    expect(text).toContain('the spread over the ranges King gives for cone crushers');
    expect(text).not.toMatch(/published ranges|published parameter ranges/i);
    setLang('es');
    const es = textOf(render());
    expect(es).toContain('la dispersión sobre los rangos que King da para chancadoras de cono');
    expect(es).not.toMatch(/rangos publicados/i);
  });
  it('the stage carries a magnified inset, framed and labelled, with its own scale bar, that is left out when the stage is too short', () => {
    const src = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(src).toContain('Magnified ${num(mag');
    expect(src).toMatch(/data-scale-bar/);
    expect(src).toContain('showInset = rect.inset.h - insetHead(rect.inset.w) >= INSET_MIN_PX');
    expect(src).toMatch(/inset && 'dem-inset'|'dem-inset'/);
    expect(src).toMatch(/data-label-leaders/);
  });
});

describe('DM-015: the states of the row', () => {
  it('partial: the reason is shown in the reader’s language and what the document holds is drawn', () => {
    const doc = copy(readiness);
    const row = doc.contracts.find((c) => c.id === 'dem-run')!;
    row.state = 'partial';
    row.reason = { en: '2 of 9 particle runs (three cases at three points) did not complete.', es: 'Hay 2 de 9 corridas de partículas (tres casos en tres puntos) sin completar.' };
    const html = render({ readiness: doc as Readiness });
    expect(textOf(html)).toContain('Partial build: 2 of 9 particle runs (three cases at three points) did not complete.');
    expect(html).toContain('data-readiness="partial"');
    expect(html).toContain('data-frames="ready"');
    setLang('es');
    const es = textOf(render({ readiness: doc as Readiness }));
    expect(es).toContain('Versión parcial:');
    expect(es).toContain('2 de 9');
  });
  it('adversarial: a stale bake says so with its reason, and nothing the document does not hold is drawn', () => {
    const doc = copy(readiness);
    const row = doc.contracts.find((c) => c.id === 'dem-run')!;
    row.state = 'stale';
    row.reason = { en: 'the document was baked by an older version.', es: 'el documento lo generó una versión anterior.' };
    const html = render({ readiness: doc as Readiness });
    expect(html).toContain('data-readiness="stale"');
    expect(textOf(html)).toContain('Stale bake: the document was baked by an older version.');
    expect(html).toContain('data-point="63-52"');
  });
  it('available: no note; unknown: the readiness is said unknown, never a silent view', () => {
    const doc = copy(readiness);
    doc.contracts.find((c) => c.id === 'dem-run')!.state = 'available';
    expect(render({ readiness: doc as Readiness })).not.toContain('data-readiness=');
    expect(render({ readiness: null })).toContain('data-readiness="unknown"');
    expect(render({ readiness: undefined })).not.toContain('data-readiness=');
  });
  it('adversarial: a document that is missing says why in both languages and draws nothing', () => {
    const reason = { en: 'the bake was not run for this build.', es: 'no se ejecutó la generación para esta versión.' };
    const en1 = renderToStaticMarkup(<DemUnavailable reason={reason} />);
    expect(en1).toContain('data-state="unavailable"');
    expect(textOf(en1)).toContain('The particle simulation of the laboratory jaw crusher is not available yet: the bake was not run for this build.');
    expect(en1).not.toContain('data-chart');
    setLang('es');
    expect(textOf(renderToStaticMarkup(<DemUnavailable reason={reason} />))).toContain('aún no está disponible: no se ejecutó la generación para esta versión.');
  });
  it('adversarial: a replay file that failed is said in the stage place, with its reason', () => {
    expect(renderToStaticMarkup(<FramesState frames={{ state: 'loading' }} />)).toContain('Loading the particle replay');
    expect(renderToStaticMarkup(<FramesState frames={{ state: 'unavailable', reason: { en: 'the index does not declare it', es: 'el índice no lo declara' } }} />)).toContain('the index does not declare it');
    const failed = renderToStaticMarkup(<FramesState frames={{ state: 'error', error: 'dem/x.bin: 12 bytes, the document names 99' }} />);
    expect(failed).toContain('role="alert"');
    expect(failed).toContain('the document names 99');
    const html = render({ frames: { state: 'error', error: 'boom' } });
    expect(html).not.toContain('data-frames="ready"');
    expect(textOf(html)).toContain('The particle replay could not be read: boom');
  });
  it('the lab note names the machine from the document', () => {
    expect(textOf(renderToStaticMarkup(<LabNote run={run} />))).toContain('This view shows the laboratory jaw crusher of Barrios et al. 2020 (gape 90 mm');
    setLang('es');
    expect(textOf(renderToStaticMarkup(<LabNote run={run} />))).toContain('Esta vista muestra la chancadora de mandíbula de laboratorio de Barrios et al. 2020 (boca 90 mm');
  });
});

describe('the stage: colours, labels and the drawing of a frame', () => {
  it('the section is drawn far to near along y, one circle per sphere of the frame, the plate over the spheres', () => {
    const p = run.points[0];
    const r = p.simulation.replay!;
    const frames = (framesOf(p) as { data: DemFrames }).data;
    const i = frameAt(r, 37);
    const calls: string[] = [];
    let arcs = 0;
    const ctx2d = new Proxy({} as Record<string, unknown>, {
      get: (t, k: string) => (k in t ? t[k] : (..._a: unknown[]) => {
        calls.push(k);
        if (k === 'arc') arcs++;
      }),
      set: (t, k: string, v) => {
        t[k] = v;
        return true;
      },
    }) as unknown as CanvasRenderingContext2D;
    const order = drawReplay(
      ctx2d,
      {
        tf: { scale: 0.5, bounds: { xMin: -60, xMax: 120, zMin: -70, zMax: 540 }, px: (x, z) => ({ x: (x + 60) * 0.5, y: (540 - z) * 0.5 }) },
        geometry: r.geometry,
        plate: { x: r.plate_bottom_x_mm[i], z: r.plate_bottom_z_mm[i] },
        ...plateExtremes(r),
        frames,
        frame: i,
        feedLowMm: p.feed_mm[0],
        palette: ['#1', '#2', '#3', '#4', '#5', '#6'],
        colors: { fg: '#000', subtle: '#111', faint: '#222', accent: '#333', surface: '#444', border: '#555' },
      },
      { width: 200, height: 320 },
    );
    expect(order).toHaveLength(r.count[i]);
    expect(arcs).toBe(r.count[i] + 1);
    const base = frames.offsets[i];
    const ys = order.map((k) => frames.data[(base + k) * 4 + 1]);
    expect(ys).toEqual([...ys].sort((a, b) => a - b));
    expect(calls.indexOf('clearRect')).toBe(0);
  });
  it('the closed and open positions are the extremes of the plate’s bottom edge, at the document’s settings', () => {
    const e = plateExtremes(run.points[0].simulation.replay!);
    expect(e.closed.x).toBeCloseTo(run.settings.css_mm, 6);
    expect(e.open.x).toBeCloseTo(run.settings.oss_mm, 6);
  });
  it('the size panel takes a third of the stage, never less than 130 px nor more than 230', () => {
    expect(panelWidth(300)).toBe(130);
    expect(panelWidth(600)).toBe(216);
    expect(panelWidth(1200)).toBe(230);
    expect(NAMES.en.fixed).toBe('fixed plate');
    expect(NAMES.es.swing).toBe('placa móvil');
  });
  it('the stage’s canvas follows the container’s size and the pixel ratio, and the loop stops on unmount and a hidden tab (the shell’s hook)', () => {
    const src = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/devicePixelRatio/);
    expect(src).toMatch(/usePausedViz/);
    expect(src).toMatch(/SceneCallouts/);
    expect(src).not.toMatch(/setInterval|request\w*Frame/);
    expect(src).toMatch(/placement="header"/);
  });
});

describe('the whole view stays inside the scope of the document', () => {
  it('without a linked-view provider of its own, the view still scopes its cursor to itself (a provider per operating point)', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/<LinkedViewProvider key=\{point\.id\}/);
    expect(typeof LinkedViewProvider).toBe('function');
  });
});

// ----------------------------------------------------------------------------------------------------------------------------------
// The fix round after the independent visual review (B1 to B3, M1 to M5, m1 to m16).
// ----------------------------------------------------------------------------------------------------------------------------------
const css = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
const lightness = (hex: string): number => {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  const y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  return 116 * (y > 0.008856 ? Math.cbrt(y) : 7.787 * y + 16 / 116) - 16;
};
const ramp = (block: RegExp): string[] => {
  const body = css.match(block)![1];
  return [...body.matchAll(/--cdem-size-\d: (#[0-9a-f]{6});/g)].map((m) => m[1]);
};

describe('B1: the verdict table keeps its summary and its verdict in view', () => {
  const html = render();
  const table = html.slice(html.indexOf('data-verdict-table'));
  it('the summary is a paragraph outside the table and its scroller, with the count of verdicts not resolved by the package\u2019s rule', () => {
    const summary = table.slice(table.indexOf('<p class="cdem-vt-summary"'), table.indexOf('</p>', table.indexOf('<p class="cdem-vt-summary"')));
    expect(summary).toContain(verdictSummary(run).en.slice(verdictSummary(run).en.indexOf(' met'), verdictSummary(run).en.indexOf(' not compared')));
    expect(table.indexOf('cdem-vt-summary')).toBeLessThan(table.indexOf('class="cdem-tablewrap"'));
    expect(table).not.toContain('<caption');
  });
  it('the Verdict column comes right after the quantity, and the basis is a line inside the verdict cell, not a column', () => {
    const heads = [...table.slice(0, table.indexOf('</thead>')).matchAll(/<th>(.*?)<\/th>/g)].map((m) => m[1]);
    expect(heads.slice(0, 3)).toEqual(['Comparison', 'Quantity', 'Verdict']);
    expect(heads).not.toContain('Basis');
    const stopped = render({ initialPoint: stoppedDoc().points[1].id }, stoppedDoc());
    const cell = stopped.slice(stopped.indexOf('cdem-vt-verdict'));
    expect(cell.slice(0, cell.indexOf('</td>'))).toContain('class="cdem-basis"');
  });
  it('every cell carries its label for the restacked table, and the stylesheet stacks it below 900 px instead of scrolling', () => {
    expect(table).toContain('data-label="Verdict"');
    expect(css).toMatch(/\.cdem-vt td::before \{\s*content: attr\(data-label\)/);
    expect(css).toMatch(/\.cdem-vt tr,\s*\.cdem-vt th,\s*\.cdem-vt td \{\s*display: block;/);
  });
  it('the verdict card is a row of its own, full width', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/<DistributionCard run=\{run\} point=\{point\} \/>\s*<VerdictCard run=\{run\} point=\{point\} \/>/);
    expect(src).not.toMatch(/<ViewsRow shares=\{\[1, 1\]\}>\s*<DistributionCard/);
  });
});

describe('B2: a side with no value has no mark inside the plotting range', () => {
  const at = (p: { x: number; y: number }) => ({ x: 60 + p.x * 100, y: 300 - p.y * 0.2 });
  const overlay = (q: 'throughput' | 'net_power' | 'p80') => renderToStaticMarkup(<svg><ComparisonOverlay series={comparisonSeries(run, q)} at={at} /></svg>);
  it('adversarial: a side with no value yields no mark inside the plotting range of the rendered overlay: the overlay draws nothing for it, no mark and no text of its own', () => {
    for (const q of ['throughput', 'net_power', 'p80'] as const) {
      const svg = overlay(q);
      expect(svg).not.toContain('data-no-value');
      // the marks are the view's own: one for each value a side states, none for a side with no value (the sides' marks are counted against the table's cells in c8)
      for (const side of ['simulation', 'population_balance', 'second_case', 'third_case'] as const) {
        expect((svg.match(new RegExp(`data-side="${side}"`, 'g')) ?? []).length, `${q} ${side}`).toBe(comparisonSeries(run, q).points.filter((p) => p[side].value !== null).length);
      }
      expect((svg.match(/data-calibration-mark=/g) ?? []).length).toBe(comparisonSeries(run, q).points.filter((p) => p.second_case.value !== null).length + comparisonSeries(run, q).points.filter((p) => p.third_case.value !== null).length);
      expect(svg).not.toContain('<text');
    }
    // the bands and bars of the sides that do state a value are still drawn
    expect((overlay('throughput').match(/data-measurement-band=/g) ?? []).length).toBe(3);
  });
  it('the sides with no value are said in words on a line of their own under the axis title (which stays Feed class), in both languages, and the key has no entry for them', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toContain("label: { en: 'Feed class', es: 'Clase de alimentación' }");
    expect(src).toContain('data-axis-note');
    expect(src).not.toContain("id: 'no-value'");
    expect(src).not.toContain('NoValueStrip');
    expect(textOf(render())).toContain('population balance, 63/52 mm: no work index of the ore is published');
    expect(textOf(render())).toContain('No value (the line under the chart):');
  });
  it('a side with a value keeps its bars: the measurement band, the standard error and the spread are drawn at the feed class position', () => {
    const svg = overlay('throughput');
    expect(svg).toContain('<line');
    const x = (id: string) => Number(svg.match(new RegExp(`data-measurement-band="${id}" x="([\\d.]+)"`))![1]);
    expect(x('63-52')).toBeLessThan(x('31.5-26.5'));
    expect(x('31.5-26.5')).toBeLessThan(x('16-13.2'));
  });
});

describe('B3: the three feed classes are equally spaced categories labelled with their class', () => {
  it('the positions are 1, 2 and 3 with the sides a fixed step apart, so no two labels can meet', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/const pts = series\.points\.map\(\(p, i\) => \(\{ \.\.\.p, c: i \+ 1 \}\)\)/);
    expect(src).toContain('ticks = pts.map((p) => ({ value: p.c, label:');
    expect(src).toMatch(/xRange: \[number, number\] = \[0\.45, 3\.55\]/);
    expect(CATEGORY.dx * 2).toBeLessThan(CATEGORY.half * 2);
    expect(sideOffset('simulation', CATEGORY.dx)).toBeCloseTo(-0.14, 9);
    // the third case stands three steps right of the measurement, inside the class's half of the spacing and inside the x range at the last class
    expect(sideOffset('third_case', CATEGORY.dx)).toBeCloseTo(0.42, 9);
    expect(sideOffset('third_case', CATEGORY.dx)).toBeLessThan(0.5);
    expect(3 + sideOffset('third_case', CATEGORY.dx)).toBeLessThan(3.55);
  });
});

describe('M2: the Spanish page', () => {
  it('feed classes go through the formatter wherever they are written, and the page\u2019s own text holds no decimal point', () => {
    setLang('es');
    const sd = stoppedDoc();
    const html = render({ initialPoint: sd.points[1].id }, sd);
    const text = textOf(html);
    const f = feedClassText(sd.points[1].feed_class, numEs);
    expect(text).toContain(`${f} mm: ${runStateText(sd.points[1].simulation, true).es}`);
    expect(text).toContain(`Con ${f} mm`);
    expect(text).toContain(`Veredictos del punto de ${f} mm`);
    const outside = html.replace(/<q [^>]*translate="no"[^>]*>.*?<\/q>/gs, '').replace(/<[^>]+>/g, ' ').replace(/<!-- -->/g, '');
    // a thousands group ("2.167 kg/h") is not a decimal point; a number that starts with 0. is
    expect((outside.match(/\S*\d\.\d\S*/g) ?? []).filter((tok) => !/\d\.\d+\.\d/.test(tok) && !tok.includes('/min') && !/^[^\d]*[1-9]\d{0,2}(\.\d{3})+(?!\d)/.test(tok))).toEqual([]);
  });
  it('the package\u2019s message and the document\u2019s words are quoted blocks marked as English, verbatim', () => {
    setLang('es');
    const sd = stoppedDoc();
    const html = render({ initialPoint: sd.points[1].id }, sd);
    expect(html).toContain('translate="no" lang="en"');
    expect(html).toMatch(/Mensaje del paquete, en inglés: <q[^>]*translate="no"[^>]*>planted: overlap of 0\.5 of the smaller radius exceeds the limit/);
    const sources = render();
    expect(sources).toContain(`<q class="cdem-quote" translate="no" lang="en">${run.points[0].measured.throughput_kg_h.source}</q>`);
    expect(sources).toContain(`<q class="cdem-quote" translate="no" lang="en">${run.source.license}</q>`);
    expect(renderToStaticMarkup(<Q>3.2</Q>)).toContain('lang="en"');
  });
  it('the machine is named in Spanish with its article in the lab note, and the English note has its article too (m13)', () => {
    setLang('es');
    expect(textOf(render())).toContain('Esta vista muestra la chancadora de mandíbula de laboratorio de Barrios et al. 2020');
  });
  it('no localiser touches a licence name, a section or an equation number (there is none)', () => {
    const src = readFileSync(new URL('./demModel.ts', import.meta.url), 'utf8');
    expect(src).not.toMatch(/localizeNumbers/);
  });
});

describe('M3: colour by meaning', () => {
  it('the size scale is a set of data tokens of the view, ordered in lightness in both themes, and the series of the masses are neutral', () => {
    const dark = ramp(/:root,\s*\[data-theme='dark'\] \{\s*(--cdem-size-0[^}]*)\}/);
    const light = ramp(/\[data-theme='light'\] \{\s*(--cdem-size-0[^}]*)\}/);
    expect(dark).toHaveLength(6);
    expect(light).toHaveLength(6);
    const ld = dark.map(lightness);
    const ll = light.map(lightness);
    for (let i = 1; i < 6; i++) {
      expect(ld[i]).toBeGreaterThan(ld[i - 1] + 5);
      expect(ll[i]).toBeLessThan(ll[i - 1] - 5);
    }
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/id: 'passed'.*color: '--color-fg'/);
    expect(src).toMatch(/id: 'held'.*color: '--color-fg-subtle'/);
    expect(src).not.toMatch(/color: '--color-(good|warn|bad)'/);
    const rep = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(rep).toContain('SIZE_TOKENS.map((t) => resolveToken(t');
    expect(rep).not.toMatch(/--color-step/);
  });
});

describe('M1: the stage', () => {
  it('is the full row, with the replay stage ahead of the series, which dock below it', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src.indexOf('<MainRow')).toBeLessThan(src.indexOf('<SeriesCard'));
    expect(src).not.toMatch(/<ViewsRow shares=\{\[3, 2\]\}>/);
  });
  it('the section is cropped to the highest sphere of the replay, the zone is magnified beside it, and a phone stacks the zone under the panel', () => {
    const p = run.points[0];
    const f = (framesOf(p) as { data: DemFrames }).data;
    const top = sphereTop(f);
    expect(top).toBeGreaterThan(300);
    // the crop reaches the highest sphere even when a fragment is thrown above the hopper's walls (the coarse run fed by level
    // throws one of 5 mm to 639 mm in strokes 11 to 13, CAOS_CrushDEM#22), and stays inside the range the encoding fixes
    expect(top).toBeLessThanOrEqual(p.simulation.replay!.encoding.z_range_mm[1]);
    const wide = stageColumns(1000, 380);
    expect(wide.wide).toBe(true);
    expect(wide.main + wide.inset + wide.panel + 12).toBe(1000);
    expect(wide.inset).toBeGreaterThanOrEqual(200);
    const narrow = stageColumns(340, 400);
    expect(narrow.wide).toBe(false);
    expect(narrow.panel + narrow.inset + 8).toBe(340);
  });
});

describe('M5: a change of operating point is a staged transition, instant under reduced motion', () => {
  it('has three stages, the stage, the series and the rest, each of 200 to 500 ms but the last', async () => {
    const seen: number[] = [];
    const stages = pointStages((n) => seen.push(n));
    expect(stages).toHaveLength(3);
    for (const s of stages.slice(0, 2)) expect(s.durationMs!).toBeGreaterThanOrEqual(200);
    for (const s of stages.slice(0, 2)) expect(s.durationMs!).toBeLessThanOrEqual(500);
    const t0 = Date.now();
    await runStagedTransition(stages, { reducedMotion: true });
    expect(seen).toEqual([1, 2, 3]);
    expect(Date.now() - t0).toBeLessThan(150);
  });
  it('the view runs it on a change of point and passes the reduced-motion preference', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toContain('runStagedTransition(pointStages(setStep), { reducedMotion: reducedMotion ?? prefersReducedMotion()');
    expect(src).toMatch(/setStep\(0\);\s*setPointId\(id\)/);
    expect(css).toMatch(/\.cdem-reveal\[data-on='false'\] \{\s*opacity: 0;/);
  });
});

describe('M4, m9 and the small findings', () => {
  it('states under the controls how many frames per stroke the point stores', () => {
    for (const p of run.points) expect(textOf(render({ initialPoint: p.id }))).toContain(`This replay stores ${p.simulation.replay!.frames_per_stroke} frames per stroke;`);
  });
  it('m9: under reduced motion Play is disabled and the reason is said beside it in both languages', () => {
    expect(textOf(render({ reducedMotion: true }))).toContain('Reduced motion is on: the replay does not play; step with the slider or the arrow keys.');
    setLang('es');
    expect(textOf(render({ reducedMotion: true }))).toContain('Movimiento reducido activo: la repetición no se reproduce; avance con el control deslizante o las flechas.');
  });
  it('m7: the status line of a complete run says how many window strokes ran above the reference overlap', () => {
    // the count and the window are the document's (0.15.000 held 18 of 29; a run inside the contact law holds none above it)
    const s = okPoint.simulation;
    expect(textOf(render({ initialPoint: okPoint.id }))).toContain(
      `${s.window_strokes_above_overlap_reference} of the ${s.window!.strokes} strokes of the steady window ran above the reference overlap of ${plain(run.settings.overlap_reference, { digits: 2 })}.`);
  });
  it('m10: the missing state reads once and without a path, and a document that cannot be read is one sentence with the cause quoted', () => {
    const reason = { en: 'dem/jaw-lab.json is not available yet: the bake was not run.', es: 'dem/jaw-lab.json aún no está disponible: no se ejecutó la generación.' };
    expect(bareReason(reason, 'en')).toBe('the bake was not run.');
    expect(bareReason(reason, 'es')).toBe('no se ejecutó la generación.');
    const text = textOf(renderToStaticMarkup(<DemUnavailable reason={reason} />));
    expect(text).toContain('is not available yet: the bake was not run.');
    expect(text).not.toContain('dem/jaw-lab.json');
    const failed = textOf(renderToStaticMarkup(<DemUnreadable error="Error: dem/jaw-lab.json: HTTP 404" />));
    expect(failed).toContain('could not be read from this build. Cause: dem/jaw-lab.json: HTTP 404');
    expect(failed).not.toContain('Error:');
  });
  it('m15 and m16, R8, R10: the stop is a mark of its own (dashed, alarm colour, label on its own line) and the charts say what a touch does', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toContain("label={lang === 'es' ? 'corrida detenida' : 'run stopped'}");
    expect(src).toContain('hint={SERIES_HINT}');
    expect(src.match(/hint=\{READ_HINT\}/g)?.length).toBe(2);
    expect(src).toContain('Choose a stroke on the chart to move the replay');
    expect(src).toContain('Hover or touch a point to read its values');
    expect(src).not.toContain('Hover the chart to read the values');
  });
  it('the stop mark stands on a line of its own, away from the cursor label, in the alarm colour with a dash', () => {
    const at = (p: { x: number; y: number }) => ({ x: 20 + p.x * 40, y: 200 - p.y });
    const html = renderToStaticMarkup(<svg><StopMark at={at} x={6} xMax={12} yTop={100} yBottom={0} label="run stopped" /></svg>);
    expect(html).toContain('data-stop-mark="6"');
    expect(html).toContain('stroke="var(--color-bad)"');
    expect(html).toContain('stroke-dasharray="2 3"');
    expect(html).toContain('run stopped');
    // T4: in the top margin (above the plot's top), at the right of the stop line while there is room for it, at its left near the plot's right edge
    expect(Number(html.match(/<text[^>]*y="([\d.]+)"/)![1])).toBeLessThan(at({ x: 6, y: 100 }).y);
    expect(html).toContain('text-anchor="start"');
    expect(html).toContain(`x="${at({ x: 6, y: 100 }).x + 5}"`);
    const near = renderToStaticMarkup(<svg><StopMark at={at} x={11.5} xMax={12} yTop={100} yBottom={0} label="run stopped" /></svg>);
    expect(near).toContain('text-anchor="end"');
    expect(near).toContain(`x="${at({ x: 11.5, y: 100 }).x - 5}"`);
  });
  it('m6: the view\u2019s numbers are tabular', () => {
    expect(css).toMatch(/\.cdem-dem \{\s*font-variant-numeric: tabular-nums;/);
    expect(readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8')).toMatch(/fontVariantNumeric: 'tabular-nums'/);
  });
  it('m4: the verdict table writes one precision per column', () => {
    const t = textOf(renderToStaticMarkup(<VerdictTable run={run} point={okPoint} />));
    const cell = cellOf(okPoint, 'simulation_vs_measured', 'throughput');
    expect(t).toContain(`${formatNumber(cell.first!, 'en', { decimals: QUANTITY_DECIMALS.throughput })} kg/h`);
    expect(t).toContain(`${formatNumber(cell.second!, 'en', { decimals: QUANTITY_DECIMALS.throughput })} kg/h`);
    const rr = cellOf(okPoint, 'simulation_vs_measured', 'reduction_ratio');
    expect(t).toContain(formatNumber(rr.first!, 'en', { decimals: QUANTITY_DECIMALS.reduction_ratio }));
    expect(t).toContain(formatNumber(rr.second!, 'en', { decimals: QUANTITY_DECIMALS.reduction_ratio }));
    expect(productRows(okPoint)).toHaveLength(9);
    expect(productCounts(run).total).toBe(run.points.length * 9);
  });
  it('the sources give the digitisation noise with its unit', () => {
    expect(textOf(renderToStaticMarkup(<Sources run={run} point={run.points[0]} />))).toContain('digitisation noise 0.48 kg/h');
  });
});

describe('DM-017: the layout rules decide from measured boxes and strings (src/views/dem.rules.mjs)', () => {
  const card = { left: 207, right: 1264, top: 130, bottom: 700 };
  const goodColumns = [
    { name: 'Comparison', left: 220, right: 420 },
    { name: 'Quantity', left: 420, right: 560 },
    { name: 'Verdict', left: 560, right: 900 },
    { name: 'Band', left: 900, right: 1250 },
  ];
  const good = {
    card,
    columns: goodColumns,
    wrapper: { scrollWidth: 1040, clientWidth: 1040 },
    summary: { left: 220, right: 1240, top: 150, bottom: 190, scrollWidth: 1020, clientWidth: 1020, text: 'Of the 27 verdicts of the document, 3 met' },
    stacked: false,
  };
  it('a table whose every column is inside its card and whose summary is whole passes', () => {
    expect(verdictLayoutProblems(good)).toEqual([]);
    expect(verdictLayoutProblems({ ...good, stacked: true, columns: goodColumns.map((c) => ({ ...c, left: 220, right: 1240 })) })).toEqual([]);
  });
  it('adversarial: a verdict column outside its card is reported, with the column named', () => {
    const p = verdictLayoutProblems({ ...good, columns: [...goodColumns, { name: 'Verdict', left: 1541, right: 1712 }] });
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('the column "Verdict" lies outside its card');
  });
  it('adversarial: a table that scrolls sideways, and on a phone a table that is not restacked, are reported', () => {
    expect(verdictLayoutProblems({ ...good, wrapper: { scrollWidth: 1712, clientWidth: 1040 } })[0]).toContain('scrolls sideways');
    expect(verdictLayoutProblems({ ...good, stacked: true, wrapper: { scrollWidth: 635, clientWidth: 337 } })[0]).toContain('restacked');
  });
  it('adversarial: a summary sentence that is cut, outside its card or without a count is reported', () => {
    expect(verdictLayoutProblems({ ...good, summary: { ...good.summary, scrollWidth: 1712 } })[0]).toContain('summary sentence is cut');
    expect(verdictLayoutProblems({ ...good, summary: { ...good.summary, right: 2465 } })[0]).toContain('summary sentence lies outside its card');
    expect(verdictLayoutProblems({ ...good, summary: { ...good.summary, text: '' } })[0]).toContain('holds no count');
  });
  it('adversarial: two overlapping tick labels are reported, and well separated ones pass', () => {
    const a = { text: '16/13.2 mm', left: 100, right: 160, top: 300, bottom: 313 };
    const b = { text: '31.5/26.5 mm', left: 140, right: 215, top: 300, bottom: 313 };
    expect(labelOverlapProblems([a, b])).toEqual(['the labels "16/13.2 mm" and "31.5/26.5 mm" overlap']);
    expect(labelOverlapProblems([a, { ...b, left: 200, right: 275 }])).toEqual([]);
    expect(labelOverlapProblems([a, { ...b, top: 330, bottom: 343 }])).toEqual([]);
  });
  it('adversarial: a stage of 40 percent of the viewport is reported, and one of 65 percent passes', () => {
    const vp = { width: 1280, height: 800 };
    const p = stageShareProblems({ width: 1057 * 0.6, height: 640 }, vp);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('39.6 percent');
    expect(stageShareProblems({ width: 1057, height: 635 }, vp)).toEqual([]);
    expect(stageShare({ width: 640, height: 640 }, vp)).toBeCloseTo(0.4, 9);
  });
  it('adversarial: a mark of a null inside the plotting range is reported, and one under the baseline passes', () => {
    const plot = { left: 60, right: 340, top: 40, bottom: 260 };
    const inside = { id: '31.5-26.5:simulation', box: { left: 100, right: 108, top: 250, bottom: 258 } };
    const under = { id: '31.5-26.5:population_balance', box: { left: 100, right: 150, top: 296, bottom: 309 } };
    expect(nullMarkProblems([inside], plot)[0]).toContain('lies inside the plotting range');
    expect(nullMarkProblems([under], plot)).toEqual([]);
    expect(nullMarkProblems([under, inside], plot)).toHaveLength(1);
  });
  it('adversarial: a decimal point on a Spanish string is reported; the quoted English, a thousands group and a version are not', () => {
    expect(decimalProblems([{ text: 'Con 31.5/26.5 mm la simulación', quoted: false }])).toHaveLength(1);
    expect(decimalProblems([{ text: 'potencia 0.34 kW', quoted: false }])[0]).toContain('0.34');
    expect(decimalProblems([{ text: 'section 3.2, p. 10', quoted: true }])).toEqual([]);
    expect(decimalProblems([{ text: '2.167 kg/h', quoted: false }])).toEqual([]);
    expect(decimalProblems([{ text: 'crushdem 0.6.0 (numba)', quoted: false }])).toEqual([]);
    expect(decimalProblems([{ text: '1.220 y 2.464', quoted: false }])).toEqual([]);
    expect(decimalProblems([{ text: '0,34 kW y 31,5/26,5 mm', quoted: false }])).toEqual([]);
  });
  it('the browser script hands its measurements to these rules and is run by the story checks', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    for (const rule of ['leaderPathProblems', 'verdictLayoutProblems', 'axisNoteProblems', 'labelOverlapProblems', 'stageGeometryProblems', 'decimalProblems', 'leaderProblems', 'classContrastProblems', 'stageTimesProblems']) expect(b).toContain(rule);
    expect(readFileSync(new URL('../pages/story.browser.mjs', import.meta.url), 'utf8')).toContain("import('../views/dem.browser.mjs')");
  });
});

describe('the first screen of the particle view on a phone', () => {
  const stylesheet = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
  it('the stage stands before its choices, its player and its note under 900 px, and a chip of one digit is a target 40 px wide', () => {
    expect(stylesheet).toMatch(/@media \(max-width: 899px\)\s*\{\s*\.cdem-stack > \.cdem-stage-fill\s*\{\s*order: -1;/);
    expect(render({})).toMatch(/class="cdem-stack"[^>]*>\s*<div class="cdem-stage-bar">/);
    expect(stylesheet).toMatch(/\.caos-chipgroup \.chip\s*\{\s*min-inline-size: 2\.5rem;\s*justify-content: center;/);
  });
});

describe('F1: the quotes of the quoted English blocks are real characters', () => {
  const stylesheet = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
  const C1 = new RegExp('[\\u0080-\\u009f]');
  it('the stylesheet quotes with the CSS escapes of U+201C and U+201D, and no stylesheet or source of the view holds a control character', () => {
    expect(stylesheet).toMatch(/quotes: "\\201C" "\\201D";/);
    for (const f of ['dem.tsx', 'demModel.ts', 'demReplay.tsx', 'dem.browser.mjs', 'dem.rules.mjs']) expect(readFileSync(new URL(`./${f}`, import.meta.url), 'utf8'), f).not.toMatch(C1);
    expect(stylesheet).not.toMatch(C1);
    // every backslash of the stylesheet starts one of the two quote escapes and nothing else
    expect(stylesheet.split(String.fromCharCode(92)).slice(1).map((piece) => piece.slice(0, 4))).toEqual(['201C', '201D']);
    expect(String.fromCharCode(0x201c)).toBe('\u201C');
  });
  it('the quoted block is a q element marked as English, whose quotes the stylesheet supplies, and no rendered text of the view holds a control character', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      for (const id of ['63-52', '31.5-26.5', '16-13.2']) expect(textOf(render({ initialPoint: id }))).not.toMatch(C1);
    }
    const q = renderToStaticMarkup(<Q>overlap of 0.547</Q>);
    expect(q).toBe('<q class="cdem-quote" translate="no" lang="en">overlap of 0.547</q>');
    expect(q).not.toMatch(C1);
  });
});

describe('F2 and R3: the note of the missing sides overlaps nothing and stands directly under the tick labels', () => {
  const ticks = [
    { text: '63/52 mm', box: { left: 80, right: 140, top: 264, bottom: 277 } },
    { text: '16/13.2 mm', box: { left: 260, right: 330, top: 264, bottom: 277 } },
  ];
  it('adversarial: a note on a tick label, above the lowest tick label or far under them is reported; one directly under passes', () => {
    expect(axisNoteProblems({ left: 70, right: 330, top: 282, bottom: 296 }, ticks)).toEqual([]);
    expect(axisNoteProblems({ left: 70, right: 330, top: 270, bottom: 284 }, ticks)[0]).toContain('overlaps the tick label');
    expect(axisNoteProblems({ left: 70, right: 330, top: 200, bottom: 214 }, ticks).join(' ')).toContain('above the lowest tick label');
    expect(axisNoteProblems({ left: 70, right: 330, top: 350, bottom: 364 }, ticks)[0]).toContain('73 px under the tick labels');
  });
  it('adversarial: a "no value" text on a tick label, on the axis title, on another or inside the plot is reported', () => {
    const plot = { left: 60, right: 340, top: 40, bottom: 260 };
    const under = { id: '31.5-26.5:simulation', box: { left: 160, right: 205, top: 330, bottom: 344 } };
    const title = { text: 'Feed class', box: { left: 150, right: 230, top: 296, bottom: 310 } };
    expect(noValueStripProblems([under], [title], plot)).toEqual([]);
    expect(noValueStripProblems([{ ...under, box: { ...under.box, top: 300, bottom: 314 } }], [title], plot)[0]).toContain('overlaps "Feed class"');
    expect(noValueStripProblems([{ id: 'x', box: { left: 100, right: 140, top: 200, bottom: 214 } }], [], plot)[0]).toContain('inside the plotting range');
  });
  it('the rules for a text under an axis still hold', () => {
    const plot = { left: 60, right: 340, top: 40, bottom: 260 };
    expect(noValueStripProblems([{ id: 'x', box: { left: 100, right: 140, top: 200, bottom: 214 } }], [], plot)[0]).toContain('inside the plotting range');
    expect(nullMarkProblems([], plot)).toEqual([]);
  });
  it('the browser script measures the note against the tick labels', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    expect(b).toContain('axisNoteProblems');
    expect(b).toContain('[data-axis-note]');
  });
});

describe('F3: the quantity cell is left aligned in every row', () => {
  it('every quantity cell carries the class the stylesheet aligns left', () => {
    const html = render();
    const table = html.slice(html.indexOf('data-verdict-table'));
    expect((table.slice(0, table.indexOf('data-second-case-table')).match(/class="cdem-vt-qty"/g) ?? []).length).toBe(9);
    expect(css).toMatch(/\.cdem-vt \.caos-table td\.cdem-vt-qty \{\s*text-align: left;/);
  });
});

describe('F4: the stage is composed so the drawing is what the first screen shows', () => {
  it('the point choice and the controls share a row, the reduced-motion note and the stored rate are one line, the takeaway and the readiness follow the card', () => {
    // a partial build, so the readiness line is drawn (an available document draws none)
    const partial = copy(readiness);
    partial.contracts.find((c) => c.id === 'dem-run')!.state = 'partial';
    const html = render({ reducedMotion: true, readiness: partial as Readiness });
    const bar = html.slice(html.indexOf('class="cdem-stage-bar"'));
    expect(bar.slice(0, bar.indexOf('data-stored-rate')).includes('data-point-choice')).toBe(true);
    expect(bar.slice(0, bar.indexOf('data-stored-rate')).includes('data-linked-cursor')).toBe(true);
    const line = html.slice(html.indexOf('data-stored-rate'));
    const one = line.slice(0, line.indexOf('</p>'));
    expect(one).toContain('This replay stores 12 frames per stroke');
    expect(one).toContain('Reduced motion is on');
    expect((html.match(/data-stored-rate/g) ?? []).length).toBe(1);
    expect(render()).not.toContain('data-reduced-motion-note');
    const afterCard = html.slice(html.indexOf('data-after-stage'));
    expect(afterCard.slice(0, 600)).toContain('data-takeaway');
    expect(afterCard.slice(0, 1200)).toContain('data-readiness="partial"');
    expect(html.indexOf('data-after-stage')).toBeGreaterThan(html.indexOf('data-run-status'));
  });
  it('the callouts of the shell\u2019s anchored placement stand in the margins of the section on a desktop; on a phone the header band stays', () => {
    const rep = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(rep).toMatch(/<SceneCallouts items=\{items\} placement="header" \/>/);
    expect(rep).toContain('<StageBody {...props} />');
    expect(rep).toContain('data-callouts-column');
    expect(stageColumns(1040, 330).wide).toBe(true);
    expect(stageColumns(340, 400).wide).toBe(false);
  });
  it('adversarial: a drawing region under 40 percent, a zone or a section under 380 px, or a stage card under 60 percent is reported', () => {
    const vp = { width: 1280, height: 800 };
    const good = { card: { width: 1057, height: 640 }, drawing: { width: 1040, height: 420 }, section: { height: 400 }, zone: { height: 400 } };
    expect(stageGeometryProblems(good, vp)).toEqual([]);
    expect(stageGeometryProblems({ ...good, drawing: { width: 1040, height: 245 } }, vp)[0]).toContain('drawing region');
    expect(stageGeometryProblems({ ...good, zone: { height: 210 } }, vp)[0]).toContain('magnified zone');
    expect(stageGeometryProblems({ ...good, section: { height: 230 } }, vp)[0]).toContain('section');
    expect(stageGeometryProblems({ ...good, card: { width: 640, height: 640 } }, vp)[0]).toContain('stage card');
  });
});

describe('F5: the two per-stroke charts stack on a phone, each with its own box', () => {
  it('adversarial: two chart roots whose boxes overlap are reported, with both named; disjoint ones pass', () => {
    const power = { id: 'series#0', box: { left: 16, right: 374, top: 1957, bottom: 2340 } };
    const mass = { id: 'series#1', box: { left: 16, right: 374, top: 2225, bottom: 2428 } };
    const p = chartOverlapProblems([power, mass]);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('series#0');
    expect(p[0]).toContain('series#1');
    expect(chartOverlapProblems([power, { ...mass, box: { ...mass.box, top: 2350, bottom: 2640 } }])).toEqual([]);
    expect(chartOverlapProblems([power, { ...mass, box: { left: 400, right: 780, top: 1957, bottom: 2340 } }])).toEqual([]);
    expect(chartOverlapProblems([power, mass, { id: 'c', box: { left: 0, right: 390, top: 2300, bottom: 2500 } }])).toHaveLength(3);
  });
  it('the stacked cells keep the floor of the callout host under the first chart, so the first chart cannot spill over the second', () => {
    expect(css).toMatch(/\.cdem-series-cell \{\s*height: auto;\s*min-height: 27rem;/);
    expect(css).toContain('min-height: max(26rem');
  });
  it('the window label stands at the inside edge of the band farther from the cursor, so it never sits under the cursor label', () => {
    expect(windowLabelSide(36.5, 65.5, 37)).toBe('right');
    expect(windowLabelSide(36.5, 65.5, 65)).toBe('left');
    expect(windowLabelSide(36.5, 65.5, 55)).toBe('left');
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/data-window-label=\{side\}/);
    expect(src).toMatch(/cursor=\{cursor\} label=/);
  });
  it('the browser script measures every chart root of the view at both sizes for the three points', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    expect(b).toContain('chartOverlapProblems');
    expect(b).toContain(".cdem-dem .uplot");
  });
});

describe('R1: every callout leader reaches its subject', () => {
  it('adversarial: a leader that ends in empty space, or two that end within 20 px of each other, are reported; a leader on its subject passes', () => {
    const swing = { left: 100, right: 140, top: 50, bottom: 300 };
    const gap = { left: 118, right: 150, top: 396, bottom: 412 };
    const good = [
      { id: 'net_power', end: { x: 120, y: 175 }, box: swing },
      { id: 'throughput', end: { x: 134, y: 404 }, box: gap },
    ];
    expect(leaderProblems(good)).toEqual([]);
    const lost = leaderProblems([{ id: 'throughput', end: { x: 427, y: 634 }, box: gap }]);
    expect(lost).toHaveLength(1);
    expect(lost[0]).toContain('the leader of "throughput" ends at (427, 634), outside its subject');
    const close = leaderProblems([...good, { id: 'p80', end: { x: 134, y: 413 }, box: { left: 120, right: 150, top: 396, bottom: 420 } }]);
    expect(close).toHaveLength(1);
    expect(close[0]).toContain('9.0 px apart');
  });
  it('the targets of the three callouts are on their subjects in the drawing, 20 px or more apart, for every point and plate position', () => {
    for (const p of run.points) {
      const r = p.simulation.replay!;
      const ext = plateExtremes(r);
      const tf = { scale: 0.8, bounds: { xMin: -55, xMax: 120, zMin: -70, zMax: 470 }, px: (x: number, z: number) => ({ x: (x + 55) * 0.8, y: (470 - z) * 0.8 }) };
      for (const i of [0, Math.floor(r.frames / 2), r.frames - 1]) {
        const targets = calloutTargets(tf, r.geometry, { x: r.plate_bottom_x_mm[i], z: r.plate_bottom_z_mm[i] }, ext.closed);
        expect(targets.map((x) => x.id)).toEqual(['throughput', 'net_power', 'p80']);
        expect(leaderProblems(targets.map((x) => ({ id: x.id, end: x.end, box: x.box })), 4, 20)).toEqual([]);
      }
    }
  });
  it('the stage rectangles: wide has the column, the gutter, the section, the zone and the legend in one row; narrow has the column and the section over the legend and the zone', () => {
    const wide = stageRects(1040, 420);
    expect(wide.wide).toBe(true);
    expect(wide.chamber.x).toBe(CALLOUT_COLUMN + GUTTER);
    expect(wide.chamber.x + wide.chamber.w).toBeLessThanOrEqual(wide.inset.x);
    expect(wide.inset.x + wide.inset.w).toBeLessThanOrEqual(wide.panel.x);
    const narrow = stageRects(358, 864);
    expect(narrow.wide).toBe(false);
    // stacked: the cards, then the section at the full width, then the legend and the zone in a row
    expect(narrow.callouts.y).toBe(0);
    expect(narrow.chamber.y).toBeGreaterThanOrEqual(narrow.callouts.y + narrow.callouts.h);
    expect(narrow.chamber.x).toBe(0);
    expect(narrow.chamber.w).toBe(358);
    expect(narrow.inset.y).toBe(narrow.panel.y);
    expect(narrow.inset.y).toBeGreaterThanOrEqual(narrow.chamber.y + narrow.chamber.h);
    expect(narrow.inset.x + narrow.inset.w).toBeLessThanOrEqual(358);
    expect(narrow.callouts.x).toBeGreaterThanOrEqual(GUTTER_PHONE);
    expect(narrow.inset.y + narrow.inset.h).toBeLessThanOrEqual(864);
  });
});

describe('T1 and T6: the leaders are routed as elbows through the gutter, across no card and no label', () => {
  const swing = { left: 100, right: 140, top: 50, bottom: 300 };
  void swing;
  const cardBox = (top: number) => ({ left: 0, right: CALLOUT_COLUMN, top, bottom: top + 120 });
  const cardsAt = [60, 200, 340].map((top, k) => ({ id: ['throughput', 'net_power', 'p80'][k] as 'throughput' | 'net_power' | 'p80', x: CALLOUT_COLUMN / 2, y: top + 60, box: cardBox(top) }));
  const tf = { scale: 0.8, bounds: { xMin: -55, xMax: 120, zMin: -70, zMax: 470 }, px: (x: number, z: number) => ({ x: (x + 55) * 0.8, y: (470 - z) * 0.8 }) };
  it('each leader leaves its own card at the card\u2019s height, runs down its own track in the gutter and reaches its subject; no card is crossed, no two share a line', () => {
    for (const p of run.points) {
      const r = p.simulation.replay!;
      const ext = plateExtremes(r);
      for (const i of [0, Math.floor(r.frames / 2), r.frames - 1]) {
        const targets = calloutTargets(tf, r.geometry, { x: r.plate_bottom_x_mm[i], z: r.plate_bottom_z_mm[i] }, ext.closed);
        const paths = routeLeaders(cardsAt, targets, CALLOUT_COLUMN, CALLOUT_COLUMN + GUTTER, { cards: cardsAt.map((c) => ({ id: c.id, box: c.box })) });
        expect(leaderPathProblems(paths, cardsAt.map((c) => ({ id: c.id, box: c.box })), [])).toEqual([]);
        for (const path of paths) {
          const card = cardsAt.find((c) => c.id === path.id)!;
          const [first, second] = path.points;
          expect(first.y).toBe(card.y);
          expect(second).toEqual({ x: CALLOUT_COLUMN, y: card.y });
          const track = path.points[2].x;
          expect(TRACK_OFFSETS.map((o) => CALLOUT_COLUMN + o)).toContain(track);
          const end = path.points[path.points.length - 1];
          const t = targets.find((q) => q.id === path.id)!;
          expect(end.x).toBeCloseTo(CALLOUT_COLUMN + GUTTER + t.end.x, 6);
          expect(end.y).toBeCloseTo(t.end.y, 6);
        }
        expect(new Set(paths.map((q) => q.points[2].x)).size).toBe(3);
      }
    }
  });
  it('the P80 leader ends on the discharge level, the same height as the throughput leader\u2019s end, 30 mm to its left', () => {
    const r = run.points[0].simulation.replay!;
    const targets = calloutTargets(tf, r.geometry, { x: r.plate_bottom_x_mm[0], z: r.plate_bottom_z_mm[0] }, plateExtremes(r).closed);
    const t = targets.find((q) => q.id === 'throughput')!;
    const p = targets.find((q) => q.id === 'p80')!;
    expect(p.end.y).toBeCloseTo(t.end.y, 6);
    expect(p.end.x).toBeCloseTo(tf.px(r.geometry.fixed_plate_x_mm - 45, 0).x, 6);
    expect(p.approachY).toBeGreaterThan(p.end.y);
    expect(t.approachY).toBeLessThan(t.end.y);
  });
  const boxOf = (left: number, top: number, w: number, h: number) => ({ left, right: left + w, top, bottom: top + h });
  const own = { id: 'throughput', points: [{ x: 106, y: 120 }, { x: 212, y: 120 }, { x: 217, y: 120 }, { x: 217, y: 380 }, { x: 300, y: 380 }, { x: 300, y: 392 }] };
  const cards = [{ id: 'throughput', box: boxOf(0, 60, 212, 120) }, { id: 'net_power', box: boxOf(0, 200, 212, 120) }, { id: 'p80', box: boxOf(0, 340, 212, 120) }];
  it('adversarial: a leader that passes behind another callout card is reported with both named, one that leaves its own card and runs down the gutter passes', () => {
    expect(leaderPathProblems([own], cards, [])).toEqual([]);
    const behind = { id: 'throughput', points: [{ x: 106, y: 120 }, { x: 106, y: 260 }, { x: 300, y: 260 }] };
    const problems = leaderPathProblems([behind], cards, []);
    expect(problems.length).toBeGreaterThanOrEqual(1);
    expect(problems[0]).toContain('the leader of "throughput" passes through the callout card "net_power"');
  });
  it('adversarial: a leader that crosses a label box of the drawing is reported with the label named; one that runs beside it passes', () => {
    const labels = [{ text: 'discharge level', box: boxOf(240, 372, 90, 14) }, { text: 'hopper', box: boxOf(400, 20, 40, 14) }];
    const problems = leaderPathProblems([own], cards, labels);
    expect(problems.length).toBeGreaterThanOrEqual(1);
    expect(problems[0]).toContain('crosses the label "discharge level"');
    expect(leaderPathProblems([own], cards, [{ text: 'open 17.5 mm', box: boxOf(240, 420, 90, 14) }])).toEqual([]);
  });
  it('adversarial: two leaders that run along one line, or that cross, are reported; tracks a few px apart in the gutter pass', () => {
    const shared = { id: 'p80', points: [{ x: 106, y: 400 }, { x: 212, y: 400 }, { x: 218, y: 400 }, { x: 218, y: 380 }, { x: 330, y: 380 }, { x: 330, y: 392 }] };
    const sameLine = leaderPathProblems([own, { ...shared, points: shared.points.map((q) => ({ x: q.x === 218 ? 217 : q.x, y: q.y })) }], cards, []);
    expect(sameLine.join(' ')).toContain('run along one line');
    const clear = { id: 'p80', points: [{ x: 106, y: 400 }, { x: 212, y: 400 }, { x: 224, y: 400 }, { x: 224, y: 412 }, { x: 330, y: 412 }, { x: 330, y: 392 }] };
    expect(leaderPathProblems([own, clear], cards, [])).toEqual([]);
    expect(pathConflicts([own, shared])).toBeGreaterThanOrEqual(1);
    const crossing = { id: 'net_power', points: [{ x: 106, y: 260 }, { x: 212, y: 260 }, { x: 212, y: 260 }, { x: 260, y: 260 }, { x: 260, y: 150 }, { x: 320, y: 150 }] };
    expect(pathConflicts([own, crossing])).toBe(1);
    const cut = { id: 'net_power', points: [{ x: 200, y: 300 }, { x: 240, y: 300 }, { x: 240, y: 100 }] };
    expect(pathConflicts([{ id: 'throughput', points: [{ x: 217, y: 200 }, { x: 300, y: 200 }] }, cut])).toBe(1);
  });
  it('adversarial: a leader whose end is off its subject is still reported by the end rule, and the browser check measures paths, ends and the painted pixel', () => {
    const lost = leaderProblems([{ id: 'p80', end: { x: 300, y: 500 }, box: boxOf(280, 380, 24, 12) }]);
    expect(lost[0]).toContain('outside its subject');
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    expect(b).toContain('leaderPathProblems(');
    expect(b).toContain('ends on something drawn');
    expect(b).toContain('[data-caos-callout]');
  });
});

describe('P1 and P2: the phone stage is stacked and no label covers a sphere or a plate line', () => {
  const tf = { scale: 0.5, bounds: { xMin: -55, xMax: 120, zMin: -70, zMax: 470 }, px: (x: number, z: number) => ({ x: 100 + (x + 55) * 0.5, y: (470 - z) * 0.5 }) };
  it('on the left side, each leader leaves its own card at the card’s left edge, runs down its own track in the gutter at the left and across to its subject under the cards', () => {
    const r = run.points[0].simulation.replay!;
    const targets = calloutTargets(tf, r.geometry, { x: r.plate_bottom_x_mm[0], z: r.plate_bottom_z_mm[0] }, plateExtremes(r).closed);
    const cards = [20, 120, 220].map((top, k) => ({ id: ['throughput', 'net_power', 'p80'][k] as 'throughput' | 'net_power' | 'p80', x: 130, y: top + 45, box: { left: 46, right: 210, top, bottom: top + 90 } }));
    const paths = routeLeaders(cards, targets, GUTTER_PHONE, 0, { cards: cards.map((c) => ({ id: c.id, box: c.box })) }, 'left', 320);
    expect(leaderPathProblems(paths, cards.map((c) => ({ id: c.id, box: c.box })), [])).toEqual([]);
    for (const path of paths) {
      const card = cards.find((c) => c.id === path.id)!;
      expect(path.points[1]).toEqual({ x: GUTTER_PHONE, y: card.y });
      expect(path.points[2].x).toBeLessThan(GUTTER_PHONE);
      const t = targets.find((q) => q.id === path.id)!;
      const end = path.points[path.points.length - 1];
      expect(end.y).toBeCloseTo(320 + t.end.y, 6);
    }
    expect(new Set(paths.map((q) => q.points[2].x)).size).toBe(3);
  });
  it('the shapes of a frame are its spheres as circles and the two plate lines, in the canvas pixels', () => {
    const r = run.points[0].simulation.replay!;
    const f = (framesOf(run.points[0]) as { data: DemFrames }).data;
    const counts = Array.from({ length: r.frames }, (_, i) => r.count[i]);
    const last = counts.indexOf(Math.max(...counts));
    const shapes = replayShapes(tf, r.geometry, f, last, { x: r.plate_bottom_x_mm[last], z: r.plate_bottom_z_mm[last] });
    expect(shapes.circles.length).toBeGreaterThan(10);
    expect(shapes.circles.every((c) => c.length === 3 && c[2] > 0)).toBe(true);
    expect(shapes.plates).toHaveLength(2);
    expect(replayShapes(tf, r.geometry, null, 0, { x: 0, z: 0 }).circles).toEqual([]);
  });
  const box = (left: number, top: number, w: number, h: number) => ({ left, right: left + w, top, bottom: top + h });
  it('adversarial: a label whose box covers a drawn sphere is reported with the count; one outside every sphere passes', () => {
    const circles = [[100, 50, 10], [130, 50, 10], [300, 300, 6]];
    expect(labelShapeProblems([{ text: 'hopper', box: box(180, 40, 60, 14) }], circles, [])).toEqual([]);
    const hit = labelShapeProblems([{ text: 'hopper', box: box(95, 44, 60, 14) }], circles, []);
    expect(hit).toEqual(['the label "hopper" covers 2 drawn spheres']);
    expect(labelShapeProblems([{ text: 'one', box: box(295, 295, 4, 10) }], circles, [])).toEqual(['the label "one" covers 1 drawn sphere']);
    // a box that only touches the circle's bounding square, not the circle, passes
    expect(labelShapeProblems([{ text: 'corner', box: box(108, 58, 20, 10) }], [[100, 50, 10]], [])).toEqual([]);
  });
  it('adversarial: a label whose box lies on the fixed plate line or on the swing plate line is reported with the plate named', () => {
    const plates = [[100, 20, 100, 300], [160, 40, 220, 260]];
    expect(labelShapeProblems([{ text: 'fixed plate', box: box(20, 100, 60, 14) }], [], plates)).toEqual([]);
    expect(labelShapeProblems([{ text: 'fixed plate', box: box(60, 100, 60, 14) }], [], plates)).toEqual(['the label "fixed plate" covers the fixed plate line']);
    expect(labelShapeProblems([{ text: 'swing plate', box: box(180, 120, 60, 14) }], [], plates)).toEqual(['the label "swing plate" covers the swing plate line']);
    // the line is 5 px thick: a box 2 px from the centre line is on it
    expect(labelShapeProblems([{ text: 'near', box: box(102, 100, 40, 14) }], [], plates)).toEqual(['the label "near" covers the fixed plate line']);
  });
  it('the browser check reads the stage’s drawn shapes from its data attribute at both sizes and reports the counts', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    expect(b).toContain('labelShapeProblems(');
    expect(b).toContain('data-shapes');
    const rep = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(rep).toContain('data-shapes=');
  });
});

describe('R2: the size classes read against the stage in both themes', () => {
  const stylesheet = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
  const ramp = (re: RegExp): string[] => [...stylesheet.match(re)![1].matchAll(/--cdem-size-\d: (#[0-9a-f]{6});/g)].map((m) => m[1]);
  const dark = ramp(/:root,\s*\[data-theme='dark'\] \{\s*(--cdem-size-0[^}]*)\}/);
  const light = ramp(/\[data-theme='light'\] \{\s*(--cdem-size-0[^}]*)\}/);
  it('every one of the twelve classes is at 3 to 1 or more against the stage background of its theme, ordered in lightness', () => {
    expect(dark).toHaveLength(6);
    expect(light).toHaveLength(6);
    expect(classContrastProblems(dark, '#161b22')).toEqual([]);
    expect(classContrastProblems(light, '#ffffff')).toEqual([]);
    for (const c of dark) expect(contrast(c, '#161b22')).toBeGreaterThanOrEqual(3);
    for (const c of light) expect(contrast(c, '#ffffff')).toBeGreaterThanOrEqual(3);
  });
  it('adversarial: the old light ramp (the dark one reversed, a pale yellow at the fine end) is reported', () => {
    const old = ['#fde66a', '#cbbf6b', '#98957a', '#666a74', '#35466e', '#00224e'];
    const p = classContrastProblems(old, '#ffffff');
    expect(p.length).toBeGreaterThanOrEqual(2);
    expect(p[0]).toContain('the size class 0 (#fde66a) has a contrast of 1.');
    expect(classContrastProblems(['#2a99d4', '#2a99d4', '#2a99d4', '#2a99d4', '#2a99d4', '#2a99d4'], '#ffffff').join(' ')).toContain('not ordered in lightness');
  });
  it('T7: the light ramp ends on a dark brown, not on a red beside the alarm red, and every class keeps 3 to 1 and the order', () => {
    const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
    const hueOf = (hex: string) => {
      const [r, g, b] = rgb(hex);
      const mx = Math.max(r, g, b);
      const d = mx - Math.min(r, g, b);
      const h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
      return (h * 60 + 360) % 360;
    };
    const last = light[5];
    expect(contrast(last, '#ffffff')).toBeGreaterThanOrEqual(3);
    const h = hueOf(last);
    expect(h > 8 && h < 340).toBe(true);
    expect(hueOf(light[4]) > 8 && hueOf(light[4]) < 340).toBe(true);
    // the alarm red of the light theme is about hue 355 or 0: no class of the ramp lies within 8 degrees of it
    for (const c of light) expect(Math.min(hueOf(c), 360 - hueOf(c))).toBeGreaterThan(8);
  });
  it('the small spheres are outlined so a two-pixel dot is seen', () => {
    const rep = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(rep).toContain('ctx.strokeStyle = r > 2.5 ? a.colors.surface : a.colors.fg;');
    expect(rep).not.toContain('if (r > 2.5) ctx.stroke();');
  });
});

describe('R5: the three steps of a change of point come at their own times', () => {
  it('adversarial: steps that come together, or fewer than three steps, are reported; steps 320 ms apart pass', () => {
    expect(stageTimesProblems([20, 340, 660])).toEqual([]);
    expect(stageTimesProblems([20, 552, 552])[0]).toContain('step 3 came 0 ms after step 2');
    expect(stageTimesProblems([20, 552])).toEqual(['2 steps were seen, three are required']);
    const stages = pointStages(() => undefined);
    expect(stages.map((s) => s.durationMs)).toEqual([320, 320, 0]);
  });
});

describe('R10: a decimal before a small unit is a decimal even where a thousands group would pass', () => {
  it('adversarial: "1.234 kW" on a Spanish string is reported, "2.167 kg/h" is a thousands group and is not', () => {
    expect(decimalProblems([{ text: 'consume 1.234 kW', quoted: false }])).toHaveLength(1);
    expect(decimalProblems([{ text: 'pasa 1.234 mm', quoted: false }])).toHaveLength(1);
    expect(decimalProblems([{ text: 'masa 1.234 kg', quoted: false }])).toHaveLength(1);
    expect(decimalProblems([{ text: 'pasa 2.167 kg/h', quoted: false }])).toEqual([]);
    expect(decimalProblems([{ text: 'pasa 2.167 kg/h frente a 1.220 kg/h', quoted: false }])).toEqual([]);
    expect(decimalProblems([{ text: 'consume 1.234 kW', quoted: true }])).toEqual([]);
  });
});

describe('R4 and R9: the verdict table headers and the size panel sign', () => {
  it('the three text columns are left aligned under their headers on a desktop, the number columns right', () => {
    const stylesheet = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
    expect(stylesheet).toMatch(/:is\(\[data-verdict-table\], \[data-second-case-table\], \[data-third-case-table\]\) \.caos-table thead th:nth-child\(-n \+ 3\),/);
    expect(stylesheet).toMatch(/\.cdem-vt \.caos-table td\.cdem-vt-verdict \{\s*text-align: left;/);
  });
  it('the top class of the size panel is written with the greater-than-or-equal sign', () => {
    expect(sizeClassLabels(52, plain, 'en')[5].charCodeAt(0)).toBe(0x2265);
    expect(sizeClassLabels(52, plain, 'es')[5]).toBe(`${String.fromCharCode(0x2265)} 52`);
  });
});

// ----------------------------------------------------------------------------------------------------------------------------------
// The second case (a calibration), the model card, the limits and the zero line (DM-014, DM-020, BL-036): every expected value is read from
// the loaded document; a run that did not complete is planted in a copy with the shape the schema gives it.
// ----------------------------------------------------------------------------------------------------------------------------------
import { finalAttempt as finalAttemptOf, SECOND_PAIR, heldOutWord, limitRows, modelRows, noValueNote, ruleRows, secondCaseName, secondCaseSummary, verdictState, verdictSummary, verdictWord } from './demModel';
import { distributionSeries, ModelCard, SecondCaseTable } from './dem';

const limitSchema = JSON.parse(readFileSync(new URL('../../../docs/contracts/schemas/dem-run.schema.json', import.meta.url), 'utf8')) as { $defs: { limit: { properties: { code: { enum: string[] } } } } };

/** A copy of the document in which the run of point `i` of the given case did not complete (planted values, the schema's shape). */
function plantStop(d: Mutable<DemRun>, i: number, which: 'simulation' | 'second_case'): Mutable<DemRun> {
  const s = d.points[i][which] as Mutable<DemPoint['simulation']>;
  s.status = 'overlap_error';
  s.error = 'planted: overlap of 0.5 of the smaller radius exceeds the limit';
  const a = s.attempts[s.attempts.length - 1];
  a.status = 'overlap_error';
  a.stopped_during_stroke = 7;
  s.window = null;
  s.throughput_kg_h = null;
  s.throughput_se_kg_h = null;
  s.net_power_kw = null;
  s.net_power_se_kw = null;
  s.reduction_ratio = null;
  const pair = which === 'simulation' ? 'simulation_vs_measured' : SECOND_PAIR;
  for (const q of QS3) Object.assign(d.points[i].verdicts[pair][q], { first: null, relative_error: null, verdict: 'not compared', basis: 'run_incomplete', resolved: null, edge_distance_se: null });
  return d;
}
const setSecond = (d: Mutable<DemRun>, verdict: 'met' | 'not met') => {
  for (const p of d.points) for (const q of QS3) Object.assign(p.verdicts[SECOND_PAIR][q], { verdict, resolved: verdict === 'met' ? true : null, basis: null });
  return d;
};
const fixedEn = (v: number, decimals: number) => new Intl.NumberFormat('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals, useGrouping: false }).format(v);
const numEs = (v: number, o?: { decimals?: number; digits?: number }) => (o?.decimals !== undefined ? fixedEn(v, o.decimals) : String(Number(v.toPrecision(o?.digits ?? 3)))).replace('.', ',');

describe('BL-036: the three comparison charts stand on one zero line', () => {
  const html = render();
  const charts = ['throughput', 'net_power', 'p80'].map((q) => {
    const a = html.indexOf(`data-comparison="${q}"`);
    return html.slice(a, html.indexOf('</figure>', a));
  });
  it('every chart has the slot of its note, whether the note has text or not', () => {
    for (const c of charts) expect((c.match(/data-axis-note/g) ?? []).length).toBe(1);
    const all = copy(run);
    for (const p of all.points) for (const side of ['simulation', 'second_case'] as const) Object.assign(p[side], { throughput_kg_h: 1, throughput_se_kg_h: 0.1, net_power_kw: 1, net_power_se_kw: 0.1 });
    const bare = render({}, all as DemRun);
    const first = bare.slice(bare.indexOf('data-comparison="throughput"'));
    expect(first.slice(0, first.indexOf('</figure>'))).toContain('data-axis-note');
    expect(bare.match(/data-axis-note/g)?.length).toBe(3);
  });
  it('adversarial: the three comparison charts share their zero line', () => {
    const slots = charts.map((c) => c.match(/<p class="([^"]*)" data-axis-note="[^"]*"/)![1]);
    expect(new Set(slots).size).toBe(1);
    const rule = css.match(/\.cdem-axis-note \{([^}]*)\}/)![1];
    expect(rule).toMatch(/(^|[\s;])height: calc\(/);
    expect(rule).not.toMatch(/(^|[\s;])(min-|max-)height/);
    expect(rule).toMatch(/overflow: hidden|overflow-y: hidden|overflow: clip/);
    // the longest note of the three, in the reader's two languages, is written for the whole slot: the lines it takes are fewer than the slot holds
    const lines = Number(rule.match(/--cdem-note-lines: (\d+)/)?.[1] ?? css.match(/--cdem-note-lines: (\d+)/)![1]);
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const f = lang === 'es' ? numEs : plain;
      for (const q of ['throughput', 'net_power', 'p80'] as const) {
        const note = noValueNoteOf(f, q);
        if (note) expect(Math.ceil(note[lang].length / 40), `${lang} ${q}`).toBeLessThanOrEqual(lines);
      }
    }
  });
});

function noValueNoteOf(f: typeof plain, q: 'throughput' | 'net_power' | 'p80') {
  const worst = copy(run);
  // the longest case: every side without a value at the three points
  for (const p of worst.points) for (const side of ['simulation', 'second_case'] as const) Object.assign(p[side], { throughput_kg_h: null, net_power_kw: null, p80_mm: null, status: 'overlap_error' });
  for (const p of worst.points) for (const pair of ['simulation_vs_measured', SECOND_PAIR] as const) for (const k of QS3) Object.assign(p.verdicts[pair][k], { verdict: 'not compared', basis: 'run_incomplete' });
  return noValueNote(comparisonSeries(worst as DemRun, q, f), f);
}

describe('DM-014: the second case is a calibration, in the page, in both languages', () => {
  it('adversarial: the second case is named a calibration wherever it is drawn and is never counted with the first', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const f = lang === 'es' ? numEs : plain;
      const html = render();
      const full = secondCaseName(run, false, (v, o) => formatNumber(v, lang, o))[lang];
      const short = secondCaseName(run, true, (v, o) => formatNumber(v, lang, o))[lang];
      const named = [...html.matchAll(/data-second-case="([^"]*)"/g)].map((m) => m[1].replace(/&#x27;/g, "'"));
      expect(named.length).toBeGreaterThanOrEqual(8);
      for (const n of named) expect([full, short]).toContain(n);
      // the places: the verdict group, its summary, the three sentences lists, the notes of the three charts, the model card, the rules, the status line
      for (const where of ['data-second-case-table', 'data-second-case-summary', 'data-calibration-sentences="throughput"', 'data-calibration-sentences="net_power"', 'data-calibration-sentences="p80"', 'data-calibration-note', 'data-model-card', 'data-rules-table']) expect(html, where).toContain(where);
      // the chart's key entry is the short name
      const sc = distributionCurves(run, run.points[0], (v, o) => formatNumber(v, lang, o)).find((s) => s.id === 'second-case')!;
      expect(sc.label[lang]).toContain(short);
      expect(sc.dash).toBeDefined();
      const noCalib = comparisonSeries(run, 'p80', f);
      expect(noCalib.calibration[lang]).toBe(secondCaseName(run, true, f)[lang]);
      // the row of the reduction ratio is marked not held out, in words, wherever the document says so
      for (const p of run.points) {
        const rows = [...html.matchAll(/<tr[^>]*data-pair="second_case_vs_measured"[^>]*data-quantity="(\w+)"[^>]*data-held-out="(\w+)"[^>]*>(.*?)<\/tr>/gs)];
        expect(rows.length).toBe(QS3.length);
        for (const [, q, held, body] of rows) {
          const cell = p.verdicts[SECOND_PAIR][q as (typeof QS3)[number]];
          expect(held).toBe(String(cell.held_out));
          expect(textOf(body)).toContain(heldOutWord(cell.held_out)[lang]);
        }
        break;
      }
    }
    setLang('en');
  });
  it('the product’s summary and counts are those of a document whose second-case verdicts were changed, and the calibration’s sentence has its own counts', () => {
    const summaryOf = (d: DemRun) => {
      const html = render({}, d);
      const a = html.indexOf('data-verdict-summary');
      return textOf(html.slice(a, html.indexOf('</p>', a)));
    };
    const base = summaryOf(run);
    for (const v of ['met', 'not met'] as const) expect(summaryOf(setSecond(copy(run), v) as DemRun)).toBe(base);
    expect(base).toContain(verdictSummary(run).en);
    const page = textOf(render());
    expect(page).toContain(secondCaseSummary(run).en);
    const ds = [...render().matchAll(/data-verdict-summary/g)];
    expect(ds.length).toBe(1);
    // no sentence, total or accessible name adds the two
    expect(page).not.toMatch(new RegExp(`${run.points.length * QS3.length * 4} verdicts`));
    const moved = textOf(render({}, setSecond(copy(run), 'met') as DemRun));
    expect(moved).toContain(secondCaseSummary(setSecond(copy(run), 'met') as DemRun).en);
  });
  it('a verdict of the calibration that is not met or not compared never reads as agreement in any sentence of the page, in both languages', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const d = setSecond(copy(run), 'not met') as DemRun;
      const sentences = [...render({}, d).matchAll(/<ul class="cdem-sentences" data-calibration-sentences="[^"]*"[^>]*>(.*?)<\/ul>/gs)].map((m) => textOf(m[1])).join(' ');
      expect(sentences.length).toBeGreaterThan(300);
      expect(sentences).not.toMatch(AGREE);
      expect(sentences).not.toMatch(/(?<!not )within the band|(?<!fuera de la banda; )dentro de la banda/);
    }
  });
  it('the calibration table has the three rows of the chosen point, each with the verdict, the held-out word and, on the reduction ratio when the document says so, the reason', () => {
    const point = run.points[0];
    const html = renderToStaticMarkup(<SecondCaseTable run={run} point={point} />);
    expect((html.match(/data-quantity=/g) ?? []).length).toBe(3);
    expect(html).toContain(`data-second-case="${secondCaseName(run).en}"`);
    for (const q of QS3) {
      const c = point.verdicts[SECOND_PAIR][q];
      const row = html.match(new RegExp(`<tr[^>]*data-quantity="${q}"[^>]*>(.*?)</tr>`, 's'))![1];
      expect(textOf(row)).toContain(heldOutWord(c.held_out).en);
      expect(textOf(row)).toContain(verdictWord(verdictState(c)).en);
    }
  });
});
const AGREE = /agree|agreement|matches|in line|coincide|concuerda|coinciden/i;

describe('DM-020: the limits of the comparison are shown beside the verdicts', () => {
  it('adversarial: every limit of the comparison is shown in both languages', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const other = lang === 'en' ? 'es' : 'en';
      const html = render();
      const text = textOf(html);
      const codes = limitSchema.$defs.limit.properties.code.enum;
      expect(run.limits.map((l) => l.code).sort()).toEqual([...codes].sort());
      for (const row of limitRows(run)) {
        expect(html).toContain(`data-limit="${row.code}"`);
        expect(text).toContain(row.sentence[lang]);
        expect(text).not.toContain(row.sentence[other]);
        expect(text).toContain(row.source.replace(/'/g, "'"));
      }
      expect(text).toContain(lang === 'es' ? 'Lo que esta comparación no puede zanjar' : 'What this comparison cannot settle');
      expect(text).not.toContain(lang === 'es' ? 'What this comparison cannot settle' : 'Lo que esta comparación no puede zanjar');
    }
    setLang('en');
  });
  it('the limits stand in the verdict card, so a reader of a verdict sees them without leaving it, and a limit removed from a copy is absent', () => {
    const html = render();
    const card = html.slice(html.indexOf('data-verdict-table'), html.indexOf('data-model-card'));
    expect(card).toContain('data-limits');
    const d = copy(run);
    d.limits = d.limits.slice(1);
    expect(render({}, d as DemRun)).not.toContain(`data-limit="${run.limits[0].code}"`);
  });
});

describe('DM-014: the model of each case, the rules of the chosen point and the status of both runs', () => {
  it('the model card has one row per model setting with the two cases side by side, quoted sources as written, and the rows that differ marked in words', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = renderToStaticMarkup(
        <ViewContext.Provider value={ctx}>
          <ModelCard run={run} point={run.points[0]} />
        </ViewContext.Provider>,
      );
      const f = (v: number, o?: { decimals?: number; digits?: number }) => formatNumber(v, lang, o);
      expect(textOf(html)).toContain(lang === 'es' ? 'El modelo de cada caso' : 'The model of each case');
      for (const r of modelRows(run, f)) {
        expect(html).toContain(`data-model-row="${r.id}"`);
        expect(html).toContain(`data-differs="${r.differs}"`);
        expect(textOf(html)).toContain(r.product.text[lang]);
        expect(textOf(html)).toContain(r.calibration.text[lang]);
        for (const q of [...r.product.quoted, ...r.calibration.quoted]) expect(textOf(html)).toContain(q);
      }
      expect(html).toContain(`<code>${run.model.package_settings}</code>`);
      for (const r of ruleRows(run.points[0])) {
        expect(html).toContain(`data-rule="${r.id}"`);
        expect(textOf(html)).toContain(r.name[lang]);
      }
    }
  });
  it('adversarial: a model with one setting changed in a copy flags that row alone, and the rules follow the chosen point', () => {
    const d = copy(run);
    d.second_case.model = JSON.parse(JSON.stringify(d.model));
    d.second_case.model.nip_angle_deg = d.model.nip_angle_deg + 2;
    const html = render({}, d as DemRun);
    expect([...html.matchAll(/data-model-row="(\w+)" data-differs="true"/g)].map((m) => m[1])).toEqual(['nip_angle_deg']);
    for (const p of run.points) {
      const text = textOf(render({ initialPoint: p.id }));
      for (const r of ruleRows(p)) expect(html).toContain(`data-rule="${r.id}"`);
      expect(text).toContain(`Replacements that kept the parent’s load`);
    }
  });
  it('the status line says the state of both runs of the chosen point when either did not complete, and a run of the calibration that stopped does not change the product’s line', () => {
    const calib = plantStop(copy(run), 1, 'second_case') as DemRun;
    const id = calib.points[1].id;
    const before = textOf(render({ initialPoint: id }, run));
    const html = render({ initialPoint: id }, calib);
    const status = [...html.matchAll(/<p class="cdem-status"[^>]*data-second-case-status[^>]*>(.*?)<\/p>/gs)].map((m) => textOf(m[1])).join(' ');
    expect(status).toContain(secondCaseName(calib, true).en);
    expect(status).toContain('The run did not complete');
    expect(status).toContain('during stroke 7');
    expect(status).not.toContain('The replay runs to the stop');
    const productLine = (h: string) => textOf(h.slice(h.indexOf('data-state-run'), h.indexOf('</p>', h.indexOf('data-state-run'))));
    expect(productLine(html)).toBe(productLine(render({ initialPoint: id }, run)));
    // both did not complete: both are said
    const both = plantStop(plantStop(copy(run), 1, 'second_case'), 1, 'simulation') as DemRun;
    const hb = render({ initialPoint: id }, both);
    expect(hb).toContain('data-second-case-status');
    expect(textOf(hb)).toContain('The run did not complete');
    // neither stopped: no second line
    const clean = copy(run);
    for (const p of clean.points) for (const side of ['simulation', 'second_case'] as const) p[side].status = 'complete';
    expect(render({ initialPoint: run.points[0].id }, clean as DemRun)).not.toContain('data-second-case-status');
    void before;
  });
  it('the product distribution draws the calibration’s product as a labelled dashed series, named with its short name; a run that stopped says so in the key', () => {
    const list = distributionCurves(run, run.points[0], plain);
    const sc = list.find((s) => s.id === 'second-case')!;
    expect(sc.values).toEqual(run.points[0].second_case.product ? [...run.points[0].second_case.product.passing_pct] : run.points[0].population_balance.product.sieves_mm.map(() => null));
    expect(sc.label.en).toContain(secondCaseName(run, true).en);
    expect(sc.dash).toBeTruthy();
    const keys = new Set(list.map((s) => s.color));
    expect(list.filter((s) => s.color === sc.color).length).toBe(1);
    expect(keys.has(sc.color)).toBe(true);
    const d = plantStop(copy(run), 0, 'second_case') as DemRun;
    expect(distributionCurves(d, d.points[0], plain).find((s) => s.id === 'second-case')!.label.en).toContain('before the stop');
  });
  it('the second case is a series of its own in the three charts: its own position, a token of the shell no other side uses, a ring and not a disc, its standard-error bar', () => {
    const src = readFileSync(new URL('./demModel.ts', import.meta.url), 'utf8');
    expect(sideOffset('second_case', CATEGORY.dx)).toBe(2 * CATEGORY.dx);
    const used = [...src.matchAll(/(measurement|simulation|population_balance|stopped|paper|second_case): '(--color-[a-z0-9-]+)'/g)].map((m) => [m[1], m[2]]);
    const sc = used.find((u) => u[0] === 'second_case')![1];
    expect(used.filter((u) => u[1] === sc)).toHaveLength(1);
    expect(sc).toMatch(/^--color-/);
    const overlay = (q: 'throughput' | 'net_power' | 'p80') => renderToStaticMarkup(<svg><ComparisonOverlay series={comparisonSeries(run, q)} at={(p) => ({ x: 60 + p.x * 100, y: 300 - p.y * 0.2 })} /></svg>);
    for (const q of ['throughput', 'net_power', 'p80'] as const) {
      const svg = overlay(q);
      const withValue = comparisonSeries(run, q).points.filter((p) => p.second_case.value !== null).length;
      expect((svg.match(/data-side="second_case"[^>]*data-calibration-mark=/g) ?? []).length).toBe(withValue);
      expect(svg).toContain('fill="var(--color-surface)"');
      expect((svg.match(/data-side="second_case" data-shape="ring(?:-cross)?"/g) ?? []).length).toBe(withValue);
      if (withValue && q !== 'p80') expect(svg).toContain(`stroke="var(${sc})"`);
    }
  });
});

// ----------------------------------------------------------------------------------------------------------------------------------
// BL-037: the leader of the P80 callout ends on drawn product when the frame holds any (DM-012).
// ----------------------------------------------------------------------------------------------------------------------------------
describe('DM-012: the leader of the P80 callout ends on the product', () => {
  const width = 420;
  const height = 560;
  /** What the stage draws for a frame: the transform of the section and the leader's target, exactly as the stage builds them. */
  const target = (p: DemPoint, frames: DemFrames, frame: number) => {
    const r = p.simulation.replay!;
    const g = r.geometry;
    const tf = stageTransform(g, width, height, 8, stageBounds(g, sphereTop(frames)));
    const closed = plateExtremes(r).closed;
    const plate = { x: r.plate_bottom_x_mm[frame], z: r.plate_bottom_z_mm[frame] };
    return { tf, g, closed, plate, t: calloutTargets(tf, g, plate, closed, { frames, frame }).find((x) => x.id === 'p80')!, fallback: calloutTargets(tf, g, plate, closed).find((x) => x.id === 'p80')! };
  };
  it('adversarial: the P80 leader ends on drawn product when the frame holds any', () => {
    let withProduct = 0;
    let without = 0;
    for (const p of run.points) {
      const r = p.simulation.replay!;
      const frames = (framesOf(p) as { data: DemFrames }).data;
      const step = Math.max(1, Math.floor(r.frames / 80));
      for (let i = 0; i < r.frames; i += step) {
        const { tf, g, closed, plate, t, fallback } = target(p, frames, i);
        const shapes = replayShapes(tf, g, frames, i, plate);
        const b = tf.bounds;
        // an independent reading of the frame: the spheres whose centre is below the discharge level and inside the drawn bounds
        const [s0, s1] = frameSpheres(frames, i);
        const cands: { x: number; z: number; k: number }[] = [];
        for (let s = s0; s < s1; s++) {
          const x = frames.data[s * 4];
          const z = frames.data[s * 4 + 2];
          if (z < g.discharge_z_mm && z >= b.zMin && x >= b.xMin && x <= b.xMax) cands.push({ x, z, k: s - s0 });
        }
        // the end never leaves the drawing
        expect(t.end.x).toBeGreaterThanOrEqual(0);
        expect(t.end.x).toBeLessThanOrEqual(width);
        expect(t.end.y).toBeGreaterThanOrEqual(0);
        expect(t.end.y).toBeLessThanOrEqual(height);
        if (cands.length === 0) {
          without += 1;
          // no product below the discharge level: the end is where it is without a frame
          expect(t.end).toEqual(fallback.end);
          expect(t.box).toEqual(fallback.box);
          continue;
        }
        withProduct += 1;
        const inside = shapes.circles.filter(([cx, cy, cr]) => Math.hypot(t.end.x - cx, t.end.y - cy) <= cr + 1e-6);
        expect(inside.length, `frame ${i} of ${p.id}`).toBeGreaterThan(0);
        // the one nearest the centre line of the discharge gap, so the end moves little from frame to frame
        const xc = (g.fixed_plate_x_mm + closed.x) / 2;
        const nearest = Math.min(...cands.map((c) => Math.abs(c.x - xc)));
        const chosen = inside.some(([cx, cy]) => cands.some((c) => Math.abs(Math.abs(c.x - xc) - nearest) < 1e-3 && Math.hypot(tf.px(c.x, c.z).x - cx, tf.px(c.x, c.z).y - cy) < 0.2));
        expect(chosen, `frame ${i} of ${p.id}`).toBe(true);
        // the subject's box is where the leader ends, so the leader still reaches its subject
        expect(t.end.x).toBeGreaterThanOrEqual(t.box.left);
        expect(t.end.x).toBeLessThanOrEqual(t.box.right);
        expect(t.end.y).toBeGreaterThanOrEqual(t.box.top);
        expect(t.end.y).toBeLessThanOrEqual(t.box.bottom);
        // its track stays where it was
        expect(t.approachY).toBe(fallback.approachY);
      }
    }
    expect(withProduct).toBeGreaterThan(0);
    expect(without).toBeGreaterThan(0);
  });
  it('the end is that of the frame at the cursor, also under reduced motion, and the stage passes the frame to the targets', () => {
    const src = readFileSync(new URL('./demReplay.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/calloutTargets\(tf, r\.geometry, plate, plateExtremes\(r\)\.closed, frames \? \{ frames, frame \} : null\)/);
    expect(src).toMatch(/const frame = frameBelow\(r, cursor\)/);
    const p = run.points[0];
    const frames = (framesOf(p) as { data: DemFrames }).data;
    const r = p.simulation.replay!;
    const { tf, g, closed, plate } = target(p, frames, 0);
    // a frame that moved the nearest sphere moves the end by less than the section's width
    const ends = [0, 1, 2].map((k) => calloutTargets(tf, g, plate, closed, { frames, frame: Math.min(r.frames - 1, Math.floor(r.frames / 2) + k) }).find((x) => x.id === 'p80')!.end);
    for (const e of ends) expect(Math.hypot(e.x - ends[0].x, e.y - ends[0].y)).toBeLessThan(width);
  });
  it('the leaders keep their tracks: the callouts without a frame are those they were, and the other two leaders do not move with the frame', () => {
    const p = run.points[0];
    const frames = (framesOf(p) as { data: DemFrames }).data;
    const r = p.simulation.replay!;
    const { tf, g, closed, plate } = target(p, frames, 0);
    const base = calloutTargets(tf, g, plate, closed);
    const withFrame = calloutTargets(tf, g, plate, closed, { frames, frame: Math.floor(r.frames / 2) });
    expect(withFrame.filter((t) => t.id !== 'p80')).toEqual(base.filter((t) => t.id !== 'p80'));
    expect(withFrame.find((t) => t.id === 'p80')!.approachY).toBe(base.find((t) => t.id === 'p80')!.approachY);
  });
});

// ----------------------------------------------------------------------------------------------------------------------------------
// DM-017, the new measures of the browser check: the zero line of the three comparison plots (BL-036), the calibration's marks, the end of the
// P80 leader (BL-037), the limits list and the model card. Each rule is run on a planted violation and on a clean input.
// ----------------------------------------------------------------------------------------------------------------------------------
import { calibrationMarkProblems, leaderProductProblems, limitLanguageProblems, limitsLayoutProblems, zeroLineProblems } from './dem.rules.mjs';

describe('DM-017: the rules of the new measures decide from measured boxes and strings', () => {
  const row = (zeros: number[], top = 300) => zeros.map((z, i) => ({ id: ['throughput', 'net_power', 'p80'][i], zeroY: z, card: { left: 100 + i * 400, top } }));
  it('adversarial: three plots whose zero lines differ by more than a pixel in a row are reported, with the charts named', () => {
    expect(zeroLineProblems(row([512, 512, 512]))).toEqual([]);
    expect(zeroLineProblems(row([512, 512.6, 512.2]))).toEqual([]);
    const p = zeroLineProblems(row([512, 512, 540]));
    expect(p).toHaveLength(2);
    expect(p[0]).toContain('throughput');
    expect(p[0]).toContain('p80');
    expect(p[0]).toContain('28');
  });
  it('charts on different rows (a phone stacks the cards) are not compared; a row of two compares the two', () => {
    const stacked = [{ id: 'throughput', zeroY: 400, card: { left: 16, top: 300 } }, { id: 'net_power', zeroY: 900, card: { left: 16, top: 800 } }, { id: 'p80', zeroY: 1500, card: { left: 16, top: 1400 } }];
    expect(zeroLineProblems(stacked)).toEqual([]);
    const two = [{ id: 'throughput', zeroY: 400, card: { left: 16, top: 300 } }, { id: 'net_power', zeroY: 430, card: { left: 600, top: 300 } }, { id: 'p80', zeroY: 1500, card: { left: 16, top: 1400 } }];
    expect(zeroLineProblems(two)).toHaveLength(1);
  });
  it('adversarial: a mark of the calibration outside the plotting range is reported, and one inside passes', () => {
    const plot = { left: 60, right: 340, top: 40, bottom: 260 };
    expect(calibrationMarkProblems([{ id: '63-52', box: { left: 100, right: 107, top: 100, bottom: 107 } }], plot)).toEqual([]);
    const p = calibrationMarkProblems([{ id: '63-52', box: { left: 100, right: 107, top: 300, bottom: 307 } }, { id: '16-13.2', box: { left: 330, right: 350, top: 100, bottom: 107 } }], plot);
    expect(p).toHaveLength(2);
    expect(p[0]).toContain('"63-52"');
    expect(p[0]).toContain('outside the plotting range');
  });
  it('adversarial: a P80 leader that ends on empty ground while the frame shows product below the discharge level is reported', () => {
    const area = { left: 0, right: 300, top: 0, bottom: 400 };
    const circles = [[150, 260, 4], [90, 300, 3]];
    expect(leaderProductProblems({ end: { x: 150, y: 260 }, circles, level: 240, area })).toEqual([]);
    expect(leaderProductProblems({ end: { x: 151, y: 262 }, circles, level: 240, area })).toEqual([]);
    const p = leaderProductProblems({ end: { x: 60, y: 240 }, circles, level: 240, area });
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('empty ground');
    // a frame without product below the level: the end is wherever it is
    expect(leaderProductProblems({ end: { x: 60, y: 240 }, circles: [[150, 100, 4]], level: 240, area })).toEqual([]);
    // a sphere outside the drawn area is not product the leader could end on
    expect(leaderProductProblems({ end: { x: 60, y: 240 }, circles: [[150, 500, 4]], level: 240, area })).toEqual([]);
    // the end outside the drawing is reported
    expect(leaderProductProblems({ end: { x: 350, y: 260 }, circles: [[350, 260, 4]], level: 240, area })[0]).toContain('leaves the drawing');
  });
  const card = { left: 20, right: 1260, top: 100, bottom: 900 };
  const good = { limits: { box: { left: 40, right: 1240, top: 300, bottom: 600 }, card, items: 5, scrollWidth: 1200, clientWidth: 1200 }, model: { box: { left: 40, right: 1240, top: 100, bottom: 400 }, card, scrollWidth: 1200, clientWidth: 1200 } };
  it('adversarial: a limits list or a model card that is missing, outside its card, scrolling sideways or empty is reported', () => {
    expect(limitsLayoutProblems(good)).toEqual([]);
    expect(limitsLayoutProblems({ ...good, limits: null })[0]).toContain('limits list is not on the page');
    expect(limitsLayoutProblems({ ...good, model: null })[0]).toContain('model card is not on the page');
    expect(limitsLayoutProblems({ ...good, limits: { ...good.limits, box: { ...good.limits.box, right: 1500 } } })[0]).toContain('limits list lies outside its card');
    expect(limitsLayoutProblems({ ...good, model: { ...good.model, scrollWidth: 1800 } })[0]).toContain('model card scrolls sideways');
    expect(limitsLayoutProblems({ ...good, limits: { ...good.limits, items: 0 } })[0]).toContain('no item');
  });
  it('adversarial: an English limit sentence on the Spanish page is reported; the English page and a translated page pass', () => {
    const english = { feed: 'How the batch was fed is not stated.', spheres: 'The particles are spheres.' };
    expect(limitLanguageProblems({ lang: 'en', items: [{ code: 'feed', text: english.feed }], english })).toEqual([]);
    expect(limitLanguageProblems({ lang: 'es', items: [{ code: 'feed', text: 'No se indica cómo se alimentó el lote.' }, { code: 'spheres', text: 'Las partículas son esferas.' }], english })).toEqual([]);
    const p = limitLanguageProblems({ lang: 'es', items: [{ code: 'feed', text: 'No se indica. How the batch was fed is not stated.' }], english });
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('feed');
    expect(limitLanguageProblems({ lang: 'es', items: [], english })[0]).toContain('no limit');
  });
  it('the browser script hands the new measurements to these rules', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    for (const rule of ['zeroLineProblems', 'calibrationMarkProblems', 'leaderProductProblems', 'limitsLayoutProblems', 'limitLanguageProblems']) expect(b).toContain(rule);
    expect(b).toContain('data-calibration-mark');
    expect(b).toContain('[data-limits]');
    expect(b).toContain('[data-model-card]');
  });
  it('the stage exposes the discharge level and the drawn area beside its shapes, for the check of the leader', () => {
    const p = run.points[0];
    const r = p.simulation.replay!;
    const tf = stageTransform(r.geometry, 400, 500, 8, stageBounds(r.geometry));
    const shapes = replayShapes(tf, r.geometry, null, 0, { x: r.plate_bottom_x_mm[0], z: r.plate_bottom_z_mm[0] });
    expect(shapes.level).toBeCloseTo(tf.px(0, r.geometry.discharge_z_mm).y, 1);
    expect(shapes.area[0]).toBeLessThan(shapes.area[2]);
    expect(shapes.area[1]).toBeLessThan(shapes.area[3]);
  });
});

// ----------------------------------------------------------------------------------------------------------------------------------
// The review of 2026-12-02: B1 (the screen-reader layer), M1 (the stopped marks) and M2 (the key).
// ----------------------------------------------------------------------------------------------------------------------------------
const CHART_QUANTITIES_FOR_TEST = ['throughput', 'net_power', 'p80'] as const;
/** The committed document with every run of both cases complete: a document that holds no stopped mark. */
function okOnly(): DemRun {
  const d = copy(run);
  for (const p of d.points)
    for (const k of ['simulation', 'second_case'] as const) {
      const r = p[k] as Mutable<DemPoint['simulation']>;
      r.status = 'complete';
    }
  return d as DemRun;
}
describe('B1, M1 and M2 of the review of 2026-12-02: the reader layer, the stopped marks and the key of the comparison charts', () => {
  const layerOf = (html: string, id: string) => html.match(new RegExp(`<div class="sr-only" data-reader-layer="${id}">([\\s\\S]*?)</table></div>`))![1];
  const rowsOf = (layer: string) => [...layer.matchAll(/<tr>([\s\S]*?)<\/tr>/g)].map((m) => [...m[1].matchAll(/<t[hd][^>]*>([\s\S]*?)<\/t[hd]>/g)].map((c) => textOf(c[1]).trim()));
  it('each comparison chart and the distribution have a reader table with a row per feed class (per size) beside the shell’s own chart, which is not hidden', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = render();
      for (const q of CHART_QUANTITIES_FOR_TEST) {
        const all = rowsOf(layerOf(html, q));
        const expected = run.points.map((p) => `${feedClassText(p.feed_class, (v, o) => formatNumber(v, lang, o))} mm`);
        expect(all.slice(1).map((r) => r[0])).toEqual(expected);
        const summary = textOf(layerOf(html, q).match(/<p data-reader-summary="">([\s\S]*?)<\/p>/)![1]).trim();
        expect(readerTableProblems({ id: q, lang, expected, head: all[0], rows: all.slice(1), summary })).toEqual([]);
      }
      expect(html).toContain('data-reader-layer="distribution"');
      expect(html).not.toContain('data-shell-chart-hidden');
    }
  });
  it('the reader table says the model’s caption in the page language', () => {
    setLang('es');
    const html = render();
    const layer = comparisonReader(comparisonSeries(run, 'p80', plain), plain, 'es');
    expect(textOf(layerOf(html, 'p80'))).toContain(layer.caption);
  });
  it('adversarial: the rule reports a row that is a drawing offset and a summary that ignores a drawn series', () => {
    const ok = { id: 'q', expected: ['63/52 mm', '31.5/26.5 mm'], head: ['Feed class', 'A (kW)', 'B (kW)'], rows: [['63/52 mm', '1.5 kW', '9.1 kW'], ['31.5/26.5 mm', '2.5 kW', '3.5 kW']], summary: 'Lowest 1.5 kW, highest 9.1 kW.' };
    expect(readerTableProblems(ok)).toEqual([]);
    expect(readerTableProblems({ ...ok, rows: [['0.83', '1.5 kW', '9.1 kW'], ok.rows[1]] }).join(' ')).toContain('drawing offset');
    expect(readerTableProblems({ ...ok, summary: 'Lowest 1.5 kW, highest 3.5 kW.' }).join(' ')).toContain('highest value');
    expect(readerTableProblems({ ...ok, rows: [ok.rows[0], ['31.5/26.5 mm', '2.5 kW']] }).join(' ')).toContain('cells');
    expect(readerTableProblems({ ...ok, expected: ['63/52 mm'] }).join(' ')).toContain('chart draws');
  });
  it('adversarial: M1: where the calibration stopped its mark is its own ring with a cross, and the particle simulation’s stopped product has a bar: planted stops, nothing typed', () => {
    const d = copy(run);
    plantStop(d, 0, 'second_case');
    plantStop(d, 0, 'simulation');
    const series = comparisonSeries(d as DemRun, 'p80');
    const svg = renderToStaticMarkup(<svg><ComparisonOverlay series={series} at={(p) => ({ x: 60 + p.x * 100, y: 300 - p.y * 10 })} /></svg>);
    const stoppedCal = series.points.filter((p) => p.second_case.value !== null && p.second_case.stopped);
    const stoppedSim = series.points.filter((p) => p.simulation.value !== null && p.simulation.stopped);
    expect(stoppedCal.length).toBeGreaterThan(0);
    expect(stoppedSim.length).toBeGreaterThan(0);
    expect((svg.match(/data-shape="ring-cross"/g) ?? []).length).toBe(stoppedCal.length);
    expect((svg.match(/data-calibration-mark="[^"]*" data-stopped=""/g) ?? []).length).toBe(stoppedCal.length);
    expect((svg.match(/data-shape="disc-bar"/g) ?? []).length).toBe(stoppedSim.length);
    const plainSvg = renderToStaticMarkup(<svg><ComparisonOverlay series={comparisonSeries(okOnly(), 'p80')} at={(p) => ({ x: p.x, y: p.y })} /></svg>);
    expect(plainSvg).not.toContain('disc-bar');
    expect(plainSvg).not.toContain('ring-cross');
  });
  it('M1 and M2: the key says every entry with a glyph of its own shape; the stopped calibration and the stopped simulation differ from every other entry in shape, also where both stopped at one point', () => {
    const d = copy(run);
    plantStop(d, 0, 'second_case');
    plantStop(d, 0, 'simulation');
    const key = comparisonKey(comparisonSeries(d as DemRun, 'p80', plain));
    expect(key.map((e) => e.id)).toEqual(expect.arrayContaining(['second-case-stopped', 'simulation-stopped']));
    expect(keyGlyphProblems(key)).toEqual([]);
    const shape = (id: string) => key.find((e) => e.id === id)!.shape;
    expect(shape('second-case')).toBe('ring');
    expect(shape('second-case-stopped')).not.toBe(shape('second-case'));
    expect(shape('second-case-stopped')).not.toBe(shape('simulation-stopped'));
    // the stopped calibration is drawn in the calibration's own token, not in the grey of the stopped simulation
    expect(key.find((e) => e.id === 'second-case-stopped')!.color).toBe(key.find((e) => e.id === 'second-case')!.color);
    expect(key.find((e) => e.id === 'second-case-stopped')!.color).not.toBe(key.find((e) => e.id === 'simulation-stopped')!.color);
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = render({}, d as DemRun);
      expect(html).toMatch(/data-key-id="second-case" data-glyph="ring"/);
      expect(html).toMatch(/data-key-id="second-case-stopped" data-glyph="ring-cross"/);
      expect(html).toMatch(/data-key-id="simulation-stopped" data-glyph="disc-bar"/);
    }
  });
  it('adversarial: the key rule reports a stopped mark in another side’s colour', () => {
    const base = [
      { id: 'measurement', shape: 'square', color: '--a' },
      { id: 'second-case', shape: 'ring', color: '--c' },
      { id: 'second-case-stopped', shape: 'ring-cross', color: '--c' },
    ];
    expect(keyGlyphProblems(base)).toEqual([]);
    expect(keyGlyphProblems([base[0], base[1], { ...base[2], color: '--a' }]).join(' ')).toContain('colour token');
  });
  it('m11: the key of the distribution gives each curve the dash it is drawn with, the calibration’s dash-dot included', () => {
    const p = run.points[0];
    const html = render({ initialPoint: p.id });
    const dash = distributionCurves(run, p, plain).find((s) => s.id === 'second-case')!.dash!.join(' ');
    expect(html).toContain(`data-key-id="second-case" data-glyph="line" data-color="--color-step-5" data-dash="${dash}"`);
  });
  it('the browser script hands the reader table and the key to their rules', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    for (const rule of ['readerTableProblems', 'keyGlyphProblems']) expect(b).toContain(rule);
    expect(b).toContain('[data-reader-layer]');
    expect(b).toContain('[data-cdem-key]');
  });
});

describe('M3: the model card and the Sources card say what the calibration read, with the document’s source', () => {
  it('the calibration’s column has a row with the sieve and the source as written, and the Sources card the same source, in both languages', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const num = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, lang, o);
      const html = render();
      const row = html.match(/<tr data-observation-row=""[\s\S]*?<\/tr>/)?.[0] ?? null;
      expect(observationRowProblems({ lang, row: row ? textOf(row) : null, sieve: num(run.second_case.observation.sieve_mm, { digits: 3 }), source: run.second_case.observation.source })).toEqual([]);
      const sources = html.match(/data-sources=""[\s\S]*?<\/dl>/)![0];
      expect(textOf(sources)).toContain(run.second_case.observation.source);
      expect(sources).toContain('data-calibration-observation');
    }
  });
  it('adversarial: the rule reports a missing row, a missing sieve and a source that is not quoted', () => {
    expect(observationRowProblems({ lang: 'en', row: null, sieve: '13.2', source: 'S' })[0]).toContain('no row');
    expect(observationRowProblems({ lang: 'en', row: 'read 5 mm: S', sieve: '13.2', source: 'S' }).join(' ')).toContain('sieve 13.2');
    expect(observationRowProblems({ lang: 'es', row: 'leyó 13,2 mm', sieve: '13,2', source: 'S' }).join(' ')).toContain('source');
    expect(observationRowProblems({ lang: 'en', row: 'read 13.2 mm: S', sieve: '13.2', source: 'S' })).toEqual([]);
  });
  it('the browser script measures the observation row and hands it to its rule', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    expect(b).toContain('observationRowProblems');
    expect(b).toContain('[data-observation-row]');
  });
});

describe('the minor findings of the review of 2026-12-02, on the page', () => {
  it('m3: the P80 card’s calibration note does not claim bars, the other two do', () => {
    const html = render();
    expect((html.match(/data-calibration-note=""[^>]*>[^<]*Its bars are one standard error over its steady window/g) ?? []).length).toBe(2);
    expect((html.match(/data-third-case-note=""[^>]*>[^<]*Its bars are one standard error over its steady window/g) ?? []).length).toBe(2);
  });
  it('m5: the counters of a stopped calibration run say up to its stop, in the rule table header; the complete one does not', () => {
    const d = copy(run);
    plantStop(d, 0, 'second_case');
    expect(textOf(render({ initialPoint: d.points[0].id }, d as DemRun))).toContain('up to its stop at stroke 7');
    const whole = run.points.find((p) => p.second_case.status === 'complete')!;
    expect(textOf(render({ initialPoint: whole.id }))).not.toContain('up to its stop');
  });
  it('m8: the unavailable sentence has no capital letter after the colon, in both languages', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const reason = { en: 'The particle simulation was not baked in this build.', es: 'La simulación de partículas no se generó en esta versión.' };
      const t = textOf(renderToStaticMarkup(<DemUnavailable reason={reason} />));
      expect(t).toMatch(/: (the particle simulation was not baked|la simulación de partículas no se generó)/);
      expect(t).not.toMatch(/: [A-ZÁÉÍÓÚÑ]/);
    }
    expect(bareReason({ en: 'The X', es: 'La X' }, 'en')).toBe('the X');
    expect(bareReason({ en: 'SDD gate failed', es: 'x' }, 'en')).toBe('SDD gate failed');
  });
  it('m10: the point buttons of the page say the state of both cases when they differ', () => {
    const d = copy(run);
    plantStop(d, 1, 'second_case');
    const html = textOf(render({}, d as DemRun));
    expect(html).toContain(`${feedClassText(d.points[1].feed_class, plain)} mm: complete; calibration stopped`);
  });
  it('adversarial: m7: the page says a document baked by another version is stale, with the readiness line unchanged', () => {
    // another version than the document's, made from it (no version is written in code: check_version_coherence)
    const other = run.engine_version.replace(/\d$/, (c) => String((Number(c) + 1) % 10));
    const html = textOf(render({ buildVersion: other }));
    expect(html).toContain(`Stale bake: Baked by ${run.engine_version}; the product is ${other}.`);
    expect(textOf(render({ buildVersion: run.engine_version }))).not.toContain('Stale bake');
    setLang('es');
    expect(textOf(render({ buildVersion: other }))).toContain('Generación desactualizada: Generado por');
  });
  it('adversarial: m6 and m5: the width and alignment rules report a held-out column of 60 px wrapped to 7 lines and a value under the next column’s header', () => {
    expect(columnWidthProblems([{ id: 'held out at 31.5/26.5', width: 60, lines: 7 }]).join(' ')).toMatch(/60 px wide.*wraps to 7 lines/);
    expect(columnWidthProblems([{ id: 'held out', width: 190, lines: 3 }])).toEqual([]);
    const hdr = { left: 100, right: 200, top: 0, bottom: 20 };
    expect(columnAlignmentProblems([{ id: 'product', header: hdr, cells: [{ left: 480, right: 520, top: 30, bottom: 50 }] }]).join(' ')).toContain('outside its header');
    expect(columnAlignmentProblems([{ id: 'product', header: hdr, cells: [{ left: 110, right: 150, top: 30, bottom: 50 }] }])).toEqual([]);
  });
  it('the browser script hands the alignment and the width of the tables to their rules', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    for (const rule of ['columnAlignmentProblems', 'columnWidthProblems']) expect(b).toContain(rule);
    expect(b).toContain('[data-rules-table]');
    expect(b).toContain('.cdem-held-out');
  });
  it('adversarial: WK-005: a header left over right-aligned numbers is reported with its table and column; the shell\'s own alignment passes; the build check hands every table to the rule', () => {
    const table = (align: string) => [{ id: 'hmTable', columns: [{ header: 'Point', align: 'left', cells: ['left'] }, { header: 'Size exponent', align, cells: ['right'] }] }];
    expect(headerAlignProblems(table('left'))).toEqual(['the header "Size exponent" of the table "hmTable" is left-aligned over right-aligned cells']);
    expect(headerAlignProblems(table('right'))).toEqual([]);
    expect(headerAlignProblems([{ id: 'mixed', columns: [{ header: 'A', align: 'right', cells: ['right', 'left'] }] }])).toHaveLength(1);
    const walk = readFileSync(new URL('../workbench/tables.browser.mjs', import.meta.url), 'utf8');
    expect(walk).toContain('headerAlignProblems(found)');
    expect(readFileSync(new URL('../pages/story.browser.mjs', import.meta.url), 'utf8')).toContain('tableChecks({ browser, base, ok })');
    // the rule that set the text columns of the verdict tables names those tables, never the whole card
    const css = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
    expect(css).not.toMatch(/\.cdem-vt \.caos-table thead th:nth-child/);
  });
  it('adversarial: G19 of the gate on the view: the number rule reports a number broken across lines and passes one on a single line', () => {
    expect(numberBreakProblems([{ id: 'product: 17,5 mm', text: '17,5', lines: 3 }]).join(' ')).toBe('"17,5" breaks across 3 lines (product: 17,5 mm)');
    expect(numberBreakProblems([{ id: 'product: 17,5 mm', text: '17,5', lines: 1 }])).toEqual([]);
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    expect(b).toContain('numberBreakProblems(m.numbers)');
    expect(b).toContain("'[data-model-table], .cdem-vt table'");
  });
  it('adversarial: the number rule leaves out the digits of a cited link or DOI, which may wrap, and still reports a quantity broken beside one', () => {
    const doi = 'https://doi.org/10.1103/PhysRevE.71.051303;';
    expect(isReferenceWord(doi)).toBe(true);
    expect(isReferenceWord('(doi:10.3390/min10080717)')).toBe(true);
    expect(isReferenceWord('10.1016/j.powtec.2024.120178')).toBe(true);
    for (const w of ['71,05', '17.5', '1 285', '63/52', 'v0.8.0', undefined]) expect(isReferenceWord(w)).toBe(false);
    // the story check's finding on 2026-12-06: the DOI of Zuriguel et al. 2005 in the product's case wraps at 1280 px
    expect(numberBreakProblems([{ id: 'by level', text: '71.051303', word: doi, lines: 2 }])).toEqual([]);
    expect(numberBreakProblems([{ id: 'by level', text: '17,5', word: '17,5', lines: 2 }])).toEqual(['"17,5" breaks across 2 lines (by level)']);
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    expect(b).toMatch(/text: m\[0\], word, lines: tops\.size/);
  });
  it('adversarial: the model card gives each case a third of the table only where it is a table (900 px and wider), never in the stacked rows of a phone', () => {
    const css = readFileSync(new URL('../workbench/workbench.css', import.meta.url), 'utf8');
    const at = css.indexOf('.cdem-model [data-model-table] td {');
    expect(at).toBeGreaterThan(0);
    const open = css.lastIndexOf('@media', at);
    expect(css.slice(open, at)).toMatch(/^@media \(min-width: 900px\) \{\s*$/);
    expect(css.slice(at, css.indexOf('}', at))).toContain('width: calc((100% - 17rem) / 3)');
  });
});

const okIndex = run.points.indexOf(okPoint);

// ----------------------------------------------------------------------------------------------------------------------------------
// c8: the four charts hand the shell one series, the view draws every other side, the readout, the rules of the new measures.
// ----------------------------------------------------------------------------------------------------------------------------------
import { comparisonShellSeries, DistributionOverlay, SHELL_MARKER_PX, SQUARE_HALF } from './dem';
import { distributionChart, SIDE_NAME } from './demModel';
import { hiddenFocusProblems, keyClearProblems, markCountProblems, markShapeProblems, overflowProblems, overlayInsideProblems, settingLabelProblems, shellChartProblems, shellDescriptionProblems } from './dem.rules.mjs';

describe('N1 and the reserved-class gate: each chart hands the shell one series and the view draws the rest', () => {
  it('the comparison charts hand the shell exactly one series, the measurement, named by the view’s name for it; the distribution hands it the measured sieves', () => {
    for (const q of CHART_QUANTITIES_FOR_TEST) {
      const list = comparisonShellSeries(comparisonSeries(run, q, plain));
      expect(list).toHaveLength(1);
      expect(list[0].id).toBe('measurement');
      expect(list[0].label).toEqual(SIDE_NAME.measurement);
      expect(list[0].size).toBe(SHELL_MARKER_PX);
      // the measurement at the three feed classes, as the document states it
      expect(list[0].values).toEqual(comparisonSeries(run, q, plain).points.map((p) => p.measurement.value));
    }
    for (const p of run.points) {
      const list = distributionSeries(run, p, plain);
      expect(list).toHaveLength(1);
      expect(list[0].label).toEqual({ en: 'Measured sieves', es: 'Tamices medidos' });
      expect(list[0].values).toEqual(distributionChart(run, p, plain).measured);
      expect(list[0].x).toBeUndefined();
    }
  });
  it('adversarial: the page holds no key of the shell, no chart inside a hidden wrapper and no marker of one (any state: complete, stopped, both stopped)', () => {
    const both = copy(run);
    plantStop(both, 0, 'simulation');
    plantStop(both, 0, 'second_case');
    for (const doc of [run, stoppedDoc(), both as DemRun]) {
      for (const lang of ['en', 'es'] as const) {
        setLang(lang);
        const html = render({}, doc);
        // the per-stroke chart of the masses has two series and keeps the shell's key: the four charts of this change are the three comparisons and the distribution
        const blocks = [...CHART_QUANTITIES_FOR_TEST.map((q) => `data-comparison="${q}"`), 'data-distribution="'].map((m) => html.slice(html.indexOf(m), html.indexOf('</figure>', html.indexOf(m))));
        expect(blocks).toHaveLength(4);
        for (const b of blocks) {
          expect(b.length).toBeGreaterThan(200);
          expect(b).not.toContain('caos-chart-legend');
        }
        expect(html).not.toContain('data-shell-chart-hidden');
        // a chart is never inside an aria-hidden box: the only boxes hidden are the view's own overlays and the empty slot of a note
        for (const m of html.matchAll(/<div class="cdem-(?:axis-chart|distribution-chart)"([^>]*)>/g)) expect(m[1]).not.toContain('aria-hidden');
        expect((html.match(/cdem-axis-chart/g) ?? []).length).toBe(3);
        expect((html.match(/cdem-distribution-chart/g) ?? []).length).toBe(1);
      }
    }
    expect(css).not.toContain('caos-chart-legend');
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).not.toContain('data-shell-chart-hidden');
    expect(src).not.toMatch(/aria-hidden="true" data-shell/);
  });
  it('the shell’s marker under the measurement’s square is covered wholly by it', () => {
    expect(SQUARE_HALF).toBeGreaterThanOrEqual(SHELL_MARKER_PX / 2 + 1);
    const svg = renderToStaticMarkup(<svg><ComparisonOverlay series={comparisonSeries(run, 'throughput', plain)} at={(p) => ({ x: 60 + p.x * 100, y: 300 - p.y * 0.2 })} /></svg>);
    const squares = [...svg.matchAll(/data-side="measurement"[^>]*data-shape="square"[^>]*>(.*?)<\/g>/g)];
    expect(squares).toHaveLength(3);
    for (const s of squares) {
      expect(s[1]).toContain(`width="${2 * SQUARE_HALF}"`);
      expect(s[1]).toContain('fill="var(--color-fg)"');
    }
  });
  it('adversarial: the overlay draws one mark per value of each side, with the shape of its key entry, and none for a side with no value', () => {
    const d = copy(run);
    plantStop(d, 0, 'second_case');
    plantStop(d, 0, 'simulation');
    for (const doc of [run, d as DemRun]) {
      for (const q of CHART_QUANTITIES_FOR_TEST) {
        const series = comparisonSeries(doc, q, plain);
        const svg = renderToStaticMarkup(<svg><ComparisonOverlay series={series} at={(p) => ({ x: 60 + p.x * 100, y: 300 - p.y * 0.2 })} /></svg>);
        const marks = [...svg.matchAll(/<g data-mark="([^"]*)" data-side="([^"]*)" data-shape="([^"]*)"/g)].map((m) => ({ id: m[1], side: m[2], shape: m[3] }));
        for (const side of ['measurement', 'simulation', 'population_balance', 'second_case'] as const) {
          const withValue = series.points.filter((p) => p[side].value !== null).length;
          expect(marks.filter((m) => m.side === side).length, `${q} ${side}`).toBe(withValue);
        }
        expect(marks.filter((m) => m.side === 'paper').length).toBe(series.points.filter((p) => p.paper !== null).length);
        const key = comparisonKey(series);
        expect(markShapeProblems(marks, key)).toEqual([]);
        expect(keyGlyphProblems(key)).toEqual([]);
        expect(svg).not.toContain('data-no-value');
        expect(svg).not.toContain('<text');
      }
    }
    const series = comparisonSeries(d as DemRun, 'p80', plain);
    const svg = renderToStaticMarkup(<svg><ComparisonOverlay series={series} at={(p) => ({ x: 60 + p.x * 100, y: 300 - p.y * 10 })} /></svg>);
    const stoppedCal = series.points.filter((p) => p.second_case.value !== null && p.second_case.stopped).length;
    const stoppedSim = series.points.filter((p) => p.simulation.value !== null && p.simulation.stopped).length;
    expect(stoppedCal).toBeGreaterThan(0);
    expect(stoppedSim).toBeGreaterThan(0);
    expect((svg.match(/data-shape="ring-cross"/g) ?? []).length).toBe(stoppedCal);
    expect((svg.match(/data-shape="disc-bar"/g) ?? []).length).toBe(stoppedSim);
    expect(svg).toContain('data-shape="triangle"');
    const clean = renderToStaticMarkup(<svg><ComparisonOverlay series={comparisonSeries(okOnly(), 'p80', plain)} at={(p) => ({ x: p.x, y: p.y })} /></svg>);
    expect(clean).not.toContain('ring-cross');
    expect(clean).not.toContain('disc-bar');
  });
  it('the notes name a mark by its shape and a line by its pattern, in both languages, never by colour alone', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const t = textOf(render());
      expect(t).not.toMatch(/Magenta|magenta|Marca magenta/);
      expect(t).toContain(lang === 'es' ? 'Rombo: la simulación propia del artículo' : 'Diamond: the paper’s own simulation');
      // the distribution's note describes the lines as drawn: the population balance is not solid
      expect(t).toContain(lang === 'es' ? 'Línea continua: la simulación de partículas' : 'Solid line: the particle simulation');
      expect(t).toContain(lang === 'es' ? 'Rayas largas: el balance poblacional' : 'Long dashes: the population balance');
      expect(t).toContain(lang === 'es' ? 'Rayas cortas' : 'Short dashes');
      expect(t).toContain(lang === 'es' ? 'Raya y punto' : 'Dash-dot');
      expect(t).not.toMatch(lang === 'es' ? /Segmentadas: el balance/ : /Dashed: the population balance/);
    }
  });
});

describe('N1: the distribution’s own overlay draws the curves, the setting marks and their labels on the log axis, inside the plot', () => {
  const lo = 0.8;
  const hi = 80;
  const plot = { left: 60, top: 40, width: 400, height: 210 };
  const px = (x: number, view: [number, number] = [lo, hi]) => plot.left + ((Math.log10(x) - Math.log10(view[0])) / (Math.log10(view[1]) - Math.log10(view[0]))) * plot.width;
  const py = (y: number) => plot.top + plot.height - (y / 105) * plot.height;
  /** an unclamped map from data to pixels on a view, so a path through a point outside the view would stand outside the plot box */
  const atOn = (view: [number, number]) => (p: { x: number; y: number }) => ({ x: px(p.x, view), y: py(p.y) });
  const overlay = (doc: DemRun, point: DemPoint, view: [number, number] = [lo, hi]) =>
    renderToStaticMarkup(
      <svg>
        <DistributionOverlay chart={distributionChart(doc, point, plain)} at={atOn(view)} plot={plot} view={{ x: view, y: [0, 105], xLog: true }} labels={{ closed: 'closed 7.5', open: 'open 17.5' }} />
      </svg>,
    );
  const point = run.points[okIndex];
  const nums = (d: string) => [...d.matchAll(/-?\d+(?:\.\d+)?(?:e-?\d+)?/g)].map((m) => Number(m[0]));
  const pathOf = (svg: string, id: string) => svg.match(new RegExp(`<path data-curve="${id}"[^>]*? d="([^"]*)"`))?.[1] ?? null;
  it('every curve is a path with the pattern and width of the design; the measured sieves are squares', () => {
    const svg = overlay(run, point);
    const chart = distributionChart(run, point, plain);
    for (const c of chart.curves) {
      const tag = svg.match(new RegExp(`<path data-curve="${c.id}"[^>]*>`))?.[0] ?? '';
      expect(tag, c.id).not.toBe('');
      expect(tag).toContain(`stroke="var(${c.color})"`);
      expect(tag).toContain(`stroke-width="${c.width}"`);
      if (c.dash) expect(tag).toContain(`stroke-dasharray="${c.dash.join(' ')}"`);
      else expect(tag).not.toContain('stroke-dasharray');
    }
    const sieves = chart.measured.filter((v) => v !== null).length;
    expect((svg.match(/data-side="measured" data-shape="square"/g) ?? []).length).toBe(sieves);
  });
  it('adversarial: a missing value breaks the path: the particle simulation states nothing below its smallest sphere, and a planted gap splits a curve', () => {
    const chart = distributionChart(run, point, plain);
    const sim = chart.curves.find((c) => c.id === 'simulation')!;
    const first = sim.values.findIndex((v) => v !== null);
    expect(first).toBeGreaterThan(0);
    const d = pathOf(overlay(run, point), 'simulation')!;
    const n = nums(d);
    expect(d.startsWith('M')).toBe(true);
    expect(n[0]).toBeCloseTo(px(chart.x[first]), 6);
    expect(n[0]).toBeGreaterThan(px(chart.x[0]) + 1);
    const gap = copy(run);
    const pb = gap.points[okIndex].population_balance.product.passing_pct as (number | null)[];
    const mid = Math.floor(pb.length / 2);
    pb[mid] = null;
    const split = pathOf(overlay(gap as DemRun, gap.points[okIndex] as DemPoint), 'pb')!;
    expect((split.match(/M/g) ?? []).length).toBe(2);
  });
  it('adversarial: a zoomed chart: every vertex of every path lies inside the plot box (the paths are cut at the edge, not drawn through a clamped point), and the setting mark outside the view is not drawn', () => {
    const view: [number, number] = [10, 40];
    const svg = overlay(run, point, view);
    for (const m of svg.matchAll(/<path data-curve="([^"]*)"[^>]*? d="([^"]*)"/g)) {
      const n = nums(m[2]);
      for (let i = 0; i < n.length; i += 2) {
        expect(n[i], `${m[1]} x`).toBeGreaterThanOrEqual(plot.left - 1e-6);
        expect(n[i], `${m[1]} x`).toBeLessThanOrEqual(plot.left + plot.width + 1e-6);
      }
    }
    // a path that reaches the edge ends exactly on it (cut), it does not run along it
    const pb = nums(pathOf(svg, 'pb')!);
    expect(pb[0]).toBeCloseTo(plot.left, 3);
    expect(pb[pb.length - 2]).toBeCloseTo(plot.left + plot.width, 3);
    expect(svg).not.toContain('data-setting-mark="closed"');
    expect(svg).toContain('data-setting-mark="open"');
    expect(svg).not.toContain('data-setting-label="closed"');
    // measured sieves outside the view have no mark
    const inView = distributionChart(run, point, plain).x.filter((x, i) => distributionChart(run, point, plain).measured[i] !== null && x >= view[0] && x <= view[1]).length;
    expect((svg.match(/data-side="measured"/g) ?? []).length).toBe(inView);
  });
  it('the two setting marks are vertical dashed lines, their labels stand at the foot, the closed side’s left of its line and the open side’s right of its line, inside the plot', () => {
    const svg = overlay(run, point);
    const chart = distributionChart(run, point, plain);
    const line = (w: string) => svg.match(new RegExp(`<line data-setting-mark="${w}"[^>]*>`))![0];
    const attr = (tag: string, name: string) => Number(tag.match(new RegExp(` ${name}="([^"]*)"`))![1]);
    for (const [w, mm] of [['closed', chart.css_mm], ['open', chart.oss_mm]] as const) {
      const tag = line(w);
      expect(attr(tag, 'x1')).toBeCloseTo(px(mm), 6);
      expect(attr(tag, 'x2')).toBeCloseTo(px(mm), 6);
      expect(tag).toContain('stroke-dasharray');
      const lab = svg.match(new RegExp(`<text data-setting-label="${w}"[^>]*>`))![0];
      expect(attr(lab, 'y')).toBeLessThanOrEqual(plot.top + plot.height - 2);
      expect(attr(lab, 'y')).toBeGreaterThanOrEqual(plot.top + plot.height - 24);
      if (w === 'closed') {
        expect(lab).toContain('text-anchor="end"');
        expect(attr(lab, 'x')).toBeLessThan(px(mm));
      } else {
        expect(lab).toContain('text-anchor="start"');
        expect(attr(lab, 'x')).toBeGreaterThan(px(mm));
      }
    }
    expect(svg).toContain('closed 7.5');
    expect(svg).toContain('open 17.5');
  });
  it('the page draws the distribution through the overlay of ChartCallouts, with the labels of the two marks in both languages and no mark handed to the shell', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/<DistributionOverlay /);
    const card = src.slice(src.indexOf('function DistributionCard'), src.indexOf('/** The verdict table of a point'));
    expect(card).not.toMatch(/\bmarks=/);
    expect(card).toContain('ChartCallouts');
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const d = distributionChart(run, run.points[0], lang === 'es' ? numEs : plain);
      expect(card).toContain("closed ${num(d.css_mm, { digits: 3 })}");
      expect(card).toContain("cerrada ${num(d.css_mm, { digits: 3 })}");
      expect(d.css_mm).toBeLessThan(d.oss_mm);
    }
  });
});

describe('B1: the readout is what the shell announces, and it names every side', () => {
  it('the charts pass the readout functions of the model, in the page language', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toContain('readout={(i) => comparisonReadout(series, i, num, lang)}');
    expect(src).toContain('readout={(i) => distributionReadout(run, point, i, num, lang)}');
  });
  it('the reader table marks each column with its side and each cell with whether it holds a value', () => {
    const html = render();
    for (const q of CHART_QUANTITIES_FOR_TEST) {
      const layer = html.match(new RegExp(`<div class="sr-only" data-reader-layer="${q}">([\\s\\S]*?)</table></div>`))![1];
      const model = comparisonReader(comparisonSeries(run, q, plain), plain, 'en');
      expect([...layer.matchAll(/<th scope="col" data-side="([^"]*)"/g)].map((m) => m[1])).toEqual(model.sides);
      const flags = [...layer.matchAll(/<td data-has-value="(true|false)"/g)].map((m) => m[1] === 'true');
      expect(flags).toEqual(model.present.flatMap((r) => r));
    }
  });
});

describe('the rules of the new measures decide from measured values (c8)', () => {
  const box = (left: number, top: number, w = 10, h = 10) => ({ left, top, right: left + w, bottom: top + h });
  it('adversarial: keyGlyphProblems reports two entries of one shape and pattern, and passes the same shape with another pattern', () => {
    const ok = [
      { id: 'a', shape: 'line', color: '--x', dash: undefined },
      { id: 'b', shape: 'line', color: '--y', dash: '9 4' },
      { id: 'c', shape: 'line', color: '--y', dash: [4, 3] },
      { id: 'd', shape: 'square', color: '--z' },
    ];
    expect(keyGlyphProblems(ok)).toEqual([]);
    const p = keyGlyphProblems([...ok, { id: 'e', shape: 'line', color: '--w', dash: '9 4' }]);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('"b" and "e"');
    expect(keyGlyphProblems([ok[3], { id: 'f', shape: 'square', color: '--q' }])[0]).toContain('colour alone');
    // a plain disc is a shape like another: two of them are the violation, one is not
    expect(keyGlyphProblems([{ id: 'simulation', shape: 'disc', color: '--a' }])).toEqual([]);
    expect(keyGlyphProblems([{ id: 'simulation', shape: 'disc', color: '--a' }, { id: 'population-balance', shape: 'disc', color: '--b' }])).toHaveLength(1);
  });
  it('adversarial: markShapeProblems reports two sides with one shape and a shape drawn that the key does not have', () => {
    const key = [{ shape: 'square' }, { shape: 'disc' }, { shape: 'triangle' }];
    const marks = [{ id: '63-52', side: 'measurement', shape: 'square' }, { id: '63-52', side: 'simulation', shape: 'disc' }, { id: '63-52', side: 'population_balance', shape: 'triangle' }];
    expect(markShapeProblems(marks, key)).toEqual([]);
    expect(markShapeProblems([...marks, { id: '63-52', side: 'paper', shape: 'disc' }], key)[0]).toContain('simulation and paper');
    expect(markShapeProblems([...marks, { id: '63-52', side: 'second_case', shape: 'ring' }], key)[0]).toContain('no entry of that shape');
  });
  it('adversarial: markCountProblems reports a mark drawn for a cell with no value and a missing mark', () => {
    expect(markCountProblems({ id: 'p80', sides: [{ side: 'simulation', drawn: 3, withValue: 3 }] })).toEqual([]);
    expect(markCountProblems({ id: 'p80', sides: [{ side: 'simulation', drawn: 3, withValue: 2 }, { side: 'paper', drawn: 0, withValue: 1 }] })).toHaveLength(2);
  });
  it('adversarial: overlayInsideProblems reports a drawing outside the plot box, at rest or zoomed', () => {
    const plot = { left: 60, right: 460, top: 40, bottom: 250 };
    expect(overlayInsideProblems([{ id: 'curve pb', box: box(60, 100, 400, 80) }], plot)).toEqual([]);
    const p = overlayInsideProblems([{ id: 'curve pb', box: box(40, 100, 100, 20) }, { id: 'label open', box: box(450, 100, 40, 12) }], plot);
    expect(p).toHaveLength(2);
    expect(p[0]).toContain('"curve pb"');
    expect(p[0]).toContain('outside the plot box');
  });
  it('adversarial: shellChartProblems reports a key of the shell and more than one series column', () => {
    expect(shellChartProblems({ id: 'throughput', legends: 0, seriesColumns: 1 })).toEqual([]);
    expect(shellChartProblems({ id: 'throughput', legends: 1, seriesColumns: 6 })).toHaveLength(2);
  });
  it('adversarial: hiddenFocusProblems reports a focusable element inside a hidden subtree', () => {
    expect(hiddenFocusProblems([{ id: 'overlay', focusable: [] }])).toEqual([]);
    const p = hiddenFocusProblems([{ id: 'chart-wrapper', focusable: ['div.caos-chart-plot[tabindex=0]'] }]);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('chart-wrapper');
    expect(p[0]).toContain('tabindex=0');
  });
  it('adversarial: shellDescriptionProblems reports a description that omits the series, the lowest or the highest value, in the page’s number format', () => {
    const column = ['799 kg/h', '2,828 kg/h', '1,220 kg/h'];
    const text = 'Line chart, Throughput by feed class: 3 points. series measurement. Throughput: lowest 799 kg/h at 63/52, highest 2,828 kg/h at 16/13.2.';
    expect(shellDescriptionProblems({ id: 'q', lang: 'en', description: text, label: 'measurement', column })).toEqual([]);
    expect(shellDescriptionProblems({ id: 'q', lang: 'en', description: text.replace('2,828', '1,220'), label: 'measurement', column }).join(' ')).toContain('highest');
    expect(shellDescriptionProblems({ id: 'q', lang: 'en', description: text.replace('799', '800'), label: 'measurement', column }).join(' ')).toContain('lowest');
    expect(shellDescriptionProblems({ id: 'q', lang: 'en', description: text.replace('measurement', 'a, b'), label: 'measurement', column }).join(' ')).toContain('does not name its series');
    // Spanish: thousands with a point, decimals with a comma
    const es = 'Gráfico de líneas, Capacidad: máximo 2.828 kg/h en 16/13,2, mínimo 799 kg/h. serie medición.';
    expect(shellDescriptionProblems({ id: 'q', lang: 'es', description: es, label: 'medición', column: ['799 kg/h', '2.828 kg/h'] })).toEqual([]);
    expect(shellDescriptionProblems({ id: 'q', lang: 'es', description: es.replace('2.828', '1.220'), label: 'medición', column: ['799 kg/h', '2.828 kg/h'] }).join(' ')).toContain('highest');
    expect(shellDescriptionProblems({ id: 'q', description: '', label: 'x', column })[0]).toContain('no description');
  });
  it('adversarial: N2: overflowProblems reports a card, table or body wider than its box by more than a pixel', () => {
    expect(overflowProblems([{ id: 'the model card', scrollWidth: 337, clientWidth: 337 }, { id: 'a table', scrollWidth: 338, clientWidth: 337 }])).toEqual([]);
    const p = overflowProblems([{ id: 'the tbody of the rules table in the model card', scrollWidth: 440, clientWidth: 337 }]);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('model card');
    expect(p[0]).toContain('440');
  });
  it('adversarial: keyClearProblems reports a key that starts above the foot of what its chart draws, and passes one under it', () => {
    expect(keyClearProblems([{ id: 'the distribution', keyTop: 300, contentBottom: 300 }, { id: 'throughput', keyTop: 300.5, contentBottom: 301 }])).toEqual([]);
    const p = keyClearProblems([{ id: 'the distribution', keyTop: 262, contentBottom: 318 }]);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('the distribution');
    expect(p[0]).toContain('56 px');
  });
  it('the distribution card gives its chart a height of its own on a phone, so the key stands under the chart and not over it', () => {
    const flat = css.replace(/\r\n/g, '\n');
    const start = flat.indexOf('@media (max-width: 899px) {\n  .cdem-comparison-chart');
    expect(start).toBeGreaterThan(0);
    const narrow = flat.slice(start);
    const block = narrow.slice(0, narrow.indexOf('\n}\n'));
    expect(block).toMatch(/\.cdem-distribution \{[^}]*height: auto;/);
    expect(block).toMatch(/\.cdem-distribution-chart \{[^}]*min-height: \d+rem;/);
  });
  it('adversarial: m11: settingLabelProblems reports a label over a curve, over a measured sieve and over the other label, and passes a clear one', () => {
    const curves = [{ id: 'pb', points: [{ x: 0, y: 100 }, { x: 200, y: 100 }] }];
    const labels = [{ text: 'closed 7.5', box: box(100, 230, 50, 12) }, { text: 'open 17.5', box: box(170, 230, 50, 12) }];
    expect(settingLabelProblems({ labels, curves, marks: [{ id: '13.2 mm', box: box(120, 40, 8, 8) }] })).toEqual([]);
    const over = settingLabelProblems({ labels: [{ text: 'closed 7.5', box: box(100, 95, 50, 12) }], curves, marks: [] });
    expect(over).toHaveLength(1);
    expect(over[0]).toContain('covers the curve "pb"');
    expect(settingLabelProblems({ labels, curves: [], marks: [{ id: '16 mm', box: box(120, 232, 8, 8) }] })[0]).toContain('measured sieve "16 mm"');
    expect(settingLabelProblems({ labels: [labels[0], { text: 'open 17.5', box: box(120, 230, 50, 12) }], curves: [], marks: [] })[0]).toContain('overlap');
  });
  it('the browser script measures the shell chart, the focusable elements of hidden subtrees, the description, the marks, the overlay and the overflow, and hands each to its rule', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    for (const rule of ['markShapeProblems', 'markCountProblems', 'overlayInsideProblems', 'shellChartProblems', 'hiddenFocusProblems', 'shellDescriptionProblems', 'overflowProblems', 'settingLabelProblems', 'keyClearProblems']) expect(b).toContain(rule);
    for (const sel of ['[aria-hidden="true"]', 'aria-describedby', '[data-mark]', '[data-setting-label]', '[data-curve]', 'scrollWidth', 'caos-chart-legend', 'figure.caos-plot']) expect(b).toContain(sel);
    expect(b).not.toContain('data-shell-chart-hidden');
  });
  it('the stacked label of a table row wraps inside its card (N2): the rule of the label allows wrapping and a long word breaks', () => {
    const label = css.match(/\.cdem-vt td::before \{([^}]*)\}/)![1];
    expect(label).toMatch(/overflow-wrap: anywhere/);
    expect(label).toMatch(/white-space: normal/);
    // the label may shrink: it was `flex: none`, a text as wide as the card pushed the row past it
    expect(label).toMatch(/flex: 0 1 auto/);
    expect(label).toMatch(/min-width: 0/);
    expect(label).not.toMatch(/flex: none/);
  });
});

describe('N3 on the page: the Spanish sentence of the counts agrees with the planted count', () => {
  it('one decision met is "1 se cumple" on the Spanish page', () => {
    setLang('es');
    const d = copy(run);
    let k = 0;
    for (const p of d.points) for (const pair of ['simulation_vs_measured', 'population_balance_vs_measured', 'population_balance_vs_simulation'] as const) for (const q of QS3) {
      Object.assign(p.verdicts[pair][q], { verdict: k++ === 0 ? 'met' : 'not met', resolved: true, basis: null });
    }
    const t = textOf(render({}, d as DemRun));
    expect(t).toContain('1 se cumple, 26 no se cumplen y 0 no se comparan');
  });
});

describe('the entries of a key start with a capital letter, whatever the case of a side’s name inside a sentence', () => {
  for (const lang of ['en', 'es'] as const) {
    it(`${lang}: every entry of the keys of the four charts starts with an upper-case letter`, () => {
      setLang(lang);
      const html = render();
      const entries = [...html.matchAll(/<li class="cdem-key-item"[^>]*>.*?<\/svg>([^<]+)<\/li>/gs)].map((m) => m[1]);
      expect(entries.length).toBeGreaterThan(12);
      for (const e of entries) expect(e.charAt(0), e).toBe(e.charAt(0).toLocaleUpperCase());
      // the name the key takes is the one sentences use in lower case
      expect(SIDE_NAME.simulation[lang].charAt(0)).toBe(SIDE_NAME.simulation[lang].charAt(0).toLocaleLowerCase());
    });
  }
});

// ----------------------------------------------------------------------------------------------------------------------------------
// The third reading of 2026-12-02 (c9): Z1 (no mark off its value after a zoom), R1 (no plot shrunk by a readout), m11 at 390 px, N7.
// ----------------------------------------------------------------------------------------------------------------------------------
import { chartOverlayContext, type ChartFrame } from './callouts';
import { CursorSlot, cursorSlotIndex, cursorSlotRead, READ_HINT, ZOOM_OFF_COMPARISON, ZOOM_OFF_DISTRIBUTION } from './dem';
import { capitalised, comparisonReadout, comparisonSlot, distributionReadout, distributionSlot, SLOT_CHARS_PER_LINE, SLOT_CHARS_PER_LINE_WIDE, SLOT_HINT } from './demModel';
import { markDriftProblems, plotHeightProblems, readoutLineProblems, readoutNamesProblems, segmentHitsBox, slotHoldProblems, stableBoxProblems, viewRangeProblems, zoomOffProblems } from './dem.rules.mjs';

describe('Z1: zoom, pan and the brush are off on the four charts the view draws over, with their reasons in both languages', () => {
  const TITLES = ['Throughput by feed class', 'Net power by feed class', 'Product P80 by feed class', 'Cumulative passing against size'];
  const letters = (s: string) => (s.match(/[\p{L}\p{N}]/gu) ?? []).length;
  const chartsOf = () => {
    shellCharts.length = 0;
    render();
    return TITLES.map((t) => shellCharts.find((c) => (c.props.title as { en: string }).en === t)!.props);
  };
  it('adversarial: Z1: each of the four charts passes zoomOff with a reason of at least 12 letters and digits in English and in Spanish, the same wording for the three comparisons', () => {
    const props = chartsOf();
    expect(props).toHaveLength(4);
    for (const p of props) {
      const why = p.zoomOff as { en: string; es: string };
      expect(why, String((p.title as { en: string }).en)).toBeDefined();
      expect(letters(why.en)).toBeGreaterThanOrEqual(12);
      expect(letters(why.es)).toBeGreaterThanOrEqual(12);
      expect(why.es).not.toBe(why.en);
    }
    for (const p of props.slice(0, 3)) expect(p.zoomOff).toBe(ZOOM_OFF_COMPARISON);
    expect(props[3].zoomOff).toBe(ZOOM_OFF_DISTRIBUTION);
  });
  it('the reasons are the decided words, verbatim', () => {
    expect(ZOOM_OFF_COMPARISON).toEqual({ en: 'Zoom is off: three feed classes are compared on one zero line, and the marks of the other sides are drawn by the view on that fixed range.', es: 'Sin zoom: tres clases de alimentación se comparan sobre una misma línea de cero, y las marcas de los otros lados las dibuja la vista en ese rango fijo.' });
    expect(ZOOM_OFF_DISTRIBUTION).toEqual({ en: 'Zoom is off: the curves are drawn by the view over the whole range of sizes and cannot follow a zoom of this chart yet.', es: 'Sin zoom: la vista dibuja las curvas sobre todo el rango de tamaños y aún no pueden seguir un zoom de este gráfico.' });
  });
  it('the shell’s readout of each chart is the model’s short line, in the page language, and each chart reports the cursor to the view', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const props = chartsOf();
      const num = (v: number | null | undefined, o?: { decimals?: number; digits?: number }) => formatNumber(v, lang, o);
      CHART_QUANTITIES_FOR_TEST.forEach((q, k) => {
        const readout = props[k].readout as (i: number) => string;
        const series = comparisonSeries(run, q, num);
        for (let i = 0; i < 3; i++) expect(readout(i)).toBe(comparisonReadout(series, i, num, lang));
        expect(typeof props[k].onCursor).toBe('function');
      });
      const dist = props[3].readout as (i: number) => string;
      expect(dist(2)).toBe(distributionReadout(run, run.points[0], 2, num, lang));
      expect(typeof props[3].onCursor).toBe('function');
    }
  });
  it('a chart that draws marks or curves over the plot is never given without zoomOff: every chart whose overlay is a drawing of the view in the four cards passes it', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    const cmp = src.slice(src.indexOf('function ComparisonChart'), src.indexOf('function ComparisonCard'));
    const dist = src.slice(src.indexOf('function DistributionCard'), src.indexOf('/** The verdict table of a point'));
    expect(cmp).toContain('zoomOff={ZOOM_OFF_COMPARISON}');
    expect(dist).toContain('zoomOff={ZOOM_OFF_DISTRIBUTION}');
  });
  it('adversarial: Z2: the reason for the zoom being off is in the text of each chart’s card, in the page’s language: a note under each comparison chart and the end of the distribution card’s note', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = render();
      for (const q of ['throughput', 'net_power', 'p80']) {
        const at = html.indexOf(`data-zoom-note="${q}"`);
        expect(at, q).toBeGreaterThan(0);
        expect(textOf(html.slice(at, html.indexOf('</p>', at)))).toContain(ZOOM_OFF_COMPARISON[lang]);
      }
      expect((html.match(/data-zoom-note=/g) ?? []).length).toBe(3);
      // the distribution's note is the card's own (the shell's PlotCard prints it): its last sentence is the reason
      expect(textOf(html)).toContain(ZOOM_OFF_DISTRIBUTION[lang]);
      const other = lang === 'en' ? 'es' : 'en';
      expect(textOf(html)).not.toContain(ZOOM_OFF_DISTRIBUTION[other]);
      expect(textOf(html)).not.toContain(ZOOM_OFF_COMPARISON[other]);
    }
  });
});

describe('Z1: the overlay drops a mark outside the rendered view and does not clamp it to the edge', () => {
  const plot = { left: 60, top: 40, width: 400, height: 200 };
  const frame: ChartFrame = { x: [0.45, 3.55], y: [0, 3500] };
  const ctxOn = (viewX: [number, number] | null) => chartOverlayContext({ layer: { width: 500, height: 260 }, plot, viewX }, frame)!;
  const px = (x: number, view: [number, number]) => plot.left + ((x - view[0]) / (view[1] - view[0])) * plot.width;
  it('adversarial: Z1: after a zoom to 0.9 to 1.2, to 1.68 to 1.97 and to 1.5 to 2.6 no mark stands at the plot’s edge for a class outside the view, exactly the marks inside are drawn and a band wholly outside is not', () => {
    for (const view of [[0.9, 1.2], [1.68, 1.97], [1.5, 2.6]] as [number, number][]) {
      const series = comparisonSeries(run, 'throughput', plain);
      const c = ctxOn(view);
      const svg = renderToStaticMarkup(<svg><ComparisonOverlay series={series} at={c.at} inView={c.inView} /></svg>);
      const drawn = [...svg.matchAll(/<g data-mark="([^"]*)" data-side="([^"]*)"[^>]*transform="translate\(([-\d.e]+) ([-\d.e]+)\)"/g)].map((m) => ({ id: m[1], side: m[2], x: Number(m[3]) }));
      const expected = series.points.flatMap((p, i) =>
        (['measurement', 'simulation', 'population_balance', 'second_case', 'third_case'] as const).flatMap((side) => (p[side].value !== null && i + 1 + sideOffset(side, CATEGORY.dx) >= view[0] && i + 1 + sideOffset(side, CATEGORY.dx) <= view[1] ? [`${p.id}|${side}`] : [])).concat(p.paper !== null && i + 1 + sideOffset('paper', CATEGORY.dx) >= view[0] && i + 1 + sideOffset('paper', CATEGORY.dx) <= view[1] ? [`${p.id}|paper`] : []),
      );
      expect(drawn.map((m) => `${m.id}|${m.side}`).sort()).toEqual(expected.sort());
      for (const m of drawn) {
        expect(m.x).toBeGreaterThanOrEqual(plot.left - 1e-6);
        expect(m.x).toBeLessThanOrEqual(plot.left + plot.width + 1e-6);
      }
      // none is clamped: a mark that stands on an edge is one whose class lies on it, never a stack of several at one edge
      const atEdge = drawn.filter((m) => Math.abs(m.x - plot.left) < 1e-6 || Math.abs(m.x - (plot.left + plot.width)) < 1e-6);
      expect(atEdge.length).toBeLessThanOrEqual(1);
      // a bar of a side outside the view has no line
      for (const m of svg.matchAll(/<line x1="([-\d.e]+)"/g)) {
        expect(Number(m[1])).toBeGreaterThan(plot.left - 5);
        expect(Number(m[1])).toBeLessThan(plot.left + plot.width + 5);
      }
      // the band of a class entirely outside the view is not drawn, and one that reaches into it is cut at the edge
      for (const [i, p] of series.points.entries()) {
        const inside = i + 1 + 0.3 >= view[0] && i + 1 - 0.3 <= view[1];
        expect(svg.includes(`data-measurement-band="${p.id}"`), `band ${p.id}`).toBe(inside);
      }
      expect(px(view[0], view)).toBe(plot.left);
    }
  });
  it('at rest every mark is drawn: the view is the frame', () => {
    for (const q of CHART_QUANTITIES_FOR_TEST) {
      const series = comparisonSeries(run, q, plain);
      const c = ctxOn(null);
      const svg = renderToStaticMarkup(<svg><ComparisonOverlay series={series} at={c.at} inView={c.inView} /></svg>);
      const withValue = series.points.reduce((n, p) => n + (['measurement', 'simulation', 'population_balance', 'second_case', 'third_case'] as const).filter((s) => p[s].value !== null).length + (p.paper ? 1 : 0), 0);
      expect((svg.match(/<g data-mark=/g) ?? []).length).toBe(withValue);
    }
  });
  it('adversarial: Z1: the distribution’s overlay drops a measured sieve that the context’s test refuses, as well as one outside the x range', () => {
    const point = run.points[okIndex];
    const d = distributionChart(run, point, plain);
    const at = (p: { x: number; y: number }) => ({ x: p.x * 10, y: 300 - p.y });
    const all = renderToStaticMarkup(<svg><DistributionOverlay chart={d} at={at} plot={{ left: 0, top: 0, width: 800, height: 300 }} view={{ x: [0.8, 80], y: [0, 105], xLog: true }} labels={{ closed: 'closed 7.5', open: 'open 17.5' }} /></svg>);
    const some = renderToStaticMarkup(<svg><DistributionOverlay chart={d} at={at} plot={{ left: 0, top: 0, width: 800, height: 300 }} view={{ x: [0.8, 80], y: [0, 105], xLog: true }} inView={(p) => p.x < 5} labels={{ closed: 'closed 7.5', open: 'open 17.5' }} /></svg>);
    const sieves = d.x.filter((_, i) => d.measured[i] !== null);
    expect((all.match(/data-side="measured"/g) ?? []).length).toBe(sieves.length);
    expect((some.match(/data-side="measured"/g) ?? []).length).toBe(sieves.filter((x) => x < 5).length);
  });
});

describe('R1: the view’s readout slot holds one height whatever it says, and says the other sides under the cursor', () => {
  const flat = css.replace(/\r\n/g, '\n');
  const linesOf = (selector: string) => Number(flat.match(new RegExp(`${selector.replace('.', '\\.')} \\{[^}]*--cdem-slot-lines: (\\d+)`))![1]);
  const allStopped = (): DemRun => {
    const d = copy(run);
    for (let i = 0; i < d.points.length; i++) {
      plantStop(d, i, 'simulation');
      plantStop(d, i, 'second_case');
    }
    return d as DemRun;
  };
  it('adversarial: R1: the rest state of each slot is its hint in both languages, a polite and atomic live region, under the chart and above the key', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = render();
      for (const [id, hint] of [['throughput', SLOT_HINT.comparison], ['net_power', SLOT_HINT.comparison], ['p80', SLOT_HINT.comparison], ['distribution', SLOT_HINT.distribution]] as const) {
        const at = html.indexOf(`data-cursor-slot="${id}"`);
        expect(at, id).toBeGreaterThan(0);
        const tag = html.slice(html.lastIndexOf('<p', at), html.indexOf('</p>', at));
        expect(tag).toContain('aria-live="polite"');
        expect(tag).toContain('aria-atomic="true"');
        expect(tag).toContain('data-state="rest"');
        expect(tag).toContain('class="cdem-cursor-slot"');
        expect(textOf(tag)).toContain(hint[lang]);
        // after the chart of its own card, before that card's key
        const chartAt = Math.max(html.lastIndexOf('<div class="cdem-axis-chart"', at), html.lastIndexOf('<div class="cdem-distribution-chart"', at));
        expect(chartAt).toBeGreaterThan(0);
        expect(html.indexOf('data-cdem-key', chartAt)).toBeGreaterThan(at);
      }
      expect((html.match(/data-cursor-slot=/g) ?? []).length).toBe(4);
    }
  });
  it('adversarial: R1: the key of the distribution keeps a slot of fixed lines where its card has a fixed height, and none on a phone, where the card takes the height of its parts', () => {
    const base = flat.match(/\.cdem-distribution \{([^}]*)\}/)![1];
    expect(base).toMatch(/--cdem-distribution-key-lines: [2-9]/);
    // (two strings and no pattern: the design gate reads a test's body by its parentheses, and a pattern with an escaped one is not balanced)
    const keyRule = flat.slice(flat.indexOf('.cdem-distribution .cdem-key {'));
    expect(flat).toContain('.cdem-distribution .cdem-key {');
    expect(keyRule.slice(0, keyRule.indexOf('}'))).toContain('min-height: calc(var(--cdem-distribution-key-lines) * 1.35 * 0.74rem + 0.25rem)');
    const rules = [...flat.matchAll(/\.cdem-distribution \{[^}]*--cdem-distribution-key-lines: (\d+)/g)];
    expect(rules.length).toBe(2);
    expect(flat.lastIndexOf('@media (max-width: 899px)', rules[1].index)).toBeGreaterThan(rules[0].index!);
    expect(Number(rules[1][1])).toBe(0);
  });
  it('adversarial: R1: the slot declares the index it reads, and none at rest', () => {
    expect(renderToStaticMarkup(<CursorSlot id="p80" text="Particle simulation 13.3 mm" hint="hint" index={2} />)).toContain('data-index="2"');
    expect(renderToStaticMarkup(<CursorSlot id="p80" text="Particle simulation 13.3 mm" hint="hint" index={0} />)).toContain('data-index="0"');
    expect(renderToStaticMarkup(<CursorSlot id="p80" text={null} hint="the hint" index={2} />)).not.toContain('data-index');
    expect(renderToStaticMarkup(<CursorSlot id="p80" text={null} hint="the hint" />)).not.toContain('data-index');
    expect(cursorSlotIndex(null, 3)).toBeNull();
    expect(cursorSlotIndex(2, 3)).toBe(2);
    expect(cursorSlotIndex(3, 3)).toBeNull();
    expect(cursorSlotIndex(1.5, 3)).toBeNull();
  });
  it('the slot component says the text of a reading as read, and its hint at rest', () => {
    const read = renderToStaticMarkup(<CursorSlot id="p80" text="Particle simulation 13.3 mm" hint="hint" />);
    expect(read).toContain('data-state="read"');
    expect(read).toContain('Particle simulation 13.3 mm');
    expect(read).not.toContain('hint');
    const rest = renderToStaticMarkup(<CursorSlot id="p80" text={null} hint="the hint" />);
    expect(rest).toContain('data-state="rest"');
    expect(rest).toContain('the hint');
  });
  it('adversarial: R1: the index under the cursor drives the text: none is the hint, an index in range is its reading, one out of range (a chart that changed under the cursor) is the hint', () => {
    const read = (i: number) => `reading ${i}`;
    expect(cursorSlotRead(null, 3, read)).toBeNull();
    expect(cursorSlotRead(0, 3, read)).toBe('reading 0');
    expect(cursorSlotRead(2, 3, read)).toBe('reading 2');
    expect(cursorSlotRead(3, 3, read)).toBeNull();
    expect(cursorSlotRead(-1, 3, read)).toBeNull();
    expect(cursorSlotRead(1.5, 3, read)).toBeNull();
  });
  it('adversarial: R1: the stylesheet gives the slot one height in lines of a custom property, hidden overflow and no min or max height, and the card of the chart takes that height on top of its own', () => {
    const rule = flat.match(/\.cdem-cursor-slot \{([^}]*)\}/)![1];
    expect(rule).toContain('height: calc(var(--cdem-slot-lines)');
    expect(rule).not.toMatch(/(^|[\s;])(min-|max-)height/);
    expect(rule).toMatch(/overflow: hidden/);
    expect(flat.match(/\.cdem-comparison-chart \{([^}]*)\}/)![1]).toContain('height: calc(440px + var(--cdem-slot-lines)');
    expect(flat.match(/\.cdem-distribution \{([^}]*)\}/)![1]).toContain('height: calc(372px + var(--cdem-slot-lines)');
    expect(flat).not.toMatch(/\.caos-chart-/);
  });
  it('adversarial: R1: the longest text of each slot, in either language, a document with every run stopped included, fits the lines of its custom property (counted at the narrowest card, conservatively)', () => {
    const cmpLines = linesOf('.cdem-comparison');
    const distLines = linesOf('.cdem-distribution');
    // on a phone the distribution's card is as wide as a comparison card and its slot takes the lines of the media rule
    const rules = [...flat.matchAll(/\.cdem-distribution \{[^}]*--cdem-slot-lines: (\d+)/g)];
    expect(rules.length).toBe(2);
    // the second rule stands inside the phone's media block, after the card's own rule
    expect(flat.lastIndexOf('@media (max-width: 899px)', rules[1].index)).toBeGreaterThan(rules[0].index!);
    const distLinesPhone = Number(rules[1][1]);
    expect(distLinesPhone).toBeGreaterThan(distLines);
    let longestCmp = 0;
    let longestDist = 0;
    for (const lang of ['en', 'es'] as const) {
      const f = lang === 'es' ? numEs : plain;
      for (const doc of [run, stoppedDoc(), allStopped(), okOnly()]) {
        for (const q of CHART_QUANTITIES_FOR_TEST) {
          const s = comparisonSeries(doc, q, f);
          s.points.forEach((_, i) => (longestCmp = Math.max(longestCmp, comparisonSlot(s, i, f, lang).length)));
        }
        for (const p of doc.points) distributionChart(doc, p, f).x.forEach((_, i) => (longestDist = Math.max(longestDist, distributionSlot(doc, p, i, f, lang).length)));
      }
      expect(SLOT_HINT.comparison[lang].length).toBeLessThanOrEqual(cmpLines * SLOT_CHARS_PER_LINE);
      expect(SLOT_HINT.distribution[lang].length).toBeLessThanOrEqual(distLines * SLOT_CHARS_PER_LINE_WIDE);
      expect(SLOT_HINT.distribution[lang].length).toBeLessThanOrEqual(distLinesPhone * SLOT_CHARS_PER_LINE);
    }
    expect(Math.ceil(longestCmp / SLOT_CHARS_PER_LINE)).toBeLessThanOrEqual(cmpLines);
    expect(Math.ceil(longestDist / SLOT_CHARS_PER_LINE_WIDE)).toBeLessThanOrEqual(distLines);
    expect(Math.ceil(longestDist / SLOT_CHARS_PER_LINE)).toBeLessThanOrEqual(distLinesPhone);
    // a slot far taller than its text is a waste of the card: the lines are the text's, within two
    expect(cmpLines - Math.ceil(longestCmp / SLOT_CHARS_PER_LINE)).toBeLessThanOrEqual(2);
    expect(distLines - Math.ceil(longestDist / SLOT_CHARS_PER_LINE_WIDE)).toBeLessThanOrEqual(2);
    expect(distLinesPhone - Math.ceil(longestDist / SLOT_CHARS_PER_LINE)).toBeLessThanOrEqual(2);
  });
  it('adversarial: R1: the shell’s line is never longer than the hint it replaces, so it takes no more lines than the hint already does at the card’s width', () => {
    for (const lang of ['en', 'es'] as const) {
      const f = lang === 'es' ? numEs : plain;
      for (const doc of [run, allStopped(), okOnly()]) {
        for (const q of CHART_QUANTITIES_FOR_TEST) {
          const s = comparisonSeries(doc, q, f);
          s.points.forEach((_, i) => expect(comparisonReadout(s, i, f, lang).length).toBeLessThanOrEqual(READ_HINT[lang].length));
        }
        for (const p of doc.points) distributionChart(doc, p, f).x.forEach((_, i) => expect(distributionReadout(doc, p, i, f, lang).length).toBeLessThanOrEqual(READ_HINT[lang].length));
      }
    }
  });
  it('the page puts the slot after the chart for the distribution of every point, and the page’s chart keeps the memoised element so a cursor move does not rebuild the shell’s chart', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toContain('useMemo(');
    expect(src).toContain('onCursor={setCursor}');
    expect((src.match(/<CursorSlot /g) ?? []).length).toBe(2);
  });
});

describe('N7 on the page: the reader tables’ headers and the key start with a capital, from one function', () => {
  it('adversarial: N7: the headers of both reader tables start with an upper-case letter in both languages, and dem.tsx defines no function of its own for it', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = render();
      const heads = [...html.matchAll(/<th scope="col" data-side="[^"]*">([^<]*)<\/th>/g)].map((m) => m[1]);
      expect(heads.length).toBeGreaterThan(12);
      for (const h of heads) expect(h.charAt(0), h).toBe(h.charAt(0).toLocaleUpperCase());
    }
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).not.toMatch(/const capitalised =/);
    expect(src).toMatch(/import \{[^}]*\bcapitalised\b[^}]*\} from '\.\/demModel'/);
    expect(capitalised('particle simulation')).toBe('Particle simulation');
  });
});

describe('m11 at 390 px: the labels of the two setting marks cover no curve, no measured sieve and no other label, at every point, in both languages and at the plot sizes of a phone and a desktop', () => {
  it('adversarial: m11: at every point, in both languages and on plots of 234 by 224, 400 by 210 and 900 by 300 px, no label of a setting mark covers a curve, a measured sieve, the other label or a dashed line, and none says it covers anything', () => {
    for (const lang of ['en', 'es'] as const) {
      for (const size of [{ w: 234, h: 224 }, { w: 400, h: 210 }, { w: 900, h: 300 }]) {
        setLang(lang);
        const f = lang === 'es' ? numEs : plain;
        const plot = { left: 10, top: 10, width: size.w, height: size.h };
        const px = (x: number) => plot.left + ((Math.log10(x) - Math.log10(0.8)) / (Math.log10(80) - Math.log10(0.8))) * plot.width;
        const py = (y: number) => plot.top + plot.height - (y / 105) * plot.height;
        for (const point of run.points) {
          const d = distributionChart(run, point, f);
          const labels = { closed: `${lang === 'es' ? 'cerrada' : 'closed'} ${f(d.css_mm, { digits: 3 })}`, open: `${lang === 'es' ? 'abierta' : 'open'} ${f(d.oss_mm, { digits: 3 })}` };
          const svg = renderToStaticMarkup(
            <svg>
              <DistributionOverlay chart={d} at={(p) => ({ x: px(p.x), y: py(p.y) })} plot={plot} view={{ x: [0.8, 80], y: [0, 105], xLog: true }} labels={labels} />
            </svg>,
          );
          const curves = [...svg.matchAll(/<path data-curve="([^"]*)"[^>]*? d="([^"]*)"/g)].flatMap((m) =>
            m[2]
              .split('M')
              .filter(Boolean)
              .map((piece, k) => ({
                id: `${m[1]}#${k}`,
                points: piece.split('L').map((pt) => {
                  const [x, y] = pt.trim().split(/\s+/).map(Number);
                  return { x, y };
                }),
              })),
          );
          const attr = (tag: string, name: string) => tag.match(new RegExp(` ${name}="([^"]*)"`))![1];
          const boxes = [...svg.matchAll(/<text data-setting-label="[^"]*"[^>]*>([^<]*)<\/text>/g)].map((m) => {
            const tag = m[0];
            const w = m[1].length * 6.4;
            const x = Number(attr(tag, 'x'));
            const left = attr(tag, 'text-anchor') === 'end' ? x - w : x;
            const y = Number(attr(tag, 'y'));
            return { text: m[1], box: { left, right: left + w, top: y - 10, bottom: y + 3 }, covers: attr(tag, 'data-label-covers'), tag };
          });
          expect(boxes, `${point.id}: both labels`).toHaveLength(2);
          const marks = [...svg.matchAll(/data-side="measured"[^>]*transform="translate\(([-\d.e]+) ([-\d.e]+)\)"/g)].map((m) => ({ id: `${m[1]} px`, box: { left: Number(m[1]) - 5.5, right: Number(m[1]) + 5.5, top: Number(m[2]) - 5.5, bottom: Number(m[2]) + 5.5 } }));
          expect(marks.length).toBeGreaterThan(5);
          expect(settingLabelProblems({ labels: boxes.map((b) => ({ text: b.text, box: b.box })), curves, marks }), `${point.id}`).toEqual([]);
          for (const b of boxes) {
            expect(b.covers).toBe('0');
            expect(b.box.left, b.text).toBeGreaterThanOrEqual(plot.left - 1);
            expect(b.box.right, b.text).toBeLessThanOrEqual(plot.left + plot.width + 1);
            // a label never stands on the dashed line of either mark
            for (const l of svg.matchAll(/<line data-setting-mark="[^"]*" x1="([-\d.e]+)"/g)) expect(segmentHitsBox({ x: Number(l[1]), y: plot.top }, { x: Number(l[1]), y: plot.top + plot.height }, b.box, 0), `${point.id} ${b.text}`).toBe(false);
          }
        }
      }
    }
  });
  it('the label that finds no free place on either side is its number, said by the page', () => {
    const src = readFileSync(new URL('./dem.tsx', import.meta.url), 'utf8');
    expect(src).toContain('settingLabelPlacement(');
    expect(src).toContain('data-label-short');
    expect(src).not.toContain('settingLabelBaselines');
  });
});

describe('the rules of the interaction measures decide from measured values (c9)', () => {
  it('adversarial: plotHeightProblems reports a plot that shrank by more than a pixel after an action, with the numbers, and passes one within a pixel', () => {
    expect(plotHeightProblems([{ id: 'throughput', rest: 131, now: 131.4 }, { id: 'distribution', rest: 224, now: 223.5 }])).toEqual([]);
    const p = plotHeightProblems([{ id: 'throughput', rest: 131, now: 36 }, { id: 'p80', rest: 131, now: 131 }]);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('throughput');
    expect(p[0]).toContain('36.0');
    expect(p[0]).toContain('131.0');
  });
  it('adversarial: markDriftProblems reports a mark or a vertex that moved by more than half a pixel, a missing element and an extra one, with the element named', () => {
    const rest = [{ id: 'mark simulation at 63/52', nums: [100, 50] }, { id: 'curve pb', nums: [10, 20, 30, 40] }];
    expect(markDriftProblems('throughput', rest, [{ id: 'mark simulation at 63/52', nums: [100.3, 50.2] }, { id: 'curve pb', nums: [10, 20, 30, 40.4] }])).toEqual([]);
    const moved = markDriftProblems('throughput', rest, [{ id: 'mark simulation at 63/52', nums: [100, 98] }, { id: 'curve pb', nums: [10, 20, 30, 40] }]);
    expect(moved).toHaveLength(1);
    expect(moved[0]).toContain('mark simulation at 63/52');
    expect(moved[0]).toContain('48.0');
    expect(markDriftProblems('throughput', rest, [rest[0]]).join(' ')).toContain('1 elements');
    expect(markDriftProblems('throughput', rest, [...rest, { id: 'x', nums: [1] }]).join(' ')).toContain('3 elements');
    expect(markDriftProblems('throughput', rest, [rest[0], { id: 'curve pb', nums: [10, 20, 30] }]).join(' ')).toContain('curve pb');
  });
  it('adversarial: viewRangeProblems reports a zoomed view and a missing one, and passes the full range', () => {
    expect(viewRangeProblems([{ id: 'distribution', full: '0.8,80', now: '0.8,80' }])).toEqual([]);
    const p = viewRangeProblems([{ id: 'distribution', full: '0.8,80', now: '1.99,19.99' }, { id: 'p80', full: '0.45,3.55', now: null }]);
    expect(p).toHaveLength(2);
    expect(p[0]).toContain('1.99,19.99');
    expect(p[1]).toContain('p80');
  });
  it('adversarial: stableBoxProblems reports a key, note or slot that moved or changed height by more than a pixel', () => {
    const at = (top: number, height: number) => ({ top, height });
    expect(stableBoxProblems([{ id: 'key of throughput', rest: at(300, 90), now: at(300.4, 90.2) }])).toEqual([]);
    const p = stableBoxProblems([{ id: 'key of throughput', rest: at(300, 90), now: at(377, 90) }, { id: 'slot of p80', rest: at(200, 92), now: at(200, 20) }]);
    expect(p).toHaveLength(2);
    expect(p[0]).toContain('key of throughput');
    expect(p[0]).toContain('77.0');
    expect(p[1]).toContain('slot of p80');
  });
  it('adversarial: slotHoldProblems reports a slot that clips its text or changed height, and passes one that holds its text at its height', () => {
    expect(slotHoldProblems([{ id: 'p80', height: 96, rest: 96, scrollHeight: 60, clientHeight: 96 }])).toEqual([]);
    const clip = slotHoldProblems([{ id: 'p80', height: 96, rest: 96, scrollHeight: 130, clientHeight: 96 }]);
    expect(clip).toHaveLength(1);
    expect(clip[0]).toContain('130');
    const grew = slotHoldProblems([{ id: 'p80', height: 140, rest: 96, scrollHeight: 100, clientHeight: 140 }]);
    expect(grew).toHaveLength(1);
    expect(grew[0]).toContain('140.0');
  });
  it('adversarial: readoutLineProblems reports a readout that grew by more than a pixel (it wrapped) and passes an equal one', () => {
    expect(readoutLineProblems([{ id: 'throughput', rest: 15.4, now: 15.4 }])).toEqual([]);
    const p = readoutLineProblems([{ id: 'throughput', rest: 15.4, now: 92 }]);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain('92.0');
  });
  it('adversarial: readoutNamesProblems reports a side drawn at the index that neither readout names, a wrong value, a side without a value that does not say so, and a side named that has none to say', () => {
    const cols = [{ id: 'measurement', name: 'Measurement', value: '799 kg/h' }, { id: 'simulation', name: 'Particle simulation', value: '2,620 kg/h' }, { id: 'second_case', name: 'Calibration (open side 13.2 mm)', value: null }];
    const base = { id: 'throughput', index: 0, shell: '63/52 mm: measured 799 kg/h', slot: 'Particle simulation 2,620 kg/h; Calibration (open side 13.2 mm): no value', cols, mode: 'say' as const, noValue: 'no value' };
    expect(readoutNamesProblems(base)).toEqual([]);
    expect(readoutNamesProblems({ ...base, slot: 'Calibration (open side 13.2 mm): no value' }).join(' ')).toContain('Particle simulation');
    expect(readoutNamesProblems({ ...base, slot: 'Particle simulation 2,621 kg/h; Calibration (open side 13.2 mm): no value' }).join(' ')).toContain('2,620 kg/h');
    expect(readoutNamesProblems({ ...base, slot: 'Particle simulation 2,620 kg/h' }).join(' ')).toContain('Calibration');
    expect(readoutNamesProblems({ ...base, shell: '63/52 mm' }).join(' ')).toContain('799 kg/h');
    const omit = { id: 'distribution', index: 3, shell: '3.4 mm: measured 36.3 %', slot: 'Population balance 46.5 %', cols: [{ id: 'measured', name: 'Measured sieves', value: '36.3 %' }, { id: 'pb', name: 'Population balance', value: '46.5 %' }, { id: 'simulation', name: 'Particle simulation', value: null }], mode: 'omit' as const, noValue: 'no value' };
    expect(readoutNamesProblems(omit)).toEqual([]);
    expect(readoutNamesProblems({ ...omit, slot: 'Population balance 46.5 %; Particle simulation 12 %' }).join(' ')).toContain('Particle simulation');
  });
  it('adversarial: zoomOffProblems reports a chart that draws an overlay and still zooms, a reason under 12 letters and digits, and a missing one', () => {
    const why = 'Zoom is off: three feed classes are compared on one zero line.';
    expect(zoomOffProblems([{ id: 'throughput', overlay: true, zoomable: '0', why }, { id: 'plain', overlay: false, zoomable: '1', why: null }])).toEqual([]);
    expect(zoomOffProblems([{ id: 'throughput', overlay: true, zoomable: '1', why }]).join(' ')).toContain('zooms');
    expect(zoomOffProblems([{ id: 'throughput', overlay: true, zoomable: '0', why: 'Zoom off' }]).join(' ')).toContain('12');
    expect(zoomOffProblems([{ id: 'throughput', overlay: true, zoomable: '1', why: null }]).join(' ')).toContain('no reason');
    // Z2 of the fourth reading: a reason that is in an attribute only reaches no reader
    expect(zoomOffProblems([{ id: 'throughput', overlay: true, zoomable: '0', why, shown: true }])).toEqual([]);
    expect(zoomOffProblems([{ id: 'throughput', overlay: true, zoomable: '0', why, shown: false }]).join(' ')).toContain('no reader finds it');
  });
  it('the shell’s description rule compares the series name without regard to the case of its first letter', () => {
    const column = ['799 kg/h', '1,220 kg/h'];
    const text = 'Line chart, Throughput by feed class: 2 points. series measurement. Throughput: lowest 799 kg/h at 63/52, highest 1,220 kg/h at 16/13.2.';
    expect(shellDescriptionProblems({ id: 'q', lang: 'en', description: text, label: 'Measurement', column })).toEqual([]);
    expect(shellDescriptionProblems({ id: 'q', lang: 'en', description: text.replace('measurement', 'a, b'), label: 'Measurement', column }).join(' ')).toContain('does not name its series');
  });
  it('the browser script hovers, presses keys, drags, double clicks, wheels and changes the point on every chart, and hands what it measures to the rules of this unit', () => {
    const b = readFileSync(new URL('./dem.browser.mjs', import.meta.url), 'utf8');
    for (const rule of ['plotHeightProblems', 'markDriftProblems', 'viewRangeProblems', 'stableBoxProblems', 'slotHoldProblems', 'readoutLineProblems', 'readoutNamesProblems', 'zoomOffProblems', 'zeroLineProblems']) expect(b).toContain(rule);
    for (const action of ['.hover(', 'keyboard.press', 'Home', 'ArrowRight', 'Tab', 'mouse.down', 'mouse.up', 'dblclick', 'mouse.wheel', 'button[data-point=']) expect(b).toContain(action);
    for (const sel of ['data-cursor-slot', 'data-zoom-off', 'data-zoomable', 'data-view-x', 'caos-chart-readout', '[data-callout-overlay]']) expect(b).toContain(sel);
    expect(b).toContain('interactionChecks');
  });
});

// ---------------------------------------------------------------------------------------------------------------------------------
// D2 of #119 on the page: the feed line, the third case's block of decisions, the model's third column and the state of the three runs.
// ---------------------------------------------------------------------------------------------------------------------------------
import { feedSentence, runsStateText, thirdCaseName, thirdCaseSummary } from './demModel';

describe('D2: the third case and the feed on the page', () => {
  it('adversarial: D2-2: the feed line under the stage card states the level and the waits of the product’s run, or that the batch was offered at once, in both languages', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const f = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, lang, o);
      const html = render();
      expect(html).toContain('data-feed-line=""');
      expect(textOf(html)).toContain(feedSentence(run.points[0], f)[lang]);
      const d = copy(run);
      d.points[0].simulation.feed.level_height_mm = null;
      d.points[0].simulation.level_waits = null;
      expect(textOf(render({}, d as DemRun))).toContain(lang === 'es' ? 'El caso del producto ofreció su lote de una vez.' : 'The product’s case offered its batch at once.');
    }
  });
  it('adversarial: D2-5: the card of the decisions holds the third case’s block under its own heading with its own counts and a held-out word on every row; the product’s counts do not move', () => {
    const html = render();
    const block = html.match(/<div data-third-case-table="[^"]+"[^>]*>(.*?)<\/table>/s)![1];
    expect(textOf(block)).toContain(thirdCaseName(false).en);
    expect(textOf(block)).toContain(thirdCaseSummary(run).en);
    expect((block.match(/<tr[^>]*data-pair="third_case_vs_measured"/g) ?? []).length).toBe(3);
    expect((block.match(/class="cdem-held-out"/g) ?? []).length).toBe(3);
    const imposed = block.match(/<tr[^>]*data-quantity="throughput"[^>]*data-verdict="imposed"[^>]*>(.*?)<\/tr>/s);
    if (imposed) {
      expect(textOf(imposed[1])).toContain('Imposed');
      expect(textOf(imposed[1])).toContain('not held out: the feed sets it');
      expect(textOf(imposed[1])).toContain('none: imposed');
    }
    const d = copy(run);
    for (const p of d.points) for (const q of ['net_power', 'reduction_ratio'] as const) p.verdicts.third_case_vs_measured[q].verdict = 'met';
    expect(productCounts(d as DemRun)).toEqual(productCounts(run));
  });
  it('adversarial: D2-6: the model card has a column for each of the three cases, the feed’s rows, and the rules’ third column; a planted difference is marked in the third column', () => {
    const html = render();
    const model = html.match(/<table[^>]*data-model-table=""[^>]*>(.*?)<\/table>/s)![1];
    expect((model.match(/<thead>.*?<\/thead>/s)![0].match(/<th[ >]/g) ?? []).length).toBe(4);
    for (const id of ['feed', 'feed_level', 'feed_rate']) expect(model).toContain(`data-model-row="${id}"`);
    expect(model).toContain(`data-third-case="${thirdCaseName(true).en}"`);
    const rules = html.match(/<table[^>]*data-rules-table="[^"]+"[^>]*>(.*?)<\/table>/s)![1];
    expect((rules.match(/<thead>.*?<\/thead>/s)![0].match(/<th[ >]/g) ?? []).length).toBe(4);
    const d = copy(run);
    d.third_case.model.nip_angle_deg = d.model.nip_angle_deg + 2;
    expect(render({}, d as DemRun)).toMatch(/data-model-row="nip_angle_deg" data-differs="[a-z]+" data-third-differs="true"/);
  });
  it('adversarial: D2-8: a stopped run of any case puts the state of all three under the stage; three complete runs put none', () => {
    const d = copy(run);
    for (const b of ['simulation', 'second_case', 'third_case'] as const) {
      d.points[0][b].status = 'complete';
      d.points[0][b].attempts[d.points[0][b].attempts.length - 1].status = 'complete';
    }
    expect(render({}, d as DemRun)).not.toContain('data-runs-state=""');
    d.points[0].third_case.status = 'stalled';
    d.points[0].third_case.attempts[d.points[0].third_case.attempts.length - 1].status = 'stalled';
    const html = render({}, d as DemRun);
    expect(html).toContain('data-runs-state=""');
    expect(textOf(html)).toContain(runsStateText(d as DemRun, d.points[0] as DemPoint, plain)!.en.slice(0, 40));
    expect(html).toContain('data-third-case-status=""');
  });
  it('D2-3, D2-4: every comparison card carries the third case’s sentences and its note, and the throughput key names it imposed', () => {
    const html = render();
    for (const q of ['throughput', 'net_power', 'p80'] as const) {
      expect(html).toContain(`data-third-case-sentences="${q}"`);
    }
    expect((html.match(/data-third-case-note=""/g) ?? []).length).toBe(3);
    expect(textOf(html)).toContain('Hollow square: Calibration: fed at the measured throughput.');
    if (comparisonSeries(run, 'throughput').points.some((p) => p.third_case.value !== null)) expect(textOf(html)).toContain('Calibration (fed at the measured throughput), throughput imposed by its feed');
  });
});

// ---------------------------------------------------------------------------------------------------------------------------------
// dem-run 4.0.0 on the page (C1 of #125, DM-034): the verdict held back in the card of the decisions and what left over the walls under the stage.
// ---------------------------------------------------------------------------------------------------------------------------------
import { escapeSentence } from './demModel';

/** A copy with the keys of 4.0.0 written by hand (nothing escaped), and the third case at point `held` released at 800 kg/h and passing 85 percent of it. */
function v4WithHeldBack(held: number | null): Mutable<DemRun> {
  const d = copy(run);
  for (const p of d.points) for (const b of ['simulation', 'second_case', 'third_case'] as const) {
    Object.assign(p[b], { escaped_spheres: 0, escaped_kg: 0, rate_ratio: null, kept_up: null });
    for (const a of p[b].attempts) Object.assign(a, { escaped_spheres: 0, escaped_kg: 0 });
  }
  if (held !== null) {
    const p = d.points[held];
    Object.assign(p.third_case, { throughput_kg_h: 680, rate_ratio: 0.85, kept_up: false });
    p.third_case.feed.rate_kg_h = 800;
    Object.assign(p.verdicts.third_case_vs_measured.throughput, { first: 680, verdict: 'held_back', basis: 'feed_rate_held_back', resolved: null, edge_distance_se: null, held_out: false });
  }
  return d;
}

describe('dem-run 4.0.0 on the page', () => {
  it('adversarial: DM-034: the card of the decisions counts held back apart and its band cell says none: held back, in both languages; the product’s counts do not move', () => {
    const d = v4WithHeldBack(0);
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = render({}, d as DemRun);
      const block = html.match(/<div data-third-case-table="[^"]+"[^>]*>(.*?)<\/table>/s)![1];
      const row = block.match(/<tr[^>]*data-quantity="throughput"[^>]*data-verdict="held-back"[^>]*>(.*?)<\/tr>/s);
      expect(row, lang).not.toBeNull();
      expect(textOf(row![1])).toContain(lang === 'es' ? 'Retenido' : 'Held back');
      expect(textOf(row![1])).toContain(lang === 'es' ? 'ninguna: retenido' : 'none: held back');
      expect(textOf(row![1])).toContain(lang === 'es' ? 'el nivel retuvo la alimentación' : 'the level held the feed back');
      expect(textOf(row![1])).toContain(lang === 'es' ? 'la de la cámara, no la de la alimentación' : 'the chamber’s, not the feed’s');
      expect(textOf(block)).toContain(lang === 'es' ? '1 es retenido' : '1 held back');
      expect(textOf(row![1])).not.toMatch(/Cumple|\bMet\b|Imposed|Impuesto/);
    }
    setLang('en');
    expect(productCounts(d as DemRun)).toEqual(productCounts(v4WithHeldBack(null) as DemRun));
  });
  it('adversarial: DM-034: under the stage the state line states what left over the walls for each run that has any, in both languages, and nothing when none has', () => {
    const none = v4WithHeldBack(null);
    expect(render({}, none as DemRun)).not.toContain('data-escapes=""');
    const d = v4WithHeldBack(null);
    Object.assign(d.points[0].simulation, { escaped_spheres: 1, escaped_kg: 0.00018 });
    Object.assign(d.points[0].second_case, { escaped_spheres: 2, escaped_kg: 0.0004 });
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const f = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, lang, o);
      const html = render({}, d as DemRun);
      expect(html, lang).toContain('data-escapes=""');
      expect(textOf(html)).toContain(escapeSentence(d as DemRun, d.points[0] as DemPoint, f)![lang]);
    }
    setLang('en');
    const other = copy(d);
    other.points[0].simulation.escaped_spheres = 0;
    other.points[0].second_case.escaped_spheres = 0;
    expect(render({}, other as DemRun)).not.toContain('data-escapes=""');
  });
});

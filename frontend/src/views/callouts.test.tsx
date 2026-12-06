// What ChartCallouts hands to the overlay of a chart (c8): the mapping from data to pixels, the plot box and the rendered scales,
// so a view that draws its own curves keeps them inside the plot and cuts them at the edge of a zoomed range.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { chartOverlayContext, layerAnchor, scaleFraction, type ChartFrame, type ChartGeom } from './callouts';

const frame: ChartFrame = { x: [0.8, 80], y: [0, 105], xLog: true };
const plot = { left: 60, top: 40, width: 400, height: 200 };
const geom = (viewX: [number, number] | null, withPlot = true): ChartGeom => ({ layer: { width: 500, height: 260 }, plot: withPlot ? plot : null, viewX });

describe('chartOverlayContext', () => {
  it('is null while the plot area is not measured, so nothing is drawn before the chart is', () => {
    expect(chartOverlayContext(geom(null, false), frame)).toBeNull();
  });
  it('hands over the plot box and the scales, and maps data to layer pixels on the log axis', () => {
    const c = chartOverlayContext(geom(null), frame)!;
    expect(c.plot).toEqual(plot);
    expect(c.view.x).toEqual([0.8, 80]);
    expect(c.view.xLog).toBe(true);
    expect(c.view.y).toEqual([0, 105]);
    expect(c.at({ x: 0.8, y: 0 })).toEqual({ x: 60, y: 240 });
    expect(c.at({ x: 80, y: 105 })).toEqual({ x: 460, y: 40 });
    // the middle of two decades is the middle of the plot
    const m = c.at({ x: Math.sqrt(0.8 * 80), y: 52.5 });
    expect(m.x).toBeCloseTo(260, 6);
    expect(m.y).toBeCloseTo(140, 6);
  });
  it('a zoomed chart: the rendered x range replaces the frame’s, a point outside it is clamped to the edge, and the context says the range so a curve can be cut there', () => {
    const c = chartOverlayContext(geom([10, 40]), frame)!;
    expect(c.view.x).toEqual([10, 40]);
    expect(c.at({ x: 10, y: 0 }).x).toBeCloseTo(60, 6);
    expect(c.at({ x: 40, y: 0 }).x).toBeCloseTo(460, 6);
    // clamped: a vertex outside the range lands on the edge, which is why the view cuts its paths before it maps them
    expect(c.at({ x: 1, y: 0 }).x).toBe(60);
    expect(c.at({ x: 79, y: 0 }).x).toBe(460);
  });
  it('adversarial: Z1: inView says whether a data point lies inside the rendered scales, so an overlay can drop a mark instead of clamping it to the edge', () => {
    const c = chartOverlayContext(geom([10, 40]), frame)!;
    expect(c.inView({ x: 10, y: 0 })).toBe(true);
    expect(c.inView({ x: 40, y: 105 })).toBe(true);
    expect(c.inView({ x: 20, y: 52 })).toBe(true);
    expect(c.inView({ x: 9.9, y: 52 })).toBe(false);
    expect(c.inView({ x: 40.1, y: 52 })).toBe(false);
    expect(c.inView({ x: 20, y: -1 })).toBe(false);
    expect(c.inView({ x: 20, y: 105.5 })).toBe(false);
    expect(c.inView({ x: Number.NaN, y: 10 })).toBe(false);
    // a point that `at` would clamp onto the edge is not in the view
    expect(c.at({ x: 1, y: 0 }).x).toBe(60);
    expect(c.inView({ x: 1, y: 0 })).toBe(false);
    // at rest every corner of the frame is inside
    const rest = chartOverlayContext(geom(null), frame)!;
    for (const x of frame.x) for (const y of frame.y) expect(rest.inView({ x, y })).toBe(true);
  });
  it('Z1: the host hands the overlay the same test as its fourth argument, and the anchors of the other views still clamp', () => {
    const src = readFileSync(new URL('./callouts.tsx', import.meta.url), 'utf8');
    expect(src).toContain('overlay(drawing.at, drawing.plot, drawing.view, drawing.inView)');
    expect(scaleFraction(1e6, [0, 10])).toBe(1);
    expect(scaleFraction(-5, [0, 10])).toBe(0);
    expect(layerAnchor({ id: 'a', x: 1e6, y: -5 }, { x: [0, 10], y: [0, 10] }, { left: 0, top: 0, width: 100, height: 100 }, { width: 100, height: 100 })).toEqual({ x: 1, y: 1 });
  });
  it('the layer’s own size does not move the pixels (the anchors normalise by it and the overlay multiplies it back)', () => {
    const big = chartOverlayContext({ layer: { width: 1000, height: 800 }, plot, viewX: null }, frame)!;
    expect(big.at({ x: 0.8, y: 105 })).toEqual({ x: 60, y: 40 });
  });
});

// BL-047: a zoom of x re-ranges y in the shell's chart (known shell defect 75a), and the callouts point at values on the fixed range, so
// every shell chart that carries callouts turns its zoom off with ZOOM_OFF_CALLOUTS and prints it under the plot (75e); measured in the
// browser by the `zoom` group of src/views/showcase.browser.mjs.
import { useLangStore } from '@fasl-work/caos-app-shell';
import { UPlotChart } from '@fasl-work/caos-app-shell/chart';
import { renderToStaticMarkup } from 'react-dom/server';
import { ChartCallouts, ZOOM_OFF_CALLOUTS, type CalloutSpec } from './callouts';

describe('ChartCallouts and zoom (BL-047)', () => {
  // the shell's hook reads the store's initial state on a server render (as dem.test.tsx sets it)
  const setLang = (lang: 'en' | 'es') => {
    Object.assign(useLangStore.getInitialState(), { lang });
    useLangStore.setState({ lang });
  };
  const spec: CalloutSpec = { id: 'p80', eyebrow: { en: 'P80', es: 'P80' }, value: '12.5', unit: { en: 'mm', es: 'mm' }, state: 'normal', source: { en: 'model', es: 'modelo' } };
  const chart = (zoomOff?: { en: string; es: string }) => (
    <UPlotChart x={{ values: [1, 2, 3], label: { en: 'x', es: 'x' } }} y={{ label: { en: 'y', es: 'y' }, range: [0, 1] }} series={[{ id: 's', label: { en: 's', es: 's' }, values: [0.1, 0.5, 0.9] }]} zoomOff={zoomOff} />
  );
  const host = (callouts: CalloutSpec[], child = chart()) =>
    renderToStaticMarkup(
      <ChartCallouts callouts={callouts} points={callouts.map((c) => ({ id: c.id, x: 2, y: 0.5 }))} frame={{ x: [1, 3], y: [0, 1] }}>
        {child}
      </ChartCallouts>,
    );
  it('a shell chart with callouts is given the reason and the host prints it under the plot, in the page language', () => {
    for (const lang of ['en', 'es'] as const) {
      setLang(lang);
      const html = host([spec]);
      expect(html).toContain('data-zoom-note="callouts"');
      expect(html).toContain(ZOOM_OFF_CALLOUTS[lang]);
    }
    setLang('en');
  });
  it('a host with no callouts (an overlay only) and a chart that states its own reason are left as their views built them', () => {
    expect(host([])).not.toContain('data-zoom-note');
    const own = host([spec], chart({ en: 'Zoom is off for a reason of its own.', es: 'Sin zoom por una razón propia.' }));
    expect(own).not.toContain('data-zoom-note');
  });
  it('the reason is one short sentence in both languages, at least the 12 characters the shell gate requires', () => {
    for (const t of Object.values(ZOOM_OFF_CALLOUTS)) {
      expect(t.length).toBeGreaterThanOrEqual(12);
      expect(t.length).toBeLessThanOrEqual(64);
    }
  });
});

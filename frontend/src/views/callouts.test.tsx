// What ChartCallouts hands to the overlay of a chart (c8): the mapping from data to pixels, the plot box and the rendered scales,
// so a view that draws its own curves keeps them inside the plot and cuts them at the edge of a zoomed range.
import { describe, expect, it } from 'vitest';
import { chartOverlayContext, type ChartFrame, type ChartGeom } from './callouts';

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
  it('the layer’s own size does not move the pixels (the anchors normalise by it and the overlay multiplies it back)', () => {
    const big = chartOverlayContext({ layer: { width: 1000, height: 800 }, plot, viewX: null }, frame)!;
    expect(big.at({ x: 0.8, y: 105 })).toEqual({ x: 60, y: 40 });
  });
});

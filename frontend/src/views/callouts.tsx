// The anchored callouts of every primary view and story stage (ADR-0082 section 5, SH-007), on the shell's SceneCallouts in its header
// placement: the cards sit in a band at the top of the view, each with a leader to the point of the drawing it describes, so no card
// covers its subject or another card. The drawing takes the rest of the view below the band. Two hosts:
// - CalloutStage, for a drawing of the product's own (the circuit, the chamber section): the drawing reports where its subjects are, in
//   pixels of the stage, and the anchors are those points, exact;
// - ChartCallouts, over a shell chart: each anchor is the data point on the chart as uPlot rendered it, in the callout layer's own pixels.
//   The x scale is the one uPlot rendered (the chart publishes it as `data-view-x`), the y scale the chart's fixed `y.range` (every
//   callout chart passes the frame's y as its range, so uPlot renders exactly it; on a zoom the shell re-ranges y to the visible data and
//   publishes only x, so every callout chart turns its zoom off: ChartCallouts gives its chart the shell's `zoomOff` with ZOOM_OFF_CALLOUTS
//   and prints that reason under the plot (BL-047: measured after a brush zoom, every leader of the seven callout charts ended 6 to
//   thousands of px from its point, src/views/showcase.browser.mjs `zoom`), unless the chart states a reason of its own, which its view
//   prints; an overlay drops a point that `inView` refuses instead of clamping it to the edge), and the plot area is uPlot's `.u-over` measured
//   against the callout layer at the same instant, so a transform of the stage (the story's entry) or a band that moves the chart
//   without resizing it (the band is first sized for the default width, then for the measured one) cannot leave an anchor behind:
//   the anchors are re-measured after every render, when the host, the layer or the plot resizes, and when uPlot's scale changes
//   (B3 of the 0.13.000 review, measured in the browser by src/views/showcase.browser.mjs within 4 px).
// Every value carries its unit and its source; a callout whose value is missing says "not available" with the reason as its source.
import { SceneCallouts, Stage, useShellLang, type BiText, type CalloutState, type SceneCalloutDef } from '@fasl-work/caos-app-shell';
import { UPlotChart } from '@fasl-work/caos-app-shell/chart';
import { cloneElement, isValidElement, useCallback, useEffect, useLayoutEffect, useRef, useState, type ReactElement, type ReactNode } from 'react';

type Both = { en: string; es: string };

export interface CalloutSpec {
  id: string;
  eyebrow: Both;
  /** The value already formatted in the reader's language, or null when it is missing. */
  value: string | null;
  unit: Both;
  state: CalloutState;
  source: Both;
  /** Why the value is missing (the readiness reason), used as the source when `value` is null. */
  missing?: Both;
  trend?: 'up' | 'down' | 'flat';
}

const NOT_AVAILABLE = { en: 'not available', es: 'no disponible' };

/** Why zoom, pan and the brush are off on a chart with callouts (BL-047): the shell re-ranges the y axis to the visible data on a zoom
 * of x and publishes only the x view (CAOS_APP_SHELL#245), while the callouts point at values on the chart's fixed range, so after a
 * zoom they would point at wrong values. Zoom returns when the shell publishes its y view. */
export const ZOOM_OFF_CALLOUTS = {
  en: 'No zoom: the callouts mark values on this fixed range.',
  es: 'Sin zoom: las anotaciones marcan valores en este rango fijo.',
} as const;

/** A spec and its anchor (normalised to the host) as the shell's callout definition. */
export function toCallout(spec: CalloutSpec, anchor: { x: number; y: number }, lang: 'en' | 'es'): SceneCalloutDef {
  const clamp = (v: number) => Math.max(0.01, Math.min(0.99, Number.isFinite(v) ? v : 0.5));
  const missing = spec.value === null;
  return {
    id: spec.id,
    eyebrow: spec.eyebrow,
    value: missing ? (lang === 'es' ? NOT_AVAILABLE.es : NOT_AVAILABLE.en) : spec.value!,
    unit: spec.unit,
    state: missing ? 'inactive' : spec.state,
    anchor: { x: clamp(anchor.x), y: clamp(anchor.y) },
    source: missing && spec.missing ? spec.missing : spec.source,
    ...(spec.trend ? { trend: spec.trend } : {}),
  };
}

/**
 * The nominal height of the shell's header band for `count` cards in a host `width` wide (184 by 68 px cards, 164 by 54 px below
 * 640 px, 8 px from the edges and apart, 6 px compact): only the first frame's reserve. From shell 0.24.0 the layer measures its
 * cards and reports the band it really takes (`onLayout({ bandHeight })`, also `--caos-callout-band`), and the drawing starts below
 * that (M1 of the 0.13.000 review: cards that grew when their text wrapped covered the next row and the drawing).
 */
export function calloutBand(count: number, width: number): number {
  if (count <= 0) return 0;
  const compact = width < 640;
  const w = compact ? 164 : 184;
  const h = compact ? 54 : 68;
  const gap = compact ? 6 : 8;
  const columns = width < 520 ? 2 : Math.max(1, Math.min(count, Math.floor((width - 16 + gap) / (w + gap))));
  const rows = Math.ceil(count / columns);
  return 8 + rows * h + (rows - 1) * gap + 8;
}

/** The gap between the lowest card and the drawing [px]. */
export const BAND_GAP = 8;

/** The least height the drawing under the band keeps [px]: a chart keeps its plot, its axes and its key, so it is never unmounted. */
export const MIN_DRAWING_PX = 160;

/** The least plot a chart under a band keeps on a phone [px]: room for three ticks of its value axis (the comparison at 390 px drew
 * five ticks in a plot 105 px tall). */
export const MIN_PLOT_PX = 100;

/**
 * The least height a chart's drawing needs on a phone [px]: the parts of the chart other than its plot, in flow (its axis title, its
 * key, its foot and readout, the zoom note under it), the gaps between them and the plot, its own padding and border, and a plot of
 * MIN_PLOT_PX. Never less than MIN_DRAWING_PX. At 390 px in a wide font the comparison's key took 85 px and its readout 26 px of a
 * 160 px drawing, so the plot got 0 px and the shell never drew it (gate G7, 2026-12-06): the floor is what the chart's parts take,
 * measured, never a fixed number.
 */
export function drawingFloor(partHeights: readonly number[], rowGap: number, chrome: number): number {
  const parts = partHeights.reduce((s, h) => s + Math.max(0, h), 0);
  const need = chrome + parts + Math.max(0, rowGap) * partHeights.length + MIN_PLOT_PX;
  return Math.max(MIN_DRAWING_PX, Math.ceil(need));
}

/** The largest band a host `hostHeight` tall can reserve (N5 of the 0.13.000 re-check): its height less the drawing's minimum; an
 * unmeasured host (0) does not bound it. */
export function bandLimit(hostHeight: number): number {
  return hostHeight > 0 ? Math.max(0, hostHeight - MIN_DRAWING_PX) : Number.POSITIVE_INFINITY;
}

/** The band a host reserves: the shell's measured band plus the gap once it has reported one, the nominal band before, never more than
 * the host's height less the drawing's minimum (a band reported while the layer had collapsed, a full-page capture or a viewport
 * resize, can never take the chart's room). */
export function reservedBand(measured: number | null, count: number, width: number, hostHeight = 0): number {
  const band = measured !== null && measured > 0 ? Math.ceil(measured + BAND_GAP) : calloutBand(count, width);
  return Math.min(band, bandLimit(hostHeight));
}

interface ReadBand {
  key: string;
  band: number;
}

/** The band read after a report `v` (exported for its test): the report itself, for the host `key` it was made for. From shell 0.26.0
 * the layer reports a band only for a settled layout (known defect 65, SHW-065), so no report is transient and none is held; the
 * reservation alone bounds a band that would leave the drawing no room (reservedBand, N5). */
export function nextBand(h: ReadBand | null, key: string, v: number): ReadBand {
  return h && h.key === key && h.band === v ? h : { key, band: v };
}

/**
 * The measured band of a host's SceneCallouts, from the shell's onLayout, read as the shell settled it. The band sets the plot's
 * height, the plot the anchors and the anchors the shell's card order; on shell 0.26.0 that chain settles without a hold of the
 * product's (measured on a zoomed chart at 390 px for 0.13.000, CHANGELOG), and the chart's anchors are still measured at most a few
 * times in one task (ChartCallouts).
 */
export function useMeasuredBand(key: string): [number | null, (info: { bandHeight: number }) => void] {
  const [read, setRead] = useState<ReadBand | null>(null);
  const onLayout = useCallback((info: { bandHeight: number }) => setRead((h) => nextBand(h, key, info.bandHeight)), [key]);
  return [read && read.key === key ? read.band : null, onLayout];
}

export interface Subject {
  id: string;
  /** The subject's point in pixels of the stage. */
  x: number;
  y: number;
}

/** A drawing of the product's own with its callouts: `draw` receives the box under the band and returns the drawing and its subjects. */
export function CalloutStage({
  label,
  callouts,
  draw,
  className,
}: {
  label: BiText;
  callouts: CalloutSpec[];
  draw: (box: { width: number; height: number; top: number }) => { node: ReactNode; subjects: Subject[] };
  className?: string;
}) {
  const lang = useShellLang();
  // a drawing of the product's own reads the band its cards settle on (its anchors move with the band only through the drawing's own
  // layout, which a width change redraws)
  const [measured, onLayout] = useMeasuredBand(callouts.map((c) => c.id).join(','));
  return (
    <Stage label={label} className={className}>
      {({ width, height }) => {
        // bounded to the stage's height less the drawing's minimum (N5)
        const band = reservedBand(measured, callouts.length, width, height);
        const { node, subjects } = draw({ width, height: Math.max(0, height - band), top: band });
        const items = callouts.map((c) => {
          const s = subjects.find((p) => p.id === c.id);
          return toCallout(c, s ? { x: s.x / Math.max(1, width), y: (s.y + band) / Math.max(1, height) } : { x: 0.5, y: 0.75 }, lang);
        });
        return (
          <div className="cdem-callout-host" style={{ width, height }} data-callout-band={band}>
            <div className="cdem-callout-drawing" style={{ top: band, height: Math.max(0, height - band) }}>
              {node}
            </div>
            <SceneCallouts items={items} placement="header" onLayout={onLayout} />
          </div>
        );
      }}
    </Stage>
  );
}

/** A point of a chart in its data units, for a callout's anchor. */
export interface ChartPoint {
  id: string;
  x: number;
  y: number;
}

export interface ChartFrame {
  x: [number, number];
  y: [number, number];
  xLog?: boolean;
  yLog?: boolean;
}

export interface PlotBox {
  left: number;
  top: number;
  width: number;
  height: number;
}

/** The fraction of an axis a value sits at on a rendered scale [lo, hi] (log when the axis is), clamped to the plot. */
export function scaleFraction(v: number, [lo, hi]: [number, number], log?: boolean): number {
  const l = (u: number) => Math.log10(Math.max(u, 1e-12));
  const t = log ? (l(v) - l(lo)) / (l(hi) - l(lo) || 1) : (v - lo) / (hi - lo || 1);
  return Math.max(0, Math.min(1, Number.isFinite(t) ? t : 0.5));
}

/**
 * The anchor of a data point, normalised to the callout layer: the point on the rendered scales (uPlot's valToPos: left plus the
 * fraction of the width, top plus one minus the fraction of the height of its plot area), with the plot area in the layer's own
 * pixels, divided by the layer's size, which is what the shell's SceneCallouts multiplies back.
 */
export function layerAnchor(p: ChartPoint, scale: ChartFrame, plot: PlotBox, layer: { width: number; height: number }): { x: number; y: number } {
  const fx = scaleFraction(p.x, scale.x, scale.xLog);
  const fy = scaleFraction(p.y, scale.y, scale.yLog);
  return { x: (plot.left + fx * plot.width) / Math.max(1, layer.width), y: (plot.top + (1 - fy) * plot.height) / Math.max(1, layer.height) };
}

/** The x scale uPlot rendered, from the chart's `data-view-x` ("min,max"), or null before the chart is drawn. */
export function renderedX(attr: string | null | undefined): [number, number] | null {
  if (!attr) return null;
  const v = attr.split(',').map(Number);
  return v.length === 2 && v.every(Number.isFinite) && v[1] > v[0] ? [v[0], v[1]] : null;
}

export interface ChartGeom {
  layer: { width: number; height: number };
  plot: PlotBox | null;
  viewX: [number, number] | null;
}

const near = (a: number, b: number) => Math.abs(a - b) < 0.25;
const MEASURES_PER_TASK = 6;
const sameBox = (a: PlotBox | null, b: PlotBox | null) => a === b || (!!a && !!b && near(a.left, b.left) && near(a.top, b.top) && near(a.width, b.width) && near(a.height, b.height));
const sameGeom = (a: ChartGeom, b: ChartGeom) =>
  near(a.layer.width, b.layer.width) && near(a.layer.height, b.layer.height) && sameBox(a.plot, b.plot) && (a.viewX === b.viewX || (!!a.viewX && !!b.viewX && a.viewX[0] === b.viewX[0] && a.viewX[1] === b.viewX[1]));

/** The layer's size and uPlot's plot area in the layer's pixels, from two rectangles read at the same instant: a transform of an
 * ancestor scales both alike, and the ratio of the layer's untransformed width to its drawn width undoes it. */
export function measureChart(host: HTMLElement): ChartGeom {
  const layerEl = host.querySelector<HTMLElement>(':scope > [data-caos-callout-layer]') ?? host;
  const lr = layerEl.getBoundingClientRect();
  const k = lr.width > 0 && layerEl.offsetWidth > 0 ? layerEl.offsetWidth / lr.width : 1;
  const layer = { width: lr.width * k, height: lr.height * k };
  const over = host.querySelector('.u-over');
  const o = over ? over.getBoundingClientRect() : null;
  const plot = o && o.width > 0 && o.height > 0 ? { left: (o.left - lr.left) * k, top: (o.top - lr.top) * k, width: o.width * k, height: o.height * k } : null;
  const viewX = renderedX(host.querySelector('[data-view-x]')?.getAttribute('data-view-x'));
  return { layer, plot, viewX };
}

/** What an overlay is given: `at` (a data point to the layer's pixels on the scales uPlot rendered, clamped to the plot), `plot` (the plot area in the layer's pixels, so a drawing can be kept inside it), `view` (the scales rendered, the x range of a zoomed chart included, so a curve can be cut at the edge in the axis's own scale) and `inView` (whether a data point lies inside those scales: a mark that does not is dropped, never clamped to the edge, where `at` would put it). */
export interface OverlayContext {
  at: (p: { x: number; y: number }) => { x: number; y: number };
  plot: PlotBox;
  view: ChartFrame;
  inView: (p: { x: number; y: number }) => boolean;
}

/** Whether `v` lies on the scale [lo, hi], to a rounding error of its span. */
const within = (v: number, [lo, hi]: [number, number]): boolean => {
  const eps = 1e-9 * Math.abs(hi - lo || 1);
  return Number.isFinite(v) && v >= lo - eps && v <= hi + eps;
};

/** The overlay's context for a measured chart, or null while there is no plot area: the same geometry as the anchors (`layerAnchor`). */
export function chartOverlayContext(geom: ChartGeom, frame: ChartFrame): OverlayContext | null {
  const plot = geom.plot;
  if (!plot) return null;
  const view: ChartFrame = { ...frame, x: geom.viewX ?? frame.x };
  const at = (p: { x: number; y: number }) => {
    const a = layerAnchor({ id: '', ...p }, view, plot, geom.layer);
    return { x: a.x * geom.layer.width, y: a.y * geom.layer.height };
  };
  const inView = (p: { x: number; y: number }) => within(p.x, view.x) && within(p.y, view.y);
  return { at, plot, view, inView };
}

/** A shell chart with its callouts: the band at the top, the chart below it, the anchors on the chart as uPlot rendered it. */
export function ChartCallouts({
  callouts,
  points,
  frame,
  overlay,
  children,
}: {
  callouts: CalloutSpec[];
  points: ChartPoint[];
  frame: ChartFrame;
  /** A drawing of the product's own over the chart (the comparison's interval bracket, N6), placed by `at`: a data point to the layer's
   * pixels on the scales uPlot rendered, the same geometry as the anchors; drawn once the plot area is measured. */
  overlay?: (at: OverlayContext['at'], plot: OverlayContext['plot'], view: OverlayContext['view'], inView: OverlayContext['inView']) => ReactNode;
  children: ReactNode;
}) {
  const lang = useShellLang();
  // a shell chart with callouts turns its zoom off with the reason of the callouts, unless it states its own (its view prints that one);
  // a host without callouts (an overlay only, the particle view's series) is left as its view built it
  const shellChart = isValidElement(children) && children.type === UPlotChart;
  const ownReason = shellChart && Boolean((children.props as { zoomOff?: unknown }).zoomOff);
  const offHere = shellChart && !ownReason && callouts.length > 0;
  const chart = offHere ? cloneElement(children as ReactElement<{ zoomOff?: BiText }>, { zoomOff: ZOOM_OFF_CALLOUTS }) : children;
  const host = useRef<HTMLDivElement | null>(null);
  const [geom, setGeom] = useState<ChartGeom>({ layer: { width: 0, height: 0 }, plot: null, viewX: null });
  const remeasure = useRef<() => void>(() => undefined);
  // a measurement can move what it measures (the band follows the cards, the cards the anchors): at most a few measurements are taken in
  // one task, so a chain of layout effects ends before React's update limit and the next task measures the settled layout
  const burst = useRef(0);
  remeasure.current = () => {
    const node = host.current;
    if (!node) return;
    if (burst.current === 0) setTimeout(() => (burst.current = 0), 0);
    burst.current += 1;
    if (burst.current > MEASURES_PER_TASK) {
      if (burst.current === MEASURES_PER_TASK + 1) setTimeout(() => remeasure.current(), 16);
      return;
    }
    const next = measureChart(node);
    setGeom((g) => (sameGeom(g, next) ? g : next));
  };
  // after every render: a new band moves the chart without resizing anything an observer watches
  useLayoutEffect(() => remeasure.current());
  useEffect(() => {
    const node = host.current;
    if (!node || typeof ResizeObserver === 'undefined') return;
    const run = () => remeasure.current();
    const ro = new ResizeObserver(run);
    const watched = new Set<Element>();
    const watch = () => {
      for (const el of [node, node.querySelector(':scope > [data-caos-callout-layer]'), node.querySelector('.u-over')]) {
        if (el && !watched.has(el)) {
          watched.add(el);
          ro.observe(el);
        }
      }
    };
    watch();
    // the plot area appears when uPlot is built, and its scale changes on a zoom or new data
    const mo =
      typeof MutationObserver === 'undefined'
        ? null
        : new MutationObserver(() => {
            watch();
            run();
          });
    mo?.observe(node, { subtree: true, childList: true, attributes: true, attributeFilter: ['data-view-x', 'data-drawn'] });
    run();
    return () => {
      ro.disconnect();
      mo?.disconnect();
    };
  }, []);
  const [measured, onLayout] = useMeasuredBand(`${callouts.map((c) => c.id).join(',')}:${Math.round(geom.layer.width)}`);
  const band = reservedBand(measured, callouts.length, geom.layer.width || 900, geom.layer.height);
  const scale: ChartFrame = { ...frame, x: geom.viewX ?? frame.x };
  const items = callouts.map((c) => {
    const p = points.find((q) => q.id === c.id);
    // before the chart is drawn there is no plot area to anchor to: the callout waits at the middle of the drawing
    return toCallout(c, p && geom.plot ? layerAnchor(p, scale, geom.plot, geom.layer) : { x: 0.5, y: 0.7 }, lang);
  });
  const drawing = chartOverlayContext(geom, frame);
  return (
    <div
      ref={host}
      className="cdem-callout-host cdem-callout-fill"
      // the reserved band, for the stacked layout's floor (workbench.css: below 900 px the host keeps the band plus the drawing a
      // chart needs, so taller cards never take the plot's room)
      style={{ ['--cdem-band' as string]: `${band}px` }}
      data-callout-band={band}
      data-anchored={geom.plot ? 'true' : 'false'}
      // the data point each callout names, for the browser's anchor check: it places the point on the scales uPlot rendered (its tick
      // labels and data-view-x) and measures the leader's end against it (src/views/showcase.browser.mjs, N4 and B3)
      data-anchor-points={JSON.stringify(points.map((p) => ({ id: p.id, x: p.x, y: p.y })))}
    >
      <div className="cdem-callout-drawing" style={{ top: band }}>
        {chart}
        {offHere && (
          // the shell keeps the reason of a chart whose zoom is off in an attribute only (known shell defect 75e): it is printed here,
          // in the product's own class (the shell's plot note is the card's note, which the story's certainty check reads first)
          <p className="cdem-zoom-note" data-zoom-note="callouts">
            {ZOOM_OFF_CALLOUTS[lang]}
          </p>
        )}
      </div>
      {overlay && drawing && (
        <svg className="cdem-callout-overlay" width={geom.layer.width} height={geom.layer.height} aria-hidden="true" data-callout-overlay="">
          {overlay(drawing.at, drawing.plot, drawing.view, drawing.inView)}
        </svg>
      )}
      <SceneCallouts items={items} placement="header" onLayout={onLayout} />
    </div>
  );
}

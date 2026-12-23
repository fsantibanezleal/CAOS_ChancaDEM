// The layout checks of the particle-simulation view in a browser, on this build (DM-017; B1 to B3, M1 and M2 of the independent visual
// review), run by src/pages/story.browser.mjs (`npm run check:story`) after the showcase checks. Each check
// measures the rendered page and hands the measured boxes and strings to the pure rules of src/views/dem.rules.mjs, which vitest tests with
// planted inputs; nothing here holds a number of the product. For the three operating points, at 1280 by 800 and 390 by 844, in both themes and
// both languages:
//   verdict   every column of the verdict table stands inside its card, the summary sentence is whole, and on a phone the table is restacked
//             and does not scroll sideways (B1);
//   null      no mark of a side without a value lies inside any plotting range of the three comparison charts, and the "no value" texts of the
//             strip under each chart overlap no tick label, no axis title and no other text (B2, F2);
//   ticks     no two tick labels of the comparison charts' x axes overlap (B3), read from where uPlot drew them on its canvas;
//   stage     at 1280 by 800 the stage card is at least 60 percent of the App route's viewport, its drawing region at least 40 percent, and the
//             section and the magnified zone at least 380 px high (M1, F4);
//   leaders   at 1280 by 800 the end of every callout's leader lies inside (or within 4 px of) its subject's drawn box, and no two ends are closer
//             than 20 px (R1); paths (T1, T2, T6, both sizes): every leader's path, from its card's middle through the column's edge and its own track in the
//             gutter to its subject, crosses no other callout card and no label box, shares no line with another leader, and ends on a painted pixel; classes: the six size classes are at 3 to 1 or more against the stage's background in the theme (R2); note: the
//             sentence that says which sides state no value stands on a line of its own under the axis title, which stays "Feed class", and overlaps none (R3, T3); staged: a change of
//             operating point shows the stage, the series and the rest at three times, 200 ms apart at least (R5);
//   zero      where the three comparison cards share a row, the zero tick of their three plots is at one y, within a pixel (BL-036);
//   calibration the marks of the second case lie inside their chart's plotting range, a side without a value has no mark, and the calibration's
//             group of the verdict table stands inside its card like the product's (DM-014);
//   product   the end of the P80 leader lies inside a drawn sphere whenever the frame shows product below the discharge level (BL-037);
//   limits    the limits list and the model card are on the page, inside their cards, and the Spanish page holds no English limit sentence (DM-020);
//   decimals  on the Spanish page no number is written with a decimal point outside the blocks marked lang="en" (M2);
//   shell     (second reading of 2026-12-02) each of the four charts hands the shell one series: the shell draws no key, its data table has one series
//             column and its description names the measurement and holds its lowest and highest value; no element that takes focus lies inside an
//             aria-hidden subtree of the view (B1);
//   marks     the sides of a chart have shapes of their own, in the plot and in the key, no two entries of a key have the same shape and pattern, each
//             side has as many marks as the reader table has values, and nothing the view draws over a chart lies outside its plot box (N1);
//   setting   the labels of the two setting marks of the distribution cover no curve, no measured sieve and no other label (m11);
//   overflow  no card of the view, no table and no table body in it scrolls sideways, at either size (N2);
//   numbers   no number in a cell of the model card or of the verdict tables breaks across lines, at either size (the gate's G19, 2026-12-06);
//   interaction (third reading of 2026-12-02: Z1 and R1) each of the four charts is hovered, left, walked with the arrow keys through every index,
//             tabbed away from, dragged across, double clicked and sent a wheel event, and the point is changed, at both sizes, in both themes and both
//             languages; after every action the plot of each chart has its rest height, the three comparison plots one zero line, every mark and curve
//             vertex the view draws is where it was at rest and the published x view is the full range, no key, note or slot has moved, the shell's
//             readout line has not grown, the view's slot holds its text at its height, and at every index the two readouts together name every side
//             the chart draws there; every chart that draws over its plot has its zoom off with a reason.
//   history   (DM-048, H1) the history-matching section: when its document is in the build, every column of the held-out table stands inside its card
//             (restacked on a phone, no sideways scroll), the region share chart and the ratio plane stand inside their cards, and the acceptance box, the
//             limits and every mark the plane draws lie inside its plot; when it is not, the section says so and draws no card, no chart and no table;
//   node src/views/dem.browser.mjs <origin>   checks a running build on its own
import { axisNoteProblems, calibrationMarkProblems, chartOverlapProblems, classContrastProblems, columnAlignmentProblems, columnWidthProblems, decimalProblems, hiddenFocusProblems, keyClearProblems, keyGlyphProblems, labelOverlapProblems, labelShapeProblems, leaderPathProblems, leaderProblems, leaderProductProblems, limitLanguageProblems, limitsLayoutProblems, markCountProblems, numberBreakProblems, markDriftProblems, markShapeProblems, observationRowProblems, overflowProblems, overlayInsideProblems, plotHeightProblems, readerTableProblems, readoutLineProblems, readoutNamesProblems, settingLabelProblems, shellChartProblems, shellDescriptionProblems, slotHoldProblems, stableBoxProblems, stageGeometryProblems, stageShare, stageTimesProblems, historyMatchLayoutProblems, seedsChangeProblems, seedsLayoutProblems, verdictLayoutProblems, viewRangeProblems, zeroLineProblems, zoomOffProblems } from './dem.rules.mjs';

const SIZES = [
  { width: 1280, height: 800 },
  { width: 390, height: 844 },
];
const POINTS = ['63-52', '31.5-26.5', '16-13.2'];
const URL_PATH = '/app?case=S01&view=validation&sub=particles';

async function openContext(browser, { size, lang, theme }) {
  const ctx = await browser.newContext({ viewport: size, reducedMotion: 'reduce', colorScheme: theme });
  // the text uPlot draws on each canvas, with its position and width in canvas pixels (the tick labels of an axis)
  await ctx.addInitScript(() => {
    const fill = CanvasRenderingContext2D.prototype.fillText;
    CanvasRenderingContext2D.prototype.fillText = function (text, x, y) {
      const m = this.getTransform();
      (this.canvas.__demTexts ??= []).push({ t: String(text), x: m.a * x + m.c * y + m.e, y: m.b * x + m.d * y + m.f, w: this.measureText(String(text)).width * m.a, align: this.textAlign, turned: m.b !== 0 });
      return fill.apply(this, arguments);
    };
    const clear = CanvasRenderingContext2D.prototype.clearRect;
    CanvasRenderingContext2D.prototype.clearRect = function (x, y, w, h) {
      if (x <= 0 && y <= 0 && w >= this.canvas.width && h >= this.canvas.height) this.canvas.__demTexts = [];
      return clear.apply(this, arguments);
    };
  });
  await ctx.addInitScript(
    ([l, t]) => {
      try {
        localStorage.setItem('caos.lang', l);
        localStorage.setItem('caos.theme', t);
      } catch {
        /* storage blocked: the defaults hold */
      }
    },
    [lang, theme],
  );
  return ctx;
}

/** The history-matching section (DM-048): its state, and when its document is in the build the boxes of its table, its two charts and its overlay, in CSS pixels. */
async function measureHistory(page) {
  return page.evaluate(() => {
    const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
    const root = document.querySelector('[data-hm-state]');
    if (!root) return { state: null };
    const state = root.getAttribute('data-hm-state');
    if (state !== 'ready') return { state, cards: document.querySelectorAll('[data-hm-verdict], [data-hm-region], [data-hm-plane], [data-hm-heldout]').length, charts: root.querySelectorAll('.uplot').length, tables: root.querySelectorAll('table').length, text: root.textContent ?? '' };
    const stacked = window.innerWidth < 900;
    const table = root.querySelector('[data-hm-table]');
    const card = table?.closest('figure.caos-plot');
    const wrapper = table?.closest('.cdem-tablewrap');
    const cells = stacked ? [...(table?.querySelectorAll('tbody tr:first-child th, tbody tr:first-child td') ?? [])] : [...(table?.querySelectorAll('thead th') ?? [])];
    const held = table && card && wrapper
      ? {
          card: box(card.getBoundingClientRect()),
          columns: cells.map((c, i) => ({ name: (stacked ? (c.getAttribute('data-label') ?? c.textContent) : c.textContent) ?? String(i), left: c.getBoundingClientRect().left, right: c.getBoundingClientRect().right })),
          wrapper: { scrollWidth: wrapper.scrollWidth, clientWidth: wrapper.clientWidth },
          stacked,
        }
      : null;
    const charts = [...root.querySelectorAll('[data-hm-chart]')].map((el) => {
      const plot = el.querySelector('.u-over');
      const cardEl = el.closest('figure.caos-plot');
      const uplot = el.querySelector('.uplot');
      return { id: el.getAttribute('data-hm-chart') ?? 'chart', card: cardEl ? box(cardEl.getBoundingClientRect()) : null, box: uplot ? box(uplot.getBoundingClientRect()) : null, plot: plot ? box(plot.getBoundingClientRect()) : null };
    });
    const overlay = [...root.querySelectorAll('[data-hm-overlay] [data-mark], [data-hm-overlay] [data-hm-box], [data-hm-overlay] [data-hm-limit]')].map((el, i) => ({ id: `${el.getAttribute('data-mark') ?? el.getAttribute('data-hm-limit') ?? 'box'}#${i}`, box: box(el.getBoundingClientRect()) }));
    const marks = root.querySelectorAll('[data-hm-overlay] [data-mark]').length;
    // the plane's key against the lowest edge of its chart (the shell's plot, axis title, hint and readout)
    const keyEl = root.querySelector('[data-hm-key]');
    const chartEl = root.querySelector('[data-hm-chart="plane"]');
    const bottoms = chartEl ? [...chartEl.querySelectorAll('.caos-chart-plot, .caos-chart-axis-title, .caos-chart-foot, .caos-chart-readout, canvas')].map((el) => el.getBoundingClientRect()).filter((r) => r.width > 0 && r.height > 0).map((r) => r.bottom) : [];
    const key = keyEl && bottoms.length ? [{ id: 'the key of the ratio plane', keyTop: keyEl.getBoundingClientRect().top, contentBottom: Math.max(...bottoms) }] : [];
    const rows = root.querySelectorAll('[data-hm-row]').length;
    // DM-058: the control that chooses the study (both studies in the build), its buttons and the study shown; the size-law study's reading of its own
    const controlEl = root.querySelector('[data-hm-study]');
    const control = controlEl ? { box: box(controlEl.getBoundingClientRect()), section: box(root.getBoundingClientRect()) } : null;
    const studies = [...root.querySelectorAll('[data-hm-study] [data-study]')].map((b) => ({ id: b.getAttribute('data-study'), pressed: b.getAttribute('aria-pressed') === 'true' }));
    const sizeColumn = Boolean(table?.querySelector('thead th') && [...table.querySelectorAll('thead th')].some((th) => /size exponent|exponente de tamaño/i.test(th.textContent ?? '')));
    return { state, held, charts, overlay, key, marks, rows, control, studies, shown: root.getAttribute('data-hm-shown'), edge: root.querySelectorAll('[data-hm-edge]').length, sizeColumn, hasBox: Boolean(root.querySelector('[data-hm-box]')), limits: root.querySelectorAll('[data-hm-limit]').length };
  });
}

/**
 * The checks of the history-matching section at one place: the state, and for a ready section the layout of the study shown (DM-048); when both
 * studies are in the build (DM-058) it also measures the other one after pressing its button, with the control inside the section's width, and
 * the size-law study's edge reading and size-exponent column.
 */
async function checkHistory(page, where, ok) {
  await page.waitForSelector('[data-hm-state]:not([data-hm-state="loading"])', { timeout: 20000 }).catch(() => undefined);
  await page.waitForTimeout(600);
  const h = await measureHistory(page);
  ok(h.state === 'ready' || h.state === 'unavailable', `${where}: the history-matching section is on the page, ready or saying it is not available (state ${h.state})`);
  if (h.state === 'unavailable') {
    ok(h.cards === 0 && h.charts === 0 && h.tables === 0, `${where}: a history-matching document that is not in the build draws no card, no chart and no table (${h.cards} cards, ${h.charts} charts, ${h.tables} tables)`);
    ok(/history|emparejamiento/i.test(h.text), `${where}: the section names what is not available`);
    return;
  }
  if (h.state !== 'ready') return;
  const study = (r, name) => {
    ok(r.held !== null, `${name}: the held-out table is on the page`);
    ok(r.charts.length === 2 && r.charts.every((c) => c.card && c.box), `${name}: the region share and the ratio plane are on the page (${r.charts.length} charts)`);
    ok(r.rows === 9, `${name}: the held-out table lists nine points (${r.rows})`);
    if (r.held && r.charts.every((c) => c.card && c.box)) for (const p of historyMatchLayoutProblems({ ...r.held, control: r.control, charts: r.charts.map((c) => ({ id: c.id, card: c.card, box: c.box })) })) ok(false, `${name}: ${p}`);
    ok(r.hasBox && r.limits === 2 && r.marks > 0, `${name}: the plane draws its acceptance box, its two limits and its marks (${r.marks} marks, ${r.limits} limits)`);
    ok(r.key.length === 1, `${name}: the key of the ratio plane is measured against its chart`);
    for (const p of keyClearProblems(r.key)) ok(false, `${name}: ${p}`);
    const plane = r.charts.find((c) => c.id === 'plane');
    if (plane?.plot) for (const p of overlayInsideProblems(r.overlay.filter((o) => !/^box#|^throughput#|^energy#/.test(o.id)), plane.plot, 8)) ok(false, `${name}: ${p}`);
    // the size-law study carries its edge reading and the exponent column; the seven-parameter study neither
    const sizeLaw = r.shown === 'size-law';
    ok(sizeLaw ? r.edge === 1 && r.sizeColumn : r.edge === 0 && !r.sizeColumn, `${name}: the edge reading and the size-exponent column are there for the size-law study only (${r.edge} edge rows, column ${r.sizeColumn})`);
  };
  study(h, `${where}, ${h.shown ?? 'study'}`);
  if (h.control) {
    ok(h.studies.length === 2 && h.studies.filter((s) => s.pressed).length === 1, `${where}: the study control offers two studies and marks one (${JSON.stringify(h.studies)})`);
    ok(h.studies[0]?.id === 'size-law' && h.studies[0].pressed, `${where}: the size-law study is shown first and by default`);
    const other = h.studies.find((s) => !s.pressed);
    if (other) {
      await page.click(`[data-hm-study] [data-study="${other.id}"]`);
      await page.waitForSelector(`[data-hm-shown="${other.id}"]`, { timeout: 20000 });
      await page.waitForTimeout(600);
      const o = await measureHistory(page);
      ok(o.state === 'ready' && o.shown === other.id, `${where}: pressing the other study shows it (${o.shown})`);
      if (o.state === 'ready') study(o, `${where}, ${o.shown}`);
      // back to the default, so the next combination starts as a reader opens the page
      await page.click(`[data-hm-study] [data-study="${h.studies[0].id}"]`);
      await page.waitForSelector(`[data-hm-shown="${h.studies[0].id}"]`, { timeout: 20000 });
    }
  }
}

/** The card of the replicates over seeds (DM-067): the boxes of its charts, tables, marks and key, in CSS pixels; null when the build draws none. */
async function measureSeeds(page) {
  return page.evaluate(() => {
    const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
    const root = document.querySelector('[data-seeds]');
    if (!root) return { card: null, drawn: document.querySelectorAll('[data-seeds-chart], [data-seeds-row], [data-seeds-overlay], [data-seeds-key]').length };
    const card = box(root.closest('figure.caos-plot').getBoundingClientRect());
    const stacked = window.innerWidth < 900;
    const charts = [...root.querySelectorAll('[data-seeds-chart]')].map((el) => {
      const id = el.getAttribute('data-seeds-chart');
      const plot = el.querySelector('.u-over');
      const items = [...el.querySelectorAll('[data-mark], [data-limit]')];
      return {
        id,
        feed: el.getAttribute('data-feed'),
        box: box(el.getBoundingClientRect()),
        plot: plot ? box(plot.getBoundingClientRect()) : null,
        marks: items.map((m) => m.getAttribute('transform') ?? m.getAttribute('y1')).join('|'),
        items: items.map((m, i) => ({ id: `${id}: ${m.getAttribute('data-mark') ?? 'limit'}#${i}`, box: box(m.getBoundingClientRect()) })),
      };
    });
    const tables = [...root.querySelectorAll('table[data-seeds-table-of]')].map((table) => {
      const wrapper = table.closest('.cdem-tablewrap');
      const cells = stacked ? [...table.querySelectorAll('tbody tr:first-child th, tbody tr:first-child td')] : [...table.querySelectorAll('thead th')];
      return {
        id: table.getAttribute('data-seeds-table-of'),
        columns: cells.map((c) => ({ name: (stacked ? (c.getAttribute('data-label') ?? c.textContent) : c.textContent) ?? '', left: c.getBoundingClientRect().left, right: c.getBoundingClientRect().right })),
        wrapper: { scrollWidth: wrapper.scrollWidth, clientWidth: wrapper.clientWidth },
      };
    });
    const keyEl = root.querySelector('[data-seeds-key]');
    const bottoms = [...root.querySelectorAll('[data-seeds-chart] .caos-chart-plot, [data-seeds-chart] .caos-chart-axis-title, [data-seeds-chart] .caos-chart-foot, [data-seeds-chart] .caos-chart-readout, [data-seeds-chart] canvas')].map((el) => el.getBoundingClientRect()).filter((r) => r.width > 0 && r.height > 0).map((r) => r.bottom);
    const key = [];
    if (keyEl && bottoms.length) {
      key.push({ id: 'the key of the replicates', keyTop: keyEl.getBoundingClientRect().top, contentBottom: Math.max(...bottoms) });
      const below = keyEl.nextElementSibling;
      if (below) key.push({ id: 'the table under the key', keyTop: below.getBoundingClientRect().top, contentBottom: keyEl.getBoundingClientRect().bottom });
    }
    const feeds = [...root.querySelectorAll('button[data-seeds-feed]')].map((b) => ({ id: b.getAttribute('data-seeds-feed'), pressed: b.getAttribute('aria-pressed') === 'true' }));
    return { card, charts, tables, key, feeds };
  });
}

/** The checks of the card of the replicates over seeds at one place, on the document of the build; without a card nothing of it is drawn. */
async function checkSeeds(page, where, ok) {
  await page.waitForSelector('[data-seeds-loading]', { state: 'detached', timeout: 20000 }).catch(() => undefined);
  const s = await measureSeeds(page);
  if (s.card === null) {
    ok(s.drawn === 0, `${where}: without the card of the replicates nothing of it is drawn (${s.drawn} elements)`);
    return;
  }
  if (s.feeds.length === 0) return; // a pending document with no held-out feed has no chart
  ok(s.charts.length === 2 && s.charts.every((c) => c.plot), `${where}: the replicates draw two charts (${s.charts.length})`);
  for (const p of seedsLayoutProblems(s)) ok(false, `${where}: ${p}`);
  for (const c of s.charts) if (c.plot) for (const p of overlayInsideProblems(c.items, c.plot, 8)) ok(false, `${where}: ${p}`);
  for (const p of keyClearProblems(s.key)) ok(false, `${where}: ${p}`);
  const other = s.feeds.find((f) => !f.pressed);
  if (!other) return;
  await page.click(`button[data-seeds-feed="${other.id}"]`);
  await page.waitForSelector(`[data-seeds-chart][data-feed="${other.id}"] .u-over`, { timeout: 20000 });
  await page.waitForTimeout(600);
  const o = await measureSeeds(page);
  for (const p of seedsChangeProblems(s.charts, o.charts, other.id)) ok(false, `${where}: ${p}`);
  await page.click(`button[data-seeds-feed="${s.feeds[0].id}"]`);
}

/** Everything the rules need, measured on the open page, in CSS pixels. */
async function measure(page) {
  return page.evaluate(() => {
    const box = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
    // the shell's own chart inside a block: its keys, the series columns of its data table, the text its plot names with aria-describedby
    const shellOf = (scope) => {
      const plotEl = scope.querySelector('.caos-chart-plot');
      const described = plotEl?.getAttribute('aria-describedby');
      const detail = (plotEl?.getAttribute('aria-details') ?? '').split(' ')[0];
      const table = detail ? document.getElementById(detail) : null;
      return {
        legends: scope.querySelectorAll('.caos-chart-legend').length,
        seriesColumns: table ? Math.max(0, table.querySelectorAll('thead th').length - 1) : -1,
        description: described ? (document.getElementById(described)?.textContent ?? '') : '',
      };
    };
    // the view's own screen-reader table of a block: the side of each column, its header, and the cells that hold a value
    const readerOf = (scope, side) => {
      const layer = scope.querySelector('[data-reader-layer]');
      if (!layer) return null;
      const heads = [...layer.querySelectorAll('thead th')];
      const at = heads.findIndex((th) => th.getAttribute('data-side') === side);
      const cells = at < 0 ? [] : [...layer.querySelectorAll('tbody tr')].map((tr) => tr.children[at]).filter((c) => c && c.getAttribute('data-has-value') === 'true').map((c) => c.textContent ?? '');
      const sides = heads.slice(1).map((th) => th.getAttribute('data-side') ?? '');
      const withValue = Object.fromEntries(sides.map((sd, k) => [sd, [...layer.querySelectorAll('tbody tr')].filter((tr) => tr.children[k + 1]?.getAttribute('data-has-value') === 'true').length]));
      return { label: at < 0 ? '' : (heads[at].textContent ?? '').replace(/\s*\([^)]*\)\s*$/, ''), column: cells, withValue };
    };
    // the marks the view draws in a block, with their shape and side, and the key's entries
    const marksOf = (scope) => [...scope.querySelectorAll('[data-mark]')].map((g) => ({ id: g.getAttribute('data-mark'), side: g.getAttribute('data-side'), shape: g.getAttribute('data-shape'), box: box(g.getBoundingClientRect()) }));
    const keyOf = (scope) => [...scope.querySelectorAll('[data-cdem-key] [data-key-id]')].map((li) => ({ id: li.getAttribute('data-key-id'), shape: li.getAttribute('data-glyph'), color: li.getAttribute('data-color'), dash: li.getAttribute('data-dash') }));
    const table = document.querySelector('[data-verdict-table]');
    const card = table?.closest('figure.caos-plot');
    const wrapper = table?.querySelector('.cdem-tablewrap');
    const summary = table?.querySelector('[data-verdict-summary]');
    const stacked = window.innerWidth < 900;
    const cells = stacked ? [...(table?.querySelectorAll('tbody td') ?? [])] : [...(table?.querySelectorAll('thead th') ?? [])];
    const verdict = table && card && wrapper && summary
      ? {
          card: box(card.getBoundingClientRect()),
          columns: cells.map((c, i) => ({ name: (stacked ? c.getAttribute('data-label') : c.textContent) ?? String(i), left: c.getBoundingClientRect().left, right: c.getBoundingClientRect().right })),
          wrapper: { scrollWidth: wrapper.scrollWidth, clientWidth: wrapper.clientWidth },
          summary: { ...box(summary.getBoundingClientRect()), scrollWidth: summary.scrollWidth, clientWidth: summary.clientWidth, text: summary.textContent ?? '' },
          stacked,
        }
      : null;
    // the third case's group of the verdict card (D2-5): the same measures as the product's table
    const thr = document.querySelector('[data-third-case-table]');
    const thrWrapper = thr?.querySelector('.cdem-tablewrap');
    const thrSummary = thr?.querySelector('[data-third-case-summary]');
    const thrCells = stacked ? [...(thr?.querySelectorAll('tbody td') ?? [])] : [...(thr?.querySelectorAll('thead th') ?? [])];
    const third = thr && card && thrWrapper && thrSummary
      ? {
          card: box(card.getBoundingClientRect()),
          columns: thrCells.map((c, i) => ({ name: (stacked ? c.getAttribute('data-label') : c.textContent) ?? String(i), left: c.getBoundingClientRect().left, right: c.getBoundingClientRect().right })),
          wrapper: { scrollWidth: thrWrapper.scrollWidth, clientWidth: thrWrapper.clientWidth },
          summary: { ...box(thrSummary.getBoundingClientRect()), scrollWidth: thrSummary.scrollWidth, clientWidth: thrSummary.clientWidth, text: thrSummary.textContent ?? '' },
          stacked,
        }
      : null;
    // the calibration's group of the verdict card: the same measures as the product's table
    const sec = document.querySelector('[data-second-case-table]');
    const secWrapper = sec?.querySelector('.cdem-tablewrap');
    const secSummary = sec?.querySelector('[data-second-case-summary]');
    const secCells = stacked ? [...(sec?.querySelectorAll('tbody td') ?? [])] : [...(sec?.querySelectorAll('thead th') ?? [])];
    const second = sec && card && secWrapper && secSummary
      ? {
          card: box(card.getBoundingClientRect()),
          columns: secCells.map((c, i) => ({ name: (stacked ? c.getAttribute('data-label') : c.textContent) ?? String(i), left: c.getBoundingClientRect().left, right: c.getBoundingClientRect().right })),
          wrapper: { scrollWidth: secWrapper.scrollWidth, clientWidth: secWrapper.clientWidth },
          summary: { ...box(secSummary.getBoundingClientRect()), scrollWidth: secSummary.scrollWidth, clientWidth: secSummary.clientWidth, text: secSummary.textContent ?? '' },
          stacked,
        }
      : null;
    // the limits list and the model card, each with its own card
    const limitsEl = document.querySelector('[data-limits]');
    const modelEl = document.querySelector('[data-model-card]');
    const modelWrap = modelEl?.querySelector('.cdem-tablewrap');
    const limits = limitsEl && limitsEl.closest('figure.caos-plot')
      ? { box: box(limitsEl.getBoundingClientRect()), card: box(limitsEl.closest('figure.caos-plot').getBoundingClientRect()), items: limitsEl.querySelectorAll('[data-limit]').length, scrollWidth: limitsEl.scrollWidth, clientWidth: limitsEl.clientWidth }
      : null;
    const model = modelEl && modelEl.closest('figure.caos-plot') && modelWrap
      ? { box: box(modelEl.getBoundingClientRect()), card: box(modelEl.closest('figure.caos-plot').getBoundingClientRect()), scrollWidth: modelWrap.scrollWidth, clientWidth: modelWrap.clientWidth }
      : null;
    // M3: the row of the model card that says what the calibration read, with the document's sieve and source (raw values are attributes of the row)
    const obsEl = document.querySelector('[data-observation-row]');
    const observation = obsEl ? { text: obsEl.textContent ?? '', sieve: obsEl.getAttribute('data-observation-sieve'), source: obsEl.getAttribute('data-observation-source') ?? '' } : null;
    // m5: the values of the rule table stand under their own header (the text's box against the header's); m6: the held-out cells of the calibration's table (desktop only: a phone restacks them)
    const textBox = (el) => {
      const r = document.createRange();
      r.selectNodeContents(el);
      return box(r.getBoundingClientRect());
    };
    const rulesTable = document.querySelector('[data-rules-table]');
    const rulesCols = rulesTable && !stacked
      ? [...rulesTable.querySelectorAll('thead th')].slice(1).map((th, i) => ({ id: th.textContent ?? String(i), header: box(th.getBoundingClientRect()), cells: [...rulesTable.querySelectorAll('tbody tr')].map((tr) => textBox(tr.children[i + 1])) }))
      : [];
    const heldCells = stacked
      ? []
      : [...document.querySelectorAll('.cdem-held-out')].map((td, i) => {
          const r = document.createRange();
          r.selectNodeContents(td);
          return { id: `held out, row ${i + 1}: ${(td.textContent ?? '').slice(0, 30)}`, width: td.getBoundingClientRect().width, lines: new Set([...r.getClientRects()].map((q) => Math.round(q.top))).size };
        });
    // G19 of the measured gate on the view's tables: every number token of a cell of the model card and of the verdict tables, with the lines its
    // glyphs stand on (a number broken across lines stands on two or more)
    const numbers = [];
    for (const table of document.querySelectorAll('[data-model-table], .cdem-vt table')) {
      const walker = document.createTreeWalker(table, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        const cell = node.parentElement?.closest('td, th');
        if (!cell) continue;
        for (const m of (node.textContent ?? '').matchAll(/[-+−±]?\d[\d.,\u202f\u00a0]*\d|[-+−±]?\d/g)) {
          const r = document.createRange();
          r.setStart(node, m.index);
          r.setEnd(node, m.index + m[0].length);
          const tops = new Set([...r.getClientRects()].filter((q) => q.width > 0).map((q) => Math.round(q.top)));
          // the run of the text the token stands in, between ordinary spaces (a no-break space belongs to a number): a token inside a
          // link or a DOI is part of a reference, which may wrap, and the rule leaves it out
          const text = node.textContent ?? '';
          const start = Math.max(text.lastIndexOf(' ', m.index), text.lastIndexOf('\n', m.index)) + 1;
          const ends = [text.indexOf(' ', m.index), text.indexOf('\n', m.index)].filter((i) => i >= 0);
          const word = text.slice(start, ends.length ? Math.min(...ends) : text.length);
          numbers.push({ id: `${cell.getAttribute('data-label') ?? cell.tagName.toLowerCase()}: ${(cell.textContent ?? '').slice(0, 30)}`, text: m[0], word, lines: tops.size });
        }
      }
    }
    const limitItems = [...document.querySelectorAll('[data-limit]')].map((li) => ({ code: li.getAttribute('data-limit'), text: li.querySelector('span')?.textContent ?? '' }));
    const charts = [...document.querySelectorAll('[data-comparison]')].map((root) => {
      const plot = root.querySelector('.u-over');
      // a side with no value has no mark at all: no element of the chart's overlay stands for one (the calibration's rings are its marks, counted apart)
      const nullMarks = root.querySelectorAll('[data-no-value]').length;
      const rings = [...root.querySelectorAll('[data-calibration-mark]')].map((c) => ({ id: c.getAttribute('data-calibration-mark'), box: box(c.getBoundingClientRect()) }));
      const cardEl = root.closest('figure.caos-plot');
      const cardBox = cardEl ? cardEl.getBoundingClientRect() : null;
      // the tick labels of the x axis: the canvas texts below the plot that end in "mm" (the feed classes), as boxes in page pixels
      const labels = [];
      for (const canvas of root.querySelectorAll('canvas')) {
        const r = canvas.getBoundingClientRect();
        const k = canvas.width ? r.width / canvas.width : 1;
        for (const t of canvas.__demTexts ?? []) {
          if (t.turned || !/mm$/.test(t.t) || /^(No value|Sin valor)/.test(t.t)) continue;
          const left = t.align === 'center' ? t.x - t.w / 2 : t.align === 'right' || t.align === 'end' ? t.x - t.w : t.x;
          labels.push({ text: t.t, left: r.left + left * k, right: r.left + (left + t.w) * k, top: r.top + (t.y - 10) * k, bottom: r.top + (t.y + 3) * k });
        }
      }
      // every other text the chart's canvas draws below its plot (the tick labels and the axis title), as boxes in page pixels
      const below = [];
      const plotBottom = plot ? plot.getBoundingClientRect().bottom : 0;
      for (const canvas of root.querySelectorAll('canvas')) {
        const r = canvas.getBoundingClientRect();
        const k = canvas.width ? r.width / canvas.width : 1;
        for (const t of canvas.__demTexts ?? []) {
          if (t.turned || r.top + t.y * k < plotBottom) continue;
          const left = t.align === 'center' ? t.x - t.w / 2 : t.align === 'right' || t.align === 'end' ? t.x - t.w : t.x;
          below.push({ text: t.t, box: { left: r.left + left * k, right: r.left + (left + t.w) * k, top: r.top + (t.y - 10) * k, bottom: r.top + (t.y + 3) * k } });
        }
      }
      // the note of the missing sides: a line of its own under the chart's axis title; the title is the canvas text "Feed class"
      const noteEl = root.querySelector('[data-axis-note]');
      const note = noteEl ? box(noteEl.getBoundingClientRect()) : null;
      const title = below.find((t) => /^(Feed class|Clase de alimentación)$/.test(t.text)) ?? null;
      const keyHeight = root.querySelector('[data-cdem-key]')?.getBoundingClientRect().height ?? 0;
      // the view's readout slot stands between the chart and the key, so the note under the key is that much further from the axis title
      const cursorSlotHeight = root.querySelector('[data-cursor-slot]')?.getBoundingClientRect().height ?? 0;
      const slot = noteEl ? { height: noteEl.getBoundingClientRect().height, scrollHeight: noteEl.scrollHeight, clientHeight: noteEl.clientHeight } : null;
      // B1: what a screen reader gets (the view's own table and summary) and M1/M2: the key's entries and the stopped marks
      const layer = root.querySelector('[data-reader-layer]');
      const reader = layer
        ? { head: [...layer.querySelectorAll('thead th')].map((th) => th.textContent ?? ''), rows: [...layer.querySelectorAll('tbody tr')].map((tr) => [...tr.children].map((c) => c.textContent ?? '')), summary: layer.querySelector('[data-reader-summary]')?.textContent ?? '' }
        : null;
      const key = keyOf(root);
      const stoppedRings = [...root.querySelectorAll('[data-calibration-mark][data-stopped]')].map((c) => c.getAttribute('data-calibration-mark'));
      const crosses = [...root.querySelectorAll('[data-shape="ring-cross"], [data-shape="box-cross"]')].map((c) => c.getAttribute('data-mark'));
      const shell = shellOf(root);
      const measurementReader = readerOf(root, 'measurement');
      const marks = marksOf(root);
      const overlayItems = [...root.querySelectorAll('[data-callout-overlay] [data-mark], [data-callout-overlay] [data-measurement-band]')].map((el, i) => ({ id: `${el.getAttribute('data-mark') ? `${el.getAttribute('data-side')} mark at ${el.getAttribute('data-mark')}` : `band at ${el.getAttribute('data-measurement-band')}`}#${i}`, box: box(el.getBoundingClientRect()) }));
      const sideCounts = measurementReader ? Object.entries(readerOf(root, 'measurement').withValue).map(([side, withValue]) => ({ side, drawn: marks.filter((m) => m.side === side).length, withValue })) : [];
      return { q: root.getAttribute('data-comparison'), reader, key, stoppedRings, crosses, shell, measurementReader, marks, overlayItems, sideCounts, keyHeight, cursorSlotHeight, plot: plot ? box(plot.getBoundingClientRect()) : null, nullMarks, rings, zeroY: plot ? plot.getBoundingClientRect().bottom : null, card: cardBox ? { left: cardBox.left, top: cardBox.top } : null, slot, labels, below, note, title };
    });
    // the distribution: the shell's chart, the view's curves (their pieces as polylines in page pixels), measured sieves, setting marks and labels
    const distEl = document.querySelector('[data-distribution]');
    const distPlot = distEl?.querySelector('.u-over');
    const toPage = (el, x, y) => {
      const m = el.getScreenCTM();
      const q = new DOMPoint(x, y).matrixTransform(m ?? undefined);
      return { x: q.x, y: q.y };
    };
    const curvePieces = distEl
      ? [...distEl.querySelectorAll('path[data-curve]')].flatMap((path) =>
          (path.getAttribute('d') ?? '')
            .split('M')
            .filter(Boolean)
            .map((piece, k) => ({
              id: `${path.getAttribute('data-curve')}#${k}`,
              points: piece.split('L').map((pt) => {
                const [x, y] = pt.trim().split(/\s+/).map(Number);
                return toPage(path, x, y);
              }),
            })),
        )
      : [];
    const distribution = distEl && distPlot
      ? {
          plot: box(distPlot.getBoundingClientRect()),
          shell: shellOf(distEl),
          reader: readerOf(distEl, 'measured'),
          key: keyOf(distEl),
          marks: marksOf(distEl),
          curves: curvePieces,
          labels: [...distEl.querySelectorAll('[data-setting-label]')].map((t) => ({ text: t.textContent ?? '', box: box(t.getBoundingClientRect()) })),
          items: [...distEl.querySelectorAll('[data-callout-overlay] [data-mark], [data-callout-overlay] [data-curve], [data-callout-overlay] [data-setting-mark], [data-callout-overlay] [data-setting-label]')].map((el, i) => ({ id: `${el.getAttribute('data-curve') ? `curve ${el.getAttribute('data-curve')}` : el.getAttribute('data-setting-mark') ? `${el.getAttribute('data-setting-mark')} setting line` : el.getAttribute('data-setting-label') ? `${el.getAttribute('data-setting-label')} setting label` : `${el.getAttribute('data-side')} mark at ${el.getAttribute('data-mark')}`}#${i}`, box: box(el.getBoundingClientRect()) })),
        }
      : null;
    // B1: no element that takes focus inside an aria-hidden subtree of the view
    const FOCUS = 'a[href], button, input, select, textarea, summary, iframe, [tabindex]:not([tabindex^="-"]), [contenteditable=""], [contenteditable="true"]';
    const nameOf = (el) => `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}${typeof el.className === 'string' && el.className ? `.${el.className.split(' ')[0]}` : ''}${el.hasAttribute('tabindex') ? `[tabindex=${el.getAttribute('tabindex')}]` : ''}`;
    const hidden = [...document.querySelectorAll('.cdem-dem [aria-hidden="true"]')].map((el, i) => ({ id: `${nameOf(el)}#${i}`, focusable: [...(el.matches(FOCUS) ? [el] : []), ...el.querySelectorAll(FOCUS)].map(nameOf) }));
    // the key of each chart against the lowest edge of what the chart above it draws (the shell's plot, axis title, hint and readout)
    const keyClear = [...document.querySelectorAll('.cdem-dem [data-cdem-key]')].filter((key) => !key.closest('[data-hm-state]')).flatMap((key, k) => {
      const chart = key.parentElement?.querySelector('.cdem-axis-chart, .cdem-distribution-chart');
      if (!chart) return [];
      // what a reader sees of the shell's chart: its plot, its axis title and its foot (hint and readout); its data table is for a screen reader and has no place on the screen
      const bottoms = [...chart.querySelectorAll('.caos-chart-plot, .caos-chart-axis-title, .caos-chart-foot, .caos-chart-readout, canvas')].map((el) => el.getBoundingClientRect()).filter((r) => r.width > 0 && r.height > 0).map((r) => r.bottom);
      const name = (key.closest('figure.caos-plot')?.getAttribute('data-plot') ?? `chart ${k}`).slice(0, 48);
      return bottoms.length ? [{ id: `the key of "${name}"`, keyTop: key.getBoundingClientRect().top, contentBottom: Math.max(...bottoms) }] : [];
    });
    // N2: the cards of the view, and the tables and table bodies in them, against their own boxes
    const overflow = [...document.querySelectorAll('.cdem-dem figure.caos-plot')].flatMap((card, k) => {
      const name = (card.getAttribute('data-plot') ?? `card ${k}`).slice(0, 48);
      return [
        { id: `the card "${name}"`, scrollWidth: card.scrollWidth, clientWidth: card.clientWidth },
        ...[...card.querySelectorAll('table')].flatMap((t, i) => {
          const head = (t.querySelector('th')?.textContent ?? `table ${i}`).slice(0, 30);
          return [
            { id: `the table "${head}" of the card "${name}"`, scrollWidth: t.scrollWidth, clientWidth: t.clientWidth },
            ...[...t.querySelectorAll('tbody')].map((b) => ({ id: `the tbody of the table "${head}" of the card "${name}"`, scrollWidth: b.scrollWidth, clientWidth: b.clientWidth })),
          ];
        }),
      ];
    });
    // every chart root of the view, each with its plot, tick labels, axis title, key and hint
    const roots = [...document.querySelectorAll('.cdem-dem .uplot')].map((el, i) => ({ id: `${el.closest('[data-stroke-series]') ? 'series' : el.closest('[data-comparison]') ? 'comparison' : el.closest('[data-distribution]') ? 'distribution' : 'chart'}#${i}`, box: box(el.getBoundingClientRect()) }));
    // the leaders of the callouts and the subjects they name (page pixels); the six size classes and the stage's background
    const leaderSvg = document.querySelector('[data-chart="dem-callout-leaders"]');
    const sv = leaderSvg ? leaderSvg.getBoundingClientRect() : null;
    const replayCanvas = document.querySelector('canvas[data-chart="dem-replay"], [data-chart="dem-replay"] canvas, canvas[data-frame]');
    const painted = (x, y) => {
      if (!replayCanvas) return null;
      const r = replayCanvas.getBoundingClientRect();
      const k = replayCanvas.width / r.width;
      const cx = Math.round((x - r.left) * k);
      const cy = Math.round((y - r.top) * k);
      const ctx = replayCanvas.getContext('2d');
      const w = 7;
      const d = ctx.getImageData(Math.max(0, cx - 3), Math.max(0, cy - 3), w, w).data;
      const bg = ctx.getImageData(0, 0, 1, 1).data;
      for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 0 && (Math.abs(d[i] - bg[0]) + Math.abs(d[i + 1] - bg[1]) + Math.abs(d[i + 2] - bg[2]) > 30 || d[i + 3] !== bg[3])) return true;
      return false;
    };
    const leaders = sv
      ? [...leaderSvg.querySelectorAll('[data-callout-leader]')].map((l) => {
          const id = l.getAttribute('data-callout-leader');
          const sub = leaderSvg.querySelector(`[data-subject="${id}"]`);
          const points = (l.getAttribute('data-points') ?? '').split(' ').filter(Boolean).map((q) => { const [x, y] = q.split(',').map(Number); return { x: sv.left + x, y: sv.top + y }; });
          const end = { x: sv.left + Number(l.getAttribute('data-end-x')), y: sv.top + Number(l.getAttribute('data-end-y')) };
          return { id, end, points, painted: painted(end.x, end.y), box: sub ? box(sub.getBoundingClientRect()) : null };
        })
      : [];
    const cards = [...document.querySelectorAll('[data-caos-callout]')].map((el) => ({ id: el.getAttribute('data-caos-callout'), box: box(el.getBoundingClientRect()) }));
    const stageLabels = [...document.querySelectorAll('svg[data-chart="dem-replay-labels"] text')].map((el) => ({ text: el.textContent ?? '', box: box(el.getBoundingClientRect()) }));
    // the stopped run's per-stroke charts: the stop label, the series line and the cursor's line, as boxes
    // the shapes the stage draws that a label must not cover, from the canvas's own drawing data, moved to page pixels
    const mainCanvas = document.querySelector('canvas[data-chart="dem-replay"]');
    let shapes = null;
    if (mainCanvas?.getAttribute('data-shapes')) {
      const cr = mainCanvas.getBoundingClientRect();
      const raw = JSON.parse(mainCanvas.getAttribute('data-shapes'));
      shapes = {
        circles: raw.circles.map(([x, y, r]) => [cr.left + x, cr.top + y, r]),
        plates: raw.plates.map(([a, b, c, d]) => [cr.left + a, cr.top + b, cr.left + c, cr.top + d]),
        level: cr.top + raw.level,
        area: { left: cr.left + raw.area[0], top: cr.top + raw.area[1], right: cr.left + raw.area[2], bottom: cr.top + raw.area[3] },
      };
    }
    const stopLabels = [...document.querySelectorAll('[data-stop-label]')].map((el) => box(el.getBoundingClientRect()));
    const css = getComputedStyle(document.documentElement);
    const hex = (v) => {
      const t = v.trim();
      if (t.startsWith('#')) return t;
      const m = t.match(/\d+/g);
      return m ? `#${m.slice(0, 3).map((n) => Number(n).toString(16).padStart(2, '0')).join('')}` : t;
    };
    const classes = [0, 1, 2, 3, 4, 5].map((i) => hex(css.getPropertyValue(`--cdem-size-${i}`)));
    const surface = hex(css.getPropertyValue('--color-surface'));
    const stageCard = document.querySelector('[data-frames]')?.closest('figure.caos-plot');
    const drawing = document.querySelector('[data-dem-stage]');
    const heightOf = (sel) => document.querySelector(sel)?.getBoundingClientRect().height ?? 0;
    const root = document.querySelector('.cdem-dem');
    const texts = [];
    if (root) {
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      for (let n = walker.nextNode(); n; n = walker.nextNode()) {
        const el = n.parentElement;
        if (!el || el.closest('script, style, [aria-hidden="true"], [data-version]')) continue;
        if (!/\d\.\d/.test(n.nodeValue ?? '')) continue;
        texts.push({ text: n.nodeValue ?? '', quoted: Boolean(el.closest('[lang="en"], [translate="no"]')) });
      }
    }
    return {
      verdict,
      second,
      third,
      limits,
      model,
      distribution,
      hidden,
      overflow,
      keyClear,
      limitItems,
      observation,
      rulesCols,
      heldCells,
      numbers,
      charts,
      roots,
      leaders,
      cards,
      stageLabels,
      stopLabels,
      shapes,
      classes,
      surface,
      stage: stageCard ? { width: stageCard.getBoundingClientRect().width, height: stageCard.getBoundingClientRect().height } : null,
      drawing: drawing ? { width: drawing.getBoundingClientRect().width, height: drawing.getBoundingClientRect().height } : null,
      section: { height: heightOf('[data-chart="dem-replay"]') },
      zone: { height: heightOf('[data-chart="dem-inset"]') },
      texts,
      viewport: { width: window.innerWidth, height: window.innerHeight },
    };
  });
}

/** The P80 leader's end and the stage's shapes (page pixels) with the stroke cursor at the given fractions of its range: the opening frame of a point may hold no product below the discharge level, so the check walks the replay. */
async function leaderFrames(page, fractions) {
  const out = [];
  for (const f of fractions) {
    await page.evaluate((frac) => {
      const el = document.querySelector('.cdem-controls input[type="range"]');
      if (!el) return;
      const lo = Number(el.min);
      const hi = Number(el.max);
      const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
      set.call(el, String(lo + frac * (hi - lo)));
      el.dispatchEvent(new Event('input', { bubbles: true }));
    }, f);
    await page.waitForTimeout(350);
    out.push(
      await page.evaluate(() => {
        const svg = document.querySelector('[data-chart="dem-callout-leaders"]');
        const sv = svg ? svg.getBoundingClientRect() : null;
        const leader = svg?.querySelector('[data-callout-leader="p80"]');
        const canvas = document.querySelector('canvas[data-chart="dem-replay"]');
        if (!sv || !leader || !canvas?.getAttribute('data-shapes')) return null;
        const cr = canvas.getBoundingClientRect();
        const raw = JSON.parse(canvas.getAttribute('data-shapes'));
        return {
          end: { x: sv.left + Number(leader.getAttribute('data-end-x')), y: sv.top + Number(leader.getAttribute('data-end-y')) },
          circles: raw.circles.map(([x, y, r]) => [cr.left + x, cr.top + y, r]),
          level: cr.top + raw.level,
          area: { left: cr.left + raw.area[0], top: cr.top + raw.area[1], right: cr.left + raw.area[2], bottom: cr.top + raw.area[3] },
        };
      }),
    );
  }
  return out;
}

/** R5: the time, from the click, at which the stage, the series and the rest are shown after a change of operating point (motion allowed). */
async function stagedTimes(browser, base, ok) {
  const ctx = await browser.newContext({ viewport: SIZES[0], reducedMotion: 'no-preference', colorScheme: 'dark' });
  try {
    const page = await ctx.newPage();
    await page.goto(base + URL_PATH, { waitUntil: 'domcontentloaded' });
    await page.waitForSelector('[data-point-choice]', { timeout: 20000 });
    await page.waitForSelector('[data-comparison] .u-over', { timeout: 20000 });
    await page.waitForTimeout(600);
    await page.evaluate(() => {
      window.__demFlips = [];
      const t0 = { v: 0 };
      window.__demClick = () => {
        t0.v = performance.now();
        const seen = new Set();
        const obs = new MutationObserver(() => {
          document.querySelectorAll('.cdem-reveal').forEach((el, i) => {
            if (el.getAttribute('data-on') === 'true' && !seen.has(i)) {
              seen.add(i);
              window.__demFlips.push({ i, t: performance.now() - t0.v });
            }
          });
        });
        obs.observe(document.body, { attributes: true, attributeFilter: ['data-on'], subtree: true });
      };
    });
    await page.evaluate(() => window.__demClick());
    await page.click('button[data-point="31.5-26.5"]');
    await page.waitForTimeout(1500);
    const flips = await page.evaluate(() => window.__demFlips);
    const times = [0, 1, 2].map((i) => flips.find((f) => f.i === i)?.t).filter((t) => t !== undefined);
    for (const p of stageTimesProblems(times)) ok(false, `staged change of point: ${p}`);
    return times.map((t) => Math.round(t));
  } finally {
    await ctx.close();
  }
}

/** The four charts of the view, in the order they are measured. */
const CHART_IDS = ['throughput', 'net_power', 'p80', 'distribution'];

/** The selector of a chart's plot area (uPlot's `.u-over`), of the shell's focusable plot, and of the element that holds everything of the chart's card: the chart, the slot, the key and the note. */
const plotOf = (id) => (id === 'distribution' ? '[data-distribution] .u-over' : `[data-comparison="${id}"] .u-over`);
const focusOf = (id) => (id === 'distribution' ? '[data-distribution] .caos-chart-plot' : `[data-comparison="${id}"] .caos-chart-plot`);

/**
 * The state of the four charts, measured the same way before and after every action (R1 and Z1 of the third reading). What the view draws over a
 * chart is read from its overlay in the overlay's own pixels (a scroll of the page cannot move them): every element's id and the numbers of its
 * geometry, in document order. A key, a note or a slot is placed against the top of its chart's own box, for the same reason.
 */
async function chartState(page) {
  return page.evaluate((ids) => {
    const NUM = /-?\d+(?:\.\d+)?(?:e-?\d+)?/g;
    const GEOMETRY = ['x', 'y', 'x1', 'y1', 'x2', 'y2', 'width', 'height', 'cx', 'cy', 'r', 'd', 'transform'];
    return ids.map((id) => {
      const container = id === 'distribution' ? document.querySelector('[data-distribution]') : document.querySelector(`[data-comparison="${id}"] .cdem-comparison-chart`);
      if (!container) return { id, missing: true };
      const top = container.getBoundingClientRect().top;
      const part = (sel) => {
        const el = container.querySelector(sel);
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return { top: r.top - top, height: r.height };
      };
      const host = container.querySelector('.caos-chart');
      const over = container.querySelector('.u-over');
      const or = over ? over.getBoundingClientRect() : null;
      const card = container.closest('figure.caos-plot');
      const svg = container.querySelector('[data-callout-overlay]');
      const elements = svg
        ? [...svg.querySelectorAll('g[data-mark], path, rect, line, circle, text')].map((el, i) => {
            const owner = el.closest('[data-mark]');
            const name = owner ? `${owner.getAttribute('data-side')} at ${owner.getAttribute('data-mark')}` : (el.getAttribute('data-curve') ?? el.getAttribute('data-setting-mark') ?? el.getAttribute('data-setting-label') ?? el.getAttribute('data-measurement-band') ?? '');
            const nums = [];
            for (const a of GEOMETRY) {
              const v = el.getAttribute(a);
              if (v !== null) for (const n of v.match(NUM) ?? []) nums.push(Number(n));
            }
            return { id: `${el.tagName.toLowerCase()} ${name}#${i}`, nums };
          })
        : [];
      const readout = container.querySelector('.caos-chart-readout');
      const slotEl = container.querySelector('[data-cursor-slot]');
      const slot = slotEl ? { ...part('[data-cursor-slot]'), scrollHeight: slotEl.scrollHeight, clientHeight: slotEl.clientHeight, text: slotEl.textContent ?? '', state: slotEl.getAttribute('data-state') } : null;
      return {
        id,
        plotHeight: or ? or.height : null,
        zeroY: or ? or.bottom : null,
        cardTop: card ? card.getBoundingClientRect().top : null,
        viewX: host ? host.getAttribute('data-view-x') : null,
        zoomable: host ? host.getAttribute('data-zoomable') : null,
        why: host ? host.getAttribute('data-zoom-off') : null,
        // Z2 of the fourth reading: the reason is in the visible text of the chart's own card (the nearest ancestor that holds this chart and no other)
        shown: (() => {
          const why = host ? host.getAttribute('data-zoom-off') : null;
          if (!why) return false;
          const squash = (s) => s.replace(/\s+/g, ' ');
          let el = container;
          for (let up = 0; up < 6 && el; up++, el = el.parentElement) {
            if (el.querySelectorAll('[data-view-x]').length > 1) break;
            if (squash(el.innerText ?? '').includes(squash(why))) return true;
          }
          return false;
        })(),
        overlay: container.querySelectorAll('[data-callout-overlay] [data-mark], [data-callout-overlay] path[data-curve]').length > 0,
        readout: readout ? readout.getBoundingClientRect().height : null,
        key: part('[data-cdem-key]'),
        note: part('[data-axis-note]'),
        slot,
        rows: container.querySelectorAll('[data-reader-layer] tbody tr').length,
        elements,
      };
    });
  }, CHART_IDS);
}

/** What the two readouts say at the index the keyboard crosshair is on, with the reader table's row of that index (the sides, their names as the headers write them, their values). */
async function readoutAt(page, id) {
  return page.evaluate(
    ([chart]) => {
      const container = chart === 'distribution' ? document.querySelector('[data-distribution]') : document.querySelector(`[data-comparison="${chart}"] .cdem-comparison-chart`);
      const shellEl = container?.querySelector('.caos-chart-readout');
      const slotEl = container?.querySelector('[data-cursor-slot]');
      const layer = container?.querySelector('[data-reader-layer]');
      const heads = layer ? [...layer.querySelectorAll('thead th')].slice(1) : [];
      // the index the slot declares: the position the shell's cursor is at (its keyboard crosshair visits the x values where its one series has a value)
      const declared = slotEl?.getAttribute('data-index');
      const index = declared === null || declared === undefined || declared === '' ? null : Number(declared);
      const rows = layer ? [...layer.querySelectorAll('tbody tr')] : [];
      const row = index === null ? null : (rows[index] ?? null);
      // the rows where the measurement has a value: the positions the keyboard can reach on a chart whose one shell series is the measurement
      const measuredAt = rows.map((tr, i) => ([...tr.children].slice(1).some((td, c) => /^(measurement|measured)$/.test(heads[c]?.getAttribute('data-side') ?? '') && td.getAttribute('data-has-value') === 'true') ? i : -1)).filter((i) => i >= 0);
      const cols = row
        ? heads.map((th, c) => {
            const cell = row.children[c + 1];
            const has = cell?.getAttribute('data-has-value') === 'true';
            return {
              id: th.getAttribute('data-side') ?? '',
              // the header's name without its unit, and for a curve of a run that stopped without the clause of the stop (the slot names it in a few words)
              name: (th.textContent ?? '').replace(/\s*\([^)]*\)\s*$/, '').replace(/,\s*(product|producto)\b.*$/, ''),
              value: has ? (cell.textContent ?? '').replace(/\s*\(.*$/, '') : null,
            };
          })
        : [];
      return { shell: shellEl?.textContent ?? '', shellHeight: shellEl ? shellEl.getBoundingClientRect().height : null, slot: slotEl?.textContent ?? '', slotHeight: slotEl ? slotEl.getBoundingClientRect().height : null, scrollHeight: slotEl?.scrollHeight ?? 0, clientHeight: slotEl?.clientHeight ?? 0, state: slotEl?.getAttribute('data-state') ?? null, cols, index, measuredAt };
    },
    [id],
  );
}

/** What every chart must still be after an action: the problems of the rules, each named with the chart. `rest` is the state before any action on the page, `base` the state of this point before its actions (the drawing's own rest). */
function afterActionProblems(rest, base, now) {
  const out = [];
  const byId = (list) => Object.fromEntries(list.map((c) => [c.id, c]));
  const r = byId(rest);
  const b = byId(base);
  for (const c of now) {
    if (c.missing) {
      out.push(`the chart "${c.id}" is not on the page`);
      continue;
    }
    for (const p of plotHeightProblems([{ id: c.id, rest: r[c.id].plotHeight, now: c.plotHeight }])) out.push(p);
    for (const p of viewRangeProblems([{ id: c.id, full: r[c.id].viewX, now: c.viewX }])) out.push(p);
    for (const p of readoutLineProblems([{ id: c.id, rest: r[c.id].readout, now: c.readout }])) out.push(p);
    // the key of the distribution names the stop of a run at the point where one stopped, so its lines are the point's: an action must not change it
    // (against the point's own state before any action); every other box, and every plot, is held to the rest state of the first point
    const held = (k) => (c.id === 'distribution' && k === 'key' && b[c.id] && !b[c.id].missing ? b[c.id][k] : r[c.id][k]);
    const boxes = ['key', 'note', 'slot'].filter((k) => held(k) && c[k]).map((k) => ({ id: `the ${k} of "${c.id}"`, rest: held(k), now: c[k] }));
    for (const p of stableBoxProblems(boxes)) out.push(p);
    if (c.slot && r[c.id].slot) for (const p of slotHoldProblems([{ id: c.id, height: c.slot.height, rest: r[c.id].slot.height, scrollHeight: c.slot.scrollHeight, clientHeight: c.slot.clientHeight }])) out.push(p);
    if (b[c.id] && !b[c.id].missing) for (const p of markDriftProblems(c.id, b[c.id].elements, c.elements)) out.push(p);
  }
  const zeroed = now.filter((c) => !c.missing && c.id !== 'distribution' && c.zeroY !== null && c.cardTop !== null).map((c) => ({ id: c.id, zeroY: c.zeroY, card: { left: 0, top: c.cardTop } }));
  for (const p of zeroLineProblems(zeroed)) out.push(p);
  return out;
}

/**
 * Z1 and R1 of the third reading, measured on the built page: the actions a reader makes on the four charts, then the state of the four charts
 * against their rest. The view's own check had never hovered, pressed a key or dragged before it measured, which is why a hover that shrank a plot
 * from 131 to 36 px and a zoom that put every mark off its value passed it. Each action is named in the failure with the page, the chart and the
 * numbers the rule measured.
 */
export async function interactionChecks({ browser, base, ok }) {
  let pages = 0;
  let actions = 0;
  let steps = 0;
  const reach = [];
  const wait = (page, ms = 110) => page.waitForTimeout(ms);
  for (const size of SIZES) {
    for (const theme of ['dark', 'light']) {
      for (const lang of ['en', 'es']) {
        const ctx = await openContext(browser, { size, lang, theme });
        try {
          const page = await ctx.newPage();
          await page.goto(base + URL_PATH, { waitUntil: 'domcontentloaded' });
          await page.waitForSelector('[data-point-choice]', { timeout: 20000 });
          await page.waitForSelector('[data-comparison] .u-over', { timeout: 20000 });
          await page.waitForTimeout(900);
          // the rest state: before any pointer or key event on a chart
          const rest = await chartState(page);
          pages += 1;
          const head = `${size.width} by ${size.height}, ${theme}, ${lang}`;
          ok(rest.length === 4 && rest.every((c) => !c.missing && c.plotHeight !== null), `${head}: the four charts are measured at rest`);
          for (const p of zoomOffProblems(rest.filter((c) => !c.missing).map((c) => ({ id: c.id, overlay: c.overlay, zoomable: c.zoomable, why: c.why, shown: c.shown })))) ok(false, `${head}: ${p}`);
          for (const point of POINTS) {
            const where = `${point} at ${head}`;
            if (point !== POINTS[0]) {
              await page.click(`button[data-point="${point}"]`);
              await page.waitForSelector(`.cdem-dem[data-point="${point}"] [data-dem-stage]`, { timeout: 20000 });
              await page.waitForTimeout(900);
            }
            const base0 = await chartState(page);
            // the choice of another operating point: the plots, the zero line, the keys, notes and slots are those of the rest
            for (const p of afterActionProblems(rest, base0, base0)) ok(false, `${where}, after the choice of the point: ${p}`);
            const check = async (chart, action) => {
              const now = await chartState(page);
              actions += 1;
              for (const p of afterActionProblems(rest, base0, now)) ok(false, `${where}, ${chart}, after ${action}: ${p}`);
            };
            for (const id of CHART_IDS) {
              const plot = page.locator(plotOf(id));
              await plot.scrollIntoViewIfNeeded();
              // a hover over the plot's middle
              await plot.hover({ force: true });
              await wait(page);
              await check(id, 'a hover');
              // the pointer leaves
              await page.mouse.move(2, 2);
              await wait(page);
              await check(id, 'the pointer leaving');
              // the arrow keys through every index of the chart: Home, then one arrow key per index
              await page.locator(focusOf(id)).focus();
              const n = base0.find((c) => c.id === id).rows;
              ok(n >= 3, `${where}, ${id}: the reader table has the rows of the chart (${n})`);
              const visited = [];
              let measuredAt = [];
              for (let k = 0; k < n; k++) {
                await page.keyboard.press(k === 0 ? 'Home' : 'ArrowRight');
                await page.waitForTimeout(70);
                const at = await readoutAt(page, id);
                measuredAt = at.measuredAt;
                if (at.index !== null) visited.push(at.index);
                steps += 1;
                const rest0 = rest.find((c) => c.id === id);
                for (const p of readoutLineProblems([{ id, rest: rest0.readout, now: at.shellHeight ?? 0 }])) ok(false, `${where}, ${id}, arrow walk at index ${k}: ${p}`);
                for (const p of slotHoldProblems([{ id, height: at.slotHeight ?? 0, rest: rest0.slot.height, scrollHeight: at.scrollHeight, clientHeight: at.clientHeight }])) ok(false, `${where}, ${id}, arrow walk at index ${k}: ${p}`);
                ok(at.state === 'read' && at.index !== null, `${where}, ${id}, arrow walk, key press ${k}: the slot reads an index (state ${at.state}, index ${at.index})`);
                if (at.index !== null) for (const p of readoutNamesProblems({ id, index: at.index, shell: at.shell, slot: at.slot, cols: at.cols, mode: id === 'distribution' ? 'omit' : 'say', noValue: lang === 'es' ? 'sin valor' : 'no value' })) ok(false, `${where}, ${id}, arrow walk, key press ${k}: ${p}`);
              }
              // the walk goes forward and reads every position of the chart, one per key press, from the first to the last: since shell
              // 0.26.6 (SHC-109, CAOS_APP_SHELL#288) the keyboard crosshair keeps the requested observation, so it also stands on a size
              // that is no measured sieve, where the readout omits the measurement (checked at every key above). On shell 0.26.3 it
              // snapped to the positions with a value (known shell defect 75 (d)), which this check asserted until 0.19.001 (issue #181).
              const last = measuredAt.length ? Math.max(...measuredAt) : -1;
              const first = visited.indexOf(last);
              ok(visited.every((v, i) => i === 0 || v > visited[i - 1]), `${where}, ${id}: the arrow walk goes forward, one position per key press (${visited.join(', ')})`);
              const reached = [...new Set(visited)];
              ok(measuredAt.length > 0 && measuredAt.every((i) => reached.includes(i)), `${where}, ${id}: the arrow walk reads every position with a measurement (${measuredAt.join(', ')}; read ${reached.join(', ')})`);
              ok(reached.length === n && reached.every((i) => i >= 0 && i < n), `${where}, ${id}: the arrow walk reads every position of the chart, measured or not (read ${reached.join(', ')}; ${n} rows)`);
              reach.push({ where, id, rows: n, reached: reached.length, back: visited.slice(first + 1).some((v) => v < last) });
              await check(id, 'the arrow walk');
              await page.keyboard.press('Tab');
              await wait(page);
              await check(id, 'Tab away');
              // a drag across the plot, a double click and a wheel event: zoom is off, so none of them moves anything
              await plot.scrollIntoViewIfNeeded();
              const box = await plot.boundingBox();
              ok(box !== null, `${where}, ${id}: the plot has a box`);
              if (box) {
                const y = box.y + box.height / 2;
                await page.mouse.move(box.x + box.width * 0.2, y);
                await page.mouse.down();
                await page.mouse.move(box.x + box.width * 0.5, y, { steps: 4 });
                await page.mouse.move(box.x + box.width * 0.8, y, { steps: 4 });
                await page.mouse.up();
                await wait(page);
                await check(id, 'a drag across the plot');
                await plot.dblclick({ force: true });
                await wait(page);
                await check(id, 'a double click');
                await page.mouse.move(box.x + box.width / 2, y);
                await page.mouse.wheel(0, -300);
                await wait(page, 200);
                await check(id, 'a wheel event');
                await page.mouse.move(2, 2);
                await wait(page);
              }
            }
            const done = await chartState(page);
            for (const p of afterActionProblems(rest, base0, done)) ok(false, `${where}, after every action on the four charts: ${p}`);
          }
        } finally {
          await ctx.close();
        }
      }
    }
  }
  return { pages, actions, steps, reach };
}

export async function demChecks({ browser, base, ok }) {
  const shares = [];
  const boxes = [];
  const gaps = [];
  const reach = [];
  const paths = [];
  const shapeCounts = [];
  const contrasts = [];
  const zeros = [];
  const rings = [];
  const ends = [];
  const limitCounts = [];
  let combos = 0;
  for (const size of SIZES) {
    for (const theme of ['dark', 'light']) {
      // the English limit sentences of this size and theme, read from the English page, against which the Spanish page is held
      let english = null;
      for (const lang of ['en', 'es']) {
        const ctx = await openContext(browser, { size, lang, theme });
        try {
          const page = await ctx.newPage();
          await page.goto(base + URL_PATH, { waitUntil: 'domcontentloaded' });
          await page.waitForSelector('[data-point-choice]', { timeout: 20000 });
          for (const point of POINTS) {
            const where = `${point} at ${size.width} by ${size.height}, ${theme}, ${lang}`;
            await page.click(`button[data-point="${point}"]`);
            await page.waitForSelector(`.cdem-dem[data-point="${point}"] [data-dem-stage]`, { timeout: 20000 });
            await page.waitForSelector('[data-comparison] .u-over', { timeout: 20000 });
            await page.waitForTimeout(900);
            const m = await measure(page);
            combos += 1;
            if (point === POINTS[0]) {
              // the history-matching section is the same at every point of the choice: measured once per size, theme and language, for both studies when both are in the build (DM-058)
              await checkHistory(page, where, ok);
              await checkSeeds(page, where, ok);
            }
            ok(m.verdict !== null, `${where}: the verdict table is on the page`);
            if (m.verdict) for (const p of verdictLayoutProblems(m.verdict)) ok(false, `${where}: ${p}`);
            ok(m.second !== null, `${where}: the calibration's group of the verdict table is on the page`);
            if (m.second) for (const p of verdictLayoutProblems(m.second)) ok(false, `${where}, calibration: ${p}`);
            ok(m.third !== null, `${where}: the third case's group of the verdict table is on the page`);
            if (m.third) for (const p of verdictLayoutProblems(m.third)) ok(false, `${where}, calibration fed at the measured throughput: ${p}`);
            for (const p of limitsLayoutProblems({ limits: m.limits, model: m.model })) ok(false, `${where}: ${p}`);
            if (lang === 'en') english = Object.fromEntries(m.limitItems.map((i) => [i.code, i.text]));
            for (const p of limitLanguageProblems({ lang, items: m.limitItems, english })) ok(false, `${where}: ${p}`);
            for (const p of observationRowProblems({ lang, row: m.observation ? m.observation.text : null, sieve: m.observation ? new Intl.NumberFormat(lang, { maximumSignificantDigits: 3 }).format(Number(m.observation.sieve)) : '', source: m.observation ? m.observation.source : '' })) ok(false, `${where}: ${p}`);
            for (const p of columnAlignmentProblems(m.rulesCols)) ok(false, `${where}, rule table: ${p}`);
            for (const p of columnWidthProblems(m.heldCells)) ok(false, `${where}, calibration table: ${p}`);
            ok(m.numbers.length > 0, `${where}: the numbers of the model card and the verdict tables are measured`);
            for (const p of numberBreakProblems(m.numbers)) ok(false, `${where}, numbers: ${p}`);
            limitCounts.push({ where, items: m.limits ? m.limits.items : 0 });
            // BL-036: the zero tick of the three plots, where the three cards share a row
            ok(m.charts.every((c) => c.zeroY !== null && c.card !== null), `${where}: the zero line of every comparison plot is measured`);
            const zeroed = m.charts.filter((c) => c.zeroY !== null && c.card !== null).map((c) => ({ id: c.q, zeroY: c.zeroY, card: c.card }));
            for (const p of zeroLineProblems(zeroed)) ok(false, `${where}: ${p}`);
            zeros.push({ where, zeros: zeroed.map((z) => [z.id, Math.round(z.zeroY * 10) / 10, Math.round(z.card.top)]) });
            ok(m.charts.length === 3, `${where}: three comparison charts`);
            for (const p of hiddenFocusProblems(m.hidden)) ok(false, `${where}: ${p}`);
            for (const p of overflowProblems(m.overflow)) ok(false, `${where}: ${p}`);
            ok(m.keyClear.length === 4, `${where}: the keys of the four charts are measured against their charts`);
            for (const p of keyClearProblems(m.keyClear)) ok(false, `${where}: ${p}`);
            ok(m.distribution !== null, `${where}: the distribution chart and its overlay are on the page`);
            if (m.distribution) {
              const d = m.distribution;
              for (const p of shellChartProblems({ id: 'distribution', ...d.shell })) ok(false, `${where}: ${p}`);
              ok(d.reader !== null, `${where}, distribution: the measured sieves' column of the screen-reader table is on the page`);
              if (d.reader) {
                for (const p of shellDescriptionProblems({ id: 'distribution', lang, description: d.shell.description, label: d.reader.label, column: d.reader.column })) ok(false, `${where}: ${p}`);
                for (const p of markCountProblems({ id: 'distribution', sides: [{ side: 'measured', drawn: d.marks.filter((q) => q.side === 'measured').length, withValue: d.reader.withValue.measured ?? 0 }] })) ok(false, `${where}: ${p}`);
              }
              for (const p of keyGlyphProblems(d.key)) ok(false, `${where}, distribution: ${p}`);
              for (const p of overlayInsideProblems(d.items, d.plot)) ok(false, `${where}, distribution: ${p}`);
              ok(d.labels.length === 2, `${where}, distribution: the labels of the two setting marks are drawn (${d.labels.length})`);
              for (const p of settingLabelProblems({ labels: d.labels, curves: d.curves, marks: d.marks.map((q) => ({ id: `${q.id} mm`, box: q.box })) })) ok(false, `${where}, distribution: ${p}`);
            }
            ok(m.roots.length >= 6, `${where}: the charts of the view are on the page (${m.roots.length})`);
            for (const p of chartOverlapProblems(m.roots)) ok(false, `${where}: ${p}`);
            boxes.push({ point, size: `${size.width}x${size.height}`, lang, roots: m.roots.filter((r) => r.id.startsWith('series')).map((r) => [Math.round(r.box.top), Math.round(r.box.bottom)]) });
            for (const c of m.charts) {
              ok(c.plot !== null, `${where}: the ${c.q} chart has its plot`);
              for (const p of shellChartProblems({ id: c.q, ...c.shell })) ok(false, `${where}: ${p}`);
              ok(c.measurementReader !== null, `${where}, ${c.q}: the measurement's column of the screen-reader table is on the page`);
              if (c.measurementReader) for (const p of shellDescriptionProblems({ id: c.q, lang, description: c.shell.description, label: c.measurementReader.label, column: c.measurementReader.column })) ok(false, `${where}: ${p}`);
              for (const p of markShapeProblems(c.marks, c.key)) ok(false, `${where}, ${c.q}: ${p}`);
              for (const p of markCountProblems({ id: c.q, sides: c.sideCounts })) ok(false, `${where}: ${p}`);
              if (c.plot) for (const p of overlayInsideProblems(c.overlayItems, c.plot)) ok(false, `${where}, ${c.q}: ${p}`);
              ok(c.reader !== null, `${where}, ${c.q}: the view's own screen-reader table is on the page`);
              if (c.reader) {
                const expected = c.labels.slice().sort((a, b) => a.left - b.left).map((l) => l.text);
                for (const p of readerTableProblems({ id: c.q, lang, expected, ...c.reader })) ok(false, `${where}: ${p}`);
              }
              for (const p of keyGlyphProblems(c.key)) ok(false, `${where}, ${c.q}: ${p}`);
              ok(c.stoppedRings.every((id) => c.crosses.includes(id)), `${where}, ${c.q}: a stopped calibration mark (${c.stoppedRings.join(', ')}) is a ring with a cross (crosses at ${c.crosses.join(', ') || 'none'})`);
              ok(c.nullMarks === 0, `${where}, ${c.q}: a side with no value has no mark (${c.nullMarks} found)`);
              if (c.plot) for (const p of calibrationMarkProblems(c.rings, c.plot)) ok(false, `${where}, ${c.q}: ${p}`);
              rings.push({ where, q: c.q, marks: c.rings.length });
              ok(c.slot !== null && c.slot.scrollHeight <= c.slot.clientHeight + 1, `${where}, ${c.q}: the note's slot holds its text (${c.slot ? `${c.slot.scrollHeight} px of text in ${c.slot.clientHeight} px` : 'no slot'})`);
              const missing = c.q !== 'p80';
              ok(!missing || c.note !== null || c.q === 'throughput' || c.q === 'net_power', `${where}, ${c.q}: the note of the missing sides is on the chart`);
              if (c.note) {
                ok(c.title !== null, `${where}, ${c.q}: the axis title stays "Feed class"`);
                for (const p of axisNoteProblems(c.note, c.labels.map((l) => ({ text: l.text, box: l })), 110 + c.keyHeight + c.cursorSlotHeight, c.title))  ok(false, `${where}, ${c.q}: ${p}`);
                gaps.push(Math.round(c.note.top - (c.title ? c.title.box.bottom : Math.max(...c.labels.map((l) => l.bottom)))));
              }
              ok(c.labels.length >= 3, `${where}, ${c.q}: the three feed classes are labelled on the axis (${c.labels.length} labels read)`);
              for (const p of labelOverlapProblems(c.labels)) ok(false, `${where}, ${c.q}: ${p}`);
            }
            if (size.width === 1280) {
              ok(m.stage !== null && m.drawing !== null, `${where}: the replay stage is on the page`);
              if (m.stage && m.drawing) {
                for (const p of stageGeometryProblems({ card: m.stage, drawing: m.drawing, section: m.section, zone: m.zone }, m.viewport)) ok(false, `${where}: ${p}`);
                shares.push({ point, theme, lang, card: stageShare(m.stage, m.viewport), drawing: stageShare(m.drawing, m.viewport), section: m.section.height, zone: m.zone.height });
              }
            }
            for (const p of classContrastProblems(m.classes, m.surface)) ok(false, `${where}: ${p}`);
            {
              ok(m.leaders.length === 3 && m.leaders.every((l) => l.box), `${where}: three callout leaders with their subjects`);
              for (const p of leaderProblems(m.leaders.filter((l) => l.box))) ok(false, `${where}: ${p}`);
              for (const p of leaderPathProblems(m.leaders.map((l) => ({ id: l.id, points: l.points })), m.cards, m.stageLabels)) ok(false, `${where}: ${p}`);
              ok(m.shapes !== null, `${where}: the stage exposes its drawn shapes`);
              if (m.shapes) for (const p of labelShapeProblems(m.stageLabels, m.shapes.circles, m.shapes.plates)) ok(false, `${where}: ${p}`);
              shapeCounts.push({ where, spheres: m.shapes ? m.shapes.circles.length : 0, labels: m.stageLabels.length, covered: m.shapes ? labelShapeProblems(m.stageLabels, m.shapes.circles, m.shapes.plates).length : -1 });
              for (const l of m.leaders) ok(l.painted === true, `${where}: the leader of "${l.id}" ends on something drawn`);
              // BL-037: the P80 leader ends on a drawn sphere whenever the frame shows product below the discharge level (checked along the replay below)
              paths.push({ where, leaders: m.leaders.map((l) => ({ id: l.id, points: l.points.map((q) => [Math.round(q.x), Math.round(q.y)]), painted: l.painted })) });
              reach.push(m.leaders.map((l) => ({ id: l.id, inside: l.box ? l.end.x >= l.box.left - 4 && l.end.x <= l.box.right + 4 && l.end.y >= l.box.top - 4 && l.end.y <= l.box.bottom + 4 : false, ends: [Math.round(l.end.x), Math.round(l.end.y)] })));
            }
            // BL-037 along the replay: the cursor at six places of its range, the leader's end against the spheres of each frame
            for (const f of await leaderFrames(page, [0.15, 0.3, 0.45, 0.6, 0.8, 1])) {
              if (!f) {
                ok(false, `${where}: the P80 leader and the stage's shapes could not be read`);
                continue;
              }
              for (const p of leaderProductProblems(f)) ok(false, `${where}: ${p}`);
              ends.push({ where, end: [Math.round(f.end.x), Math.round(f.end.y)], product: f.circles.filter(([x, y]) => y > f.level && x >= f.area.left && x <= f.area.right && y >= f.area.top && y <= f.area.bottom).length });
            }
            if (theme === 'dark' || theme === 'light') contrasts.push({ theme, ratios: m.classes.map((c) => c) });
            if (lang === 'es') for (const p of decimalProblems(m.texts)) ok(false, `${where}: ${p}`);
          }
        } finally {
          await ctx.close();
        }
      }
    }
  }
  const times = await stagedTimes(browser, base, ok);
  const interaction = await interactionChecks({ browser, base, ok });
  return { combos, shares, boxes, gaps, reach, paths, shapeCounts, contrasts, times, zeros, rings, ends, limitCounts, interaction };
}

if (import.meta.url === `file:///${process.argv[1]?.replace(/\\/g, '/').replace(/^\//, '')}`) {
  const base = (process.argv[2] ?? '').replace(/\/+$/, '');
  if (!base) throw new Error('usage: node src/views/dem.browser.mjs <origin>');
  const { chromium } = await import('playwright');
  // the full Chromium build in its new headless mode, not the headless shell: on the default device on 2026-12-06 the headless shell
  // stopped sending the first request of a new browser context after its third to fifth context (a 30 s navigation timeout on a
  // loopback server that answered curl), while the full build loaded 20 of 20 contexts
  const browser = await chromium.launch({ headless: true, channel: 'chromium', args: ['--no-proxy-server'] });
  let checks = 0;
  const failures = [];
  const ok = (cond, msg) => {
    checks += 1;
    if (!cond) failures.push(msg);
  };
  try {
    const out = await demChecks({ browser, base, ok });
    for (const f of failures) console.log(`FAIL ${f}`);
    if (process.env.DEM_BOXES === '1') console.log(JSON.stringify({ zeros: out.zeros, rings: out.rings, ends: out.ends, limitCounts: out.limitCounts, boxes: out.boxes, gaps: out.gaps, reach: out.reach.slice(0, 4), paths: out.paths, shapeCounts: out.shapeCounts, contrasts: out.contrasts.slice(0, 2), times: out.times }));
    const range = (key) => `${Math.min(...out.shares.map((x) => x[key])).toFixed(key === 'card' || key === 'drawing' ? 3 : 0)} to ${Math.max(...out.shares.map((x) => x[key])).toFixed(key === 'card' || key === 'drawing' ? 3 : 0)}`;
    const sameRow = out.zeros.filter((z) => Math.max(...z.zeros.map((a) => a[2])) - Math.min(...z.zeros.map((a) => a[2])) <= 1);
    const zeroSpread = Math.max(0, ...sameRow.map((z) => Math.max(...z.zeros.map((a) => a[1])) - Math.min(...z.zeros.map((a) => a[1]))));
    const onProduct = out.ends.filter((e) => e.product > 0).length;
    console.log(`dem.browser: ${checks} checks over ${out.combos} measured pages, ${failures.length} failed; the zero lines of the three plots differ by at most ${zeroSpread.toFixed(1)} px, ${out.rings.reduce((a, r) => a + r.marks, 0)} calibration marks inside their plots, the P80 leader checked on ${onProduct} frames with product, ${Math.min(...out.limitCounts.map((l) => l.items))} limits listed, ${out.interaction.actions} actions and ${out.interaction.steps} arrow steps on the charts of ${out.interaction.pages} pages; at 1280 by 800 the stage card is ${range('card')}, the drawing region ${range('drawing')} of the viewport, the section ${range('section')} px and the magnified zone ${range('zone')} px high`);
    if (failures.length) process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

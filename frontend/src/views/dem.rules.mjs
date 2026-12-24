// The rules that decide the layout of the particle-simulation view (DM-017; B1 to B3, M1 and M2 of the independent visual review), as pure
// functions over measured boxes and strings. src/views/dem.browser.mjs measures a built page and hands the numbers to them; vitest hands them
// planted numbers, so the rules themselves are tested: each returns the problems it finds (an empty list is a pass), each problem a sentence
// that names what was measured.

/** @typedef {{ left: number, right: number, top: number, bottom: number }} Box */

const TOL = 1;

/**
 * B1: every column of the verdict table stands inside its card and the summary sentence is whole.
 * On a desktop each header cell lies between the card's left and right edges (a column scrolled off to the side is a problem) and the table
 * does not scroll sideways; on a phone the table is restacked, so no wrapper scrolls sideways and no cell lies outside the card.
 * @param {{ card: Box, columns: { name: string, left: number, right: number }[], wrapper: { scrollWidth: number, clientWidth: number }, summary: Box & { scrollWidth: number, clientWidth: number, text: string }, stacked: boolean }} m
 * @returns {string[]}
 */
export function verdictLayoutProblems(m) {
  const out = [];
  for (const c of m.columns) {
    if (c.left < m.card.left - TOL || c.right > m.card.right + TOL) out.push(`the column "${c.name}" lies outside its card (${Math.round(c.left)} to ${Math.round(c.right)} px, the card ${Math.round(m.card.left)} to ${Math.round(m.card.right)} px)`);
  }
  if (m.wrapper.scrollWidth > m.wrapper.clientWidth + TOL) out.push(`the table scrolls sideways (${m.wrapper.scrollWidth} px of content in ${m.wrapper.clientWidth} px)${m.stacked ? ', and on a phone it must be restacked' : ''}`);
  const s = m.summary;
  if (s.left < m.card.left - TOL || s.right > m.card.right + TOL) out.push(`the summary sentence lies outside its card (${Math.round(s.left)} to ${Math.round(s.right)} px)`);
  if (s.scrollWidth > s.clientWidth + TOL) out.push(`the summary sentence is cut (${s.scrollWidth} px of text in ${s.clientWidth} px)`);
  if (!s.text || !/\d/.test(s.text)) out.push('the summary sentence holds no count');
  return out;
}

/**
 * H1 (DM-048): the history-matching section holds inside its cards. Every column of the held-out table lies between its card's left and right
 * edges and the table does not scroll sideways (on a phone it is restacked, so no wrapper scrolls and no cell lies outside the card); each of
 * the two charts, the region share and the ratio plane, lies inside its own card. DM-058: the table's columns include the size-exponent column of the
 * size-law study, and the control that chooses the study (present when both studies are in the build, else null) lies inside the section's width.
 * @param {{ card: Box, columns: { name: string, left: number, right: number }[], wrapper: { scrollWidth: number, clientWidth: number }, charts: { id: string, card: Box, box: Box }[], stacked: boolean, control?: { box: Box, section: Box } | null }} m
 * @returns {string[]}
 */
export function historyMatchLayoutProblems(m) {
  const out = [];
  if (m.columns.length === 0) out.push('the held-out table has no column to measure');
  for (const c of m.columns) {
    if (c.left < m.card.left - TOL || c.right > m.card.right + TOL) out.push(`the column "${c.name}" of the held-out table lies outside its card (${Math.round(c.left)} to ${Math.round(c.right)} px, the card ${Math.round(m.card.left)} to ${Math.round(m.card.right)} px)`);
  }
  if (m.wrapper.scrollWidth > m.wrapper.clientWidth + TOL) out.push(`the held-out table scrolls sideways (${m.wrapper.scrollWidth} px of content in ${m.wrapper.clientWidth} px)${m.stacked ? ', and on a phone it must be restacked' : ''}`);
  if (m.charts.length === 0) out.push('no chart of the history-matching section was measured');
  for (const c of m.charts) {
    if (c.box.left < c.card.left - TOL || c.box.right > c.card.right + TOL) out.push(`the chart "${c.id}" lies outside its card (${Math.round(c.box.left)} to ${Math.round(c.box.right)} px, the card ${Math.round(c.card.left)} to ${Math.round(c.card.right)} px)`);
  }
  if (m.control) {
    const c = m.control;
    if (c.box.left < c.section.left - TOL || c.box.right > c.section.right + TOL) out.push(`the study control lies outside the section (${Math.round(c.box.left)} to ${Math.round(c.box.right)} px, the section ${Math.round(c.section.left)} to ${Math.round(c.section.right)} px)`);
  }
  return out;
}

/**
 * DM-067: the card of the replicates over seeds holds inside itself: each of its charts and every column of each of its tables lies between the
 * card's left and right edges, and no table scrolls sideways.
 * @param {{ card: Box, charts: { id: string, box: Box }[], tables: { id: string, columns: { name: string, left: number, right: number }[], wrapper: { scrollWidth: number, clientWidth: number } }[] }} m
 * @returns {string[]}
 */
export function seedsLayoutProblems(m) {
  const out = [];
  const outside = (b) => b.left < m.card.left - TOL || b.right > m.card.right + TOL;
  if (m.charts.length === 0) out.push('no chart of the replicates was measured');
  for (const c of m.charts) if (outside(c.box)) out.push(`the chart "${c.id}" of the replicates lies outside its card (${Math.round(c.box.left)} to ${Math.round(c.box.right)} px)`);
  if (m.tables.length === 0) out.push('no table of the replicates was measured');
  for (const t of m.tables) {
    for (const c of t.columns) if (outside(c)) out.push(`the column "${c.name}" of the table "${t.id}" lies outside its card (${Math.round(c.left)} to ${Math.round(c.right)} px)`);
    if (t.wrapper.scrollWidth > t.wrapper.clientWidth + TOL) out.push(`the table "${t.id}" scrolls sideways (${t.wrapper.scrollWidth} px of content in ${t.wrapper.clientWidth} px)`);
  }
  return out;
}

/**
 * DM-067: pressing the other held-out feed changes both charts: each is on the pressed feed and draws other marks than before.
 * @param {{ id: string, feed: string, marks: string }[]} before
 * @param {{ id: string, feed: string, marks: string }[]} after
 * @param {string} pressed
 * @returns {string[]}
 */
export function seedsChangeProblems(before, after, pressed) {
  const out = [];
  for (const b of before) {
    const a = after.find((c) => c.id === b.id);
    if (!a || a.feed !== pressed || a.marks === b.marks) out.push(`the chart "${b.id}" did not change to the feed ${pressed}`);
  }
  return out;
}

/**
 * B3: no two labels of one axis overlap (the boxes of the tick labels, in one coordinate system).
 * @param {{ text: string, left: number, right: number, top: number, bottom: number }[]} labels
 * @returns {string[]}
 */
export function labelOverlapProblems(labels) {
  const out = [];
  for (let i = 0; i < labels.length; i++) {
    for (let j = i + 1; j < labels.length; j++) {
      const a = labels[i];
      const b = labels[j];
      if (a.left < b.right - TOL && b.left < a.right - TOL && a.top < b.bottom - TOL && b.top < a.bottom - TOL) out.push(`the labels "${a.text}" and "${b.text}" overlap`);
    }
  }
  return out;
}

/**
 * B2: a mark of a side without a value lies outside the plotting range: no part of it may intersect the plot's box.
 * @param {{ id: string, box: Box }[]} marks the marks drawn for sides that state no value
 * @param {Box} plot the plot area of the chart the marks belong to
 * @returns {string[]}
 */
export function nullMarkProblems(marks, plot) {
  const out = [];
  for (const m of marks) {
    const inside = m.box.left < plot.right - TOL && m.box.right > plot.left + TOL && m.box.top < plot.bottom - TOL && m.box.bottom > plot.top + TOL;
    if (inside) out.push(`the mark of "${m.id}", a side with no value, lies inside the plotting range (${Math.round(m.box.top)} to ${Math.round(m.box.bottom)} px against the plot ${Math.round(plot.top)} to ${Math.round(plot.bottom)} px)`);
  }
  return out;
}

/**
 * M1: the replay stage's own box is at least `min` of the App route's viewport.
 * @param {{ width: number, height: number }} stage
 * @param {{ width: number, height: number }} viewport
 * @param {number} [min]
 * @returns {string[]}
 */
export function stageShareProblems(stage, viewport, min = 0.6) {
  const share = (stage.width * stage.height) / (viewport.width * viewport.height);
  return share + 1e-9 >= min ? [] : [`the replay stage is ${(share * 100).toFixed(1)} percent of the viewport (${Math.round(stage.width)} by ${Math.round(stage.height)} px of ${viewport.width} by ${viewport.height}), at least ${Math.round(min * 100)} percent is required`];
}

/** The share of the viewport the stage takes, for the report. */
export const stageShare = (stage, viewport) => (stage.width * stage.height) / (viewport.width * viewport.height);

/**
 * F5: no two chart roots of the view overlap: every pair of boxes (the `.uplot` roots, each with its plot, tick labels, axis title, key and hint) is disjoint.
 * @param {{ id: string, box: Box }[]} roots
 * @returns {string[]}
 */
export function chartOverlapProblems(roots) {
  const out = [];
  for (let i = 0; i < roots.length; i++) {
    for (let j = i + 1; j < roots.length; j++) {
      const a = roots[i].box;
      const b = roots[j].box;
      if (a.left < b.right - TOL && b.left < a.right - TOL && a.top < b.bottom - TOL && b.top < a.bottom - TOL) out.push(`the chart ${roots[i].id} (${Math.round(a.top)} to ${Math.round(a.bottom)} px) and the chart ${roots[j].id} (${Math.round(b.top)} to ${Math.round(b.bottom)} px) overlap`);
    }
  }
  return out;
}

/**
 * M2: on the Spanish page no number is written with a decimal point outside the blocks marked as the document's or the package's own English
 * words. A version or a section number with two dots, a DOI and a thousands group (2.167) are not decimals (the shell's gate reads them the same way).
 * @param {{ text: string, quoted: boolean }[]} texts the text nodes of the view with whether each is inside a block marked lang="en"
 * @returns {string[]}
 */
export function decimalProblems(texts) {
  const out = [];
  for (const t of texts) {
    if (t.quoted) continue;
    for (const m of t.text.matchAll(/(?<![\w.,/:@#])(\d+)\.(\d+)(?![\w@]|\.\d|\/[A-Za-z])/g)) {
      // a thousands group of the Spanish locale (1 to 3 digits, not starting with 0, then groups of exactly 3) is not a decimal
      const token = t.text.slice(m.index).match(/^\d+(?:\.\d+)+/)?.[0] ?? m[0];
      const after = t.text.slice(m.index + token.length);
      // 1.234 kW is a decimal (the values of this view in kW, mm, kg, s and % never reach a thousand); 2.167 kg/h is a thousands group
      const smallUnit = /^\s*(?:kW|mm|kg(?!\/)|s|%)(?![A-Za-z])/.test(after);
      if (/^[1-9]\d{0,2}(\.\d{3})+$/.test(token) && !smallUnit) continue;
      out.push(`"${t.text.trim().slice(0, 60)}" writes ${m[0]} with a decimal point`);
    }
  }
  return out;
}

/**
 * F2: the "no value" texts of a comparison chart's strip overlap no tick label, no axis title and no other "no value" text, and lie outside the
 * plotting range.
 * @param {{ id: string, box: Box }[]} strip the "no value" texts
 * @param {{ text: string, box: Box }[]} others the tick labels and the axis title of the chart
 * @param {Box} plot
 * @returns {string[]}
 */
export function noValueStripProblems(strip, others, plot) {
  const out = [];
  const hit = (a, b) => a.left < b.right - TOL && b.left < a.right - TOL && a.top < b.bottom - TOL && b.top < a.bottom - TOL;
  for (let i = 0; i < strip.length; i++) {
    for (let j = i + 1; j < strip.length; j++) if (hit(strip[i].box, strip[j].box)) out.push(`the "no value" texts of ${strip[i].id} and ${strip[j].id} overlap`);
    for (const o of others) if (hit(strip[i].box, o.box)) out.push(`the "no value" text of ${strip[i].id} overlaps "${o.text}"`);
  }
  out.push(...nullMarkProblems(strip, plot));
  return out;
}

/**
 * F4: the first screen shows the drawing. At 1280 by 800 the drawing region is at least `minDrawing` of the viewport's area, the magnified
 * zone and the section are each at least `minHeight` px high, and the stage card is at least `minCard` of the viewport.
 * @param {{ card: { width: number, height: number }, drawing: { width: number, height: number }, section: { height: number }, zone: { height: number } }} m
 * @param {{ width: number, height: number }} viewport
 * @param {{ minDrawing?: number, minHeight?: number, minCard?: number }} [limits]
 * @returns {string[]}
 */
export function stageGeometryProblems(m, viewport, limits = {}) {
  const { minDrawing = 0.4, minHeight = 380, minCard = 0.6 } = limits;
  const out = [];
  const share = stageShare(m.drawing, viewport);
  if (share + 1e-9 < minDrawing) out.push(`the drawing region is ${(share * 100).toFixed(1)} percent of the viewport (${Math.round(m.drawing.width)} by ${Math.round(m.drawing.height)} px), at least ${Math.round(minDrawing * 100)} percent is required`);
  if (m.zone.height < minHeight) out.push(`the magnified zone is ${Math.round(m.zone.height)} px high, at least ${minHeight} px is required`);
  if (m.section.height < minHeight) out.push(`the section is ${Math.round(m.section.height)} px high, at least ${minHeight} px is required`);
  for (const p of stageShareProblems(m.card, viewport, minCard)) out.push(p.replace('the replay stage', 'the stage card'));
  return out;
}

/**
 * R1: the end of every callout's leader lies inside its subject's drawn box (or within `tol` px of it), and no two leader ends are closer than
 * `minGap` px.
 * @param {{ id: string, end: { x: number, y: number }, box: Box }[]} leaders
 * @param {number} [tol]
 * @param {number} [minGap]
 * @returns {string[]}
 */
export function leaderProblems(leaders, tol = 4, minGap = 20) {
  const out = [];
  for (const l of leaders) {
    const inside = l.end.x >= l.box.left - tol && l.end.x <= l.box.right + tol && l.end.y >= l.box.top - tol && l.end.y <= l.box.bottom + tol;
    if (!inside) out.push(`the leader of "${l.id}" ends at (${Math.round(l.end.x)}, ${Math.round(l.end.y)}), outside its subject (${Math.round(l.box.left)} to ${Math.round(l.box.right)} by ${Math.round(l.box.top)} to ${Math.round(l.box.bottom)})`);
  }
  for (let i = 0; i < leaders.length; i++) {
    for (let j = i + 1; j < leaders.length; j++) {
      const d = Math.hypot(leaders[i].end.x - leaders[j].end.x, leaders[i].end.y - leaders[j].end.y);
      if (d < minGap) out.push(`the leaders of "${leaders[i].id}" and "${leaders[j].id}" end ${d.toFixed(1)} px apart, at least ${minGap} px is required`);
    }
  }
  return out;
}

/** The WCAG relative luminance of a `#rrggbb` colour. */
export function luminance(hex) {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}

/** The WCAG contrast ratio of two `#rrggbb` colours. */
export function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

/**
 * R2: every class of the size scale is at `min` to 1 or more against the stage's background (WCAG 1.4.11), and the classes are ordered in
 * lightness (strictly, in one direction) in the theme.
 * @param {string[]} colours the six classes, finest first, as `#rrggbb`
 * @param {string} background the stage's background as `#rrggbb`
 * @param {number} [min]
 * @returns {string[]}
 */
export function classContrastProblems(colours, background, min = 3) {
  const out = [];
  colours.forEach((c, i) => {
    const k = contrast(c, background);
    if (k + 1e-9 < min) out.push(`the size class ${i} (${c}) has a contrast of ${k.toFixed(2)} to 1 against ${background}, at least ${min} to 1 is required`);
  });
  const l = colours.map(luminance);
  const up = l.every((v, i) => i === 0 || v > l[i - 1]);
  const down = l.every((v, i) => i === 0 || v < l[i - 1]);
  if (!up && !down) out.push('the size classes are not ordered in lightness');
  return out;
}

/**
 * R3 and T3: the note that says which sides state no value stands on a line of its own under the axis title: it overlaps no tick label and no
 * title, its top is not above the title's bottom and at most `maxGap` px under it. Without a title (a chart that has none), it stands at most
 * `maxGap` px under the lowest tick label.
 * @param {Box} note
 * @param {{ text: string, box: Box }[]} ticks
 * @param {number} [maxGap]
 * @param {{ text: string, box: Box } | null} [title] the axis title, which stays "Feed class" or "Clase de alimentación"
 * @returns {string[]}
 */
export function axisNoteProblems(note, ticks, maxGap = 40, title = null) {
  const out = [];
  const low = Math.max(...ticks.map((t) => t.box.bottom));
  for (const t of ticks) if (note.left < t.box.right - TOL && t.box.left < note.right - TOL && note.top < t.box.bottom - TOL && t.box.top < note.bottom - TOL) out.push(`the note of the missing sides overlaps the tick label "${t.text}"`);
  if (note.top < low - TOL) out.push('the note of the missing sides stands above the lowest tick label');
  if (title) {
    const t = title.box;
    if (note.left < t.right - TOL && t.left < note.right - TOL && note.top < t.bottom - TOL && t.top < note.bottom - TOL) out.push(`the note of the missing sides overlaps the axis title "${title.text}"`);
    if (note.top < t.bottom - TOL) out.push(`the note of the missing sides is not under the axis title "${title.text}"`);
    if (note.top - t.bottom > maxGap) out.push(`the note of the missing sides stands ${Math.round(note.top - t.bottom)} px under the axis title, at most ${maxGap} px is required`);
  } else if (note.top - low > maxGap) {
    out.push(`the note of the missing sides stands ${Math.round(note.top - low)} px under the tick labels, at most ${maxGap} px is required`);
  }
  return out;
}

/**
 * R5: a change of operating point has three steps at their own times: the stage, then the per-stroke series, then the rest, each at least
 * `minGap` ms after the one before.
 * @param {number[]} times the times, in ms from the click, at which the stage, the series and the rest were shown
 * @param {number} [minGap]
 * @returns {string[]}
 */
export function stageTimesProblems(times, minGap = 200) {
  const out = [];
  if (times.length !== 3) return [`${times.length} steps were seen, three are required`];
  for (let i = 1; i < 3; i++) if (times[i] - times[i - 1] < minGap) out.push(`step ${i + 1} came ${Math.round(times[i] - times[i - 1])} ms after step ${i}, at least ${minGap} ms is required`);
  return out;
}

/**
 * @typedef {{ x: number, y: number }} Pt
 * @typedef {{ id: string, points: Pt[] }} LeaderPath
 */

/**
 * Whether the segment from a to b passes through the interior of the box, shrunk by `inset` px on every side (Liang-Barsky clipping).
 * @param {Pt} a
 * @param {Pt} b
 * @param {Box} box
 * @param {number} [inset]
 * @returns {boolean}
 */
export function segmentHitsBox(a, b, box, inset = 0.5) {
  const l = box.left + inset;
  const r = box.right - inset;
  const t = box.top + inset;
  const bt = box.bottom - inset;
  if (r <= l || bt <= t) return false;
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  let t0 = 0;
  let t1 = 1;
  for (const [p, q] of [[-dx, a.x - l], [dx, r - a.x], [-dy, a.y - t], [dy, bt - a.y]]) {
    if (p === 0) {
      if (q < 0) return false;
    } else {
      const k = q / p;
      if (p < 0) t0 = Math.max(t0, k);
      else t1 = Math.min(t1, k);
      if (t0 > t1) return false;
    }
  }
  return t1 - t0 > 1e-9;
}

/**
 * The runs two paths share along one line: parallel horizontal or vertical segments closer than `near` px that overlap over more than 1 px.
 * @param {LeaderPath} p
 * @param {LeaderPath} q
 * @param {number} [near]
 * @returns {number}
 */
function sharedRuns(p, q, near = 2.5) {
  let n = 0;
  for (let i = 1; i < p.points.length; i++) {
    for (let j = 1; j < q.points.length; j++) {
      const [a, b] = [p.points[i - 1], p.points[i]];
      const [c, d] = [q.points[j - 1], q.points[j]];
      const horizontal = Math.abs(a.y - b.y) < 0.01 && Math.abs(c.y - d.y) < 0.01 && Math.abs(a.y - c.y) < near;
      const vertical = Math.abs(a.x - b.x) < 0.01 && Math.abs(c.x - d.x) < 0.01 && Math.abs(a.x - c.x) < near;
      if (horizontal && Math.min(Math.max(a.x, b.x), Math.max(c.x, d.x)) - Math.max(Math.min(a.x, b.x), Math.min(c.x, d.x)) > 1) n++;
      if (vertical && Math.min(Math.max(a.y, b.y), Math.max(c.y, d.y)) - Math.max(Math.min(a.y, b.y), Math.min(c.y, d.y)) > 1) n++;
    }
  }
  return n;
}

/**
 * Whether two segments cross at a point inside both (a touch at an end is not a crossing).
 * @param {Pt} a
 * @param {Pt} b
 * @param {Pt} c
 * @param {Pt} d
 * @returns {boolean}
 */
function segmentsCross(a, b, c, d) {
  const o = (p, q, r) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
  const d1 = o(a, b, c);
  const d2 = o(a, b, d);
  const d3 = o(c, d, a);
  const d4 = o(c, d, b);
  return d1 * d2 < -1e-9 && d3 * d4 < -1e-9;
}

/**
 * The number of conflicts among the leaders and, when given, the cards and labels: a leader crossing another leader, two leaders sharing a
 * line, a leader passing through a card other than its own (its own only along its first run, which starts in it) or through a label box.
 * @param {LeaderPath[]} paths
 * @param {{ id: string, box: Box }[]} [cards]
 * @param {{ text: string, box: Box }[]} [labels]
 * @returns {number}
 */
export function pathConflicts(paths, cards = [], labels = []) {
  let n = 0;
  for (let i = 0; i < paths.length; i++) {
    for (let j = i + 1; j < paths.length; j++) {
      n += sharedRuns(paths[i], paths[j]);
      for (let a = 1; a < paths[i].points.length; a++) for (let b = 1; b < paths[j].points.length; b++) if (segmentsCross(paths[i].points[a - 1], paths[i].points[a], paths[j].points[b - 1], paths[j].points[b])) n++;
    }
  }
  return n + leaderPathProblems(paths, cards, labels, true).length;
}

/**
 * T6: the leaders' paths, measured. No segment passes through a callout card other than its own (the own card only along the first run,
 * which starts at its middle), none passes through a label's box, no two leaders run along one line, and every end lies on its subject.
 * @param {LeaderPath[]} paths the polylines, from the card's middle to the end, in one coordinate system
 * @param {{ id: string, box: Box }[]} cards the callout cards
 * @param {{ text: string, box: Box }[]} labels the drawn labels
 * @param {boolean} [skipShared] leave out the shared-line check (the caller counts it itself)
 * @returns {string[]}
 */
export function leaderPathProblems(paths, cards, labels, skipShared = false) {
  const out = [];
  for (const p of paths) {
    for (let i = 1; i < p.points.length; i++) {
      const [a, b] = [p.points[i - 1], p.points[i]];
      for (const c of cards) {
        if (c.id === p.id && i === 1) continue;
        if (segmentHitsBox(a, b, c.box)) out.push(`the leader of "${p.id}" passes through the callout card "${c.id}" on its segment ${i}`);
      }
      for (const l of labels) if (segmentHitsBox(a, b, l.box, 0)) out.push(`the leader of "${p.id}" crosses the label "${l.text}" on its segment ${i}`);
    }
  }
  if (!skipShared) {
    for (let i = 0; i < paths.length; i++) for (let j = i + 1; j < paths.length; j++) if (sharedRuns(paths[i], paths[j]) > 0) out.push(`the leaders of "${paths[i].id}" and "${paths[j].id}" run along one line`);
  }
  return out;
}

/**
 * P2: no stage label covers its subject. The label boxes against the shapes the stage's own drawing data gives (the circle of every sphere of
 * the frame shown, `[x, y, r]`, and the two plate lines, `[x0, y0, x1, y1]`, thick by `plateWidth`), all in one coordinate system.
 * @param {{ text: string, box: Box }[]} labels
 * @param {number[][]} circles
 * @param {number[][]} plates
 * @param {number} [plateWidth] the drawn width of a plate line [px]
 * @returns {string[]}
 */
export function labelShapeProblems(labels, circles, plates, plateWidth = 5) {
  const out = [];
  for (const l of labels) {
    const hit = circles.filter(([x, y, r]) => {
      const nx = Math.max(l.box.left, Math.min(x, l.box.right));
      const ny = Math.max(l.box.top, Math.min(y, l.box.bottom));
      return (x - nx) ** 2 + (y - ny) ** 2 < r * r;
    }).length;
    if (hit > 0) out.push(`the label "${l.text}" covers ${hit} drawn sphere${hit === 1 ? '' : 's'}`);
    plates.forEach(([x0, y0, x1, y1], i) => {
      if (segmentHitsBox({ x: x0, y: y0 }, { x: x1, y: y1 }, l.box, -plateWidth / 2)) out.push(`the label "${l.text}" covers the ${i === 0 ? 'fixed' : 'swing'} plate line`);
    });
  }
  return out;
}

/**
 * BL-036: the three comparison plots stand on one zero line wherever their cards share a row. `zeroY` is the page y of the plot's zero tick (the
 * bottom of its plotting area, the axis starts at zero); two charts share a row when their cards' tops are within a pixel. A phone stacks the
 * cards, so nothing is compared there.
 * @param {{ id: string, zeroY: number, card: { left: number, top: number } }[]} charts
 * @param {number} [tol] the difference allowed [px]
 * @returns {string[]}
 */
export function zeroLineProblems(charts, tol = 1) {
  const out = [];
  for (let i = 0; i < charts.length; i++) {
    for (let j = i + 1; j < charts.length; j++) {
      const a = charts[i];
      const b = charts[j];
      if (Math.abs(a.card.top - b.card.top) > TOL) continue;
      const d = Math.abs(a.zeroY - b.zeroY);
      if (d > tol + 1e-9) out.push(`the zero lines of the "${a.id}" and "${b.id}" charts differ by ${d.toFixed(1)} px (${a.zeroY.toFixed(1)} and ${b.zeroY.toFixed(1)}) where their cards share a row`);
    }
  }
  return out;
}

/**
 * The marks of the calibration (the second case) lie inside the plotting range of their chart: each ring's box between the plot's edges.
 * @param {{ id: string, box: Box }[]} marks
 * @param {Box} plot
 * @returns {string[]}
 */
export function calibrationMarkProblems(marks, plot) {
  const out = [];
  for (const m of marks) {
    const inside = m.box.left >= plot.left - TOL && m.box.right <= plot.right + TOL && m.box.top >= plot.top - TOL && m.box.bottom <= plot.bottom + TOL;
    if (!inside) out.push(`the calibration mark of "${m.id}" lies outside the plotting range (${Math.round(m.box.left)} to ${Math.round(m.box.right)} by ${Math.round(m.box.top)} to ${Math.round(m.box.bottom)} px against the plot ${Math.round(plot.left)} to ${Math.round(plot.right)} by ${Math.round(plot.top)} to ${Math.round(plot.bottom)} px)`);
  }
  return out;
}

/**
 * BL-037: the end of the P80 leader lies inside a sphere the stage draws whenever the frame shows product below the discharge level inside
 * the drawn area, and never outside the drawing. `circles` are the spheres of the frame as `[x, y, r]` and `level` the discharge level, in page pixels
 * (a larger y is lower); a sphere counts as product when its centre is below the level and inside the area.
 * @param {{ end: { x: number, y: number }, circles: number[][], level: number, area: Box }} m
 * @returns {string[]}
 */
export function leaderProductProblems(m) {
  const out = [];
  const a = m.area;
  if (m.end.x < a.left - TOL || m.end.x > a.right + TOL || m.end.y < a.top - TOL || m.end.y > a.bottom + TOL) out.push(`the end of the P80 leader (${Math.round(m.end.x)}, ${Math.round(m.end.y)}) leaves the drawing`);
  const product = m.circles.filter(([x, y]) => y > m.level && x >= a.left && x <= a.right && y >= a.top && y <= a.bottom);
  if (product.length === 0) return out;
  const on = product.some(([x, y, r]) => Math.hypot(m.end.x - x, m.end.y - y) <= r + TOL);
  if (!on) out.push(`the P80 leader ends on empty ground (${Math.round(m.end.x)}, ${Math.round(m.end.y)}) while the frame shows ${product.length} sphere${product.length === 1 ? '' : 's'} of product below the discharge level`);
  return out;
}

/**
 * DM-020: the limits list and the model card are on the page, each inside its card, neither scrolling sideways, the list holding its items.
 * @param {{ limits: { box: Box, card: Box, items: number, scrollWidth: number, clientWidth: number } | null, model: { box: Box, card: Box, scrollWidth: number, clientWidth: number } | null }} m
 * @returns {string[]}
 */
export function limitsLayoutProblems(m) {
  const out = [];
  const check = (name, v) => {
    if (v.box.left < v.card.left - TOL || v.box.right > v.card.right + TOL) out.push(`the ${name} lies outside its card (${Math.round(v.box.left)} to ${Math.round(v.box.right)} px, the card ${Math.round(v.card.left)} to ${Math.round(v.card.right)} px)`);
    if (v.scrollWidth > v.clientWidth + TOL) out.push(`the ${name} scrolls sideways (${v.scrollWidth} px of content in ${v.clientWidth} px)`);
  };
  if (!m.limits) out.push('the limits list is not on the page');
  else {
    check('limits list', m.limits);
    if (m.limits.items < 1) out.push('the limits list holds no item');
  }
  if (!m.model) out.push('the model card is not on the page');
  else check('model card', m.model);
  return out;
}

/**
 * DM-020: on the Spanish page no limit sentence is the English one (the sentence of a code in `english`, read from the English page): no item
 * holds it, whole or inside its text.
 * @param {{ lang: string, items: { code: string, text: string }[], english: Record<string, string> | null }} m
 * @returns {string[]}
 */
export function limitLanguageProblems(m) {
  const out = [];
  if (m.items.length === 0) out.push('no limit sentence is on the page');
  if (m.lang !== 'es' || !m.english) return out;
  for (const it of m.items) {
    const en = m.english[it.code];
    if (en && it.text.includes(en)) out.push(`the limit "${it.code}" is written in English on the Spanish page`);
  }
  return out;
}

/**
 * B1 of the review of 2026-12-02: what a screen reader gets for a chart is one table with a row per feed class (per sieve size) and a column per
 * side drawn, and a summary whose lowest and highest are taken over every number the table holds. No row is a drawing offset (a bare number such as
 * 0.83), every row has as many cells as the header, and the summary names the table's own extremes.
 * @param {{ id: string, lang?: string, expected: string[], head: string[], rows: string[][], summary: string }} m `lang` the page language (default en), `expected` the feed classes (or sizes) the chart draws, in order
 * @returns {string[]}
 */
export function readerTableProblems(m) {
  const out = [];
  const first = m.rows.map((r) => r[0]);
  if (first.length !== m.expected.length || first.some((c, i) => c !== m.expected[i])) out.push(`the screen-reader table of "${m.id}" has the rows [${first.join(' | ')}], the chart draws [${m.expected.join(' | ')}]`);
  for (const c of first) if (/^\d+\.\d+$/.test(c.trim())) out.push(`the screen-reader table of "${m.id}" has a row "${c}", a drawing offset and not a feed class`);
  m.rows.forEach((r, i) => {
    if (r.length !== m.head.length) out.push(`the row ${i + 1} of the screen-reader table of "${m.id}" has ${r.length} cells for ${m.head.length} columns`);
  });
  const numbers = m.rows.flatMap((r) => r.slice(1).map((c) => c.match(/^-?\d[\d.,]*/)?.[0]).filter((v) => v !== undefined));
  // the page's number format: English groups thousands with a comma and has a decimal point, Spanish the other way round
  const value = (t) => Number(m.lang === 'es' ? t.replace(/\./g, '').replace(',', '.') : t.replace(/,/g, ''));
  if (numbers.length === 0) out.push(`the screen-reader table of "${m.id}" holds no value`);
  else {
    const hi = numbers.reduce((a, b) => (value(b) > value(a) ? b : a));
    const lo = numbers.reduce((a, b) => (value(b) < value(a) ? b : a));
    if (!m.summary.includes(hi)) out.push(`the summary of "${m.id}" does not name the highest value of its table (${hi})`);
    if (!m.summary.includes(lo)) out.push(`the summary of "${m.id}" does not name the lowest value of its table (${lo})`);
  }
  return out;
}

/**
 * M1, M2 and N1 of the reviews of 2026-12-02: the entries of a key. No two entries have the same shape and the same pattern, whatever the document (a
 * side's plain mark has no shape of its own to share); an entry for a run that stopped (its id ends in `-stopped`) differs in colour token from every
 * other entry but the complete run of its own side.
 * @param {{ id: string, shape: string, color: string, dash?: number[] | string | null }[]} entries `dash` the pattern of a line, as numbers or as the page writes it ("9 4")
 * @returns {string[]}
 */
export function keyGlyphProblems(entries) {
  const out = [];
  const pattern = (e) => (Array.isArray(e.dash) ? e.dash.join(' ') : (e.dash ?? ''));
  for (let i = 0; i < entries.length; i++) {
    for (let j = i + 1; j < entries.length; j++) {
      const a = entries[i];
      const b = entries[j];
      if (a.shape === b.shape && pattern(a) === pattern(b)) out.push(`the key entries "${a.id}" and "${b.id}" have the same shape (${a.shape}) and pattern${pattern(a) ? ` (${pattern(a)})` : ''}: they differ by colour alone`);
    }
  }
  for (const e of entries.filter((x) => x.id.endsWith('-stopped'))) {
    const own = e.id.replace(/-stopped$/, '');
    for (const o of entries) {
      if (o === e) continue;
      if (o.color === e.color && o.id !== own) out.push(`the stopped mark "${e.id}" has the colour token ${e.color} of "${o.id}"`);
    }
  }
  return out;
}

/**
 * M3 of the review of 2026-12-02: the model card's calibration column says what the calibration read from the jaw, with the observation's sieve and
 * the document's source text as written, in both languages.
 * @param {{ lang: string, row: string | null, sieve: string, source: string }} m `row` the text of the row, `sieve` the sieve as the page writes it, `source` the document's source text
 * @returns {string[]}
 */
export function observationRowProblems(m) {
  const out = [];
  if (!m.row) return [`the model card has no row for what the calibration read (${m.lang})`];
  if (!m.row.includes(m.sieve)) out.push(`the observation row does not name the sieve ${m.sieve} mm (${m.lang})`);
  if (!m.row.includes(m.source)) out.push(`the observation row does not quote the document's source (${m.lang})`);
  return out;
}

/**
 * m5 of the review of 2026-12-02: in a table of numbers, each column's values stand under their own header: the centre of every cell lies within the
 * header cell's box (a value right-aligned across a wide column stood next to the next column's header).
 * @param {{ id: string, header: Box, cells: Box[] }[]} columns
 * @param {number} [slack] the distance a cell's centre may lie outside its header's box [px]
 * @returns {string[]}
 */
export function columnAlignmentProblems(columns, slack = 0) {
  const out = [];
  for (const c of columns) {
    for (const cell of c.cells) {
      const mid = (cell.left + cell.right) / 2;
      if (mid < c.header.left - slack - TOL || mid > c.header.right + slack + TOL) out.push(`a value of the column "${c.id}" stands at ${Math.round(mid)} px, outside its header (${Math.round(c.header.left)} to ${Math.round(c.header.right)} px)`);
    }
  }
  return out;
}

/**
 * WK-005 (#194): in every table a header is aligned like the cells under it: a header at the left of a column of right-aligned numbers stands over the
 * column before it.
 * @param {{ id: string, columns: { header: string, align: string, cells: string[] }[] }[]} tables
 * @returns {string[]}
 */
export function headerAlignProblems(tables) {
  const out = [];
  for (const t of tables) {
    for (const c of t.columns) {
      const other = c.cells.filter((a) => a !== c.align);
      if (other.length > 0) out.push(`the header "${c.header}" of the table "${t.id}" is ${c.align}-aligned over ${other.join(' and ')}-aligned cells`);
    }
  }
  return out;
}

/**
 * m6 of the review of 2026-12-02: a column whose cells hold a sentence is wide enough: no cell is narrower than `min` px and none wraps to more than
 * `maxLines` lines.
 * @param {{ id: string, width: number, lines: number }[]} cells
 * @param {number} [min]
 * @param {number} [maxLines]
 * @returns {string[]}
 */
export function columnWidthProblems(cells, min = 120, maxLines = 4) {
  const out = [];
  for (const c of cells) {
    if (c.width + 1e-9 < min) out.push(`the cell "${c.id}" is ${Math.round(c.width)} px wide, at least ${min} px are needed`);
    if (c.lines > maxLines) out.push(`the cell "${c.id}" wraps to ${c.lines} lines, at most ${maxLines} are allowed`);
  }
  return out;
}

/**
 * The measured gate's G19 on the view's own tables (2026-12-06): a number is read whole, so no number in a cell of the model card or of the
 * verdict tables breaks across lines, at any size (at 390 px a width rule meant for the desktop table left about 30 px per cell and broke
 * every number of the model card).
 * @param {{ id: string, text: string, lines: number }[]} numbers each number token of the cells, with the count of lines its glyphs stand on
 * @returns {string[]}
 */
export function numberBreakProblems(numbers) {
  return numbers.filter((n) => n.lines > 1 && !isReferenceWord(n.word)).map((n) => `"${n.text}" breaks across ${n.lines} lines (${n.id})`);
}

/** A run of text that is a reference, not a quantity: a link or a DOI (the source a cell cites, for example
 * https://doi.org/10.1103/PhysRevE.71.051303, whose digits are no number of the table and which may wrap). */
export function isReferenceWord(word) {
  return typeof word === 'string' && /:\/\/|(^|[^\w])doi\.org\/|(^|[^\w.])10\.\d{4,9}\//i.test(word);
}

const hits = (a, b) => a.left < b.right - TOL && b.left < a.right - TOL && a.top < b.bottom - TOL && b.top < a.bottom - TOL;

/**
 * N1 of the second reading of 2026-12-02: the marks drawn in a plot. No two sides of a chart share a shape, and every shape drawn is the shape of an
 * entry of the chart's key (so the plot and the key say the same thing).
 * @param {{ id: string, side: string, shape: string }[]} marks the marks drawn (id: where, side: whose, shape: its shape)
 * @param {{ shape: string }[]} key the entries of the chart's key
 * @returns {string[]}
 */
export function markShapeProblems(marks, key) {
  const out = [];
  const sidesOf = new Map();
  for (const m of marks) {
    if (!sidesOf.has(m.shape)) sidesOf.set(m.shape, new Set());
    sidesOf.get(m.shape).add(m.side);
  }
  for (const [shape, sides] of sidesOf) if (sides.size > 1) out.push(`the sides ${[...sides].join(' and ')} are drawn with one shape (${shape}): they differ by colour alone`);
  const keyed = new Set(key.map((e) => e.shape));
  for (const shape of sidesOf.keys()) if (!keyed.has(shape)) out.push(`a mark of the shape ${shape} is drawn in the plot and the key has no entry of that shape`);
  return out;
}

/**
 * A side without a value has no mark and a side with one has exactly one: for each side the marks drawn equal the cells of the reader table that
 * hold a value.
 * @param {{ id: string, sides: { side: string, drawn: number, withValue: number }[] }} m
 * @returns {string[]}
 */
export function markCountProblems(m) {
  const out = [];
  for (const s of m.sides) if (s.drawn !== s.withValue) out.push(`the chart "${m.id}" draws ${s.drawn} marks for ${s.side} and its table holds ${s.withValue} values`);
  return out;
}

/**
 * Nothing the view draws over a chart lies outside the chart's plot box (marks, curves, setting lines and their labels), at rest or zoomed.
 * @param {{ id: string, box: Box }[]} items
 * @param {Box} plot
 * @param {number} [slack] the distance an item may lie outside [px]
 * @returns {string[]}
 */
export function overlayInsideProblems(items, plot, slack = 1) {
  const out = [];
  for (const m of items) {
    const outside = m.box.left < plot.left - slack - TOL || m.box.right > plot.right + slack + TOL || m.box.top < plot.top - slack - TOL || m.box.bottom > plot.bottom + slack + TOL;
    if (outside) out.push(`the drawing "${m.id}" lies outside the plot box (${Math.round(m.box.left)} to ${Math.round(m.box.right)} by ${Math.round(m.box.top)} to ${Math.round(m.box.bottom)} px against the plot ${Math.round(plot.left)} to ${Math.round(plot.right)} by ${Math.round(plot.top)} to ${Math.round(plot.bottom)} px)`);
  }
  return out;
}

/**
 * B1 and N1 of the second reading of 2026-12-02: the shell's chart holds exactly one series (the measurement), so it draws no key and its summary and
 * table describe what they hold.
 * @param {{ id: string, legends: number, seriesColumns: number }} m `legends` the shell's keys in the chart's block, `seriesColumns` the series columns of the shell's data table
 * @returns {string[]}
 */
export function shellChartProblems(m) {
  const out = [];
  if (m.legends !== 0) out.push(`the chart "${m.id}" shows ${m.legends} shell key(s): the shell draws its key only for more than one series`);
  if (m.seriesColumns !== 1) out.push(`the shell's data table of the chart "${m.id}" has ${m.seriesColumns} series columns, one is required`);
  return out;
}

/**
 * B1 of the second reading of 2026-12-02: no element that can take focus lies inside a subtree hidden with aria-hidden="true" (a hidden element that
 * takes focus is announced with whatever description it has).
 * @param {{ id: string, focusable: string[] }[]} hidden each hidden subtree with the focusable elements it holds
 * @returns {string[]}
 */
export function hiddenFocusProblems(hidden) {
  const out = [];
  for (const h of hidden) for (const f of h.focusable) out.push(`the hidden subtree "${h.id}" holds a focusable element (${f})`);
  return out;
}

/**
 * B1 of the second reading of 2026-12-02: the text the shell gives as a chart's description names the series (the measurement) and holds the
 * measurement's lowest and highest value in the page's number format.
 * @param {{ id: string, lang?: string, description: string, label: string, column: string[] }} m `column` the cells of the measurement's column of the view's reader table
 * @returns {string[]}
 */
export function shellDescriptionProblems(m) {
  const out = [];
  if (!m.description) return [`the chart "${m.id}" has no description`];
  // the reader table's header writes the side's name with a capital (N7), the shell's description in the case of its series label: the name is compared whatever the case of its first letter
  if (!m.description.toLocaleLowerCase().includes(m.label.toLocaleLowerCase())) out.push(`the description of "${m.id}" does not name its series "${m.label}"`);
  const token = (t) => t.match(/^-?\d[\d.,]*/)?.[0];
  const value = (t) => Number(m.lang === 'es' ? t.replace(/\./g, '').replace(',', '.') : t.replace(/,/g, ''));
  const numbers = m.column.map(token).filter((t) => t !== undefined);
  if (numbers.length === 0) return [...out, `the measurement's column of "${m.id}" holds no value`];
  const hi = numbers.reduce((a, b) => (value(b) > value(a) ? b : a));
  const lo = numbers.reduce((a, b) => (value(b) < value(a) ? b : a));
  const text = m.description.replace(/ /g, ' ');
  if (!text.includes(hi)) out.push(`the description of "${m.id}" does not hold the measurement's highest value (${hi})`);
  if (!text.includes(lo)) out.push(`the description of "${m.id}" does not hold the measurement's lowest value (${lo})`);
  return out;
}

/**
 * The key of a chart stands under everything the chart draws (its plot, its axis title, its hint and readout) and covers none of it: on a
 * phone the key of the distribution, several lines long, was drawn over the axis title because the card gave the chart less height than it takes.
 * @param {{ id: string, keyTop: number, contentBottom: number }[]} items the top of each key and the lowest edge of what its chart draws [px]
 * @returns {string[]}
 */
export function keyClearProblems(items) {
  const out = [];
  for (const i of items) if (i.keyTop < i.contentBottom - TOL) out.push(`${i.id}: the key covers the lowest ${Math.round(i.contentBottom - i.keyTop)} px of its chart`);
  return out;
}

/**
 * N2 of the second reading of 2026-12-02: nothing of a card scrolls sideways: the card, each of its tables and each table body have a scroll width
 * no more than 1 px over their client width.
 * @param {{ id: string, scrollWidth: number, clientWidth: number }[]} items each named with the card and the element
 * @returns {string[]}
 */
export function overflowProblems(items) {
  const out = [];
  for (const i of items) if (i.scrollWidth > i.clientWidth + TOL) out.push(`${i.id} overflows sideways (${i.scrollWidth} px of content in ${i.clientWidth} px)`);
  return out;
}

/**
 * m11 of the first reading: the labels of the two setting marks cover no curve, no measured sieve and no other label.
 * @param {{ labels: { text: string, box: Box }[], curves: { id: string, points: { x: number, y: number }[] }[], marks: { id: string, box: Box }[] }} m the curves as polylines in page pixels, the measured sieves' marks as boxes
 * @returns {string[]}
 */
export function settingLabelProblems(m) {
  const out = [];
  for (const l of m.labels) {
    for (const c of m.curves) {
      for (let i = 1; i < c.points.length; i++) {
        if (segmentHitsBox(c.points[i - 1], c.points[i], l.box, 0)) {
          out.push(`the label "${l.text}" covers the curve "${c.id}"`);
          break;
        }
      }
    }
    for (const k of m.marks) if (hits(l.box, k.box)) out.push(`the label "${l.text}" covers the measured sieve "${k.id}"`);
  }
  out.push(...labelOverlapProblems(m.labels.map((l) => ({ text: l.text, ...l.box }))));
  return out;
}

const fix = (v) => v.toFixed(1);

/**
 * R1 of the third reading: after any pointer or keyboard action on the page, the plot of each chart has the height it had at rest (a readout that
 * grew took the plot's height for good, 131 to 36 px).
 * @param {{ id: string, rest: number, now: number }[]} charts the height of uPlot's plot area at rest and now [px]
 * @param {number} [tol] the difference allowed [px]
 * @returns {string[]}
 */
export function plotHeightProblems(charts, tol = 1) {
  const out = [];
  for (const c of charts) if (Math.abs(c.now - c.rest) > tol + 1e-9) out.push(`the plot of "${c.id}" is ${fix(c.now)} px high, ${fix(c.rest)} px at rest`);
  return out;
}

/**
 * Z1 of the third reading: every mark, bar, band, curve vertex and label the view draws over a chart is where it was at rest, within `tol` px (after a
 * zoom, a drag, a wheel event or a double click the drawing stood at wrong values). Each element is its id and the numbers of its geometry in document order.
 * @param {string} chart the chart the drawing is over
 * @param {{ id: string, nums: number[] }[]} rest
 * @param {{ id: string, nums: number[] }[]} now
 * @param {number} [tol] [px]
 * @returns {string[]}
 */
export function markDriftProblems(chart, rest, now, tol = 0.5) {
  if (rest.length !== now.length) return [`the drawing over "${chart}" has ${now.length} elements, ${rest.length} at rest`];
  const out = [];
  rest.forEach((r, i) => {
    const n = now[i];
    if (n.id !== r.id) {
      out.push(`the element ${i + 1} of the drawing over "${chart}" is "${n.id}", "${r.id}" at rest`);
      return;
    }
    if (n.nums.length !== r.nums.length) {
      out.push(`the element "${r.id}" over "${chart}" has ${n.nums.length} numbers, ${r.nums.length} at rest`);
      return;
    }
    let worst = 0;
    let at = 0;
    r.nums.forEach((v, k) => {
      const d = Math.abs(n.nums[k] - v);
      if (!(d <= worst)) {
        worst = d;
        at = k;
      }
    });
    if (worst > tol + 1e-9) out.push(`the element "${r.id}" over "${chart}" moved by ${fix(worst)} px (${r.nums[at]} to ${n.nums[at]})`);
  });
  return out;
}

/**
 * Z1 of the third reading: the chart's published x view (`data-view-x`) is its full range after the action (the charts of the view do not zoom).
 * @param {{ id: string, full: string | null, now: string | null }[]} charts the range as the shell writes it ("min,max")
 * @returns {string[]}
 */
export function viewRangeProblems(charts) {
  const out = [];
  for (const c of charts) if (c.now !== c.full) out.push(`the view of "${c.id}" is ${c.now ?? 'not published'}, its full range is ${c.full}`);
  return out;
}

/**
 * R1 of the third reading: a key, a note or a slot has not moved against its chart's card and has the height it had at rest.
 * @param {{ id: string, rest: { top: number, height: number }, now: { top: number, height: number } }[]} items `top` against the card's top [px]
 * @param {number} [tol] [px]
 * @returns {string[]}
 */
export function stableBoxProblems(items, tol = 1) {
  const out = [];
  for (const i of items) {
    const dTop = Math.abs(i.now.top - i.rest.top);
    const dh = Math.abs(i.now.height - i.rest.height);
    if (dTop > tol + 1e-9 || dh > tol + 1e-9) out.push(`"${i.id}" moved by ${fix(dTop)} px and changed height by ${fix(dh)} px`);
  }
  return out;
}

/**
 * R1 of the third reading: the view's readout slot holds its text (nothing scrolls or is cut) and keeps the height it had at rest.
 * @param {{ id: string, height: number, rest: number, scrollHeight: number, clientHeight: number }[]} slots
 * @param {number} [tol] [px]
 * @returns {string[]}
 */
export function slotHoldProblems(slots, tol = 1) {
  const out = [];
  for (const s of slots) {
    if (s.scrollHeight > s.clientHeight + tol) out.push(`the readout slot of "${s.id}" clips its text (${s.scrollHeight} px of text in ${s.clientHeight} px)`);
    if (Math.abs(s.height - s.rest) > tol + 1e-9) out.push(`the readout slot of "${s.id}" is ${fix(s.height)} px high, ${fix(s.rest)} px at rest`);
  }
  return out;
}

/**
 * R1 of the third reading: the shell's readout line has the height it had at rest after a hover and at every index of an arrow walk (a readout that
 * wrapped grew, and the shell keeps its tallest height).
 * @param {{ id: string, rest: number, now: number }[]} lines
 * @param {number} [tol] [px]
 * @returns {string[]}
 */
export function readoutLineProblems(lines, tol = 1) {
  const out = [];
  for (const l of lines) if (l.now > l.rest + tol + 1e-9) out.push(`the readout line of "${l.id}" grew from ${fix(l.rest)} to ${fix(l.now)} px`);
  return out;
}

/**
 * R1 of the third reading: at an index the two readouts together (the shell's line and the view's slot) name every side the chart draws there with the
 * document's value, in the page's number format. `mode` `say` (the comparison charts): a side without a value says so in words, "Name: no value"; `omit`
 * (the distribution): a curve without a value at the size is not named at all. Nothing names a side that is not a column of the reader table.
 * @param {{ id: string, index: number, shell: string, slot: string, cols: { id: string, name: string, value: string | null }[], mode: 'say' | 'omit', noValue: string }} m `cols` the columns of the reader table at the row of the index: the side, its name as the header writes it, and its cell's value with its unit or null
 * @returns {string[]}
 */
export function readoutNamesProblems(m) {
  const out = [];
  const where = `at index ${m.index} of "${m.id}"`;
  const entries = m.slot.split('; ');
  const isMeasured = (c) => c.id === 'measurement' || c.id === 'measured';
  const others = m.cols.filter((c) => !isMeasured(c));
  for (const c of m.cols) {
    if (c.value !== null) {
      if (isMeasured(c)) {
        if (!m.shell.includes(c.value)) out.push(`${where} the shell's readout "${m.shell}" does not hold the ${c.name} value ${c.value}`);
      } else if (!entries.some((e) => e.startsWith(c.name) && e.includes(` ${c.value}`))) out.push(`${where} the slot "${m.slot}" does not name ${c.name} with its value ${c.value}`);
    } else if (isMeasured(c)) {
      if (m.mode === 'say' && !m.shell.includes(m.noValue)) out.push(`${where} the shell's readout "${m.shell}" does not say that ${c.name} has no value`);
    } else if (m.mode === 'say' && !entries.some((e) => e.startsWith(`${c.name}: ${m.noValue}`))) out.push(`${where} the slot "${m.slot}" does not say that ${c.name} has no value`);
  }
  for (const e of entries) {
    if (e === m.noValue) continue;
    const named = others.some((c) => e.startsWith(c.name) && (c.value !== null || m.mode === 'say'));
    if (!named) out.push(`${where} the slot names a side the chart does not draw with a value: "${e}"`);
  }
  return out;
}

/**
 * Z1 of the third reading: a chart that has the view's marks or curves over its plot does not zoom, pan or brush (the shell re-ranges its y axis on a
 * zoom and publishes only x, so the drawing would stand at wrong values), and says why in a reason of at least `min` letters and digits (the shell
 * writes it in `data-zoom-off` and marks `data-zoomable="0"`). Z2 of the fourth reading: the shell shows the reason nowhere, so the view prints it in the
 * chart's own card; `shown` false is a reason no reader finds (undefined: not measured).
 * @param {{ id: string, overlay: boolean, zoomable: string | null, why: string | null, shown?: boolean }[]} charts
 * @param {number} [min]
 * @returns {string[]}
 */
export function zoomOffProblems(charts, min = 12) {
  const out = [];
  for (const c of charts) {
    if (!c.overlay) continue;
    if (c.zoomable !== '0') out.push(`the chart "${c.id}" draws over its plot and still zooms (data-zoomable ${c.zoomable ?? 'absent'})`);
    if (!c.why) out.push(`the chart "${c.id}" has no reason for its zoom being off`);
    else {
      const n = (c.why.match(/[\p{L}\p{N}]/gu) ?? []).length;
      if (n < min) out.push(`the reason for the zoom of "${c.id}" being off has ${n} letters and digits, at least ${min} are needed`);
      else if (c.shown === false) out.push(`the reason for the zoom of "${c.id}" being off is not in the text of its card, so no reader finds it`);
    }
  }
  return out;
}

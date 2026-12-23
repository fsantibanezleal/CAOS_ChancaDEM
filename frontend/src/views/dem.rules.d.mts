// Types of src/views/dem.rules.mjs, for vitest and tsc.
export interface Box {
  left: number;
  right: number;
  top: number;
  bottom: number;
}
export interface VerdictMeasure {
  card: Box;
  columns: { name: string; left: number; right: number }[];
  wrapper: { scrollWidth: number; clientWidth: number };
  summary: Box & { scrollWidth: number; clientWidth: number; text: string };
  stacked: boolean;
}
export function verdictLayoutProblems(m: VerdictMeasure): string[];
export interface HistoryMatchMeasure {
  card: Box;
  columns: { name: string; left: number; right: number }[];
  wrapper: { scrollWidth: number; clientWidth: number };
  charts: { id: string; card: Box; box: Box }[];
  stacked: boolean;
  /** The control that chooses the study and the section it stands in; null or absent when one study is in the build. */
  control?: { box: Box; section: Box } | null;
}
export function historyMatchLayoutProblems(m: HistoryMatchMeasure): string[];
export function seedsLayoutProblems(m: { card: Box; charts: { id: string; box: Box }[]; tables: { id: string; columns: { name: string; left: number; right: number }[]; wrapper: { scrollWidth: number; clientWidth: number } }[] }): string[];
export function seedsChangeProblems(before: { id: string; feed: string; marks: string }[], after: { id: string; feed: string; marks: string }[], pressed: string): string[];
export function labelOverlapProblems(labels: { text: string; left: number; right: number; top: number; bottom: number }[]): string[];
export function nullMarkProblems(marks: { id: string; box: Box }[], plot: Box): string[];
export function stageShareProblems(stage: { width: number; height: number }, viewport: { width: number; height: number }, min?: number): string[];
export function stageShare(stage: { width: number; height: number }, viewport: { width: number; height: number }): number;
export function decimalProblems(texts: { text: string; quoted: boolean }[]): string[];
export function noValueStripProblems(strip: { id: string; box: Box }[], others: { text: string; box: Box }[], plot: Box): string[];
export function stageGeometryProblems(m: { card: { width: number; height: number }; drawing: { width: number; height: number }; section: { height: number }; zone: { height: number } }, viewport: { width: number; height: number }, limits?: { minDrawing?: number; minHeight?: number; minCard?: number }): string[];
export function chartOverlapProblems(roots: { id: string; box: Box }[]): string[];
export function leaderProblems(leaders: { id: string; end: { x: number; y: number }; box: Box }[], tol?: number, minGap?: number): string[];
export function luminance(hex: string): number;
export function contrast(a: string, b: string): number;
export function classContrastProblems(colours: string[], background: string, min?: number): string[];
export function axisNoteProblems(note: Box, ticks: { text: string; box: Box }[], maxGap?: number, title?: { text: string; box: Box } | null): string[];
export function stageTimesProblems(times: number[], minGap?: number): string[];
export interface Pt {
  x: number;
  y: number;
}
export interface LeaderPath {
  id: string;
  points: Pt[];
}
export function segmentHitsBox(a: Pt, b: Pt, box: Box, inset?: number): boolean;
export function pathConflicts(paths: LeaderPath[], cards?: { id: string; box: Box }[], labels?: { text: string; box: Box }[]): number;
export function leaderPathProblems(paths: LeaderPath[], cards: { id: string; box: Box }[], labels: { text: string; box: Box }[], skipShared?: boolean): string[];
export function labelShapeProblems(labels: { text: string; box: Box }[], circles: number[][], plates: number[][], plateWidth?: number): string[];
export function zeroLineProblems(charts: { id: string; zeroY: number; card: { left: number; top: number } }[], tol?: number): string[];
export function calibrationMarkProblems(marks: { id: string; box: Box }[], plot: Box): string[];
export function leaderProductProblems(m: { end: { x: number; y: number }; circles: number[][]; level: number; area: Box }): string[];
export function limitsLayoutProblems(m: { limits: { box: Box; card: Box; items: number; scrollWidth: number; clientWidth: number } | null; model: { box: Box; card: Box; scrollWidth: number; clientWidth: number } | null }): string[];
export function limitLanguageProblems(m: { lang: string; items: { code: string; text: string }[]; english: Record<string, string> | null }): string[];
export function readerTableProblems(m: { id: string; lang?: string; expected: string[]; head: string[]; rows: string[][]; summary: string }): string[];
export function keyGlyphProblems(entries: { id: string; shape: string; color: string; dash?: number[] | string | null }[]): string[];
export function markShapeProblems(marks: { id: string; side: string; shape: string }[], key: { shape: string }[]): string[];
export function markCountProblems(m: { id: string; sides: { side: string; drawn: number; withValue: number }[] }): string[];
export function overlayInsideProblems(items: { id: string; box: Box }[], plot: Box, slack?: number): string[];
export function shellChartProblems(m: { id: string; legends: number; seriesColumns: number }): string[];
export function hiddenFocusProblems(hidden: { id: string; focusable: string[] }[]): string[];
export function shellDescriptionProblems(m: { id: string; lang?: string; description: string; label: string; column: string[] }): string[];
export function overflowProblems(items: { id: string; scrollWidth: number; clientWidth: number }[]): string[];
export function keyClearProblems(items: { id: string; keyTop: number; contentBottom: number }[]): string[];
export function settingLabelProblems(m: { labels: { text: string; box: Box }[]; curves: { id: string; points: { x: number; y: number }[] }[]; marks: { id: string; box: Box }[] }): string[];
export function observationRowProblems(m: { lang: string; row: string | null; sieve: string; source: string }): string[];
export function columnAlignmentProblems(columns: { id: string; header: Box; cells: Box[] }[], slack?: number): string[];
export function headerAlignProblems(tables: { id: string; columns: { header: string; align: string; cells: string[] }[] }[]): string[];
export function numberBreakProblems(numbers: { id: string; text: string; word?: string; lines: number }[]): string[];
export function isReferenceWord(word: string | undefined): boolean;
export function columnWidthProblems(cells: { id: string; width: number; lines: number }[], min?: number, maxLines?: number): string[];
export function plotHeightProblems(charts: { id: string; rest: number; now: number }[], tol?: number): string[];
export function markDriftProblems(chart: string, rest: { id: string; nums: number[] }[], now: { id: string; nums: number[] }[], tol?: number): string[];
export function viewRangeProblems(charts: { id: string; full: string | null; now: string | null }[]): string[];
export function stableBoxProblems(items: { id: string; rest: { top: number; height: number }; now: { top: number; height: number } }[], tol?: number): string[];
export function slotHoldProblems(slots: { id: string; height: number; rest: number; scrollHeight: number; clientHeight: number }[], tol?: number): string[];
export function readoutLineProblems(lines: { id: string; rest: number; now: number }[], tol?: number): string[];
export function readoutNamesProblems(m: { id: string; index: number; shell: string; slot: string; cols: { id: string; name: string; value: string | null }[]; mode: 'say' | 'omit'; noValue: string }): string[];
export function zoomOffProblems(charts: { id: string; overlay: boolean; zoomable: string | null; why: string | null; shown?: boolean }[], min?: number): string[];

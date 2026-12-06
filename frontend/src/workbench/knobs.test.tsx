// BL-049 (#118): the rail's knobs re-render only when their own props change. The workbench re-renders on every loading state of the
// page; before this, each re-render handed every knob a new element and a new onChange, and React rewrote the first knob's attributes
// six times in its first seconds (a probe under a 4x CPU throttle), which a gate waiting for the page to be at rest read as motion.
import { readFileSync } from 'node:fs';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { KNOBS } from './model';
import { OperatingKnobs } from './Workbench';

describe('OperatingKnobs (BL-049)', () => {
  it('is a memoized component with the shallow comparison, so equal props skip its render', () => {
    const t = OperatingKnobs as unknown as { $$typeof: symbol; compare: unknown };
    expect(t.$$typeof).toBe(Symbol.for('react.memo'));
    expect(t.compare ?? null).toBeNull();
  });
  it('the workbench hands it props that are stable across its re-renders: bounds memoized on the case parameters, one setter', () => {
    const src = readFileSync(new URL('./Workbench.tsx', import.meta.url), 'utf8');
    expect(src).toMatch(/const bounds = useMemo\(\(\) => \(params \? knobBounds\(params\) : null\), \[params\]\)/);
    expect(src).toMatch(/const setKnob = useCallback\([\s\S]*?, \[\]\);/);
    expect(src).toContain('<OperatingKnobs vals={vals} bounds={bounds} locked={locked} onSet={setKnob} />');
    // no knob is built inline in the workbench any more
    expect(src.slice(src.indexOf('export function') > 0 ? src.indexOf('export function') : 0)).not.toMatch(/KNOBS\.map\([\s\S]*?<Knob[\s\S]*?onChange=\{\(v\) => rail/);
  });
  it('renders every knob, disabled with its minimum while the case is loading', () => {
    const html = renderToStaticMarkup(<OperatingKnobs vals={null} bounds={null} locked={false} onSet={() => undefined} />);
    expect((html.match(/type="range"/g) ?? []).length).toBe(KNOBS.length);
    expect((html.match(/disabled=""/g) ?? []).length).toBeGreaterThanOrEqual(KNOBS.length);
  });
});

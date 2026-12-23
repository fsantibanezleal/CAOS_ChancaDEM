// The survey choice of the Benchmark page (#199): each chip names its survey, so its width comes from its text and no style of the
// shell's chip is touched (scripts/check_web_baseline.py refuses a rule on a shell class).
import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { CaseManifest } from '../../lib/contract.types';
import { surveyOptions } from './live';

const folder = new URL('../../../../data/derived/manifests/', import.meta.url);
const surveys = readdirSync(folder)
  .filter((name) => /^HP500-\d+\.json$/.test(name))
  .map((name) => JSON.parse(readFileSync(new URL(name, folder), 'utf8')) as CaseManifest);

describe('the survey choice of the Benchmark page', () => {
  it('adversarial: every chip carries the name of its survey in both languages, never its number alone', () => {
    const options = surveyOptions(surveys);
    expect(options).toHaveLength(10);
    for (const o of options) {
      expect(o.label.en).toBe(o.id);
      expect(o.label.es).toBe(o.id);
      expect(o.label.en).toMatch(/^HP500-\d{2}$/);
      expect(o.hint.en.length).toBeGreaterThan(0);
    }
  });
});

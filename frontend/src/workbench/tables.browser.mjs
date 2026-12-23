// The header alignment of the App's and the pages' tables in a browser, on this build (WK-005, #194), run by src/pages/story.browser.mjs
// (`npm run check:story`) after the drawing checks. At 1280 by 800 it opens the App's views and every tab of the five documentation pages,
// reads the computed text alignment of each header and of the cells under it, and hands them to the pure rule of src/views/dem.rules.mjs,
// which vitest tests with planted tables. A table with a second header row is read row by row only where a row has one cell per column.
//   node src/workbench/tables.browser.mjs <origin>   checks a running build on its own
import { headerAlignProblems } from '../views/dem.rules.mjs';

const VIEWS = [
  '/app?case=S01&view=system', '/app?case=S01&view=product', '/app?case=S01&view=performance', '/app?case=S01&view=learned',
  '/app?case=S01&view=validation', '/app?case=S01&view=validation&sub=particles', '/app?case=HP500-01&view=validation', '/app?case=S01&view=context',
];
const PAGES = ['/introduction', '/methodology', '/implementation', '/experiments', '/benchmark'];

/** Every table on screen with one header row: its name and, per column, the alignment of the header and of the cells of the rows that have one cell per column. */
function readTables(page) {
  return page.evaluate(() => {
    const side = (el) => {
      const a = getComputedStyle(el).textAlign;
      return a === 'start' || a === '-webkit-auto' ? 'left' : a === 'end' ? 'right' : a;
    };
    const all = [...document.querySelectorAll('table.caos-table')];
    return all
      .filter((t) => t.offsetParent && t.tHead && t.tHead.rows.length === 1 && t.tHead.getBoundingClientRect().height > 1)
      .map((t) => {
        const heads = [...t.tHead.rows[0].cells];
        const rows = [...t.tBodies].flatMap((b) => [...b.rows]).filter((r) => r.cells.length === heads.length && heads.every((h) => h.colSpan === 1) && [...r.cells].every((c) => c.colSpan === 1));
        const data = Object.keys(t.dataset).filter((k) => k !== 'state').map((k) => `${k} ${t.dataset[k]}`.trim()).join(', ');
        return {
          id: data || (t.caption?.textContent ?? t.closest('section, article')?.querySelector('h2, h3')?.textContent ?? `table ${all.indexOf(t) + 1}`).slice(0, 60),
          columns: rows.length === 0 ? [] : heads.map((h, i) => ({ header: (h.textContent ?? '').trim().slice(0, 40), align: side(h), cells: [...new Set(rows.map((r) => side(r.cells[i])))] })),
        };
      });
  });
}

/** Walks the views and the pages' tabs, checks every table once per place and returns how many tables it read. */
export async function tableChecks({ browser, base, ok }) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
  let tables = 0;
  const check = async (page, where) => {
    const found = await readTables(page);
    tables += found.length;
    for (const p of headerAlignProblems(found)) ok(false, `${where}: ${p}`);
  };
  try {
    const page = await ctx.newPage();
    for (const url of VIEWS) {
      await page.goto(`${base}${url}`, { waitUntil: 'networkidle' });
      await page.waitForTimeout(1200);
      await check(page, url);
    }
    for (const url of PAGES) {
      await page.goto(`${base}${url}`, { waitUntil: 'networkidle' });
      await page.waitForTimeout(600);
      await check(page, url);
      const tabs = page.locator('main [role="tab"]:visible');
      for (let i = 0; i < (await tabs.count()); i += 1) {
        await tabs.nth(i).click();
        await page.waitForTimeout(500);
        await check(page, `${url}, tab ${i + 1}`);
      }
    }
  } finally {
    await ctx.close();
  }
  ok(tables >= 20, `the walk read the tables of the App and the pages (${tables})`);
  return { tables };
}

if (process.argv[1] && import.meta.url.endsWith('/tables.browser.mjs') && process.argv[1].replace(/\\/g, '/').endsWith('/tables.browser.mjs')) {
  const base = (process.argv[2] ?? '').replace(/\/+$/, '');
  if (!base) throw new Error('usage: node src/workbench/tables.browser.mjs <origin>');
  const { chromium } = await import('playwright');
  const browser = await chromium.launch({ headless: true, channel: 'chromium' });
  const failures = [];
  try {
    const r = await tableChecks({ browser, base, ok: (pass, what) => pass || failures.push(what) });
    console.log(`tables.browser: ${r.tables} tables read, ${failures.length} problem(s)`);
  } finally {
    await browser.close();
  }
  for (const f of failures) console.error(f);
  if (failures.length) process.exitCode = 1;
}

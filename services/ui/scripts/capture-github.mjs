// Read-only capture of actual public CI runs; no login or simulated evidence.
import { chromium } from '@playwright/test';
import { mkdir } from 'node:fs/promises';
const output = new URL('../../../docs/evidence/screenshots/', import.meta.url);
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ channel: 'msedge', headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
  for (const [id, filename, expected] of [
    ['47364947686', '04-actions-green.png', 'success'],
    ['47364240617', '05-actions-failing.png', 'failure'],
  ]) {
    const response = await page.goto(`https://github.com/i243086-dotcom/idea-generator-go-no-go/actions/runs/${id}`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    if (!response?.ok()) throw new Error('Public GitHub page unavailable: ' + response?.status());
    await page.getByRole('main').waitFor();
    const text = await page.getByRole('main').innerText();
    if (!text.toLowerCase().includes(expected) || !text.includes('Phase 1 implemented subset')) throw new Error('Expected actual CI result is not visible; manual capture required');
    await page.screenshot({ path: new URL(filename, output).pathname.replace(/^\/([A-Za-z]:)/, '$1') });
    console.log(`Captured actual public CI ${expected} run ${id}: ${filename}`);
  }
} finally { await browser.close(); }

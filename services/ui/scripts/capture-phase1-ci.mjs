// Capture a genuine public successor CI page. Never simulate or replace its result.
import { chromium } from '@playwright/test';
const run = process.argv[2];
if (!/^\d+$/.test(run ?? '')) throw new Error('Provide the verified Actions run ID');
const browser = await chromium.launch({ channel: 'msedge', headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
  const response = await page.goto(`https://github.com/i243086-dotcom/idea-generator-go-no-go/actions/runs/${run}`, { waitUntil: 'domcontentloaded' });
  if (!response?.ok()) throw new Error('Actual public run unavailable');
  const main = page.getByRole('main');
  await main.waitFor();
  const text = await main.innerText();
  if (!text.toLowerCase().includes('success') || !text.includes('Phase 1 implemented subset')) throw new Error('Actual success is not visible');
  await page.screenshot({ path: new URL('../../../docs/evidence/phase1/member1/completion/screenshots/successor-actions.png', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1') });
  console.log(`Captured genuine successful successor run ${run}`);
} finally { await browser.close(); }

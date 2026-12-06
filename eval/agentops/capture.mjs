// Actual local app screenshots; token is private runtime input and never displayed/stored in browser.
import { chromium } from '../../services/ui/node_modules/@playwright/test/index.mjs';
import { readFile, mkdir } from 'node:fs/promises';
const folder='docs/evidence/phase4/member2/screenshots';
await mkdir(folder,{recursive:true});
const browser=await chromium.launch({channel:'msedge',headless:true});
try {
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  await page.goto('http://127.0.0.1:18013/dashboard');
  await page.locator('#token').fill(await readFile('.runtime/p4/internal-token','utf8'));
  await page.locator('#load').click();
  await page.locator('#status').filter({hasText:'Loaded actual stored measurements'}).waitFor();
  await page.screenshot({path:`${folder}/19-dashboard-controlled.png`});
  await page.locator('#traces').screenshot({path:`${folder}/18-trace-controlled.png`});
  await page.locator('#drift').screenshot({path:`${folder}/20-drift-controlled.png`});
} finally { await browser.close(); }

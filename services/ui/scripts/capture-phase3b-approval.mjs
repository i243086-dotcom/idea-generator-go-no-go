// Actual positive approval UI path, using a no-match idea to preserve frozen kb-v50.
import { chromium, expect } from '@playwright/test';
import { randomBytes, randomUUID } from 'node:crypto';
import { mkdir } from 'node:fs/promises';

const base = process.env.UI_BASE_URL ?? 'http://127.0.0.1:8080';
const output = new URL('../../../docs/evidence/phase3/member1/screenshots/', import.meta.url);
await mkdir(output, { recursive: true });
const path = new URL('approval-ui.png', output).pathname.replace(/^\/([A-Za-z]:)/, '$1');
const browser = await chromium.launch({ channel: 'msedge', headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
  await page.goto(base);
  await page.getByRole('button', { name: 'Register', exact: true }).click();
  await page.getByLabel('Email address').fill(`p3b-approval-${randomUUID()}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill(randomBytes(24).toString('base64url'));
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page.getByRole('heading', { name: 'Builder profile' })).toBeVisible();
  await page.getByLabel('Skills', { exact: true }).fill('Python');
  await page.getByRole('button', { name: 'Save profile', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Profile saved as version 1.');
  await page.getByLabel('Your idea', { exact: true }).fill('xqzxqz fictional botanical ledger');
  await page.getByRole('button', { name: 'Validate idea', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'INSUFFICIENT EVIDENCE', exact: true }))
    .toBeVisible({ timeout: 90000 });
  await page.getByRole('button', { name: 'Approve one batch' }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Fetched 0; added or updated 0.' }))
    .toBeVisible({ timeout: 60000 });
  await page.screenshot({ path, fullPage: true });
  console.log('PASS: actual approval UI recorded a bounded search with zero new cards.');
} finally {
  await browser.close();
}

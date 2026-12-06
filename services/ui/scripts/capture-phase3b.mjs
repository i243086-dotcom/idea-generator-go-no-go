// Genuine Compose UI captures. Run with hosted scoring disabled for this test account.
import { chromium, expect } from '@playwright/test';
import { randomBytes, randomUUID } from 'node:crypto';
import { mkdir } from 'node:fs/promises';

const base = process.env.UI_BASE_URL ?? 'http://127.0.0.1:8080';
const output = new URL('../../../docs/evidence/phase3/member1/screenshots/', import.meta.url);
await mkdir(output, { recursive: true });
const path = (name) => new URL(name, output).pathname.replace(/^\/([A-Za-z]:)/, '$1');
const browser = await chromium.launch({ channel: 'msedge', headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(base);
  await page.getByRole('button', { name: 'Register', exact: true }).click();
  await page.getByLabel('Email address').fill(`p3b-capture-${randomUUID()}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill(randomBytes(24).toString('base64url'));
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page.getByRole('heading', { name: 'Builder profile' })).toBeVisible();
  await page.getByLabel('Skills', { exact: true }).fill('Python, software testing');
  await page.getByLabel('Interests', { exact: true }).fill('Developer tools');
  await page.getByRole('button', { name: 'Save profile', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Profile saved as version 1.');
  await page.getByLabel('Niche or problem').fill('AI');
  await page.getByRole('button', { name: 'Search evidence' }).click();
  await expect(page.getByRole('region', { name: 'Discovery results' })).toBeVisible({ timeout: 60000 });
  await page.screenshot({ path: path('13-ui-discover.png'), fullPage: true });
  await page.getByLabel('Your idea', { exact: true }).fill('student developer productivity');
  await page.getByRole('button', { name: 'Validate idea', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'INSUFFICIENT EVIDENCE', exact: true }))
    .toBeVisible({ timeout: 90000 });
  await expect(page.getByText('Run has reached a terminal state.')).toBeVisible();
  await page.screenshot({ path: path('14-ui-verdict.png'), fullPage: true });
  await page.getByRole('button', { name: 'Challenge first citation' }).click();
  await expect(page.getByRole('status').filter({ hasText: 'supported_quote' })).toBeVisible();
  await page.screenshot({ path: path('15-ui-challenge.png'), fullPage: true });
  await page.getByLabel('Apply a changed idea for a what-if rerun')
    .fill('student developer productivity for Python lab teams');
  await page.getByRole('button', { name: 'Apply as next version' }).click();
  await expect(page.getByText('Current version: 2.')).toBeVisible({ timeout: 90000 });
  await expect(page.getByText('Run has reached a terminal state.')).toBeVisible();
  await page.getByRole('button', { name: 'Load my runs' }).click();
  await expect(page.getByText(/^Compare:/)).toBeVisible();
  await page.screenshot({ path: path('16-ui-whatif-v2.png'), fullPage: true });
  expect(errors).toEqual([]);
  console.log('PASS: real Discover, verdict, citation challenge and persisted version comparison screenshots.');
} finally {
  await browser.close();
}

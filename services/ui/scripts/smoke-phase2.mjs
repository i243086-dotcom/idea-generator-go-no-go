// Real integrated Phase 2 browser workflow; no request interception or invented outputs.
import { chromium, expect } from '@playwright/test';
import { randomBytes, randomUUID } from 'node:crypto';
import { mkdir } from 'node:fs/promises';

const base = process.env.UI_BASE_URL ?? 'http://127.0.0.1:8080';
const output = new URL('../../../docs/evidence/phase2/member1/screenshots/', import.meta.url);
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ channel: 'msedge', headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(base);
  await page.getByRole('button', { name: 'Register', exact: true }).click();
  await page.getByLabel('Email address').fill(`integration-${randomUUID()}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill(randomBytes(24).toString('base64url'));
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page.getByRole('heading', { name: 'Builder profile' })).toBeVisible();
  await page.getByLabel('Skills', { exact: true }).fill('Python, React');
  await page.getByLabel('Interests', { exact: true }).fill('Education');
  await page.getByRole('button', { name: 'Save profile', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Profile saved as version 1.');
  await page.getByLabel('Hours / week').fill('12');
  await page.getByRole('button', { name: 'Save profile', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Profile saved as version 2.');
  await page.getByLabel('Your idea', { exact: true }).fill('visual code editor for programming');
  await page.getByRole('button', { name: 'Validate idea', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'INSUFFICIENT EVIDENCE', exact: true })).toBeVisible({ timeout: 30000 });
  await expect(page.getByText('Run has reached a terminal state.')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'What is missing', exact: true })).toBeVisible();
  await expect(page.locator('.dimensions').getByText('Abstained', { exact: true })).toHaveCount(6);
  await expect(page.getByRole('heading', { name: 'Retrieved evidence', exact: true })).toBeVisible();
  await expect(page.getByText('Corpus: 1705 unique cards across 3 sources. Source text is untrusted data.')).toBeVisible();
  await page.screenshot({ path: new URL('actual-retrieval-desktop.png', output).pathname.replace(/^\/([A-Za-z]:)/, '$1'), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: new URL('actual-retrieval-mobile.png', output).pathname.replace(/^\/([A-Za-z]:)/, '$1'), fullPage: true });
  expect(errors).toEqual([]);
  await page.getByRole('button', { name: 'Log out', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Open workspace' })).toBeVisible();
  console.log('PASS: actual browser registration/login, profile v1/v2, validation, persisted M11 abstention verdict, six missing-evidence dimensions, live progress, mobile layout and logout.');
} finally { await browser.close(); }

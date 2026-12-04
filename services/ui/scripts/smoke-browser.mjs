// Actual browser QA against the deployed Member 1 subset. No mocked requests.
import { chromium, expect } from '@playwright/test';
import { randomBytes, randomUUID } from 'node:crypto';
import { mkdir } from 'node:fs/promises';

const base = process.env.UI_BASE_URL ?? 'http://127.0.0.1:8080';
const output = new URL('../../../docs/evidence/phase1/member1/screenshots/', import.meta.url);
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL ?? 'msedge', headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const consoleErrors = [];
  page.on('pageerror', (error) => consoleErrors.push(error.message));
  const response = await page.goto(base);
  expect(response.status()).toBe(200);
  await expect(page.getByRole('button', { name: 'Open workspace' })).toBeVisible();
  await page.screenshot({ path: new URL('01-registration-login.png', output).pathname.replace(/^\/([A-Za-z]:)/, '$1'), fullPage: true });
  await page.getByRole('button', { name: 'Register', exact: true }).click();
  await page.getByLabel('Email address').fill(`qa-${randomUUID()}@example.com`);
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
  await page.screenshot({ path: new URL('02-saved-profile-desktop.png', output).pathname.replace(/^\/([A-Za-z]:)/, '$1'), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: new URL('03-saved-profile-mobile.png', output).pathname.replace(/^\/([A-Za-z]:)/, '$1'), fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.getByLabel('Your idea', { exact: true }).fill('A study planning workspace for students with limited weekly time.');
  await page.getByRole('button', { name: 'Validate idea', exact: true }).click();
  // Member 2 services intentionally absent: infrastructure error, never an invented IE verdict.
  await expect(page.getByRole('alert')).toContainText(/unavailable|timed out/, { timeout: 15000 });
  await expect(page.getByRole('heading', { name: 'INSUFFICIENT EVIDENCE' })).toHaveCount(0);
  await page.screenshot({ path: new URL('04-unavailable-orchestrator.png', output).pathname.replace(/^\/([A-Za-z]:)/, '$1'), fullPage: true });
  expect(consoleErrors).toEqual([]);
  await page.getByRole('button', { name: 'Log out', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Open workspace' })).toBeVisible();
  console.log('PASS: real UI registration/login, persisted profile v1/v2, desktop/mobile layout, genuine unavailable-orchestrator error, logout. No full validation integration claimed.');
} finally { await browser.close(); }

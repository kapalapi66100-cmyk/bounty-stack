#!/usr/bin/env node
/**
 * xss_render_test.js — Definitive browser-execution test for stored-XSS / HTML-injection claims.
 *
 * Proves or retracts XSS at the only bar that matters: does the payload EXECUTE in a real browser?
 * (API storing a raw payload is necessary but NOT sufficient — React/Vue/Svelte escape text nodes.)
 *
 * Verdict matrix:
 *   dialog fired            → 🚨 XSS CONFIRMED
 *   <img src=x> in DOM      → HTML injection (partial — re-rate honestly)
 *   raw tag in innerText    → ESCAPED (React default) → RETRACT claim, re-rate as Low hygiene
 *   payload absent          → wrong render surface — find where it actually renders
 *
 * Usage:
 *   node xss_render_test.js <render-url> [create-cmd]
 *     render-url  : page that renders the stored payload (e.g. https://app/wallet/authorize?code=CODE)
 *     create-cmd  : OPTIONAL shell command that creates a FRESH payload (curl ...) and echoes the
 *                   render-url on its LAST stdout line. Runs AFTER login so short-lived codes
 *                   (device-flow userCode = 600s) aren't wasted by the login delay.
 *
 * Edit CONFIG for the target's login flow. Requires: npm i playwright && npx playwright install chromium
 */
const { chromium } = require('playwright');
const { execSync } = require('child_process');

const CONFIG = {
  loginUrl: 'https://TARGET.example/signin/legacy',   // SPA page with the ACTUAL email/password form
  emailSelector: 'input[type="email"], input[name="email"]',
  passwordSelector: 'input[type="password"]',
  submitSelector: 'button[type="submit"]',
  creds: { email: 'user@example.com', password: 'CHANGE_ME' },
  tokenLsPattern: /refreshToken|accessToken|auth[-_]?token/i, // poll localStorage after submit
  tokenPollMs: 1500,
  tokenPollTries: 15,
  settleMs: 10000, // wait on the render page (SPA hydration + pending fetches)
};

(async () => {
  const [renderUrl, createCmd] = process.argv.slice(2);
  if (!renderUrl) {
    console.error('usage: node xss_render_test.js <render-url> [create-cmd]');
    process.exit(2);
  }

  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const ctx = await browser.newContext();
  const page = await ctx.newPage();

  let alertFired = false, alertText = '';
  page.on('dialog', async d => {
    alertFired = true;
    alertText = d.message();
    console.log('*** DIALOG:', d.type(), '|', d.message().slice(0, 80));
    try { await d.dismiss(); } catch (e) { /* keep going */ }
  });
  page.on('response', r => {
    if (/pending|payload|render/i.test(r.url())) console.log('[net]', r.status(), r.url().slice(0, 100));
  });

  // --- 1. UI login (fetch-in-evaluate fails CORS from about:blank — always do UI login) ---
  await page.goto(CONFIG.loginUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForTimeout(3000);
  await page.fill(CONFIG.emailSelector, CONFIG.creds.email);
  await page.fill(CONFIG.passwordSelector, CONFIG.creds.password);
  await page.locator(CONFIG.submitSelector).first().click();
  let hasTok = false;
  for (let i = 0; i < CONFIG.tokenPollTries; i++) {
    await page.waitForTimeout(CONFIG.tokenPollMs);
    hasTok = await page.evaluate(p => Object.keys(localStorage).some(k => p.test(k)), CONFIG.tokenLsPattern);
    if (hasTok) break;
  }
  console.log('login token in localStorage:', hasTok);

  // --- 2. fresh payload AFTER login (expiry windows are short; login eats 30-60s) ---
  let url = renderUrl;
  if (createCmd) {
    url = execSync(createCmd, { encoding: 'utf8' }).trim().split('\n').pop();
    console.log('fresh render url:', url);
  }

  // --- 3. load the render page ---
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForTimeout(CONFIG.settleMs);

  // --- 4. DOM checks + verdict ---
  const dom = await page.evaluate(() => ({
    imgs: document.querySelectorAll('img[src="x"]').length,
    rawText: document.body.innerText.includes('<img'),
    htmlHasImg: document.body.innerHTML.includes('<img src="x"'),
    body: document.body.innerText.slice(0, 900),
  }));
  console.log('DOM:', JSON.stringify({ imgs: dom.imgs, rawText: dom.rawText, htmlHasImg: dom.htmlHasImg }, null, 2));
  console.log('page text:', dom.body.replace(/\s+/g, ' ').slice(0, 400));

  let verdict;
  if (alertFired) verdict = '🚨 XSS CONFIRMED — dialog fired: ' + alertText;
  else if (dom.imgs > 0 || dom.htmlHasImg) verdict = 'HTML INJECTION (element created, no dialog) — re-rate honestly';
  else if (dom.rawText) verdict = '❌ ESCAPED — payload rendered as text (React default). RETRACT claim; re-rate as Low hygiene';
  else verdict = '❌ PAYLOAD NOT RENDERED on this surface — locate actual render path before claiming';
  console.log('VERDICT:', verdict);

  await page.screenshot({ path: '/tmp/xss_render_verdict.png', fullPage: true });
  await browser.close();
  process.exit(alertFired ? 0 : 1);
})().catch(e => { console.error('FATAL:', e.message); process.exit(2); });

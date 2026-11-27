/**
 * Hero background static check — the gear-loop hero background video was
 * removed (Android lag); the hero must render the static poster on ALL devices.
 * Run: NODE_PATH=~/.claude/node_modules node scripts/hero-video-gate.test.js
 * (requires a static server on :8321 serving the repo root)
 */
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  const url = 'http://127.0.0.1:8321/index.html';
  const results = {};

  for (const [name, opts] of [
    ['desktop', {}],
    ['android', { userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36', viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }]
  ]) {
    const page = await browser.newPage(opts);
    await page.goto(url, { waitUntil: 'networkidle' });
    results[name] = await page.evaluate(() => {
      const bg = document.querySelector('.hero-video-background');
      const video = document.querySelector('.hero-video');
      return {
        videoRemoved: video === null,
        posterBackground: getComputedStyle(bg).backgroundImage.includes('hero-bg-desktop-poster.webp'),
      };
    });
    await page.close();
  }
  await browser.close();

  const pass = Object.values(results).every(r => r.videoRemoved && r.posterBackground);
  console.log(JSON.stringify(results, null, 2));
  console.log(pass ? 'PASS' : 'FAIL');
  process.exit(pass ? 0 : 1);
})();

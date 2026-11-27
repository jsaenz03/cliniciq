const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  const url = 'http://127.0.0.1:8321/index.html';

  // Desktop (macOS Chrome) — video should play
  let page = await browser.newPage();
  await page.goto(url, { waitUntil: 'networkidle' });
  const desktop = await page.evaluate(() => {
    const v = document.querySelector('.hero-video');
    const bg = document.querySelector('.hero-video-background');
    return { staticMode: bg.classList.contains('hero-video-static'), paused: v.paused, display: getComputedStyle(v).display };
  });

  // Android emulation — static fallback
  page = await browser.newPage({ userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36', viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  await page.goto(url, { waitUntil: 'networkidle' });
  const android = await page.evaluate(() => {
    const v = document.querySelector('.hero-video');
    const bg = document.querySelector('.hero-video-background');
    return { staticMode: bg.classList.contains('hero-video-static'), display: getComputedStyle(v).display, bgImage: getComputedStyle(bg).backgroundImage.slice(0, 80) };
  });
  await page.screenshot({ path: '/tmp/hero-android.png' });

  const browser2 = await chromium.launch({ channel: 'chrome' });
  let dpage = await browser2.newPage();
  await dpage.goto(url, { waitUntil: 'networkidle' });
  await dpage.screenshot({ path: '/tmp/hero-desktop.png' });
  await browser2.close();

  console.log('DESKTOP:', JSON.stringify(desktop));
  console.log('ANDROID:', JSON.stringify(android));
  await browser.close();
})();

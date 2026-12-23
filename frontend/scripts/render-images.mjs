// Renders public/og.png and the app icons. Needs a finished build in ./out, served on port 3000:
//   npm run preview, then: node scripts/render-images.mjs
import { chromium } from "@playwright/test";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const at = (path) => fileURLToPath(new URL(`../${path}`, import.meta.url));
const icon = readFileSync(at("app/icon.svg"), "utf8");
const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL });
const page = await browser.newPage();

for (const size of [192, 512]) {
  await page.setViewportSize({ width: size, height: size });
  await page.setContent(
    `<body style="margin:0;height:100vh;display:grid;place-items:center;background:#f8f4ea">${icon.replace("<svg", '<svg width="76%"')}</body>`,
  );
  await page.screenshot({ path: at(`public/icon-${size}.png`) });
}

await page.setViewportSize({ width: 1200, height: 630 });
await page.goto("http://localhost:3000/", { waitUntil: "networkidle" });
await page.evaluate((logo) => {
  // Reuses the fonts that the page has already loaded.
  document.body.innerHTML = `
    <div style="position:fixed;inset:0;background:#f8f4ea;display:grid;grid-template-columns:1fr 470px;gap:56px;align-items:center;padding:0 70px;box-sizing:border-box">
      <div>
        <div style="display:flex;align-items:center;gap:16px;font:400 40px var(--font-display);color:#1c4530">${logo.replace("<svg", '<svg width="54"')}BlightLens</div>
        <div style="font:400 60px/1.12 var(--font-display);color:#1c4530;margin:34px 0 24px">Spot potato blight while there is&nbsp;time to&nbsp;act</div>
        <div style="font:400 28px/1.4 var(--font-sans);color:#4d5a4f">Early blight, late blight or healthy, from one leaf photo.</div>
      </div>
      <div style="background:#fffdf8;border:1px solid #ddd5c2;padding:18px"><img src="/samples/late-blight.jpg" alt="" style="display:block;width:100%"></div>
    </div>`;
}, icon);
await page.evaluate(() =>
  Promise.all([document.fonts.ready, ...Array.from(document.images, (image) => image.decode())]),
);
await page.screenshot({ path: at("public/og.png") });
await browser.close();

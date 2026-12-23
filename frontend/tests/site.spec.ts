import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { chooseLeaf, mockApi } from "./helpers";

const PAGES = [
  "/",
  "/analyze/",
  "/how-it-works/",
  "/diseases/",
  "/diseases/early-blight/",
  "/diseases/late-blight/",
  "/diseases/healthy/",
  "/model/",
  "/about/",
  "/faq/",
  "/privacy/",
];

for (const path of PAGES) {
  test(`${path} is complete, accessible and fits the screen`, async ({ page }) => {
    const problems: string[] = [];
    page.on("pageerror", (error) => problems.push(error.message));
    page.on("console", (entry) => entry.type() === "error" && problems.push(entry.text()));
    await mockApi(page);
    await page.goto(path);
    await expect(page.locator("h1")).toHaveCount(1);

    const title = await page.title();
    expect(title).toContain("BlightLens");
    expect(title.length).toBeLessThanOrEqual(75);
    const description = await page.locator('meta[name="description"]').getAttribute("content");
    expect(description!.length).toBeGreaterThan(70);
    expect(description!.length).toBeLessThanOrEqual(170);
    const canonical = await page.locator('link[rel="canonical"]').getAttribute("href");
    expect(new URL(canonical!).pathname).toBe(path);
    await expect(page.locator('meta[property="og:image"]')).toHaveCount(1);

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow).toBe(0);

    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations.map(({ id, nodes }) => `${id}: ${nodes[0]?.html}`)).toEqual([]);
    expect(problems).toEqual([]);
  });
}

test("result view is accessible", async ({ page }) => {
  await mockApi(page);
  await page.goto("/analyze/");
  await chooseLeaf(page);
  await page.getByRole("button", { name: "Analyse this leaf" }).click();
  await expect(page.getByTestId("verdict")).toBeVisible();
  await page.waitForTimeout(700); // bars finish growing
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations.map(({ id, nodes }) => `${id}: ${nodes[0]?.html}`)).toEqual([]);
});

test("internal links and images all resolve", async ({ page, request }, info) => {
  test.skip(info.project.name === "mobile", "same files as on desktop");
  const targets = new Set<string>();
  for (const path of PAGES) {
    await page.goto(path);
    const found = await page.evaluate(() => [
      ...Array.from(document.querySelectorAll("a[href]"), (a) => (a as HTMLAnchorElement).href),
      ...Array.from(document.images, (image) => image.src),
    ]);
    for (const url of found) {
      if (url.startsWith("http://localhost:3000/")) targets.add(url.split("#")[0]!);
    }
  }
  expect(targets.size).toBeGreaterThan(12);
  for (const url of targets) expect((await request.get(url)).status(), url).toBe(200);
});

test("navigation works on this screen size", async ({ page, isMobile }) => {
  await page.goto("/");
  if (isMobile) {
    await page.getByRole("button", { name: "Open menu" }).click();
    await page.getByRole("dialog").getByRole("link", { name: "Disease library" }).click();
    await expect(page.getByRole("dialog")).toHaveCount(0);
  } else {
    const nav = page.getByRole("navigation", { name: "Main" });
    await nav.getByRole("link", { name: "Disease library" }).click();
    await expect(nav.getByRole("link", { name: "Disease library" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  }
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Potato leaf disease library");
});

test("keyboard users can skip to the content", async ({ page, isMobile }) => {
  test.skip(isMobile, "hardware keyboard");
  await page.goto("/");
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to content" });
  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
});

test("camera capture is offered on touch devices only", async ({ page, isMobile }) => {
  await mockApi(page);
  await page.goto("/analyze/");
  await expect(page.getByRole("button", { name: "Take a photo" })).toBeVisible({
    visible: isMobile,
  });
  await expect(page.getByLabel("Take a leaf photo")).toHaveAttribute("capture", "environment");
});

test("unknown addresses show the custom 404 page", async ({ page }) => {
  const response = await page.goto("/no-such-page/");
  expect(response!.status()).toBe(404);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Nothing grows here");
});

test("pages are served with the security headers of the blueprint", async ({ request }) => {
  const headers = (await request.get("/")).headers();
  expect(headers["content-security-policy"]).toContain("default-src 'self'");
  expect(headers["x-content-type-options"]).toBe("nosniff");
  expect(headers["x-frame-options"]).toBe("DENY");
  expect(headers["permissions-policy"]).toContain("camera=(self)");
});

test("search engine files are static", async ({ request }) => {
  const sitemap = await (await request.get("/sitemap.xml")).text();
  for (const path of PAGES) expect(sitemap).toContain(`${path}</loc>`);
  expect(await (await request.get("/robots.txt")).text()).toContain("/sitemap.xml");
  expect((await request.get("/og.png")).status()).toBe(200);
  expect((await request.get("/manifest.webmanifest")).status()).toBe(200);
});

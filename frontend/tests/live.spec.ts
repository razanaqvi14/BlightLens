import { expect, test } from "@playwright/test";

/** Whole system: browser, API, real model and, when configured, PostgreSQL. No mocks. */
test.skip(!process.env.LIVE_API, "set LIVE_API=1 with the backend running on port 8000");

for (const name of ["Early blight", "Late blight", "Healthy"]) {
  test(`real backend recognises the ${name} sample`, async ({ page }) => {
    await page.goto("/analyze/");
    await page.getByRole("button", { name }).click();
    await page.getByRole("button", { name: "Analyse this leaf" }).click();
    await expect(page.getByTestId("verdict")).toHaveText(name);
    await expect(page.getByTestId("heatmap")).toBeVisible();
    if (process.env.LIVE_API === "database") {
      await page.getByLabel("Yes, it matches").check();
      await page.getByLabel("I agree that this feedback").check();
      await page.getByRole("button", { name: "Send feedback" }).click();
      await expect(page.getByText("Your feedback was saved")).toBeVisible();
    }
  });
}

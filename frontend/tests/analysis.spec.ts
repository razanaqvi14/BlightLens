import { expect, test } from "@playwright/test";
import { apiError, chooseLeaf, json, mockApi, prediction } from "./helpers";

test("photo to result, feedback and history", async ({ page }) => {
  let feedback: unknown;
  await mockApi(page, {
    predict: async (route) => {
      expect(route.request().headers()["content-type"]).toContain("multipart/form-data");
      await new Promise((resolve) => setTimeout(resolve, 600));
      await json(route, 200, prediction);
    },
    feedback: async (route) => {
      feedback = route.request().postDataJSON();
      await json(route, 201, { success: true, feedback_id: "x" });
    },
  });
  await page.goto("/analyze/");
  await expect(page.getByText("Analysis server ready")).toBeVisible();
  await expect(page.getByText("Your results will be listed here")).toBeVisible();

  await chooseLeaf(page);
  await expect(page.getByAltText(/Preview of the part/)).toBeVisible();
  await page.getByRole("button", { name: "Analyse this leaf" }).click();
  // A mocked request reports the upload as finished only when it is answered.
  await expect(page.getByText(/Uploading, \d+%|Analysing the leaf/)).toBeVisible();

  const verdict = page.getByTestId("verdict");
  await expect(verdict).toHaveText("Late blight");
  await expect(verdict).toBeFocused();
  await expect(page.getByText("94.2%").first()).toBeVisible();
  await expect(page.getByText("5.0%")).toBeVisible();
  await expect(page.getByText("0.8%")).toBeVisible();
  await expect(page.getByText("21 ms")).toBeVisible();
  await expect(page.getByText("not a diagnosis")).toBeVisible();

  await page.getByRole("slider", { name: "Heatmap" }).fill("0");
  await expect(page.getByTestId("heatmap")).toHaveCSS("opacity", "0");

  await page.getByRole("button", { name: "Send feedback" }).click();
  await expect(page.getByText("Please choose an answer.")).toBeVisible();
  await expect(page.getByText("Please confirm, or skip the feedback.")).toBeVisible();
  await page.getByLabel("No, it is wrong").check();
  await page.getByLabel("What is it really?").selectOption("healthy");
  await page.getByLabel("I agree that this feedback").check();
  await page.getByRole("button", { name: "Send feedback" }).click();
  await expect(page.getByText("Your feedback was saved")).toBeVisible();
  expect(feedback).toEqual({
    prediction_id: prediction.prediction_id,
    rating: "incorrect",
    reported_class: "healthy",
    comment: null,
    consent: true,
  });

  await page.reload();
  const history = page.getByRole("region", { name: "Recent analyses" });
  await expect(history.getByRole("listitem")).toHaveCount(1);
  await history.getByRole("button", { name: "Clear list" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Clear list" }).click();
  await expect(page.getByText("Your results will be listed here")).toBeVisible();
});

test("uncertain result does not name a disease as the verdict", async ({ page }) => {
  const message = "The model is not confident enough to name a condition.";
  await mockApi(page, {
    predict: (route) =>
      json(route, 200, {
        ...prediction,
        confidence: 0.48,
        uncertainty: { is_uncertain: true, threshold: 0.7, message },
        warnings: [{ code: "too_dark", message: "The photo is darker than usual." }],
        heatmap: null,
      }),
  });
  await page.goto("/analyze/");
  await chooseLeaf(page);
  await page.getByRole("button", { name: "Analyse this leaf" }).click();
  await expect(page.getByTestId("verdict")).toHaveText("Not sure");
  await expect(page.getByText(message)).toBeVisible();
  await expect(page.getByText("The photo is darker than usual.")).toBeVisible();
  await expect(page.getByRole("slider")).toHaveCount(0);
});

for (const [name, file, message] of [
  ["text file renamed to jpg", Buffer.from("hello"), "This is not a JPEG, PNG or WebP photo"],
  ["empty file", Buffer.alloc(0), "This file is empty"],
  ["damaged jpeg", Buffer.from([0xff, 0xd8, 0xff, 0, 1, 2]), "damaged and could not be opened"],
  ["heic photo", Buffer.from("\0\0\0\x18ftypheic0000"), "HEIC photos are not supported"],
] as const) {
  test(`rejects ${name}`, async ({ page }) => {
    await mockApi(page);
    await page.goto("/analyze/");
    await chooseLeaf(page, { name: "leaf.jpg", mimeType: "image/jpeg", buffer: file });
    await expect(page.getByTestId("dropzone")).toBeVisible();
    await expect(page.getByText(message)).toBeVisible();
    await expect(page.getByRole("button", { name: "Analyse this leaf" })).toHaveCount(0);
  });
}

test("keeps the photo after a server error and can try again", async ({ page }) => {
  let calls = 0;
  await mockApi(page, {
    predict: (route) =>
      ++calls === 1
        ? json(route, 429, apiError("rate_limited", "Too many requests. Please wait."))
        : json(route, 200, prediction),
  });
  await page.goto("/analyze/");
  await chooseLeaf(page);
  await page.getByRole("button", { name: "Analyse this leaf" }).click();
  await expect(page.getByText("Too many requests. Please wait.")).toBeVisible();
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByTestId("verdict")).toHaveText("Late blight");
});

test("explains a gateway failure without a technical message", async ({ page }) => {
  await mockApi(page, {
    predict: (route) => route.fulfill({ status: 502, body: "<html>Bad gateway</html>" }),
  });
  await page.goto("/analyze/");
  await chooseLeaf(page);
  await page.getByRole("button", { name: "Analyse this leaf" }).click();
  await expect(page.getByText("The analysis server did not answer")).toBeVisible();
});

test("waits for a sleeping server and then continues on its own", async ({ page }) => {
  let awake = false;
  await mockApi(page, {
    ready: (route) => (awake ? json(route, 200, { status: "ready" }) : route.abort()),
  });
  await page.goto("/analyze/");
  await expect(page.getByText("The analysis server is waking up")).toBeVisible();
  await chooseLeaf(page);
  await page.getByRole("button", { name: "Analyse this leaf" }).click();
  await expect(page.getByText("Waiting for the analysis server", { exact: true })).toBeVisible();
  awake = true;
  await expect(page.getByTestId("verdict")).toHaveText("Late blight", { timeout: 10_000 });
});

test("a check that got stuck during the wake-up does not hold up the analysis", async ({
  page,
}) => {
  let checks = 0;
  await mockApi(page, {
    ready: async (route) => {
      checks += 1;
      if (checks > 1) await json(route, 200, { status: "ready" }); // the first one never answers
    },
  });
  await page.goto("/analyze/");
  await chooseLeaf(page);
  await page.getByRole("button", { name: "Analyse this leaf" }).click();
  await expect(page.getByText("Starting it usually takes about a minute")).toBeVisible();
  await expect(page.getByText(/Waiting for [2-9] s/)).toBeVisible();
  await expect(page.getByTestId("verdict")).toHaveText("Late blight", { timeout: 20_000 });
});

test("reports an unreachable server and offers a retry", async ({ page }) => {
  await page.clock.install();
  let awake = false;
  await mockApi(page, {
    ready: (route) => (awake ? json(route, 200, { status: "ready" }) : route.abort()),
  });
  await page.goto("/analyze/");
  await expect(async () => {
    await page.clock.runFor(20_000);
    await expect(page.getByText("not reachable at the moment")).toBeVisible({ timeout: 200 });
  }).toPass();
  awake = true;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("Analysis server ready")).toBeVisible();
});

test("sample leaves and photo removal work", async ({ page }) => {
  await mockApi(page);
  await page.goto("/analyze/");
  await page.getByRole("button", { name: "Early blight" }).click();
  await expect(page.getByText("early_blight.jpg")).toBeVisible();
  await page.getByRole("button", { name: "Remove photo" }).click();
  await expect(page.getByTestId("dropzone")).toBeVisible();
});

test("accepts a dropped file", async ({ page }) => {
  await mockApi(page);
  await page.goto("/analyze/");
  const transfer = await page.evaluateHandle(async () => {
    const blob = await (await fetch("/samples/healthy.jpg")).blob();
    const data = new DataTransfer();
    data.items.add(new File([blob], "dropped.jpg", { type: "image/jpeg" }));
    return data;
  });
  await page.getByTestId("dropzone").dispatchEvent("drop", { dataTransfer: transfer });
  await expect(page.getByText("dropped.jpg")).toBeVisible();
});

test("shrinks very large photos before the upload", async ({ page }) => {
  let bytes = 0;
  await mockApi(page, {
    predict: (route) => {
      bytes = route.request().postDataBuffer()?.length ?? 0;
      return json(route, 200, prediction);
    },
  });
  await page.goto("/analyze/");
  const large = await page.evaluate(async () => {
    const canvas = document.createElement("canvas");
    canvas.width = 6000;
    canvas.height = 4000;
    const context = canvas.getContext("2d")!;
    context.fillStyle = "green";
    context.fillRect(0, 0, 6000, 4000);
    const blob = await new Promise<Blob>((done) => canvas.toBlob((b) => done(b!), "image/jpeg"));
    return Array.from(new Uint8Array(await blob.arrayBuffer()));
  });
  await chooseLeaf(page, { name: "big.jpg", mimeType: "image/jpeg", buffer: Buffer.from(large) });
  await expect(page.getByText("reduced in your browser")).toBeVisible();
  await expect(page.getByText("Only this central square will be analysed.")).toBeVisible();
  await page.getByRole("button", { name: "Analyse this leaf" }).click();
  await expect(page.getByText("6000 × 4000 px")).toBeVisible();
  expect(bytes).toBeGreaterThan(1000);
  expect(bytes).toBeLessThan(8 * 1024 * 1024);
});

import { join } from "node:path";
import type { Page, Route } from "@playwright/test";

export const LEAF = join(__dirname, "..", "public", "samples", "late-blight.jpg");

/** Same shape as backend/app/schemas/prediction.py; the live test checks the real thing. */
export const prediction = {
  success: true,
  prediction_id: "7b1f3f0e-5f0c-4a35-9a53-0a6de3b1c111",
  created_at: "2026-01-15T10:00:00Z",
  predicted_class: "late_blight",
  display_name: "Late blight",
  confidence: 0.942,
  probabilities: [
    { label: "late_blight", display_name: "Late blight", probability: 0.942 },
    { label: "early_blight", display_name: "Early blight", probability: 0.05 },
    { label: "healthy", display_name: "Healthy", probability: 0.008 },
  ],
  uncertainty: { is_uncertain: false, threshold: 0.7, message: null as string | null },
  warnings: [] as { code: string; message: string }[],
  heatmap:
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
  model: { version: "2.0.0", runtime: "onnxruntime" },
  timing: { preprocessing_ms: 8.1, inference_ms: 21.4, total_ms: 34.9 },
  image: { width: 256, height: 256, format: "JPEG", analysed_size: 180 },
};

const headers = { "Access-Control-Allow-Origin": "*" };
export const json = (route: Route, status: number, body: unknown) =>
  route.fulfill({ status, headers, json: body });
export const apiError = (code: string, message: string) => ({
  success: false,
  error: { code, message },
});

export async function mockApi(
  page: Page,
  options: {
    ready?: (route: Route) => Promise<void> | void;
    predict?: (route: Route) => Promise<void> | void;
    feedback?: (route: Route) => Promise<void> | void;
  } = {},
) {
  await page.route("**/health/ready", options.ready ?? ((r) => json(r, 200, { status: "ready" })));
  await page.route("**/api/v1/predict", options.predict ?? ((r) => json(r, 200, prediction)));
  await page.route("**/api/v1/feedback", async (route) => {
    if (route.request().method() === "OPTIONS") {
      const allow = { "Access-Control-Allow-Headers": "Content-Type" };
      return route.fulfill({ status: 204, headers: { ...headers, ...allow } });
    }
    return (options.feedback ?? ((r) => json(r, 201, { success: true, feedback_id: "x" })))(route);
  });
}

export async function chooseLeaf(page: Page, file: Parameters<Page["setInputFiles"]>[1] = LEAF) {
  await page.getByLabel("Choose a leaf photo").setInputFiles(file);
}

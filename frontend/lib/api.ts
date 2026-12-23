import { z } from "zod";
import { API_URL } from "./site";

const label = z.enum(["early_blight", "late_blight", "healthy"]);

export const predictionSchema = z.object({
  success: z.literal(true),
  prediction_id: z.string(),
  created_at: z.string(),
  predicted_class: label,
  display_name: z.string(),
  confidence: z.number(),
  probabilities: z
    .array(z.object({ label, display_name: z.string(), probability: z.number() }))
    .min(1),
  uncertainty: z.object({
    is_uncertain: z.boolean(),
    threshold: z.number(),
    message: z.string().nullable(),
  }),
  warnings: z.array(z.object({ code: z.string(), message: z.string() })),
  heatmap: z.string().startsWith("data:image/png;base64,").nullable(),
  model: z.object({ version: z.string(), runtime: z.string() }),
  timing: z.object({
    preprocessing_ms: z.number(),
    inference_ms: z.number(),
    total_ms: z.number(),
  }),
  image: z.object({
    width: z.number(),
    height: z.number(),
    format: z.string(),
    analysed_size: z.number(),
  }),
});
export type Prediction = z.infer<typeof predictionSchema>;

const errorSchema = z.object({ error: z.object({ code: z.string(), message: z.string() }) });

export class ApiError extends Error {
  constructor(
    readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

function toError(status: number, body: unknown): ApiError {
  const parsed = errorSchema.safeParse(body);
  if (parsed.success) return new ApiError(parsed.data.error.code, parsed.data.error.message);
  return new ApiError(
    status === 0 || status >= 502 ? "offline" : "unexpected",
    status === 0 || status >= 502
      ? "The analysis server did not answer. It may still be starting. Please try again."
      : "The server sent an unexpected answer. Please try again.",
  );
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

export async function isBackendReady(timeoutMs: number): Promise<boolean> {
  try {
    const response = await fetch(`${API_URL}/health/ready`, {
      signal: AbortSignal.timeout(timeoutMs),
      cache: "no-store",
    });
    // While a free service wakes up, the host may answer with its own loading page.
    const body: unknown = response.ok ? await response.json() : null;
    return z.object({ status: z.literal("ready") }).safeParse(body).success;
  } catch {
    return false;
  }
}

/** XMLHttpRequest, because fetch cannot report upload progress. */
export function analyseImage(
  image: Blob,
  onProgress: (fraction: number) => void,
  signal: AbortSignal,
): Promise<Prediction> {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    const form = new FormData();
    form.append("image", image, "leaf");
    request.open("POST", `${API_URL}/api/v1/predict`);
    request.timeout = 90_000;
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(event.loaded / event.total);
    };
    request.upload.onload = () => onProgress(1);
    request.onload = () => {
      const body = parseJson(request.responseText);
      const parsed = predictionSchema.safeParse(body);
      if (request.status === 200 && parsed.success) resolve(parsed.data);
      else reject(toError(request.status, body));
    };
    request.onerror = request.ontimeout = () => reject(toError(0, null));
    request.onabort = () => reject(new ApiError("cancelled", "Analysis cancelled."));
    signal.addEventListener("abort", () => request.abort(), { once: true });
    request.send(form);
  });
}

export interface FeedbackInput {
  prediction_id: string;
  rating: "correct" | "incorrect" | "unsure";
  reported_class: string | null;
  comment: string | null;
  consent: true;
}

export async function sendFeedback(input: FeedbackInput): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/v1/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(40_000),
    });
  } catch {
    throw toError(0, null);
  }
  if (!response.ok) throw toError(response.status, parseJson(await response.text()));
}

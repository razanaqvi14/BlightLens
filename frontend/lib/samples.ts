import data from "./samples.json";
import type { ClassKey } from "./model";

/** Held-out test leaves with the deployed model's real output (ml/scripts/export_website_assets.py). */
export interface Sample {
  key: ClassKey;
  name: string;
  src: string;
  heatmap: string;
  confidence: number;
  dataset_file: string;
}

export const SAMPLES = data as Sample[];
export const sampleFor = (key: ClassKey) => SAMPLES.find((sample) => sample.key === key)!;

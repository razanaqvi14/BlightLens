import card from "./model-card.json";

/** Written by ml/scripts/evaluate.py. No figure about the model is typed by hand. */
export const model = card;

export const CLASS_KEYS = ["early_blight", "late_blight", "healthy"] as const;
export type ClassKey = (typeof CLASS_KEYS)[number];

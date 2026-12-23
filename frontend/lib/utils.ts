import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function percent(value: number, digits = 1) {
  return `${(value * 100).toFixed(digits)}%`;
}

/** Never rounds a model score up to "100%", which would read as certainty. */
export function score(value: number) {
  return value > 0.999 ? ">99.9%" : value > 0 && value < 0.001 ? "<0.1%" : percent(value);
}

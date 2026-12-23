"use client";

import { useCallback, useEffect, useReducer, useRef } from "react";
import { analyseImage, ApiError, type Prediction } from "@/lib/api";
import { historyStore } from "@/lib/history";
import { ImageProblem, makeThumbnail, prepareImage, type PreparedImage } from "@/lib/image";

export type AnalysisState =
  | { step: "empty"; image: null; error: string | null }
  | { step: "reading"; image: null; error: null }
  | { step: "selected"; image: PreparedImage; error: string | null }
  | { step: "waking"; image: PreparedImage; error: null }
  | { step: "uploading"; image: PreparedImage; progress: number; error: null }
  | { step: "analysing"; image: PreparedImage; error: null }
  | { step: "done"; image: PreparedImage; result: Prediction; error: null };

const EMPTY: AnalysisState = { step: "empty", image: null, error: null };

export function useAnalysis(whenReady: () => Promise<boolean>) {
  const [state, setState] = useReducer((_: AnalysisState, next: AnalysisState) => next, EMPTY);
  const running = useRef<AbortController | null>(null);
  const preview = useRef<string | null>(null);
  const selection = useRef(0);

  const release = useCallback(() => {
    selection.current += 1;
    running.current?.abort();
    running.current = null;
    if (preview.current) URL.revokeObjectURL(preview.current);
    preview.current = null;
  }, []);

  useEffect(() => release, [release]);

  const reset = useCallback(() => {
    release();
    setState(EMPTY);
  }, [release]);

  const select = useCallback(
    async (file: File) => {
      release();
      const current = selection.current;
      setState({ step: "reading", image: null, error: null });
      try {
        const image = await prepareImage(file);
        if (current !== selection.current) {
          URL.revokeObjectURL(image.previewUrl);
          return;
        }
        preview.current = image.previewUrl;
        setState({ step: "selected", image, error: null });
      } catch (error) {
        if (current !== selection.current) return;
        const known = error instanceof ImageProblem;
        const message = known
          ? error.message
          : "This file could not be opened. Please try another.";
        setState({ step: "empty", image: null, error: message });
      }
    },
    [release],
  );

  const analyse = useCallback(
    async (image: PreparedImage) => {
      running.current?.abort();
      const controller = new AbortController();
      running.current = controller;
      setState({ step: "waking", image, error: null });
      const ready = await whenReady();
      if (controller.signal.aborted) return;
      if (!ready) {
        const error =
          "The analysis server is not reachable right now. Your photo is still here, so you can try again.";
        setState({ step: "selected", image, error });
        return;
      }
      setState({ step: "uploading", image, progress: 0, error: null });
      try {
        const result = await analyseImage(
          image.blob,
          (progress) => {
            if (controller.signal.aborted) return;
            setState(
              progress < 1
                ? { step: "uploading", image, progress, error: null }
                : { step: "analysing", image, error: null },
            );
          },
          controller.signal,
        );
        if (controller.signal.aborted) return;
        setState({ step: "done", image, result, error: null });
        historyStore.add({
          id: result.prediction_id,
          at: result.created_at,
          label: result.predicted_class,
          name: result.display_name,
          confidence: result.confidence,
          uncertain: result.uncertainty.is_uncertain,
          thumbnail: await makeThumbnail(image.blob),
        });
      } catch (error) {
        if (controller.signal.aborted) return;
        const message =
          error instanceof ApiError ? error.message : "Something went wrong. Please try again.";
        setState({ step: "selected", image, error: message });
      }
    },
    [whenReady],
  );

  return { state, select, analyse, reset };
}

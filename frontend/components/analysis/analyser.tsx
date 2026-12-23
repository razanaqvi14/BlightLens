"use client";

import { Trash2 } from "lucide-react";
import { useEffect, useRef } from "react";
import { Dropzone } from "@/components/analysis/dropzone";
import { HistoryList } from "@/components/analysis/history-list";
import { ResultView } from "@/components/analysis/result-view";
import { StatusNote } from "@/components/analysis/status-note";
import { Button } from "@/components/ui/button";
import { useAnalysis, type AnalysisState } from "@/hooks/use-analysis";
import { useBackendStatus } from "@/hooks/use-backend-status";

const TIPS = [
  "One leaf on a plain surface",
  "Leaf fills most of the central square",
  "Soft daylight, no flash or hard shadow",
  "Spots in focus",
];

function progressText(state: AnalysisState): string {
  if (state.step === "waking") return "Waiting for the analysis server";
  if (state.step === "uploading") return `Uploading, ${Math.round(state.progress * 100)}%`;
  if (state.step === "analysing") return "Analysing the leaf";
  return "";
}

export function Analyser() {
  const { status, whenReady, retry } = useBackendStatus();
  const { state, select, analyse, reset } = useAnalysis(whenReady);
  const busy = ["waking", "uploading", "analysing"].includes(state.step);

  // Sample buttons sit below the photo area, so bring a new photo into view.
  const workspace = useRef<HTMLDivElement>(null);
  const selected = state.image?.previewUrl;
  useEffect(() => {
    if (selected) workspace.current?.scrollIntoView({ block: "nearest" });
  }, [selected]);

  if (state.step === "done") {
    return (
      <>
        <ResultView image={state.image} result={state.result} onReset={reset} />
        <HistoryList />
      </>
    );
  }

  return (
    <>
      <div className="grid gap-10 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] lg:gap-16">
        <div>
          {!state.image ? (
            <Dropzone onSelect={select} reading={state.step === "reading"} error={state.error} />
          ) : (
            <div
              ref={workspace}
              className="grid scroll-mt-28 gap-8 sm:grid-cols-2"
              aria-busy={busy}
            >
              <div>
                <div className="mounted aspect-square bg-mist">
                  <div className="absolute inset-0 overflow-hidden">
                    <img
                      src={state.image.previewUrl}
                      alt="Preview of the part of your photo that will be analysed"
                      className="size-full object-cover"
                    />
                    {state.step === "analysing" && (
                      <div className="absolute inset-x-0 top-0 h-1/4 scan-line bg-linear-to-b from-plum/0 via-plum/50 to-plum/0" />
                    )}
                  </div>
                </div>
                <p className="mt-4 text-[0.95rem] text-ink-soft">
                  {state.image.width === state.image.height
                    ? "The whole photo will be analysed."
                    : "Only this central square will be analysed."}
                </p>
              </div>
              <div className="flex flex-col justify-center">
                <p className="font-display text-2xl">{busy ? "One moment" : "Ready to analyse"}</p>
                <p className="mt-2 break-words text-ink-soft">
                  {state.image.name}
                  {state.image.shrunk && " (reduced in your browser for a faster upload)"}
                </p>
                {state.error && (
                  <p
                    role="alert"
                    className="mt-4 rounded-md bg-clay-wash px-4 py-3 font-medium text-clay"
                  >
                    {state.error}
                  </p>
                )}
                <p role="status" className="mt-4 min-h-7 font-semibold">
                  {progressText(state)}
                </p>
                {busy && (
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-mist" aria-hidden>
                    <div
                      className="h-full rounded-full bg-leaf transition-[width]"
                      style={{
                        width:
                          state.step === "uploading"
                            ? `${state.progress * 100}%`
                            : state.step === "analysing"
                              ? "100%"
                              : "4%",
                      }}
                    />
                  </div>
                )}
                <div className="mt-6 flex flex-wrap gap-3">
                  {busy ? (
                    <Button variant="outline" onClick={reset}>
                      Cancel
                    </Button>
                  ) : (
                    <>
                      <Button size="lg" onClick={() => analyse(state.image)}>
                        {state.error ? "Try again" : "Analyse this leaf"}
                      </Button>
                      <Button size="lg" variant="outline" onClick={reset}>
                        <Trash2 aria-hidden /> Remove photo
                      </Button>
                    </>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
        <aside>
          <StatusNote status={status} onRetry={retry} />
          <h2 className="mt-6 text-xl">For a reliable result</h2>
          <ul className="mt-3 list-disc space-y-1.5 pl-5 marker:text-leaf">
            {TIPS.map((tip) => (
              <li key={tip}>{tip}</li>
            ))}
          </ul>
          <p className="mt-6 text-[0.95rem] text-ink-soft">
            Your photo is analysed in memory and not stored. The model knows only early blight, late
            blight and healthy potato leaves.
          </p>
        </aside>
      </div>
      <HistoryList />
    </>
  );
}

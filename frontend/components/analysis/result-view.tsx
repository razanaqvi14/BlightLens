"use client";

import { Printer, RotateCcw, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef } from "react";
import { FeedbackForm } from "@/components/analysis/feedback-form";
import { ProbabilityBars } from "@/components/analysis/probability-bars";
import { HeatmapView } from "@/components/heatmap-view";
import { Button } from "@/components/ui/button";
import type { Prediction } from "@/lib/api";
import { CONDITIONS } from "@/lib/diseases";
import type { PreparedImage } from "@/lib/image";
import { percent, score } from "@/lib/utils";

export function ResultView({
  image,
  result,
  onReset,
}: {
  image: PreparedImage;
  result: Prediction;
  onReset: () => void;
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus(), []);

  const condition = CONDITIONS[result.predicted_class];
  const { is_uncertain: uncertain, threshold, message } = result.uncertainty;
  const facts = [
    ["Model version", result.model.version],
    ["Inference time", `${result.timing.inference_ms.toFixed(0)} ms`],
    ["Total processing", `${result.timing.total_ms.toFixed(0)} ms`],
    ["Photo", `${image.width} × ${image.height} px`],
    ["Analysed at", `${result.image.analysed_size} × ${result.image.analysed_size} px`],
    ["Date", new Date(result.created_at).toLocaleString()],
  ];

  return (
    <article>
      <div className="grid gap-10 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:gap-16">
        <figure>
          <HeatmapView
            photo={image.previewUrl}
            heatmap={result.heatmap}
            alt="The part of your photo that was analysed"
          />
          <figcaption className="mt-3 text-[0.95rem] text-ink-soft">
            {result.heatmap
              ? "Darker areas influenced this result more (Grad-CAM). The heatmap shows where the model looked. It does not prove that disease is there."
              : "No area of the photo clearly supported this result, so there is no heatmap."}
          </figcaption>
        </figure>

        <div>
          <p className="text-ink-soft">{uncertain ? "Result" : "The model's best match"}</p>
          <h2
            ref={heading}
            tabIndex={-1}
            data-testid="verdict"
            className="mt-1 text-4xl text-forest outline-none md:text-5xl"
          >
            {uncertain ? "Not sure" : result.display_name}
          </h2>
          <p className="mt-3 text-lg">
            {uncertain ? (
              message
            ) : (
              <>
                Confidence score <strong>{score(result.confidence)}</strong>. {condition.short}
              </>
            )}
          </p>

          {result.warnings.length > 0 && (
            <ul
              className="mt-6 space-y-2 rounded-md bg-ochre-wash px-4 py-3"
              aria-label="Photo warnings"
            >
              {result.warnings.map(({ code, message: text }) => (
                <li key={code} className="flex gap-3">
                  <TriangleAlert className="mt-1 size-5 shrink-0 text-ochre" aria-hidden />
                  {text}
                </li>
              ))}
            </ul>
          )}

          <h3 className="mt-9 text-xl">All three classes</h3>
          <div className="mt-4">
            <ProbabilityBars result={result} />
          </div>
          <p className="mt-4 text-[0.95rem] text-ink-soft">
            Scores compare the three classes with each other. They are not the chance that the plant
            is sick. Below {percent(threshold, 0)} the model counts as unsure.
          </p>

          <div className="no-print mt-8 flex flex-wrap gap-3">
            <Button onClick={onReset}>
              <RotateCcw aria-hidden /> Analyse another leaf
            </Button>
            <Button variant="outline" onClick={() => window.print()}>
              <Printer aria-hidden /> Print or save report
            </Button>
          </div>
        </div>
      </div>

      <section className="mt-14 border-t border-line pt-10">
        <h3 className="text-2xl md:text-3xl">
          {uncertain ? `Closest match: ${condition.name}` : `About ${condition.name.toLowerCase()}`}
        </h3>
        <p className="mt-3 max-w-3xl">{condition.summary}</p>
        <div className="mt-8 grid gap-10 md:grid-cols-2">
          {[
            ["Compare with your plant", condition.symptoms],
            ["General good practice", condition.management],
          ].map(([title, items]) => (
            <div key={title as string}>
              <h4 className="font-semibold">{title as string}</h4>
              <ul className="mt-3 list-disc space-y-2 pl-5 marker:text-leaf">
                {(items as string[]).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <p className="mt-8 max-w-3xl rounded-md bg-mist px-4 py-3">
          This is an educational estimate, not a diagnosis. Please confirm it with an agricultural
          specialist before you treat or destroy plants.
        </p>
        <Link
          href={`/diseases/${condition.slug}/`}
          className="no-print mt-5 inline-block py-2 prose-link"
        >
          Read the full page about {condition.name.toLowerCase()}
          {condition.key === "healthy" && " leaves"}
        </Link>
      </section>

      <section className="mt-10 grid gap-10 border-t border-line pt-10 md:grid-cols-2">
        <div className="no-print">
          <h3 className="mb-5 text-2xl">Your feedback</h3>
          <FeedbackForm predictionId={result.prediction_id} />
        </div>
        <div>
          <h3 className="text-2xl">Technical details</h3>
          <dl className="mt-4">
            {facts.map(([term, value]) => (
              <div key={term} className="flex justify-between gap-6 border-b border-line py-2.5">
                <dt className="text-ink-soft">{term}</dt>
                <dd className="text-right tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
          <Link href="/model/" className="no-print mt-4 inline-block py-2 prose-link">
            How this model was tested
          </Link>
        </div>
      </section>
    </article>
  );
}

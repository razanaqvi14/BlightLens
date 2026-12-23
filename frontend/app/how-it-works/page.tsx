import Link from "next/link";
import { HeatmapView } from "@/components/heatmap-view";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { model } from "@/lib/model";
import { sampleFor } from "@/lib/samples";
import { pageMetadata } from "@/lib/site";
import { percent } from "@/lib/utils";

export const metadata = pageMetadata(
  "How AI potato disease classification works",
  "From leaf photo to result: how BlightLens prepares the image, compares three classes, draws a heatmap and decides when it is not sure.",
  "/how-it-works/",
);

export default function HowItWorksPage() {
  const sample = sampleFor("early_blight");
  const steps = [
    {
      title: "Your browser checks the photo",
      text: "It confirms that the file is a readable image and shrinks very large photos before the upload. That saves mobile data.",
    },
    {
      title: "The server prepares it",
      text: "The server checks the file again, turns it upright, and cuts out the central square. Everything happens in memory. Nothing is written to a disk.",
    },
    {
      title: "The network scores three classes",
      text: `Layers of small filters respond to edges, then textures, then patterns such as rings and dark patches. The last layer turns them into three scores. The network has ${model.artifact.parameters.toLocaleString("en")} adjustable values, which is small for this kind of task.`,
    },
    {
      title: "A heatmap shows where it looked",
      text: "Grad-CAM traces the winning score back to the image. If the marked area lies on the background instead of the leaf, be sceptical.",
    },
    {
      title: "Weak results are marked",
      text: `If the best score is below ${percent(model.uncertainty.threshold, 0)}, you see “Not sure” instead of a disease name. The server also warns about dark, bright, tiny or leafless photos.`,
    },
  ];
  return (
    <>
      <PageHeader title="How it works">
        <p>What happens between your photo and the result, without the jargon.</p>
      </PageHeader>
      <div className="shell grid gap-14 lg:grid-cols-[minmax(0,7fr)_minmax(0,4fr)] lg:gap-20">
        <ol className="space-y-11">
          {steps.map(({ title, text }, index) => (
            <li key={title} className="grid grid-cols-[2.5rem_1fr] gap-4">
              <span className="font-display text-3xl text-ochre" aria-hidden>
                {index + 1}
              </span>
              <div>
                <h2 className="text-2xl text-forest">{title}</h2>
                <p className="mt-2 max-w-xl text-lg">{text}</p>
              </div>
            </li>
          ))}
        </ol>
        <aside className="lg:sticky lg:top-28 lg:self-start">
          <figure className="border border-line bg-surface p-5">
            <HeatmapView
              photo={sample.src}
              heatmap={sample.heatmap}
              alt="Potato leaf with early blight, with the areas that influenced the model marked"
            />
            <figcaption className="mt-2 text-[0.95rem] text-ink-soft">
              Early blight on a test leaf. Darker areas counted more.
            </figcaption>
          </figure>
        </aside>
      </div>
      <div className="shell mt-16 flex flex-wrap gap-3">
        <Button asChild size="lg">
          <Link href="/analyze/">Analyse a leaf</Link>
        </Button>
        <Button asChild size="lg" variant="outline">
          <Link href="/model/">See the test results</Link>
        </Button>
      </div>
    </>
  );
}

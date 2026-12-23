import { ArrowRight } from "lucide-react";
import Link from "next/link";
import { FaqList } from "@/components/faq-list";
import { HeatmapView } from "@/components/heatmap-view";
import { JsonLd } from "@/components/json-ld";
import { Button } from "@/components/ui/button";
import { CONDITION_LIST } from "@/lib/diseases";
import { FAQ } from "@/lib/faq";
import { model } from "@/lib/model";
import { sampleFor } from "@/lib/samples";
import { pageMetadata, SITE_NAME, SITE_URL } from "@/lib/site";
import { percent, score } from "@/lib/utils";

export const metadata = {
  ...pageMetadata(
    "BlightLens: AI potato leaf disease detection",
    "Photograph a potato leaf and check it for early blight or late blight. See the scores, where the model looked, and how accurate it really is.",
    "/",
  ),
  title: { absolute: "BlightLens: AI potato leaf disease detection" },
};

const STEPS = [
  {
    title: "Photograph one leaf",
    text: "Use your phone or upload a photo. The central square is what the model will see.",
  },
  {
    title: "A neural network compares it",
    text: `A small convolutional network, trained on ${model.data.images.train.toLocaleString("en")} labelled leaf photos, scores the three classes.`,
  },
  {
    title: "Read the evidence",
    text: "You get every score, a heatmap of the areas that mattered, and a plain warning when the model is unsure.",
  },
];

export default function HomePage() {
  const sample = sampleFor("late_blight");
  const testImages = model.data.images.test;
  return (
    <>
      <JsonLd
        data={{
          "@type": "WebApplication",
          name: SITE_NAME,
          url: SITE_URL,
          applicationCategory: "EducationalApplication",
          operatingSystem: "Any",
          description: "AI-powered potato leaf disease classification with visual explanations.",
          offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
        }}
      />

      <section className="shell grid items-center gap-12 pt-10 pb-20 md:pt-16 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)] lg:gap-20">
        <div>
          <h1 className="text-[2.7rem] leading-[1.06] text-forest md:text-6xl">
            Spot potato blight while there is time to act
          </h1>
          <p className="mt-6 max-w-xl text-xl text-ink-soft">
            Take a photo of a potato leaf. BlightLens checks it for early and late blight, shows
            where it looked, and says so when it is not sure.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Button asChild size="lg">
              <Link href="/analyze/">
                Analyse a leaf <ArrowRight aria-hidden />
              </Link>
            </Button>
            <Button asChild size="lg" variant="quiet" className="max-sm:px-0">
              <Link href="/model/">See how it was tested</Link>
            </Button>
          </div>
          <p className="mt-6 text-ink-soft">Free, without an account. Photos are not stored.</p>
        </div>

        <figure className="border border-line bg-surface p-5 sm:p-7">
          <HeatmapView
            photo={sample.src}
            heatmap={sample.heatmap}
            alt="Potato leaf with late blight, with the areas that influenced the model marked"
          />
          <figcaption className="mt-4 grid grid-cols-[1fr_auto] gap-x-6 gap-y-1 border-t border-line pt-4">
            <span className="font-display text-xl">Late blight</span>
            <span className="font-display text-xl">{score(sample.confidence)}</span>
            <span className="col-span-2 text-[0.95rem] text-ink-soft">
              A real result for a test leaf the model never saw in training. Move the slider to
              compare the photo with the heatmap.
            </span>
          </figcaption>
        </figure>
      </section>

      <section className="bg-forest text-[#e4ecdf]">
        <div className="shell grid gap-10 py-18 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:gap-20">
          <h2 className="text-3xl text-surface md:text-[2.6rem]">From photo to evidence</h2>
          <ol className="space-y-9">
            {STEPS.map(({ title, text }, index) => (
              <li key={title} className="grid grid-cols-[2.5rem_1fr] gap-4">
                <span className="font-display text-3xl text-[#f3b63a]" aria-hidden>
                  {index + 1}
                </span>
                <div>
                  <h3 className="text-2xl text-surface">{title}</h3>
                  <p className="mt-2 max-w-xl">{text}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="shell py-20 md:py-24">
        <h2 className="max-w-2xl text-3xl text-forest md:text-[2.6rem]">
          Two diseases, and what healthy looks like
        </h2>
        <p className="mt-4 max-w-2xl text-lg text-ink-soft">
          These three classes are all the model knows. Other diseases, pests and plants are outside
          its reach.
        </p>
        <ul className="mt-10 grid gap-x-8 gap-y-12 md:grid-cols-3">
          {CONDITION_LIST.map(({ key, slug, name, short }) => (
            <li key={key}>
              <Link href={`/diseases/${slug}/`} className="group block">
                <div className="mounted">
                  <img
                    src={sampleFor(key).src}
                    alt={
                      key === "healthy"
                        ? "Healthy potato leaf"
                        : `Potato leaf with ${name.toLowerCase()}`
                    }
                    width={256}
                    height={256}
                    loading="lazy"
                    className="aspect-square w-full object-cover"
                  />
                </div>
                <h3 className="mt-5 text-2xl underline-offset-4 group-hover:underline">{name}</h3>
                <p className="mt-2 text-ink-soft">{short}</p>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section className="border-y border-line">
        <div className="shell grid gap-12 py-20 lg:grid-cols-2 lg:gap-20">
          <div>
            <h2 className="text-3xl text-forest md:text-[2.6rem]">A model you can check</h2>
            <p className="mt-4 text-lg text-ink-soft">
              The public dataset holds several photos of each leaf. Split at random, a model is
              tested on leaves it already knows. We kept all photos of a leaf together, so the test
              leaves were truly new.
            </p>
            <Link href="/model/" className="mt-5 inline-block py-2 text-lg prose-link">
              Read the full test report
            </Link>
          </div>
          <dl className="grid content-center gap-y-6">
            {[
              [percent(model.metrics.accuracy), `correct on ${testImages} photos of unseen leaves`],
              [percent(model.metrics.macro_f1), "macro F1, which counts all three classes equally"],
              [
                percent(model.shortcut_test.new_background_accuracy),
                `correct when we swap the background, against ${percent(model.original_model.shortcut_test.new_background_accuracy)} for our first model`,
              ],
            ].map(([value, text]) => (
              <div key={text} className="grid grid-cols-[8.5rem_1fr] items-baseline gap-5">
                <dt className="order-2 text-ink-soft">{text}</dt>
                <dd className="order-1 text-4xl font-semibold text-forest">{value}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section className="shell grid gap-10 py-20 lg:grid-cols-[minmax(0,4fr)_minmax(0,7fr)] lg:gap-20">
        <h2 className="text-3xl text-forest md:text-[2.6rem]">Why an early look matters</h2>
        <div className="max-w-2xl space-y-5 text-lg">
          <p>
            Early and late blight need different responses. Early blight builds up slowly on older
            leaves. Late blight can spread through a wet field within days and also destroys tubers.
          </p>
          <p>
            Telling them apart early gives a grower time to inspect more plants, call a specialist
            and protect neighbouring rows. BlightLens helps with that first look. The decision stays
            with people who can see the whole field.
          </p>
          <Link href="/diseases/" className="inline-block py-2 prose-link">
            Compare the two diseases
          </Link>
        </div>
      </section>

      <section className="shell grid gap-10 pb-20 lg:grid-cols-[minmax(0,4fr)_minmax(0,7fr)] lg:gap-20">
        <div>
          <h2 className="text-3xl text-forest md:text-[2.6rem]">Common questions</h2>
          <Link href="/faq/" className="mt-4 inline-block py-2 prose-link">
            All questions
          </Link>
        </div>
        <FaqList items={FAQ.slice(0, 4)} />
      </section>
    </>
  );
}

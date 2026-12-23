import type { ReactNode } from "react";
import { ConfusionMatrix } from "@/components/charts/confusion-matrix";
import { TrainingChart } from "@/components/charts/training-chart";
import { PageHeader } from "@/components/page-header";
import { CLASS_KEYS, model } from "@/lib/model";
import { pageMetadata, REPO_URL } from "@/lib/site";
import { percent } from "@/lib/utils";

export const metadata = pageMetadata(
  "How the model works and how it was tested",
  "Architecture, training data, preprocessing, held-out test results, confusion matrix, robustness checks and known limits of the BlightLens leaf classifier.",
  "/model/",
);

const { metrics, uncertainty, data, artifact, latency } = model;
const [low = 0, high = 0] = metrics.accuracy_95ci_image_level;

const ROBUSTNESS: Record<keyof typeof model.robustness_test_accuracy, string> = {
  darker_40pct: "Photo 40% darker",
  brighter_40pct: "Photo 40% brighter",
  gaussian_blur_r2: "Blurred",
  rotated_90: "Rotated by 90°",
  leaf_60pct_of_frame: "Leaf fills only 60% of the frame",
};

const SHORTCUT = [
  {
    key: "new_background_accuracy",
    label: "Correct with a new background",
    note: "Higher is better. The leaf is the same, only the table changes.",
  },
  {
    key: "leaf_removed_accuracy",
    label: "Correct with the leaf painted out",
    note: `Near ${percent(model.shortcut_test.majority_class_share, 0)} is good. Always naming the largest class gives that value.`,
  },
  {
    key: "heatmap_share_on_leaf",
    label: "Heatmap weight on the leaf",
    note: `Higher is better. Leaves cover ${percent(model.shortcut_test.leaf_share_of_image, 0)} of these photos.`,
  },
] as const;

function Section({
  title,
  intro,
  children,
}: {
  title: string;
  intro?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="shell grid gap-8 border-t border-line py-14 lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)] lg:gap-16">
      <div>
        <h2 className="text-3xl text-forest">{title}</h2>
        {intro && <div className="mt-4 space-y-3 text-ink-soft">{intro}</div>}
      </div>
      <div className="min-w-0">{children}</div>
    </section>
  );
}

function Facts({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl>
      {items.map(([term, value]) => (
        <div
          key={term}
          className="grid gap-x-6 border-b border-line py-3 first:pt-0 sm:grid-cols-[13rem_1fr]"
        >
          <dt className="font-semibold">{term}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export default function ModelPage() {
  const robustness = Object.entries(ROBUSTNESS) as [keyof typeof ROBUSTNESS, string][];
  return (
    <>
      <PageHeader title="The model, its tests and its limits">
        <p>
          Every number on this page comes from a file that the evaluation script writes. The same
          file is served by the API, so you can check that the page and the model match.
        </p>
      </PageHeader>

      <Section
        title="Test results"
        intro={
          <>
            <p>
              Measured on {data.images.test} photos of {data.leaves.test} leaves. No photo of these
              leaves was used for training or tuning.
            </p>
            <p>
              The interval treats photos as independent. Photos of one leaf are similar, so the true
              uncertainty is somewhat larger.
            </p>
          </>
        }
      >
        <p className="text-6xl font-semibold text-forest">{percent(metrics.accuracy)}</p>
        <p className="mt-2">
          accuracy, with a 95% interval from {percent(low)} to {percent(high)}
        </p>
        <div
          className="mt-8 overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Results per class"
        >
          <table className="w-full min-w-md text-left tabular-nums">
            <thead>
              <tr className="border-b border-line-strong">
                {["Class", "Precision", "Recall", "F1", "Photos"].map((heading) => (
                  <th key={heading} scope="col" className="py-2.5 pr-4 font-semibold">
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {CLASS_KEYS.map((key) => {
                const row = metrics.per_class[key];
                return (
                  <tr key={key} className="border-b border-line">
                    <th scope="row" className="py-2.5 pr-4 font-normal">
                      {model.display_names[key]}
                    </th>
                    <td>{percent(row.precision)}</td>
                    <td>{percent(row.recall)}</td>
                    <td>{percent(row.f1)}</td>
                    <td>{row.support}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="mt-4 text-ink-soft">
          Precision: of the photos given this label, how many were right. Recall: of the photos that
          truly belong to the class, how many were found.
        </p>
      </Section>

      <Section title="Where it goes wrong" intro={<p>Correct answers are on the diagonal.</p>}>
        <ConfusionMatrix />
      </Section>

      <Section
        title="Leaf or background?"
        intro={
          <>
            <p>
              Photos of one class were often taken on the same table. A model can cheat by
              recognising the table instead of the disease.
            </p>
            <p>
              Our first model did. This one was trained with swapped backgrounds, and we test both
              the same way.
            </p>
          </>
        }
      >
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Background test">
          <table className="w-full min-w-md text-left tabular-nums">
            <thead>
              <tr className="border-b border-line-strong">
                {["Test", "First model (2024)", `This model (${model.version})`].map((heading) => (
                  <th key={heading} scope="col" className="py-2.5 pr-4 font-semibold">
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {SHORTCUT.map(({ key, label, note }) => (
                <tr key={key} className="border-b border-line align-top">
                  <th scope="row" className="py-3 pr-6 font-normal">
                    {label}
                    <span className="block text-[0.95rem] text-ink-soft">{note}</span>
                  </th>
                  <td className="py-3">{percent(model.original_model.shortcut_test[key])}</td>
                  <td className="py-3 font-semibold">{percent(model.shortcut_test[key])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-4 text-ink-soft">
          The first model may have seen some of these photos in training, which works in its favour.
        </p>
      </Section>

      <Section
        title="Harder photos"
        intro={
          <p>
            The same test photos, changed on purpose. This hints at what happens outside a
            laboratory. It does not replace a test with field photos.
          </p>
        }
      >
        <ul className="space-y-5">
          {robustness.map(([key, label]) => {
            const value = model.robustness_test_accuracy[key];
            return (
              <li key={key}>
                <div className="flex justify-between gap-4">
                  <span>{label}</span>
                  <span className="font-semibold tabular-nums">{percent(value)}</span>
                </div>
                <div className="mt-1.5 h-3 bg-mist" aria-hidden>
                  <div
                    className="h-full rounded-r-sm bg-leaf"
                    style={{ width: `${value * 100}%` }}
                  />
                </div>
              </li>
            );
          })}
        </ul>
      </Section>

      <Section
        title="When it says “not sure”"
        intro={
          <p>
            The limit was chosen on validation photos, not on the test photos and not by feeling.
          </p>
        }
      >
        <Facts
          items={[
            ["Limit", `A confidence score below ${percent(uncertainty.threshold, 0)}`],
            ["How it was chosen", `The ${uncertainty.rule}.`],
            [
              "On the test photos",
              `${percent(uncertainty.test.coverage)} of photos got a clear answer, and ${percent(uncertainty.test.accepted_accuracy)} of those were right. Of ${uncertainty.test.errors} wrong answers, ${uncertainty.test.errors_flagged_uncertain} were marked as unsure.`,
            ],
            [
              "Calibration error",
              `${percent(metrics.expected_calibration_error)} on average between score and actual accuracy. This holds for photos like the test photos only.`,
            ],
          ]}
        />
      </Section>

      <Section title="Architecture">
        <Facts
          items={[
            ["Type", "Convolutional neural network, trained from scratch"],
            [
              "Layers",
              "Five convolutions with batch normalisation, global average pooling, dropout, softmax",
            ],
            ["Parameters", artifact.parameters.toLocaleString("en")],
            ["Trained with", "TensorFlow and Keras"],
            ["Runs with", `ONNX Runtime on a CPU, ${(artifact.bytes / 1e6).toFixed(1)} MB file`],
            [
              "Speed",
              `${latency.prediction_median_ms.toFixed(0)} ms per photo, ${latency.with_gradcam_median_ms.toFixed(0)} ms with heatmap (${latency.environment})`,
            ],
            ["Version", model.version],
          ]}
        />
      </Section>

      <Section title="Training" intro={<p>Move over the chart to read single epochs.</p>}>
        <TrainingChart train={model.history.accuracy} val={model.history.val_accuracy} />
        <p className="mt-4 text-ink-soft">
          Training accuracy can be lower than validation accuracy, because training photos are
          rotated, zoomed and re-lit at random and dropout is active.
        </p>
      </Section>

      <Section title="Data">
        <Facts
          items={[
            [
              "Source",
              <>
                PlantVillage, by Mohanty, Hughes and Salathé (2016),{" "}
                <a className="prose-link" href="https://doi.org/10.3389/fpls.2016.01419">
                  doi:10.3389/fpls.2016.01419
                </a>
                , licensed CC BY-SA 3.0
              </>,
            ],
            [
              "Photos",
              `${data.images.train.toLocaleString("en")} for training, ${data.images.val} for validation, ${data.images.test} for testing`,
            ],
            [
              "Leaves",
              `${data.leaves.train + data.leaves.val + data.leaves.test} in total. All photos of one leaf stay in one group.`,
            ],
            ["Imbalance", "Only 152 photos show healthy leaves, against 1,000 for each disease."],
          ]}
        />
      </Section>

      <Section title="From photo to prediction">
        <ol className="list-decimal space-y-3 pl-5 marker:font-semibold marker:text-leaf">
          <li>The photo is turned upright and its central square is cut out.</li>
          <li>The square is reduced to 256 × 256 pixels, the size of the training photos.</li>
          <li>
            It is resized to 180 × 180 pixels with the same method as in training. Colours stay in
            RGB order from 0 to 255. The network scales them itself.
          </li>
          <li>The network returns one score per class. The three scores add up to 100%.</li>
          <li>
            Grad-CAM works backwards from the winning class and marks the areas that raised its
            score.
          </li>
        </ol>
      </Section>

      <Section title="Known limits">
        <ul className="list-disc space-y-3 pl-5 marker:text-clay">
          <li>
            The training photos show single leaves on a plain background in even light. Photos of
            whole plants in a field are different, and accuracy will be lower.
          </li>
          <li>
            It knows three classes. It cannot say “something else”, so other diseases, pests and
            plants get a wrong label.
          </li>
          <li>
            There are few healthy leaves in the data, so results for that class are less certain.
          </li>
          <li>
            Swapped backgrounds in training are computer-generated. They reduce the background
            problem but do not replace real field photos.
          </li>
          <li>Very early infections without visible signs cannot be seen in a photo.</li>
        </ul>
        <p className="mt-6">
          The full model card, scripts and the original model are in the{" "}
          <a href={REPO_URL} className="prose-link">
            project repository
          </a>
          .
        </p>
      </Section>
    </>
  );
}

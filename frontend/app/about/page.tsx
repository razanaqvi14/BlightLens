import Link from "next/link";
import { PageHeader } from "@/components/page-header";
import { pageMetadata, REPO_URL } from "@/lib/site";

export const metadata = pageMetadata(
  "About the project",
  "Why BlightLens exists, how it grew out of the Potato Leaf Health Assessment System, and what it can and cannot do for potato growers.",
  "/about/",
);

export default function AboutPage() {
  return (
    <>
      <PageHeader title="About the project">
        <p>An open project about recognising potato leaf diseases early and honestly.</p>
      </PageHeader>
      <div className="shell">
        <div className="max-w-2xl space-y-12 text-lg [&_h2]:text-3xl [&_h2]:text-forest [&_p]:mt-4">
          <section>
            <h2>The problem</h2>
            <p>
              Potato growers lose part of their harvest to disease every year. Two of the most
              common leaf diseases are early blight, caused by a fungus, and late blight, caused by
              a water mould. They need different treatment, so it matters which one it is and how
              early it is noticed.
            </p>
          </section>
          <section>
            <h2>Where it started</h2>
            <p>
              The project began in 2024 as the Potato Leaf Health Assessment System, a small web app
              around a neural network. BlightLens keeps that idea and the original model file, and
              rebuilds the parts around it: data handling, testing, explanations, the server and
              this website.
            </p>
            <p>
              Rebuilding it brought up something important. The original accuracy could not be
              confirmed, because nobody had recorded which photos were used for training. The{" "}
              <Link href="/model/" className="prose-link">
                new test report
              </Link>{" "}
              starts from leaves the model has never seen.
            </p>
            <p>
              It also showed that the first model partly recognised the table under the leaf instead
              of the disease. The model behind BlightLens was therefore trained again, with changing
              backgrounds.
            </p>
          </section>
          <section>
            <h2>What it is not</h2>
            <p>
              BlightLens is an educational tool and an engineering project. It is not a diagnostic
              service and was not tested in fields. Please ask an agricultural extension service or
              a plant laboratory before you make decisions about a crop.
            </p>
          </section>
          <section>
            <h2>Open source</h2>
            <p>
              The code, the training scripts, the model and the test reports are available{" "}
              <a href={REPO_URL} className="prose-link">
                on GitHub
              </a>
              .
            </p>
          </section>
        </div>
      </div>
    </>
  );
}

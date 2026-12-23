import Link from "next/link";
import { notFound } from "next/navigation";
import { HeatmapView } from "@/components/heatmap-view";
import { JsonLd } from "@/components/json-ld";
import { Button } from "@/components/ui/button";
import { CONDITION_LIST } from "@/lib/diseases";
import { sampleFor } from "@/lib/samples";
import { pageMetadata, SITE_NAME, SITE_URL } from "@/lib/site";
import { score } from "@/lib/utils";

type Props = { params: Promise<{ slug: string }> };

export const dynamicParams = false;
export const generateStaticParams = () => CONDITION_LIST.map(({ slug }) => ({ slug }));

const find = (slug: string) => CONDITION_LIST.find((condition) => condition.slug === slug);

export async function generateMetadata({ params }: Props) {
  const condition = find((await params).slug);
  if (!condition) return {};
  const title =
    condition.key === "healthy"
      ? "Healthy potato leaves: what to look for"
      : `Potato ${condition.name.toLowerCase()}: symptoms and management`;
  return pageMetadata(title, condition.metaDescription, `/diseases/${condition.slug}/`);
}

export default async function ConditionPage({ params }: Props) {
  const condition = find((await params).slug);
  if (!condition) notFound();
  const healthy = condition.key === "healthy";
  const sample = sampleFor(condition.key);
  const title = healthy ? "Healthy potato leaves" : `Potato ${condition.name.toLowerCase()}`;
  const url = `${SITE_URL}/diseases/${condition.slug}/`;
  const sections = [
    [healthy ? "Signs of a healthy leaf" : "Symptoms", condition.symptoms],
    [healthy ? "What keeps leaves healthy" : "Causes", condition.causes],
    [healthy ? "Keep in mind" : "Conditions that encourage it", condition.conditions],
    ["Prevention", condition.prevention],
    [healthy ? "After a healthy result" : "General management", condition.management],
  ] as const;

  return (
    <article className="shell pt-8 md:pt-12">
      <JsonLd
        data={{
          "@graph": [
            {
              "@type": "Article",
              headline: title,
              description: condition.metaDescription,
              url,
              image: `${SITE_URL}${sample.src}`,
              publisher: { "@type": "Organization", name: SITE_NAME },
            },
            {
              "@type": "BreadcrumbList",
              itemListElement: [
                {
                  "@type": "ListItem",
                  position: 1,
                  name: "Disease library",
                  item: `${SITE_URL}/diseases/`,
                },
                { "@type": "ListItem", position: 2, name: title, item: url },
              ],
            },
          ],
        }}
      />
      <nav aria-label="Breadcrumb">
        <Link href="/diseases/" className="inline-block py-2 prose-link">
          Disease library
        </Link>
      </nav>
      <div className="mt-6 grid gap-12 lg:grid-cols-[minmax(0,7fr)_minmax(0,4fr)] lg:gap-20">
        <div>
          <h1 className="text-4xl text-forest md:text-[3.4rem]">{title}</h1>
          <p className="mt-5 text-xl">{condition.summary}</p>
          {!healthy && (
            <p className="mt-4 text-ink-soft">
              <span className="font-semibold">Caused by:</span> {condition.cause}
            </p>
          )}
          <p className="mt-8 border-l-4 border-ochre bg-ochre-wash px-5 py-4 text-lg">
            {condition.look}
          </p>
          {sections.map(([heading, items]) => (
            <section key={heading} className="mt-11">
              <h2 className="text-2xl text-forest md:text-3xl">{heading}</h2>
              <ul className="mt-4 max-w-2xl list-disc space-y-2.5 pl-5 marker:text-leaf">
                {items.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
          ))}
          <section className="mt-11">
            <h2 className="text-2xl text-forest md:text-3xl">Easily confused with</h2>
            <p className="mt-4 max-w-2xl">{condition.lookalikes}</p>
          </section>
          <section className="mt-12 border-t border-line pt-6">
            <h2 className="font-sans text-base font-semibold">Sources</h2>
            <ul className="mt-2 space-y-1">
              {condition.sources.map(({ label, href }) => (
                <li key={href}>
                  <a href={href} className="inline-block py-1 prose-link">
                    {label}
                  </a>
                </li>
              ))}
            </ul>
          </section>
        </div>
        <aside className="lg:sticky lg:top-28 lg:self-start">
          <figure className="border border-line bg-surface p-5">
            <HeatmapView
              photo={sample.src}
              heatmap={sample.heatmap}
              initial={0}
              alt={
                healthy ? "Healthy potato leaf" : `Potato leaf with ${condition.name.toLowerCase()}`
              }
            />
            <figcaption className="mt-2 text-[0.95rem] text-ink-soft">
              Test leaf from the PlantVillage dataset. The model scored it{" "}
              {score(sample.confidence)} {condition.name.toLowerCase()}. Move the slider to see
              where it looked.
            </figcaption>
          </figure>
          <Button asChild size="lg" className="mt-6 w-full">
            <Link href="/analyze/">Analyse your own leaf</Link>
          </Button>
        </aside>
      </div>
    </article>
  );
}

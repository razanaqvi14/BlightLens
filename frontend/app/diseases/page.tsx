import Link from "next/link";
import { PageHeader } from "@/components/page-header";
import { CONDITION_LIST } from "@/lib/diseases";
import { sampleFor } from "@/lib/samples";
import { pageMetadata } from "@/lib/site";

export const metadata = pageMetadata(
  "Potato leaf disease library",
  "Compare potato early blight, late blight and healthy leaves side by side: spots, position on the plant, weather and speed of spread.",
  "/diseases/",
);

const ROWS = [
  ["spots", "Spots"],
  ["edges", "Edges"],
  ["where", "Where on the plant"],
  ["weather", "Favoured by"],
  ["pace", "Speed"],
] as const;

export default function DiseasesPage() {
  return (
    <>
      <PageHeader title="Potato leaf disease library">
        <p>
          Early blight and late blight sound alike but behave very differently. Compare them here,
          then open a page for details.
        </p>
      </PageHeader>
      <div className="shell">
        <div
          className="overflow-x-auto border border-line bg-surface"
          tabIndex={0}
          role="region"
          aria-label="Comparison of the three classes"
        >
          <table className="w-full min-w-160 border-collapse text-left">
            <thead>
              <tr className="align-bottom">
                <td className="w-24 p-3 md:w-40 md:p-4" />
                {CONDITION_LIST.map(({ key, slug, name }) => (
                  <th key={key} scope="col" className="p-4 font-normal">
                    <img
                      src={sampleFor(key).src}
                      alt=""
                      width={256}
                      height={256}
                      className="aspect-square w-full max-w-52 object-cover"
                    />
                    <Link
                      href={`/diseases/${slug}/`}
                      className="mt-3 inline-block py-1 font-display text-2xl prose-link"
                    >
                      {name}
                    </Link>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {ROWS.map(([field, label]) => (
                <tr key={field} className="border-t border-line align-top">
                  <th scope="row" className="p-4 font-semibold">
                    {label}
                  </th>
                  {CONDITION_LIST.map(({ key, compare }) => (
                    <td key={key} className="p-4">
                      {compare[field]}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-6 max-w-2xl text-ink-soft">
          This library is general education. Local conditions, varieties and rules differ, so check
          with an agricultural extension service before you act.
        </p>
      </div>
    </>
  );
}

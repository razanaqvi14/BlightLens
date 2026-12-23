import { FaqList } from "@/components/faq-list";
import { JsonLd } from "@/components/json-ld";
import { PageHeader } from "@/components/page-header";
import { FAQ } from "@/lib/faq";
import { pageMetadata } from "@/lib/site";

export const metadata = pageMetadata(
  "Frequently asked questions",
  "Answers about accuracy, confidence scores, photo tips, privacy and the limits of AI potato leaf disease detection with BlightLens.",
  "/faq/",
);

export default function FaqPage() {
  return (
    <>
      <JsonLd
        data={{
          "@type": "FAQPage",
          mainEntity: FAQ.map(({ question, answer }) => ({
            "@type": "Question",
            name: question,
            acceptedAnswer: { "@type": "Answer", text: answer },
          })),
        }}
      />
      <PageHeader title="Frequently asked questions">
        <p>Short answers about results, photos and privacy.</p>
      </PageHeader>
      <div className="shell">
        <div className="max-w-3xl">
          <FaqList items={FAQ} />
        </div>
      </div>
    </>
  );
}

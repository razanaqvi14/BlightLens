import { Analyser } from "@/components/analysis/analyser";
import { pageMetadata } from "@/lib/site";

export const metadata = pageMetadata(
  "Analyse a potato leaf",
  "Upload or take a photo of a potato leaf and check it for early blight or late blight. Free, no account, and your photo is not stored.",
  "/analyze/",
);

export default function AnalyzePage() {
  return (
    <div className="shell pt-10 md:pt-14">
      <h1 className="mb-8 text-4xl text-forest md:mb-10 md:text-5xl">Analyse a potato leaf</h1>
      <Analyser />
      <noscript>
        <p className="mt-6">The analysis needs JavaScript. The disease library works without it.</p>
      </noscript>
    </div>
  );
}

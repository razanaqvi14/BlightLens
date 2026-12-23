import { PageHeader } from "@/components/page-header";
import { pageMetadata, REPO_URL } from "@/lib/site";

export const metadata = pageMetadata(
  "Privacy notice",
  "BlightLens does not store your photos and needs no account. Read which anonymous result data is kept, for how long, and what stays in your browser.",
  "/privacy/",
);

export default function PrivacyPage() {
  return (
    <>
      <PageHeader title="Privacy notice">
        <p>No account, no tracking, no stored photos. Here is what happens in detail.</p>
      </PageHeader>
      <div className="shell">
        <div className="max-w-2xl space-y-11 [&_h2]:text-2xl [&_h2]:text-forest [&_li]:mt-2 [&_p]:mt-3 [&_ul]:mt-3 [&_ul]:list-disc [&_ul]:pl-5">
          <section>
            <h2>Your photo</h2>
            <p>
              The photo is sent over an encrypted connection, analysed in the server&apos;s memory
              and then discarded. It is not saved, not shared and not used for training. Location
              data inside the photo file is not read.
            </p>
          </section>
          <section>
            <h2>What the server keeps</h2>
            <p>For each analysis, it saves a record without a name, address or IP address:</p>
            <ul>
              <li>a random ID, the date and time</li>
              <li>the predicted class, the three scores and whether the model was unsure</li>
              <li>the model version and the processing time</li>
              <li>the width, height and file format of the photo</li>
            </ul>
            <p>
              These records show how the model performs. They are deleted after 180 days by default,
              the next time the service is used.
            </p>
          </section>
          <section>
            <h2>Feedback</h2>
            <p>
              Feedback is optional and only stored if you agree in the form. It consists of your
              answer and your comment, linked to the random ID. Please do not write personal details
              in the comment. Feedback is deleted together with its analysis record.
            </p>
          </section>
          <section>
            <h2>In your browser</h2>
            <p>
              The list of recent analyses and its small previews are kept in your browser&apos;s
              local storage. They are never uploaded. You can clear the list on the analysis page.
              This site sets no cookies and uses no analytics service.
            </p>
          </section>
          <section>
            <h2>Your IP address and hosting</h2>
            <p>
              To prevent abuse, the server counts requests per address for one minute. It does this
              in memory, with a scrambled form of the address. The hosting provider, Render, and the
              database provider, Neon, process technical connection data to run the service. Their
              own privacy policies apply to that.
            </p>
          </section>
          <section>
            <h2>Questions</h2>
            <p>
              Please open an issue in the{" "}
              <a className="prose-link" href={`${REPO_URL}/issues`}>
                project repository
              </a>
              . Issues are public, so leave out personal details.
            </p>
          </section>
        </div>
      </div>
    </>
  );
}

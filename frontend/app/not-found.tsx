import Link from "next/link";
import { Button } from "@/components/ui/button";

export const metadata = { title: "Page not found", robots: { index: false } };

export default function NotFound() {
  return (
    <div className="shell py-24 md:py-36">
      <h1 className="text-4xl text-forest md:text-6xl">Nothing grows here</h1>
      <p className="mt-5 max-w-lg text-xl text-ink-soft">
        This page does not exist. The address may be mistyped, or the page has moved.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <Button asChild size="lg">
          <Link href="/">Go to the homepage</Link>
        </Button>
        <Button asChild size="lg" variant="outline">
          <Link href="/analyze/">Analyse a leaf</Link>
        </Button>
      </div>
    </div>
  );
}

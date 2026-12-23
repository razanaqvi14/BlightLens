import type { MetadataRoute } from "next";
import { CONDITION_LIST } from "@/lib/diseases";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  const pages = [
    "/",
    "/analyze/",
    "/how-it-works/",
    "/diseases/",
    "/model/",
    "/faq/",
    "/about/",
    "/privacy/",
  ];
  const conditions = CONDITION_LIST.map(({ slug }) => `/diseases/${slug}/`);
  return [...pages, ...conditions].map((path) => ({ url: `${SITE_URL}${path}` }));
}

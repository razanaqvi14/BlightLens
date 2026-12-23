import type { Metadata } from "next";

export const SITE_NAME = "BlightLens";
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000").replace(
  /\/+$/,
  "",
);
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(
  /\/+$/,
  "",
);
export const REPO_URL = "https://github.com/razanaqvi14/potato-leaf-health-assessment-system";

export const NAV = [
  { href: "/how-it-works/", label: "How it works" },
  { href: "/diseases/", label: "Disease library" },
  { href: "/model/", label: "The model" },
  { href: "/faq/", label: "FAQ" },
] as const;

export function pageMetadata(title: string, description: string, path: string): Metadata {
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: {
      title,
      description,
      url: path,
      siteName: SITE_NAME,
      type: "website",
      images: [
        { url: "/og.png", width: 1200, height: 630, alt: "BlightLens potato leaf analysis" },
      ],
    },
    twitter: { card: "summary_large_image", title, description, images: ["/og.png"] },
  };
}

import Link from "next/link";
import { LogoMark } from "@/components/logo";
import { CONDITION_LIST } from "@/lib/diseases";
import { REPO_URL } from "@/lib/site";

const COLUMNS = [
  {
    title: "Product",
    links: [
      { href: "/analyze/", label: "Analyse a leaf" },
      { href: "/how-it-works/", label: "How it works" },
      { href: "/model/", label: "The model" },
      { href: "/faq/", label: "FAQ" },
    ],
  },
  {
    title: "Disease library",
    links: CONDITION_LIST.map(({ slug, name }) => ({
      href: `/diseases/${slug}/`,
      label: slug === "healthy" ? "Healthy leaves" : name,
    })),
  },
  {
    title: "Project",
    links: [
      { href: "/about/", label: "About" },
      { href: "/privacy/", label: "Privacy" },
    ],
  },
];

export function SiteFooter() {
  return (
    <footer className="no-print mt-24 bg-forest-deep text-[#dfe8dc]">
      <div className="shell grid gap-10 py-14 md:grid-cols-[1.6fr_repeat(3,1fr)]">
        <div>
          <p className="flex items-center gap-2.5 font-display text-2xl text-surface">
            <LogoMark className="size-8 text-leaf" />
            BlightLens
          </p>
          <p className="mt-4 max-w-sm">
            Potato leaf health assessment with an open, measured model. An educational tool. It does
            not replace advice from an agricultural specialist.
          </p>
        </div>
        {COLUMNS.map(({ title, links }) => (
          <nav key={title} aria-label={title}>
            <h2 className="font-sans text-base font-semibold text-surface">{title}</h2>
            <ul className="mt-2">
              {links.map(({ href, label }) => (
                <li key={href}>
                  <Link href={href} className="inline-block py-1.5 hover:underline">
                    {label}
                  </Link>
                </li>
              ))}
              {title === "Project" && (
                <li>
                  <a href={REPO_URL} className="inline-block py-1.5 hover:underline">
                    Source code
                  </a>
                </li>
              )}
            </ul>
          </nav>
        ))}
      </div>
      <div className="border-t border-white/15">
        <p className="shell py-5 text-sm">
          Leaf photos: PlantVillage dataset by Mohanty, Hughes and Salathé,{" "}
          <a className="underline" href="https://creativecommons.org/licenses/by-sa/3.0/">
            CC BY-SA 3.0
          </a>
          .
        </p>
      </div>
    </footer>
  );
}

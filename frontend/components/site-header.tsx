"use client";

import { Menu } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { NAV } from "@/lib/site";
import { cn } from "@/lib/utils";

export function SiteHeader() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const current = (href: string) => pathname.startsWith(href.slice(0, -1));

  return (
    <header className="no-print sticky top-0 z-30 border-b border-line bg-paper">
      <div className="shell flex h-18 items-center justify-between gap-4">
        <Link href="/" aria-label="BlightLens home" className="rounded-sm py-2">
          <Logo />
        </Link>
        <nav aria-label="Main" className="hidden items-center gap-1 lg:flex">
          {NAV.map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              aria-current={current(href) ? "page" : undefined}
              className={cn(
                "rounded-md px-3.5 py-2.5 underline-offset-8 hover:text-forest hover:underline",
                current(href) && "font-semibold text-forest underline decoration-2",
              )}
            >
              {label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <Button asChild size="sm" className="hidden sm:inline-flex">
            <Link href="/analyze/">Analyse a leaf</Link>
          </Button>
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button variant="quiet" size="sm" className="lg:hidden" aria-label="Open menu">
                <Menu aria-hidden />
              </Button>
            </DialogTrigger>
            <DialogContent title="Menu">
              <nav aria-label="Mobile" className="mt-4 grid">
                {NAV.map(({ href, label }) => (
                  <Link
                    key={href}
                    href={href}
                    onClick={() => setOpen(false)}
                    aria-current={current(href) ? "page" : undefined}
                    className="border-b border-line py-3.5 text-lg aria-[current=page]:font-semibold aria-[current=page]:text-forest"
                  >
                    {label}
                  </Link>
                ))}
                <Button asChild size="lg" className="mt-5">
                  <Link href="/analyze/" onClick={() => setOpen(false)}>
                    Analyse a leaf
                  </Link>
                </Button>
              </nav>
            </DialogContent>
          </Dialog>
        </div>
      </div>
    </header>
  );
}

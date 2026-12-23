import type { ReactNode } from "react";

export function PageHeader({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="shell pt-12 pb-10 md:pt-18 md:pb-14">
      <h1 className="max-w-3xl text-4xl text-forest md:text-[3.4rem]">{title}</h1>
      <div className="mt-5 max-w-2xl text-lg text-ink-soft md:text-xl">{children}</div>
    </div>
  );
}

import { Plus } from "lucide-react";

/** Native disclosure elements: keyboard and screen-reader support without any script. */
export function FaqList({ items }: { items: { question: string; answer: string }[] }) {
  return (
    <div className="border-t border-line">
      {items.map(({ question, answer }) => (
        <details key={question} className="group border-b border-line">
          <summary className="flex min-h-14 list-none items-center justify-between gap-6 py-4 text-lg font-semibold [&::-webkit-details-marker]:hidden">
            {question}
            <Plus
              className="size-5 shrink-0 text-leaf transition-transform group-open:rotate-45"
              aria-hidden
            />
          </summary>
          <p className="max-w-2xl pb-6 text-ink-soft">{answer}</p>
        </details>
      ))}
    </div>
  );
}

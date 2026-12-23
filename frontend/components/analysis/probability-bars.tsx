import type { Prediction } from "@/lib/api";
import { cn, score } from "@/lib/utils";

export function ProbabilityBars({ result }: { result: Prediction }) {
  return (
    <ul className="space-y-4">
      {result.probabilities.map(({ label, display_name, probability }, index) => (
        <li key={label}>
          <div className="flex items-baseline justify-between gap-4">
            <span className={cn(index === 0 && "font-semibold")}>{display_name}</span>
            <span className={cn("tabular-nums", index === 0 && "font-semibold")}>
              {score(probability)}
            </span>
          </div>
          <div className="mt-1.5 h-3 overflow-hidden rounded-r-sm bg-mist" aria-hidden>
            <div
              className={cn(
                "h-full bar-grow rounded-r-sm",
                index === 0 ? "bg-leaf" : "bg-[#8fae97]",
              )}
              style={{ width: `${Math.max(probability * 100, 0.4)}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

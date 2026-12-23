"use client";

import { useId, useState } from "react";
import { cn } from "@/lib/utils";

/** The analysed square with the Grad-CAM overlay and a control for its strength. */
export function HeatmapView({
  photo,
  heatmap,
  alt,
  className,
  initial = 70,
}: {
  photo: string;
  heatmap: string | null;
  alt: string;
  className?: string;
  initial?: number;
}) {
  const [strength, setStrength] = useState(initial);
  const id = useId();
  return (
    <div className={className}>
      <div className="mounted aspect-square bg-mist">
        <img src={photo} alt={alt} className="absolute inset-0 size-full object-cover" />
        {heatmap && (
          <img
            src={heatmap}
            alt=""
            data-testid="heatmap"
            className="absolute inset-0 size-full mix-blend-multiply"
            style={{ opacity: strength / 100 }}
          />
        )}
      </div>
      {heatmap && (
        <div className="mt-4 flex items-center gap-4">
          <label htmlFor={id} className="shrink-0 text-[0.95rem] font-semibold">
            Heatmap
          </label>
          <input
            id={id}
            type="range"
            min={0}
            max={100}
            step={5}
            value={strength}
            onChange={(event) => setStrength(Number(event.target.value))}
            aria-valuetext={`${strength} percent`}
            className={cn("h-11 w-full accent-plum")}
          />
        </div>
      )}
    </div>
  );
}

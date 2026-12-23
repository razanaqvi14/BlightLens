"use client";

import { Camera, ImageUp, LoaderCircle } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import { Button } from "@/components/ui/button";
import { SAMPLES } from "@/lib/samples";
import { cn } from "@/lib/utils";

const ACCEPT = "image/jpeg,image/png,image/webp";

export function Dropzone({
  onSelect,
  reading,
  error,
}: {
  onSelect: (file: File) => void;
  reading: boolean;
  error: string | null;
}) {
  const picker = useRef<HTMLInputElement>(null);
  const camera = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [sampleError, setSampleError] = useState(false);

  const drop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files[0];
    if (file) onSelect(file);
  };

  const loadSample = async (src: string, name: string) => {
    setSampleError(false);
    try {
      const response = await fetch(src);
      if (!response.ok) throw new Error("sample missing");
      onSelect(new File([await response.blob()], name, { type: "image/jpeg" }));
    } catch {
      setSampleError(true);
    }
  };

  const inputs = [
    { ref: picker, label: "Choose a leaf photo", capture: undefined },
    { ref: camera, label: "Take a leaf photo", capture: "environment" as const },
  ];
  const message = sampleError ? "The sample photo could not be loaded." : error;

  return (
    <div>
      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={drop}
        data-testid="dropzone"
        className={cn(
          "grid min-h-88 place-items-center rounded-lg border-2 border-dashed border-line-strong bg-surface p-6 text-center transition-colors",
          dragging && "border-leaf bg-mist",
        )}
      >
        <div className="max-w-md">
          {reading ? (
            <LoaderCircle className="mx-auto size-10 animate-spin text-leaf" aria-hidden />
          ) : (
            <ImageUp className="mx-auto size-10 text-leaf" strokeWidth={1.5} aria-hidden />
          )}
          <p className="mt-4 font-display text-2xl">
            {reading ? "Opening your photo" : "Drop a leaf photo here"}
          </p>
          <p className="mt-2 text-ink-soft">One potato leaf, in focus. JPEG, PNG or WebP.</p>
          <div className="mt-6 flex flex-col justify-center gap-3 sm:flex-row">
            <Button
              size="lg"
              className="hidden pointer-coarse:inline-flex"
              disabled={reading}
              onClick={() => camera.current?.click()}
            >
              <Camera aria-hidden /> Take a photo
            </Button>
            <Button
              size="lg"
              className="pointer-coarse:border pointer-coarse:border-line-strong pointer-coarse:bg-transparent pointer-coarse:text-forest"
              disabled={reading}
              onClick={() => picker.current?.click()}
            >
              Choose a photo
            </Button>
          </div>
          {inputs.map(({ ref, label, capture }) => (
            <input
              key={label}
              ref={ref}
              type="file"
              accept={ACCEPT}
              capture={capture}
              aria-label={label}
              tabIndex={-1}
              className="sr-only"
              onChange={(event) => {
                const file = event.target.files?.[0];
                // Cleared so that choosing the same file again still fires a change.
                event.target.value = "";
                if (file) onSelect(file);
              }}
            />
          ))}
        </div>
      </div>
      {message && (
        <p role="alert" className="mt-4 rounded-md bg-clay-wash px-4 py-3 font-medium text-clay">
          {message}
        </p>
      )}
      <div className="mt-8">
        <h2 className="font-sans text-base font-semibold">No leaf at hand? Try a sample.</h2>
        <ul className="mt-3 flex flex-wrap gap-3">
          {SAMPLES.map(({ key, src, name }) => (
            <li key={key}>
              <button
                type="button"
                disabled={reading}
                onClick={() => loadSample(src, `${key}.jpg`)}
                className="flex items-center gap-3 rounded-md border border-line bg-surface p-1.5 pr-4 hover:border-leaf"
              >
                <img src={src} alt="" width={52} height={52} className="size-13 rounded-sm" />
                {name}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";

/** Shown while a photo waits for the free server, which sleeps when nobody uses it. */
export function WakeProgress() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const started = Date.now();
    const timer = setInterval(() => setSeconds(Math.round((Date.now() - started) / 1000)), 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-mist" aria-hidden>
        <div className="h-full w-full rounded-full bg-leaf/60 motion-safe:animate-pulse" />
      </div>
      <p className="mt-3 text-[0.95rem] text-ink-soft">
        {seconds < 90
          ? "The free server sleeps when nobody uses it. Starting it usually takes about a minute. Your analysis then begins on its own."
          : "This is taking longer than usual. The page keeps trying for up to three minutes."}
        <span className="mt-1 block tabular-nums" aria-hidden>
          Waiting for {seconds} s
        </span>
      </p>
    </>
  );
}

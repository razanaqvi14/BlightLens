"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { isBackendReady } from "@/lib/api";

export type BackendStatus = "checking" | "waking" | "ready" | "unavailable";

const GIVE_UP_AFTER_MS = 180_000;
// Short, because a request that got stuck while the server started must not hold up the page.
const CHECK_TIMEOUT_MS = 12_000;
const PAUSE_MS = 2_000;
const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Wakes the free-tier backend as soon as the page opens and reports how that is going.
 * `whenReady` lets an analysis wait for the wake-up instead of failing.
 */
export function useBackendStatus() {
  const [status, setStatus] = useState<BackendStatus>("checking");
  const attempt = useRef<Promise<boolean> | null>(null);
  const mounted = useRef(true);

  const whenReady = useCallback((): Promise<boolean> => {
    attempt.current ??= (async () => {
      const update = (next: BackendStatus) => mounted.current && setStatus(next);
      const slow = setTimeout(() => update("waking"), 2500);
      const deadline = Date.now() + GIVE_UP_AFTER_MS;
      let ready = false;
      while (
        mounted.current &&
        !(ready = await isBackendReady(CHECK_TIMEOUT_MS)) &&
        Date.now() < deadline
      ) {
        update("waking");
        await pause(PAUSE_MS);
      }
      clearTimeout(slow);
      update(ready ? "ready" : "unavailable");
      if (!ready) attempt.current = null;
      return ready;
    })();
    return attempt.current;
  }, []);

  const retry = useCallback(() => {
    attempt.current = null;
    setStatus("checking");
    return whenReady();
  }, [whenReady]);

  useEffect(() => {
    mounted.current = true;
    void whenReady();
    return () => {
      mounted.current = false;
      attempt.current = null;
    };
  }, [whenReady]);

  return { status, whenReady, retry };
}

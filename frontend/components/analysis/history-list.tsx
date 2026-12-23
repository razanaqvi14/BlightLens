"use client";

import { useSyncExternalStore } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogClose, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { historyStore } from "@/lib/history";
import { score } from "@/lib/utils";

export function HistoryList() {
  const entries = useSyncExternalStore(
    historyStore.subscribe,
    historyStore.snapshot,
    historyStore.serverSnapshot,
  );

  return (
    <section className="no-print mt-16 border-t border-line pt-10" aria-labelledby="history">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="history" className="text-2xl">
          Recent analyses
        </h2>
        {entries.length > 0 && (
          <Dialog>
            <DialogTrigger asChild>
              <Button variant="quiet" size="sm">
                Clear list
              </Button>
            </DialogTrigger>
            <DialogContent
              title="Clear recent analyses?"
              description="This removes the list and its small previews from this browser. It cannot be undone."
            >
              <div className="mt-6 flex flex-wrap gap-3">
                <DialogClose asChild>
                  <Button onClick={historyStore.clear}>Clear list</Button>
                </DialogClose>
                <DialogClose asChild>
                  <Button variant="outline">Keep it</Button>
                </DialogClose>
              </div>
            </DialogContent>
          </Dialog>
        )}
      </div>
      {entries.length === 0 ? (
        <p className="mt-2 text-ink-soft">
          Your results will be listed here. The list stays in this browser and is never uploaded.
        </p>
      ) : (
        <ul className="mt-5 grid gap-x-8 sm:grid-cols-2 lg:grid-cols-3">
          {entries.map((entry) => (
            <li key={entry.id} className="flex items-center gap-4 border-b border-line py-3">
              {entry.thumbnail ? (
                <img
                  src={entry.thumbnail}
                  alt=""
                  width={56}
                  height={56}
                  className="size-14 rounded-sm"
                />
              ) : (
                <span className="size-14 rounded-sm bg-mist" />
              )}
              <div>
                <p className="font-semibold">
                  {entry.uncertain ? `Not sure (closest: ${entry.name.toLowerCase()})` : entry.name}
                </p>
                <p className="text-[0.95rem] text-ink-soft">
                  {score(entry.confidence)},{" "}
                  {new Date(entry.at).toLocaleString(undefined, {
                    dateStyle: "medium",
                    timeStyle: "short",
                  })}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

import { z } from "zod";

/** Recent analyses, kept only in this browser. */
const KEY = "blightlens.history.v1";
const LIMIT = 8;

const entrySchema = z.object({
  id: z.string(),
  at: z.string(),
  label: z.enum(["early_blight", "late_blight", "healthy"]),
  name: z.string(),
  confidence: z.number(),
  uncertain: z.boolean(),
  thumbnail: z.string().startsWith("data:image/jpeg").nullable(),
});
export type HistoryEntry = z.infer<typeof entrySchema>;

const EMPTY: HistoryEntry[] = [];
const listeners = new Set<() => void>();
let cache: HistoryEntry[] | null = null;

function read(): HistoryEntry[] {
  try {
    const parsed = z.array(entrySchema).safeParse(JSON.parse(localStorage.getItem(KEY) ?? "[]"));
    return parsed.success ? parsed.data : EMPTY;
  } catch {
    return EMPTY;
  }
}

function write(entries: HistoryEntry[]) {
  cache = entries;
  try {
    if (entries.length) localStorage.setItem(KEY, JSON.stringify(entries));
    else localStorage.removeItem(KEY);
  } catch {
    // Private browsing or full storage: history then lasts until the page closes.
  }
  listeners.forEach((notify) => notify());
}

export const historyStore = {
  subscribe(notify: () => void) {
    listeners.add(notify);
    return () => {
      listeners.delete(notify);
    };
  },
  snapshot: () => (cache ??= read()),
  serverSnapshot: () => EMPTY,
  add: (entry: HistoryEntry) => write([entry, ...historyStore.snapshot()].slice(0, LIMIT)),
  clear: () => write(EMPTY),
};

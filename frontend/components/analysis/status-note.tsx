import { CircleAlert, CircleCheck, LoaderCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { BackendStatus } from "@/hooks/use-backend-status";

const TEXT: Record<BackendStatus, string> = {
  checking: "Connecting to the analysis server",
  waking: "The analysis server is waking up. This can take a minute. You can choose a photo now.",
  ready: "Analysis server ready",
  unavailable: "The analysis server is not reachable at the moment.",
};

export function StatusNote({ status, onRetry }: { status: BackendStatus; onRetry: () => void }) {
  return (
    <div className="flex min-h-11 flex-wrap items-center gap-x-3 gap-y-1">
      <p role="status" className="flex items-center gap-2.5">
        {status === "ready" ? (
          <CircleCheck className="size-5 shrink-0 text-leaf" aria-hidden />
        ) : status === "unavailable" ? (
          <CircleAlert className="size-5 shrink-0 text-clay" aria-hidden />
        ) : (
          <LoaderCircle className="size-5 shrink-0 animate-spin text-ochre" aria-hidden />
        )}
        {TEXT[status]}
      </p>
      {status === "unavailable" && (
        <Button variant="outline" size="sm" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}

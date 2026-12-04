import { CheckCircle2, CircleDot, Clock3 } from "lucide-react";
import { formatDate, label } from "@/lib/format";
import type { AuditEvent } from "@/types";

export function HistoryTimeline({ events }: { events: AuditEvent[] }) {
  if (!events.length)
    return (
      <p className="text-sm text-muted-foreground">No history recorded.</p>
    );
  return (
    <ol className="space-y-0">
      {events.map((event, index) => (
        <li key={event.id} className="relative flex gap-3 pb-5 last:pb-0">
          {index < events.length - 1 && (
            <div className="absolute left-[7px] top-5 h-[calc(100%-12px)] w-px bg-border" />
          )}
          <div className="relative z-10 mt-0.5 bg-background">
            {index === events.length - 1 ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
            ) : (
              <CircleDot className="h-4 w-4 text-muted-foreground" />
            )}
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-baseline gap-x-2">
              <p className="text-xs font-medium">{label(event.event_type)}</p>
              <span className="text-[11px] text-muted-foreground">
                by {event.actor}
              </span>
            </div>
            {event.details && (
              <p className="mt-1 break-words text-xs leading-4 text-muted-foreground">
                {event.details}
              </p>
            )}
            <div className="mt-1 flex items-center gap-1 text-[10px] text-muted-foreground">
              <Clock3 className="h-3 w-3" />
              {formatDate(event.created_at)}
            </div>
          </div>
        </li>
      ))}
    </ol>
  );
}

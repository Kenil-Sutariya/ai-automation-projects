import { Inbox, LoaderCircle } from "lucide-react";
import { PriorityBadge, StatusBadge } from "@/components/status-badges";
import { formatDate, initials, senderName } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { EmailRecord } from "@/types";

interface Props {
  emails: EmailRecord[];
  selectedId: number | null;
  onSelect: (id: number) => void;
  loading: boolean;
}

export function EmailList({ emails, selectedId, onSelect, loading }: Props) {
  if (loading)
    return (
      <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
        <LoaderCircle className="mr-2 h-4 w-4 animate-spin" />
        Loading messages…
      </div>
    );
  if (!emails.length)
    return (
      <div className="flex h-full flex-col items-center justify-center px-6 text-center">
        <div className="mb-3 rounded-full bg-muted p-3">
          <Inbox className="h-5 w-5 text-muted-foreground" />
        </div>
        <p className="text-sm font-medium">No messages found</p>
        <p className="mt-1 max-w-xs text-xs leading-5 text-muted-foreground">
          Try clearing a filter or changing your search.
        </p>
      </div>
    );
  return (
    <div className="divide-y" role="list" aria-label="Email messages">
      {emails.map((email) => (
        <button
          key={email.id}
          onClick={() => onSelect(email.id)}
          className={cn(
            "w-full px-4 py-3.5 text-left transition-colors hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring",
            selectedId === email.id && "bg-accent/70",
          )}
          role="listitem"
        >
          <div className="flex gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary text-[11px] font-semibold text-secondary-foreground">
              {initials(email.sender)}
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <p className="truncate text-sm font-medium">
                  {senderName(email.sender)}
                </p>
                <time className="ml-auto shrink-0 text-[11px] text-muted-foreground">
                  {formatDate(email.received_at)}
                </time>
              </div>
              <p className="mt-0.5 truncate text-sm text-foreground/90">
                {email.subject || "(no subject)"}
              </p>
              <p className="mt-1 line-clamp-2 text-xs leading-4 text-muted-foreground">
                {email.summary || email.body || "Empty message"}
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                <PriorityBadge priority={email.priority} />
                <StatusBadge status={email.processing_status} />
              </div>
            </div>
          </div>
        </button>
      ))}
    </div>
  );
}

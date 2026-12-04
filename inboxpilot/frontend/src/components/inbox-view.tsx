import { AlertCircle, RefreshCw } from "lucide-react";
import { EmailDetail } from "@/components/email-detail";
import { EmailFilters } from "@/components/email-filters";
import { EmailList } from "@/components/email-list";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type {
  DecisionAction,
  EmailDetail as EmailDetailType,
  EmailFilters as Filters,
  EmailRecord,
} from "@/types";

interface Props {
  emails: EmailRecord[];
  detail: EmailDetailType | null;
  selectedId: number | null;
  loading: boolean;
  detailLoading: boolean;
  error: string | null;
  filters: Filters;
  decisionLoading: DecisionAction | null;
  onFilters: (filters: Filters) => void;
  onSelect: (id: number | null) => void;
  onRetry: () => void;
  onDecision: (
    action: DecisionAction,
    draft: string,
    reason: string,
  ) => Promise<void>;
}

export function InboxView(props: Props) {
  if (props.error && !props.emails.length)
    return (
      <div className="flex h-full flex-col items-center justify-center p-8 text-center">
        <div className="mb-3 rounded-full bg-destructive/10 p-3">
          <AlertCircle className="h-5 w-5 text-destructive" />
        </div>
        <p className="text-sm font-medium">Could not load the inbox</p>
        <p className="mt-1 max-w-md text-xs leading-5 text-muted-foreground">
          {props.error}
        </p>
        <Button
          variant="outline"
          size="sm"
          className="mt-4"
          onClick={props.onRetry}
        >
          <RefreshCw className="mr-2 h-3.5 w-3.5" />
          Try again
        </Button>
      </div>
    );
  return (
    <div className="flex h-full min-h-0 flex-col">
      <EmailFilters
        filters={props.filters}
        onChange={props.onFilters}
        resultCount={props.emails.length}
      />
      {props.error && (
        <div className="flex items-center gap-2 border-b bg-destructive/5 px-4 py-2 text-xs text-destructive">
          <AlertCircle className="h-3.5 w-3.5" />
          {props.error}
          <Button
            variant="ghost"
            size="sm"
            className="ml-auto h-7"
            onClick={props.onRetry}
          >
            Retry
          </Button>
        </div>
      )}
      <div className="grid min-h-0 flex-1 md:grid-cols-[minmax(300px,380px)_minmax(0,1fr)]">
        <div
          className={cn(
            "min-h-0 overflow-y-auto border-r",
            props.selectedId && "hidden md:block",
          )}
        >
          <EmailList
            emails={props.emails}
            selectedId={props.selectedId}
            onSelect={(id) => props.onSelect(id)}
            loading={props.loading}
          />
        </div>
        <div className={cn("min-h-0", !props.selectedId && "hidden md:block")}>
          <EmailDetail
            key={props.detail?.id ?? "empty"}
            email={props.detail}
            loading={props.detailLoading}
            decisionLoading={props.decisionLoading}
            onDecision={props.onDecision}
            onBack={() => props.onSelect(null)}
          />
        </div>
      </div>
    </div>
  );
}

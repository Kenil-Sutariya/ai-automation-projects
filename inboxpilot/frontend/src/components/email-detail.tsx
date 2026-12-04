import {
  ArrowLeft,
  Bot,
  Check,
  ChevronDown,
  ChevronUp,
  CircleAlert,
  LoaderCircle,
  Reply,
  ShieldAlert,
  X,
} from "lucide-react";
import { useState } from "react";
import {
  ApprovalBadge,
  PriorityBadge,
  StatusBadge,
} from "@/components/status-badges";
import { HistoryTimeline } from "@/components/history-timeline";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { formatDate, label, senderName } from "@/lib/format";
import type { DecisionAction, EmailDetail as EmailDetailType } from "@/types";

interface Props {
  email: EmailDetailType | null;
  loading: boolean;
  decisionLoading: DecisionAction | null;
  onDecision: (
    action: DecisionAction,
    draft: string,
    reason: string,
  ) => Promise<void>;
  onBack: () => void;
}

export function EmailDetail({
  email,
  loading,
  decisionLoading,
  onDecision,
  onBack,
}: Props) {
  const [draft, setDraft] = useState(email?.draft_response ?? "");
  const [reason, setReason] = useState("");
  const [historyOpen, setHistoryOpen] = useState(true);
  if (loading)
    return (
      <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
        <LoaderCircle className="mr-2 h-4 w-4 animate-spin" />
        Loading message…
      </div>
    );
  if (!email)
    return (
      <div className="flex h-full flex-col items-center justify-center px-6 text-center">
        <Reply className="mb-3 h-6 w-6 text-muted-foreground" />
        <p className="text-sm font-medium">Select a message</p>
        <p className="mt-1 text-xs text-muted-foreground">
          Choose an email to review its AI analysis and draft response.
        </p>
      </div>
    );

  const pending = email.processing_status === "pending_approval";
  const canEscalate = [
    "pending_approval",
    "failed",
    "delivery_unknown",
  ].includes(email.processing_status);
  const canApprove =
    pending && email.category !== "spam" && draft.trim().length > 0;
  const action = async (value: DecisionAction) =>
    onDecision(value, draft, reason);

  return (
    <article className="h-full overflow-y-auto">
      <div className="sticky top-0 z-10 flex min-h-14 items-center gap-2 border-b bg-background/95 px-4 backdrop-blur md:px-6">
        <Button
          variant="ghost"
          size="icon"
          className="md:hidden"
          onClick={onBack}
          aria-label="Back to inbox"
        >
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold">
            {email.subject || "(no subject)"}
          </p>
          <p className="truncate text-xs text-muted-foreground">
            {senderName(email.sender)} · {email.sender}
          </p>
        </div>
        <div className="ml-auto flex gap-1.5">
          <StatusBadge status={email.processing_status} />
          <PriorityBadge priority={email.priority} />
        </div>
      </div>

      <div className="mx-auto max-w-4xl space-y-6 p-4 md:p-6">
        {email.is_mock && (
          <div className="flex items-center gap-2 rounded-md border border-amber-500/25 bg-amber-500/5 px-3 py-2 text-xs text-amber-800 dark:text-amber-300">
            <Bot className="h-4 w-4" />
            Deterministic mock AI output — for local demonstration
          </div>
        )}
        {email.error_info && (
          <div className="flex items-start gap-2 rounded-md border border-destructive/25 bg-destructive/5 px-3 py-2 text-xs text-destructive">
            <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{email.error_info}</span>
          </div>
        )}

        <section>
          <div className="mb-3 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <h2 className="text-lg font-semibold tracking-tight">
              {email.subject || "(no subject)"}
            </h2>
            <time className="text-xs text-muted-foreground">
              {formatDate(email.received_at)}
            </time>
          </div>
          <div className="rounded-lg border bg-card p-4 text-sm leading-6 whitespace-pre-wrap">
            {email.body || (
              <span className="italic text-muted-foreground">
                Empty message
              </span>
            )}
          </div>
        </section>

        <section className="space-y-3">
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-primary" />
            <h3 className="text-sm font-semibold">AI analysis</h3>
          </div>
          <div className="grid gap-px overflow-hidden rounded-lg border bg-border sm:grid-cols-2 lg:grid-cols-4">
            {[
              ["Category", label(email.category)],
              ["Department", email.department || "—"],
              ["Sentiment", label(email.sentiment)],
              ["Language", email.language?.toUpperCase() || "—"],
            ].map(([name, value]) => (
              <div key={name} className="bg-card p-3">
                <p className="text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
                  {name}
                </p>
                <p className="mt-1 text-sm font-medium">{value}</p>
              </div>
            ))}
          </div>
          <div className="grid gap-3 lg:grid-cols-2">
            <div className="rounded-lg border p-4">
              <p className="mb-1 text-xs font-medium text-muted-foreground">
                Summary
              </p>
              <p className="text-sm leading-5">
                {email.summary || "No summary available."}
              </p>
            </div>
            <div className="rounded-lg border p-4">
              <p className="mb-1 text-xs font-medium text-muted-foreground">
                Suggested action
              </p>
              <p className="text-sm leading-5">
                {email.suggested_action || "Manual review required."}
              </p>
            </div>
          </div>
          {!!email.entities.length && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs text-muted-foreground">Entities:</span>
              {email.entities.map((entity) => (
                <Badge key={`${entity.type}-${entity.value}`} variant="outline">
                  {label(entity.type)}: {entity.value}
                </Badge>
              ))}
            </div>
          )}
        </section>

        <section className="space-y-3 rounded-lg border bg-card p-4 md:p-5">
          <div className="flex flex-wrap items-center gap-2">
            <Reply className="h-4 w-4 text-primary" />
            <h3 className="text-sm font-semibold">Response draft</h3>
            <div className="ml-auto">
              <ApprovalBadge status={email.approval_status} />
            </div>
          </div>
          <Textarea
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            rows={8}
            disabled={!pending}
            aria-label="Response draft"
            placeholder="No reply draft available"
          />
          <Input
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            disabled={!pending && !canEscalate}
            placeholder="Decision note (optional)"
            aria-label="Decision note"
          />
          {email.category === "spam" && (
            <p className="flex items-center gap-1.5 text-xs text-destructive">
              <ShieldAlert className="h-3.5 w-3.5" />
              Spam cannot be approved or sent.
            </p>
          )}
          <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
            <Button
              variant="outline"
              disabled={!canEscalate || decisionLoading !== null}
              onClick={() => action("escalate")}
            >
              <ShieldAlert className="mr-2 h-4 w-4" />
              {decisionLoading === "escalate" ? "Escalating…" : "Escalate"}
            </Button>
            <Button
              variant="outline"
              disabled={!pending || decisionLoading !== null}
              onClick={() => action("reject")}
              className="text-destructive hover:text-destructive"
            >
              <X className="mr-2 h-4 w-4" />
              {decisionLoading === "reject" ? "Rejecting…" : "Reject"}
            </Button>
            <Button
              disabled={!canApprove || decisionLoading !== null}
              onClick={() => action("approve")}
            >
              <Check className="mr-2 h-4 w-4" />
              {decisionLoading === "approve"
                ? "Sending locally…"
                : "Approve & send locally"}
            </Button>
          </div>
        </section>

        <section className="rounded-lg border">
          <button
            className="flex w-full items-center gap-2 p-4 text-left text-sm font-semibold"
            onClick={() => setHistoryOpen(!historyOpen)}
            aria-expanded={historyOpen}
          >
            {historyOpen ? (
              <ChevronUp className="h-4 w-4" />
            ) : (
              <ChevronDown className="h-4 w-4" />
            )}
            Processing & approval history
            <span className="ml-auto text-xs font-normal text-muted-foreground">
              {email.history.length} events
            </span>
          </button>
          {historyOpen && (
            <div className="border-t p-4">
              <HistoryTimeline events={email.history} />
            </div>
          )}
        </section>
      </div>
    </article>
  );
}

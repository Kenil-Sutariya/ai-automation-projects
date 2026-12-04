import { Badge } from "@/components/ui/badge";
import { label } from "@/lib/format";
import type { ApprovalStatus, Priority, ProcessingStatus } from "@/types";

export function PriorityBadge({ priority }: { priority: Priority | null }) {
  if (!priority) return <Badge variant="outline">Unclassified</Badge>;
  const style = {
    low: "border-transparent bg-slate-500/10 text-slate-600 dark:text-slate-300",
    medium:
      "border-transparent bg-blue-500/10 text-blue-700 dark:text-blue-400",
    high: "border-transparent bg-amber-500/10 text-amber-700 dark:text-amber-400",
    urgent: "border-transparent bg-red-500/10 text-red-700 dark:text-red-400",
  }[priority];
  return (
    <Badge variant="outline" className={style}>
      {label(priority)}
    </Badge>
  );
}

export function StatusBadge({ status }: { status: ProcessingStatus }) {
  const variant =
    status === "sent"
      ? "success"
      : status === "failed" || status === "delivery_unknown"
        ? "destructive"
        : status === "pending_approval"
          ? "warning"
          : "secondary";
  return <Badge variant={variant}>{label(status)}</Badge>;
}

export function ApprovalBadge({ status }: { status: ApprovalStatus }) {
  const variant =
    status === "approved"
      ? "success"
      : status === "pending"
        ? "warning"
        : status === "rejected"
          ? "destructive"
          : "secondary";
  return <Badge variant={variant}>{label(status)}</Badge>;
}

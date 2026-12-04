const LABELS: Record<string, string> = {
  customer_support: "Customer support",
  sales_inquiry: "Sales inquiry",
  invoice_payment: "Invoice & payment",
  complaint: "Complaint",
  appointment: "Appointment",
  technical_issue: "Technical issue",
  general_inquiry: "General inquiry",
  not_applicable: "Not applicable",
  pending_approval: "Pending approval",
  delivery_unknown: "Delivery unknown",
};

export function label(value: string | null | undefined): string {
  if (!value) return "Unclassified";
  return (
    LABELS[value] ??
    value
      .replaceAll("_", " ")
      .replace(/^./, (character) => character.toUpperCase())
  );
}

export function formatDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function senderName(sender: string): string {
  const localPart = sender.split("@")[0] ?? sender;
  return (
    localPart
      .split(/[._-]/)
      .filter(Boolean)
      .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
      .join(" ") || sender
  );
}

export function initials(sender: string): string {
  return senderName(sender)
    .split(" ")
    .slice(0, 2)
    .map((word) => word[0])
    .join("")
    .toUpperCase();
}

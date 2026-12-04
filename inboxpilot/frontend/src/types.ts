export type Category =
  | "customer_support"
  | "sales_inquiry"
  | "invoice_payment"
  | "complaint"
  | "appointment"
  | "technical_issue"
  | "spam"
  | "general_inquiry";

export type Priority = "low" | "medium" | "high" | "urgent";
export type Sentiment = "negative" | "neutral" | "positive" | "mixed";
export type ProcessingStatus =
  | "received"
  | "processing"
  | "pending_approval"
  | "approved"
  | "rejected"
  | "escalated"
  | "sent"
  | "failed"
  | "delivery_unknown";
export type ApprovalStatus =
  | "pending"
  | "approved"
  | "rejected"
  | "escalated"
  | "not_applicable";

export interface Entity {
  type: string;
  value: string;
}

export interface EmailRecord {
  id: number;
  source_message_id: string;
  sender: string;
  subject: string;
  body: string;
  received_at: string;
  category: Category | null;
  priority: Priority | null;
  sentiment: Sentiment | null;
  language: string | null;
  department: string | null;
  summary: string | null;
  suggested_action: string | null;
  entities: Entity[];
  draft_response: string | null;
  processing_status: ProcessingStatus;
  approval_status: ApprovalStatus;
  model_name: string | null;
  is_mock: boolean;
  processing_latency_ms: number | null;
  error_info: string | null;
  sent_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AuditEvent {
  id: number;
  email_id: number;
  event_type: string;
  from_status: string | null;
  to_status: string | null;
  actor: string;
  details: string | null;
  created_at: string;
}

export interface EmailDetail extends EmailRecord {
  history: AuditEvent[];
}

export interface Metrics {
  total_processed: number;
  pending_approvals: number;
  urgent_emails: number;
  failed_processing: number;
  unauthorized_sends: number;
  duplicate_records: number;
  category_distribution: Record<string, number>;
  department_distribution: Record<string, number>;
}

export interface EmailFilters {
  category: string;
  priority: string;
  department: string;
  approval_status: string;
  language: string;
}

export type DecisionAction = "approve" | "reject" | "escalate";

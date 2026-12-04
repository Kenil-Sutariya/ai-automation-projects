import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { EmailDetail } from "@/components/email-detail";
import type { EmailDetail as EmailDetailType } from "@/types";

const email: EmailDetailType = {
  id: 1,
  source_message_id: "m1",
  sender: "jane@example.com",
  subject: "Help",
  body: "Please help",
  received_at: "2026-12-03T10:00:00Z",
  category: "customer_support",
  priority: "high",
  sentiment: "neutral",
  language: "en",
  department: "Customer Support",
  summary: "Needs help",
  suggested_action: "Review",
  entities: [],
  draft_response: "Original draft",
  processing_status: "pending_approval",
  approval_status: "pending",
  model_name: "mock",
  is_mock: true,
  processing_latency_ms: 2,
  error_info: null,
  sent_at: null,
  created_at: "2026-12-03T10:00:00Z",
  updated_at: "2026-12-03T10:00:00Z",
  history: [],
};

describe("EmailDetail", () => {
  it("submits the edited draft for approval", async () => {
    const onDecision = vi.fn().mockResolvedValue(undefined);
    render(
      <EmailDetail
        email={email}
        loading={false}
        decisionLoading={null}
        onDecision={onDecision}
        onBack={() => undefined}
      />,
    );
    const draft = screen.getByLabelText("Response draft");
    await userEvent.clear(draft);
    await userEvent.type(draft, "Reviewed response");
    await userEvent.click(
      screen.getByRole("button", { name: /approve & send locally/i }),
    );
    expect(onDecision).toHaveBeenCalledWith("approve", "Reviewed response", "");
  });

  it("disables approval for spam", () => {
    render(
      <EmailDetail
        email={{ ...email, category: "spam" }}
        loading={false}
        decisionLoading={null}
        onDecision={vi.fn()}
        onBack={() => undefined}
      />,
    );
    expect(
      screen.getByRole("button", { name: /approve & send locally/i }),
    ).toBeDisabled();
  });
});

import { describe, expect, it } from "vitest";
import { initials, label, senderName } from "@/lib/format";

describe("format helpers", () => {
  it("formats API enum labels", () => {
    expect(label("invoice_payment")).toBe("Invoice & payment");
    expect(label("pending_approval")).toBe("Pending approval");
  });

  it("derives safe display names and initials", () => {
    expect(senderName("jane.doe@example.com")).toBe("Jane Doe");
    expect(initials("jane.doe@example.com")).toBe("JD");
  });
});

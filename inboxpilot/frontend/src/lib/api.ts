import type {
  DecisionAction,
  EmailDetail,
  EmailFilters,
  EmailRecord,
  Metrics,
} from "@/types";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function apiBase(): string {
  if (import.meta.env.VITE_API_URL)
    return String(import.meta.env.VITE_API_URL).replace(/\/$/, "");
  if (window.location.port === "8000") return window.location.origin;
  return "http://127.0.0.1:8000";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBase()}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) message = payload.detail;
    } catch {
      // The status code is still useful when a proxy returns a non-JSON error.
    }
    throw new ApiError(message, response.status);
  }
  return response.json() as Promise<T>;
}

export async function fetchEmails(
  filters: EmailFilters,
  signal?: AbortSignal,
): Promise<EmailRecord[]> {
  const params = new URLSearchParams({ limit: "1000" });
  Object.entries(filters).forEach(([key, value]) => {
    if (value) params.set(key, value);
  });
  return request<EmailRecord[]>(`/emails?${params}`, { signal });
}

export function fetchEmail(
  id: number,
  signal?: AbortSignal,
): Promise<EmailDetail> {
  return request<EmailDetail>(`/emails/${id}`, { signal });
}

export function fetchMetrics(signal?: AbortSignal): Promise<Metrics> {
  return request<Metrics>("/metrics", { signal });
}

export function submitDecision(
  id: number,
  action: DecisionAction,
  payload: { draft_response?: string; reason?: string },
): Promise<EmailRecord> {
  return request<EmailRecord>(`/emails/${id}/${action}`, {
    method: "POST",
    body: JSON.stringify({ ...payload, actor: "web-reviewer" }),
  });
}

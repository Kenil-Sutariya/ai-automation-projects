import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import { toast } from "sonner";
import { AppHeader } from "@/components/app-header";
import { InboxView } from "@/components/inbox-view";
import { Sidebar, type View } from "@/components/sidebar";
import {
  fetchEmail,
  fetchEmails,
  fetchMetrics,
  submitDecision,
} from "@/lib/api";
import type {
  DecisionAction,
  EmailDetail,
  EmailFilters,
  EmailRecord,
  Metrics,
} from "@/types";

const emptyFilters: EmailFilters = {
  category: "",
  priority: "",
  department: "",
  approval_status: "",
  language: "",
};
const AnalyticsView = lazy(() => import("@/components/analytics-view"));

function errorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : "An unexpected error occurred.";
}

function matchesSearch(email: EmailRecord, value: string): boolean {
  const needle = value.trim().toLowerCase();
  if (!needle) return true;
  return [
    email.sender,
    email.subject,
    email.body,
    email.summary,
    email.department,
  ].some((field) => field?.toLowerCase().includes(needle));
}

export default function App() {
  const [view, setView] = useState<View>("inbox");
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState<EmailFilters>(emptyFilters);
  const [emails, setEmails] = useState<EmailRecord[]>([]);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<EmailDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [metricsLoading, setMetricsLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [decisionLoading, setDecisionLoading] = useState<DecisionAction | null>(
    null,
  );
  const [inboxError, setInboxError] = useState<string | null>(null);
  const [metricsError, setMetricsError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);

  const loadMetrics = useCallback(async () => {
    setMetricsLoading(true);
    try {
      setMetrics(await fetchMetrics());
      setMetricsError(null);
    } catch (error) {
      setMetricsError(errorMessage(error));
    } finally {
      setMetricsLoading(false);
    }
  }, []);

  const loadInbox = useCallback(async () => {
    setLoading(true);
    try {
      const result = await fetchEmails(filters);
      setEmails(result);
      setInboxError(null);
      if (
        selectedId !== null &&
        !result.some((email) => email.id === selectedId)
      ) {
        setSelectedId(null);
        setDetail(null);
      }
    } catch (error) {
      setInboxError(errorMessage(error));
    } finally {
      setLoading(false);
    }
  }, [filters, selectedId]);

  useEffect(() => {
    const timer = window.setTimeout(() => void loadInbox(), 0);
    return () => window.clearTimeout(timer);
  }, [loadInbox, reloadToken]);
  useEffect(() => {
    const timer = window.setTimeout(() => void loadMetrics(), 0);
    return () => window.clearTimeout(timer);
  }, [loadMetrics, reloadToken]);

  useEffect(() => {
    if (selectedId === null) return;
    const controller = new AbortController();
    void Promise.resolve().then(() => {
      setDetailLoading(true);
      return fetchEmail(selectedId, controller.signal)
        .then((record) => {
          setDetail(record);
          setInboxError(null);
        })
        .catch((error: unknown) => {
          if (!(error instanceof DOMException && error.name === "AbortError"))
            setInboxError(errorMessage(error));
        })
        .finally(() => setDetailLoading(false));
    });
    return () => controller.abort();
  }, [selectedId]);

  const visibleEmails = useMemo(() => {
    return emails.filter((email) => matchesSearch(email, search));
  }, [emails, search]);

  const decide = async (
    action: DecisionAction,
    draft: string,
    reason: string,
  ) => {
    if (!selectedId) return;
    setDecisionLoading(action);
    try {
      const result = await submitDecision(selectedId, action, {
        ...(action === "approve" ? { draft_response: draft } : {}),
        ...(reason.trim() ? { reason: reason.trim() } : {}),
      });
      if (result.processing_status === "delivery_unknown")
        toast.warning(
          "Approval recorded, but local delivery is uncertain. Escalate for review.",
        );
      else if (action === "approve")
        toast.success("Approved and delivered to the local Mailpit outbox.");
      else if (action === "reject")
        toast.success("Email rejected. No reply was sent.");
      else toast.success("Email escalated for manual review.");
      const refreshed = await fetchEmail(selectedId);
      setDetail(refreshed);
      await Promise.all([loadInbox(), loadMetrics()]);
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setDecisionLoading(null);
    }
  };

  const selectEmail = (id: number | null) => {
    setSelectedId(id);
    if (id === null) setDetail(null);
  };

  const updateSearch = (value: string) => {
    setSearch(value);
    if (selectedId !== null) {
      const selected = emails.find((email) => email.id === selectedId);
      if (selected && !matchesSearch(selected, value)) selectEmail(null);
    }
  };

  return (
    <div className="flex h-screen overflow-hidden bg-background text-foreground">
      <Sidebar
        view={view}
        onView={setView}
        collapsed={collapsed}
        onCollapsed={setCollapsed}
        mobileOpen={mobileOpen}
        onMobileOpen={setMobileOpen}
      />
      <div className="flex min-w-0 flex-1 flex-col">
        <AppHeader
          view={view}
          search={search}
          onSearch={updateSearch}
          onMenu={() => setMobileOpen(true)}
        />
        <main className="min-h-0 flex-1">
          {view === "inbox" ? (
            <InboxView
              emails={visibleEmails}
              detail={detail}
              selectedId={selectedId}
              loading={loading}
              detailLoading={detailLoading}
              error={inboxError}
              filters={filters}
              decisionLoading={decisionLoading}
              onFilters={setFilters}
              onSelect={selectEmail}
              onRetry={() => setReloadToken((token) => token + 1)}
              onDecision={decide}
            />
          ) : (
            <Suspense
              fallback={
                <div className="p-6 text-sm text-muted-foreground">
                  Loading analytics…
                </div>
              }
            >
              <AnalyticsView
                metrics={metrics}
                emails={emails}
                loading={metricsLoading}
                error={metricsError}
              />
            </Suspense>
          )}
        </main>
      </div>
    </div>
  );
}

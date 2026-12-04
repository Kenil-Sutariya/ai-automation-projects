import {
  AlertCircle,
  CheckCircle2,
  Clock3,
  Inbox,
  ShieldAlert,
  TriangleAlert,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { label } from "@/lib/format";
import type { EmailRecord, Metrics } from "@/types";

interface Props {
  metrics: Metrics | null;
  emails: EmailRecord[];
  loading: boolean;
  error: string | null;
}

const cards = [
  {
    key: "total_processed" as const,
    label: "Total processed",
    icon: Inbox,
    tone: "text-blue-600 bg-blue-500/10",
  },
  {
    key: "pending_approvals" as const,
    label: "Pending approval",
    icon: Clock3,
    tone: "text-amber-600 bg-amber-500/10",
  },
  {
    key: "urgent_emails" as const,
    label: "Urgent emails",
    icon: TriangleAlert,
    tone: "text-red-600 bg-red-500/10",
  },
  {
    key: "failed_processing" as const,
    label: "Failed / uncertain",
    icon: ShieldAlert,
    tone: "text-violet-600 bg-violet-500/10",
  },
];

function distribution(input: Record<string, number>) {
  return Object.entries(input).map(([name, value]) => ({
    name: label(name),
    value,
  }));
}

export function AnalyticsView({ metrics, emails, loading, error }: Props) {
  if (loading && !metrics)
    return (
      <div className="space-y-5 p-4 md:p-6">
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {cards.map((card) => (
            <Skeleton key={card.key} className="h-28" />
          ))}
        </div>
        <div className="grid gap-4 lg:grid-cols-2">
          <Skeleton className="h-80" />
          <Skeleton className="h-80" />
        </div>
      </div>
    );
  if (error && !metrics)
    return (
      <div className="flex h-full flex-col items-center justify-center p-8 text-center">
        <AlertCircle className="mb-3 h-6 w-6 text-destructive" />
        <p className="text-sm font-medium">Analytics unavailable</p>
        <p className="mt-1 text-xs text-muted-foreground">{error}</p>
      </div>
    );
  if (!metrics) return null;
  const recentAttention = emails
    .filter(
      (email) =>
        ["urgent", "high"].includes(email.priority ?? "") ||
        ["failed", "delivery_unknown"].includes(email.processing_status),
    )
    .slice(0, 5);
  return (
    <div className="h-full overflow-y-auto p-4 md:p-6">
      <div className="mx-auto max-w-7xl space-y-5">
        {error && (
          <div className="rounded-md border border-destructive/25 bg-destructive/5 px-3 py-2 text-xs text-destructive">
            {error}
          </div>
        )}
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {cards.map((item) => (
            <Card key={item.key}>
              <CardContent className="flex items-center gap-4 p-4">
                <div className={`rounded-lg p-2.5 ${item.tone}`}>
                  <item.icon className="h-5 w-5" />
                </div>
                <div>
                  <p className="text-2xl font-semibold tabular-nums">
                    {metrics[item.key]}
                  </p>
                  <p className="text-xs text-muted-foreground">{item.label}</p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
        <div className="grid gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Category distribution</CardTitle>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={distribution(metrics.category_distribution)}
                  margin={{ left: -20, right: 4 }}
                >
                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    className="stroke-border"
                  />
                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 10 }}
                    interval={0}
                    angle={-22}
                    textAnchor="end"
                    height={65}
                  />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip
                    cursor={{ fill: "hsl(var(--muted))" }}
                    contentStyle={{
                      background: "hsl(var(--popover))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: 8,
                      fontSize: 12,
                    }}
                  />
                  <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Department distribution</CardTitle>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={distribution(metrics.department_distribution)}
                  layout="vertical"
                  margin={{ left: 20, right: 12 }}
                >
                  <CartesianGrid
                    strokeDasharray="3 3"
                    horizontal={false}
                    className="stroke-border"
                  />
                  <XAxis
                    type="number"
                    allowDecimals={false}
                    tick={{ fontSize: 11 }}
                  />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={105}
                    tick={{ fontSize: 11 }}
                  />
                  <Tooltip
                    cursor={{ fill: "hsl(var(--muted))" }}
                    contentStyle={{
                      background: "hsl(var(--popover))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: 8,
                      fontSize: 12,
                    }}
                  />
                  <Bar dataKey="value" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>
        <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
          <Card>
            <CardHeader>
              <CardTitle>Needs attention</CardTitle>
            </CardHeader>
            <CardContent>
              {recentAttention.length ? (
                <div className="divide-y">
                  {recentAttention.map((email) => (
                    <div
                      key={email.id}
                      className="flex items-center gap-3 py-3 first:pt-0 last:pb-0"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium">
                          {email.subject || "(no subject)"}
                        </p>
                        <p className="truncate text-xs text-muted-foreground">
                          {email.sender} · {label(email.department)}
                        </p>
                      </div>
                      <span className="text-xs font-medium capitalize text-muted-foreground">
                        {email.priority}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="py-8 text-center text-sm text-muted-foreground">
                  No high-priority or failed messages.
                </p>
              )}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Safety checks</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center gap-3 rounded-md bg-emerald-500/5 p-3">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                <div>
                  <p className="text-sm font-medium">Unauthorized sends</p>
                  <p className="text-xs text-muted-foreground">
                    {metrics.unauthorized_sends} detected
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3 rounded-md bg-emerald-500/5 p-3">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                <div>
                  <p className="text-sm font-medium">Duplicate records</p>
                  <p className="text-xs text-muted-foreground">
                    {metrics.duplicate_records} detected
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default AnalyticsView;

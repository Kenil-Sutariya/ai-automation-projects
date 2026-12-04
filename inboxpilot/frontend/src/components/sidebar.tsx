import {
  Activity,
  BarChart3,
  Inbox,
  MailCheck,
  PanelLeftClose,
  PanelLeftOpen,
  ShieldCheck,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export type View = "inbox" | "analytics";

interface SidebarProps {
  view: View;
  onView: (view: View) => void;
  collapsed: boolean;
  onCollapsed: (value: boolean) => void;
  mobileOpen: boolean;
  onMobileOpen: (value: boolean) => void;
}

const items = [
  { id: "inbox" as const, label: "Inbox", icon: Inbox },
  { id: "analytics" as const, label: "Analytics", icon: BarChart3 },
];

export function Sidebar({
  view,
  onView,
  collapsed,
  onCollapsed,
  mobileOpen,
  onMobileOpen,
}: SidebarProps) {
  const content = (
    <>
      <div className="flex h-16 items-center gap-3 border-b px-4">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">
          <MailCheck className="h-5 w-5" />
        </div>
        {!collapsed && (
          <div className="min-w-0">
            <p className="font-semibold tracking-tight">InboxPilot</p>
            <p className="text-[11px] text-muted-foreground">
              Local AI workspace
            </p>
          </div>
        )}
        <Button
          className="ml-auto md:hidden"
          variant="ghost"
          size="icon"
          aria-label="Close navigation"
          onClick={() => onMobileOpen(false)}
        >
          <X className="h-4 w-4" />
        </Button>
      </div>
      <nav className="flex-1 space-y-1 p-3" aria-label="Main navigation">
        {items.map((item) => (
          <button
            key={item.id}
            onClick={() => {
              onView(item.id);
              onMobileOpen(false);
            }}
            className={cn(
              "flex h-10 w-full items-center gap-3 rounded-md px-3 text-sm font-medium transition-colors",
              view === item.id
                ? "bg-accent text-accent-foreground"
                : "text-muted-foreground hover:bg-accent/70 hover:text-foreground",
              collapsed && "justify-center px-0",
            )}
            title={collapsed ? item.label : undefined}
          >
            <item.icon className="h-4 w-4 shrink-0" />
            {!collapsed && item.label}
          </button>
        ))}
      </nav>
      <div className="space-y-3 border-t p-3">
        {!collapsed && (
          <div className="rounded-md bg-muted/60 p-3">
            <div className="mb-1 flex items-center gap-2 text-xs font-medium">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
              Local demo
            </div>
            <p className="text-[11px] leading-4 text-muted-foreground">
              Synthetic data only. Human approval is enforced by the API.
            </p>
          </div>
        )}
        <Button
          variant="ghost"
          size={collapsed ? "icon" : "sm"}
          className={cn(
            "hidden md:flex",
            !collapsed && "w-full justify-start gap-2",
          )}
          onClick={() => onCollapsed(!collapsed)}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? (
            <PanelLeftOpen className="h-4 w-4" />
          ) : (
            <>
              <PanelLeftClose className="h-4 w-4" />
              Collapse
            </>
          )}
        </Button>
        {!collapsed && (
          <div className="flex items-center gap-2 px-2 text-[11px] text-muted-foreground">
            <Activity className="h-3 w-3 text-emerald-500" />
            Backend connected
          </div>
        )}
      </div>
    </>
  );

  return (
    <>
      <aside
        className={cn(
          "hidden h-screen shrink-0 flex-col border-r bg-card transition-[width] duration-200 md:flex",
          collapsed ? "w-[68px]" : "w-60",
        )}
      >
        {content}
      </aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden">
          <button
            className="absolute inset-0 bg-black/40"
            aria-label="Close navigation overlay"
            onClick={() => onMobileOpen(false)}
          />
          <aside className="relative flex h-full w-72 flex-col bg-card shadow-xl">
            {content}
          </aside>
        </div>
      )}
    </>
  );
}

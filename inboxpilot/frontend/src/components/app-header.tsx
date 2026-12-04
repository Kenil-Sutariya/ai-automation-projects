import { Menu, Moon, Search, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useTheme } from "@/components/theme-provider";
import type { View } from "@/components/sidebar";

interface HeaderProps {
  view: View;
  search: string;
  onSearch: (value: string) => void;
  onMenu: () => void;
}

export function AppHeader({ view, search, onSearch, onMenu }: HeaderProps) {
  const { theme, toggleTheme } = useTheme();
  return (
    <header className="flex h-16 shrink-0 items-center gap-3 border-b bg-background/95 px-4 backdrop-blur md:px-6">
      <Button
        variant="ghost"
        size="icon"
        className="md:hidden"
        onClick={onMenu}
        aria-label="Open navigation"
      >
        <Menu className="h-5 w-5" />
      </Button>
      <div className="min-w-0">
        <h1 className="truncate text-base font-semibold">
          {view === "inbox" ? "Inbox" : "Analytics"}
        </h1>
        <p className="hidden text-xs text-muted-foreground sm:block">
          {view === "inbox"
            ? "Review, approve, and route incoming messages"
            : "Monitor local email automation performance"}
        </p>
      </div>
      {view === "inbox" && (
        <div className="relative ml-auto w-full max-w-sm">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={search}
            onChange={(event) => onSearch(event.target.value)}
            className="pl-9"
            placeholder="Search sender, subject, or message…"
            aria-label="Search emails"
          />
        </div>
      )}
      <Button
        variant="ghost"
        size="icon"
        className={view === "analytics" ? "ml-auto" : ""}
        onClick={toggleTheme}
        aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
      >
        {theme === "dark" ? (
          <Sun className="h-4 w-4" />
        ) : (
          <Moon className="h-4 w-4" />
        )}
      </Button>
    </header>
  );
}

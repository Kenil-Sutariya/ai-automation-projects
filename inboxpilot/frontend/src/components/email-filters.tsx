import { RotateCcw, SlidersHorizontal } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import type { EmailFilters as Filters } from "@/types";

const categories = [
  "customer_support",
  "sales_inquiry",
  "invoice_payment",
  "complaint",
  "appointment",
  "technical_issue",
  "spam",
  "general_inquiry",
];

interface Props {
  filters: Filters;
  onChange: (filters: Filters) => void;
  resultCount: number;
}

export function EmailFilters({ filters, onChange, resultCount }: Props) {
  const set = (key: keyof Filters, value: string) =>
    onChange({ ...filters, [key]: value });
  const active = Object.values(filters).some(Boolean);
  return (
    <div className="flex flex-wrap items-center gap-2 border-b bg-muted/20 px-4 py-2.5">
      <div className="mr-1 flex items-center gap-2 text-xs font-medium text-muted-foreground">
        <SlidersHorizontal className="h-3.5 w-3.5" />
        <span className="hidden sm:inline">Filters</span>
      </div>
      <Select
        value={filters.category}
        onChange={(event) => set("category", event.target.value)}
        className="w-36"
        aria-label="Filter by category"
      >
        <option value="">All categories</option>
        {categories.map((item) => (
          <option key={item} value={item}>
            {item.replaceAll("_", " ")}
          </option>
        ))}
      </Select>
      <Select
        value={filters.priority}
        onChange={(event) => set("priority", event.target.value)}
        className="w-28"
        aria-label="Filter by priority"
      >
        <option value="">All priorities</option>
        {["low", "medium", "high", "urgent"].map((item) => (
          <option key={item}>{item}</option>
        ))}
      </Select>
      <Select
        value={filters.approval_status}
        onChange={(event) => set("approval_status", event.target.value)}
        className="w-32"
        aria-label="Filter by approval"
      >
        <option value="">All decisions</option>
        {["pending", "approved", "rejected", "escalated", "not_applicable"].map(
          (item) => (
            <option key={item} value={item}>
              {item.replaceAll("_", " ")}
            </option>
          ),
        )}
      </Select>
      <Select
        value={filters.language}
        onChange={(event) => set("language", event.target.value)}
        className="w-28"
        aria-label="Filter by language"
      >
        <option value="">All languages</option>
        <option value="en">English</option>
        <option value="de">German</option>
      </Select>
      <Input
        value={filters.department}
        onChange={(event) => set("department", event.target.value)}
        className="h-9 w-36"
        placeholder="Department"
        aria-label="Filter by department"
      />
      {active && (
        <Button
          variant="ghost"
          size="sm"
          onClick={() =>
            onChange({
              category: "",
              priority: "",
              department: "",
              approval_status: "",
              language: "",
            })
          }
        >
          <RotateCcw className="mr-1.5 h-3.5 w-3.5" />
          Reset
        </Button>
      )}
      <span className="ml-auto text-xs text-muted-foreground">
        {resultCount} {resultCount === 1 ? "message" : "messages"}
      </span>
    </div>
  );
}

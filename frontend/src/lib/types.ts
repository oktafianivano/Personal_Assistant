export type AuthState = { username: string | null; token: string | null };

export type ScheduleItem = {
  id: number;
  title: string;
  description: string | null;
  item_type: "event" | "task";
  scheduled_date: string;
  scheduled_time: string | null;
  status: "pending" | "done" | "skipped" | "rescheduled";
  reschedule_count: number;
  original_date: string | null;
};

export type Category = { id: number; name: string; category_type: "income" | "expense" | "savings" };

export type Transaction = {
  id: number;
  title: string;
  amount: number;
  category_id: number | null;
  category_name: string | null;
  category_type: "income" | "expense" | "savings" | null;
  transaction_date: string;
  expense_type: "one_time" | "fixed_recurring" | "installment";
  tenor_total: number | null;
  tenor_current: number | null;
  is_active: boolean;
};

export type FinanceSummary = {
  year: number;
  month: number;
  total_income: number;
  total_expense: number;
  total_savings: number;
  remaining_money: number;
  days_in_month: number;
  remaining_days: number;
  daily_allowance: number;
  weekly_allowance: number;
  per_category: { name: string; type: "income" | "expense" | "savings"; total: number }[];
};

export type WishlistItem = {
  id: number;
  title: string;
  estimated_price: number;
  priority: string;
  status: "pending" | "purchased" | "cancelled";
};

export type VaultAccount = {
  id: number;
  account_category: string;
  account_name: string;
  identifier: string;
  identifiers: string[];
  password: string;
  notes: string | null;
};

export type VaultPreview = {
  mode: "header" | "positional";
  total_read: number;
  ready: number;
  without_password: number;
  with_multiple_identifiers: number;
  skipped_rows: string[];
  warning_count: number;
  warnings: { row: number; name: string; issues: string[] }[];
  preview: {
    row: number;
    rows: number[];
    category: string;
    name: string;
    identifier: string;
    identifiers: string[];
    password_masked: string;
    notes: string | null;
  }[];
};

export type NotificationLog = {
  id: number;
  notification_date: string;
  message_type: string;
  status: "sent" | "failed";
  created_at: string | null;
};

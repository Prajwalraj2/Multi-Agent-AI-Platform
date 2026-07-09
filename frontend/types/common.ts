/**
 * Common Type Definitions
 * 
 * Shared types used across multiple features including pagination,
 * sorting, filtering, and generic utility types.
 */

/** Standard pagination parameters for API requests */
export interface PaginationParams {
  page?: number;
  page_size?: number;
}

/** Paginated API response wrapper */
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

/** Sort direction for table columns */
export type SortDirection = "asc" | "desc";

/** Generic sort configuration */
export interface SortConfig {
  column: string;
  direction: SortDirection;
}

/** Filter operator types */
export type FilterOperator = "eq" | "ne" | "gt" | "gte" | "lt" | "lte" | "contains" | "in";

/** Generic filter configuration */
export interface FilterConfig {
  field: string;
  operator: FilterOperator;
  value: string | number | boolean | string[] | number[];
}

/** Date range for filtering */
export interface DateRange {
  from: Date | null;
  to: Date | null;
}

/** Generic ID type (UUID string) */
export type UUID = string;

/** Timestamp string from API (ISO 8601) */
export type ISODateString = string;

/** Status that can be displayed with a badge */
export type BadgeVariant = "default" | "secondary" | "destructive" | "outline" | "success" | "warning";

/** Generic async operation state */
export interface AsyncState<T> {
  data: T | null;
  isLoading: boolean;
  error: Error | null;
}

/** Select option for dropdowns */
export interface SelectOption<T = string> {
  label: string;
  value: T;
  disabled?: boolean;
}

/** Navigation item for menus */
export interface NavItem {
  title: string;
  href: string;
  icon?: string;
  disabled?: boolean;
  badge?: string | number;
  children?: NavItem[];
}

/** Breadcrumb item */
export interface BreadcrumbItem {
  label: string;
  href?: string;
}

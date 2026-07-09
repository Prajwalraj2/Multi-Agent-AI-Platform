/**
 * API Type Definitions
 * 
 * Types for API requests, responses, and error handling.
 * Matches the backend FastAPI schema structure.
 */

import type { ISODateString, UUID } from "./common";

/** Standard API error response from backend */
export interface ApiError {
  error: string;
  error_code: string;
  details?: Record<string, unknown>;
}

/** API response wrapper for mutations */
export interface ApiResponse<T> {
  data: T;
  message?: string;
}

/** Agent status enum matching backend */
export type AgentStatus = "active" | "paused" | "disabled";

/** Agent category enum */
export type AgentCategory = "sales" | "marketing" | "sdlc" | "support" | "analytics" | "general";

/** Agent type enum */
export type AgentType = "general" | "developer" | "content" | "ceo";

/** Task status enum matching backend */
export type TaskStatus = 
  | "pending" 
  | "queued" 
  | "running" 
  | "waiting_approval" 
  | "completed" 
  | "failed" 
  | "cancelled";

/** Task type enum */
export type TaskType = "manual" | "scheduled" | "triggered" | "delegated";

/** Task priority enum */
export type TaskPriority = "low" | "medium" | "high" | "critical";

/** Approval status enum */
export type ApprovalStatus = "pending" | "approved" | "rejected" | "expired" | "cancelled";

/** Approval type enum */
export type ApprovalType = 
  | "action_execution" 
  | "data_modification" 
  | "external_api_call" 
  | "cost_threshold" 
  | "sensitive_operation";

/** Approval urgency enum */
export type ApprovalUrgency = "low" | "medium" | "high" | "critical";

/** Organization membership role */
export type MembershipRole = "owner" | "admin" | "member";

/** Notification channel */
export type NotificationChannel = "in_app" | "email" | "slack";

/** Schedule status */
export type ScheduleStatus = "active" | "paused" | "disabled";

/** User response from API */
export interface User {
  id: UUID;
  email: string;
  full_name: string | null;
  bio: string | null;
  avatar_url: string | null;
  is_active: boolean;
  is_verified: boolean;
  created_at: ISODateString;
  updated_at: ISODateString;
}

/** Organization response from API */
export interface Organization {
  id: UUID;
  name: string;
  slug: string;
  description: string | null;
  logo_url: string | null;
  website: string | null;
  is_active: boolean;
  settings: Record<string, unknown>;
  created_at: ISODateString;
  updated_at: ISODateString;
}

/** Organization membership */
export interface Membership {
  id: UUID;
  user_id: UUID;
  organization_id: UUID;
  role: MembershipRole;
  is_default: boolean;
  created_at: ISODateString;
  user?: User;
  organization?: Organization;
}

/** Agent response from API */
export interface Agent {
  id: UUID;
  name: string;
  description: string | null;
  category: AgentCategory;
  agent_type: AgentType;
  status: AgentStatus;
  model: string;
  instructions: string | null;
  tools_config: Record<string, unknown>;
  permissions: string[];
  settings: Record<string, unknown>;
  organization_id: UUID;
  created_by_id: UUID;
  created_at: ISODateString;
  updated_at: ISODateString;
  current_version: number;
}

/** Task response from API */
export interface Task {
  id: UUID;
  title: string;
  description: string | null;
  task_type: TaskType;
  priority: TaskPriority;
  status: TaskStatus;
  input_data: Record<string, unknown> | null;
  output_data: Record<string, unknown> | null;
  error_message: string | null;
  error_details: Record<string, unknown> | null;
  retries: number;
  max_retries: number;
  timeout_seconds: number;
  scheduled_at: ISODateString | null;
  queued_at: ISODateString | null;
  started_at: ISODateString | null;
  completed_at: ISODateString | null;
  created_at: ISODateString;
  updated_at: ISODateString;
  thread_id: string | null;
  current_step: string | null;
  tokens_used: number;
  cost_usd: number;
  duration_seconds: number | null;
  organization_id: UUID;
  agent_id: UUID;
  created_by_id: UUID;
  parent_task_id: UUID | null;
}

/** Task log entry */
export interface TaskLog {
  id: UUID;
  task_id: UUID;
  message: string;
  level: "debug" | "info" | "warning" | "error";
  metadata: Record<string, unknown> | null;
  created_at: ISODateString;
}

/** Approval response from API */
export interface Approval {
  id: UUID;
  approval_type: string;
  urgency: ApprovalUrgency;
  status: ApprovalStatus;
  title: string;
  description: string | null;
  context: Record<string, unknown> | null;
  action_details: Record<string, unknown>;
  task_context: Record<string, unknown> | null;
  requester_notes: string | null;
  rejection_reason: string | null;
  response_note: string | null;
  reviewer_notes: string | null;
  expires_at: ISODateString | null;
  resolved_at: ISODateString | null;
  reviewed_at: ISODateString | null;
  created_at: ISODateString;
  updated_at: ISODateString;
  task_id: UUID;
  agent_id: UUID;
  requested_by_agent_id: UUID;
  assigned_to_id: UUID | null;
  reviewed_by_id: UUID | null;
  organization_id: UUID;
}

/** Schedule response from API */
export interface Schedule {
  id: UUID;
  name: string;
  description: string | null;
  cron_expression: string;
  timezone: string;
  is_enabled: boolean;
  status: ScheduleStatus;
  task_config: Record<string, unknown>;
  task_title_template: string | null;
  task_description: string | null;
  task_input: Record<string, unknown> | null;
  task_priority: string;
  next_run_at: ISODateString | null;
  last_run_at: ISODateString | null;
  run_count: number;
  success_count: number;
  failure_count: number;
  created_at: ISODateString;
  updated_at: ISODateString;
  agent_id: UUID;
  organization_id: UUID;
  created_by_id: UUID;
}

/** Notification response from API */
export interface Notification {
  id: UUID;
  title: string;
  message: string;
  notification_type: string;
  channel: NotificationChannel;
  priority: "low" | "normal" | "high";
  is_read: boolean;
  read_at: ISODateString | null;
  is_dismissed: boolean;
  action_url: string | null;
  metadata: Record<string, unknown> | null;
  created_at: ISODateString;
  user_id: UUID;
  organization_id: UUID;
}

/** Dashboard analytics */
export interface DashboardMetrics {
  total_agents: number;
  active_agents: number;
  total_tasks: number;
  completed_tasks: number;
  failed_tasks: number;
  pending_approvals: number;
  tasks_today: number;
  success_rate: number;
}

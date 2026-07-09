/**
 * Schedules API Functions
 * 
 * API calls for schedule management including CRUD and controls.
 */

import { apiClient } from "@/lib/api";
import type { Schedule, PaginatedResponse } from "@/types";

export interface ScheduleCreateInput {
  name: string;
  description?: string;
  cron_expression: string;
  timezone?: string;
  agent_id: string;
  task_title_template?: string;
  task_description?: string;
  task_input?: Record<string, unknown>;
  task_priority?: string;
  max_runs?: number;
}

export interface ScheduleUpdateInput {
  name?: string;
  description?: string;
  cron_expression?: string;
  timezone?: string;
  task_title_template?: string;
  task_description?: string;
  task_input?: Record<string, unknown>;
  task_priority?: string;
}

export interface ScheduleFilters {
  page?: number;
  page_size?: number;
  status?: string;
  agent_id?: string;
  is_enabled?: boolean;
  search?: string;
}

/** List schedules with optional filters */
export async function listSchedules(filters: ScheduleFilters = {}): Promise<PaginatedResponse<Schedule>> {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== "") {
      params.append(key, String(value));
    }
  });
  
  const response = await apiClient.get(`/schedules?${params.toString()}`);
  return response.data;
}

/** Get schedule by ID */
export async function getSchedule(id: string): Promise<Schedule> {
  const response = await apiClient.get(`/schedules/${id}`);
  return response.data;
}

/** Create a new schedule */
export async function createSchedule(data: ScheduleCreateInput): Promise<Schedule> {
  const response = await apiClient.post("/schedules", data);
  return response.data;
}

/** Update an existing schedule */
export async function updateSchedule(id: string, data: ScheduleUpdateInput): Promise<Schedule> {
  const response = await apiClient.put(`/schedules/${id}`, data);
  return response.data;
}

/** Delete a schedule */
export async function deleteSchedule(id: string): Promise<void> {
  await apiClient.delete(`/schedules/${id}`);
}

/** Manually trigger a schedule */
export async function triggerSchedule(id: string): Promise<{ task_id: string }> {
  const response = await apiClient.post(`/schedules/${id}/trigger`);
  return response.data;
}

/** Pause a schedule */
export async function pauseSchedule(id: string): Promise<Schedule> {
  const response = await apiClient.post(`/schedules/${id}/pause`);
  return response.data;
}

/** Enable a schedule */
export async function enableSchedule(id: string): Promise<Schedule> {
  const response = await apiClient.post(`/schedules/${id}/enable`);
  return response.data;
}

/** Disable a schedule */
export async function disableSchedule(id: string): Promise<Schedule> {
  const response = await apiClient.post(`/schedules/${id}/disable`);
  return response.data;
}

/** Get schedule run history */
export async function getScheduleHistory(id: string, page = 1, pageSize = 20) {
  const response = await apiClient.get(
    `/schedules/${id}/history?page=${page}&page_size=${pageSize}`
  );
  return response.data;
}

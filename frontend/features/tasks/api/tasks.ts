/**
 * Tasks API Functions
 * 
 * API calls for task management including CRUD operations
 * and execution controls.
 */

import { apiClient } from "@/lib/api";
import type { Task, TaskLog, PaginatedResponse } from "@/types";

export interface TaskCreateInput {
  title: string;
  description?: string;
  agent_id: string;
  task_type?: string;
  priority?: string;
  input_data?: Record<string, unknown>;
  max_retries?: number;
  timeout_seconds?: number;
}

export interface TaskUpdateInput {
  title?: string;
  description?: string;
  priority?: string;
  input_data?: Record<string, unknown>;
}

export interface TaskFilters {
  page?: number;
  page_size?: number;
  status?: string;
  priority?: string;
  task_type?: string;
  agent_id?: string;
  search?: string;
}

export interface TaskStats {
  total: number;
  by_status: Record<string, number>;
  by_priority: Record<string, number>;
  avg_duration_seconds: number;
  success_rate: number;
}

/** List tasks with optional filters */
export async function listTasks(filters: TaskFilters = {}): Promise<PaginatedResponse<Task>> {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== "") {
      params.append(key, String(value));
    }
  });
  
  const response = await apiClient.get(`/tasks?${params.toString()}`);
  return response.data;
}

/** Get task by ID */
export async function getTask(id: string): Promise<Task> {
  const response = await apiClient.get(`/tasks/${id}`);
  return response.data;
}

/** Create a new task */
export async function createTask(data: TaskCreateInput): Promise<Task> {
  const response = await apiClient.post("/tasks", data);
  return response.data;
}

/** Update an existing task */
export async function updateTask(id: string, data: TaskUpdateInput): Promise<Task> {
  const response = await apiClient.put(`/tasks/${id}`, data);
  return response.data;
}

/** Execute a task */
export async function executeTask(id: string): Promise<Task> {
  const response = await apiClient.post(`/tasks/${id}/execute`);
  return response.data;
}

/** Cancel a task */
export async function cancelTask(id: string, reason?: string): Promise<Task> {
  const response = await apiClient.post(`/tasks/${id}/cancel`, { reason });
  return response.data;
}

/** Retry a failed task */
export async function retryTask(id: string): Promise<Task> {
  const response = await apiClient.post(`/tasks/${id}/retry`, { reset_retries: false });
  return response.data;
}

/** Get task logs */
export async function getTaskLogs(
  id: string, 
  page = 1, 
  pageSize = 100
): Promise<PaginatedResponse<TaskLog>> {
  const response = await apiClient.get(
    `/tasks/${id}/logs?page=${page}&page_size=${pageSize}`
  );
  return response.data;
}

/** Get task statistics */
export async function getTaskStats(agentId?: string): Promise<TaskStats> {
  const params = agentId ? `?agent_id=${agentId}` : "";
  const response = await apiClient.get(`/tasks/stats${params}`);
  return response.data;
}

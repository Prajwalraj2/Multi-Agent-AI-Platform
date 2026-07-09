/**
 * Agents API Functions
 * 
 * API calls for agent management including CRUD operations,
 * status changes, and versioning.
 */

import { apiClient } from "@/lib/api";
import type { Agent, PaginatedResponse } from "@/types";

export interface AgentCreateInput {
  name: string;
  description?: string;
  category: string;
  agent_type: string;
  model?: string;
  instructions?: string;
  tools_config?: Record<string, unknown>;
  permissions?: string[];
  settings?: Record<string, unknown>;
}

export interface AgentUpdateInput {
  name?: string;
  description?: string;
  model?: string;
  instructions?: string;
  tools_config?: Record<string, unknown>;
  permissions?: string[];
  settings?: Record<string, unknown>;
}

export interface AgentFilters {
  page?: number;
  page_size?: number;
  category?: string;
  agent_type?: string;
  status?: string;
  search?: string;
}

/** List agents with optional filters */
export async function listAgents(filters: AgentFilters = {}): Promise<PaginatedResponse<Agent>> {
  const params = new URLSearchParams();
  if (filters.page) params.append("page", String(filters.page));
  if (filters.page_size) params.append("page_size", String(filters.page_size));
  if (filters.category) params.append("category", filters.category);
  if (filters.agent_type) params.append("agent_type", filters.agent_type);
  if (filters.status) params.append("status", filters.status);
  if (filters.search) params.append("search", filters.search);
  
  const response = await apiClient.get(`/agents?${params.toString()}`);
  return response.data;
}

/** Get agent by ID */
export async function getAgent(id: string): Promise<Agent> {
  const response = await apiClient.get(`/agents/${id}`);
  return response.data;
}

/** Create a new agent */
export async function createAgent(data: AgentCreateInput): Promise<Agent> {
  const response = await apiClient.post("/agents", data);
  return response.data;
}

/** Update an existing agent */
export async function updateAgent(id: string, data: AgentUpdateInput): Promise<Agent> {
  const response = await apiClient.put(`/agents/${id}`, data);
  return response.data;
}

/** Delete an agent (soft delete) */
export async function deleteAgent(id: string): Promise<void> {
  await apiClient.delete(`/agents/${id}`);
}

/** Clone an agent */
export async function cloneAgent(id: string, name: string): Promise<Agent> {
  const response = await apiClient.post(`/agents/${id}/clone`, { name, include_permissions: true });
  return response.data;
}

/** Disable an agent */
export async function disableAgent(id: string): Promise<Agent> {
  const response = await apiClient.post(`/agents/${id}/disable`);
  return response.data;
}

/** Enable an agent */
export async function enableAgent(id: string): Promise<Agent> {
  const response = await apiClient.post(`/agents/${id}/enable`);
  return response.data;
}

/** Get agent version history */
export async function getAgentVersions(id: string, page = 1, pageSize = 20) {
  const response = await apiClient.get(`/agents/${id}/versions?page=${page}&page_size=${pageSize}`);
  return response.data;
}

/** Rollback agent to specific version */
export async function rollbackAgent(id: string, versionNumber: number): Promise<Agent> {
  const response = await apiClient.post(`/agents/${id}/rollback?version_number=${versionNumber}`);
  return response.data;
}

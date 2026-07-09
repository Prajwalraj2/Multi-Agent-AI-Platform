/**
 * Approvals API Functions
 * 
 * API calls for human-in-the-loop approval management.
 */

import { apiClient } from "@/lib/api";
import type { Approval, PaginatedResponse } from "@/types";

export interface ApprovalFilters {
  page?: number;
  page_size?: number;
  status?: string;
  approval_type?: string;
  urgency?: string;
  agent_id?: string;
  pending_only?: boolean;
}

export interface ApprovalStats {
  total: number;
  pending: number;
  approved: number;
  rejected: number;
  expired: number;
  avg_response_time_hours: number;
}

/** List approvals with optional filters */
export async function listApprovals(filters: ApprovalFilters = {}): Promise<PaginatedResponse<Approval>> {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== "") {
      params.append(key, String(value));
    }
  });
  
  const response = await apiClient.get(`/approvals?${params.toString()}`);
  return response.data;
}

/** Get approval by ID */
export async function getApproval(id: string): Promise<Approval> {
  const response = await apiClient.get(`/approvals/${id}`);
  return response.data;
}

/** Approve a request */
export async function approveRequest(id: string, note?: string): Promise<Approval> {
  const response = await apiClient.post(`/approvals/${id}/approve`, { note });
  return response.data;
}

/** Reject a request */
export async function rejectRequest(id: string, reason: string, note?: string): Promise<Approval> {
  const response = await apiClient.post(`/approvals/${id}/reject`, { reason, note });
  return response.data;
}

/** Get pending approval count */
export async function getPendingCount(): Promise<{ count: number }> {
  const response = await apiClient.get("/approvals/pending");
  return response.data;
}

/** Get approval statistics */
export async function getApprovalStats(): Promise<ApprovalStats> {
  const response = await apiClient.get("/approvals/stats");
  return response.data;
}

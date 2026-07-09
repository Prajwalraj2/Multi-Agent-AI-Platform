/**
 * Approvals Hooks
 * 
 * React Query hooks for fetching and mutating approval data.
 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  listApprovals,
  getApproval,
  approveRequest,
  rejectRequest,
  getPendingCount,
  getApprovalStats,
  type ApprovalFilters,
} from "../api/approvals";
import { getApiErrorMessage } from "@/lib/api";

/** Query key factory */
export const approvalKeys = {
  all: ["approvals"] as const,
  lists: () => [...approvalKeys.all, "list"] as const,
  list: (filters: ApprovalFilters) => [...approvalKeys.lists(), filters] as const,
  details: () => [...approvalKeys.all, "detail"] as const,
  detail: (id: string) => [...approvalKeys.details(), id] as const,
  pending: () => [...approvalKeys.all, "pending"] as const,
  stats: () => [...approvalKeys.all, "stats"] as const,
};

/** Hook to fetch paginated approvals list */
export function useApprovals(filters: ApprovalFilters = {}) {
  return useQuery({
    queryKey: approvalKeys.list(filters),
    queryFn: () => listApprovals(filters),
  });
}

/** Hook to fetch a single approval */
export function useApproval(id: string) {
  return useQuery({
    queryKey: approvalKeys.detail(id),
    queryFn: () => getApproval(id),
    enabled: !!id,
  });
}

/** Hook to fetch pending approval count */
export function usePendingApprovals() {
  return useQuery({
    queryKey: approvalKeys.pending(),
    queryFn: getPendingCount,
    refetchInterval: 30000,
  });
}

/** Hook to fetch approval stats */
export function useApprovalStats() {
  return useQuery({
    queryKey: approvalKeys.stats(),
    queryFn: getApprovalStats,
  });
}

/** Hook to approve a request */
export function useApproveRequest() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, note }: { id: string; note?: string }) => 
      approveRequest(id, note),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: approvalKeys.lists() });
      queryClient.invalidateQueries({ queryKey: approvalKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: approvalKeys.pending() });
      toast.success("Request approved");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to reject a request */
export function useRejectRequest() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, reason, note }: { id: string; reason: string; note?: string }) => 
      rejectRequest(id, reason, note),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: approvalKeys.lists() });
      queryClient.invalidateQueries({ queryKey: approvalKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: approvalKeys.pending() });
      toast.success("Request rejected");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

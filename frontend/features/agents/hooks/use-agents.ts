/**
 * Agents Hooks
 * 
 * React Query hooks for fetching and mutating agent data.
 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  listAgents,
  getAgent,
  createAgent,
  updateAgent,
  deleteAgent,
  cloneAgent,
  disableAgent,
  enableAgent,
  type AgentFilters,
  type AgentCreateInput,
  type AgentUpdateInput,
} from "../api/agents";
import { getApiErrorMessage } from "@/lib/api";

/** Query key factory */
export const agentKeys = {
  all: ["agents"] as const,
  lists: () => [...agentKeys.all, "list"] as const,
  list: (filters: AgentFilters) => [...agentKeys.lists(), filters] as const,
  details: () => [...agentKeys.all, "detail"] as const,
  detail: (id: string) => [...agentKeys.details(), id] as const,
};

/** Hook to fetch paginated agents list */
export function useAgents(filters: AgentFilters = {}) {
  return useQuery({
    queryKey: agentKeys.list(filters),
    queryFn: () => listAgents(filters),
  });
}

/** Hook to fetch a single agent */
export function useAgent(id: string) {
  return useQuery({
    queryKey: agentKeys.detail(id),
    queryFn: () => getAgent(id),
    enabled: !!id,
  });
}

/** Hook to create a new agent */
export function useCreateAgent() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: AgentCreateInput) => createAgent(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      toast.success("Agent created successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to update an agent */
export function useUpdateAgent() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: AgentUpdateInput }) => 
      updateAgent(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      queryClient.invalidateQueries({ queryKey: agentKeys.detail(id) });
      toast.success("Agent updated successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to delete an agent */
export function useDeleteAgent() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (id: string) => deleteAgent(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      toast.success("Agent deleted successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to clone an agent */
export function useCloneAgent() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, name }: { id: string; name: string }) => cloneAgent(id, name),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      toast.success("Agent cloned successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to toggle agent status (enable/disable) */
export function useToggleAgentStatus() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, enable }: { id: string; enable: boolean }) => 
      enable ? enableAgent(id) : disableAgent(id),
    onSuccess: (_, { id, enable }) => {
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      queryClient.invalidateQueries({ queryKey: agentKeys.detail(id) });
      toast.success(`Agent ${enable ? "enabled" : "disabled"} successfully`);
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

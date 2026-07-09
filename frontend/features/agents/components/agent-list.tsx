/**
 * Agent List Component
 * 
 * Displays a grid of agent cards with loading and empty states.
 */

"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AgentCard } from "./agent-card";
import { EmptyState } from "@/components/shared/empty-state";
import { PageLoading } from "@/components/shared/loading-spinner";
import { useAgents, useToggleAgentStatus, useCloneAgent, useDeleteAgent } from "../hooks/use-agents";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PROTECTED_ROUTES } from "@/config/routes";
import type { AgentFilters } from "../api/agents";
import { Bot } from "lucide-react";

interface AgentListProps {
  filters?: AgentFilters;
}

export function AgentList({ filters = {} }: AgentListProps) {
  const router = useRouter();
  const { data, isLoading, error } = useAgents(filters);
  const toggleStatus = useToggleAgentStatus();
  const cloneAgent = useCloneAgent();
  const deleteAgent = useDeleteAgent();
  
  const [cloneDialogOpen, setCloneDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [cloneName, setCloneName] = useState("");

  if (isLoading) {
    return <PageLoading message="Loading agents..." />;
  }

  if (error) {
    return (
      <EmptyState
        icon={Bot}
        title="Failed to load agents"
        description="There was an error loading your agents. Please try again."
        action={{
          label: "Retry",
          onClick: () => window.location.reload(),
        }}
      />
    );
  }

  const agents = data?.items || [];

  if (agents.length === 0) {
    return (
      <EmptyState
        icon={Bot}
        title="No agents yet"
        description="Create your first AI agent to start automating tasks."
        action={{
          label: "Create Agent",
          onClick: () => router.push(PROTECTED_ROUTES.agentNew),
        }}
      />
    );
  }

  const handleToggleStatus = (id: string, enable: boolean) => {
    toggleStatus.mutate({ id, enable });
  };

  const handleCloneClick = (id: string) => {
    const agent = agents.find((a) => a.id === id);
    setSelectedAgentId(id);
    setCloneName(agent ? `${agent.name} (Copy)` : "");
    setCloneDialogOpen(true);
  };

  const handleCloneConfirm = () => {
    if (selectedAgentId && cloneName) {
      cloneAgent.mutate({ id: selectedAgentId, name: cloneName });
      setCloneDialogOpen(false);
      setSelectedAgentId(null);
      setCloneName("");
    }
  };

  const handleDeleteClick = (id: string) => {
    setSelectedAgentId(id);
    setDeleteDialogOpen(true);
  };

  const handleDeleteConfirm = () => {
    if (selectedAgentId) {
      deleteAgent.mutate(selectedAgentId);
      setDeleteDialogOpen(false);
      setSelectedAgentId(null);
    }
  };

  return (
    <>
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {agents.map((agent) => (
          <AgentCard
            key={agent.id}
            agent={agent}
            onToggleStatus={handleToggleStatus}
            onClone={handleCloneClick}
            onDelete={handleDeleteClick}
          />
        ))}
      </div>

      {/* Clone Dialog */}
      <Dialog open={cloneDialogOpen} onOpenChange={setCloneDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Clone Agent</DialogTitle>
            <DialogDescription>
              Create a copy of this agent with a new name.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="clone-name">New Agent Name</Label>
              <Input
                id="clone-name"
                value={cloneName}
                onChange={(e) => setCloneName(e.target.value)}
                placeholder="Enter name for the cloned agent"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCloneDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleCloneConfirm} disabled={!cloneName || cloneAgent.isPending}>
              {cloneAgent.isPending ? "Cloning..." : "Clone Agent"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Agent</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this agent? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteConfirm}
              disabled={deleteAgent.isPending}
            >
              {deleteAgent.isPending ? "Deleting..." : "Delete Agent"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}

/**
 * Agent Detail Page
 */

"use client";

import { use } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { PageLoading } from "@/components/shared/loading-spinner";
import { StatusBadge } from "@/components/shared/status-badge";
import { useAgent, useToggleAgentStatus, useDeleteAgent } from "@/features/agents";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { PROTECTED_ROUTES } from "@/config/routes";
import { formatDateTime, formatRelativeTime } from "@/lib/utils/format";
import {
  Settings,
  Play,
  Pause,
  Copy,
  Trash2,
  MoreVertical,
  Bot,
  Clock,
  Cpu,
  FileText,
} from "lucide-react";

interface PageProps {
  params: Promise<{ id: string }>;
}

export default function AgentDetailPage({ params }: PageProps) {
  const { id } = use(params);
  const router = useRouter();
  const { data: agent, isLoading, error } = useAgent(id);
  const toggleStatus = useToggleAgentStatus();
  const deleteAgent = useDeleteAgent();

  if (isLoading) {
    return <PageLoading message="Loading agent..." />;
  }

  if (error || !agent) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px]">
        <p className="text-muted-foreground">Agent not found</p>
        <Button variant="outline" className="mt-4" asChild>
          <Link href={PROTECTED_ROUTES.agents}>Back to Agents</Link>
        </Button>
      </div>
    );
  }

  const isDisabled = agent.status === "disabled";

  const handleToggleStatus = () => {
    toggleStatus.mutate({ id: agent.id, enable: isDisabled });
  };

  const handleDelete = () => {
    if (confirm("Are you sure you want to delete this agent?")) {
      deleteAgent.mutate(agent.id, {
        onSuccess: () => router.push(PROTECTED_ROUTES.agents),
      });
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={agent.name}>
        <div className="flex items-center gap-2">
          <StatusBadge status={agent.status} />
          <Button variant="outline" asChild>
            <Link href={PROTECTED_ROUTES.agentEdit(agent.id)}>
              <Settings className="mr-2 h-4 w-4" />
              Edit
            </Link>
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="outline" size="icon">
                <MoreVertical className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={handleToggleStatus}>
                {isDisabled ? (
                  <>
                    <Play className="mr-2 h-4 w-4" />
                    Enable Agent
                  </>
                ) : (
                  <>
                    <Pause className="mr-2 h-4 w-4" />
                    Disable Agent
                  </>
                )}
              </DropdownMenuItem>
              <DropdownMenuItem>
                <Copy className="mr-2 h-4 w-4" />
                Clone Agent
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={handleDelete} className="text-destructive">
                <Trash2 className="mr-2 h-4 w-4" />
                Delete Agent
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </PageHeader>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Description */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-5 w-5" />
                Description
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground">
                {agent.description || "No description provided"}
              </p>
            </CardContent>
          </Card>

          {/* Instructions */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Bot className="h-5 w-5" />
                Instructions
              </CardTitle>
            </CardHeader>
            <CardContent>
              <pre className="whitespace-pre-wrap text-sm text-muted-foreground bg-muted p-4 rounded-lg overflow-auto max-h-[400px]">
                {agent.instructions || "No instructions configured"}
              </pre>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Details */}
          <Card>
            <CardHeader>
              <CardTitle>Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Category</span>
                <Badge variant="outline">{agent.category}</Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Type</span>
                <Badge variant="outline">{agent.agent_type}</Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Model</span>
                <span className="flex items-center gap-1">
                  <Cpu className="h-4 w-4" />
                  {agent.model}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Version</span>
                <span>v{agent.current_version}</span>
              </div>
            </CardContent>
          </Card>

          {/* Timestamps */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-5 w-5" />
                Timeline
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <span className="text-sm text-muted-foreground">Created</span>
                <p className="font-medium">{formatDateTime(agent.created_at)}</p>
                <p className="text-xs text-muted-foreground">
                  {formatRelativeTime(agent.created_at)}
                </p>
              </div>
              <div>
                <span className="text-sm text-muted-foreground">Last Updated</span>
                <p className="font-medium">{formatDateTime(agent.updated_at)}</p>
                <p className="text-xs text-muted-foreground">
                  {formatRelativeTime(agent.updated_at)}
                </p>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

/**
 * Agent Card Component
 * 
 * Displays an agent summary in a card format with status and actions.
 */

"use client";

import Link from "next/link";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { StatusBadge } from "@/components/shared/status-badge";
import { PROTECTED_ROUTES } from "@/config/routes";
import { formatRelativeTime } from "@/lib/utils/format";
import type { Agent } from "@/types/api";
import {
  Bot,
  MoreVertical,
  Play,
  Pause,
  Copy,
  Trash2,
  Settings,
  Code,
  FileText,
  Briefcase,
} from "lucide-react";

interface AgentCardProps {
  agent: Agent;
  onToggleStatus?: (id: string, enable: boolean) => void;
  onClone?: (id: string) => void;
  onDelete?: (id: string) => void;
}

const categoryIcons: Record<string, typeof Bot> = {
  sdlc: Code,
  marketing: FileText,
  general: Bot,
  support: Briefcase,
};

export function AgentCard({ agent, onToggleStatus, onClone, onDelete }: AgentCardProps) {
  const Icon = categoryIcons[agent.category] || Bot;
  const isDisabled = agent.status === "disabled";

  return (
    <Card className="group hover:shadow-md transition-shadow">
      <CardHeader className="flex flex-row items-start justify-between space-y-0 pb-2">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
            <Icon className="h-5 w-5 text-primary" />
          </div>
          <div>
            <Link
              href={PROTECTED_ROUTES.agentDetail(agent.id)}
              className="font-semibold hover:underline"
            >
              {agent.name}
            </Link>
            <div className="flex items-center gap-2 mt-1">
              <Badge variant="outline" className="text-xs">
                {agent.agent_type}
              </Badge>
              <StatusBadge status={agent.status} />
            </div>
          </div>
        </div>
        
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" className="opacity-0 group-hover:opacity-100">
              <MoreVertical className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem asChild>
              <Link href={PROTECTED_ROUTES.agentDetail(agent.id)}>
                <Bot className="mr-2 h-4 w-4" />
                View Details
              </Link>
            </DropdownMenuItem>
            <DropdownMenuItem asChild>
              <Link href={PROTECTED_ROUTES.agentEdit(agent.id)}>
                <Settings className="mr-2 h-4 w-4" />
                Edit
              </Link>
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => onToggleStatus?.(agent.id, isDisabled)}>
              {isDisabled ? (
                <>
                  <Play className="mr-2 h-4 w-4" />
                  Enable
                </>
              ) : (
                <>
                  <Pause className="mr-2 h-4 w-4" />
                  Disable
                </>
              )}
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => onClone?.(agent.id)}>
              <Copy className="mr-2 h-4 w-4" />
              Clone
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem
              onClick={() => onDelete?.(agent.id)}
              className="text-destructive"
            >
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </CardHeader>
      
      <CardContent>
        <p className="text-sm text-muted-foreground line-clamp-2">
          {agent.description || "No description provided"}
        </p>
      </CardContent>
      
      <CardFooter className="text-xs text-muted-foreground">
        <div className="flex items-center justify-between w-full">
          <span>Model: {agent.model}</span>
          <span>Updated {formatRelativeTime(agent.updated_at)}</span>
        </div>
      </CardFooter>
    </Card>
  );
}

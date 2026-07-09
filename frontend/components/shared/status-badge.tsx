/**
 * Status Badge Component
 * 
 * Displays status with appropriate color coding for various entity types.
 */

import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { 
  AgentStatus, 
  TaskStatus, 
  ApprovalStatus,
  TaskPriority,
} from "@/types/api";

type StatusType = AgentStatus | TaskStatus | ApprovalStatus | TaskPriority | string;

interface StatusBadgeProps {
  status: StatusType;
  className?: string;
}

const statusVariants: Record<string, { variant: "default" | "secondary" | "destructive" | "outline"; className?: string }> = {
  // Agent statuses
  active: { variant: "default", className: "bg-green-500 hover:bg-green-500/80" },
  paused: { variant: "secondary", className: "bg-yellow-500 hover:bg-yellow-500/80 text-white" },
  disabled: { variant: "outline", className: "text-muted-foreground" },
  
  // Task statuses
  pending: { variant: "secondary" },
  queued: { variant: "secondary", className: "bg-blue-500 hover:bg-blue-500/80 text-white" },
  running: { variant: "default", className: "bg-blue-600 hover:bg-blue-600/80" },
  waiting_approval: { variant: "secondary", className: "bg-amber-500 hover:bg-amber-500/80 text-white" },
  completed: { variant: "default", className: "bg-green-500 hover:bg-green-500/80" },
  failed: { variant: "destructive" },
  cancelled: { variant: "outline", className: "text-muted-foreground" },
  
  // Approval statuses
  approved: { variant: "default", className: "bg-green-500 hover:bg-green-500/80" },
  rejected: { variant: "destructive" },
  expired: { variant: "outline", className: "text-muted-foreground" },
  
  // Priorities
  low: { variant: "outline" },
  medium: { variant: "secondary" },
  high: { variant: "secondary", className: "bg-orange-500 hover:bg-orange-500/80 text-white" },
  critical: { variant: "destructive" },
};

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const config = statusVariants[status] || { variant: "secondary" as const };
  
  const displayStatus = status
    .replace(/_/g, " ")
    .replace(/\b\w/g, (l) => l.toUpperCase());

  return (
    <Badge
      variant={config.variant}
      className={cn(config.className, className)}
    >
      {displayStatus}
    </Badge>
  );
}

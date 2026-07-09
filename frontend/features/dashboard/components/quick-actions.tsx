/**
 * Quick Actions Component
 * 
 * Provides quick access to common actions from the dashboard.
 */

"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { PROTECTED_ROUTES } from "@/config/routes";
import { Plus, Bot, ListTodo, Calendar } from "lucide-react";

export function QuickActions() {
  const actions = [
    {
      label: "New Agent",
      href: PROTECTED_ROUTES.agentNew,
      icon: Bot,
      variant: "default" as const,
    },
    {
      label: "Create Task",
      href: PROTECTED_ROUTES.tasks,
      icon: ListTodo,
      variant: "outline" as const,
    },
    {
      label: "New Schedule",
      href: PROTECTED_ROUTES.scheduleNew,
      icon: Calendar,
      variant: "outline" as const,
    },
  ];

  return (
    <div className="flex flex-wrap gap-2">
      {actions.map((action) => (
        <Button key={action.label} variant={action.variant} asChild>
          <Link href={action.href}>
            <action.icon className="mr-2 h-4 w-4" />
            {action.label}
          </Link>
        </Button>
      ))}
    </div>
  );
}

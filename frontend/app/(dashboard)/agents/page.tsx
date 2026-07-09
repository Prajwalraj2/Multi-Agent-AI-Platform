/**
 * Agents List Page
 */

import { type Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/shared/page-header";
import { AgentList } from "@/features/agents";
import { Button } from "@/components/ui/button";
import { PROTECTED_ROUTES } from "@/config/routes";
import { Plus } from "lucide-react";

export const metadata: Metadata = {
  title: "Agents | MACP",
  description: "Manage your AI agents",
};

export default function AgentsPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Agents"
        description="Create and manage your AI agents"
      >
        <Button asChild>
          <Link href={PROTECTED_ROUTES.agentNew}>
            <Plus className="mr-2 h-4 w-4" />
            New Agent
          </Link>
        </Button>
      </PageHeader>

      <AgentList />
    </div>
  );
}

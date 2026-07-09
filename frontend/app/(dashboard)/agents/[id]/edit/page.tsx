/**
 * Edit Agent Page
 */

"use client";

import { use } from "react";
import Link from "next/link";
import { PageHeader } from "@/components/shared/page-header";
import { PageLoading } from "@/components/shared/loading-spinner";
import { AgentForm, useAgent } from "@/features/agents";
import { Button } from "@/components/ui/button";
import { PROTECTED_ROUTES } from "@/config/routes";

interface PageProps {
  params: Promise<{ id: string }>;
}

export default function EditAgentPage({ params }: PageProps) {
  const { id } = use(params);
  const { data: agent, isLoading, error } = useAgent(id);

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

  return (
    <div className="flex flex-col gap-6 max-w-3xl">
      <PageHeader
        title={`Edit ${agent.name}`}
        description="Update your agent's configuration"
      />
      
      <AgentForm agent={agent} isEditing />
    </div>
  );
}

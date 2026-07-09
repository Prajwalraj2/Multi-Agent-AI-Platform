/**
 * Create Agent Page
 */

import { type Metadata } from "next";
import { PageHeader } from "@/components/shared/page-header";
import { AgentForm } from "@/features/agents";

export const metadata: Metadata = {
  title: "Create Agent | MACP",
  description: "Create a new AI agent",
};

export default function NewAgentPage() {
  return (
    <div className="flex flex-col gap-6 max-w-3xl">
      <PageHeader
        title="Create Agent"
        description="Configure a new AI agent for your organization"
      />
      
      <AgentForm />
    </div>
  );
}

/**
 * Agent Form Component
 * 
 * Form for creating or editing an agent with validation.
 */

"use client";

import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useCreateAgent, useUpdateAgent } from "../hooks/use-agents";
import { PROTECTED_ROUTES } from "@/config/routes";
import type { Agent } from "@/types/api";
import { Loader2 } from "lucide-react";

const agentSchema = z.object({
  name: z.string().min(1, "Name is required").max(100),
  description: z.string().max(500).optional(),
  category: z.string().min(1, "Category is required"),
  agent_type: z.string().min(1, "Agent type is required"),
  model: z.string().min(1, "Model is required"),
  instructions: z.string().max(10000).optional(),
});

type AgentFormData = z.infer<typeof agentSchema>;

interface AgentFormProps {
  agent?: Agent;
  isEditing?: boolean;
}

const categories = [
  { value: "sdlc", label: "Software Development" },
  { value: "marketing", label: "Marketing" },
  { value: "sales", label: "Sales" },
  { value: "support", label: "Customer Support" },
  { value: "analytics", label: "Analytics" },
  { value: "general", label: "General Purpose" },
];

const agentTypes = [
  { value: "general", label: "General Purpose" },
  { value: "developer", label: "Developer" },
  { value: "content", label: "Content Creator" },
  { value: "ceo", label: "CEO / Coordinator" },
];

const models = [
  { value: "gpt-4o", label: "GPT-4o" },
  { value: "gpt-4o-mini", label: "GPT-4o Mini" },
  { value: "gpt-4-turbo", label: "GPT-4 Turbo" },
  { value: "claude-3-opus", label: "Claude 3 Opus" },
  { value: "claude-3-sonnet", label: "Claude 3 Sonnet" },
];

export function AgentForm({ agent, isEditing = false }: AgentFormProps) {
  const router = useRouter();
  const createAgent = useCreateAgent();
  const updateAgent = useUpdateAgent();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<AgentFormData>({
    resolver: zodResolver(agentSchema),
    defaultValues: {
      name: agent?.name || "",
      description: agent?.description || "",
      category: agent?.category || "",
      agent_type: agent?.agent_type || "",
      model: agent?.model || "gpt-4o-mini",
      instructions: agent?.instructions || "",
    },
  });

  const onSubmit = async (data: AgentFormData) => {
    try {
      if (isEditing && agent) {
        await updateAgent.mutateAsync({ id: agent.id, data });
        router.push(PROTECTED_ROUTES.agentDetail(agent.id));
      } else {
        const newAgent = await createAgent.mutateAsync(data);
        router.push(PROTECTED_ROUTES.agentDetail(newAgent.id));
      }
    } catch {
      // Error handled by mutation
    }
  };

  const isPending = createAgent.isPending || updateAgent.isPending;

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Basic Information</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="name">Name *</Label>
            <Input
              id="name"
              placeholder="e.g., Developer Agent"
              {...register("name")}
            />
            {errors.name && (
              <p className="text-sm text-destructive">{errors.name.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="description">Description</Label>
            <Textarea
              id="description"
              placeholder="What does this agent do?"
              rows={3}
              {...register("description")}
            />
            {errors.description && (
              <p className="text-sm text-destructive">{errors.description.message}</p>
            )}
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label>Category *</Label>
              <Select
                value={watch("category")}
                onValueChange={(value) => value && setValue("category", value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select category" />
                </SelectTrigger>
                <SelectContent>
                  {categories.map((cat) => (
                    <SelectItem key={cat.value} value={cat.value}>
                      {cat.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.category && (
                <p className="text-sm text-destructive">{errors.category.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label>Agent Type *</Label>
              <Select
                value={watch("agent_type")}
                onValueChange={(value) => value && setValue("agent_type", value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select type" />
                </SelectTrigger>
                <SelectContent>
                  {agentTypes.map((type) => (
                    <SelectItem key={type.value} value={type.value}>
                      {type.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.agent_type && (
                <p className="text-sm text-destructive">{errors.agent_type.message}</p>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Model Configuration</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>Model *</Label>
            <Select
              value={watch("model")}
              onValueChange={(value) => value && setValue("model", value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Select model" />
              </SelectTrigger>
              <SelectContent>
                {models.map((model) => (
                  <SelectItem key={model.value} value={model.value}>
                    {model.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {errors.model && (
              <p className="text-sm text-destructive">{errors.model.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="instructions">Instructions</Label>
            <Textarea
              id="instructions"
              placeholder="Provide detailed instructions for how this agent should behave..."
              rows={6}
              {...register("instructions")}
            />
            <p className="text-xs text-muted-foreground">
              These instructions define the agent&apos;s personality, capabilities, and constraints.
            </p>
            {errors.instructions && (
              <p className="text-sm text-destructive">{errors.instructions.message}</p>
            )}
          </div>
        </CardContent>
      </Card>

      <div className="flex justify-end gap-4">
        <Button
          type="button"
          variant="outline"
          onClick={() => router.back()}
        >
          Cancel
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              {isEditing ? "Saving..." : "Creating..."}
            </>
          ) : (
            isEditing ? "Save Changes" : "Create Agent"
          )}
        </Button>
      </div>
    </form>
  );
}

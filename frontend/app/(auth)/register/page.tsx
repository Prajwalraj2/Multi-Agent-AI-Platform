/**
 * Register Page
 */

import { type Metadata } from "next";
import { RegisterForm } from "@/features/auth";

export const metadata: Metadata = {
  title: "Create Account | MACP",
  description: "Create a new Multi-Agentic Company Platform account",
};

export default function RegisterPage() {
  return (
    <div className="space-y-6">
      <div className="text-center">
        <h1 className="text-2xl font-bold">Create an account</h1>
        <p className="text-muted-foreground mt-1">
          Get started with your AI-powered workspace
        </p>
      </div>
      <RegisterForm />
    </div>
  );
}

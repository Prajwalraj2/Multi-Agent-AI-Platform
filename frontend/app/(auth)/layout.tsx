/**
 * Auth Layout
 * 
 * Layout for authentication pages (login, register, etc.)
 * Centered card layout without dashboard navigation.
 */

import { type ReactNode } from "react";
import { Bot } from "lucide-react";
import Link from "next/link";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-muted/40 px-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="flex flex-col items-center mb-8">
          <Link href="/" className="flex items-center gap-2 mb-2">
            <Bot className="h-10 w-10 text-primary" />
            <span className="text-2xl font-bold">MACP</span>
          </Link>
          <p className="text-muted-foreground text-center">
            Multi-Agentic Company Platform
          </p>
        </div>

        {/* Auth Card */}
        <div className="bg-card rounded-lg border shadow-sm p-6">
          {children}
        </div>

        {/* Footer */}
        <p className="mt-6 text-center text-sm text-muted-foreground">
          &copy; {new Date().getFullYear()} MACP. All rights reserved.
        </p>
      </div>
    </div>
  );
}

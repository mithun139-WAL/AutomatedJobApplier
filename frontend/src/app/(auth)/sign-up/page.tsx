"use client";

import React, { useState } from "react";
import Link from "next/link";
import api from "@/lib/api";

export default function SignUpPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsLoading(true);

    try {
      await api.post("/auth/sign-up", { full_name: fullName, email, password });
      // After successful signup, redirect to login
      window.location.href = "/sign-in";
    } catch (err: any) {
      console.error("Sign up failed:", err);
      setError(err.message || "Failed to create account. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Create account</h1>
        <p className="text-sm text-secondary mt-1">Start managing your job search</p>
      </div>

      <form
        className="space-y-4"
        onSubmit={handleSubmit}
      >
        {error && (
          <div className="rounded-md bg-error/10 p-3 text-sm text-error">
            {error}
          </div>
        )}
        <div>
          <label htmlFor="name" className="text-sm font-medium text-foreground">Full Name</label>
          <input id="name" type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" placeholder="John Doe" />
        </div>
        <div>
          <label htmlFor="email" className="text-sm font-medium text-foreground">Email</label>
          <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" placeholder="you@example.com" />
        </div>
        <div>
          <label htmlFor="password" className="text-sm font-medium text-foreground">Password</label>
          <input id="password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" placeholder="Create a password" />
        </div>
        <button type="submit" disabled={isLoading} className="inline-flex w-full items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors">
          {isLoading ? "Creating..." : "Create Account"}
        </button>
      </form>

      <div className="text-center text-sm text-secondary">
        Already have an account?{" "}
        <Link href="/sign-in" className="text-primary hover:underline">Sign in</Link>
      </div>
    </div>
  );
}

"use client";

import React from "react";
import Link from "next/link";

export default function ForgotPasswordPage() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Reset password</h1>
        <p className="text-sm text-secondary mt-1">We'll send you a reset link</p>
      </div>
      <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); }}>
        <div>
          <label htmlFor="email" className="text-sm font-medium text-foreground">Email</label>
          <input id="email" type="email" required className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" placeholder="you@example.com" />
        </div>
        <button type="submit" className="inline-flex w-full items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors">Send Reset Link</button>
      </form>
      <div className="text-center text-sm text-secondary">
        <Link href="/sign-in" className="text-primary hover:underline">Back to sign in</Link>
      </div>
    </div>
  );
}

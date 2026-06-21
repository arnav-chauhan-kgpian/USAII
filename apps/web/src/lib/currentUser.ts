"use client";
import { useEffect, useState } from "react";

export interface CurrentUser {
  name: string;
  email: string;
  role: string;
}

const KEY = "sentinel_current_user";

export function saveCurrentUser(user: CurrentUser): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(user));
  } catch {
    /* ignore (SSR / disabled storage) */
  }
}

export function readCurrentUser(): CurrentUser | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as CurrentUser) : null;
  } catch {
    return null;
  }
}

export function clearCurrentUser(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}

/**
 * Hydration-safe current-user hook.
 *
 * Returns `fallback` on the server and the first client render (so the markup
 * matches), then swaps to the stored user after mount. No hydration mismatch.
 */
export function useCurrentUser(fallback: CurrentUser): CurrentUser {
  const [user, setUser] = useState<CurrentUser>(fallback);
  useEffect(() => {
    const stored = readCurrentUser();
    if (stored) setUser(stored);
  }, []);
  return user;
}

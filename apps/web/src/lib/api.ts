/**
 * Sentinel API client.
 *
 * Calls the FastAPI backend through RELATIVE `/api/v1/*` URLs, which Next.js
 * rewrites (server-side) to the API service. This keeps every request
 * same-origin from the browser's view — so the httpOnly JWT cookie set on
 * login flows back cleanly with no CORS/SameSite cross-site problems on Render.
 */

/** Thrown for HTTP error responses (4xx/5xx) — carries the status code. */
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

const TIMEOUT_MS = 12_000;

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  // Abort if the API hangs (free-tier cold start / unreachable) so callers never
  // wait forever — the timeout surfaces as a normal (non-ApiError) network error.
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init.headers ?? {}) },
      credentials: "include",
      signal: controller.signal,
    });
  } finally {
    clearTimeout(timer);
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export interface AuthResponse {
  access_token: string;
  user: { id: string; email: string; full_name: string; role: string };
}

export const api = {
  register: (email: string, password: string, full_name: string) =>
    request<AuthResponse>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name }),
    }),

  login: (email: string, password: string) =>
    request<AuthResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  logout: () => request<{ ok: boolean }>("/api/v1/auth/logout", { method: "POST" }),

  me: () => request<AuthResponse["user"]>("/api/v1/auth/me"),

  programs: () => request<{ count: number; programs: unknown[] }>("/api/v1/programs"),

  evaluate: (profile: Record<string, unknown>, citizen_id?: string, program_code?: string) =>
    request<{ summary: unknown; results: unknown[] }>("/api/v1/eligibility/evaluate", {
      method: "POST",
      body: JSON.stringify({ profile, citizen_id, program_code }),
    }),

  verifyAudit: (auditId: string) =>
    request<{ integrity_ok: boolean }>(`/api/v1/audit/${auditId}/verify`),
};

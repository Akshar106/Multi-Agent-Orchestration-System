// Browser-side client. Calls go to this app's /api/v1 proxy, never to the router directly.

import type { CatalogApp, Role, RouteResponse } from "./types";

export const MAX_QUERY_CHARS = 500;

export class ApiError extends Error {
  constructor(message: string, public status?: number) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api/v1/${path}`, {
      ...init,
      headers: { "content-type": "application/json", ...init?.headers },
      signal: AbortSignal.timeout(20_000),
    });
  } catch {
    throw new ApiError("We couldn't reach the App Finder. Check your connection and try again.");
  }
  if (!res.ok) {
    throw new ApiError(
      res.status === 422
        ? `Please describe what you need in ${MAX_QUERY_CHARS} characters or fewer.`
        : "The App Finder is temporarily unavailable. Please try again in a moment.",
      res.status,
    );
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export function routeQuery(query: string, role: Role): Promise<RouteResponse> {
  return request("route", { method: "POST", body: JSON.stringify({ query, role }) });
}

export function sendFeedback(requestId: string, taskIndex: number, appId: string, helpful: boolean): Promise<void> {
  return request("feedback", {
    method: "POST",
    body: JSON.stringify({ request_id: requestId, task_index: taskIndex, app_id: appId, helpful }),
  });
}

export function listApps(): Promise<CatalogApp[]> {
  return request("apps");
}

// Mirrors oneiu_router/models.py — keep the two in sync.

export type Role = "student" | "faculty" | "staff";

export type Status =
  | "routed" // at least one task has an app
  | "clarify" // too vague — ask the question, show suggestions
  | "suggest" // the LLM was unavailable — closest apps, not a confident answer
  | "no_app" // an IU need no app in the catalog handles
  | "out_of_scope" // not about IU services
  | "gibberish"
  | "invalid";

export interface AppRef {
  id: string;
  name: string;
  url: string;
}

export interface TaskResult {
  text: string;
  app: AppRef | null; // null: this part of the request has no app
  reason: string | null;
  alternatives: AppRef[];
}

export interface RouteResponse {
  request_id: string;
  status: Status;
  tasks: TaskResult[];
  suggestions: AppRef[];
  message: string | null;
  clarifying_question: string | null;
  meta: {
    decided_by: "llm" | "fast_path" | "cache" | "fallback" | "rules";
    degraded: boolean;
    latency_ms: number;
    timings_ms: Record<string, number>;
    catalog_version: string;
  };
}

export interface CatalogApp {
  id: string;
  name: string;
  url: string;
  category: string;
  summary: string;
}

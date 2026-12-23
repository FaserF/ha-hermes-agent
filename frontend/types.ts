export interface HassLike {
  callWS<T = unknown>(msg: Record<string, unknown>): Promise<T>;
  callService?(domain: string, service: string, data?: Record<string, unknown>): Promise<unknown>;
  states?: Record<string, { state: string; attributes: Record<string, unknown> }>;
  entities?: Record<string, { hidden?: boolean; hidden_by?: string | null; area_id?: string | null }>;
}

export interface HermesSnapshot {
  online: boolean;
  models_count: number;
  skills_count: number;
  toolsets_count: number;
  sessions: Array<{ id?: string; session_id?: string; title?: string; updated_at?: string }>;
  jobs: Array<{ id?: string; job_id?: string; name?: string; enabled?: boolean; status?: string }>;
}





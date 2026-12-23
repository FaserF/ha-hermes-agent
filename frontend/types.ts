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
  omniroute_briefing?: string;
}

export interface TvScreensaverSettings {
  interval_seconds: number;
  wallpaper_source: string;
  subreddits: string;
  custom_url: string;
  dim_percent: number;
  ken_burns: boolean;
  oled_shift: boolean;
  show_weather: boolean;
  show_smarthome: boolean;
  show_agents: boolean;
  show_media: boolean;
  show_seconds: boolean;
  energy_saver: boolean;
}

export interface TvWallpaper {
  url: string;
  title: string;
  source: string;
  reason?: string;
  theme?: string;
}

export interface TvInsightCard {
  category: string;
  icon?: string;
  title: string;
  subtitle: string;
  accent_hex?: string;
  qr_url?: string;
}

export interface TvScreensaverPayload {
  ok: boolean;
  fallback?: boolean;
  settings?: TvScreensaverSettings;
  wallpapers?: TvWallpaper[];
  insights?: TvInsightCard[];
  kpis?: string[];
  weather_formatted?: string;
  weather_subtitle?: string;
  hourly_forecast?: Array<{ time: string; icon: string; temp: string }>;
  commute_status?: string;
}

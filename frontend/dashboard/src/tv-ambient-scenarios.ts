import type { HassLike } from "../../shared/types";

export type TvScenario = "ambient" | "media" | "morning" | "night-clock" | "energy" | "news";

export const SCENARIO_CYCLE: TvScenario[] = ["ambient", "media", "morning", "night-clock", "energy", "news"];

export const SCENARIO_LABELS: Record<TvScenario, string> = {
  ambient: "AMBIENT",
  media: "MEDIA PLAYBACK",
  morning: "MORGEN & S6",
  "night-clock": "WOHNZIMMER UHR",
  energy: "ENERGIE & HAUS",
  news: "NEWS & BRIEFING",
};

export interface ActiveMediaInfo {
  entityId: string;
  title: string;
  subtitle: string;
  source: string;
  artUrl: string;
  progressPct: number;
}

export function getActiveMedia(hass: HassLike | undefined, mediaEntities: string[]): ActiveMediaInfo | undefined {
  if (!hass?.states) return undefined;
  for (const id of mediaEntities) {
    const st = hass.states[id];
    if (!st || st.state !== "playing") continue;
    const attr = st.attributes ?? {};
    const title = String(attr.media_title || attr.friendly_name || "Wiedergabe");
    const subParts = [attr.media_artist, attr.media_series_title, attr.media_album_name].filter((x) => typeof x === "string" && x.trim());
    const dur = Number(attr.media_duration || 0);
    const pos = Number(attr.media_position || 0);
    const progressPct = dur > 0 ? Math.min(100, Math.max(0, (pos / dur) * 100)) : 0;
    const art = typeof attr.entity_picture === "string" ? attr.entity_picture : "";
    return {
      entityId: id,
      title,
      subtitle: subParts.join(" • ") || String(attr.app_name || attr.friendly_name || ""),
      source: String(attr.app_name || attr.friendly_name || id.replace("media_player.", "")),
      artUrl: art,
      progressPct,
    };
  }
  return undefined;
}

export function getActiveLights(hass: HassLike | undefined): string[] {
  if (!hass?.states) return [];
  return Object.entries(hass.states)
    .filter(([id, st]) => id.startsWith("light.") && st.state === "on" && !id.endsWith("_all") && st.attributes?.entity_id === undefined)
    .map(([id, st]) => String(st.attributes?.friendly_name || id.replace("light.", "")));
}

export function resolveActiveScenario(params: {
  configuredMode?: string;
  overrideMode?: string;
  now: Date;
  hasWarning: boolean;
  mediaActive: boolean;
  powerWatts: number;
  appliancesCount: number;
}): { scenario: TvScenario; isAuto: boolean } {
  const manual = (params.overrideMode && params.overrideMode !== "auto" ? params.overrideMode : params.configuredMode) || "auto";
  if (manual !== "auto" && SCENARIO_CYCLE.includes(manual as TvScenario)) {
    return { scenario: manual as TvScenario, isAuto: false };
  }
  const hour = params.now.getHours();
  if (params.mediaActive) return { scenario: "media", isAuto: true };
  if (params.hasWarning) return { scenario: "ambient", isAuto: true };
  if (hour >= 23 || hour < 5) return { scenario: "night-clock", isAuto: true };
  if (params.appliancesCount > 0 || params.powerWatts >= 1800) return { scenario: "energy", isAuto: true };
  if (hour >= 5 && hour < 10) return { scenario: "morning", isAuto: true };
  return { scenario: "ambient", isAuto: true };
}

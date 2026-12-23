import qrcode from "qrcode-generator";
import type { HassLike } from "../../types";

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

const HIDDEN_LIGHT_EXCLUSIONS = new Set([
  "light.stehlampe_oben",
  "light.stehlampe_unten",
]);

const _qrCache = new Map<string, string>();

export function buildQrDataUrl(url: string | undefined): string {
  if (!url || !/^https?:\/\//i.test(url)) return "";
  const hit = _qrCache.get(url);
  if (hit) return hit;
  try {
    const qr = qrcode(0, "M");
    qr.addData(url);
    qr.make();
    const dataUrl = qr.createDataURL(3, 2);
    if (_qrCache.size > 40) _qrCache.clear();
    _qrCache.set(url, dataUrl);
    return dataUrl;
  } catch {
    return "";
  }
}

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

export function isEntityHidden(hass: HassLike | undefined, entityId: string): boolean {
  const reg = hass?.entities?.[entityId];
  if (reg?.hidden || reg?.hidden_by) return true;
  if (HIDDEN_LIGHT_EXCLUSIONS.has(entityId)) return true;
  return false;
}

export function getActiveLights(hass: HassLike | undefined): string[] {
  if (!hass?.states) return [];
  return Object.entries(hass.states)
    .filter(([id, st]) => {
      if (!id.startsWith("light.") || st.state !== "on") return false;
      if (isEntityHidden(hass, id)) return false;
      if (id.endsWith("_all") || id.includes("xiaomi_ax3600") || id.includes("_segment_")) return false;
      return true;
    })
    .map(([id, st]) => String(st.attributes?.friendly_name || id.replace("light.", "")));
}

export function formatCalendarDateDe(rawStart: string, allDayFlag = false): { label: string; isAllDay: boolean; sortMs: number } {
  const s = rawStart.trim();
  if (!s) return { label: "", isAllDay: allDayFlag, sortMs: Number.MAX_SAFE_INTEGER };
  const dateOnlyMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  const dtMatch = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?/.exec(s);
  if (dateOnlyMatch) {
    const [, y, m, d] = dateOnlyMatch;
    const sortMs = new Date(Number(y), Number(m) - 1, Number(d)).getTime();
    return { label: `${d}.${m}.${y}`, isAllDay: true, sortMs };
  }
  if (dtMatch) {
    const [, y, m, d, hh, mm] = dtMatch;
    const isMidnight = hh === "00" && mm === "00";
    const isAllDay = allDayFlag || isMidnight;
    const sortMs = new Date(Number(y), Number(m) - 1, Number(d), Number(hh), Number(mm)).getTime();
    return {
      label: isAllDay ? `${d}.${m}.${y}` : `${d}.${m}.${y} · ${hh}:${mm} Uhr`,
      isAllDay,
      sortMs,
    };
  }
  return { label: s, isAllDay: allDayFlag, sortMs: Number.MAX_SAFE_INTEGER };
}

const WASTE_KEYWORDS = [
  "restmüll", "restmuell", "gelber sack", "gelbe tonne", "papier", "papiertonne",
  "biomüll", "biomuell", "biotonne", "müll", "muell", "abfuhr", "sperrmüll", "tonne",
];

function isWasteEvent(title: string): boolean {
  const lower = title.trim().toLowerCase();
  return WASTE_KEYWORDS.some((kw) => lower.includes(kw));
}

function isSameDay(aMs: number, b: Date): boolean {
  const a = new Date(aMs);
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

export function getSortedCalendarEvents(
  hass: HassLike | undefined,
  calendarEntities: string[],
  now: Date = new Date(),
): Array<{ category: string; icon: string; title: string; subtitle: string; accent_hex: string }> {
  const tomorrow = new Date(now);
  tomorrow.setDate(now.getDate() + 1);
  const hour = now.getHours();
  const events: Array<{ title: string; subtitle: string; category: string; accentHex: string; isAllDay: boolean; sortMs: number }> = [];
  for (const calId of calendarEntities) {
    const st = hass?.states?.[calId];
    const msg = st?.attributes?.message;
    if (typeof msg !== "string" || !msg.trim()) continue;
    const title = msg.trim();
    const rawStart = typeof st?.attributes?.start_time === "string" ? st.attributes.start_time : "";
    const allDayFlag = Boolean(st?.attributes?.all_day);
    const { label, isAllDay, sortMs } = formatCalendarDateDe(rawStart, allDayFlag);
    const waste = isWasteEvent(title);
    if (waste && sortMs !== Number.MAX_SAFE_INTEGER && isSameDay(sortMs, now) && hour >= 9) {
      continue;
    }
    const desc = typeof st?.attributes?.description === "string" ? st.attributes.description.trim() : "";
    const loc = typeof st?.attributes?.location === "string" ? st.attributes.location.trim() : "";
    const extra = [desc, loc].filter(Boolean).join(" · ");
    let category = isAllDay ? "KALENDER • GANZTÄGIG" : "KALENDER";
    let subtitle = [label || calId.replace("calendar.", ""), extra].filter(Boolean).join(" · ");
    let accentHex = "#A78BFA";
    if (waste && sortMs !== Number.MAX_SAFE_INTEGER && isSameDay(sortMs, now) && hour < 9) {
      category = "HEUTE FRÜH • ABFUHR";
      subtitle = `Abholung heute Morgen — Tonne prüfen! · ${label}`;
      accentHex = "#F97316";
    } else if (waste && sortMs !== Number.MAX_SAFE_INTEGER && isSameDay(sortMs, tomorrow) && hour >= 17) {
      category = "MORGEN FRÜH • ABFUHR";
      subtitle = `Tonne rausstellen! · ${label}`;
      accentHex = "#FB923C";
    }
    events.push({ title, subtitle, category, accentHex, isAllDay, sortMs });
  }
  events.sort((a, b) => {
    if (a.isAllDay !== b.isAllDay) return a.isAllDay ? 1 : -1;
    return a.sortMs - b.sortMs;
  });
  return events.map((ev) => ({
    category: ev.category,
    icon: "📅",
    title: ev.title,
    subtitle: ev.subtitle,
    accent_hex: ev.accentHex,
  }));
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

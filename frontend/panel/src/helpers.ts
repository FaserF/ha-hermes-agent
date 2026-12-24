import type { BarComparisonItem, DonutSegment, HaStatusTone } from "@faserf/ha-ui";
import type { HassLike, HermesSnapshot } from "../../types";

export interface HermesEntityDiag {
  entityId: string;
  domain: string;
  name: string;
  state: string;
  unit?: string;
  tone: HaStatusTone;
  isToggleable: boolean;
}

export function extractHermesDiagnostics(hass?: HassLike): HermesEntityDiag[] {
  const states = hass?.states ?? {};
  return Object.entries(states)
    .filter(([id]) => id.includes("hermes"))
    .sort(([a], [b]) => a.localeCompare(b))
    .slice(0, 12)
    .map(([entityId, obj]) => {
      const domain = entityId.split(".")[0] ?? "entity";
      const attrs = obj.attributes ?? {};
      const friendly = typeof attrs.friendly_name === "string" ? attrs.friendly_name : entityId;
      const unit = typeof attrs.unit_of_measurement === "string" ? attrs.unit_of_measurement : undefined;
      const rawState = String(obj.state ?? "unknown");
      const lower = rawState.toLowerCase();
      let tone: HaStatusTone = "neutral";
      if (["on", "online", "connected", "healthy", "ready", "ok"].includes(lower)) tone = "pos";
      else if (["off", "idle", "standby", "paused"].includes(lower)) tone = "warn";
      else if (["unavailable", "error", "failed", "unreachable", "offline"].includes(lower)) tone = "neg";
      return {
        entityId,
        domain,
        name: friendly,
        state: rawState,
        unit,
        tone,
        isToggleable: domain === "switch",
      };
    });
}

export function findNumericState(hass: HassLike | undefined, suffix: string): number | null {
  const states = hass?.states ?? {};
  const match = Object.keys(states).find((id) => id.includes("hermes") && id.endsWith(suffix));
  if (!match) return null;
  const num = Number(states[match].state);
  return Number.isFinite(num) ? num : null;
}

export function buildJobDonutSegments(snap: HermesSnapshot): DonutSegment[] {
  const enabled = snap.jobs.filter((j) => j.enabled !== false).length;
  const paused = snap.jobs.filter((j) => j.enabled === false).length;
  const segments: DonutSegment[] = [];
  if (enabled > 0) segments.push({ label: "Enabled", value: enabled, color: "var(--faserf-ok)" });
  if (paused > 0) segments.push({ label: "Paused", value: paused, color: "var(--faserf-warn)" });
  if (segments.length === 0) {
    segments.push({ label: "Sessions", value: Math.max(snap.sessions.length, 0), color: "var(--faserf-accent)" });
  }
  return segments;
}

export function buildInventoryBars(snap: HermesSnapshot): BarComparisonItem[] {
  return [
    { label: "Models", value: snap.models_count, color: "var(--faserf-accent)" },
    { label: "Skills", value: snap.skills_count, color: "var(--faserf-info)" },
    { label: "Toolsets", value: snap.toolsets_count, color: "var(--faserf-ok)" },
    { label: "Sessions", value: snap.sessions.length, color: "var(--faserf-warn)" },
    { label: "Scheduled Jobs", value: snap.jobs.length, color: "var(--faserf-accent-300)" },
  ];
}

export function appendHistoryPoint(history: number[], value: number, maxPoints = 12): number[] {
  if (!Number.isFinite(value)) return history;
  const next = [...history, value];
  return next.length > maxPoints ? next.slice(next.length - maxPoints) : next;
}

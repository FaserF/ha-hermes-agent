import { describe, expect, it } from "vitest";
import { resolveInitialPanelRoute } from "@faserf/ha-ui";
import {
  appendHistoryPoint,
  buildInventoryBars,
  buildJobDonutSegments,
  extractHermesDiagnostics,
} from "./helpers";
import type { HermesSnapshot } from "../../types";

const sampleSnap: HermesSnapshot = {
  online: true,
  models_count: 12,
  skills_count: 28,
  toolsets_count: 7,
  sessions: [{ id: "s1", title: "Home Audit" }],
  jobs: [
    { id: "j1", name: "Nightly Backup", enabled: true, status: "idle" },
    { id: "j2", name: "Morning Digest", enabled: false, status: "paused" },
  ],
};

describe("ha-hermes-agent", () => {
  it("resolves initial panel route", () => {
    expect(resolveInitialPanelRoute({ startTab: "overview" }, "")).toEqual({
      tab: "overview",
      sysTab: "config",
    });
  });

  it("extracts hermes entity diagnostics with tones and toggle flags", () => {
    const diag = extractHermesDiagnostics({
      callWS: async <T,>() => ({}) as T,
      states: {
        "sensor.hermes_latency_ms": {
          state: "42",
          attributes: { friendly_name: "Hermes Latency", unit_of_measurement: "ms" },
        },
        "switch.hermes_autonomous": {
          state: "on",
          attributes: { friendly_name: "Autonomous Execution" },
        },
        "light.kitchen": {
          state: "on",
          attributes: { friendly_name: "Kitchen Light" },
        },
      },
    });
    expect(diag).toHaveLength(2);
    expect(diag[0].entityId).toBe("sensor.hermes_latency_ms");
    expect(diag[0].isToggleable).toBe(false);
    expect(diag[1].entityId).toBe("switch.hermes_autonomous");
    expect(diag[1].tone).toBe("pos");
    expect(diag[1].isToggleable).toBe(true);
  });

  it("builds job donut segments and inventory bars", () => {
    const donut = buildJobDonutSegments(sampleSnap);
    expect(donut.map((d) => [d.label, d.value])).toEqual([
      ["Enabled", 1],
      ["Paused", 1],
    ]);
    const bars = buildInventoryBars(sampleSnap);
    expect(bars.find((b) => b.label === "Models")?.value).toBe(12);
    expect(bars.find((b) => b.label === "Scheduled Jobs")?.value).toBe(2);
  });

  it("bounds history series length", () => {
    let hist: number[] = [];
    for (let i = 0; i < 15; i++) hist = appendHistoryPoint(hist, i, 12);
    expect(hist).toHaveLength(12);
    expect(hist[0]).toBe(3);
    expect(hist[11]).toBe(14);
  });
});

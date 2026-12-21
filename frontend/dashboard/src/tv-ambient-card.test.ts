import { describe, expect, it, vi } from "vitest";
import "./index";
import { buildQrDataUrl, getActiveLights, getSortedCalendarEvents, resolveActiveScenario } from "./tv-ambient-scenarios";

describe("hermes-tv-ambient-card", () => {
  it("switches to media playback hero automatically when TV is playing", async () => {
    const el = document.createElement("hermes-tv-ambient-card") as HTMLElement & {
      hass: Record<string, unknown>;
      setConfig: (c: Record<string, unknown>) => void;
      updateComplete: Promise<boolean>;
    };
    el.setConfig({});
    el.hass = {
      callWS: vi.fn().mockResolvedValue({
        ok: true,
        settings: { show_seconds: true, show_weather: true, show_smarthome: true, show_agents: true, show_media: true, energy_saver: true, ken_burns: false, oled_shift: false, dim_percent: 30, interval_seconds: 60 },
        wallpapers: [{ url: "https://example.com/wp.jpg", title: "Test Peak", source: "Test" }],
        insights: [{ category: "NEWS", title: "Headline One", subtitle: "Summary one", accent_hex: "#38BDF8" }],
        kpis: ["🌡️ 18°C"],
      }),
      states: {
        "weather.ebersberg_ebersberg": { state: "sunny", attributes: { temperature: 21 } },
        "sensor.db_infoscreen_zorneding_via_starnberg_nord_leave_now_alarm": { state: "in 6 min", attributes: {} },
        "media_player.smart_tv_pro": { state: "playing", attributes: { media_title: "Dune Part Two" } },
        "sensor.shellypro3em_007007427c18_leistung": { state: "420", attributes: {} },
        "light.wohnzimmer": { state: "on", attributes: {} },
        "sensor.hermes_agent_gateway_aktive_agenten": { state: "2", attributes: {} },
      },
    };
    document.body.appendChild(el);
    await el.updateComplete;
    await new Promise((r) => setTimeout(r, 20));
    await el.updateComplete;

    const text = el.shadowRoot?.textContent || "";
    expect(text).toContain("MEDIA PLAYBACK");
    expect(text).toContain("21°C");
    expect(text).toContain("in 6 min");
    expect(text).toContain("Dune Part Two");
    expect(text).toContain("420 W");
    expect(text).toContain("1 Licht");
    expect(text).toContain("2 Agenten");
    el.remove();
  });

  it("renders insight cards and pinned KPIs in ambient mode", async () => {
    const el = document.createElement("hermes-tv-ambient-card") as HTMLElement & {
      hass: Record<string, unknown>;
      setConfig: (c: Record<string, unknown>) => void;
      updateComplete: Promise<boolean>;
    };
    el.setConfig({ mode: "ambient" });
    el.hass = {
      callWS: vi.fn().mockResolvedValue({
        ok: true,
        settings: { show_seconds: true, show_weather: true, show_smarthome: true, show_agents: true, show_media: true, energy_saver: true, ken_burns: false, oled_shift: false, dim_percent: 30, interval_seconds: 60 },
        wallpapers: [{ url: "https://example.com/wp.jpg", title: "Test Peak", source: "Test" }],
        insights: [{ category: "NEWS", title: "Headline One", subtitle: "Summary one", accent_hex: "#38BDF8" }],
        kpis: ["🌡️ 18°C"],
      }),
      states: {
        "weather.ebersberg_ebersberg": { state: "sunny", attributes: { temperature: 21 } },
        "sensor.shellypro3em_007007427c18_leistung": { state: "420", attributes: {} },
        "light.wohnzimmer": { state: "on", attributes: {} },
      },
    };
    document.body.appendChild(el);
    await el.updateComplete;
    await new Promise((r) => setTimeout(r, 20));
    await el.updateComplete;
    const text = el.shadowRoot?.textContent || "";
    expect(text).toContain("Headline One");
    expect(text).toContain("420 W");
    expect(text).toContain("1 Licht");
    el.remove();
  });

  it("resolves scenario priority order deterministically", () => {
    const base = { hasWarning: false, mediaActive: false, powerWatts: 200, appliancesCount: 0 };
    expect(resolveActiveScenario({ ...base, now: new Date(2026, 11, 21, 7, 30) }).scenario).toBe("morning");
    expect(resolveActiveScenario({ ...base, now: new Date(2026, 11, 21, 23, 30) }).scenario).toBe("night-clock");
    expect(resolveActiveScenario({ ...base, mediaActive: true, now: new Date(2026, 11, 21, 23, 30) }).scenario).toBe("media");
    expect(resolveActiveScenario({ ...base, powerWatts: 2200, now: new Date(2026, 11, 21, 14, 0) }).scenario).toBe("energy");
  });

  it("counts Stehlampe as one and ignores hidden, router LED, and segment lights", () => {
    const lights = getActiveLights({
      callWS: vi.fn(),
      states: {
        "light.stehlampe": { state: "on", attributes: { friendly_name: "Stehlampe", entity_id: ["light.stehlampe_oben", "light.stehlampe_unten"] } },
        "light.stehlampe_oben": { state: "on", attributes: { friendly_name: "Stehlampe oben" } },
        "light.stehlampe_unten": { state: "on", attributes: { friendly_name: "Stehlampe unten" } },
        "light.secret_hidden": { state: "on", attributes: { friendly_name: "Hidden" } },
        "light.wohnzimmer_xiaomi_ax3600_led_blue_system": { state: "on", attributes: {} },
        "light.fernseher_leds_segment_1": { state: "on", attributes: {} },
      },
      entities: {
        "light.stehlampe_oben": { hidden_by: "user" },
        "light.stehlampe_unten": { hidden_by: "user" },
        "light.secret_hidden": { hidden: true },
      },
    });
    expect(lights).toEqual(["Stehlampe"]);
  });

  it("formats numeric S6 leave-now sensor cleanly without duplicating it", async () => {
    const el = document.createElement("hermes-tv-ambient-card") as HTMLElement & {
      hass: Record<string, unknown>;
      setConfig: (c: Record<string, unknown>) => void;
      updateComplete: Promise<boolean>;
    };
    el.setConfig({ mode: "ambient" });
    el.hass = {
      callWS: vi.fn().mockResolvedValue({ ok: true, wallpapers: [], insights: [], kpis: [] }),
      states: {
        "sensor.db_infoscreen_zorneding_via_starnberg_nord_leave_now_alarm": { state: "13", attributes: {} },
        "sensor.shellypro3em_007007427c18_leistung": { state: "310", attributes: {} },
      },
    };
    document.body.appendChild(el);
    await el.updateComplete;
    await new Promise((r) => setTimeout(r, 20));
    await el.updateComplete;
    const text = el.shadowRoot?.textContent || "";
    expect(text).toContain("S6 in 13 min");
    expect((text.match(/S6 in 13 min/g) || []).length).toBe(1);
    el.remove();
  });

  it("formats calendar dates in DE format, drops 00:00 on all-day events, and deprioritizes all-day", () => {
    const events = getSortedCalendarEvents(
      {
        callWS: vi.fn(),
        states: {
          "calendar.zorneding": { state: "on", attributes: { message: "Müllabfuhr", start_time: "2026-12-21 00:00:00", all_day: true } },
          "calendar.familie": { state: "on", attributes: { message: "Zahnarzt", start_time: "2026-12-22 14:30:00" } },
          "calendar.volleyballtraining": { state: "on", attributes: { message: "Ferien", start_time: "2026-12-20" } },
        },
      },
      ["calendar.zorneding", "calendar.familie", "calendar.volleyballtraining"],
    );
    expect(events.map((e) => e.title)).toEqual(["Zahnarzt", "Ferien", "Müllabfuhr"]);
    expect(events[0].subtitle).toBe("22.12.2026 · 14:30 Uhr");
    expect(events[1].subtitle).toBe("20.12.2026");
    expect(events[2].subtitle).toBe("21.12.2026");
    expect(events[2].subtitle).not.toContain("00:00");
  });

  it("generates offline QR data URLs for valid HTTP(S) links only", () => {
    expect(buildQrDataUrl("https://example.com/news/1")).toMatch(/^data:image\/gif;base64,/);
    expect(buildQrDataUrl("javascript:alert(1)")).toBe("");
    expect(buildQrDataUrl("")).toBe("");
  });
});

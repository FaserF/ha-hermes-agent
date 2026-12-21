import { describe, expect, it, vi } from "vitest";
import "./index";

describe("hermes-tv-ambient-card", () => {
  it("registers custom element and renders clock, weather, commute, media and KPIs", async () => {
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
    expect(text).toContain("21°C");
    expect(text).toContain("in 6 min");
    expect(text).toContain("Dune Part Two");
    expect(text).toContain("420 W");
    expect(text).toContain("1 Lichter an");
    expect(text).toContain("2 Agenten");
    expect(text).toContain("Headline One");
    el.remove();
  });
});

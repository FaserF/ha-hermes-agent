import { LitElement, css, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type {
  HassLike,
  TvInsightCard,
  TvScreensaverPayload,
  TvScreensaverSettings,
  TvWallpaper,
} from "../../shared/types";

interface TvAmbientConfig {
  weather_entity?: string;
  rain_entity?: string;
  warning_entity?: string;
  commute_entity?: string;
  commute_delay_entity?: string;
  commute_cancel_entity?: string;
  power_entity?: string;
  media_entities?: string[];
  calendar_entities?: string[];
  wallpaper_interval_sec?: number;
  refresh_sec?: number;
}

const DEFAULT_MEDIA = [
  "media_player.smart_tv_pro",
  "media_player.jellyha_jellyfin_library_browser",
  "media_player.wohnzimmer_wohnzimmer_uhr_2",
  "media_player.kuche_lautsprecher_3",
  "media_player.schlafzimmer_schlafzimmer_audio",
];
const DEFAULT_CALENDARS = [
  "calendar.familie",
  "calendar.zorneding",
  "calendar.dhl_tracking_dhl_lieferungen",
  "calendar.volleyballtraining",
];
const FALLBACK_BG: TvWallpaper[] = [
  { url: "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1920&q=85", title: "Yosemite Valley Mist", source: "Unsplash 4K" },
  { url: "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1920&q=85", title: "Alpine Peaks", source: "Unsplash 4K" },
  { url: "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=85", title: "Orbital Earth Night", source: "NASA / Unsplash" },
];
const COND_MAP: Record<string, [string, string]> = {
  sunny: ["☀️", "Sonnig"], "clear-night": ["🌙", "Sternenklar"], partlycloudy: ["⛅", "Teilw. bewölkt"],
  cloudy: ["☁️", "Bewölkt"], fog: ["🌫️", "Nebel"], rainy: ["🌧️", "Regen"], pouring: ["🌧️", "Starkregen"],
  snowy: ["🌨️", "Schnee"], lightning: ["⛈️", "Gewitter"], "lightning-rainy": ["⛈️", "Gewitter"],
  windy: ["💨", "Windig"],
};

@customElement("hermes-tv-ambient-card")
export class HermesTvAmbientCard extends LitElement {
  @property({ attribute: false }) public hass?: HassLike;
  @state() private _cfg: TvAmbientConfig = {};
  @state() private _payload?: TvScreensaverPayload;
  @state() private _now = new Date();
  @state() private _bgIdx = 0;
  @state() private _showingA = true;
  @state() private _urlA = FALLBACK_BG[0].url;
  @state() private _urlB = "";
  @state() private _deckIdx = 0;
  @state() private _kpiPage = 0;
  @state() private _shift = { x: 0, y: 0 };

  private _timers: number[] = [];
  private _loadedOnce = false;

  static styles = css`
    :host { display: block; width: 100%; height: 100vh; min-height: 100vh; background: #020617; color: #f8fafc; overflow: hidden; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
    .stage { position: relative; width: 100%; height: 100%; overflow: hidden; }
    .bg { position: absolute; inset: 0; background-size: cover; background-position: center; opacity: 0; transition: opacity 1.5s ease-in-out; will-change: transform, opacity; }
    .bg.show { opacity: 1; }
    .bg.kb { animation: kb 32s linear infinite alternate; }
    @keyframes kb { from { transform: scale(1); } to { transform: scale(1.07); } }
    .vignette { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(2,6,23,.62) 0%, rgba(2,6,23,.28) 45%, rgba(2,6,23,.82) 100%); pointer-events: none; }
    .dim { position: absolute; inset: 0; background: #000; pointer-events: none; transition: opacity 1s ease; }
    .content { position: relative; z-index: 2; height: 100%; box-sizing: border-box; padding: 3.2rem 4rem 2.2rem; display: flex; flex-direction: column; justify-content: space-between; transition: transform 2s ease-in-out; }
    .top { display: flex; justify-content: space-between; align-items: flex-start; gap: 2rem; }
    .clock-wrap { display: flex; align-items: baseline; gap: 0.25rem; line-height: 0.95; }
    .clock { font-size: clamp(4.2rem, 8.2vw, 7.2rem); font-weight: 800; letter-spacing: -0.04em; text-shadow: 0 6px 28px rgba(0,0,0,.6); }
    .sec { font-size: clamp(1.8rem, 3vw, 2.8rem); font-weight: 600; color: #cbd5e1; }
    .date { font-size: clamp(1.2rem, 2vw, 1.75rem); color: #cbd5e1; margin-top: 0.45rem; font-weight: 500; }
    .weather { text-align: right; max-width: 44%; }
    .w-main { font-size: clamp(2rem, 3.8vw, 3.2rem); font-weight: 700; text-shadow: 0 4px 18px rgba(0,0,0,.6); }
    .w-sub { font-size: clamp(1rem, 1.4vw, 1.25rem); color: #cbd5e1; margin-top: 0.25rem; }
    .chips { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 0.5rem; margin-top: 0.65rem; }
    .chip { background: rgba(15,23,42,.58); backdrop-filter: blur(14px); border: 1px solid rgba(255,255,255,.12); padding: 0.35rem 0.75rem; border-radius: 10px; font-size: 0.98rem; color: #e2e8f0; }
    .warn { background: rgba(185,28,28,.72); border-color: rgba(248,113,113,.65); color: #fff; font-weight: 700; }
    .mid { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; margin: auto 0 1.4rem; }
    .pill { background: rgba(11,17,32,.66); backdrop-filter: blur(18px); border: 1px solid rgba(56,189,248,.35); border-radius: 16px; padding: 0.8rem 1.35rem; font-size: clamp(1.05rem, 1.5vw, 1.3rem); font-weight: 600; color: #f1f5f9; max-width: 48vw; }
    .pill.media { border-color: rgba(167,139,250,.55); }
    .insights { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.25rem; margin-bottom: 1.2rem; }
    .card { background: rgba(11,17,32,.62); backdrop-filter: blur(20px); border: 1.5px solid rgba(56,189,248,.45); border-radius: 20px; padding: 1.25rem 1.6rem; }
    .cat { font-size: 0.82rem; letter-spacing: 0.08em; font-weight: 800; text-transform: uppercase; font-family: ui-monospace, monospace; }
    .ctitle { font-size: clamp(1.2rem, 1.8vw, 1.65rem); font-weight: 700; margin: 0.4rem 0 0.35rem; color: #fff; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .csub { font-size: clamp(0.95rem, 1.2vw, 1.12rem); color: #cbd5e1; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .bottom { display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
    .kpis { display: flex; flex-wrap: wrap; gap: 0.65rem; }
    .kpi { background: rgba(11,17,32,.62); backdrop-filter: blur(14px); border: 1px solid rgba(255,255,255,.14); border-radius: 12px; padding: 0.45rem 0.9rem; font-size: 1.02rem; font-weight: 600; color: #e2e8f0; }
    .credit { font-size: 0.82rem; color: rgba(226,232,240,.65); white-space: nowrap; }
    @media (max-width: 900px) { .content { padding: 1.5rem; } .insights { grid-template-columns: 1fr; } .weather { max-width: 100%; text-align: left; } .chips { justify-content: flex-start; } .top { flex-direction: column; } }
  `;

  public setConfig(config: TvAmbientConfig): void {
    this._cfg = config ?? {};
  }

  public getCardSize(): number {
    return 6;
  }

  connectedCallback(): void {
    super.connectedCallback();
    this._timers.push(
      window.setInterval(() => { this._now = new Date(); }, 1000),
      window.setInterval(() => { void this._fetchPayload(); }, (this._cfg.refresh_sec ?? 60) * 1000),
      window.setInterval(() => { this._rotateWallpaper(); }, ((this._cfg.wallpaper_interval_sec ?? this._settings().interval_seconds) || 60) * 1000),
      window.setInterval(() => { this._deckIdx += 2; }, 30000),
      window.setInterval(() => { this._kpiPage += 1; }, 12000),
      window.setInterval(() => {
        if (this._settings().oled_shift) {
          this._shift = { x: Math.round((Math.random() - 0.5) * 12), y: Math.round((Math.random() - 0.5) * 8) };
        }
      }, 60000),
    );
    if (this.hass && !this._loadedOnce) void this._fetchPayload();
  }

  updated(changed: Map<string, unknown>): void {
    if (changed.has("hass") && this.hass && !this._loadedOnce) void this._fetchPayload();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._timers.forEach((id) => window.clearInterval(id));
    this._timers = [];
  }

  private _settings(): TvScreensaverSettings {
    return {
      interval_seconds: 60, wallpaper_source: "all", subreddits: "", custom_url: "",
      dim_percent: 35, ken_burns: true, oled_shift: true, show_weather: true,
      show_smarthome: true, show_agents: true, show_media: true, show_seconds: false,
      energy_saver: true, ...(this._payload?.settings ?? {}),
    };
  }

  private _pool(): TvWallpaper[] {
    const list = this._payload?.wallpapers;
    return list && list.length > 0 ? list : FALLBACK_BG;
  }

  private async _fetchPayload(): Promise<void> {
    if (!this.hass) return;
    this._loadedOnce = true;
    try {
      const res = await this.hass.callWS<TvScreensaverPayload>({ type: "hermes_agent/tv_screensaver" });
      if (res && res.ok) {
        this._payload = res;
        if (!this._urlA && res.wallpapers?.[0]?.url) this._urlA = res.wallpapers[0].url;
      }
    } catch {
      // Keep existing payload or fallback wallpapers
    }
  }

  private _rotateWallpaper(): void {
    const pool = this._pool();
    if (!pool.length) return;
    this._bgIdx = (this._bgIdx + 1) % pool.length;
    const nextUrl = pool[this._bgIdx].url;
    if (this._showingA) this._urlB = nextUrl; else this._urlA = nextUrl;
    this._showingA = !this._showingA;
  }

  private _st(id: string): { state: string; attributes: Record<string, unknown> } | undefined {
    return this.hass?.states?.[id];
  }

  private _insights(): TvInsightCard[] {
    const items: TvInsightCard[] = [...(this._payload?.insights ?? [])];
    for (const calId of this._cfg.calendar_entities ?? DEFAULT_CALENDARS) {
      const st = this._st(calId);
      const msg = st?.attributes?.message;
      if (typeof msg === "string" && msg.trim()) {
        const start = typeof st?.attributes?.start_time === "string" ? st.attributes.start_time.slice(0, 16).replace("T", " ") : "";
        items.push({ category: "KALENDER", icon: "📅", title: msg, subtitle: start || calId.replace("calendar.", ""), accent_hex: "#A78BFA" });
      }
    }
    if (!items.length) {
      items.push({ category: "HERMES AMBIENT", icon: "✨", title: "Home Assistant Live", subtitle: "Bereit für DWD-Wetter, S6, Medien und Hermes-Briefings.", accent_hex: "#38BDF8" });
    }
    return items;
  }

  private _kpis(): string[] {
    const out: string[] = [];
    const s = this._settings();
    if (s.show_smarthome) {
      const p = this._st(this._cfg.power_entity ?? "sensor.shellypro3em_007007427c18_leistung");
      if (p && !["unknown", "unavailable"].includes(p.state)) out.push(`⚡ ${Math.round(Number(p.state))} W`);
      const lightsOn = Object.entries(this.hass?.states ?? {}).filter(([id, v]) => id.startsWith("light.") && v.state === "on").length;
      out.push(`💡 ${lightsOn} Lichter an`);
    }
    if (s.show_agents) {
      const ag = this._st("sensor.hermes_agent_gateway_aktive_agenten")?.state;
      const jb = this._st("sensor.hermes_agent_gateway_geplante_aufgaben")?.state;
      const ss = this._st("sensor.hermes_agent_gateway_aktive_sitzungen")?.state;
      if (ag && !["unknown", "unavailable"].includes(ag)) out.push(`🤖 ${ag} Agenten`);
      if (jb && !["unknown", "unavailable"].includes(jb)) out.push(`⏱️ ${jb} Jobs`);
      if (ss && !["unknown", "unavailable"].includes(ss)) out.push(`💬 ${ss} Sessions`);
    }
    for (const k of this._payload?.kpis ?? []) if (!out.includes(k)) out.push(k);
    return out;
  }

  protected render() {
    const s = this._settings();
    const kb = !s.energy_saver && s.ken_burns;
    const pool = this._pool();
    const activeWp = pool[this._bgIdx % pool.length];
    const hhmm = this._now.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
    const sec = `:${String(this._now.getSeconds()).padStart(2, "0")}`;
    const dateStr = this._now.toLocaleDateString("de-DE", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

    const weather = this._st(this._cfg.weather_entity ?? "weather.ebersberg_ebersberg");
    const [wIcon, wLabel] = COND_MAP[weather?.state ?? ""] ?? ["🌤️", weather?.state ?? ""];
    const wTemp = weather?.attributes?.temperature;
    const rain = this._st(this._cfg.rain_entity ?? "sensor.ebersberg_precipitation_probability_2")?.state;
    const warnSt = this._st(this._cfg.warning_entity ?? "sensor.dwd_weather_warnings_ebersberg_current_warning_level");
    const warnName = warnSt?.attributes?.warning_1_name;

    const commute = this._st(this._cfg.commute_entity ?? "sensor.db_infoscreen_zorneding_via_starnberg_nord_leave_now_alarm");
    const cDelay = this._st(this._cfg.commute_delay_entity ?? "binary_sensor.db_infoscreen_zorneding_zorneding_delay")?.state === "on";
    const cCancel = this._st(this._cfg.commute_cancel_entity ?? "binary_sensor.db_infoscreen_zorneding_zorneding_cancellation")?.state === "on";

    const activeMedia = (this._cfg.media_entities ?? DEFAULT_MEDIA)
      .map((id) => this._st(id))
      .find((m) => m?.state === "playing");
    const mediaTitle = activeMedia ? String(activeMedia.attributes.media_title || activeMedia.attributes.friendly_name || "Playing") : "";

    const insights = this._insights();
    const left = insights[this._deckIdx % insights.length];
    const right = insights.length > 1 ? insights[(this._deckIdx + 1) % insights.length] : undefined;
    const cards = right && right !== left ? [left, right] : [left];

    const kpis = this._kpis();
    const pages = Math.max(1, Math.ceil(kpis.length / 5));
    const pageKpis = kpis.slice((this._kpiPage % pages) * 5, (this._kpiPage % pages) * 5 + 5);

    return html`
      <div class="stage">
        <div class="bg ${this._showingA ? "show" : ""} ${kb ? "kb" : ""}" style="background-image:url('${this._urlA}')"></div>
        <div class="bg ${!this._showingA ? "show" : ""} ${kb ? "kb" : ""}" style="background-image:url('${this._urlB}')"></div>
        <div class="vignette"></div>
        <div class="dim" style="opacity:${Math.min(0.75, Math.max(0.1, s.dim_percent / 100)) * 0.55}"></div>
        <div class="content" style="transform:translate(${this._shift.x}px, ${this._shift.y}px)">
          <div class="top">
            <div>
              <div class="clock-wrap">
                <span class="clock">${hhmm}</span>
                ${s.show_seconds ? html`<span class="sec">${sec}</span>` : nothing}
              </div>
              <div class="date">${dateStr}</div>
            </div>
            ${s.show_weather && weather
              ? html`
                  <div class="weather">
                    <div class="w-main">${wIcon} ${wTemp !== undefined ? `${wTemp}°C` : this._payload?.weather_formatted || "—"}</div>
                    <div class="w-sub">${wLabel} · Zorneding / Ebersberg${rain && !["unknown", "unavailable"].includes(rain) ? ` · 💧 ${rain}%` : ""}</div>
                    <div class="chips">
                      ${(this._payload?.hourly_forecast ?? []).slice(0, 4).map((h) => html`<span class="chip">${h.time} ${h.icon} ${h.temp}</span>`)}
                      ${typeof warnName === "string" && warnName ? html`<span class="chip warn">⚠️ ${warnName}</span>` : nothing}
                    </div>
                  </div>
                `
              : nothing}
          </div>

          <div class="mid">
            ${commute && !["unknown", "unavailable"].includes(commute.state)
              ? html`<div class="pill">🚆 S6 Zorneding: ${commute.state}${cCancel ? " · ❌ Ausfall" : cDelay ? " · ⚠️ Verspätung" : ""}</div>`
              : this._payload?.commute_status ? html`<div class="pill">🚆 ${this._payload.commute_status}</div>` : nothing}
            ${s.show_media && activeMedia ? html`<div class="pill media">🎵 ${mediaTitle}</div>` : nothing}
          </div>

          <div>
            <div class="insights">
              ${cards.map((c) => html`
                <div class="card" style="border-color:${c.accent_hex || "#38BDF8"}88">
                  <div class="cat" style="color:${c.accent_hex || "#38BDF8"}">${c.icon || "✨"} ${c.category}</div>
                  <div class="ctitle">${c.title}</div>
                  <div class="csub">${c.subtitle}</div>
                </div>
              `)}
            </div>
            <div class="bottom">
              <div class="kpis">${pageKpis.map((k) => html`<span class="kpi">${k}</span>`)}</div>
              <div class="credit">${activeWp ? `${activeWp.title} • ${activeWp.source}` : ""}</div>
            </div>
          </div>
        </div>
      </div>
    `;
  }
}

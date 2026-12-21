import { LitElement, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type { HassLike, TvInsightCard, TvScreensaverPayload, TvScreensaverSettings, TvWallpaper } from "../../shared/types";
import { tvAmbientStyles } from "./tv-ambient-styles";
import {
  SCENARIO_CYCLE,
  SCENARIO_LABELS,
  buildQrDataUrl,
  getActiveLights,
  getActiveMedia,
  resolveActiveScenario,
  type ActiveMediaInfo,
  type TvScenario,
} from "./tv-ambient-scenarios";

interface TvAmbientConfig {
  mode?: string;
  weather_entity?: string;
  rain_entity?: string;
  warning_entity?: string;
  commute_entity?: string;
  commute_delay_entity?: string;
  commute_cancel_entity?: string;
  power_entity?: string;
  media_entities?: string[];
  calendar_entities?: string[];
  mode_helper_entity?: string;
  wallpaper_interval_sec?: number;
  refresh_sec?: number;
}

const CACHE_KEY = "hermes_tv_payload_v2";
const DEFAULT_MEDIA = [
  "media_player.smart_tv_pro",
  "media_player.jellyha_jellyfin_library_browser",
  "media_player.wohnzimmer_wohnzimmer_uhr_2",
  "media_player.kuche_lautsprecher_3",
  "media_player.schlafzimmer_schlafzimmer_audio",
];
const DEFAULT_CALENDARS = ["calendar.familie", "calendar.zorneding", "calendar.dhl_tracking_dhl_lieferungen", "calendar.volleyballtraining"];
const FALLBACK_BG: TvWallpaper[] = [
  { url: "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1920&q=85", title: "Yosemite Valley Mist", source: "Unsplash 4K" },
  { url: "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1920&q=85", title: "Alpine Peaks", source: "Unsplash 4K" },
  { url: "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=85", title: "Orbital Earth Night", source: "NASA / Unsplash" },
];
const COND_MAP: Record<string, [string, string]> = {
  sunny: ["☀️", "Sonnig"], "clear-night": ["🌙", "Sternenklar"], partlycloudy: ["⛅", "Teilw. bewölkt"],
  cloudy: ["☁️", "Bewölkt"], fog: ["🌫️", "Nebel"], rainy: ["🌧️", "Regen"], pouring: ["🌧️", "Starkregen"],
  snowy: ["🌨️", "Schnee"], lightning: ["⛈️", "Gewitter"], "lightning-rainy": ["⛈️", "Gewitter"], windy: ["💨", "Windig"],
};

function hideHaChrome(): void {
  try {
    const doc = document;
    if (doc.getElementById("hermes-tv-kiosk-css")) return;
    const style = doc.createElement("style");
    style.id = "hermes-tv-kiosk-css";
    style.textContent = "app-header, ha-top-app-bar-fixed, .header, hui-sections-view::part(header) { display: none !important; height: 0 !important; } body, home-assistant { background: #020617 !important; }";
    doc.head.appendChild(style);
  } catch { /* ignore cross-origin */ }
}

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
  @state() private _secKpiPage = 0;
  @state() private _shift = { x: 0, y: 0 };
  @state() private _manualScenario?: string;

  private _timers: number[] = [];
  private _loadedOnce = false;
  private _onCycle = (ev: Event) => {
    const dir = (ev as CustomEvent<{ dir?: number }>).detail?.dir ?? 1;
    const cur = this._manualScenario && SCENARIO_CYCLE.includes(this._manualScenario as TvScenario)
      ? SCENARIO_CYCLE.indexOf(this._manualScenario as TvScenario)
      : -1;
    const nextIdx = (cur + dir + SCENARIO_CYCLE.length) % SCENARIO_CYCLE.length;
    this._manualScenario = SCENARIO_CYCLE[nextIdx];
  };

  static styles = tvAmbientStyles;

  public setConfig(config: TvAmbientConfig): void { this._cfg = config ?? {}; }
  public getCardSize(): number { return 6; }

  connectedCallback(): void {
    super.connectedCallback();
    hideHaChrome();
    this._hydrateCache();
    window.addEventListener("hermes-tv-cycle-scenario", this._onCycle);
    this._timers.push(
      window.setInterval(() => { this._now = new Date(); }, 1000),
      window.setInterval(() => { void this._fetchPayload(); }, (this._cfg.refresh_sec ?? 45) * 1000),
      window.setInterval(() => { this._rotateWallpaper(); }, ((this._cfg.wallpaper_interval_sec ?? this._settings().interval_seconds) || 60) * 1000),
      window.setInterval(() => { this._deckIdx += 2; }, 28000),
      window.setInterval(() => { this._secKpiPage += 1; }, 15000),
      window.setInterval(() => {
        if (this._settings().oled_shift) this._shift = { x: Math.round((Math.random() - 0.5) * 10), y: Math.round((Math.random() - 0.5) * 6) };
      }, 60000),
    );
    if (this.hass && !this._loadedOnce) void this._fetchPayload();
  }

  updated(changed: Map<string, unknown>): void {
    if (changed.has("hass") && this.hass && !this._loadedOnce) void this._fetchPayload();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.removeEventListener("hermes-tv-cycle-scenario", this._onCycle);
    this._timers.forEach((id) => window.clearInterval(id));
    this._timers = [];
  }

  private _hydrateCache(): void {
    try {
      const raw = window.localStorage.getItem(CACHE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw) as TvScreensaverPayload;
      if (parsed?.ok) {
        this._payload = parsed;
        if (parsed.wallpapers?.[0]?.url) this._urlA = parsed.wallpapers[0].url;
        if (parsed.wallpapers?.[1]?.url) this._preload(parsed.wallpapers[1].url);
      }
    } catch { /* ignore storage errors */ }
  }

  private _preload(url: string): void {
    if (!url) return;
    const img = new Image();
    img.src = url;
  }

  private _settings(): TvScreensaverSettings {
    return {
      interval_seconds: 60, wallpaper_source: "all", subreddits: "", custom_url: "",
      dim_percent: 32, ken_burns: true, oled_shift: true, show_weather: true,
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
      if (res?.ok) {
        this._payload = res;
        try { window.localStorage.setItem(CACHE_KEY, JSON.stringify(res)); } catch { /* quota */ }
        const first = res.wallpapers?.[0]?.url;
        if (first && (!this._urlA || this._urlA === FALLBACK_BG[0].url)) this._urlA = first;
        if (res.wallpapers?.[1]?.url) this._preload(res.wallpapers[1].url);
      }
    } catch { /* retain cached payload */ }
  }

  private _rotateWallpaper(): void {
    const pool = this._pool();
    if (!pool.length) return;
    this._bgIdx = (this._bgIdx + 1) % pool.length;
    const nextUrl = pool[this._bgIdx].url;
    this._preload(pool[(this._bgIdx + 1) % pool.length].url);
    if (this._showingA) this._urlB = nextUrl; else this._urlA = nextUrl;
    this._showingA = !this._showingA;
  }

  private _st(id: string): { state: string; attributes: Record<string, unknown> } | undefined {
    return this.hass?.states?.[id];
  }

  private _insights(warnName = "", cDelay = false, cCancel = false): TvInsightCard[] {
    const items: TvInsightCard[] = [];
    if (warnName) {
      items.push({
        category: "DWD WETTERWARNUNG", icon: "⚠️", title: warnName,
        subtitle: "Aktuelle Warnlage Zorneding / Ebersberg • QR für DWD-Details",
        accent_hex: "#EF4444", qr_url: "https://www.wettergefahren.de/",
      });
    }
    if (cDelay || cCancel) {
      items.push({
        category: cCancel ? "S6 AUSFALL" : "S6 VERSPÄTUNG", icon: "🚆",
        title: cCancel ? "S-Bahn S6 Zorneding: Ausfall gemeldet" : "S-Bahn S6 Zorneding: Verspätung aktiv",
        subtitle: "QR scannen für aktuelle MVV/DB-Alternativen",
        accent_hex: "#F59E0B", qr_url: "https://www.mvv-muenchen.de/",
      });
    }
    for (const raw of this._payload?.insights ?? []) {
      const qr = raw.qr_url || (raw.category?.toUpperCase().includes("NEWS") ? "https://news.google.com/?hl=de&gl=DE&ceid=DE:de" : undefined);
      items.push(qr ? { ...raw, qr_url: qr } : raw);
    }
    for (const calId of this._cfg.calendar_entities ?? DEFAULT_CALENDARS) {
      const st = this._st(calId);
      const msg = st?.attributes?.message;
      if (typeof msg === "string" && msg.trim()) {
        const start = typeof st?.attributes?.start_time === "string" ? st.attributes.start_time.slice(0, 16).replace("T", " ") : "";
        items.push({ category: "KALENDER", icon: "📅", title: msg, subtitle: start || calId.replace("calendar.", ""), accent_hex: "#A78BFA" });
      }
    }
    if (!items.length) {
      items.push({
        category: "HERMES AMBIENT", icon: "✨", title: "Home Assistant Live",
        subtitle: "Bereit für Wetter, S6, Medien und Briefings.", accent_hex: "#38BDF8",
        qr_url: this._payload?.fallback ? "https://jarvis.fabiseitz.de" : undefined,
      });
    }
    return items;
  }

  private _pinnedAndSecondaryKpis(media: ActiveMediaInfo | undefined, lightsCount: number, powerNum: number | null, commuteText: string): { pinned: string[]; secondary: string[] } {
    const s = this._settings();
    const pinned: string[] = [];
    if (s.show_smarthome) {
      if (powerNum !== null) pinned.push(`⚡ ${powerNum} W`);
      pinned.push(`💡 ${lightsCount} ${lightsCount === 1 ? "Licht" : "Lichter"}`);
    }
    if (commuteText) pinned.push(`🚆 ${commuteText}`);
    if (s.show_media && media) pinned.push(`🎵 ${media.title.slice(0, 26)}`);

    const secondary: string[] = [];
    if (s.show_agents) {
      const ag = this._st("sensor.hermes_agent_gateway_aktive_agenten")?.state;
      const jb = this._st("sensor.hermes_agent_gateway_geplante_aufgaben")?.state;
      const ss = this._st("sensor.hermes_agent_gateway_aktive_sitzungen")?.state;
      if (ag && !["unknown", "unavailable"].includes(ag)) secondary.push(`🤖 ${ag} Agenten`);
      if (jb && !["unknown", "unavailable"].includes(jb)) secondary.push(`⏱️ ${jb} Jobs`);
      if (ss && !["unknown", "unavailable"].includes(ss)) secondary.push(`💬 ${ss} Sessions`);
    }
    const skipPrefixes = ["⚡", "💡", "🚆", "🎵"];
    for (const k of this._payload?.kpis ?? []) {
      if (!skipPrefixes.some((p) => k.startsWith(p)) && !secondary.includes(k)) secondary.push(k);
    }
    return { pinned, secondary };
  }

  private _renderMediaHero(media: ActiveMediaInfo) {
    return html`
      <div class="media-hero">
        ${media.artUrl ? html`<img class="media-art" src=${media.artUrl} alt="" />` : nothing}
        <div class="media-meta">
          <div class="media-src">🎬 ${media.source}</div>
          <div class="media-title">${media.title}</div>
          <div class="media-sub">${media.subtitle}</div>
          ${media.progressPct > 0 ? html`<div class="progress-wrap"><div class="progress-fill" style="width:${media.progressPct}%"></div></div>` : nothing}
        </div>
      </div>
    `;
  }

  private _renderEnergyBody(powerNum: number | null, lights: string[], commuteText: string) {
    return html`
      <div class="energy-grid">
        <div class="card" style="border-color:rgba(52,211,153,.45)">
          <div class="cat" style="color:#34d399">⚡ SHELLY 3EM LIVE</div>
          <div class="power-big">${powerNum !== null ? `${powerNum} W` : "—"}</div>
          <div class="csub">${lights.length} aktive ${lights.length === 1 ? "Lampe" : "Lampen"}</div>
        </div>
        <div class="card" style="border-color:rgba(251,191,36,.4)">
          <div class="cat" style="color:#fbbf24">💡 AKTIVE LICHTER & GERÄTE</div>
          <div class="list-pills">
            ${lights.length ? lights.slice(0, 10).map((name) => html`<span class="chip">${name}</span>`) : html`<span class="csub">Alle Lichter sind ausgeschaltet.</span>`}
          </div>
        </div>
      </div>
    `;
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
    const warnName = typeof warnSt?.attributes?.warning_1_name === "string" ? warnSt.attributes.warning_1_name : "";

    const commute = this._st(this._cfg.commute_entity ?? "sensor.db_infoscreen_zorneding_via_starnberg_nord_leave_now_alarm");
    const cDelay = this._st(this._cfg.commute_delay_entity ?? "binary_sensor.db_infoscreen_zorneding_zorneding_delay")?.state === "on";
    const cCancel = this._st(this._cfg.commute_cancel_entity ?? "binary_sensor.db_infoscreen_zorneding_zorneding_cancellation")?.state === "on";
    const rawCommute = commute && !["unknown", "unavailable"].includes(commute.state) ? commute.state.trim() : "";
    const commuteUnit = typeof commute?.attributes?.unit_of_measurement === "string" ? commute.attributes.unit_of_measurement.trim() : "";
    const commuteFormatted = rawCommute
      ? (/^-?\d+([.,]\d+)?$/.test(rawCommute)
        ? (Number(rawCommute.replace(",", ".")) <= 0
          ? "S6 jetzt!"
          : `S6 in ${Math.round(Number(rawCommute.replace(",", ".")))} ${commuteUnit || "min"}`)
        : `S6 ${rawCommute}`)
      : (this._payload?.commute_status ?? "").slice(0, 42);
    const commuteText = commuteFormatted
      ? `${commuteFormatted}${cCancel ? " · Ausfall" : cDelay ? " · Versp." : ""}`
      : "";

    const powerSt = this._st(this._cfg.power_entity ?? "sensor.shellypro3em_007007427c18_leistung");
    const powerNum = powerSt && !["unknown", "unavailable"].includes(powerSt.state) ? Math.round(Number(powerSt.state)) : null;
    const lights = getActiveLights(this.hass);
    const media = getActiveMedia(this.hass, this._cfg.media_entities ?? DEFAULT_MEDIA);

    const helperMode = this._st(this._cfg.mode_helper_entity ?? "input_select.tv_dashboard_mode")?.state;
    const { scenario, isAuto } = resolveActiveScenario({
      configuredMode: this._cfg.mode,
      overrideMode: this._manualScenario ?? helperMode,
      now: this._now,
      hasWarning: Boolean(warnName),
      mediaActive: Boolean(media),
      powerWatts: powerNum ?? 0,
      appliancesCount: 0,
    });

    const insights = this._insights(warnName, cDelay, cCancel);
    const cardCount = scenario === "news" ? 3 : 2;
    const cards = Array.from({ length: Math.min(cardCount, insights.length) }, (_, idx) => insights[(this._deckIdx + idx) % insights.length]);

    const { pinned, secondary } = this._pinnedAndSecondaryKpis(media, lights.length, powerNum, commuteText);
    const secPages = Math.max(1, Math.ceil(secondary.length / 3));
    const secSlice = secondary.slice((this._secKpiPage % secPages) * 3, (this._secKpiPage % secPages) * 3 + 3);

    const bgA = scenario === "media" && media?.artUrl ? media.artUrl : this._urlA;
    const bgB = scenario === "media" && media?.artUrl ? media.artUrl : this._urlB;
    const creditParts = [activeWp?.reason, activeWp?.title, activeWp?.source].filter(Boolean);

    return html`
      <div class="stage">
        <div class="bg ${this._showingA ? "show" : ""} ${kb && scenario !== "night-clock" ? "kb" : ""} ${scenario === "media" && media?.artUrl ? "dim-art" : ""}" style="background-image:url('${bgA}')"></div>
        <div class="bg ${!this._showingA ? "show" : ""} ${kb && scenario !== "night-clock" ? "kb" : ""} ${scenario === "media" && media?.artUrl ? "dim-art" : ""}" style="background-image:url('${bgB}')"></div>
        <div class="vignette ${scenario === "night-clock" ? "night" : ""}"></div>
        <div class="dim" style="opacity:${scenario === "night-clock" ? 0.58 : Math.min(0.65, Math.max(0.08, s.dim_percent / 100)) * 0.42}"></div>
        <div class="content" style="transform:translate(${this._shift.x}px, ${this._shift.y}px)">
          <div class="top">
            <div>
              <div class="mode-badge">${isAuto ? "AUTO" : "MANUELL"} • ${SCENARIO_LABELS[scenario]}</div>
              ${scenario !== "night-clock" ? html`
                <div class="clock-wrap"><span class="clock">${hhmm}</span>${s.show_seconds ? html`<span class="sec">${sec}</span>` : nothing}</div>
                <div class="date">${dateStr}</div>
              ` : nothing}
            </div>
            ${s.show_weather && weather ? html`
              <div class="weather">
                <div class="w-main">${wIcon} ${wTemp !== undefined ? `${wTemp}°C` : this._payload?.weather_formatted || "—"}</div>
                <div class="w-sub">${wLabel} · Zorneding / Ebersberg${rain && !["unknown", "unavailable"].includes(rain) ? ` · 💧 ${rain}%` : ""}</div>
                <div class="chips">
                  ${(this._payload?.hourly_forecast ?? []).slice(0, scenario === "morning" ? 5 : 4).map((h) => html`<span class="chip">${h.time} ${h.icon} ${h.temp}</span>`)}
                  ${warnName ? html`<span class="chip warn">⚠️ ${warnName}</span>` : nothing}
                </div>
              </div>
            ` : nothing}
          </div>

          ${scenario === "night-clock" ? html`
            <div class="night-center">
              <div class="clock hero">${hhmm}</div>
              <div class="date">${dateStr}</div>
            </div>
          ` : scenario === "media" && media ? this._renderMediaHero(media)
            : scenario === "energy" ? this._renderEnergyBody(powerNum, lights, commuteText)
            : html`
              ${scenario === "morning" && (this._payload?.commute_status || commuteText) ? html`
                <div class="mid">
                  <div class="pill">🚆 ${this._payload?.commute_status || commuteText}</div>
                  ${s.show_media && media ? html`<div class="pill media">🎵 ${media.title}</div>` : nothing}
                </div>
              ` : s.show_media && media ? html`
                <div class="mid"><div class="pill media">🎵 ${media.title}</div></div>
              ` : nothing}
              <div class="insights ${scenario === "news" ? "wide" : ""}">
                ${cards.map((c) => {
                  const qrSrc = buildQrDataUrl(c.qr_url);
                  return html`
                    <div class="card" style="border-color:${c.accent_hex || "#38BDF8"}66">
                      <div class="card-row">
                        <div class="card-body">
                          <div class="cat" style="color:${c.accent_hex || "#38BDF8"}">${c.icon || "✨"} ${c.category}</div>
                          <div class="ctitle">${c.title}</div>
                          <div class="csub">${c.subtitle}</div>
                        </div>
                        ${qrSrc ? html`<div class="qr-box"><img class="qr-img" src=${qrSrc} alt="QR" /><span class="qr-lbl">Scan</span></div>` : nothing}
                      </div>
                    </div>
                  `;
                })}
              </div>
            `}

          <div class="bottom">
            <div class="kpi-groups">
              <div class="kpis">${pinned.map((k) => html`<span class="kpi pinned">${k}</span>`)}</div>
              ${secSlice.length && scenario !== "night-clock" ? html`<div class="kpis">${secSlice.map((k) => html`<span class="kpi">${k}</span>`)}</div>` : nothing}
            </div>
            <div class="credit">${creditParts.join(" • ")}</div>
          </div>
        </div>
      </div>
    `;
  }
}

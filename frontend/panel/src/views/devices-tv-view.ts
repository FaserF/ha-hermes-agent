import { html } from "lit";
import type { TvScreensaverSettings } from "../../../shared/types";

export function renderDevicesTvView(
  settings: TvScreensaverSettings,
  saving: boolean,
  onPatch: (patch: Partial<TvScreensaverSettings>) => void,
  onSave: () => void,
  onDeviceAction: (action: string, device: string) => void,
) {
  const toggle = (key: keyof TvScreensaverSettings, label: string) => html`
    <label class="ha-glass-card" style="display:flex;justify-content:space-between;align-items:center;cursor:pointer;padding:10px 14px">
      <span>${label}</span>
      <input
        type="checkbox"
        .checked=${Boolean(settings[key])}
        @change=${(e: Event) => onPatch({ [key]: (e.target as HTMLInputElement).checked })}
      />
    </label>
  `;

  return html`
    <div class="ha-tab-enter" style="display:flex;flex-direction:column;gap:12px">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <div>
          <div class="ha-hero-eyebrow">Halcyon TV Kiosk & Remote</div>
          <div style="font-size:1.15rem;font-weight:700">Devices & TV Screensaver</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <a class="ha-ui-btn" href="/dashboard-tv-screensaver/ambient?kiosk" target="_blank" rel="noreferrer">Open Ambient Preview</a>
          <a class="ha-ui-btn" href="/dashboard-tv-screensaver/control?kiosk" target="_blank" rel="noreferrer">Open TV Control</a>
          <button class="ha-ui-btn primary" ?disabled=${saving} @click=${onSave}>${saving ? "Saving..." : "Save Settings"}</button>
        </div>
      </div>

      <div class="ha-glass-card" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px">
        <label style="display:flex;flex-direction:column;gap:4px">
          <span style="font-size:0.82rem;opacity:.8">Wallpaper Source</span>
          <select .value=${settings.wallpaper_source} @change=${(e: Event) => onPatch({ wallpaper_source: (e.target as HTMLSelectElement).value })}>
            <option value="all">All (Reddit + Bing + Curated)</option>
            <option value="bing">Bing Daily 4K</option>
            <option value="reddit">Reddit UHD</option>
            <option value="unsplash">Unsplash Curated</option>
          </select>
        </label>
        <label style="display:flex;flex-direction:column;gap:4px">
          <span style="font-size:0.82rem;opacity:.8">Rotation Interval (sec): ${settings.interval_seconds}s</span>
          <input type="number" min="15" max="900" .value=${String(settings.interval_seconds)} @change=${(e: Event) => onPatch({ interval_seconds: Number((e.target as HTMLInputElement).value) || 60 })} />
        </label>
        <label style="display:flex;flex-direction:column;gap:4px">
          <span style="font-size:0.82rem;opacity:.8">Dimming (%): ${settings.dim_percent}%</span>
          <input type="range" min="10" max="85" .value=${String(settings.dim_percent)} @input=${(e: Event) => onPatch({ dim_percent: Number((e.target as HTMLInputElement).value) })} />
        </label>
        <label style="display:flex;flex-direction:column;gap:4px">
          <span style="font-size:0.82rem;opacity:.8">Custom Wallpaper URL</span>
          <input type="url" placeholder="https://..." .value=${settings.custom_url} @input=${(e: Event) => onPatch({ custom_url: (e.target as HTMLInputElement).value })} />
        </label>
      </div>

      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px">
        ${toggle("ken_burns", "Ken Burns Motion")}
        ${toggle("oled_shift", "OLED Pixel Shift")}
        ${toggle("energy_saver", "Energy Saver")}
        ${toggle("show_seconds", "Show Seconds")}
        ${toggle("show_weather", "Show Weather")}
        ${toggle("show_smarthome", "Show Smart Home KPIs")}
        ${toggle("show_agents", "Show Hermes Agents")}
        ${toggle("show_media", "Show Active Media")}
      </div>

      <div class="ha-glass-card" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <strong>Remote Quick Actions</strong>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="ha-ui-btn" @click=${() => onDeviceAction("refresh_screensaver", "tv")}>Refresh TV</button>
          <button class="ha-ui-btn" @click=${() => onDeviceAction("start_screensaver", "tv")}>Start Screensaver</button>
          <button class="ha-ui-btn" @click=${() => onDeviceAction("wake", "dell")}>Wake Dell</button>
        </div>
      </div>
    </div>
  `;
}

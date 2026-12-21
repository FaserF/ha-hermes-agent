import { LitElement, css, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type { HassLike } from "../../shared/types";
import "./tv-ambient-card";
export { HermesTvAmbientCard } from "./tv-ambient-card";

@customElement("hermes-status-card")
export class HermesStatusCard extends LitElement {
  @property({ attribute: false }) public hass?: HassLike;
  @state() private _config: Record<string, unknown> = {};

  static styles = css`
    ha-card { padding: 16px; display: block; }
    .hdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .title { font-weight: 600; font-size: 1.05rem; }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
    .box { background: var(--secondary-background-color); padding: 8px; border-radius: 8px; text-align: center; }
    .val { font-weight: 700; color: var(--primary-color); font-size: 1.1rem; }
    .lbl { font-size: 0.75rem; color: var(--secondary-text-color); }
    a { color: var(--primary-color); text-decoration: none; font-size: 0.85rem; }
  `;

  public setConfig(config: Record<string, unknown>): void {
    this._config = config ?? {};
  }

  private _find(suffix: string, fallback = "0"): string {
    const states = this.hass?.states ?? {};
    const k = Object.keys(states).find((id) => id.includes("hermes") && id.endsWith(suffix));
    return k ? states[k].state : fallback;
  }

  protected render() {
    return html`
      <ha-card>
        <div class="hdr">
          <span class="title">${(this._config.title as string) || "Hermes Agent"}</span>
          <a href="/hermes-agent">Console</a>
        </div>
        <div class="grid">
          <div class="box"><div class="val">${this._find("_status", "—")}</div><div class="lbl">Status</div></div>
          <div class="box"><div class="val">${this._find("_active_jobs", "0")}</div><div class="lbl">Jobs</div></div>
          <div class="box"><div class="val">${this._find("_sessions", "0")}</div><div class="lbl">Sessions</div></div>
        </div>
      </ha-card>
    `;
  }
}

@customElement("hermes-prompt-feature")
export class HermesPromptFeature extends LitElement {
  @property({ attribute: false }) public hass?: HassLike;
  @state() private _text = "";
  @state() private _busy = false;
  @state() private _config: Record<string, unknown> = {};

  public setConfig(config: Record<string, unknown>): void {
    this._config = config ?? {};
  }

  static styles = css`
    .row { display: flex; gap: 6px; padding-top: 6px; }
    input { flex: 1; padding: 6px 10px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--secondary-background-color); color: var(--primary-text-color); font: inherit; font-size: 0.85rem; }
    button { border: none; border-radius: 8px; padding: 6px 12px; background: var(--primary-color); color: var(--text-primary-color, #fff); cursor: pointer; font: inherit; font-size: 0.85rem; }
  `;

  private async _send(): Promise<void> {
    if (!this.hass || !this._text.trim() || this._busy) return;
    this._busy = true;
    try {
      await this.hass.callWS({ type: "hermes_agent/run_prompt", prompt: this._text.trim() });
      this._text = "";
    } finally {
      this._busy = false;
    }
  }

  protected render() {
    return html`
      <div class="row">
        <input placeholder="Ask Hermes..." .value=${this._text} @input=${(e: Event) => (this._text = (e.target as HTMLInputElement).value)} @keydown=${(e: KeyboardEvent) => e.key === "Enter" && this._send()} />
        <button @click=${this._send} ?disabled=${this._busy}>Send</button>
      </div>
    `;
  }
}

if (typeof window !== "undefined") {
  const w = window as unknown as { customCards?: unknown[] };
  w.customCards ??= [];
  w.customCards.push(
    { type: "hermes-status-card", name: "Hermes Agent Status", description: "Compact Hermes Agent fleet status & console link" },
    { type: "hermes-tv-ambient-card", name: "Hermes TV Ambient Screensaver", description: "10-foot Halcyon kiosk ambient dashboard with 4K wallpapers, DWD weather, S6, media, insights & KPIs" },
  );
}

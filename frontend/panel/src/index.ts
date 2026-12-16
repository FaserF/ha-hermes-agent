import { LitElement, css, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { haUiTokens } from "../../shared/ha-ui/tokens.css";
import type { HassLike, HermesSnapshot } from "../../shared/types";

@customElement("hermes-agent-panel")
export class HermesAgentPanel extends LitElement {
  @property({ attribute: false }) public hass?: HassLike;
  @state() private _snap?: HermesSnapshot;
  @state() private _prompt = "";
  @state() private _reply = "";
  @state() private _busy = false;
  @state() private _error = "";

  static styles = [haUiTokens, css`
    :host { display: block; min-height: 100vh; background: var(--primary-background-color); color: var(--primary-text-color); font-family: var(--paper-font-body1_-_font-family, sans-serif); }
    .wrap { max-width: 1080px; margin: 0 auto; padding: 20px; animation: ha-tab-enter 240ms var(--ha-ui-spring) both; }
    header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
    h1 { margin: 0; font-size: 1.4rem; letter-spacing: -0.015em; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin-bottom: 16px; }
    .card {
      background: var(--ha-ui-glass-bg);
      backdrop-filter: var(--ha-ui-glass-blur); -webkit-backdrop-filter: var(--ha-ui-glass-blur);
      border: 1px solid var(--ha-ui-glass-border);
      box-shadow: var(--ha-ui-glass-highlight), var(--ha-ui-shadow-soft);
      border-radius: 16px; padding: 14px; margin-bottom: 14px;
      transition: transform var(--ha-ui-spring-fast), border-color 160ms ease;
    }
    .card:hover { border-color: color-mix(in srgb, var(--primary-color, #03a9f4) 40%, var(--ha-ui-glass-border)); }
    .v { font-size: 1.4rem; font-weight: 700; color: var(--primary-color); }
    .k { font-size: 0.78rem; color: var(--secondary-text-color); }
    .prompt-row { display: flex; gap: 8px; }
    input { flex: 1; padding: 8px 12px; border-radius: 10px; border: 1px solid var(--ha-ui-glass-border); background: var(--secondary-background-color); color: var(--primary-text-color); font: inherit; }
    button { border: 1px solid var(--ha-ui-glass-border); border-radius: 10px; padding: 7px 14px; cursor: pointer; background: var(--primary-color); color: var(--text-primary-color, #fff); font: inherit; font-weight: 600; transition: transform var(--ha-ui-spring-fast), opacity 160ms ease; }
    button:hover { transform: translate3d(0, -1px, 0); opacity: 0.92; }
    button.ghost { background: var(--secondary-background-color); color: var(--primary-text-color); }
    .item { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px solid var(--ha-ui-glass-border); }
    pre { white-space: pre-wrap; background: var(--secondary-background-color); padding: 10px; border-radius: 10px; font-size: 0.85rem; }
    .err { color: var(--error-color, #dc2626); margin-bottom: 10px; }
  `];

  protected updated(changed: Map<string, unknown>): void {
    if (changed.has("hass") && this.hass && !this._snap && !this._busy) void this._load();
  }

  private async _load(): Promise<void> {
    if (!this.hass) return;
    this._error = "";
    try {
      this._snap = await this.hass.callWS<HermesSnapshot>({ type: "hermes_agent/snapshot" });
    } catch (err) {
      this._error = err instanceof Error ? err.message : String(err);
    }
  }

  private async _runPrompt(): Promise<void> {
    if (!this.hass || !this._prompt.trim()) return;
    this._busy = true;
    this._error = "";
    try {
      const res = await this.hass.callWS<{ response: string }>({ type: "hermes_agent/run_prompt", prompt: this._prompt.trim() });
      this._reply = res.response;
      this._prompt = "";
    } catch (err) {
      this._error = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private async _job(jobId: string, action: "run" | "pause" | "resume"): Promise<void> {
    if (!this.hass) return;
    await this.hass.callWS({ type: "hermes_agent/job_action", job_id: jobId, action });
    await this._load();
  }

  protected render() {
    const s = this._snap;
    return html`
      <div class="wrap">
        <header>
          <h1>Hermes Agent Console</h1>
          <button class="ghost" @click=${this._load}>Refresh</button>
        </header>
        ${this._error ? html`<div class="err">${this._error}</div>` : ""}
        <div class="stats">
          <div class="card"><div class="v">${s?.online ? "Online" : "Offline"}</div><div class="k">Daemon</div></div>
          <div class="card"><div class="v">${s?.models_count ?? 0}</div><div class="k">Models</div></div>
          <div class="card"><div class="v">${s?.skills_count ?? 0}</div><div class="k">Skills</div></div>
          <div class="card"><div class="v">${s?.jobs.length ?? 0}</div><div class="k">Jobs</div></div>
        </div>
        <div class="card">
          <div class="prompt-row">
            <input placeholder="Send a prompt or task to Hermes..." .value=${this._prompt} @input=${(e: Event) => (this._prompt = (e.target as HTMLInputElement).value)} @keydown=${(e: KeyboardEvent) => e.key === "Enter" && this._runPrompt()} />
            <button @click=${this._runPrompt} ?disabled=${this._busy}>Run</button>
          </div>
          ${this._reply ? html`<pre>${this._reply}</pre>` : ""}
        </div>
        <div class="card">
          <strong>Scheduled Jobs (${s?.jobs.length ?? 0})</strong>
          ${(s?.jobs ?? []).map((j) => {
            const jid = j.id || j.job_id || "";
            return html`<div class="item"><span>${j.name || jid} (${j.status || (j.enabled ? "enabled" : "paused")})</span><div style="display:flex;gap:6px;"><button class="ghost" @click=${() => this._job(jid, "run")}>Run</button><button class="ghost" @click=${() => this._job(jid, j.enabled === false ? "resume" : "pause")}>${j.enabled === false ? "Resume" : "Pause"}</button></div></div>`;
          })}
        </div>
      </div>
    `;
  }
}
